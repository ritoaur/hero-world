"""Inventing: now and then a hero thinks of something for the place they are at. Code picks what the place lacks and which things of which
materials would answer it; the model picks one, a word for its name, and says a line. The partner may add to it later."""

import time

from heroworld.atlas import land
from heroworld.things import relics, runes
from heroworld.atlas.land import LAND, SPOTS, FIND_AT, NODES, SOLID, area_at, tile

# Only ever add at the end of the lists in here: the numbers are in the records (relics.py).
#        what the place lacks, as the heroes are told; what it is good for once it stands
LACKS = {
    "walk": ("it is a long walk from here to anywhere", "walking on from here takes half the strength"),
    "rest": ("there is nowhere to sit down and rest", "a rest here does twice as much good"),
    "animals": ("animals and plants need a helping hand here", "what lives and grows here comes back faster"),
    "dark": ("it gets dark here at night", "there is light to read by"),
    "remember": ("nobody will remember what was found here", "there is always something new to notice here"),
    "quiet": ("it is a little too quiet here", "it is there for joy"),
}
#        which lack it answers, what it can be made of
FORMS = {
    "signpost": ("walk", ("wood", "metal")),
    "way-stone": ("walk", ("stone", "crystal")),
    "footbridge": ("walk", ("wood", "stone", "brick")),
    "lantern post": ("walk", ("wood", "metal")),
    "bench": ("rest", ("wood", "stone", "brick")),
    "swing": ("rest", ("wood", "metal")),
    "gazebo": ("rest", ("wood", "brick", "metal", "glass")),
    "hammock": ("rest", ("reeds",)),
    "birdhouse": ("animals", ("wood", "reeds")),
    "water trough": ("animals", ("wood", "stone", "metal")),
    "burrow mound": ("animals", ("stone", "reeds")),
    "feeding table": ("animals", ("wood", "stone")),
    "lamp": ("dark", ("metal", "crystal", "brick", "glass")),
    "beacon": ("dark", ("stone", "brick")),
    "fire bowl": ("dark", ("stone", "metal", "brick")),
    "glow arch": ("dark", ("crystal", "stone", "glass")),
    "standing stone": ("remember", ("stone", "crystal")),
    "statue": ("remember", ("stone", "metal", "wood")),
    "story pole": ("remember", ("wood",)),
    "mosaic": ("remember", ("brick", "stone", "crystal", "glass")),
    "bell": ("quiet", ("metal",)),
    "wind chime": ("quiet", ("metal", "crystal", "reeds", "glass")),
    "drum": ("quiet", ("wood",)),
    "fountain": ("quiet", ("stone", "brick", "metal")),
}
COSTS = {
    "wood": ("wood", 6),
    "stone": ("stone", 6),
    "reeds": ("reeds", 6),
    "brick": ("bricks", 4),
    "metal": ("metal", 2),
    "crystal": ("crystals", 1),
    "glass": ("glass", 3),
}
ADDS = {
    "banner": ("add a banner", dict(reeds=3)),
    "taller": ("make it taller", dict(stone=3)),
    "second": ("put a second one beside it", dict(wood=4)),
    "gilded": ("gild the top", dict(metal=1)),
    "flowers": ("plant flowers around it", dict(herbs=2)),
    "lamp": ("hang a lamp on it", dict(glass=1)),
}
WORDS = (
    "Thorn Nettle Cobble Tide Clover Willow Pearl Lark Ivy Sorrel Burr Sable Reed Flint Amber Bramble Cinder Dapple Ember Fennel Gale Hazel Heron Iris Juniper Kestrel Linden Maple Mist Nutmeg "
    "Oak Otter Pebble Plover Quill Rowan Rust Sage Shale Silver Sparrow Tansy Thistle Umber Velvet Wren Yarrow Acorn Birch Copper Dawn Dusk Echo Feather Frost Ginger Harbor Honey Indigo Lantern "
    "Meadow Mossy Nimbus Orchid Poppy Raven Saffron Tumble Wander Zephyr"
).split()
WORDS[WORDS.index("Mossy")] = "Marigold"  # too close to a hero's name
EVERY, SORRY, PER_PLACE = 3600, 600, 2  # seconds between two ideas; after one that came to nothing
GROUND = set(".fuwna,")
relics.INVENTIONS.update(form=list(FORMS), word=WORDS, need=list(LACKS), add=list(ADDS))


