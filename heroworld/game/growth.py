"""The mainland grows with the village. Every few things built or invented earn one new area next to the known land; the heroes choose where, by
opening a trail at its edge, and then go and see what lies there. One at a time: the next trail waits until they have set foot in the last area."""

import random, time

from heroworld.atlas import land, worldgen
from heroworld.atlas.land import LAND, SCREENS, SPOTS, SW, SH

PATIENCE = 600
WAYS = {(-1, 0): "west", (1, 0): "east", (0, -1): "north", (0, 1): "south"}
C0, C1, R0, R1 = worldgen.BOUNDS
F0, F1, G0, G1 = worldgen.FIRST_LAND
FIRST = (F1 - F0 + 1) * (G1 - G0 + 1)
MOST = (C1 - C0 + 1) * (R1 - R0 + 1)


class Growth:
    """The part of Game about opening new land. Uses its lock, clock and helpers."""

    def growth_setup(self, s, config=None):
        c = config if isinstance(config, dict) else {}
        ok = lambda v, a, b: type(v) in (int, float) and a <= v <= b
        o = s.get("growth") if isinstance(s.get("growth"), dict) else {}
        self.growth_on = config is not None and not c.get("off")
        self.growth_every = int(c["points"]) if ok(c.get("points"), 1, 1000) else 5
        self.growth_rest = 3600 * (c["rest_hours"] if ok(c.get("rest_hours"), 0, 1000) else 8) / self.speed
        self.growth = dict(t=min(time.time(), o["t"]) if type(o.get("t")) in (int, float) else 0)

    def growth_saved(self):
        return dict(growth=self.growth)

    # --- how far they are ------------------------------------------------------------------------
    def points(self):
        from heroworld.game.craft import VILLAGE
        from heroworld.game.works import KINDS as HOUSES
        from heroworld.game.eras import KINDS as ERA_KINDS

        return (
            len({b["kind"] for b in self.built if b["kind"] in VILLAGE})
            + len(self.inventions)
            + len(self.farm["pens"])
            + sum(b["kind"] in HOUSES + ERA_KINDS for b in self.built)
        )

    def mainland(self):
        return {cr for cr, s in SCREENS.items() if not s.get("world")}

    def opened(self):
        return max(0, len(self.mainland()) - FIRST)

    def unseen(self):
        return sorted(self.mainland() - self.known) if self.growth_on else []

    def trails(self):
        """Where new land can be opened: the nearest spot to home in each direction, three at most. The same until one of them is opened."""
        have = self.mainland()
        best = {}
        seed = land.ATLAS["seed"]
        if len(have) != getattr(self, "_trails", (0,))[0]:
            for c, r in sorted(have):
                for (i, j), way in WAYS.items():
                    n = (c + i, r + j)
                    if n in have or n in SCREENS or not (C0 <= n[0] <= C1 and R0 <= n[1] <= R1):
                        continue
                    k = (way == "south", max(abs(n[0]), abs(n[1])), random.Random(f"{seed}:trail:{n}:{way}").random())
                    if way not in best or k < best[way][0]:
                        best[way] = (k, n, (c, r))
            out, cells = [], set()
            for way, (k, n, cr) in sorted(best.items(), key=lambda x: x[1][0]):
                if n in cells:
                    continue
                i, j = n[0] - cr[0], n[1] - cr[1]
                ex, ey = (cr[0] + 0.5 + i / 2) * SW, (cr[1] + 0.5 + j / 2) * SH
                cells.add(n)
                out.append(
                    dict(
                        cell=n,
                        area=cr,
                        way=way,
                        at=min(
                            SCREENS[cr]["places"],
                            key=lambda p: (abs(SPOTS[p][0][0] - ex) + abs(SPOTS[p][0][1] - ey), p),
                        ),
                    )
                )
            self._trails = (len(have), out[:3])
        return self._trails[1]

    def trail_ready(self):
        return (
            self.growth_on
            and self.points() // self.growth_every > self.opened()
            and not self.unseen()
            and time.time() - self.growth["t"] >= self.growth_rest
            and not self.era_full()
            and bool(self.trails())
        )

    # --- what is possible -------------------------------------------------------------------------
    def growth_options(self, h, at):
        if self.h[h]["energy"] < 25 or not self.trail_ready():
            return []
        return [f"open the trail {t['way']}" for t in self.trails() if t["at"] == at]

    def growth_goals(self, h):
        """New land nobody has seen yet, for both of them; or the start of a trail, for one."""
        if not self.growth_on:
            return []
        new = self.unseen()
        at = self.h[h]["place"]
        if new:
            return [self.near(at, lambda p: LAND[p]["area"] in new)]
        t = {x["at"] for x in self.trails()} if self.trail_ready() else set()
        return [self.near(at, lambda p: p in t)] if t and at not in t and self.h[self.other(h)]["dest"] not in t else []

    waits = 0

    def growth_must(self, h):
        """What has waited ten minutes is done next: for the ten minutes after that there is little else on offer, then they are free again."""
        go, me = (self.growth_goals(h) if self.growth_on else []), self.h[h]
        can = self.growth_options(h, me["place"]) if self.growth_on else []
        now = time.time()
        if not (self.growth_on and (self.unseen() or self.trail_ready())):
            self.waits = 0
            return None
        self.waits = self.waits or now
        since = (now - self.waits) * self.speed % (2 * PATIENCE)
        if since < PATIENCE or me["energy"] < 35 or me["food"] < 35 or not (can or go and go[0]):
            return None
        return (
            [a for a in self.farm_options(h, me["place"]) if a.startswith("look after")]
            + (can or [f"go to the {go[0]}"])
            + ["rest a while"]
        )

    def growth_view(self, h):
        if not self.growth_on:
            return ""
        go = [p for p in self.growth_goals(h) if p]
        can = self.growth_options(h, self.h[h]["place"])
        new = self.unseen()
        if new:
            return f"\nNew land has been opened: {SCREENS[new[0]]['words']}. Nobody has ever been there." + (
                f" Go to the {go[0]} and be the first to see it." if go else ""
            )
        if can:
            return f"\nThe village has grown enough to open new land, and the overgrown old way begins right here. Nobody knows what lies beyond: {' or '.join(can)}."
        if go:
            t = next(x for x in self.trails() if x["at"] == go[0])
            return f"\nThe village has grown enough to open new land. Go to the {go[0]}: a trail {t['way']} can be opened there."
        return ""

    def growth_about(self, p):
        if not self.growth_on:
            return []
        return (
            ["new land nobody has seen"]
            if LAND[p]["area"] in self.unseen()
            else [f"a trail {t['way']} can be opened" for t in self.trails() if t["at"] == p]
            if self.trail_ready()
            else []
        )

    # --- doing it -----------------------------------------------------------------------------------
    def growth_do(self, h, a):
        if not a.startswith("open the trail "):
            return False
        at = self.h[h]["place"]
        if a not in self.growth_options(h, at):
            self.tell(h, "wanted to open a trail, but it was not the time for it any more", "fail")
            return True
        self.busy_for(h, "opening a trail", 12)
        with self.cond:
            t = (
                next((x for x in self.trails() if a.endswith(" " + x["way"]) and x["at"] == at), None)
                if self.trail_ready() and self.phase == "roam"
                else None
            )
            s = None
            if t:
                self.growth["t"] = time.time()  # also when it fails: no trying again every minute
                try:
                    new = worldgen.add(
                        land.ATLAS, *t["cell"], busy=land.built() | self.era_cells() | self.neigh_cells()
                    )
                    self.era_mark(new, t["cell"])
                    if self.save:
                        worldgen.save(
                            self.root / "atlas.json", new
                        )  # on disk first: what the journal says must be there after a restart
                    land.extend(new)
                    s = SCREENS[t["cell"]]
                except (RuntimeError, OSError) as e:
                    print("no trail", t, repr(e), flush=True)
            self.touch()
        if not s:
            self.tell(
                h,
                "found the old way blocked and turned back"
                if t
                else "wanted to open a trail, but it was not the time for it any more",
                "fail",
            )
            self.keep_journal()
            return True
        self.spend(h, 12, 4)
        self.keep_journal()
        self.tell(h, f"opened a trail {t['way']} of {SCREENS[t['area']]['name']}. Beyond it lies {s['words']}", "win")
        self.did("trail", h, at, s["name"], 1)
        return True

    def growth_state(self):
        if not self.growth_on:
            return None
        n, new = self.opened(), self.unseen()
        ready = self.trail_ready()
        return dict(
            areas=len(SCREENS),
            wait=round(max(0, self.growth["t"] + self.growth_rest - time.time())),
            opened=n,
            most=MOST - FIRST,
            points=self.points(),
            next=(n + 1) * self.growth_every,
            new=[dict(at=c, name=SCREENS[c]["name"]) for c in new],
            trails=[
                dict(cell=t["cell"], way=t["way"], area=SCREENS[t["area"]]["name"], place=t["at"])
                for t in self.trails()
            ]
            if ready
            else [],
            full=not self.trails(),
            age=self.era_full(),
        )
