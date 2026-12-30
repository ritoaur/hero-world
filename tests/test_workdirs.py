"""The Desk's work directories, the heroes' prompts and the Desk's sign-in. No model.   python3 tests/test_workdirs.py [prompts files again web heroes]"""

from root import ROOT  # first: the way to the game's code
import io, json, sys, tempfile, time
from pathlib import Path
from heroworld.atlas import startmap  # first: the tests do not depend on how far the world has grown
from heroworld.desk import deskweb
from heroworld import mind
from heroworld.desk import scrolls, workdirs
from heroworld.desk.desk import Bad, Desk
from heroworld.desk.deskweb import DeskWeb, load_key
from heroworld.desk.workdirs import Work, checked, link, parse, render

HERE = ROOT


def fresh():
    root = Path(tempfile.mkdtemp())
    [(root / d).mkdir(parents=True) for d in ("quests/inbox", "quests/done", "results", "tasks")]
    (root / "tasks/to-markdown.md").write_text((HERE / "tasks/to-markdown.md").read_text())
    return root, Work(root, log=lambda *a: None)


def no(f, *a, **k):
    try:
        f(*a, **k)
    except Bad as e:
        return str(e)
    raise AssertionError("that should have been refused")


GOOD = dict(
    name="to-markdown",
    title="Copy the scrolls",
    instruction="Turn it into Markdown.\n\nKeep every word.",
    sources="https://example.org/a\nkb:  Home   network\nhttps://example.org/a",
    rest_minutes="15",
    max_mb=50,
    same_words=True,
    notes="For people.",
)


