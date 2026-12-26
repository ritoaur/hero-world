"""The Desk's part "Settings" (settings.py): what it lists, what it hides, and what it writes to config.json.

    python3 tests/test_settings.py            all groups
    python3 tests/test_settings.py save       one group
The restart that the page asks for is tried on a started game in test_edges.py (group restart)."""

from root import ROOT  # first: the way to the game's code
import ast, json, os, socket, stat, sys, tempfile, time
from pathlib import Path

from heroworld.desk import settings
from heroworld.desk.desk import Bad
from heroworld.desk.settings import Panel, FIELDS, BY

HERE = ROOT


def delivered():
    """The settings as server.py delivers them, read from its text: starting the server is not needed for it."""
    for n in ast.parse((HERE / "server.py").read_text()).body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "CFG":
            return {k.arg: ast.literal_eval(k.value) for k in n.value.keywords}
    raise AssertionError("server.py has no CFG any more")


D = delivered()


def panel(given=None, mode="edit", running=None):
    root = Path(tempfile.mkdtemp())
    if given is not None:
        (root / "config.json").write_text(json.dumps(given))
    return Panel(root, D, dict(D, **(given or {}) if running is None else running, desk_settings=mode), 1.0), root


def no(p, changes, word):
    try:
        p.save(changes)
    except Bad as e:
        assert word in str(e), (word, str(e))
        return str(e)
    raise AssertionError(f"saved, but should have been refused: {changes}")


def listed():
    """Every setting of the game is on the page and in the manual, and nothing is on the page that the game does not know."""
    tops = {f.name.split(".")[0] for f in FIELDS}
    assert tops == set(D), (sorted(tops - set(D)), sorted(set(D) - tops))
    assert len(BY) == len(FIELDS) and all(
        f.help and f.kind in ("text", "int", "number", "bool", "list", "json") for f in FIELDS
    )
    manual = (HERE / "MANUAL.md").read_text()
    missing = [n for n in D if f"`{n}`" not in manual and not (n.startswith("news_") and "`news_*`" in manual)]
    assert not missing, f"not in MANUAL.md: {missing}"
    for f in FIELDS:
        if "." not in f.name:  # the kind on the page fits what the game delivers
            want = dict(text=str, int=int, number=(int, float), bool=bool, list=list, json=(dict, type(None)))[f.kind]
            assert isinstance(D[f.name], want), (f.name, f.kind, D[f.name])
    p, _ = panel()
    o = p.overview()
    assert o["mode"] == "edit" and o["waits"] == [] and o["copies"] == 0 and o["restart"] == dict(state="idle")
    rows = [r for g in o["groups"] for r in g["fields"]]
    assert len(rows) == len(FIELDS) and all(g["fields"] for g in o["groups"])
    assert all(not r["set"] and r["value"] == r["delivered"] for r in rows if r["lock"] != "secret")
    by = {r["name"]: r for r in rows}
    assert by["mind.port"]["delivered"] == 11479 and by["port"]["value"] == 8330 and by["night"]["value"] is None
    print(f"  {len(FIELDS)} settings in {len(o['groups'])} groups, all of the game's and all in the manual")


