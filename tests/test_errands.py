"""Errands from outside, with a stand-in asker.   python3 tests/test_errands.py [group ...]"""

from root import ROOT  # first: the way to the game's code
import json, os, shutil, sys, tempfile, threading, time
from pathlib import Path
from heroworld.atlas import startmap  # first: the tests do not depend on how far the world has grown
from heroworld.outside import errands
from heroworld.atlas import land
from tools.errand import errand
from heroworld.game.world import Game, Script, HEROES

HERE = ROOT
PAINT = dict(
    action="paint a picture for the neighbour",
    doing="painting a picture for the neighbour",
    done="painted a picture for the neighbour",
    bell="A picture is wanted. Whoever is free may paint it",
)


def game(kinds=None, **kw):
    root = Path(tempfile.mkdtemp())
    shutil.copy(HERE / "practice.json", root)
    g = Game(
        root,
        Script(),
        Script(),
        speed=600,
        seed=5,
        save=False,
        errands=dict(kinds=dict(picture=PAINT) if kinds is None else kinds, **kw),
    )
    heard = []
    tell = g.tell

    def hear(who, text, *a, **k):
        heard.append((who, text))
        return tell(who, text, *a, **k)

    g.tell, g.phase = hear, "roam"
    return g, root / "errands", heard


def ask(folder, name, kind="picture", age=0):
    f = folder / (name + ".ask")
    f.write_text(json.dumps(dict(kind=kind)))
    old(f, age)
    return f


def old(f, age):
    if age:
        t = time.time() - age
        os.utime(f, (t, t))


def files():
    """What is on the disk and what the game makes of it."""
    g, d, heard = game()
    assert d.is_dir() and g.errands_waiting() == [] and g.errands_offer("Fern", ["rest"]) == ["rest"]
    g.errands_look()
    assert time.time() - (d / "open").stat().st_mtime < 2 and not heard
    g.errands_look(False)
    assert not (d / "open").exists()  # the heroes are not up: an asker does not wait
    a = ask(d, "aaaaaa01")
    b = ask(d, "aaaaaa02", age=3)
    g.errands_look()
    g.errands_look()
    assert heard == [("Village bell", PAINT["bell"])] * 2, heard  # once for each ask, however often it is looked at
    assert [f.name for f, _ in g.errands_waiting()] == [b.name, a.name]  # the oldest first
    assert g.errands_offer("Fern", ["rest", "go to the camp"]) == [PAINT["action"], "rest", "go to the camp"]
    g.phase = "boss"
    assert g.errands_offer("Fern", ["strike"]) == ["strike"]  # never in a fight
    g.phase = "roam"
    # what is not an ask is not offered, and is cleared away
    bad = [
        ask(d, "aaaaaa03", kind="dig a hole", age=3),
        ask(d, "UPPER-case", age=3),
        ask(d, "aaaaaa04", age=50),
        ask(d, "aaaaaa05", kind=["x"], age=3),
    ]
    (d / "aaaaaa06.ask").write_text("{not whole")
    (d / "aaaaaa07.ask").write_text('"a string"')
    young = ask(d, "aaaaaa08", kind="dig a hole")  # may still be written: left alone for now
    assert len(g.errands_waiting()) == 2
    old(d / "aaaaaa06.ask", 3)
    old(d / "aaaaaa07.ask", 3)
    g.errands_look()
    assert not any(f.exists() for f in bad) and not (d / "aaaaaa06.ask").exists() and not (d / "aaaaaa07.ask").exists()
    assert young.exists() and a.exists() and b.exists() and len(heard) == 2
    # what is no small file of its own is never read, so that nothing in the folder can hold the game up or fill its memory
    os.symlink("/dev/zero", d / "cccccc01.ask")
    os.symlink(d / "nowhere", d / "cccccc02.ask")
    os.mkfifo(d / "cccccc03.ask")
    (d / "cccccc04.ask").write_text('{"kind": "picture"}' + " " * 5000)
    odd = [d / f"cccccc0{i}.ask" for i in (1, 2, 3, 4)]
    done = []
    t = threading.Thread(target=lambda: done.append((g.errands_waiting(), g.errands_look())), daemon=True)
    t.start()
    t.join(5)
    assert done and [f.name for f, _ in done[0][0]] == [b.name, a.name], "a broken ask file held the game up"
    (d / "cccccc05.ask").mkdir()
    (d / "cccccc06.ask").write_text("[" * 2000)  # brackets deeper than the reader goes
    odd += [d / "cccccc05.ask", d / "cccccc06.ask"]
    assert [f.name for f, _ in g.errands_waiting()] == [b.name, a.name]
    for f in odd:
        os.utime(f, (time.time() - 10,) * 2, follow_symlinks=False)
    g.errands_look()
    assert not any(os.path.lexists(f) for f in odd) and young.exists() and a.exists() and os.path.exists("/dev/zero")
    many = [ask(d, f"dddddd{i:03d}") for i in range(errands.MANY + 40)]
    assert len(g.errands_waiting()) <= errands.MANY  # a folder full of asks is not read through
    for f in many:
        f.unlink()
    # a run that was stopped leaves nothing for the next one, and a folder of such a name does not stop the start
    (d / "bbbbbb02.taken").mkdir()
    (d / "bbbbbb01.taken").write_text("{}")
    g2 = Game(d.parent, Script(), Script(), speed=600, seed=5, save=False, errands=dict(kinds=dict(picture=PAINT)))
    assert [f.name for f in d.iterdir()] == [] and g2.errand_kinds
    print("  asks are found oldest first, rung once, and what is not an ask is cleared away")


