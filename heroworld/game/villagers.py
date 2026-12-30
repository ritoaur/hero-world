"""The people of the heroes' own settlements. One comes to live there with each building of the age that stands, and one more when the great work is whole; who lives in a settlement stays when the heroes move on to the next age. Like the other peoples they live there and nothing more: no trade, no quests, no thoughts of their own. Where they are at a moment follows from the clock alone, so the page works it out by itself.

When a world ends, everyone a hero has warned leaves for the shelter: way_out() is the walk from a settlement's fire to the camp, for these people and for the other peoples alike."""

from heroworld.atlas.land import SPOTS, route
from heroworld.game.eras import ERAS
from heroworld.game.neighbours import corners, door

ROLES = ("bed", "bench", "study", "news")  # what a building is for, as the table of every era names it
TRADES = {
    1: dict(
        bed="hide worker", bench="flint knapper", study="cave painter", news="drummer", great="keeper of the stones"
    ),
    2: dict(bed="housekeeper", bench="potter", study="scribe", news="herald", great="water bearer"),
    3: dict(bed="thatcher", bench="smith", study="copyist", news="bell ringer", great="bridge keeper"),
}  # an era without a row here has plain villagers


def trade(n, role):
    return TRADES.get(n, {}).get(role, "villager")


def listed(words):
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


class Villagers:
    """The part of Game about them. Uses its lock and helpers."""

    def folk_setup(self, config=None):
        """After era_setup. config: the setting of the eras; {"villagers": false} leaves them out."""
        self.folk_on = self.era_on and not (isinstance(config, dict) and config.get("villagers") is False)
        self.folk_ways, self.folk_built = {}, None

    def folk_homes(self):
        return [q for q in [*self.past, self.era] if q.get("area") and q.get("place")] if self.folk_on else []

    def folk_list(self, e):
        """Who lives at one settlement: (what the building is for, the building, their trade, where they stand)."""
        if not self.folk_on or not e.get("area"):
            return []
        r, out = ERAS[e["n"]], []
        for role, kind in [*((k, r[k]) for k in ROLES), ("great", r["great"][0])]:
            if kind in e["plots"] and self.stands(kind):
                x, y, w, h = e["plots"][kind]
                out.append((role, kind, trade(e["n"], role), (x + w - 1, y + h)))  # beside where the heroes stand
        return out

    def folk_state(self, e):
        """For the watch page. way: from the fire to where they stand, corners only."""
        if self.folk_built != len(self.built):  # a new building may stand in an old way
            self.folk_ways, self.folk_built = {}, len(self.built)
        fire, out = door(e["plots"]["hearth"]), []
        for role, kind, job, at in self.folk_list(e):
            if (e["n"], role) not in self.folk_ways:
                self.folk_ways[e["n"], role] = corners(route(fire, at) or [fire, at])
            out.append(dict(role=role, trade=job, at=list(at), way=self.folk_ways[e["n"], role]))
        return out

    def folk_came(self, e, kind):
        """A building of the settlement is finished: someone moves in. Call without the lock."""
        with self.cond:
            who = [(job, k) for _, k, job, _ in self.folk_list(e) if k == kind]
        for job, k in who:
            self.tell("Village bell", f"A {job} has come to live at the settlement, by the {k}", "note")

    def folk_view(self, h):
        if not self.folk_on:
            return ""
        at = self.h[h]["place"]
        jobs = [f"a {job}" for q in self.folk_homes() if q["place"] == at for *_, job, _ in self.folk_list(q)]
        if not jobs:
            return ""
        return (
            f"\n{'One villager lives' if len(jobs) == 1 else f'{len(jobs)} villagers live'} here now: {listed(jobs)}. "
            "They are friendly and busy with their work."
        )

    def way_out(self, place):
        """The end of a world: the walk of those who live at a place to the camp, where the shelter is: (the area they live in, the way from their fire, corners only). None if nobody lives there or no way leads out."""
        with self.cond:
            homes = [q for q in self.folk_homes() if self.folk_list(q)] + (self.neigh if self.neigh_on else [])
            home = next((q for q in homes if q["place"] == place), None)
            if not home:
                return None
            fire, area = door(home["plots"]["hearth"]), list(home["area"])
        way = route(fire, SPOTS["camp"][0])
        return (area, corners(way)) if way else None
