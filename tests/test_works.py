"""Long work: buildings in stages, houses for every area, a calmer day. No model.   python3 tests/test_works.py [group ...]"""

import root  # first: the way to the game's code
import json, sys, tempfile, threading, time
from collections import Counter
from pathlib import Path
from heroworld.atlas import startmap  # first: the tests do not depend on how far the world has grown
from heroworld.game import craft
from heroworld.atlas import land
from heroworld.things import relics
from heroworld.game import works
from heroworld.atlas.land import LAND, SCREENS, SPOTS, SOLID, route, tile
from heroworld.game.world import Game, Script, HEROES

F, M = HEROES


def make(root=None, village=True, seed=3, on=True, speed=1, **more):
    new = root is None
    root = root or Path(tempfile.mkdtemp())
    g = Game(root, Script(), Script(), speed=speed, seed=seed, growth={}, tidy={}, works={} if on else None, **more)
    g.phase = "roam"
    g.seen = []
    g.did = lambda *a: g.seen.append(a)
    if speed == 1:
        g.nap = lambda s: g.slept.append(s)
    g.slept = []
    if new and village:
        [g.raise_it(F, k, (0, 0)) for k in craft.VILLAGE]
    if new:
        g.known = set(SCREENS)
    g.ROOMS = g.home_job
    g.home_job = lambda: None
    return g, root


def at(g, h, p):
    g.h[h].update(place=p, dest=None, path=[], pos=SPOTS[p][HEROES.index(h)], energy=90, food=90)


def rich(g, n=24):
    g.pack = {
        k: n for k in ("wood", "stone", "reeds", "clay", "planks", "bricks", "glass", "metal", "crystals", "herbs")
    }


def turns(g, h=F):
    n = 0
    while g.site and n < 200:
        g.h[h].update(energy=90, food=90)
        g.wild_do(h, f"work on {g.the_site()}")
        n += 1
    return n


def house():
    g, root = make()
    at(g, F, "camp")
    at(g, M, "camp")
    l = g.lodges()
    assert (
        len(l) == 3 and all(f"plan the {n}" in g.options(F) for n in l) and "camp" not in [a[10:] for a in g.options(F)]
    )
    assert g.wild_do(F, f"plan the {l[0]}") and g.plan == l[0] and not g.lodges()
    q = g.lodge(l[0])
    p, cell = g.lodge_place(q["area"])
    assert LAND[p]["area"] == q["area"] and g.craft_state()["plan"]["name"] == l[0] and l[0] in g.view(F, g.options(F))
    assert g.wild_do(M, f"plan the {l[1]}") and g.plan == l[0] and g.feed[-1]["kind"] == "fail"  # one plan at a time
    g.pack = {}
    gather, mk = g.need()
    assert gather and "planks" in mk
    rich(g)
    assert (
        p in g.works_goals(F)
        and f"go to the {p}" in g.options(F)
        and not any(a.startswith("build") for a in g.options(F))
    )
    at(g, F, p)
    at(g, M, p)
    assert g.options(F)[0] == f"build the {l[0]}" or f"build the {l[0]}" in g.options(F)
    before = dict(g.pack)
    g.wild_do(F, f"build the {l[0]}")
    s = g.site
    assert (
        s
        and s["done"] == works.SPELL
        and not g.plan
        and all(before[k] - n == g.pack.get(k, 0) for k, n in q["cost"].items())
        and all(tile(*c) == "X" for c in s["cells"])
        and sum(g.slept) >= works.SPELL * works.TURN - 1
    )
    assert (
        all(tile(*c) not in SOLID and route(SPOTS["camp"][0], c) for c in SPOTS["site"])
        and SPOTS["site"][0] != SPOTS["site"][1]
        and tuple(g.h[F]["pos"]) == SPOTS["site"][0]
        and s["run"] == 3
    )
    assert (
        all(route(SPOTS["camp"][0], x) for k in LAND for x in SPOTS[k])
        and f"work on the {l[0]}" in g.options(M)
        and "right here" in g.view(M, g.options(M))
        and "percent done" in g.view(M, g.options(M))
        and not g.lodges()
    )
    st = g.state()["works"]
    json.dumps(g.state())
    assert (
        st["site"]["plot"][2:] == [3, 3]
        and st["site"]["stage"] == works.STAGES[0]
        and st["houses"] == 0
        and st["of"] == 19
        and not g.has(q["kind"])
    )
    n = len(g.lines)
    pts = g.points()
    turns(g)
    b = g.built[-1]
    assert (
        b["kind"] == q["kind"]
        and b["name"] == l[0]
        and b["at"] == p
        and not g.site
        and "site" not in SPOTS
        and [f["text"] for f in g.feed if f["kind"] == "win"][-5:]
        == [f"is building the {l[0]}: {x}" for x in works.AFTER] + [f"built the {l[0]}, {works.WHY}!"]
    )
    assert (
        g.points() == pts + 1
        and len(g.lines) == n
        and g.fire(p)
        and g.seen[-1][:4] == ("build", F, p, q["kind"])
        and not g.lodges()
    )
    g.h[F]["energy"] = 20
    g.wild_do(F, "sleep by the fire")
    assert g.h[F]["energy"] == 100
    a = next((x, o) for x in LAND if LAND[x]["area"] == q["area"] for o in LAND[x]["offers"])
    o = next(
        x
        for x in LAND
        if a[1] in LAND[x]["offers"] and LAND[x]["area"] != q["area"] and not g.lodge_in(LAND[x]["area"])
    )
    [g.take(x, a[1], 99) for x in (a[0], o)]
    t = time.time() - 600
    g.stock[a[0], a[1]] = g.stock[o, a[1]] = (0, t)
    assert abs(g.level(a[0], a[1]) / g.level(o, a[1]) - 1.5) < 0.01  # grows back faster around a house
    g.works["rest"] = 0
    assert len(g.lodges()) == 3 and l[0] not in g.lodges()


