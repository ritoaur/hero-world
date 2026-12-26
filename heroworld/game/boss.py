"""Boss fights. A real one is a siege from wards.py: every blow that counts is a real step there, and the boss falls only when the
service works again. Practice bosses touch nothing. Gear decides how a fight feels, never whether a real repair is done."""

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


class Boss:
    """The part of Game about bosses. Uses its lock, clock, tools and helpers."""

    def boss_setup(self, saved, wards=None, practice_hours=0):
        self.wards, self.foe, self.practice_hours, self.trained = wards, None, practice_hours, time.time()
        self.slain = saved.get("slain", 0)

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
            )
            for h in self.h:
                self.h[h].update(say="", think="", doing="thinking")
            self.phase = "boss"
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
            return
        with self.cond:
            f["over"] = over
            self.slain += over == "won"
            self.trained = time.time()
            if over == "won":
                self.things.add(SHELF, dict(kind=f"{n.removeprefix('the ')} trophy"))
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
            weak=not f["practice"] and bool(self.wards.siege) and self.wards.siege["stage"] != "scout",
        )