def prompts():
    root, w = fresh()
    t = scrolls.task(root)
    assert t["rest"] == 10 and t["max_mb"] == 20 and w.names() == ["to-markdown"]
    one = w.one("to-markdown")
    assert (
        one["runs"]
        and one["came"]
        and not one["mine"]
        and one["documents"]
        and one["numbers"]["rest_minutes"] == "10"
        and one["yesno"]["same_words"] == "yes"
        and one["instruction"].startswith("Turn this text")
        and one["samples"]
    )
    assert w.save(dict(GOOD)) == dict(name="to-markdown")
    f = root / "tasks/mine/to-markdown.md"
    p = parse(f.read_text())
    h = p["head"]
    assert (
        h["title"] == "Copy the scrolls"
        and h["kind"] == "write"
        and h["join"] == "yes"
        and h["use"] == "real"
        and h["rest_minutes"] == "15"
        and h["max_mb"] == "50"
        and h["max_tokens"] == "1200"
        and h["same_words"] == "yes"
    )  # lines the page does not send stay
    assert (
        p["instruction"] == GOOD["instruction"]
        and p["sources"].splitlines() == ["- https://example.org/a", "- kb: Home network"]
        and p["notes"] == "For people."
        and not p["samples"]
    )
    t = scrolls.task(root)
    assert (
        t["rest"] == 15
        and t["max_mb"] == 50
        and t["instruction"] == GOOD["instruction"]
        and t["title"] == "Copy the scrolls"
    )  # the game reads yours
    assert (root / "tasks/to-markdown.md").read_text() == (HERE / "tasks/to-markdown.md").read_text() and render(
        checked(dict(GOOD), parse(f.read_text()))
    ) == f.read_text()  # the one from the code is never written; saving twice changes nothing
    one = w.one("to-markdown", [(7, "home network")])
    assert one["mine"] and [(s["kind"], s["text"], s["base"]) for s in one["sources"]] == [
        ("web", "https://example.org/a", None),
        ("kb", "Home network", 7),
    ]
    w.save(dict(GOOD, off=True))
    assert (
        scrolls.task(root) is None
        and w.one("to-markdown")["off"]
        and len(list((root / "tasks/mine/.history").glob("to-markdown-*.md"))) == 1
    )
    w.save(dict(GOOD))
    assert scrolls.task(root)
    for k in range(workdirs.KEPT + 4):
        w.save(dict(GOOD, title=f"T{k}"))
    assert len(list((root / "tasks/mine/.history").glob("to-markdown-*.md"))) == workdirs.KEPT
    w.reset(dict(name="to-markdown"))
    assert not f.exists() and scrolls.task(root)["rest"] == 10 and not w.one("to-markdown")["mine"]
    # what is refused, with words the user can act on
    for bad, word in (
        (dict(title=""), "title"),
        (dict(instruction=""), "instruction"),
        (dict(instruction="a\n## Notes\nb"), "##"),
        (dict(instruction="a\n---\nb"), "---"),
        (dict(rest_minutes="soon"), "whole number"),
        (dict(max_mb=900), "1 to 200"),
        (dict(sources="ftp://x/y"), "http"),
        (dict(sources="https://me:pw@example.org/"), "password"),
        (dict(sources="file:///etc/passwd"), "http"),
        (dict(sources="javascript:alert(1)"), "http"),
        (dict(sources="https://exa mple.org"), "cannot be used"),
        (dict(sources="\n".join(f"https://example.org/{i}" for i in range(21))), "20 links"),
        (dict(title="x" * 121), "120"),
        (dict(name="../x"), "name"),
        (dict(name="Up"), "name"),
        (dict(name="gone"), "not here"),
    ):
        assert word in no(w.save, dict(GOOD, **bad)), (bad, no(w.save, dict(GOOD, **bad)))
    assert (
        not f.exists()
        and link("kb: A  b") == ("kb", "A b")
        and link(" https://example.org/x?y=1 ") == ("web", "https://example.org/x?y=1")
    )
    # a new directory: its prompt is yours from the start, its folders are made, and the game leaves it alone
    new = dict(
        name="sort-notes",
        new=True,
        kind="sort",
        title="Sort the notes",
        boxes="home: chores\n- work: the job",
        samples="Mow the lawn",
    )
    assert (
        "2 to 8 boxes" in no(w.save, dict(new, boxes="home"))
        and "already" in no(w.save, dict(GOOD, new=True))
        and "either" in no(w.save, dict(new, kind="chat"))
    )
    w.save(new)
    d = w.one("sort-notes")
    assert (
        w.names() == ["to-markdown", "sort-notes"]
        and d["kind"] == "sort"
        and d["boxes"] == ["home: chores", "work: the job"]
        and not d["runs"]
        and not d["came"]
        and (root / "tasks/in/sort-notes").is_dir()
    )
    w.save(dict(name="sort-notes", kind="write", title="Sort them", boxes="a: b\nc: d"))
    assert w.one("sort-notes")["kind"] == "sort"  # the kind of a directory stays
    assert (
        "nothing to go back to" in no(w.reset, dict(name="sort-notes"))
        and scrolls.task(root)["title"] == "Copy the scrolls fair"
        and [x["name"] for x in w.overview()["dirs"]] == ["to-markdown", "sort-notes"]
    )


