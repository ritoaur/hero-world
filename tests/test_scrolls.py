"""Documents into Markdown (scrolls.py). No model, card or network needed:  python3 tests/test_scrolls.py [cut words folder long play ocr fresh]"""

from root import ROOT  # first: the way to the game's code
import json, shutil, sys, tempfile, threading, time, zipfile
from pathlib import Path
from heroworld.atlas import startmap  # first: the tests do not depend on how far the world has grown
from heroworld.desk import pages, scrolls
from heroworld.desk.scrolls import (
    cut,
    same_words,
    page_numbers,
    pickup,
    finish,
    task,
    PIECE,
    MOST,
    PARTS,
    STILL,
    FLAG,
    REST,
)
from heroworld.game.world import Game, Script, HEROES, check_quest

HERE = ROOT
PARA = "The beds by the north wall need water twice a week, and the seedlings under glass need it every day."


def home():
    r = Path(tempfile.mkdtemp())
    (r / "tasks").mkdir()
    shutil.copy(HERE / "tasks/to-markdown.md", r / "tasks")
    shutil.copy(HERE / "practice.json", r)
    for d in ("quests/inbox", "quests/done", "quests/rejected", "results"):
        (r / d).mkdir(parents=True)
    return r


class Clock:
    def __init__(self):
        self.t = time.time()  # real time: the rest between quests is counted from when a result was written

    def __call__(self):
        return self.t


def drop(r, name, data):
    f = r / "tasks/in/to-markdown" / name
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(data if isinstance(data, bytes) else data.encode())
    return f


def look(r, seen, c, said, may=lambda: True):
    """Looks, waits 11 seconds, and looks again until nothing moves any more: one file is handled a look. Returns the names taken in."""
    pickup(r, seen, c, said.append, may)
    c.t += STILL + 1
    got = []
    left = lambda: sorted(p.name for p in (r / "tasks/in/to-markdown").iterdir())
    while True:
        was = left()
        got += pickup(r, seen, c, said.append, may)
        if left() == was:
            return got


def waiting(r):
    return sorted(
        list((r / "quests/inbox").glob("md-*.json")) + list((r / "tasks/working/to-markdown/.quests").glob("*.json")),
        key=lambda f: (f.name.rsplit("-", 1)[0], int(f.name.rsplit("-", 1)[1].split("of")[0])),
    )


def cutting():
    t = "\n\n".join(f"{n}. {PARA}" for n in range(120))
    p = cut(t)
    assert (
        len(p) > 4 and all(0 < len(x) <= PIECE for x in p) and "\n\n".join(p) == t
    )  # between paragraphs, nothing lost or moved
    assert cut("short") == ["short"] and cut("") == [] and cut("\n\n \n\n") == []
    lines = "\n".join(f"line {n} " + "x" * 60 for n in range(200))
    p = cut(lines)
    assert all(len(x) <= PIECE for x in p) and "\n".join(p) == lines  # one long paragraph: between lines
    wall = " ".join(f"Sentence number {n} ends here." for n in range(400))
    p = cut(wall)
    assert all(len(x) <= PIECE for x in p) and all(x.endswith(".") for x in p) and same_words(wall, " ".join(p))
    blob = "word " * 3000
    p = cut(blob.strip())
    assert all(len(x) <= PIECE for x in p) and same_words(blob, " ".join(p))  # no sentence ends: between words
    solid = "x" * 6000
    assert [len(x) for x in cut(solid)] == [2500, 2500, 1000] and "".join(cut(solid)) == solid  # not even spaces
    # page numbers go, numbers that are content stay
    t, n = page_numbers(
        "Title\n\nSome text here.\n12\n\nPage 13\nMore text follows.\n\n- 14 -\n\n3 of 20\n\n1999\n2000\n2001\n\nIn 2024\n88\nwe went.\n\nTotal\n42"
    )
    assert (
        n == 5
        and t == "Title\n\nSome text here.\n\nMore text follows.\n\n1999\n2000\n2001\n\nIn 2024\n88\nwe went.\n\nTotal"
    ), (n, t)
    assert page_numbers("7\n8")[1] == 0 and page_numbers("only words")[1] == 0


