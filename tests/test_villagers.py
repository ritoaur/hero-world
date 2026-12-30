"""The people of the heroes' own settlements. No model.   python3 tests/test_villagers.py [group ...]"""

import root  # first: the way to the game's code
import json, subprocess, sys, time
from heroworld.atlas import startmap
import test_eras as T
import test_neighbours as TN
from heroworld.game import eras, villagers as V
from heroworld.game.cataclysm import KINDS
from heroworld.atlas.land import SCREENS, SOLID, SPOTS, area_at, route, tile

F, M = T.F, T.M
bells = lambda g: [f["text"] for f in g.feed if f["who"] == "Village bell" and "come to live" in f["text"]]


def grow():
    """One comes with every building of the age that stands, and one more with the great work; the heroes are told."""
    assert set(V.TRADES) == set(eras.ERAS) and all(
        set(t) == {*V.ROLES, "great"} and len(set(t.values())) == 5 and all(w[0] not in "aeiou" for w in t.values())
        for t in V.TRADES.values()
    )
    g, _ = T.make()
    e = T.settle(g)
    home, r = g.base(), g.rules()
    assert g.folk_list(e) == [] and g.era_state()["homes"][-1]["folk"] == [] and g.folk_view(F) == ""
    assert "villager" not in g.view(F) and g.way_out(home) is None
    seen = []
    while not (e["stones"] == r["great"][1] and g.done_builds() == len(r["build"])):
        T.hour(g)
        jobs = [a for a, _ in g.era_jobs()]
        g.wild_do(F, jobs[0])
        if g.plan:
            g.wild_do(M, f"build the {g.plan}")
        if g.site:
            T.turns(g)
        n = len(g.folk_list(e))
        assert n == g.done_builds() + g.stands(r["great"][0]) == len(bells(g)), (n, bells(g))
        if n and n not in seen:
            seen.append(n)
            T.at(g, F, home)
            v = g.view(F)
            assert ("One villager lives here now: a " if n == 1 else f"{n} villagers live here now: a ") in v, v[-300:]
    assert seen == [1, 2, 3, 4, 5], seen
    told = bells(g)
    for role, kind, job, at in g.folk_list(e):
        assert f"A {job} has come to live at the settlement, by the {kind}" in told
        x, y, w, h = e["plots"][kind]
        assert at == (x + w - 1, y + h) and tile(*at) not in SOLID and at not in eras.front(e["plots"][kind])
    assert [k for k, *_ in g.folk_list(e)] == [*V.ROLES, "great"]
    assert "a hide worker, a flint knapper, a cave painter, a drummer and a keeper of the stones" in g.view(F)
    T.at(g, F, "camp")
    assert "villager" not in g.view(F)
    # for the page: where each stands, and a way from the fire that can be walked
    s = g.era_state()["homes"][-1]
    fire = V.door(e["plots"]["hearth"])
    assert [v["role"] for v in s["folk"]] == [*V.ROLES, "great"] and len(json.dumps(s["folk"])) < 1500
    for v in s["folk"]:
        assert set(v) == {"role", "trade", "at", "way"} and v["way"][0] == list(fire) and v["way"][-1] == v["at"]
        for a, b in zip(v["way"], v["way"][1:]):  # corners: each leg runs straight over open ground
            assert (a[0] == b[0]) != (a[1] == b[1]), v
            leg = [
                (a[0] + i * ((b[0] > a[0]) - (b[0] < a[0])), a[1] + i * ((b[1] > a[1]) - (b[1] < a[1])))
                for i in range(abs(b[0] - a[0]) + abs(b[1] - a[1]) + 1)
            ]
            assert all(tile(*c) not in SOLID and area_at(c) == tuple(e["area"]) for c in leg), (v, leg)
    assert g.folk_state(e) is not s["folk"] and g.folk_state(e) == s["folk"]
    json.dumps(g.state())
    print(f"  5 villagers at the settlement, state {len(json.dumps(s['folk']))} bytes")


