"""Looking after the land. A camp whose fire has gone out stays standing until somebody clears it away, and living outdoors leaves the odd bit of
litter. The heroes can pack up when they leave, pick up what they see, and a few times a day there is a tidying time for the rest. What they
collect is sorted at the camp: compost for the garden, the rest is used again. It earns no coins, and an untidy land never blocks anything."""

import time

from heroworld.atlas.land import LAND, SPOTS, SOLID, area_at, tile

#         what it turns into when it is sorted: compost, or something for the pack
LITTER = {
    "apple core": "compost",
    "fish bones": "compost",
    "leaf wrapper": "compost",
    "wood shavings": "wood",
    "frayed rope": "reeds",
    "broken bottle": "sand",
    "bent tin": "ore",
}
WIND = ("broken bottle", "bent tin", "frayed rope")  # what blows in from elsewhere
SLIPS = {
    "eat berries": ("apple core", 0.2),
    "eat a meal": ("leaf wrapper", 0.2),
    "cook a meal": ("leaf wrapper", 0.2),
    "fish here": ("frayed rope", 0.1),
    "gather wood": ("wood shavings", 0.1),
    "gather driftwood": ("wood shavings", 0.1),
}
A_PLACE, IN_ALL, BAG, GUST, SPROUT = (
    2,
    30,
    8,
    7200,
    86400,
)  # litter per place and in all, a full bag, seconds between gusts, how long new flowers show
PICK, CLEAR, PACK, SORT = (
    "pick up the litter here",
    "clear away the old camp",
    "put out the fire and pack up the camp",
    "sort the litter bag",
)


