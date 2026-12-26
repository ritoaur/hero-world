"""Documents into Markdown: a folder you fill. Drop a PDF, Word, HTML or text file into tasks/in/to-markdown/ and one .md file appears in
tasks/done/to-markdown/. Code takes the text out (desk.extract; scans are refused) and cuts it into pieces. The model only adds Markdown marks,
to one piece at a time, and a piece whose words it changed stays plain text and is flagged. With "ocr" in config.json a PDF goes by its pages
instead: an OCR model reads each from its picture (pages.py), and a page that does not agree with the PDF's own text stays that plain text. The work is an ordinary quest and a sealed one:
none of the text shows on the watch page. The prompt is tasks/to-markdown.md, or yours in tasks/mine/ once the Desk has saved one; without
a prompt, or with `use: off` in it, this part is off.

    tasks/in/to-markdown/        drop documents here
    tasks/working/to-markdown/   where a document waits until its quests are played (they wait in .quests/ there, one handed out at a time)
    tasks/done/to-markdown/      the .md; the document it was made from goes to originals/ in there
    tasks/rejected/              what cannot be used, each with a .why.txt
    tasks/waiting/               yours: park documents here that are not to be worked on yet; the game never looks in
    tasks/redone/                what a document's first run left, set aside when you ask for it to be done again (see `redo`)
"""

import hashlib, json, re, time
from pathlib import Path

NAME = "to-markdown"
REST = 10  # minutes of free time between two quests from the folder, unless the prompt file says rest_minutes
STILL = 10  # seconds a dropped file must stay unchanged, so a half-copied one is not read
PIECE = 2500  # characters in a piece, about
MOST, PARTS = (
    40,
    25,
)  # pieces in one quest, and quests one document may become (2.5 million characters): longer ones are rejected, never cut short
MAX_MB = 20  # megabytes a file may have, unless the prompt file says max_mb (up to 200): a book with pictures is large
PDF_ROOM, PDF_CPU = 3, 180  # GB of memory and seconds of work the reading of one PDF may take
NUMBER = re.compile(r"\s*(?:[-–—]\s*)?(?:page\s+)?\d{1,4}(?:\s*(?:/|of)\s*\d{1,4})?(?:\s*[-–—])?\s*", re.I)
FLAG = "<!-- left as plain text: the marked-up version did not keep the words as they were -->"
PAGE_FLAG = "<!-- left as plain text: what the OCR model wrote did not agree with this page's own text -->"
UNCHECKED = "<!-- not checked: the PDF has no text on this page to compare with -->"
EXTRA = "<!-- not checked: this page has words that are not in the PDF's text, probably read out of a picture on it -->"
WAIT = 150  # seconds a page waits for the card before it is given up as plain text


def prompt_file(root, name=NAME):
    """Where a directory's prompt is: yours if the Desk has saved one (tasks/mine/), else the one that came with the code."""
    r = Path(root) / "tasks"
    mine = r / "mine" / (name + ".md")
    return mine if mine.is_file() and not mine.is_symlink() else r / (name + ".md")


def task(root):
    """The prompt file as a dict, or None if it is missing or cannot be used."""
    try:
        t = prompt_file(root).read_text()
    except (OSError, UnicodeDecodeError):
        return None
    m = re.match(r"---\n(.*?)\n---\n", t, re.S)
    head = dict(re.findall(r"(?m)^(\w+):[ \t]*(.*?)[ \t]*$", m[1])) if m else {}
    i = re.search(r"(?ms)^## Instruction[ \t]*\n(.*?)(?=^## |\Z)", t)
    words_ = i[1].strip() if i else ""
    if not words_ or head.get("use") == "off":
        return None
    try:
        n = min(2000, max(50, int(head.get("max_tokens", 1200))))
    except ValueError:
        n = 1200
    try:
        rest = min(1440, max(0, int(head.get("rest_minutes", REST))))
    except ValueError:
        rest = REST
    try:
        mb = min(200, max(1, int(head.get("max_mb", MAX_MB))))
    except ValueError:
        mb = MAX_MB
    return dict(
        title=head.get("title") or "A document into Markdown",
        instruction=words_,
        max_tokens=n,
        same_words=head.get("same_words", "yes") != "no",
        rest=rest,
        max_mb=mb,
    )


def words(text):
    return re.findall(r"[^\W_]+", text)


