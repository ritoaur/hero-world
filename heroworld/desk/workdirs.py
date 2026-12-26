"""Work directories, as the Desk shows and changes them: the folders you fill, the prompt each one is worked with, the links that belong
to it, and its documents on their way through. Also the heroes' own prompts.

    tasks/<name>.md            a prompt that came with the code
    tasks/mine/<name>.md       yours: what the Desk saves. It goes before the one above, and no update of the code touches it
    tasks/mine/.history/       the versions before each save, the last 20 of a name
    tasks/mine/heroes.json     what you changed of the heroes' own prompts (mind.py has the rest)
    tasks/in|working|done/<name>/, tasks/rejected/, tasks/waiting/    the documents (scrolls.py moves them; here they are listed)

A prompt file has lines of `key: value` between two `---` lines, then parts under `## Instruction`, `## Boxes`, `## Samples`, `## Sources`
and `## Notes`. The game reads the lines at the top and the Instruction (scrolls.task). Sources are links you keep with the directory:
web addresses, or `kb: name` for a knowledge base on this Desk. Nothing opens a link by itself."""

import json, os, re, time, urllib.parse
from pathlib import Path

from heroworld.desk import scrolls
from heroworld.desk.desk import Bad

NAME = re.compile(r"[a-z][a-z0-9]{0,19}(?:-[a-z0-9]{1,20}){0,3}")
PARTS = ("Instruction", "Boxes", "Samples", "Sources", "Notes")
NUMBERS = dict(
    max_tokens=(50, 2000), rest_minutes=(0, 1440), max_mb=(1, 200), max_words=(1, 400)
)  # what a number at the top may be
YESNO = ("same_words", "one_line", "copied")
KEPT = 20  # versions of one prompt in the history
LINKS = 20  # links a directory may have
RUNS = (scrolls.NAME,)  # the directories the game works on today; any other is kept, and waits for its loader
HERO_TEXTS = dict(
    quest=("SYS", "On a quest in the castle"), roam=("ROAM", "Out in the world"), fight=("FIGHT", "In a fight")
)
FIELDS = dict(h="A", o="B", c="c", sites="x")  # what a hero's prompt may have in braces


def parse(text):
    """A prompt file as a dict: `head` (the lines at the top, in order) and one text per part."""
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    head = dict(re.findall(r"(?m)^(\w+):[ \t]*(.*?)[ \t]*$", m[1])) if m else {}
    out = dict(head=head)
    for p in PARTS:
        s = re.search(rf"(?ms)^## {p}[ \t]*\n(.*?)(?=^## |\Z)", text)
        out[p.lower()] = s[1].strip() if s else ""
    return out


def lines(text):
    return [x for x in (re.sub(r"^[-*]\s+", "", l.strip()) for l in text.splitlines()) if x]


def link(text):
    """One line of Sources, checked: a web address, or `kb: name`. Returns (kind, value) or raises Bad."""
    t = text.strip()
    if t.lower().startswith("kb:"):
        name = re.sub(r"\s+", " ", t[3:]).strip()
        if not name or len(name) > 120:
            raise Bad("After kb: comes the name of a knowledge base, 120 characters at most.")
        return "kb", name
    if len(t) > 300 or re.search(r"[\x00-\x20<>\"`\\]", t):
        raise Bad(f"That link cannot be used: {t[:80]}")
    u = urllib.parse.urlsplit(t)
    if u.scheme not in ("http", "https") or not u.hostname:
        raise Bad(
            f"A link starts with http:// or https://, or is kb: and the name of a knowledge base. This is neither: {t[:80]}"
        )
    if u.username or u.password:
        raise Bad("A link with a name or password in it is not kept. Leave them out.")
    return "web", t


def render(f):
    """The text of a prompt file from checked fields (see `checked`)."""
    out = ["---"] + [f"{k}: {v}" for k, v in f["head"].items()] + ["---"]
    if f["instruction"]:
        out += ["## Instruction", f["instruction"], ""]
    for part in ("boxes", "samples", "sources"):
        if f[part]:
            out += ["## " + part.capitalize(), *("- " + x for x in f[part]), ""]
    if f["notes"]:
        out += ["## Notes", f["notes"], ""]
    return "\n".join(out).rstrip("\n") + "\n"


