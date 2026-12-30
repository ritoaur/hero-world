"""The eras: a settlement in new land, old skills, deeds, the great work, the feast. No model.   python3 tests/test_eras.py [group ...]
Each group opens land, and there is one land per process, so each runs in a process of its own."""

from root import ROOT  # first: the way to the game's code
import copy, hashlib, json, subprocess, sys, tempfile, threading, time
from collections import Counter
from pathlib import Path
from heroworld.atlas import startmap  # first: the tests do not depend on how far the world has grown
import re
from tools.same_code import page as dense_page
from heroworld.game import craft, eras, growth
from heroworld.atlas import land
from heroworld.game import works
from heroworld.atlas import worldgen
from heroworld.atlas.land import LAND, SCREENS, SPOTS, SOLID, route, tile
from heroworld.game.world import Game, Script, HEROES
from heroworld.game import world

F, M = HEROES
ART = "35745c727cd8628c67467a24ef9b6eff8a46dda2cd20d7c0fad2bce8a818b88d"  # as 6d395900, but a building site takes its height from the drawing (f.tall), for a tower


def make(root=None, on=True, speed=1, land_=True, **more):
    new = root is None
    root = root or Path(tempfile.mkdtemp())
    g = Game(
        root, Script(), Script(), speed=speed, seed=3, growth={}, tidy=None, works={}, eras={} if on else None, **more
    )
    g.phase = "roam"
    g.seen = []
    g.did = lambda *a: g.seen.append(a)
    if speed == 1:
        g.nap = lambda s: None
        world.time = type(
            "Clock",
            (),
            {
                **{k: staticmethod(getattr(time, k)) for k in ("time", "strftime", "gmtime")},
                "sleep": staticmethod(lambda s: None),
            },
        )  # nobody waits for a walk
    if new:
        [g.raise_it(F, k, (0, 0)) for k in craft.VILLAGE]
        g.known |= g.mainland()
    if new and land_:
        opened(g)
    g.home_job = g.farm_job = lambda: None
    return g, root


def opened(g):
    """One more area, the way the heroes open it."""
    g.growth["t"] = 0
    have = set(SCREENS)
    g.known |= g.mainland()
    t = g.trails()[0]
    at(g, F, t["at"])
    g.points = lambda: 999
    ok = g.wild_do(F, f"open the trail {t['way']}")
    del g.points
    new = [c for c in SCREENS if c not in have]
    g.known |= set(new)
    return new


def at(g, h, p):
    g.h[h].update(place=p, dest=None, path=[], pos=SPOTS[p][HEROES.index(h)], energy=90, food=90)


def rich(g, n=24):
    g.pack = {
        k: n
        for k in (
            "wood",
            "stone",
            "reeds",
            "clay",
            "meat",
            "berries",
            "hides",
            "flint",
            "planks",
            "bricks",
            "glass",
            "metal",
        )
    }


def settle(g):
    g.era_look()
    assert g.base()
    rich(g)
    [at(g, h, g.base()) for h in HEROES]
    return g.era


def hour(g):
    g.era["rest"] = 0
    g.era["stone_t"] = 0
    rich(g)
    [at(g, h, g.base()) for h in HEROES]


def turns(g):
    while g.site:
        g.h[F].update(energy=90, food=90)
        g.wild_do(F, f"work on {g.the_site()}")


wins = lambda g: [f["text"] for f in g.feed if f["kind"] == "win"]


def all_ways(g):
    return [
        k
        for k in SPOTS
        for c in SPOTS[k]
        if k in LAND or k in g.era["plots"] or k.startswith("gate")
        if not route(SPOTS["camp"][0], c)
    ]


def ground():
    """A settlement fits in almost any new area, never on something, and never closes a way."""
    r = eras.ERAS[1]
    sizes = {
        "hearth": (1, 1),
        "gate stone": (1, 1),
        **{k: v[2] for k, v in r["build"].items()},
        r["great"][0]: r["great"][3],
    }
    g, _ = make(land_=False)
    g.era_full = lambda: False
    ok = Counter()
    n = Counter()
    while len(SCREENS) < 41:
        for cr in opened(g):
            assert SCREENS[cr]["era"] == 1
            b = SCREENS[cr]["biome"]
            n[b] += 1
            got = eras.layout(cr, sizes, g.works_taken())
            if not got:
                continue
            ok[b] += 1
            p, plots, clear = got
            cells = [(x + i, y + j) for x, y, w, h in plots.values() for i in range(w) for j in range(h)]
            assert (
                len(cells) == len(set(cells)) == 90
                and set(plots) == set(sizes)
                and not {tuple(c) for c in cells} & {tuple(s) for v in SPOTS.values() for s in v}
            )
            old = {c: tile(*c) for c in cells + clear}
            assert all(t in eras.TREES or t not in SOLID for t in old.values())
            land.put(clear, worldgen.BIOMES[b][0])
            land.put(cells, "X")
            assert not [k for k in LAND for c in SPOTS[k] if not route(SPOTS["camp"][0], c)] and all(
                route(SPOTS["camp"][0], c) for q in plots.values() for c in eras.front(q)
            )
            [land.put([c], t) for c, t in old.items()]
    print("    room for a settlement:", dict(ok), "of", dict(n))
    assert sum(ok.values()) >= 0.8 * sum(n.values())


