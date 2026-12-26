"""Tests of the Desk without a model and with a stand-in for the shared store."""

from root import ROOT, CODE, copy_game  # first: the way to the game's code
import hashlib, hmac, http.client, io, json, os, random, shutil, socket, subprocess, sys, tempfile, threading, time, zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from heroworld.atlas import startmap  # first: the tests do not depend on how far the world has grown
from heroworld.desk import desk as D
from heroworld.desk.desk import Desk, Bad, extract, split, norm

here = ROOT
WORDS = "river stone lantern bridge winter garden copper signal library mountain harbor letter window candle thread silver".split()


def prose(n, seed=1):
    r = random.Random(seed)
    return " ".join(" ".join(r.choice(WORDS) for _ in range(9)).capitalize() + "." for _ in range(n))


def bad(f, *a):
    try:
        f(*a)
    except Bad as e:
        return str(e)
    raise AssertionError("accepted")


class Store(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do(self):
        s = self.server
        b = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or "null")
        s.log.append((self.command, self.path, b))
        out = {}
        if s.down:
            self.send_error(503)
            return
        if self.path == "/messages":
            s.msgs[b["external_id"], b["seq"]] = b
            out = dict(id=len(s.log))
        elif self.path == "/facts":
            s.n += 1
            s.facts[s.n] = dict(b)
            out = dict(id=s.n)
        elif self.path.startswith("/facts/"):
            _, _, i, what = self.path.split("/")
            s.facts[int(i)]["status"] = dict(confirm="confirmed", retract="retracted")[what]
        elif self.command == "DELETE":
            s.msgs = {k: v for k, v in s.msgs.items() if "/conversations/hero-world:" + k[0] != self.path}
        r = json.dumps(out).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(r)))
        self.end_headers()
        self.wfile.write(r)

    do_POST = do_DELETE = do


def store():
    s = ThreadingHTTPServer(("127.0.0.1", 0), Store)
    s.log, s.msgs, s.facts, s.n, s.down = [], {}, {}, 0, False
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, f"http://127.0.0.1:{s.server_port}"


class FakePapers:
    """Stands in for papers.Papers: three papers for any question, or trouble."""

    def __init__(self):
        self.asked, self.fail, self.remark, self.none = [], False, "", False

    def find(self, question, phrases, private=False, n=5):
        self.asked.append((question, tuple(phrases), private))
        if self.fail:
            raise OSError("no copy")
        return [] if self.none else [
            dict(id=f"2601.0000{i}", title=f"Paper {i} on lanterns", date="2026-01-02", abstract="x") for i in range(3)
        ], self.remark

    def text(self, p):
        i = int(p["id"][-1])
        return f"{p['title']}\n\n" + prose(500, 50 + i), i != 2


def fresh(url="http://127.0.0.1:9", papers=None, **more):
    root = Path(tempfile.mkdtemp())
    [(root / d).mkdir(parents=True) for d in ("quests/inbox", "quests/done", "results")]
    shutil.copy(here / "practice.json", root)
    return Desk(root / "desk", root, url, papers=papers, **more), root


def work(d, brain, now=False):
    n = 0
    while j := d.take(now):
        d.do(j, brain, "Fern")
        n += 1
        assert n < 5000
    return n


def files():
    t = prose(900)
    ps = split(t)
    assert all(len(p) <= D.PIECE for p in ps) and norm("".join(ps)) == norm(t) and len(ps) > 4
    assert norm("".join(split("x" * 30000))) == "x" * 30000
    assert extract("a.html", b"<script>evil()</script><p>Hello &amp; bye</p><style>p{}</style>") == "Hello & bye"
    b = io.BytesIO()
    z = zipfile.ZipFile(b, "w")
    z.writestr(
        "word/document.xml", "<w:document><w:p><w:t>One &amp; two</w:t></w:p><w:p><w:t>Three</w:t></w:p></w:document>"
    )
    z.close()
    assert extract("a.docx", b.getvalue()) == "One & two\nThree"
    assert extract("a.txt", "\ufeffhé".encode()) == "hé"
    # text made to keep a pattern busy for hours is read in a moment (before: a minute and more for these two)
    t0 = time.time()
    assert extract("a.txt", ("a" + " " * 400_000 + "b \t \nc\n").encode()) == "a" + " " * 400_000 + "b\nc"
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("word/document.xml", "<" * 400_000 + "<w:br" * 80_000 + "<w:p>x</w:p>")
    assert extract("a.docx", b.getvalue()).endswith("x") and time.time() - t0 < 30
    for n, x in (
        ("a.exe", b"MZ"),
        ("a.txt", b"\0\1\2"),
        ("a.txt", b"  "),
        ("a.docx", b"nope"),
        ("a.pdf", b"%PDF-1.4 broken"),
        ("a.txt", b"x" * (D.MAX_FILE + 1)),
        ("a.txt", b"x y " * 800_000),
    ):
        print("  refused:", bad(extract, n, x))


