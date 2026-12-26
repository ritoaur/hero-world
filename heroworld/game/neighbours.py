"""The other peoples of the Ancient era. Each has a small settlement of its own in new land; they were there before the trail was opened. They live there and
nothing more: no trade, no quests, no thoughts of their own. Where they are at a moment follows from the clock alone, so the page works it out by itself."""

from heroworld.atlas import land, worldgen
from heroworld.game.eras import layout
from heroworld.atlas.land import LAND, SCREENS, area_at, route

AGE = 2  # the era whose land they live in
PEOPLES = {"ibis": "ibis folk", "cat": "cat folk", "goat": "goat folk", "bull": "bull folk"}
JOBS = {
    "pottery": "throws pots",
    "tablet house": "shelves tablets",
    "herald stone": "reads from the stone",
    "brick house": "keeps the house",
}  # one villager each: their shop is their job
SIZES = {"hearth": (1, 1), **{k: (4, 3) for k in JOBS}}


def door(plot):
    x, y, w, h = plot
    return (x + (w - 1) // 2, y + h)


def corners(way):
    return [
        list(c)
        for i, c in enumerate(way)
        if i in (0, len(way) - 1)
        or (way[i - 1][0] - c[0], way[i - 1][1] - c[1]) != (c[0] - way[i + 1][0], c[1] - way[i + 1][1])
    ]


class Neighbours:
    """The part of Game about them. Uses its lock and helpers."""

    def neigh_setup(self, s, config=None):
        """After era_setup, on the bare land. config: the setting of the eras; {"neighbours": false} leaves them out."""
        self.neigh_on = self.era_on and not (isinstance(config, dict) and config.get("neighbours") is False)
        self.neigh = []
        old = s.get("neighbours")
        self.neigh_kept = old
        if not self.neigh_on:
            return
        for q in old if isinstance(old, list) else []:
            try:
                cr = tuple(q["area"])
                q = dict(
                    people=q["people"],
                    area=list(cr),
                    place=q["place"],
                    plots={k: [int(v) for v in q["plots"][k]] for k in SIZES},
                    clear=[[int(v) for v in c] for c in q["clear"]],
                    met=bool(q["met"]),
                )
                assert (
                    q["people"] in PEOPLES
                    and cr in SCREENS
                    and q["place"] in LAND
                    and q["people"] not in {n["people"] for n in self.neigh}
                    and all(area_at((x, y)) == cr == area_at((x + w - 1, y + h)) for x, y, w, h in q["plots"].values())
                )
            except (KeyError, TypeError, ValueError, AssertionError) as e:
                print("neighbours left out:", repr(e), flush=True)
                continue
            self.neigh.append(q)
            self.neigh_ground(q)

    def neigh_saved(self):
        return (
            dict(neighbours=self.neigh)
            if self.neigh_on
            else dict(neighbours=self.neigh_kept)
            if self.neigh_kept
            else {}
        )

    def neigh_ground(self, q):
        land.put([tuple(c) for c in q["clear"]], worldgen.BIOMES[SCREENS[tuple(q["area"])]["biome"]][0])
        land.put([(x + i, y + j) for x, y, w, h in q["plots"].values() for i in range(w) for j in range(h)], "X")
        q.pop("ways", None)

    def neigh_cells(self):
        return (
            {
                (x + i, y + j)
                for q in self.neigh
                for x, y, w, h in q["plots"].values()
                for i in range(w)
                for j in range(h + 1)
            }
            if self.neigh_on
            else set()
        )

    def neigh_look(self):
        """Once a second, after era_look. A people settles only in land nobody has seen yet, and only when the heroes have their own place: the second area of the era, then every other one."""
        if not self.neigh_on:
            return
        with self.cond:
            new = [q for q in self.neigh if not q["met"] and tuple(q["area"]) in self.known]
            for q in new:
                q["met"] = True
            mine = [cr for cr, s in SCREENS.items() if s.get("era") == AGE]
            due = min(len(PEOPLES), (len(mine) + 1) // 2)
            now = None
            home = any(q["n"] == AGE and q["area"] for q in [*self.past, self.era])
            if home and len(self.neigh) < due:
                for cr in mine:
                    if cr in self.known or any(tuple(q["area"]) == cr for q in self.neigh):
                        continue
                    got = layout(cr, SIZES, self.works_taken())
                    if not got:
                        continue
                    place, plots, clear = got
                    now = dict(
                        people=next(p for p in PEOPLES if p not in {q["people"] for q in self.neigh}),
                        area=list(cr),
                        place=place,
                        plots={k: list(v) for k, v in plots.items()},
                        clear=[list(c) for c in clear],
                        met=False,
                    )
                    self.neigh_ground(now)
                    self.neigh.append(now)
                    break
            if new or now:
                self.touch()
        for q in new:
            self.tell(
                "Village bell", f"The heroes have met the {PEOPLES[q['people']]}, who live at the {q['place']}", "win"
            )
        if new or now:
            self.keep_journal()

    def neigh_about(self, p):
        return (
            [f"the {PEOPLES[q['people']]} live here" for q in self.neigh if q["place"] == p and q["met"]]
            if self.neigh_on
            else []
        )

    def neigh_view(self, h):
        q = next((q for q in self.neigh if q["place"] == self.h[h]["place"]), None) if self.neigh_on else None
        return (
            f"\nThe {PEOPLES[q['people']]} live here: one "
            + ", one ".join(JOBS.values())
            + ". They are friendly and busy with their work."
            if q
            else ""
        )

    def neigh_state(self):
        """Only those the heroes have met: the page must not give away what lies ahead. ways: from the fire to each door, corners only."""
        if not self.neigh_on:
            return []
        out = []
        for q in self.neigh:
            if not q["met"]:
                continue
            fire = door(q["plots"]["hearth"])
            at = getattr(self, "_neigh_ways", {})
            self._neigh_ways = at
            if q["people"] not in at:
                at[q["people"]] = {k: corners(route(fire, door(q["plots"][k])) or [fire]) for k in JOBS}
            out.append(
                dict(
                    people=q["people"],
                    name=PEOPLES[q["people"]],
                    area=q["area"],
                    place=q["place"],
                    clear=q["clear"],
                    plots=q["plots"],
                    ways=at[q["people"]],
                )
            )
        return out
