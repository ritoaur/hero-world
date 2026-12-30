"""The eras. The land the world began with belongs to none of them and stays as it is. Every area opened after that belongs to the era it was
opened in, for good. In the first one that has room the heroes settle: they learn the old skills by doing them, put up the buildings of the era,
and raise its great work. The era ends when enough real work was finished, its things stand, and its land is open; never by one of these alone.
Deeds are written to deeds.jsonl, once for each finished thing, like the coins."""

import json, re, time

from heroworld.atlas import land, worldgen
from heroworld.atlas.land import LAND, SCREENS, SPOTS, SOLID, SW, SH, tile

DEEDS = {"news": 4, "desk": 5, "boss": 6, "sweep": 3, "build": 4, "great": 10, "small": 1, "gauges": 1}
A_DAY = 10  # small things count this often in a day (UTC)
LESSONS, REST, STONE_REST = (
    3,
    3600,
    4 * 3600,
)  # rounds until a skill is learnt; from one step of the settlement to the next; from one stone to the next
HOME_GATE = "standing stone"
TREES = "TPONK"
ERAS = {
    1: dict(
        name="Prehistory",
        deeds=60,
        areas=8,
        stand=2,
        #      what they practise, what one round takes, its stages, what comes of it
        learn={
            "fire": (
                "keeping a fire the old way",
                dict(wood=3),
                ("gathering dry moss", "twirling the stick", "blowing on the spark"),
                "a hearth burns at the settlement day and night",
            ),
            "flint": (
                "knapping flint",
                dict(stone=3),
                ("choosing a good stone", "striking off flakes", "trimming the edge"),
                "they can make flint there now",
            ),
            "hides": (
                "working hides",
                dict(meat=2),
                ("scraping the skin", "stretching it on poles", "smoking it over the fire"),
                "they can make hides there now",
            ),
            "painting": (
                "painting on stone",
                dict(clay=2, berries=2),
                ("grinding the colours", "blowing the first handprint", "drawing a running deer"),
                "they can keep what they learn on a wall now",
            ),
        },
        #      cost, the skill it needs, tiles wide and high, what it is good for
        build={
            "hide tent": (dict(wood=8, hides=6, flint=2), "hides", (4, 3), "to sleep warm in the new land"),
            "knapping place": (dict(wood=6, stone=8, flint=2), "flint", (4, 3), "so flint and hides come out better"),
            "painted cave": (
                dict(stone=14, clay=6, flint=2),
                "painting",
                (4, 3),
                "to paint on its wall what they find out for the Desk",
            ),
            "signal rock": (dict(stone=10, wood=4, hides=2), "hides", (4, 3), "to drum the news across the land"),
        },
        great=("stone circle", 12, dict(stone=6, wood=2), (8, 5)),
        #      which building serves what, and their words for what is done there: every era has its own
        bed="hide tent",
        bench="knapping place",
        study="painted cave",
        news="signal rock",
        say=dict(
            part="raise a stone for the {name}",
            part_no="wanted to raise a stone, but it was not the moment for it",
            part_began="began to raise stone {i} of {n} for the {name}",
            part_done="raised stone {i} of {n} of the {name}",
            part_last="raised the last stone: the {name} is complete!",
            raising=(
                "digging the pit",
                "dragging the stone",
                "tipping it in",
                "pulling it upright",
                "packing the earth",
            ),
            tell="drum the news from the signal rock",
            telling="drumming",
            tell_stages=("calling for silence", "drumming", "drumming"),
            tell_no="wanted to drum the news, but there was none",
            told="drummed out the news from the signal rock",
            untold="A finished news reel has not been drummed out yet",
            seek="seek the answer at the painted cave",
            seeking="at the painted cave",
            kept="where every note becomes a painting",
            rush="Something must be found out right away. To the painted cave!",
            dance="dancing in the circle",
        ),
    )
}
GOODS = {
    "flint": (dict(stone=2), 2, "@flint"),
    "hides": (dict(meat=2), 2, "@hides"),
}  # made at the settlement, by those who have learnt it
MAKING = {
    "flint": ("choosing a good stone", "striking off flakes", "trimming the edge"),
    "hides": ("scraping the skin", "stretching it on poles", "smoking it over the fire"),
}
from heroworld.game.era2_table import ERA2, GOODS2, MAKING2

from heroworld.game.era3_table import ERA3, GOODS3, MAKING3

