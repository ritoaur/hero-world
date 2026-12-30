"""The parts at the game's edges that nothing else tries: the tool that asks the arXiv copy, the script that checks the sites, and the
Desk's health tiles as a started game gives them. No model, no network: stand-ins only.   python3 tests/test_edges.py [papers sitecheck health]"""

from root import ROOT, code_file  # first: the way to the game's code
import contextlib, hashlib, hmac, io, json, os, shutil, socket, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

HERE = ROOT

LIBRARY = """
import json, os
STOP, ASK = {"the", "of", "is"}, {"what", "how"}
P = {i: dict(id=i, title="Paper " + i, abstract="About " + i, date="2026-11-0" + str(n), authors=["A. Author"], relevance=None, more="left out")
     for n, i in enumerate(("a", "b", "c", "d"), 1)}
LOG = os.path.join(os.path.dirname(__file__), "calls.jsonl")
def note(*a):
    with open(LOG, "a") as f:
        f.write(json.dumps(a) + "\\n")
def paper(i):
    return P.get(i)
def search(q, n, since=None):
    note("search", q, n, since)
    if "boom" in q:
        raise RuntimeError("the index is down")
    return [P["b"], P["a"]][:n]
def _candidates(t, n, low, high):
    note("candidates", t, n)
    if "boom" in t:
        raise RuntimeError("the index is down")
    return [P["a"], P["c"], P["d"]]
class _db:
    def __enter__(self):
        return self
    def __exit__(self, *a):
        return False
    def execute(self, q):
        return self
    def fetchone(self):
        return ("2026-12-01",)
def rerank(question, papers):
    if question == "no reranker":
        raise RuntimeError("the reranker does not answer")
    return [dict(p, relevance=round(1 - n / 10, 1)) for n, p in enumerate(reversed(papers))]
def text(i):
    return "The whole text of " + i
"""


def papers():
    """paper_tool.py as papers.py runs it: a process of its own, one JSON request in, one JSON answer out."""
    root = Path(tempfile.mkdtemp())
    (root / "lib").mkdir()
    (root / "lib/arxivdb.py").write_text(LIBRARY)

    def ask(**k):
        p = subprocess.run(
            [sys.executable, "-I", "-B", str(code_file("paper_tool.py"))],
            input=json.dumps(dict(root=str(root), **k)),
            capture_output=True,
            text=True,
            timeout=60,
        )
        return p.returncode, (json.loads(p.stdout) if p.returncode == 0 else p.stderr)

    calls = lambda: [json.loads(l) for l in (root / "lib/calls.jsonl").read_text().splitlines()]
    # a question with two search phrases: papers that have all the words first, then by the rare words; each search's best first
    code, got = ask(do="local", ids=["d", "nothing"], phrases=["What is the speed of the solar wind", "wind speed"])
    assert code == 0 and [p["id"] for p in got["named"]] == ["d"] and got["until"] == "2026-12-01"
    assert [p["id"] for p in got["papers"]] == ["b", "a", "c", "d"] and set(got["papers"][0]) == {
        "id",
        "title",
        "abstract",
        "date",
        "authors",
        "relevance",
    }
    said = calls()
    assert ["search", '"speed" AND "solar" AND "wind"', 6, None] in said and [
        "search",
        '"wind" AND "speed"',
        6,
        None,
    ] in said
    assert sum(c[0] == "candidates" for c in said) == 2
    # only the newest: nothing but the papers with all the words, more of them, and the date goes along
    (root / "lib/calls.jsonl").unlink()
    code, got = ask(do="local", ids=[], phrases=["solar wind speed"], since="2026-11-01")
    assert code == 0 and [p["id"] for p in got["papers"]] == ["b", "a"]
    assert calls() == [["search", '"solar" AND "wind" AND "speed"', 12, "2026-11-01"]]
    # one phrase of a single word is not searched for all its words; a search that fails is left out, the others count
    (root / "lib/calls.jsonl").unlink()
    code, got = ask(do="local", ids=[], phrases=["boom boom", "solar wind"])
    assert code == 0 and [p["id"] for p in got["papers"]] == ["b", "a", "c", "d"]
    assert not [c for c in calls() if c[0] == "search" and "boom" in c[1]]
    # every search failing is said, not hidden behind an empty list
    code, got = ask(do="local", ids=[], phrases=["boom boom", "big boom now"])
    assert code != 0 and "every search failed" in got and "the index is down" in got
    # fitting the papers to the question; without the reranker they keep their order and it says why
    some = [dict(id="a"), dict(id="b")]
    code, got = ask(do="rank", question="solar wind", papers=some)
    assert (
        code == 0 and got["ranked"] and [(p["id"], p["relevance"]) for p in got["papers"]] == [("b", 1.0), ("a", 0.9)]
    )
    code, got = ask(do="rank", question="no reranker", papers=some)
    assert code == 0 and not got["ranked"] and got["papers"] == some and "does not answer" in got["why"]
    code, got = ask(do="text", id="c")
    assert code == 0 and got == dict(text="The whole text of c")
    code, got = ask(do="delete everything")
    assert code != 0  # there is no such request
    shutil.rmtree(root)
    print("  asked 9 times: searches, the newest only, failures said, ranking with and without the reranker")


