"""Coins: earned for finished work that code can check, spent at the market stall. `coins.jsonl` is the only truth: every payment and purchase is
one line, a purse is the sum of its lines, and what they own is what they bought. A line's id is made from what happened, so nothing is ever
paid or bought twice, not even after a restart."""

import json, os, time

from heroworld import days
from heroworld.atlas import land
from heroworld.things import relics
from heroworld.game.homes import HOME, Homes
from heroworld.game.husbandry import TREATS
from heroworld.game.shops import RARE, Shops, rare

#            coins, how often a day (days.py); for sales: coins a day
PAY = {
    "news": (25, 4),
    "desk": (5, 8),
    "boss": (40, None),
    "escape": (10, None),
    "invent": (5, 3),
    "sweep": (5, 1),
    "sale": (1, 15),
    "gauges": (5, 1),
}
WHY = {
    "news": "a news quest finished",
    "desk": "work for the Desk",
    "boss": "a boss beaten",
    "escape": "a boss scouted from every side",
    "invent": "an invention",
    "sweep": "old news swept away",
    "gauges": "the gauges checked",
    "sale": "sold what could be spared",
    "buy": "bought",
}
# Only ever add at the end of the lists in here: the numbers are in the records (relics.py).
#              price, what there is, how it is called
OWN = {
    "trim": (40, ("silver", "golden", "rose", "teal", "copper", "ivory", "starlight"), "{} cloak trim"),
    "dye": (
        60,
        (
            "crimson",
            "forest green",
            "midnight blue",
            "golden",
            "plum",
            "snow white",
            "sea green",
            "amber",
            "storm grey",
            "aurora",
        ),
        "{} cloak dye",
    ),
    "fitting": (
        80,
        (
            "flower boxes",
            "round rug",
            "door lamp",
            "weathervane",
            "bunting",
            "sundial",
            "wind chimes",
            "fir tree",
            "paper stars",
            "tulip pots",
            "paper lanterns",
            "pumpkin lamp",
            "star globe",
            "welcome sign",
        ),
        "{} for the cottage",
    ),
    "scarf": (90, ("red scarf", "blue scarf", "short cape", "striped scarf"), "{}"),
    "hat": (
        120,
        (
            "straw hat",
            "feather cap",
            "flower crown",
            "miner's helmet",
            "top hat",
            "woolly hat",
            "blossom hat",
            "sailor hat",
            "acorn cap",
            "star hat",
            "painter's beret",
        ),
        "{}",
    ),
    "pet": (300, ("frog", "cat", "owl", "firefly", "hedgehog", "little dragon", "white fox"), "{} as a companion"),
}
VILLAGE = {
    "seeds": (90, ("sunflower", "pumpkin", "bean"), "{} seeds", "a new plant and a richer harvest in the garden"),
    "lantern": (150, ("night lantern",), "{}", "to read anywhere"),
    "satchel": (200, ("bigger satchel",), "{}", "the pack holds 12 more of everything"),
    "boots": (250, ("good boots",), "{}", "walking takes a quarter less strength"),
}
SHOP = {**OWN, **VILLAGE, **HOME}  # in this order: new kinds go last
STALL = (2, 11, 2, 1)
TITLES = (("boss", 1, "Bossbreakers"), ("news", 10, "Newshounds"), ("invent", 50, "Master Tinkerers"))
relics.GOODS.extend(SHOP)
SAVE, SAVE_ALL, SELL = (
    "choose something to save for",
    "choose what the village saves for",
    "sell what the village can spare",
)


def name(item):
    kind, _, what = item.partition(":")
    return SHOP[kind][2].format(what)


def real(item):
    kind, _, what = str(item).partition(":")
    return kind in SHOP and what in SHOP[kind][1]


