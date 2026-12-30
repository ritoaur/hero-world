"""Coins and the market stall. No model.   python3 tests/test_purse.py [group ...]"""

from root import ROOT  # first: the way to the game's code
import json, shutil, sqlite3, sys, tempfile, threading, time
from pathlib import Path
from heroworld.atlas import startmap  # first: the tests do not depend on how far the world has grown
from heroworld.things import c235
from heroworld.game import craft
from heroworld.game import invent
from heroworld.atlas import land
from heroworld.game import purse
from heroworld.things import relics
from heroworld.game import shops
from heroworld.atlas.land import SPOTS
from heroworld.game.homes import HOME
from heroworld.game.purse import SAVE, SAVE_ALL, SELL, SHOP, OWN, VILLAGE, PAY
from heroworld.game.world import Game, Script, HEROES

F, M = HEROES


class Clock:
    """time, with a day that can be moved."""

    off = 0

    def __getattr__(self, k):
        return getattr(time, k)

    def time(self):
        return time.time() + self.off


clock = purse.time = shops.time = Clock()


def make(root=None, brain=None, **k):
    root = root or Path(tempfile.mkdtemp())
    g = Game(root, brain or Script(), Script(), speed=1, seed=k.pop("seed", 3), **k)
    g.phase = "roam"
    g.nap = lambda s: None
    for h in HEROES:
        g.h[h].update(place="camp", pos=SPOTS["camp"][HEROES.index(h)], energy=100, food=100)
    return g, root


def rich(g, n=5000):
    g.enter(f"boss:test{len(g.lines)}", "boss", {F: n, M: n, "fund": n})


def bal(g):
    return [g.coins(w) for w in (F, M, "fund")]


def lists():
    assert (
        relics.KINDS[21] == "bought"
        and relics.GOODS == list(SHOP)
        and all(p > 0 and len(set(w)) == len(w) for p, w, *_ in SHOP.values())
    )
    names = [purse.name(f"{k}:{w}") for k in SHOP for w in SHOP[k][1]]
    assert len(set(names)) == len(names) == 105
    assert not any(n.endswith(" for the village") for n in names)


def pay():
    g, root = make()
    assert bal(g) == [0, 0, 0]
    assert g.paid("boss", "x:1") == 40 and bal(g) == [13, 13, 14] and g.paid("boss", "x:1") == 0 and sum(bal(g)) == 40
    for i in range(12):
        g.paid("desk", i)
    assert sum(bal(g)) == 40 + 8 * 5
    for i in range(9):
        g.paid("news", i)
        g.paid("invent", i)
    assert sum(bal(g)) == 80 + 100 + 15
    b = bal(g)
    g.keep_journal()
    g2, _ = make(root)
    assert (
        bal(g2) == b and g2.paid("desk", 3) == 0 and g2.paid("desk", 99) == 0 and bal(g2) == b
    )  # restart: neither twice nor over the cap
    clock.off = 86400
    assert g2.paid("desk", 3) == 0 and g2.paid("desk", 99) == 5
    clock.off = 0  # next day: new work pays, old work does not
    with open(root / "coins.jsonl", "a") as f:
        f.write('{"id": "bad", "kind": "boss", "t": 1, "coins": {"Eve": 99}}\n{"id": "torn')
    b = bal(g2)
    g3, _ = make(root)
    assert bal(g3) == b
    g3.paid("boss", "y:1")
    g4, _ = make(root)
    assert bal(g4) == bal(g3) != b  # damaged lines cost nothing, a torn end harms no later line
    c, _ = make(coins={"pay": {"boss": 90, "desk": -4, "news": "x"}, "price": {"hat": 7}})
    assert (
        c.pay_of["boss"][0] == 90
        and c.pay_of["desk"][0] == 5
        and c.pay_of["news"][0] == 25
        and c.price("hat:top hat") == 7
    )
    o, r = make()
    (r / "journal.json").write_text(json.dumps({"entries": []}))
    o, _ = make(r)
    assert bal(o) == [0, 0, 0]