def reading():
    from heroworld.game.world import Script, Paused

    s, url = store()
    d, root = fresh(url)
    # the page is told what is set up, so it names no store and no look-up online where there is none
    o, bare = d.overview(), fresh("")[0].overview()
    assert o["store"] is True and bare["store"] is False and o["arxiv"] is bare["arxiv"] is o["arxiv_live"] is False
    kb = d.add(dict(kind="kb", title="Shelf", prio="free"))
    a = d.add_doc(kb, "A.txt", prose(600))
    d.add_doc(kb, "B.txt", prose(40, 2))
    print("  twice:", bad(d.add_doc, kb, "C", prose(600)))
    hold = d.add(dict(kind="kb", title="Later", prio="hold"))
    d.add_doc(hold, "H", prose(30, 3))

    class Shaky(Script):
        n = 0

        def take_notes(self, *a):
            self.n += 1
            if self.n == 1:
                raise Paused()
            if self.n == 2:
                raise RuntimeError("odd answer")
            if len(a[1]) > 5000:
                raise D.TooLong()
            return super().take_notes(*a)

    j = d.take()
    try:
        d.do(j, Shaky(), "Fern")
        raise AssertionError
    except Paused:
        pass
    assert d.q("select state, tries from jobs where id=?", j["id"]) == [dict(state="todo", tries=0)]
    b = Shaky()
    b.n = 1
    work(d, b)
    o = {i["id"]: i for i in d.overview()["items"]}
    k = o[kb]
    assert (
        k["left"] == 0
        and not k["failed"]
        and k["dropped"] == k["notes"]["n"] > 5
        and all(x["summary"] for x in k["docs"])
        and o[hold]["left"] == 1
    ), k
    texts = norm("".join(x["text"] for x in d.q("select text from chunks")))
    assert all(norm(n["quote"]) in texts and n["claim"] != "Made up" for n in d.notes(kb))
    q = d.add(dict(kind="research", title="Where is the silver lantern?", kbs=[kb], prio="now"))
    assert d.n_now == 1
    work(d, Script(), True)
    r = {i["id"]: i for i in d.overview()["items"]}[q]
    assert (
        r["done"]
        and "Sources\n[1]" in r["result"]
        and max(int(x) for x in D.re.findall(r"\[(\d+)\]", r["result"])) <= r["notes"]["n"]
    )
    print(
        "  nowhere:",
        bad(d.add, dict(kind="research", title="Anything?", prio="now")),
        "| off:",
        bad(d.add, dict(kind="research", title="Anything on arXiv?", arxiv=True)),
    )
    assert d.take() is None
    none = d.add(dict(kind="research", title="zzzz qqqq", kbs=[kb]))
    work(d, Script())
    assert "Nothing in" in {i["id"]: i for i in d.overview()["items"]}[none]["result"]
    print("  in use:", bad(d.add, dict(kind="research", title="x", kbs=[999])))
    # a restart in the middle, and a deletion in the middle
    k2 = d.add(dict(kind="kb", title="Gone soon"))
    d.add_doc(k2, "G", prose(300, 7))
    j = d.take()
    d2 = Desk(root / "desk", root, url)
    assert d2.q("select count(*) n from jobs where state='doing'")[0]["n"] == 0
    j = d.take()
    d.delete(k2)
    assert (
        d.do(j, Script(), "Moss") is None
        and not d.notes(k2)
        and not d.q("select 1 from cfts where rowid not in (select id from chunks)")
    )