def stay():
    """Who lives in a settlement stays when the heroes move on; the next age has people of its own; a restart keeps all."""
    g, root_ = T.make()
    T.settle(g)
    T.through(g)
    first = g.base()
    [g.wild_do(h, "join the feast at the stone circle") for h in T.HEROES]
    second = T.settled(g)
    assert g.era["n"] == 2 and second != first
    old, new = g.past[0], g.era
    assert len(g.folk_list(old)) == 5 and g.folk_list(new) == []
    homes = g.era_state()["homes"]
    assert [len(h["folk"]) for h in homes] == [5, 0] and [h["n"] for h in homes] == [1, 2]
    T.at(g, F, first)
    assert "5 villagers live here now: a hide worker" in g.view(F)
    T.at(g, F, second)
    assert "villager" not in g.view(F)
    T.through(g, ("mud bricks", "pots"))
    assert [j for *_, j, _ in g.folk_list(new)] == ["housekeeper", "potter", "scribe", "herald", "water bearer"]
    T.at(g, F, second)
    assert "a housekeeper, a potter, a scribe, a herald and a water bearer" in g.view(F)
    g.keep_journal()
    n = len(g.feed)
    g2, _ = T.make(root_)
    assert [len(h["folk"]) for h in g2.era_state()["homes"]] == [5, 5] and not bells(g2)
    assert g2.era_state()["homes"] == g.era_state()["homes"]
    # the setting leaves them out, and with the ages off there is nobody
    g3 = T.Game(
        root_, T.Script(), T.Script(), speed=1, seed=3, growth={}, tidy=None, works={}, eras=dict(villagers=False)
    )
    assert g3.era_on and not g3.folk_on and [h["folk"] for h in g3.era_state()["homes"]] == [[], []]
    T.at(g3, F, first)
    assert "villager" not in g3.view(F, "") and g3.way_out(first) is None
    g4, _ = T.make(root_, on=False)
    assert not g4.folk_on and g4.folk_homes() == [] and g4.folk_view(F) == "" and g4.way_out(first) is None
    print("  two settlements, 5 villagers each, kept over a restart")


def flee():
    """The end of a world: everyone a hero has warned sets out for the shelter, the heroes' people and the other peoples."""
    g, _ = TN.ancient(3)
    assert g.neigh and g.neigh[0]["met"]
    old, q = g.past[0], g.neigh[0]
    assert g.way_out(old["place"]) is None and g.way_out(g.base()) is None  # nobody lives in either yet
    g.built.append(g.new_thing("hide tent", tuple(old["area"]), F))
    out = g.way_out(old["place"])
    camp = SPOTS["camp"][0]
    assert (
        out and out[0] == old["area"] and out[1][0] == list(V.door(old["plots"]["hearth"])) and out[1][-1] == list(camp)
    )
    assert all((a[0] == b[0]) != (a[1] == b[1]) for a, b in zip(out[1], out[1][1:]))
    there = g.way_out(q["place"])
    assert (
        there
        and there[0] == q["area"]
        and there[1][0] == list(V.door(q["plots"]["hearth"]))
        and there[1][-1] == list(camp)
    )
    assert g.way_out("camp") is None and g.way_out("no such place") is None
    # a round of warnings: the page is told when each was warned and which way they go
    g.walk = lambda *a: None
    g.phase = "doom"
    d = dict(kind="flood", stage="warn", t=time.time(), until=time.time() + 600, n=1, off="")
    g.doom = d
    t0 = time.time()
    g.doom_round(
        d,
        F,
        [(old["place"], "those who stayed"), (g.base(), "everyone at the settlement"), ("nowhere", "the far ones")],
    )
    s = g.state()["doom"]["flee"]
    assert set(s) == {",".join(map(str, old["area"]))} and s[",".join(map(str, old["area"]))]["way"] == out[1]
    assert t0 <= s[",".join(map(str, old["area"]))]["t"] <= time.time()
    g.doom_round(d, M, [(q["place"], "the ibis folk")])
    s = g.state()["doom"]["flee"]
    assert set(s) == {",".join(map(str, a)) for a in (old["area"], q["area"])} and len(json.dumps(s)) < 4000
    told = "\n".join(f["who"] + ": " + f["text"] for f in g.feed)
    k = KINDS["flood"]["cry"]
    assert f"Fern: warned those who stayed: {k}" in told and f"Moss: warned the ibis folk: {k}" in told
    assert "Fern: called the warning across the hills to the far ones" in told
    print(f"  ways out: {len(out[1])} and {len(there[1])} corners, state {len(json.dumps(s))} bytes")


def page():
    """The page loads the drawing, has a way of life for every trade, and draws nobody twice."""
    R = root.ROOT
    js, index, game = (
        (R / "static/villagers.js").read_text(),
        (R / "static/index.html").read_text(),
        (R / "static/game.js").read_text(),
    )
    assert index.index("/doom.js") < index.index("/villagers.js") < index.index("/game.js")
    assert index.index("/folk.js") < index.index("/villagers.js")
    assert '"/villagers.js"' in (R / "heroworld/page.py").read_text()
    part = js[js.index("const DWELLER_SIGN = {") :]
    part = part[: part.index("\n};")]
    for n in eras.ERAS:
        assert f"\n  {n}: {{" in part, n
    assert all(part.count(f"{r}: () =>") == len(eras.ERAS) for r in V.ROLES)
    for f in ("function dweller(", "function dwelling(", "function dwellers(", "function fleeing(", "function exodus("):
        assert f in js, f
    assert (
        "dwellers(g, e, ox, oy, own, indoors, left(e.area.join()))" in game
        and "exodus(g, S, cx, cy, ox, oy, now, own)" in game
    )
    assert "function folkmoot(c, q, ox, oy, now, asleep, gone)" in (R / "static/folk.js").read_text()
    print("  the page has the villagers")


GROUPS = ("grow", "stay", "flee", "page")
if __name__ == "__main__":
    if len(sys.argv) == 2:  # one land per process, so each group runs in a process of its own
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
