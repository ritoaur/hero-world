"""What the heroes own, and the only code that changes it. Stores is what can be counted: each hero has a pack of their own, and at home
every thing has its storage place (items.py says which: food in the larder, wood on the woodpile). Things is what is kept one by one: the
tools with their wear, the camp shelf, the furniture, the wool blanket. Four operations serve both: count, add, take, move. Nothing is
dropped without a word: what does not fit is not added, and the caller hears how much went in. A save that names a thing items.py does not
know (a later era's goods read by older code, a thing renamed) loses nothing either: it is set aside, saved again, and put back by the
first load that knows the name."""

from collections.abc import Mapping, MutableMapping

from heroworld.things.items import BEDDING, CHEST, ITEMS, KEEP_MOST, KEEPSAKES, KEPT_ONE, KIT, PLACES, kept


class Stores:
    def __init__(self, heroes, saved=None, limit=lambda: 12, cap=lambda: 24):
        """`limit` is how many of one thing a pack holds, `cap` how many a storage place holds. `saved` is what saved() gave, or an old
        save with one shared pack, which goes into the storage places."""
        s = saved or {}
        self.heroes = tuple(heroes)
        self.limit, self.cap = limit, cap
        self.packs = {h: {} for h in self.heroes}
        self.kept = {p: {} for p in PLACES}
        self.aside = {}  # {where it lay: {name: n}}: what a save holds that items.py does not know. Kept as it is and saved again.
        self.back = {}  # {name: n}: what came back from there, or from a wrong place, in this load. For the caller to say.
        for where, d in (
            s.get("aside") or {}
        ).items():  # first what an earlier load set aside: its names may be items by now
            self.load(where, d, back=True)
        for h, d in s.get("packs", {}).items():  # the pack of someone who is no hero here goes home
            self.load(h if h in self.packs else "home", d, back=h not in self.packs)
        for p, d in s.get("stores", {}).items():
            self.load(p, d)
        if "packs" not in s:  # a save from before each hero had a pack
            self.load("home", s.get("pack"))
            for h in self.heroes:  # each takes their kit; the limits are not known yet, and a kit is small
                for k, n in KIT.items():
                    if m := self.take("home", k, n):
                        self.packs[h][k] = m

    def load(self, where, goods, back=False):
        """Puts what a save says lay in one store (a hero's pack, or a place at home) where it belongs. A known thing goes into that pack,
        or at home into the place items.py gives it, whatever place the save names. An unknown name is set aside under `where`."""
        for k, n in (goods or {}).items():
            if not isinstance(n, (int, float)) or isinstance(n, bool) or n <= 0:
                continue
            if k not in ITEMS:
                d = self.aside.setdefault(where, {})
                d[k] = d.get(k, 0) + n
                continue
            d = self.packs[where] if where in self.packs else self.kept[kept(k)]
            d[k] = d.get(k, 0) + int(n)
            if back or (where not in self.packs and where in PLACES and where != kept(k)):
                self.back[k] = self.back.get(k, 0) + int(n)

    def saved(self):
        return dict(
            packs={h: dict(p) for h, p in self.packs.items()},
            stores={p: dict(d) for p, d in self.kept.items() if d},
            pack=self.all(),
            **(dict(aside={w: dict(d) for w, d in self.aside.items()}) if self.aside else {}),
        )

    # --- the four operations -----------------------------------------------------------------
    def where(self, who, k):
        """The dict a name stands for: a hero's pack, or (for "home" or a storage place) the place this thing is kept."""
        place = self.kept[kept(k)]  # a name that is no item stops here
        return self.packs[who] if who in self.packs else place

    def count(self, k, *who):
        """How many of k are in the stores named (heroes, "home"); in all of them when none is named."""
        return sum(self.where(w, k).get(k, 0) for w in (who or (*self.heroes, "home")))

    def room(self, who, k):
        return max(0, (self.limit() if who in self.packs else self.cap()) - self.where(who, k).get(k, 0))

    def add(self, who, k, n):
        """Puts up to n of k into one store. Returns how many went in: the rest stays wherever it was."""
        n = min(int(n), self.room(who, k))
        d = self.where(who, k)
        if n > 0:
            d[k] = d.get(k, 0) + n
        return max(0, n)

    def take(self, who, k, n):
        """Takes up to n of k out of one store. Returns how many came out."""
        d = self.where(who, k)
        n = min(int(n), d.get(k, 0))
        if n > 0:
            d[k] -= n
            if not d[k]:
                del d[k]
        return max(0, n)

    def move(self, k, n, src, dst):
        """Up to n of k from one store to another, as many as are there and fit. Returns how many moved."""
        n = min(int(n), self.where(src, k).get(k, 0), self.room(dst, k))
        return self.add(dst, k, self.take(src, k, n)) if n > 0 else 0

    # --- built from those four ---------------------------------------------------------------
    def gain(self, k, n, who=None, home=False):
        """Something new comes in. Out in the world it goes into the hero's pack. At home it goes to its storage place, after the hero's
        own kit is full, and into the pack only when storage is full too. Returns how many found a place."""
        if who is None:
            return self.add("home", k, n)
        if not home:
            return self.add(who, k, n)
        got = self.add(who, k, min(n, max(0, KIT.get(k, 0) - self.packs[who].get(k, 0))))
        got += self.add("home", k, n - got)
        return got + self.add(who, k, n - got)

    def spend(self, k, n, who=None, own=False, home=False, near=()):
        """Something is used up. For a hero's own needs (`own`: eating, making a camp) it comes out of their pack, then from a partner
        standing beside them (`near`), then from storage if they are at home. For the village's work it comes out of storage first and then
        out of the packs. Returns how many were taken: all that were there if not enough."""
        order = (
            (who, *near, *(("home",) if home else ()))
            if own
            else ("home", *((who,) if who else ()), *(h for h in self.heroes if h != who))
        )
        got = 0
        for w in order:
            got += self.take(w, k, n - got)
        return got

    def within(self, k, who, home=False, near=()):
        """What a hero can lay hands on for their own needs: their pack, a partner beside them, storage if they are at home."""
        return self.count(k, who, *near, *(("home",) if home else ()))

    def put_away(self, who):
        """At home: everything above the hero's kit goes to its storage place. Returns what was put away, by item."""
        out = {}
        for k, n in list(self.packs[who].items()):
            m = self.move(k, n - KIT.get(k, 0), who, "home")
            if m:
                out[k] = m
        return out

    def provision(self, who):
        """At home: the hero's kit is filled up from storage. Returns what was taken along, by item."""
        return {k: m for k, n in KIT.items() if (m := self.move(k, n - self.packs[who].get(k, 0), "home", who))}

    def hand(self, who, **things):
        """Into a hero's pack as it is given, for tests and trial runs."""
        self.packs[who].update({k: n for k, n in things.items() if ITEMS[k]})

    def full(self, who):
        return sorted(k for k, n in self.packs[who].items() if n >= self.limit())

    def all(self):
        return {k: n for k in ITEMS if (n := self.count(k))}


