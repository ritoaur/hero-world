"""Bosses against stand-in services: nothing real is looked at or restarted.   python3 tests/test_boss.py [group ...]"""

from root import ROOT, patience  # first: the way to the game's code
import json, shutil, sys, tempfile, threading, time
from pathlib import Path
from heroworld.outside import wards
from heroworld.outside.wards import Wards, redact
from heroworld.atlas import startmap  # first: the tests do not depend on how far the world has grown
from heroworld.game.world import Game, Script, HEROES
from heroworld.desk.desk import Desk


def ward(key, boss, kind, check, repair, big=False, nginx=False):
    return dict(
        key=key,
        boss=boss,
        kind=kind,
        name=key + (".service" if kind == "unit" else ""),
        check=check,
        repair=repair,
        big=big,
        nginx=nginx,
        leans="something",
    )


WARDS = [
    ward("pihole", "Gravemaw", "container", ["dns", "pi.hole", "127.0.0.1"], True, True),
    ward("front-proxy", "the Hollow Gatekeeper", "container", ["http", "http://127.0.0.1:80/"], True, True, True),
    ward("ntfy", "the Mute Bell", "container", ["http", "http://127.0.0.1:8090/"], True),
    ward("dokuwiki", "the Inkworm", "container", ["http", "http://127.0.0.1:8095/"], True),
    ward("pages", "the Paper Wraith", "unit", ["http", "http://127.0.0.1:8280/"], True),
    ward("gitlab", "the Many-Headed Fork", "container", ["state"], False, True),
    ward("database", "the Elephant King", "container", ["state"], False),
    ward("chat", "the Whisperer", "unit", ["state"], False),
]


class House:
    """Stands in for docker, systemctl, dig: what is up, what a restart does, and every command that was given."""

    def __init__(self):
        self.st = {}
        self.fix = {}
        self.cmds = []
        self.log = "all fine\nERROR: no space left on device password=hunter2\n"
        self.nginx = True
        self.docker = True

    def __call__(self, a, limit=20):
        self.cmds.append(a)
        n = (
            a[-1]
            if a[0] == "docker" and a[1] == "restart"
            else a[2]
            if a[:2] == ["docker", "inspect"]
            else a[3]
            if a[0] == "systemctl" and len(a) > 3
            else ""
        )
        if a[0] == "docker" and not self.docker:
            return False, "Cannot connect to the Docker daemon"
        if a[:2] == ["docker", "inspect"]:
            s = self.st.get(n, "up")
            return (
                (False, "Error: No such object: " + n)
                if s == "gone"
                else (
                    True,
                    {
                        "up": "running|healthy|0",
                        "deaf": "running|unhealthy|0",
                        "off": "exited||137",
                        "loop": "restarting||1",
                        "new": "running|starting|0",
                    }[s]
                    + "|false|0|2026-12-23T10:00:00.1Z",
                )
            )
        if a[:3] == ["systemctl", "--user", "show"]:
            s = self.st.get(n, "up")
            st, sub, res = {
                "up": ("active", "running", "success"),
                "deaf": ("active", "running", "success"),
                "off": ("inactive", "dead", "success"),
                "loop": ("activating", "auto-restart", "exit-code"),
            }[s]
            return True, f"ActiveState={st}\nSubState={sub}\nResult={res}\nNRestarts=0\nLoadState=loaded"
        if a[1] == "restart" or a[:3] == ["systemctl", "--user", "restart"]:
            if self.fix.get(n, True):
                self.st[n] = "up"
            return True, n
        if a[0] == "dig":
            return (
                (True, "127.0.0.1")
                if self.st.get("pihole", "up") == "up"
                else (False, ";; no servers could be reached")
            )
        if a[:2] == ["docker", "exec"]:
            return self.nginx, "nginx: test"
        return True, self.log if a[0] in ("docker", "journalctl") else ""

    def restarts(self):
        return [c for c in self.cmds if "restart" in c]


