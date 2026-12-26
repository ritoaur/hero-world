"""Inside the cottages: rooms, furniture and colours. Materials build, coins buy: a room is paid from the pack, everything that stands in it
comes from the market or tells of something they did. The heroes choose; where a thing may stand is decided here. Nothing is ever lost: what
has no place waits in the chest."""

import time
from contextlib import contextmanager

from heroworld.atlas import land
from heroworld.things import relics
from heroworld.things.items import CHEST, KEEPSAKES, SHELF

# Only ever add at the end of the lists in here: the numbers are in the records (relics.py).
#               price, what there is, how it is called
HOME = {
    "piece": (
        80,
        (
            "armchair",
            "potted fern",
            "map table",
            "tea table",
            "music box",
            "bookshelf",
            "painting",
            "patchwork quilt",
            "hammock",
            "fish tank",
            "telescope",
            "workbench",
            "hanging lantern",
            "herb rack",
            "woven rug",
            "rocking chair",
            "writing desk",
            "grandfather clock",
            "mushroom stool",
            "cushion pile",
            "cactus",
            "moon mirror",
            "model ship",
            "leaf rug",
            "starry quilt",
            "herb pot",
            "glass bird",
            "crystal lamp",
            "star map",
            "glowing mushrooms",
        ),
        "{}",
    ),
    "walls": (
        60,
        ("white plaster", "mossy stone", "red brick", "midnight blue", "sunflower yellow", "rose pink", "sea green"),
        "{} walls",
    ),
    "floor": (60, ("dark oak", "checkered tile", "meadow green", "slate"), "{} floor"),
    "outside": (90, ("white plaster", "mossy stone", "sky blue", "honey yellow", "rose pink"), "{} cottage front"),
}
CORE = {
    "piece": ("armchair", "potted fern", "tea table", "bookshelf", "painting", "patchwork quilt", "woven rug"),
    "walls": ("white plaster", "mossy stone"),
    "floor": ("dark oak",),
    "outside": ("white plaster",),
}
MERCHANT = ("piece:crystal lamp", "piece:star map", "piece:glowing mushrooms")
PLAIN = {
    "walls": "warm wood",
    "floor": "pine",
    "outside": "red brick",
}  # as it was built; always theirs, so going back is free
WALL = {
    "bookshelf",
    "painting",
    "hanging lantern",
    "herb rack",
    "moon mirror",
    "model ship",
    "star map",
    "news poster",
    "picture screen",
    "shelf of finds",
}
ZONE = {
    "patchwork quilt": "bed",
    "starry quilt": "bed",
    "woven rug": "rug",
    "leaf rug": "rug",
    "herb pot": "sill",
    "glass bird": "sill",
}
NEEDS_ROOM = {"telescope": 4, "workbench": 3, "writing desk": 3}  # what makes no sense before there is a room for it
# Not for sale: what they have done puts it there.
GIFTS = {
    "news poster": lambda g, h: g.earned("news"),
    "boss trophy": lambda g, h: g.slain > 0,
    "shelf of finds": lambda g, h: len(g.shelf) >= 10,
    "small model": lambda g, h: any(x["by"] == h for x in g.inventions),
    "rune stone": lambda g, h: g.home_level(h) >= 2,
    "picture screen": lambda g, h: g.home_level(h) >= 3 and g.earned("news"),
}
#        zone, from which level on
SLOTS = {
    "next to the bed": ("floor", 1),
    "under the window": ("floor", 1),
    "in the front left corner": ("floor", 1),
    "by the front wall": ("floor", 1),
    "in the front right corner": ("floor", 1),
    "above the bed": ("wall", 1),
    "left of the window": ("wall", 1),
    "right of the window": ("wall", 1),
    "on the bed": ("bed", 1),
    "in the middle of the room": ("rug", 1),
    "on the window sill": ("sill", 1),
    "at the back of the second room": ("floor", 3),
    "at the front of the second room": ("floor", 3),
    "on the wall of the second room": ("wall", 3),
    "on the left of the loft": ("floor", 4),
    "in the middle of the loft": ("floor", 4),
    "on the right of the loft": ("floor", 4),
}
#        what it is, what it takes, what it is good for
ROOMS = {
    2: ("hearth room", dict(planks=12, stone=8), "so a meal at home warms the bones"),
    3: ("second room", dict(planks=8, bricks=12, glass=6), "for something they love"),
    4: ("loft and yard", dict(planks=16, bricks=6, metal=4), "so the partner can visit and stay"),
}
SECOND = {
    "study": "to read more at one sitting",
    "workshop": "so the tools made there last longer",
    "trophy hall": "for courage: fights cost less strength",
    "greenhouse": "for fresh herbs in every meal",
    "kitchen": "to cook one meal more",
}
ROOM_EVERY, HOME_EVERY, VISIT_EVERY, MOVE_EVERY = (
    20 * 3600,
    2400,
    4 * 3600,
    8 * 3600,
)  # a cottage grows by one room a day at most
DECORATE, STAY = "decorate your cottage", "spend time at home"
KEEP, KEEP_EVERY = (
    "take a keepsake home from the camp shelf",
    3 * 3600,
)  # a spare find for their own cottage, now and then


