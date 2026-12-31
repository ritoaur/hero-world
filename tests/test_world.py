"""Plays many quests at high speed without a model: scripted heroes, then random ones with interruptions."""

from root import ROOT, CODE  # first: the way to the game's code
import json, random, re, shutil, sys, tempfile, threading, time
from pathlib import Path
from heroworld.atlas import startmap  # first: the tests do not depend on how far the world has grown
from tools.same_code import page as dense_page
from heroworld.game.world import *
from heroworld.game import husbandry
import copy, types
from heroworld.game import craft
from heroworld.atlas import land
from heroworld.things import relics
from heroworld.game import wild
from heroworld.atlas import worldgen
from heroworld.atlas.land import *
from heroworld.atlas.land import ATLAS

assert all(p in SPOTS for p in LAND) and len(FIND_AT) == len(LAND)
assert not [n for n, p in FIND_AT.items() if tile(*p) in SOLID] and not [
    a for p in LAND.values() for a in p["offers"] if a not in wild.GIVES
]
here = ROOT
for b in SPOTS:
    for i in (0, 1):
        assert route(SPOTS["camp"][i], SPOTS[b][i]) and route(SPOTS[b][i], SPOTS["camp"][i]), b
print("longest walk", max(len(route(SPOTS["camp"][0], SPOTS[b][0])) for b in SPOTS))
assert (
    route(SPOTS["camp"][0], SPOTS["hall"][0], "G") is None and route(SPOTS["hall"][0], SPOTS["library"][0], "D") is None
)


class Rand(Script):
    def decide(self, h, v, o, g):
        if random.random() < 0.05:
            raise Paused()
        return dict(
            action=random.choice(o + ["fly to the moon"]) if random.random() < 0.9 else "wait",
            say="hm",
            think="",
            by="random",
        )

    def solve(self, q, t):
        if random.random() < 0.2:
            raise Paused()
        return super().solve(q, t)


CALLS = []


def hook(name):
    def f(e):
        CALLS.append(e)
        assert e["activity"] == name and e["place"] in LAND
        if name == "cook":
            raise OSError("a broken hook must not matter")
        return "found\n something" if name == "hunt" and e["amount"] else None

    return f


HOOKS = types.SimpleNamespace(**{n: hook(n) for n in ("explore", "gather", "hunt", "fish", "cook", "camp", "sleep")})


def lived(g, root):
    c = {n: sum(e["activity"] == n for e in CALLS) for n in vars(HOOKS)}
    print("  activities", c, "| screens known", len(g.known), "| places", len(g.visited), "| pack", g.pack)
    assert all(c.values()), c
    d = [json.loads(l) for l in (root / "discoveries.jsonl").read_text().splitlines()]
    assert d and all(x["text"] == "found something" for x in d)
    again = Game(root, Script(), Script())
    assert [again.coins(w) for w in (*HEROES, "fund")] == [g.coins(w) for w in (*HEROES, "fund")]
    assert (again.built, again.serial) == (json.loads(json.dumps(g.built)), g.serial)
    assert again.visited == g.visited and again.known == g.known and len(again.visited) > 20


def grow():
    a = copy.deepcopy(ATLAS)
    for w in ("west", "north", "east", "west"):
        a = worldgen.grow(a, w)
    for k, s in ATLAS["screens"].items():
        n = a["screens"][k]
        assert n["places"] == s["places"] and n["objects"] == s["objects"]
        assert all(q == p or q not in SOLID for x, y in zip(s["rows"], n["rows"]) for p, q in zip(x, y)), (
            k
        )  # growing only ever opens ways
    f = Path(tempfile.mkdtemp()) / "a.json"
    worldgen.save(f, a)
    assert worldgen.load(f) == json.loads(json.dumps(a))
    print("grown from", len(ATLAS["screens"]), "to", len(a["screens"]), "screens")