def same_words(before, after):
    """Every letter and digit is still there, as it was and in the same order. Marks, spaces and line breaks do not count, so a word that the
    page had broken in two ("insti tutional") may be joined again; a word or number lost, changed, added or moved may not. The name of a
    language on the line that opens a block of code (```bash) is a mark."""
    return "".join(words(before)) == "".join(
        words(re.sub(r"(?m)^[ \t]*(```|~~~)[ \t]*[\w+#.-]{1,20}[ \t]*$", "```", after))
    )


def page_numbers(text):
    """(text without the lines that are only a page number, how many were left out). A number that stands among other numbers, as in a table
    that came out of a PDF line by line, is kept."""
    out, n = [], 0
    for block in text.split("\n\n"):
        L = block.split("\n")
        keep = list(L)
        for i in (0, len(L) - 1):
            rest = [x for j, x in enumerate(L) if j != i]
            if NUMBER.fullmatch(L[i]) and L[i].strip() and (not rest or all(re.search(r"[^\W\d_]", x) for x in rest)):
                keep[i] = None
        n += sum(x is None for x in keep)
        kept = [x for x in keep if x is not None]
        if kept:
            out.append("\n".join(kept))
    return "\n\n".join(out), n


def cut(text, size=PIECE):
    """Pieces of about `size` characters, cut between paragraphs. A paragraph that is longer by itself is cut between lines, else between
    sentences, else between words. No piece is longer than `size`, and no word is lost."""

    def split(t, seps):
        if len(t) <= size:
            return [t]
        if not seps:
            return [t[i : i + size] for i in range(0, len(t), size)]
        parts, out, cur = re.split(seps[0], t), [], ""
        for p in parts:
            if not p.strip():
                continue
            if cur and len(cur) + len(p) + 1 > size:
                out.append(cur)
                cur = ""
            if len(p) > size:
                out.extend(split(p, seps[1:]))
            else:
                cur = p if not cur else cur + ("\n" if seps[0] == "\n" else " ") + p
        return out + [cur] if cur else out

    pieces, cur = [], ""
    for p in text.split("\n\n"):
        if not p.strip():
            continue
        if cur and len(cur) + len(p) + 2 > size:
            pieces.append(cur)
            cur = ""
        if len(p) > size:
            pieces.extend(split(p, ["\n", r"(?<=[.!?])\s+", r"\s+"]))
        else:
            cur = p if not cur else cur + "\n\n" + p
    return pieces + [cur] if cur else pieces


def folders(root):
    r = Path(root) / "tasks"
    d = dict(
        src=r / "in" / NAME,
        work=r / "working" / NAME,
        held=r / "working" / NAME / ".quests",
        done=r / "done" / NAME,
        bad=r / "rejected",
    )
    for p in d.values():
        p.mkdir(parents=True, exist_ok=True)
    return d


def reject(d, f, why, log=print):
    to = free(d["bad"], f.name)
    f.replace(to)
    to.with_name(to.name + ".why.txt").write_text(why + "\n")
    log(f"scrolls: {f.name} cannot be used: {why}")


def free(folder, name):
    """A name in `folder` that is not taken: report.pdf, then report-2.pdf."""
    p, n = folder / name, 1
    while p.exists() or p.is_symlink():
        n += 1
        p = folder / (f"{Path(name).stem}-{n}{Path(name).suffix}")
    return p


def pickup(root, seen, now=time.time, log=print, may=lambda: True, reader=None):
    """Looks into the folders once. Takes in at most one document that has lain still: its text is cut into quests of up to 40 pieces, which are
    held back. Then hands the heroes one held quest, if none of ours is with them, they have had their free time since the last, and `may()`
    (not at night, says the game). So a full folder is worked off little by little and the heroes keep their days. `seen` is a dict this function
    keeps between calls. With a `reader` (pages.py) a PDF is not cut into pieces of text: each quest holds up to 40 of its pages, which the
    reader's OCR model reads from their pictures. Returns the names taken in."""
    t = task(root)
    if not t:
        return []
    root = Path(root)
    d = folders(root)
    taken = intake(root, d, t, seen, now, log, reader)
    hand_out(root, d, t, now, log, may, reader)
    return taken


