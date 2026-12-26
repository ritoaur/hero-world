"""What the heroes own: the catalogue, the stores and a pack for each hero. No model.   python3 tests/test_items.py [list ops packs old things page]"""

import root  # first: the way to the game's code
import json, sys, tempfile, time
from pathlib import Path
from heroworld.atlas import startmap  # first: the tests do not depend on how far the world has grown
import re
from tools.same_code import page as dense_page
from heroworld.game import craft, eras, homes, husbandry, invent
from heroworld.things import items, stores
from heroworld.game import tidy, wild, works
from heroworld.things.items import BEDDING, CHEST, ITEMS, KEPT_ONE, KIT, PLACES, RACK, SHELF
from heroworld.atlas.land import SPOTS
from heroworld.things.stores import Stores, Things
from heroworld.game.world import Game, Script, HEROES

F, M = HEROES
FAR = "pond"


def make(root=None, village=()):
    root = root or Path(tempfile.mkdtemp())
    g = Game(root, Script(), Script(), speed=1, seed=3)
    g.phase = "roam"
    g.nap = lambda s: None
    g.did = lambda *a: None
    [g.raise_it(F, k, (0, 0)) for k in village]
    at(g, F, "camp")
    at(g, M, "camp")
    g.rng.random = lambda: 0
    g.rng.randint = lambda a, b: b
    return g, root


def at(g, h, p):
    g.h[h].update(place=p, dest="", pos=SPOTS[p][HEROES.index(h)], energy=90, food=90)


said = lambda g: " | ".join(x["text"] for x in list(g.feed)[-4:])


def listing():
    """Every name that any table uses is in the catalogue, once, with a storage place; and nothing in the catalogue is used nowhere."""
    used = (
        {v[0] for v in wild.GIVES.values()}
        | set(wild.RAW)
        | set(wild.CAMP)
        | {"meal"}
        | set(craft.GOODS)
        | set(craft.KEEP)
        | set(husbandry.TREATS)
        | {"wool"}
        | set(KIT)
    )
    costs = (
        [c for c, _, _ in craft.GOODS.values()]
        + [c for c, _ in craft.TOOLS.values()]
        + [v[0] for v in craft.VILLAGE.values()]
        + [craft.SHELTER, craft.BRIDGE]
        + [c for _, c in works.LODGES.values()]
    )
    costs += (
        list(works.ERA_BUILDS.values())
        + [r[1] for r in homes.ROOMS.values()]
        + [k[x] for k in husbandry.KINDS.values() for x in ("cost", "feed")]
        + [c for _, c in invent.ADDS.values()]
    )
    costs = [c for c in costs if isinstance(c, dict)]
    used |= (
        {k for c in costs for k in c}
        | {k["gives"][0] for k in husbandry.KINDS.values()}
        | {k for k, _ in invent.COSTS.values()}
        | set(tidy.LITTER.values()) - {"compost"}
    )
    assert used - set(ITEMS) == set(), sorted(used - set(ITEMS))
    assert set(ITEMS) - used == set(), sorted(set(ITEMS) - used)
    assert all(
        len(v) == 5 and v[2] in PLACES and v[0] in ("food", "raw food", "material", "good") and all(v)
        for v in ITEMS.values()
    ) and {v[2] for v in ITEMS.values()} == set(PLACES)
    assert (
        set(items.TOOLS) == set(craft.TOOLS)
        and not set(items.TOOLS) & set(ITEMS)
        and set(wild.RAW) == {k for k, v in ITEMS.items() if v[0] == "raw food"}
    )
    assert (
        items.many("meal") == "meals"
        and items.many("meal", 1) == "meal"
        and items.listed(dict(meal=1, wood=3, fish=0)) == "1 meal, 3 wood"
    )