def shown():
    """A key or a password never reaches the page; what decides which programs run is shown and locked."""
    given = dict(
        port=8331,
        ntfy="https://ntfy.example/secret-topic-1",
        store="postgresql://me:hunter2-word@db.example/notes",
        mind=dict(name="Qwen", env=dict(HF_TOKEN="hf_secret-3", MESA="1"), server="/opt/llama-server"),
        drills=dict(database="postgresql://me@db.example/d", passfile="/srv/me/.pgpass-4"),
        gauges=dict(url="http://127.0.0.1:8787/api/state"),
        coins=dict(compass=3, patience=2),
    )
    p, _ = panel(given)
    o = p.overview()
    text = json.dumps(o)
    for secret in ("secret-topic-1", "hunter2-word", "hf_secret-3", ".pgpass-4"):
        assert secret not in text, secret
    by = {r["name"]: r for g in o["groups"] for r in g["fields"]}
    for n in ("ntfy", "store", "mind.env", "drills"):
        assert by[n]["lock"] == "secret" and by[n]["set"] and "value" not in by[n] and "delivered" not in by[n], n
    assert by["mind.server"]["lock"] == "runs" and by["mind.server"]["value"] == "/opt/llama-server"
    assert by["desk_settings"]["lock"] == "file" and by["mind.name"]["lock"] == "" and by["gauges"]["lock"] == ""
    assert by["coins"]["lock"] == "" and by["coins"]["value"] == dict(
        compass=3, patience=2
    )  # words that only look alike
    assert by["port"]["set"] and by["port"]["value"] == 8331 and by["port"]["delivered"] == 8330
    hidden = dict(  # where keys also sit: after the ? of an address, in a variable, after an argument that names one
        store="https://notes.example/in?token=secret-5",
        news_url="http://127.0.0.1:9/x?page=2&api_key=secret-6",
        gauges=dict(url="http://127.0.0.1:8787/api/state?sig=secret-7"),
        news_pictures="APIKEY=secret-8",
        mind=dict(args=["--port", "1", "--api-key", "secret-9"], env=dict(HEADER="Bearer secret-10")),
        chat_off=["-token", "secret-11"],
        disks=["/", "https://secret-13@git.example/x"],
        names=["redis://:secret-14@cache.example"],
        errands=dict(kinds=dict(a=dict(action="Authorization: Basic c2VjcmV0LTEy"))),
    )
    ph, _ = panel(hidden, mode="all")
    oh = ph.overview()
    assert not [n for n in range(5, 15) if f"secret-{n}" in json.dumps(oh)] and "c2VjcmV0LTEy" not in json.dumps(oh)
    byh = {r["name"]: r for g in oh["groups"] for r in g["fields"]}
    names = (
        "store",
        "news_url",
        "gauges",
        "news_pictures",
        "mind.args",
        "mind.env",
        "chat_off",
        "errands",
        "disks",
        "names",
    )
    for v in (  # names and shapes a key hides in, one by one
        dict(PGPASSWORD="x"),
        dict(MYSQL_PWD="x"),
        dict(secretKey="x"),
        dict(accessKey="x"),
        dict(passphrase="x"),
        ["-hft", "x"],
        ["-H", "X-Api-Key: x"],
        "http://h.example/x?pwd=1",
        "https://hooks.example/services/T01ABCDEF23/B04GHIJKL56/abcdefghij1234567890ABCD",
    ):
        assert settings.holds_secret(v), v
    for v in (
        dict(compass=1, monkey=2, patience=3, keep=4, signal=5),
        "/models/Meta-Llama-3-8B-Instruct-Q8_0-GGUF/m.gguf",
        ["-ngl", "99"],
    ):
        assert not settings.holds_secret(v), v
    assert all(byh[n]["lock"] == "secret" for n in names), [n for n in names if byh[n]["lock"] != "secret"]
    plain = dict(  # and what only looks alike stays on the page
        store="https://notes.example/in?page=2&sort=author",
        gauges=dict(url="http://127.0.0.1:8787/api/state", limits=dict(slow_ms=900)),
        mind=dict(
            args=["-ngl", "99", "--keep", "4"], env=dict(MESA_VK_DEVICE_SELECT="1002:73ff", GGML_VK_VISIBLE_DEVICES="0")
        ),
        errands=dict(
            kinds=dict(picture=dict(action="paint a picture", bell="The basic idea: whoever is free may paint"))
        ),
        night=dict(timezone="Europe/Lisbon"),
    )
    byp = {r["name"]: r for g in panel(plain, mode="all")[0].overview()["groups"] for r in g["fields"]}
    assert all(byp[n]["lock"] == "" for n in ("store", "gauges", "mind.args", "mind.env", "errands", "night")), byp
    pb, rb = panel()
    (rb / "config.json").write_text("{ not json")
    for f in (pb.overview, lambda: pb.save({"roam_minutes": 3})):
        try:
            f()
            assert False
        except Bad as e:
            assert "cannot be read" in str(e)
    assert (rb / "config.json").read_text() == "{ not json"  # a file that cannot be read is not written over
    p, _ = panel(given, mode="all")
    by = {r["name"]: r for g in p.overview()["groups"] for r in g["fields"]}
    assert (
        by["mind.server"]["lock"] == "" and by["mind.env"]["lock"] == "secret" and by["desk_settings"]["lock"] == "file"
    )
    p, _ = panel(given, mode="view")
    locks = {r["lock"] for g in p.overview()["groups"] for r in g["fields"]}
    assert locks == {"view", "secret", "file"}, locks
    p, _ = panel(dict(port=8331), running=dict(port=8330))  # the file says more than the game runs with
    assert p.overview()["waits"] == ["port"]
    try:
        panel(mode="everything")
        assert False
    except SystemExit as e:
        assert "desk_settings" in str(e)
    print("  keys and passwords stay off the page; programs are locked unless desk_settings is all")