def intake(root, d, t, seen, now, log, reader=None):
    from heroworld.desk.desk import extract, Bad
    from heroworld.desk import pages

    for k in [k for k in seen if not (d["src"] / k).exists()]:
        del seen[k]
    for f in sorted(d["src"].iterdir(), key=lambda p: p.name):
        if f.name.startswith(".") or f.is_dir() and not f.is_symlink():
            continue
        if f.is_symlink():
            f.unlink()
            log(f"scrolls: {f.name} was a link and was removed; only real files are read")
            continue
        s = f.stat()
        sig = (s.st_size, s.st_mtime_ns)
        was = seen.get(f.name)
        if not was or was[0] != sig:
            seen[f.name] = (sig, now())
            continue
        if now() - was[1] < STILL or (d["work"] / f.name).exists():
            continue  # still being copied, or its namesake is being worked on
        seen.pop(f.name, None)
        try:
            if s.st_size > t["max_mb"] << 20:
                raise Bad(
                    f"That file is over {t['max_mb']} MB. To take larger ones, raise the size limit in this directory's settings on the Desk (max_mb in its prompt file) and drop it in again."
                )
            data = f.read_bytes()
            texts = None
            if reader and (f.suffix.lower() == ".pdf" or data[:5] == b"%PDF-"):
                try:
                    texts = reader.texts(f)
                except pages.Unreadable as e:
                    log(f"scrolls: {f.name} cannot be opened for its pages ({e}); trying its text instead")
            if texts is not None:  # by its pages: the OCR model reads them
                if not texts:
                    raise Bad("That PDF has no pages.")
                if len(texts) > MOST * PARTS:
                    raise Bad(
                        f"That is too long: {len(texts):,} pages, and {MOST * PARTS:,} is the most for one document. Split it into smaller files."
                    )
                pieces, left, ocr = [f"Page {n}" for n in range(1, len(texts) + 1)], 0, True
            else:
                text, left = page_numbers(extract(f.name, data, most=t["max_mb"] << 20, room=PDF_ROOM, cpu=PDF_CPU))
                pieces, ocr = cut(text), False
                if not pieces:
                    raise Bad("There is no text in that.")
                if len(pieces) > MOST * PARTS:
                    raise Bad(
                        f"That is too long: about {len(text):,} characters, and {MOST * PARTS * PIECE:,} is the most for one document. Split it into smaller files."
                    )
        except Bad as e:
            reject(d, f, str(e), log)
            return []
        base = (
            "md-"
            + (re.sub(r"[^a-z0-9]+", "-", f.stem.lower()).strip("-")[:40] or "document")
            + "-"
            + hashlib.sha256(data).hexdigest()[:8]
        )
        of = -(-len(pieces) // MOST)
        if not any(
            True for x in (d["held"], root / "quests/inbox", root / "quests/done") for _ in x.glob(base + "-*.json")
        ):  # else: it was taken in before and only the move was missing
            for k in range(of):
                q = dict(
                    title=t["title"],
                    kind="write",
                    instruction=t["instruction"],
                    items=pieces[k * MOST : (k + 1) * MOST],
                    private=True,
                    max_tokens=t["max_tokens"],
                    same_words=t["same_words"],
                    join=dict(
                        task=NAME,
                        source=f.name,
                        base=base,
                        part=k + 1,
                        of=of,
                        left_out=left,
                        **(dict(ocr=True, first=k * MOST) if ocr else {}),
                    ),
                )
                tmp = d["held"] / f".{base}-{k + 1}.tmp"
                tmp.write_text(json.dumps(q, ensure_ascii=False))
                tmp.replace(d["held"] / f"{base}-{k + 1}of{of}.json")
        f.replace(d["work"] / f.name)
        log(
            f"scrolls: {f.name} taken in, {len(pieces)} {('page' if ocr else 'piece') + ('' if len(pieces) == 1 else 's')} in {of} {'quest' if of == 1 else 'quests'}; {len(list(d['held'].glob('*.json')))} quests wait"
        )
        return [f.name]  # one a look: a full folder is read little by little
    return []


def hand_out(root, d, t, now, log, may, reader=None):
    """One held quest into the inbox, when it is time. A quest of pages also waits until the OCR model may have the card. Returns its name."""
    held = sorted(
        d["held"].glob("md-*.json"),
        key=lambda p: (p.name.rsplit("-", 1)[0], int(re.sub(r"of.*", "", p.name.rsplit("-", 1)[1]))),
    )
    if not held or any(True for _ in (root / "quests/inbox").glob("md-*.json")) or not may():
        return None
    last = max((p.stat().st_mtime for p in (root / "results").glob("md-*.json")), default=0)
    if now() - last < 60 * t["rest"]:
        return None  # their free time since the last one of ours
    try:
        q = json.loads(held[0].read_text())
        ocr = bool(q["join"].get("ocr"))
    except (OSError, ValueError, KeyError, AttributeError, TypeError):
        q, ocr = None, False
    if ocr and not (reader and reader.free()):
        return None  # the card is busy, or the "ocr" setting is gone
    new = {k: t[k] for k in ("instruction", "max_tokens", "same_words")}
    if (
        q and not ocr and any(q.get(k) != v for k, v in new.items())
    ):  # the prompt as it is today, not as it was when the document was taken in
        tmp = d["held"] / f".{held[0].stem}.tmp"
        tmp.write_text(json.dumps(dict(q, **new), ensure_ascii=False))
        tmp.replace(held[0])
        log(f"scrolls: {held[0].name} takes the prompt as it is now")
    held[0].replace(root / "quests/inbox" / held[0].name)
    log(f"scrolls: {held[0].name} handed to the heroes, {len(held) - 1} more wait")
    return held[0].name


def read_page(root, q, k, reader, nap=time.sleep):
    """Item k of a quest of pages: the page as Markdown and True, or the page's own text and False when the model's words did not agree with it
    or the model could not be asked. A page that has no text of its own cannot be compared: it is marked as not checked. So is a page where the
    model wrote all of the page's text and more besides, which is what a screenshot with words in it looks like."""
    from heroworld.desk import pages

    j = q["join"]
    n = j["first"] + k
    pdf = folders(root)["work"] / j["source"]
    text, md = "", None
    if not reader:
        return f'(Page {n + 1} was not read: the "ocr" setting is off. Drop the document in again.)', False
    try:
        text = reader.texts(pdf)[n].strip()
    except (pages.Unreadable, OSError, IndexError):
        pass
    for go in (1, 2):
        end = time.time() + WAIT
        while not reader.free() and time.time() < end:
            nap(5)
        try:
            md = pages.tidy(reader.read(pdf, n), text)
            break
        except (pages.Unreadable, OSError) as e:
            if go == 2:
                print(f"scrolls: page {n + 1} of a document was not read: {e}", flush=True)
            else:
                nap(5)
    if len("".join(pages.letters(text))) < 20:  # nothing to hold it against
        return (UNCHECKED + "\n" + md if md and md.strip() else ""), md is not None
    if md is None:
        return text, False
    ok, lost, added = pages.alike(text, md)
    if ok:
        return md, True
    more = lost <= pages.slack(text)
    print(
        f"scrolls: page {n + 1} of a document {'has more than its own text and is marked so' if more else 'stays plain text'}: of {len(''.join(pages.letters(text)))} letters the model lost {lost} and added {added}",
        flush=True,
    )
    return (
        (EXTRA + "\n" + md, True) if more else (text, False)
    )  # all of the page's own text is there, and more: a screenshot, most often


def redo(root, src, log=print):
    """Has a document done again from the start. `src` is the document, in the working folder or among the originals of the done folder.
    What its first run left (held quests, results, played quests) is set aside in tasks/redone/<time>/, and the document goes back into the
    in folder, where it is taken in like a new one. The .md of the first run stays. Not while the heroes hold a quest of it. Returns its new place."""
    from heroworld.desk.desk import Bad

    root = Path(root)
    d = folders(root)
    src = Path(src)
    slug = "md-" + (re.sub(r"[^a-z0-9]+", "-", src.stem.lower()).strip("-")[:40] or "document") + "-"
    if src.parent not in (d["work"], d["done"] / "originals") or not src.is_file() or src.is_symlink():
        raise Bad("That document is not being worked on and is not among the originals.")
    old = []
    for place in (d["held"], root / "quests/inbox", root / "quests/done", root / "results"):
        for f in sorted(place.glob(slug + "*.json")):
            try:
                j = json.loads(f.read_text())
                source = (j.get("join") or {}).get("source") or j.get("source")
            except (OSError, ValueError, AttributeError):
                continue
            if source != src.name:
                continue  # another document whose name begins the same
            if place.name == "inbox":
                raise Bad("The heroes hold a quest of this document right now. Ask again when that quest has ended.")
            old.append(f)
    if (d["src"] / src.name).exists():
        raise Bad("A file of that name is waiting in the in folder already.")
    to = root / "tasks" / "redone" / time.strftime("%Y%m%d-%H%M%S")
    n = 0
    for f in old:
        (to / f.parent.name).mkdir(parents=True, exist_ok=True)
        f.replace(to / f.parent.name / f.name)
        n += 1
    src.replace(d["src"] / src.name)
    log(f"scrolls: {src.name} goes in again; {n} files of its first run were set aside in tasks/redone/{to.name}")
    return src.name


def finish(root, q, log=print):
    """After a quest made here has ended: once every part of its document is done, writes the one .md and moves the document beside it.
    Returns the .md's path, or None while parts are still open."""
    j = q.get("join") or {}
    if j.get("task") != NAME:
        return None
    root = Path(root)
    d = folders(root)
    items = []
    for k in range(1, j["of"] + 1):
        try:
            part = json.loads((root / "results" / f"{j['base']}-{k}of{j['of']}.json").read_text())["items"]
        except (OSError, ValueError, KeyError):
            return None
        if any(i.get("status") != "done" for i in part):
            return None
        items += part
    plain = sum(not i.get("sure") for i in items)
    stem = Path(j["source"]).stem
    head = [
        f"<!-- Made from {j['source']} by Hero World on {time.strftime('%F')}: a draft by a small local model. Every word was checked to be the same as in the",
        f"     document's text, in the same order. {len(items) - plain} of {len(items)} pieces were marked up"
        + (f'; {plain} stayed plain text (search for "left as plain text")' if plain else "")
        + ".",
        *(
            [
                f"     {j['left_out']} {'line that was' if j['left_out'] == 1 else 'lines that were'} only a page number {'was' if j['left_out'] == 1 else 'were'} left out."
            ]
            if j.get("left_out")
            else []
        ),
        "     Tables and pages with two columns come out of a PDF jumbled: check those by eye. -->",
    ]
    body = [(i["result"].strip() if i.get("sure") else FLAG + "\n" + i["text"]) for i in items]
    if j.get("ocr"):
        un = sum(UNCHECKED in (i.get("result") or "") for i in items)
        more = sum(EXTRA in (i.get("result") or "") for i in items)
        blank = sum(bool(i.get("sure")) and not (i.get("result") or "").strip() for i in items)
        good = len(items) - plain - un - more - blank
        head = [
            f"<!-- Made from {j['source']} by Hero World on {time.strftime('%F')}: a draft. Every page was read from its picture by an OCR model, and what it wrote was",
            f"     compared with the text the PDF carries. {good} of {len(items)} pages agree with it to within one letter in a hundred"
            + (f'; {plain} did not and stay as that plain text (search for "left as plain text")' if plain else "")
            + (f'; {un} have no text to compare with (search for "not checked")' if un else "")
            + (
                f'; {more} have more words than the PDF\'s text, probably out of pictures (search for "not checked")'
                if more
                else ""
            )
            + (f"; {blank} are empty" if blank else "")
            + ".",
            "     Each page was read by itself: a paragraph that runs over a page break is in two parts, and a heading's level is that of its own page. -->",
        ]
        body = [
            x
            for x in (
                (i.get("result") or "").strip() if i.get("sure") else PAGE_FLAG + "\n" + (i.get("result") or "").strip()
                for i in items
            )
            if x
        ]
    out = free(d["done"], stem + ".md")
    tmp = out.with_name("." + out.name + ".tmp")
    tmp.write_text("\n".join(head) + "\n\n" + "\n\n".join(body) + "\n")
    tmp.replace(out)
    src = d["work"] / j["source"]
    if src.exists():
        (d["done"] / "originals").mkdir(exist_ok=True)
        src.replace(free(d["done"] / "originals", j["source"]))
    log(
        f"scrolls: {out.name} written, {plain} of {len(items)} {'pages' if j.get('ocr') else 'pieces'} left as plain text"
    )
    return out


def watch(root, stop=lambda: False, may=lambda: True, every=5, log=lambda *a: print(*a, flush=True), reader=None):
    seen = {}
    while not stop():
        try:
            pickup(root, seen, log=log, may=may, reader=reader)
            if reader:
                reader.tick()  # the OCR model leaves the card when no page is asked for
        except Exception as e:
            log("scrolls: " + repr(e))
        time.sleep(every)
