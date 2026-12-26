"""Looking after the land. No model.   python3 tests/test_tidy.py [group ...]"""

from root import ROOT  # first: the way to the game's code
import json, random, sys, tempfile, threading, time
from pathlib import Path
from heroworld.atlas import startmap  # first: the tests do not depend on how far the world has grown
import re
from tools.same_code import page as dense_page
from heroworld.game import craft
from heroworld.atlas import land
from heroworld.game import tidy
from heroworld.game.tidy import BAG, CLEAR, LITTER, PACK, PICK, SLIPS, SORT, WIND
from heroworld.atlas.land import LAND, SPOTS, tile
from heroworld.game.world import Game, Paused, Script, HEROES

F, M = HEROES
HERE = ROOT
A, B = "pond", "hollow tree"


def make(root=None, on=True, **cfg):
    new = root is None
    root = root or Path(tempfile.mkdtemp())
    g = Game(root, Script(), Script(), speed=1, seed=3, tidy=cfg if on else None)
    g.phase = "roam"
    g.nap = lambda s: None
    g.did = lambda *a: None
    if new:
        [g.raise_it(F, k, (0, 0)) for k in craft.VILLAGE]
    at(g, F, "camp")
    at(g, M, "camp")
    g.rng.random = lambda: 0.99  # nothing slips by chance in here
    return g, root


def at(g, h, p):
    g.h[h].update(place=p, dest="", pos=SPOTS[p][HEROES.index(h)], energy=90, food=90)


def camp(g, p, left=900):
    g.camps[p] = dict(g.pitch(p), until=time.time() + left)


mine = lambda g, h: [a for a in g.wild_options(h) if a in (PICK, CLEAR, PACK, SORT)]


def lists():
    assert set(WIND) | {k for k, _ in SLIPS.values()} <= set(LITTER) and set(LITTER.values()) - {"compost"} <= set(
        craft.STOCK
    ) | {"wood", "reeds", "sand", "ore"}
    js = dense_page("art.js")  # dense: the layout is not what is tested
    part = js[js.index("const LITTER={") :]
    assert all(f'"{k}"(' in part for k in LITTER) and "SIGN.tidying" in js


def camps():
    g, root = make()
    g.pack = {}
    at(g, F, A)
    camp(g, A)
    assert mine(g, F) == [PACK] and "Before you walk on" in g.wild_view(F, g.wild_options(F))
    at(g, M, A)
    assert not mine(g, F)
    at(g, M, "camp")
    g.h[M]["dest"] = A
    assert not mine(g, F)
    g.h[M]["dest"] = ""  # not while the partner is there or coming
    g.h[F]["energy"] = 40
    assert not mine(g, F)
    g.h[F]["energy"] = 90
    g.inv.hand(F, fish=2)
    assert PACK not in g.wild_options(F) and "cook a meal" in g.wild_options(F)
    g.pack = {}
    g.wild_do(F, PACK)
    assert (
        A not in g.camps
        and g.pack == dict(wood=1, stone=1)
        and g.tidy["cleared"] == 1
        and not g.tidy["sprouts"]
        and not mine(g, F)
    )
    camp(g, A, -5)
    assert (
        not g.fire(A)
        and g.cold(A)
        and mine(g, F) == [CLEAR]
        and g.messy() == [A]
        and "an old camp to clear away" in g.about(A, (0, 0))
    )
    fire = list(g.camps[A]["fire"])
    g.keep_journal()
    g, _ = make(root)
    at(g, F, A)
    assert g.cold(A) and mine(g, F) == [CLEAR]
    g.wild_do(F, CLEAR)
    assert not g.camps and g.tidy["sprouts"][0]["cell"] == fire and g.tidy["cleared"] == 2
    n = dict(g.pack)
    g.wild_do(M, CLEAR)
    assert g.pack == n
    camp(g, A, -5)
    g.pack = {}
    g.inv.hand(F, wood=2, stone=1)
    g.h[F]["energy"] = 50
    assert "make camp here" in g.wild_options(F)
    g.wild_do(F, "make camp here")
    assert g.fire(A) and not g.cold(A) and len(g.camps) == 1  # a new fire on the old place
    off, _ = make(on=False)
    camp(off, A, -5)
    at(off, F, A)
    assert (
        not mine(off, F)
        and off.tidy_state() is None
        and not off.drop(A, "bent tin")
        and not off.messy()
        and not off.tidy_view(F)
        and not off.tidy_goals(F)
    )
    off.keep_journal()