def files():
    root, w = fresh()
    w.folders("to-markdown")
    t = root / "tasks"
    (t / "waiting/a.txt").write_text("A")
    (t / "waiting/.hidden").write_text("x")
    (t / "rejected/b.pdf").write_text("B")
    (t / "rejected/b.pdf.why.txt").write_text("No text in that.\n")
    (root / "secret.txt").write_text("S")
    (t / "waiting/link.txt").symlink_to(root / "secret.txt")
    o = w.overview()
    assert [f["name"] for f in o["parked"]] == ["a.txt"] and [(f["name"], f["why"]) for f in o["rejected"]] == [
        ("b.pdf", "No text in that.")
    ]  # no hidden files, no links, no .why files
    got = w.drop("to-markdown", "../../x/.My notes.txt", io.BytesIO(b"hello"), 5)
    assert got == dict(name="My notes.txt") and (t / "in/to-markdown/My notes.txt").read_bytes() == b"hello"
    assert w.drop("to-markdown", "My notes.txt", io.BytesIO(b"again"), 5) == dict(name="My notes-2.txt") and w.drop(
        "to-markdown", "///", io.BytesIO(b"x"), 1
    ) == dict(name="file.txt")
    assert (
        "cut off" in no(w.drop, "to-markdown", "short.txt", io.BytesIO(b"ab"), 5)
        and "over 20 MB" in no(w.drop, "to-markdown", "big.pdf", io.BytesIO(b""), 21 << 20)
        and "not here" in no(w.drop, "nowhere", "a.txt", io.BytesIO(b"a"), 1)
    )
    assert sorted(p.name for p in (t / "in/to-markdown").iterdir()) == [
        "My notes-2.txt",
        "My notes.txt",
        "file.txt",
    ]  # nothing half-written is left
    w.move(dict(dir="to-markdown", how="park", file="file.txt"))
    w.move(dict(dir="to-markdown", how="send", file="a.txt"))
    w.move(dict(dir="to-markdown", how="again", file="b.pdf"))
    assert (
        sorted(p.name for p in (t / "in/to-markdown").iterdir()) == ["My notes-2.txt", "My notes.txt", "a.txt", "b.pdf"]
        and [p.name for p in (t / "waiting").iterdir() if p.name[0] != "." and not p.is_symlink()] == ["file.txt"]
        and not list((t / "rejected").iterdir())
    )
    for bad in ("../../secret.txt", "link.txt", ".hidden", "gone.txt", "/etc/passwd"):
        assert "not there" in no(w.move, dict(dir="to-markdown", how="send", file=bad)), bad
    assert (
        "cannot be done" in no(w.move, dict(dir="to-markdown", how="delete", file="a.txt"))
        and (root / "secret.txt").read_text() == "S"
    )
    (t / "done/to-markdown/out.md").write_text("# Out")
    assert (
        w.done_file("to-markdown", "out.md").read_text() == "# Out"
        and "not there" in no(w.done_file, "to-markdown", "../../../secret.txt")
        and "not there" in no(w.done_file, "to-markdown", "originals")
    )


def again():
    """A finished document is done again: what its first run left is set aside, the document goes back in, the first .md stays."""
    root, w = fresh()
    seen = {}
    d = scrolls.folders(root)
    (d["src"] / "Garden Rota.txt").write_text("Garden rota\n\nWater the beds twice a week.\n")
    t = [1000.0]
    scrolls.pickup(root, seen, now=lambda: t[0], log=lambda *a: None)
    t[0] += 20
    assert scrolls.pickup(root, seen, now=lambda: t[0], log=lambda *a: None) == ["Garden Rota.txt"]
    one = w.one("to-markdown")
    assert [(f["name"], f["of"], f["done"], f["now"]) for f in one["working"]] == [
        ("Garden Rota.txt", 1, 0, True)
    ] and not one["held"]  # handed out at once: nothing was played before
    q = next((root / "quests/inbox").glob("md-garden-rota-*.json"))
    assert "hold a quest" in no(w.redo, dict(dir="to-markdown", file="Garden Rota.txt"), working=True)
    j = json.loads(q.read_text())
    (root / "results" / q.name).write_text(
        json.dumps(
            dict(
                title=j["title"],
                source="Garden Rota.txt",
                items=[dict(text=x, result="# " + x, status="done", sure=True) for x in j["items"]],
            )
        )
    )
    q.replace(root / "quests/done" / q.name)
    md = scrolls.finish(root, j, log=lambda *a: None)
    assert md.name == "Garden Rota.md" and (d["done"] / "originals/Garden Rota.txt").exists()
    other = root / "results/md-garden-rota-plan-00000000-1of1.json"
    other.write_text(
        json.dumps(dict(source="Garden Rota Plan.txt", items=[]))
    )  # another document whose name begins the same
    one = w.one("to-markdown")
    assert [(f["name"], f["redo"]) for f in one["done"]] == [("Garden Rota.md", True)] and not one["working"]
    assert "Only documents" in no(w.redo, dict(dir="sort-notes", file="x.md")) and "not there" in no(
        w.redo, dict(dir="to-markdown", file="../x.md")
    )
    assert (
        w.redo(dict(dir="to-markdown", file="Garden Rota.md")) == dict(to="Garden Rota.txt")
        and (d["src"] / "Garden Rota.txt").exists()
        and md.exists()
        and other.exists()
        and not (root / "results" / q.name).exists()
    )
    aside = sorted(p.relative_to(root / "tasks/redone").parts[1:] for p in (root / "tasks/redone").rglob("*.json"))
    assert aside == [("done", q.name), ("results", q.name)], aside
    assert (
        "among the originals" in no(scrolls.redo, root, root / "tasks/to-markdown.md")
        and not w.one("to-markdown")["done"][0]["redo"]
    )
    t[0] += 5
    scrolls.pickup(root, seen, now=lambda: t[0], log=lambda *a: None)
    t[0] += 20
    assert scrolls.pickup(root, seen, now=lambda: t[0], log=lambda *a: None) == [
        "Garden Rota.txt"
    ]  # taken in like a new one


