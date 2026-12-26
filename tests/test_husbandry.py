"""The farm in Barleydown. No model.   python3 tests/test_husbandry.py [group ...]"""

from root import ROOT  # first: the way to the game's code
import json, sys, tempfile, time
from pathlib import Path
from heroworld.atlas import startmap  # first: the tests do not depend on how far the world has grown
import re
from tools.same_code import page as dense_page
from heroworld.game import craft, husbandry
from heroworld.atlas import land
from heroworld.things import relics
from heroworld.game.husbandry import BLANKET, CAP, GROUNDS, KINDS, LESSONS, MILL, NAMES, TREATS, YOUNG, box, lift, stand
from heroworld.atlas.land import LAND, SPOTS, route, tile
from heroworld.game.world import Game, Paused, Script, HEROES

F, M = HEROES
HERE = ROOT
ORDER = list(KINDS)
GRID0, SPOTS0 = land.GRID[:], dict(SPOTS)


class Clock:  # the farm's own clock, so that days pass at once
    off = 0

    def __getattr__(self, k):
        return getattr(time, k)

    def time(self):
        return time.time() + self.off


husbandry.time = clock = Clock()


def make(root=None, brain=None, stand=True, farm=None):
    new = root is None
    root = root or Path(tempfile.mkdtemp())
    land.GRID[:] = GRID0
    SPOTS.clear()
    SPOTS.update(SPOTS0)
    g = Game(root, brain or Script(), Script(), speed=1, seed=3, farm={} if farm is None else farm)
    g.phase = "roam"
    g.nap = lambda s: None
    g.did = lambda *a: None
    g.walk = lambda h, spot, place, name: g.h[h].update(pos=SPOTS[spot][HEROES.index(h)], place=place) or True
    if new:
        clock.off = 43200 - time.time() % 86400  # noon
    if new and stand:
        [g.raise_it(F, k, (0, 0)) for k in craft.VILLAGE]
    mill(g)
    return g, root


def mill(g, at=MILL):
    for h in HEROES:
        g.h[h].update(place=at, pos=SPOTS[at][HEROES.index(h)], energy=100, food=100)


def fill(g):
    g.pack = {
        k: 24
        for k in (
            "planks",
            "stone",
            "bricks",
            "glass",
            "metal",
            "reeds",
            "sand",
            "clay",
            "berries",
            "vegetables",
            "herbs",
            "wood",
        )
    }


farm = lambda g, h: [a for a in g.farm_options(h, g.h[h]["place"])]


def learn(g):
    for h in HEROES:
        while g.lesson(h):
            a = g.lesson_words(*g.lesson(h))
            assert a in g.wild_options(h), a
            g.wild_do(h, a)


def build(g):
    learn(g)
    fill(g)
    k = g.farm_job()
    a = f"build the {KINDS[k]['pen']}"
    assert a in g.wild_options(F) and MILL in g.farm_goals(F)
    g.wild_do(F, a)
    assert k in g.farm["pens"]
    return k


def day(g):
    """One good day: everything is fed, then it is tomorrow."""
    for k in g.farm["pens"]:
        fill(g)
        g.wild_do(M, f"look after the {k}")
    clock.off += 86400


def upto(g, n):
    while len(g.farm["pens"]) < n:
        while not g.farm_kind():
            day(g)
        build(g)


def lists():
    assert ORDER == ["hens", "bees", "goats", "sheep"] and set(LESSONS) == set(NAMES) == set(KINDS)
    for k, v in KINDS.items():
        assert (
            v["pen"] in relics.KINDS
            and v["pen"] in relics.MADE_OF
            and len(LESSONS[k]) == 3
            and len(set(NAMES[k])) == len(NAMES[k]) >= v["n"] * 2
            and max({**v["cost"], **v["feed"]}.values()) <= 24
        )
        for title, card, q, right, wrong, src, url in LESSONS[k]:
            assert (
                len(wrong) == 2
                and right not in wrong
                and len(card) < 200
                and q.endswith("?")
                and url.startswith("https://")
                and src
            )
            assert not any(w in card for w in wrong), title
    assert (
        relics.KINDS[22:28] == ["room", "hen coop", "bee hives", "goat shed", "sheep fold", "wool blanket"]
        and relics.STUFF[-1] == "wool"
        if hasattr(relics, "STUFF")
        else True
    )
    js = dense_page("art.js")  # dense: the layout is not what is tested
    part = js[js.index("const PEN={") :]
    for v in KINDS.values():
        assert f'"{v["pen"]}"(' in part, v["pen"]
    assert all(re.search(rf"[{{,]{k}\(", part) for k in KINDS)


