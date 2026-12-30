"""Materials and making: what each place still holds and how it grows back, tools that wear, things made at the camp, and buildings
that stay. The heroes choose what to plan, gather, make and build; what is possible and what it costs is decided here."""

import json, math, time

from heroworld.atlas import land
from heroworld.things import relics, runes
from heroworld.game.invent import Invent
from heroworld.game.purse import Purse, STALL
from heroworld.outside.sweep import Sweep
from heroworld.outside.gauges import Gauges
from heroworld.outside.news import Paper
from heroworld.game.husbandry import GROUNDS, Husbandry
from heroworld.game.tidy import Tidy
from heroworld.game.growth import Growth
from heroworld.game.works import Works, KINDS as HOUSES
from heroworld.game.neighbours import Neighbours
from heroworld.game.villagers import Villagers
from heroworld.outside.errands import Errands
from heroworld.game.eras import BENCH, Eras, GOODS as ERA_GOODS, KINDS as ERA_KINDS, MAKING
from heroworld.atlas.land import LAND
from heroworld.things.items import RACK

#         how much a place holds, seconds until one more has grown
STOCK = {
    "gather wood": (14, 300),
    "gather driftwood": (10, 300),
    "gather stone": (14, 480),
    "gather berries": (10, 300),
    "gather herbs": (8, 420),
    "gather mushrooms": (8, 420),
    "fish here": (8, 360),
    "hunt rabbits": (4, 600),
    "hunt snow hares": (4, 600),
    "hunt lizards": (4, 600),
    "hunt deer": (6, 900),
    "mine ore": (10, 900),
    "mine crystals": (6, 1800),
    "dig clay": (12, 420),
    "dig sand": (16, 300),
    "cut reeds": (12, 360),
    "pick vegetables": (10, 240),
}
NEEDS = {"mine ore": ("stone pick", "metal pick"), "mine crystals": ("metal pick",)}
HELPS = {
    "gather wood": "axe",
    "gather driftwood": "axe",
    "gather stone": "pick",
    "mine ore": "pick",
    "mine crystals": "pick",
    "fish here": "rod",
    "hunt rabbits": "bow",
    "hunt snow hares": "bow",
    "hunt lizards": "bow",
    "hunt deer": "bow",
}
#           what goes in, how many come out, where it is made
GOODS = {
    "planks": (dict(wood=2), 3, None),
    "bricks": (dict(clay=2, wood=1), 3, "kiln"),
    "glass": (dict(sand=2, wood=1), 2, "kiln"),
    "metal": (dict(ore=2, wood=1), 1, "kiln"),
    **ERA_GOODS,
}
#           what goes in, how many uses
TOOLS = {
    "stone axe": (dict(wood=2, stone=2), 14),
    "stone pick": (dict(wood=2, stone=3), 14),
    "fishing rod": (dict(wood=2, reeds=2), 20),
    "bow": (dict(wood=3, reeds=2), 20),
    "metal axe": (dict(metal=2, planks=1), 45),
    "metal pick": (dict(metal=2, planks=1), 45),
    "stone sword": (dict(wood=2, stone=4), 25),
    "wooden shield": (dict(planks=4, reeds=2), 25),
    "metal sword": (dict(metal=3, planks=1), 70),
    "metal shield": (dict(metal=3, planks=2), 70),
}
#            what it takes, what must stand first, plot at home (x, y, wide, high), what it is good for
VILLAGE = {
    "workbench": (dict(wood=6), None, (8, 13, 2, 1), "to make tools"),
    "storehouse": (dict(planks=8, stone=4), "workbench", (2, 13, 3, 3), "so the stores at home hold twice as much"),
    "kiln": (dict(stone=8, clay=6), "workbench", (8, 15, 2, 2), "to bake bricks, glass and metal"),
    "garden": (dict(planks=4, reeds=4, herbs=4), "workbench", (13, 13, 3, 2), "to grow vegetables at the camp"),
    "Fern's cottage": (dict(planks=8, bricks=9, glass=2), "kiln", (14, 4, 3, 3), "to sleep better"),
    "Moss's cottage": (dict(planks=8, bricks=9, glass=2), "kiln", (16, 14, 3, 3), "to sleep better"),
    "forge": (dict(bricks=6, stone=6, metal=2), "kiln", (13, 8, 2, 2), "to make swords and shields of metal"),
    "light tower": (
        dict(bricks=12, metal=4, glass=4, crystals=3),
        "kiln",
        (12, 1, 2, 3),
        "to light the village at night",
    ),
}
KEEP = {
    "planks": 4,
    "bricks": 4,
    "glass": 4,
    "metal": 4,
    "crystals": 3,
}  # what they like to have in the pack when nothing is planned: for tools, inventions and whatever comes next
SHELTER, BRIDGE = dict(wood=6, stone=4), dict(wood=8)  # out in the world, once the storehouse stands
BRIDGES = {
    "north bridge": (("cave", "north meadow"), ((19, 2), (20, 2), (19, 3), (20, 3))),
    "forest footbridge": (("hollow tree", "forest shrine"), ((18, -21), (19, -21))),
}
PLOTS = (
    {(x + i, y + j) for _, _, (x, y, w, h), _ in VILLAGE.values() for i in range(w) for j in range(h)}
    | {(STALL[0] + i, STALL[1]) for i in range(STALL[2])}
    | GROUNDS
)
the = lambda n: n if "'" in n else "the " + n
listed = lambda c: ", ".join(f"{n} {k}" for k, n in c.items())


