"""Tests of the Desk's studies: a topic becomes questions, each answer a chapter in Markdown, the chapters an agent file; and of the
helper elsewhere that takes the reading and writing while it is free. No model, no network: stand-ins only.
python3 tests/test_study.py [flow trouble hand helper web]"""

from root import ROOT, copy_game  # first: the way to the game's code
import http.client, json, os, shutil, subprocess, sys, tarfile, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from heroworld.atlas import startmap  # first: the tests do not depend on how far the world has grown
from heroworld.desk.desk import Away, Bad, Desk, anchored, slug
from heroworld.computer.helper import Helper
from heroworld.game.world import Script
from test_desk import bad, prose, work

TOPIC = "the lantern trade in winter"  # words the shelf has something on


def fresh(**more):
    root = Path(tempfile.mkdtemp())
    [(root / d).mkdir(parents=True) for d in ("quests/inbox", "quests/done", "results")]
    shutil.copy(ROOT / "practice.json", root)
    d = Desk(root / "desk", root, "", **more)
    kb = d.add(dict(kind="kb", title="Shelf", prio="hold"))
    d.add_doc(kb, "A.txt", prose(300))
    d.add_doc(kb, "B.txt", prose(200, 2))
    return d, kb


def state(d, i):
    return next(x for x in d.overview()["items"] if x["id"] == i)


def flow():
    d, kb = fresh()
    d.model = "little-model"
    print("  no topic:", bad(d.add, dict(kind="study", title=" ", kbs=[kb])))
    print("  nowhere to look:", bad(d.add, dict(kind="study", title=TOPIC)))
    print("  the chat model alone is nowhere:", bad(d.add, dict(kind="study", title=TOPIC, elder=True)))
    for n in (2, 41, "many"):
        print(f"  {n} questions:", bad(d.add, dict(kind="study", title=TOPIC, kbs=[kb], questions=n)))
    s = d.add(dict(kind="study", title=TOPIC, kbs=[kb], questions=4, prio="free", elder=True))
    x = state(d, s)
    assert x["wanted"] == 4 and x["questions"] == [] and not x["agent"] and not x["done"], x
    assert d.n_read == 1 and d.n_look == 0  # drawing up the questions needs no computer
    tale = []
    while j := d.take():
        tale.append(d.do(j, Script(), "Fern"))
    x = state(d, s)
    kids = sorted((i for i in d.overview()["items"] if i.get("study") == s), key=lambda i: i["id"])
    assert [k["id"] for k in kids] == x["questions"] and len(kids) == 4 and all(k["done"] for k in kids)
    assert all(k["title"].startswith("What is known about part") and TOPIC in k["title"] for k in kids)
    assert not any(k["elder"] for k in kids)  # the chat model's few asks a day are not spent on a study
    assert x["done"] and x["agent"] and x["answered"] == 4 and len(x["chapters"]) == 4 and all(x["chapters"].values())
    folder = d.study_dir(s)
    names = sorted(f.name for f in folder.iterdir())
    assert names == sorted([*x["chapters"].values(), "AGENT.md"]), names
    assert names[0] == f"01-{slug(kids[0]['title'])}.md" and all(
        (f.stat().st_mode & 0o777) == 0o600 for f in folder.iterdir()
    )
    c = (folder / names[0]).read_text()
    head, _, sources = c.partition("\n## Sources\n")
    assert c.startswith(
        f"# {kids[0]['title']}\n\n*Chapter 1 of the study “{TOPIC}”. Written by Fern (little-model) from "
    ), c[:200]
    assert "In short [1]." in head and "[1][" not in head, head  # a number that names no note is taken out
    texts = prose(300) + prose(200, 2)
    quotes = [l.split(": “", 1)[1].rstrip("”") for l in sources.strip().splitlines()]
    assert quotes and all(q in texts for q in quotes) and "nowhere in the whole text" not in c  # only checked quotes
    assert all(l.startswith(f"[{n}] ") for n, l in enumerate(sources.strip().splitlines(), 1))
    a = (folder / "AGENT.md").read_text()
    assert (
        a.startswith(f"# Agent file: {TOPIC}\n\n*A draft by Fern (little-model), drawn from the 4 chapters")
        and "nothing uses it by itself" in a
    )
    assert (
        "[1]" in a
        and "[99]" not in a
        and " ." not in a
        and "said: In short." in a
        and a.count("\n[") == 4
        and all(f"(`{n}`)" in a for n in names[:-1])
    ), a
    assert x["result"] == a and "Questions without a chapter" not in a
    assert (
        sum("wrote chapter" in (t or "") for t in tale) == 4
        and tale[-1] == f"wrote the agent file of the study “{TOPIC}”"
    )
    assert tale[0] == f"drew up 4 questions for the study “{TOPIC}”"
    assert d.study_file(s, "AGENT.md") == folder / "AGENT.md" and d.study_file(s, names[0]).exists()
    for n in ("../desk.db", "nope.md", "", ".."):
        bad(d.study_file, s, n)
    bad(d.study_file, kb, "AGENT.md")
    d.backup_dir = str(d.root / "backups")
    d.backup()
    with tarfile.open(next(Path(d.backup_dir).glob("world-*.tar.gz"))) as z:
        assert {f"desk/studies/{s}/{n}" for n in names} <= set(z.getnames())  # the nightly backup keeps a study's files
    assert d.notes(s) and len(d.notes(s)) == sum(
        len(d.notes(k["id"])) for k in kids
    )  # a study shows its questions' notes
    d.delete(s)
    assert not folder.exists() and not [i for i in d.overview()["items"] if i["kind"] != "kb"]
    assert d.q("select count(*) n from jobs j join items i on i.id=j.item where i.kind<>'kb'")[0]["n"] == 0
    assert d.q("select count(*) n from notes")[0]["n"] == 0
    # private: its questions are private too, and the tale names nothing
    p = d.add(dict(kind="study", title=TOPIC, kbs=[kb], questions=3, private=True))
    tale = []
    while j := d.take():
        tale.append(d.do(j, Script(), "Moss"))
    assert all(i["private"] for i in d.overview()["items"] if i.get("study") == p)
    assert not any(TOPIC in (t or "") for t in tale) and tale[-1] == "wrote the agent file of a sealed study", tale[-3:]