def skills():
    g, root = make(land_=False)
    assert not g.base() and g.era_options(F, "camp") == [] and g.era_view(F) == ""
    cr = opened(g)[0]
    assert (
        SCREENS[cr]["era"] == 1
        and json.loads((root / "atlas.json").read_text())["screens"][f"{cr[0]},{cr[1]}"]["era"] == 1
    )
    g.known.discard(cr)
    g.era_look()
    assert not g.base()
    g.known.add(cr)
    e = settle(g)
    p = g.base()
    assert LAND[p]["area"] == cr and "Prehistory" in g.feed[-1]["text"] and not all_ways(g)
    what = "practise keeping a fire the old way"
    assert what in g.options(F) and not g.fire(p) and not any(a.startswith("make ") for a in g.era_options(F, p))
    wood = g.pack["wood"]
    for i in range(3):
        assert g.wild_do(F, what) and e["learnt"]["fire"] == i + 1
    assert (
        g.pack["wood"] == wood - 9
        and g.fire(p)
        and not g.era_bed(p)
        and "mastered" in wins(g)[-1]
        and g.seen[-1][0] == "discover"
        and tuple(g.h[F]["pos"]) == SPOTS["hearth"][0]
        and g.era_jobs() == []
    )  # an hour of other things first
    assert g.wild_do(F, what) and g.feed[-1]["kind"] == "fail" and g.pack["wood"] == wood - 9
    hour(g)
    assert {a for a, _ in g.era_jobs()} == {f"practise {v[0]}" for k, v in eras.ERAS[1]["learn"].items() if k != "fire"}
    g.wild_do(M, "practise working hides")
    assert [a for a, _ in g.era_jobs()] == ["practise working hides"] and not g.can_make("hides")
    g.wild_do(M, "practise working hides")
    g.wild_do(F, "practise working hides")
    g.pack["hides"] = 0
    assert g.knows("hides") and g.can_make("hides")
    at(g, F, "camp")
    assert "make hides" not in g.craft_options(F, "camp")
    g.wild_do(F, "make hides")
    assert g.pack["hides"] == 0
    at(g, F, p)
    g.pack["hides"] = 0
    hour(g)
    assert [a for a, _ in g.era_jobs()] == ["plan the signal rock"]
    e["learnt"]["flint"] = 3
    g.pack["hides"] = 0
    g.era["rest"] = 0
    assert [a for a, _ in g.era_jobs()][0] == "plan the hide tent" and "plan the hide tent" in g.options(F)
    g.wild_do(F, "plan the hide tent")
    assert g.plan == "hide tent" and g.plan_place() == p and g.craft_state()["plan"]["name"] == "hide tent"
    assert (
        "make hides" in g.options(F)
        and "make hides at the " + p in g.view(F, g.options(F))
        and not any(a == "build the hide tent" for a in g.options(F))
    )
    g.wild_do(F, "make hides")
    assert g.pack["hides"] >= 6 and "drying" not in g.feed[-1]["text"]
    assert "build the hide tent" in g.options(F)
    before = dict(g.pack)
    g.wild_do(F, "build the hide tent")
    assert (
        g.site["sort"] == "era"
        and all(before[k] - g.pack.get(k, 0) == n for k, n in eras.ERAS[1]["build"]["hide tent"][0].items())
        and not all_ways(g)
    )
    assert [a for a, _ in g.era_jobs()] == ["practise painting on stone"]
    json.dumps(g.state())
    turns(g)
    assert (
        g.stands("hide tent")
        and g.era_bed(p)
        and wins(g)[-1].endswith("built the hide tent, to sleep warm in the new land!")
        and g.score() == 4
        and g.done_builds() == 1
    )
    g.h[F]["energy"] = 15
    g.wild_do(F, "sleep by the fire")
    assert g.h[F]["energy"] == 100 and g.era_jobs() == []
    g.works["rest"] = 0
    assert g.lodges()
    g.era["rest"] = 0
    assert not g.lodges()
    g.era["rest"] = time.time()
    assert g.lodges() and all(g.lodge(n)["area"] != cr for n in g.lodges())