class Purse(Shops, Homes):
    """The part of Game about coins. Uses its lock, pack and helpers."""

    def purse_setup(self, s, config=None):
        c = config if isinstance(config, dict) else {}
        good = lambda v: type(v) is int and 0 < v <= 10_000
        self.pay_of = {
            k: (c.get("pay", {}).get(k) if good(c.get("pay", {}).get(k)) else v, m) for k, (v, m) in PAY.items()
        }
        self.price_of = {
            k: c.get("price", {}).get(k) if good(c.get("price", {}).get(k)) else v[0] for k, v in SHOP.items()
        }
        self.shops_setup(s)
        self.book, self.lines, self.desk_seen = {}, [], 0
        f = self.root / "coins.jsonl"
        if f.exists():
            for n, line in enumerate(f.read_bytes().splitlines(), 1):
                try:
                    x = json.loads(line)
                    assert (
                        isinstance(x["id"], str)
                        and x["kind"] in (*PAY, "buy", "open")
                        and isinstance(x["t"], (int, float))
                        and set(x["coins"]) <= {*self.h, "fund"}
                        and all(type(v) is int for v in x["coins"].values())
                        and (x["kind"] != "buy" or real(x["item"]))
                    )
                except Exception as e:
                    print(f"coins.jsonl line {n} skipped:", repr(e), flush=True)
                    continue
                if x["id"] not in self.book:
                    self.book[x["id"]] = x
                    self.lines.append(x)
        if "open" not in self.book:
            self.enter("open", "open", {})
        self.homes_setup(s)
        g = s.get("goals", {})
        self.goals = {w: g[w] if real(g.get(w)) and self.free_to_buy(w, g[w]) else None for w in (*self.h, "fund")}
        self.chooser = s.get("chooser") if s.get("chooser") in self.h else next(iter(self.h))

    def purse_saved(self):
        return dict(goals=self.goals, chooser=self.chooser, **self.shops_saved(), **self.homes_saved())

    # --- the book --------------------------------------------------------------------------
    def enter(self, id, kind, coins, **more):
        """One line in the book, on the disk before it counts. False if it is there already."""
        with self.cond:
            if id in self.book:
                return False
            x = dict(id=id, kind=kind, t=time.time(), coins=coins, **more)
            if self.save:
                f = self.root / "coins.jsonl"
                torn = f.exists() and f.stat().st_size and not f.read_bytes().endswith(b"\n")
                with open(f, "a") as o:
                    o.write(("\n" if torn else "") + json.dumps(x, ensure_ascii=False) + "\n")
                    o.flush()
                    os.fsync(o.fileno())
            self.book[id] = x
            self.lines.append(x)
            self.touch()
            return True

    def coins(self, who):
        return sum(x["coins"].get(who, 0) for x in self.lines)

    def today(self, kind):
        d = days.day(time.time())
        return [x for x in self.lines if x["kind"] == kind and days.day(x["t"]) == d]

    def paid(self, kind, id, n=None):
        """Pays for something that happened, once, within the day's limit. A third to each hero, the rest to the village."""
        self.paid_deed(kind, id)
        with self.cond:
            each, most = self.pay_of[kind]
            n = each if n is None else n
            if most is not None and (
                sum(sum(x["coins"].values()) for x in self.today(kind)) + n > most * each
                if kind == "sale"
                else len(self.today(kind)) >= most
            ):
                return 0
            if n < 1 or not self.enter(f"{kind}:{id}", kind, {**{h: n // 3 for h in self.h}, "fund": n - 2 * (n // 3)}):
                return 0
        self.tell(
            "Village purse",
            f"{n} {'coin' if n == 1 else 'coins'} for {WHY[kind]}"
            if kind != "sale"
            else f"{n} coins earned at the market",
            "note",
        )
        return n

    def pay_desk(self):
        """What the Desk finished since the purse was opened. Never called with the game's lock held: the Desk has its own."""
        if not self.desk or time.time() - self.desk_seen < 5 / self.speed:
            return
        self.desk_seen = time.time()
        try:
            done = self.desk.q(
                "select id from items where done>? and kind<>'task' and body<>'{}'", self.book["open"]["t"]
            )
        except Exception as e:
            print("could not look at the Desk for payments:", repr(e), flush=True)
            return
        for r in done:
            if f"desk:{r['id']}" not in self.book:
                self.paid("desk", r["id"])

    # --- the stall ---------------------------------------------------------------------------
    def owns(self, item, who=None):
        return any(x["kind"] == "buy" and x["item"] == item and (who is None or x["who"] == who) for x in self.lines)

    def bought(self, who, kind):
        return [
            x["item"].partition(":")[2]
            for x in self.lines
            if x["kind"] == "buy" and x["who"] == who and x["item"].startswith(kind + ":")
        ]

    def price(self, item):
        p = self.price_of[item.partition(":")[0]]
        return round(p * RARE) if rare(item) else p

    def free_to_buy(self, who, item):
        kind = item.partition(":")[0]
        if (who == "fund") != (kind in VILLAGE) or self.owns(item, who):
            return False
        return (
            self.has(f"{who}'s cottage")
            if kind == "fitting"
            else self.fits_home(who, item)
            if kind in HOME
            else self.has("garden")
            if kind == "seeds"
            else True
        )

    def on_offer(self, who):
        """Three things from the shelves they do not have yet, of different kinds if there are, in no order. One is always something that is not
        there every day, the merchant's before the rest, so the shelves are worth a visit."""
        s = self.for_sale(who)
        by = {}
        news = [i for i, v in s.items() if v == "merchant"] or [i for i, v in s.items() if v != "core"]
        for i in s:
            by.setdefault(i.partition(":")[0], []).append(i)
        first = [self.rng.choice(news)] if news else []
        kinds = [k for k in by if not first or k != first[0].partition(":")[0]]
        first += [self.rng.choice(by[k]) for k in self.rng.sample(kinds, min(3 - len(first), len(kinds)))]
        more = [i for c in by.values() for i in c if i not in first]
        out = first + self.rng.sample(more, min(3 - len(first), len(more)))
        self.rng.shuffle(out)
        return out

    def any_left(self, who):
        return bool(self.for_sale(who))

    def surplus(self):
        """What is above half of what the pack holds and not needed for the plan: {thing: how many}, whole coins only, within the day's limit."""
        keep = self.reserved()
        each, most = self.pay_of["sale"]
        room = most - sum(sum(x["coins"].values()) for x in self.today("sale")) // each
        extra = {
            k: n - max(self.cap() // 4, keep.get(k, 0))
            for k, n in self.pack.items()
            if k not in TREATS and k not in ("eggs", "wool")
        }
        extra = {k: n for k, n in sorted(extra.items(), key=lambda q: -q[1]) if n > 0}
        left = 3 * min(room, sum(extra.values()) // 3)
        out = {}
        for k, n in extra.items():
            if left > 0:
                out[k] = min(n, left)
                left -= out[k]
        return out

    def purse_options(self, h, at):
        if at != "camp" or self.weary(h):
            return []
        out = []
        for w in (h, "fund"):
            g = self.goals[w]
            if g and self.free_to_buy(w, g) and self.coins(w) >= self.price(g):
                out.append(f"buy the {name(g)}" + (" for the village" if w == "fund" else ""))
        if not self.goals[h] and self.any_left(h):
            out.append(SAVE)
        if not self.goals["fund"] and self.chooser == h and self.any_left("fund"):
            out.append(SAVE_ALL)
        if sum(self.surplus().values()) >= 9:
            out.append(SELL)
        return out

    def purse_goals(self, h):
        return (
            ["camp"] if any(self.goals[w] and self.coins(w) >= self.price(self.goals[w]) for w in (h, "fund")) else []
        )

    def purse_view(self, h):
        g, f = self.goals[h], self.goals["fund"]
        t = (
            f" Your purse: {self.coins(h)} coins"
            + (f", you are saving for the {name(g)} ({self.price(g)} coins)" if g else "")
            + "."
        )
        return (
            t
            + (
                f" The village saves for {'the ' if f.partition(':')[0] != 'seeds' else ''}{name(f)}: {self.coins('fund')} of {self.price(f)} coins."
                if f
                else ""
            )
            + self.shops_view(h)
        )

    def purse_do(self, h, a):
        at = self.h[h]["place"]
        if a in (SAVE, SAVE_ALL):
            self.pick_goal(h, h if a == SAVE else "fund")
        elif a == SELL:
            with self.cond:
                s = self.surplus() if at == "camp" else {}
                n = sum(s.values()) // 3 * self.pay_of["sale"][0]
                ok = n and self.paid("sale", f"{time.time():.6f}", n)
                if ok:
                    for k, c in s.items():
                        self.put(k, -c)
            if not ok:
                self.tell(h, "wanted to sell something, but there was nothing to spare", "fail")
                return True
            self.busy_for(h, "at the market", 4)
            self.tell(h, "sold " + ", ".join(f"{c} {k}" for k, c in s.items()) + " at the market stall")
            self.did("sell", h, at, ", ".join(s), ok)
        elif a.startswith("buy the "):
            w = "fund" if a.endswith(" for the village") else h
            with self.cond:
                g = self.goals[w]
                ok = (
                    bool(g)
                    and at == "camp"
                    and a.removeprefix("buy the ").removesuffix(" for the village") == name(g)
                    and self.free_to_buy(w, g)
                    and self.coins(w) >= self.price(g)
                )
                if ok:
                    kind, _, what = g.partition(":")
                    n = sum(x["kind"] == "buy" for x in self.lines) + 1
                    ok = self.enter(
                        f"buy:{w}:{g}",
                        "buy",
                        {w: -self.price(g)},
                        item=g,
                        who=w,
                        by=h,
                        c235=relics.goods(land.ATLAS["seed"], n, kind, SHOP[kind][1].index(what), h),
                    )
                    self.goals[w] = None
                    if w == "fund":
                        self.chooser = self.other(h)
            if not ok:
                self.tell(h, "wanted to buy something, but it did not work out", "fail")
                return True
            self.busy_for(h, "at the market", 4)
            self.tell(
                h,
                f"bought {'' if g.startswith(('seeds', 'fitting')) else 'the '}{name(g)}"
                + (f" for the village, {SHOP[g.partition(':')[0]][3]}!" if w == "fund" else "!"),
                "win",
            )
            self.did("buy", h, at, name(g), 1)
            if g.partition(":")[0] in HOME:
                self.furnish(h, g)
        else:
            return False
        return True

    def pick_goal(self, h, w):
        with self.cond:
            ok = not self.goals[w] and (w == h or self.chooser == h)
            items = self.on_offer(w) if ok else []
        if not items:
            self.tell(h, "looked at the market stall, but there was nothing to choose", "fail")
            return
        keys = {
            name(i) + (f", {SHOP[i.partition(':')[0]][3]}" if w == "fund" else "") + f" ({self.price(i)} coins)": i
            for i in items
        }
        with self.cond:
            self.h[h]["doing"] = "at the market"
            self.touch()
        try:
            d = self.brain.save_for(h, self.other(h), w == "fund", self.coins(w), list(keys))
            g = keys[d["what"]]
        except Exception as e:
            if type(e).__name__ == "Paused":
                raise
            print("choosing failed:", repr(e), flush=True)
            g, d = items[0], {}  # the order is shuffled, so this is a fair draw
        finally:
            with self.cond:
                self.h[h]["doing"] = "thinking"
                self.touch()
        with self.cond:
            if self.goals[w]:
                return
            self.goals[w] = g
        self.says(h, d.get("say"))
        self.tell(
            h,
            f"chose what {'the village' if w == 'fund' else 'to'} {'saves' if w == 'fund' else 'save'} for: {name(g)}, {self.price(g)} coins",
        )
        self.nap(2)

    # --- what the bought things do, and the page ----------------------------------------------
    def village_has(self, kind):
        return bool(self.bought("fund", kind))

    def titles(self):
        return [t for k, n, t in TITLES if sum(x["kind"] == k for x in self.lines) >= n] + (
            ["Farmkeepers"] if self.farm["done"] else []
        )

    def purse_state(self):
        goal = lambda w: self.goals[w] and dict(name=name(self.goals[w]), price=self.price(self.goals[w]))
        return dict(
            fund=self.coins("fund"),
            goal=goal("fund"),
            village=[name(f"{k}:{w}") for k in VILLAGE for w in self.bought("fund", k)],
            seeds=self.bought("fund", "seeds"),
            titles=self.titles(),
            shop=self.shops_state(),
            heroes={
                h: dict(
                    coins=self.coins(h),
                    goal=goal(h),
                    wear={k: (self.bought(h, k) or [None])[-1] for k in OWN if k != "fitting"},
                    home=self.bought(h, "fitting"),
                    owns=sum(x["kind"] == "buy" and x["who"] == h for x in self.lines),
                )
                for h in self.h
            },
            last=[
                dict(
                    why=WHY[x["kind"]] + (f" {name(x['item'])}" if x["kind"] == "buy" else ""),
                    coins=sum(x["coins"].values()),
                    t=x["t"],
                )
                for x in self.lines[-6:]
                if x["kind"] != "open"
            ],
        )