class Ask:
    """What the server hands the Desk for one request."""

    def __init__(self, body=b"", cookie="", kind="application/json", **head):
        self.headers = {
            "Content-Length": str(len(body)),
            "Content-Type": kind,
            "Host": "desk.test",
            **({"Cookie": cookie} if cookie else {}),
            **{k.replace("_", "-"): v for k, v in head.items()},
        }
        self.rfile = io.BytesIO(body)
        self.close_connection = False
        self.got = None

    def reply(self, code, body, kind, extra=None):
        self.got = (code, body, kind, extra or {})

    @property
    def code(self):
        return self.got[0]

    @property
    def json(self):
        return json.loads(self.got[1])


def web():
    root, w = fresh()
    desk = Desk(root / "desk", root, "")
    key = load_key(root)
    f = root / "secrets/desk_key"
    assert (
        len(key) == 29
        and oct(f.stat().st_mode)[-3:] == "600"
        and oct(f.parent.stat().st_mode)[-3:] == "700"
        and load_key(root) == key
    )
    site = DeskWeb(desk, key, w)
    site.reels = lambda: []
    site.farm = lambda: None
    site.health = lambda: [dict(name="The game", state="ok", text="Started")]
    assert site.village() is None  # a Desk without a game says so
    site.inventory = lambda: dict(limit=12)
    site.village = lambda: dict(coins=1)
    post = lambda path, b, **k: (lambda h: (site.post(h, path), h)[1])(
        Ask(json.dumps(b).encode() if not isinstance(b, bytes) else b, **k)
    )
    get = lambda path, **k: (lambda h: (site.get(h, path), h)[1])(Ask(**k))
    # nothing without the key: not the list, not a file, not a change
    for path in ("/desk/api/all", "/desk/api/notes/1", "/desk/api/file/to-markdown/out.md"):
        assert get(path).code == 401
    for path in (
        "/desk/api/add",
        "/desk/api/prompt",
        "/desk/api/move",
        "/desk/api/heroes",
        "/desk/api/fetch",
        "/desk/api/drop",
        "/desk/api/upload",
    ):
        h = post(path, dict(GOOD))
        assert h.code == 401 and h.close_connection, path
    assert (
        not (root / "tasks/mine").exists()
        and get("/desk/api/all", cookie="hw_desk=" + "0" * 64).code == 401
        and get("/desk/api/all", cookie="hw_desk=" + key).code == 401
    )
    t = time.time()
    h = post("/desk/api/login", dict(key="wrong"))
    assert h.code == 403 and time.time() - t >= 1 and "Set-Cookie" not in h.got[3]  # a wrong key costs a second
    h = post("/desk/api/login", dict(key=key + "\n"))
    c = h.got[3]["Set-Cookie"]
    assert h.code == 200 and "HttpOnly" in c and "SameSite=Strict" in c and "Path=/desk" in c and key not in c
    cookie = c.split(";")[0]
    assert (
        post("/desk/api/prompt", dict(GOOD), cookie=cookie, Origin="http://evil.test").code == 403
        and post("/desk/api/prompt", dict(GOOD), cookie=cookie, Origin="http://desk.test").code == 200
    )  # only from its own page
    a = get("/desk/api/all", cookie=cookie).json
    assert (
        a["work"]["dirs"][0]["mine"]
        and a["health"][0]["state"] == "ok"
        and a["inventory"] == dict(limit=12)
        and a["village"] == dict(coins=1)
        and {c["name"] for c in a["heroes"]["chars"]} == set(mind.CHAR)
        and a["items"] == []
    )
    h = post("/desk/api/prompt", dict(GOOD, sources="ftp://x"), cookie=cookie)
    assert h.code == 400 and "http" in h.json["error"]
    assert (
        post("/desk/api/prompt", b"[1]", cookie=cookie).code == 400
        and post("/desk/api/prompt", b"{", cookie=cookie).code == 400
        and post("/desk/api/prompt", dict(GOOD), cookie=cookie, kind="text/plain").code == 415
        and post("/desk/api/nothing", {}, cookie=cookie).code == 404
    )
    # a document, dropped and fetched back
    h = post(
        "/desk/api/drop",
        b"Hello there",
        cookie=cookie,
        kind="application/octet-stream",
        X_Dir="to-markdown",
        X_Name="..%2Fnote%20one.txt",
    )
    assert (
        h.code == 200
        and h.json == dict(name="note one.txt")
        and (root / "tasks/in/to-markdown/note one.txt").read_bytes() == b"Hello there"
    )
    h = post("/desk/api/drop", b"x", cookie=cookie, kind="application/octet-stream", X_Dir="../..", X_Name="a.txt")
    assert h.code == 400 and h.close_connection
    assert (
        post(
            "/desk/api/drop", b"", cookie=cookie, kind="application/octet-stream", X_Dir="to-markdown", X_Name="a.txt"
        ).code
        == 413
    )
    (root / "tasks/done/to-markdown").mkdir(parents=True, exist_ok=True)
    (root / "tasks/done/to-markdown/Out put.md").write_text("# Out")
    h = get("/desk/api/file/to-markdown/Out%20put.md", cookie=cookie)
    assert (
        h.code == 200
        and h.got[1] == b"# Out"
        and h.got[2].startswith("text/markdown")
        and "attachment" in h.got[3]["Content-Disposition"]
        and get("/desk/api/file/to-markdown/..%2F..%2F..%2Fsecrets%2Fdesk_key", cookie=cookie).code == 404
    )
    # a link is read into a knowledge base only when asked, and only a web address
    kb = post("/desk/api/add", dict(kind="kb", title="Home", prio="hold"), cookie=cookie).json["id"]
    asked = []
    real = deskweb.fetch
    deskweb.fetch = lambda url: (
        asked.append(url),
        (
            "handbook.html",
            b"<html><body><h1>Handbook</h1><p>" + b"The pump is serviced every spring. " * 20 + b"</p></body></html>",
        ),
    )[1]
    try:
        assert (
            post("/desk/api/fetch", dict(url="https://example.org/handbook", kb=kb), cookie=cookie).code == 200
            and asked == ["https://example.org/handbook"]
            and desk.q("select name from docs")[0]["name"] == "handbook.html"
        )
        for bad in ("kb: Home", "file:///etc/passwd", "ftp://example.org/x", "https://u:p@example.org/"):
            assert post("/desk/api/fetch", dict(url=bad, kb=kb), cookie=cookie).code == 400, bad
        assert len(asked) == 1
    finally:
        deskweb.fetch = real
    # the real fetch does not go inside: not to this machine, the network around it or a hosting company's own service
    inside = (
        "http://127.0.0.1:1/x",
        "http://localhost/",
        "http://192.168.1.5/a",
        "http://169.254.169.254/latest",
        "http://[::1]/",
    )
    for url in inside:
        try:
            deskweb.fetch(url, timeout=1)
            assert False, url
        except Bad as e:
            assert "your own network" in str(e), (url, e)
    deskweb.outside("http://8.8.8.8/")  # an address outside, written as numbers: nothing is looked up
    deskweb.LOCAL_LINKS = True
    try:
        [deskweb.outside(url) for url in inside]
    finally:
        deskweb.LOCAL_LINKS = False


