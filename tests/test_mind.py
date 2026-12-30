"""The card: making room for our model. No card and no model needed: python3 tests/test_mind.py"""

import root  # first: the way to the game's code
import tempfile
from pathlib import Path
from heroworld.atlas import startmap  # first: the tests do not depend on how far the world has grown
from heroworld import mind
from heroworld.mind import Mind, NEEDS_MB


def card(status, used, total=8176):
    d = Path(tempfile.mkdtemp())
    (d / "power").mkdir()
    for k, v in {
        "power/runtime_status": status,
        "mem_info_vram_total": total << 20,
        "mem_info_vram_used": used << 20,
    }.items():
        (d / k).write_text(str(v))
    mind.card_dir = lambda device="": str(d) + "/"
    return d


class Clock:
    def __init__(self):
        self.t = 1000
        self.at = {}

    def time(self):
        return self.t

    def sleep(self, s):
        self.t += s
        for k in [k for k in self.at if k <= self.t]:
            self.at.pop(k)()


def go(status, used, at=None):
    d = card(status, used)
    m = Mind("x")
    m.blocked = lambda: None
    c = mind.time = Clock()
    c.at = {1000 + k: (lambda f=f: f(d, m)) for k, f in (at or {}).items()}
    m.make_room()
    return c.t - 1000


assert go("suspended", 8100) == 0 and go("active", 8176 - NEEDS_MB) == 0  # asleep, or room enough: at once
assert (
    go("active", 8100, {7: lambda d, m: (d / "power/runtime_status").write_text("suspended")}) == 7
)  # full: until it slept
assert go("active", 8100) == 45  # never sleeps: start anyway
assert (
    go("active", 8100, {3: lambda d, m: setattr(m, "blocked", lambda: "picture")}) == 3
    and go("active", 8100, {4: lambda d, m: setattr(m, "closing", True)}) == 4
)
mind.card_dir = lambda device="": None
m = Mind("x")
m.blocked = lambda: None
m.make_room()  # no card at all
d = card("active", 8100)
m = Mind("x")
m.blocked = lambda: "picture"
m.start()
assert (m.state, m.why, m.proc) == ("resting", "picture", None)
# why they rest: a card that is away is not the same as a card id that was typed wrong
state = Path(tempfile.mkdtemp()) / "state"
state.write_text("guest\n")
mind.card_dir = lambda device="": None
assert (
    Mind("x", dict(card="0x9999")).blocked() == "nocard"
    and Mind("x", dict(card="0x9999", host_file=str(state))).blocked() == "windows"
    and Mind("x").blocked() is None
)
state.write_text("host\n")
mind.card_dir = lambda device="": "/somewhere/"
assert Mind("x", dict(card="0x73ff", host_file=str(state))).blocked() is None


# only_card and not_card look at the names of the cards, never at a memory figure that happens to read like one
class Stop(Exception):
    pass


def started(listing, **setup):
    class Sub:
        PIPE = None

        @staticmethod
        def run(a, **k):
            return type("R", (), dict(stdout="Available devices:\n" + listing, stderr="", returncode=0))()

        @staticmethod
        def Popen(a, **k):
            raise Stop()

    real, mind.subprocess = mind.subprocess, Sub
    m = Mind("x", dict(setup), log=tempfile.mkdtemp() + "/l")
    m.make_room = lambda *a: None
    m.blocked = lambda: None
    try:
        m.start()
    except Stop:
        return True
    except RuntimeError as e:
        assert "not shown the card" in str(e)
        return False
    finally:
        mind.subprocess = real


small, big = (
    "  Vulkan0: AMD Radeon RX 6600 XT (RADV NAVI23) (8176 MiB, 7600 MiB free)\n",
    "  Vulkan1: AMD Radeon RX 7600 XT (RADV NAVI33) (16368 MiB, 6600 MiB free)\n",
)
assert (
    started(small, only_card="6600", not_card="7600")
    and not started(big, only_card="6600", not_card="7600")
    and not started(small + big, only_card="6600", not_card="7600")
)
assert (
    started(small + big, only_card="6600")
    and not started(big, only_card="6600")
    and started(small, not_card="7600")
    and not started("", only_card="6600")
    and started("")
)

# A journal note: the code names a side to turn to, and the hero's last notes are there to be left out, not to be built on
# (a small model shown its own notes with leave to build on them wrote the same note again and again).
m, asked = Mind("model.gguf"), []
m.ask = lambda system, user, n, **k: (asked.append((system, user)), ('  "A wren hops."\nand more', None))[1]
assert m.notice("Fern", "pond", "still water", []) == "A wren hops."
s, u = asked[-1]
assert (
    "You are Fern" in s
    and u.startswith("You are at the pond: still water. This time turn to ")
    and "already wrote" not in u
)
assert u.split("turn to ")[1].rstrip(".") in mind.SIDES
m.notice("Moss", "pond", "still water", ["The reeds lean.", "A frog blinks."])
u = asked[-1][1]
assert "- The reeds lean.\n- A frog blinks." in u and "leave what they are about out" in u and "build on" not in u
for _ in range(60):
    m.notice("Fern", "pond", "still water", [])
assert len({u.split("turn to ")[1].split(".")[0] for _, u in asked}) > 4 and len(set(mind.SIDES)) == len(mind.SIDES)
m.ask = lambda *a, **k: ("word " * 80, None)
assert len(m.notice("Fern", "pond", "still water", [])) <= 220
print("mind ok")