def make(**k):
    root = Path(tempfile.mkdtemp())
    h = House()
    d = Desk(root / "desk", root)
    t = [1e9]
    w = Wards(
        root,
        None,
        d,
        k.pop("wards", WARDS),
        run=h,
        repairs=k.pop("repairs", True),
        clock=lambda: t[0],
        pause=lambda s: t.__setitem__(0, t[0] + s),
        **k,
    )
    w.sent = []
    w.push = lambda s: w.sent.append(s["ward"]["key"])
    w.answers = lambda x: h("dig x".split())[0] if x["key"] == "pihole" else h.st.get(x["name"], "up") == "up"
    return w, h, d, t, root


def rounds(w, n=3):
    for _ in range(n):
        w.look()


def scout(w):
    for k in list(w.todo()):
        assert w.step(k, "Fern")


def report(d):
    return d.q("select * from items order by id desc limit 1")[0]


def repairs():
    w, h, d, t, root = make()
    rounds(w, 5)
    assert not w.siege and not h.restarts()
    # one or two bad checks are no outage; three are
    h.st["pihole"] = "deaf"
    rounds(w, 2)
    assert not w.siege
    h.st["pihole"] = "up"
    w.look()
    h.st["pihole"] = "deaf"
    rounds(w, 2)
    assert not w.siege
    w.look()
    s = w.siege
    assert s["boss"] == "Gravemaw" and w.todo() == list(wards.SCOUT) and not w.step("repair", "Fern")
    scout(w)
    assert not h.restarts() and w.todo() == ["repair"]
    assert (
        w.step("repair", "Moss") and h.restarts() == [["docker", "restart", "pihole"]] and not w.step("repair", "Fern")
    )
    w.check()
    assert s["end"] == "won" and not w.sent
    r = report(d)
    assert (
        r["private"] == 1
        and "hunter2" not in r["result"]
        and "[hidden]" in r["result"]
        and "no space left" in r["result"]
        and "Moss: restarted pihole" in r["result"]
    )
    d.overview()
    assert "pihole" not in json.dumps(d.public)
    w.leave()
    rounds(w)
    assert w.siege is None
    # a repair that does not help: two tries, then the owner is told, and no new boss until it has worked again
    h.st["pihole"] = "deaf"
    h.fix["pihole"] = False
    rounds(w)
    scout(w)
    w.step("repair", "Fern")
    w.check()
    assert w.todo() == ["repair"]
    w.step("repair", "Fern")
    w.check()
    assert w.siege["end"] == "retreated" and w.sent == ["pihole"] and len(h.restarts()) == 3
    w.leave()
    rounds(w, 6)
    assert w.siege is None
    h.st["pihole"] = "up"
    w.look()
    h.st["pihole"] = "deaf"
    rounds(w)
    scout(w)
    assert (
        w.siege["end"] == "retreated" and "24 hours" in w.siege["why"] and len(h.restarts()) == 3
    )  # three a day, also after a restart of the game
    assert len(Wards(root, run=h).past) == 3
    w.leave()
    t[0] += 90000
    h.st["pihole"] = "up"
    w.look()
    h.st["pihole"] = "deaf"
    h.fix["pihole"] = True
    rounds(w)
    scout(w)
    assert w.todo() == ["repair"]
    h.st["pihole"] = "up"
    n = len(h.restarts())
    w.step("repair", "Fern")
    assert w.siege["end"] == "won" and len(h.restarts()) == n  # back by itself: nothing is touched