def save():
    """A change is written whole, readable by the owner only, with the file as it was beside it."""
    given = dict(port=8331, mind=dict(name="Qwen", extra="kept"), names=["a.example"])
    p, root = panel(given)
    f = root / "config.json"
    assert p.save({"port": 8331}) is False and p.copies() == []  # nothing new: nothing written
    assert (
        p.save({"roam_minutes": 3, "mind.name": " Fable ", "mind.card": "0x73ff", "names": ["b.example ", "c.example"]})
        is True
    )
    now = json.loads(f.read_text())
    assert now == dict(
        port=8331,
        mind=dict(name="Fable", extra="kept", card="0x73ff"),
        names=["b.example", "c.example"],
        roam_minutes=3,
    )
    assert stat.S_IMODE(f.stat().st_mode) == 0o600 and not list(root.glob("*.tmp"))
    (c,) = p.copies()
    assert json.loads(c.read_text()) == given and stat.S_IMODE(c.stat().st_mode) == 0o600
    o = p.overview()
    assert set(o["waits"]) == {"roam_minutes", "mind.name", "mind.card", "names"} and o["copies"] == 1
    assert p.save({"roam_minutes": 10, "mind.card": "", "mind.name": None}) is True  # as delivered again, and emptied
    now = json.loads(f.read_text())
    assert now == dict(port=8331, mind=dict(extra="kept"), names=["b.example", "c.example"], roam_minutes=10), now
    assert p.save({"night": {"timezone": "Europe/Lisbon", "reel": True}, "speed": 2.5, "run_unwatched": False}) is True
    now = json.loads(f.read_text())
    assert (
        now["night"] == {"timezone": "Europe/Lisbon", "reel": True}
        and now["speed"] == 2.5
        and now["run_unwatched"] is False
    )
    assert p.save({"night": None}) is True and json.loads(f.read_text())["night"] is None
    p2, root2 = panel()  # no file yet: the first save makes it, and there is nothing to copy
    assert p2.save({"max_viewers": 5}) is True and json.loads((root2 / "config.json").read_text()) == dict(
        max_viewers=5
    )
    assert p2.copies() == [] and p2.save({"max_viewers": 30}) is True and len(p2.copies()) == 1
    assert json.loads((root2 / "config.json").read_text()) == dict(
        max_viewers=30
    )  # once named in the file, it stays named
    before = len(p.copies())
    assert p.save({"viewers_each": 8}) and p.save({"viewers_each": 9}) and p.save({"viewers_each": 10})
    assert len(p.copies()) == before + 3, [c.name for c in p.copies()]  # saved within one second: each copy is its own
    for i in range(settings.KEEP + 4):  # old copies do not pile up
        (root / f"config.json.before-20200101-0000{i:02d}").write_text("{}")
    assert p.save({"viewers_each": 7}) is True and len(p.copies()) == settings.KEEP
    pa, ra = panel(dict(mind=dict(server="llama-server")), mode="all")
    assert pa.save(
        {
            "mind.server": "/opt/llama.cpp/llama-server",
            "mind.args": ["-ngl", "99"],
            "mind.env": {"MESA_VK_DEVICE_SELECT": "1002:73ff"},
        }
    )
    assert json.loads((ra / "config.json").read_text())["mind"] == dict(
        server="/opt/llama.cpp/llama-server", args=["-ngl", "99"], env={"MESA_VK_DEVICE_SELECT": "1002:73ff"}
    )
    print("  written whole and private, the old file kept beside it; as delivered and emptied values leave the file")


