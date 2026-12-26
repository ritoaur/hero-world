"""Tests of drillbook.py.   python3 tests/test_drillbook.py          what needs no database
With one:   HERO_DRILLS_TEST=postgresql://... PGPASSFILE=... python3 tests/test_drillbook.py      makes a schema of its own and drops it again"""

from root import ROOT  # first: the way to the game's code
import io, json, os, secrets, subprocess, sys, tempfile, uuid
from pathlib import Path
from heroworld.desk import drillbook
from heroworld.desk.drillbook import Book, No, again, checked, examples
from heroworld.outside.drills import Keeper, MOVES

HERE = ROOT
DB = os.environ.get("HERO_DRILLS_TEST")


def no(f, *a):
    try:
        f(*a)
    except No as e:
        return str(e)
    raise AssertionError("that should have been refused")


def step(n, action, answer="x", detail=None, page=None, **k):
    s = dict(
        n=n, at="2026-12-24T22:00:00Z", hero=("Moss", "Fern")[n % 2], shown=f"ALERT {n}", why=f"why {n}", say=f"say {n}"
    )
    return dict(s, action=action, detail=detail or {}, answer=answer, page=page, seconds=1.5, **k)


SET = dict(setting="store_port in app.conf", value="5400")
STEPS = [
    step(1, "read the log of app"),
    step(2, "look which programs run"),
    step(3, "read the log of app"),
    step(4, "change a setting", detail=SET, page="still broken"),
    step(5, "restart app", page="fine"),
]


def moves():
    """Only what the heroes could have done themselves."""
    assert checked("restart app", dict(x=1)) == {} and checked("change a setting", dict(SET, x=2)) == SET
    assert checked("make a file readable again", dict(file="app.conf")) == dict(file="app.conf")
    for m, d in (
        ("rm", {}),
        ("change a setting", {}),
        ("change a setting", dict(SET, value="a b")),
        ("make a file readable again", dict(file="/etc/passwd")),
    ):
        no(checked, m, d)


def circles():
    s = again([dict(x) for x in STEPS] + [step(6, "restart app", page="fine"), step(7, "read the log of app", "new")])
    assert [x.get("again") for x in s] == [None, None, 1, None, None, None, None]


def files():
    d = dict(id="i", run="live", box="1", model="m", fault="address", did=STEPS)
    say = lambda x: json.loads(x["messages"][2]["content"])
    a = examples(dict(d, mark=dict(kind="all good", n=None, better=None, detail=None, note=None)), "good")
    assert [(x["n"], x["part"]) for x in a] == [
        (1, "move"),
        (2, "move"),
        (3, "move"),
        (4, "move"),
        (4, "detail"),
        (5, "move"),
    ]
    assert say(a[0]) == dict(why="why 1", say="say 1", move="read the log of app") and say(a[4]) == SET
    assert (
        a[0]["messages"][1]["content"].startswith("ALERT 1")
        and "You are Fern" in a[0]["messages"][0]["content"]
        and "You are Moss" in a[1]["messages"][0]["content"]
    )
    m = dict(kind="wrong turn", n=3, better="change a setting", detail=SET, note="The port is wrong.")
    assert [x["n"] for x in examples(dict(d, mark=m), "good")] == [1, 2]
    b = examples(dict(d, mark=m), "better")
    assert [(x["n"], x["part"]) for x in b] == [(3, "move"), (3, "detail")] and say(b[0]) == dict(
        why="The port is wrong.", move="change a setting"
    )
    assert say(examples(dict(d, mark=dict(m, note=None, better="restart app", detail={})), "better")[0]) == dict(
        move="restart app"
    )
    assert not examples(dict(d, mark=dict(m, better=None, detail=None)), "better")
    assert not [
        x
        for w in ("good", "better")
        for x in examples(dict(d, mark=dict(m, kind="not usable", n=None, better=None)), w)
    ]


def away():
    """No psql, or one that fails: a sentence, never a crash or the password."""
    for c in (["/nowhere/psql"], ["false"]):
        b = Book(command=c)
        for f, a in ((b.overview, ()), (b.one, (str(uuid.uuid4()),)), (b.lines, ("live", "good"))):
            assert no(f, *a) == "The drills' store does not answer."
    b = Book(command=["/nowhere/psql"])
    for x in ("1", "x'; drop table drill", None):
        assert no(b.one, x) == "That drill is not there."
    no(b.lines, "live", "../x"), no(b.lines, "test", "good"), no(b.mark, dict(id=str(uuid.uuid4()), kind="fine"))