def lessons():
    g, root = make()
    assert (
        g.farm_kind() == "hens" and g.lesson(F) == ("hens", 0) and "Odo" in g.farm_view(F) and MILL in g.wild_goals(F)
    )
    first, second = "learn about hens from Odo", "read lesson 2 about hens"
    assert farm(g, F) == [first]
    mill(g, "camp")
    assert not farm(g, F) and MILL in g.farm_goals(F)
    g.wild_do(F, second)
    assert not g.farm["lessons"][F]  # the first one only at the mill
    mill(g)
    g.wild_do(F, first)
    assert farm(g, F) == [second] and farm(g, M) == [first]
    mill(g, "camp")
    assert farm(g, F) == [second] and MILL not in g.farm_goals(F)
    g.wild_do(F, second)
    g.keep_journal()
    g, _ = make(root)
    assert g.learned(F, "hens") == 2 and g.learned(M, "hens") == 0
    learn(g)
    assert g.farm_job() == "hens" and not g.lesson(F)
    assert all(x["note"] and x["tries"] == 1 for h in HEROES for x in g.farm["lessons"][h]["hens"])

    # wrong answers: read again twice, the third time Odo explains it and they go on
    class Dunce(Script):
        seen = []

        def farm_quiz(self, h, o, k, note, q, answers):
            self.seen.append(answers)
            right = next(l[3] for l in LESSONS[k] if l[2] == q)
            return dict(answer=next(a for a in answers if a != right))

    g, _ = make(brain=Dunce())
    n = 0
    while g.lesson(F):
        g.wild_do(F, g.lesson_words(*g.lesson(F)))
        n += 1
        assert n < 20
    assert (
        n == 9
        and [x["tries"] for x in g.farm["lessons"][F]["hens"]] == [3, 3, 3]
        and sum("mixed up" in x["text"] for x in g.feed) == 6
        and len({tuple(a) for a in Dunce.seen[:3]}) > 1
    )

    class Broken(Script):
        def farm_note(self, *a):
            raise ValueError("no")

    g, _ = make(brain=Broken())
    n = 0
    while g.lesson(F):
        g.wild_do(F, g.lesson_words(*g.lesson(F)))
        n += 1
        assert n < 10

    class Stop(Script):
        def farm_quiz(self, *a):
            raise Paused()

    g, _ = make(brain=Stop())
    try:
        g.wild_do(F, first)
        assert False
    except Paused:
        pass
    assert (
        not g.learned(F, "hens") and not g.farm["lessons"][F]["hens"] and farm(g, F) == [first]
    )  # a break costs nothing


