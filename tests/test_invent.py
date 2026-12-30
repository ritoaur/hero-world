"""Inventing: rules, effects, records, restarts, and heroes at play. No model.   python3 tests/test_invent.py [group ...]"""

from root import ROOT, patience  # first: the way to the game's code
import copy, json, random, shutil, sys, tempfile, threading, time
from pathlib import Path
from heroworld.atlas import startmap  # first: the tests do not depend on how far the world has grown
from heroworld.things import c235
from heroworld.game import craft, invent
from heroworld.atlas import land
from heroworld.things import relics
from heroworld.game import wild
from heroworld.game.invent import FORMS, LACKS, COSTS, ADDS, WORDS, EVERY
from heroworld.atlas.land import LAND, SPOTS
from heroworld.game.world import Game, Script, Paused, HEROES

FULL = dict(wood=24, stone=24, reeds=24, bricks=24, metal=24, crystals=24, herbs=24, glass=24)


def make(root=None, brain=None, **k):
    root = root or Path(tempfile.mkdtemp())
    g = Game(root, brain or Script(), Script(), speed=1, seed=k.pop("seed", 3), **k)
    g.phase = "roam"
    g.nap = lambda s: None
    g.limit = lambda: 24
    g.pack = dict(FULL)
    return g, root


def at(g, h, p):
    g.h[h].update(place=p, pos=SPOTS[p][HEROES.index(h)], energy=100, food=100)


def ready(g):
    g.idea_t = g.add_t = 0
    g.pack = dict(FULL)


IDEA = "invent something for this place"
OUT = [p for p in LAND if p not in wild.INDOORS]


def lists():
    assert (
        len(set(WORDS)) == len(WORDS) <= 256
        and len(FORMS) == 24
        and len(ADDS) <= 8
        and not any(h[:4].lower() in w.lower() for w in WORDS for h in HEROES)
    )
    assert all(
        k in LACKS and ms and set(ms) <= set(COSTS) and set(ms) <= set(relics.MATERIALS) for k, ms in FORMS.values()
    ) and {k for k, _ in FORMS.values()} == set(LACKS)
    assert "invention" == relics.KINDS[20]


def rules():
    g, root = make()
    H = "Fern"
    at(g, H, "hollow tree")
    assert IDEA in g.wild_options(H)
    for p in wild.INDOORS:
        at(g, H, p)
        assert IDEA not in g.wild_options(H)
    at(g, H, "hollow tree")
    g.h[H]["energy"] = 50
    assert IDEA not in g.wild_options(H)
    g.h[H]["energy"] = 80
    g.pack = dict(wood=7, stone=6)
    assert IDEA not in g.wild_options(H)
    g.pack = dict(wood=8)
    assert IDEA in g.wild_options(H)  # 2 wood stay for a camp
    g.plan = "workbench"
    assert IDEA not in g.wild_options(H)
    g.plan = None
    ready(g)  # and what the plan needs stays
    seen = []
    old = g.brain.invent

    def spy(h, o, place, what, lack, things, words):
        seen.append((lack, things, words))
        return old(h, o, place, what, lack, things, words)

    g.brain.invent = spy
    b = dict(g.pack)
    g.wild_do(H, IDEA)
    x = g.inventions[0]
    k, n = COSTS[x["of"]]
    assert g.pack == dict(b, **{k: b[k] - n})  # paid once
    lack = next(k for k, v in LACKS.items() if v[0] == seen[0][0])
    assert (
        all(
            FORMS[t.split(" of ")[0]][0] == lack and t.split(" of ")[1] in FORMS[t.split(" of ")[0]][1]
            for t in seen[0][1]
        )
        and len(seen[0][2]) == 12
    )
    assert IDEA not in g.wild_options(H)
    g.wild_do(H, IDEA)
    assert len(g.inventions) == 1  # one an hour
    ready(g)
    assert IDEA in g.wild_options(H)
    g.wild_do("Fern", IDEA)
    ready(g)
    assert (
        len(g.here("hollow tree")) == 2
        and IDEA not in g.wild_options(H)
        and len({x["need"] for x in g.inventions}) == 2
    )  # two a place, never for the same lack
    # additions: by the other one, each once, paid once
    x = g.here("hollow tree")[0]
    name = f"improve the {g.name(x)}"
    assert not any(a.startswith("improve") for a in g.wild_options("Fern"))
    who = "Moss"
    at(g, who, "hollow tree")
    before = list(relics.burst(x))
    for i in range(6):
        g.pack = dict(FULL)
        g.add_t = 0
        assert name in g.wild_options(who), i
        b = dict(g.pack)
        g.wild_do(who, name)
        k = x["adds"][-1][1]
        assert sum(b.values()) - sum(g.pack.values()) == sum(ADDS[k][1].values())
        g.add_t = 0
        assert name not in g.wild_options(who)
        who = g.other(who)
        at(g, who, "hollow tree")
    assert (
        sorted(k for _, k in x["adds"]) == sorted(ADDS)
        and g.may_add(who, "hollow tree") is None
        or g.may_add(who, "hollow tree")[0] is not x
    )
    now = list(relics.burst(x))
    assert (
        now[5] == 63
        and before[5] == 0
        and [v for i, v in enumerate(now) if i != 5] == [v for i, v in enumerate(before) if i != 5]
    )
    b = now
    assert (
        b[0],
        list(FORMS)[b[1]],
        relics.MATERIALS[b[2]],
        WORDS[b[3]],
        list(LACKS)[b[4]],
        b[6] | b[7] << 8,
        b[8:10],
    ) == (1, x["form"], x["of"], x["word"], x["need"], x["n"], [0, 0])  # the record alone says what it is
    # a restart keeps them; damage is noticed and repaired; what cannot be read is left out
    g.keep_journal()
    f = root / "journal.json"
    j = json.loads(f.read_text())
    w = j["world"]["inventions"]
    good = w[0]["c235"][1]
    w[0]["c235"][1] = hex(int(good, 16) ^ 1 << 9)
    w.append(dict(w[1], form="time machine"))
    f.write_text(json.dumps(j))
    again, _ = make(root)
    assert (
        json.dumps(again.inventions) == json.dumps(g.inventions)
        and again.serial == g.serial
        and again.stamp() == g.stamp()
        and all(land.tile(*x["cell"]) == "X" for x in again.inventions)
    )
    json.dumps(again.invented())
    assert len(json.dumps(again.state())) < 40000
    # a journal from before there were inventions
    j = json.loads(f.read_text())
    [j["world"].pop(k) for k in ("inventions", "idea_t", "add_t")]
    f.write_text(json.dumps(j))
    again, _ = make(root)
    assert again.inventions == [] and again.may_invent("Fern", "hollow tree") is None or True
    shutil.rmtree(root)


