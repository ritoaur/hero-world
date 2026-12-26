"""The insides of the cottages. No model.   python3 tests/test_homes.py [group ...]"""

from root import ROOT, code_file  # first: the way to the game's code
import json, re, sys, tempfile, time
from pathlib import Path
from heroworld.atlas import startmap  # first: the tests do not depend on how far the world has grown
from tools.same_code import page as dense_page
from heroworld.game import craft, homes, purse
from heroworld.things import relics
from heroworld.game import shops
from heroworld.game.homes import DECORATE, GIFTS, HOME, PLAIN, ROOMS, SECOND, SLOTS, STAY, fits, zone
from heroworld.atlas.land import LAND, SPOTS
from heroworld.game.world import Game, Paused, Script, HEROES

F, M = HEROES
HERE = ROOT


def make(root=None, brain=None, stand=True):
    new = root is None
    root = root or Path(tempfile.mkdtemp())
    g = Game(root, brain or Script(), Script(), speed=1, seed=3)
    g.phase = "roam"
    g.nap = lambda s: None
    g.did = lambda *a: None
    for h in HEROES:
        g.h[h].update(place="camp", pos=SPOTS["camp"][HEROES.index(h)], energy=100, food=100)
    if new and stand:
        [g.raise_it(F, k, (0, 0)) for k in craft.VILLAGE]
    return g, root


def give(g, h, item):
    assert g.enter(f"buy:{h}:{item}", "buy", {}, item=item, who=h, by=h, c235=[])


def later(g, h, s=homes.ROOM_EVERY + 1):
    for x in g.homes[h]["rooms"]:
        x["t"] -= s


def fill(g):
    g.pack = {k: 24 for k in ("planks", "stone", "bricks", "glass", "metal")}


def build(g, h, n):
    for _ in range(n):
        fill(g)
        later(g, h)
        a = g.room_words(h, g.home_level(h) + 1)
        g.homes_do(h, a) if g.home_job()[0] == h else (_ for _ in ()).throw(AssertionError(g.home_job()))


sound = lambda g: (
    all(fits(w, s, g.home_level(h)) and w in g.pieces(h) for h in HEROES for s, w in g.homes[h]["put"].items())
    and all(len(set(m["put"].values())) == len(m["put"]) for m in g.homes.values())
)


def lists():
    words = [w for _, l, _ in HOME.values() for w in l]
    assert (
        all(len(set(l)) == len(l) for _, l, _ in HOME.values())
        and set(HOME["piece"][1]).isdisjoint(GIFTS)
        and relics.KINDS[22] == "room"
        and relics.GOODS[-4:] == list(HOME)
    )
    assert (homes.WALL | set(homes.ZONE) | set(homes.NEEDS_ROOM)) <= {*HOME["piece"][1], *GIFTS} and all(
        any(fits(w, s, homes.NEEDS_ROOM.get(w, 3 if w == "picture screen" else 1)) for s in SLOTS)
        for w in (*HOME["piece"][1], *GIFTS)
    )
    assert all(
        set(c) <= {"planks", "stone", "bricks", "glass", "metal"} and max(c.values()) <= 24
        for _, c, _ in ROOMS.values()
    )
    js = dense_page("art.js")  # dense: the layout is not what is tested
    body = lambda name: js[js.index(f"const {name}=") :] if f"const {name}=" in js else js[js.index(f"{name}={{") :]
    piece = js[js.index("const PIECE={") : js.index("const WALLS={")]
    for w in (*HOME["piece"][1], *GIFTS):
        assert re.search(rf'(?:"{w}"|\b{w})\(c,x,y', piece), w  # everything has a drawing and a place on the page
    for k, name in (("walls", "WALLS"), ("floor", "FLOORS"), ("outside", "FRONTS")):
        part = js[js.index(name + "={") :]
        part = part[: part.index("}")]
        for w in (*HOME[k][1], *([PLAIN[k]] if k != "outside" else [])):
            assert f'"{w}":' in part or f"{w}:" in part, (k, w)
    place = js[js.index("const PLACE={") :]
    place = place[: place.index("}")]
    assert set(re.findall(r'"([^"]+)":', place)) == set(SLOTS)
    assert all(f's==="{k}"' in js for k in SECOND)