def desk():
    class D:
        db = sqlite3.connect(":memory:", check_same_thread=False)
        db.row_factory = sqlite3.Row

        def q(self, s, *a):
            assert not g.cond._is_owned()
            return self.db.execute(s, a).fetchall()

    d = D()
    d.db.execute("create table items(id integer primary key, kind, body, done real)")
    g, _ = make()
    n = time.time()
    for k, b, t in (
        ("research", '{"q":1}', n - 9e5),
        ("research", '{"q":1}', n + 1),
        ("research", "{}", n + 1),
        ("task", '{"q":1}', n + 1),
        ("research", '{"q":1}', None),
    ):
        d.db.execute("insert into items(kind,body,done) values(?,?,?)", (k, b, t))
    g.desk = d
    g.pay_desk()
    g.desk_seen = 0
    g.pay_desk()
    assert [x["id"] for x in g.lines if x["kind"] == "desk"] == [
        "desk:2"
    ]  # not old work, not the heroes' own reports, not twice
    d.db.execute("drop table items")
    g.desk_seen = 0
    g.pay_desk()


def shop():
    g, root = make()
    assert SAVE in g.wild_options(F) and SAVE_ALL in g.wild_options(F) and SAVE_ALL not in g.wild_options(M)
    for _ in range(60):
        o = g.on_offer(F)
        assert (
            len(set(o)) == 3
            and len({i.split(":")[0] for i in o}) == 3
            and not any(i.startswith("fitting") for i in o)
            and all(i.split(":")[0] in VILLAGE for i in g.on_offer("fund"))
        )
    g.wild_do(F, SAVE)
    w = g.goals[F]
    assert w and SAVE not in g.wild_options(F) and not any(o.startswith("buy") for o in g.wild_options(F))
    buy = f"buy the {purse.name(w)}"
    b = bal(g)
    g.wild_do(F, buy)
    assert bal(g) == b and not g.owns(w)  # no money, no thing
    g.enter("boss:t", "boss", {F: g.price(w)})
    assert buy in g.wild_options(F) and "camp" in g.purse_goals(F)
    g.h[F]["place"] = "ruins"
    g.wild_do(F, buy)
    assert not g.owns(w)
    g.h[F]["place"] = "camp"
    g.wild_do(F, buy)
    assert g.coins(F) == 0 and g.owns(w, F) and g.goals[F] is None
    g.wild_do(F, buy)
    assert g.coins(F) == 0
    rich(g)
    g.wild_do(F, SAVE_ALL)
    v = g.goals["fund"]
    g.keep_journal()
    g2, _ = make(root)
    assert g2.goals == g.goals and g2.owns(w, F) and bal(g2) == bal(g)
    g2.wild_do(M, f"buy the {purse.name(v)} for the village")
    assert g2.owns(v, "fund") and g2.chooser == F and SAVE_ALL in g2.wild_options(F)
    both = [h for h in HEROES for _ in range(60)]  # buy everything there is
    for i, h in enumerate(both * 8):  # with new shelves all the time, for a good year
        if i % 2 == 0:
            clock.off += 86400
        for a in (SAVE, SAVE_ALL):
            if a in g2.wild_options(h):
                g2.wild_do(h, a)
        for a in [o for o in g2.wild_options(h) if o.startswith("buy the ")]:
            g2.wild_do(h, a)
        if min(bal(g2)) < 700:
            rich(g2)
        assert min(bal(g2)) >= 0
    n = lambda who: sorted(x["item"] for x in g2.lines if x["kind"] == "buy" and x["who"] == who)
    own = sorted(f"{k}:{w}" for k in OWN if k != "fitting" for w in OWN[k][1])
    assert n(F) == n(M) == own, (n(F), own)
    assert set(n("fund")) == {
        f"{k}:{w}" for k in VILLAGE for w in VILLAGE[k][1] if k != "seeds"
    } and SAVE not in g2.wild_options(F)
    clock.off = 0
    for x in g2.lines:
        if x["kind"] == "buy":
            assert c235.unpack(x["c235"]) if hasattr(c235, "unpack") else len(x["c235"]) > 3
    s = json.dumps(g2.state())
    assert "boss:" not in s and "coins.jsonl" not in s
    bad = make(brain=type("B", (Script,), {"save_for": lambda *a: dict(what="a palace")})())[0]
    bad.wild_do(F, SAVE)
    assert bad.goals[F]  # nonsense from the model: a fair draw instead