class Tidy:
    """The part of Game about keeping the land clean. Uses its lock, camps, pack and helpers."""

    def tidy_setup(self, s, config=None):
        c = config if isinstance(config, dict) else {}
        ok = lambda v, a, b: type(v) in (int, float) and a <= v <= b
        now = time.time()
        self.tidy_every = 3600 * (c["every_hours"] if ok(c.get("every_hours"), 0.05, 240) else 4) / self.speed
        self.tidy_long = 60 * (c["minutes"] if ok(c.get("minutes"), 1, 240) else 20) / self.speed
        self.tidy_on = config is not None and not c.get("off")
        o = s.get("tidy") if isinstance(s.get("tidy"), dict) else {}
        n = lambda k, d=0: o[k] if type(o.get(k)) in (int, float) else d
        cell = lambda x: isinstance(x, list) and len(x) == 2 and all(type(v) is int for v in x)
        self.tidy = dict(
            litter={
                p: [
                    dict(kind=x["kind"], cell=x["cell"])
                    for x in l
                    if isinstance(x, dict) and x.get("kind") in LITTER and cell(x.get("cell"))
                ][:A_PLACE]
                for p, l in (o.get("litter") if isinstance(o.get("litter"), dict) else {}).items()
                if p in LAND and isinstance(l, list)
            },
            bag={
                k: int(v)
                for k, v in (o.get("bag") if isinstance(o.get("bag"), dict) else {}).items()
                if k in LITTER and type(v) is int and v > 0
            },
            sprouts=[
                x
                for x in (o.get("sprouts") if isinstance(o.get("sprouts"), list) else [])
                if isinstance(x, dict) and cell(x.get("cell")) and type(x.get("t")) in (int, float)
            ][-60:],
            picked=int(n("picked")),
            cleared=int(n("cleared")),
            compost=min(now, n("compost")),
            next=min(n("next", now), now + self.tidy_every),
            until=min(n("until"), now + self.tidy_long),
            gust=min(n("gust", now), now),
        )
        self.tidy["litter"] = {p: l for p, l in self.tidy["litter"].items() if l}
        if not self.tidy_on:
            self.camps = {p: c for p, c in self.camps.items() if c["until"] > now}

    def tidy_saved(self):
        return dict(tidy=self.tidy)

    # --- how it looks ------------------------------------------------------------------------------
    def cold(self, p):
        c = self.camps.get(p)
        return bool(c) and c["until"] <= time.time()

    def messy(self):
        return [p for p in LAND if self.cold(p) or self.tidy["litter"].get(p)] if self.tidy_on else []

    def bagged(self):
        return sum(self.tidy["bag"].values())

    def tidying(self):
        return self.tidy_on and time.time() < self.tidy["until"]

    def composted(self):
        return time.time() - self.tidy["compost"] < 86400 / self.speed

    def drop(self, p, kind):
        """A piece of litter on a free tile near the place, never where somebody stands. Call with the lock held."""
        l = self.tidy["litter"].get(p, [])
        if (
            not self.tidy_on
            or p not in LAND
            or len(l) >= A_PLACE
            or sum(map(len, self.tidy["litter"].values())) >= IN_ALL
        ):
            return False
        x, y = SPOTS[p][0]
        taken = (
            {tuple(s) for s in SPOTS[p]}
            | {tuple(q["cell"]) for q in l}
            | {tuple(c[k]) for c in self.camps.values() for k in ("fire", "tent")}
            | {(c["tent"][0] + 1, c["tent"][1]) for c in self.camps.values()}
        )
        free = [
            (x + i, y + j)
            for i in range(-4, 5)
            for j in range(-3, 4)
            if area_at((x + i, y + j)) == LAND[p]["area"]
            and (x + i, y + j) not in taken
            and tile(x + i, y + j) not in SOLID
        ]
        if not free:
            return False
        self.tidy["litter"].setdefault(p, []).append(dict(kind=kind, cell=list(self.rng.choice(free))))
        return True

    def slip(self, at, a):
        """Now and then something is left lying after a meal or some work out in the land."""
        if a in SLIPS and at != "library" and self.tidy_on and self.rng.random() < SLIPS[a][1]:
            with self.cond:
                self.drop(at, SLIPS[a][0])
                self.touch()

    def tidy_look(self):
        """Once a second while they roam: gusts of wind, and the start and end of a tidying time."""
        if not self.tidy_on:
            return
        t, now, say = self.tidy, time.time(), None
        with self.cond:
            if now - t["gust"] > GUST / self.speed:
                t["gust"] = now
                self.drop(self.rng.choice([p for p in sorted(LAND) if p != "library"]), self.rng.choice(WIND))
            t["sprouts"] = [x for x in t["sprouts"] if now - x["t"] < SPROUT / self.speed]
            n = len(self.messy())
            if t["until"] and (now >= t["until"] or not n and not t["bag"]):
                t.update(until=0, next=now + self.tidy_every)
                say = "Tidying time is over. " + (
                    "The whole land is clean"
                    if not n
                    else f"{n} {'place still needs' if n == 1 else 'places still need'} care"
                )
            elif not t["until"] and now >= t["next"]:
                if n >= 3:
                    t["until"] = now + self.tidy_long
                    say = f"Tidying time: {n} places need care. The heroes set some time aside for the land"
                else:
                    t["next"] = now + self.tidy_every / 4
        if say and not t["until"] and not n:
            self.deed("small", f"tidy-{int(now)}")
        if say:
            self.tell("Village bell", say, "note")
            self.keep_journal()

    # --- what is possible ----------------------------------------------------------------------------
    def tidy_options(self, h, at):
        if not self.tidy_on or self.weary(h):
            return []
        out = []
        me, o = self.h[h], self.h[self.other(h)]
        if self.tidy["litter"].get(at):
            out.append(PICK)
        if self.cold(at):
            out.append(CLEAR)
        elif (
            at in self.camps
            and me["energy"] >= 60
            and at not in (o["place"], o["dest"])
            and not (self.raw(h) and self.mine("meal", h) < 3)
        ):
            out.append(PACK)
        if at == "camp" and (self.bagged() >= BAG or self.bagged() and (self.tidying() or not self.messy())):
            out.append(SORT)
        return out

    def tidy_goals(self, h):
        """In a tidying time the nearest places that need it, one the partner is not heading for; a full bag goes home at any time."""
        if not self.tidy_on:
            return []
        at = self.h[h]["place"]
        o = self.h[self.other(h)]
        m = set(self.messy()) - {at, o["dest"], o["place"]} if self.tidying() else set()
        out = []
        for _ in range(2):
            p = self.near(at, lambda q: q in m)
            if p:
                out.append(p)
                m.discard(p)
        if self.bagged() >= BAG or self.bagged() and self.tidying() and not m and not out:
            out.append("camp")
        return out

    def tidy_must(self, h):
        """Time set aside is set aside: while it lasts only tidying is offered, and what cannot wait. A full bag is sorted as soon as they are at the camp."""
        at = self.h[h]["place"]
        me = self.h[h]
        can = self.tidy_options(h, at)
        if me["energy"] < 30 or me["food"] < 35 or not (self.tidying() or self.bagged() >= BAG and SORT in can):
            return None
        out = [a for a in can if a != PACK] or [f"go to the {p}" for p in self.tidy_goals(h) if p != at]
        return (
            [a for a in self.farm_options(h, at) if a.startswith("look after")] + out + ["rest a while"]
            if out
            else None
        )

    def tidy_view(self, h):
        if not self.tidy_on:
            return ""
        at = self.h[h]["place"]
        l = self.tidy["litter"].get(at)
        t = ""
        can = self.tidy_options(h, at)
        if PICK in can:
            t += f"\nLitter lies on the ground right here ({', '.join(x['kind'] for x in l)}). This land is your home: {PICK}."
        if CLEAR in can:
            t += f"\nAn old camp with cold ashes still stands right here. Leave the land as you found it: {CLEAR}."
        if PACK in can:
            t += f"\nNobody needs the camp here any more. Before you walk on, {PACK}, so the land stays clean."
        if self.tidying():
            g = [p for p in self.tidy_goals(h) if p != "camp"]
            n = len(self.messy())
            t += (
                f"\nIt is tidying time: {n} {'place needs' if n == 1 else 'places need'} care, and you two set this time aside for it."
                + (f" Next is the {g[0]}." if g and not can else "")
            )
        if SORT in can:
            t += f"\nThe litter bag holds {self.bagged()} pieces: {SORT} here, for compost and things to use again."
        elif self.bagged() >= BAG:
            t += "\nThe litter bag is full: sort it at the camp."
        return t

    def tidy_about(self, p):
        return (
            []
            if not self.tidy_on
            else (["an old camp to clear away"] if self.cold(p) else [])
            + (["litter to pick up"] if self.tidy["litter"].get(p) else [])
        )

    # --- doing it --------------------------------------------------------------------------------------
    def tidy_do(self, h, a):
        if a not in (PICK, CLEAR, PACK, SORT):
            return False
        at = self.h[h]["place"]
        t = self.tidy
        if a not in self.tidy_options(h, at):
            self.tell(h, "wanted to tidy up, but it was done already", "fail")
            return True
        self.busy_for(h, "tidying", 6 if a == CLEAR else 4)
        now = time.time()
        with self.cond:
            ok = (
                a in self.tidy_options(h, at) and self.phase == "roam"
            )  # the partner may have been quicker, or a quest has begun
            if ok and a == PICK:
                got = t["litter"].pop(at)
                t["picked"] += len(got)
                for x in got:
                    t["bag"][x["kind"]] = t["bag"].get(x["kind"], 0) + 1
            elif ok and a in (CLEAR, PACK):
                c = self.camps.pop(at)
                t["cleared"] += 1
                back = [k for k in ("wood", "stone") if self.put(k, 1, h)]
                if a == CLEAR:
                    t["sprouts"].append(dict(cell=list(c["fire"]), t=now))
            elif ok:
                n = self.bagged()
                soil = sum(v for k, v in t["bag"].items() if LITTER[k] == "compost")
                again = {}
                for k, v in t["bag"].items():
                    if LITTER[k] != "compost":
                        again[LITTER[k]] = again.get(LITTER[k], 0) + self.put(LITTER[k], v, h)
                t["bag"] = {}
                t["compost"] = now if soil else t["compost"]
            self.touch()
        if not ok:
            self.tell(h, "wanted to tidy up, but it was done already", "fail")
            return True
        self.spend(h, 2, 1)
        self.keep_journal()
        give = lambda b: f" and kept the {' and '.join(b)}" if b else ""
        if a == PICK:
            self.tell(h, f"picked up litter at the {at}: {', '.join(x['kind'] for x in got)}")
            self.did("tidy", h, at, "litter", len(got))
        elif a == CLEAR:
            self.tell(h, f"cleared away the old camp at the {at}{give(back)}. Grass and flowers can grow there again")
            self.did("tidy", h, at, "camp", 1)
        elif a == PACK:
            self.tell(h, f"put out the fire at the {at}, packed up{give(back)} and left no trace")
            self.did("tidy", h, at, "camp", 1)
        else:
            parts = ([f"{soil} for the compost"] if soil else []) + [f"{v} {k}" for k, v in again.items() if v]
            self.tell(h, f"sorted {n} pieces of litter at the camp" + (": " + ", ".join(parts) if parts else ""))
            self.did("tidy", h, at, "sorting", n)
        return True

    def tidy_state(self):
        if not self.tidy_on:
            return None
        t = self.tidy
        return dict(
            litter=[dict(x, at=p) for p, l in t["litter"].items() for x in l],
            sprouts=[x["cell"] for x in t["sprouts"]],
            bag=self.bagged(),
            picked=t["picked"],
            cleared=t["cleared"],
            messy=len(self.messy()),
            now=self.tidying(),
        )