def ops():
    """Count, add, take and move, the same for a pack and for a storage place, and nothing lost on the way."""
    s = Stores(HEROES, limit=lambda: 12, cap=lambda: 24)
    assert (
        s.add(F, "wood", 9) == 9
        and s.add(F, "wood", 9) == 3
        and s.count("wood", F) == 12
        and s.count("wood") == 12
        and s.full(F) == ["wood"]
    )  # the rest was not added
    assert (
        s.move("wood", 99, F, "home") == 12
        and s.kept["woodpile"] == dict(wood=12)
        and s.packs[F] == {}
        and s.add("home", "wood", 20) == 12
        and s.count("wood", "home") == 24
    )
    assert (
        s.move("wood", 99, "home", M) == 12
        and s.count("wood", M, "home") == 24
        and s.take(M, "wood", 5) == 5
        and s.take(M, "wood", 99) == 7
        and s.take(M, "wood", 1) == 0
    )
    assert (
        s.add("home", "meal", 5) == 5
        and s.kept["larder"] == dict(meal=5)
        and s.move("meal", 2, "home", F) == 2
        and s.move("meal", 1, F, M) == 1
        and s.count("meal") == 5
    )  # handed from one to the other
    try:
        s.add(F, "gold", 1)
        assert False
    except KeyError:
        pass
    # a gain: out in the world into the pack; at home the kit first, then the storage place, then the pack
    s = Stores(HEROES, limit=lambda: 12, cap=lambda: 24)
    assert (
        s.gain("meal", 8, F) == 8
        and s.packs[F] == dict(meal=8)
        and s.gain("meal", 8, M, home=True) == 8
        and s.packs[M] == dict(meal=3)
        and s.count("meal", "home") == 5
    )
    assert (
        s.gain("meal", 40, M, home=True) == 28
        and s.count("meal", "home") == 24
        and s.packs[M]["meal"] == 12
        and s.gain("ore", 4) == 4
        and s.kept["metal rack"] == dict(ore=4)
    )
    # spending: a hero's own needs from their pack, then a partner beside them, then home; the village's work from home first
    s = Stores(HEROES, limit=lambda: 12, cap=lambda: 24)
    s.hand(F, meal=1)
    s.hand(M, meal=2)
    s.add("home", "meal", 4)
    assert (
        s.within("meal", F) == 1
        and s.within("meal", F, near=(M,)) == 3
        and s.within("meal", F, home=True) == 5
        and s.spend("meal", 2, F, own=True) == 1
        and s.spend("meal", 2, F, own=True, near=(M,)) == 2
    )
    assert s.spend("meal", 3, F, own=True, home=True) == 3 and s.count("meal") == 1
    s.hand(F, planks=2)
    s.hand(M, planks=5)
    s.add("home", "planks", 4)
    assert (
        s.spend("planks", 9, F) == 9
        and s.count("planks", "home") == 0
        and s.packs[F].get("planks", 0) == 0
        and s.packs[M]["planks"] == 2
    )
    # putting away and taking along
    s = Stores(HEROES, limit=lambda: 12, cap=lambda: 24)
    s.hand(F, wood=10, meal=1, ore=3, berries=4)
    s.add("home", "meal", 6)
    assert (
        s.put_away(F) == dict(wood=8, ore=3)
        and s.provision(F) == dict(meal=2)
        and s.packs[F] == dict(wood=2, meal=3, berries=4)
        and s.put_away(F) == {}
        and s.provision(F) == {}
    )
    assert s.all() == dict(berries=4, meal=7, wood=10, ore=3) and json.loads(json.dumps(s.saved()))["pack"] == s.all()
    again = Stores(HEROES, s.saved())
    assert (
        again.packs == s.packs
        and again.kept == s.kept
        and not again.aside
        and not again.back
        and "aside" not in again.saved()
    )
    # a save with goods the list of items does not know (a later era's, read by older code): set aside, saved again, nothing else touched
    old = json.loads(json.dumps(s.saved()))
    old["packs"][F]["mud brick"] = 3
    old["stores"]["stone yard"] = dict(old["stores"].get("stone yard", {}), **{"clay pot": 2})
    old["stores"]["larder"]["wood"] = 1  # a known thing in a place that is not its own: it goes to the woodpile
    old["packs"]["Nobody"] = dict(ore=2, relic=1)  # the pack of someone who is no hero here: it goes home
    odd = Stores(HEROES, old)
    assert odd.aside == {F: {"mud brick": 3}, "stone yard": {"clay pot": 2}, "home": dict(relic=1)}
    assert odd.back == dict(wood=1, ore=2) and odd.packs == s.packs
    assert odd.kept["woodpile"]["wood"] == s.kept["woodpile"]["wood"] + 1 and "wood" not in odd.kept["larder"]
    assert odd.count("ore", "home") == s.count("ore", "home") + 2 and "mud brick" not in odd.all()
    kept_on = json.loads(json.dumps(odd.saved()))
    assert (
        kept_on["aside"] == odd.aside
        and Stores(HEROES, kept_on).aside == odd.aside
        and not Stores(HEROES, kept_on).back
    )
    # once the list knows the names, a load puts them back where they lay and says so
    was = dict(items.ITEMS)
    try:
        items.ITEMS["mud brick"] = items.ITEMS["stone"]
        items.ITEMS["clay pot"] = items.ITEMS["stone"]
        known = Stores(HEROES, kept_on)
        assert (
            known.packs[F]["mud brick"] == 3
            and known.count("clay pot", "home") == 2
            and known.kept[items.kept("clay pot")]["clay pot"] == 2
        )
        assert known.aside == {"home": dict(relic=1)} and known.back == {"mud brick": 3, "clay pot": 2}
        assert Stores(HEROES, json.loads(json.dumps(known.saved()))).packs[F]["mud brick"] == 3
    finally:
        items.ITEMS.clear()
        items.ITEMS.update(was)


