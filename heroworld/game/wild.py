"""Living out in the world: gathering, hunting, fishing, cooking, camping, sleeping. The rules decide what comes of it, never the
model. Nobody can die: a worn-out hero is only offered ways to recover. What each activity means outside the game is in hooks.py."""

import json, queue, re, time

import hooks
from heroworld.things import items, stores
from heroworld.game.husbandry import MILL
from heroworld.game.craft import Craft, HELPS, PLOTS
from heroworld.game.eras import SEEK
from heroworld.outside.devbox import DevBox
from heroworld.game.works import SLOW
from heroworld.atlas.land import LAND, SCREENS, SPOTS, SOLID, area_at, tile

#        what goes in the pack, least, most, chance, energy, seconds, what the page says they are doing
GIVES = {
    "gather berries": ("berries", 2, 4, 1, 3, 4, "gathering"),
    "gather herbs": ("herbs", 1, 2, 1, 3, 4, "gathering"),
    "gather wood": ("wood", 2, 3, 1, 5, 5, "gathering"),
    "gather driftwood": ("wood", 1, 3, 1, 4, 4, "gathering"),
    "gather stone": ("stone", 1, 2, 1, 6, 5, "gathering"),
    "gather mushrooms": ("mushrooms", 2, 3, 1, 3, 4, "gathering"),
    "fish here": ("fish", 1, 2, 0.75, 4, 7, "fishing"),
    "hunt rabbits": ("meat", 1, 1, 0.7, 7, 6, "hunting"),
    "hunt snow hares": ("meat", 1, 1, 0.7, 7, 6, "hunting"),
    "hunt deer": ("meat", 3, 3, 0.5, 10, 7, "hunting"),
    "hunt lizards": ("meat", 1, 1, 0.7, 7, 6, "hunting"),
    "mine ore": ("ore", 1, 2, 1, 8, 7, "mining"),
    "mine crystals": ("crystals", 1, 1, 1, 9, 8, "mining"),
    "dig clay": ("clay", 2, 3, 1, 5, 5, "digging"),
    "dig sand": ("sand", 2, 4, 1, 4, 5, "digging"),
    "cut reeds": ("reeds", 2, 3, 1, 3, 4, "gathering"),
    "pick vegetables": ("vegetables", 2, 3, 1, 2, 4, "gathering"),
}
DONE = {"gather": "gathered", "mine": "mined", "dig": "dug up", "cut": "cut", "pick": "picked"}
RAW = ("vegetables", "fish", "meat", "mushrooms", "eggs")
MEALS = 12
CAMP = dict(wood=2, stone=1)
FIRE = 1800
HEROES_AT = dict(Fern=0, Moss=1)  # which of a place's two spots is whose
INDOORS = ("hall", "library", "bridge", "camp")


