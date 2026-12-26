"""The mainland growing with the village. No model.   python3 tests/test_growth.py [group ...]"""

from root import ROOT, copy_game  # first: the way to the game's code
import copy, json, random, re, subprocess, sys, tempfile, threading, time
from collections import Counter
from pathlib import Path
from heroworld.atlas import startmap  # first: the tests do not depend on how far the world has grown
from tools.same_code import page as dense_page
from heroworld.game import craft, growth
from heroworld.atlas import land, worldgen
from heroworld.atlas.land import LAND, SCREENS, SPOTS, SW, SH, route, tile
from heroworld.game.wild import GIVES
from heroworld.game.world import Game, Paused, Script, HEROES

F, M = HEROES
HERE = ROOT
NAP = lambda s: None
START = json.loads(json.dumps(land.ATLAS))


def make(root=None, seed=3, **cfg):
    new = root is None
    root = root or Path(tempfile.mkdtemp())
    g = Game(root, Script(), Script(), speed=1, seed=seed, growth=cfg, tidy={}, farm={})
    g.phase = "roam"
    g.nap = NAP
    g.seen = []
    g.did = lambda *a: g.seen.append(a)
    if new:
        [g.raise_it(F, k, (0, 0)) for k in craft.VILLAGE]
        g.known |= g.mainland()
    return g, root


def at(g, h, p):
    g.h[h].update(place=p, dest="", pos=SPOTS[p][HEROES.index(h)], energy=90, food=90)


trail = lambda g, h: [a for a in g.options(h) if a.startswith("open the trail")]


def fits(a, where=None):
    """Every place can be walked to from the area's middle and every open edge leads through."""
    ids = {k: tuple(map(int, k.split(","))) for k in a["screens"]}
    for k, s in a["screens"].items():
        assert (
            len(s["rows"]) == SH
            and all(len(r) == SW for r in s["rows"])
            and all(k in a["screens"][o]["open"] for o in s["open"])
        )
        for n, p in s["places"].items():
            assert all(s["rows"][y][x] not in worldgen.SOLID for x, y in p["spots"]), (k, n, p["spots"])
    n = [p for s in a["screens"].values() for p in s["places"]]
    assert len(n) == len(set(n)) and len({s["name"] for s in a["screens"].values()}) == len(a["screens"])
    w = {
        (c * SW + x, r * SH + y)
        for k, (c, r) in ids.items()
        for y, row in enumerate(a["screens"][k]["rows"])
        for x, t in enumerate(row)
        if t not in worldgen.SOLID | {"E"}
    }
    seen = {(5, 12)}
    q = [(5, 12)]
    while q:
        x, y = q.pop()
        for c in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if c in w and c not in seen:
                seen.add(c)
                q.append(c)
    miss = [
        (k, n)
        for k, (c, r) in ids.items()
        for n, p in a["screens"][k]["places"].items()
        if not all((x + c * SW, y + r * SH) in seen for x, y in p["spots"])
    ]
    assert not miss, miss[:5]


def full(seeds=range(12)):
    """From the first land to the boundary, in a different order each time."""
    B = worldgen.BOUNDS
    every = [(c, r) for c in range(B[0], B[1] + 1) for r in range(B[2], B[3] + 1)]
    odd = 0
    for sd in seeds:
        rng = random.Random(sd)
        a = (
            copy.deepcopy(START)
            if sd % 2
            else json.loads(json.dumps(worldgen.fill(dict(seed=sd * 77, screens={}), (-2, 2), (-2, 1))))
        )
        first = copy.deepcopy(a)
        while len(a["screens"]) < len(every):
            a = worldgen.add(
                a,
                *rng.choice(
                    [
                        (c, r)
                        for c, r in every
                        if f"{c},{r}" not in a["screens"]
                        and any(f"{c + i},{r + j}" in a["screens"] for i, j in growth.WAYS)
                    ]
                ),
            )
        fits(a)
        for k, s in first["screens"].items():
            n = a["screens"][k]
            assert (
                n["places"] == s["places"]
                and n["objects"] == s["objects"]
                and all(q == p or q not in worldgen.SOLID for x, y in zip(s["rows"], n["rows"]) for p, q in zip(x, y))
            )
        new = [p for k, s in a["screens"].items() if k not in first["screens"] for p in s["places"].values()]
        c = Counter(o for p in new for o in p["offers"])
        assert set(c) <= set(GIVES) and all(
            c[o] >= 2 for o in ("mine crystals", "mine ore", "dig clay", "dig sand", "cut reeds")
        ), c
        odd += sum(bool(re.search(r"\d", s["name"])) for s in a["screens"].values())
        print(
            "   ",
            sd,
            dict(Counter(s["biome"] for s in a["screens"].values())),
            {k: c[k] for k in ("mine crystals", "mine ore", "dig clay", "dig sand", "cut reeds")},
            flush=True,
        )
    print("    names with a number:", odd)


