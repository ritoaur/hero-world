"""Boss fights. A real one is a siege from wards.py: every blow that counts is a real step there, and the boss falls only when the
service works again. Practice bosses touch nothing. Gear decides how a fight feels, never whether a real repair is done.

While a real boss stands it raids the village: every few seconds it breaks away from the ruins and strikes a building on the
home screen, the nearest first. Each strike is written down in `wreck` (which building, how badly, from which fight) and kept
over a restart. Nothing stands again by itself. Once the fight is won, or the service works again after a retreat, what was
broken can be repaired by hand: a hero at the camp takes one building a step back at a time, from rubble to smoking to cracked
to whole. Nothing here slows a repair of the service or is a must for the heroes: the buildings keep working, only their look
changes, and repairing them is one more thing they may choose."""

import time

from heroworld import days
from heroworld.things.items import SHELF

HP, DRILL = 100, 160
AT = "ruins"
STEP = {
    "status": "study its shape",
    "logs": "read its tracks",
    "machine": "feel the ground",
    "allies": "look for its allies",
    "repair": "strike its weak spot",
}
SAID = {
    "status": "studied its shape",
    "logs": "read its tracks",
    "machine": "felt the ground tremble",
    "allies": "counted its allies",
    "repair": "struck its weak spot with all their might",
}
HIT = {"": 3, "stone sword": 7, "metal sword": 13}
COVER = {"": 0, "wooden shield": 0.35, "metal shield": 0.6}
PRACTICE = ("the Straw Golem", "the Old Scarecrow", "the Moss Troll")
RUBBLE = 3  # how bad a building can get: 1 cracked, 2 smoking, 3 in rubble
RAID = dict(
    first=8, every=12, most=3
)  # seconds until the first strike and between strikes; buildings one boss gets through
RAID_BIG = dict(first=6, every=8, most=5)  # a boss that harms more than one service
STRUCK = ("cracked the walls of the {}", "set the {} smoking", "left the {} in rubble")
SPOT = (6, 20)  # the ruins on the home screen, in tiles
SPARED = ("cottage", "garden")  # nobody's home is struck, and a field has no walls to break
REPAIR = (14, 8, 3)  # one step of repairing a building: seconds, energy, food
REPAIRED = (  # by how bad it was before the step
    "patched the last cracks: the {} stands again",
    "put out the smoke and raised the walls of the {}",
    "cleared the rubble of the {}",
)