def words():
    a = "Garden rota Spring notes The beds need water 2 times a week. Tools Fork Spade"
    assert same_words(
        a,
        "# Garden rota\n\n## Spring notes\n\nThe beds need water **2** times a week.\n\n## Tools\n\n- Fork\n- Spade\n",
    )
    assert (
        same_words("The insti tutional Y ou of SELi nux", "The institutional You of SELinux")
        and not same_words("pages 19 20 22", "pages 19 20")
        and not same_words("ab cd", "cd ab")
    )
    assert (
        same_words("Run it: oc new-app x", "Run it:\n\n```bash\noc new-app x\n```\n")
        and not same_words("Run it: oc new-app x", "## Running\n\nRun it: `oc new-app x`")
        and not same_words("Run oc", "Run\n```\nbash\noc\n```")
    )
    assert (
        same_words("a_b c", "*a* _b_ `c`")
        and same_words("Zoë's naïve café: 3,5 €", "> Zoë's naïve café: 3,5 €")
        and same_words("", "---")
    )
    for worse in (
        "# Garden rota\n\nThe beds need water 2 times a week. Tools Fork Spade",
        a.replace("2", "two"),
        a + " Rake",
        a.replace("Fork Spade", "Spade Fork"),
        a.replace("Garden", "garden"),
        "1. " + a,
    ):
        assert not same_words(a, worse), worse
    assert (
        task(HERE)["max_tokens"] == 1200
        and task(HERE)["rest"] == 10 == REST
        and task(HERE)["same_words"]
        and "Keep every word" in task(HERE)["instruction"]
        and "Samples" not in task(HERE)["instruction"]
        and task(tempfile.mkdtemp()) is None
    )
    q = dict(title="t", kind="write", instruction="i", items=["x"])
    check_quest(
        dict(
            q,
            max_tokens=1200,
            same_words=True,
            join=dict(task="to-markdown", source="a.pdf", base="md-a-1", part=1, of=2),
        )
    )
    for bad in (
        dict(max_tokens=20),
        dict(max_tokens=5000),
        dict(max_tokens="9"),
        dict(same_words="yes"),
        dict(join="x"),
        dict(join=dict(task="t", source="a", base="b", part=3, of=2)),
    ):
        try:
            check_quest(dict(q, **bad))
            raise SystemExit(f"accepted: {bad}")
        except ValueError:
            pass


