"""The neighbours of the Ancient era. Runs inside a copy of the game that has the second era, neighbours.py and its hooks.   python3 tests/test_neighbours.py [group ...]"""

import root  # first: the way to the game's code
import copy, json, subprocess, sys, time
from heroworld.atlas import startmap
import test_eras as T
from heroworld.game import craft, eras
from heroworld.atlas import land
from heroworld.game import neighbours as N
from heroworld.atlas import worldgen
from heroworld.atlas.land import LAND, SCREENS, SPOTS, SOLID, route, tile

F, M = T.F, T.M


def ancient(more=0):
    """Straight into the second era: the heroes' own place, then more areas, looked at one after the other."""
    g, root = T.make()
    T.settle(g)
    e = g.era
    e["ended"] = 1
    g.past.append(e)
    g.era = g.new_era(2)
    while not g.base():
        opened(g)
        g.known |= g.mainland()
        g.era_look()
    for _ in range(more):
        opened(g)
        g.neigh_look()
        g.known |= g.mainland()
        g.neigh_look()
    return g, root


def opened(g):
    full = g.era_full
    g.era_full = lambda: False
    k = set(g.known)
    new = T.opened(g)
    g.known = k | (set(SCREENS) - set(new))
    g.era_full = full
    assert new
    return new


def closed(g):
    return T.all_ways(g) + [k for q in g.neigh for k in N.JOBS if not route(SPOTS["camp"][0], N.door(q["plots"][k]))]


def meet():
    """Settled before anybody comes, a secret until they are met, told once."""
    g, root = ancient()
    assert not g.neigh and g.neigh_state() == []
    g.neigh_look()
    assert not g.neigh or not g.neigh[0]["met"]
    while not g.neigh:
        g.known |= g.mainland()
        opened(g)
        g.neigh_look()
    q = g.neigh[0]
    cr = tuple(q["area"])
    p = q["place"]
    assert (
        q["people"] == "ibis"
        and cr not in g.known
        and cr != tuple(g.era["area"])
        and SCREENS[cr]["era"] == 2
        and g.neigh_state() == []
        and not g.neigh_about(p)
        and "ibis" not in json.dumps(g.state())
        and not closed(g)
    )
    n = len(T.wins(g))
    g.neigh_look()
    assert len(g.neigh) == 1 and len(T.wins(g)) == n
    g.known.add(cr)
    g.neigh_look()
    g.neigh_look()
    assert [w for w in T.wins(g) if "have met the ibis folk" in w] == [
        f"The heroes have met the ibis folk, who live at the {p}"
    ] and q["met"]
    s = g.neigh_state()[0]
    assert (
        set(s["ways"]) == set(N.JOBS)
        and all(w[-1] == list(N.door(q["plots"][k])) for k, w in s["ways"].items())
        and len(json.dumps(s)) < 1500
    ), len(json.dumps(s))
    T.at(g, F, p)
    assert "The ibis folk live here: one throws pots" in g.view(
        F, g.options(F)
    ) and "the ibis folk live here" in g.neigh_about(p)
    T.at(g, F, "camp")
    assert "ibis" not in g.neigh_view(F)
    json.dumps(g.state())


def four():
    """All four find room within the era's eight areas, one area each, and no way is ever closed."""
    g, root = ancient()
    while len(g.era_areas()) < 8:
        opened(g)
        g.neigh_look()
        g.known |= g.mainland()
        g.neigh_look()
        assert not closed(g)
    assert (
        [q["people"] for q in g.neigh] == list(N.PEOPLES)
        and len({tuple(q["area"]) for q in g.neigh}) == 4
        and tuple(g.era["area"]) not in {tuple(q["area"]) for q in g.neigh}
    )
    cells = [(x + i, y + j) for q in g.neigh for x, y, w, h in q["plots"].values() for i in range(w) for j in range(h)]
    assert (
        len(cells) == len(set(cells)) == 4 * 49
        and not set(cells) & {tuple(s) for v in SPOTS.values() for s in v}
        and all(tile(*c) == "X" for c in cells)
    )
    print(
        "    met after area",
        [sorted(g.era_areas(), key=list(SCREENS).index).index(tuple(q["area"])) + 1 for q in g.neigh],
        "of 8, in",
        [SCREENS[tuple(q["area"])]["biome"] for q in g.neigh],
        "| state",
        len(json.dumps(g.neigh_state())),
        "bytes",
    )
    g.keep_journal()
    g2, _ = T.make(root)
    assert (
        g2.neigh == g.neigh
        and g2.neigh_state() == g.neigh_state()
        and all(tile(*c) == "X" for c in cells)
        and not closed(g2)
    )
    n = len(T.wins(g2))
    g2.neigh_look()
    assert len(g2.neigh) == 4 and len(T.wins(g2)) == n


def apart():
    """Nothing of the heroes' is put on their ground."""
    g, root = ancient(3)
    assert g.neigh
    kept = g.neigh_cells()
    assert kept <= g.works_taken()
    for q in g.neigh:
        for p in [x for x in LAND if LAND[x]["area"] == tuple(q["area"])]:
            c = g.room(p)
            assert c is None or not {(c[0] + i, c[1] + j) for i in (0, 1) for j in (0, 1)} & kept
            T.at(g, F, p)
            g.wild_do(F, "make camp")
            c = g.camps.get(p)
            assert not c or not {tuple(c["fire"]), tuple(c["tent"])} & kept
    assert not closed(g)


def safe():
    """Switched off, or with a damaged save: the game starts and forgets nothing it can keep."""
    g, root = ancient(3)
    g.keep_journal()
    keep = json.loads(json.dumps(g.neigh))
    f = root / "journal.json"
    base = json.loads(f.read_text())
    assert base["world"]["neighbours"] == keep
    for bad in (
        "x",
        {},
        [1],
        [dict(keep[0], people="wolf")],
        [dict(keep[0], area=[99, 99])],
        [dict(keep[0], plots={})],
        [{k: v for k, v in keep[0].items() if k != "met"}],
        [dict(keep[0], plots={**keep[0]["plots"], "pottery": [0, 0, 4, 3]})],
    ):
        j = copy.deepcopy(base)
        j["world"]["neighbours"] = bad
        f.write_text(json.dumps(j))
        q, _ = T.make(root)
        assert q.neigh == []
        json.dumps(q.state())
    j = copy.deepcopy(base)
    j["world"]["neighbours"] = keep + [keep[0]]
    f.write_text(json.dumps(j))
    q, _ = T.make(root)
    assert q.neigh == keep
    f.write_text(json.dumps(base))
    off, _ = T.make(root, on=False)
    assert off.neigh == [] and off.neigh_state() == [] and not off.neigh_cells()
    off.neigh_look()
    off.keep_journal()
    g2, _ = T.make(root)
    assert g2.neigh == keep


def first_age():
    """Nobody lives in Prehistory's land."""
    g, _ = T.make()
    T.settle(g)
    for _ in range(3):
        opened(g)
        g.neigh_look()
    assert not g.neigh


GROUPS = ("meet", "four", "apart", "safe", "first_age")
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
    [print(o if ps[n].returncode == 0 else f"{n} FAILED\n{o[-1500:]}", end="", flush=True) for n, o in out.items()]
    sys.exit(any(p.returncode for p in ps.values()))