def shelves():
    day = 86400
    g, root = make()
    rich(g)
    noon = (43200 - time.time()) % day
    clock.off = noon
    every = {f"{k}:{w}" for t in (OWN, HOME) for k in t for w in t[k][1]}
    [g.raise_it(F, k, (0, 0)) for k in craft.VILLAGE if k.endswith("cottage")]
    g.home_level = lambda h: 4
    assert (
        set(shops.MARKET) <= every
        and all(purse.real(i) for i in shops.MARKET)
        and [shops.season(f"2026-{m:02}-01") for m in (1, 3, 6, 11, 12)]
        == ["winter", "spring", "summer", "autumn", "winter"]
    )
    seen, came, days = set(), 0, []
    for i in range(365):
        clock.off = noon + i * day
        a = g.shelves()
        days.append(tuple(k for k, v in a.items() if v == "today"))
        seen |= set(a)
        came += any(v == "merchant" for v in a.values())
        assert len(days[-1]) == shops.TODAY + shops.HOME_TODAY and a == g.shelves()
        o = g.on_offer(F)
        assert (
            set(o) <= set(a)
            and len(o) == 3
            and any(a[x] != "core" for x in o)
            and ("merchant" not in a.values() or any(a[x] == "merchant" for x in o))
        )
    assert every - seen == {i for _, i in shops.REGULAR} and 70 < came < 140 and len(set(days)) > 300, (
        every - seen,
        came,
    )  # everything comes round within a year
    clock.off = noon
    a = g.shelves()
    it = next(i for i, v in a.items() if v == "today" and not i.startswith("fitting"))
    g.enter("buy:x", "buy", {F: -1, M: -1}, item=it, who=F, by=F, c235=[])
    g.enter("buy:y", "buy", {}, item=it, who=M, by=M, c235=[])
    assert g.shelves() == a and it not in g.for_sale(F)
    clock.off += day
    assert it not in g.shelves()  # buying does not reshuffle the day; both have it: gone tomorrow
    # what is saved for can still be bought when its shelf is long gone, also after a restart, and at the same price
    clock.off = noon
    mid = next(
        i
        for i in range(60)
        if any(
            v == "merchant" and not k.startswith("fitting")
            for k, v in (setattr(clock, "off", noon + i * day), g.shelves())[1].items()
        )
    )
    rare = next(k for k, v in g.shelves().items() if v == "merchant" and not k.startswith("fitting"))
    assert g.price(rare) == round(1.5 * purse.SHOP[rare.partition(":")[0]][0])
    g.goals[F] = rare
    p = g.price(rare)
    g.keep_journal()
    clock.off = (
        noon
        + next(i for i in range(mid + 1, 400) if (setattr(clock, "off", noon + i * day), rare not in g.shelves())[1])
        * day
    )
    g2, _ = make(root)
    assert g2.goals[F] == rare and rare not in g2.shelves()
    b = g2.coins(F)
    act = f"buy the {purse.name(rare)}"
    assert act in g2.wild_options(F)
    g2.wild_do(F, act)
    assert g2.owns(rare, F) and g2.coins(F) == b - p
    n = len(g2.buys())
    for at, i in shops.REGULAR:
        while len(g2.buys()) < at:
            assert i not in g2.shelves()
            g2.enter(f"buy:n{len(g2.buys())}", "buy", {}, item="seeds:bean", who="fund", by=F, c235=[])
        assert g2.shelves()[i] == "regular"
    said = lambda g: sum("market shelves today" in x["text"] for x in g.feed)
    clock.off += 40 * day
    g2.shop_look()
    g2.shop_look()
    assert said(g2) == 1
    g2.keep_journal()
    g3, _ = make(root)
    g3.shop_look()
    assert said(g3) == 0
    clock.off += day
    g3.shop_look()
    assert said(g3) == 1
    st = g3.purse_state()["shop"]
    assert st["size"] == 4 and st["next"] is None and all(x["shelf"] != "core" and x["price"] > 0 for x in st["goods"])
    clock.off = 0