def folder():
    r, seen, c, said = home(), {}, Clock(), []
    assert pickup(r, seen, c, said.append) == [] and all(
        (r / "tasks" / d).is_dir() for d in ("in/to-markdown", "working/to-markdown", "done/to-markdown", "rejected")
    )
    f = drop(r, "Garden Rota.txt", f"Garden rota\n\n{PARA}\n\n3\n\nTools\nFork\nSpade\n")
    assert pickup(r, seen, c, said.append) == []
    c.t += 5
    assert pickup(r, seen, c, said.append) == []  # not still for long enough
    f.write_text(f.read_text() + "Rake\n")
    c.t += 20
    assert pickup(r, seen, c, said.append) == []  # it changed: the wait begins again
    c.t += STILL - 1
    assert pickup(r, seen, c, said.append) == []
    c.t += 2
    assert pickup(r, seen, c, said.append) == ["Garden Rota.txt"]
    assert not f.exists() and (r / "tasks/working/to-markdown/Garden Rota.txt").exists()
    qs = sorted((r / "quests/inbox").glob("*.json"))
    assert (
        len(qs) == 1
        and qs[0].name.startswith("md-garden-rota-")
        and qs[0].name.endswith("-1of1.json")
        and not list((r / "quests").glob(".*"))
    )
    q = check_quest(json.loads(qs[0].read_text()))
    assert (
        q["private"] is True
        and q["same_words"] is True
        and q["max_tokens"] == 1200
        and q["items"] == [f"Garden rota\n\n{PARA}\n\nTools\nFork\nSpade\nRake"]
    )
    assert (
        q["join"]
        == dict(
            task="to-markdown",
            source="Garden Rota.txt",
            base=qs[0].name[: -len("-1of1.json")],
            part=1,
            of=1,
            left_out=1,
        )
        and "Keep every word" in q["instruction"]
    )
    drop(r, "Garden Rota.txt", "another one of the same name")
    assert (
        look(r, seen, c, said) == [] and (r / "tasks/in/to-markdown/Garden Rota.txt").exists()
    )  # waits for its namesake
    # what cannot be used goes to rejected, with the reason, and is never cut short
    drop(r, "empty.txt", "  \n")
    drop(r, "scan.pdf", b"%PDF-1.4 not really")
    drop(r, "song.mp3", b"ID3" + b"\0" * 50)
    drop(r, "sheet.xlsx", b"PK\x03\x04zip")
    drop(r, ".hidden", "x")
    (r / "tasks/in/to-markdown/sub").mkdir()
    (r / "tasks/in/to-markdown/link.txt").symlink_to(r / "practice.json")
    drop(r, "huge.txt", ("word " * 200 + "\n\n") * (MOST * PARTS * 2 + 100))
    assert look(r, seen, c, said) == [] and sorted(x.name for x in (r / "tasks/rejected").iterdir()) == [
        "empty.txt",
        "empty.txt.why.txt",
        "huge.txt",
        "huge.txt.why.txt",
        "scan.pdf",
        "scan.pdf.why.txt",
        "sheet.xlsx",
        "sheet.xlsx.why.txt",
        "song.mp3",
        "song.mp3.why.txt",
    ]
    why = lambda n: (r / "tasks/rejected" / (n + ".why.txt")).read_text()
    assert (
        "no text" in why("empty.txt")
        and "too long" in why("huge.txt")
        and "Split it" in why("huge.txt")
        and ".mp3 cannot be read" in why("song.mp3")
        and "PDF" in why("scan.pdf")
    )
    assert (
        not (r / "tasks/in/to-markdown/link.txt").is_symlink()
        and (r / "practice.json").exists()
        and (r / "tasks/in/to-markdown/.hidden").exists()
        and len(list((r / "quests/inbox").glob("*.json"))) == 1
    )
    drop(r, "empty.txt", "")
    look(r, seen, c, said)
    assert (r / "tasks/rejected/empty-2.txt").exists() and (
        r / "tasks/rejected/empty-2.txt.why.txt"
    ).exists()  # a second of the same name does not replace the first
    # Word and HTML
    z = r / "w.zip"
    with zipfile.ZipFile(z, "w") as w:
        w.writestr(
            "word/document.xml",
            "<w:document><w:p><w:t>Plan for May</w:t></w:p><w:p><w:t>Buy seeds &amp; soil.</w:t></w:p></w:document>",
        )
    drop(r, "plan.docx", z.read_bytes())
    drop(
        r,
        "page.html",
        "<html><head><title>x</title><script>alert(1)</script></head><body><h1>Hello</h1><p>World of plants.</p></body></html>",
    )
    assert sorted(look(r, seen, c, said)) == ["page.html", "plan.docx"]
    got = {json.loads(f.read_text())["join"]["source"]: json.loads(f.read_text())["items"] for f in waiting(r)}
    assert (
        len(list((r / "quests/inbox").glob("*.json"))) == 1 and len(waiting(r)) == 3
    )  # only one of ours is ever with the heroes
    assert (
        got["plan.docx"] == ["Plan for May\nBuy seeds & soil."]
        and "alert" not in got["page.html"][0]
        and "Hello" in got["page.html"][0]
        and "World of plants." in got["page.html"][0]
    ), got
    # the size limit is a line in the prompt file, and the waiting folder is never looked into
    p = r / "tasks/to-markdown.md"
    p.write_text(p.read_text().replace("max_mb: 20", "max_mb: 1"))
    assert task(r)["max_mb"] == 1 and task(HERE)["max_mb"] == 20
    drop(r, "fat.txt", "word " * 300_000)
    (r / "tasks/waiting").mkdir()
    (r / "tasks/waiting/parked.txt").write_text("not yet")
    look(r, seen, c, said)
    assert "over 1 MB" in why("fat.txt") and "max_mb" in why("fat.txt") and (r / "tasks/waiting/parked.txt").exists()
    # no prompt file: this part is off, and nothing is touched
    (r / "tasks/to-markdown.md").unlink()
    drop(r, "later.txt", "still here")
    assert look(r, seen, c, said) == [] and (r / "tasks/in/to-markdown/later.txt").exists()


def results(r, name, items):
    (r / "results" / name).write_text(json.dumps(dict(items=items)))