def never():
    """Everything that must not be restarted."""

    def one(name, st, why, **set_):
        w, h, d, t, _ = make()
        for k, v in set_.items():
            setattr(h, k, v)
        h.st[name] = st
        rounds(w)
        scout(w)
        s = w.siege
        if not s["end"]:
            w.step("repair", "Fern")
        assert s["end"] == "retreated" and why in s["why"] and not h.restarts(), (name, st, s.get("why"), h.restarts())
        assert w.sent == ([] if name == "ntfy" else [s["ward"]["key"]])

    one("pihole", "off", "stopped by hand")
    one("pihole", "gone", "stopped by hand")
    one("pages.service", "off", "stopped by hand")
    one("front-proxy", "deaf", "configuration", nginx=False)
    for x in WARDS:
        if not x["repair"]:
            one(x["name"], "loop", "safe list")
    w, h, d, t, _ = make(repairs=False)
    h.st["pihole"] = "deaf"
    rounds(w)
    scout(w)
    s = w.siege
    assert (
        s["end"] == "retreated" and "switched off" in s["why"] and not h.restarts() and w.sent == ["pihole"]
    )  # as delivered
    assert Wards(Path(tempfile.mkdtemp())).repairs is False
    w, h, d, t, _ = make()
    h.docker = False
    rounds(w, 5)
    assert (
        all(x["ward"]["kind"] == "unit" for x in ([w.siege] if w.siege else [])) and not h.restarts()
    )  # Docker away: no verdict on containers
    w, h, d, t, _ = make()
    h.st = dict.fromkeys(("pihole", "ntfy", "dokuwiki", "pages.service"), "deaf")
    rounds(w)
    while w.siege:
        scout(w)
        assert w.siege["end"] == "retreated" and "at once" in w.siege["why"]
        w.leave()
    assert not h.restarts()
    w, h, d, t, _ = make()
    h.st["gitlab"] = "new"
    rounds(w, 9)
    assert not w.siege
    assert not any(c[0] not in ("docker", "systemctl", "dig", "journalctl") for c in h.cmds)


def away():
    """The address a check asks is gone from the machine (the network link is down): the service is left alone."""
    lan = [
        ward("pihole", "Gravemaw", "container", ["dns", "pi.hole", "192.0.2.2"], True, True),
        ward("dash", "the Storm Crow", "unit", ["http", "http://192.0.2.2:8787/"], True),
        ward("pages", "the Paper Wraith", "unit", ["http", "http://localhost:8280/"], True),
    ]
    gone = set()
    w, h, d, t, _ = make(wards=lan, own=lambda a: None if a == "localhost" else a not in gone)
    assert [w.here(x) for x in lan] == [True, True, None]
    # the link drops: the address is gone, the name service cannot be asked there
    gone.add("192.0.2.2")
    h.st["pihole"] = "deaf"
    rounds(w)
    s = w.siege
    scout(w)
    assert s["end"] == "retreated" and s["why"] == wards.AWAY and not h.restarts() and w.sent == ["pihole"], s
    assert "not on this machine" in s["found"]["status"] and "network link" in report(d)["result"]
    w.leave()
    rounds(w, 6)
    assert w.siege is None and not h.restarts()  # nothing new while the address stays away
    # the link is back and it still does not answer: now it is the service, and a hero may mend it
    gone.clear()
    w.look()
    s = w.siege
    assert s and s["ward"]["key"] == "pihole" and "pihole" not in w.away
    scout(w)
    assert w.todo() == ["repair"] and w.step("repair", "Moss") and h.restarts() == [["docker", "restart", "pihole"]]
    w.check()
    assert s["end"] == "won"
    # the link is back and it answers by itself: nothing is touched, and nothing is remembered
    w, h, d, t, _ = make(wards=lan, own=lambda a: None if a == "localhost" else a not in gone)
    gone.add("192.0.2.2")
    h.st["pihole"] = "deaf"
    rounds(w)
    scout(w)
    assert w.siege["end"] == "retreated" and w.away == {"pihole"}
    w.leave()
    gone.clear()
    h.st["pihole"] = "up"
    rounds(w, 4)
    assert w.siege is None and not w.away and not h.restarts()
    # the address goes while the heroes stand ready to restart: still nothing is restarted
    w, h, d, t, _ = make(wards=lan, own=lambda a: None if a == "localhost" else a not in gone)
    h.st["dash.service"] = "deaf"
    rounds(w)
    scout(w)
    assert w.todo() == ["repair"]
    gone.add("192.0.2.2")
    w.step("repair", "Fern")
    assert w.siege["end"] == "retreated" and w.siege["why"] == wards.AWAY and not h.restarts()
    # it goes after a restart that did not help: said with the rest, and looked at anew once it is back
    gone.clear()
    w, h, d, t, _ = make(wards=lan, own=lambda a: None if a == "localhost" else a not in gone)
    h.st["pihole"], h.fix["pihole"] = "deaf", False
    rounds(w)
    scout(w)
    w.step("repair", "Fern")
    gone.add("192.0.2.2")
    w.check()
    assert w.siege["end"] == "retreated" and w.siege["why"].endswith(wards.AWAY) and len(h.restarts()) == 1
    assert w.away == {"pihole"}
    # a check by name, or on this machine's own loop, is as before; and the real question to the machine sends nothing
    gone.clear()
    w, h, d, t, _ = make(wards=lan, own=lambda a: None if a == "localhost" else a not in gone)
    h.st["pages.service"] = "deaf"
    rounds(w)
    scout(w)
    assert w.todo() == ["repair"]
    assert wards.has_address("127.0.0.1") is True and wards.has_address("::1") is True
    assert wards.has_address("pi.hole") is None and wards.has_address("") is None
    assert wards.has_address("192.0.2.2") is not True  # an address kept for examples: no machine has it


