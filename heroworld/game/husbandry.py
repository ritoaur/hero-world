"""The farm in Barleydown: animals the heroes learn to keep, one kind after the other. First three short lessons each, then a pen, then a round of
feeding and collecting a few times a day; three good days open the next kind. Animals that are not fed only pause: nothing here dies, falls ill or
runs away. The lessons are real and each names its page. A lesson is learned from the hero's own note of it, and nobody can get stuck."""

import time

from heroworld.atlas import land
from heroworld.things import relics, runes
from heroworld.things.items import BEDDING
from heroworld.atlas.land import LAND, SPOTS, route, tile

MILL, KEEPER = "Barleydown windmill", "Odo"
AREA = LAND[MILL]["area"] if MILL in LAND else None
#          what is built, what it takes, plot on that screen (x, y), how many animals, feed for one round, what one round gives, how it is called
KINDS = {
    "hens": dict(
        pen="hen coop",
        cost=dict(planks=6, reeds=4),
        at=(21, 5),
        n=3,
        feed=dict(berries=2, vegetables=1, sand=1),
        gives=("eggs", 3),
        one="hen",
        doing="feeding the hens",
    ),
    "bees": dict(
        pen="bee hives",
        cost=dict(planks=4, reeds=4),
        at=(18, 14),
        n=2,
        feed={},
        gives=("honey", 1),
        one="hive",
        doing="looking into the hives",
    ),
    "goats": dict(
        pen="goat shed",
        cost=dict(planks=8, stone=6),
        at=(28, 2),
        n=2,
        feed=dict(reeds=4, vegetables=2),
        gives=("milk", 2),
        one="goat",
        doing="milking the goats",
    ),
    "sheep": dict(
        pen="sheep fold",
        cost=dict(planks=10, stone=8, metal=2),
        at=(9, 17),
        n=2,
        feed=dict(reeds=4, herbs=2),
        gives=("wool", 1),
        one="sheep",
        doing="combing the sheep",
    ),
}
W, H = 6, 4
NAMES = {
    "hens": (
        "Pip-Squeak",
        "Marmalade",
        "Dotty",
        "Biscuit",
        "Henrietta",
        "Pepper",
        "Clementine",
        "Speckle",
        "Waffles",
        "Madam Cluck",
        "Butterbean",
        "Noodle",
    ),
    "bees": (
        "Humming House",
        "Amber Hall",
        "The Drowsy Box",
        "Clover Court",
        "Sunny Side",
        "Little Thunder",
        "Honeywell",
        "Buzzard's Rest",
    ),
    "goats": ("Thistle", "Buttons", "Captain", "Nettle", "Bramble", "Socks", "Juniper", "Trouble"),
    "sheep": ("Cloud", "Dumpling", "Woolsworth", "Pudding", "Mitten", "Snowdrop", "Porridge", "Barnaby"),
}
# What the card says, the question, the right answer, two wrong ones, where it is from. Each was read on its page on 2026-12-23: change nothing without looking there again.
LESSONS = {
    "hens": (
        (
            "Nest boxes",
            "Hens like to share. One nest box is enough for four or five hens.",
            "How many hens can share one nest box?",
            "four or five",
            ("only one", "about twenty"),
            "Utah State University",
            "https://extension.usu.edu/poultry/research/basics-for-raising-backyard-chickens",
        ),
        (
            "Light",
            "Hens need at least 14 hours of light a day to lay well. When the days grow short they stop laying and grow new feathers instead.",
            "What do hens do when the days grow short?",
            "they stop laying and grow new feathers",
            ("they lay twice as many eggs", "they sleep until spring"),
            "Utah State University",
            "https://extension.usu.edu/poultry/research/basics-for-raising-backyard-chickens",
        ),
        (
            "Grit",
            "Hens have no teeth. They swallow grit, small hard bits like coarse sand, and it grinds the grain inside them.",
            "What does grit do for a hen?",
            "it grinds her food, for she has no teeth",
            ("it keeps her feet warm", "it colours the egg yolk"),
            "Poultry Extension",
            "https://poultry.extension.org/articles/feeds-and-feeding-of-poultry/feeding-chickens-for-egg-production/",
        ),
    ),
    "bees": (
        (
            "The first year",
            "In a hive's first year the goal is to bring the bees healthy through the winter. Do not expect honey yet.",
            "What is the goal in a hive's first year?",
            "to bring the bees through the winter",
            ("as much honey as possible", "three new hives"),
            "University of Georgia",
            "https://fieldreport.caes.uga.edu/beginners-guide-to-beekeeping/",
        ),
        (
            "Smoke",
            "A lit smoker keeps bees calm while the keeper looks into the hive.",
            "What keeps bees calm while you look into the hive?",
            "a little smoke",
            ("loud singing", "cold water"),
            "University of Georgia",
            "https://fieldreport.caes.uga.edu/beginners-guide-to-beekeeping/",
        ),
        (
            "Their share",
            "Bees live on their honey. Leave them about one and a half frames of honey for every frame of bees and brood.",
            "What must a keeper leave in the hive?",
            "enough honey for the bees to live on",
            ("nothing, bees eat grass", "a bowl of milk"),
            "University of Georgia",
            "https://fieldreport.caes.uga.edu/beginners-guide-to-beekeeping/",
        ),
    ),
    "goats": (
        (
            "Company",
            "Goats are herd animals. Whoever wants goats needs to keep at least two.",
            "How many goats should you keep at the very least?",
            "two",
            ("one", "none, goats live alone"),
            "Penn State",
            "https://extension.psu.edu/animals-and-livestock/goats/production-and-management",
        ),
        (
            "Browsing",
            "Goats would rather browse than eat grass. To browse is to nibble at bushes and leaves.",
            "What does a goat like better than grass?",
            "bushes and leaves to browse",
            ("fish", "bare sand"),
            "Oregon State University",
            "https://extension.oregonstate.edu/catalog/ec-1646-getting-started-sheep-goats",
        ),
        (
            "Hooves",
            "Check the hooves of goats and sheep every four to six weeks. A hoof has a split in it, and dirt builds up there.",
            "How often should you check their hooves?",
            "every four to six weeks",
            ("once in ten years", "every hour"),
            "Mississippi State University",
            "https://extension.msstate.edu/publications/educational-tips-for-farmers-sheep-and-goat-hoof-trimming-and-health-0",
        ),
    ),
    "sheep": (
        (
            "Pasture",
            "Sheep can live on pasture all year. In the winter months hay helps when the grass runs out.",
            "What do sheep mostly live on?",
            "pasture, and hay in winter",
            ("berries and fish", "honey"),
            "Colorado State University",
            "https://extension.colostate.edu/resource/sheep-and-goats",
        ),
        (
            "Shearing",
            "Spring is the most common season for shearing sheep. In summer a full fleece is uncomfortably hot.",
            "When are most sheep shorn, and why?",
            "in spring, before the fleece gets too hot",
            ("in deep winter, to cool them down", "never, wool falls off by itself"),
            "University of Massachusetts",
            "https://www.umass.edu/agriculture-food-environment/crops-dairy-livestock-equine/fact-sheets/sheep-shearing",
        ),
        (
            "A new flock",
            "Sheep are social animals. When new ones join, they need time and space to settle who goes first.",
            "What do sheep need when new ones join the flock?",
            "time and space to settle who goes first",
            ("a small dark box", "new names every day"),
            "Oregon State University",
            "https://extension.oregonstate.edu/catalog/ec-1648-sheep-goats-how-grow-your-operation",
        ),
    ),
}
CAP, YOUNG, TRIES = (
    2,
    2,
    3,
)  # rounds' worth that waits at most; first rounds with the bees that give no honey; the try that always passes
BLANKET, WOOL = "weave a wool blanket", 4
TREATS = {
    "milk": ("drink warm milk", 25, 8, "drank a mug of warm milk"),
    "honey": ("have bread and honey", 15, 25, "ate bread and honey"),
}  # energy and food they give back
lift = lambda x, y: (x + AREA[0] * land.SW, y + AREA[1] * land.SH)
box = lambda x, y, w=W, h=H: [(x + i, y + j) for i in range(w) for j in range(h)]
stand = lambda x, y: ((x + 2, y + H), (x + 3, y + H))
# Kept free of inventions, camps and shelters from the start: each plot and the strip in front of it.
GROUNDS = {c for k in KINDS.values() for c in box(*lift(*k["at"]), W, H + 1)} if AREA else set()