def long():
    """A document of more than 40 pieces becomes several quests, and one .md once the last of them is done, whichever that is."""
    r, seen, c, said = home(), {}, Clock(), []
    paras = [f"Paragraph {n}. " + PARA * 20 for n in range(95)]
    drop(r, "book.txt", "\n\n".join(paras))
    assert look(r, seen, c, said) == ["book.txt"]
    qs = waiting(r)
    assert [f.name.rsplit("-", 1)[1] for f in qs] == ["1of3.json", "2of3.json", "3of3.json"] and [
        f.parent.name for f in qs
    ] == ["inbox", ".quests", ".quests"]
    Q = [check_quest(json.loads(f.read_text())) for f in qs]
    assert (
        [len(q["items"]) for q in Q] == [40, 40, 15]
        and [x for q in Q for x in q["items"]] == paras
        and any("3 quests" in x for x in said)
    )
    inbox = lambda: [f.name.rsplit("-", 1)[1] for f in (r / "quests/inbox").glob("*.json")]
    c.t += 3600
    pickup(r, seen, c, said.append)
    assert inbox() == ["1of3.json"]  # the first is still with the heroes
    done = lambda q, bad=(): [
        dict(text=t, status="done", result="## " + t if n not in bad else t, sure=n not in bad)
        for n, t in enumerate(q["items"])
    ]
    results(r, qs[0].name, done(Q[0], bad={1}))
    qs[0].replace(r / "quests/done" / qs[0].name)
    c.t = time.time() + 60  # the first is done: now their free time
    pickup(r, seen, c, said.append)
    assert inbox() == []
    c.t += 60 * REST - 120
    pickup(r, seen, c, said.append)
    assert inbox() == []
    c.t += 120
    pickup(r, seen, c, said.append, lambda: False)
    assert inbox() == []  # night, or a boss
    pickup(r, seen, c, said.append)
    assert inbox() == ["2of3.json"]
    c.t += 7200
    pickup(r, seen, c, said.append)
    assert inbox() == ["2of3.json"] and len(waiting(r)) == 2
    results(r, qs[2].name, done(Q[2]))
    assert finish(r, Q[2], said.append) is None  # the others are still open
    results(r, qs[1].name, done(Q[1])[:-1] + [dict(text=Q[1]["items"][-1], status="todo", result=None, sure=None)])
    assert finish(r, Q[0], said.append) is None
    results(r, qs[1].name, done(Q[1]))
    out = finish(r, Q[1], said.append)
    assert out == r / "tasks/done/to-markdown/book.md" and not list((r / "tasks/done/to-markdown").glob(".*"))
    t = out.read_text()
    head, body = t.split("-->\n\n", 1)
    assert (
        "Made from book.txt" in head
        and "94 of 95 pieces were marked up; 1 stayed plain text" in head
        and "page number" not in head
    )
    parts = body.rstrip("\n").split("\n\n")
    assert (
        len(parts) == 95
        and parts[0] == "## " + paras[0]
        and parts[1] == FLAG + "\n" + paras[1]
        and parts[94] == "## " + paras[94]
        and same_words("\n".join(paras), body.replace(FLAG, ""))
    )
    assert (r / "tasks/done/to-markdown/originals/book.txt").read_text() == "\n\n".join(paras) and [
        p.name for p in (r / "tasks/working/to-markdown").iterdir()
    ] == [".quests"]
    drop(r, "book.txt", "\n\n".join(paras))  # the same document again: a second .md beside the first, none replaced
    assert (
        look(r, seen, c, said) == ["book.txt"]
        and finish(r, Q[1], said.append).name == "book-2.md"
        and (r / "tasks/done/to-markdown/originals/book-2.txt").exists()
        and out.exists()
    )
    assert (
        finish(r, dict(title="x"), said.append) is None
        and finish(r, dict(join=dict(task="other")), said.append) is None
    )


class Marker(Script):
    """Marks up as asked, except for the piece that says so. It counts what it is asked for a quest from the folder, not
    for a practice quest: with roaming off the heroes begin one whenever no quest waits, also between the two quests of
    one document and after the last, if the test is slow to hand out the next or to stop the game (a busy machine)."""

    asked = 0

    def solve(self, q, text):
        if q.get("practice"):
            return "## " + text, True
        self.asked += 1
        if "SECOND TRY" in text and not getattr(self, "again", 0):
            self.again = 1
            return "Not the same words.", True  # the first answer is no good, the second is
        if "SUMMARISE ME" in text:
            return "A short summary.", True
        if "CUT ME OFF" in text:
            return "## " + text, False
        return "## " + text.replace("\n\n", "\n\n- "), True