ERAS[2] = ERA2
GOODS.update(GOODS2)
MAKING.update(MAKING2)
ERAS[3] = ERA3
GOODS.update(GOODS3)
MAKING.update(MAKING3)
DRAWN = 3  # the last era the page can draw. An era whose rules are here but whose pictures are not does not begin:
#            the world waits at the feast's end, as it does when there is no next era at all
ready = lambda n: n in ERAS and n <= DRAWN
KINDS = tuple(k for e in ERAS.values() for k in (*e["build"], e["great"][0]))
BEDS = {e["bed"] for e in ERAS.values()}
BENCH = {k: e["bench"] for e in ERAS.values() for k in e["learn"] if k in GOODS}  # where a good comes out better
SEEK = tuple(e["say"]["seek"] for e in ERAS.values())
raising = lambda n: ERAS[n if n in ERAS else 1]["say"]["raising"]


def layout(cr, sizes, kept):
    """Ground for a whole settlement in one area: {thing: (x, y, w, h)} and the trees that must go. Around every plot stays a row to walk on. None if it does not fit."""
    s = SCREENS[cr]
    p = next(iter(s["places"]))
    x0, y0 = SPOTS[p][0]
    soft = worldgen.BIOMES[s["biome"]][0] + ",mg+"
    low = 12 if s["biome"] == "coast" else SH - 2
    ok = lambda c: c not in kept and (tile(*c) in soft or tile(*c) in TREES)

    def fit(order):
        plots, blocks, rings, clear = {}, set(), set(), set()
        for n in order:
            w, h = sizes[n]
            best = None
            for x, y in sorted(
                ((cr[0] * SW + i, cr[1] * SH + j) for i in range(2, SW - w - 2) for j in range(3, low - h)),
                key=lambda q: (abs(q[0] + w / 2 - x0) + 1.4 * abs(q[1] + h - y0), q),
            ):
                b = {(x + i, y + j) for i in range(w) for j in range(h)}
                if b & (rings | blocks) or not all(map(ok, b)):
                    continue
                r = {(x + i, y + j) for i in range(-1, w + 1) for j in range(-1, h + 1)} - b
                if r & blocks or not all(ok(c) or tile(*c) not in SOLID for c in r):
                    continue
                best = (x, y)
                blocks |= b
                rings |= r
                clear |= {c for c in r if tile(*c) in TREES}
                break
            if not best:
                return None
            plots[n] = (*best, w, h)
        return plots, sorted(clear)

    got = fit(list(sizes)) or fit(sorted(sizes, key=lambda n: -sizes[n][0]))
    return got and (p, *got)