class Wild(Craft, DevBox):
    """The part of Game that is about survival. Uses its lock, clock and helpers."""

    def wild_setup(self, s):
        self.camps = s.get("camps", {})
        self.visited = s.get("visited", {})
        self.known = {tuple(k) for k in s.get("known", [])} | {(0, 0)}
        self.screen = None
        self.hook_q = queue.Queue(50)
        for h, d in self.h.items():
            d.update(
                {
                    "energy": 90,
                    "food": 80,
                    **{k: v for k, v in s.get("vitals", {}).get(h, {}).items() if k in ("energy", "food")},
                }
            )
        self.craft_setup(s)
        self.inv = stores.Stores(self.h, s, limit=self.limit, cap=self.cap)
        if (
            self.inv.aside
        ):  # names the list of items does not know: nothing is lost, and the Desk's inventory shows them
            print("stores: set aside, not in items.py:", self.inv.aside, flush=True)
        if self.inv.back:
            print("stores: put where it belongs on load:", self.inv.back, flush=True)
        self.camps = {p: c for p, c in self.camps.items() if p in LAND}
        self.visited = {p: t for p, t in self.visited.items() if p in LAND}

    def wild_saved(self):
        return dict(
            **self.inv.saved(),
            camps=self.camps,
            visited=self.visited,
            known=sorted(self.known),
            vitals={h: dict(energy=d["energy"], food=d["food"]) for h, d in self.h.items()},
            **self.craft_saved(),
        )

    # --- what is possible ---------------------------------------------------------------
    def fire(self, p):
        return (
            p == "camp"
            or bool(self.shelter(p))
            or bool(self.lodge_at(p))
            or self.era_fire(p)
            or self.camps.get(p, {}).get("until", 0) > time.time()
        )

    def ready(self, p, a):
        return self.level(p, a) >= 1 and self.able(a)

    def can_read(self, p):
        return p == "library" or self.fire(p) or self.helps(p, "dark") or self.village_has("lantern")

    def raw(self, h):
        return next((r for r in RAW if self.mine(r, h)), None)

    # --- what they own: all of it goes through stores.py ------------------------------------
    @property
    def pack(self):
        """Everything there is, in the packs and at home together: what plans and costs count with."""
        return stores.Everything(self.inv)

    @pack.setter
    def pack(self, d):
        for p in (*self.inv.packs.values(), *self.inv.kept.values()):
            p.clear()
        for k, n in d.items():
            self.pack[k] = n

    @property
    def shelf(self):
        """What stands on the camp shelf, counted by kind: what was found on the way, and the trophies."""
        return self.things.kinds(items.SHELF)

    @shelf.setter
    def shelf(self, counts):
        self.things.fill(items.SHELF, counts)

    def inventory(self):
        """For the Desk: who carries what, what lies where at home, what is kept one by one, and the catalogue the names come from."""
        with self.cond:
            return dict(
                limit=self.limit(),
                cap=self.cap(),
                packs={h: dict(p) for h, p in self.inv.packs.items()},
                stores={p: dict(self.inv.kept[p]) for p in items.PLACES},
                aside={w: dict(d) for w, d in self.inv.aside.items()},
                tools=[dict(kind=t["kind"], left=t.get("left")) for t in self.tools],
                shelf=self.shelf,
                blanket=bool(self.blanket),
                furniture={
                    h: dict(placed=dict(self.homes[h]["put"]), chest=self.chest_of(h), keeps=self.keeps(h))
                    for h in self.h
                    if self.home_level(h)
                },
                items=[
                    dict(name=k, kind=v[0], kept=v[2], source=v[3], use=v[4], n=self.inv.count(k))
                    for k, v in items.ITEMS.items()
                ],
            )

    def at_home(self, h):
        return self.h[h]["place"] in ("camp", self.base())

    def with_me(self, h):
        return tuple(o for o in self.h if o != h and self.h[o]["place"] == self.h[h]["place"])

    def mine(self, k, h):
        """What this hero can lay hands on for their own needs: their pack, a partner standing beside them, the stores when at home."""
        return self.inv.within(k, h, self.at_home(h), self.with_me(h))

    def put(self, k, n, h=None, own=False):
        """n of k come in (n above 0) or are used up (below). With a hero, what comes in goes to their pack, or at home to its storage
        place; `own` is for what a hero uses up for themself. Without a hero it is the village's. Returns the change, as it happened."""
        home = bool(h) and self.at_home(h)
        return (
            self.inv.gain(k, n, h, home)
            if n >= 0
            else -self.inv.spend(k, -n, h, own, home, self.with_me(h) if h and own else ())
        )

    def unload(self, h):
        """At home a hero puts away what they carry beyond their kit, and takes food for the road."""
        if self.phase != "roam" or not self.at_home(h):
            return
        with self.cond:
            away = self.inv.put_away(h)
            self.inv.provision(h)
        if away:
            self.tell(h, f"put {items.listed(away)} away at home")

    def weary(self, h):
        return self.h[h]["energy"] <= 10

    def near(self, at, ok):
        x, y = SPOTS[at][0]
        return min(
            (p for p in LAND if p != at and ok(p)),
            key=lambda p: abs(SPOTS[p][0][0] - x) + abs(SPOTS[p][0][1] - y),
            default=None,
        )

    def wild_options(self, h):
        self.unload(h)
        me = self.h[h]
        at = me["place"]
        out = []
        if me["food"] < 70:
            out += [f"eat {k}" for k in ("a meal", "berries") if self.mine(k.split()[-1], h)][:1]
        if self.fire(at):
            if self.raw(h) and self.pack.get("meal", 0) <= MEALS - 3:
                out.append("cook a meal")
            if me["energy"] < 60:
                out.append("sleep by the fire")
        elif (
            at not in INDOORS
            and at != self.base()
            and all(self.mine(k, h) >= n for k, n in CAMP.items())
            and (me["energy"] < 35 if self.works_on else me["energy"] < 60 or self.raw(h))
        ):
            out.append("make camp here")
        out += (
            self.tidy_options(h, at)
            + self.growth_options(h, at)
            + self.works_options(h, at)
            + self.era_options(h, at)
            + self.craft_options(h, at)
            + self.invent_options(h, at)
            + self.homes_options(h, at)
            + self.farm_options(h, at)
            + self.purse_options(h, at)
            + self.sweep_options(h, at)
            + self.gauges_options(h, at)
            + self.box_options(h, at)
            + self.news_options(h, at)
            + self.repair_options(h, at)
        )
        if (
            self.desk
            and self.desk.n_look
            and at in ("camp", self.study_place())
            and self.screen is None
            and not self.weary(h)
        ):
            out.append("use the computer" if at == "camp" else self.custom("seek"))
        if self.desk and self.desk.n_read and not self.weary(h) and self.can_read(at):
            out.append("read a while")
        for a in self.offers(at):
            item = GIVES[a][0]
            if (
                self.ready(at, a)
                and self.inv.count(item, h) < self.limit()
                and (not self.weary(h) or item in RAW + ("berries",))
                and (self.wanted(item) or me["food"] < 45 and item in RAW + ("berries",))
            ):
                out.append(a)
        return out

    def wild_goals(self, h):
        """Places worth the walk because of what this hero needs."""
        me = self.h[h]
        at = me["place"]
        out = []
        gives = lambda p, items: any(GIVES[a][0] in items and self.ready(p, a) for a in self.offers(p))
        if (me["energy"] < 35 or self.raw(h) and me["food"] < 45) and not self.fire(at):
            out.append(self.near(at, self.fire))
        if self.inv.full(h) and not self.at_home(h):
            out.append(self.base() or "camp")  # a full pack is carried home: there is making and mending to do
        if me["food"] < 45 and not (self.mine("meal", h) or self.mine("berries", h) or self.raw(h)):
            out.append(self.near(at, lambda p: gives(p, ("berries",))))
            out.append(self.near(at, lambda p: gives(p, RAW)))
        for k, n in CAMP.items():
            if self.mine(k, h) < n and me["energy"] > 35:
                out.append(self.near(at, lambda p, k=k: gives(p, (k,))))
                break
        if me["energy"] > 25 and me["food"] > 25:
            out += (
                (self.tidy_goals(h) if self.tidying() else [])
                + self.growth_goals(h)
                + self.works_goals(h)
                + self.era_goals(h)
                + self.craft_goals(h, at, gives)
                + self.invent_goals(h, at)
                + self.homes_goals(h)
                + self.farm_goals(h)
                + self.purse_goals(h)
                + self.sweep_goals(h)
                + self.gauges_goals(h)
                + self.box_goals(h)
                + self.news_goals(h)
                + (self.tidy_goals(h) if not self.tidying() else [])
                + self.repair_goals(h)
            )
        fit = self.desk and me["energy"] > 25 and me["food"] > 25
        if fit and self.desk.n_look and self.screen is None and at != (self.study_place() or "camp"):
            out.append(self.study_place() or "camp")
        if fit and self.desk.n_read and self.study_place() and at != self.study_place():
            out.append(self.study_place())
        elif fit and self.desk.n_read and not self.can_read(at):
            out.append(self.near(at, self.can_read))
        return [p for p in dict.fromkeys(out) if p]

    def wild_view(self, h, opts=()):
        me = self.h[h]
        lv = lambda n, a, b, c: a if n < 30 else b if n < 60 else c
        home = {k: n for k in items.ITEMS if (n := self.inv.count(k, "home"))}
        full = self.inv.full(h)
        t = f"You are {lv(me['food'], 'very hungry', 'a bit hungry', 'well fed')} and {lv(me['energy'], 'very tired', 'a bit tired', 'full of energy')}. Your pack: {items.listed(self.inv.packs[h]) or 'empty'}. In the stores at home: {items.listed(home) or 'nothing'}."
        if full and not self.at_home(h):
            t += f" Your pack is full of {' and '.join(full)}: carry it home, where there is making and mending to do."
        if not self.mine("meal", h) and self.raw(h):
            t += " Raw food must be cooked at a fire."
        if self.fire(me["place"]):
            t += " A fire burns here."
        eat, rest = (
            next((a for a in opts if a.startswith("eat ")), None) or ("cook a meal" if "cook a meal" in opts else None),
            next((a for a in ("sleep by the fire", "make camp here") if a in opts), None),
        )
        if me["food"] < 35 and eat:
            t += f" You need food now: {eat}."
        elif me["energy"] < 30 and rest:
            t += f" You need sleep now: {rest}."
        if self.desk and self.desk.n_look and self.screen is None:
            t += " A question is waiting to be looked up: " + (
                f"{self.custom('seek')}, at the {self.study_place()}."
                if self.study_place()
                else "use the computer at the camp."
            )
        if self.desk and self.desk.n_read:
            t += " Something new to read is waiting; you can read in the library or by any fire" + (
                f", and best at the {self.custom('study')} at the {self.study_place()}, {self.custom('kept')}."
                if self.study_place()
                else "."
            )
        t += (
            self.era_view(h)
            + self.neigh_view(h)
            + self.folk_view(h)
            + self.growth_view(h)
            + self.works_view(h)
            + self.craft_view()
            + self.invent_view(me["place"])
            + self.farm_view(h)
            + self.homes_view(h)
            + self.purse_view(h)
            + self.sweep_view()
            + self.gauges_view(h)
            + self.errands_view(h)
            + self.box_view(h)
            + self.news_view(h)
            + self.tidy_view(h)
            + self.repair_view(h)
        )
        if "invent something for this place" in opts:
            t += " You have an idea for something this place could use, and there is enough in the pack for it."
        now = [a for a in opts if not a.startswith("go to the ") and a != "rest a while"]
        return (
            t
            + "\nYou can do right here: "
            + (
                ", ".join(
                    a
                    + (
                        " (you have not seen this place yet)"
                        if a == "look around" and me["place"] not in self.visited
                        else ""
                    )
                    for a in now
                )
                or "nothing more, move on"
            )
            + "."
        )

    def about(self, p, here):
        """One place in a few words, for the list of places to go to."""
        d = LAND[p]
        need = self.need()[0]
        bits = (
            [
                a.replace(" here", "") + (": needed" if GIVES[a][0] in need else "")
                for a in self.offers(p)
                if self.ready(p, a)
            ]
            + (["a fire"] if self.fire(p) else [])
            + [f"the {self.name(x)}" for x in self.here(p)]
            + (self.farm_about() if p == MILL else [])
            + self.tidy_about(p)
            + self.neigh_about(p)
            + self.growth_about(p)
            + self.works_about(p)
            + self.era_about(p)
            + (["the computer, a question is waiting"] if p == "camp" and self.desk and self.desk.n_look else [])
            + (["good for reading"] if self.desk and self.desk.n_read and self.can_read(p) else [])
            + ([] if p in self.visited else ["not seen yet"])
        )
        return (
            p
            + ("" if d["area"] == here else f" in {SCREENS[d['area']]['name']}")
            + (f" ({', '.join(bits)})" if bits else "")
        )

    # --- doing it ------------------------------------------------------------------------
    def spend(self, h, energy, food):
        me = self.h[h]
        with self.cond:
            me["energy"] = round(min(100, max(0, me["energy"] - energy)), 1)
            me["food"] = round(min(100, max(0, me["food"] - food)), 1)

    def busy_for(self, h, doing, s):
        with self.cond:
            self.h[h]["doing"] = doing
            self.touch()
        self.linger(s * SLOW) if self.works_on and self.phase == "roam" else self.nap(s)
        with self.cond:
            self.h[h]["doing"] = "thinking"

    def wild_do(self, h, a):
        """Does it if it is one of ours. Everything is checked again here: the partner may have been quicker."""
        me = self.h[h]
        at = me["place"]
        if a in GIVES:
            item, lo, hi, chance, cost, secs, doing = GIVES[a]
            with self.cond:
                ok = a in self.offers(at) and self.ready(at, a)
                t = self.tool(HELPS[a]) if ok and a in HELPS else None
                strong = bool(t) and t["kind"].startswith("metal")
            if not ok:
                self.tell(h, f"wanted to {a}, but nothing was left", "fail")
                return True
            self.busy_for(h, doing, secs)
            self.spend(h, cost, cost / 3)
            with self.cond:
                if HELPS.get(a) in ("rod", "bow"):
                    chance += 0.3 if t else 0
                elif t and a.startswith("gather"):
                    lo, hi = lo + (3 if strong else 1), hi + (3 if strong else 1)
                if a == "pick vegetables":
                    lo, hi = lo + len(self.bought("fund", "seeds")), hi + len(self.bought("fund", "seeds"))
                    hi += self.manured() + self.composted()  # what the animals leave behind is good for the garden
                n = (
                    self.put(item, min(self.rng.randint(lo, hi), int(self.level(at, a))), h)
                    if self.rng.random() < chance
                    else 0
                )
                self.take(at, a, n or 1)
                self.touch()  # what got away has been scared off; what did not fit in the pack stays where it grew
                brim = n and self.inv.count(item, h) >= self.limit() and not self.at_home(h)
            verb, _, what = a.partition(" ")
            if verb == "fish":
                what = "fish"
            self.tell(
                h,
                (
                    f"{DONE[verb]} {n} {item}"
                    if verb in DONE
                    else f"caught {n} fish"
                    if verb == "fish"
                    else f"hunted {what} and brought back {n} meat"
                )
                + f" at the {at}"
                if n
                else f"went to {verb}{'' if verb == 'fish' else ' ' + what} at the {at} and came back with nothing",
            )
            self.did(verb, h, at, what, n)
            if brim:
                self.tell(h, f"has a pack full of {item} now: time to carry it home")
            if t:
                with self.cond:
                    self.wear(h, HELPS[a])
        elif a.startswith("eat "):
            k = a.split()[-1]
            with self.cond:
                ok = self.put(k, -1 if k == "meal" else -min(3, self.mine(k, h)), h, own=True)
            if not ok:
                self.tell(h, "reached into the pack, but the food was gone", "fail")
                return True
            self.busy_for(h, "eating", 3)
            self.spend(
                h, -10 if k == "meal" and at == "camp" and self.home_level(h) > 1 else 0, -45 if k == "meal" else 8 * ok
            )
            self.tell(h, "ate a warm meal" if k == "meal" else "ate a handful of berries")
        elif a == "cook a meal":
            with self.cond:
                r = self.raw(h) if self.fire(at) else None
                if r:
                    self.put(r, -1, h, own=True)
                    herb = at == "camp" and self.second(h) == "greenhouse" or self.put("herbs", -1, h, own=True)
            if not r:
                self.tell(h, "wanted to cook, but there was nothing to cook with", "fail")
                return True
            self.busy_for(h, "cooking", 6)
            with self.cond:
                n = self.put("meal", (3 if herb else 2) + (at == "camp" and self.second(h) == "kitchen"), h)
            self.tell(h, f"cooked {n} meals from {r}" + (" and herbs" if herb else ""))
            self.did("cook", h, at, r, n)
        elif a == "make camp here":
            with self.cond:
                ok = not self.fire(at) and all(self.mine(k, h) >= n for k, n in CAMP.items())
                if ok:
                    for k, n in CAMP.items():
                        self.put(k, -n, h, own=True)
            if not ok:
                self.tell(h, "wanted to make camp, but it was not needed any more", "fail")
                return True
            self.busy_for(h, "making camp", 5)
            self.spend(h, 4, 1)
            with self.cond:
                self.camps[at] = dict(self.pitch(at), until=time.time() + FIRE / self.speed)
            self.tell(h, f"made camp at the {at}: the fire is burning")
            self.did("camp", h, at, "camp", 1)
        elif a == "sleep by the fire":
            if not self.fire(at):
                self.tell(h, "wanted to sleep, but the fire had gone out", "fail")
                return True
            home = at == "camp" and self.has(f"{h}'s cottage")
            bed = home or self.lodge_at(at) or self.era_bed(at)
            with self.indoors(h, h if home else None):
                self.busy_for(h, "sleeping", 12 if home else 18)
            self.spend(h, -100 if bed else -90 if self.blanket else -75, 10)
            self.tell(h, f"woke up rested at the {at}")
            self.did("sleep", h, at, "sleep", 1)
        elif a in ("use the computer", *SEEK):
            if self.look_up(h):
                self.spend(h, 3, 2)
            else:
                self.tell(h, "wanted to use the computer, but it was not free or nothing was left to look up", "fail")
        elif (
            self.tidy_do(h, a)
            or self.growth_do(h, a)
            or self.works_do(h, a)
            or self.era_do(h, a)
            or self.craft_do(h, a)
            or self.invent_do(h, a)
            or self.homes_do(h, a)
            or self.farm_do(h, a)
            or self.purse_do(h, a)
            or self.sweep_do(h, a)
            or self.gauges_do(h, a)
            or self.box_do(h, a)
            or self.news_do(h, a)
            or self.dream_do(h, a)
            or self.repair_do(h, a)
        ):
            pass
        elif a == "read a while":
            self.read_some(h, 3 + (self.second(h) == "study"))
            self.spend(h, 3, 2)
        else:
            return False
        self.slip(at, a)
        self.keep_journal()
        return True

    def read_some(self, h, most, now_only=False):
        """Reads up to `most` pieces for the Desk. False if there was nothing to read."""
        n, me = 0, self.h[h]
        cave = me["place"] == self.study_place()
        at_wall = False
        try:
            while (
                n < most and not self.stop and not (n and self.inbox()) and (now_only or not self.urgent())
            ):  # something urgent: off to the library
                j = self.desk.take(now_only, look=False)
                if not j:
                    break
                if cave and not at_wall:
                    self.go_to_spot(h, self.custom("study"))
                    at_wall = True
                with self.cond:
                    me["doing"] = "painting" if cave else "reading"
                    self.touch()
                line = self.desk.do(j, self.brain, h)
                n += 1
                if cave:
                    self.paint(line)
                if line:
                    # a document's name comes from outside (a web address, a file): the model does not get to read it
                    self.tell(h, line, progress=True, heard=re.sub(r"'.*'", "a book", line))
                    self.did("read", h, me["place"], "a sealed book" if j["private"] else j["title"], 1)
                self.nap(1)
        finally:
            with self.cond:
                me["doing"] = "thinking"
        return n > 0

    def look_up(self, h, now_only=False):
        """One question at the computer in the camp, one hero at a time. False if it is taken or there is nothing to look up."""
        me = self.h[h]
        with self.cond:
            if self.screen:
                return False
            self.screen = h
        try:
            cave = me["place"] == self.study_place()
            spot = self.custom("study") if cave else "computer"
            if me["pos"] != SPOTS[spot][HEROES_AT[h]] and not self.walk(h, spot, me["place"] if cave else "camp", spot):
                return False
            j = self.desk.take(now_only, look=True)
            if not j:
                return False
            with self.cond:
                me["doing"] = self.custom("seeking") if cave else "at the computer"
                self.touch()
            line = self.desk.do(j, self.brain, h)
            if line:
                self.tell(h, line, progress=True, heard=re.sub(r"'.*'", "a book", line))
                self.did("lookup", h, me["place"], "a sealed question" if j["private"] else j["title"], 1)
            self.nap(1)
            return True
        finally:
            with self.cond:
                self.screen = None
                me["doing"] = "thinking"
                self.touch()

    def pitch(self, at):
        """Free tiles for a tent and a fire, close to the place but not on anybody's spot."""
        taken = set(SPOTS[at]) | PLOTS | self.era_cells() | self.neigh_cells()
        x, y = SPOTS[at][0]
        cr = area_at((x, y))
        free = lambda p: (
            area_at(p) == cr and 0 < p[0] % 40 < 39 and 0 < p[1] % 24 < 23 and tile(*p) not in SOLID and p not in taken
        )
        near = sorted(
            ((x + i, y + j) for i in range(-5, 6) for j in range(-4, 5)),
            key=lambda p: (abs(p[0] - x) + abs(p[1] - y), p),
        )
        fire = next((p for p in near if free(p)), (x, y))
        taken.add(fire)
        return dict(fire=fire, tent=next((p for p in near if free(p) and free((p[0] + 1, p[1]))), fire))

    # --- the outside -----------------------------------------------------------------------
    def did(self, activity, h, at, what, amount):
        s = SCREENS[LAND[at]["area"]]
        try:
            self.hook_q.put_nowait(
                dict(
                    activity=activity,
                    who=h,
                    what=what,
                    amount=amount,
                    place=at,
                    area=s["name"],
                    biome=s["biome"],
                    time=time.time(),
                )
            )
        except queue.Full:
            print("hooks are too slow: skipped one", activity, flush=True)

    def hook_loop(self, hooks=hooks):
        while not self.stop:
            try:
                e = self.hook_q.get(timeout=1)
            except queue.Empty:
                continue
            f = getattr(hooks, e["activity"], None)
            if not f:
                continue  # a hooks.py from before this activity existed
            try:
                text = f(dict(e))
            except Exception as x:
                print("hook failed:", e["activity"], repr(x), flush=True)
                continue
            if not isinstance(text, str) or not text.strip():
                continue
            text = " ".join(text.split())[:400]
            self.tell("Discovery", text, "note")  # "note": shown, but not among the events the model reads
            if self.save:
                with open(self.root / "discoveries.jsonl", "a") as f:
                    f.write(json.dumps(dict(e, text=text), ensure_ascii=False) + "\n")
