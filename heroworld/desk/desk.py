"""The Desk: what the user gives the heroes to do and read, and what comes of it. Storage and work steps; no web code (deskweb.py).

items   task (played as a quest), research (a question put to knowledge bases, arXiv, your datasets, the chat model), kb (a knowledge base),
        study (a topic worked through as many questions, each written up as a chapter in Markdown, and at the end an agent file)
docs    a knowledge base's documents, or what was found for a question (ref: the arXiv id, or "dataset:<name>"), kept as plain text in pieces ("chunks") a hero can read at one sitting
jobs    the reading work, one step each: plan (search words for a question), lookup (finds papers; at the world computer, papers.py), read (one piece -> notes), combine (notes -> summary/report);
        data (finds passages in the datasets, data_sets.py) and ask (puts the question to the chat model, elder.py), both at the computer too;
        for a study: outline (the topic -> its questions), chapter (one answered question -> a .md file), agent (the chapters -> the agent file)
said    what the chat model answered. It is an opinion without sources: shown on the Desk only, never made into notes or facts, sent nowhere
talks   when the chat model was asked, for the daily limit, and which chat on the chat page must be deleted again
notes   a claim and the exact words it rests on. A note whose quote is not in the text is dropped by code, never shown.

Notes and the shared context store (a service of your own, "store" in config.json; without one they simply stay here): every note goes there as a message of source "hero-world" with embed=false, which
its /search finds but its /context (what other models are given) does not. Only a note the user keeps becomes a fact, which is
given to other models. Notes of private items go nowhere unless kept. Text that is read never reaches the game's decisions."""

import hashlib, html.parser, io, json, os, re, shutil, sqlite3, subprocess, sys, tarfile, threading, time, urllib.request, zipfile
from pathlib import Path

PIECE, MAX_FILE, MAX_TEXT, FULL_REPORT = 9000, 20_000_000, 3_000_000, 40
PAPERS, DEEPER = 5, 5  # papers for one question; pieces read beyond each paper's first
STUDY = (3, 12, 40)  # questions of a study: fewest, as delivered, most
PDF_PYTHON = (
    sys.executable
)  # a Python that has pypdf ("pdf_python" in config.json); used as a separate, limited process
SCHEMA = """
create table if not exists items(id integer primary key autoincrement, kind text, title text, body text, prio text, private int, created real, done real, result text);
create table if not exists docs(id integer primary key autoincrement, item int, name text, chars int, sha text, created real, summary text, ref text);
create table if not exists chunks(id integer primary key autoincrement, doc int, n int, text text);
create virtual table if not exists cfts using fts5(text, tokenize='porter unicode61');
create table if not exists jobs(id integer primary key autoincrement, item int, doc int, chunk int, kind text, state text, tries int default 0, dropped int default 0, err text);
create table if not exists notes(id integer primary key autoincrement, item int, doc int, chunk int, who text, claim text, quote text, state text default 'new', at real,
  rev int default 0, dirty int default 1, msg int default 0, fact int);
create table if not exists gone(cid text primary key);
create table if not exists said(item integer primary key, text text, model text, at real);
create table if not exists talks(id integer primary key autoincrement, cid text, at real, clean int);
create index if not exists j on jobs(item, state); create index if not exists n on notes(item); create index if not exists c on chunks(doc);
"""
WORLD = (
    "*.json",
    "*.jsonl",
    "worlds/*/*",
    "sites.md",
    "hooks.py",
    "quests/*/*",
    "results/*",
    "tasks/mine/*",
    "tasks/mine/.history/*",
)  # what a backup keeps of the game's own folder, your settings among it
LOOK = "('lookup','data','ask')"  # steps done at the world computer
norm = lambda s: "".join(c for c in s.casefold() if c.isalnum())


class Bad(ValueError):
    """Something the user can put right; the message is shown to them."""


class TooLong(Exception):
    """The piece does not fit the model."""


class Away(Exception):
    """A helper elsewhere cannot take the step now. The step goes back on the pile and counts as no try."""


def refs(text, ok=None):
    """Numbers in brackets that name nothing are taken out, with the space before them. Without `ok`: all of them."""

    def f(m):
        keep = "".join(f"[{x}]" for x in re.findall(r"\d+", m[2]) if ok and ok(int(x)))
        return (m[1] if keep else "") + keep

    return re.sub(r"([ \t]*)\[(\d+(?:\s*,\s*\d+)*)\]", f, text).strip()


COMMON = set(
    "about also among been does from general have into more most over such than that their them these this those what when where which with within".split()
)


def anchored(question, topic):
    """A question that does not name the study's field gets it added. "Which trends reshape measurement?" alone is looked up
    in every field there is, and the answer then tells of some other one."""
    head = " ".join(re.split(r"[:;(.]", topic, maxsplit=1)[0].split())
    words = lambda s: {w[:5] for w in re.findall(r"[a-z]{4,}", s.lower()) if w not in COMMON}
    key = words(head) or words(topic)
    if not key or key & words(question):
        return question
    return f"{question.rstrip(' ?.!')}, in {head[:80]}?"


def slug(s, most=50):
    return "-".join(re.findall(r"[a-z0-9]+", s.lower()))[:most].strip("-") or "untitled"