def whole():
    """From the first skill to the feast, with a restart at every step; nothing is skipped and the land waits."""
    eras.ERAS.pop(2, None)
    g, root = make()
    settle(g)
    steps = 0
    while not (g.era["stones"] == 12 and g.done_builds() == 4):
        hour(g)
        j = [a for a, _ in g.era_jobs()]
        assert j, (g.era, g.plan)
        g.wild_do(F, j[0])
        steps += 1
        if g.plan:
            g.wild_do(M, f"build the {g.plan}")
        if g.site and steps % 2:
            d = g.site["done"]
            g.keep_journal()
            g, _ = make(root)
            assert g.site["done"] == d
            hour(g)
        turns(g)
        assert steps % 8 or not all_ways(g)
        g.keep_journal()
        old = g
        g, _ = make(root)
        assert (
            g.era == old.era
            and [b["kind"] for b in g.built] == [b["kind"] for b in old.built]
            and g.score() == old.score()
            and all(SPOTS[k] == eras.front(g.era["plots"][k]) for k in g.era["plots"] if g.stands(k))
        )
    assert (
        not all_ways(g)
        and g.stands("stone circle")
        and sum(b["kind"] == "stone circle" for b in g.built) == 1
        and g.score() == 4 * 4 + 10
        and "stone circle is complete" in " ".join(wins(old))
        and all(
            tile(*c) == "X"
            for c in g.works_taken()
            if c in g.era_cells()
            and c[1] < g.era["plots"]["stone circle"][1] + 5
            and g.era["plots"]["stone circle"][0] <= c[0] < g.era["plots"]["stone circle"][0] + 8
            and c[1] >= g.era["plots"]["stone circle"][1]
        )
    )
    assert not g.feast_time()
    i = 0
    while g.score() < 60:
        g.deed("desk", f"q{i}")
        i += 1
    assert not g.feast_time() and not g.era["ended"]
    while len(g.era_areas()) < 8:
        assert opened(g)
    g.growth["t"] = 0
    assert g.era_full() and g.feast_time()
    g.points = lambda: 999
    assert not g.trail_ready() and g.growth_state()["age"] and not g.growth_state()["trails"]
    del g.points
    p = g.base()
    at(g, F, "camp")
    assert g.options(F) == [f"go to the {p}"]
    at(g, F, p)
    at(g, M, p)
    join = "join the feast at the stone circle"
    assert g.options(F) == [join]
    n = len(g.journal)
    g.wild_do(F, join)
    assert g.era["feast"] == [F] and not g.era["ended"] and join not in g.options(F)
    g2, _ = make(root)
    assert g2.era["feast"] == [F] and g2.feast_time()
    at(g2, F, p)
    at(g2, M, p)
    assert g2.options(M) == [join]
    g2.wild_do(M, join)
    assert (
        g2.era["ended"]
        and "The age of Prehistory is over" in g2.feed[-1]["text"]
        and g2.seen[-1][0] == "era"
        and not g2.feast_time()
        and g2.era_jobs() == []
        and g2.era_state()["last"]
    )
    s = g2.score()
    g2.deed("desk", "late")
    assert g2.score() == s
    g3, _ = make(root)
    assert g3.era["ended"] and not g3.trail_ready() and g3.base() == p and len(g3.journal) >= n
    json.dumps(g3.state())
    print("    steps", steps, "points", s)