RULES = """# what must hold
## defaults
expect: 200
max_seconds: 5
cert_days: 14
server: web-one

## front page
url: https://shop.example.test/
contains: Welcome

## old address
url: https://shop.example.test/old
expect: 301
goes_to: https://shop.example.test/new

## notes
url: https://notes.example.test/
server: web-two
server_ip: 192.0.2.7
"""


def sitecheck():
    """check_sites.py: the rules as read from sites.md, and each thing that can be wrong with a page, on stand-ins for the network."""
    from heroworld.outside import check_sites as C

    rules = C.load(RULES)
    assert [r["name"] for r in rules] == ["front page", "old address", "notes"]
    assert rules[0] == dict(
        name="front page",
        url="https://shop.example.test/",
        contains="Welcome",
        expect="200",
        max_seconds="5",
        cert_days="14",
        server="web-one",
    )
    assert rules[1]["expect"] == "301" and rules[2]["server"] == "web-two" and rules[2]["server_ip"] == "192.0.2.7"

    world = dict(ip="203.0.113.5", days=60, own=60, status=200, body="<h1>Welcome</h1>", to=None, wait=0.0, down=None)
    asked = []

    class Line:
        def close(self):
            pass

    def tls(ip, host):
        asked.append(("tls", ip, host))
        if world["down"] == ip:
            e = OSError("x")
            e.verify_message = "certificate has expired"
            raise e
        return Line(), world["own"] if ip == "192.0.2.7" else world["days"]

    class Answer:
        status = property(lambda s: world["status"])

        def read(self, n):
            time.sleep(world["wait"])
            return world["body"].encode()

        def getheader(self, k):
            return world["to"] if k == "Location" else None

    class Connection:
        def __init__(self, host, timeout=0):
            self.host = host

        def request(self, how, path, headers=None):
            asked.append((how, self.host, path))

        def getresponse(self):
            return Answer()

        def close(self):
            pass

    real = C.public_ip, C.tls, C.http.client.HTTPSConnection
    C.public_ip, C.tls, C.http.client.HTTPSConnection = (lambda host: world["ip"]), tls, Connection
    try:
        front, old, notes = rules
        bad, got = C.check(front)
        assert bad == [] and got[0] == "200" and got[2] == "cert 60d" and ("GET", "shop.example.test", "/") in asked
        assert not [a for a in asked if a[0] not in ("tls", "GET")]  # it only looks
        tried = lambda r, **k: C.check(r)[0] if not world.update(k) else None
        assert tried(front, status=503) == ["status 503, expected 200"]
        assert tried(front, status=200, body="Sorry") == ["page does not contain 'Welcome'"]
        assert tried(front, body="Welcome", days=3) == ["certificate has 3 days left"]
        assert tried(dict(front, max_seconds="0.05"), days=60, wait=0.2)[0].startswith("slow: 0.")
        assert tried(front, wait=0.0, ip=None) == ["the name has no public address"]
        assert tried(front, ip="203.0.113.5", down="203.0.113.5") == ["no answer: certificate has expired"]
        assert tried(old, down=None, status=301, to="https://shop.example.test/new") == []
        assert tried(old, to="https://elsewhere.example.test/") == ["redirects to https://elsewhere.example.test/"]
        # the server's own certificate, behind the one the visitors see
        bad, got = C.check(dict(notes)) if not world.update(status=200, to=None) else None
        assert bad == [] and got[-1] == "server cert 60d" and ("tls", "192.0.2.7", "notes.example.test") in asked
        assert tried(notes, own=2) == ["server's certificate has 2 days left"]
        assert tried(notes, own=60, down="192.0.2.7") == ["server's certificate: certificate has expired"]
        # the whole run: one line a rule, one alarm for a server whose pages all fail, and the exit code
        world.update(down=None, status=200, body="Welcome", to="https://shop.example.test/new")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = C.main(RULES)
        lines = out.getvalue().splitlines()
        assert code == 1 and lines[0].startswith("ok   front page") and lines[1].startswith("FAIL old address")
        assert (
            "status 200, expected 301" in lines[1]
            and lines[-1] == "2 of 3 rules pass"
            and not [l for l in lines if "ALARM" in l]
        )
        world.update(status=500)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = C.main(RULES)
        lines = out.getvalue().splitlines()
        assert code == 1 and lines[-1] == "0 of 3 rules pass"
        assert [l for l in lines if "ALARM" in l] == [
            "ALARM: every page on web-one fails, so this is one alarm for web-one"
        ]
        world.update(status=200)
        just = RULES.split("## old address")[0] + "## notes" + RULES.split("## notes")[1]
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = C.main(just)
        assert code == 0 and out.getvalue().splitlines()[-1] == "2 of 2 rules pass"
    finally:
        C.public_ip, C.tls, C.http.client.HTTPSConnection = real
    print("  3 rules read; 11 ways a page can be wrong or right; a whole run with its alarm and exit code")