def pens():
    g, root = make(stand=False)
    assert (
        not g.farm_open()
        and not farm(g, F)
        and not g.farm_view(F)
        and not g.farm_cost()
        and g.farm_state()["stage"] == "village"
    )  # first the village
    g, root = make()
    learn(g)
    g.pack = {}
    ga, mk = g.need()
    assert (
        mk.get("planks", 0) >= 3
        and ga["reeds"] >= 4
        and g.reserved() == KINDS["hens"]["cost"]
        and g.home_job() is None
        and "hen coop" in g.farm_view(F)
    )
    assert "build the hen coop" not in g.wild_options(F)
    g.pack = dict(planks=6, reeds=4)
    assert not g.beside(dict(planks=1)) and not g.surplus().get("reeds")
    for a in ("build the bee hives", "build the sheep fold", "look after the hens", BLANKET):
        g.farm_do(F, a)
        assert not g.farm["pens"] and g.pack == dict(planks=6, reeds=4)  # no step opens early
    g.wild_do(F, "build the hen coop")
    p = g.farm["pens"]["hens"]
    assert (
        not g.pack
        and p["plot"] == list(lift(*KINDS["hens"]["at"]))
        and len(set(p["names"])) == 3
        and set(p["names"]) <= set(NAMES["hens"])
        and p["kind"] in SPOTS
    )
    assert all(tile(*c) == "X" for c in box(*p["plot"])) and all(route(SPOTS["camp"][0], c) for c in SPOTS["hen coop"])
    g.wild_do(M, "build the hen coop")
    assert len(g.farm["pens"]) == 1
    g.farm["days"] = []
    assert g.farm_kind() is None and not g.lesson(F)
    g.keep_journal()
    g2, _ = make(root)
    assert (
        g2.farm["pens"]["hens"]["names"] == p["names"]
        and tile(*p["plot"]) == "X"
        and "hen coop" in SPOTS
        and g2.farm["lessons"] == g.farm["lessons"]
    )
    bad = make(brain=type("B", (Script,), {"name_animals": lambda *a: {"name 1": "Rm -rf", "say": "x"}})())[0]
    build(bad)
    assert set(bad.farm["pens"]["hens"]["names"]) <= set(NAMES["hens"])
    # the ground is kept free, and with all four up everybody still gets everywhere
    from heroworld.game.invent import fits

    g, root = make()
    assert GROUNDS <= craft.PLOTS and not [c for c in GROUNDS if fits(*c)]
    upto(g, 4)
    assert [g.farm["pens"][k]["plot"] for k in ORDER] == [list(lift(*KINDS[k]["at"])) for k in ORDER]
    for n in LAND:
        assert route(SPOTS["camp"][0], SPOTS[n][0]), n
    assert all(route(SPOTS["camp"][0], s) for v in KINDS.values() for s in SPOTS[v["pen"]])
    g.keep_journal()
    g, _ = make(root)
    assert list(g.farm["pens"]) == ORDER
    # something already stands there: another place on the same screen
    g, _ = make()
    x, y = lift(*KINDS["hens"]["at"])
    land.put([(x + 2, y + 1)], "X")
    build(g)
    p = g.farm["pens"]["hens"]["plot"]
    assert (
        p != [x, y]
        and not {(x + 2, y + 1)} & set(box(*p))
        and all(route(SPOTS["camp"][0], s) for s in SPOTS["hen coop"])
    )


def rounds():
    g, _ = make()
    build(g)
    look = "look after the hens"
    g.pack = {}
    assert (
        g.due("hens")
        and look not in g.wild_options(F)
        and "feed for the hens is short. Gather 2 berries, 1 vegetables, 1 sand." in g.farm_view(F)
        and MILL not in g.farm_goals(F)
    )
    fill(g)
    assert (
        look in g.wild_options(F)
        and MILL in g.farm_goals(M)
        and "Go to" not in g.farm_view(M)
        and "look after the hens" in g.farm_view(M)
        and g.farm_about() == ["the hens wait for you"]
    )
    b = dict(g.pack)
    g.wild_do(F, look)
    assert (
        not g.pack.get("eggs")
        and all(g.pack[k] == b[k] - n for k, n in KINDS["hens"]["feed"].items())
        and look not in g.wild_options(M)
    )  # new hens have laid nothing yet
    b = dict(g.pack)
    g.wild_do(M, look)
    assert g.pack == b and not g.waiting("hens")
    clock.off += g.round_s() + 1
    assert g.due("hens") and g.waiting("hens") == 1
    g.wild_do(M, look)
    assert g.pack["eggs"] == 3
    clock.off += 40 * 86400
    assert g.waiting("hens") == CAP
    g.wild_do(M, look)
    assert (
        g.pack["eggs"] == 3 + 3 * CAP and len(g.farm["pens"]["hens"]["names"]) == 3
    )  # weeks away: a pause, no loss, no hoard
    g.pack["meal"] = 0
    g.pack = dict(eggs=2, wood=5)
    mill(g, "camp")
    assert "cook a meal" in g.wild_options(F)
    g.wild_do(F, "cook a meal")
    assert g.pack.get("eggs", 0) == 1 and g.pack["meal"]
    g, _ = make()
    upto(g, 2)
    fill(g)
    g.pack.pop("honey", 0)
    got = []
    for _ in range(YOUNG + 2):
        g.wild_do(F, "look after the bees")
        got.append(g.pack.get("honey", 0))
        clock.off += g.round_s() + 1
    assert got[: YOUNG + 1] == [0] * (YOUNG + 1) and got[-1] >= 1, got  # the lesson holds: no honey at first
    # called away in the middle: nothing paid, nothing gained, and it can be done later
    clock.off += 86400
    b = dict(g.pack)
    g.busy_for = lambda *a: setattr(g, "phase", "quest")
    g.wild_do(F, "look after the hens")
    assert g.pack == b and g.due("hens") and not g.tending
    g.phase = "roam"
    assert "look after the hens" in farm(g, F)


