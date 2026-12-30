"""Work that takes time and can be watched. A building is paid for at once, but it rises in five stages, turn by turn, one hero building
and the other carrying; what is made at the bench goes through stages too. When the village is complete, the land gets houses: one in
each area. And the calmer day that goes with it: gather only what is needed, set out for a stroll now and then instead of all the time."""

import math, time

from heroworld.atlas import land
from heroworld.things import relics
from heroworld.game.husbandry import AREA
from heroworld.game.eras import ERAS, raising
from heroworld.atlas.land import FIND_AT, LAND, NODES, SCREENS, SPOTS, SOLID, SW, SH, area_at, route, tile

TURN, SPELL = 40, 3  # seconds of one turn of work; turns before they choose again
STAGES = (
    "marking out the ground",
    "setting up the frame",
    "raising the walls",
    "laying the roof",
    "finishing the inside",
)
AFTER = ("the ground is ready", "the frame stands", "the walls are up", "the roof is on")
TURNS = dict(village=30, lodge=135, shelter=6, bridge=12, era=60, stone=15)
PATIENCE, REST, STROLL, OUT, SLOW = (
    600,
    3600,
    7200,
    900,
    3,
)  # free time and working time take turns; pause between two houses; from one stroll to the next, and how long it lasts; how much slower the small things go
WHY = "so there is always a fire and a good bed there, and the land around it grows back faster"
#        by biome: the house, and what it takes
LODGES = {
    "meadow": ("barn", dict(planks=12, stone=6, reeds=4)),
    "forest": ("forest lodge", dict(planks=14, stone=6, glass=2)),
    "autumn": ("cider house", dict(planks=8, bricks=6, glass=2)),
    "marsh": ("reed house", dict(planks=8, reeds=12, clay=4)),
    "snow": ("snow cabin", dict(planks=14, stone=8, glass=2)),
    "coast": ("boathouse", dict(planks=12, reeds=6, metal=1)),
    "desert": ("well house", dict(bricks=12, planks=4, metal=1)),
}
KINDS = tuple(k for k, _ in LODGES.values())
MEND, TUNE = 3600, 2400
ERA_BUILDS = {k: v for e in ERAS.values() for k, v in e["build"].items()}


def ground_for(at, kept, w=3, h=3):
    """Room for a house near a place: its ground, a free row in front to work from, and a way around it. Its upper left tile, or None."""
    x0, y0 = SPOTS[at][0]
    cr = LAND[at]["area"]
    good = lambda c: tile(*c) in ".fuwna," and c not in kept
    for x, y in sorted(
        ((x0 + i, y0 + j) for i in range(-11, 10) for j in range(-9, 8)),
        key=lambda p: (abs(p[0] + 1 - x0) + abs(p[1] + 3 - y0), p),
    ):
        if area_at((x, y)) != cr or not (
            2 <= x % SW and x % SW + w + 1 < SW - 1 and 2 <= y % SH and y % SH + h + 1 < SH - 1
        ):
            continue
        block = {(x + i, y + j) for i in range(w) for j in range(h)}
        if not all(good(c) for c in block) or not all(good((x + i, y + h)) for i in range(-1, w + 2)):
            continue
        ring = {(x + i, y + j) for i in range(-1, w + 1) for j in range(-1, h + 1)} - block
        free = {c for c in ring if tile(*c) not in SOLID}
        seen, todo = set(), [(x, y + h)]
        while todo:
            c = todo.pop()
            if c not in seen and c in free:
                seen.add(c)
                todo += [(c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1)]
        if seen == free and route(SPOTS[at][0], (x, y + h)):
            return x, y
    return None