def zone(what):
    return ZONE.get(what, "wall" if what in WALL else "floor")


def fits(what, slot, level):
    z, least = SLOTS[slot]
    return z == zone(what) and least <= level


def put_words(what, slot):
    return (
        f"{'hang' if zone(what) == 'wall' else 'spread' if zone(what) in ('bed', 'rug') else 'put'} the {what} {slot}"
    )


class Homes:
    """The part of Game about the insides of the cottages. Uses its lock, pack, coin book and helpers."""

    def homes_setup(self, s):
        old = s.get("homes") if isinstance(s.get("homes"), dict) else {}
        self.homes = {}
        seed = land.ATLAS["seed"]
        for h in self.h:
            o = old.get(h) if isinstance(old.get(h), dict) else {}
            self.h[h]["home"] = None
            t = lambda k: o[k] if isinstance(o.get(k), (int, float)) else 0
            me = self.homes[h] = dict(
                rooms=[],
                put=self.things.placed(h),
                home_t=t("home_t"),
                visit_t=t("visit_t"),
                moved_t=t("moved_t"),
                keep_t=t("keep_t"),
                **PLAIN,
            )
            for k in o["keeps"] if isinstance(o.get("keeps"), list) else []:
                if isinstance(k, str) and 0 < len(k) <= 40:
                    self.things.add((h, KEEPSAKES), dict(kind=k))  # one too many stays out: the place takes no more
            for x in o.get("rooms", []):
                if (
                    not isinstance(x, dict)
                    or x.get("kind") != "room"
                    or x.get("level") != len(me["rooms"]) + 2
                    or x["level"] not in ROOMS
                    or x["level"] == 3
                    and x.get("name") not in SECOND
                ):
                    print("a room could not be read, left out:", x, flush=True)
                    break
                me["rooms"].append(relics.sound(seed, dict(x)))
            for k in PLAIN:
                if o.get(k) == PLAIN[k] or k in HOME and self.owns(f"{k}:{o.get(k)}", h):
                    me[k] = o[k]
            for slot, w in (o.get("put") or {}).items():
                if (
                    slot in SLOTS
                    and w not in me["put"].values()
                    and (w in GIFTS or self.owns(f"piece:{w}", h))
                    and fits(w, slot, len(me["rooms"]) + 1)
                ):
                    self.things.add((h, slot), dict(kind=w))

    def homes_saved(self):
        return dict(homes={h: dict(me, put=dict(me["put"]), keeps=self.keeps(h)) for h, me in self.homes.items()})

    # --- what they have -------------------------------------------------------------------
    def home_level(self, h):
        return len(self.homes[h]["rooms"]) + 1 if self.has(f"{h}'s cottage") else 0

    def second(self, h):
        return next((x["name"] for x in self.homes[h]["rooms"] if x["level"] == 3), None)

    def earned(self, kind):
        return any(x["kind"] == kind for x in self.lines)

    def pieces(self, h):
        return self.bought(h, "piece") + [k for k, ok in GIFTS.items() if ok(self, h)] if self.home_level(h) else []

    def unpack(self, h):
        """A piece just bought or earned is laid into the chest, the first time anyone looks for it. Returns all the hero's pieces."""
        own = self.pieces(h)
        mine = [p for p in self.things.at if isinstance(p, tuple) and p[0] == h]
        for w in own:
            if not self.things.count(w, (h, CHEST), *mine):
                self.things.add((h, CHEST), dict(kind=w))
        return own

    def chest_of(self, h):
        return [w for w in self.unpack(h) if self.things.count(w, (h, CHEST))]

    def keeps(self, h):
        """The finds a hero took home, the oldest first."""
        return [t["kind"] for t in self.things.at.get((h, KEEPSAKES), ())]

    def keep_choices(self, h):
        """Up to four spare finds to choose from: the rarest, the most common and two by chance. Never the last of a kind, never a
        trophy, nothing they keep already: the collection on the shelf stays whole."""
        mine = self.keeps(h)
        s = {k: n for k, n in self.shelf.items() if n > 1 and not k.endswith(" trophy") and k not in mine}
        by = sorted(s, key=lambda k: (s[k], k))
        return list(dict.fromkeys(by[:1] + by[-1:] + self.rng.sample(by[1:-1], min(2, max(0, len(by) - 2)))))

    def free_slots(self, h, what):
        n = self.home_level(h)
        return [s for s in SLOTS if fits(what, s, n) and s not in self.homes[h]["put"]]

    def fits_home(self, h, item):
        return self.home_level(h) >= max(
            1, NEEDS_ROOM.get(item.partition(":")[2], 1) if item.startswith("piece:") else 1
        )

    # --- rooms ----------------------------------------------------------------------------
    def home_job(self):
        """(whose, level) of the room to build next: only when the village stands, the smaller home first, one room a day for each."""
        if self.plan or self.projects() or self.farm_job():
            return None  # a pen comes first: there are only four of them
        due = [
            h
            for h in self.h
            if 0 < self.home_level(h) < 4
            and time.time() - max([x["t"] for x in self.homes[h]["rooms"]], default=0) >= ROOM_EVERY / self.speed
        ]
        return min(
            ((h, self.home_level(h) + 1) for h in due), key=lambda j: (j[1], list(self.h).index(j[0])), default=None
        )

    def home_cost(self):
        j = self.home_job()
        return ROOMS[j[1]][1] if j else {}

    def room_words(self, h, n):
        return f"build the {ROOMS[n][0]} of your cottage"

    def homes_options(self, h, at):
        if at != "camp" or self.weary(h) or not self.home_level(h):
            return self.visit_options(h, at)
        j = self.home_job()
        me = self.homes[h]
        now = time.time()
        out = []
        if j and j[0] == h and self.afford(ROOMS[j[1]][1]):
            out.append(self.room_words(*j))
        if (
            any(self.free_slots(h, w) for w in self.chest_of(h))
            or now - me["moved_t"] > MOVE_EVERY / self.speed
            and self.arrangements(h)
        ):
            out.append(DECORATE)
        if now - me["home_t"] > HOME_EVERY / self.speed:
            out.append(STAY)
        if now - me["keep_t"] > KEEP_EVERY / self.speed and self.keep_choices(h):
            out.append(KEEP)
        return out + self.visit_options(h, at)

    def visit_options(self, h, at):
        o = self.other(h)
        return (
            [f"visit {o}'s cottage"]
            if at == "camp"
            and not self.weary(h)
            and self.home_level(o) >= 4
            and time.time() - self.homes[h]["visit_t"] > VISIT_EVERY / self.speed
            else []
        )

    def homes_goals(self, h):
        """Home, if the next room can be built or something waits to be put up."""
        j = self.home_job()
        return (
            ["camp"]
            if j and j[0] == h and self.afford(ROOMS[j[1]][1]) or any(self.free_slots(h, w) for w in self.chest_of(h))
            else []
        )

    def homes_view(self, h):
        n = self.home_level(h)
        j = self.home_job()
        t = ""
        if j:
            who, lv = j
            cost = ROOMS[lv][1]
            gather, make = self.need()
            t = (
                f"\nHome plan: the {ROOMS[lv][0]} for {'your' if who == h else who + chr(39) + 's'} cottage, {ROOMS[lv][2]}. It takes "
                + ", ".join(f"{c} {k}" for k, c in cost.items())
                + ". "
                + (
                    (
                        "Everything is in the pack: build it at the camp."
                        if who == h
                        else f"Everything is in the pack: {who} can build it."
                    )
                    if self.afford(cost)
                    else "Still to do: "
                    + ", ".join(
                        [f"gather {c} {k}" for k, c in gather.items()][:4] + [f"make {k} at the camp" for k in make][:4]
                    )
                    + "."
                )
            )
        if n:
            c = [w for w in self.chest_of(h) if self.free_slots(h, w)]
            if c:
                t += f" For your cottage, waiting to be put up: {', '.join(c[:4])}."
        return t

    def homes_do(self, h, a):
        at = self.h[h]["place"]
        o = self.other(h)
        if a.startswith("build the ") and a.endswith(" of your cottage"):
            self.build_room(h, at)
        elif a == DECORATE:
            self.decorate(h, at)
        elif a == STAY:
            self.stay(h, h, at)
        elif a == KEEP:
            self.keepsake(h, at)
        elif a == f"visit {o}'s cottage":
            self.stay(h, o, at)
        else:
            return False
        return True

    def build_room(self, h, at):
        ready = lambda: at == "camp" and self.home_job() and self.home_job()[0] == h and self.afford(self.home_cost())
        with self.cond:
            ok = ready()
            n = self.home_job()[1] if ok else 0
        name, d = ROOMS[n][0] if n else "", {}
        if n == 3:  # their own choice, but not the partner's: two different homes
            keys = {f"{k}, {why}": k for k, why in SECOND.items() if k != self.second(self.other(h))}
            name, d = self.ask_home(h, "second_room", keys)
        with self.cond:
            ok = ok and ready() and self.home_job()[1] == n and self.pay(ROOMS[n][1])
            if ok:
                self.homes[h]["rooms"].append(self.new_thing("room", (0, 0), h, name=name, level=n))
                self.touch()
        if not ok:
            self.tell(h, "wanted to build on the cottage, but something was missing", "fail")
            return
        self.keep_journal()
        self.says(h, d.get("say"))
        self.toil(
            h,
            "building",
            9,
            f"the {name}",
            ("clearing the corner", "setting up the frame", "raising the walls", "laying the floor", "moving in"),
            45,
        )
        self.spend(h, 9, 4)
        self.tell(
            h,
            f"built {'a' if n < 4 else 'the'} {name} onto the cottage, {SECOND[name] if n == 3 else ROOMS[n][2]}!",
            "win",
        )
        self.did("build", h, at, name, 1)

    # --- furniture and colours -----------------------------------------------------------------
    def ask_home(self, h, what, keys):
        """The model picks one line; what the line means stays here. If it fails, a fair draw: the lines come in no order."""
        lines = list(keys)
        self.rng.shuffle(lines)
        if len(lines) == 1:
            return keys[lines[0]], {}
        with self.cond:
            self.h[h]["doing"] = "decorating"
            self.touch()
        try:
            d = self.brain.at_home(h, self.other(h), what, self.home_words(h), lines)
            return keys[d["what"]], d
        except Exception as e:
            if type(e).__name__ == "Paused":
                raise
            print("choosing for the home failed:", repr(e), flush=True)
            return keys[lines[0]], {}
        finally:
            with self.cond:
                self.h[h]["doing"] = "thinking"
                self.touch()

    def home_words(self, h):
        me = self.homes[h]
        there = [f"the {w} {s}" for s, w in me["put"].items()]
        return (
            f"{me['walls']} walls, a {me['floor']} floor, a bed"
            + (", a hearth" if self.home_level(h) > 1 else "")
            + (f", a {self.second(h)}" if self.second(h) else "")
            + (", a loft" if self.home_level(h) > 3 else "")
            + (", " + ", ".join(there[-7:]) if there else "")
            + (", and keepsakes from the camp shelf: " + ", ".join(self.keeps(h)) if self.keeps(h) else "")
        )

    def arrangements(self, h):
        """Up to six things that could be done to the room, each one allowed: {in words: (what kind, thing, place)}."""
        me = self.homes[h]
        out = {}
        draw = lambda l, n: self.rng.sample(l, min(n, len(l)))
        wait = [w for w in self.chest_of(h) if self.free_slots(h, w)]
        for w in draw(wait, 3):
            for s in draw(self.free_slots(h, w), 2 if len(wait) < 3 else 1):
                out[put_words(w, s)] = ("put", w, s)
        if wait:
            return out
        for w in draw(list(me["put"].values()), 2):
            for s in draw(self.free_slots(h, w), 1):
                out["move: " + put_words(w, s)] = ("put", w, s)
        for w in draw(self.chest_of(h), 2):
            for s in draw([s for s in me["put"] if fits(w, s, self.home_level(h))], 1):
                out[f"{put_words(w, s)} instead of the {me['put'][s]}"] = ("put", w, s)
        for k, plain in PLAIN.items():
            for w in draw([w for w in [plain, *self.bought(h, k)] if w != me[k]], 1):
                out[f"change to {HOME[k][2].format(w)}"] = (k, w, None)
        return dict(draw(list(out.items()), 6))

    def arrange(self, h, kind, what, slot):
        """Does it, if it is still allowed. What stood there goes to the chest."""
        with self.cond:
            me = self.homes[h]
            if kind == "put":
                if what not in self.unpack(h) or slot not in SLOTS or not fits(what, slot, self.home_level(h)):
                    return False
                src = next((s for s, w in me["put"].items() if w == what), CHEST)
                if not self.things.move(what, (h, src), (h, slot), (h, CHEST)):
                    return False
            elif what == PLAIN[kind] or self.owns(f"{kind}:{what}", h):
                me[kind] = what
            else:
                return False
            me["moved_t"] = time.time()
            self.touch()
        self.keep_journal()
        return True

    def decorate(self, h, at, only=None):
        """`only`: something just bought, carried home at once."""
        with self.cond:
            keys = (
                {}
                if at != "camp" or not self.home_level(h)
                else self.arrangements(h)
                if not only
                else {put_words(only, s): ("put", only, s) for s in self.free_slots(h, only)}
            )
        if not keys:
            if only:
                self.tell(h, f"keeps the {only} in the chest at home until there is a place for it")
            else:
                self.tell(h, "looked around at home, but everything is where it should be", "fail")
            return
        with self.indoors(h, h):
            do, d = self.ask_home(h, "decorate", keys)
            ok = self.arrange(h, *do)
            self.says(h, d.get("say"))
            self.busy_for(h, "decorating", 6)
        kind, what, slot = do
        words = next(k for k, v in keys.items() if v == do).removeprefix("move: ")
        done = {"hang": "hung", "spread": "spread", "put": "put", "change": "changed"}
        verb, _, rest = words.partition(" ")
        self.tell(
            h,
            f"{done[verb]} {rest} at home" if ok else "wanted to change something at home, but it did not work out",
            "act" if ok else "fail",
        )
        self.spend(h, 2, 1)
        if ok:
            self.did("decorate", h, at, what, 1)

    def furnish(self, h, item):
        """After buying: a colour goes on at once, a piece finds its place."""
        kind, _, what = item.partition(":")
        if kind == "piece":
            self.decorate(h, self.h[h]["place"], what)
        elif self.arrange(h, kind, what, None):
            with self.indoors(h, h if kind != "outside" else None):
                self.busy_for(h, "decorating", 6)
            self.tell(h, f"gave the cottage its {HOME[kind][2].format(what)}")

    # --- being there ------------------------------------------------------------------------
    def keepsake(self, h, at):
        """One spare find goes home with them. With all the places taken the oldest keepsake goes back to the shelf."""
        me = self.homes[h]
        with self.cond:
            c = self.keep_choices(h) if at == "camp" and self.home_level(h) else []
        if not c:
            self.tell(h, "looked along the camp shelf, but nothing there could be spared", "fail")
            return
        back = None
        with self.indoors(h, h):
            k, d = self.ask_home(h, "keepsake", {f"the {k}": k for k in c})
            with self.cond:
                ok = self.things.count(k, SHELF) > 1
                if ok:
                    if not self.things.room((h, KEEPSAKES)):
                        back = self.things.move(self.things.at[(h, KEEPSAKES)][0], (h, KEEPSAKES), SHELF)
                    ok = bool(self.things.move(k, SHELF, (h, KEEPSAKES)))
                    me["keep_t"] = time.time()
                self.touch()
            self.says(h, d.get("say"))
            self.busy_for(h, "decorating", 5)
        self.tell(
            h,
            f"took the {k} home from the camp shelf as a keepsake"
            + (f" and brought the {back['kind']} back" if back else "")
            if ok
            else "reached for a keepsake, but it was gone",
            "act" if ok else "fail",
        )
        self.spend(h, 1, 1)
        if ok:
            self.keep_journal()
            self.did("keepsake", h, at, k, 1)

    @contextmanager
    def indoors(self, h, whose):
        """The page shows them in the room instead of outside."""
        with self.cond:
            self.h[h]["home"] = whose
            self.touch()
        try:
            yield
        finally:
            with self.cond:
                self.h[h]["home"] = None
                self.touch()

    def stay(self, h, whose, at):
        key = "home_t" if whose == h else "visit_t"
        me = self.homes[h]
        own = whose == h
        place = f"{whose}'s cottage"
        with self.cond:
            ok = at == "camp" and self.home_level(whose) >= (1 if own else 4)
            before = me[key]
            if ok:
                me[key] = time.time()
        if not ok:
            self.tell(h, "wanted to go in, but the door was shut", "fail")
            return
        try:
            with self.indoors(h, whose):
                with self.cond:
                    self.h[h]["doing"] = "at home" if own else "visiting"
                    self.touch()
                text = self.brain.notice(
                    h,
                    "inside of " + ("your own cottage" if own else f"{whose}'s cottage, as a guest"),
                    self.home_words(whose),
                    [e["text"] for e in self.journal if e["place"] == place][-3:],
                )
                self.nap(10)
        except BaseException:
            with self.cond:
                me[key] = before
            raise
        finally:
            with self.cond:
                self.h[h]["doing"] = "thinking"
        with self.cond:
            if text:
                self.journal.append(dict(t=time.time(), who=h, place=place, text=text))
                del self.journal[:-200]
        self.spend(h, -20 if own else -30, 1)
        self.tell(
            h,
            (f"at home: {text}" if own else f"visiting {whose}: {text}") if text else "had a quiet time indoors",
            "find",
        )
        self.keep_journal()
        self.did("home", h, at, text or "", 1)

    def homes_state(self):
        j = self.home_job()
        out = {}
        for h, me in self.homes.items():
            n = self.home_level(h)
            if n:
                out[h] = dict(
                    level=n,
                    second=self.second(h),
                    **{k: me[k] for k in PLAIN},
                    put=dict(me["put"]),
                    chest=self.chest_of(h),
                    keeps=self.keeps(h),
                    rooms=[dict(name=x["name"], word=relics.word(x["quality"]), c235=x["c235"]) for x in me["rooms"]],
                    next=dict(
                        name=ROOMS[j[1]][0],
                        cost=[[k, min(c, self.pack.get(k, 0)), c] for k, c in ROOMS[j[1]][1].items()],
                    )
                    if j and j[0] == h
                    else None,
                )
        return out
