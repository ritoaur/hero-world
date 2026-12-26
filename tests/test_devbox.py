"""The dev box, with a box, a mind and a store that are made up.   python3 tests/test_devbox.py [group ...]"""

from root import ROOT, code_file  # first: the way to the game's code
import json, random, shutil, sys, tempfile, threading, time
from pathlib import Path
from heroworld.atlas import startmap  # first: the tests do not depend on how far the world has grown
from heroworld.outside import drills
from heroworld.atlas import land
from heroworld.outside.devbox import AT, IMPS, LOOK, Gate
from heroworld.outside.drills import FAULTS, SAME, Keeper, chance, pick
from heroworld.atlas.land import LAND, SPOTS, route
from heroworld.game.world import HEROES, Game, Paused, Script

HERE = ROOT
SECRET = "the-real-cause"
F, M = HEROES


class Box:
    """One program is stopped; restarting it mends everything."""

    def __init__(self):
        self.there, self.well, self.asked, self.slow = True, True, [], 0

    def __call__(self, q):
        self.asked.append(q["do"])
        time.sleep(self.slow)
        if not self.there:
            raise OSError("no way to it")
        if q["do"] == "here":
            return dict(here=False)
        if q["do"] in ("new", "fault"):
            self.well = q["do"] == "new"
            return dict(good=self.well, seen="the page does not open", cause=SECRET)
        if q["do"] == "act" and (q["what"], q.get("name")) == ("restart", "app"):
            self.well = True
        if q["do"] == "check":
            return dict(good=self.well, seen="all is well" if self.well else "the page does not open")
        if q.get("what") == "status":
            return dict(said="page: running\napp: STOPPED\nstore: running\nworker: running")
        return dict(said="nothing new", ok=True)


class Mind:
    """Looks a few times, then restarts what is stopped."""

    def __init__(self, looks=3):
        self.looks, self.asked, self.away, self.hold = looks, [], None, None

    def __call__(self, system, user, n, schema):
        self.asked.append(system + user)
        if self.hold and len(self.asked) > 2:
            self.hold.wait(30)  # the third answer waits until the test lets it go
        if self.away:
            raise self.away
        move = "look which programs run" if len(self.asked) <= self.looks else "restart app"
        return json.dumps(dict(why="so it seems", say="hm", move=move))


class Kept:
    def __init__(self):
        self.rows, self.closed = [], 0

    def write(self, table, row):
        self.rows.append((table, dict(row)))

    def send(self):
        pass

    def close(self, run):
        self.closed += 1
        return True

    def last(self):
        return [r for t, r in self.rows if t == "drill"][-1]


def game(speed=600, looks=3, seed=5, root=None, live=True, **k):
    """A game in which they roam and nothing else is on, with the box beside the camp."""
    root = root or Path(tempfile.mkdtemp())
    shutil.copy(HERE / "practice.json", root)
    box, mind, kept = Box(), Mind(looks), Kept()
    g = Game(
        root,
        Script(),
        Script(),
        speed=speed,
        seed=seed,
        roam_minutes=1e9,
        coins={},
        devbox=dict(gate=box, ask=mind, keeper=kept, name="made up", **k),
    )
    g.heard, tell = [], g.tell

    def hear(who, text, *a, **kw):
        g.heard.append(f"{who} {text}")
        return tell(who, text, *a, **kw)

    g.tell = hear
    if live:
        g.phase, g.gate, g.free = "roam", True, True
        g.box["state"], g.box_seen = "well", time.time() + 1e9  # the practice machine answers; nobody asks it again
    return g, box, mind, kept


def until(what, why, secs=20):
    t = time.time()
    while not what():
        assert time.time() - t < secs, why
        time.sleep(0.005)


def stay(g, *heroes):
    """These two live their turns at the dev box, as hero_loop would let them."""

    def live(h):
        g.box_do(h, LOOK)
        while g.box_call(h):
            g.box_beat(h)

    for h in heroes:
        threading.Thread(target=live, args=(h,), daemon=True).start()


def over(g, kept):
    until(lambda: not g.box_going, "the drill never ended")
    assert not g.box_in and g.box["state"] not in ("alert", "broken")
    r = kept.last()
    assert r["ended"] and r["result"] in ("mended", "not mended", "called off", "nobody came")
    return r