def crew():
    """Two at the site: one builds, the other carries, both count. Called away: nothing is lost."""
    g, root = make(speed=200)
    at(g, F, "camp")
    at(g, M, "camp")
    rich(g)
    n = g.lodges()[0]
    g.wild_do(F, f"plan the {n}")
    p = g.plan_place()
    at(g, F, p)
    at(g, M, p)
    roles = set()
    g.wild_do(F, f"build the {n}")

    def go(h):
        while g.site and not g.stop:
            g.h[h].update(energy=90, food=90)
            g.site and g.work_site(h)

    ts = [threading.Thread(target=go, args=(h,)) for h in HEROES]
    [t.start() for t in ts]
    end = time.time() + 60
    while any(t.is_alive() for t in ts) and time.time() < end:
        s = {g.h[h]["doing"] for h in HEROES}
        roles |= {tuple(sorted(s))}
        assert g.site is None or g.site["done"] <= g.site["turns"]
        time.sleep(0.01)
    g.stop = True
    [t.join(5) for t in ts]
    assert (
        not g.site
        and ("building", "carrying") in roles
        and all(g.h[h]["work"] is None for h in HEROES)
        and "and " in g.feed[-1]["text"]
        or any("and " in f["text"] and f["kind"] == "win" for f in g.feed)
    )
    g, root = make(speed=20)
    at(g, F, "camp")
    rich(g)
    n = g.lodges()[0]
    g.wild_do(F, f"plan the {n}")
    p = g.plan_place()
    at(g, F, p)
    t = threading.Thread(target=g.wild_do, args=(F, f"build the {n}"))
    t.start()
    time.sleep(0.6)
    g.phase = "home"
    t0 = time.time()
    t.join(5)
    assert (
        time.time() - t0 < 4
        and not t.is_alive()
        and g.site
        and g.site["done"] < works.SPELL
        and g.h[F]["doing"] == "thinking"
    )


def restart():
    g, root = make()
    at(g, F, "camp")
    rich(g)
    n = g.lodges()[1]
    g.wild_do(F, f"plan the {n}")
    g.keep_journal()
    g2, _ = make(root)
    assert g2.plan == n
    p = g.plan_place()
    at(g, F, p)
    g.wild_do(F, f"build the {n}")
    d = g.site["done"]
    g3, _ = make(root)
    assert (
        g3.site["done"] == d
        and g3.site["name"] == n
        and g3.plan is None
        and all(tile(*c) == "X" for c in g3.site["cells"])
        and "site" in SPOTS
        and g3.pack == g.pack
    )
    at(g3, F, p)
    turns(g3)
    assert g3.built[-1]["name"] == n
    g4, _ = make(root)
    assert (
        g4.built[-1]["name"] == n
        and all(
            tile(g4.built[-1]["plot"][0] + i, g4.built[-1]["plot"][1] + j) == "X" for i in range(3) for j in range(3)
        )
        and g4.site is None
    )
    g, root = make()
    at(g, F, "camp")
    rich(g)
    n = g.lodges()[0]
    g.wild_do(F, f"plan the {n}")
    p = g.plan_place()
    at(g, F, p)
    g.wild_do(F, f"build the {n}")
    off, _ = make(root, on=False)
    assert off.site is None and off.built[-1]["name"] == n and off.works_state() is None  # paid for: it stands
    j = json.loads((root / "journal.json").read_text())
    j["world"]["works"] = dict(site=dict(at="nowhere"), rest="x", out=[1])
    (root / "journal.json").write_text(json.dumps(j))
    ok, _ = make(root)
    assert ok.site is None
    assert all(relics.KINDS.index(k) >= 28 for k in works.KINDS) and relics.KINDS.index("wool blanket") == 27