class Craft(Invent, Purse, Sweep, Gauges, Paper, Husbandry, Tidy, Growth, Works, Eras, Neighbours, Villagers, Errands):
    """The part of Game about materials and making. Uses its lock, clock, pack and helpers."""

    def craft_setup(self, s):
        self.stock = {(p, a): (n, t) for p, a, n, t in s.get("stock", []) if p in LAND and a in STOCK}
        seed = land.ATLAS["seed"]
        self.serial = s.get("serial", 0)
        known = lambda key: [relics.sound(seed, dict(x)) for x in s.get(key, []) if x.get("kind") in relics.KINDS]
        self.tools, self.built = known("tools"), known("built")  # the tools go on the rack: see the property below
        self.plan = s.get("plan") if s.get("plan") in VILLAGE else None
        land.restore()
        self.era_setup(s, self.era_config)
        self.neigh_setup(s, self.era_config)
        self.folk_setup(self.era_config)
        for b in self.built:
            self.place_it(b)
        land.put([(STALL[0] + i, STALL[1]) for i in range(STALL[2])], "X")
        self.invent_setup(s)
        self.farm_setup(s, self.farm_config)
        self.tidy_setup(s, self.tidy_config)
        self.growth_setup(s, self.growth_config)
        self.era_spots()
        self.works_setup(s, self.works_config)

    def craft_saved(self):
        return dict(
            stock=[[p, a, round(n, 2), t] for (p, a), (n, t) in self.stock.items()],
            serial=self.serial,
            tools=self.tools,
            built=self.built,
            plan=self.plan,
            **self.invent_saved(),
            **self.purse_saved(),
            **self.farm_saved(),
            **self.tidy_saved(),
            **self.growth_saved(),
            **self.works_saved(),
            **self.neigh_saved(),
            **self.era_saved(),
        )

    # --- what the land holds -------------------------------------------------------------
    def offers(self, p):
        return LAND[p]["offers"] + (["pick vegetables"] if p == "camp" and self.has("garden") else [])

    def level(self, p, a):
        cap, every = STOCK[a]
        every /= (1.5 if self.helps(p, "animals") else 1) * (1.5 if p in LAND and self.lodge_in(LAND[p]["area"]) else 1)
        n, t = self.stock.get((p, a), (cap, 0))
        return min(cap, n + max(0, time.time() - t) * self.speed / every)

    def take(self, p, a, n):
        left = max(0, self.level(p, a) - n)
        self.stock[p, a] = (left, time.time())

    def low(self):
        """How full the places are that are not full: for the page."""
        out = {}
        for p, a in list(self.stock):
            f = self.level(p, a) / STOCK[a][0]
            if f < 1:
                out.setdefault(p, {})[a] = round(f, 1) if f >= 0.1 else 0
            else:
                del self.stock[p, a]
        return out

    # --- tools and buildings -------------------------------------------------------------
    def limit(self):
        return 12 + (12 if self.village_has("satchel") else 0)  # of one thing, in one hero's pack

    def cap(self):
        return 48 if self.has("storehouse") else 24  # of one thing, in its storage place at home

    def has(self, kind):
        return any(b["kind"] == kind for b in self.built)

    def shelter(self, p):
        return next((b for b in self.built if b["kind"] == "shelter" and b["at"] == p), None)

    @property
    def tools(self):
        """The tools on the rack, each with its wear. One is made or breaks through stores.py."""
        return self.things.at[RACK]

    @tools.setter
    def tools(self, l):
        self.things.at[RACK][:] = l

    def tool(self, sort):
        own = [t for t in self.tools if t["kind"].endswith(sort)]
        return next((t for t in own if t["kind"].startswith("metal")), own[0] if own else None)

    def able(self, a):
        return a not in NEEDS or any(t["kind"] in NEEDS[a] for t in self.tools)

    def afford(self, cost):
        return all(self.pack.get(k, 0) >= n for k, n in cost.items())

    def pay(self, cost):
        if not self.afford(cost):
            return False
        for k, n in cost.items():
            self.put(k, -n)
        return True

    def wear(self, h, sort):
        t = self.tool(sort)
        if not t:
            return
        t["left"] -= 1
        if t["left"] <= 0:
            self.things.take(RACK, t)
            self.drop(self.h[h]["place"], "wood shavings")
            self.tell(h, f"wore out the {t['kind']}: it broke")

    def reserved(self):
        """What is put aside for the building or the room that comes next."""
        out = dict(self.sheet(self.plan)[0] if self.plan else self.farm_cost() or self.home_cost())
        for k, n in self.era_cost().items() if not self.plan else ():
            out[k] = max(out.get(k, 0), n)
        for k, n in self.farm_feed().items():
            out[k] = out.get(k, 0) + n
        return out

    def beside(self, cost):
        """Enough for this and for what is put aside."""
        keep = self.reserved() if not self.plan else {}
        return all(self.pack.get(k, 0) >= n + keep.get(k, 0) for k, n in cost.items())

    def projects(self):
        return [n for n, (_, first, _, _) in VILLAGE.items() if not self.has(n) and (first is None or self.has(first))]

    def need(self):
        """What the plan, or without one the little stock they keep, still takes: materials to gather and things to make, worked out down to what the land gives."""
        have, gather, make = dict(self.pack), {}, {}

        def want(k, n):
            short = n - have.get(k, 0)
            have[k] = max(0, -short)
            if short <= 0:
                return
            if k not in GOODS:
                gather[k] = gather.get(k, 0) + short
                return
            cost, gives, _ = GOODS[k]
            times = math.ceil(short / gives)
            make[k] = make.get(k, 0) + times
            for i, c in cost.items():
                want(i, c * times)

        cost = self.sheet(self.plan)[0] if self.plan else {}
        if not self.plan and self.has("workbench") and self.has("kiln") and not self.projects():
            room, feed = self.farm_cost() or self.home_cost(), self.farm_feed()
            step = self.era_cost()
            cost = {
                k: max(KEEP.get(k, 0), room.get(k, 0), step.get(k, 0)) + feed.get(k, 0)
                for k in {**step, **KEEP, **room, **feed}
            }
        if cost:
            for k, n in cost.items():
                want(k, n)
            for item, kind in (("crystals", "metal pick"), ("ore", "stone pick")):
                if (
                    item in gather
                    and self.has("workbench")
                    and not any(t["kind"] in NEEDS["mine " + item] for t in self.tools)
                ):
                    make[kind] = 1
                    for k, n in TOOLS[kind][0].items():
                        want(k, n)
        return gather, make

    # --- what is possible ----------------------------------------------------------------
    def craft_options(self, h, at):
        out = []
        weary = self.weary(h)
        if weary:
            return out
        if at == "camp":
            gather, make = self.need()
            if self.plan in VILLAGE and self.afford(VILLAGE[self.plan][0]) and not self.site:
                return [f"build {the(self.plan)}"]
            if not self.plan and not self.site:
                out += [f"plan {the(n)}" for n in self.projects()[:4]]
            out += [
                f"make {'a ' if k in TOOLS else ''}{k}" for k in make if self.made_at(k) == "camp" and self.can_make(k)
            ]
            if self.has("workbench"):
                spare = lambda k: k != "metal" or "metal" not in self.reserved()
                for sort, kinds in (
                    ("axe", ("metal axe", "stone axe")),
                    ("pick", ("metal pick", "stone pick")),
                    ("rod", ("fishing rod",)),
                    ("bow", ("bow",)),
                    ("sword", ("metal sword", "stone sword")),
                    ("shield", ("metal shield", "wooden shield")),
                ):
                    if (
                        not self.tool(sort)
                        or sort in ("sword", "shield")
                        and not self.tool(sort)["kind"].startswith("metal")
                        and self.can_make(kinds[0])
                    ):
                        out += [
                            f"make a {k}"
                            for k in kinds
                            if k not in make and self.can_make(k) and all(map(spare, TOOLS[k][0]))
                        ][:1]
        elif (
            self.plan
            and self.plan not in VILLAGE
            and not self.site
            and self.plan_place() == at
            and self.afford(self.sheet(self.plan)[0])
        ):
            return [f"build {the(self.plan)}"]
        elif self.has("storehouse") and not self.site:
            if self.can_shelter(at) and self.beside(SHELTER):
                out.append("build a shelter here")
            if self.bridge_at(at) and self.beside(BRIDGE):
                out.append("build a bridge here")
        return out[:6]

    def can_make(self, k):
        cost = TOOLS[k][0] if k in TOOLS else GOODS[k][0]
        station = "forge" if k in ("metal sword", "metal shield") else "workbench" if k in TOOLS else GOODS[k][2]
        return (
            (not station or (self.knows(station[1:]) if station[0] == "@" else self.has(station)))
            and self.afford(cost)
            and (k in TOOLS or self.pack.get(k, 0) < self.cap())
        )

    def made_at(self, k):
        return self.base() if k in ERA_GOODS else "camp"

    def can_shelter(self, at):
        return (
            at != self.base()
            and at not in ("hall", "library", "bridge", "camp")
            and LAND[at]["area"] != (0, 0)
            and not any(b["kind"] == "shelter" and tuple(b["area"]) == LAND[at]["area"] for b in self.built)
        )

    def bridge_at(self, at):
        return next(
            (n for n, (ends, _) in BRIDGES.items() if at in ends and not any(b.get("name") == n for b in self.built)),
            None,
        )

    def craft_goals(self, h, at, gives):
        gather, make = self.need()
        out = []
        if self.plan and not self.site and self.afford(self.sheet(self.plan)[0]):
            out.append(self.plan_place())
        elif (
            not self.plan
            and not self.site
            and self.projects()
            or any(self.can_make(k) and self.made_at(k) == "camp" for k in make)
        ):
            out.append("camp")
        if any(self.can_make(k) and self.made_at(k) != "camp" for k in make):
            out.append(self.base())
        return out + [self.near(at, lambda p, k=k: gives(p, (k,))) for k in list(gather)[:3]]

    def craft_view(self):
        t = ""
        if self.plan:
            cost, _, _, why = self.sheet(self.plan)
            where = self.plan_place()
            gather, make = self.need()
            t = f"\nVillage plan: build {the(self.plan)} at the {where}, {why}. It takes {listed(cost)}. " + (
                f"Everything is in the pack: go to the {where} and build it."
                if self.afford(cost)
                else "Still to do: "
                + ", ".join(
                    [f"gather {n} {k}" for k, n in gather.items()]
                    + [f"make {k} at the {self.made_at(k)}" for k in make]
                )
                + "."
            )
        elif self.projects() and not self.site:
            t = "\nThe village has no plan yet: choose one at the camp."
        else:
            gather, make = self.need()
            todo = [f"gather {n} {k}" for k, n in gather.items()] + [f"make {k} at the {self.made_at(k)}" for k in make]
            if todo and not self.home_job() and not self.farm_job():
                t = "\nThe stock for tools and inventions is low: " + ", ".join(todo[:4]) + "."
        if self.tools:
            t += " Tools: " + ", ".join(f"{x['kind']} ({x['left']} uses left)" for x in self.tools) + "."
        return t

    # --- doing it ------------------------------------------------------------------------
    def new_thing(self, kind, area, by, **more):
        self.serial += 1
        x = dict(relics.make(land.ATLAS["seed"], self.serial, kind, area, by, time.time()), **more)
        self.log_made(x)
        self.fresh.append(x)
        return x

    def runes_told(self):
        """After a hero's turn: whoever made a thing finds its rune on it. Only the word is told; it asks nothing of them."""
        with self.cond:
            new, self.fresh = self.fresh, []
        for x in new:
            w = runes.rune(x)
            if w and x["kind"] not in runes.UNTOLD and x["by"] in self.h:
                self.tell(x["by"], f"found the rune {w} on {runes.name(x)}")

    def log_made(self, x):
        if self.save:
            with open(self.root / "made.jsonl", "a") as f:
                f.write(json.dumps(x, ensure_ascii=False) + "\n")

    def place_it(self, b):
        """A building takes its ground: walls block the way, a bridge opens one."""
        if b["kind"] in VILLAGE:
            x, y, w, hh = VILLAGE[b["kind"]][2]
            land.put([(x + i, y + j) for i in range(w) for j in range(hh)], "X")
        elif b["kind"] in HOUSES + ERA_KINDS:
            x, y, w, hh = b["plot"]
            land.put([(x + i, y + j) for i in range(w) for j in range(hh)], "X")
        elif b["kind"] == "bridge" and b.get("name") in BRIDGES:
            land.put(BRIDGES[b["name"]][1], "b")

    def craft_do(self, h, a):
        at = self.h[h]["place"]
        area = LAND[at]["area"]
        verb, _, what = a.partition(" ")
        what = what.removeprefix("the ").removeprefix("a ")
        if verb == "plan" and what in VILLAGE:
            with self.cond:
                ok = not self.plan and what in self.projects()
                if ok:
                    self.plan = what
            self.tell(
                h,
                f"drew up a plan: {the(what)}, {VILLAGE[what][3]}"
                if ok
                else "wanted to plan something, but there was a plan already",
                "act" if ok else "fail",
            )
            self.nap(2 if ok else 0)
        elif verb == "make" and what in GOODS:
            cost, gives, _ = GOODS[what]
            n = got = 0
            with self.cond:
                times = max(1, self.need()[1].get(what, 1))
                while at == self.made_at(what) and n < min(times, 6) and self.can_make(what):
                    self.pay(cost)
                    n += 1
                    got += self.put(what, gives + (what in ERA_GOODS and self.stands(BENCH[what])), h)
            if not n:
                self.tell(h, f"wanted to make {what}, but the materials were gone", "fail")
                return True
            if what in ERA_GOODS:
                self.go_to_spot(h, BENCH[what] if self.here_stands(BENCH[what]) else "hearth")
            self.toil(
                h,
                "crafting",
                6,
                what,
                MAKING.get(what)
                or ("sorting the materials", "firing it" if GOODS[what][2] else "sawing and shaping", "finishing"),
                10 + 4 * n,
            )
            self.spend(h, 4, 2)
            self.tell(h, f"made {got} {what}")
            self.did("make", h, at, what, got)
        elif verb == "make" and what in TOOLS:
            with self.cond:
                ok = (
                    at == "camp"
                    and self.can_make(what)
                    and not any(t["kind"] == what for t in self.tools)
                    and self.pay(TOOLS[what][0])
                )
                if ok:
                    x = self.new_thing(what, area, h)
                    x["of"] = x["left"] = round(
                        TOOLS[what][1]
                        * (1.25 if self.second(h) == "workshop" else 1)
                        * (0.8 + 0.4 * x["quality"] / 255)
                    )
                    self.things.add(RACK, x)  # it counts at once, so the partner does not make a second
            if not ok:
                self.tell(h, f"wanted to make a {what}, but the materials were gone", "fail")
                return True
            self.toil(
                h,
                "crafting",
                7,
                f"the {what}",
                (
                    "choosing the material",
                    "shaping the head" if "axe" in what or "pick" in what else "shaping it",
                    "fitting it together",
                    "finishing",
                ),
                25,
            )
            self.spend(h, 4, 2)
            self.tell(h, f"made a {relics.word(x['quality'])} {what}")
            self.did("make", h, at, what, 1)
        elif verb == "build" and what in VILLAGE:
            with self.cond:
                ok = (
                    at == "camp"
                    and self.plan == what
                    and not self.has(what)
                    and not self.site
                    and self.pay(VILLAGE[what][0])
                )
                if ok:
                    self.plan = None
                if ok and self.works_on:
                    x, y, w, hh = VILLAGE[what][2]
                    self.begin_site(
                        h, "village", what, what, at, area, [(x + i, y + j) for i in range(w) for j in range(hh)], {}
                    )
            if not ok:
                self.tell(h, f"wanted to build {the(what)}, but something was missing", "fail")
                return True
            if self.works_on:
                self.keep_journal()
                self.tell(h, f"began to build {the(what)}")
                self.work_site(h)
                return True
            self.raise_it(h, what, area)
            self.tell(h, f"built {the(what)} at the camp, {VILLAGE[what][3]}!", "win")
            self.did("build", h, at, what, 1)
        elif a in ("build a shelter here", "build a bridge here"):
            kind = a.split()[2]
            with self.cond:
                name = self.bridge_at(at)
                ok = (
                    (self.can_shelter(at) if kind == "shelter" else name)
                    and not self.site
                    and self.pay(SHELTER if kind == "shelter" else BRIDGE)
                )
                more = (dict(at=at, **self.pitch(at)) if kind == "shelter" else dict(name=name)) if ok else {}
                if ok and self.works_on:
                    self.begin_site(
                        h,
                        kind,
                        kind,
                        name or f"shelter at the {at}",
                        at,
                        area,
                        [more["tent"], (more["tent"][0] + 1, more["tent"][1])]
                        if kind == "shelter"
                        else BRIDGES[name][1],
                        more,
                    )
            if not ok:
                self.tell(h, f"wanted to build a {kind}, but it was not possible any more", "fail")
                return True
            if self.works_on:
                self.keep_journal()
                self.tell(h, f"began to build {the(name) if name else 'a shelter'}")
                self.work_site(h)
                return True
            self.raise_it(h, kind, area, **more)
            self.tell(
                h,
                f"built a shelter at the {at}: the fire there never goes out"
                if kind == "shelter"
                else f"built the {name}: a new way over the water",
                "win",
            )
            self.did("build", h, at, kind, 1)
        else:
            return False
        return True

    def raise_it(self, h, kind, area, **more):
        """The materials are paid: nothing may stop it from standing now, not even a restart."""
        with self.cond:
            b = self.new_thing(kind, area, h, **more)
            self.built.append(b)
            self.place_it(b)
            self.touch()
        self.keep_journal()
        self.busy_for(h, "building", 9)
        self.spend(h, 9, 4)

    def craft_state(self):
        cost, _, _, why = self.sheet(self.plan) if self.plan else ({}, 0, 0, 0)
        return dict(
            inventions=self.stamp(),
            plan=self.plan
            and dict(name=self.plan, why=why, cost=[[k, min(n, self.pack.get(k, 0)), n] for k, n in cost.items()]),
            left=len(VILLAGE) - sum(b["kind"] in VILLAGE for b in self.built),
            limit=self.limit(),
            cap=self.cap(),
            low=self.low(),
            tools=[
                dict(
                    kind=t["kind"],
                    left=t["left"],
                    of=t["of"],
                    word=relics.word(t["quality"]),
                    by=t["by"],
                    c235=t["c235"],
                    rune=runes.rune(t),
                )
                for t in self.tools
            ],
            built=[
                dict(
                    kind=b["kind"],
                    n=b["n"],
                    by=b["by"],
                    word=relics.word(b["quality"]),
                    c235=b["c235"],
                    rune=runes.rune(b),
                    area=b["area"],
                    name=b.get("name") or b.get("at"),
                    plot=VILLAGE[b["kind"]][2] if b["kind"] in VILLAGE else b.get("plot"),
                    cells=BRIDGES[b["name"]][1] if b.get("name") in BRIDGES else None,
                    fire=b.get("fire"),
                    tent=b.get("tent"),
                )
                for b in self.built
            ],
        )