def packs():
    """In the game: what is gathered is carried by the one who gathered it, a full pack sends them home, home puts it away, and food is their own."""
    g, _ = make()
    assert g.limit() == 12 and g.cap() == 24 and dict(g.pack) == {}
    at(g, F, FAR)
    a = next(a for a in g.offers(FAR) if a in wild.GIVES and g.ready(FAR, a))
    item = wild.GIVES[a][0]
    g.wild_do(F, a)
    n = g.inv.count(item, F)
    assert (
        n > 0 and g.inv.count(item, M) == 0 and g.inv.count(item, "home") == 0 and g.pack[item] == n
    )  # Fern carries it, nobody else has it
    g.inv.hand(F, **{item: 11})
    lv = g.level(FAR, a)
    g.wild_do(F, a)
    assert (
        g.inv.count(item, F) == 12 and round(g.level(FAR, a)) == round(lv) - 1 and f"pack full of {item}" in said(g)
    ), (g.inv.packs, g.level(FAR, a), lv, said(g))  # one fitted; the rest stays where it grew
    assert (
        a not in g.wild_options(F)
        and (g.base() or "camp") in g.wild_goals(F)
        and f"Your pack is full of {item}" in g.wild_view(F)
        and a in g.wild_options(M) + [a]
        and g.inv.full(M) == []
    )
    at(g, M, FAR)
    assert (a in g.wild_options(M)) == (g.level(FAR, a) >= 1 and g.wanted(item))  # Moss's pack is not full
    at(g, F, "camp")
    g.wild_options(F)
    keep = KIT.get(item, 0)
    assert g.inv.count(item, F) == keep and g.inv.count(item, "home") == 12 - keep and "away at home" in said(g)
    n = len(g.feed)
    g.wild_options(F)
    assert len(g.feed) == n  # said once
    # food is their own: not from home when far away, from the partner when they stand together, from the larder at home
    g.pack = dict(meal=4)
    at(g, F, FAR)
    at(g, M, "camp")
    g.h[F]["food"] = 30
    assert "eat a meal" not in g.wild_options(F)
    g.wild_do(F, "eat a meal")
    assert "the food was gone" in said(g) and g.pack["meal"] == 4
    at(g, M, FAR)
    g.inv.move("meal", 2, "home", M)
    g.h[F]["food"] = 30
    assert "eat a meal" in g.wild_options(F)
    g.wild_do(F, "eat a meal")
    assert g.inv.count("meal", M) == 1 and g.h[F]["food"] > 60
    at(g, F, "camp")
    g.h[F]["food"] = 30
    g.wild_options(F)
    assert g.inv.count("meal", F) == 2 and g.inv.count("meal", "home") == 0
    g.wild_do(F, "eat a meal")
    assert g.inv.count("meal", F) == 1  # took the kit along, ate from it
    # a camp is made from what the hero carries
    g.pack = dict(wood=9, stone=9)
    at(g, F, FAR)
    at(g, M, "camp")
    g.h[F]["energy"] = 20
    assert "make camp here" not in g.wild_options(F)
    g.inv.hand(F, wood=2, stone=1)
    assert "make camp here" in g.wild_options(F)
    g.wild_do(F, "make camp here")
    assert g.fire(FAR) and g.inv.packs[F] == {} and g.pack == dict(wood=9, stone=9)
    # the village's work is paid from the stores first, then from the packs; what is made at home goes to its storage place
    g.pack = dict(wood=4)
    g.inv.hand(M, wood=2)
    at(g, F, "camp")
    at(g, M, FAR)
    assert g.afford(dict(wood=6)) and g.pay(dict(wood=6)) and dict(g.pack) == {}
    g.pack = dict(wood=4)
    at(g, F, "camp")
    g.wild_do(F, "make planks")
    assert g.inv.count("planks", "home") >= 3 and g.inv.count("planks", F) == 0


