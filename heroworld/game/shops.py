"""What is on the shelves of the market today. purse.py holds the coins and does the buying; this file only says what may be chosen.
core      always there          today     a few pieces from the pool, new every day                season    by the month
merchant  rare things, on the days the travelling merchant comes, half as dear again
regular   core goods the shop adds once the heroes have bought enough
Everything is worked out from the date and the coin book, so a restart shows the same shelves. What a hero already saves for can always be
bought, on whatever shelf it was: only choosing goes by the shelves."""

import random, time

from heroworld import days
from heroworld.game import homes
from heroworld.atlas import land

CORE = {
    "trim": ("silver", "golden", "rose", "teal"),
    "dye": ("crimson", "forest green", "midnight blue"),
    "scarf": ("red scarf", "blue scarf"),
    "hat": ("straw hat", "feather cap"),
    "fitting": ("flower boxes", "round rug", "door lamp"),
    "pet": ("frog", "cat"),
    **homes.CORE,
}
SEASON = {
    "winter": ("fitting:fir tree", "fitting:paper stars", "hat:woolly hat"),
    "spring": ("fitting:tulip pots", "hat:blossom hat"),
    "summer": ("fitting:paper lanterns", "hat:sailor hat"),
    "autumn": ("fitting:pumpkin lamp", "hat:acorn cap"),
}
MERCHANT = ("trim:starlight", "dye:aurora", "fitting:star globe", "hat:star hat", "pet:little dragon", "pet:white fox")
REGULAR = ((3, "scarf:striped scarf"), (6, "pet:hedgehog"), (10, "fitting:welcome sign"), (15, "hat:painter's beret"))
RARE, TODAY, HOME_TODAY, VISITS = (
    1.5,
    4,
    3,
    2 / 7,
)  # price of the merchant's things, pieces on the day's shelf, how often the merchant comes
SHELF = {
    "core": "always here",
    "regular": "for regulars",
    "today": "today",
    "season": "this season",
    "merchant": "from the travelling merchant",
}
MARKET = (
    {i: "merchant" for i in (*MERCHANT, *homes.MERCHANT)}
    | {i: "season" for v in SEASON.values() for i in v}
    | {i: "regular" for _, i in REGULAR}
    | {f"{k}:{w}": "core" for k, v in CORE.items() for w in v}
)


def day(t=None):
    return days.day(time.time() if t is None else t)


def season(d):
    return ("winter", "spring", "summer", "autumn")[int(d[5:7]) % 12 // 3]


def shelf_of(item):
    return MARKET.get(item, "today")  # what no list names is in the pool the day's shelf is drawn from


def rare(item):
    return shelf_of(item) == "merchant"


class Shops:
    """The part of Game about shelves."""

    def shops_setup(self, s):
        self.market_day = s.get("market_day") if isinstance(s.get("market_day"), str) else None

    def shops_saved(self):
        return dict(market_day=self.market_day)

    def draw(self, what):
        return random.Random(f"{land.ATLAS['seed']}:{what}")

    def merchant_here(self, d=None):
        d = d or day()
        return self.draw(f"{d}:merchant").random() < VISITS

    def buys(self):
        return [x for x in self.lines if x["kind"] == "buy"]

    def shelves(self):
        """{item: shelf} for the heroes' own things. The day's shelf leaves out what both had before the day began, so buying never reshuffles it."""
        from heroworld.game.purse import OWN
        from heroworld.game.homes import HOME

        d = day()
        n = len(self.buys())
        out = {f"{k}:{w}": "core" for k, v in CORE.items() for w in v} | {i: "regular" for at, i in REGULAR if n >= at}
        had = {h: {x["item"] for x in self.buys() if x["who"] == h and day(x["t"]) < d} for h in self.h}

        def some(items, n, what):
            left = [i for i in items if not all(i in v for v in had.values())]
            return self.draw(f"{d}:{what}").sample(left, min(n, len(left)))

        out |= {
            i: "today"
            for i in some(
                [f"{k}:{w}" for k in OWN for w in OWN[k][1] if shelf_of(f"{k}:{w}") == "today"], TODAY, "shelf"
            )
        }
        out |= {
            i: "today"
            for i in some(
                [f"{k}:{w}" for k in HOME for w in HOME[k][1] if shelf_of(f"{k}:{w}") == "today"], HOME_TODAY, "home"
            )
        }
        out |= {i: "season" for i in SEASON[season(d)]}
        if self.merchant_here(d):
            out |= {i: "merchant" for i in some(MERCHANT, 3, "cart") + some(homes.MERCHANT, 1, "cart home")}
        return out

    def for_sale(self, who):
        """{item: shelf} that this purse could choose now."""
        from heroworld.game.purse import VILLAGE

        s = {f"{k}:{w}": "core" for k in VILLAGE for w in VILLAGE[k][1]} if who == "fund" else self.shelves()
        return {i: v for i, v in s.items() if self.free_to_buy(who, i)}

    def shop_look(self):
        """Tells once a day what is new. Called from the roaming loop."""
        from heroworld.game.purse import name

        with self.cond:
            d = day()
            if self.market_day == d:
                return
            self.market_day = d
            s = self.shelves()
        new = [name(i) for i, v in s.items() if v == "today"]
        rare_ = [name(i) for i, v in s.items() if v == "merchant"]
        if new:
            self.tell("Village bell", "New on the market shelves today: " + ", ".join(new), "note")
        if rare_:
            self.tell("Village bell", "The travelling merchant is here today, with " + ", ".join(rare_), "win")

    def shops_view(self, h):
        return (
            " The travelling merchant is at the camp's market today."
            if self.merchant_here() and any(v == "merchant" for v in self.for_sale(h).values())
            else ""
        )

    def shops_state(self):
        from heroworld.game.purse import name

        d = day()
        s = self.shelves()
        n = len(self.buys())
        show = [(i, v) for i, v in s.items() if v != "core"]
        return dict(
            season=season(d),
            merchant=self.merchant_here(d),
            size=sum(n >= at for at, _ in REGULAR),
            next=next((at - n for at, _ in REGULAR if n < at), None),
            core=sum(v == "core" for v in s.values()),
            goods=[
                dict(id=i, name=name(i), price=self.price(i), shelf=v, has=[h for h in self.h if self.owns(i, h)])
                for i, v in show
            ],
        )