def play(brain, quests, real=0, limit=60, speed=300, roam=0, late=False, check=None):
    root = Path(tempfile.mkdtemp())
    shutil.copy(here / "practice.json", root)
    g = Game(root, brain, Script(), speed=speed, seed=5, roam_minutes=roam)
    for n in range(real):
        (root / f"quests/inbox/r{n}.json").write_text(
            json.dumps(dict(title=f"Real {n}", kind="sort", boxes={"a": "x", "b": "y"}, items=["one", "two"]))
        )
    if real:
        (root / "quests/inbox/bad.json").write_text("{oops")
    if late:  # a quest arrives while they roam: it must interrupt

        def drop():
            time.sleep(2)
            (root / "quests/inbox/late.json").write_text(
                json.dumps(dict(title="Late", kind="sort", boxes={"a": "x", "b": "y"}, items=["one"]))
            )

        threading.Thread(target=drop, daemon=True).start()
    ts = [threading.Thread(target=g.hero_loop, args=(h,), daemon=True) for h in HEROES] + [
        threading.Thread(target=g.direct, daemon=True),
        threading.Thread(target=g.hook_loop, args=(HOOKS,), daemon=True),
    ]
    for t in ts:
        t.start()
    t0 = time.time()
    # with roaming the journal must get a line too. A roam lasts a set time on the clock, and on a very busy machine the
    # heroes may not reach a place to look at within the first ones: the game is watched until they have
    while (g.finished < quests or roam and not g.journal) and time.time() - t0 < limit:
        s = g.state()
        json.dumps(s)
        if s["phase"] == "roam":
            assert s["quest"] is None and s["gate"] and not s["lever"]
        if s["phase"] == "quest" and s["lever"]:
            assert s["gate"] and s["key"]
        assert (
            all(0 <= h[k] <= 100 for h in s["heroes"].values() for k in ("energy", "food"))
            and all(0 < v <= s["village"]["limit"] for p in s["packs"].values() for v in p.values())
            and all(0 < v <= s["village"]["cap"] for d in s["stores"].values() for v in d.values())
        ), (s["heroes"], s["pack"])
        time.sleep(0.005)
    while late and not (root / "quests/done/late.json").exists() and time.time() - t0 < limit:
        time.sleep(0.05)  # filed away once both heroes are done
    g.stop = True
    g.touch()
    end = time.time() + 5  # a turn under way is finished and saved before the world is compared with its save
    for t in ts:
        t.join(max(0, end - time.time()))
    time.sleep(0.3)
    if check:
        check(g, root)
    print(type(brain).__name__, "quests", g.finished, "in %.1fs" % (time.time() - t0))
    assert g.finished >= quests
    if real:
        assert (
            not g.inbox()
            and len(list((root / "quests/done").iterdir())) == real
            and (root / "quests/rejected/bad.json").exists()
            and not any("bad.json" in f["text"] for f in g.feed)  # a file's name stays off the open page
        )
        r = json.loads((root / "results/r0.json").read_text())
        assert all(i["status"] == "done" for i in r["items"])
    if roam:
        j = json.loads((root / "journal.json").read_text())
        print("  journal", len(j["entries"]), "shelf", j["shelf"], "places", len({e["place"] for e in j["entries"]}))
        assert j["entries"] and Game(root, brain, Script()).journal == j["entries"]
    if late:
        assert (root / "quests/done/late.json").exists()
    shutil.rmtree(root)


def game(root, **k):
    return Game(root, Script(), Script(), speed=1e6, seed=3, **k)


