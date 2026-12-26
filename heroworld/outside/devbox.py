"""The dev box by the camp: a practice computer that is broken on purpose now and then. Its imps pop out, and for half an hour looking into it is
one more thing the heroes may do. An invitation and nothing more: no duty, no pay, no reproach. Real work calls a drill off. The drill itself is in
drills.py; what was really broken stays out of the game, and out of this file."""

import json, subprocess, threading, time
from heroworld.atlas.land import FIND_AT, LAND, SPOTS, route, tile
from heroworld.atlas import land
from heroworld.outside.drills import Drill, chance, pick

AT, LOOK = "camp", "look into the dev box"
W, H = 5, 2  # solid ground; the sign and the imps stand above it
GROUND = [(x, 10) for x in (11, 12, 13, 10, 9, 8, 7)]  # where it may stand on the first screen, the best place first
#       which imp pops out for what. "two" always shows the same pair: which two faults it is stays a secret
IMPS = dict(
    stopped=["cork"],
    port=["cork"],
    hang=["cork"],
    spelling=["ink"],
    address=["ink"],
    disk=["cellar"],
    password=["key"],
    rights=["key"],
    certificate=["key"],
    two=["cork", "ink"],
)
DOING = "looking into the dev box", "reading at the dev box", "mending the dev box"
END = {
    "mended": ("Everything answers again. The imps are back in their crate", "win"),
    "not mended": ("The imps have had their fun and take a nap. It was only practice", "note"),
    "nobody came": ("The imps got bored and climbed back into their crate", "note"),
    "called off": ("The practice is called off", "note"),
}


class Gate:
    """The way to the box: a command that takes one question and gives one answer, both JSON."""

    def __init__(self, command, timeout=90):
        self.command, self.timeout = list(command), timeout

    def __call__(self, q):
        p = subprocess.run(self.command, input=json.dumps(q), capture_output=True, text=True, timeout=self.timeout)
        a = json.loads(p.stdout) if p.returncode == 0 else None
        if not isinstance(a, dict):
            raise OSError("the dev box is not in reach")
        return a


def sign(move):
    """What a hero is seen doing during a move."""
    return DOING[1 if move.startswith("read ") else 0 if move.startswith(("look ", "open ")) else 2]