def lookup():
    from heroworld.game.world import Script, Paused
    from heroworld.computer.papers import Papers, clean_tex

    P = FakePapers()
    d, root = fresh(papers=P)
    one = lambda i: {x["id"]: x for x in d.overview()["items"]}[i]
    q = d.add(dict(kind="research", title="silver lantern?", arxiv=True, prio="now"))
    assert (
        (d.n_now, d.n_look_now, d.n_look, d.n_read) == (1, 1, 1, 0)
        and one(q)["look"]
        and d.take(look=False) is None
        and d.public["reading"][0]["look"]
    )

    class Away(Script):
        def paper_words(self, q):
            raise Paused()

    j = d.take(look=True)
    try:
        d.do(j, Away(), "Fern")
        raise AssertionError
    except Paused:
        pass
    j = d.take(look=True)
    assert d.take(look=True) is None
    line = d.do(j, Script(), "Fern")
    print("  tale:", line)
    x = one(q)
    assert (
        len(x["docs"]) == 3
        and [p["ref"] for p in x["docs"]] == ["2601.00000", "2601.00001", "2601.00002"]
        and 3 < x["left"] <= 8
        and d.n_look == 0
    )
    work(d, Script(), True)
    x = one(q)
    assert (
        x["done"] and "(arXiv 2601.0000" in x["result"] and "Only the abstract could be read of: Paper 2" in x["result"]
    ), x["result"]
    # a private question says so to the finder, and shows nothing on the open page
    p = d.add(dict(kind="research", title="secret lantern", arxiv=True, private=True))
    assert "secret" not in json.dumps(d.public) and d.public["reading"][0]["title"] == "A sealed question"
    work(d, Script())
    assert P.asked[-1][0] == "secret lantern" and P.asked[-1][2] is True and P.asked[0][2] is False
    # both places at once; nothing found; the search failing three times; deleting in the middle
    kb = d.add(dict(kind="kb", title="Shelf"))
    d.add_doc(kb, "A", prose(200))
    work(d, Script())
    b = d.add(dict(kind="research", title="river stone", kbs=[kb], arxiv=True))
    work(d, Script())
    r = one(b)["result"]
    assert "arXiv 2601" in r and "] A: " in r and len(d.q("select 1 from jobs where item=? and kind='combine'", b)) == 1
    P.none, P.remark = True, "arxiv.org did not answer."
    n = d.add(dict(kind="research", title="zz", arxiv=True))
    work(d, Script())
    assert one(n)["result"] == "Nothing in arXiv matches this question.\n\narxiv.org did not answer.", one(n)["result"]
    P.none, P.fail = False, True
    f = d.add(dict(kind="research", title="river", kbs=[kb], arxiv=True))
    work(d, Script())
    assert one(f)["done"] and "search for papers failed" in one(f)["result"] and "] A: " in one(f)["result"]
    P.fail = False
    g = d.add(dict(kind="research", title="gone", arxiv=True))
    j = d.take(look=True)
    d.delete(g)
    assert d.do(j, Script(), "Moss") is None and not d.q("select 1 from docs where item=?", g)
    d.delete(q)
    assert not d.q("select 1 from docs where item=?", q) and not d.q(
        "select 1 from cfts where rowid not in (select id from chunks)"
    )
    # a database from phase 1 gets the new column and keeps its content
    old = D.sqlite3.connect(root / "old.db")
    old.executescript(
        D.SCHEMA.replace(", ref text)", ")")
        + "insert into items values(1,'kb','K','{\"about\":\"\"}','free',0,1,null,null); insert into docs(item,name,chars,sha,created) values(1,'D',3,'s',1);"
    )
    old.close()
    (root / "o").mkdir()
    (root / "old.db").rename(root / "o/desk.db")
    o = Desk(root / "o", root)
    assert o.overview()["items"][0]["docs"][0]["name"] == "D" and o.q("select ref from docs")[0]["ref"] is None
    # the finder itself, with the local copy and arxiv.org played by stand-ins
    seen = []

    class Web(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            seen.append((self.path, self.headers.get("User-Agent")))
            if self.path.startswith("/away"):
                self.send_response(302)
                self.send_header("Location", "http://127.0.0.1:1/else")
                self.end_headers()
                return
            if self.server.down:
                self.send_error(503)
                return
            r = (
                '<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>http://arxiv.org/abs/2611.00001v2</id><title>New\n one</title><summary>s</summary><published>2026-11-01T00:00:00Z</published><author><name>A B</name></author></entry>'
                "<entry><id>http://evil.example/abs/../../x</id><title>Odd</title><summary>s</summary><published>2026-11-01</published></entry></feed>"
            ).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(r)))
            self.end_headers()
            self.wfile.write(r)

    s = ThreadingHTTPServer(("127.0.0.1", 0), Web)
    s.down = False
    threading.Thread(target=s.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{s.server_port}/"

    class Local(Papers):
        API, PDF = base + "api?", base + "pdf/"
        up = True
        got = []

        def tool(self, do, **a):
            self.got.append((do, a))
            mk = lambda i, r, dt: dict(id=i, title="T" + i, date=dt, abstract="a", authors="A", relevance=r)
            if do == "local":
                return dict(
                    named=[mk(i, None, "2017-01-01") for i in a["ids"] if i[0] == "1"],
                    papers=[mk("2001.00001", 0, "2020-01-01"), mk("2601.00009", 0, "2026-01-09")],
                    until="2026-08-27",
                )
            if do == "rank":
                return dict(
                    papers=[
                        dict(
                            p,
                            relevance=dict(zip(("2001.00001", "2601.00009", "2611.00001"), (0.99, 0.97, 0.98))).get(
                                p["id"], 0.1
                            ),
                        )
                        for p in a["papers"]
                    ],
                    ranked=self.up,
                    why="down",
                )
            return dict(text="\\documentclass{x}\\begin{document}Hi\\end{document}")

    F = Local("/nowhere")
    t = time.time()
    ps, rem = F.find("How do lanterns work?", ["silver lantern & bridge<x>", "all:evil OR"])
    assert [p["id"] for p in ps] == ["2611.00001", "2601.00009", "2001.00001"] or {p["id"] for p in ps} == {
        "2611.00001",
        "2601.00009",
        "2001.00001",
    }
    assert (
        rem == ""
        and len(seen) == 1
        and seen[0][1] == "paper-reader/1.0"
        and ps[[p["id"] for p in ps].index("2611.00001")]["title"] == "New one"
    )
    ps, _ = F.find("What is the latest on lanterns?", ["silver lantern"])
    assert ps[0]["id"] == "2611.00001" and F.got[-2][1]["since"] and time.time() - t >= 2.9, (
        "newest first, and three seconds between requests"
    )
    k = len(seen)
    ps, rem = F.find("What is the latest secret?", ["silver lantern"], True)
    assert len(seen) == k and "stayed on this machine" in rem and all(not p.get("live") for p in ps), (
        "a private question must not leave"
    )
    ps, _ = F.find("Compare 1706.03762 with others", ["x y"], True)
    assert ps[0]["id"] == "1706.03762" and len(seen) == k
    s.down = True
    ps, rem = F.find("lanterns", ["silver lantern"])
    assert ps and "did not answer" in rem
    text, full = F.text(dict(id="2611.00001", title="T", date="d", abstract="abs", live=True))
    assert not full and "abs" in text
    F.last = 0
    assert "somewhere else" in str(trap(F.get, base + "away", 100))
    assert F.text(dict(id="../../etc", title="T", date="d", abstract="abs"))[1] is False
    c = clean_tex(
        "junk\\documentclass{a}\n\\newcommand{\\our}{FooNet\\xspace}\\begin{document}\\section{Intro}\nWe use \\our{} \\citep{a,b} at 5\\% % hidden\n\\textbf{well}~done $x_{1}$.\\end{document}\n\\section{More}Included\\begin{thebibliography}{9}\\bibitem{a} Gone\\end{thebibliography} tail"
    )
    print("  cleaned:", repr(c))
    assert (
        "FooNet at 5%" in c
        and "well done $x_{1}$." in c
        and "hidden" not in c
        and "Included" in c
        and "tail" in c
        and "Gone" not in c
        and "\\" not in c
    )


def trap(f, *a):
    try:
        f(*a)
    except Exception as e:
        return e
    raise AssertionError("went through")


def sharing():
    from heroworld.game.world import Script

    s, url = store()
    d, root = fresh(url)
    kb = d.add(dict(kind="kb", title="Open shelf"))
    d.add_doc(kb, "A", prose(300))
    pk = d.add(dict(kind="kb", title="Secret shelf", private=True))
    d.add_doc(pk, "Diary", prose(300, 5))
    pq = d.add(dict(kind="research", title="secret question", kbs=[pk]))
    work(d, Script())
    assert (
        "Secret" not in json.dumps(d.public)
        and "Diary" not in json.dumps(d.public)
        and d.q("select private from items where id=?", pq)[0]["private"] == 1
    )
    s.down = True
    try:
        d.sync()
        raise AssertionError
    except OSError:
        pass
    s.down = False
    [d.sync() for _ in range(5)]
    assert not d.overview()["unsent"]
    assert (
        s.msgs
        and all(
            m["embed"] is False and m["source"] == "hero-world" and m["external_id"] == f"item-{kb}"
            for m in s.msgs.values()
        )
        and not s.facts
        and "Diary" not in json.dumps(s.log)
    )
    ns = d.notes(kb)
    d.set_notes([ns[0]["id"], ns[1]["id"]], "keep")
    d.set_notes([ns[2]["id"]], "bin")
    p = d.notes(pk)[0]
    d.set_notes([p["id"]], "keep")
    d.sync()
    assert (
        [f["status"] for f in s.facts.values()] == ["confirmed"] * 3
        and "removed" in s.msgs[f"item-{kb}", ns[2]["id"]]["content"]
        and not any(k[0] == f"item-{pk}" for k in s.msgs)
    )
    d.set_notes([ns[0]["id"]], "bin")
    d.sync()
    d.sync()
    assert s.facts[1]["status"] == "retracted" and len(s.facts) == 3
    d.delete(pq)
    d.delete(kb)
    d.sync()
    assert not s.msgs and s.facts[2]["status"] == "confirmed"
    print("  facts", {i: f["status"] for i, f in s.facts.items()})
    d.backup_dir = root / "bk"
    d.backup()
    f = next((root / "bk").glob("desk-*.db"))
    assert (
        oct(f.stat().st_mode)[-3:] == "600"
        and D.sqlite3.connect(f).execute("select count(*) from items").fetchone()[0] == 1
    )


def backup():
    """Everything the world is made of comes back from one archive; keys, films and code stay out; a bad copy never replaces a good one."""
    import re, tarfile

    root = Path(tempfile.mkdtemp())
    d = D.Desk(root / "desk", root, "", root / "bk")
    (root / "secrets").mkdir()
    code = "".join(f.read_text() for f in CODE)
    named = set(re.findall(r'"([a-z]+\.jsonl?)"', code)) - {"state.json"}
    assert {
        "coins.jsonl",
        "deeds.jsonl",
        "made.jsonl",
        "news.json",
        "journal.json",
        "atlas.json",
        "sweep.json",
        "repairs.jsonl",
    } <= named
    state = {f: f"{f} here\n" for f in named} | {
        "hooks.py": "x",
        "quests/inbox/a.json": "{}",
        "quests/done/b.json": "{}",
        "results/c.json": "{}",
    }
    for f, t in state.items():
        (root / f).parent.mkdir(parents=True, exist_ok=True)
        (root / f).write_text(t)
    for f in ("secrets/desk_key", "llama.log", "world.py", "._journal.json"):
        (root / f).write_text("SECRET")
    (root / "link.json").symlink_to(root / "secrets/desk_key")
    d.backup()
    z = next((root / "bk").glob("world-*.tar.gz"))
    assert oct(z.stat().st_mode)[-3:] == "600" and not list((root / "bk").glob("*.tmp"))
    new = Path(tempfile.mkdtemp())
    with tarfile.open(z) as t:
        assert set(t.getnames()) == set(state), set(t.getnames()) ^ set(state)
        t.extractall(new)
    assert all((new / f).read_text() == t for f, t in state.items())
    good = z.read_bytes()
    real = tarfile.TarFile.addfile

    def full(*a):
        raise OSError("no space")

    tarfile.TarFile.addfile = full
    try:
        d.backup()
        raise AssertionError("a failed backup said nothing")
    except OSError:
        pass
    finally:
        tarfile.TarFile.addfile = real
    assert z.read_bytes() == good
    d.backup_dir = root / "not mounted" / "bk"
    try:
        d.backup()
        raise AssertionError("it wrote without its disk")
    except FileNotFoundError:
        pass
    assert not (root / "not mounted").exists()


def game():
    from heroworld.game.world import Game, Script, HEROES

    class Slow(Script):
        def take_notes(self, *a):
            time.sleep(0.06)
            return super().take_notes(*a)

    class Sage:
        """Stands in for elder.Elder: busy first."""

        why, asked = "busy", []

        def ask(self, q, private, begin):
            begin(None)
            self.asked.append((q, private))
            time.sleep(0.2)
            return "It depends.", "big"

    sage = Sage()
    d, root = fresh(papers=FakePapers(), elder=sage)
    g = Game(root, Slow(), Script(), speed=120, seed=3, roam_minutes=30, desk=d)
    ts = [threading.Thread(target=g.hero_loop, args=(h,), daemon=True) for h in HEROES] + [
        threading.Thread(target=g.direct, daemon=True)
    ]
    [t.start() for t in ts]
    kb = d.add(dict(kind="kb", title="Free shelf"))
    d.add_doc(kb, "A", prose(500))
    seen, t0 = set(), time.time()

    def until(ok, what, limit=40):
        end = time.time() + limit
        while not ok():
            s = g.state()
            seen.add(s["phase"])
            seen.update(h["doing"] for h in s["heroes"].values())
            blob = json.dumps(s)
            assert "Sealed words" not in blob and "Hidden title" not in blob, "a private item shows"
            assert time.time() < end, what
            time.sleep(0.004)
        print(f"  {what} at {time.time() - t0:.1f}s")

    until(lambda: not d.n_free, "read in free time")
    assert "study" not in seen and "reading" in seen
    k2 = d.add(dict(kind="kb", title="Urgent", prio="now"))
    d.add_doc(k2, "B", prose(1500, 4))
    until(lambda: g.phase == "study", "sent to the library")
    assert all(g.h[h]["place"] == "library" for h in HEROES)
    q = d.add(dict(kind="task", title="Quest first", how="sort", boxes={"a": "x", "b": "y"}, items=["one"], prio="now"))
    until(lambda: g.phase == "quest", "a quest interrupts reading")
    print("  busy:", bad(d.delete, q))
    until(lambda: (root / f"quests/done/desk-{q}.json").exists(), "quest done")
    until(lambda: not d.n_now, "reading finished")
    until(lambda: g.phase == "roam", "roaming again")
    r = d.add(dict(kind="research", title="Hidden title of a question", arxiv=True, private=True, prio="now"))
    r2 = d.add(dict(kind="research", title="lantern", arxiv=True, prio="now"))
    at = set()

    def looked():
        s = g.state()
        at.update((s["phase"], h["place"]) for h in s["heroes"].values() if h["doing"] == "at the computer")
        assert sum(h["doing"] == "at the computer" for h in s["heroes"].values()) < 2, "two at one computer"
        return not d.n_now

    until(looked, "two questions looked up")
    assert {p for _, p in at} == {"camp"} and {x for x, _ in at} <= {"study", "roam"}, at
    until(lambda: g.phase == "roam", "roaming after the computer")
    fr = d.add(dict(kind="research", title="river", arxiv=True))
    until(lambda: not d.n_look, "looked up in free time", 60)
    until(lambda: not d.n_free, "and read")
    assert {i["id"]: i for i in d.overview()["items"]}[fr]["done"] and g.screen is None
    e = d.add(dict(kind="research", title="Hidden title again", elder=True, private=True, prio="now"))
    time.sleep(1)
    assert g.phase == "roam" and not sage.asked and not g.urgent(), (
        "waiting for the chat model must not keep the heroes"
    )
    sage.why = ""
    d.refresh()
    until(lambda: {i["id"]: i for i in d.overview()["items"]}[e]["done"], "chat model asked")
    assert sage.asked == [("Hidden title again", True)]
    until(lambda: g.phase == "roam", "roaming after the chat model")
    p = d.add(
        dict(
            kind="task",
            title="Hidden title",
            how="sort",
            boxes={"a": "x", "b": "y"},
            items=["Sealed words one", "Sealed words two"],
            private=True,
            prio="now",
        )
    )
    until(lambda: (root / f"quests/done/desk-{p}.json").exists(), "private quest done")
    f = d.add(dict(kind="task", title="Whenever", how="write", instruction="x", items=["one"]))
    until(lambda: (root / f"quests/done/desk-{f}.json").exists(), "free task took the practice slot", 60)
    o = {i["id"]: i for i in d.overview()["items"]}
    assert o[p]["done"] and o[p]["items"][0]["result"] == "a" and o[f]["done"] and not o[f]["left"]
    g.stop = True
    g.touch()


def scripts():
    """The pages' scripts must parse: one slip and the page stays blank."""
    for f in sorted((here / "static").glob("*.js")):
        if shutil.which("node"):
            r = subprocess.run(["node", "--check", str(f)], capture_output=True, text=True)
        elif shutil.which("osascript"):
            r = subprocess.run(
                [
                    "osascript",
                    "-l",
                    "JavaScript",
                    "-e",
                    "ObjC.import('Foundation'); new Function($.NSString.stringWithContentsOfFileEncodingError("
                    + json.dumps(str(f))
                    + ", 4, null).js); 'ok'",
                ],
                capture_output=True,
                text=True,
            )
        else:
            print("  no JavaScript here, not checked:", f.name)
            continue
        assert r.returncode == 0, (f.name, r.stderr[-400:])


def web():
    r = Path(tempfile.mkdtemp()) / "hw"
    copy_game(r, "secrets", "desk", "journal.json")
    port = 18333
    settings = dict(host="127.0.0.1", port=port, model="", store="http://127.0.0.1:9", names=["Hero.test"])
    (r / "config.json").write_text(json.dumps(settings))
    p = subprocess.Popen(
        [sys.executable, "server.py", "--scripted"], cwd=r, stdout=open(r / "log", "w"), stderr=subprocess.STDOUT
    )

    def ask(m, path, body=None, h={}, raw=False):
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        c.request(
            m,
            path,
            body if raw or body is None else json.dumps(body),
            {**({} if raw else {"Content-Type": "application/json"}), **h},
        )
        x = c.getresponse()
        t = x.read()
        return x.status, t, x.headers

    try:
        for _ in range(50):
            try:
                ask("GET", "/state")
                break
            except OSError:
                time.sleep(0.1)
        key = (r / "secrets/desk_key").read_text().strip()
        assert oct((r / "secrets/desk_key").stat().st_mode)[-3:] == "600" and len(key) == 29
        names = "add text prio review delete search upload".split()
        for h in ({}, {"Cookie": "hw_desk=" + "0" * 64}, {"Cookie": "hw_desk="}, {"Cookie": "hw_desk=" + key}):
            assert all(ask("GET", x, h=h)[0] == 401 for x in ("/desk/api/all", "/desk/api/notes/1")) and all(
                ask("POST", "/desk/api/" + n, {}, h)[0] == 401 for n in names
            )
        assert (
            ask("POST", "/desk/api/login", dict(key="wrong"))[0] == 403
            and ask("POST", "/desk/api/login", dict(key=None))[0] == 403
        )
        st, _, hd = ask("POST", "/desk/api/login", dict(key=key))
        ck = hd["Set-Cookie"]
        assert st == 200 and "HttpOnly" in ck and "SameSite=Strict" in ck and key not in ck
        C = {"Cookie": ck.split(";")[0]}
        # a sign-in ends: the cookie carries its last day, and neither an old one nor one with the day moved is taken
        made = lambda until, k=key: (
            f"hw_desk={until}-"
            + hmac.new(k.encode(), b"hero-world desk session 2 until %d" % until, hashlib.sha256).hexdigest()
        )
        now, mine = int(time.time()), C["Cookie"]
        assert (
            "Max-Age=7776000" in ck
            and "Secure" not in ck
            and now + 7775000 < int(mine[8:].split("-")[0]) <= now + 7776000
        )
        st, _, hd = ask("POST", "/desk/api/login", dict(key=key), {"X-Forwarded-Proto": "https"})
        assert st == 200 and hd["Set-Cookie"].endswith("; Secure")
        old = "hw_desk=" + hmac.new(key.encode(), b"hero-world desk session 1", hashlib.sha256).hexdigest()
        moved = f"hw_desk={now + 9999999}-" + mine.split("-")[1]
        for cookie, code in (
            (mine, 200),
            (made(now + 60), 200),
            (made(now - 1), 401),
            (made(now + 60, "another key"), 401),
            (moved, 401),
            (old, 401),
        ):
            assert ask("GET", "/desk/api/all", h={"Cookie": cookie})[0] == code, cookie[:24]
        # only by an address or one of its own names: a page elsewhere whose name was pointed at this machine gets nothing
        for host, code in (
            ("evil.example", 403),
            (f"evil.example:{port}", 403),
            ("", 403),
            ("localhost", 200),
            (f"LOCALHOST:{port}", 200),
            (f"hero.test:{port}", 200),
            ("[::1]:8330", 200),
            ("192.168.1.9", 200),
        ):
            c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
            c.putrequest("GET", "/state", skip_host=True)
            c.putheader("Host", host)
            c.endheaders()
            assert c.getresponse().status == code, host
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        c.putrequest("POST", "/desk/api/add", skip_host=True)
        [c.putheader(k, v) for k, v in {**C, "Host": "evil.example", "Content-Length": "2"}.items()]
        c.endheaders(b"{}")
        assert c.getresponse().status == 403
        # what is sent as the body of a GET is not read as the next request
        hidden = b"GET /map HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n"
        s = socket.create_connection(("127.0.0.1", port), timeout=10)
        s.sendall(b"GET /inventions HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Length: %d\r\n\r\n" % len(hidden) + hidden)
        got = b""
        while d := s.recv(65536):
            got += d
        s.close()
        assert got.count(b"HTTP/1.1 ") == 1 and got.startswith(b"HTTP/1.1 200"), got[:200]
        # one address holds ten open pages at most
        open_pages = []
        try:
            for n in range(11):
                c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
                c.request("GET", "/events")
                open_pages.append(c)
                assert c.getresponse().status == (200 if n < 10 else 503), n
        finally:
            [c.close() for c in open_pages]
        assert ask("GET", "/reels/x.mp4", h={"Range": "bytes=" + "9" * 5000 + "-"})[0] == 404
        assert (
            ask("POST", "/desk/api/add", dict(kind="kb", title="x"), {**C, "Origin": "http://evil.example"})[0] == 403
        )
        assert ask("POST", "/desk/api/add", "kind=kb", {**C, "Content-Type": "text/plain"}, True)[0] == 415
        i = json.loads(
            ask(
                "POST",
                "/desk/api/add",
                dict(kind="kb", title="<img src=x onerror=alert(1)>", private=True, prio="hold"),
                {**C, "Origin": f"http://127.0.0.1:{port}"},
            )[1]
        )["id"]
        u = lambda n, data: ask("POST", "/desk/api/upload", data, {**C, "X-Kb": str(i), "X-Name": n}, True)
        assert u("..%2F..%2Fetc%2Fpasswd.txt", prose(300).encode())[0] == 200 and u("a.exe", b"MZ")[0] == 400
        big = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        big.putrequest("POST", "/desk/api/upload")
        [big.putheader(k, v) for k, v in {**C, "Content-Length": str(D.MAX_FILE + 1)}.items()]
        big.endheaders()
        assert big.getresponse().status == 413
        for n, b in (
            ("add", []),
            ("add", dict(kind="zip")),
            ("add", dict(kind="research", title="q")),
            ("add", dict(kind="research", title="q", arxiv=True)),
            ("add", dict(kind="research", title="q", elder=True)),
            ("add", dict(kind="research", title="q", data=True)),
            ("add", dict(kind="task", title="t", how="sort", items=["a"])),
            ("text", {}),
            ("prio", dict(id="x", prio="now")),
            ("review", dict(ids="ab", state="keep")),
            ("search", dict(q='" OR (', kb="a")),
            ("nope", {}),
            ("__class__", {}),
        ):
            assert ask("POST", "/desk/api/" + n, b, C)[0] in (400, 404), n
        assert (
            ask("POST", "/desk/api/search", dict(q='silver" OR ( NEAR *', kb=i), C)[0] == 200
            and json.loads(ask("GET", "/desk/api/all", h=C)[1])["items"][0]["docs"][0]["name"] == ".. .. etc passwd.txt"
        )
        assert (
            ask("POST", "/state", {})[0] == 404
            and ask("GET", "/secrets/desk_key")[0] == 404
            and ask("GET", "/desk/../secrets/desk_key")[0] == 404
            and ask("GET", "/desk")[0] == 200
        )
        for x in ("/state", "/desk", "/map"):
            assert key.encode() not in ask("GET", x)[1] and b"onerror" not in ask("GET", x)[1]
        assert key not in (r / "log").read_text() and "Traceback" not in (r / "log").read_text(), (
            r / "log"
        ).read_text()[-1500:]
    finally:
        p.terminate()
        p.wait(8)


class Gate(BaseHTTPRequestHandler):
    """Stands in for the gatekeeper, the chat page and Ollama's list of loaded models. server.mode says what goes wrong."""

    def log_message(self, *a):
        pass

    def send(self, d, code=200):
        r = json.dumps(d).encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(r)))
        self.end_headers()
        self.wfile.write(r)

    def lines(self, *L):
        for l in L:
            self.wfile.write(json.dumps(l).encode() + b"\n")
            self.wfile.flush()

    def do(self):
        s = self.server
        b = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or "null")
        p, m = self.path, s.mode
        s.log.append((self.command, p, b, dict(self.headers)))
        if p == "/api/ps":
            return self.send(dict(models=[dict(name="big:q8")] if m != "empty" else []))
        if p.startswith("/ui/") and self.headers.get("Authorization") != "Bearer topsecretkey":
            return self.send(dict(error="key"), 401)
        chat = s.home / "chats" / f"{'a' * 16}.json"
        if p == "/ui/api/chats":
            chat.write_text("{}")
            return self.send(dict(id="a" * 16))
        if p == "/ui/api/stop":
            s.halt.set()
            return self.send({})
        if p.startswith("/ui/api/chats/"):
            if self.command == "DELETE":
                if m == "nodelete":
                    return self.send(dict(error="x"), 500)
                chat.unlink(missing_ok=True)
                return self.send({})
            return self.send(
                dict(
                    messages=[
                        dict(role="user"),
                        dict(role="assistant", model="tiny" if m == "fallback" else "big:q8", content="x"),
                    ]
                )
            )
        if p == "/api/chat":
            if b.get("think") is False and m == "nothink":
                return self.send(dict(error="does not support thinking"), 400)
            self.send_response(200)
            if m == "fallback":
                self.send_header("X-Gatekeeper", "fallback tiny")
            self.end_headers()
            return self.lines(
                dict(model="big:q8", message=dict(content="Plain ")),
                dict(model="big:q8", message=dict(content="answer.")),
                dict(model="big:q8", done=True),
            )
        assert p == "/ui/api/send", p
        self.send_response(200)
        self.end_headers()
        s.halt.clear()
        say = lambda t: dict(t="token", v=t)
        if m == "error":
            return self.lines(dict(t="error", v="boom"))
        if m == "picture":
            return self.lines(dict(t="image", url="/x"))
        if m == "hangup":
            return self.lines(say("Half an ans"))
        if m in ("slow", "mute", "someone"):
            for n in range(200):
                if s.halt.wait(0.05):
                    return self.lines(dict(t="stopped"))
                if m == "someone" and n == 5:
                    (s.home / "chats/bbbb.json").write_text("{}")
                if m != "mute":
                    self.lines(say("Lanterns glow. "))
        self.lines(
            dict(t="fact", id=7), say("It is <remember>I live here"), say("</remember>the wind."), dict(t="done")
        )

    do_GET = do_POST = do_DELETE = do