def full2():
    full(range(12, 24))


def rules():
    g, root = make()
    g.inventions = []
    assert g.points() == 8 and g.opened() == 0 and g.trail_ready()
    t = g.trails()
    assert 1 <= len(t) <= 3 and all(x["cell"] not in SCREENS and x["area"] in SCREENS for x in t) and t == g.trails()
    p = t[0]
    at(g, F, "camp")
    at(g, M, "camp")
    assert (
        not trail(g, F)
        and set(g.growth_goals(F)) <= {x["at"] for x in t}
        and "can be opened there" in g.view(F, g.options(F))
    )
    go = g.growth_goals(F)[0]
    assert f"go to the {go}" in g.options(F)
    g.h[M]["dest"] = go
    assert not g.growth_goals(F)
    g.h[M]["dest"] = ""  # one is enough
    at(g, F, p["at"])
    assert trail(g, F) == [
        f"open the trail {x['way']}" for x in t if x["at"] == p["at"]
    ] and "begins right here" in g.view(F, g.options(F))
    g.h[F]["energy"] = 20
    assert not trail(g, F)
    g.h[F]["energy"] = 90
    before = {n: (LAND[n]["offers"][:], SPOTS[n]) for n in LAND}
    coins = len(g.lines)
    n = len(LAND)
    assert g.wild_do(F, f"open the trail {p['way']}")
    assert (
        p["cell"] in SCREENS
        and g.opened() == 1
        and len(LAND) >= n + 4
        and all((LAND[k]["offers"], SPOTS[k]) == v for k, v in before.items())
        and len(g.lines) == coins
        and g.h[F]["energy"] == 78
        and g.seen[-1][0] == "trail"
    )
    a = json.loads((root / "atlas.json").read_text())
    assert a == land.ATLAS and len(a["screens"]) == 21
    fits(a)
    new = [q for q in LAND if LAND[q]["area"] == p["cell"]]
    assert all(route(SPOTS["camp"][0], s) for q in new for s in SPOTS[q])
    assert (
        g.unseen() == [p["cell"]]
        and not g.trail_ready()
        and all(LAND[g.growth_goals(h)[0]]["area"] == p["cell"] for h in HEROES)
        and "Nobody has ever been there" in g.view(M, g.options(M))
    )
    s = g.growth_state()
    assert s["new"][0]["name"] == SCREENS[p["cell"]]["name"] and s["areas"] == 21 and not s["trails"]
    assert g.walk(F, new[0], new[0], new[0]) and p["cell"] in g.known and not g.unseen() and not g.trail_ready()
    g.growth["t"] = 0
    assert not g.trail_ready() and g.points() == 8  # one area for five things
    g.inventions = [None] * 9
    g.growth["t"] = time.time() - 7.9 * 3600
    assert not g.trail_ready()
    g.growth["t"] = time.time() - 8.1 * 3600
    assert g.trail_ready()  # one area in eight hours
    g.growth["t"] = 0
    g.farm["pens"] = {}
    g.inventions = [None] * 2
    assert g.points() == 10 and g.trail_ready()
    g.inventions = []
    at(g, M, g.trails()[0]["at"])
    n = len(SCREENS)
    g.wild_do(M, f"open the trail {g.trails()[0]['way']}")
    assert len(SCREENS) == n
    off = Game(Path(tempfile.mkdtemp()), Script(), Script())
    assert (
        off.growth_state() is None
        and not off.growth_goals(F)
        and not off.growth_view(F)
        and not off.growth_options(F, "camp")
        and not off.growth_about("camp")
    )
    off.keep_journal()