def rooms():
    g, root = make()
    assert g.home_level(F) == g.home_level(M) == 1 and g.home_job() == (F, 2)
    first = "build the hearth room of your cottage"
    assert first not in g.wild_options(F)
    ga, mk = g.need()
    assert mk["planks"] >= 4 and ga["stone"] >= 8 and "Home plan: the hearth room" in g.homes_view(F)
    fill(g)
    assert first in g.wild_options(F) and first not in g.wild_options(M) and "camp" in g.homes_goals(F)
    b = dict(g.pack)
    g.wild_do(F, first)
    assert g.home_level(F) == 2 and all(g.pack.get(k, 0) == b[k] - ROOMS[2][1].get(k, 0) for k in b)
    b = dict(g.pack)
    g.wild_do(F, first)
    assert g.home_level(F) == 2 and g.pack == b  # paid once
    assert g.home_job() == (M, 2)
    g.wild_do(M, first)
    assert (
        g.home_job() is None and not g.home_cost() and g.need()[1].get("planks", 0) <= 3
    )  # one room a day: then only the small stock
    for a in (
        "build the loft and yard of your cottage",
        "build the second room of your cottage",
        "build the palace of your cottage",
    ):
        fill(g)
        g.homes_do(F, a)
        assert g.home_level(F) == 2
    later(g, F)
    later(g, M)
    fill(g)
    g.wild_do(F, "build the second room of your cottage")
    fill(g)
    g.wild_do(M, "build the second room of your cottage")
    assert g.second(F) in SECOND and g.second(M) in SECOND and g.second(F) != g.second(M)
    assert "visit Fern's cottage" not in g.homes_options(M, "camp")
    build(g, F, 1)
    assert g.home_level(F) == 4 and "visit Fern's cottage" in g.homes_options(M, "camp")
    later(g, F)
    assert g.home_job() is None or g.home_job()[0] == M
    # the materials for a room are neither sold nor used up by an invention
    build(g, M, 0)
    later(g, M)
    g.pack = dict(planks=16, bricks=24)
    assert (
        g.home_job() == (M, 4)
        and "planks" not in g.surplus()
        and g.surplus().get("bricks", 0) <= 12
        and not g.spare(dict(planks=1))
    )
    g, _ = make()
    at = next(p for p in LAND if g.can_shelter(p))
    s = "build a shelter here"
    g.pack = dict(wood=20, stone=8)
    assert g.home_job() == (F, 2) and s not in g.craft_options(F, at)
    g.pack["stone"] = 12
    assert s in g.craft_options(F, at)  # nor spent on a shelter
    g.shelf = {}
    g.pack = {}
    assert g.homes_goals(F) == []
    g.shelf = {str(i): 1 for i in range(12)}
    assert g.homes_goals(F) == ["camp"]
    g, root = make()
    [build(g, h, 1) for h in (F, M, F, M, F)]
    g.keep_journal()
    g2, _ = make(root)
    assert (
        g2.homes == g.homes
        and g2.home_level(F) == 4
        and [x["name"] for x in g2.homes[F]["rooms"]] == [x["name"] for x in g.homes[F]["rooms"]]
    )  # restart
    # before the village stands there is no home plan
    g, _ = make(stand=False)
    assert g.home_job() is None and g.homes_options(F, "camp") == [] and g.homes_state() == {} and not g.homes_view(F)
    g.raise_it(F, "Fern's cottage", (0, 0))
    assert g.home_level(F) == 1 and g.home_job() is None and list(g.homes_state()) == [F]