def turn():
    """A hero takes the errand on their turn and stays until the asker's work is done; the partner is not held."""
    g, d, heard = game()

    class First:
        def decide(self, h, view, opts, game):
            seen.append((h, list(opts), view))
            return dict(action=opts[0], think="", say="")

    seen = []
    g.brain = First()
    a = ask(d, "cccccc01")
    g.errands_look()
    t = threading.Thread(target=g.turn, args=("Fern",), daemon=True)
    t.start()
    taken = a.with_suffix(".taken")
    end = time.time() + 20
    while not taken.exists() and time.time() < end:
        time.sleep(0.02)
    assert taken.exists() and not a.exists(), "the hero did not take the errand"
    assert seen[0][1][0] == PAINT["action"]
    assert PAINT["bell"] in seen[0][2] and PAINT["action"] in seen[0][2], seen[0][2][-300:]  # the model is told why
    assert g.errands_view("Moss") == ""  # taken: nothing more to tell
    time.sleep(0.3)
    assert t.is_alive() and g.state()["heroes"]["Fern"]["doing"] == PAINT["doing"]
    assert not g.cond._is_owned() and g.errands_offer("Moss", ["rest"]) == ["rest"]  # taken: not offered again
    assert g.errands_do("Moss", PAINT["action"]) and heard[-1] == (
        "Moss",
        f"wanted to {PAINT['action']}, but it was no longer needed",
    )
    taken.unlink()  # the asker's work is done
    t.join(10)
    assert not t.is_alive() and heard[-1] == ("Fern", PAINT["done"]), heard[-3:]
    assert g.state()["heroes"]["Fern"]["doing"] != PAINT["doing"]
    page = json.dumps(g.state())
    assert "cccccc01" not in page and "errand" not in page  # the page gets the hero's words only
    # an action that is no errand is left to the game
    assert g.errands_do("Fern", "rest") is False
    print("  taken on a turn, held until the work is done, never twice")