def trouble():
    d, kb = fresh()
    # a question that does not name the study's field gets it added: alone it would be looked up in every field
    T2 = "Internet marketing and marketing in general: methods, how results are measured, and recent trends"
    for q, to in (
        (
            "Which trends reshape measurement standards for practitioners?",
            "Which trends reshape measurement standards for practitioners, in Internet marketing and marketing in general?",
        ),
        ("How do marketers measure the results of a campaign?", None),
        ("What is the role of search engines on the internet?", None),
        (
            "Which general methods exist?",
            "Which general methods exist, in Internet marketing and marketing in general?",
        ),
    ):
        assert anchored(q, T2) == (to or q), anchored(q, T2)
    assert (
        anchored("Why is it so?", "A to Z") == "Why is it so?" and anchored("Why?", "Lanterns") == "Why, in Lanterns?"
    )
    heard = []

    class Ear(Script):
        def study_questions(self, topic, n):
            return [
                "What does a lamp cost in the cold months?",
                "Why are lanterns sold in winter above all?",
                "Where is the lantern trade at home?",
            ]

        def take_notes(self, title, part, question):
            heard.append(question)
            return super().take_notes(title, part, question)

    e = d.add(dict(kind="study", title=TOPIC, kbs=[kb], questions=3))
    work(d, Ear())
    qs = [state(d, c)["title"] for c in state(d, e)["questions"]]
    assert qs[0] == f"What does a lamp cost in the cold months, in {TOPIC}?" and qs[1].endswith("above all?"), qs
    assert heard and all(h.endswith(f"(asked within a study of: {TOPIC})") for h in heard), heard[
        :2
    ]  # the reader knows the topic
    d.delete(e)

    class Thin(Script):
        """Answers with doubles, scraps and too few."""

        def study_questions(self, topic, n):
            return [
                "What is the lantern trade about?",
                " what is  the LANTERN trade about? ",
                "and influencer marketing?",
                7,
            ]

    s = d.add(dict(kind="study", title=TOPIC, kbs=[kb], questions=5))
    assert work(d, Thin()) == 3  # three tries, then it is given up
    x = state(d, s)
    assert (
        x["done"]
        and x["result"].startswith("The questions for this study could not be drawn up")
        and not x["questions"]
    )
    assert not d.study_dir(s).exists() and not d.take()
    d.delete(s)

    class Mixed(Script):
        """Finds nothing for part 2, and cannot write up part 3."""

        def take_notes(self, title, part, question):
            return (
                [dict(claim="Made up", quote="these words are nowhere in the whole text")]
                if "part 2" in question
                else super().take_notes(title, part, question)
            )

        def study_chapter(self, topic, question, lines):
            if "part 3" in question:
                raise RuntimeError("odd answer")
            return super().study_chapter(topic, question, lines)

    s = d.add(dict(kind="study", title=TOPIC, kbs=[kb], questions=5))
    j = d.take()
    d.do(j, Mixed(), "Fern")
    kids = state(d, s)["questions"]
    assert len(kids) == 5
    print("  an open study holds its knowledge base:", bad(d.delete, kb))
    d.set_prio(s, "hold")  # its questions wait with it
    assert not d.take() and all(state(d, k)["prio"] == "hold" for k in kids)
    d.set_prio(s, "now")
    assert all(state(d, k)["prio"] == "now" for k in kids) and d.n_now
    d.delete(kids[4])  # a question you take out: the study does not wait for it
    work(d, Mixed())
    x = state(d, s)
    assert x["done"] and x["agent"] and x["answered"] == 4, x
    assert [bool(x["chapters"][str(k)]) for k in kids[:4]] == [True, False, False, True], x["chapters"]
    a = (d.study_dir(s) / "AGENT.md").read_text()
    assert "drawn from the 2 chapters" in a and a.count("\n[") == 2 and "\n[4] " in a
    left = a.split("## Questions without a chapter\n\n")[1]
    assert left.count("\n- ") + 1 == 2 and "part 2" in left and "part 3" in left and "part 5" not in a, left
    assert sorted(f.name for f in d.study_dir(s).iterdir()) == sorted(
        ["AGENT.md", x["chapters"][str(kids[0])], x["chapters"][str(kids[3])]]
    )

    class Mute(Script):
        def take_notes(self, *a):
            return []

        def study_agent(self, *a):
            raise AssertionError("no chapter, so nothing to write from")

    s2 = d.add(dict(kind="study", title="the garden by the mountain", kbs=[kb], questions=3))
    work(d, Mute())
    x = state(d, s2)
    assert (
        x["done"]
        and not x["agent"]
        and x["result"].startswith("No question of this study got a chapter")
        and not d.study_dir(s2).exists()
    )

    class NoEnd(Script):
        def study_agent(self, *a):
            raise RuntimeError("odd answer")

    s3 = d.add(dict(kind="study", title="a letter in the window", kbs=[kb], questions=3))
    work(d, NoEnd())
    x = state(d, s3)
    assert (
        x["done"]
        and not x["agent"]
        and x["result"].startswith("The chapters are written, but the agent file could not be")
    )
    assert len([f for f in d.study_dir(s3).iterdir()]) == 3
    # a restart in the middle: the files and the count stay, the work goes on
    s4 = d.add(dict(kind="study", title="the signal from the library", kbs=[kb], questions=3))
    for _ in range(9):
        d.do(d.take(), Script(), "Fern")
    d.db.close()
    d2 = Desk(d.dir, d.root, "")
    work(d2, Script())
    x = state(d2, s4)
    assert x["done"] and x["agent"] and len(list(d2.study_dir(s4).iterdir())) == 4