def kept():
    """kept.py: one answer for all who ask while it holds; a new one for a new key or after its age; never two built side by side."""
    import threading
    from heroworld.kept import Kept

    made, key = [], [1]

    def make():
        made.append(key[0])
        time.sleep(0.05)
        return b"answer %d" % len(made)

    k = Kept(make, lambda: key[0])
    assert k() == k() == b"answer 1" and made == [1]
    key[0] = 2
    assert k() == b"answer 2" and k() == b"answer 2" and made == [1, 2]  # a new key: built anew, once
    key[0] = 3
    got = []
    ts = [threading.Thread(target=lambda: got.append(k())) for _ in range(12)]
    [t.start() for t in ts]
    [t.join(5) for t in ts]
    assert got == [b"answer 3"] * 12 and made == [1, 2, 3], (got, made)  # twelve ask at once: built once
    a = Kept(make, lambda: 0, age=0.2)
    one = a()
    assert a() == one
    time.sleep(0.25)
    assert a() != one and a() == a()  # too old: built anew, then kept again

    made.clear()
    key[0] = 0
    c = Kept(make, lambda: key[0], least=0.4)  # a key that changes with every asking: still not built without end
    t0 = time.time()
    for i in range(1, 4):
        key[0] = i
        assert c() == b"answer %d" % i  # never an older answer than the key asked with
    assert time.time() - t0 >= 0.8 and len(made) == 3, (time.time() - t0, made)

    def broken():
        raise OSError("no")

    b = Kept(broken, lambda: 0)
    for _ in range(2):
        try:
            b()
            assert False
        except OSError:
            pass  # what could not be built is not kept: the next one who asks tries again
    print("  one answer for all who ask; a new one for a new key or after its age; twelve at once build it once")