def heroes():
    root, w = fresh()
    came = dict(mind.CHAR), mind.SYS, mind.ROAM, mind.FIGHT
    try:
        w.heroes_apply()
        v = w.heroes_view()
        assert (
            [c["text"] for c in v["chars"]] == list(came[0].values())
            and [t["key"] for t in v["texts"]] == ["quest", "roam", "fight"]
            and all(t["text"] == t["came"] for t in v["texts"])
        )
        w.heroes_save(
            dict(
                chars=dict(Fern="bold and quick,   fond of maps", Moss=""),
                fight="You are {h}, {c}. Fight beside {o}.",
                roam=came[2],
                quest="",
            )
        )
        assert (
            mind.CHAR == dict(Fern="bold and quick, fond of maps", Moss=came[0]["Moss"])
            and mind.FIGHT == "You are {h}, {c}. Fight beside {o}."
            and mind.ROAM == came[2]
            and mind.SYS == came[1]
        )
        f = root / "tasks/mine/heroes.json"
        assert (
            json.loads(f.read_text())
            == dict(chars=dict(Fern="bold and quick, fond of maps"), fight="You are {h}, {c}. Fight beside {o}.")
            and oct(f.stat().st_mode)[-3:] == "600"
        )  # only what differs is kept
        for bad, word in (
            (dict(fight="You are {h}, {x}."), "braces"),
            (dict(fight="You are {h} {"), "braces"),
            (dict(roam="Hello {o}."), "{h}"),
            (dict(quest="x" * 3001), "3,000"),
            (dict(chars=dict(Fern="a {h}")), "braces"),
            (dict(chars=dict(Moss="m" * 201)), "200"),
        ):
            assert word in no(w.heroes_save, dict(dict(chars={}), **bad)), bad
        assert (
            mind.FIGHT == "You are {h}, {c}. Fight beside {o}."
            and mind.FIGHT.format(h="Fern", o="Moss", c=mind.CHAR["Fern"], sites="")
            == "You are Fern, bold and quick, fond of maps. Fight beside Moss."
        )
        mind.CHAR.update(came[0])
        mind.FIGHT = came[3]
        Work(root, log=lambda *a: None).heroes_apply()
        assert mind.CHAR["Fern"] == "bold and quick, fond of maps" and mind.FIGHT.startswith(
            "You are {h}, {c}. Fight beside"
        )  # yours again after a restart
        w.heroes_save(dict(chars={}, fight="", roam="", quest=""))
        assert (
            mind.CHAR == came[0]
            and (mind.SYS, mind.ROAM, mind.FIGHT) == came[1:]
            and len(list((root / "tasks/mine/.history").glob("heroes-*.json"))) >= 1
        )
    finally:
        mind.CHAR.clear()
        mind.CHAR.update(came[0])
        mind.SYS, mind.ROAM, mind.FIGHT = came[1:]


T = {"prompts": prompts, "files": files, "again": again, "web": web, "heroes": heroes}
for n in sys.argv[1:] or T:
    T[n]()
    print(n, "ok", flush=True)