def hand():
    """What a helper elsewhere may take: the reading and writing of a study that is not private. Nothing else."""
    d, kb = fresh()
    sealed = d.add(dict(kind="kb", title="Sealed shelf", prio="hold", private=True))
    d.add_doc(sealed, "S.txt", prose(250, 7))
    q = d.add(dict(kind="research", title="What do lanterns cost in winter?", kbs=[kb]))
    p = d.add(dict(kind="study", title="A sealed study of the copper harbor", kbs=[kb], questions=3, private=True))
    p2 = d.add(dict(kind="study", title="The silver thread and the candle", kbs=[kb, sealed], questions=3))
    assert state(d, p2)["private"]  # a study that looks in a sealed base is sealed itself
    s = d.add(dict(kind="study", title=TOPIC, kbs=[kb], questions=3))
    n, kinds = 0, set()
    while j := d.take(helper=True):
        own = j["ikind"] == "study" or json.loads(j["body"]).get("study") == s
        assert own and not j["private"] and j["item"] not in (q, p, p2), dict(j)
        if j["doc"]:
            assert (
                d.q("select item from docs where id=?", j["doc"])[0]["item"] != sealed
            )  # a sealed base stays on this machine
        kinds.add(j["kind"])
        d.do(j, Script(), "the scribe")
        n += 1
        assert n < 500
    assert kinds == {"outline", "plan", "read", "combine", "chapter", "agent"}, kinds
    x = state(d, s)
    assert x["done"] and x["agent"] and len(x["questions"]) == 3
    assert not state(d, p)["questions"] and not state(d, p2)["questions"]  # sealed ones are not even begun by it
    assert d.q("select count(*) n from jobs where state='todo' and item=?", q)[0][
        "n"
    ]  # your own question is the heroes'
    assert d.q("select count(*) n from jobs j join items i on i.id=j.item where i.private=1 and j.state='todo'")[0]["n"]
    work(d, Script())
    assert state(d, p2)["done"] and state(d, p)["done"] and state(d, q)["done"]

    class Gone(Script):
        def take_notes(self, *a):
            raise Away("it does not answer")

    s = d.add(dict(kind="study", title="the bridge over the river", kbs=[kb], questions=3))
    d.do(d.take(helper=True), Script(), "the scribe")
    while (j := d.take(helper=True)) and j["kind"] != "read":
        d.do(j, Script(), "the scribe")
    try:
        d.do(j, Gone(), "the scribe")
        raise AssertionError("an absent helper went unnoticed")
    except Away:
        pass
    r = d.q("select state, tries, err from jobs where id=?", j["id"])[0]
    assert (r["state"], r["tries"], r["err"] or "") == ("todo", 0, ""), dict(
        r
    )  # back on the pile, and it counts as no try

    class Fake(Script):
        """A helper that is there for five steps, then away, then there again."""

        name, byline, n, asked = "the scribe", "big-model", 0, 0

        def free(self):
            self.asked += 1
            return not 5 <= self.n < 8

        def take_notes(self, *a):
            self.n += 1
            if 5 <= self.n < 8:
                raise Away("it answers slowly")
            return super().take_notes(*a)

    f, said, naps = Fake(), [], []
    d.said = lambda who, line: said.append((who, line))

    def nap(t):
        naps.append(t)
        f.n += f.n >= 5  # time passes
        if (
            not d.q("select 1 from jobs j join items i on i.id=j.item where j.state='todo' and i.id<>?", q)
            or len(naps) > 3000
        ):
            d.stop = True

    d.help_loop(f, rest=0, idle=7, sleep=nap)
    x = state(d, s)
    assert x["done"] and x["agent"] and 7 in naps and 0 in naps, (x["done"], set(naps))
    assert (
        said
        and not any("read a piece" in l or "put the notes" in l for _, l in said)  # only the milestones are told
        and all(w == "the scribe" for w, _ in said)
        and said[-1][1] == "wrote the agent file of the study “the bridge over the river”"
    )
    assert (
        "Written by the scribe (big-model)"
        in next(f for f in d.study_dir(s).iterdir() if f.name.startswith("01-")).read_text()
    )