def health():
    """The Desk's health tiles as a started game gives them: a copy of the code in a folder of its own, scripted heroes, its own key.

    And the watch page's two big answers from the same game: kept between changes, and still fresh on the live line."""
    root = Path(tempfile.mkdtemp()) / "game"
    keep = lambda d, names: [
        n
        for n in names
        if n.startswith(("test_", ".", "__pycache__")) or n.endswith((".json", ".jsonl", ".log", ".md"))
    ]
    shutil.copytree(HERE, root, ignore=keep)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    backups = root.parent / "backups"
    backups.mkdir()
    (backups / "world-2026-12-24.tar.gz").write_bytes(b"")
    os.utime(backups / "world-2026-12-24.tar.gz", (time.time() - 3 * 3600,) * 2)
    (root / "config.json").write_text(json.dumps(dict(host="127.0.0.1", port=port, backup_dir=str(backups))))
    (root / ".git/refs/heads").mkdir(parents=True)
    (root / ".git/HEAD").write_text("ref: refs/heads/trial\n")
    (root / ".git/refs/heads/trial").write_text("abc1234def5678\n")
    log = open(root.parent / "out.log", "w")
    game = subprocess.Popen(
        [sys.executable, "-B", "server.py", "--scripted"], cwd=root, stdout=log, stderr=subprocess.STDOUT
    )
    base = f"http://127.0.0.1:{port}"
    try:
        for _ in range(100):
            try:
                urllib.request.urlopen(base + "/state", timeout=2).read()
                break
            except OSError:
                assert game.poll() is None, (root.parent / "out.log").read_text()[-600:]
                time.sleep(0.2)
        try:
            urllib.request.urlopen(base + "/desk/api/all", timeout=5)
            assert False, "the Desk's data was given without the key"
        except urllib.error.HTTPError as e:
            assert e.code == 401
        key = (root / "secrets/desk_key").read_text().strip().encode()  # this trial's own, made a moment ago
        until = int(time.time()) + 600
        cookie = (
            f"hw_desk={until}-"
            + hmac.new(key, b"hero-world desk session 2 until %d" % until, hashlib.sha256).hexdigest()
        )
        ask = urllib.request.Request(base + "/desk/api/all", headers={"Cookie": cookie})
        tiles = json.load(urllib.request.urlopen(ask, timeout=10))["health"]
        get = lambda p: urllib.request.urlopen(base + p, timeout=5).read()
        states = [json.loads(get("/state")) for _ in range(40)]
        assert all(s["heroes"] and s["build"] and s["mind"]["state"] == "scripted" for s in states)
        vers = [s["ver"] for s in states]
        assert vers == sorted(vers), vers  # never an older state after a newer one
        stamps = len({(s["ver"], s["now"]) for s in states})
        assert stamps < 40, "every one of 40 states asked in a row was built anew"
        maps = [get("/map") for _ in range(5)]
        assert json.loads(maps[0])["areas"] == states[-1]["growth"]["areas"] and len(maps[0]) > 1000
        with urllib.request.urlopen(base + "/events", timeout=10) as line:
            first = line.readline()
            assert first.startswith(b"data: {") and line.readline() == b"\n"
            live = json.loads(first[6:])
            assert live["viewers"] == 1 and live["ver"] >= vers[-1], (live["viewers"], live["ver"], vers[-1])
    finally:
        game.terminate()
        game.wait(10)
        log.close()
    assert [t["name"] for t in tiles] == [
        "The game",
        "The heroes' model",
        "The OCR model",
        "Helper for studies",
        "Documents",
        "Backup",
        "Shared store",
        "Watch",
        "Dream reels",
        "News reels",
    ]
    assert all(
        set(t) == {"name", "state", "text"} and t["state"] in ("ok", "wait", "warn", "off") and t["text"] for t in tiles
    )
    by = {t["name"]: (t["state"], t["text"]) for t in tiles}
    assert by["The game"] == ("ok", "Started 0 minutes ago, version abc1234 on trial")
    assert by["The heroes' model"] == ("off", "No model is set: the heroes follow a simple script.")
    made = (
        "The last nightly copy of the world and the Desk was made "  # the one put there, or the game's own first copy
    )
    assert by["Backup"] in (("ok", made + "3 hours ago."), ("ok", made + "0 minutes ago.")), by["Backup"]
    for name in ("The OCR model", "Shared store", "Watch", "Dream reels", "News reels"):
        assert by[name][0] == "off", (name, by[name])  # whatever reaches beyond the folder is off until it is set
    assert by["Documents"][0] in ("wait", "off") and "could not be looked at" not in json.dumps(tiles)
    shutil.rmtree(root.parent)
    print(f"  {len(tiles)} tiles from a started game:", {t["name"]: t["state"] for t in tiles})
    print(f"  40 states asked in a row, builds: {stamps}; the map and the live line answer")