def litter():
    g, root = make()
    at(g, F, A)
    assert g.drop(A, "apple core") and g.drop(A, "bent tin") and not g.drop(A, "bent tin")
    l = g.tidy["litter"][A]
    assert (
        len({tuple(x["cell"]) for x in l}) == 2
        and all(tile(*x["cell"]) not in land.SOLID and tuple(x["cell"]) not in {tuple(s) for s in SPOTS[A]} for x in l)
        and "apple core, bent tin" in g.tidy_view(F)
        and "litter to pick up" in g.about(A, (0, 0))
    )
    g.keep_journal()
    g, _ = make(root)
    at(g, F, A)
    g.wild_do(F, PICK)
    assert g.bagged() == 2 and g.tidy["picked"] == 2 and not g.messy() and not mine(g, F)
    at(g, F, "camp")
    assert mine(g, F) == [SORT]
    g.tidy["bag"] = {"apple core": 2, "bent tin": 3, "broken bottle": 1, "wood shavings": 2}
    g.pack = dict(wood=g.cap())
    g.inv.hand(F, wood=g.limit())
    assert mine(g, F) == [SORT] and "The litter bag holds 8" in g.tidy_view(F)
    g.wild_do(F, SORT)
    assert (
        g.pack == dict(wood=g.cap() + g.limit(), ore=3, sand=1)
        and not g.bagged()
        and g.composted()
        and sum(sum(x["coins"].values()) for x in g.lines) == 0
    )
    for p in list(LAND) * 3:
        g.drop(p, "frayed rope")
    assert sum(map(len, g.tidy["litter"].values())) == tidy.IN_ALL
    g.tidy["bag"] = {"apple core": BAG - 1}
    assert not mine(g, F) and not g.tidy_goals(M)
    g.tidy["bag"] = {"apple core": BAG}
    at(g, M, A)
    assert g.tidy_goals(M) == ["camp"] and "bag is full" in g.tidy_view(M)
    g, _ = make()
    g.rng.random = lambda: 0
    g.inv.hand(F, berries=6)
    at(g, F, A)
    g.h[F]["food"] = 40
    g.wild_do(F, "eat berries")
    assert g.tidy["litter"][A][0]["kind"] == "apple core"
    g.tidy["gust"] = time.time() - tidy.GUST - 1
    n = len(g.messy())
    g.tidy_look()
    assert sum(map(len, g.tidy["litter"].values())) == 2
    g.tidy_look()
    assert sum(map(len, g.tidy["litter"].values())) == 2