class Boss:
    """The part of Game about bosses. Uses its lock, clock, tools and helpers."""

    def boss_setup(self, saved, wards=None, practice_hours=0):
        self.wards, self.foe, self.practice_hours, self.trained = wards, None, practice_hours, time.time()
        self.slain = saved.get("slain", 0)
        self.wreck, self.wreck_t = {}, 0
        for n, e in (saved.get("wreck") or {}).items():  # {"number of the building": level, t, ward, free}
            if (
                isinstance(e, dict)
                and e.get("level") in range(1, RUBBLE + 1)
                and isinstance(e.get("ward"), dict)
                and isinstance(e["ward"].get("key"), str)
            ):
                self.wreck[str(n)] = dict(
                    level=e["level"], t=float(e.get("t") or 0), ward=e["ward"], free=e.get("free") is True
                )

    def alarm(self):
        return bool(self.wards and self.wards.siege)

    def gear(self):
        return (self.tool("sword") or {}).get("kind", ""), (self.tool("shield") or {}).get("kind", "")

    def boss_options(self, h):
        me, f = self.h[h], self.foe
        if not f or f["over"]:
            return ["catch your breath"]
        if me["place"] != AT:
            return [f"go to the {AT}"]
        if not f["practice"]:
            todo = [STEP[k] for k in self.wards.todo() if k not in f["taken"]]
            if todo:
                return todo
        out = [] if me["energy"] <= 10 else ["strike"]
        return out + ["guard your partner"] + (["eat a meal"] if self.mine("meal", h) and me["energy"] < 60 else [])

    def boss_view(self, h):
        f, (sword, shield) = self.foe, self.gear()
        if not f or f["over"]:
            return "The fight is over."
        me = self.h[h]
        t = [
            f"{f['name'][0].upper() + f['name'][1:]} has risen at the {AT}! "
            + (
                "It is only practice, but give it your best."
                if f["practice"]
                else "It harms the realm, and only you two can stop it."
            ),
            f"You are at the {me['place']}. Its strength: {self.boss_hp()} of {HP}. Your energy: {round(me['energy'])} of 100. You two carry {sword or 'no sword'} and {shield or 'no shield'}.",
        ]
        if not f["practice"] and self.wards.siege:
            t.append(
                {
                    "scout": "Its weak spot is still hidden: scout it from every side first.",
                    "repair": "Its weak spot is open: strike it now!",
                    "striking": "Its weak spot is being struck!",
                    "check": "Its weak spot was struck. Hold it off until it falls.",
                }[self.wards.siege["stage"]]
            )
        return "\n".join(t + ["Recent events: " + ("; ".join(self.events) or "none")])

    def boss_hp(self):
        """For a real boss: how far the repair is. Blows only show."""
        f = self.foe
        if f["over"] == "won":
            return 0
        if f["practice"]:
            return max(0 if f["over"] else 1, round(100 * f["hp"] / DRILL))
        s = self.wards.siege
        if not s:
            return 1
        return {"scout": HP - 10 * len(s["found"]), "repair": 55, "striking": 45, "check": 30 - 8 * s.get("good", 0)}[
            s["stage"]
        ]

    def boss_do(self, h, a):
        f = self.foe
        if a == "catch your breath":
            self.nap(1)
            return
        k = next((k for k, v in STEP.items() if v == a), None)
        if k:
            with self.cond:
                if f["over"] or k in f["taken"] or k not in self.wards.todo():
                    return
                f["taken"].add(k)
            try:
                self.busy_for(h, "fighting" if k == "repair" else "searching", 2)
                ok = self.wards.step(k, h)
            finally:
                with self.cond:
                    f["taken"].discard(k)
            if ok:
                self.tell(h, SAID[k], progress=True)
            return
        if a == "eat a meal":
            with self.cond:
                ok = self.put("meal", -1, h, own=True)
            if ok:
                self.busy_for(h, "eating", 2)
                self.spend(h, -25, -45)
                self.tell(h, "gulped down a warm meal")
            return
        if a == "guard your partner":
            with self.cond:
                f["guard"] = h
            self.busy_for(h, "guarding", 4)
            self.spend(h, -4, 1)
            return
        self.busy_for(h, "fighting", 3)
        sword, shield = self.gear()
        with self.cond:
            if f["over"]:
                return
            t = self.tool("sword")
            hit = round(HIT[sword] * (0.7 + 0.6 * self.rng.random()) * (0.8 + 0.4 * (t["quality"] / 255 if t else 0)))
            f["hp"] -= hit if f["practice"] else 0
            back = self.rng.random() < 0.6
            hurt = (
                (14 if f["big"] else 10) * (1 - COVER[shield]) * (0.4 if f["guard"] == self.other(h) else 1)
                if back
                else 0
            )
            if back and f["guard"] == self.other(h):
                f["guard"] = None
            if t:
                self.wear(h, "sword")
            if back and self.tool("shield"):
                self.wear(h, "shield")
        self.spend(h, (2 + hurt) * (0.75 if self.second(h) == "trophy hall" else 1), 1)
        self.tell(h, f"struck {f['name']}" + (" and took a blow" if back else ""))

    # --- raids: what a boss breaks, and when it stands again -----------------------------------
    def raid_targets(self):
        """What a boss can reach: the buildings on the home screen, the nearest to the ruins first."""
        near = lambda b: (
            (b["plot"][0] + b["plot"][2] / 2 - SPOT[0]) ** 2 + (b["plot"][1] + b["plot"][3] / 2 - SPOT[1]) ** 2,
            b["n"],
        )
        return sorted(
            (
                b
                for b in self.built
                if b.get("plot") and tuple(b["area"]) == (0, 0) and not any(k in b["kind"] for k in SPARED)
            ),
            key=near,
        )

    def raid_plan(self, f, wait):
        """Which building it goes for next and when the strike lands. None: nothing left that it may break."""
        k = RAID_BIG if f["big"] else RAID
        b = next(
            (b for b in self.raid_targets()[: k["most"]] if self.wreck.get(str(b["n"]), {}).get("level", 0) < RUBBLE),
            None,
        )
        f["raid"] = b and dict(n=b["n"], kind=b["kind"], t=time.time() + k[wait] / self.speed)

    def raid_look(self, f, s):
        """Called all through a real fight: when its time has come, the strike lands."""
        with self.cond:
            r = f["raid"]
            if not r or f["over"] or s["end"] or time.time() < r["t"]:
                return
            w = s["ward"]
            e = self.wreck.setdefault(str(r["n"]), dict(level=0))
            e.update(
                level=min(RUBBLE, e["level"] + 1),
                t=time.time(),
                ward=dict(key=w["key"], kind=w["kind"], pages=list(w.get("pages", ()))),
                free=False,  # struck again while it was being repaired: that waits until this fight is settled too
            )
            self.raid_plan(f, "every")
        self.tell(f["name"][0].upper() + f["name"][1:], STRUCK[e["level"] - 1].format(r["kind"]), "note")

    def wreck_free(self, which):
        """The boss has no hold on those buildings any more: from now on they can be repaired by hand. A record of a
        building that is no longer there is dropped."""
        with self.cond:
            here = {str(b["n"]): b["kind"] for b in self.built if "n" in b}
            up = [n for n, e in self.wreck.items() if not e["free"] and which(e)]
            for n in up:
                if n in here:
                    self.wreck[n]["free"] = True
                else:
                    del self.wreck[n]
            kinds = [here[n] for n in up if n in here]
        if kinds:
            self.tell(
                "Village bell",
                "The danger is over. What was broken can be repaired now: the " + ", the ".join(dict.fromkeys(kinds)),
                "note",
            )
        if up:
            self.keep_journal()

    def wreck_look(self):
        """Called again and again: what a boss broke before it got away can be repaired once that service works."""
        if self.foe or all(e["free"] for e in self.wreck.values()) or time.time() - self.wreck_t < 30 / self.speed:
            return
        self.wreck_t = time.time()
        down = lambda e: self.wards.down(**e["ward"]) if self.wards else False
        self.wreck_free(lambda e: down(e) is False)

    # --- repairing by hand, while they roam -----------------------------------------------------
    def repair_todo(self):
        """What can be repaired now, the worst first: (number of the building, its kind, how bad it is)."""
        here = {str(b["n"]): b["kind"] for b in self.built if "n" in b}
        return sorted(
            ((int(n), here[n], e["level"]) for n, e in self.wreck.items() if e["free"] and n in here),
            key=lambda x: (-x[2], x[0]),
        )

    def repair_options(self, h, at):
        if at != "camp" or self.weary(h):
            return []
        return [f"repair the {k}" for _, k, _ in self.repair_todo()[:1]]  # both may work on the same one

    def repair_goals(self, h):
        return ["camp"] if self.repair_todo() else []

    def repair_view(self, h):
        kinds = list(dict.fromkeys(k for _, k, _ in self.repair_todo()))
        if not kinds:
            return ""
        return (
            f" The last boss fight left the {', the '.join(kinds)} broken. "
            f"{'It' if len(kinds) == 1 else 'They'} can be repaired at the camp, a step at a time, whenever you like."
        )

    def repair_do(self, h, a):
        if not a.startswith("repair the "):
            return False
        kind = a[11:]
        with self.cond:
            x = next((x for x in self.repair_todo() if x[1] == kind and self.h[h]["place"] == "camp"), None)
        if not x:
            self.tell(h, f"wanted to repair the {kind}, but there was nothing left to do", "fail")
            return True
        n = str(x[0])
        self.busy_for(h, "building", REPAIR[0])
        with self.cond:
            e = self.wreck.get(n)
            was = e["level"] if e and e["free"] else 0
            if was:
                e.update(level=was - 1, t=time.time())
                if not e["level"]:
                    del self.wreck[n]
        if not e:  # the partner was quicker with the last step
            self.tell(h, f"lent a hand at the {kind}, and it was done")
        elif not was:  # struck again meanwhile: that step is lost, and it waits until the new fight is settled
            self.tell(h, f"had to leave the {kind}: it was struck again", "fail")
        else:
            self.spend(h, *REPAIR[1:])
            self.tell(h, REPAIRED[was - 1].format(kind), progress=True)
            if was == 1:
                self.deed("small", f"rebuilt-{n}-{int(time.time())}")
        return True

    def wreck_state(self):
        """For the watch page: the number of each broken building and how bad it is. No names of services."""
        return sorted([int(n), e["level"]] for n, e in self.wreck.items())

    def fight(self, practice=False):
        """From the alarm to the end. A quest that arrives meanwhile waits."""
        s = None if practice else self.wards.siege
        if not practice and not s:
            return
        n = self.rng.choice(PRACTICE) if practice else s["boss"]
        with self.cond:
            self.quest, self.items = None, []
            self.gate = self.free = True
            self.lever = self.key = None
            self.events.clear()
            self.foe = dict(
                name=n,
                practice=practice,
                big=not practice and s["big"],
                hp=DRILL if practice else HP,
                over=None,
                guard=None,
                taken=set(),
                look=sum(map(ord, n)) % 4,
                t=time.time(),
                raid=None,
            )
            if not practice:
                self.raid_plan(self.foe, "first")
            aside = [
                h for h in self.h if self.h[h].get("set")
            ]  # at work on a news reel: it waits, and they come back to it
            for h in self.h:
                self.h[h].update(say="", think="", doing="thinking")
            self.phase = "boss"
        for h in aside:
            self.tell(h, "sets the reel work aside", "note")
        self.tell(
            "Village bell",
            f"{n[0].upper() + n[1:]} has risen at the {AT}!" + (" A practice fight" if practice else " To arms!"),
            "note",
        )
        f = self.foe
        end = time.time() + 1200 / self.speed
        shown = None
        while not self.stop:
            with self.cond:
                self.cond.wait(min(0.5, 30 / self.speed))
                now = self.boss_hp()
                if now != shown:
                    shown = now
                    self.touch()
            if practice:
                if f["hp"] <= 0:
                    over = "won"
                    break
                if all(d["energy"] <= 10 for d in self.h.values()) or time.time() > end or self.alarm():
                    over = "retreated"
                    break
            elif s["end"]:
                over = s["end"]
                break
            else:
                self.raid_look(f, s)
        else:
            return
        with self.cond:
            f["over"] = over
            self.slain += over == "won"
            self.trained = time.time()
            if over == "won":
                self.things.add(SHELF, dict(kind=f"{n.removeprefix('the ')} trophy"))
        if over == "won" and not practice:
            self.wreck_free(
                lambda e: e["ward"]["key"] == s["ward"]["key"]
            )  # the realm is safe: what it broke can be repaired
        self.tell(
            "Village bell",
            f"{n[0].upper() + n[1:]} "
            + (
                "has fallen! The realm is safe"
                if over == "won"
                else "slipped away. The heroes will train harder"
                if practice
                else "retreated. Word has been sent"
            ),
            "win" if over == "won" else "note",
        )
        self.settle_boss(over)
        self.keep_journal()
        self.nap(6)
        if not practice:
            day = days.day(f["t"])
            key = f"{s['ward']['key']}:{day}"
            if over == "won":
                self.paid("boss", key)
            elif len(s["found"]) == 4:
                self.paid("escape", key)
            self.wards.leave(s)
        with self.cond:
            self.foe = None
        self.go_home()

    def settle_boss(self, over):
        self.nap(2)
        with self.cond:
            self.phase = "won" if over == "won" else "rest"
            self.touch()
        self.settle()

    def want_practice(self):
        """Only well-equipped, rested heroes look for a practice fight."""
        return bool(
            self.practice_hours
            and not self.scene_on()
            and not self.box_practice()
            and all(self.gear())
            and time.time() - self.trained > self.practice_hours * 3600 / self.speed
            and all(d["energy"] > 60 and d["food"] > 40 for d in self.h.values())
        )

    def boss_state(self):
        f = self.foe  # the watch page is open to the network: no service names here
        return f and dict(
            name=f["name"],
            practice=f["practice"],
            big=f["big"],
            look=f["look"],
            hp=self.boss_hp(),
            over=f["over"],
            t=f["t"],  # when it rose, and its next strike: the number of a building and when it lands
            raid=f["raid"] and [f["raid"]["n"], f["raid"]["t"]],
            weak=not f["practice"] and bool(self.wards.siege) and self.wards.siege["stage"] != "scout",
        )