def stock():
    """The village stands: they still make metal, glass and the rest, and get their metal pick back."""
    g, _ = make()
    at = lambda: [g.raise_it(F, k, (0, 0)) for k in craft.VILLAGE]
    g.busy_for = lambda *a: None
    at()
    assert not g.projects() and not g.plan
    g.pack = {}
    ga, mk = g.need()
    assert set(mk) >= {"planks", "bricks", "glass", "metal", "stone pick", "metal pick"} and set(ga) >= {
        "wood",
        "ore",
        "sand",
        "clay",
        "crystals",
    }, (ga, mk)
    g.pack = dict(wood=24, stone=2, reeds=24, sand=24, clay=23, ore=22, crystals=2, planks=1)
    done = []  # the live pack of 2026-12-23
    for _ in range(30):
        o = [a for a in g.wild_options(F) if a.startswith("make ")]
        if not o:
            break
        g.h[F].update(energy=100, food=100)
        g.pack["wood"] = 24
        g.wild_do(F, o[0])
        done.append(o[0])
    assert {"make glass", "make metal", "make bricks", "make planks", "make a metal pick"} <= set(done), done
    assert all(g.pack[k] >= n for k, n in craft.KEEP.items() if k not in ("crystals", "metal")) and g.able(
        "mine crystals"
    ), g.pack
    n = len(done)
    assert n < 24
    g.home_job = lambda: None
    g.pack.update(metal=4, planks=4, crystals=3)
    assert not [k for k in g.need()[1] if k in craft.GOODS]  # enough is enough
    x = [f for f, (_, ms) in invent.FORMS.items() if "glass" in ms]
    assert len(x) >= 5