def split(text):
    """Pieces of up to PIECE characters, cut at paragraph, line, sentence or word ends."""
    out = []
    while text:
        if len(text) <= PIECE:
            cut = len(text)
        else:
            cut = next(
                (i + len(s) for s in ("\n\n", "\n", ". ", " ") if (i := text.rfind(s, PIECE // 2, PIECE)) > 0), PIECE
            )
        if text[:cut].strip():
            out.append(text[:cut].strip())
        text = text[cut:]
    return out


class Strip(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.out, self.skip = [], 0

    def handle_starttag(self, t, a):
        if t in ("script", "style", "noscript"):
            self.skip += 1
        elif t in ("p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "section"):
            self.out.append("\n")

    def handle_endtag(self, t):
        if t in ("script", "style", "noscript"):
            self.skip = max(0, self.skip - 1)

    def handle_data(self, d):
        if not self.skip:
            self.out.append(d)


PDF = """import resource, sys
room, cpu = int(sys.argv[1]), int(sys.argv[2])
resource.setrlimit(resource.RLIMIT_AS, (room << 30, room << 30)); resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu))
import io, pypdf
r = pypdf.PdfReader(io.BytesIO(sys.stdin.buffer.read())); n = 0
for p in r.pages:
    t = p.extract_text() or ""; n += len(t); sys.stdout.buffer.write(t.encode("utf-8", "ignore") + b"\\n\\n")
    if n > 4_000_000: break
"""


def extract(name, data, most=MAX_FILE, room=2, cpu=90):
    """Plain text of an uploaded file. Raises Bad with a reason in plain words. `most`: bytes a file may have; `room` and `cpu`: GB of memory and
    seconds of work the reading of a PDF may take."""
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if len(data) > most:
        raise Bad(f"That file is over {most >> 20} MB.")
    if ext == "pdf" or data[:5] == b"%PDF-":
        try:
            r = subprocess.run(
                [PDF_PYTHON, "-I", "-c", PDF, str(room), str(cpu)], input=data, capture_output=True, timeout=cpu + 30
            )
        except FileNotFoundError:
            raise Bad("PDFs cannot be read right now: the Python set for them is missing.")
        except subprocess.TimeoutExpired:
            raise Bad("That PDF took too long to read.")
        if b"No module named" in r.stderr:
            raise Bad("PDFs cannot be read yet: the Python package pypdf is missing on the server.")
        if r.returncode in (-24, -9) or b"MemoryError" in r.stderr:
            raise Bad("That PDF is too heavy to read: it needs more time or memory than is allowed for one file.")
        if r.returncode:
            raise Bad("That PDF could not be read. It may be damaged or locked with a password.")
        text = re.sub(r"(\w)-\n(\w)", r"\1\2", r.stdout.decode("utf-8", "ignore"))
        if len(text.strip()) < 40:
            raise Bad("That PDF has no text in it. It is probably a scan, made of pictures.")
    elif ext == "docx":
        try:
            z = zipfile.ZipFile(io.BytesIO(data))
            i = z.getinfo("word/document.xml")
            if i.file_size > 60_000_000:
                raise Bad("That Word file is too large.")
            x = z.read(i).decode("utf-8", "ignore")
        except (zipfile.BadZipFile, KeyError):
            raise Bad("That Word file could not be read.")
        text = html.unescape(
            re.sub(r"<[^<>]+>", "", re.sub(r"</w:p>|<w:br[^<>]*>", "\n", re.sub(r"<w:tab/>", "\t", x)))
        )
    elif ext in (
        "txt",
        "md",
        "markdown",
        "csv",
        "tsv",
        "json",
        "log",
        "html",
        "htm",
        "rst",
        "tex",
        "xml",
        "yaml",
        "yml",
        "py",
        "js",
        "c",
        "h",
        "cpp",
        "rs",
        "go",
        "sh",
        "",
    ):
        if b"\0" in data[:4000] and data[:2] not in (b"\xff\xfe", b"\xfe\xff"):
            raise Bad("That does not look like a text file.")
        text = data.decode("utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8", "replace").lstrip("\ufeff")
        if ext in ("html", "htm"):
            s = Strip()
            s.feed(text)
            text = "".join(s.out)
    else:
        raise Bad(f"Files of type .{ext} cannot be read. Text, Markdown, HTML, CSV, Word (.docx) and PDF work.")
    # line by line, not with a pattern: a pattern for "blanks before a line's end" takes hours on a long run of blanks
    lines = (line.rstrip(" \t") for line in text.replace("\r\n", "\n").replace("\0", "").split("\n"))
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
    if not text:
        raise Bad("There is no text in that.")
    if len(text) > MAX_TEXT:
        raise Bad("That is over 3 million characters. Split it into smaller files.")
    return text


class Desk:
    model = ""  # what the notes name as their writer; app.py sets it from "mind": {"name": ...}

    def __init__(self, folder, root, store="", backup=None, papers=None, data=None, elder=None, a_day=5):
        self.dir, self.root, self.url, self.backup_dir, self.papers, self.data, self.elder, self.a_day = (
            Path(folder),
            Path(root),
            store,
            backup,
            papers,
            data,
            elder,
            a_day,
        )
        self.dir.mkdir(parents=True, exist_ok=True)
        os.chmod(self.dir, 0o700)
        self.lock = threading.RLock()
        self.db = sqlite3.connect(self.dir / "desk.db", check_same_thread=False, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("pragma journal_mode=wal; pragma synchronous=normal;" + SCHEMA)
        os.chmod(self.dir / "desk.db", 0o600)
        if "ref" not in [r["name"] for r in self.db.execute("pragma table_info(docs)")]:
            self.db.execute("alter table docs add column ref text")  # made before papers existed
        self.db.execute("update jobs set state='todo' where state='doing'")  # a restart in the middle of a piece
        self.stop, self.changed, self.trouble = False, lambda: None, ""
        if elder:
            elder.need = lambda: bool(
                self.asks_left()
                and self.q(
                    "select 1 from jobs j join items i on i.id=j.item where j.kind='ask' and j.state='todo' and i.prio<>'hold' limit 1"
                )
            )
            elder.changed = self.refresh
        self.refresh()

    def asks_left(self):
        return max(0, self.a_day - self.q("select count(*) n from talks where at>?", time.time() - 86400)[0]["n"])

    def can_ask(self):
        return bool(self.elder and not self.elder.why and self.asks_left())

    def q(self, sql, *a):
        with self.lock:
            return [dict(r) for r in self.db.execute(sql, a).fetchall()]

    def refresh(self):
        """Counts the game looks at all the time, and what the open watch page may show."""
        ok = f"(j.kind<>'ask' or j.state='doing' or {int(self.can_ask())})"  # a question that must wait for the chat model keeps nobody busy
        c = {
            r["prio"]: r["n"]
            for r in self.q(
                f"select i.prio, count(*) n from jobs j join items i on i.id=j.item where j.state in ('todo','doing') and {ok} group by 1"
            )
        }
        self.n_now, self.n_free = c.get("now", 0), c.get("free", 0)
        k = {
            (r["prio"], r["state"]): r["n"]
            for r in self.q(
                f"select i.prio, j.state, count(*) n from jobs j join items i on i.id=j.item where j.state in ('todo','doing') and j.kind in {LOOK} and {ok} and i.prio<>'hold' group by 1,2"
            )
        }
        self.n_look_now = k.get(("now", "todo"), 0)
        self.n_look = self.n_look_now + k.get(("free", "todo"), 0)
        self.n_read = self.n_now + self.n_free - sum(k.values())  # looking up needs the computer; reading only a fire
        r = self.q(f"""select i.id, i.kind, i.title, i.private, i.prio, count(*) n, sum(j.kind in {LOOK}) look from jobs j join items i on i.id=j.item where j.state in ('todo','doing') and {ok} and i.prio<>'hold'
                      group by i.id order by i.prio='now' desc, i.id limit 4""")
        n = self.q(
            "select n.who, n.claim, d.name from notes n join items i on i.id=n.item join docs d on d.id=n.doc where i.private=0 and n.state<>'bin' order by n.id desc limit 4"
        )
        self.public = dict(
            left=self.n_now + self.n_free,
            now=self.n_now,
            reading=[
                dict(
                    title=("A sealed book" if x["kind"] == "kb" else "A sealed question")
                    if x["private"]
                    else x["title"],
                    left=x["n"],
                    look=x["look"] > 0,
                    now=x["prio"] == "now",
                )
                for x in r
            ],
            notes=[dict(who=x["who"], text=x["claim"], doc=x["name"]) for x in n],
        )
        self.changed()

    # --- what the user does ------------------------------------------------------------------
    def add(self, b):
        kind, title, prio = b.get("kind"), " ".join(str(b.get("title") or "").split())[:120], b.get("prio", "free")
        if kind not in ("task", "research", "kb", "study"):
            raise Bad("Unknown kind of item.")
        if prio not in ("now", "free", "hold"):
            raise Bad("Unknown priority.")
        if not title:
            raise Bad(dict(research="Write the question.", study="Write the topic.").get(kind, "Give it a title."))
        body = {}
        if kind == "task":
            from heroworld.game.world import check_quest

            body = {k: b[k] for k in ("boxes", "instruction", "items") if k in b}
            body.update(title=title, kind=b.get("how"), private=bool(b.get("private")))
            try:
                check_quest(body)
            except ValueError as e:
                raise Bad(f"The task is not complete: {e}.")
        if kind in ("research", "study"):
            title = " ".join(str(b.get("title")).split())[:400]
            have = {r["id"] for r in self.q("select id from items where kind='kb'")}
            try:
                kbs = [int(k) for k in b.get("kbs") or []]
            except (TypeError, ValueError):
                raise Bad("Unknown knowledge base.")
            if not set(kbs) <= have:
                raise Bad("Unknown knowledge base.")
            body = dict(kbs=kbs, arxiv=bool(b.get("arxiv")), data=bool(b.get("data")), elder=bool(b.get("elder")))
            if kind == "study":  # the chat model is not asked for each of its questions: its few asks a day are yours
                body["elder"] = False
            if body["arxiv"] and not self.papers:
                raise Bad("The world computer is not set up, so arXiv cannot be searched.")
            if body["data"] and not self.data:
                raise Bad("The datasets are not set up.")
            if body["elder"] and not self.elder:
                raise Bad("The chat model is not set up.")
            if not any(body.values()):
                raise Bad(
                    "Choose where to look: a knowledge base, arXiv or your datasets."
                    if kind == "study"
                    else "Choose where to look: a knowledge base, arXiv, your datasets or your chat model."
                )
            if kind == "study":
                try:
                    n = int(b.get("questions") or STUDY[1])
                except (TypeError, ValueError):
                    raise Bad("The number of questions is not a number.")
                if not STUDY[0] <= n <= STUDY[2]:
                    raise Bad(f"A study has {STUDY[0]} to {STUDY[2]} questions.")
                body.update(n=n, questions=[], chapters={})
            if kbs and self.q(f"select 1 from items where private=1 and id in ({','.join(map(str, kbs))})"):
                b = dict(b, private=True)  # what comes from a private shelf stays private
        if kind == "kb":
            body = dict(about=str(b.get("about") or "")[:400])
        with self.lock:
            i = self._item(kind, title, body, prio, bool(b.get("private")))
        if kind == "task" and prio == "now":
            self.hand_over(i)
        self.refresh()
        return i

    def _item(self, kind, title, body, prio, private):
        """A new item and its first steps. Call it holding the lock."""
        i = self.db.execute(
            "insert into items(kind,title,body,prio,private,created) values(?,?,?,?,?,?)",
            (kind, title, json.dumps(body), prio, int(private), time.time()),
        ).lastrowid
        for k in (
            ["outline"]
            if kind == "study"
            else ["plan"] * bool(body.get("kbs"))
            + ["lookup"] * bool(body.get("arxiv"))
            + ["data"] * bool(body.get("data"))
            + ["ask"] * bool(body.get("elder"))
        ):
            self.db.execute("insert into jobs(item,kind,state) values(?,?,'todo')", (i, k))
        return i

    def file_report(self, title, text):
        """Something the heroes found out about the house. Always private: behind the key, never on the watch page or in the shared store."""
        with self.lock:
            i = self.db.execute(
                "insert into items(kind,title,body,prio,private,created,done,result) values('research',?,'{}','free',1,?,?,?)",
                (title[:120], time.time(), time.time(), text[:12000]),
            ).lastrowid
        self.refresh()
        return i

    def add_doc(self, kb, name, text):
        name = " ".join(str(name or "").replace("/", " ").split())[:120] or "Pasted text"
        sha = hashlib.sha256(text.encode()).hexdigest()
        with self.lock:
            if not self.q("select 1 from items where id=? and kind='kb'", kb):
                raise Bad("That knowledge base is gone.")
            if self.q("select 1 from docs where item=? and sha=?", kb, sha):
                raise Bad("That text is already in this knowledge base.")
            self.db.execute("begin")
            try:
                d, cs = self._store(kb, name, text, sha)
                for c in cs:
                    self.db.execute(
                        "insert into jobs(item,doc,chunk,kind,state) values(?,?,?,'read','todo')", (kb, d, c)
                    )
                self.db.execute("commit")
            except BaseException:
                self.db.execute("rollback")
                raise
        self.refresh()
        return d

    def _store(self, item, name, text, sha, ref=None):
        d = self.db.execute(
            "insert into docs(item,name,chars,sha,created,ref) values(?,?,?,?,?,?)",
            (item, name, len(text), sha, time.time(), ref),
        ).lastrowid
        cs = []
        for n, t in enumerate(split(text)):
            cs.append(self.db.execute("insert into chunks(doc,n,text) values(?,?,?)", (d, n, t)).lastrowid)
            self.db.execute("insert into cfts(rowid,text) values(?,?)", (cs[-1], t))
        return d, cs

    def set_prio(self, i, prio):
        if prio not in ("now", "free", "hold"):
            raise Bad("Unknown priority.")
        with self.lock:
            r = self.q("select * from items where id=?", i)
            if not r:
                raise Bad("That item is gone.")
            if r[0]["kind"] == "task":
                f = self.root / "quests/inbox" / f"desk-{i}.json"
                if prio != "now" and f.exists():
                    if self.playing() == f"desk-{i}":
                        raise Bad("The heroes are on that quest right now.")
                    f.unlink()
            self.db.execute("update items set prio=? where id=?", (prio, i))
            if r[0]["kind"] == "study":  # its open questions go with it
                for c in json.loads(r[0]["body"])["questions"]:
                    self.db.execute("update items set prio=? where id=? and done is null", (prio, c))
        if r[0]["kind"] == "task" and prio == "now":
            self.hand_over(i)
        self.refresh()

    playing = staticmethod(lambda: None)  # the game tells which quest is on

    def set_notes(self, ids, state):
        if state not in ("new", "keep", "bin"):
            raise Bad("Unknown choice.")
        with self.lock:
            for n in ids:
                self.db.execute(
                    "update notes set state=?, rev=rev+1, dirty=1 where id=? and state<>?", (state, int(n), state)
                )
        self.refresh()

    def delete(self, i):
        with self.lock:
            r = self.q("select * from items where id=?", i)
            if not r:
                return
            if r[0]["kind"] == "task":
                if self.playing() == f"desk-{i}":
                    raise Bad("The heroes are on that quest right now.")
                for d in ("quests/inbox", "quests/done", "results"):
                    (self.root / d / f"desk-{i}.json").unlink(missing_ok=True)
            if r[0]["kind"] == "kb" and any(
                i in json.loads(x["body"])["kbs"]
                for x in self.q("select body from items where kind in ('research','study') and done is null")
            ):
                raise Bad("An open question uses this knowledge base. Delete the question first.")
            body = json.loads(r[0]["body"])
            if r[0]["kind"] == "study":  # its questions, their notes and its files go with it
                self.db.execute(
                    "update items set done=? where id=?", (time.time(), i)
                )  # nothing more is started for it
                for c in body["questions"]:
                    self.delete(c)
                shutil.rmtree(self.study_dir(i), ignore_errors=True)
            self.db.execute("begin")
            for d in self.q("select id from docs where item=?", i):
                self._drop_doc(d["id"])
            for t in ("jobs", "notes", "said"):
                self.db.execute(f"delete from {t} where item=?", (i,))
            self.db.execute("delete from items where id=?", (i,))
            self.db.execute("insert or ignore into gone values(?)", (f"hero-world:item-{i}",))
            self.db.execute("commit")
            if body.get("study"):  # a question taken out of a study: the study does not wait for it
                self._study_on(body["study"])
        self.refresh()

    def _drop_doc(self, d):
        self.db.execute("delete from cfts where rowid in (select id from chunks where doc=?)", (d,))
        self.db.execute("delete from chunks where doc=?", (d,))
        self.db.execute("delete from docs where id=?", (d,))

    def search(self, words, kbs=None, k=12):
        """Pieces that fit any of the words best."""
        w = list(dict.fromkeys(re.findall(r"\w{2,}", " ".join(words).lower())))[:40]
        if not w:
            return []
        only = f"and d.item in ({','.join(str(int(x)) for x in kbs)})" if kbs is not None else ""
        return self.q(
            f"""select c.id, c.doc, d.name, d.item, snippet(cfts,0,'','','…',28) bit from cfts join chunks c on c.id=cfts.rowid join docs d on d.id=c.doc
                          where cfts match ? {only} order by bm25(cfts) limit ?""",
            " OR ".join(f'"{x}"' for x in w),
            k,
        )

    # --- tasks: quests for the game --------------------------------------------------------------
    def hand_over(self, i=None):
        """Puts a task in the quest inbox: the given one, or the oldest that waits for a free moment. True if there was one."""
        with self.lock:
            r = self.q(
                "select * from items where kind='task' and done is null and "
                + ("id=?" if i else "prio='free' and ? is null order by id"),
                i,
            )
            r = [
                x
                for x in r
                if not any((self.root / d / f"desk-{x['id']}.json").exists() for d in ("quests/inbox", "quests/done"))
            ]
            if not r:
                return False
            t = self.root / "quests" / f"desk-{r[0]['id']}.tmp"
            t.write_text(r[0]["body"])
            t.replace(self.root / "quests/inbox" / f"desk-{r[0]['id']}.json")
            return True

    # --- reading: what the heroes do ----------------------------------------------------------------
    def take(self, now_only=False, look=None, helper=False):
        """The next step. look: True for looking up only, False for everything else, None for either. helper: only what a
        helper elsewhere may take, which is the reading and writing of a study that is not private."""
        mine = (
            f"""and i.private=0 and j.kind not in {LOOK} and (i.kind='study' or i.body like '%"study": %')
                and not exists(select 1 from docs d join items k on k.id=d.item where d.id=j.doc and k.private=1)"""
            if helper
            else ""
        )
        with self.lock:
            r = self.q(f"""select j.*, i.title, i.kind ikind, i.private, i.body from jobs j join items i on i.id=j.item where j.state='todo' {mine} and i.prio {"='now'" if now_only else "in ('now','free')"} {"" if look is None else f"and j.kind in {LOOK}" if look else f"and j.kind not in {LOOK}"} {"" if self.can_ask() else "and j.kind<>'ask'"}
                           order by i.prio='now' desc, j.kind='combine' desc, j.kind='ask', i.id, j.id limit 1""")
            if r:
                self.db.execute("update jobs set state='doing' where id=?", (r[0]["id"],))
            return r[0] if r else None

    def do(self, j, brain, who):
        """One step of work. Returns a line for the tale. If the model is taken away (Paused), the step goes back on the pile."""
        try:
            return getattr(self, "_" + j["kind"])(j, brain, who)
        except BaseException as e:
            paused = type(e).__name__ == "Paused" or isinstance(e, Away) or not isinstance(e, Exception)
            with self.lock:
                self.db.execute(
                    "update jobs set state=case when ? or tries<2 then 'todo' else 'failed' end, tries=tries+?, err=? where id=?",
                    (paused, 0 if paused else 1, "" if paused else repr(e)[:200], j["id"]),
                )
            if paused:
                raise
            print("desk step failed", j["kind"], j["id"], repr(e)[:300], flush=True)
            if self.q("select 1 from jobs where id=? and state='failed'", j["id"]):
                self._after(j)
                if j["kind"] == "combine" and json.loads(j["body"]).get("study"):
                    self._study_on(json.loads(j["body"])["study"], j["item"])  # the study goes on without this answer
                if j["kind"] == "chapter":
                    self._chapter_done(j["item"], j["chunk"], "")
                if j["kind"] in ("outline", "agent"):
                    with self.lock:
                        self.db.execute(
                            "update items set done=?, result=? where id=? and done is null",
                            (
                                time.time(),
                                "The questions for this study could not be drawn up: three tries failed. Ask again, perhaps with a plainer topic."
                                if j["kind"] == "outline"
                                else "The chapters are written, but the agent file could not be: three tries failed. The reason is in the service's log.",
                                j["item"],
                            ),
                        )
            return None
        finally:
            self.refresh()

    def _finish(self, j, dropped=0):
        """Marks a step done. False if the user deleted the item meanwhile."""
        return self.db.execute("update jobs set state='done', dropped=? where id=?", (dropped, j["id"])).rowcount > 0

    def _name(self, j):
        if j["private"]:
            return "a sealed book"
        d = self.q("select name from docs where id=?", j["doc"])
        return f"'{d[0]['name'] if d else j['title']}'"

    def _plan(self, j, brain, who):
        words = [j["title"], *brain.search_words(j["title"])]
        hits = self.search(words, json.loads(j["body"])["kbs"])
        with self.lock:
            if not self._finish(j):
                return None
            for h in hits:
                self.db.execute(
                    "insert into jobs(item,doc,chunk,kind,state) values(?,?,?,'read','todo')",
                    (j["item"], h["doc"], h["id"]),
                )
            self._after(j)
        return (
            "looked through the shelves for "
            + ("a sealed question" if j["private"] else f"“{j['title'][:80]}”")
            + f": {len(hits)} passages to read"
        )

    def _lookup(self, j, brain, who):
        """At the world computer: finds papers, keeps their text, and picks the pieces worth reading."""
        words = brain.paper_words(j["title"])
        ps, remark = self.papers.find(j["title"], words, bool(j["private"]), PAPERS)
        got = [(p, *self.papers.text(p)) for p in ps]
        short = [p["title"][:60] for p, _, full in got if not full]
        if short:
            remark = (remark + f" Only the abstract could be read of: {'; '.join(short)}.").strip()
        docs = [(f"{p['title'][:140]} (arXiv {p['id']}, {p['date'][:4]})", text, p["id"]) for p, text, _ in got]
        if not self._found(j, docs, remark, [j["title"], *words]):
            return None
        return (
            "looked up "
            + ("a sealed question" if j["private"] else f"“{j['title'][:80]}”")
            + f" on the computer: {len(got)} {'paper' if len(got) == 1 else 'papers'} to read"
        )

    def _found(self, j, docs, remark, words=None):
        """Keeps the texts (name, text, ref) found for a question and picks what to read: each one's first piece, and with words also the pieces that fit best."""
        with self.lock:
            self.db.execute("begin")
            try:
                ok = self._finish(j)
                if ok:
                    self.db.execute("update jobs set err=? where id=?", (remark, j["id"]))
                    pick, of = [], {}
                    for name, text, ref in docs:
                        d, cs = self._store(j["item"], name, text, hashlib.sha256(text.encode()).hexdigest(), ref)
                        of.update({c: d for c in cs})
                        pick += cs[:1]
                    if docs and words:
                        pick += [
                            h["id"]
                            for h in self.search(words, [j["item"]], DEEPER + len(docs) + 6)
                            if h["id"] in of and h["id"] not in pick
                        ][:DEEPER]
                    for c in pick:
                        self.db.execute(
                            "insert into jobs(item,doc,chunk,kind,state) values(?,?,?,'read','todo')",
                            (j["item"], of[c], c),
                        )
                self.db.execute("commit")
            except BaseException:
                self.db.execute("rollback")
                raise
            if ok:
                self._after(j)
            return ok

    def _data(self, j, brain, who):
        """At the world computer: picks the datasets that could help by their names, and finds passages in them."""
        have = list(self.data.names())
        told = [n for n in have if n.lower() in j["title"].lower() or n.split("/")[-1].lower() in j["title"].lower()]
        names = list(dict.fromkeys(told + (brain.pick(j["title"], have) if have else [])))
        ps, remark = self.data.find(j["title"], brain.search_words(j["title"]), names)
        remark = (
            f"Datasets looked in: {', '.join(names)}." if names else "None of the datasets seemed to fit this question."
        ) + (" " + remark if remark else "")
        if not self._found(j, [(p["name"][:200], p["text"], "dataset:" + p["dataset"]) for p in ps], remark):
            return None
        return (
            "searched the datasets for "
            + ("a sealed question" if j["private"] else f"“{j['title'][:80]}”")
            + f": {len(ps)} {'passage' if len(ps) == 1 else 'passages'} to read"
        )

    def _ask(self, j, brain, who):
        """At the world computer: puts the question, and nothing else, to your chat model. If its card is needed, the question waits."""
        from heroworld.computer.elder import NotNow

        row = []

        def begin(cid):
            with self.lock:
                row.append(
                    self.db.execute(
                        "insert into talks(cid,at,clean) values(?,?,?)", (cid, time.time(), int(cid is None))
                    ).lastrowid
                )

        try:
            text, model = self.elder.ask(j["title"], bool(j["private"]), begin)
        except NotNow:
            with self.lock:
                self.db.execute("update jobs set state='todo' where id=?", (j["id"],))
            return None
        with self.lock:
            if not self._finish(j):
                return None
            self.db.execute("insert or replace into said values(?,?,?,?)", (j["item"], text, model, time.time()))
            self._only_asked(j)
        return (
            "asked the chat model about "
            + ("a sealed question" if j["private"] else f"“{j['title'][:80]}”")
            + " and wrote down its answer"
        )

    def _only_asked(self, j):
        """A question that went to the chat model alone is done with its answer, or with its failure."""
        b = json.loads(j["body"])
        if not (b["kbs"] or b.get("arxiv") or b.get("data")):
            self.db.execute("update items set done=? where id=?", (time.time(), j["item"]))

    def _read(self, j, brain, who):
        c = self.q("select text from chunks where id=?", j["chunk"])
        d = self.q("select name from docs where id=?", j["doc"])
        if not c or not d:  # the document was deleted
            with self.lock:
                self._finish(j)
                self._after(j)
            return None
        ask, todo, got, dropped = j["title"] if j["ikind"] == "research" else None, [c[0]["text"]], [], 0
        of = self.q("select title from items where id=?", json.loads(j["body"]).get("study") or 0) if ask else None
        if (
            of
        ):  # a question of a study: the reader is told the study's topic, so a text from another field is left alone
            ask = f"{ask} (asked within a study of: {of[0]['title'][:200]})"
        while todo:
            part = todo.pop(0)
            try:
                raw = brain.take_notes(d[0]["name"], part, ask)
            except TooLong:
                if len(part) < 800:
                    raise
                m = part.rfind(" ", 0, len(part) // 2 + 1)
                m = m if m > 0 else len(part) // 2
                todo[:0] = [part[:m], part[m:]]
                continue
            flat = norm(part)
            for n in raw:
                claim, quote = " ".join(str(n.get("claim", "")).split()), " ".join(str(n.get("quote", "")).split())
                if claim and len(norm(quote)) >= 16 and norm(quote) in flat:
                    got.append((claim, quote))
                else:
                    dropped += 1
        with self.lock:
            if not self._finish(j, dropped):
                return None
            for claim, quote in got:
                self.db.execute(
                    "insert into notes(item,doc,chunk,who,claim,quote,at) values(?,?,?,?,?,?,?)",
                    (j["item"], j["doc"], j["chunk"], who, claim, quote, time.time()),
                )
            self._after(j)
        return f"read a piece of {self._name(j)} and took {len(got)} {'note' if len(got) == 1 else 'notes'}"

    def _after(self, j):
        """When the last piece is read, or nothing was found to read: put the notes together."""
        if j["kind"] in ("combine", "outline", "chapter", "agent"):
            return
        if j["kind"] == "ask":
            return self._only_asked(j)
        kb = j["ikind"] == "kb"
        where, args = ("item=? and doc=?", (j["item"], j["doc"])) if kb else ("item=?", (j["item"],))
        with self.lock:
            if self.q(f"select 1 from jobs where {where} and kind<>'ask' and state in ('todo','doing')", *args):
                return
            if not kb or self.q("select 1 from docs where id=?", j["doc"]):
                self.db.execute(
                    "insert into jobs(item,doc,kind,state) values(?,?,'combine','todo')",
                    (j["item"], j["doc"] if kb else None),
                )

    def _combine(self, j, brain, who):
        kb = j["ikind"] == "kb"
        ask = None if kb else j["title"]
        ns = self.q(
            "select n.id, n.claim, n.quote, d.name from notes n left join docs d on d.id=n.doc where n.item=? and n.state<>'bin'"
            + (" and n.doc=?" if kb else " and ? is null")
            + " order by n.chunk, n.id",
            j["item"],
            j["doc"] if kb else None,
        )
        title = (
            (self.q("select name from docs where id=?", j["doc"]) or [dict(name="")])[0]["name"] if kb else j["title"]
        )
        if not ns and kb:
            text = "No notes could be taken from this."
        elif not ns:
            b = json.loads(j["body"])
            where = " and ".join(
                ["the chosen knowledge bases"] * bool(b["kbs"])
                + ["arXiv"] * bool(b.get("arxiv"))
                + ["your datasets"] * bool(b.get("data"))
            )
            n = self.q("select count(*) n from jobs where item=? and kind='read'", j["item"])[0]["n"]
            text = (
                f"{n} passages from {where} were read, but none had anything on this question."
                if n
                else f"Nothing in {where} matches this question."
            )
        elif kb:
            lines = [n["claim"] for n in ns]
            while len(lines) > FULL_REPORT:
                lines = [
                    brain.summarize(title, lines[i : i + FULL_REPORT], None) for i in range(0, len(lines), FULL_REPORT)
                ]  # long books: in rounds
            text = brain.summarize(title, lines, None) if len(ns) > 1 else ns[0]["claim"]
        else:
            ns = ns[:FULL_REPORT]
            text = brain.summarize(title, [f"[{i}] {n['claim']} (from {n['name']})" for i, n in enumerate(ns, 1)], ask)
            text = re.sub(
                r"\[(\d+(?:\s*,\s*\d+)*)\]",
                lambda m: "".join(f"[{x}]" for x in re.findall(r"\d+", m[1]) if 1 <= int(x) <= len(ns)),
                text,
            )  # only numbers that exist
            used = sorted({int(x) for x in re.findall(r"\[(\d+)\]", text)}) or range(1, len(ns) + 1)
            text += "\n\nSources\n" + "\n".join(f"[{i}] {ns[i - 1]['name']}: “{ns[i - 1]['quote']}”" for i in used)
        if not kb:
            for r in self.q("select kind, state, err from jobs where item=? and kind in ('lookup','data')", j["item"]):
                if r["state"] == "failed" or r["err"]:
                    text += "\n\n" + (
                        dict(
                            lookup="The search for papers failed, so arXiv is missing from this answer.",
                            data="The search in your datasets failed, so they are missing from this answer.",
                        )[r["kind"]]
                        if r["state"] == "failed"
                        else r["err"]
                    )
        with self.lock:
            if not self._finish(j):
                return None
            if kb:
                self.db.execute("update docs set summary=? where id=?", (text, j["doc"]))
            else:
                self.db.execute("update items set done=?, result=? where id=?", (time.time(), text, j["item"]))
                if json.loads(j["body"]).get("study"):
                    self._study_on(json.loads(j["body"])["study"], j["item"])
        return f"put the notes on {self._name(j) if kb or j['private'] else '“' + j['title'][:80] + '”'} together"

    # --- a study: a topic -> questions -> a chapter for each -> the agent file ------------------------------
    def study_dir(self, i):
        return self.dir / "studies" / str(int(i))

    def _study(self, i):
        r = self.q("select * from items where id=? and kind='study'", i)
        return (r[0], json.loads(r[0]["body"])) if r else (None, None)

    def _study_on(self, i, answered=None):
        """Called holding the lock or not: a question of the study was answered (its chapter is to be written), given up
        or deleted. When no question is open any more, the agent file is next."""
        with self.lock:
            s, b = self._study(i)
            if not s or s["done"]:
                return
            if answered and not self.q("select 1 from jobs where item=? and kind='chapter' and chunk=?", i, answered):
                if self.q("select 1 from items where id=? and done is not null", answered):
                    self.db.execute(
                        "insert into jobs(item,chunk,kind,state) values(?,?,'chapter','todo')", (i, answered)
                    )
                else:
                    b["chapters"][str(answered)] = ""
                    self.db.execute("update items set body=? where id=?", (json.dumps(b), i))
            here = {
                r["id"] for r in self.q(f"select id from items where id in ({','.join(map(str, b['questions'])) or 0})")
            }
            if (
                b["questions"]
                and all(str(c) in b["chapters"] for c in here)
                and not self.q(
                    "select 1 from jobs where item=? and kind in ('outline','chapter') and state in ('todo','doing')", i
                )
                and not self.q("select 1 from jobs where item=? and kind='agent'", i)
            ):
                self.db.execute("insert into jobs(item,kind,state) values(?,'agent','todo')", (i,))

    def _chapter_done(self, i, child, name):
        with self.lock:
            s, b = self._study(i)
            if s:
                b["chapters"][str(child)] = name
                self.db.execute("update items set body=? where id=?", (json.dumps(b), i))
        self._study_on(i)

    def _by(self, brain, who):
        m = getattr(brain, "byline", "") or self.model
        return f"{who} ({m})" if m else who

    def _chapter_text(self, i, name):
        """What a chapter says, without its heading, its sources and its note numbers: these mean nothing outside it."""
        try:
            t = (self.study_dir(i) / name).read_text()
        except OSError:
            return ""
        return refs(t.partition("*\n\n")[2].partition("\n\n## Sources\n")[0])

    def _write(self, i, name, text):
        d = self.study_dir(i)
        d.mkdir(parents=True, exist_ok=True)
        t = d / (name + ".tmp")
        t.write_text(text)
        os.chmod(t, 0o600)
        t.replace(d / name)

    def _outline(self, j, brain, who):
        """The topic becomes its questions. They come from the topic alone, never from a text that was read."""
        b = json.loads(j["body"])
        seen, qs = set(), []
        for x in brain.study_questions(j["title"], b["n"]):
            x = " ".join(str(x).split())[:300]
            if len(x.split()) < 5:  # a scrap, such as the cut-off end of the question before, is no question
                continue
            x = anchored(x, j["title"])
            if norm(x) not in seen:
                seen.add(norm(x))
                qs.append(x)
        qs = qs[: b["n"]]
        if len(qs) < STUDY[0]:
            raise RuntimeError(f"only {len(qs)} usable questions")
        with self.lock:
            s, b = self._study(j["item"])
            if not s or not self._finish(j):
                return None
            ask = dict(kbs=b["kbs"], arxiv=b["arxiv"], data=b["data"], elder=False, study=j["item"])
            b["questions"] = [self._item("research", x, ask, s["prio"], bool(s["private"])) for x in qs]
            self.db.execute("update items set body=? where id=?", (json.dumps(b), j["item"]))
        return f"drew up {len(qs)} questions for " + (
            "a sealed study" if j["private"] else f"the study “{j['title'][:80]}”"
        )

    def _chapter(self, j, brain, who):
        """One answered question, written up from its notes as a chapter. The sources below it are put there by code."""
        c = self.q("select * from items where id=?", j["chunk"])
        ns = self.q(
            "select n.claim, n.quote, d.name from notes n left join docs d on d.id=n.doc where n.item=? and n.state<>'bin' order by n.chunk, n.id",
            j["chunk"],
        )[:FULL_REPORT]
        b = json.loads(j["body"])
        k = b["questions"].index(j["chunk"]) + 1 if j["chunk"] in b["questions"] else 0
        name = ""
        if c and ns and k:
            text = brain.study_chapter(
                j["title"], c[0]["title"], [f"[{i}] {n['claim']} (from {n['name']})" for i, n in enumerate(ns, 1)]
            )
            text = refs(text, lambda x: 1 <= x <= len(ns))
            name = f"{k:02d}-{slug(c[0]['title'])}.md"
            self._write(
                j["item"],
                name,
                f"# {c[0]['title']}\n\n*Chapter {k} of the study “{j['title']}”. Written by {self._by(brain, who)}"
                + f" from {len(ns)} {'note' if len(ns) == 1 else 'notes'}. Each quote under Sources was checked to be in its text; the conclusions were not.*\n\n"
                + text
                + "\n\n## Sources\n\n"
                + "\n".join(f"[{i}] {n['name']}: “{n['quote']}”" for i, n in enumerate(ns, 1))
                + "\n",
            )
        with self.lock:
            if not self._finish(j):
                return None
        self._chapter_done(j["item"], j["chunk"], name)
        if not name:
            return None
        return f"wrote chapter {k} of " + ("a sealed study" if j["private"] else f"the study “{j['title'][:80]}”")

    def _agent(self, j, brain, who):
        """The chapters become one agent file: a draft for you to read. It changes nothing by itself."""
        b = json.loads(j["body"])
        rows = {
            r["id"]: r
            for r in self.q(
                f"select id, title, result from items where id in ({','.join(map(str, b['questions'])) or 0})"
            )
        }
        got, bare = [], []
        for k, c in enumerate(b["questions"], 1):
            if c not in rows:
                continue
            if b["chapters"].get(str(c)):
                got.append(
                    (k, rows[c]["title"], self._chapter_text(j["item"], b["chapters"][str(c)]), b["chapters"][str(c)])
                )
            else:
                bare.append(rows[c]["title"])
        if got:
            each = max(300, min(1800, 14000 // len(got)))  # what the model is given of each chapter
            while True:
                try:
                    text = brain.study_agent(j["title"], [f"[{k}] {q}\n{a[:each]}" for k, q, a, _ in got])
                    break
                except TooLong:
                    if each <= 150:
                        raise
                    each //= 2
            text = refs(text, {k for k, *_ in got}.__contains__)
            out = (
                f"# Agent file: {j['title']}\n\n*A draft by {self._by(brain, who)}"
                + f", drawn from the {len(got)} {'chapter' if len(got) == 1 else 'chapters'} of this study. A number in brackets names the chapter a line rests on. It is a draft for you to read and change: nothing uses it by itself.*\n\n"
                + text
                + "\n\n## Chapters\n\n"
                + "\n".join(f"[{k}] {q} (`{f}`)" for k, q, _, f in got)
                + ("\n\n## Questions without a chapter\n\n" + "\n".join("- " + q for q in bare) if bare else "")
                + "\n"
            )
            self._write(j["item"], "AGENT.md", out)
        else:
            out = "No question of this study got a chapter, so no agent file was written. Open the questions to see what was found for each."
        with self.lock:
            if not self._finish(j):
                return None
            self.db.execute("update items set done=?, result=? where id=?", (time.time(), out[:12000], j["item"]))
        return ("wrote the agent file of " if got else "closed, without a chapter, ") + (
            "a sealed study" if j["private"] else f"the study “{j['title'][:80]}”"
        )

    def study_file(self, i, name):
        """A file of a study for download: only one that is really in its folder."""
        d = self.study_dir(i)
        if not d.is_dir() or name not in [f.name for f in d.iterdir() if f.suffix == ".md"]:
            raise Bad("That file is not there.")
        return d / name

    def help_loop(self, helper, rest=2, idle=20, sleep=time.sleep):
        """A helper elsewhere (helper.py) takes the reading and writing of studies while it is free. The heroes do the rest,
        and all of it while the helper is away."""
        while not self.stop:
            j = None
            try:
                if helper.free():
                    j = self.take(helper=True)
                    if j:
                        line = self.do(j, helper, helper.name)
                        if line and j["kind"] in (
                            "outline",
                            "chapter",
                            "agent",
                        ):  # not every piece: the tale is the heroes'
                            self.said(helper.name, line)
            except Away as e:
                print("helper away:", str(e)[:200], flush=True)
                j = None
            except Exception as e:
                print("helper step failed:", repr(e)[:300], flush=True)
            sleep(rest if j else idle)

    said = staticmethod(lambda who, line: None)  # the game tells it in the tale

    # --- what the Desk page shows ----------------------------------------------------------------------
    def overview(self):
        J = {}
        for r in self.q("select item, state, count(*) n, sum(dropped) d from jobs where kind<>'ask' group by 1,2"):
            J.setdefault(r["item"], {})[r["state"]] = (r["n"], r["d"])
        N = {
            r["item"]: r
            for r in self.q(
                "select item, sum(state='new') new, sum(state='keep') keep, count(*) n from notes group by 1"
            )
        }
        D = {}
        for d in self.q(
            "select d.id, d.item, d.name, d.ref, d.chars, d.summary, sum(j.state='done' and j.kind='read') done, sum(j.kind='read') pieces from docs d left join jobs j on j.doc=d.id and j.item=d.item group by d.id"
        ):
            D.setdefault(d["item"], []).append(d)
        out = []
        E = {
            r["item"]: dict(state=r["state"], text=r["text"], model=r["model"])
            for r in self.q(
                "select j.item, j.state, s.text, s.model from jobs j left join said s on s.item=j.item where j.kind='ask'"
            )
        }
        for i in self.q("select * from items order by id desc"):
            j = J.get(i["id"], {})
            n = lambda s: j.get(s, (0, 0))[0]
            x = dict(
                id=i["id"],
                kind=i["kind"],
                title=i["title"],
                prio=i["prio"],
                private=bool(i["private"]),
                created=i["created"],
                done=i["done"],
                result=i["result"],
                left=n("todo") + n("doing"),
                read=n("done"),
                failed=n("failed"),
                dropped=sum(v[1] or 0 for v in j.values()),
                notes=dict(new=0, keep=0, n=0) | {k: v for k, v in N.get(i["id"], {}).items() if k != "item"},
                docs=D.get(i["id"], []),
            )
            b = json.loads(i["body"])
            if i["kind"] == "task":
                x.update(self._task(i["id"], b))
            elif i["kind"] == "study":
                d = self.study_dir(i["id"])
                x.update(
                    kbs=b.get("kbs"),
                    arxiv=b.get("arxiv"),
                    data=b.get("data"),
                    wanted=b["n"],
                    questions=b["questions"],
                    chapters=b["chapters"],
                    agent=(d / "AGENT.md").exists(),
                )
            else:
                x.update(
                    kbs=b.get("kbs"),
                    about=b.get("about"),
                    arxiv=b.get("arxiv"),
                    data=b.get("data"),
                    elder=E.get(i["id"]),
                    study=b.get("study"),
                )
            out.append(x)
        for r in self.q("select distinct item from jobs where kind in ('lookup','data') and state in ('todo','doing')"):
            next(x for x in out if x["id"] == r["item"])["look"] = True
        by = {x["id"]: x for x in out}
        for x in out:  # a study shows the work of its questions as its own
            if x["kind"] == "study":
                mine = [by[c] for c in x["questions"] if c in by]
                x.update(
                    left=x["left"] + sum(c["left"] for c in mine),
                    read=x["read"] + sum(c["read"] for c in mine),
                    answered=sum(bool(c["done"]) for c in mine),
                )
        return dict(
            items=out,
            arxiv=bool(self.papers),
            arxiv_live=bool(getattr(self.papers, "live", False)),
            store=bool(self.url),
            data=len(self.data.names()) if self.data else 0,
            elder=dict(
                a_day=self.a_day,
                left=self.asks_left(),
                why=self.elder.why if self.asks_left() else "The daily limit is reached.",
            )
            if self.elder
            else None,
            trouble=self.trouble,
            unsent=self.q("select count(*) n from notes where dirty=1")[0]["n"],
        )

    def _task(self, i, b):
        r = dict(how=b["kind"], items=[dict(text=t) for t in b["items"]], playing=self.playing() == f"desk-{i}")
        try:
            r["items"] = json.loads((self.root / "results" / f"desk-{i}.json").read_text())["items"]
        except (OSError, ValueError):
            pass
        r["left"] = sum(x.get("status") != "done" for x in r["items"])
        r["done"] = (self.root / "quests/done" / f"desk-{i}.json").exists() or None
        return r

    def notes(self, i):
        s, b = self._study(i)
        if s:  # a study shows the notes of its questions
            return [n for c in b["questions"] for n in self.notes(c)]
        return self.q(
            "select n.id, n.who, n.claim, n.quote, n.state, n.at, n.dirty, d.name doc from notes n left join docs d on d.id=n.doc where n.item=? order by n.id",
            i,
        )

    # --- the shared context store ---------------------------------------------------------------------
    def call(self, method, path, body=None):
        r = urllib.request.Request(
            self.url + path,
            json.dumps(body).encode() if body is not None else None,
            {"Content-Type": "application/json"},
            method=method,
        )
        with urllib.request.urlopen(r, timeout=20) as f:
            return json.load(f)

    def sync_one(self, n):
        who = f"hero-world: {n['who']} ({self.model or 'local model'})"
        show = n["state"] != "bin" and not n["private"]
        doc = n["doc"] or "a deleted document"
        if show or n["msg"]:
            r = self.call(
                "POST",
                "/messages",
                dict(
                    source="hero-world",
                    external_id=f"item-{n['item']}",
                    title=n["title"] if show else None,
                    seq=n["id"],
                    role="assistant",
                    kind="note",
                    model=self.model.lower() or "local",
                    embed=False,
                    content=f"{n['claim']}\nQuote from {doc}: “{n['quote']}”" if show else "(removed by the user)",
                    meta=dict(who=n["who"], doc=doc if show else None, review=n["state"]),
                ),
            )
            if "id" not in r:
                raise RuntimeError(str(r)[:200])
            with self.lock:
                self.db.execute("update notes set msg=1 where id=?", (n["id"],))
        if n["state"] == "keep" and not n["fact"]:
            f = self.call(
                "POST",
                "/facts",
                dict(
                    text=f"{n['claim']} (from {doc}: “{n['quote']}”)",
                    kind="fact",
                    status="unconfirmed",
                    source="hero-world",
                    written_by=who,
                    tags=["hero-world"],
                    meta=dict(item=n["item"], doc=doc),
                ),
            )["id"]
            with self.lock:
                self.db.execute("update notes set fact=? where id=?", (f, n["id"]))
            self.call("POST", f"/facts/{f}/confirm", dict(by="user, on the Desk"))
        if n["state"] != "keep" and n["fact"]:
            self.call("POST", f"/facts/{n['fact']}/retract", dict(by="user, on the Desk"))
            with self.lock:
                self.db.execute("update notes set fact=null where id=?", (n["id"],))
        with self.lock:
            self.db.execute("update notes set dirty=0 where id=? and rev=?", (n["id"], n["rev"]))

    def sync(self):
        """Brings the shared store in line with the notes here. Anything that fails stays marked and is tried again."""
        if not self.url:
            return  # no store: the notes simply stay here
        for g in self.q("select cid from gone limit 20"):
            self.call("DELETE", "/conversations/" + g["cid"])
            self.db.execute("delete from gone where cid=?", (g["cid"],))
        if self.elder:
            for f in list(self.elder.facts):
                self.call("POST", f"/facts/{f}/retract", dict(by="hero-world: not asked for"))
                self.elder.facts.remove(f)
            for t in self.q(
                "select * from talks where clean=0 and at<?", time.time() - self.elder.limit - 60
            ):  # deleted once already; this also catches a restart, or a late copy
                self.elder.forget(t["cid"])
                self.call("DELETE", "/conversations/gatekeeper-chat:" + t["cid"])
                self.db.execute("update talks set clean=1 where id=?", (t["id"],))
        for n in self.q(
            "select n.*, i.title, i.private, d.name doc from notes n join items i on i.id=n.item left join docs d on d.id=n.doc where n.dirty=1 order by n.id limit 50"
        ):
            self.sync_one(n)

    def sync_loop(self):
        last = 0
        while not self.stop:
            try:
                self.sync()
                self.trouble = ""
            except Exception as e:
                if not self.trouble:
                    print("shared store:", repr(e)[:200], flush=True)
                self.trouble = "The shared store is not answering. Notes are safe here and will be sent later."
            if self.backup_dir and time.time() - last > 6 * 3600:
                try:
                    self.backup()
                    last = time.time()
                except Exception as e:
                    print("backup failed", repr(e)[:200], flush=True)
                    last = time.time() - 5 * 3600
            for _ in range(10):
                if not self.stop:
                    time.sleep(0.5)

    def backup(self):
        """One copy per weekday: the Desk, and everything the heroes' world is made of. Keys and news films are left out."""
        d = Path(self.backup_dir)
        d.mkdir(exist_ok=True)
        os.chmod(d, 0o700)
        day = time.strftime("%a").lower()
        t = d / f"desk-{day}.tmp"
        t.unlink(missing_ok=True)  # no parents: without its disk there is no backup, rather than one on the wrong disk
        c = sqlite3.connect(t)
        with self.lock:
            self.db.backup(c)
        c.close()
        os.chmod(t, 0o600)
        t.replace(d / f"desk-{day}.db")
        t = d / f"world-{day}.tmp"
        t.unlink(missing_ok=True)
        os.close(os.open(t, os.O_CREAT | os.O_WRONLY, 0o600))
        with tarfile.open(t, "w:gz") as z:
            for f in sorted(
                {
                    p
                    for g in WORLD
                    for p in self.root.glob(g)
                    if p.is_file() and not p.is_symlink() and not p.name.startswith("._")
                }
                | {  # what the studies wrote, where the Desk's folder is in the game's
                    p
                    for p in (self.dir / "studies").glob("*/*.md")
                    if p.is_file() and not p.is_symlink() and self.root in p.parents
                }
            ):
                b = f.read_bytes()
                x = tarfile.TarInfo(str(f.relative_to(self.root)))
                x.size, x.mtime, x.mode = len(b), int(f.stat().st_mtime), 0o600
                z.addfile(x, io.BytesIO(b))  # read first: a file may grow meanwhile
        with tarfile.open(t) as z:
            for x in z:
                z.extractfile(x).read()  # it can be read back, or it does not replace the last one
        t.replace(d / f"world-{day}.tar.gz")
        self.keep_films(self.dir / "dreams", d / "dreams")

    def keep_films(self, src, to):
        """The dream reels exist nowhere else, so each is copied once and stays there after the game has let go of its own."""
        for j in (
            sorted(src.glob("*.json")) if src.is_dir() else ()
        ):  # the record is written last: with it the film is whole
            for f in (j.with_suffix(".mp4"), j):
                if not f.is_file() or f.is_symlink():
                    break
                g = to / f.name
                if g.exists() and g.stat().st_size == f.stat().st_size:
                    continue
                to.mkdir(exist_ok=True)
                os.chmod(to, 0o700)
                t = g.with_name(g.name + ".tmp")
                shutil.copyfile(f, t)
                os.chmod(t, 0o600)
                t.replace(g)