def deeds():
    g, root = make()
    settle(g)
    g.paid("desk", 7)
    g.paid("desk", 7)
    assert g.score() == 5 and len(g.deeds) == 1
    for i in range(20):
        g.paid("desk", 100 + i)
    assert (
        g.score() == 5 * 21 and len(g.today("desk")) == g.pay_of["desk"][1]
    )  # the day's coins are used up, the work still counts
    b = g.score()
    [g.paid("invent", i) for i in range(30)]
    assert g.score() == b + eras.A_DAY
    g.paid("sale", "x", 3)
    assert g.score() == b + eras.A_DAY
    g.paid("news", "r1")
    assert g.era["drum"] == 1 and g.score() == b + eras.A_DAY + 4
    g.keep_journal()
    with open(root / "deeds.jsonl", "a") as f:
        f.write('{"id": "desk:9", "kind": "de')
    g2, _ = make(root)
    s = g2.score()
    assert s == g.score()
    g2.paid("boss", "b1")
    g3, _ = make(root)
    assert g3.score() == s + 6  # a torn line spoils nothing
    p = g3.base()
    at(g3, F, p)
    assert not any("drum" in a for a in g3.options(F))
    g3.built.append(g3.new_thing("signal rock", tuple(g3.era["area"]), F, at=p, plot=g3.era["plots"]["signal rock"]))
    g3.era_spots()
    a = "drum the news from the signal rock"
    at(g3, M, "camp")
    assert g3.options(F) == [a] and g3.options(M) != [f"go to the {p}"]
    at(g3, F, "camp")
    assert g3.options(F) == [f"go to the {p}"]
    at(g3, F, p)
    g3.wild_do(F, a)
    assert not g3.era["drum"] and a not in g3.options(F) and g3.score() == s + 6


def safe():
    """Switched off, damaged saves, an old save, inventions and camps keep clear of the plots."""
    g, root = make()
    e = settle(g)
    g.wild_do(F, "practise keeping a fire the old way")
    g.keep_journal()
    off, _ = make(root, on=False)
    assert off.era is None and off.state()["era"] is None and off.era_options(F, e["place"]) == [] and not off.gates(0)
    off.keep_journal()
    g2, _ = make(root)
    assert g2.era["learnt"] == {"fire": 1}
    base = json.loads((root / "journal.json").read_text())
    for bad in (
        "x",
        [],
        dict(n=9),
        dict(n=1, area=[99, 99], place="nowhere"),
        dict(n=1, area=e["area"], place="camp of nobody"),
        None,
        dict(e, bogus=1),
    ):
        j = copy.deepcopy(base)
        j["world"]["era"] = bad
        (root / "journal.json").write_text(json.dumps(j))
        q, _ = make(root)
        assert q.era["n"] == 1 and "bogus" not in q.era
        json.dumps(q.state())
    (root / "journal.json").write_text(json.dumps(base))
    g, _ = make(root)
    kept = g.era_cells()
    p = g.base()
    assert len(kept) > 90
    for q in [x for x in LAND if LAND[x]["area"] == tuple(e["area"])]:
        c = g.room(q)
        assert c is None or not {(c[0] + i, c[1] + j) for i in (0, 1) for j in (0, 1)} & kept
        if q != p:
            at(g, F, q)
            g.wild_do(F, "make camp")
            c = g.camps.get(q)
            assert not c or not {tuple(c["fire"]), tuple(c["tent"])} & kept
    assert not all_ways(g)
    g.plan = "hide tent"
    g.keep_journal()
    g, _ = make(root)
    assert g.plan == "hide tent"


def gates():
    """Through the gate stones: only when it saves a good part of the way, and never on a quest."""
    g, _ = make(speed=400)
    e = settle(g)
    p = g.base()
    at(g, F, "camp")
    far = len(route(SPOTS["camp"][0], SPOTS[p][0]))
    v = g.shortcut(SPOTS["camp"][0], SPOTS[p][0], 0)
    assert (v is not None) == (far > 60) or v
    e0 = g.h[F]["energy"]
    assert g.go(F, p) if hasattr(g, "go") else True
    at(g, F, "camp")
    assert g.walk(F, p, p, p)
    assert tuple(g.h[F]["pos"]) == SPOTS[p][0] and g.h[F]["place"] == p and (not v or e0 - g.h[F]["energy"] < far / 18)
    assert g.shortcut(SPOTS["camp"][0], SPOTS["pond"][0], 0) is None
    g.known.discard(tuple(e["area"]))
    at(g, M, p)
    g.walk(M, "camp", "camp", "camp")
    assert g.h[M]["place"] == "camp" and tuple(g.h[M]["pos"]) == SPOTS["camp"][1]
    g.phase = "quest"
    g.free = True
    ways = []
    g.shortcut = lambda *a: ways.append(a)
    at(g, F, "camp")
    g.walk(F, "pond", "pond", "pond")
    assert not ways