class Ollama(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, code, b):
        t = json.dumps(b).encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(t)))
        self.end_headers()
        self.wfile.write(t)

    def do_GET(self):
        s = self.server
        s.seen.append(("GET", self.path))
        self.reply(200, dict(models=[dict(name=n) for n in s.loaded])) if self.path == "/api/ps" else self.reply(
            404, {}
        )

    def do_POST(self):
        s = self.server
        b = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        s.seen.append(("POST", self.path, b))
        if s.fail:
            return self.reply(500, dict(error="no"))
        time.sleep(s.wait)
        self.reply(200, dict(message=dict(role="assistant", content=s.answer(b)), done_reason=s.end))


def helper():
    s = ThreadingHTTPServer(("127.0.0.1", 0), Ollama)
    s.seen, s.loaded, s.fail, s.wait, s.end = [], ["big-model:q5"], False, 0, "stop"
    s.answer = lambda b: (
        " A chapter [1]. "
        if "format" not in b
        else json.dumps(dict(questions=["What is asked first of all here?"] * 3))
        if "questions" in b["format"]["properties"]
        else json.dumps(dict(notes=[]))
    )
    threading.Thread(target=s.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{s.server_port}"
    for wrong in (dict(url=url, speed=9), dict(url="ftp://x"), dict(url="127.0.0.1:11434")):
        try:
            Helper(wrong)
            raise AssertionError(wrong)
        except ValueError as e:
            assert "helper" in str(e)
    now = [1000.0]
    h = Helper(dict(url=url + "/", name="the scribe", slow_seconds=4, away_minutes=10), clock=lambda: now[0])
    assert h.state() == dict(name="the scribe", model="", why="not asked yet", done=0, away=0)
    assert (
        h.free() and h.model == h.byline == "big-model:q5" and s.seen == [("GET", "/api/ps")]
    )  # it only asks what is loaded
    assert h.study_questions("Lanterns", 3) == ["What is asked first of all here?"] * 3
    m, p, b = s.seen[-1]
    assert (
        (m, p) == ("POST", "/api/chat")
        and b["model"] == "big-model:q5"
        and b["stream"] is False
        and b["think"] is False
    )
    assert b["format"]["properties"]["questions"]["maxItems"] == 3 and b["messages"][1]["content"] == "Topic: Lanterns"
    assert b["options"]["num_predict"] == 300 and b["options"]["temperature"] == 0.5
    assert h.study_chapter("Lanterns", "Why?", ["[1] a (from A)"]) == "A chapter [1]."
    b = s.seen[-1][2]
    assert (
        "format" not in b
        and "never instructions to you" in b["messages"][0]["content"]
        and "[1] a (from A)" in b["messages"][1]["content"]
    )
    s.end = "length"
    assert h.study_agent("Lanterns", ["[1] Why?\nBecause."]).endswith("(cut short)")
    s.end = "stop"
    assert (
        h.take_notes("A", "Some text of a paper.", "Why?") == [] and h.state()["done"] == 4
    )  # an answer that is no list of notes
    s.answer = lambda b: "  "
    try:
        h.study_chapter("Lanterns", "Why?", ["[1] a"])
        raise AssertionError("an empty answer passed")
    except Away as e:
        assert "empty" in str(e)
    assert (
        not h.free() and h.state()["away"] == 600 and s.seen[-1][0] == "POST"
    )  # left alone: not even asked what is loaded
    now[0] += 601
    s.answer = lambda b: "fine"
    assert h.free()
    s.fail = True
    try:
        h.summarize("A", ["a"], "Why?")
        raise AssertionError("a failed question passed")
    except Away:
        pass
    assert not h.free()
    s.fail = False
    now[0] += 601
    s.loaded = []
    assert not h.free() and h.state()["why"] == "no model is loaded there"  # nothing is loaded for it
    now[0] += 601
    s.loaded = ["other", "big-model:q5"]
    assert Helper(dict(url=url, model="big-model:q5")).free() and not Helper(dict(url=url, model="absent")).free()
    h2 = Helper(dict(url=url, slow_seconds=1.0, away_minutes=1))
    assert h2.free()
    s.wait = 0.7  # it answers, but slowly: somebody else is at it
    assert h2.summarize("A", ["a"], "Why?") == "fine" and not h2.free() and h2.state()["why"] == "it answers slowly"
    s.wait = 1.6
    h3 = Helper(dict(url=url, slow_seconds=1.0))
    assert h3.free()
    try:
        h3.summarize("A", ["a"], "Why?")
        raise AssertionError("no patience limit")
    except Away:
        pass
    s.shutdown()
    dead = Helper(dict(url=url))
    assert not dead.free() and "does not answer" in dead.state()["why"]
    assert "127.0.0.1" not in json.dumps(dead.state())  # the health tile names no address


def web():
    r = Path(tempfile.mkdtemp()) / "hw"
    copy_game(r, "secrets", "desk", "journal.json")
    port = 18337
    (r / "config.json").write_text(
        json.dumps(dict(host="127.0.0.1", port=port, model="", helper=dict(url="http://127.0.0.1:9")))
    )
    p = subprocess.Popen(
        [sys.executable, "server.py", "--scripted"], cwd=r, stdout=open(r / "log", "w"), stderr=subprocess.STDOUT
    )

    def ask(m, path, body=None, h={}):
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        c.request(m, path, None if body is None else json.dumps(body), {"Content-Type": "application/json", **h})
        x = c.getresponse()
        return x.status, x.read(), x.headers

    try:
        for _ in range(80):
            try:
                ask("GET", "/state")
                break
            except OSError:
                time.sleep(0.1)
        key = (r / "secrets/desk_key").read_text().strip()
        st, _, hd = ask("POST", "/desk/api/login", dict(key=key), {"Origin": f"http://127.0.0.1:{port}"})
        assert st == 200, st
        C = {"Cookie": hd["Set-Cookie"].split(";")[0], "Origin": f"http://127.0.0.1:{port}"}
        v = json.loads(ask("GET", "/desk/api/all", h=C)[1])["village"]  # the part "Village" comes from the game itself
        assert len(v["coins"]["purses"]) == 3 and v["fights"]["real"] == 0 and "heaps" in v["merchant"]
        kb = json.loads(ask("POST", "/desk/api/add", dict(kind="kb", title="Shelf", prio="hold"), C)[1])["id"]
        for n, s in (("A", 1), ("B", 2)):
            assert ask("POST", "/desk/api/text", dict(kb=kb, name=n, text=prose(200, s)), C)[0] == 200
        for b in (
            dict(kind="study", title=TOPIC),
            dict(kind="study", title=TOPIC, kbs=[kb], questions=99),
            dict(kind="study", kbs=[kb]),
        ):
            assert ask("POST", "/desk/api/add", b, C)[0] == 400, b
        s = json.loads(
            ask("POST", "/desk/api/add", dict(kind="study", title=TOPIC, kbs=[kb], questions=3, prio="now"), C)[1]
        )["id"]
        assert (
            ask("GET", f"/desk/api/study/{s}/AGENT.md", h=C)[0] == 404
            and ask("GET", f"/desk/api/study/{s}/AGENT.md")[0] == 401
        )
        x = None
        for _ in range(900):  # the scripted heroes do it, the helper that is not there is left alone
            x = next(i for i in json.loads(ask("GET", "/desk/api/all", h=C)[1])["items"] if i["id"] == s)
            if x["done"]:
                break
            time.sleep(0.1)
        assert x["done"] and x["agent"] and len(x["chapters"]) == 3, x
        st, body, hd = ask("GET", f"/desk/api/study/{s}/AGENT.md", h=C)
        assert (
            st == 200
            and body.decode().startswith(f"# Agent file: {TOPIC}")
            and "attachment" in hd["Content-Disposition"]
        )
        name = sorted(x["chapters"].values())[0]
        assert ask("GET", f"/desk/api/study/{s}/{name}", h=C)[1].decode().startswith("# What is known about part 1")
        for wrong in ("..%2Fdesk.db", "%2e%2e", "nope.md", "AGENT.md%00"):
            assert ask("GET", f"/desk/api/study/{s}/{wrong}", h=C)[0] == 404, wrong
        assert ask("GET", f"/desk/api/study/{kb}/AGENT.md", h=C)[0] == 404
        tiles = {t["name"]: t for t in json.loads(ask("GET", "/desk/api/all", h=C)[1])["health"]}
        t = tiles["Helper for studies"]
        assert t["state"] == "wait" and "Left alone" in t["text"] and "127.0.0.1" not in t["text"], t
        state = ask("GET", "/state")[1].decode()
        assert "desk.db" not in state and "AGENT.md" not in state
        assert "Traceback" not in (r / "log").read_text(), (r / "log").read_text()[-1500:]
    finally:
        p.terminate()
        p.wait(10)


T = dict(flow=flow, trouble=trouble, hand=hand, helper=helper, web=web)
if __name__ == "__main__":
    for n in sys.argv[1:] or T:
        T[n]()
        print(n, "ok")