def dice():
    """About three a day, counted only while one could come; never the same fault twice running; no dice when it is not the moment."""
    rng, days = random.Random(3), 3000
    got = []
    for _ in range(days):
        n, last = 0, -1e9
        for m in range(
            630
        ):  # the practice machine is on for ten and a half hours, and they are free for four minutes out of five
            if m - last >= 90 and rng.random() < 0.8 and rng.random() < chance(3):
                n, last = n + 1, m
        got.append(n)
    assert 2.7 < sum(got) / days < 3.4 and got.count(0) / days < 0.03 and max(got) <= 7, sum(got) / days
    assert chance(0) == 0 and chance(1000) == 0.1
    seen = [""]
    for _ in range(20000):
        seen.append(pick(rng, seen[-1]))
    n = {f: seen.count(f) for f in FAULTS}
    assert not any(a == b for a, b in zip(seen, seen[1:])) and set(SAME) < set(FAULTS) == set(IMPS)
    assert max(n[f] for f in SAME) < 0.65 * min(n[f] for f in FAULTS if f not in SAME), n

    g, box, _, _ = game(speed=1)
    g.box_chance, begun = 1, []
    g.box_begin = lambda: begun.append(1)

    def throws(**change):
        old = {k: getattr(g, k) for k in change}
        for k, v in change.items():
            setattr(g, k, v)
        g.box_minute, n = 0, len(begun)
        g.box_look()
        for k, v in old.items():
            setattr(g, k, v)
        return len(begun) > n

    yes = lambda: True
    assert throws() and not throws(box_minute=0, box_going=True)
    assert not throws(box=dict(g.box, state="off")) and not throws(box_kept=dict(t=time.time() - 5300, fault="disk"))
    assert throws(box_kept=dict(t=time.time() - 5500, fault="disk")) and not throws(has_time=lambda: False)
    for busy in ("inbox", "urgent", "alarm", "scene_on", "evening", "night_due"):
        assert not throws(**{busy: yes}), busy
    assert not throws(phase="quest") and not throws(reading=dict(alarm=True, todo=["errors"]))
    assert throws(reading=dict(alarm=False, todo=["errors"]))  # an ordinary reading is no reason
    for d in g.h.values():
        d["energy"] = 20
    assert not throws()
    n = len(begun)
    g.box_look(), g.box_look()  # within one minute the dice are thrown once
    assert len(begun) == n and not box.asked


def alone():
    """One hero alone plays the whole drill; every step is kept; nothing is paid."""
    g, box, mind, kept = game()
    before = (dict(g.pack), len(g.deeds) if hasattr(g, "deeds") else 0, dict(g.h[F]))
    g.box_begin("stopped", 7)
    until(lambda: g.box["state"] == "alert", "no alert")
    assert g.box_options(F, AT) == [LOOK] and "only practice" in g.box_view(F) and not g.box_goals(F)
    stay(g, F)
    r = over(g, kept)
    steps = [x for t, x in kept.rows if t == "step"]
    assert r["result"] == "mended" and r["steps"] == 4 and [s["hero"] for s in steps] == [F] * 4 and r["run"] == "live"
    assert g.box["state"] == "mended" and g.box["lamps"] == [True] * 4 and g.box["n"] == 4 and box.asked[-1] == "gone"
    assert g.h[F]["pos"] in [(g.box_plot[0] + i, g.box_plot[1] + 2) for i in (1, 3)] and g.h[F]["place"] == AT
    until(lambda: g.h[F]["doing"] == "thinking", "still at it")
    assert dict(g.pack) == before[0] and (len(g.deeds) if hasattr(g, "deeds") else 0) == before[1]
    assert abs(g.h[F]["food"] - before[2]["food"]) < 1 and abs(g.h[F]["energy"] - before[2]["energy"]) < 1
    assert g.box_options(F, AT) == [] and g.box_view(F) == "" and not g.box_practice()
    told = json.dumps([g.heard, list(g.feed), list(g.events), mind.asked, g.box, g.box_state()])
    assert SECRET not in told and "stopped" not in json.dumps(g.box_state()) and r["cause"] == SECRET
    assert json.loads((g.root / "devbox.json").read_text())["fault"] == "stopped"