def play():
    """The whole way with the game itself: dropped, played as a sealed quest, written, and none of the text on the watch page."""
    r, seen, c, said = home(), {}, Clock(), []
    secret = "ZEBRAWORD"
    doc = "\n\n".join(
        [f"{secret} notes\n\n" + PARA * 20, "SUMMARISE ME " + PARA * 20, "CUT ME OFF " + PARA * 20]
        + [f"Part {n}. " + PARA * 20 for n in range(4)]
        + ["SECOND TRY " + PARA * 20]
    )  # each its own piece
    drop(r, "notes.txt", doc)
    assert look(r, seen, c, said) == ["notes.txt"]
    n = len(json.loads(next((r / "quests/inbox").glob("*.json")).read_text())["items"])
    assert n == 8
    g = Game(r, Marker(), Script(), speed=300, seed=5, roam_minutes=0)
    seen_page = []
    ts = [threading.Thread(target=g.hero_loop, args=(h,), daemon=True) for h in HEROES] + [
        threading.Thread(target=g.direct, daemon=True)
    ]
    for t in ts:
        t.start()
    t0 = time.time()
    out = r / "tasks/done/to-markdown/notes.md"
    while not out.exists() and time.time() - t0 < 60:
        seen_page.append(json.dumps(g.state()))
        time.sleep(0.005)
    g.stop = True
    g.touch()
    time.sleep(0.3)
    assert out.exists(), list(g.feed)[-5:]
    page = "".join(seen_page)
    assert (
        secret not in page
        and "north wall" not in page
        and "A sealed quest" in page
        and '"scroll": true' in page
        and "notes.txt" not in page
        and "A document is ready as Markdown" in json.dumps(g.state())
    )
    t = out.read_text()
    body = t.split("-->\n\n", 1)[1]
    assert (
        same_words(doc, body.replace(FLAG, ""))
        and "A short summary" not in t
        and t.count(FLAG) == 2
        and f"## {secret} notes" in t
        and "\n\n- " in t
    )
    assert g.brain.asked == n + 3 and "## SECOND TRY" in t  # the two bad ones and the slip were each asked twice
    assert (
        f"{n - 2} of {n} pieces were marked up; 2 stayed plain text" in t
        and FLAG + "\nSUMMARISE ME" in t
        and FLAG + "\nCUT ME OFF" in t
    )
    res = json.loads(next((r / "results").glob("md-notes-*.json")).read_text())
    assert (
        res["source"] == "notes.txt"
        and [i["sure"] for i in res["items"]].count(False) == 2
        and all(i["status"] == "done" for i in res["items"])
    )
    assert (
        (r / "tasks/done/to-markdown/originals/notes.txt").read_text() == doc
        and len(list((r / "quests/done").glob("md-notes-*.json"))) == 1
        and not list((r / "quests/inbox").glob("*.json"))
    )


class Eye:
    """Stands in for the OCR model (pages.Reader): the pages of one made-up PDF and what the model would write for each."""

    def __init__(self, book):
        self.book, self.ok, self.asked, self.ticks = book, True, [], 0

    def texts(self, pdf):
        return [t for t, _ in self.book]

    def free(self):
        return self.ok

    def tick(self):
        self.ticks += 1

    def read(self, pdf, n):
        self.asked.append(n)
        if self.book[n][1] is None:
            raise pages.Unreadable("The OCR model did not answer.")
        return self.book[n][1]


def fresh():
    """A quest that waited takes the prompt as it is when it is handed out; a quest of pages is left alone; and the log says why a page failed its check."""
    import contextlib, io

    r, seen, c, said = home(), {}, Clock(), []
    drop(r, "book.txt", "\n\n".join(f"Paragraph {n}. " + PARA * 20 for n in range(50)))
    assert look(r, seen, c, said) == ["book.txt"]
    qs = waiting(r)
    assert [f.parent.name for f in qs] == ["inbox", ".quests"]
    old = json.loads(qs[1].read_text())
    assert "Keep every word" in old["instruction"]
    mine = r / "tasks/mine/to-markdown.md"
    mine.parent.mkdir()
    mine.write_text(
        (r / "tasks/to-markdown.md")
        .read_text()
        .replace("max_tokens: 1200", "max_tokens: 900")
        .replace("## Instruction\n", "## Instruction\nHeadings in sentence case. ")
    )
    assert task(r)["max_tokens"] == 900 and task(r)["instruction"].startswith("Headings in sentence case.")
    held = lambda: json.loads(qs[1].read_text())
    c.t += 3600
    pickup(r, seen, c, said.append)
    assert held() == old  # still waiting: untouched
    results(
        r,
        qs[0].name,
        [dict(text=x, status="done", result="## " + x, sure=True) for x in json.loads(qs[0].read_text())["items"]],
    )
    qs[0].replace(r / "quests/done" / qs[0].name)
    c.t = time.time() + 60 * REST + 5
    pickup(r, seen, c, said.append)
    got = list((r / "quests/inbox").glob("md-*.json"))
    assert len(got) == 1 and got[0].name == qs[1].name and not list((r / "tasks/working/to-markdown/.quests").iterdir())
    q = check_quest(json.loads(got[0].read_text()))
    assert (
        q["instruction"].startswith("Headings in sentence case.")
        and q["max_tokens"] == 900
        and q["items"] == old["items"]
        and q["join"] == old["join"]
        and any("takes the prompt as it is now" in x for x in said)
    )
    # a quest of pages does not use the instruction: it goes out as it is
    d = scrolls.folders(r)
    got[0].unlink()
    page = dict(old, join=dict(old["join"], ocr=True, first=0, base="md-pages-1", part=1, of=1), items=["Page 1"])
    f = d["held"] / "md-pages-1-1of1.json"
    f.write_text(json.dumps(page))

    class Free:
        def free(s):
            return True

    c.t = time.time() + 7200
    assert (
        scrolls.hand_out(r, d, task(r), c, said.append, lambda: True, Free()) == f.name
        and json.loads((r / "quests/inbox" / f.name).read_text()) == page
    )
    # why a page stayed plain text
    text = "Plot rules\n" + PARA + "\n" + PARA.replace("north", "south") + "\n"
    (d["work"] / "a.pdf").write_bytes(b"%PDF-x")

    class Reader(Free):
        def __init__(s, md):
            s.md = md

        def texts(s, pdf):
            return [text]

        def read(s, pdf, n):
            return s.md

    j = dict(join=dict(source="a.pdf", first=0))
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        a = scrolls.read_page(r, j, 0, Reader("## Plot rules\n\n" + PARA))
        b = scrolls.read_page(r, j, 0, Reader("## " + text))
        e = scrolls.read_page(
            r, j, 0, Reader(text + "\n\nAsk the warden for the key to the pump house, and sign the book.")
        )
    log = out.getvalue().splitlines()
    assert a == (text.strip(), False) and b[1] and e[1] and e[0].startswith(scrolls.EXTRA) and len(log) == 2, (a, log)
    assert (
        log[0].startswith("scrolls: page 1 of a document stays plain text: of ")
        and " the model lost " in log[0]
        and log[1].startswith("scrolls: page 1 of a document has more than its own text")
        and "a.pdf" not in out.getvalue()
        and "north" not in out.getvalue()
    )
    print("  the prompt of the day goes out with a waiting quest; a failed page says why")
    shutil.rmtree(r)