def file():
    """The list of services: the example is good, and a mistake is named instead of guessed at."""
    here = ROOT
    ex = wards.load(here / "wards.example.json")
    assert len(ex) == 4 and not any(w["repair"] for w in ex)
    f = Path(tempfile.mkdtemp()) / "wards.json"
    good = dict(key="wiki", boss="the Inkworm", kind="unit", name="wiki.service")
    f.write_text(json.dumps([good]))
    w = wards.load(f)[0]
    assert (w["repair"], w["big"], w["nginx"], w["check"]) == (False, False, False, ["state"])
    for bad in (
        dict(kind="vm"),
        dict(name="-rf"),
        dict(name="a b"),
        dict(name="x;reboot"),
        dict(repair="yes"),
        dict(check=["run", "x"]),
        dict(check=["http", "file:///etc/passwd"]),
        dict(check=["dns", "-f", "x"]),
        dict(check="state"),
        dict(boss=""),
        dict(key=""),
    ):
        f.write_text(json.dumps([{**good, **bad}]))
        try:
            wards.load(f)
            raise AssertionError(f"accepted {bad}")
        except ValueError as e:
            assert "entry 1" in str(e)
    for t in ([good, good], {}, [1]):
        f.write_text(json.dumps(t))
        try:
            wards.load(f)
            raise AssertionError(f"accepted {t}")
        except ValueError:
            pass


def bell():
    """Nobody comes: it is done all the same."""
    w, h, d, t, _ = make()
    h.st["pages.service"] = "loop"
    rounds(w)
    w.bell()
    assert not w.siege["found"]
    for _ in range(6):
        t[0] += wards.BELL + 1
        w.bell()
    w.check()
    assert (
        w.siege["end"] == "won"
        and h.restarts() == [["systemctl", "--user", "restart", "pages.service"]]
        and "village bell" in report(d)["result"]
    )


def clumsy():
    """A look that goes wrong must not hold up the repair."""
    w, h, d, t, _ = make()
    h.st["pihole"] = "deaf"
    rounds(w)

    def bad(w):
        raise ValueError("oops")

    w.see_machine = w.see_logs = bad
    scout(w)
    assert w.todo() == ["repair"]


def locks():
    """Nothing is called while the ward's lock is held: the game holds its own lock when it asks for ours."""
    w, h, d, t, _ = make()
    free = lambda: not w.lock._is_owned()
    file, run_ = d.file_report, w.run

    def report_(*a):
        assert free()
        return file(*a)

    def cmd(*a):
        assert free(), a
        return run_(*a)

    d.file_report, w.run = report_, cmd
    w.push = lambda s: w.sent.append(free())
    for fix in (True, False):
        h.fix["pihole"] = fix
        h.st["pihole"] = "deaf"
        rounds(w)
        scout(w)
        w.step("repair", "a")
        w.check()
        w.siege["end"] or (w.step("repair", "a"), w.check())
        assert w.siege["end"]
        w.leave()
    assert w.sent == [True]