def desk():
    """Real notes become paintings; reading and looking up happen at the cave once it stands."""
    g, _ = make()
    settle(g)
    p = g.base()
    assert g.study_place() is None
    g.paint("read a piece of 'x' and took 3 notes")
    g.paint("read a piece of 'x' and took 0 notes")
    g.paint(None)
    assert g.era["paintings"] == 3

    class D:
        n_look = n_read = n_now = 1
        n_look_now = n_free = 0
        public = dict(left=1, now=1, reading=[], notes=[])
        changed = None
        talking = None

        def __getattr__(s, k):
            return lambda *a, **q: None

    g.built.append(g.new_thing("painted cave", tuple(g.era["area"]), F, at=p, plot=g.era["plots"]["painted cave"]))
    g.era_spots()
    assert g.study_place() == p
    g.desk = D()
    at(g, F, p)
    at(g, M, "camp")
    assert (
        "seek the answer at the painted cave" in g.wild_options(F)
        and "use the computer" in g.wild_options(M)
        and p in g.wild_goals(M)
        and "painted cave" in g.view(F, g.options(F))
    )


def old_look():
    """The old areas are drawn by the old file, which has not changed, and the new file adds only names of its own."""
    s = ROOT / "static"
    drawn = (
        (s / "art.js").read_text().split("/* ---- a document quest:")
    )  # the document scene came after it, from game.js
    assert len(drawn) == 2 and hashlib.sha256((drawn[0].rstrip("\n") + "\n").encode()).hexdigest() == ART
    new, old = dense_page("era1.js"), dense_page("art.js")  # dense: the layout is not what is tested
    new = "\n".join(
        l for l in new.split("\n") if not re.match(r"const \w+\d=", l)
    )  # an era's own table (SIGN1) redraws old names on purpose
    names = re.findall(r"[{,](?:\"([^\"]+)\"|(\w+))\(c,X,Y", new)
    assert len(names) >= 12 and not [
        a or b for a, b in names if re.search(rf"[{{,]\"?{re.escape(a or b)}\"?\(c,X,Y", old)
    ]
    before = json.dumps({k: v for k, v in land.ATLAS["screens"].items()}, sort_keys=True)
    g, root = make(land_=False)
    assert not [k for k, v in SCREENS.items() if v.get("era")]
    opened(g)
    assert not [k for k in SCREENS if worldgen.first_land(*k) and SCREENS[k].get("era")]
    now = {
        k: {a: b for a, b in v.items() if a not in ("open", "rows")}
        for k, v in land.ATLAS["screens"].items()
        if worldgen.first_land(*map(int, k.split(",")))
    }
    was = json.loads(before)
    assert now == {k: {a: b for a, b in was[k].items() if a not in ("open", "rows")} for k in now}