def one_line(v, most, what):
    v = re.sub(r"\s+", " ", str(v or "")).strip()
    if len(v) > most:
        raise Bad(f"{what}: {most} characters at most.")
    return v


def block(v, most, what):
    v = str(v or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    if len(v) > most:
        raise Bad(f"{what}: {most:,} characters at most.")
    if re.search(r"(?m)^(## |---[ \t]*$)", v):
        raise Bad(f"{what}: a line cannot start with ## or be only ---. Those mark the parts of the file.")
    return v


def checked(b, old=None):
    """What the Desk sent, made into the fields of a prompt file. `old` is the parsed file it replaces, whose kind and unknown lines stay."""
    old = old or dict(head={})
    was = old["head"]
    head = {}
    head["title"] = one_line(b.get("title"), 120, "Title")
    if not head["title"]:
        raise Bad("Give it a title.")
    kind = was.get("kind") or str(b.get("kind") or "")
    if kind not in ("write", "sort"):
        raise Bad("A directory either writes something for each item or sorts items into boxes.")
    head["kind"] = kind
    head["use"] = "off" if b.get("off") else ("real" if was.get("use", "real") == "off" else was.get("use", "real"))
    for k in was:
        if k not in head and k not in NUMBERS and k not in YESNO:
            head[k] = was[k]  # lines this page does not know stay as they were
    for k, (lo, hi) in NUMBERS.items():
        v = b.get(k, was.get(k))
        if v in (None, ""):
            continue
        try:
            n = int(v)
        except (TypeError, ValueError):
            raise Bad(f"{k}: a whole number from {lo} to {hi}.")
        if not lo <= n <= hi:
            raise Bad(f"{k}: from {lo} to {hi}.")
        head[k] = str(n)
    for k in YESNO:
        v = b.get(k, was.get(k))
        if v not in (None, ""):
            head[k] = "yes" if v in (True, "yes") else "no"
    f = dict(
        head=head,
        instruction=block(b.get("instruction"), 4000, "Instruction"),
        notes=block(b.get("notes"), 4000, "Notes"),
    )
    f["boxes"] = [one_line(x, 200, "A box") for x in lines(block(b.get("boxes"), 2000, "Boxes"))]
    f["samples"] = [one_line(x, 400, "A sample") for x in lines(block(b.get("samples"), 8000, "Samples"))][:40]
    if kind == "write" and not f["instruction"]:
        raise Bad("Write the instruction: what should be made of each item?")
    if kind == "sort":
        if not 2 <= len(f["boxes"]) <= 8 or any(":" not in x[1:] for x in f["boxes"]):
            raise Bad("Sorting needs 2 to 8 boxes, one per line, each as name: what belongs in it.")
    else:
        f["boxes"] = []
    src = lines(block(b.get("sources"), 8000, "Links"))
    if len(src) > LINKS:
        raise Bad(f"{LINKS} links at most.")
    f["sources"] = list(dict.fromkeys("kb: " + v if k == "kb" else v for k, v in map(link, src)))
    return f


class Work:
    def __init__(self, root, desk=None, log=lambda *a: print(*a, flush=True)):
        self.root = Path(root)
        self.desk = desk
        self.log = log
        self.mine = self.root / "tasks" / "mine"

    # --- the prompts ---------------------------------------------------------------------------
    def names(self):
        t = self.root / "tasks"
        found = {
            p.stem
            for d in (t, self.mine)
            if d.is_dir()
            for p in d.glob("*.md")
            if NAME.fullmatch(p.stem) and p.is_file() and not p.is_symlink()
        }
        return sorted(found, key=lambda n: (n not in RUNS, n))

    def name(self, n):
        n = str(n)
        if not NAME.fullmatch(n):
            raise Bad(
                "A directory's name: small letters, digits and hyphens, starting with a letter, such as sort-notes."
            )
        return n

    def read(self, n):
        f = scrolls.prompt_file(self.root, n)
        try:
            return parse(f.read_text())
        except (OSError, UnicodeDecodeError):
            return None

    def save(self, b):
        """Writes yours of this prompt; the version before goes to the history. A new name makes a new directory."""
        n = self.name(b.get("name"))
        new = bool(b.get("new"))
        old = self.read(n)
        if new and old:
            raise Bad(f"There is a directory called {n} already.")
        if not new and not old:
            raise Bad("That directory is not here any more.")
        if new and len(self.names()) >= 60:
            raise Bad("That is a lot of directories. Remove one you do not use first.")
        text = render(checked(b, old))
        self.mine.mkdir(parents=True, exist_ok=True)
        f = self.mine / (n + ".md")
        if f.is_file():
            h = self.mine / ".history"
            h.mkdir(exist_ok=True)
            f.replace(h / f"{n}-{time.strftime('%Y%m%d-%H%M%S')}-{time.time_ns() // 1000 % 1000000:06d}.md")
            for x in sorted(h.glob(n + "-2*.md"))[:-KEPT]:
                x.unlink()
        t = f.with_name("." + f.name + ".tmp")
        t.write_text(text)
        t.replace(f)
        self.folders(n)
        self.log(f"desk: the prompt of {n} was saved")
        return dict(name=n)

    def reset(self, b):
        """Yours is put away (into the history), so the one that came with the code is used again."""
        n = self.name(b.get("name"))
        f = self.mine / (n + ".md")
        if not (self.root / "tasks" / (n + ".md")).is_file():
            raise Bad("Nothing came with the code for this directory, so there is nothing to go back to.")
        if f.is_file():
            h = self.mine / ".history"
            h.mkdir(exist_ok=True)
            f.replace(h / f"{n}-{time.strftime('%Y%m%d-%H%M%S')}-back.md")
            self.log(f"desk: {n} uses the prompt that came with the code again")

    def folders(self, n):
        t = self.root / "tasks"
        d = dict(
            src=t / "in" / n, work=t / "working" / n, done=t / "done" / n, bad=t / "rejected", parked=t / "waiting"
        )
        for p in d.values():
            p.mkdir(parents=True, exist_ok=True)
        return d

    # --- the documents -------------------------------------------------------------------------
    @staticmethod
    def files(d, skip=()):
        out = []
        for p in sorted(d.iterdir(), key=lambda p: p.name.lower()) if d.is_dir() else ():
            if p.name.startswith(".") or p.is_symlink() or not p.is_file() or p.name in skip:
                continue
            s = p.stat()
            out.append(dict(name=p.name, size=s.st_size, at=int(s.st_mtime)))
        return out

    def progress(self, n, name):
        """How far a document being worked on is: its parts, by the names of its quest files alone."""
        slug = "md-" + (re.sub(r"[^a-z0-9]+", "-", Path(name).stem.lower()).strip("-")[:40] or "document") + "-"
        of = lambda fs: {
            (m[1], int(m[2]), int(m[3]))
            for f in fs
            if (m := re.fullmatch(re.escape(slug) + r"([0-9a-f]{8})-(\d+)of(\d+)\.json", f.name))
        }
        held, out, done = (
            of((self.root / p).glob(slug + "*.json")) for p in (f"tasks/working/{n}/.quests", "quests/inbox", "results")
        )
        ids = {i for i, _, _ in held | out | done}
        if len(ids) != 1:
            return None  # none yet, or two documents with one name: say nothing rather than something wrong
        parts = max(o for _, _, o in held | out | done)
        return dict(of=parts, done=len({k for _, k, _ in done} - {k for _, k, _ in held | out}), now=bool(out))

    def one(self, n, bases=()):
        p = self.read(n)
        if not p:
            return None
        d = self.folders(n)
        h = p["head"]
        mine = (self.mine / (n + ".md")).is_file()
        came = (self.root / "tasks" / (n + ".md")).is_file()
        src = []
        for x in lines(p["sources"]):
            try:
                k, v = link(x)
            except Bad:
                continue
            src.append(
                dict(
                    kind=k,
                    text=v,
                    base=next((i for i, t in bases if t.lower() == v.lower()), None) if k == "kb" else None,
                )
            )
        working = [dict(f, **(self.progress(n, f["name"]) or {})) for f in self.files(d["work"])]
        done = self.files(d["done"])
        orig = {Path(f["name"]).stem for f in self.files(d["done"] / "originals")}
        for f in done:
            f["redo"] = Path(f["name"]).stem in orig or re.sub(r"-\d+$", "", Path(f["name"]).stem) in orig
        return dict(
            name=n,
            title=h.get("title") or n,
            kind=h.get("kind", "write"),
            off=h.get("use") == "off",
            runs=n in RUNS,
            mine=mine,
            came=came,
            documents=bool(h.get("join")),
            numbers={k: h.get(k, "") for k in NUMBERS},
            yesno={k: h.get(k, "") for k in YESNO},
            instruction=p["instruction"],
            boxes=lines(p["boxes"]),
            samples=lines(p["samples"]),
            notes=p["notes"],
            sources=src,
            waiting=self.files(d["src"]),
            working=working,
            done=done[-200:],
            held=len(list((d["work"] / ".quests").glob("*.json"))) if (d["work"] / ".quests").is_dir() else 0,
        )

    def overview(self):
        bases = (
            [(i["id"], i["title"]) for i in self.desk.q("select id, title from items where kind='kb'")]
            if self.desk
            else []
        )
        t = self.root / "tasks"
        bad = []
        for f in self.files(t / "rejected"):
            if f["name"].endswith(".why.txt"):
                continue
            try:
                f["why"] = (t / "rejected" / (f["name"] + ".why.txt")).read_text()[:400].strip()
            except OSError:
                f["why"] = ""
            bad.append(f)
        return dict(
            dirs=[x for x in (self.one(n, bases) for n in self.names()) if x],
            rejected=bad[-100:],
            parked=self.files(t / "waiting")[:500],
        )

    def pick(self, folder, name):
        """The file of that name lying in `folder`, found by listing it: a name is never made into a path."""
        f = (
            next(
                (
                    p
                    for p in folder.iterdir()
                    if p.name == str(name) and p.is_file() and not p.is_symlink() and not p.name.startswith(".")
                ),
                None,
            )
            if folder.is_dir()
            else None
        )
        if not f:
            raise Bad("That file is not there any more.")
        return f

    def drop(self, n, name, stream, size):
        """A file from the browser into the directory's in folder, read piece by piece. It is taken in like any file you put there."""
        n = self.name(n)
        p = self.read(n)
        if not p:
            raise Bad("That directory is not here any more.")
        most = int(p["head"].get("max_mb") or scrolls.MAX_MB) << 20
        if size > most:
            raise Bad(
                f"That file is over {most >> 20} MB, the most this directory takes. Raise it in the directory's settings."
            )
        name = (
            re.sub(r"[\x00-\x1f:]+", " ", re.split(r"[/\\]", str(name))[-1]).strip().lstrip(". ")[:120].strip()
            or "file.txt"
        )
        d = self.folders(n)["src"]
        t = d / f".{time.time_ns()}.upload"  # the name: its last part only, and never a hidden file
        try:
            with open(t, "wb") as o:
                left = size
                while left > 0:
                    b = stream.read(min(left, 1 << 18))
                    if not b:
                        raise Bad("The upload was cut off.")
                    o.write(b)
                    left -= len(b)
            to = scrolls.free(d, name)
            t.replace(to)
        finally:
            t.unlink(missing_ok=True)
        self.log(f"desk: a file was dropped into {n}")
        return dict(name=to.name)

    def move(self, b):
        """park: out of a directory's in folder into tasks/waiting. send: from tasks/waiting or tasks/rejected into a directory's in folder."""
        n = self.name(b.get("dir"))
        d = self.folders(n)
        how = b.get("how")
        if how == "park":
            f = self.pick(d["src"], b.get("file"))
            f.replace(scrolls.free(d["parked"], f.name))
        elif how in ("send", "again"):
            f = self.pick(d["parked"] if how == "send" else d["bad"], b.get("file"))
            f.replace(scrolls.free(d["src"], f.name))
            if how == "again":
                (d["bad"] / (f.name + ".why.txt")).unlink(missing_ok=True)
        else:
            raise Bad("That cannot be done with a file.")

    def redo(self, b, working=False):
        """Has a document done again: one that is being worked on, or the one a finished .md was made from."""
        n = self.name(b.get("dir"))
        d = self.folders(n)
        if n != scrolls.NAME:
            raise Bad("Only documents into Markdown can be done again.")
        if working:
            return dict(to=scrolls.redo(self.root, self.pick(d["work"], b.get("file")), log=self.log))
        md = self.pick(d["done"], b.get("file"))
        stem = md.stem
        src = next(
            (
                p
                for s in (stem, re.sub(r"-\d+$", "", stem))
                for p in sorted((d["done"] / "originals").glob("*"))
                if p.stem == s and p.is_file() and not p.is_symlink()
            ),
            None,
        )
        if not src:
            raise Bad("The document this was made from is not in the originals folder any more.")
        return dict(to=scrolls.redo(self.root, src, log=self.log))

    def done_file(self, n, name):
        return self.pick(self.folders(self.name(n))["done"], name)

    # --- the heroes' own prompts ---------------------------------------------------------------
    def heroes(self):
        from heroworld import mind

        if not hasattr(self, "came"):
            self.came = dict(chars=dict(mind.CHAR), **{k: getattr(mind, v[0]) for k, v in HERO_TEXTS.items()})
        try:
            mine = json.loads((self.mine / "heroes.json").read_text())
        except (OSError, ValueError):
            mine = {}
        return mind, mine if isinstance(mine, dict) else {}

    def heroes_apply(self):
        """Puts what you changed in place of what mind.py came with. Called at start and after each save."""
        mind, mine = self.heroes()
        for h, c in self.came["chars"].items():
            mind.CHAR[h] = mine.get("chars", {}).get(h) or c
        for k, (var, _) in HERO_TEXTS.items():
            setattr(mind, var, mine.get(k) or self.came[k])

    def heroes_view(self):
        mind, mine = self.heroes()
        return dict(
            chars=[dict(name=h, text=mind.CHAR[h], came=c) for h, c in self.came["chars"].items()],
            texts=[
                dict(key=k, title=t, text=getattr(mind, var), came=self.came[k]) for k, (var, t) in HERO_TEXTS.items()
            ],
        )

    def heroes_save(self, b):
        self.heroes()
        out = dict(chars={})
        for h, c in self.came["chars"].items():
            v = one_line((b.get("chars") or {}).get(h), 200, h)
            if re.search(r"[{}]", v):
                raise Bad(f"{h}: no braces in a character.")
            if v and v != c:
                out["chars"][h] = v
        for k, (_, title) in HERO_TEXTS.items():
            v = str(b.get(k) or "").replace("\r\n", "\n").strip()
            if len(v) > 3000:
                raise Bad(f"{title}: 3,000 characters at most.")
            if not v or v == self.came[k]:
                continue
            try:
                v.format(**FIELDS)
            except (KeyError, IndexError, ValueError, AttributeError):
                raise Bad(
                    f"{title}: only {{h}} (the hero), {{o}} (the partner), {{c}} (the character) and {{sites}} can stand in braces, and each brace needs its partner."
                )
            if "{h}" not in v:
                raise Bad(f"{title}: it has to say who the hero is, with {{h}}.")
            out[k] = v
        self.mine.mkdir(parents=True, exist_ok=True)
        f = self.mine / "heroes.json"
        if f.is_file():
            h = self.mine / ".history"
            h.mkdir(exist_ok=True)
            f.replace(h / f"heroes-{time.strftime('%Y%m%d-%H%M%S')}.json")
        t = f.with_name(".heroes.tmp")
        t.write_text(json.dumps(out, indent=1, ensure_ascii=False))
        os.chmod(t, 0o600)
        t.replace(f)
        self.heroes_apply()
        self.log("desk: the heroes' prompts were saved")