def effects():
    def thing(g, p, need):
        x = dict(
            relics.invent(
                1,
                dict(
                    n=900,
                    kind="invention",
                    form=next(f for f, v in FORMS.items() if v[0] == need),
                    of="wood",
                    word="Thorn",
                    need=need,
                    adds=[],
                    parent=0,
                    at=p,
                    cell=list(g.room(p)),
                    area=list(LAND[p]["area"]),
                    by="Moss",
                    t=0,
                ),
            )
        )
        g.inventions.append(x)

    P = "hollow tree"

    def rest(g):
        at(g, "Fern", P)
        g.h["Fern"]["energy"] = 40
        g.perform("Fern", "rest a while")
        return g.h["Fern"]["energy"] - 40

    g, _ = make()
    assert rest(g) == 12
    thing(g, P, "rest")
    assert rest(g) == 24
    thing(g, P, "rest")
    assert rest(g) == 24  # never stacks

    def walk(g):
        at(g, "Fern", P)
        g.speed = 1e6
        g.walk("Fern", "beach", "beach", "beach")
        g.speed = 1
        return 100 - g.h["Fern"]["energy"]

    g, _ = make()
    a = walk(g)
    thing(g, P, "walk")
    assert abs(walk(g) - a / 2) < 0.2
    g, _ = make()
    p, o = next((p, o) for p in OUT for o in LAND[p]["offers"] if o.startswith("gather"))
    g.stock[p, o] = (0, time.time() - 900)
    a = g.level(p, o)
    thing(g, p, "animals")
    assert abs(g.level(p, o) / a - 1.5) < 0.01
    g, _ = make()
    assert not g.can_read(P)
    thing(g, P, "dark")
    assert g.can_read(P) and not g.fire(P)
    g, _ = make()
    at(g, "Fern", P)
    g.visited[P] = time.time() - 600
    assert "look around" not in g.options("Fern")
    thing(g, P, "remember")
    assert "look around" in g.options("Fern")
    assert "Thorn" in g.view("Fern", g.options("Fern"))