def old():
    """A world saved when there was one shared pack: everything is at home in its place, and each hero has their kit."""
    root = Path(tempfile.mkdtemp())
    g, _ = make(root)
    g.keep_journal()
    f = root / "journal.json"
    j = json.loads(f.read_text())
    w = j["world"]
    assert set(w["packs"]) == set(HEROES) and "stores" in w and w["pack"] == {}
    del w["packs"], w["stores"]
    w["pack"] = dict(meal=7, wood=20, ore=5, berries=2, gold=3, planks=0)
    f.write_text(json.dumps(j))
    g, _ = make(root)
    assert (
        g.pack == dict(meal=7, wood=20, ore=5, berries=2)
        and g.inv.packs[F] == dict(meal=3, berries=2, wood=2)
        and g.inv.packs[M] == dict(meal=3, wood=2)
        and g.inv.kept["larder"] == dict(meal=1)
    )
    assert g.inv.kept["woodpile"] == dict(wood=16) and g.inv.kept["metal rack"] == dict(ore=5)
    g.keep_journal()
    g2, _ = make(root)
    assert g2.inv.packs == g.inv.packs and g2.inv.kept == g.inv.kept
    w = json.loads(f.read_text())["world"]
    assert w["pack"] == dict(g.pack)  # the sum is still written, for the code before this