def second():
    """The second era has its own buildings for bed, bench, study and news, and its own words; the first keeps its own."""
    from heroworld.game import eras

    g, root = make()
    settle(g)
    more = lambda: (hour(g), g.pack.update({"mud bricks": 24, "pots": 24}))

    def run(great, part, stages):
        i = seen = 0
        while not (g.era["stones"] == 12 and g.done_builds() == 4):
            i += 1
            assert i < 80, (g.era_jobs(), g.plan, g.era)
            more()
            jobs = [a for a, _ in g.era_jobs()]
            assert jobs
            if jobs[0].endswith(great):
                assert jobs[0] == part, jobs
            g.wild_do(F, jobs[0])
            if g.plan:
                g.wild_do(M, f"build the {g.plan}")
            if g.site and g.site["sort"] == "stone":
                assert g.stages() == stages, g.stages()
                seen += 1
            if g.site:
                turns(g)
        assert seen == 12
        k = 0
        while g.score() < g.rules()["deeds"]:
            g.deed("desk", f"e{g.era['n']}q{k}")
            k += 1
        while len(g.era_areas()) < 8:
            assert opened(g)
        [at(g, h, g.base()) for h in HEROES]
        assert g.feast_time()

    run("stone circle", "raise a stone for the stone circle", eras.ERAS[1]["say"]["raising"])
    first = g.base()
    assert g.study_place() == first and g.custom("study") == "painted cave" and g.era_bed(first)
    assert any("raised the last stone: the stone circle is complete!" in w for w in wins(g))
    g.era["drum"] = 2
    g.feast_time = lambda: False  # the feast comes before everything else; without it, what else is on offer
    assert "drum the news from the signal rock" in g.era_options(F, first)
    del g.feast_time
    g.era["drum"] = 0
    [g.wild_do(h, "join the feast at the stone circle") for h in HEROES]
    assert g.era["n"] == 2 and g.custom("study") == "tablet house" and g.custom("bed") == "brick house"
    assert g.study_place() is None  # the cave stands in the old settlement; the new one has no place of study yet
    opened(g)
    while not g.base():
        g.era_look()
        g.base() or opened(g)
    home = g.base()
    assert home != first and g.era_bed(first) and not g.era_bed(home)  # the old tent is still a bed
    more()
    assert g.study_place() is None and not g.here_stands("herald stone")
    run("aqueduct", "raise a part of the aqueduct", eras.ERAS[2]["say"]["raising"])
    assert eras.ERAS[2]["say"]["raising"] != eras.ERAS[1]["say"]["raising"]
    assert all_ways(g) == []
    told = wins(g)
    assert any("set part 3 of 12 of the aqueduct" in w for w in told), told[-6:]
    assert any("set the last part: water runs down the aqueduct!" in w for w in told)
    assert not any(
        "stone circle" in w or "raised stone" in w for w in told[told.index(next(w for w in told if "aqueduct" in w)) :]
    )
    assert g.study_place() == home and g.era_bed(home) and g.era_fire(home)
    # the news is read out at the herald stone, in their words, and the reels are counted once
    g.era["drum"] = 2
    at(g, F, home)
    at(g, M, home)
    g.feast_time = lambda: False
    assert "read out the news at the herald stone" in g.era_options(F, home)
    assert "drum the news from the signal rock" not in g.era_options(F, home)
    assert g.era_must(F) == ["read out the news at the herald stone"]
    assert "has not been read out yet: read out the news at the herald stone." in g.era_view(F)
    doing = []
    toil = g.toil
    g.toil = lambda h, what, *a, **k: (doing.append((what, a[2])), toil(h, what, *a, **k))[1]
    g.wild_do(F, "read out the news at the herald stone")
    g.toil = toil
    assert doing == [("heralding", ("sounding the horn", "reading aloud", "reading aloud"))], doing
    assert g.era["drum"] == 0 and any(
        "read out the news at the herald stone: 2 finished reels" in f["text"] for f in g.feed
    )
    g.wild_do(M, "read out the news at the herald stone")
    assert g.feed[-1]["text"].endswith("wanted to read out the news, but there was none")
    del g.feast_time
    # one more of an Ancient good with the pottery, as with the knapping place before; flint is not helped by the pottery
    assert {k: v for k, v in eras.BENCH.items() if v in ("knapping place", "pottery")} == {
        "flint": "knapping place",
        "hides": "knapping place",
        "mud bricks": "pottery",
        "pots": "pottery",
    }
    # the same after a restart
    g.keep_journal()
    g2, _ = make(root)
    assert (
        g2.era == g.era
        and g2.era["n"] == 2
        and g2.study_place() == home
        and g2.custom("dance") == "dancing under the arches"
    )
    [at(g2, h, home) for h in HEROES]
    [g2.wild_do(h, "join the feast at the aqueduct") for h in HEROES]
    assert g2.era["n"] == 3 and [q["n"] for q in g2.past] == [1, 2] and g2.past[1]["ended"]  # on into the Middle Ages
    print(
        f"  two eras by script: study at the {g.custom('study')}, news at the {g.custom('news')}, same after a restart"
    )


def through(g, goods=()):
    """Plays the era they are in, the way the game offers it, until its feast is due."""
    r = g.rules()
    more = lambda: (hour(g), g.pack.update({k: 24 for k in ("ore", "herbs", *goods)}))
    i = 0
    while not (g.era["stones"] == r["great"][1] and g.done_builds() == len(r["build"])):
        i += 1
        assert i < 80, (g.era_jobs(), g.plan, g.era)
        more()
        jobs = [a for a, _ in g.era_jobs()]
        assert jobs, g.era
        g.wild_do(F, jobs[0])
        if g.plan:
            g.wild_do(M, f"build the {g.plan}")
        if g.site:
            turns(g)
    k = 0
    while g.score() < r["deeds"]:
        g.deed("desk", f"e{g.era['n']}q{k}")
        k += 1
    while len(g.era_areas()) < r["areas"]:
        assert opened(g)
    [at(g, h, g.base()) for h in HEROES]
    assert g.feast_time() and all_ways(g) == []
    return i