def together():
    """Both take turns, also when the second comes later. Who sits there makes no other move, and roaming does not end under them."""
    g, _, mind, kept = game(looks=9)
    mind.hold = threading.Event()  # otherwise the drill may be over before the second hero has come
    g.box_begin("two", 7)
    until(lambda: g.box["state"] == "alert", "no alert")
    stay(g, F)
    until(lambda: g.box["n"] >= 2, "Fern does not begin")
    assert g.box_call(F) and not g.box_call(M) and g.box_practice() and F in g.box_view(M) and not g.box_view(F)
    g.practice_hours, g.trained, g.gear = 1, 0, lambda: ("metal sword", "metal shield")
    assert not g.want_practice()
    stay(g, M)
    until(lambda: M in g.box_in, "Moss does not come")
    mind.hold.set()
    r = over(g, kept)
    who = [x["hero"] for t, x in kept.rows if t == "step"]
    i = who.index(M)
    assert i >= 2 and who[:i] == [F] * i and all(a != b for a, b in zip(who[i - 1 :], who[i:])) and len(who) == 10, who
    assert r["result"] == "mended" and g.want_practice() and [x[0] for x in g.box["moves"]] == who[-4:]


def away():
    """Nobody comes: no pull while it lasts, no reproach after, and the imps climb back in."""
    g, box, mind, kept = game(wait=30)
    seen = []
    g.h[M]["place"] = "pond"
    g.box_begin("disk", 1)
    until(lambda: g.box["state"] == "alert", "no alert")
    t = time.time()
    while g.box_going:
        with g.cond:
            if g.box_open(M):
                seen.append((tuple(g.box_goals(M)), g.box_view(M), len(g.options(M)) > 1, LOOK in g.options(M)))
        time.sleep(0.05)
    assert (
        2.5 < time.time() - t < 20 and len(set(seen)) == 1 and seen[0][0] == (AT,) and seen[0][2:] == (True, False)
    ), set(seen)
    g.box_going, g.box["state"] = (
        True,
        "alert",
    )  # building time offers the building work, and the way to the imps beside it
    g.works_must = lambda h: ["work on the hut", "rest a while"]
    assert g.options(F) == ["work on the hut", "rest a while", LOOK]
    assert g.options(M) == ["work on the hut", "rest a while", f"go to the {AT}"]
    g.gauges_must = lambda h, late=False: ["check the errors gauge"]  # what is real stays alone
    assert g.options(F) == ["check the errors gauge"]
    g.box_going, g.box["state"] = False, "well"
    del g.gauges_must
    assert g.options(F) == ["work on the hut", "rest a while"]
    r = over(g, kept)
    assert r["result"] == "nobody came" and r["steps"] == 0 and not mind.asked and box.asked[-1] == "gone"
    assert g.box["state"] == "well" and any("climbed back" in x for x in g.heard)
    g.box_do(F, LOOK)  # too late
    assert not g.box_in and "gone" in g.heard[-1]