def things():
    """What is kept one by one. The four operations; then a game whose tools, shelf, furniture and blanket all lie in that one store,
    are saved in the shape they always had, and come back from it."""
    T = Things()
    bow = dict(kind="bow", left=3)
    assert set(T.at) == set(KEPT_ONE) - {CHEST} and T.add(RACK, bow) is bow and T.count("bow") == T.count() == 1
    assert T.count("bow", SHELF) == 0 and T.find("bow") is bow and T.find("bow", SHELF) is None
    assert (
        T.add(BEDDING, dict(kind="wool blanket")) and T.add(BEDDING, dict(kind="wool blanket")) is None
    )  # one blanket
    T.fill(SHELF, {"feather": 2, "bun": 1, "nonsense": "x"})
    assert T.kinds(SHELF) == {"feather": 2, "bun": 1} and T.count("feather") == 2
    chest = (F, CHEST)
    for k in ("armchair", "rug", "cactus"):
        T.add(chest, dict(kind=k))
    assert (
        T.move("armchair", chest, (F, "a"))
        and T.move("rug", chest, (F, "b"))
        and T.placed(F) == dict(a="armchair", b="rug")
    )
    assert (
        T.move("cactus", chest, (F, "a")) is None and T.count("cactus", chest) == 1
    )  # full, and nowhere named for the old one
    assert T.move("cactus", chest, (F, "a"), chest) and list(T.placed(F).items()) == [("a", "cactus"), ("b", "rug")]
    assert T.kinds(chest) == dict(armchair=1) and T.placed(M) == {} and T.count() == 8
    assert T.move("cactus", (F, "a"), (F, "c")) and list(T.placed(F)) == [
        "b",
        "c",
    ]  # an emptied place is gone, a new one is last
    assert (
        T.move("rug", (F, "b"), (F, "c"), chest)
        and T.placed(F) == dict(c="rug")
        and T.kinds(chest) == dict(armchair=1, cactus=1)
    )
    assert (
        T.move("nothing", chest, (F, "z")) is None and T.take(RACK, "sword") is None and T.count() == 8
    )  # nothing changed
    assert (
        T.take(RACK, bow) is bow
        and T.take(RACK) is None
        and RACK in T.at
        and T.take(chest)
        and T.take(chest)
        and chest not in T.at
    )

    root = Path(tempfile.mkdtemp())
    g, _ = make(root, village=("workbench", f"{F}'s cottage"))
    assert g.tools == [] and g.shelf == {} and g.blanket is None and g.homes[F]["put"] == {}
    axe = g.new_thing("stone axe", (0, 0), F)
    axe["of"] = axe["left"] = 2
    pick = dict(g.new_thing("stone pick", (0, 0), M), of=9, left=9)
    assert g.things.add(RACK, axe) and g.things.add(RACK, pick) and g.tools == [axe, pick] and g.tool("axe") is axe
    g.wear(F, "axe")
    g.wear(F, "axe")
    assert (
        g.tools == [pick] and "broke" in g.feed[-1]["text"] and g.things.count("stone axe") == 0
    )  # it wore out: off the rack
    for k in ("blue feather", "blue feather", "old coin"):
        g.things.add(SHELF, dict(kind=k))
    assert g.shelf == {"blue feather": 2, "old coin": 1}
    assert g.things.add(BEDDING, g.new_thing("wool blanket", (0, 0), M)) and g.blanket["kind"] == "wool blanket"
    for item in ("piece:armchair", "piece:cactus"):
        assert g.enter(f"buy:{F}:{item}", "buy", {}, item=item, who=F, by=F, c235=[])
    assert (
        {"armchair", "cactus"} <= set(g.chest_of(F))
        and g.things.count("armchair", (F, CHEST)) == 1
        and not g.chest_of(M)
    )
    a, c = (
        g.free_slots(F, "armchair")[0],
        next(s for s in g.free_slots(F, "cactus") if s != g.free_slots(F, "armchair")[0]),
    )
    assert (
        g.arrange(F, "put", "armchair", a)
        and g.arrange(F, "put", "cactus", c)
        and g.homes[F]["put"] == {a: "armchair", c: "cactus"}
    )
    assert (
        "armchair" not in g.chest_of(F) and g.things.count("armchair", (F, a)) == 1 and g.things.count("armchair") == 1
    )
    assert not g.arrange(F, "put", "throne of ice", a) and not g.arrange(
        M, "put", "armchair", a
    )  # not theirs: nothing moves
    i = g.inventory()
    assert (
        i["furniture"] == {F: dict(placed={a: "armchair", c: "cactus"}, chest=g.chest_of(F), keeps=[])}
        and i["blanket"] is True
    )
    assert i["shelf"] == g.shelf and [t["kind"] for t in i["tools"]] == ["stone pick"]

    g.keep_journal()
    j = json.loads((root / "journal.json").read_text())
    w = j[
        "world"
    ]  # the shape of the save is what it was before the things had one store: an older game reads it, and this reads older
    assert j["shelf"] == {"blue feather": 2, "old coin": 1} and [t["kind"] for t in w["tools"]] == ["stone pick"]
    assert w["homes"][F]["put"] == {a: "armchair", c: "cactus"} and w["farm"]["blanket"]["kind"] == "wool blanket"
    g2, _ = make(root)
    assert json.dumps(g2.tools) == json.dumps(g.tools) and g2.shelf == g.shelf and g2.blanket == g.blanket
    assert (
        g2.homes[F]["put"] == g.homes[F]["put"]
        and list(g2.homes[F]["put"]) == [a, c]
        and g2.chest_of(F) == g.chest_of(F)
    )
    assert json.dumps(g2.wild_saved(), sort_keys=True) == json.dumps(g.wild_saved(), sort_keys=True)
    print("  kept one by one:", {str(p): len(l) for p, l in g2.things.at.items()})


def page():
    """The page is told who carries what and what lies where; with the storehouse the storage places hold twice as much."""
    g, _ = make()
    g.pack = dict(wood=5)
    g.inv.hand(F, meal=2)
    s = json.loads(json.dumps(g.state()))
    assert (
        s["packs"] == {F: dict(meal=2), M: {}}
        and s["stores"] == dict(woodpile=dict(wood=5))
        and s["pack"] == dict(meal=2, wood=5)
        and s["village"]["limit"] == 12
        and s["village"]["cap"] == 24
    )
    g, _ = make(village=("workbench", "storehouse"))
    assert g.cap() == 48 and g.limit() == 12 and "stores at home hold twice as much" in craft.VILLAGE["storehouse"][3]
    js = dense_page("game.js")  # dense: the layout is not what is tested
    assert "S.packs" in js and "S.stores" in js


T = {"list": listing, "ops": ops, "packs": packs, "old": old, "things": things, "page": page}
for n in sys.argv[1:] or T:
    T[n]()
    print(n, "ok", flush=True)