def village():
    """The old plans go through the same stages, shelters and bridges too."""
    g, _ = make(village=False)
    rich(g)
    at(g, F, "camp")
    at(g, M, "camp")
    g.plan = "workbench"
    assert g.options(F)[0] != "x"
    g.wild_do(F, "build the workbench")
    assert (
        not g.has("workbench")
        and g.site["turns"] == 30
        and "plan the kiln" not in g.options(M)
        and tuple(g.h[F]["pos"]) == SPOTS["site"][0]
    )
    turns(g)
    assert g.has("workbench") and not g.lodges()
    for k in list(craft.VILLAGE)[1:]:
        rich(g, 30)
        g.plan = k
        at(g, F, "camp")
        g.wild_do(F, f"build {craft.the(k)}")
        assert g.site and all(route(SPOTS["camp"][0], c) for c in SPOTS["site"]), (k, g.site, SPOTS["site"])
        turns(g)
        assert g.has(k) and k in g.feed[-1]["text"], (k, g.feed[-1])
    p = "Toadmire stilt house"
    rich(g)
    at(g, M, p)
    assert "build a shelter here" in g.options(M)
    g.wild_do(M, "build a shelter here")
    assert g.site["sort"] == "shelter" and not g.shelter(p) and g.site["done"] == 3
    turns(g, M)
    assert g.shelter(p)["fire"] and g.built[-1]["by"] == M
    at(g, F, "cave")
    rich(g)
    assert "build a bridge here" in g.options(F)
    g.wild_do(F, "build a bridge here")
    assert tile(19, 2) != "b"
    turns(g)
    assert g.built[-1]["name"] == "north bridge" and tile(19, 2) == "b"


def bench():
    g, _ = make()
    at(g, F, "camp")
    rich(g)
    g.tools = []
    g.slept = []
    seen = []
    nap = g.nap
    g.nap = lambda s: (seen.append(json.loads(json.dumps(g.h[F]["work"]))), nap(s))
    g.wild_do(F, "make a metal axe")
    assert (
        abs(sum(g.slept) - 100) < 0.01
        and [w["stage"] for w in seen if w][0] == "choosing the material"
        and seen[-1]["i"] == 3
        and seen[-1]["of"] == 4
        and g.h[F]["work"] is None
        and g.tool("axe")
    )
    g.tools[0]["left"] = 5
    assert "mend the tools" in g.options(F)
    g.wild_do(F, "mend the tools")
    assert g.tools[0]["left"] > 5 and "mend the tools" not in g.options(F)
    g.h[F]["energy"] = 50
    assert "play a tune by the fire" in g.options(F)
    g.wild_do(F, "play a tune by the fire")
    assert g.h[F]["energy"] == 58 and "play a tune by the fire" not in g.options(F)
    at(g, M, "pond")
    seen.clear()
    g.nap = lambda s: seen.append(g.h[M]["work"] and dict(g.h[M]["work"]))
    g.wild_do(M, "invent something for this place")
    x = g.inventions[-1]
    assert seen and seen[-1]["n"] == x["n"] and seen[-1]["i"] == 3