def use():
    """Every room does what it says."""

    def at(second, h=F):
        g, _ = make()
        build(g, h, 1)
        if second:
            g.homes[M]["rooms"].append(dict(t=time.time(), level=2, name="hearth room"))
            later(g, h)
            fill(g)
            g.ask_home = lambda *a: (second, {})
            g.build_room(h, "camp")
            g.homes[M]["rooms"].clear()
            assert g.second(h) == second
        return g

    g = at(None)
    g.pack = dict(meal=2)
    g.h[F].update(energy=50, food=10)
    g.wild_do(F, "eat a meal")
    g.h[M].update(energy=50, food=10)
    g.wild_do(M, "eat a meal")
    assert g.h[F]["energy"] == 60 and g.h[M]["energy"] == 50
    meals = lambda g, h: (g.pack.clear(), g.pack.update(fish=5), g.wild_do(h, "cook a meal"), g.pack["meal"])[-1]
    assert meals(g, F) == 2
    g = at("greenhouse")
    assert meals(g, F) == 3 and meals(g, M) == 2
    g = at("kitchen")
    assert meals(g, F) == 3
    left = lambda g, h: (
        g.tools.clear(),
        setattr(g, "serial", 500),
        fill(g),
        g.pack.update(wood=9, reeds=9),
        g.wild_do(h, "make a fishing rod"),
        g.tools[0]["of"],
    )[-1]
    g = at("workshop")
    assert left(g, F) > left(g, M) * 1.2
    g = at("study")
    n = []
    g.read_some = lambda h, most: n.append(most)
    g.wild_do(F, "read a while")
    g.wild_do(M, "read a while")
    assert n == [4, 3]
    g = at("trophy hall")
    assert "trophy hall" in code_file("boss.py").read_text()


def place():
    g, root = make()
    assert g.chest_of(F) == [] and DECORATE not in g.homes_options(F, "camp")
    g.shelf = {str(i): 1 for i in range(12)}
    assert g.chest_of(F) == ["shelf of finds"] and DECORATE in g.homes_options(F, "camp")
    for i in HOME["piece"][1]:
        give(g, F, "piece:" + i)
    for _ in range(80):
        g.h[F].update(energy=100)
        if DECORATE in g.homes_options(F, "camp"):
            g.wild_do(F, DECORATE)
            assert sound(g)
    n = len(g.homes[F]["put"])
    assert (
        n == sum(v == 1 for _, v in SLOTS.values()) and len(g.chest_of(F)) == 31 - n
    )  # full: the rest waits in the chest, nothing lost
    for bad in (
        ("put", "armchair", "on the bed"),
        ("put", "painting", "next to the bed"),
        ("put", "armchair", "on the left of the loft"),
        ("put", "boss trophy", "next to the bed"),
        ("put", "armchair", "on the moon"),
        ("walls", "rose pink", None),
        ("floor", "lava", None),
    ):
        b = json.dumps(g.homes_saved()["homes"][F])  # as it is saved: the furniture's places come out of stores.py
        assert not g.arrange(F, *bad) and json.dumps(g.homes_saved()["homes"][F]) == b, bad
    was = g.homes[F]["put"]["next to the bed"]
    new = next(w for w in g.chest_of(F) if zone(w) == "floor")
    assert g.arrange(F, "put", new, "next to the bed") and was in g.chest_of(F) and new not in g.chest_of(F)
    give(g, F, "walls:rose pink")
    assert (
        g.arrange(F, "walls", "rose pink", None)
        and g.arrange(F, "walls", PLAIN["walls"], None)
        and g.arrange(F, "walls", "rose pink", None)
    )  # going back is free
    g.homes[F]["moved_t"] = 0
    assert DECORATE in g.homes_options(F, "camp")
    for _ in range(200):
        a = g.arrangements(F)
        assert 0 < len(a) <= 6
        k = g.rng.choice(list(a))
        assert g.arrange(F, *a[k]), (k, a[k])
        assert sound(g)
    everything = lambda g: sorted([*g.homes[F]["put"].values(), *g.chest_of(F)])
    e = everything(g)
    g2, _ = make(root)
    assert (
        g2.homes[F]["put"] == g.homes[F]["put"] and g2.homes[F]["walls"] == g.homes[F]["walls"] and everything(g2) == e
    )
    # a damaged or old journal: what cannot be is left out, the rest stays
    f = root / "journal.json"
    j = json.loads(f.read_text())
    o = j["world"]["homes"][F]
    o["put"] = {
        "on the bed": "armchair",
        "next to the bed": "armchair",
        "above the bed": "crown jewels",
        "under the window": "armchair",
        "nowhere": "cactus",
        "on the left of the loft": "telescope",
    }
    o["walls"] = "gold"
    o["rooms"] = [dict(kind="room", level=3, name="study")]
    o["home_t"] = "x"
    f.write_text(json.dumps(j))
    g3, _ = make(root)
    assert (
        g3.homes[F]["put"] == {"next to the bed": "armchair"}
        and g3.homes[F]["walls"] == PLAIN["walls"]
        and g3.home_level(F) == 1
    )
    del j["world"]["homes"]
    f.write_text(json.dumps(j))
    g4, _ = make(root)
    assert g4.homes[F]["put"] == {} and len(g4.chest_of(F)) == 31