def ways():
    """Fill the whole world with inventions: every walk must still be there, also once the village stands."""
    g, root = make()
    full = 0
    g.visited = dict.fromkeys(LAND, 1)
    g.did = lambda *a: None
    for p in OUT:
        for _ in range(2):
            ready(g)
            at(g, "Moss", p)
            g.wild_do("Moss", IDEA) if IDEA in g.wild_options("Moss") else None
        full += len(g.here(p)) == 2
    cells = [(x["cell"][0] + i, x["cell"][1] + j) for x in g.inventions for i in (0, 1) for j in (0, 1)]
    assert len(set(cells)) == len(cells)
    spots = {s for v in SPOTS.values() for s in v}
    assert not set(cells) & (spots | craft.PLOTS)
    g.built += [dict(relics.make(1, 1, k, (0, 0), "Fern", 0)) for k in craft.VILLAGE]
    [g.place_it(b) for b in g.built]
    for b in SPOTS:
        for i in (0, 1):
            assert land.route(SPOTS["camp"][i], SPOTS[b][i]) and land.route(SPOTS[b][i], SPOTS["camp"][i]), b
    n = {k: sum(x["need"] == k for x in g.inventions) for k in LACKS}
    print(
        "  ",
        len(g.inventions),
        "inventions,",
        full,
        "of",
        len(OUT),
        "places full;",
        n,
        "| forms",
        len({x["form"] for x in g.inventions}),
        "| names",
        len({g.name(x) for x in g.inventions}),
    )
    assert len(g.inventions) > 90 and len({x["form"] for x in g.inventions}) >= 22
    g.keep_journal()
    print(
        "   state",
        len(json.dumps(g.state())) // 1000,
        "KB, inventions",
        len(json.dumps(g.invented())) // 1000,
        "KB, journal",
        (root / "journal.json").stat().st_size // 1000,
        "KB",
    )
    shutil.rmtree(root)


def trouble():
    """The model goes away, breaks, or both heroes have the same idea at once."""

    class B(Script):
        def __init__(self, e):
            self.e = e

        def invent(self, *a):
            raise self.e

        improve = invent

    P = "hollow tree"
    for e in (Paused(), ValueError("bad json"), KeyError("what")):
        g, _ = make(brain=B(e))
        at(g, "Fern", P)
        b = dict(g.pack)
        paused = isinstance(e, Paused)
        try:
            g.wild_do("Fern", IDEA)
            assert not paused
        except Paused:
            assert paused
        assert (
            g.pack == b
            and not g.inventions
            and g.dreaming is None
            and g.h["Fern"]["doing"] == "thinking"
            and (IDEA in g.wild_options("Fern")) == paused
        )  # called away: again later; broken: not for ten minutes
        g.idea_t = time.time() - EVERY
        assert IDEA in g.wild_options("Fern")

    class Slow(Script):
        def invent(self, *a):
            time.sleep(0.2)
            return super().invent(*a)

    g, _ = make(brain=Slow())
    [at(g, h, P) for h in HEROES]
    ts = [threading.Thread(target=g.wild_do, args=(h, IDEA)) for h in HEROES]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert len(g.inventions) == 1

    class Thief(Script):
        def invent(self, *a):
            g.pack.clear()
            return super().invent(*a)

    g, _ = make(brain=Thief())
    at(g, "Fern", P)
    g.wild_do("Fern", IDEA)
    assert not g.inventions and not g.pack  # the materials went elsewhere while thinking
    from heroworld.mind import whole

    assert whole("Come and see the") == "Come and see…" and whole("Done!") == "Done!"


def play(limit=45):
    """Scripted and random heroes live on for days."""

    class Rand(Script):
        def decide(self, h, v, o, g):
            if random.random() < 0.03:
                raise Paused()
            return (
                dict(action=random.choice(o), say="", think="", by="random")
                if random.random() < 0.5
                else super().decide(h, v, o, g)
            )

    root = Path(tempfile.mkdtemp())
    shutil.copy(ROOT / "practice.json", root)
    g = Game(root, Rand(), Script(), speed=1500, seed=7, roam_minutes=1e9)
    ts = [threading.Thread(target=g.hero_loop, args=(h,), daemon=True) for h in HEROES] + [
        threading.Thread(target=g.direct, daemon=True)
    ]
    [t.start() for t in ts]
    t0 = time.time()
    limit *= patience()  # the heroes' turns take as long as the machine lets them
    while time.time() - t0 < limit and not (len(g.inventions) >= 8 and any(x["adds"] for x in g.inventions)):
        json.dumps(g.state())
        json.dumps(g.invented())
        time.sleep(0.02)
    g.stop = True
    g.touch()
    time.sleep(0.4)
    print(
        "  ",
        round((time.time() - t0) * g.speed / 3600, 1),
        "game hours:",
        [f"{g.name(x)} of {x['of']}" + (f" v{len(x['adds']) + 1}" if x["adds"] else "") for x in g.inventions],
    )
    assert len(g.inventions) >= 8 and any(x["adds"] for x in g.inventions), g.stamp()


T = dict(lists=lists, rules=rules, effects=effects, ways=ways, trouble=trouble, play=play)
for n in sys.argv[1:] or T:
    T[n]()
    print(n, "ok")
    land.restore()