def database():
    """Against the real thing, in a schema that is there only for this."""
    if not DB:
        return print("  no HERO_DRILLS_TEST: the database was not looked at")
    name = "test_" + secrets.token_hex(6)
    run = lambda text, **e: (
        subprocess.run(
            ["psql", "-X", "-q", "-At", "-v", "ON_ERROR_STOP=1", DB],
            input=text,
            capture_output=True,
            text=True,
            check=True,
            env=dict(os.environ, **e),
        ).stdout
    )
    inside = dict(PGOPTIONS=f"-c search_path={name}")
    run(f"create schema {name}")
    try:
        table = (HERE / "drills.sql").read_text()
        run("create table review (id int, good boolean);", **inside)  # the first shape, empty: makes room
        run(table, **inside), run(table, **inside)
        nasty = "it's <b>$j$ \" \\ ; drop table drill; --\nnext"
        ids = [str(uuid.uuid4()) for _ in range(3)]
        for i, (d, ended) in enumerate(zip(ids, (True, True, False))):
            row = dict(
                id=d,
                run="live",
                fault="address",
                seed=i,
                box="1",
                model="m",
                seen=nasty,
                cause="the cause",
                alerted=f"2026-12-24T22:0{i}:00Z",
            )
            row.update(ended="2026-12-24T22:09:00Z" if ended else None, result="mended" if ended else None, steps=5)
            run(
                "insert into drill select * from json_populate_record(null::drill, $q$" + json.dumps(row) + "$q$);",
                **inside,
            )
            for s in STEPS:
                run(
                    "insert into step select * from json_populate_record(null::step, $q$"
                    + json.dumps(dict(s, drill=d, answer=nasty))
                    + "$q$);",
                    **inside,
                )
        b = Book(DB)
        b.env.update(inside)
        a = b.overview()
        assert (
            [x["id"] for x in a["drills"]] == ids[::-1]
            and a["drills"][0]["seen"] == nasty
            and "cause" not in a["drills"][0]
            and a["moves"] == list(MOVES)
        )
        d = b.one(ids[0])
        assert (
            d["cause"] == "the cause"
            and d["did"][2]["again"] == 1
            and d["mark"] is None
            and d["did"][0]["answer"] == nasty
            and "shown" not in d["did"][0]
        )
        assert no(b.one, str(uuid.uuid4())) == "That drill is not there."
        b.mark(dict(id=ids[0], kind="wrong turn", n=3, better="change a setting", detail=SET, note=nasty))
        m = Book(DB)
        m.env.update(inside)
        m = m.one(ids[0])["mark"]
        assert (m["kind"], m["n"], m["better"], m["detail"], m["note"]) == (
            "wrong turn",
            3,
            "change a setting",
            SET,
            nasty,
        )
        assert (
            len(b.lines("live", "good").splitlines()) == 2
            and len(b.lines("live", "better").splitlines()) == 2
            and len(b.lines("live", "everything").splitlines()) == 2
        )
        assert b.lines("trial", "everything") == ""
        (
            b.mark(dict(id=ids[0], kind="wrong turn", n=2)),
            b.mark(dict(id=ids[0], kind="all good", n=2, better="restart app")),
        )  # the last one counts, and only what belongs to it
        m = b.one(ids[0])["mark"]
        assert (m["kind"], m["n"], m["better"], m["detail"]) == ("all good", None, None, None) and [
            x["kind"] for x in b.overview()["drills"]
        ] == [None, None, "all good"]
        for bad in (
            dict(id=ids[1], kind="wrong turn", n=99),
            dict(id=ids[1], kind="wrong turn"),
            dict(id=ids[1], kind="wrong turn", n=True),
            dict(id=ids[2], kind="all good"),
            dict(id=str(uuid.uuid4()), kind="all good"),
            dict(id=ids[1], kind="wrong turn", n=1, better="rm"),
        ):
            no(b.mark, bad)
        b.mark(dict(id=ids[0], kind="")), b.mark(dict(id=ids[0], kind=""))
        assert b.one(ids[0])["mark"] is None and not json.loads(run("select count(*) from review", **inside))
        k = Keeper(tempfile.mkdtemp(), DB)  # a drill the game was stopped in is called off; nobody came is a result too
        old = os.environ.get("PGOPTIONS")
        os.environ.update(inside)
        try:
            assert k.close("live"), k.trouble
        finally:
            os.environ.pop("PGOPTIONS") if old is None else os.environ.update(PGOPTIONS=old)
        assert [b.one(i)["result"] for i in ids] == ["mended", "mended", "called off"]
        assert b.one(ids[2])["ended"] and b.one(ids[2])["steps"] == len(STEPS)
        run("update drill set result = 'nobody came', steps = 0;", **inside)
    finally:
        run(f"drop schema {name} cascade")