def called():
    """A hero in long work is called away once for each ask; nobody else is, and never twice."""
    g, d, heard = game()
    got = {}

    def work(h, secs=6000):
        if h:
            g.errands_offer(h, ["rest"])  # as at the top of the hero's turn
        t0 = time.time()
        got[h] = (g.linger(secs), time.time() - t0)

    assert g.errands_call() is False
    ts = [threading.Thread(target=work, args=(h,), daemon=True) for h in ("Fern", "Moss", None)]
    [t.start() for t in ts]
    time.sleep(0.3)
    assert all(t.is_alive() for t in ts)  # nothing waits: they work on
    ask(d, "dddddd01")
    ts[0].join(3)
    ts[1].join(3)
    assert got["Fern"][0] is False and got["Moss"][0] is False and got["Fern"][1] < 3, got  # both called away, soon
    assert ts[2].is_alive()  # a thread that is no hero's turn is not
    assert g.errands_offer("Fern", ["rest"])[0] == PAINT["action"]  # Fern has seen the offer and leaves it
    work("Fern", 60)
    assert got["Fern"][0] is True, got  # not called away a second time for the same ask
    t = threading.Thread(target=work, args=("Moss", 6000), daemon=True)  # Moss too has had the offer by now
    t.start()
    time.sleep(0.3)
    assert t.is_alive()
    ask(d, "dddddd02")  # a new ask calls again
    t.join(3)
    assert not t.is_alive() and got["Moss"][0] is False
    g.stop = True
    g2, d2, _ = game(kinds={})
    assert g2.errands_call() is False
    print("  called away from long work once for each ask")


def asker():
    """tools/errand.py against a game whose heroes come, come late, or are not up."""
    g, d, heard = game()
    stop = threading.Event()

    def roam(up=True):
        while not stop.is_set():
            g.errands_look(up)
            time.sleep(0.05)

    def hero(after):
        time.sleep(after)
        g.errands_do("Moss", PAINT["action"])

    with errand(d, "picture", wait=5) as how:  # nobody touched `open` yet
        assert how == "closed" and not list(d.glob("*.ask"))
    with errand(d.parent / "nowhere", "picture", wait=5) as how:
        assert how == "closed"
    r = threading.Thread(target=roam, daemon=True)
    r.start()
    time.sleep(0.2)
    t0 = time.time()
    threading.Thread(target=hero, args=(0.5,), daemon=True).start()
    with errand(d, "picture", wait=10) as how:
        assert how == "taken" and time.time() - t0 < 3, (how, time.time() - t0)
        time.sleep(0.3)
        assert g.state()["heroes"]["Moss"]["doing"] == PAINT["doing"]
    time.sleep(0.6)
    assert heard[-1] == ("Moss", PAINT["done"]) and not list(d.glob("*.taken")) and not list(d.glob("*.ask"))
    # nobody comes: the work is done all the same, after the wait, and a hero who comes late finds nothing
    t0 = time.time()
    with errand(d, "picture", wait=1) as how:
        assert how == "nobody" and 0.9 < time.time() - t0 < 3, (how, time.time() - t0)
        assert g.errands_do("Fern", PAINT["action"]) and heard[-1][1].endswith("no longer needed")
    # a kind the game does not know is cleared away by the game; the asker goes on
    t0 = time.time()
    with errand(d, "dig a hole", wait=8) as how:
        assert how == "nobody" and time.time() - t0 < 6, (how, time.time() - t0)
    stop.set()
    r.join()
    g.errands_look(False)
    with errand(d, "picture", wait=5) as how:
        assert how == "closed"
    print("  the asker: taken, nobody, closed; its work is never held up for longer than its wait")


def off():
    """Without the setting nothing is made, offered or done; and the settings are written down."""
    g, d, heard = game(kinds={})
    assert not d.exists() and g.errands_offer("Fern", ["rest"]) == ["rest"] and g.errands_do("Fern", "rest") is False
    g.errands_look()
    assert not d.exists()
    g, d, heard = game(kinds=dict(a=dict(PAINT, bell=""), b="x", c=dict(PAINT, action="x" * 200)))
    assert not g.errand_kinds and not d.exists()  # a kind without all its words is no kind
    assert "`errands`" in (HERE / "MANUAL.md").read_text() and "errands" in (HERE / ".gitignore").read_text()
    print("  off by default")


T = dict(files=files, turn=turn, called=called, asker=asker, off=off)
if __name__ == "__main__":
    for n in sys.argv[1:] or T:
        T[n]()
        land.restore()
        print(n, "ok", flush=True)