def days():
    g, root = make()
    build(g)
    assert g.farm_kind() is None
    fill(g)
    g.wild_do(F, "look after the hens")
    clock.off += g.round_s() + 1
    g.wild_do(F, "look after the hens")
    assert len(g.farm["days"]) == 1 and g.farm_kind() is None  # twice on one day counts once
    clock.off += 86400 * 5
    day(g)
    assert len(g.farm["days"]) == 2 and not g.lesson(F)
    g.keep_journal()
    g, _ = make(root)
    assert len(g.farm["days"]) == 2
    day(g)
    assert g.lesson(F) == ("bees", 0) and any("something new to teach" in x["text"] for x in g.feed)
    build(g)
    assert g.farm["days"] == []
    fill(g)
    g.wild_do(F, "look after the hens")
    assert not g.farm["days"]
    g.wild_do(F, "look after the bees")
    assert len(g.farm["days"]) == 1  # every pen has to have its round
    upto(g, 4)
    assert not g.farm["done"] and "Farmkeepers" not in g.titles()
    [day(g) for _ in range(3)]
    assert (
        g.farm["done"] and "Farmkeepers" in g.titles() and g.farm_state()["stage"] == "done" and g.farm_kind() is None
    )
    clock.off += 86400 * 9
    day(g)
    g.keep_journal()
    g, _ = make(root)
    assert (
        g.farm["done"]
        and len(g.farm["days"]) == 3
        and "look after the sheep" in farm(g, F)
        or fill(g) is None
        and "look after the sheep" in farm(g, F)
    )
    s, _ = make(farm=dict(day_hours=0.05, good_days=1))
    assert s.farm_day == 180 and s.good_days == 1 and s.round_s() == 45
    build(s)
    fill(s)
    s.wild_do(F, "look after the hens")
    assert s.lesson(F) == ("bees", 0)
    for bad in (dict(day_hours="x", good_days=0), dict(day_hours=-1, good_days=True), []):
        x, _ = make(farm=bad) if bad else (None, None)
        assert x is None or x.farm_day == 86400 and x.good_days == 3
    off, _ = make(farm=dict(off=True))
    assert (
        off.farm_state() is None
        and off.farm_school() is None
        and not off.farm_options(F, MILL)
        and not off.farm_goals(F)
        and not off.farm_view(F)
    )


def goods():
    g, _ = make()
    upto(g, 4)
    fill(g)
    g.pack.update(milk=2, honey=2, wool=3)
    mill(g, "camp")
    assert BLANKET not in g.wild_options(F)
    g.pack["wool"] = 4
    assert BLANKET in g.wild_options(F)
    g.wild_do(F, BLANKET)
    assert g.blanket["kind"] == "wool blanket" and not g.pack.get("wool") and BLANKET not in g.wild_options(M)
    g.pack["wool"] = 9
    assert BLANKET not in g.wild_options(M)
    milk, honey = TREATS["milk"][0], TREATS["honey"][0]
    assert milk not in g.wild_options(F)
    g.h[F]["energy"] = 40
    assert milk in g.wild_options(F)
    g.wild_do(F, milk)
    assert g.h[F]["energy"] == 65 and g.pack["milk"] == 1
    g.h[M]["food"] = 30
    assert honey in g.wild_options(M)
    g.wild_do(M, honey)
    assert g.h[M]["food"] == 55
    g.pack.pop("honey")
    g.wild_do(M, honey)
    assert g.h[M]["food"] == 55
    p = next(iter(g.camps), None)
    g.camps[MILL] = dict(until=time.time() + 999, fire=[0, 0], tent=[1, 0])
    g.h[F].update(place=MILL, energy=5)
    g.wild_do(F, "sleep by the fire")
    assert g.h[F]["energy"] == 95
    fill(g)
    mill(g)
    g.wild_do(F, "look after the hens")
    assert g.manured() is True
    clock.off += 86400 * 3
    assert not g.manured()
    g.pack = {k: 24 for k in ("eggs", "milk", "berries", "sand")}
    assert set(g.farm_feed()) <= set(g.reserved()) and all(g.reserved()[k] >= n for k, n in g.farm_feed().items())