class DevBox:
    """The part of Game about the dev box. The box and the model are only asked from a thread of its own, never with the lock held."""

    def box_setup(self, gate=None, ask=None, keeper=None, name="", run="live", a_day=3, hours=9, gap=90, wait=30):
        """`gate(question)`: box.py. `ask(system, user, length, schema)`: the heroes' mind. `keeper`: drills.Keeper."""
        self.gate_, self.ask_, self.keeper, self.box_name, self.box_run = gate, ask, keeper, name, run
        self.box_on_, self.box_gap, self.box_wait = bool(gate and ask and keeper and a_day), 60 * gap, 60 * wait
        self.box_chance = chance(a_day, hours, gap)
        self.box_in, self.box_plot, self.box_closed = [], None, False
        self.box_seen = self.box_minute = (
            0  # when the practice machine was last asked for, and when the dice were last thrown
        )
        self.box_busy = self.box_going = False  # a question is on its way; a drill is going on
        self.box = dict(state="off", t=time.time(), kinds=[], lamps=[None] * 4, seen="", moves=[], n=0, until=0)
        self.box_kept = dict(t=0, fault="")  # the last alert
        try:
            self.box_kept.update(json.loads((self.root / "devbox.json").read_text()))
        except Exception:
            pass
        if self.box_on_:
            self.box_stand()

    def box_keep(self):
        if self.save:
            f = self.root / "devbox.json"
            t = f.with_suffix(".tmp")
            t.write_text(json.dumps(self.box_kept))
            t.replace(f)

    # --- where it stands -------------------------------------------------------------------------------
    def box_stand(self):
        """The first piece of ground beside the camp that is free and shuts nobody in. Without one there is no dev box."""
        from heroworld.game.craft import PLOTS

        home = [s for p, d in LAND.items() if d["area"] == (0, 0) for s in SPOTS[p]]
        kept = PLOTS | set(home) | {FIND_AT.get(p) for p in LAND} | self.era_cells()
        for x, y in GROUND:
            cells = [(x + i, y + j) for i in range(W) for j in range(H)]
            if any(tile(*c) not in ".,fuwna" or c in kept for c in cells):
                continue
            before = land.GRID[:]
            land.put(cells, "X")
            if all(route(SPOTS[AT][0], s) for s in [*home, (x + 1, y + H), (x + 3, y + H)]):
                self.box_plot = (x, y, W, H)
                return
            land.GRID[:] = before
        print("no room for the dev box at the camp", flush=True)
        self.box_on_ = False

    # --- when it happens -------------------------------------------------------------------------------
    def box_real(self):
        """Something real has come up, or the day is over: no practice now."""
        return bool(
            self.stop
            or self.phase != "roam"
            or self.inbox()
            or self.urgent()
            or self.alarm()
            or self.scene_on()
            or self.evening()
            or self.night_due()
            or (self.reading and self.reading["alarm"])
        )

    def box_practice(self):
        """A drill is going on, or waits for somebody."""
        return self.box_going

    def box_look(self):
        """Called again and again while they roam. Every quarter of an hour: does the practice machine answer? Every minute in which a drill could be: the dice."""
        now = time.time()
        if not self.box_on_ or self.box_busy or self.box_going:
            return
        if now - self.box_seen >= 900 / self.speed:
            self.box_seen, self.box_busy = now, True
            threading.Thread(target=self.box_knock, daemon=True).start()
            return
        if now - self.box_minute < 60 / self.speed:
            return
        self.box_minute = now
        if (
            self.box["state"] == "off"
            or now - self.box_kept["t"] < self.box_gap / self.speed
            or not self.has_time()
            or not any(d["energy"] > 25 and d["food"] > 25 for d in self.h.values())
            or self.box_real()
        ):
            return
        if self.rng.random() < self.box_chance:
            self.box_begin()

    def box_knock(self):
        try:
            there = "error" not in self.gate_(dict(do="here"))
        except Exception:
            there = False
        try:
            if not self.box_closed:  # the first time: drills this game was stopped in get their end
                self.box_closed = self.keeper.close(self.box_run)
            else:
                self.keeper.send()
        except Exception as e:
            print("drills:", repr(e)[:160], flush=True)
        with self.cond:
            if there != (self.box["state"] != "off"):
                self.box_set("well" if there else "off")
            self.box_busy = False

    def box_set(self, state, **more):
        with self.cond:
            self.box.update(state=state, t=time.time(), **more)
            self.touch()

    def box_begin(self, fault=None, seed=None):
        """Something is broken, on purpose."""
        fault, seed = fault or pick(self.rng, self.box_kept["fault"]), seed or self.rng.randrange(1, 1 << 30)
        self.box_going = True
        self.box_kept = dict(t=time.time(), fault=fault)
        self.box_keep()

        def tell(what, x):
            if what == "alert":
                self.box_set(
                    "alert",
                    kinds=IMPS[fault],
                    lamps=[None] * 4,
                    seen=x,
                    moves=[],
                    n=0,
                    until=time.time() + self.box_wait / self.speed,
                )
                self.tell("Village bell", "The imps are out at the dev box by the camp. It is only practice", "note")
            elif what == "move":
                self.box_move(x)
            elif what == "step":
                self.box_step(x)
            else:
                self.box_end(x["result"])

        def go():
            r = None
            try:
                r = Drill(
                    self.gate_,
                    self.ask_,
                    self.keeper.write,
                    run=self.box_run,
                    name=self.box_name,
                    heroes=lambda: self.box_in[:],
                    stop=self.box_real,
                    tell=tell,
                    wait=self.box_waits,
                ).play(fault, seed)
            except Exception as e:
                print("dev box:", repr(e)[:200], flush=True)
            finally:
                with self.cond:
                    if self.box["state"] in ("alert", "broken"):
                        self.box_end("called off")
                    self.box_in.clear()
                    self.box_going = False
                    if r is None:
                        self.box_seen = 0  # nothing came of it: is the practice machine still there?
                    self.touch()

        threading.Thread(target=go, daemon=True).start()

    def box_waits(self):
        """Comes back when somebody has come, when half an hour is over, or when something real has come up."""
        while True:
            with self.cond:
                if self.box_in:
                    self.box_set("broken")
                    return ""
                if time.time() >= self.box["until"]:
                    self.box["state"] = "well"  # who comes now comes too late
                    return "nobody came"
            if self.box_real():
                return "called off"
            time.sleep(min(0.5, 10 / self.speed))

    def box_move(self, x):
        """A hero has decided: they say so and do it."""
        with self.cond:
            me = self.h[x["hero"]]
            me.update(doing=sign(x["action"]), think=x["why"], by="", say=x["say"], say_t=time.time())
            if x["say"]:
                self.feed.append(dict(t=time.time(), who=x["hero"], text=x["say"], kind="say"))
            self.box["n"] += 1
            self.box["moves"] = [*self.box["moves"], [x["hero"], x["action"]]][-4:]
        self.tell(x["hero"], f"at the dev box: {x['action']}", "note")

    def box_step(self, s):
        """What came of it. A step lasts six seconds at least, or nobody could follow."""
        with self.cond:
            if s["action"] == "look which programs run":
                self.box["lamps"] = [": running" in line for line in s["answer"].splitlines()[:4]]
            if s["page"]:
                self.box["seen"] = s["page"]
            self.touch()
        self.nap(max(0, 6 - s["seconds"]))

    def box_end(self, result):
        state = {"mended": "mended", "not mended": "missed"}.get(result, "well")
        self.box_set(state, **({"lamps": [True] * 4} if result == "mended" else {}))
        self.tell("The dev box", *END[result])

    # --- the heroes --------------------------------------------------------------------------------------
    def box_open(self, h):
        return self.box_going and self.box["state"] in ("alert", "broken") and h not in self.box_in

    def box_options(self, h, at):
        return [LOOK] if self.box_open(h) and at == AT and not self.weary(h) else []

    def box_goals(self, h):
        return [AT] if self.box_open(h) and self.h[h]["place"] != AT and not self.weary(h) else []

    def box_invite(self, h):
        """Beside the work whose time it is (building, tidying): an invitation that is not on offer would be none."""
        at = self.h[h]["place"]
        return self.box_options(h, at) + [f"go to the {p}" for p in self.box_goals(h)]

    def box_view(self, h):
        if not self.box_open(h):
            return ""
        o = self.other(h)
        return (
            " The imps are out at the dev box by the camp and have broken something. It is only practice: go if you feel like it."
            + (f" {o} is there and would be glad of company." if o in self.box_in else "")
        )

    def box_do(self, h, a):
        if a != LOOK:
            return False
        x, y, *_ = self.box_plot
        to = (x + (1, 3)[list(self.h).index(h)], y + H)
        there = self.box_open(h) and self.stride(h, to, "dev box") is not None
        with self.cond:
            if there:
                self.h[h].update(pos=to, path=[], dest=None, place=AT, doing="thinking")
            here = there and self.box_open(h)
            if here:
                self.box_in.append(h)
                self.h[h].update(doing=DOING[0], say="", think="")
            self.touch()
        if here:
            self.tell(h, "looks into the dev box")
        else:
            self.tell(h, "wanted to look into the dev box, but the imps were gone", "fail")
        return True

    def box_call(self, h):
        return self.phase == "roam" and h in self.box_in

    def box_beat(self, h):
        """While a drill goes on its heroes stay with it; what they do there is decided in the drill. Costs neither food nor energy."""
        self.nap(1)
        with self.cond:
            if h not in self.box_in:
                self.h[h].update(doing="thinking")
                self.touch()

    # --- the page ------------------------------------------------------------------------------------------
    def box_state(self):
        """For the watch page: no name of the fault, and never what was really broken."""
        if not self.box_on_:
            return None
        return dict(self.box, plot=list(self.box_plot), who=self.box_in[:])