def asking():
    from heroworld.game.world import Script
    from heroworld.computer.elder import Elder, NotNow, ASK, engines, card_busy
    from heroworld.computer import elder as E

    assert len(ASK.split()) > 70 and engines("none") == {}
    home = Path(tempfile.mkdtemp())
    (home / "secrets").mkdir()
    (home / "chats").mkdir()
    (home / "secrets/access_key").write_text("topsecretkey\n")
    log = home / "requests.jsonl"
    log.write_text("\n")
    g = ThreadingHTTPServer(("127.0.0.1", 0), Gate)
    g.home, g.mode, g.log, g.halt = home, "", [], threading.Event()
    threading.Thread(target=g.serve_forever, daemon=True).start()
    at = f"http://127.0.0.1:{g.server_port}"
    s, url = store()
    s.facts[7] = {}
    e = Elder(home, at, at, quiet=600, limit=2, busy=lambda: g.mode == "busy", off=["extra one"])
    d, root = fresh(url, elder=e, a_day=20)
    one = lambda i: {x["id"]: x for x in d.overview()["items"]}[i]
    ask = lambda t="Why do lanterns flicker?", **k: d.add(
        dict(dict(kind="research", title=t, elder=True, prio="now"), **k)
    )
    sent = lambda: [x for x in g.log if x[1] in ("/ui/api/send", "/api/chat")]
    step = lambda: d.do(d.take(look=True), Script(), "Fern")

    def ready():
        e.why = e.look()
        d.refresh()
        return e.why

    # it waits, and keeps nobody busy, until the card is known to be free
    q = ask()
    assert (
        d.n_now == d.n_look == 0
        and d.take() is None
        and not d.public["reading"]
        and e.need()
        and one(q)["elder"]["state"] == "todo"
        and not one(q)["done"]
    )
    old = time.time() - 5000
    mk = lambda t, **k: log.write_text(
        "\n"
        + json.dumps(
            dict(dict(front="ollama", path="/api/chat", ts=time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t))), **k)
        )
        + "\nbroken {\n"
    )
    for mode in ("busy", "empty"):
        g.mode = mode
        assert ready() and not d.n_now
        print("  waits:", e.why)
    g.mode = ""
    mk(time.time() - 60)
    assert "short while" in ready()
    mk(time.time() - 60, front="sd", path="/sdapi/v1/sd-models")
    assert not ready()
    mk(old)
    other = home / "chats/cccc.json"
    other.write_text("{}")
    assert ready()
    os.utime(other, (old, old))
    assert not ready() and d.n_now == d.n_look_now == 1 and d.public["reading"][0]["look"]
    # an answer: only the question goes out, everything is off, the chat is deleted, the unasked fact is retracted
    line = step()
    print("  tale:", line)
    x = one(q)
    assert (
        x["done"]
        and x["elder"]["text"] == "It is the wind."
        and x["elder"]["model"] == "big:q8"
        and not x["result"]
        and not d.notes(q)
    )
    b = sent()[0][2]
    assert (
        b["message"] == ASK.format(q="Why do lanterns flicker?")
        and not any(
            b[k]
            for k in (
                "run_code",
                "extra one",
                "kb",
                "arxiv",
                "map",
                "memory",
                "picture",
                "datasets",
                "agent",
                "attachments",
            )
        )
        and b["model"] == "big:q8"
        and "tools" not in b
    )
    assert (
        g.log[-1][:2] == ("DELETE", "/ui/api/chats/" + "a" * 16) and not (home / "chats" / f"{'a' * 16}.json").exists()
    )
    d.sync()
    assert s.facts[7]["status"] == "retracted" and not s.msgs and not d.elder.facts
    d.db.execute("update talks set at=at-1000")
    d.sync()
    assert s.log[-1][:2] == ("DELETE", "/conversations/gatekeeper-chat:" + "a" * 16) and not d.q(
        "select 1 from talks where clean=0"
    )
    assert not ready(), "our own question must not count as somebody's use"
    # a private one goes round the page and leaves no chat; nothing on the open page
    n = len(g.log)
    p = ask("Hidden words?", private=True)
    assert "Hidden" not in json.dumps(d.public)
    step()
    new = [x[1] for x in g.log[n:]]
    assert (
        "/api/chat" in new
        and not any("/ui/" in x for x in new)
        and sent()[-1][3]["X-Gatekeeper-Chat-Images"] == "0"
        and "tools" not in sent()[-1][2]
        and one(p)["elder"]["text"] == "Plain answer."
    )
    d.sync()
    assert "Hidden" not in json.dumps(s.log)
    g.mode = "nothink"
    p = ask("Hidden two?", private=True)
    step()
    assert one(p)["elder"]["text"] == "Plain answer."
    # a stand-in's answer and somebody else's chat: the question waits and no try is lost
    for mode, priv in (("fallback", False), ("fallback", True), ("someone", False)):
        g.mode = mode
        e.why = ""
        d.refresh()
        i = ask(private=priv)
        assert (
            step() is None
            and one(i)["elder"]["state"] == "todo"
            and not d.n_now
            and e.why
            and d.q("select tries from jobs where item=?", i)[0]["tries"] == 0
        )
        print("  waits:", e.why)
        d.delete(i)
    (home / "chats/bbbb.json").unlink()
    log.write_text("\n")
    # too slow: what is there is kept, marked as cut; nothing there, trouble, a picture, a broken line: failed after three tries, and the question ends
    g.mode = "slow"
    assert not ready()
    i = ask()
    step()
    assert one(i)["elder"]["text"].endswith("(cut short)") and any(x[1] == "/ui/api/stop" for x in g.log)
    for mode in ("error", "picture"):
        g.mode = mode
        i = ask()
        [step() for _ in range(3)]
        assert one(i)["elder"]["state"] == "failed" and one(i)["done"] and not d.n_now, mode
    g.mode = "mute"
    i = ask()
    step()
    assert "in time" in d.q("select err from jobs where item=?", i)[0]["err"]
    d.delete(i)
    g.mode = "nodelete"
    i = ask()
    step()
    assert one(i)["elder"]["text"] and d.q("select 1 from talks where clean=0")
    g.mode = ""
    d.db.execute("update talks set at=at-1000")
    d.sync()
    assert not d.q("select 1 from talks where clean=0")
    # deleted while it is asked; together with a shelf the answer does not wait for the chat model
    i = ask()
    j = d.take(look=True)
    d.delete(i)
    assert d.do(j, Script(), "Moss") is None and not d.q("select 1 from said where item=?", i)
    kb = d.add(dict(kind="kb", title="Shelf"))
    d.add_doc(kb, "A", prose(200))
    work(d, Script())
    e.why = "busy"
    d.refresh()
    i = ask("river stone", kbs=[kb])
    work(d, Script())
    x = one(i)
    assert x["done"] and "Sources" in x["result"] and x["elder"]["state"] == "todo" and not d.n_now
    assert not ready()
    step()
    assert one(i)["elder"]["text"] and one(i)["result"] == x["result"]
    # the daily limit counts failures too, survives a restart and deleted questions, and ends after a day
    used = d.q("select count(*) n from talks where at>?", time.time() - 86400)[0]["n"]
    d.a_day = used + 1
    i = ask()
    step()
    k = len(sent())
    i = ask()
    assert (
        d.asks_left() == 0
        and not d.n_now
        and d.take() is None
        and not e.need()
        and "limit" in d.overview()["elder"]["why"]
    )
    d2 = Desk(root / "desk", root, url, elder=e, a_day=used + 1)
    assert not d2.can_ask() and len(sent()) == k
    d2.db.execute("update talks set at=at-90000")
    d2.refresh()
    assert d2.can_ask() and d2.n_now == 1 and e.need()
    # the watcher wakes the heroes when the card gets free
    e.why = "busy"
    d2.refresh()
    assert not d2.n_now
    th = threading.Thread(target=e.watch, daemon=True)
    th.start()
    time.sleep(0.6)
    assert d2.n_now == 1
    e.stop = True
    assert "topsecretkey" not in json.dumps(d2.overview()) + json.dumps(d2.public) + json.dumps(s.log)