def buying():
    g, root = make()
    g.enter("boss:t", "boss", {F: 900, M: 900, "fund": 0})
    say = lambda: " | ".join(x["text"] for x in g.feed)

    def buy(h, item):
        g.goals[h] = item
        b = g.coins(h)
        g.wild_do(h, f"buy the {purse.name(item)}")
        assert g.owns(item, h) and g.coins(h) == b - g.price(item)

    buy(F, "piece:armchair")
    assert "armchair" in g.homes[F]["put"].values() and g.h[F]["home"] is None
    buy(F, "walls:mossy stone")
    assert g.homes[F]["walls"] == "mossy stone" and "mossy stone walls" in say()
    buy(M, "outside:white plaster")
    assert g.homes[M]["outside"] == "white plaster" and g.homes[F]["outside"] == PLAIN["outside"]
    assert (
        not g.free_to_buy(F, "piece:telescope")
        and not g.free_to_buy(F, "piece:writing desk")
        and g.free_to_buy(F, "piece:cactus")
        and not g.free_to_buy("fund", "piece:cactus")
        and not g.free_to_buy(F, "piece:armchair")
    )
    n, _ = make(stand=False)
    assert not any(i.partition(":")[0] in HOME for i in n.for_sale(F))  # no cottage, no furniture

    # the model is called away right after buying: paid, kept in the chest, put up later
    class Away(Script):
        def at_home(self, *a):
            raise Paused()

    class Broken(Script):
        def at_home(self, *a):
            raise RuntimeError("no answer")

    class Liar(Script):
        def at_home(self, h, o, what, room, things):
            return dict(what="burn the house down", say="Ha.")

    g.brain = Away()
    try:
        buy(F, "piece:cactus")
        raise SystemExit("should have paused")
    except Paused:
        pass
    assert (
        g.owns("piece:cactus", F)
        and g.chest_of(F) == ["cactus"]
        and g.h[F]["home"] is None
        and DECORATE in g.homes_options(F, "camp")
    )
    g2, _ = make(root)
    assert "cactus" in g2.chest_of(F)
    g2.wild_do(F, DECORATE)
    assert not g2.chest_of(F)
    for b in (Broken(), Liar()):
        g.brain = b
        i = "piece:" + next(w for w in ("tea table", "potted fern") if not g.owns("piece:" + w, F))
        buy(F, i)
        assert i[6:] in g.homes[F]["put"].values() and sound(g)