def fits(x, y, extra=frozenset()):
    """Is there room for a thing of 2 by 2 tiles? The ring around it must hang together by itself: then whoever walked through can walk around."""
    from heroworld.game.craft import PLOTS, BRIDGES

    block = {(x + i, y + j) for i in (0, 1) for j in (0, 1)}
    if not (1 <= x % land.SW < land.SW - 3 and 2 <= y % land.SH < land.SH - 3):
        return False
    kept = (
        PLOTS
        | extra
        | {c for _, cells in BRIDGES.values() for c in cells}
        | set(FIND_AT.values())
        | {tuple(c) for p in NODES.values() for cells in p.values() for c in cells}
        | {s for v in SPOTS.values() for s in v}
    )
    if any(tile(*c) not in GROUND or c in kept for c in block):
        return False
    ring = {(x + i, y + j) for i in range(-1, 3) for j in range(-1, 3)} - block
    if ring & PLOTS:
        return False  # what is built there later must not close the way around
    free = {c for c in ring if tile(*c) not in SOLID}
    if not free:
        return False
    seen, todo = set(), [next(iter(free))]
    while todo:
        c = todo.pop()
        if c in seen:
            continue
        seen.add(c)
        todo += [n for n in ((c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1)) if n in free]
    return seen == free


class Invent:
    """The part of Game about inventions. Uses its lock, pack and helpers."""

    def invent_setup(self, s):
        self.inventions = []
        self.idea_t = s.get("idea_t", 0)
        self.add_t = s.get("add_t", 0)
        self.dreaming = None
        for x in s.get("inventions", []):
            try:
                x = relics.sound(land.ATLAS["seed"], dict(x))
            except Exception as e:
                print("an invention could not be read, left out:", repr(e), flush=True)
                continue
            if x["at"] in LAND:
                self.inventions.append(x)
                self.stand(x)

    def invent_saved(self):
        return dict(inventions=self.inventions, idea_t=self.idea_t, add_t=self.add_t)

    def stand(self, x):
        cx, cy = x["cell"]
        land.put([(cx + i, cy + j) for i in (0, 1) for j in (0, 1)], "X")

    def name(self, x):
        return f"{x['word']} {x['form']}"

    def here(self, p):
        return [x for x in self.inventions if x["at"] == p]

    def helps(self, p, lack):
        return any(x["need"] == lack for x in self.here(p))

    def spare(self, cost):
        """Only what neither the village plan, the next room nor the next camp needs."""
        keep = self.reserved()
        for k, n in (("wood", 2), ("stone", 1)):
            keep[k] = keep.get(k, 0) + n
        return all(self.pack.get(k, 0) - keep.get(k, 0) >= n for k, n in cost.items())

    def room(self, at):
        used = {
            tuple(c)
            for d in [*self.camps.values(), *(b for b in self.built if b.get("tent"))]
            for c in (d["fire"], d["tent"], (d["tent"][0] + 1, d["tent"][1]))
        }
        kept = self.era_cells() | self.neigh_cells()
        x, y = SPOTS[at][0]
        near = sorted(
            ((x + i, y + j) for i in range(-7, 8) for j in range(-6, 7)),
            key=lambda p: (abs(p[0] - x) + abs(p[1] - y), p),
        )
        return next(
            (
                p
                for p in near
                if area_at(p) == LAND[at]["area"]
                and not used & {(p[0] + i, p[1] + j) for i in (0, 1) for j in (0, 1)}
                and fits(*p, kept)
            ),
            None,
        )

    def lacking(self, at):
        """What this place lacks, the lack met least often so far first."""
        had = [x["need"] for x in self.inventions]
        x, y = SPOTS[at][0]
        cx, cy = SPOTS["camp"][0]
        ok = dict(
            walk=abs(x - cx) + abs(y - cy) > 45,
            rest=True,
            animals=any(a.startswith(("hunt", "gather")) for a in LAND[at]["offers"]),
            dark=True,
            remember=at in self.visited,
            quiet=True,
        )
        return sorted(
            (k for k in LACKS if ok[k] and not self.helps(at, k)), key=lambda k: (had.count(k), self.rng.random())
        )

    def ideas(self, at, lack, cell):
        """[(form, material)] that answer the lack, that they can pay for, and that were not made just now."""
        late = [x["form"] for x in self.inventions[-8:]]
        wet = any(tile(cell[0] + i, cell[1] + j) == "~" for i in range(-1, 3) for j in range(-1, 3))
        can = [
            (f, m)
            for f, (k, ms) in FORMS.items()
            if k == lack and (f != "footbridge" or wet)
            for m in ms
            if self.spare(dict([COSTS[m]]))
        ]
        return [c for c in can if c[0] not in late] or can

    def may_invent(self, h, at):
        from heroworld.game.wild import INDOORS

        if (
            self.dreaming
            or at in INDOORS
            or self.h[h]["energy"] <= 50
            or time.time() - self.idea_t < EVERY / self.speed
            or len(self.here(at)) >= PER_PLACE
        ):
            return None
        cell = self.room(at)
        return cell and next(((k, cell, i) for k in self.lacking(at) for i in [self.ideas(at, k, cell)] if i), None)

    def may_add(self, h, at):
        """Something here the partner made or changed last, and what could still be added to it."""
        if self.dreaming or self.h[h]["energy"] <= 50 or time.time() - self.add_t < EVERY / self.speed:
            return None
        for x in self.here(at):
            if (x["adds"][-1][0] if x["adds"] else x["by"]) == h:
                continue
            can = [k for k, (_, cost) in ADDS.items() if k not in [a for _, a in x["adds"]] and self.spare(cost)]
            if can:
                return x, self.rng.sample(can, min(3, len(can)))
        return None

    def invent_options(self, h, at):
        add = self.may_add(h, at)
        return (["invent something for this place"] if self.may_invent(h, at) else []) + (
            [f"improve the {self.name(add[0])}"] if add else []
        )

    def invent_goals(self, h, at):
        return (
            [self.near(at, lambda p: bool(self.here(p)) and bool(self.may_add(h, p)))]
            if self.inventions and time.time() - self.add_t >= EVERY / self.speed
            else []
        )

    def invent_view(self, at):
        return "".join(
            f" Here stands the {self.name(x)}, made of {x['of']} by {x['by']}: {LACKS[x['need']][1]}. It bears the rune {runes.rune(x)}."
            for x in self.here(at)
        )

    # --- doing it ------------------------------------------------------------------------
    def invent_do(self, h, a):
        at = self.h[h]["place"]
        if a == "invent something for this place":
            self.think_up(h, at)
        elif a.startswith("improve the "):
            self.add_to(h, at, a[12:])
        else:
            return False
        return True

    def dream(self, h, ask):
        """The model's turn to choose. If it is called away nothing has been spent, and the idea may come again."""
        with self.cond:
            self.h[h]["doing"] = "inventing"
            self.touch()
        try:
            return ask()
        finally:
            with self.cond:
                self.h[h]["doing"] = "thinking"
                self.touch()

    def says(self, h, line):
        if not line:
            return
        with self.cond:
            self.h[h].update(say=line, say_t=time.time())
            self.feed.append(dict(t=time.time(), who=h, text=line, kind="say"))
            self.touch()

    def think_up(self, h, at):
        with self.cond:
            got = self.may_invent(h, at)
            if got:
                self.dreaming = h
        if not got:
            self.tell(h, "had an idea, but the moment had passed", "fail")
            return
        lack, _, ideas = got
        ideas = self.rng.sample(ideas, min(6, len(ideas)))
        used = {x["word"] for x in self.inventions[-40:]}
        words = self.rng.sample([w for w in WORDS if w not in used], 12)
        keys = {f"{f} of {m}": (f, m) for f, m in ideas}
        x = None
        paused = True
        try:
            d = self.dream(
                h, lambda: self.brain.invent(h, self.other(h), at, LAND[at]["what"], LACKS[lack][0], list(keys), words)
            )
            paused = False
            form, of = keys[d["what"]]
            word = d["word"] if d["word"] in words else words[0]
            with self.cond:
                cell = self.room(at)  # looked for again: a camp may have been pitched meanwhile
                if cell and self.spare(dict([COSTS[of]])) and self.pay(dict([COSTS[of]])):
                    self.serial += 1
                    x = relics.invent(
                        land.ATLAS["seed"],
                        dict(
                            n=self.serial,
                            kind="invention",
                            form=form,
                            of=of,
                            word=word,
                            need=lack,
                            adds=[],
                            parent=0,
                            at=at,
                            cell=list(cell),
                            area=list(LAND[at]["area"]),
                            by=h,
                            t=time.time(),
                        ),
                    )
                    self.inventions.append(x)
                    self.fresh.append(x)
                    self.stand(x)
                    self.idea_t = time.time()
        except Exception as e:
            if type(e).__name__ == "Paused":
                raise
            paused = False
            print("idea failed:", repr(e), flush=True)
        finally:
            with self.cond:
                self.dreaming = None
                if not x and not paused:
                    self.idea_t = time.time() - (EVERY - SORRY) / self.speed
        if not x:
            self.tell(h, "had an idea, but nothing came of it", "fail")
            return
        self.log_made(x)
        self.keep_journal()
        self.says(h, d.get("say"))
        self.toil(
            h,
            "building",
            8,
            f"the {self.name(x)}",
            ("levelling the ground", "putting up the parts", "joining them", "the last touches"),
            25,
            n=x["n"],
        )
        self.spend(h, 7, 3)
        self.tell(h, f"invented the {self.name(x)} at the {at}, made of {of}: {LACKS[lack][1]}!", "win")
        self.paid("invent", x["n"])
        self.did("invent", h, at, self.name(x), 1)

    def add_to(self, h, at, name):
        with self.cond:
            got = self.may_add(h, at)
            if got and self.name(got[0]) == name:
                self.dreaming = h
            else:
                got = None
        if not got:
            self.tell(h, f"wanted to improve the {name}, but the moment had passed", "fail")
            return
        x, can = got
        keys = {ADDS[k][0]: k for k in can}
        ok = False
        paused = True
        try:
            d = self.dream(
                h, lambda: self.brain.improve(h, self.other(h), f"{name}, made of {x['of']}", x["by"], list(keys))
            )
            paused = False
            k = keys[d["what"]]
            with self.cond:
                ok = self.spare(ADDS[k][1]) and self.pay(ADDS[k][1])
                if ok:
                    x["adds"] = x["adds"] + [[h, k]]
                    x.update(relics.invent(land.ATLAS["seed"], x))
                    self.add_t = time.time()
        except Exception as e:
            if type(e).__name__ == "Paused":
                raise
            paused = False
            print("improvement failed:", repr(e), flush=True)
        finally:
            with self.cond:
                self.dreaming = None
                if not ok and not paused:
                    self.add_t = time.time() - (EVERY - SORRY) / self.speed
        if not ok:
            self.tell(h, f"wanted to improve the {name}, but nothing came of it", "fail")
            return
        self.log_made(x)
        self.keep_journal()
        self.says(h, d.get("say"))
        self.toil(h, "building", 6, f"the {name}", ("taking measure", "putting it on", "the last touches"), 20)
        self.spend(h, 5, 2)
        self.deed("small", f"improve-{x['n']}-{len(x['adds'])}")
        self.tell(
            h,
            f"improved the {name} at the {at}: "
            + dict(
                banner="it has a banner now",
                taller="it is taller now",
                second="there are two of them now",
                gilded="its top shines like gold now",
                flowers="flowers grow around it now",
                lamp="a lamp hangs on it now",
            )[k],
            "win",
        )
        self.did("improve", h, at, name, len(x["adds"]) + 1)

    def invented(self):
        """For the page: everything it needs to draw them. Asked for only when `stamp` changes, so the running state stays small."""
        with self.cond:
            return [
                dict(
                    {k: x[k] for k in ("n", "form", "of", "word", "need", "at", "cell", "area", "by", "c235")},
                    adds=[k for _, k in x["adds"]],
                    good=LACKS[x["need"]][1],
                    bytes=relics.details(x),
                    rune=runes.rune(x),
                )
                for x in self.inventions
            ]

    def stamp(self):
        return f"{len(self.inventions)}-{sum(len(x['adds']) for x in self.inventions)}"