class Husbandry:
    """The part of Game about the farm. Uses its lock, pack and helpers."""

    def farm_setup(self, s, config=None):
        c = config if isinstance(config, dict) else {}
        ok = lambda v, a, b: type(v) in (int, float) and a <= v <= b
        self.farm_on = bool(config is not None and AREA and not c.get("off"))
        self.farm_day = 3600 * (c["day_hours"] if ok(c.get("day_hours"), 0.01, 240) else 24)
        self.good_days = int(c["good_days"]) if ok(c.get("good_days"), 1, 30) else 3
        old = s.get("farm") if isinstance(s.get("farm"), dict) else {}
        self.tending = set()
        self.farm = dict(lessons={h: {} for h in self.h}, pens={}, days=[], done=bool(old.get("done")), told=None)
        for h in self.h:
            for k, l in ((old.get("lessons") or {}).get(h) or {}).items():
                if k in KINDS and isinstance(l, list):
                    self.farm["lessons"][h][k] = [
                        dict(note=str(x.get("note") or "")[:200], tries=int(x["tries"]), ok=bool(x["ok"]))
                        for x in l
                        if isinstance(x, dict) and "tries" in x and "ok" in x
                    ][:3]
        for k in KINDS:  # in their order: a later pen without the ones before it is not possible
            p = (old.get("pens") or {}).get(k)
            if not isinstance(p, dict):
                break
            try:
                p = dict(
                    relics.sound(land.ATLAS["seed"], dict(p)),
                    names=[str(n)[:30] for n in p["names"]],
                    plot=[int(v) for v in p["plot"]],
                    fed=min(time.time(), float(p["fed"])),
                    rounds=int(p["rounds"]),
                    last=int(p["last"]),
                )
            except Exception as e:
                print("a pen could not be read, left out:", k, repr(e), flush=True)
                break
            self.farm["pens"][k] = p
            self.fence(p)
        if self.farm["pens"]:
            self.farm["days"] = [d for d in old.get("days") or [] if type(d) is int][-self.good_days :]
        b = old.get("blanket")
        if isinstance(b, dict) and b.get("kind") == "wool blanket":
            self.things.add(BEDDING, relics.sound(land.ATLAS["seed"], dict(b)))
        self.farm["told"] = old.get("told")

    def farm_saved(self):
        return dict(farm=dict(self.farm, blanket=self.blanket))

    @property
    def blanket(self):
        """The wool blanket, once it is woven: it lies with the bedding (stores.py)."""
        return self.things.find("wool blanket", BEDDING)

    def fence(self, p):
        x, y = p["plot"]
        land.put(box(x, y), "X")
        SPOTS[p["kind"]] = stand(x, y)

    # --- where they are -------------------------------------------------------------------------
    def farm_open(self):
        return self.farm_on and not self.plan and not self.projects()  # first the village, then the farm

    def today_no(self):
        return int(time.time() * self.speed // self.farm_day)

    def round_s(self):
        return self.farm_day / 4 / self.speed

    def farm_kind(self):
        """The animals they are learning about or building for, or None while the pens they have still need good days."""
        n = len(self.farm["pens"])
        return None if n == len(KINDS) or n and len(self.farm["days"]) < self.good_days else list(KINDS)[n]

    def learned(self, h, k):
        return sum(x["ok"] for x in self.farm["lessons"][h].get(k, []))

    def lesson(self, h):
        """(animal, number) of the lesson this hero has next, or None."""
        k = self.farm_kind() if self.farm_open() else None
        return (k, self.learned(h, k)) if k and self.learned(h, k) < len(LESSONS[k]) else None

    def lesson_words(self, k, i):
        return f"learn about {k} from {KEEPER}" if i == 0 else f"read lesson {i + 1} about {k}"

    def farm_job(self):
        k = self.farm_kind() if self.farm_open() else None
        return k if k and all(self.learned(h, k) == len(LESSONS[k]) for h in self.h) else None

    def farm_cost(self):
        k = self.farm_job()
        return KINDS[k]["cost"] if k else {}

    def due(self, k):
        p = self.farm["pens"].get(k)
        return bool(p) and time.time() - p["fed"] >= self.round_s()

    def waiting(self, k):
        """How many rounds' worth lies ready. Whoever is not fed stops giving, so it never grows past the cap."""
        p = self.farm["pens"][k]
        n = max(0, min(CAP, int((time.time() - p["fed"]) / self.round_s()))) if p["fed"] else 0
        return 0 if k == "bees" and p["rounds"] < YOUNG + 1 else n

    def farm_feed(self):
        """Feed for one round of every pen, so it is gathered, and not sold."""
        out = {}
        if self.farm_open():
            for k in self.farm["pens"]:
                for i, n in KINDS[k]["feed"].items():
                    out[i] = out.get(i, 0) + n
        return out

    def manured(self):
        return any(
            k != "bees" and time.time() - p["fed"] < self.farm_day / self.speed for k, p in self.farm["pens"].items()
        )

    # --- what is possible -----------------------------------------------------------------------
    def farm_options(self, h, at):
        if not self.farm_on or self.weary(h):
            return []
        out = []
        l = self.lesson(h)
        k = self.farm_job()
        if at == MILL:
            out += [
                f"look after the {k}"
                for k in self.farm["pens"]
                if self.due(k) and k not in self.tending and self.afford(KINDS[k]["feed"])
            ]
            if k and self.afford(KINDS[k]["cost"]) and k not in self.tending:
                out.append(f"build the {KINDS[k]['pen']}")
        if l and (at == MILL or l[1] and self.can_read(at)):
            out.append(self.lesson_words(*l))
        if self.fire(at):
            out += [
                t[0]
                for i, t in TREATS.items()
                if self.mine(i, h) and (self.h[h]["energy"] < 60 if i == "milk" else self.h[h]["food"] < 60)
            ][:1]
        if at == "camp" and self.farm["pens"].get("sheep") and not self.blanket and self.pack.get("wool", 0) >= WOOL:
            out.append(BLANKET)
        return out

    def farm_goals(self, h):
        if not self.farm_on:
            return []
        l = self.lesson(h)
        k = self.farm_job()
        at = self.h[h]["place"]
        if l and l[1] and self.can_read(at):
            l = None  # the next lesson can be read right here
        return (
            [MILL]
            if l
            or k
            and self.afford(KINDS[k]["cost"])
            or any(self.due(k) and self.afford(KINDS[k]["feed"]) for k in self.farm["pens"])
            else []
        )

    def farm_view(self, h):
        if not self.farm_open():
            return ""
        l = self.lesson(h)
        k = self.farm_job()
        t = ""
        here = self.h[h]["place"]
        go = "You are there now" if here == MILL else f"Go to the {MILL}"
        hungry = [k for k in self.farm["pens"] if self.due(k)]
        ready = [k for k in hungry if self.afford(KINDS[k]["feed"])]
        short = [k for k in hungry if k not in ready]
        if ready:
            gifts = [KINDS[k]["gives"][0] for k in ready if self.waiting(k)]
            t += (
                f"\nThe farm: your {' and '.join(ready)} at the {MILL} are waiting to be looked after today"
                + (
                    f", and there {'is' if gifts != ['eggs'] else 'are'} {' and '.join(gifts)} to collect"
                    if gifts
                    else ""
                )
                + f". Everything for it is in the pack. {go} and look after the {ready[0]}."
            )
        if short:
            miss = {
                i: n - self.pack.get(i, 0)
                for k in short
                for i, n in KINDS[k]["feed"].items()
                if self.pack.get(i, 0) < n
            }
            t += (
                f"\nThe farm: feed for the {' and '.join(short)} is short. Gather "
                + ", ".join(f"{n} {i}" for i, n in miss.items())
                + "."
            )
        if l:
            t += f"\nThe farm: you want to keep {l[0]}, but you have had " + (
                f"no lesson about them yet. {KEEPER} the miller teaches it. {go} and learn about {l[0]} from {KEEPER}."
                if l[1] == 0
                else f"only {l[1]} of {len(LESSONS[l[0]])} lessons about them. "
                + (
                    f"The next one can be read right here: read lesson {l[1] + 1} about {l[0]}."
                    if here == MILL or self.can_read(here)
                    else f"The next one can be read by any fire, in the library or at the {MILL}."
                )
            )
        elif k:
            cost = KINDS[k]["cost"]
            gather, make = self.need()
            t += (
                f"\nFarm plan: the {KINDS[k]['pen']} at the {MILL}. It takes "
                + ", ".join(f"{n} {i}" for i, n in cost.items())
                + ". "
                + (
                    f"Everything for it is in the pack. {go} and build the {KINDS[k]['pen']}."
                    if self.afford(cost)
                    else "Still to do: "
                    + ", ".join(
                        [f"gather {n} {i}" for i, n in gather.items()][:4] + [f"make {i} at the camp" for i in make][:4]
                    )
                    + "."
                )
            )
        return t

    def farm_about(self):
        """What there is to do at the windmill, for the list of places."""
        return [f"the {k} wait for you" for k in self.farm["pens"] if self.due(k)] if self.farm_open() else []

    # --- doing it ---------------------------------------------------------------------------------
    def farm_do(self, h, a):
        at = self.h[h]["place"]
        l = self.lesson(h)
        if a.startswith("look after the ") and a[15:] in KINDS:
            self.tend(h, at, a[15:])
        elif l and a == self.lesson_words(*l):
            self.study_animals(h, at, *l)
        elif a in [f"build the {k['pen']}" for k in KINDS.values()]:
            self.build_pen(h, at, a[10:])
        elif a in [t[0] for t in TREATS.values()]:
            k, (_, energy, food, did) = next((i, t) for i, t in TREATS.items() if t[0] == a)
            with self.cond:
                ok = self.fire(at) and self.put(k, -1, h, own=True)
            if not ok:
                self.tell(h, f"reached for the {k}, but it was gone", "fail")
                return True
            self.busy_for(h, "eating", 3)
            self.spend(h, -energy, -food)
            self.tell(h, did)
        elif a == BLANKET:
            with self.cond:
                ok = at == "camp" and not self.blanket and self.pay(dict(wool=WOOL))
                if ok:
                    self.things.add(BEDDING, self.new_thing("wool blanket", (0, 0), h))
            if not ok:
                self.tell(h, "wanted to weave a blanket, but the wool was gone", "fail")
                return True
            self.keep_journal()
            self.toil(h, "crafting", 8, "a wool blanket", ("spinning the wool", "weaving", "hemming the edge"), 30)
            self.spend(h, 4, 2)
            self.tell(h, "wove a wool blanket: nights by any fire are warmer now", "win")
            self.did("make", h, at, "wool blanket", 1)
        else:
            return False
        return True

    def study_animals(self, h, at, k, i):
        """Read the card, write one line about it, then answer with only that line at hand. Counted after the answer, so a break costs nothing."""
        title, card, q, right, wrong, _, _ = LESSONS[k][i]
        mine = self.farm["lessons"][h].setdefault(k, [])
        tries = mine[i]["tries"] if len(mine) > i else 0
        if not (at == MILL or i and self.can_read(at)):
            self.tell(h, "wanted to read a lesson, but it was too dark here", "fail")
            return
        words = [right, *wrong]
        self.rng.shuffle(words)
        d = {}
        with self.cond:
            self.h[h]["doing"] = "learning"
            self.touch()
        try:
            try:
                note = " ".join(str(self.brain.farm_note(h, k, card)).split())[:160] or card[:80]
                d = self.brain.farm_quiz(h, self.other(h), k, note, q, list(words))
                said = d["answer"]
            except Exception as e:
                if type(e).__name__ == "Paused":
                    raise
                print("lesson failed:", repr(e), flush=True)
                note, said = "", self.rng.choice(words)
            self.nap(4)
        finally:
            with self.cond:
                self.h[h]["doing"] = "thinking"
                self.touch()
        with self.cond:
            if self.learned(h, k) != i or self.farm_kind() != k:
                return
            tries += 1
            good = said == right
            ok = good or tries >= TRIES
            x = dict(note=note, tries=tries, ok=ok)
            mine[i:] = [x]
            all_done = self.farm_job() == k
        self.keep_journal()
        self.says(h, d.get("say"))
        self.spend(h, 2, 1)
        self.tell(
            h,
            f"learned about {k}: {title.lower()}" + ("" if good else f". {KEEPER} explained it once more")
            if ok
            else f"mixed up the lesson on {title.lower()} and will read it again",
            "find" if ok else "fail",
        )
        self.did("learn", h, at, f"{k}: {title}", int(ok))
        if all_done:
            self.tell(
                "Village bell",
                f"Both know how to keep {k} now. Next they build the {KINDS[k]['pen']} in Barleydown",
                "note",
            )

    def find_plot(self, k):
        """Its own plot, or if something stands there another free one on the same screen. Everybody must still get everywhere."""
        from heroworld.game.invent import GROUND

        used = {
            tuple(c)
            for d in [*self.camps.values(), *(b for b in self.built if b.get("tent"))]
            for c in (d["fire"], d["tent"])
        }
        places = [n for n in LAND if LAND[n]["area"] == AREA]
        spots = {s for n in places for s in SPOTS[n]} | {tuple(land.FIND_AT[n]) for n in places}
        others = {
            c for q, v in KINDS.items() if q != k and q not in self.farm["pens"] for c in box(*lift(*v["at"]), W, H + 1)
        }
        for x, y in [KINDS[k]["at"]] + [(x, y) for y in range(2, land.SH - H - 2) for x in range(2, land.SW - W - 2)]:
            p = lift(x, y)
            cells = box(*p)
            front = stand(*p)
            if any(tile(*c) not in GROUND or c in used or c in spots or c in others for c in cells) or any(
                tile(*c) in land.SOLID for c in front
            ):
                continue
            kept = land.GRID[:]
            land.put(cells, "X")
            try:
                ok = all(route(SPOTS["camp"][0], s) for s in [*front, *(s for n in places for s in SPOTS[n])])
            finally:
                land.GRID[:] = kept
            if ok:
                return p
        return None

    def build_pen(self, h, at, pen):
        k = next(q for q, v in KINDS.items() if v["pen"] == pen)
        v = KINDS[k]
        d = {}
        with self.cond:
            ok = at == MILL and self.farm_job() == k and k not in self.tending and self.afford(v["cost"])
            if ok:
                self.tending.add(k)
        if not ok:
            self.tell(h, f"wanted to build the {pen}, but something was missing", "fail")
            return
        try:
            names = list(NAMES[k])
            self.rng.shuffle(names)
            lists = {f"name {i + 1}": names[i :: v["n"]][:4] for i in range(v["n"])}
            try:
                d = self.brain.name_animals(h, self.other(h), v["one"], lists)
                called = [d[q] if d[q] in l else l[0] for q, l in lists.items()]
            except Exception as e:
                if type(e).__name__ == "Paused":
                    raise
                print("naming failed:", repr(e), flush=True)
                called = [l[0] for l in lists.values()]
                d = {}
            with self.cond:
                plot = self.find_plot(k)
                ok = plot and self.farm_job() == k and self.pay(v["cost"])
                if ok:
                    p = self.farm["pens"][k] = self.new_thing(
                        pen, AREA, h, plot=list(plot), names=called, fed=0, rounds=0, last=-1
                    )
                    self.farm["days"] = []
                    self.fence(p)
                    self.touch()
        finally:
            with self.cond:
                self.tending.discard(k)
        if not ok:
            self.tell(
                h,
                f"found no room for the {pen}" if not plot else f"wanted to build the {pen}, but something was missing",
                "fail",
            )
            return
        self.keep_journal()
        self.walk(h, pen, MILL, pen)
        self.says(h, d.get("say"))
        self.toil(
            h,
            "building",
            9,
            f"the {pen}",
            ("marking out the ground", "setting the posts", "the fence", "the roof", "straw and water"),
            40,
        )
        self.spend(h, 9, 4)
        self.tell(h, f"built the {pen} in Barleydown. Welcome, {', '.join(called[:-1])} and {called[-1]}!", "win")
        self.did("build", h, at, pen, 1)

    def tend(self, h, at, k):
        """One round: feed, water, a look at everybody, and take what they give."""
        with self.cond:
            ok = at == MILL and self.due(k) and k not in self.tending and self.afford(KINDS[k]["feed"])
            if ok:
                self.tending.add(k)
        if not ok:
            self.tell(
                h,
                f"wanted to look after the {k}, but it was done already"
                if not self.due(k)
                else f"wanted to look after the {k}, but there was not enough feed",
                "fail",
            )
            return
        p = self.farm["pens"][k]
        v = KINDS[k]
        item, each = v["gives"]
        try:
            self.walk(h, p["kind"], MILL, p["kind"])
            self.busy_for(h, v["doing"], 7)
            with self.cond:
                ok = self.phase == "roam" and self.pay(v["feed"])
                if ok:
                    n = self.waiting(k)
                    got = self.put(item, n * each, h) if n else 0
                    p.update(fed=time.time(), rounds=p["rounds"] + 1, last=self.today_no())
                    better, done = self.good_day()
        finally:
            with self.cond:
                self.tending.discard(k)
                self.touch()
        if not ok:
            self.tell(h, f"wanted to look after the {k}, but could not finish", "fail")
            return
        self.keep_journal()
        self.spend(h, 3, 1)
        self.tell(
            h,
            f"looked after the {k}"
            + (
                f" and brought back {got} {item}"
                if got
                else f": the {k} are still filling their comb"
                if k == "bees" and p["rounds"] <= YOUNG + 1
                else ""
            ),
        )
        self.did("tend", h, at, k, got)
        if better:
            self.tell(
                "Village bell",
                f"A good day on the farm: number {len(self.farm['days'])} of {self.good_days}"
                + (
                    ". The farmstead is complete!"
                    if done
                    else f". {KEEPER} has something new to teach"
                    if self.farm_kind()
                    else ""
                ),
                "win" if done or self.farm_kind() else "note",
            )

    def good_day(self):
        """Counts today once every pen has had a round. Call with the lock held, after a round."""
        f = self.farm
        d = self.today_no()
        if (
            f["done"]
            or d in f["days"]
            or len(f["days"]) >= self.good_days
            or any(p["last"] != d for p in f["pens"].values())
        ):
            return False, False
        f["days"].append(d)
        f["done"] = len(f["pens"]) == len(KINDS) and len(f["days"]) >= self.good_days
        return True, f["done"]

    # --- the page -----------------------------------------------------------------------------------
    def farm_state(self):
        if not self.farm_on:
            return None
        f = self.farm
        k = self.farm_kind()
        job = self.farm_job()
        stage = (
            "village" if not self.farm_open() else "done" if f["done"] else "build" if job else "learn" if k else "keep"
        )
        return dict(
            stage=stage,
            kind=k,
            done=len(f["days"]) if f["pens"] else 0,
            of=self.good_days,
            round=self.round_s(),
            mill=list(SPOTS[MILL][0]),
            blanket=bool(self.blanket),
            lessons={h: self.learned(h, k) for h in self.h} if k else None,
            next=dict(
                name=KINDS[job]["pen"],
                cost=[[i, min(n, self.pack.get(i, 0)), n] for i, n in KINDS[job]["cost"].items()],
            )
            if job
            else None,
            pens=[
                dict(
                    kind=q,
                    pen=p["kind"],
                    plot=p["plot"],
                    area=list(AREA),
                    names=p["names"],
                    fed=p["fed"],
                    ready=self.waiting(q) * KINDS[q]["gives"][1],
                    item=KINDS[q]["gives"][0],
                    hungry=self.due(q),
                    rounds=p["rounds"],
                    today=p["last"] == self.today_no(),
                    young=q == "bees" and p["rounds"] <= YOUNG,
                    feed=[[i, min(n, self.pack.get(i, 0)), n] for i, n in KINDS[q]["feed"].items()],
                    word=relics.word(p["quality"]),
                    by=p["by"],
                    c235=p["c235"],
                    rune=runes.rune(p),
                )
                for q, p in f["pens"].items()
            ],
        )

    def farm_school(self):
        """For the Desk: every lesson they have reached, with its page and what each of them wrote down."""
        with self.cond:
            if not self.farm_on:
                return None
            seen = [
                k
                for k in KINDS
                if k in self.farm["pens"]
                or k == self.farm_kind()
                or any(self.farm["lessons"][h].get(k) for h in self.h)
            ]
            s = self.farm_state()
            return dict(
                stage=s["stage"],
                done=s["done"],
                of=s["of"],
                lessons=[
                    dict(
                        kind=k,
                        title=c[0],
                        card=c[1],
                        question=c[2],
                        answer=c[3],
                        source=c[5],
                        url=c[6],
                        heroes={
                            h: self.farm["lessons"][h][k][i] if len(self.farm["lessons"][h].get(k, [])) > i else None
                            for h in self.h
                        },
                    )
                    for k in seen
                    for i, c in enumerate(LESSONS[k])
                ],
            )