def datasets():
    from heroworld.game.world import Script
    from heroworld.computer.data_sets import DataSets
    from heroworld.computer import data_sets as S

    r = Path(tempfile.mkdtemp())
    reg = {}
    for n, rows in (
        (
            "org/lamps",
            [
                (
                    "Lanterns flicker because the wind moves the flame of the oil lamp. It&#x27;s so.",
                    "a.parquet",
                    "row 1",
                ),
                (
                    "Lanterns flicker because the wind moves the flame of the oil lamp. It&#x27;s so.",
                    "a.parquet",
                    "row 2",
                ),
                ("Cooking rice takes water.", "a.parquet", "row 3"),
            ],
        ),
        ("org/code", [("def lantern(): flicker = wind", "b.py", "row 9")]),
        ("org/big", [("x", "c", "row 1")]),
    ):
        f = r / (n.replace("/", "__") + ".db")
        c = D.sqlite3.connect(f)
        c.execute(
            "create virtual table chunks using fts5(text, source unindexed, ref unindexed, tokenize='porter unicode61')"
        )
        c.executemany("insert into chunks values(?,?,?)", rows)
        c.commit()
        c.close()
        reg[n.replace("/", "__")] = dict(name=n, db=str(f))
    reg["gone"] = dict(name="org/gone", db=str(r / "gone.db"))
    (r / "datasets.json").write_text(json.dumps(reg))
    S2 = DataSets(r / "datasets.json")
    assert set(S2.names()) == {"org/lamps", "org/code", "org/big"} and DataSets(r / "none.json").names() == {}
    ps, rem = S2.find(
        "Why do lanterns flicker?",
        ['lantern" OR * NEAR(', "wind flame"],
        ["org/lamps", "org/code", "org/gone", "../../etc"],
    )
    assert [p["dataset"] for p in ps] == ["org/lamps", "org/code"] and rem == "" and "It's so" in ps[0]["text"], (
        ps,
        rem,
    )
    assert S.searches(
        "How do I avoid a deadlock with a mutex in Rust?",
        ["Rust mutex deadlock prevention strategies here", "avoiding deadlocks mutex Rust"],
    )[0] == ["deadlock", "mutex", "rust"]
    asked = []
    S3 = DataSets(
        r / "datasets.json",
        lambda do, question, papers: (
            asked.append(papers)
            or dict(
                ranked=True, papers=[dict(id=p["id"], relevance=0.9 if "def" in p["abstract"] else 0.1) for p in papers]
            )
        ),
    )
    assert [p["dataset"] for p in S3.find("lantern flicker", [], ["org/lamps", "org/code"])[0]] == ["org/code"]

    def down(*a, **k):
        raise OSError("off")

    assert len(DataSets(r / "datasets.json", down).find("lantern flicker", [], ["org/lamps"])[0]) == 1
    S.SECS = -1
    c = D.sqlite3.connect(reg["org__big"]["db"])
    c.executemany("insert into chunks values(?,?,?)", [("many words here lantern", "c", str(i)) for i in range(30000)])
    c.commit()
    c.close()
    ps, rem = S2.find("lantern", [], ["org/big"])
    assert "Not searched to the end: org/big" in rem
    S.SECS = 15
    before = {f.name: f.read_bytes() for f in r.glob("*.db")}
    d, root = fresh(data=S2)
    one = lambda i: {x["id"]: x for x in d.overview()["items"]}[i]
    q = d.add(dict(kind="research", title="Why do lanterns in org/lamps flicker?", data=True))
    assert d.n_look == 1 and one(q)["look"]

    class No(Script):
        def pick(self, q, n):
            return []

        def search_words(self, q):
            return ["lantern flicker"]

    print("  tale:", d.do(d.take(look=True), No(), "Moss"))
    work(d, No())
    x = one(q)
    assert (
        x["done"]
        and "org/lamps, a.parquet row 1" in x["result"]
        and "Datasets looked in: org/lamps." in x["result"]
        and x["docs"][0]["ref"] == "dataset:org/lamps"
    ), x["result"]
    q = d.add(dict(kind="research", title="zzz", data=True))
    work(d, No())
    assert (
        one(q)["result"]
        == "Nothing in your datasets matches this question.\n\nNone of the datasets seemed to fit this question."
    )
    assert (
        before == {f.name: f.read_bytes() for f in r.glob("*.db")}
        and not list(r.glob("*-journal"))
        and not list(r.glob("*-wal"))
    )
    d.papers = FakePapers()
    q = d.add(dict(kind="research", title="lantern flicker", data=True, arxiv=True))
    No.pick = lambda self, q, n: ["org/lamps", "org/code"]
    work(d, No())
    x = one(q)
    assert (
        len(x["docs"]) == 5
        and len(d.q("select 1 from jobs where item=? and kind='combine'", q)) == 1
        and "abstract could" in x["result"]
        and "Datasets looked in: org/lamps, org/code." in x["result"]
    ), x


T = dict(
    backup=backup,
    asking=asking,
    datasets=datasets,
    files=files,
    reading=reading,
    lookup=lookup,
    sharing=sharing,
    game=game,
    scripts=scripts,
    web=web,
)
if __name__ == "__main__":
    for n in sys.argv[1:] or T:
        T[n]()
        print(n, "ok")