class Ask:
    """A browser, as far as the Desk's web part needs one."""

    def __init__(self, body=b"", cookie="", kind="application/json"):
        self.headers = {"Content-Length": str(len(body)), "Content-Type": kind, "Cookie": cookie, "Host": "x"}
        self.rfile, self.code, self.body, self.close_connection = io.BytesIO(body), None, b"", False

    def reply(self, code, body, kind, extra=None):
        self.code, self.body, self.kind, self.extra = code, body, kind, extra or {}


def web():
    """On the Desk: only with its key, in the page's words, and nothing of it without the setting."""
    try:
        from heroworld.desk.deskweb import DeskWeb
        from heroworld.desk.desk import Desk
    except ImportError:
        return print("  not inside the game: the Desk was not looked at")
    root = Path(tempfile.mkdtemp())
    (root / "tasks").mkdir()
    site = DeskWeb(Desk(root / "desk", root, ""), "a-key-for-this-test-only")
    site.reels, site.farm, i, seen = (lambda: []), (lambda: None), str(uuid.uuid4()), []

    class Shelf:
        def overview(self):
            return dict(drills=[])

        def one(self, x):
            return dict(id=drillbook.known(x))

        def lines(self, run, what):
            return Book(command=["false"]).lines(run, what) if what == "nothing" else f"{run} {what}\n"

        def mark(self, b):
            return seen.append(b) or ({} if b.get("kind") else Book(command=["false"]).mark(dict(id=i, kind="fine")))

    def ask(path, b=None, **k):
        h = Ask(json.dumps(b).encode() if b is not None else b"", **k)
        (site.get if b is None else site.post)(h, "/desk/api/" + path)
        return h.code, h

    key = dict(cookie="hw_desk=" + site.token)
    paths = ("drills", "drill/" + i, "drillfile/live-good.jsonl")
    assert json.loads(ask("all", **key)[1].body)["drills"] is False
    assert (
        [ask(p, **key)[0] for p in paths] == [404] * 3
        and ask("mark", dict(kind="all good"), **key)[0] == 404
        and not seen
    )
    site.drills = Shelf()
    assert [ask(p)[0] for p in paths] == [401] * 3 and ask("mark", dict(kind="all good"))[0] == 401 and not seen
    assert json.loads(ask("all", **key)[1].body)["drills"] is True and [ask(p, **key)[0] for p in paths] == [200] * 3
    h = ask(paths[2], **key)[1]
    assert (
        h.body == b"live good\n"
        and "attachment" in h.extra["Content-Disposition"]
        and "live-good" in h.extra["Content-Disposition"]
    )
    assert ask("mark", dict(id=i, kind="all good"), **key)[0] == 200 and seen
    code, h = ask("mark", dict(id=i), **key)
    assert code == 400 and json.loads(h.body)["error"] == "There is no such mark."
    code, h = ask("drill/1", **key)
    assert code == 404 and json.loads(h.body)["error"] == "That drill is not there."
    assert ask("drillfile/live-nothing.jsonl", **key)[0] == 404 and ask("drillfile/../x", **key)[0] == 404


T = dict(moves=moves, circles=circles, files=files, away=away, web=web, database=database)
if __name__ == "__main__":
    for n in sys.argv[1:] or T:
        T[n]()
        print(n, "ok", flush=True)