class Everything(MutableMapping):
    """All stores seen as one: how many of each thing there are anywhere. Reading it is what plans and costs need. Writing to it sets the
    number at home, which is what a test or a trial run wants; the game itself changes things only through Stores."""

    def __init__(self, stores):
        self.s = stores

    def __getitem__(self, k):
        if k not in ITEMS:
            raise KeyError(k)  # a name that is no item is a mistake, not a nought
        return self.s.count(k)

    def __contains__(self, k):
        return k in ITEMS and self.s.count(k) > 0

    def __iter__(self):
        return iter(self.s.all())

    def __len__(self):
        return len(self.s.all())

    def __setitem__(self, k, n):
        carried = sum(p.get(k, 0) for p in self.s.packs.values())
        if n < carried:
            for p in self.s.packs.values():
                p.pop(k, None)
            carried = 0
        d = self.s.kept[kept(k)]
        d[k] = n - carried
        if not d[k]:
            del d[k]

    def __delitem__(self, k):
        self[k] = 0

    def __repr__(self):
        return repr(self.s.all())


class Things:
    """What is kept one by one. A thing is a dict with a `kind` (a tool also has its wear, a made thing its maker); a place is a list of
    things. The village's places are always there (items.KEPT_ONE); a place in a cottage, named (hero, place), is there while something
    stands in it, and such places stay in the order they were filled."""

    def __init__(self):
        self.village = tuple(p for p in KEPT_ONE if p != CHEST)
        self.at = {p: [] for p in self.village}

    def holds(self, place):
        """How many things a place takes: one blanket, one piece in each place of a room, a few keepsakes in a cottage; the rack, the
        shelf and a chest have no limit."""
        if isinstance(place, tuple) and place[1] == KEEPSAKES:
            return KEEP_MOST
        return 1 if place == BEDDING or isinstance(place, tuple) and place[1] != CHEST else None

    # --- the four operations -----------------------------------------------------------------
    def count(self, kind=None, *places):
        """How many things of a kind (of any kind when none is named) are in the places named; in all places when none is named."""
        return sum(kind in (None, t["kind"]) for p in (places or tuple(self.at)) for t in self.at.get(p, ()))

    def room(self, place):
        n = self.holds(place)
        return 1 if n is None else max(0, n - len(self.at.get(place, ())))

    def add(self, place, thing):
        """Puts one thing into a place. Returns it, or None if the place is full: then it stays wherever it was."""
        if not self.room(place):
            return None
        self.at.setdefault(place, []).append(thing)
        return thing

    def take(self, place, what=None):
        """Takes one thing out of a place: the thing itself, the first of a kind, or the first there is. Returns it, or None."""
        l = self.at.get(place, [])
        t = next((t for t in l if what is None or t is what or t["kind"] == what), None)
        if t is not None:
            l[:] = [x for x in l if x is not t]
            if not l and place not in self.village:
                del self.at[place]
        return t

    def move(self, what, src, dst, out=None):
        """One thing from one place to another. If the other place is full and `out` is named, what stood there goes to `out` and the
        new thing takes its spot. Returns the thing moved, or None: then nothing has changed."""
        t = self.find(what, src)
        full = src != dst and not self.room(dst)
        if t is None or full and (out is None or out != src and not self.room(out)):
            return None
        self.take(src, t)
        if full:
            was, self.at[dst][0] = self.at[dst][0], t
            self.add(out, was)
            return t
        return self.add(dst, t)

    # --- built from those four ---------------------------------------------------------------
    def find(self, what, *places):
        """The first thing of a kind (or the thing itself) in the places named, or None."""
        return next(
            (t for p in (places or tuple(self.at)) for t in self.at.get(p, ()) if t is what or t["kind"] == what), None
        )

    def kinds(self, place):
        """What a place holds, counted by kind, in the order the kinds came."""
        out = {}
        for t in self.at.get(place, ()):
            out[t["kind"]] = out.get(t["kind"], 0) + 1
        return out

    def fill(self, place, counts):
        """A place as it is given, so many of each kind: for a saved shelf, for tests and trial runs."""
        self.at[place] = [dict(kind=str(k)) for k, n in counts.items() if type(n) is int for _ in range(n)]

    def placed(self, who):
        return Placed(self, who)


class Placed(Mapping):
    """One cottage's furniture as it stands: {place in the rooms: piece}, in the order the places were filled. To read; a piece is put
    somewhere with Things.move."""

    def __init__(self, things, who):
        self.t, self.who = things, who

    def all(self):
        return {
            p[1]: l[0]["kind"]
            for p, l in self.t.at.items()
            if isinstance(p, tuple) and p[0] == self.who and p[1] not in (CHEST, KEEPSAKES)
        }

    def __getitem__(self, slot):
        return self.all()[slot]

    def __iter__(self):
        return iter(self.all())

    def __len__(self):
        return len(self.all())

    def __repr__(self):
        return repr(self.all())