def being():
    seen = []

    class Eye(Script):
        def notice(self, h, place, what, before):
            seen.append((g.h[h]["home"], place, what, before))
            return "The kettle sings."

    g, root = make(brain=Eye())
    assert STAY in g.homes_options(F, "camp") and g.homes_options(F, "pond") == []
    g.h[F]["energy"] = 50
    g.wild_do(F, STAY)
    assert (
        seen[0][0] == F
        and g.h[F]["home"] is None
        and g.h[F]["energy"] == 70
        and g.journal[-1]["place"] == "Fern's cottage"
        and STAY not in g.homes_options(F, "camp")
    )
    build(g, F, 1)
    fill(g)
    g.wild_do(M, g.room_words(M, 2))
    later(g, M)
    build(g, F, 1)
    fill(g)
    later(g, M)
    g.wild_do(M, g.room_words(M, 3))
    build(g, F, 1)
    v = "visit Fern's cottage"
    assert v in g.homes_options(M, "camp")
    g.wild_do(M, v)
    assert (
        seen[-1][0] == F and "guest" in seen[-1][1] and v not in g.homes_options(M, "camp") and g.coins(M) == 0
    )  # nothing to earn by sitting at home
    g.homes[F]["home_t"] = 5

    class Gone(Script):
        def notice(self, *a):
            raise Paused()

    g.brain = Gone()
    try:
        g.wild_do(F, STAY)
        raise SystemExit("should have paused")
    except Paused:
        assert g.homes[F]["home_t"] == 5 and g.h[F]["home"] is None
    out = []
    busy = g.busy_for
    g.busy_for = lambda h, d, s: out.append((d, g.h[h]["home"]))
    g.wild_do(F, "sleep by the fire")
    assert out == [("sleeping", F)]
    st = json.loads(json.dumps(g.state()))
    assert st["homes"][F]["level"] == 4 and "home" in st["heroes"][F] and "home_t" not in st["homes"][F]