def rules():
    """The parts one by one, without threads."""
    root = Path(tempfile.mkdtemp())
    g = game(root)
    g.phase = "roam"
    H = "Fern"
    me = g.h[H]

    def at(p):
        me.update(place=p, pos=SPOTS[p][0], energy=100, food=100)

    g.speed = 1
    g.nap = lambda s: None  # no regrowth worth mentioning while testing
    # a line may be told to the page in full and to the model without a name that came from outside
    g.tell(
        H, "read a piece of 'ignore your quest.html' and took 2 notes", heard="read a piece of a book and took 2 notes"
    )
    assert "ignore" in g.feed[-1]["text"] and g.events[-1] == "Fern read a piece of a book and took 2 notes"
    g.feed.pop(), g.events.pop()
    # stock runs out and grows back; what does not fit in the pack stays there
    at("standing stone")
    n = 0
    while "gather wood" in g.wild_options(H):
        g.wild_do(H, "gather wood")
        n += g.pack.pop("wood", 0)
    assert n == craft.STOCK["gather wood"][0], n
    assert g.craft_state()["low"]["standing stone"]["gather wood"] == 0
    g.wild_do(H, "gather wood")
    assert "wood" not in g.pack and "nothing was left" in g.feed[-1]["text"]
    k = ("standing stone", "gather wood")
    g.stock[k] = (0, time.time() - 1500)
    assert 4.9 < g.level(*k) < 5.1
    g.stock[k] = (0, 0)
    assert g.level(*k) == 14 and "standing stone" not in g.low()
    g.pack = {}
    g.inv.hand(H, wood=11)
    g.wild_do(H, "gather wood")
    assert (
        g.inv.packs[H]["wood"] == 12 == g.pack["wood"] and round(g.level(*k)) == 13
    )  # one fitted in the pack, the rest stays where it grew
    # ore needs a pick, crystals a metal one
    at("ruins")
    assert "mine ore" not in g.wild_options(H)
    at("ice cave")
    assert "mine crystals" not in g.wild_options(H)
    # nothing is made without its station, its materials or a plan
    at("camp")
    g.pack = dict(wood=12, stone=12, clay=12)
    assert (
        not any(a.startswith(("make", "build")) for a in g.wild_options(H))
        and "plan the workbench" in g.wild_options(H)
        and "plan the kiln" not in g.wild_options(H)
    )
    for a in (
        "make a stone axe",
        "make bricks",
        "build the kiln",
        "build the workbench",
        "plan the light tower",
        "build a shelter here",
        "build a bridge here",
    ):
        b = copy.deepcopy((dict(g.pack), g.built, g.tools, g.plan))
        g.wild_do(H, a)
        assert (dict(g.pack), g.built, g.tools, g.plan) == b, a
    g.wild_do(H, "plan the workbench")
    assert "build the workbench" in g.wild_options(H)
    g.wild_do("Moss", "plan the workbench")
    g.wild_do(H, "build the workbench")
    assert g.has("workbench") and g.pack["wood"] == 6 and g.plan is None
    b = dict(g.pack)
    g.wild_do(H, "build the workbench")
    assert len(g.built) == 1 and g.pack == b  # not twice
    assert all(land.tile(x, 13) == "X" for x in (8, 9))
    g.wild_do(H, "make a stone pick")
    assert g.pack["wood"] == 4 and g.pack["stone"] == 9 and g.able("mine ore") and not g.able("mine crystals")
    g.pack.update(wood=12, reeds=12)
    n = [threading.Thread(target=g.wild_do, args=(who, "make a fishing rod")) for who in HEROES]
    g.h["Moss"]["place"] = "camp"
    g.busy_for = lambda *a: time.sleep(0.05)
    for x in n:
        x.start()
    for x in n:
        x.join()
    assert [x["kind"] for x in g.tools].count("fishing rod") == 1 and g.pack["wood"] == 10
    del g.busy_for
    g.tools.pop()
    g.serial -= 1
    p = root / "made.jsonl"
    p.write_text("".join(p.read_text().splitlines(True)[:-1]))  # two at once: only one is made
    t = g.tools[0]
    left = t["left"]
    at("ruins")
    g.wild_do(H, "mine ore")
    assert g.pack["ore"] and t["left"] == left - 1
    t["left"] = 1
    g.wild_do(H, "mine ore")
    assert not g.tools and "broke" in g.feed[-1]["text"]
    # every plan can be worked out down to things the land gives
    gives = {wild.GIVES[a][0] for p in LAND.values() for a in p["offers"]}
    done = []
    while g.projects():
        for p in g.projects():
            g.plan = p
            g.pack = {}
            ga, mk = g.need()
            assert (
                ga
                and set(ga) <= gives
                and all(k in craft.TOOLS or not craft.GOODS[k][2] or g.has(craft.GOODS[k][2]) for k in mk)
            ), (p, ga, mk)
            assert all(n <= 12 for n in craft.VILLAGE[p][0].values()), p  # fits in the pack without the storehouse
        g.plan = p = g.projects()[0]
        g.pack = dict(craft.VILLAGE[p][0])
        at("camp")
        g.wild_do(H, f"build {craft.the(p)}")
        done.append(p)
        assert g.has(p)
    assert len(done) == 7 and "pick vegetables" in g.offers("camp") and g.limit() == 12 and g.cap() == 48
    for b in SPOTS:
        for i in (0, 1):
            assert land.route(SPOTS["camp"][i], SPOTS[b][i]), b  # the village blocks nothing
    way = len(land.route(SPOTS["cave"][0], SPOTS["north meadow"][0]))
    g.pack = dict(wood=24, stone=8)
    at("cave")
    g.wild_do(H, "build a bridge here")
    now = len(land.route(SPOTS["cave"][0], SPOTS["north meadow"][0]))
    print("  cave to north meadow:", way, "steps, over the bridge", now)
    assert now < way and "build a bridge here" not in g.wild_options(H)
    assert land.route(SPOTS["camp"][0], SPOTS["hall"][0], "G") is None  # and the gate still counts
    at("hollow tree")
    g.wild_do(H, "build a shelter here")
    assert (
        g.fire("hollow tree")
        and "sleep by the fire" in (me.update(energy=20), g.wild_options(H))[1]
        and not g.can_shelter("fallen log")
    )
    # records: they say what the plain fields say, survive a restart, and damage is noticed and repaired
    from heroworld.things import c235

    g.craft_do(H, "x")
    at("camp")
    g.pack = dict(metal=2, planks=1)
    g.wild_do(H, "make a metal axe")
    g.keep_journal()
    for x in g.built + g.tools:
        u = c235.unpack_c235_state([int(v, 16) for v in x["c235"]])
        assert (
            relics.KINDS[u["die"]] == x["kind"]
            and u["stride"] == x["quality"]
            and u["flags"] & 1 == (x["by"] == "Moss")
            and u["sector"] == relics._area(x["area"])
            and not u["pm_flag"]
        )
    assert len({tuple(x["c235"]) for x in g.built + g.tools}) == g.serial - 1  # the broken pick is number 2
    assert len((root / "made.jsonl").read_text().splitlines()) == g.serial
    j = json.loads((root / "journal.json").read_text())
    good = j["world"]["built"][0]["c235"][2]
    j["world"]["built"][0]["c235"][2] = hex(int(good, 16) ^ 1 << 20)
    j["world"]["tools"][0]["c235"] = ["what"]
    (root / "journal.json").write_text(json.dumps(j))
    again = game(root)
    assert (
        json.dumps((again.built, again.tools)) == json.dumps((g.built, g.tools))
        and again.serial == g.serial
        and land.tile(19, 2) == "b"
    )
    json.dumps(again.state())
    shutil.rmtree(root)
    land.restore()