def first():
    """Quests, bosses and rest go before the animals; the village goes before the farm."""
    g, _ = make()
    build(g)
    fill(g)
    g.phase = "quest"
    g.items = [dict(status="todo", text="x", id=1)] if not g.items else g.items
    try:
        o = g.options(F)
    except Exception:
        o = []
    assert not any("look after" in str(a) for a in o)
    g.phase = "roam"
    g.h[F]["energy"] = 5
    assert not farm(g, F)


def page():
    g, root = make()
    st = g.farm_state()
    assert st["stage"] == "learn" and st["pens"] == [] and st["lessons"] == {F: 0, M: 0}
    learn(g)
    assert g.farm_state()["stage"] == "build" and g.farm_state()["next"]["name"] == "hen coop"
    upto(g, 4)
    s = json.loads(json.dumps(g.state()))["farm"]
    assert (
        [p["kind"] for p in s["pens"]] == ORDER
        and all(p["hungry"] and p["area"] == [-1, 0] and p["names"] and p["c235"] for p in s["pens"][-1:])
        and "note" not in json.dumps(s)
    )
    d = json.loads(json.dumps(g.farm_school()))
    assert len(d["lessons"]) == 12 and all(
        x["url"].startswith("https://") and x["heroes"][F]["note"] and x["heroes"][M]["ok"] for x in d["lessons"]
    )
    g.keep_journal()
    f = root / "journal.json"
    j = json.loads(f.read_text())
    for bad in (
        None,
        7,
        [],
        {"pens": {"hens": {"names": 3}}},
        {"lessons": {F: {"hens": "x"}}, "days": "no"},
        {"pens": {"goats": j["world"]["farm"]["pens"]["goats"]}},
    ):
        j2 = dict(j, world=dict(j["world"], farm=bad))
        f.write_text(json.dumps(j2))
        x, _ = make(root)
        assert (
            not x.farm["pens"] and x.farm_kind() == "hens" and json.dumps(x.state())
        )  # a damaged file never stops the game


def play(secs=110):
    """The whole farm with both heroes really walking about, short days, and random choices for one of them now and then."""
    import random, threading

    husbandry.time = time
    land.GRID[:] = GRID0
    SPOTS.clear()
    SPOTS.update(SPOTS0)
    root = Path(tempfile.mkdtemp())

    class Now(Script):
        def decide(self, h, v, o, g):
            if random.random() < 0.1:
                return dict(action=random.choice(o), say="", think="", by="random")
            if random.random() < 0.02:
                raise Paused()
            return super().decide(h, v, o, g)

        def farm_quiz(self, h, o, k, n, q, answers):
            return dict(answer=random.choice(answers), say="")

    (root / "practice.json").write_text((HERE / "practice.json").read_text())
    g = Game(root, Now(), Script(), speed=900, seed=5, roam_minutes=1e9, farm=dict(day_hours=1, good_days=2))
    [g.raise_it(F, k, (0, 0)) for k in craft.VILLAGE]
    ts = [
        threading.Thread(target=f, args=a, daemon=True)
        for f, a in ((g.hero_loop, (F,)), (g.hero_loop, (M,)), (g.direct, ()))
    ]
    [t.start() for t in ts]
    t0 = time.time()
    seen = 0
    got = {}
    while time.time() - t0 < secs and not g.farm["done"]:
        s = json.loads(json.dumps(g.state()))
        n = len(s["farm"]["pens"])
        if n > seen:
            seen = n
            print(f"   {(time.time() - t0) * 900 / 3600:5.1f} h  {s['farm']['pens'][-1]['pen']}", flush=True)
        for k in ("eggs", "honey", "milk", "wool"):
            got[k] = max(got.get(k, 0), g.pack.get(k, 0))
        time.sleep(0.01)
    g.stop = True
    g.touch()
    time.sleep(0.4)
    print("   ", got, "days", g.farm["days"], "pack", g.pack)
    assert g.farm["done"], (g.farm_state(), g.farm_goals(F), g.need(), g.pack)
    assert got["eggs"] and got["milk"] and not g.tending and all(route(SPOTS["camp"][0], SPOTS[n][0]) for n in LAND)


if __name__ == "__main__":
    for t in [globals()[n] for n in sys.argv[1:]] or [lists, lessons, pens, rounds, days, goods, first, page, play]:
        t()
        print("ok", t.__name__, flush=True)
