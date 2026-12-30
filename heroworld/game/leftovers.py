"""What the merchant at the market stall buys: everything the heroes have left over. Two heaps count as left over.

goods   what the stores hold above what is put aside for the next building and a quarter of a storage place (purse.py's surplus)
finds   what stands on the camp shelf above two of each kind

What is held for a reason is never sold: two of every find (the collection stays whole, and one can still go home as a keepsake),
the trophies, the rune shards (each bears a rune of its own), what a hero keeps at home, the treats (milk and honey) and the wool.
A thing's price goes by what it is: goods by their kind, a find by how rare it is in the land as it is now, and by what it is made of.
The merchant pays in whole coins, takes the biggest heaps first, and has only so many coins a day (purse.py, PAY["sale"])."""

import collections

from heroworld.atlas import land
from heroworld.things import items

#           what one piece is worth, in tenths of a coin
GOODS = {"material": 3, "raw food": 3, "food": 5, "good": 8}
#           a find by how rare it is: name, found at this many places or more, tenths of a coin. "lost" is found nowhere any more.
RARITY = (("common", 4, 2), ("uncommon", 2, 4), ("rare", 1, 6), ("lost", 0, 10))
#           and by what it is made of, told from the words of its name: sort, times the price, words
SORTS = (
    ("precious", 2, ("gold", "golden", "silver", "amber", "quartz", "prism", "pearl", "jewel")),
    (
        "metal",
        1.5,
        ("brass", "bronze", "iron", "copper", "tin", "coin", "penny", "bell", "key", "hook", "dial", "nugget"),
    ),
)
KEEP_EACH = 2  # of every find this many stay on the shelf
HELD = ("rune shard",)  # finds that are never sold
WORTH_IT = 5  # coins: for less the merchant is not called over
SELL = "sell the leftovers to the merchant"


def offered():
    """{find: at how many places of the land it can be found}. Counted anew each time: the land grows."""
    return collections.Counter(f for p in land.LAND.values() for f in set(p.get("finds") or ()))


def rarity(find, at=None):
    n = (offered() if at is None else at)[find]
    return next(name for name, least, _ in RARITY if n >= least)


def sort(find):
    words = set(find.lower().replace("'", " ").split())
    return next((name for name, _, w in SORTS if words & set(w)), "plain")


def worth(find, at=None):
    """Tenths of a coin for one find."""
    r, s = rarity(find, at), sort(find)
    return round(next(w for name, _, w in RARITY if name == r) * next((t for name, t, _ in SORTS if name == s), 1))


class Leftovers:
    """The part of Game about selling what is left over. Uses its lock, stores, shelf and coin book."""

    def spare_finds(self):
        """{find: how many} on the camp shelf that are held for no reason."""
        return {
            k: n - KEEP_EACH
            for k, n in self.shelf.items()
            if n > KEEP_EACH and not k.endswith(" trophy") and k not in HELD
        }

    def leftovers(self, limit=True):
        """What the merchant would take now: [(thing, how many, tenths of a coin each, "stores" or "shelf")], the biggest heaps first.
        With `limit`, only as much as the merchant still pays for today."""
        each, most = self.pay_of["sale"]
        room = 10 * (most - sum(sum(x["coins"].values()) for x in self.today("sale")) // each) if limit else None
        at = offered()
        heaps = [(k, n, GOODS[items.kind(k)], "stores") for k, n in self.surplus().items()] + [
            (k, n, worth(k, at), "shelf") for k, n in self.spare_finds().items()
        ]
        out = []
        for k, n, w, where in sorted(heaps, key=lambda q: (-q[1], q[0])):
            n = n if room is None else min(n, room // w)
            if n > 0:
                out.append((k, n, w, where))
                room = None if room is None else room - n * w
        return out

    def leftovers_coins(self, heaps=None):
        heaps = self.leftovers() if heaps is None else heaps
        return sum(n * w for _, n, w, _ in heaps) // 10 * self.pay_of["sale"][0]

    def leftovers_view(self):
        n = self.leftovers_coins()
        return (
            f" The merchant at the camp's market stall would pay {n} coins for what is left over: spare finds from the camp shelf and goods nobody needs."
            if n >= WORTH_IT
            else ""
        )

    def leftovers_state(self):
        """For the watch page: what is left over in all, and what the merchant would pay for it today."""
        every, now = self.leftovers(limit=False), self.leftovers()
        return dict(
            pieces=sum(n for _, n, _, _ in every),
            worth=sum(n * w for _, n, w, _ in every) // 10,
            today=self.leftovers_coins(now),
        )

    def sell_leftovers(self, h, at):
        with self.cond:
            s = self.leftovers() if at == "camp" else []
            n = self.leftovers_coins(s)
            ok = n and self.paid("sale", f"{self.sale_stamp():.6f}", n)
            if ok:
                for k, c, _, where in s:
                    if where == "shelf":
                        for _ in range(c):
                            self.things.take(items.SHELF, k)
                    else:
                        self.put(k, -c)
        if not ok:
            self.tell(h, "called the merchant over, but there was nothing to spare", "fail")
            return
        self.busy_for(h, "at the market", 4)
        told = [f"{k} ×{c}" for k, c, _, _ in s[:4]]
        rest = sum(c for _, c, _, _ in s[4:])
        self.tell(
            h,
            "sold the leftovers to the merchant at the market stall: "
            + ", ".join(told)
            + (f" and {rest} other {'thing' if rest == 1 else 'things'}" if rest else "")
            + f", for {ok} {'coin' if ok == 1 else 'coins'}",
        )
        self.did("sell", h, at, ", ".join(k for k, _, _, _ in s), ok)