def aside():
    """A work of the age is under way when the ages are switched off: it waits as it is, is written back with every save, and
    goes on where it stood once they are back. Whether the long work itself is on or off makes no difference."""
    for sort in ("era", "stone"):
        g, root = make()
        settle(g)
        for _ in range(80):
            hour(g)
            g.wild_do(F, [a for a, _ in g.era_jobs()][0])
            if g.plan:
                g.wild_do(M, f"build the {g.plan}")
            if g.site and g.site["sort"] == sort:
                break
            turns(g)
        assert g.site and g.site["sort"] == sort, g.site
        g.h[F].update(energy=90, food=90)
        g.wild_do(F, f"work on {g.the_site()}")
        kind, done, stones, built = g.site["kind"], g.site["done"], g.era["stones"], len(g.built)
        assert done > 0
        g.keep_journal()
        for long_work in ({}, None):
            off = Game(root, Script(), Script(), speed=1, seed=3, growth={}, tidy=None, works=long_work, eras=None)
            assert off.site is None and off.site_aside["kind"] == kind and len(off.built) == built and off.era is None
            json.dumps(off.state())
            off.keep_journal()
            saved = json.loads((root / "journal.json").read_text())["world"]["works"]
            assert saved["site"] is None and (saved["aside"]["kind"], saved["aside"]["done"]) == (kind, done)
        g, _ = make(root)
        assert g.site_aside is None and (g.site["kind"], g.site["done"]) == (kind, done) and g.era["stones"] == stones
        hour(g)
        turns(g)  # and it is finished like any other
        assert not g.site and (g.era["stones"] == stones + 1 if sort == "stone" else len(g.built) == built + 1)
        g.keep_journal()
        assert "aside" not in json.loads((root / "journal.json").read_text())["world"]["works"]
        land.restore()


def settled(g):
    """Opens land until the era they are in has found its place."""
    while not g.base():
        opened(g)
        g.era_look()
    return g.base()


def third():
    """An era whose pictures are not there yet does not begin: the world waits after the feast. Once it is drawn, its rules play through."""
    assert eras.DRAWN == 3 and eras.ready(3) and not eras.ready(4)
    eras.DRAWN = 2  # as it was before the Middle Ages were drawn: rules, but no pictures
    assert 3 in eras.ERAS and not eras.ready(3) and eras.ready(2)
    g, root = make()
    settle(g)
    through(g)
    first = g.base()
    [g.wild_do(h, "join the feast at the stone circle") for h in HEROES]
    second_ = settled(g)
    through(g, ("mud bricks", "pots"))
    [g.wild_do(h, "join the feast at the aqueduct") for h in HEROES]
    # the Middle Ages have rules but no pictures: nothing begins, and the page is told that the next age is being prepared
    assert g.era["n"] == 2 and g.era["ended"] and g.era_state()["last"] and [q["n"] for q in g.past] == [1]
    assert not g.era_jobs() and not g.era_options(F, second_)
    g.keep_journal()
    g, _ = make(root)
    assert g.era["n"] == 2 and g.era["ended"] and g.era_state()["last"]  # nor after a restart
    # the day its pictures are there: the age that ended makes room for the next at the start
    eras.DRAWN = 3
    g, _ = make(root)
    assert g.era["n"] == 3 and [q["n"] for q in g.past] == [1, 2] and not g.base()
    assert g.custom("bed") == "timber house" and g.custom("study") == "scriptorium" and g.study_place() is None
    home = settled(g)
    assert home not in (first, second_) and g.era_bed(first) and g.era_bed(second_) and not g.era_bed(home)
    n = through(g, ("beams", "ironwork"))
    told = wins(g)
    assert any("set part 3 of 12 of the towered bridge" in w for w in told), told[-6:]
    assert any("set the last part: the wheel turns under the towered bridge!" in w for w in told)
    assert g.study_place() == home and g.era_bed(home) and g.era_fire(home)
    assert eras.BENCH["beams"] == eras.BENCH["ironwork"] == "smithy"
    assert set(eras.ERAS[3]["build"]) | {"towered bridge"} <= {b["kind"] for b in g.built}
    # the news is rung out from the bell tower, in their words
    g.era["drum"] = 2
    g.feast_time = lambda: False
    assert "ring out the news from the bell tower" in g.era_options(F, home)
    assert g.era_must(F) == ["ring out the news from the bell tower"]
    doing = []
    toil = g.toil
    g.toil = lambda h, what, *a, **k: (doing.append((what, a[2])), toil(h, what, *a, **k))[1]
    g.wild_do(F, "ring out the news from the bell tower")
    g.toil = toil
    assert doing == [("crying the news", ("ringing the bell", "calling it out", "calling it out"))], doing
    assert g.era["drum"] == 0
    del g.feast_time
    # parchment is made of hides, a skill of the first era: it is still theirs, and the first settlement still makes them
    assert g.knows("hides") and g.knows("beams") and not eras.ready(4)
    [g.wild_do(h, "join the feast at the towered bridge") for h in HEROES]
    assert g.era["n"] == 3 and g.era["ended"] and g.era_state()["last"] and g.custom("dance") == "dancing on the bridge"
    g.keep_journal()
    g2, _ = make(root)
    assert g2.era == g.era and [q["n"] for q in g2.past] == [1, 2]
    # its four buildings are pieces from the low-poly model: one for each, whole, and loaded before the look that draws them
    s = ROOT / "static"
    text = (s / "pieces3.js").read_text().split("const PIECES3 =")[1].rsplit(";", 1)[0]
    pieces = json.loads(re.sub(r'"\s*\+\s*"', "", text))
    assert set(pieces) == {k.replace(" ", "") for k in eras.ERAS[3]["build"]}, sorted(pieces)
    for k, (x, y, w, colours, dots) in pieces.items():
        assert w > 20 and len(dots) % w == 0 and len(dots) // w > 40, k
        assert set(dots) <= set(".0123456789abcdefghijklmnopqrstuvwxyz"[: len(colours) + 1]), k
        assert f'piece3(c, "{k}", X, Y)' in (s / "era3.js").read_text(), k
    # the tower is taller and narrower than its plot: the page is told how tall (for its site and for whoever stands
    # behind it) and where its walls are (for a boss's cracks), and both fit the piece
    look = (s / "era3.js").read_text()
    tall = int(re.search(r"THING\.belltower\.tall = (\d+);", look).group(1))
    left, wide = map(int, re.search(r"THING\.belltower\.body = \[(\d+), (\d+)\];", look).groups())
    x, y, w = pieces["belltower"][:3]
    assert -y <= tall <= -y + 4 and x <= left and left + wide <= x + w and "THING.belltower.top =" in look
    game = dense_page("game.js")
    assert (
        "{tall:THING[k].tall}" in game and ".body}" in game and "q.level>2)" in game and "f.top(g,X,Y,t,ring)" in game
    )
    page = (s / "index.html").read_text()
    assert 0 < page.index('src="/pieces3.js"') < page.index('src="/era3.js"')
    from heroworld import page as served

    assert '"/pieces3.js"' in Path(served.__file__).read_text()
    print(f"  three eras by script: the third waits until it is drawn, then plays through in {n} rounds")