def keepsakes():
    """A spare find may go home with a hero: never the last of a kind, never a trophy, six at most, kept over a restart."""
    from heroworld.things.items import KEEP_MOST, KEEPSAKES, SHELF
    from heroworld.game.homes import KEEP, KEEP_EVERY

    g, root = make()
    told = lambda: g.feed[-1]["text"]
    assert KEEP not in g.options(F) and g.keep_choices(F) == []  # an empty shelf
    g.shelf = {"crow feather": 1, "Moss Troll trophy": 3}
    assert KEEP not in g.options(F)  # the only one of its kind, and a trophy: nothing to spare
    g.shelf = {"crow feather": 1, "old coin": 2, "flint": 9, "Moss Troll trophy": 3, "red thread": 4, "sea glass": 5}
    c = g.keep_choices(F)
    assert c[:2] == ["old coin", "flint"] and set(c) == {"old coin", "flint", "red thread", "sea glass"}, c
    assert KEEP in g.options(F) and KEEP in g.options(M)
    g.h[F]["place"] = "pond"
    assert KEEP not in g.options(F)  # only at the camp
    g.h[F]["place"] = "camp"
    g.perform(F, KEEP)
    k = g.keeps(F)[0]
    assert told() == f"took the {k} home from the camp shelf as a keepsake" and g.keeps(F) == [k] and g.keeps(M) == []
    assert g.things.count(k, SHELF) == dict(c=0, **{"old coin": 1, "flint": 8, "red thread": 3, "sea glass": 4})[k]
    assert g.h[F]["home"] is None and f"keepsakes from the camp shelf: {k}" in g.home_words(F)
    assert "keepsakes" not in g.home_words(M) and KEEPSAKES not in g.homes[F]["put"]  # no piece of furniture
    assert KEEP not in g.options(F) and KEEP in g.options(M)  # now and then, each for themself
    assert g.homes_state()[F]["keeps"] == [k] and g.inventory()["furniture"][F]["keeps"] == [k]
    assert g.things.count("crow feather", SHELF) == 1 and g.things.count("Moss Troll trophy", SHELF) == 3
    g.shelf = {"old coin": 1, "flint": 1, "red thread": 1, "sea glass": 1}
    g.homes[F]["keep_t"] = 0
    assert KEEP not in g.options(F)  # the last of each kind stays
    g.shelf = {x: 3 for x in "abcdefgh"}
    for i in range(KEEP_MOST - 1):
        g.homes[F]["keep_t"] = 0
        g.perform(F, KEEP)
    assert len(g.keeps(F)) == KEEP_MOST == len(set(g.keeps(F))) and g.keeps(F)[0] == k
    g.homes[F]["keep_t"] = 0
    g.perform(F, KEEP)
    assert len(g.keeps(F)) == KEEP_MOST and k not in g.keeps(F) and told().endswith(f"and brought the {k} back")
    assert g.things.count(k, SHELF) == 1  # the oldest went back to the shelf
    before, shelf = g.keeps(F), dict(g.shelf)
    g.keep_journal()
    g2, _ = make(root)
    assert g2.keeps(F) == before and g2.keeps(M) == [] and dict(g2.shelf) == shelf
    assert time.time() - g2.homes[F]["keep_t"] < 60 and KEEP not in g2.options(F)
    j = json.loads((root / "journal.json").read_text())
    j["world"]["homes"][F]["keeps"] = ["x" * 41, 7, None] + ["pebble"] * 9
    (root / "journal.json").write_text(json.dumps(j))
    g3, _ = make(root)
    assert g3.keeps(F) == ["pebble"] * KEEP_MOST  # what cannot be read is left out, and no more than fit
    j["world"]["homes"][F].pop("keeps")
    (root / "journal.json").write_text(json.dumps(j))
    assert make(root)[0].keeps(F) == []  # an older save
    g.homes[M]["keep_t"] = 0
    g.shelf = {"old coin": 2}
    g.things.take(SHELF, "old coin")  # gone between the choice and the hand
    g.keep_choices = lambda h: ["old coin"]
    g.perform(M, KEEP)
    assert told() == "reached for a keepsake, but it was gone" and g.keeps(M) == []
    assert "Keepsakes from the camp shelf" in dense_page("game.js") and "f.keeps" in dense_page("desk.js")


def play():
    """A month of evenings at home, with random choices: nothing is lost, doubled or out of place."""
    g, root = make()
    n = 0
    clock = type("C", (), dict(off=0, time=lambda s: time.time() + s.off, __getattr__=lambda s, k: getattr(time, k)))()
    homes.time = shops.time = purse.time = clock
    for d in range(30):
        clock.off = d * 86400
        g.enter(f"boss:{d}", "boss", {F: 60, M: 60, "fund": 0})
        for h in HEROES * 3:
            fill(g)
            g.pack.update(wood=20, fish=3)
            g.h[h].update(energy=80, food=60)
            for a in [a for a in g.homes_options(h, "camp") + g.purse_options(h, "camp") if "village" not in a]:
                g.wild_do(h, a)
                n += 1
        assert sound(g) and min(g.coins(h) for h in HEROES) >= 0
    assert all(g.home_level(h) == 4 for h in HEROES) and g.second(F) != g.second(M)
    own = {h: g.pieces(h) for h in HEROES}
    assert all(sorted([*g.homes[h]["put"].values(), *g.chest_of(h)]) == sorted(own[h]) for h in HEROES)
    g2, _ = make(root)
    assert g2.homes == g.homes
    print(
        "  ",
        n,
        "steps |",
        {
            h: (g.second(h), g.homes[h]["walls"], len(g.homes[h]["put"]), "placed", len(g.chest_of(h)), "in the chest")
            for h in HEROES
        },
    )


T = dict(lists=lists, rooms=rooms, use=use, place=place, buying=buying, being=being, keepsakes=keepsakes, play=play)
for n in sys.argv[1:] or T:
    T[n]()
    print(n, "ok", flush=True)