def hide():
    for a in (
        "password=hunter2",
        "PASSWORD: 'hunter2'",
        "Authorization: Bearer hunter2",
        "postgres://bob:hunter2@db/x",
        '"api_key": "hunter2"',
        "token hunter2",
        "eyJhunter2aaaaaaaaaaaaaaaaaaaaaa.b.c",
    ):
        assert "hunter2" not in redact("x " + a + " y"), redact(a)
    assert redact("ERROR disk full at /var/lib") == "ERROR disk full at /var/lib"


def put(g, kind, plot):
    """A building on the home screen, as the heroes would have built it."""
    b = g.new_thing(kind, (0, 0), "Fern")
    b["plot"] = plot
    g.built.append(b)
    return b


def repair(g, kiln, store, bench):
    """What a boss broke is repaired by hand at the camp, one step at a time, by whoever likes to."""
    took = []
    g.busy_for = lambda h, doing, s: took.append((h, doing, s))
    lv = lambda b: g.wreck.get(str(b["n"]), {}).get("level", 0)
    for h in g.h:
        g.h[h].update(place="pond", energy=90, food=90)
    assert g.repair_options("Fern", "pond") == [] and g.repair_goals("Fern") == ["camp"]
    assert "the kiln, the storehouse, the workbench broken" in g.repair_view(
        "Fern"
    ) and "whenever you like" in g.repair_view("Fern")
    assert g.repair_do("Fern", "repair the kiln") and g.feed[-1]["kind"] == "fail" and lv(kiln) == 3  # not from afar
    assert not g.repair_do("Fern", "mend the tools")  # not ours
    g.h["Fern"]["place"] = g.h["Moss"]["place"] = "camp"
    was, g.phase = g.phase, "roam"  # it is offered while they roam, among everything else there is to do
    assert g.repair_options("Fern", "camp") == ["repair the kiln"] and "repair the kiln" in g.options("Fern")
    assert "can be repaired at the camp" in g.wild_view("Fern")
    e0 = g.h["Fern"]["energy"]
    g.perform("Fern", "repair the kiln")
    assert (
        lv(kiln) == 2 and g.feed[-1]["text"] == "cleared the rubble of the kiln" and took == [("Fern", "building", 14)]
    )
    assert g.h["Fern"]["energy"] < e0 and g.wreck_state()[0] == [kiln["n"], 2]
    assert g.repair_options("Moss", "camp") == ["repair the storehouse"]  # the worst first
    g.h["Moss"]["energy"] = 5
    assert g.weary("Moss") and g.repair_options("Moss", "camp") == []  # a tired hero is not asked
    g.h["Moss"]["energy"] = 90
    for b in (store, bench):
        g.repair_do("Moss", f"repair the {b['kind']}")
    assert [lv(kiln), lv(store), lv(bench)] == [2, 2, 2]
    g.repair_do("Fern", "repair the kiln")
    assert lv(kiln) == 1 and "raised the walls of the kiln" in g.feed[-1]["text"]
    deeds = []
    g.deed = lambda kind, id: deeds.append((kind, id))  # a small deed, once the building stands again and not before
    g.perform("Fern", "repair the kiln")  # as a hero's turn does it: the record is written down right away
    assert str(kiln["n"]) not in g.wreck and g.feed[-1]["text"] == "patched the last cracks: the kiln stands again"
    assert len(deeds) == 1 and deeds[0][0] == "small" and deeds[0][1].startswith(f"rebuilt-{kiln['n']}-")
    assert json.loads((g.root / "journal.json").read_text())["world"]["wreck"].keys() == g.wreck.keys()
    # struck again while a hero is at it: that step is lost, and it waits until the new fight is settled
    g.busy_for = lambda h, doing, s: g.wreck[str(store["n"])].update(level=3, free=False)
    g.repair_do("Fern", "repair the storehouse")
    assert lv(store) == 3 and "struck again" in g.feed[-1]["text"] and g.feed[-1]["kind"] == "fail"
    assert g.repair_options("Fern", "camp") == ["repair the workbench"] and "storehouse" not in g.repair_view("Fern")

    def stopped(*a):
        raise KeyboardInterrupt

    g.busy_for = stopped
    try:
        g.repair_do("Fern", "repair the workbench")
    except KeyboardInterrupt:
        pass
    assert lv(bench) == 2  # broken off: nothing is counted
    # both may work on the same building; if the partner finishes it first, the other one just lent a hand
    g.wreck[str(bench["n"])]["level"] = 1
    g.busy_for = lambda h, doing, s: h == "Fern" and g.repair_do("Moss", "repair the workbench")
    g.repair_do("Fern", "repair the workbench")
    assert (
        lv(bench) == 0
        and g.feed[-1]["text"] == "lent a hand at the workbench, and it was done"
        and g.feed[-1]["who"] == "Fern"
    )
    assert "stands again" in g.feed[-2]["text"] and g.feed[-2]["who"] == "Moss" and len(deeds) == 2
    g.busy_for = lambda *a: None
    while g.repair_todo():
        g.repair_do("Moss", g.repair_options("Moss", "camp")[0])
    assert list(g.wreck) == [str(store["n"])] and g.repair_goals("Moss") == [] and g.repair_view("Moss") == ""
    del g.wreck[str(store["n"])]
    del g.busy_for, g.deed
    g.phase = was