def patience():
    g, _ = make()
    t = {x["at"] for x in g.trails()}
    at(g, F, "camp")
    at(g, M, "camp")
    assert len(g.options(F)) > 5
    g.waits = time.time() - growth.PATIENCE - 5
    o = g.options(F)
    assert len(o) == 2 and o[0][10:] in t and o[1] == "rest a while"
    g.h[F]["dest"] = o[0][10:]
    assert len(g.options(M)) > 5
    g.h[F]["dest"] = ""
    at(g, F, o[0][10:])
    assert all(a.startswith("open the trail") or a == "rest a while" for a in g.options(F))
    g.h[F]["food"] = 20
    assert len(g.options(F)) > 3
    g.h[F]["food"] = 90
    g.waits -= growth.PATIENCE
    assert len(g.options(F)) > 5  # not for ever: free again after a while
    g.wild_do(F, trail(g, F)[0])
    g.waits = time.time() - growth.PATIENCE - 5
    new = g.unseen()
    assert all(len(g.options(h)) == 2 and LAND[g.options(h)[0][10:]]["area"] == new[0] for h in HEROES)
    g.known |= g.mainland()
    g.options(F)
    assert g.waits == 0
    g.phase = "quest"


def builds():
    """What the heroes built stays where it is, and the new way goes around it."""
    g, root = make(seed=8, rest_hours=0, points=1)
    t = g.trails()[0]
    cr = t["area"]
    ox, oy = cr[0] * SW, cr[1] * SH
    k = worldgen.passage(
        land.ATLAS["seed"], *(t["cell"] if t["way"] in ("west", "north") else cr), t["way"] in ("north", "south")
    )
    edge = {"west": (1, k), "east": (SW - 2, k), "north": (k, 1), "south": (k, SH - 2)}[t["way"]]
    c = [(ox + edge[0], oy + edge[1])]
    land.put(c, "X")
    assert set(c) <= land.built()
    old = tile(*c[0])
    at(g, F, t["at"])
    g.wild_do(F, f"open the trail {t['way']}")
    assert t["cell"] in SCREENS and tile(*c[0]) == old == "X"
    new = next(q for q in LAND if LAND[q]["area"] == t["cell"])
    assert route(SPOTS["camp"][0], SPOTS[new][0])
    g.known |= g.mainland()
    t = next(x for x in g.trails())
    cr = t["area"]
    wall = [
        (cr[0] * SW + x, cr[1] * SH + y)
        for x in range(1, SW - 1)
        for y in range(1, SH - 1)
        if x in (1, SW - 2) or y in (1, SH - 2)
    ]
    land.put(wall, "X")
    g.growth["t"] = 0
    n = len(SCREENS)
    txt = (root / "atlas.json").read_text()
    at(g, F, t["at"])
    g.wild_do(F, f"open the trail {t['way']}")
    assert (
        len(SCREENS) == n
        and "found the old way blocked" in g.feed[-1]["text"]
        and (root / "atlas.json").read_text() == txt
        and time.time() - g.growth["t"] < 60
    )  # walled in: nothing changes
    land.restore()
    g.growth["t"] = 0
    sv, worldgen.save = worldgen.save, lambda *a: (_ for _ in ()).throw(OSError("disk full"))
    g.wild_do(F, f"open the trail {t['way']}")
    worldgen.save = sv
    assert len(SCREENS) == n and t["cell"] not in SCREENS
    a = json.loads(json.dumps(land.ATLAS))
    isle = copy.deepcopy(a["screens"]["0,1"])
    isle.update(world=1, open=[])
    isle["places"] = {}
    a["screens"]["0,6"] = isle
    b = worldgen.grow(copy.deepcopy(a), "west")
    assert (
        "0,2" not in b["screens"] and b["screens"]["0,6"]["open"] == [] and "-3,0" in b["screens"]
    )  # an island in the south stays one


def restart():
    """A copy of the game that opens land, is started again and finds everything where it was."""
    import shutil

    d = Path(tempfile.mkdtemp()) / "game"
    copy_game(d, "secrets", "desk", "journal.json", "atlas.json", "*.log", "quests", "results", "*.jsonl")
    (d / "atlas.json").write_text(json.dumps(START))
    a = """import sys, json, time
from pathlib import Path
from heroworld.atlas import land
from heroworld.game import craft
from heroworld.game.world import Game, Script
g = Game(Path("."), Script(), Script(), growth={}); g.phase = "roam"; g.nap = lambda s: None
if sys.argv[1] == "one":
    [g.raise_it("Fern", k, (0, 0)) for k in craft.VILLAGE]; g.known |= g.mainland(); t = g.trails()[0]; g.h["Fern"].update(place=t["at"], pos=land.SPOTS[t["at"]][0], energy=90); g.wild_do("Fern", "open the trail " + t["way"]); new = next(p for p in land.LAND if land.LAND[p]["area"] == t["cell"]); g.visited[new] = time.time(); g.camps[new] = dict(g.pitch(new), until=time.time() + 900); g.keep_journal()
print(json.dumps([len(land.SCREENS), g.unseen(), sorted(g.camps), sorted(land.LAND), sorted(land.NODES), land.BARE, g.opened(), g.trail_ready()]))"""
    out = [
        subprocess.run([sys.executable, "-B", "-c", a, w], cwd=d, capture_output=True, text=True)
        for w in ("one", "two", "three")
    ]
    assert all(o.returncode == 0 for o in out), out[0].stderr[-600:] + out[1].stderr[-600:]
    x, y, z = [json.loads(o.stdout.strip().splitlines()[-1]) for o in out]
    assert x[0] == 21 and len(x[1]) == 1 and x[2] and x == y == z
    shutil.rmtree(d.parent)
    for bad in (None, 7, {"t": "x"}, {"t": 9e12}):
        g = Game(Path(tempfile.mkdtemp()), Script(), Script(), growth=bad if isinstance(bad, dict) else {})
        g.growth_setup({"growth": bad}, {})
        assert g.growth["t"] <= time.time()