class Works:
    """The part of Game about long work. Uses its lock, clock, pack and helpers."""

    def works_setup(self, s, config=None):
        c = config if isinstance(config, dict) else {}
        self.works_on = config is not None and not c.get("off")
        o = s.get("works") if isinstance(s.get("works"), dict) else {}
        t = lambda k: o[k] if type(o.get(k)) in (int, float) else 0
        past = lambda k: {
            h: min(time.time(), v)
            if type(v := (o[k] if isinstance(o.get(k), dict) else {}).get(h)) in (int, float)
            else 0
            for h in self.h
        }
        self.works = dict(rest=t("rest"), mend=t("mend"), out=past("out"), tune=past("tune"))
        self.works_from = time.time()
        self.site = None
        self.site_aside = None  # a work of the age, begun before the ages were switched off: kept as it is
        for h in self.h:
            self.h[h]["work"] = None
        if (
            not self.plan
            and self.works_on
            and (self.lodge(s.get("plan")) or self.base() and s.get("plan") in ERA_BUILDS)
        ):
            self.plan = s["plan"]
        fine = lambda q: bool(
            isinstance(q, dict)
            and q.get("at") in LAND
            and q.get("kind") in relics.KINDS
            and q.get("cells")
            and q.get("turns")
        )
        of_age = lambda q: q.get("sort") in ("era", "stone")
        q, aside = o.get("site"), o.get("aside")
        if fine(q) and of_age(q) and not self.era_on:
            q, aside = None, q  # the ages are off: their work can be neither gone on with nor finished, so it waits
        if fine(aside) and of_age(aside):
            if self.era_on and not fine(q):
                q = aside  # the ages are back, and nothing else is being built: the work goes on where it stood
            else:
                self.site_aside = aside
        if not fine(q):
            return
        q["cells"] = [tuple(x) for x in q["cells"]]
        self.site = q
        if self.works_on:
            self.ground(q)
        else:
            self.finish()  # paid for: it stands, also when the long work is switched off

    def works_saved(self):
        return dict(works=dict(self.works, site=self.site, **({"aside": self.site_aside} if self.site_aside else {})))

    # --- time ------------------------------------------------------------------------------------
    def called(self):
        return bool(
            self.stop or self.phase != "roam" or self.urgent() or self.alarm() or self.inbox() or self.errands_call()
        )

    def linger(self, s):
        """A long moment that ends early when something calls them away. True if it was not cut short."""
        n = max(1, math.ceil(s / 2))
        for _ in range(n):
            if self.called():
                return False
            self.nap(s / n)
        return True

    def toil(self, h, doing, before, what, stages, each, **mark):
        """What is made by one hero, stage by stage. It is paid for and counts already, so being called away does no harm. `before`: how long it takes without this part."""
        if not self.works_on:
            return self.busy_for(h, doing, before)
        try:
            for i, stage in enumerate(stages):
                with self.cond:
                    self.h[h].update(doing=doing, work=dict(what=what, stage=stage, i=i, of=len(stages), **mark))
                    self.touch()
                if not self.linger(each):
                    break
        finally:
            with self.cond:
                self.h[h].update(doing="thinking", work=None)
                self.touch()

    # --- a house for every area ----------------------------------------------------------------------
    def lodge(self, name):
        """What is behind the name of a house: "Toadmire reed house". None if there is no such thing to build."""
        for cr, s in SCREENS.items():
            if (
                cr != (0, 0)
                and not s.get("world")
                and not s.get("era")
                and s["biome"] in LODGES
                and name == f"{s['name']} {LODGES[s['biome']][0]}"
            ):
                return dict(name=name, area=cr, kind=LODGES[s["biome"]][0], cost=LODGES[s["biome"]][1])

    def lodge_in(self, cr):
        return next((b for b in self.built if b["kind"] in KINDS and tuple(b["area"]) == tuple(cr)), None)

    def lodge_at(self, p):
        return next((b for b in self.built if b["kind"] in KINDS and b.get("at") == p), None)

    def works_taken(self):
        from heroworld.game.craft import BRIDGES

        out = {
            tuple(c)
            for d in [*self.camps.values(), *(b for b in self.built if b.get("tent"))]
            for c in (d["fire"], d["tent"], (d["tent"][0] + 1, d["tent"][1]))
        }
        return (
            out
            | {c for _, cells in BRIDGES.values() for c in cells}
            | set(FIND_AT.values())
            | {tuple(c) for p in NODES.values() for cells in p.values() for c in cells}
            | self.era_cells()
            | self.neigh_cells()
            | {tuple(s) for k, v in SPOTS.items() if k != "site" for s in v}
        )

    _sites = (None, {})

    def lodge_place(self, cr):
        """(place, ground) for the house of an area, or None. Looked for again only when something was built, pitched or cleared."""
        key = (len(self.built), len(self.inventions), len(self.camps), len(SCREENS), len(self.farm["pens"]))
        if self._sites[0] != key:
            self._sites = (key, {})
        if cr not in self._sites[1]:
            kept = self.works_taken()
            self._sites[1][cr] = next(
                ((p, c) for p in SCREENS[cr]["places"] if p in LAND for c in [ground_for(p, kept)] if c), None
            )
        return self._sites[1][cr]

    def lodges(self):
        """The houses that can be planned now, three at most, the nearest to home first."""
        if (
            not self.works_on
            or self.plan
            or self.site
            or self.projects()
            or self.home_job()
            or self.farm_job()
            or self.era_jobs()
            or time.time() - self.works["rest"] < REST / self.speed
        ):
            return []
        out = []
        for cr in sorted(
            (c for c in self.known if c in SCREENS and c != (0, 0) and not self.lodge_in(c)),
            key=lambda c: (abs(c[0]) + abs(c[1]), c),
        ):
            if cr == AREA and self.farm_state() and len(self.farm["pens"]) < 4:
                continue  # the pens come first
            n = f"{SCREENS[cr]['name']} {LODGES.get(SCREENS[cr]['biome'], ('?',))[0]}"
            if self.lodge(n) and self.lodge_place(cr):
                out.append(n)
            if len(out) == 3:
                break
        return out

    def sheet(self, plan):
        """(materials, what must stand first, plot, good for) of anything that can be planned."""
        from heroworld.game.craft import VILLAGE

        if plan in ERA_BUILDS:
            c, _, _, why = ERA_BUILDS[plan]
            return c, None, None, why
        return VILLAGE[plan] if plan in VILLAGE else (self.lodge(plan)["cost"], None, None, WHY)

    def plan_place(self):
        """Where the planned building goes up."""
        from heroworld.game.craft import VILLAGE

        if not self.plan or self.plan in VILLAGE:
            return "camp"
        if self.plan in ERA_BUILDS:
            return self.base() or "camp"
        q = self.lodge_place(self.lodge(self.plan)["area"])
        return q[0] if q else "camp"

    # --- the building site ---------------------------------------------------------------------------
    def ground(self, q):
        """The site takes its ground, and two tiles beside it are where they work from."""
        if q["sort"] in ("village", "lodge", "era", "stone"):
            land.put(q["cells"], "X")
        cells = set(q["cells"])
        xs, ys = [c[0] for c in cells], [c[1] for c in cells]
        low = max(ys) + 1
        start = SPOTS[q["at"]][0]
        near = (
            [(x, low) for x in range(min(xs), max(xs) + 1)]
            + sorted(
                (x, y)
                for x in range(min(xs) - 1, max(xs) + 2)
                for y in range(min(ys) - 1, low + 1)
                if (x, y) not in cells and y != low
            )
            + [(min(xs) - 1, low), (max(xs) + 1, low)]
        )
        ok = [c for c in near if tile(*c) not in SOLID and route(start, c)] if q["sort"] != "bridge" else []
        a = ok[0] if ok else SPOTS[q["at"]][0]
        b = next((c for c in ok[::-1] if c[1] == a[1] and c[0] >= a[0] + 2 and c[0] <= max(xs)), None) or next(
            (c for c in ok if abs(c[0] - a[0]) + abs(c[1] - a[1]) > 1), SPOTS[q["at"]][1]
        )
        SPOTS["site"] = (tuple(a), tuple(b))
        q["run"] = next(
            (
                n
                for n in (3, 2, 1)
                if all(
                    tile(b[0] + i, b[1]) not in SOLID
                    and tile(b[0] + i, b[1]) != "~"
                    and area_at((b[0] + i, b[1])) == area_at(b)
                    for i in range(1, n + 1)
                )
            ),
            0,
        )

    def begin_site(self, h, sort, kind, name, at, area, cells, more):
        """Call with the lock held and the materials paid. Written down at once: a restart does not lose it."""
        self.site = dict(
            sort=sort,
            kind=kind,
            name=name,
            at=at,
            area=list(area),
            cells=[tuple(c) for c in cells],
            by=h,
            done=0,
            turns=TURNS[sort],
            more=more,
            t=time.time(),
            crew={x: 0 for x in self.h},
        )
        self.ground(self.site)
        self.touch()

    def finish(self):
        q, self.site = self.site, None
        if q["sort"] == "stone":
            self.era_finish(q)
            return q
        b = self.new_thing(
            q["kind"], tuple(q["area"]), max(q["crew"], key=lambda h: (q["crew"][h], h == q["by"])), **q["more"]
        )
        self.built.append(b)
        self.place_it(b)
        SPOTS.pop("site", None)
        if q["sort"] == "lodge":
            self.works["rest"] = time.time()
        return q

    def stage(self, q=None):
        q = q or self.site
        return min(4, q["done"] * 5 // q["turns"])

    def stages(self, q=None):
        q = q or self.site
        return raising(q["more"].get("era", 1)) if q["sort"] == "stone" else STAGES

    def the_site(self):
        n = self.site["name"]
        return n if "'s cottage" in n else "the " + n

    # --- what is possible --------------------------------------------------------------------------------
    def works_options(self, h, at):
        if not self.works_on or self.weary(h):
            return []
        out = [f"work on {self.the_site()}"] if self.site and self.site["at"] == at else []
        now = time.time()
        if (
            at == "camp"
            and self.has("workbench")
            and self.pack.get("wood")
            and any(t["left"] < 0.6 * t["of"] for t in self.tools)
            and now - self.works["mend"] >= MEND / self.speed
        ):
            out.append("mend the tools")
        if self.fire(at) and now - self.works["tune"][h] >= TUNE / self.speed:
            out.append("play a tune by the fire")
        return out + ([f"plan the {n}" for n in self.lodges()] if at == "camp" else [])

    def works_goals(self, h):
        if not self.works_on:
            return []
        if self.site:
            return [self.site["at"]]
        if self.plan and self.afford(self.sheet(self.plan)[0]):
            return [self.plan_place()]
        if self.era_goals(h):
            return self.era_goals(h)
        return ["camp"] if self.lodges() else []

    def works_must(self, h):
        """Ten minutes of free time, ten minutes of work, in turns, as long as there is something to build."""
        me = self.h[h]
        at = me["place"]
        if (
            not self.works_on
            or me["energy"] < 30
            or me["food"] < 35
            or (time.time() - self.works_from) * self.speed % (2 * PATIENCE) < PATIENCE
        ):
            return None
        go = [p for p in self.works_goals(h) if p and p != at]
        do = [a for a in self.works_options(h, at) if a.startswith(("work on", "plan"))] + [
            a for a in self.era_options(h, at) if a.startswith(("practise", "plan", "raise"))
        ]
        if (self.plan or self.era_cost()) and not self.site:
            need, make = self.need()
            do += [
                a
                for a in self.craft_options(h, at) + [x for x in self.era_options(h, at) if x.startswith("make ")]
                if self.plan
                and a.startswith(("build the " + self.plan, "build " + self.plan))
                or a.startswith("make ")
                and a.removeprefix("make ").removeprefix("a ") in make
            ]
            do += [
                a
                for a in self.offers(at)
                if self.gives(a) in need and self.ready(at, a) and self.inv.count(self.gives(a), h) < self.limit()
            ]
            if not go:
                go = [
                    p
                    for p in self.craft_goals(
                        h, at, lambda p, items: any(self.gives(a) in items and self.ready(p, a) for a in self.offers(p))
                    )
                    if p and p != at
                ]
        if not do and not go:
            return None
        return (
            [a for a in self.farm_options(h, at) if a.startswith("look after")]
            + (do or [f"go to the {p}" for p in go])
            + (["rest a while"] if me["energy"] < 65 else [])
        )

    def gives(self, a):
        from heroworld.game.wild import GIVES

        return GIVES[a][0]

    def works_view(self, h):
        if not self.works_on:
            return ""
        q, at = self.site, self.h[h]["place"]
        if q:
            return (
                f"\nYou two are building {self.the_site()}, {self.stages()[self.stage()]} ({100 * q['done'] // q['turns']} percent done). "
                + (
                    f"The building site is right here: work on {self.the_site()}."
                    if q["at"] == at
                    else f"Go to the {q['at']} and work on it."
                )
            )
        if self.lodges():
            return (
                "\nThe next building job is waiting: each area of the land gets a house, "
                + WHY
                + ". "
                + (
                    "Choose which one comes next, here at the camp: "
                    + " or ".join(f"plan the {n}" for n in self.lodges())
                    + "."
                    if at == "camp"
                    else "Go to the camp and plan the next one."
                )
            )
        return ""

    def works_about(self, p):
        return [f"the building site of {self.the_site()}"] if self.site and self.site["at"] == p else []

    # --- a calmer day ---------------------------------------------------------------------------------------
    def wanted(self, item):
        return not self.works_on or item in self.need()[0] or self.pack.get(item, 0) < self.cap() / 8

    def strolling(self, h):
        """Out for a stroll, or free to begin one."""
        t = (time.time() - self.works["out"][h]) * self.speed
        return not self.works_on or t < OUT or t >= STROLL

    def stroll(self, h, to):
        """They set out for a place nobody needs: that is the stroll for the next two hours."""
        if (
            self.works_on
            and to in LAND
            and LAND[to]["area"] != LAND[self.h[h]["place"]]["area"]
            and (time.time() - self.works["out"][h]) * self.speed >= STROLL
            and to not in self.wild_goals(h)
            and to != "camp"
        ):
            self.works["out"][h] = time.time()

    # --- doing it -------------------------------------------------------------------------------------------
    def works_do(self, h, a):
        at = self.h[h]["place"]
        if a.startswith("work on ") and self.works_on:
            self.work_site(h, a)
        elif a.startswith("plan the ") and self.lodge(a[9:]):
            with self.cond:
                ok = at == "camp" and a[9:] in self.lodges()
                if ok:
                    self.plan = a[9:]
            self.tell(
                h,
                f"drew up a plan: {a[5:]}, {WHY}" if ok else "wanted to plan something, but there was a plan already",
                "act" if ok else "fail",
            )
            self.toil(h, "crafting", 2, a[5:], ("drawing the plan",), 12)
        elif a.startswith("build the ") and self.lodge(a[10:]):
            with self.cond:
                q = self.lodge(a[10:])
                p = self.lodge_place(q["area"])
                ok = (
                    self.works_on
                    and self.plan == q["name"]
                    and not self.site
                    and p
                    and p[0] == at
                    and self.pay(q["cost"])
                )
                if ok:
                    (x, y) = p[1]
                    self.plan = None
                    self.begin_site(
                        h,
                        "lodge",
                        q["kind"],
                        q["name"],
                        at,
                        q["area"],
                        [(x + i, y + j) for i in range(3) for j in range(3)],
                        dict(at=at, name=q["name"], plot=[x, y, 3, 3]),
                    )
            if not ok:
                self.tell(h, f"wanted to build {a[6:]}, but something was missing", "fail")
                return True
            self.keep_journal()
            self.tell(h, f"began to build {a[6:]}")
            self.work_site(h)
        elif a == "mend the tools" and self.works_on:
            with self.cond:
                ok = a in self.works_options(h, at) and self.put("wood", -1)
                if ok:
                    self.works["mend"] = time.time()
                    for t in self.tools:
                        t["left"] = min(t["of"], t["left"] + math.ceil(t["of"] / 5))
            if not ok:
                self.tell(h, "wanted to mend the tools, but it was not needed any more", "fail")
                return True
            self.toil(
                h, "crafting", 6, "the tools", ("sharpening the blades", "fitting new handles", "oiling everything"), 25
            )
            self.spend(h, 3, 2)
            self.tell(h, "mended the tools: they will last longer")
            self.did("mend", h, at, "tools", len(self.tools))
        elif a == "play a tune by the fire" and self.works_on:
            with self.cond:
                ok = a in self.works_options(h, at)
                self.works["tune"][h] = time.time() if ok else self.works["tune"][h]
            if not ok:
                self.tell(h, "wanted to play a tune, but it was not the moment for it", "fail")
                return True
            self.toil(h, "making music", 6, "a tune", ("tuning up", "playing", "playing"), 18)
            self.spend(h, -8, 1)
            self.tell(h, "played a tune by the fire")
            self.did("tune", h, at, "tune", 1)
        else:
            return False
        return True

    def work_site(self, h, a=None):
        """A few turns at the building site. The one who comes second carries."""
        q, me, o = self.site, self.h[h], self.h[self.other(h)]
        if not q or me["place"] != q["at"] or a and a != f"work on {self.the_site()}":
            self.tell(h, "wanted to go on building, but there was nothing left to do", "fail")
            return
        i = list(self.h).index(h)
        if tuple(me["pos"]) != SPOTS["site"][i] and not self.walk(h, "site", q["at"], q["at"]):
            self.tell(h, "could not get to the building site", "fail")
            return
        try:
            for _ in range(SPELL):
                with self.cond:
                    if self.site is not q:
                        break
                    me.update(
                        doing="carrying" if o["doing"] == "building" and (o["work"] or {}).get("site") else "building",
                        work=dict(
                            site=True, what=q["name"], stage=self.stages(q)[self.stage(q)], i=self.stage(q), of=5
                        ),
                    )
                    self.touch()
                if not self.linger(TURN):
                    break
                done = now = None
                with self.cond:
                    if self.site is not q:
                        break
                    was = self.stage(q)
                    q["done"] += 1
                    q["crew"][h] += 1
                    if q["done"] >= q["turns"]:
                        done = self.finish()
                    elif self.stage(q) != was and q["sort"] != "stone":
                        now = AFTER[was]
                self.spend(h, 2.5, 1.2)
                self.keep_journal()
                if done:
                    self.finished_site(h, done)
                    break
                if now:
                    self.tell(
                        h,
                        f"and {self.other(h)} are building {self.the_site()}: {now}"
                        if min(q["crew"].values())
                        else f"is building {self.the_site()}: {now}",
                        "win",
                    )
                if me["energy"] < 25 or me["food"] < 25 or self.scene_on():
                    break
        finally:
            with self.cond:
                me.update(doing="thinking", work=None)
                self.touch()

    def finished_site(self, h, q):
        both = "and " + self.other(h) + " " if min(q["crew"].values()) else ""
        at = q["at"]
        if q["sort"] in ("era", "stone"):
            return self.era_told(h, q, both)
        if q["sort"] == "lodge":
            self.deed("small", f"house-{q['name']}")
        text = dict(
            village=f"built {'' if chr(39) + 's cottage' in q['name'] else 'the '}{q['name']} at the camp, {self.sheet(q['kind'])[3] if q['sort'] == 'village' else ''}!",
            lodge=f"built the {q['name']}, {WHY}!",
            shelter=f"built a shelter at the {at}: the fire there never goes out",
            bridge=f"built the {q['name']}: a new way over the water",
        )[q["sort"]]
        self.tell(h, both + text, "win")
        self.did("build", h, at, q["kind"], 1)

    def works_state(self):
        if not self.works_on:
            return None
        q = self.site
        xs, ys = ([c[k] for c in q["cells"]] for k in (0, 1)) if q else ((), ())
        return dict(
            houses=sum(b["kind"] in KINDS for b in self.built),
            of=sum(c != (0, 0) and not s.get("world") and not s.get("era") for c, s in SCREENS.items()),
            site=q
            and dict(
                sort=q["sort"],
                kind=q["kind"],
                name=q["name"],
                at=q["at"],
                area=q["area"],
                plot=[min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1],
                cells=q["cells"],
                done=q["done"],
                turns=q["turns"],
                stage=self.stages()[self.stage()],
                run=q.get("run", 0),
                fire=q["more"].get("fire"),
            ),
        )