def calm():
    g, _ = make()
    at(g, F, "Heronmire windfall")
    at(g, M, "camp")
    g.pack = {"wood": 20, "reeds": 20, "planks": 9, "bricks": 9, "glass": 9, "metal": 9, "crystals": 9, "stone": 9}
    g.works["rest"] = time.time()
    assert "gather wood" not in g.options(F)
    g.pack["wood"] = 3
    assert "gather wood" in g.options(F)
    g.pack["wood"] = 20
    g.works["out"][F] = time.time() - works.OUT - 5
    go = {a[10:] for a in g.options(F) if a.startswith("go to")}
    assert (
        "camp" in go and len(go) <= 4 and all(LAND[p]["area"] == (0, -2) for p in go - {"camp"} - set(g.wild_goals(F)))
    ), go
    g.works["out"][F] = time.time() - works.STROLL - 1
    go = {a[10:] for a in g.options(F) if a.startswith("go to")}
    assert len(go) >= 4
    p = next(x for x in go if LAND[x]["area"] != (0, -2) and x != "camp" and x not in g.wild_goals(F))
    t0 = time.time()
    g.perform(F, f"go to the {p}")
    assert g.works["out"][F] >= t0 and g.strolling(F)
    g.pack = {}
    assert g.wanted("fish")
    g.pack = {"fish": 10}
    assert not g.wanted("fish")
    at(g, F, "pond")
    g.h[F]["food"] = 30
    g.pack = {"fish": 10}
    assert "fish here" in g.options(F)
    off, _ = make(on=False)
    at(off, F, "Heronmire windfall")
    off.pack = {"wood": 20}
    assert "gather wood" in off.options(F) and not off.lodges() and "play a tune by the fire" not in off.options(F)


def must():
    g, _ = make()
    at(g, F, "camp")
    at(g, M, "camp")
    rich(g)
    assert len(g.options(F)) > 5
    g.works_from = time.time() - works.PATIENCE - 5
    o = g.options(F)
    assert len(o) == 3 and all(a.startswith("plan the") for a in o)
    g.h[F]["energy"] = 50
    assert g.options(F)[3:] == ["rest a while"]
    g.h[F]["energy"] = 90
    at(g, M, "pond")
    assert g.options(M) == ["go to the camp"]
    g.wild_do(F, o[0])
    p = g.plan_place()
    assert g.options(F) == [f"go to the {p}"]
    at(g, F, p)
    assert g.options(F) == [f"build {o[0][5:]}"]
    g.wild_do(F, f"build {o[0][5:]}")
    assert g.options(F) == [f"work on {o[0][5:]}"] and g.options(M) == [f"go to the {p}"]
    g.h[F]["energy"] = 20
    assert len(g.options(F)) > 2
    g.h[F]["energy"] = 90
    g.works_from -= works.PATIENCE
    assert len(g.options(F)) > 2
    g.site = None
    SPOTS.pop("site", None)
    g.works_from = time.time() - works.PATIENCE - 5
    g.works["rest"] = 0
    at(g, F, "camp")
    g.pack = {"wood": 24}
    g.plan = "Cinderglen cider house"
    o = g.options(F)
    assert "make planks" in o and "dig clay" in g.options(M) and "look around" not in o + g.options(M), (
        o,
        g.options(M),
    )
    g.farm["pens"] = {}
    g.known = {(0, 0), (-1, 0)}
    g.plan = None
    assert "Barleydown barn" in g.lodges() or g.farm_state()  # the farm's pens come before a house there


def play():
    """Scripted days at high speed with everything on: houses go up, nobody gets stuck, more work than walking."""
    g = Game(
        Path(tempfile.mkdtemp()),
        Script(),
        Script(),
        speed=600,
        seed=5,
        roam_minutes=0,
        growth={},
        tidy={},
        farm={},
        works={},
    )
    [g.raise_it(F, k, (0, 0)) for k in craft.VILLAGE]
    g.known = set(SCREENS)
    g.pack = {"wood": 10, "stone": 10}
    D = Counter()
    g.phase = "roam"
    bad = []

    def go(h):
        while not g.stop:
            try:
                g.turn(h)
            except Exception as e:
                bad.append(repr(e))
                g.stop = True

    ts = [threading.Thread(target=go, args=(h,), daemon=True) for h in HEROES]
    [t.start() for t in ts]
    end = time.time() + 50
    while time.time() < end and not g.stop:
        D.update(g.h[h]["doing"] for h in HEROES)
        time.sleep(0.005)
    g.stop = True
    [t.join(10) for t in ts]
    n = sum(D.values())
    assert not bad, bad
    print(
        "  ",
        round(50 * 600 / 3600, 1),
        "hours:",
        {k: f"{100 * v / n:.0f}%" for k, v in D.most_common(12)},
        "houses",
        [b["name"] for b in g.built if b["kind"] in works.KINDS],
        "site",
        g.site and (g.site["name"], g.site["done"]),
        "plan",
        g.plan,
    )
    assert sum(b["kind"] in works.KINDS for b in g.built) >= 1 and D["building"] + D["carrying"] > 0


if __name__ == "__main__":
    for n in sys.argv[1:] or ("house", "crew", "restart", "village", "bench", "calm", "must", "play"):
        globals()[n]()
        print(n, "ok", flush=True)