def raid():
    """A real boss breaks buildings, nearest to the ruins first; after a win or once the service works they can be repaired by hand."""
    w, h, d, t, _ = make()
    root = Path(tempfile.mkdtemp())
    shutil.copy(ROOT / "practice.json", root)
    g = Game(root, Script(), Script(), speed=1, seed=4, desk=d, wards=w)
    far, kiln, home, store, bench, tower = (
        put(g, "forge", [13, 8, 2, 2]),
        put(g, "kiln", [8, 15, 2, 2]),
        put(g, "Fern's cottage", [5, 15, 3, 3]),
        put(g, "storehouse", [2, 13, 3, 3]),
        put(g, "workbench", [8, 13, 2, 1]),
        put(g, "light tower", [12, 1, 2, 3]),
    )
    put(g, "garden", [6, 16, 3, 2])
    away = g.new_thing("kiln", (2, 1), "Moss")
    away["plot"] = [86, 40, 2, 2]
    g.built.append(away)
    assert [b["kind"] for b in g.raid_targets()] == ["kiln", "storehouse", "workbench", "forge", "light tower"]
    ink = next(x for x in WARDS if x["key"] == "dokuwiki")
    s = dict(ward=ink, end=None)
    f = g.foe = dict(name=ink["boss"], practice=False, big=False, over=None, raid=None, t=time.time(), look=0, hp=100)

    def strike():
        f["raid"]["t"] = 0  # its time has come
        g.raid_look(f, s)

    g.raid_plan(f, "first")
    assert f["raid"]["n"] == kiln["n"] and 7 < f["raid"]["t"] - time.time() <= 8
    g.raid_look(f, s)
    assert not g.wreck  # not before its time
    strike()
    assert g.wreck_state() == [[kiln["n"], 1]] and g.feed[-1]["text"] == "cracked the walls of the kiln"
    assert g.feed[-1]["kind"] == "note" and not any(
        "kiln" in e for e in g.events
    )  # a sight, nothing the heroes must act on
    assert 11 < f["raid"]["t"] - time.time() <= 12 and g.boss_state()["raid"][0] == kiln["n"]
    strike()
    strike()
    assert g.wreck[str(kiln["n"])]["level"] == 3 and "in rubble" in g.feed[-1]["text"]
    assert f["raid"]["n"] == store["n"]  # in rubble: on to the next
    for _ in range(9):
        f["raid"] and strike()
    assert f["raid"] is None  # three buildings, then it has had enough
    assert g.wreck_state() == sorted([b["n"], 3] for b in (kiln, store, bench))
    assert all(str(b["n"]) not in g.wreck for b in (far, home, tower, away))
    st = json.dumps(g.state())
    assert "dokuwiki" not in st and g.state()["wreck"] == g.wreck_state() and g.state()["boss"]["raid"] is None
    f["big"] = True  # one that harms more gets further
    g.raid_plan(f, "every")
    assert f["raid"]["n"] == far["n"] and 7 < f["raid"]["t"] - time.time() <= 8
    s["end"] = "retreated"
    f["raid"]["t"] = 0
    g.raid_look(f, s)
    assert str(far["n"]) not in g.wreck  # the fight is over: nothing more is struck
    g.foe = None
    # after a retreat it stays as long as the service fails, over a restart as well
    g.keep_journal()
    assert "dokuwiki" in (root / "journal.json").read_text()
    g2 = Game(root, Script(), Script(), speed=1, seed=4, desk=d, wards=w)
    assert g2.wreck == g.wreck and g2.wreck_state() == g.wreck_state()
    g.wreck_look()
    assert len(g.wreck) == 3  # no look at the service yet: no verdict
    assert not w.ailing(60)
    h.st["dokuwiki"] = "off"
    rounds(w, 1)
    g.wreck_t = 0
    g.wreck_look()
    assert len(g.wreck) == 3
    assert w.ailing(60)  # down since a moment ago
    t[0] += 100
    assert not w.ailing(60) and w.ailing(1000)
    g.wreck_t = time.time()
    h.st["dokuwiki"] = "up"
    rounds(w, 1)
    g.wreck_look()
    assert len(g.wreck) == 3  # asked only now and then
    g.wreck_t = 0
    g.wreck_look()
    assert not w.ailing(1000)
    # the service works again: nothing stands again by itself, but now it can be repaired, and that is said once
    said = "The danger is over. What was broken can be repaired now: the kiln, the storehouse, the workbench"
    assert len(g.wreck) == 3 and all(e["free"] for e in g.wreck.values()) and g.feed[-1]["text"] == said
    assert json.loads((root / "journal.json").read_text())["world"]["wreck"] == g.wreck
    assert Game(root, Script(), Script(), speed=1, seed=4, desk=d, wards=w).wreck == g.wreck  # kept over a restart
    n = len(g.feed)
    g.wreck_t = 0
    g.wreck_look()
    assert len(g.feed) == n
    repair(g, kiln, store, bench)
    # a service that is no longer watched holds nothing down, and a record of a building that is gone is dropped
    g.wreck = {
        "9999": dict(level=2, t=1.0, ward=dict(key="gone", kind="unit", pages=[]), free=False),
        str(far["n"]): dict(level=1, t=1.0, ward=dict(key="gone", kind="unit", pages=[]), free=False),
    }
    g.wreck_t = 0
    g.wreck_look()
    assert list(g.wreck) == [str(far["n"])] and g.wreck[str(far["n"])]["free"] and "the forge" in g.feed[-1]["text"]
    (root / "journal.json").write_text(
        json.dumps(
            dict(
                entries=[],
                shelf={},
                world=dict(
                    wreck={"3": dict(level=9, ward=dict(key="x")), "4": 5, "5": dict(level=1, ward=dict(key="x"))}
                ),
            )
        )
    )
    old = Game(root, Script(), Script(), speed=1, seed=4, desk=d, wards=w).wreck
    assert (
        list(old) == ["5"] and old["5"]["free"] is False
    )  # a record from before repairs by hand: freed at the next look