def restart():
    """The Desk's part "Settings" on a started game: a change goes into config.json, and the game starts anew with it at a calm moment."""
    root = Path(tempfile.mkdtemp()) / "game"
    keep = lambda d, names: [
        n
        for n in names
        if n.startswith(("test_", ".", "__pycache__")) or n.endswith((".json", ".jsonl", ".log", ".md"))
    ]
    shutil.copytree(HERE, root, ignore=keep)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    first = dict(host="127.0.0.1", port=port, speed=40, roam_minutes=10)
    (root / "config.json").write_text(json.dumps(first))
    log = open(root.parent / "out.log", "w")
    game = subprocess.Popen(
        [sys.executable, "-B", "server.py", "--scripted"], cwd=root, stdout=log, stderr=subprocess.STDOUT
    )
    base = f"http://127.0.0.1:{port}"

    def up():
        for _ in range(150):
            try:
                return urllib.request.urlopen(base + "/state", timeout=2).read()
            except OSError:
                assert game.poll() is None, (root.parent / "out.log").read_text()[-600:]
                time.sleep(0.2)
        raise AssertionError("the game did not come up")

    try:
        up()
        try:
            urllib.request.urlopen(base + "/desk/api/settings", timeout=5)
            assert False, "the settings were given without the key"
        except urllib.error.HTTPError as e:
            assert e.code == 401
        key = (root / "secrets/desk_key").read_text().strip().encode()  # this trial's own, made a moment ago
        until = int(time.time()) + 600
        cookie = (
            f"hw_desk={until}-"
            + hmac.new(key, b"hero-world desk session 2 until %d" % until, hashlib.sha256).hexdigest()
        )

        def ask(path, body=None, origin=None):
            h = {"Cookie": cookie, **({"Content-Type": "application/json"} if body is not None else {})}
            if origin:
                h["Origin"] = origin
            r = urllib.request.Request(
                base + "/desk/api/" + path, json.dumps(body).encode() if body is not None else None, h
            )
            try:
                return json.load(urllib.request.urlopen(r, timeout=10))
            except urllib.error.HTTPError as e:
                return dict(json.load(e), code=e.code)

        by = lambda o: {r["name"]: r for g in o["groups"] for r in g["fields"]}
        o = ask("settings")
        born = o["born"]
        assert o["mode"] == "edit" and o["waits"] == [] and by(o)["roam_minutes"]["value"] == 10
        assert ask("settings", {"set": {"mind.server": "/bin/sh"}})["code"] == 400
        assert ask("settings", {"set": {"roam_minutes": 4}}, origin="http://elsewhere.example")["code"] == 403
        assert json.loads((root / "config.json").read_text()) == first  # refused: nothing written
        o = ask("settings", {"set": {"roam_minutes": 4, "mind.name": "Trial"}})
        assert o["saved"] is True and set(o["waits"]) == {"roam_minutes", "mind.name"} and o["copies"] == 1, o["waits"]
        assert json.loads((root / "config.json").read_text()) == dict(first, roam_minutes=4, mind=dict(name="Trial"))
        assert json.loads(up())["mind"]["name"] != "Trial"  # written, but the running game is as it was
        assert ask("restart", {"cancel": "true"})["code"] == 400 and ask("settings")["restart"] == dict(state="idle")
        o = ask("restart", {})
        assert o["restart"]["state"] == "waiting", o["restart"]
        o = ask("restart", {"cancel": True})  # within the second before the first look for a calm moment
        assert o["restart"]["state"] == "idle" and o["born"] == born, o["restart"]
        time.sleep(1.5)
        assert ask("settings")["born"] == born  # called off: the game goes on
        assert ask("restart", {})["restart"]["state"] == "waiting"
        for _ in range(240):  # a calm moment comes within the quest in play, at this speed in well under a minute
            time.sleep(0.5)
            try:
                o = ask("settings")
            except OSError:
                continue  # between the two lives of the game
            if o.get("born", born) != born:
                break
        else:
            raise AssertionError("no new start in two minutes: " + (root.parent / "out.log").read_text()[-400:])
        assert game.poll() is None  # the same process, begun anew
        assert o["waits"] == [] and o["restart"] == dict(state="idle") and by(o)["roam_minutes"]["value"] == 4
        assert json.loads(up())["mind"]["name"] == "Trial"
        text = (root.parent / "out.log").read_text()
        assert "Starting anew, as asked on the Desk." in text and "Traceback" not in text, text[-600:]
    finally:
        game.terminate()
        game.wait(10)
        log.close()
    shutil.rmtree(root.parent)
    print("  a change written, refused ones not; the game began anew with it and is the same process")


T = {"papers": papers, "sitecheck": sitecheck, "kept": kept, "health": health, "restart": restart}
for n in sys.argv[1:] or T:
    T[n]()
    print(n, "ok", flush=True)