def refused():
    """What is wrong, locked or secret is refused with a sentence, and then nothing at all is written."""
    given = dict(port=8331, ntfy="https://ntfy.example/t")
    p, root = panel(given)
    before = (root / "config.json").read_text()
    no(p, {}, "Nothing to save")
    no(p, [], "Nothing to save")
    no(p, {"prot": 1}, "is not a setting")
    no(p, {"mind": {"server": "/bin/sh"}}, "is not a setting")  # a part of the model's settings only by its own name
    no(p, {"mind.server": "/bin/sh"}, "File only")
    no(p, {"mind.env": {"LD_PRELOAD": "/tmp/x.so"}}, "File only")
    no(p, {"pdf_python": "/tmp/python"}, "File only")
    no(p, {"drills": {"box": ["/bin/sh", "-c", "id"]}}, "File only")  # the box is reached by a command
    no(p, {"sites": "desk/texts/1/sites.md"}, "File only")
    no(p, {"datasets": "desk/texts/1/sets.json"}, "File only")
    no(p, {"backup_dir": "/"}, "File only")
    no(p, {"desk_settings": "all"}, "File only")
    no(p, {"local_links": True}, "File only")
    no(p, {"ntfy": "https://ntfy.example/mine"}, "File only")
    no(p, {"store": "postgresql://me:word@db.example/notes"}, "a key or a password")
    no(p, {"gauges": {"url": "http://x.example", "api_key": "abc"}}, "a key or a password")
    no(p, {"news_url": "http://x.example/news?token=abc"}, "a key or a password")
    no(p, {"chat_off": ["--api-key", "abc"]}, "a key or a password")
    no(p, {"host": "localhost.example.org"}, "an address of this machine")  # a name is not looked up
    no(p, {"port": "8332"}, "a whole number")
    no(p, {"port": True}, "a whole number")
    no(p, {"port": 70000}, "from 1 to 65535")
    no(p, {"max_viewers": 0}, "from 1 to")
    no(p, {"roam_minutes": -1}, "0 or more")
    no(p, {"speed": 0}, "more than 0")
    no(p, {"run_unwatched": "yes"}, "yes or no")
    no(p, {"names": "a.example"}, "a list")
    no(p, {"names": ["a.example", 3]}, "a list")
    no(p, {"host": "127.0.0.1\nx"}, "one line")
    no(p, {"coins": [1]}, "a JSON object")
    no(p, {"coins": None}, "a JSON object")
    no(p, {"night": {"timezone": "Europe/Nowhere"}}, "no time zone")
    no(p, {"news_card": "mine"}, "own or shared")
    no(p, {"host": "203.0.113.77"}, "nothing can be served")  # an address this machine does not have
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        s.listen()
        no(p, {"host": "127.0.0.1", "port": s.getsockname()[1]}, "nothing can be served")  # a port that is taken
    no(p, {"roam_minutes": 3, "port": 0}, "from 1 to")  # one wrong among good ones: none of them is written
    assert (root / "config.json").read_text() == before and p.copies() == []
    pv, rv = panel(given, mode="view")
    no(pv, {"roam_minutes": 3}, "only shows")
    print("  36 wrong, locked or secret changes refused, the file untouched")


def page():
    """The page's side is there and the game serves it."""
    html, js = (HERE / "static/desk.html").read_text(), (HERE / "static/settings.js").read_text()
    assert (
        'data-view="settings"' in html
        and 'id="settings"' in html
        and "/settings.js" in html
        and "/settings.css" in html
    )
    assert "innerHTML" not in js and '"settings"' in (HERE / "static/desk.js").read_text()
    server = (HERE / "server.py").read_text()
    assert '"/settings.js"' in server and '"/settings.css"' in server and (HERE / "static/settings.css").exists()
    assert "config.json.before-*" in (HERE / ".gitignore").read_text()
    print("  the page's files are there, served, and put all text on the page as text")


T = dict(listed=listed, shown=shown, save=save, refused=refused, page=page)
if __name__ == "__main__":
    for n in sys.argv[1:] or T:
        T[n]()
        print(n, "ok", flush=True)