def sell():
    """The merchant at the stall buys what is left over: goods above the reserve, and finds above two of a kind. Prices go by kind,
    by how rare a find is and by what it is made of; what is held for a reason stays."""
    from collections import Counter
    from heroworld.game import leftovers as L
    from heroworld.things import items

    # prices, apart from any land
    at = Counter(
        {"blue feather": 9, "brass hook": 4, "red thread": 3, "paper boat": 2, "gold button": 1, "silver bell": 1}
    )
    assert [L.rarity(f, at) for f in ("blue feather", "brass hook", "red thread", "paper boat", "gold button", "moon marble")] == [
        "common", "common", "uncommon", "uncommon", "rare", "lost",
    ]  # fmt: skip
    assert [L.sort(f) for f in ("gold button", "silver bell", "ship's bell", "ladybug tin", "blue feather", "Old Coin")] == [
        "precious", "precious", "metal", "metal", "plain", "metal",
    ]  # fmt: skip
    worth = {
        f: L.worth(f, at)
        for f in ("blue feather", "brass hook", "red thread", "gold button", "silver bell", "moon marble")
    }
    assert worth == {
        "blue feather": 2,
        "brass hook": 3,
        "red thread": 4,
        "gold button": 12,
        "silver bell": 12,
        "moon marble": 10,
    }, worth
    assert set(L.GOODS) == {v[0] for v in items.ITEMS.values()}  # every kind of goods has its price
    assert L.rarity("crow feather") in (
        "common",
        "uncommon",
        "rare",
    )  # the land as it is: something that can be found is not lost

    g, _ = make()
    g.pack = dict(wood=12, fish=11, stone=3, planks=9)
    g.shelf = {
        "moon marble": 43,
        "gold button": 4,
        "rune shard": 8,
        "Moss Troll trophy": 3,
        "paper boat": 2,
        "sun pebble": 1,
    }
    g.things.add((F, items.KEEPSAKES), dict(kind="moon marble"))  # what a hero took home is theirs
    assert g.spare_finds() == {"moon marble": 41, "gold button": 2}  # two of each stay; trophies and rune shards always
    assert g.surplus() == dict(wood=6, fish=5, planks=3) and "stone" not in g.surplus()
    s = g.leftovers()
    assert [(k, n, where) for k, n, _, where in s] == [
        ("moon marble", 41, "shelf"),
        ("wood", 6, "stores"),
        ("fish", 5, "stores"),
        ("planks", 3, "stores"),
        ("gold button", 2, "shelf"),
    ]  # fmt: skip  the biggest heaps first
    tenths = 41 * 10 + 6 * 3 + 5 * 3 + 3 * 8 + 2 * L.worth("gold button")
    assert g.leftovers_coins() == tenths // 10 >= 46
    assert "would pay" in g.purse_view(F) and str(tenths // 10) in g.purse_view(F)
    st = g.purse_state()["shop"]["leftovers"]
    assert st == dict(pieces=57, worth=tenths // 10, today=tenths // 10), st
    g.h[F]["place"] = "meadow" if "meadow" in land.LAND else next(p for p in land.LAND if p != "camp")
    assert SELL not in g.purse_options(F, g.h[F]["place"])  # the merchant is at the camp
    g.h[F]["place"] = "camp"
    assert SELL in g.wild_options(F)
    g.wild_do(F, SELL)
    assert sum(bal(g)) == tenths // 10 and g.feed[-1]["text"].startswith(
        "sold the leftovers to the merchant at the market stall: moon marble ×41, wood ×6"
    )
    assert g.feed[-1]["text"].endswith(f"and 2 other things, for {tenths // 10} coins"), g.feed[-1]["text"]
    assert g.shelf == {
        "moon marble": 2,
        "gold button": 2,
        "rune shard": 8,
        "Moss Troll trophy": 3,
        "paper boat": 2,
        "sun pebble": 1,
    }
    assert g.things.count("moon marble", (F, items.KEEPSAKES)) == 1
    assert dict(g.pack) == dict(wood=6, fish=6, stone=3, planks=6), dict(g.pack)
    assert not g.leftovers() and SELL not in g.wild_options(F) and "would pay" not in g.purse_view(F)
    n = len(g.lines)
    g.wild_do(F, SELL)  # asked all the same: nothing is sold and nothing is paid
    assert len(g.lines) == n and g.feed[-1]["kind"] == "fail"
    # for less than a handful of coins the merchant is not called over
    g.shelf = {"moon marble": 6}
    assert g.leftovers_coins() == 4 and SELL not in g.wild_options(F)
    g.shelf = {"moon marble": 7}
    assert g.leftovers_coins() == 5 and SELL in g.wild_options(F)
    # the merchant has only so many coins a day; the rest waits for tomorrow
    g.shelf = {"moon marble": 2000}
    left = PAY["sale"][1] - sum(bal(g))
    assert g.leftovers_coins() == left and g.purse_state()["shop"]["leftovers"]["worth"] == 1998
    g.wild_do(F, SELL)
    assert sum(bal(g)) == PAY["sale"][1] and g.shelf == {"moon marble": 2000 - left}  # a coin a piece
    assert SELL not in g.wild_options(F) and g.purse_state()["shop"]["leftovers"]["today"] == 0
    clock.off += 86400
    assert SELL in g.wild_options(F) and g.leftovers_coins() == PAY["sale"][1]
    clock.off -= 86400


def village():
    """The Desk's part "Village": the coins, the merchant, the fights and the age in one look, and nothing changes by looking."""
    from heroworld.game import village as V
    from heroworld.things import items

    g, root = make()
    v = V.village(g)
    assert [p["who"] for p in v["coins"]["purses"]] == [F, M, "The village"] and not v["coins"]["earned"]
    assert v["coins"]["last"] == [] and v["coins"]["spent"] == 0 and v["merchant"]["pieces"] == 0
    assert v["fights"] == dict(beaten=0, real=0, won=0, on=False, book=[], broken=[], rebuilt=0)
    assert (v["age"] is None) == (not g.era_on)
    # coins: earned by kind, spent, the book latest first
    rich(g, 100)
    g.pack = dict(wood=12, fish=11, stone=3, planks=9)
    g.shelf = {"moon marble": 43, "gold button": 4, "rune shard": 8, "Moss Troll trophy": 3, "paper boat": 2}
    m = V.village(g)["merchant"]
    assert (
        m["pieces"] == 57
        and m["kinds"] == 5
        and m["a_day"] == m["room"] == PAY["sale"][1]
        and m["sold"] == dict(times=0, coins=0)
    )
    assert m["heaps"][0] == dict(thing="moon marble", n=41, each=10, what="lost, plain", where="shelf")
    assert dict(thing="planks", n=3, each=8, what="good", where="stores") in m["heaps"]
    assert m["held"] == dict(trophies=3, marked=8, pairs=6)
    g.wild_do(F, SELL)
    g.wild_do(F, SAVE)
    it = g.goals[F]
    assert V.village(g)["coins"]["purses"][0]["goal"] == dict(name=purse.name(it), price=g.price(it))
    g.enter("desk:t", "desk", {F: max(0, g.price(it) - g.coins(F))})
    worth, extra = m["worth"], sum(g.lines[-1]["coins"].values())
    g.wild_do(F, f"buy the {purse.name(it)}")
    assert g.owns(it, F)
    c = V.village(g)["coins"]
    assert [e["why"] for e in c["earned"]][:1] == ["a boss beaten"] and c["earned"][0]["coins"] == 300
    assert dict(why="sold what could be spared", times=1, coins=worth, today=worth) in c["earned"]
    assert c["spent"] == g.price(it) and c["bought"] == 1 and [p["owns"] for p in c["purses"]] == [1, 0, 0]
    assert (
        c["last"][0]["who"] == F and c["last"][0]["coins"] == -g.price(it) and c["last"][0]["why"].startswith("bought ")
    )
    assert (
        c["last"][1]["why"] == "work for the Desk"
        and c["last"][2]["why"] == "sold what could be spared"
        and len(c["last"]) == 4
    )
    assert sum(p["coins"] for p in c["purses"]) == 300 + worth + extra - g.price(it) and c["purses"][0]["goal"] is None
    m = V.village(g)["merchant"]
    assert m["pieces"] == 0 and m["heaps"] == [] and m["sold"]["times"] == 1 and m["today"] == 0
    assert m["room"] == PAY["sale"][1] - m["sold"]["coins"]
    # fights: the book of real fights latest first, a torn line left out, and what stands broken
    b = g.new_thing("kiln", (2, 1), M)
    g.built.append(b)
    g.wreck = {str(b["n"]): dict(level=3, t=time.time(), ward=dict(key="pages", kind="site", pages=[]), free=True)}
    g.slain = 4
    rows = [
        dict(t=1000.0, began=900.0, ward="pages", kind="site", end="won", tries=2),
        dict(t=5000.0, began=1400.0, ward="names", kind="docker", end="retreated", tries=0),
    ]
    (root / "sieges.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n[1]\n")
    f = V.village(g)["fights"]
    assert (f["beaten"], f["real"], f["won"], f["on"]) == (4, 2, 1, False)
    assert f["book"][0] == dict(t=5000.0, took=3600, ward="names", kind="docker", end="retreated", tries=0)
    assert f["book"][1]["took"] == 100, f["book"]
    assert f["broken"] == [dict(kind="kiln", level="in rubble", free=True, by="pages")], f["broken"]
    (root / "sieges.jsonl").write_text("not a record")
    assert V.village(g)["fights"]["book"] == []
    # the age, when one is on
    a = V.village(g)["age"]
    if a:
        assert a["name"] and a["deeds"] == sum(x["points"] for x in a["by"]) and a["need"] > 0 and a["of"] > 0
    assert json.loads(json.dumps(V.village(g))) == V.village(g)  # it is plain data, and looking twice changes nothing


def effects():
    g, _ = make()
    n = g.limit()

    def own(i):
        g.enter(f"buy:fund:{i}", "buy", {}, item=i, who="fund", by=F, c235=[])

    own("satchel:bigger satchel")
    assert g.limit() == n + 12
    own("boots:good boots")
    own("lantern:night lantern")
    assert g.village_has("boots") and g.village_has("lantern")
    for i in range(10):
        g.paid("news", f"n{i}")
        clock.off += 86400 * (i % 4 == 3)
    clock.off = 0
    assert "Newshounds" in g.titles() and "Bossbreakers" not in g.titles()
    g.paid("boss", "z")
    assert "Bossbreakers" in g.titles()


def play(secs=14):
    root = Path(tempfile.mkdtemp())
    shutil.copy(ROOT / "practice.json", root)
    g = Game(root, Script(), Script(), speed=1500, seed=5, roam_minutes=1e9)
    rich(g, 400)
    ts = [threading.Thread(target=g.hero_loop, args=(h,), daemon=True) for h in HEROES] + [
        threading.Thread(target=g.direct, daemon=True)
    ]
    for t in ts:
        t.start()
    t0 = time.time()
    while time.time() - t0 < secs:
        json.dumps(g.state())
        assert min(bal(g)) >= 0
        time.sleep(0.01)
    g.stop = True
    g.touch()
    time.sleep(0.3)
    k = [x["kind"] for x in g.lines]
    print("  ", {i: k.count(i) for i in set(k)}, bal(g), g.goals)
    assert k.count("buy") and [x["id"] for x in g.lines] == list(dict.fromkeys(x["id"] for x in g.lines))
    shutil.rmtree(root)


T = dict(
    lists=lists,
    pay=pay,
    desk=desk,
    shop=shop,
    shelves=shelves,
    stock=stock,
    sell=sell,
    village=village,
    effects=effects,
    play=play,
)
if __name__ == "__main__":
    for n in sys.argv[1:] or T:
        T[n]()
        land.restore()
        print(n, "ok", flush=True)