def times():
    g, root = make(every_hours=2, minutes=5)
    g.tidy_look()
    assert not g.tidying() and g.tidy["next"] > time.time() + 1000  # nothing to do: no tidying time
    camp(g, A, -5)
    camp(g, B, -5)
    g.drop("beach", "bent tin")
    g.tidy["next"] = 0
    g.tidy_look()
    assert g.tidying() and "3 places need care" in g.feed[-1]["text"] and "It is tidying time" in g.tidy_view(F)
    g.pack = dict(wood=9, stone=9, meal=5)
    go = g.wild_goals(F)
    assert set(go[:2]) <= {A, B, "beach"} and len(go) >= 2
    g.h[M]["dest"] = go[0]
    assert go[0] not in g.tidy_goals(F)
    g.h[M]["dest"] = ""  # each their own place
    at(g, F, "library")
    o = g.options(F)
    assert o[-1] == "rest a while" and len(o) == 3 and all(a[10:] in (A, B, "beach") for a in o[:-1])
    at(g, F, A)
    assert g.options(F) == [CLEAR, "rest a while"]
    g.h[F]["food"] = 30
    assert len(g.options(F)) > 5  # hunger first
    g.keep_journal()
    g, _ = make(root, every_hours=2, minutes=5)
    assert g.tidying()
    for p in (A, B, "beach"):
        at(g, F, p)
        g.wild_do(F, mine(g, F)[0])
    g.tidy_look()
    assert g.tidying() and g.tidy_goals(F) == ["camp"] and g.options(F) == ["go to the camp", "rest a while"]
    at(g, F, "camp")
    assert g.options(F) == [SORT, "rest a while"]
    g.wild_do(F, SORT)
    g.tidy_look()
    assert not g.tidying() and "whole land is clean" in g.feed[-1]["text"] and g.tidy["next"] > time.time() + 7000
    camp(g, A, -5)
    camp(g, B, -5)
    g.drop("beach", "bent tin")
    g.tidy["next"] = 0
    g.tidy_look()
    g.tidy["until"] = time.time() - 1
    g.tidy_look()
    assert not g.tidying() and "3 places still need care" in g.feed[-1]["text"]  # time is up: on with the day
    at(g, F, A)
    g.busy_for = lambda *a: setattr(g, "phase", "quest")
    g.wild_do(F, CLEAR)
    assert A in g.camps
    g.phase = "roam"
    g.h[F]["energy"] = 5
    assert not mine(g, F)
    for bad in (
        None,
        7,
        {"litter": {A: 5, "nowhere": []}, "bag": {"gold": 3, "bent tin": -2}, "sprouts": [1], "next": "x"},
        {
            "litter": {A: [{"kind": "gold", "cell": [1, 2]}, {"kind": "bent tin", "cell": "x"}]},
            "until": 9e12,
            "next": 9e12,
        },
    ):
        f = root / "journal.json"
        j = json.loads(f.read_text())
        j["world"]["tidy"] = bad
        f.write_text(json.dumps(j))
        x, _ = make(root)
        assert (
            not x.tidy["litter"]
            and not x.bagged()
            and json.dumps(x.state())
            and x.tidy["until"] < time.time() + 9999
            and x.tidy["next"] < time.time() + 99999
        )


def play(secs=45):
    """A few days with heroes really walking about, littering often: it never piles up."""
    root = Path(tempfile.mkdtemp())
    (root / "practice.json").write_text((HERE / "practice.json").read_text())

    class Now(Script):
        def decide(self, h, v, o, g):
            if random.random() < 0.25:
                return dict(action=random.choice(o), say="", think="", by="random")
            if random.random() < 0.02:
                raise Paused()
            return super().decide(h, v, o, g)

    g = Game(root, Now(), Script(), speed=900, seed=5, roam_minutes=1e9, tidy={})
    [g.raise_it(F, k, (0, 0)) for k in craft.VILLAGE]
    tidy.SLIPS.update({k: (v[0], 0.6) for k, v in SLIPS.items()})
    ts = [
        threading.Thread(target=f, args=a, daemon=True)
        for f, a in ((g.hero_loop, (F,)), (g.hero_loop, (M,)), (g.direct, ()))
    ]
    [t.start() for t in ts]
    t0 = time.time()
    most = 0
    m = []
    while time.time() - t0 < secs:
        s = json.loads(json.dumps(g.state()))
        m.append(s["tidy"]["messy"])
        time.sleep(0.02)
    g.stop = True
    g.touch()
    time.sleep(0.4)
    t = g.tidy
    print(
        "   ",
        f"{secs * 900 / 3600:.0f} h",
        "picked",
        t["picked"],
        "cleared",
        t["cleared"],
        "messy at most",
        max(m),
        "on average",
        round(sum(m) / len(m), 1),
        "times",
        sum("Tidying time:" in x["text"] for x in g.feed),
    )
    assert t["picked"] and t["cleared"] > 5 and max(m) < 40


if __name__ == "__main__":
    for t in [globals()[n] for n in sys.argv[1:]] or [lists, camps, litter, times, play]:
        t()
        print("ok", t.__name__, flush=True)