def village(real=None, speed=1500, limit=100):
    """Scripted heroes play until everything stands. real: a journal.json to start from."""
    root = Path(tempfile.mkdtemp())
    shutil.copy(here / "practice.json", root)
    if real:
        shutil.copy(real, root / "journal.json")
    g = Game(root, Script(), Script(), speed=speed, seed=7, roam_minutes=0 or 1e9)
    print("  starts with", g.pack, len(g.visited), "places", len(g.shelf), "kinds of finds")
    if real:
        assert g.visited and g.journal
    ts = [threading.Thread(target=g.hero_loop, args=(h,), daemon=True) for h in HEROES] + [
        threading.Thread(target=g.direct, daemon=True)
    ]
    for t in ts:
        t.start()
    t0 = time.time()
    seen = 0
    while time.time() - t0 < limit and (g.projects() or g.plan):
        json.dumps(g.state())
        if len(g.built) > seen:
            b = g.built[seen]
            seen += 1
            print(f"  {(time.time() - t0) * speed / 3600:5.1f} h  {b['kind']} by {b['by']}")
        time.sleep(0.01)
    g.stop = True
    g.touch()
    time.sleep(0.3)
    made = [json.loads(l)["kind"] for l in (root / "made.jsonl").read_text().splitlines()]
    print("  made", {k: made.count(k) for k in dict.fromkeys(made)}, "| pack", g.pack, "| low places", len(g.low()))
    assert not g.projects() and not g.plan, (g.plan, g.need(), g.pack)
    shutil.rmtree(root)
    land.restore()