def page():
    js = dense_page("art.js")  # dense: the layout is not what is tested
    assert (
        all(re.search(rf"[{{,]{k}\(c,", js) for k in ("vein", "claybank", "dune")) and 'SIGN["opening a trail"]' in js
    )
    g = dense_page("game.js")
    assert "S.growth.areas===AREAS" in g
    a = copy.deepcopy(START)
    for _ in range(30):
        a = worldgen.add(
            a,
            *random.choice(
                [
                    (c, r)
                    for c in range(-5, 5)
                    for r in range(-6, 2)
                    if f"{c},{r}" not in a["screens"]
                    and any(f"{c + i},{r + j}" in a["screens"] for i, j in growth.WAYS)
                ]
            ),
        )
    assert all(re.search(rf"[{{,]{o[0]}\(c,", js) for s in a["screens"].values() for o in s["objects"])


def play(secs=50, seed=5):
    """Heroes who really walk about, invent and open land, with somebody reading the state all the time."""
    root = Path(tempfile.mkdtemp())
    (root / "practice.json").write_text((HERE / "practice.json").read_text())
    err = []

    class Now(Script):
        def decide(self, h, v, o, g):
            if random.random() < 0.2:
                return dict(action=random.choice(o), say="", think="", by="random")
            if random.random() < 0.02:
                raise Paused()
            return super().decide(h, v, o, g)

    g = Game(
        root,
        Now(),
        Script(),
        speed=1500,
        seed=seed,
        roam_minutes=1e9,
        tidy={},
        farm={},
        growth=dict(points=1, rest_hours=0.5),
    )
    [g.raise_it(F, k, (0, 0)) for k in craft.VILLAGE]
    g.known |= g.mainland()
    g.pack = dict(meal=9, wood=20, stone=9)
    was = g.turn

    def turn(h):
        try:
            was(h)
        except Paused:
            raise
        except Exception as e:
            err.append(repr(e))
            raise

    g.turn = turn
    ts = [
        threading.Thread(target=f, args=a, daemon=True)
        for f, a in ((g.hero_loop, (F,)), (g.hero_loop, (M,)), (g.direct, ()))
    ]
    [t.start() for t in ts]
    t0 = time.time()
    while time.time() - t0 < secs:
        json.dumps(g.state())
        time.sleep(0.02)
    g.stop = True
    g.touch()
    time.sleep(0.4)
    a = json.loads((root / "atlas.json").read_text())
    assert a == land.ATLAS and len(a["screens"]) > 22
    fits(a)
    new = [n for n in g.visited if LAND[n]["area"] not in {tuple(map(int, k.split(","))) for k in START["screens"]}]
    print(
        "   ",
        f"{secs * 1500 / 3600:.0f} h",
        len(SCREENS),
        "areas,",
        len(new),
        "new places looked at,",
        g.points(),
        "points, errors",
        err[:3],
    )
    assert new and not err


def play2():
    play(50, 11)


ALL = ("rules", "patience", "builds", "restart", "page", "full", "full2", "play", "play2")
if __name__ == "__main__":
    if sys.argv[1:]:
        [(globals()[n](), print("ok", n, flush=True)) for n in sys.argv[1:]]
    else:  # one world per process: a group that opens land must not change it for the next
        import subprocess
        from concurrent.futures import ThreadPoolExecutor

        with ThreadPoolExecutor(5) as p:
            out = list(
                p.map(
                    lambda n: subprocess.run(
                        [sys.executable, __file__, n],
                        stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT,
                        universal_newlines=True,
                    ),
                    ALL,
                )
            )
        [print(r.stdout, end="") for r in out]
        sys.exit(any(r.returncode for r in out))