def aside():
    """A boss calls the heroes away from a news reel: whoever sat in the studio says so, the other does not."""
    w, h, d, t, _ = make()
    root = Path(tempfile.mkdtemp())
    shutil.copy(ROOT / "practice.json", root)
    w.pause = lambda s: time.sleep(0.01)
    g = Game(root, Script(), Script(), speed=600, seed=4, desk=d, wards=w)
    h.st["gitlab"] = "off"  # one that is only looked at
    rounds(w)
    assert w.siege and g.alarm()
    g.h["Fern"]["set"] = True
    x = threading.Thread(target=g.fight, daemon=True)
    x.start()
    t0 = time.time()
    while not g.foe and time.time() - t0 < 5:
        time.sleep(0.01)
    said = [(f["who"], f["kind"]) for f in g.feed if f["text"] == "sets the reel work aside"]
    assert said == [("Fern", "note")] and not any("reel work" in e for e in g.events), g.feed
    scout(w)
    x.join(20)
    assert not x.is_alive() and g.foe is None and not g.alarm()


def play(real=True, gear=True, late=False, asleep=False):
    w, h, d, t, _ = make()
    root = Path(tempfile.mkdtemp())
    shutil.copy(ROOT / "practice.json", root)
    w.pause = lambda s: time.sleep(0.01)

    class B(Script):
        def decide(self, *a):
            if asleep:
                from heroworld.game.world import Paused

                raise Paused()
            return super().decide(*a)

    g = Game(
        root,
        B(),
        Script(),
        speed=200,
        seed=4,
        roam_minutes=0 if late else 1e9,
        desk=d,
        wards=w,
        practice_hours=0 if real else 0.01,
    )
    kiln = put(g, "kiln", [8, 15, 2, 2])
    if gear:
        for k in ("stone sword", "wooden shield"):
            x = g.new_thing(k, (0, 0), "Fern")
            x["left"] = x["of"] = 25 if real else 250
            g.tools.append(x)
    ts = [threading.Thread(target=g.hero_loop, args=(n,), daemon=True) for n in HEROES] + [
        threading.Thread(target=g.direct, daemon=True)
    ]
    for x in ts:
        x.start()
    time.sleep(0.4)
    if real:
        h.st["pihole"] = "deaf"
        rounds(w)
    seen, t0 = (
        [],
        time.time(),
    )  # tired heroes may retreat from practice and come back rested: that takes a second fight, and gear that lasts for it
    while time.time() - t0 < (25 if real else 50) and not (g.slain and g.foe is None):
        s = json.dumps(g.state())
        b = g.state()["boss"]
        assert "pihole" not in s and "restart" not in s and "docker" not in s
        if b and (not seen or seen[-1] != b["hp"]):
            seen.append(b["hp"])
        assert not b or b["t"] <= time.time()
        assert not b or b["raid"] is None or (real and b["raid"][0] == kiln["n"])
        assert real or not g.wreck  # a practice boss breaks nothing
        if asleep:
            t[0] += 5
            w.bell()
        if w.siege and w.siege["stage"] == "check" and not w.siege["end"]:
            w.check()
        time.sleep(0.01)
    time.sleep(0.3)
    g.stop = True
    g.touch()
    # a turn may still be running: a hero at the last step of a repair has taken the kiln off the list of what is broken
    # and not yet said so. Wait for the turns to end before the feed is held against that list
    end = time.time() + 5 * patience()
    for x in ts:
        x.join(max(0, end - time.time()))
    assert g.slain, (seen, w.siege, g.phase)
    print(
        "  retreats",
        sum("train harder" in f["text"] for f in g.feed),
        "| strength over time",
        seen[:14],
        "| energy",
        [d["energy"] for d in g.h.values()],
        "| gear",
        [(x["kind"], x["left"]) for x in g.tools],
    )
    assert any("trophy" in k for k in g.shelf)
    assert json.loads((root / "journal.json").read_text())["world"]["slain"] == g.slain
    assert (len(h.restarts()) == 1) if real else not h.restarts()
    # what the raid and the repair said about the kiln; a rune found on it, say, is another matter
    raid = ("cracked", "smoking", "rubble", "can be repaired", "raised the walls", "stands again")
    struck = [f["text"] for f in g.feed if "kiln" in f["text"] and any(w in f["text"] for w in raid)]
    print("  the kiln:", struck)
    # won: what it broke can be repaired by hand from now on; nothing stands again by itself
    assert all(e["free"] for e in g.wreck.values()) and g.state()["wreck"] == g.wreck_state()
    assert bool(g.wreck) == any(
        "cracked" in x or "smoking" in x or "rubble" in x for x in struck
    ) or "stands again" in str(struck)
    assert not struck or (real and "The danger is over. What was broken can be repaired now: the kiln" in struck)


T = dict(
    file=file,
    locks=locks,
    clumsy=clumsy,
    repairs=repairs,
    never=never,
    away=away,
    bell=bell,
    hide=hide,
    raid=raid,
    aside=aside,
    fight=play,
    bare=lambda: play(gear=False),
    practice=lambda: play(real=False),
    duringquest=lambda: play(late=True),
    asleep=lambda: play(asleep=True),
)
if __name__ == "__main__":
    for n in sys.argv[1:] or T:
        T[n]()
        print(n, "ok")