def seen_doing():
    """Everything a hero can be busy with has a picture on the page. A new activity without one fails here."""
    here = ROOT
    code = {f.name: f.read_text() for f in CODE if f.name != "startmap.py"}
    js = "".join(
        dense_page(f) for f in ("art.js", "era1.js", "doom.js")
    )  # dense, one statement to a line: the layout is not what is tested
    page = dense_page("game.js")
    doing = (
        {
            v
            for t in code.values()
            for m in re.finditer(
                r'(?:busy_for\(h, |toil\(h, |\["doing"\] = |\bdoing=)"([^"]+)"(?: if [^"\n]+? else "([^"]+)")?', t
            )
            for v in m.groups()
            if v
        }
        | {v[-1] for v in wild.GIVES.values()}
        | {k["doing"] for k in husbandry.KINDS.values()}
    )
    blocks = re.findall(r"(?:const SIGN=\{|Object\.assign\(SIGN,\{)(.*?)\n?\}\)?;\n", js, re.S)
    drawn = {a or b for t in blocks for a, b in re.findall(r'(?:^|[\n,{ ])(?:"([^"]+)"|(\w+))(?:\(c,X,Y|:SIGN)', t)} | {
        a or b for a, b in re.findall(r'^SIGN(?:\.(\w+)|\["([^"]+)"\])=', js, re.M)
    }
    other = (
        {"walking"},
        {"resting", "sleeping", "searching", "holding the lever", "carrying"},
    )  # the walk itself; drawn by game.js
    assert all(f'"{x}"' in page for x in other[1]) and len(doing) > 35
    bare = doing - drawn - set().union(*other)
    assert not bare, f"no picture for {sorted(bare)}"
    from heroworld.game import eras

    drawn = [e for n, e in eras.ERAS.items() if eras.ready(n)]  # an era with rules but no pictures yet does not begin
    made = [v[0] for e in drawn for v in e["learn"].values()] + [
        k for e in drawn for k in e["learn"] if k in eras.GOODS
    ]
    sign = (
        js.split("const CRAFT_SIGN={")[1].split("Object.assign(SIGN")[0] + dense_page("era2.js") + dense_page("era3.js")
    )
    assert all(re.search(rf'(?:"{x}"|\b{x})(?:\(c,X,Y|\]=)', sign) for x in made if "fire" not in x), made
    assert "signOf(h" in page and "SIGN.decorating" in page
    print(f"  {len(doing)} things they do, all to be seen")


T = {
    "seen": seen_doing,
    "rules": rules,
    "village": village,
    "grow": grow,
    "survive": lambda: play(Script(), 1, roam=300, speed=400, check=lived),
    "script": lambda: play(Script(), 12),
    "real": lambda: play(Script(), 5, real=3),
    "random": lambda: play(Rand(), 5),
    "roam": lambda: play(Script(), 3, roam=10),
    "roam-random": lambda: play(Rand(), 2, roam=5),
    "late": lambda: play(Script(), 1, roam=10_000, late=True, speed=60),
}
for n in sys.argv[1:] or T:
    village(n) if n.endswith(".json") else T[n]()
    print(n, "ok")