def ocr():
    """A PDF by its pages: the check, the tidy-up, the reader's own wiring, and the whole way with the game."""
    # the check: joined words and a missing page foot pass; a sentence lost, added or made up does not
    t = "Plot rules\nWater comes from the six troughs along the main path. They are filled from the mains bet-\nween March and October.\n$ plot book <tool>/<day>\nAllotment handbook | 3\n"
    good = "## Plot rules\n\nWater comes from the six troughs along the main path. They are filled from the mains between March and October.\n\n$ plot book <tool>/<day>  \n\n---\n\n**Allotment handbook** | **3**\n"
    assert (
        pages.alike(t, good) == (True, 0, 0)
        and pages.alike(t, pages.tidy(good))[0]
        and pages.alike(t, good.replace("troughs", "trouqhs"))[0]
    )
    assert (
        not pages.alike(t, good.replace("They are filled from the mains between March and October.", ""))[0]
        and not pages.alike(t, good + "\nAsk the warden for the key to the pump house.")[0]
    )
    assert (
        not pages.alike(t, good.replace("six troughs", "troughs six along the main"))[0]
        and pages.alike("ﬁve ﬂags", "five flags")[0]
    )
    td = pages.tidy(good)
    assert (
        td.endswith("```\n$ plot book <tool>/<day>\n```")
        and "Allotment handbook" not in td
        and "---" not in td
        and td.startswith("## Plot rules")
    )
    assert (
        pages.tidy("iii\n\n# Contents\n\n1. One...... 1\n2. Two...... 9\n\nxiv")
        == "# Contents\n\n1. One...... 1\n2. Two...... 9"
        and pages.tidy("```\n$ a\n```\n\nText | with a bar") == "```\n$ a\n```\n\nText | with a bar"
    )
    # a block in another place is all there; a link is its words; a word the model finished past the foot of the page is cut back
    assert pages.alike(
        "Ann Gardener\nThe plot book\nA GUIDE FOR NEW TENANTS\n",
        "The plot book\n\nA GUIDE FOR NEW TENANTS\n\nAnn Gardener",
    )[0]
    t3 = "Write to hut@plots.example or see the notice board. " + PARA
    m3 = (
        "Write to [hut@plots.example](mailto:hut@plots.example) or see the [notice board](http://plots.example/board). "
        + PARA
    )
    assert (
        pages.alike(t3, m3)[0]
        and "http" not in pages.tidy(m3)
        and "mailto" not in pages.tidy(m3)
        and pages.tidy("See ![a](b.png)") == "See ![a](b.png)"
    )
    t4 = "Preface\n" + PARA + " Members may also ask about new fea-\nx | Preface\n"
    m4 = "# Preface\n\n" + PARA + " Members may also ask about new features and updates.\n\n---\n\nx | Preface"
    assert (
        not pages.alike(t4, pages.tidy(m4))[0]
        and pages.tidy(m4, t4).endswith("about new fea-")
        and pages.alike(t4, pages.tidy(m4, t4)) == (True, 0, 0)
        and pages.tidy(good, t) == pages.tidy(good)
    )
    assert (
        pages.tidy("Only | 4") == "Only | 4" and pages.tidy("- 12\n- 13") == "- 12\n- 13"
    )  # never the whole page, never a list
    # the reader itself, with a stand-in for the side process and for the model's server
    import http.server

    d = Path(tempfile.mkdtemp())
    side = d / "python"
    side.write_text(
        '#!/bin/sh\nif [ "$7" = text ]; then printf \'["One\\\\r\\\\ntwo", ""]\'; elif [ "$7" != 5 ]; then printf PNG; fi\n'
    )
    side.chmod(0o755)
    got = []

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            b = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            got.append(b)
            long = b["messages"][0]["content"][0]["image_url"]["url"].endswith("UE5H") and len(got) > 1
            out = json.dumps(
                dict(choices=[dict(finish_reason="length" if long else "stop", message=dict(content="# One two"))])
            ).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)

    srv = http.server.HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    rd = pages.Reader(dict(python=str(side), url=f"http://127.0.0.1:{srv.server_port}"))
    pdf = d / "a.pdf"
    pdf.write_bytes(b"%PDF-x")
    assert (
        rd.texts(pdf) == ["One\ntwo", ""]
        and rd.free()
        and rd.read(pdf, 0) == "# One two"
        and got[0]["temperature"] == 0
        and got[0]["messages"][0]["content"][1]["text"] == pages.SETUP["prompt"]
    )
    try:
        rd.read(pdf, 1)
        assert False
    except pages.Unreadable as e:
        assert "too long" in str(e)
    assert rd.read(pdf, 5) == "" and len(got) == 2  # an empty page: the model is not asked
    srv.shutdown()
    rd.tick()
    rd.close()
    for bad in (dict(python="x"), dict(model="m", mmproj="p"), dict(python="x", url="u", colour="red")):
        try:
            pages.Reader(bad)
            assert False, bad
        except SystemExit as e:
            assert "ocr" in str(e)
    try:
        pages.Reader(dict(python=str(d / "none"), url="http://127.0.0.1:1")).texts(pdf)
        assert False
    except pages.Unreadable as e:
        assert "missing" in str(e)
    # the folder: a PDF becomes quests of pages; without a reader it goes the old way, by its text
    r, seen, c, said = home(), {}, Clock(), []
    secret = "ZEBRAWORD"
    P1 = f"{secret} rules\n" + PARA * 3 + "\nGarden book | 1"
    P3 = "Tools\n" + PARA * 2 + "\n$ rake --bed north\nGarden book | 3"
    P4 = "Seeds\n" + PARA * 2
    book = [
        (P1, f"# {secret} rules\n\n" + PARA * 3 + "\n\n---\n\nGarden book | 1"),
        (
            "Winter\n" + PARA * 2,
            "## Winter\n\nThe beds need no water at all in winter, says the model, which is not what the page says.",
        ),
        (P3, "## Tools\n\n" + PARA * 2 + "\n\n$ rake --bed north"),
        (P4, None),
        ("", "A drawing of a wheelbarrow."),
        ("", ""),
        (
            "Shed\n" + PARA * 2,
            "## Shed\n\n" + PARA * 2 + "\n\nLog in  Username  Password  Remember me on this computer",
        ),
    ] + [(f"Extra {n}\n" + PARA, f"## Extra {n}\n\n" + PARA) for n in range(40)]
    eye = Eye(book)
    drop(r, "garden.pdf", b"%PDF-1.4 made up")
    pickup(r, seen, c, said.append, reader=eye)
    c.t += STILL + 1
    eye.ok = False
    assert (
        pickup(r, seen, c, said.append, reader=eye) == ["garden.pdf"]
        and any("47 pages in 2 quests" in x for x in said)
        and not list((r / "quests/inbox").glob("*.json"))
    )  # the card is busy: held
    pickup(r, seen, c, said.append)
    assert not list((r / "quests/inbox").glob("*.json"))  # the setting is gone: held too
    eye.ok = True
    pickup(r, seen, c, said.append, reader=eye)
    qf = next((r / "quests/inbox").glob("*.json"))
    q = check_quest(json.loads(qf.read_text()))
    assert (
        q["items"][:2] == ["Page 1", "Page 2"]
        and len(q["items"]) == 40
        and q["join"]["ocr"]
        and q["join"]["first"] == 0
        and secret not in qf.read_text()
        and q["private"]
    )
    q2 = json.loads(next((r / "tasks/working/to-markdown/.quests").glob("*.json")).read_text())
    assert q2["join"]["first"] == 40 and len(q2["items"]) == 7
    assert (
        scrolls.read_page(r, q, 0, eye) == (pages.tidy(book[0][1]), True)
        and scrolls.read_page(r, q, 1, eye) == (book[1][0], False)
        and scrolls.read_page(r, q, 4, eye)[0].startswith(scrolls.UNCHECKED)
    )
    naps = []
    assert (
        scrolls.read_page(r, q, 3, eye, nap=naps.append) == (P4, False) and eye.asked[-2:] == [3, 3] and naps == [5]
    )  # asked twice, then the page's own text
    assert (
        scrolls.read_page(r, q, 6, eye)[0].startswith(scrolls.EXTRA + "\n## Shed")
        and scrolls.read_page(r, q, 5, eye) == ("", True)
        and scrolls.read_page(r, q, 0, None)[1] is False
    )
    r2, seen2 = home(), {}
    drop(r2, "garden.pdf", b"%PDF-1.4 made up")
    c2 = Clock()
    pickup(r2, seen2, c2, said.append)
    c2.t += STILL + 1
    pickup(r2, seen2, c2, said.append)
    assert (r2 / "tasks/rejected/garden.pdf").exists() and not list(
        (r2 / "quests/inbox").glob("*.json")
    )  # no reader: the text way, and this is no real PDF
    # the whole way with the game: sealed, one .md, the pages in order, the doubtful ones flagged
    eye.asked.clear()
    g = Game(r, Marker(), Script(), speed=300, seed=5, roam_minutes=0)
    g.reader = eye
    seen_page = []
    ts = [threading.Thread(target=g.hero_loop, args=(h,), daemon=True) for h in HEROES] + [
        threading.Thread(target=g.direct, daemon=True)
    ]
    for t in ts:
        t.start()
    t0 = time.time()
    out = r / "tasks/done/to-markdown/garden.md"
    p = r / "tasks/to-markdown.md"
    p.write_text(p.read_text().replace(f"rest_minutes: {REST}", "rest_minutes: 0"))
    while not out.exists() and time.time() - t0 < 90:
        seen_page.append(json.dumps(g.state()))
        pickup(r, seen, time.time, said.append, reader=eye)
        time.sleep(0.005)
    g.stop = True
    g.touch()
    time.sleep(0.3)
    assert out.exists(), (list(g.feed)[-5:], said[-3:])
    page = "".join(seen_page)
    assert (
        secret not in page
        and "north wall" not in page
        and "garden" not in page
        and '"scroll": true' in page
        and "Sealed note 47" not in page
        and "Sealed note 40" in page
    )
    t = out.read_text()
    body = t.split("-->\n\n", 1)[1]
    # the heroes' own model marked up nothing of the document. Should it fail, it says what it saw: how often that
    # model was asked, which pages the reader was not asked for or asked for beyond the 47, the last lines of the feed
    assert not g.brain.asked and sorted(set(eye.asked)) == list(range(47)), (
        g.brain.asked,
        sorted(set(range(47)) ^ set(eye.asked)),
        [f["text"] for f in list(g.feed)[-6:]],
    )
    assert (
        "42 of 47 pages agree" in t
        and "1 have more words than the PDF's text" in t
        and scrolls.EXTRA + "\n## Shed" in body
        and "Remember me on this computer" in body
        and "2 did not and stay as that plain text" in t
        and "1 have no text to compare with" in t
        and "1 are empty" in t
    )
    assert (
        body.startswith(f"# {secret} rules")
        and "Garden book | 1" not in body.split("Winter")[0]
        and scrolls.PAGE_FLAG + "\nWinter\n" in body
        and "says the model" not in body
    )
    assert (
        "```\n$ rake --bed north\n```" in body
        and scrolls.PAGE_FLAG + "\nSeeds\n" in body
        and scrolls.UNCHECKED + "\nA drawing of a wheelbarrow." in body
        and body.rstrip().endswith("## Extra 39\n\n" + PARA)
    )
    assert (
        body.index("## Tools")
        < body.index("Seeds")
        < body.index("wheelbarrow")
        < body.index("## Extra 0")
        < body.index("## Extra 39")
        and (r / "tasks/done/to-markdown/originals/garden.pdf").exists()
    )


T = {"cut": cutting, "words": words, "folder": folder, "long": long, "play": play, "ocr": ocr, "fresh": fresh}
for n in sys.argv[1:] or T:
    T[n]()
    print(n, "ok")