def broken():
    """Whatever breaks off, there is a result, and nothing keeps going on."""
    for why in ("inbox", "urgent", "alarm", "scene_on", "evening", "night_due", "phase", "gauge"):
        for waiting in (True, False):
            g, box, _, kept = game(looks=99)
            box.slow = 0.01
            g.box_begin("port", 1)
            until(lambda: g.box["state"] == "alert", "no alert")
            if not waiting:
                stay(g, F, M)
                until(lambda: g.box["n"] > 1, "they do not begin")
            if why == "phase":
                g.phase = "home"
            elif why == "gauge":
                g.reading = dict(alarm=True, todo=["errors"], done=[], busy=0, t=time.time())
            else:
                setattr(g, why, lambda: True)
            r = over(g, kept)
            assert r["result"] == "called off" and box.asked[-1] == "gone" and g.box["state"] == "well", (
                why,
                waiting,
                r,
            )

    g, box, mind, kept = game(looks=99)  # their mind steps aside for a picture
    g.box_begin("port", 1)
    stay(g, F) if not until(lambda: g.box["state"] == "alert", "no alert") else 0
    until(lambda: g.box["n"] > 1, "Fern does not begin")
    mind.away = Paused()
    assert over(g, kept)["result"] == "called off"

    g, box, mind, kept = game(looks=99)  # the practice machine is switched off in the middle
    g.box_begin("port", 1)
    until(lambda: g.box["state"] == "alert", "no alert")
    stay(g, F)
    until(lambda: g.box["n"] > 1, "Fern does not begin")
    box.there = False
    assert over(g, kept)["result"] == "called off"
    g.box_seen = 0
    g.box_look()
    until(lambda: g.box["state"] == "off", "the sign is not covered")
    assert kept.closed == 1
    g.box_begin("port", 1)  # and an alert now is none at all
    n = len(kept.rows)
    until(lambda: not g.box_going, "hangs")
    assert len(kept.rows) == n and g.box["state"] == "off" and g.box_seen == 0

    d = Path(tempfile.mkdtemp())  # the store: what the last game left open gets its end
    k = Keeper(d, "db")
    said = []
    k.sql = lambda text: said.append(text) or True
    k.file.write_text(json.dumps(dict(table="step", row=dict(drill="1"))) + "\n")
    assert (
        k.close("live") and not k.file.exists() and len(said) == 2 and "insert" in said[0] and "'called off'" in said[1]
    )
    assert k.close("x'; drop table drill; --") and "drop" not in said[-1] and Keeper(d).close("live")

    half = Path(tempfile.mkdtemp()) / "gate"  # the way to the box
    half.write_text("#!/bin/sh\ncat\n"), half.chmod(0o755)
    assert Gate([half])(dict(do="here")) == dict(do="here")
    for bad in ("exit 1", "echo no", "echo []"):
        half.write_text("#!/bin/sh\n" + bad + "\n")
        try:
            Gate([half])(dict(do="here"))
        except (OSError, ValueError):
            continue
        raise AssertionError(bad)


def place():
    """It stands on free ground by the camp, in nobody's way, and makes room for what is there."""
    g, *_ = game()
    x, y, w, h = g.box_plot
    cells = {(x + i, y + j) for i in range(w) for j in range(h)}
    home = [s for p, d in LAND.items() if d["area"] == (0, 0) for s in SPOTS[p]]
    assert all(land.tile(*c) == "X" for c in cells) and not cells & set(home)
    assert all(route(SPOTS[AT][0], s) for s in [*home, (x + 1, y + 2), (x + 3, y + 2)])
    land.restore()
    root = Path(tempfile.mkdtemp())
    land.put([(x, y)], "X")  # somebody has built there: with the game set up again it goes elsewhere
    old, land.restore = land.restore, lambda: None
    try:
        g2, *_ = game(root=root)
        assert g2.box_plot and g2.box_plot[0] != x
        land.put([(i, j) for i in range(7, 19) for j in (10, 11)], "X")
        g3, *_ = game(root=root)
        assert not g3.box_on_ and g3.box_state() is None and g3.box_options(F, AT) == []
    finally:
        land.restore = old
        land.restore()


def page():
    """Without the setting nothing is there. With it the page gets words and imps, never the cause, and the files know each other."""
    g = Game(Path(tempfile.mkdtemp()), Script(), Script(), seed=1)
    g.box_look()
    assert not g.box_on_ and g.state()["devbox"] is None and not g.box_going and land.tile(11, 10) != "X"
    assert not game(a_day=0)[0].box_on_
    land.restore()
    g, *_ = game()
    s = g.state()["devbox"]
    assert set(s) == {"state", "t", "kinds", "lamps", "seen", "moves", "n", "until", "plot", "who"}
    imps = (HERE / "static/imps.js").read_text()
    from heroworld.outside.devbox import DOING

    assert all(f'"{d}"' in imps for d in DOING) and all(f"  {k}(" in imps for v in IMPS.values() for k in v)
    index, server = (HERE / "static/index.html").read_text(), code_file("page.py").read_text()
    assert index.index("/era1.js") < index.index("/imps.js") < index.index("/game.js") and '"/imps.js"' in server
    assert "S.devbox" in (HERE / "static/game.js").read_text() and 'id="devbox"' in index
    for f in ("devbox.json", "drills-waiting.jsonl"):  # lived files: never overwritten, never committed
        assert f in (HERE / "tools/deploy.sh").read_text() and f in (HERE / ".gitignore").read_text()
    assert drills.STEPS == 15


T = dict(dice=dice, alone=alone, together=together, away=away, broken=broken, place=place, page=page)
if __name__ == "__main__":
    for n in sys.argv[1:] or T:
        T[n]()
        land.restore()
        print(n, "ok", flush=True)