def play():
    """Scripted days at high speed: they settle, learn, build and raise stones, and nobody gets stuck."""
    g, root = make()
    at(g, F, "camp")
    root = g.root
    g.keep_journal()
    world.time = time
    g = Game(root, Script(), Script(), speed=600, seed=5, roam_minutes=0, growth={}, tidy={}, works={}, eras={})
    g.known |= g.mainland()
    g.pack = {k: 12 for k in ("wood", "stone", "meat", "clay", "berries", "vegetables", "herbs")}
    g.phase = "roam"
    g.gate = g.free = True
    bad = []
    D = Counter()

    def go(h):
        while not g.stop:
            try:
                g.turn(h)
                g.era_look()
            except Exception as e:
                bad.append(repr(e))
                g.stop = True
                raise

    ts = [threading.Thread(target=go, args=(h,), daemon=True) for h in HEROES]
    [t.start() for t in ts]
    end = time.time() + 55
    while time.time() < end and not g.stop:
        D.update(g.h[h]["doing"] for h in HEROES)
        time.sleep(0.005)
    g.stop = True
    [t.join(10) for t in ts]
    n = sum(D.values())
    assert not bad, bad
    print(
        "  ",
        round(55 * 600 / 3600, 1),
        "hours:",
        {k: f"{100 * v / n:.0f}%" for k, v in D.most_common(9)},
        g.era["learnt"],
        [b["kind"] for b in g.built if b["kind"] in eras.KINDS],
        g.era["stones"],
        g.score(),
    )
    assert g.base() and g.knows("fire")


GROUPS = ("ground", "skills", "whole", "second", "third", "deeds", "safe", "aside", "gates", "desk", "old_look", "play")
if __name__ == "__main__":
    if len(sys.argv) == 2:
        globals()[sys.argv[1]]()
        print(sys.argv[1], "ok", flush=True)
        sys.exit()
    ps = {
        n: subprocess.Popen(
            [sys.executable, "-B", __file__, n], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
        )
        for n in sys.argv[1:] or GROUPS
    }
    out = {n: p.communicate()[0] for n, p in ps.items()}
    [print(o if ps[n].returncode == 0 else f"{n} FAILED\n{o[-1800:]}", end="", flush=True) for n, o in out.items()]
    sys.exit(any(p.returncode for p in ps.values()))