def front(plot):
    """The two tiles before a plot where they stand to use it."""
    x, y, w, h = plot
    return ((x + (w - 1) // 2, y + h), (x + (w - 1) // 2 + 1, y + h))


class Eras:
    """The part of Game about the eras. Uses its lock, clock, pack and helpers."""

    def new_era(self, n):
        return dict(
            n=n,
            t=time.time(),
            area=None,
            place=None,
            plots={},
            clear=[],
            learnt={},
            stones=0,
            stone_t=0,
            rest=0,
            paintings=0,
            drum=0,
            feast=[],
            ended=0,
        )

    def era_setup(self, s, config=None):
        """Called when the bare land is back and nothing stands on it yet."""
        c = config if isinstance(config, dict) else {}
        self.era_on = config is not None and not c.get("off")
        self.era = None
        self.past = []
        self.deeds = []
        o = s.get("era") if isinstance(s.get("era"), dict) else None
        self.era_kept = s.get("era"), s.get("past", [])
        if not self.era_on:
            return
        keep = lambda q: dict(self.new_era(q["n"]), **{k: v for k, v in q.items() if k in self.new_era(1)})
        fine = lambda q: (
            isinstance(q, dict)
            and q.get("n") in ERAS
            and (not q.get("area") or tuple(q["area"]) in SCREENS and q.get("place") in LAND)
        )
        self.past = [keep(q) for q in s.get("past", []) if fine(q)]
        self.era = keep(o) if fine(o) else self.new_era(1)
        if self.era["ended"] and ready(self.era["n"] + 1):
            self.past.append(self.era)
            self.era = self.new_era(self.era["n"] + 1)  # the age ended before the next one was there
        if not o:  # the first time: what was opened beyond the first land is where the first era begins
            new = [
                cr
                for cr, a in SCREENS.items()
                if not a.get("world") and not a.get("era") and not worldgen.first_land(*cr)
            ]
            for cr in new:
                SCREENS[cr]["era"] = 1
            if new and self.save:
                worldgen.save(self.root / "atlas.json", land.ATLAS)
        self.read_deeds()
        for q in [*self.past, self.era]:
            self.era_ground(q)

    def era_saved(self):
        return (
            dict(era=self.era, past=self.past)
            if self.era_on
            else dict(era=self.era_kept[0], past=self.era_kept[1])
            if self.era_kept[0]
            else {}
        )

    def era_ground(self, q):
        if not q["area"]:
            return
        land.put([tuple(c) for c in q["clear"]], worldgen.BIOMES[SCREENS[tuple(q["area"])]["biome"]][0])
        for n in ("gate stone", "hearth"):
            x, y, w, h = q["plots"][n]
            land.put([(x, y)], "X")
        if q["stones"]:
            self.circle_ground(q)
        SPOTS[f"gate stone {q['n']}"] = front(q["plots"]["gate stone"])

    def circle_ground(self, q):
        x, y, w, h = q["plots"][ERAS[q["n"]]["great"][0]]
        land.put([(x + i, y + j) for i in range(w) for j in range(h)], "X")

    def era_cells(self):
        """Ground that is kept for the settlements: nothing else is put there, and no trail runs through it."""
        out = set()
        for q in [*self.past, self.era] if self.era_on else []:
            for x, y, w, h in q["plots"].values():
                out |= {(x + i, y + j) for i in range(w) for j in range(h + 1)}
        return out

    # --- deeds ---------------------------------------------------------------------------------------
    def read_deeds(self):
        f = self.root / "deeds.jsonl"
        for n, line in enumerate(f.read_text().splitlines() if f.exists() else [], 1):
            try:
                x = json.loads(line)
                assert (
                    isinstance(x["id"], str)
                    and x["kind"] in DEEDS
                    and x["era"] in ERAS
                    and type(x["points"]) is int
                    and isinstance(x["t"], (int, float))
                )
            except Exception as e:
                print(f"deeds.jsonl line {n} skipped:", repr(e), flush=True)
                continue
            if x["id"] not in {d["id"] for d in self.deeds}:
                self.deeds.append(x)

    def deed(self, kind, id):
        """Something was really finished. Counted once, for the era they are in."""
        if not getattr(self, "era_on", False) or kind not in DEEDS:
            return
        with self.cond:
            id = f"{kind}:{id}"
            day = lambda t: int(t // 86400)
            if (
                self.era["ended"]
                or any(d["id"] == id for d in self.deeds)
                or kind == "small"
                and sum(d["kind"] == "small" and day(d["t"]) == day(time.time()) for d in self.deeds) >= A_DAY
            ):
                return
            x = dict(id=id, kind=kind, points=DEEDS[kind], era=self.era["n"], t=time.time())
            if self.save:
                f = self.root / "deeds.jsonl"
                torn = f.exists() and f.stat().st_size and not f.read_bytes().endswith(b"\n")
                with open(f, "a") as o:
                    o.write("\n" * bool(torn) + json.dumps(x) + "\n")
                    o.flush()
            self.deeds.append(x)
            if kind == "news":
                self.era["drum"] += 1
            self.touch()

    def paid_deed(self, kind, id):
        """The coin book knows what is finished; the same event is a deed, also when the day's coins are used up."""
        self.deed("small" if kind == "invent" else kind, f"invent-{id}" if kind == "invent" else id)

    def score(self):
        return sum(d["points"] for d in self.deeds if d["era"] == self.era["n"])

    # --- the settlement --------------------------------------------------------------------------------
    def rules(self):
        return ERAS[self.era["n"]]

    def era_areas(self):
        return [cr for cr, s in SCREENS.items() if s.get("era") == self.era["n"]]

    def era_full(self):
        return bool(self.era_on and len(self.era_areas()) >= self.rules()["areas"])

    def era_mark(self, atlas, cr):
        if self.era_on:
            atlas["screens"][f"{cr[0]},{cr[1]}"]["era"] = self.era["n"]

    def base(self):
        return self.era["place"] if self.era_on else None

    def knows(self, k):
        return bool(
            self.era_on
            and (self.era["learnt"].get(k, 0) >= self.lessons(k) or any(k in ERAS[q["n"]]["learn"] for q in self.past))
        )

    def stands(self, kind):
        return any(b["kind"] == kind for b in self.built)

    def done_builds(self):
        return sum(self.stands(k) for k in self.rules()["build"])

    def era_fire(self, p):
        return bool(
            self.era_on
            and p
            and any(q["place"] == p and (q["ended"] or self.knows("fire")) for q in [*self.past, self.era])
        )

    def era_bed(self, p):
        return self.era_fire(p) and any(b["kind"] in BEDS and b.get("at") == p for b in self.built)

    def here_stands(self, kind):
        return any(b["kind"] == kind and b.get("at") == self.base() for b in self.built)

    def custom(self, k):
        """What this era calls it: the building for a use (bed, bench, study, news), or their words for what is done there."""
        r = ERAS[self.era["n"] if self.era_on and self.era else 1]
        return r[k] if k in r else r["say"][k]

    def study_place(self):
        return self.base() if self.era_on and self.here_stands(self.custom("study")) else None

    def era_look(self):
        """Once a second while they roam: the first area of the era they have seen, and that has the room, becomes their settlement."""
        if not self.era_on or self.era["area"] or self.era["ended"]:
            return
        with self.cond:
            for cr in self.era_areas():
                if cr not in self.known:
                    continue
                r = self.rules()
                sizes = {
                    "hearth": (1, 1),
                    "gate stone": (1, 1),
                    **{k: v[2] for k, v in r["build"].items()},
                    r["great"][0]: r["great"][3],
                }
                got = layout(cr, sizes, self.works_taken())
                if not got:
                    continue
                place, plots, clear = got
                self.era.update(
                    area=list(cr),
                    place=place,
                    plots={k: list(v) for k, v in plots.items()},
                    clear=[list(c) for c in clear],
                    rest=0,
                )
                self.era_ground(self.era)
                self.era_spots()
                self.touch()
                break
            else:
                return
        self.tell(
            "Village bell",
            f"A new age begins: {r['name']}. The heroes will settle at the {place}, and a gate stone there leads home",
            "win",
        )
        self.keep_journal()

    def era_spots(self):
        """Where they stand to use what has been built."""
        for q in [*self.past, self.era] if self.era_on else []:
            for n, p in q["plots"].items():
                if n in ("hearth",) or self.stands(n):
                    SPOTS[n] = front(p)

    def era_jobs(self):
        """What the settlement can do next: (action, what it takes), one or a few to choose from."""
        if not self.era_on or not self.base() or self.era["ended"]:
            return []
        r, q, now = self.rules(), self.era, time.time()
        out = []
        free = not self.plan and not self.site  # one building at a time; the old skills can be practised beside it
        if now - q["rest"] >= REST / self.speed:
            if not self.knows("fire"):
                return [(f"practise {r['learn']['fire'][0]}", r["learn"]["fire"][1])]
            begun = [k for k in r["learn"] if 0 < q["learnt"].get(k, 0) < self.lessons(k)]
            ready = [
                k
                for k, v in r["build"].items()
                if not self.stands(k) and self.knows(v[1]) and all(g not in v[0] or self.knows(g) for g in GOODS)
            ]
            out = [(f"plan the {k}", {}) for k in ready] if free and not begun else []
            out = out or [
                (f"practise {r['learn'][k][0]}", r["learn"][k][1])
                for k in begun or [k for k in r["learn"] if not self.knows(k)]
            ]
        name, parts, cost, _ = r["great"]
        if (
            not out
            and free
            and q["stones"] < parts
            and self.done_builds() >= r["stand"]
            and now - q["stone_t"] >= STONE_REST / self.speed
        ):
            out = [(self.custom("part").format(name=name), cost)]
        return out

    def era_cost(self):
        """Materials the next step takes: for the first choice that cannot be paid yet."""
        jobs = self.era_jobs()
        return dict(jobs[0][1]) if jobs and not any(self.afford(c) for _, c in jobs) else {}

    def feast_time(self):
        r = self.rules() if self.era_on else None
        return bool(
            r
            and self.base()
            and not self.era["ended"]
            and self.score() >= self.deeds_needed(r)
            and self.done_builds() >= r["stand"]
            and self.era["stones"] >= r["great"][1]
            and self.era_full()
        )

    # --- what is possible ---------------------------------------------------------------------------------
    def era_options(self, h, at):
        if not self.era_on or at != self.base() or self.weary(h):
            return []
        if self.feast_time() and h not in self.era["feast"]:
            return [f"join the feast at the {self.rules()['great'][0]}"]
        out = [a for a, c in self.era_jobs() if self.afford(c)]
        if self.era["drum"] and self.here_stands(self.custom("news")):
            out.append(self.custom("tell"))
        return out + [f"make {k}" for k in self.need()[1] if k in GOODS and self.can_make(k)]

    def era_goals(self, h):
        if not self.era_on or not self.base():
            return []
        at = self.h[h]["place"]
        if self.feast_time():
            return [self.base()] if h not in self.era["feast"] and at != self.base() else []
        want = (
            any(self.afford(c) for _, c in self.era_jobs())
            or self.era["drum"]
            and self.here_stands(self.custom("news"))
            or any(k in GOODS and self.can_make(k) for k in self.need()[1])
        )
        return [self.base()] if want and at != self.base() else []

    def era_must(self, h):
        """A feast does not wait, and one of them drums out a finished reel at once."""
        if not self.era_on or not self.base() or self.h[h]["energy"] < 20:
            return None
        if not self.feast_time():
            if not self.era["drum"] or not self.here_stands(self.custom("news")) or self.site and self.h[h]["work"]:
                return None
            at, o = self.h[h]["place"], self.h[self.other(h)]
            there = lambda q: self.base() in (q["dest"], q["place"])
            return (
                [self.custom("tell")]
                if at == self.base() and o["doing"] != self.custom("telling")
                else [f"go to the {self.base()}"]
                if at != self.base() and not there(o)
                else None
            )
        if h in self.era["feast"]:
            return None
        return self.era_options(h, self.h[h]["place"]) or [f"go to the {self.base()}"]

    def era_view(self, h):
        if not self.era_on or not self.base():
            return ""
        r, q, at = self.rules(), self.era, self.h[h]["place"]
        here = at == self.base()
        go = f"Go to the {self.base()}: "
        t = f"\nYou live in the age of {r['name']}. Your new settlement is " + (
            "right here."
            if here
            else f"at the {self.base()} in {SCREENS[tuple(q['area'])]['name']}; the gate stone takes you there quickly."
        )
        if self.feast_time():
            return t + (
                " Everything is done: today the age ends with a feast. "
                + ("Join it right here." if here else go + "the feast is waiting.")
                if h not in q["feast"]
                else " The feast is on."
            )
        jobs = [a for a, c in self.era_jobs() if self.afford(c)]
        cost = self.era_cost()
        if jobs:
            t += " The next step there: " + ("" if here else go) + " or ".join(jobs) + "."
        elif cost:
            t += (
                f" The next step there is to {self.era_jobs()[0][0]}. It takes "
                + ", ".join(f"{n} {k}" for k, n in cost.items())
                + "."
            )
        if q["drum"] and self.here_stands(self.custom("news")):
            t += f" {self.custom('untold')}: {self.custom('tell')}."
        return t

    def era_about(self, p):
        return [f"your settlement of {self.rules()['name']}"] if self.era_on and p == self.base() else []

    # --- doing it --------------------------------------------------------------------------------------------
    def go_to_spot(self, h, spot):
        if spot in SPOTS:
            self.walk(h, spot, self.h[h]["place"], spot)

    def step_done(self):
        self.era["rest"] = time.time()

    def era_do(self, h, a):
        if not self.era_on:
            return False
        at = self.h[h]["place"]
        r, q = self.rules(), self.era
        skill = next((k for k, v in r["learn"].items() if a == f"practise {v[0]}"), None)
        name, parts, cost, _ = r["great"]
        if skill:
            what, takes, stages, good = r["learn"][skill]
            with self.cond:
                ok = at == self.base() and a in [j for j, _ in self.era_jobs()] and self.pay(takes)
            if not ok:
                self.tell(h, f"wanted to practise {what}, but it was not the moment for it", "fail")
                return True
            self.go_to_spot(h, "hearth")
            self.toil(h, "practising", 8, what, stages, 35)
            self.spend(h, 5, 3)
            with self.cond:
                of = self.lessons(skill)  # one fewer for what they had mastered in a world before
                q["learnt"][skill] = n = min(of, q["learnt"].get(skill, 0) + 1)
                won = n == of and not q.get("won_" + skill)
                if won:
                    self.step_done()
            if n < of:
                self.tell(h, f"practised {what}: {n} of {of}" + (", and it comes back quickly" if of < LESSONS else ""))
            else:
                self.tell(h, f"has mastered {what}: {good}!", "win")
                self.did("discover", h, at, what, 1)
        elif a.startswith("plan the ") and a[9:] in r["build"]:
            with self.cond:
                ok = at == self.base() and a in [j for j, _ in self.era_jobs()]
                if ok:
                    self.plan = a[9:]
            self.tell(
                h,
                f"drew up a plan: {a[5:]}, {r['build'][a[9:]][3]}"
                if ok
                else "wanted to plan something, but there was a plan already",
                "act" if ok else "fail",
            )
            self.toil(h, "crafting", 2, a[5:], ("scratching the plan in the earth",), 12)
        elif a.startswith("build the ") and a[10:] in r["build"]:
            k = a[10:]
            with self.cond:
                ok = (
                    at == self.base()
                    and self.plan == k
                    and not self.site
                    and not self.stands(k)
                    and self.pay(r["build"][k][0])
                )
                if ok:
                    x, y, w, hh = q["plots"][k]
                    self.plan = None
                    self.begin_site(
                        h,
                        "era",
                        k,
                        k,
                        at,
                        tuple(q["area"]),
                        [(x + i, y + j) for i in range(w) for j in range(hh)],
                        dict(at=at, plot=[x, y, w, hh], era=q["n"]),
                    )
            if not ok:
                self.tell(h, f"wanted to build the {k}, but something was missing", "fail")
                return True
            self.start_site(h, f"began to build the {k}")
        elif a == self.custom("part").format(name=name):
            with self.cond:
                ok = at == self.base() and a in [j for j, _ in self.era_jobs()] and self.pay(cost)
                if ok:
                    x, y, w, hh = q["plots"][name]
                    q["stone_t"] = time.time()
                    self.begin_site(
                        h,
                        "stone",
                        name,
                        name,
                        at,
                        tuple(q["area"]),
                        [(x + i, y + j) for i in range(w) for j in range(hh)],
                        dict(at=at, plot=[x, y, w, hh], era=q["n"]),
                    )
            if not ok:
                self.tell(h, self.custom("part_no"), "fail")
                return True
            self.start_site(h, self.custom("part_began").format(i=q["stones"] + 1, n=parts, name=name))
        elif a == self.custom("tell"):
            with self.cond:
                n = q["drum"] if at == self.base() and self.here_stands(self.custom("news")) else 0
                q["drum"] = 0
            if not n:
                self.tell(h, self.custom("tell_no"), "fail")
                return True
            self.go_to_spot(h, self.custom("news"))
            self.toil(h, self.custom("telling"), 6, "the news", self.custom("tell_stages"), 20)
            self.spend(h, 3, 2)
            self.tell(h, f"{self.custom('told')}: {n} finished {'reel' if n == 1 else 'reels'}")
            self.did("tune", h, at, "news drum", n)
        elif a.startswith("join the feast"):
            self.feast(h, at)
        else:
            return False
        return True

    def start_site(self, h, text):
        self.keep_journal()
        self.tell(h, text)
        self.work_site(h)

    def era_finish(self, q):
        """A stone stands. Call with the lock held. The last one makes the great work whole."""
        e = self.era
        name, parts, *_ = self.rules()["great"]
        e["stones"] = min(parts, e["stones"] + 1)
        SPOTS.pop("site", None)
        if e["stones"] == parts and not self.stands(name):
            self.built.append(self.new_thing(name, tuple(q["area"]), q["by"], **q["more"]))
            self.era_spots()

    def era_told(self, h, q, both):
        r, e = self.rules(), self.era
        name, parts, *_ = r["great"]
        if q["sort"] == "era":
            self.step_done()
            self.era_spots()
            self.tell(h, f"{both}built the {q['kind']}, {r['build'][q['kind']][3]}!", "win")
            self.deed("build", f"{e['n']}:{q['kind']}")
            self.folk_came(e, q["kind"])
        elif e["stones"] < parts:
            self.tell(h, both + self.custom("part_done").format(i=e["stones"], n=parts, name=name), "win")
        else:
            self.tell(h, both + self.custom("part_last").format(name=name), "win")
            self.deed("great", f"{e['n']}:{name}")
            self.folk_came(e, name)
        self.did("build", h, q["at"], q["kind"], 1)

    def feast(self, h, at):
        r, q = self.rules(), self.era
        if at != self.base() or not self.feast_time() or h in q["feast"]:
            self.tell(h, "came for the feast, but it was over", "fail")
            return
        self.go_to_spot(h, r["great"][0])
        self.toil(
            h,
            "feasting",
            10,
            "the feast",
            ("lighting the torches", "sharing the meal", "telling the old stories", self.custom("dance")),
            30,
        )
        try:
            line = self.brain.notice(
                h,
                at,
                f"a feast in the {r['great'][0]} on the evening the age of {r['name']} ends; you think back on what you built and learnt here",
                [],
            )
        except Exception as e:
            if type(e).__name__ == "Paused":
                raise
            print("no words at the feast:", repr(e), flush=True)
            line = ""
        with self.cond:
            if h in q["feast"]:
                return
            q["feast"].append(h)
            self.spend(h, -40, -60)
            if line:
                self.journal.append(dict(t=time.time(), who=h, place=at, text=line))
                del self.journal[:-200]
            over = len(q["feast"]) == len(self.h)
            if over:
                q["ended"] = time.time()
            if over and ready(q["n"] + 1):
                self.past.append(q)
                self.era = self.new_era(q["n"] + 1)
        self.tell(h, f"at the feast: {line}" if line else "danced at the feast", "find")
        if over:
            self.tell("Village bell", f"The age of {r['name']} is over. What they built stays as it is", "win")
            self.did("era", h, at, r["name"], 1)
        self.keep_journal()

    # --- acted tasks: what the Desk really does, shown the way of the era ---------------------------------------
    def paint(self, line):
        """Each note that was really kept becomes one painting on the wall."""
        m = re.search(r"took (\d+) note", line or "")
        if m and int(m[1]):
            with self.cond:
                self.era["paintings"] += int(m[1])
                self.touch()

    # --- gate stones ----------------------------------------------------------------------------------------------
    def gates(self, i):
        """{name of the land it stands in: the tile before it}, for hero number i."""
        if not self.era_on:
            return {}
        out = {
            f"{SCREENS[tuple(q['area'])]['name']}": SPOTS[f"gate stone {q['n']}"][i]
            for q in [*self.past, self.era]
            if q["area"]
        }
        return {SCREENS[(0, 0)]["name"]: SPOTS[HOME_GATE][i], **out} if out else {}

    def shortcut(self, a, b, i):
        """(gate to step in at, gate to come out of, name of the land there) if that saves a good part of the way."""
        G = self.gates(i)
        d = lambda p, q: abs(p[0] - q[0]) + abs(p[1] - q[1])
        best = min(((d(a, g) + d(k, b), g, k, n) for m, g in G.items() for n, k in G.items() if m != n), default=None)
        return best[1:] if best and best[0] + 20 < d(a, b) else None

    def era_state(self):
        if not self.era_on:
            return None
        q, r = self.era, self.rules()
        name, parts, *_ = r["great"]
        return dict(
            n=q["n"],
            name=r["name"],
            deeds=self.score(),
            need=self.deeds_needed(r),
            areas=len(self.era_areas()),
            of=r["areas"],
            stand=self.done_builds(),
            builds=r["stand"],
            stones=q["stones"],
            parts=parts,
            great=name,
            place=q["place"],
            area=q["area"],
            drum=q["drum"],
            skills=[dict(name=v[0], n=q["learnt"].get(k, 0), of=self.lessons(k)) for k, v in r["learn"].items()],
            ended=bool(q["ended"]),
            feast=self.feast_time(),
            last=not ready(q["n"] + 1),
            next=max(0, round(q["stone_t"] + STONE_REST / self.speed - time.time())),
            homes=[
                dict(
                    n=e["n"],
                    area=e["area"],
                    clear=e["clear"],
                    hearth=e["plots"]["hearth"][:2],
                    fire=self.era_fire(e["place"]),
                    begun=bool(e["learnt"] or e["ended"]),
                    gate=e["plots"]["gate stone"][:2],
                    circle=e["plots"][ERAS[e["n"]]["great"][0]],
                    stones=e["stones"],
                    paintings=e["paintings"],
                    folk=self.folk_state(e),
                    torches=[
                        [x - 1, y + h - 1]
                        for k, (x, y, w, h) in e["plots"].items()
                        if self.stands(k) and k in ERAS[e["n"]]["build"]
                    ]
                    if self.era_fire(e["place"])
                    else [],
                )
                for e in [*self.past, self.era]
                if e["area"]
            ],
        )
