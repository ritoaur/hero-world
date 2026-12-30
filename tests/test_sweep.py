"""The sweep, on stand-in files only.   python3 tests/test_sweep.py [group ...]"""

from root import ROOT, patience  # first: the way to the game's code
import json, os, shutil, sys, tempfile, threading, time
from pathlib import Path
from heroworld.atlas import startmap  # first: the tests do not depend on how far the world has grown
from heroworld.atlas import land
from heroworld.outside import sweep
from heroworld.outside.sweep import Broom
from heroworld.game.world import Game, Script, HEROES

OLD, NEW = "2026-10-01-120000", time.strftime("%Y-%m-%d-%H%M%S", time.gmtime(time.time() - 3600))


class News:
    def __init__(s):
        s.h, s.b, s.p = set(), False, True

    def held(s):
        if s.h is None:
            raise OSError("down")
        return s.h

    def busy(s):
        return s.b

    def plays(s, run):
        return s.p


def age(p, d=60):
    t = time.time() - d * 86400
    os.utime(p, (t, t), follow_symlinks=False)


def world():
    """One of everything: only 01 (draft and reel) and 07 (reel only) may go."""
    r = Path(tempfile.mkdtemp())
    o = r / "output"
    (o / "news").mkdir(parents=True)
    R = lambda n: f"2026-10-0{n}-120000"

    def run(n, video, saved, d=60):
        n = R(n) if isinstance(n, int) else n
        (o / n / "scenes").mkdir(parents=True)
        (o / n / "scenes/a.png").write_bytes(b"x" * 50)
        if video:
            (o / n / "final.mp4").write_bytes(video)
        if saved:
            (o / "news" / f"{n}.mp4").write_bytes(saved)
            (o / "news" / f"{n}_thumb.jpg").write_bytes(b"t")
            age(o / "news" / f"{n}.mp4", d)
        age(o / n, d)

    run(1, b"one" * 99, b"one" * 99)
    run(2, b"two" * 99, None)
    run(3, b"three" * 9, b"three" * 9)
    run(4, None, None)
    run(5, b"five5" * 9, b"fiveX" * 9)
    run(NEW, b"n", b"n", 0)
    (o / "keep-me").mkdir()
    (o / "keep-me/final.mp4").write_bytes(b"k")
    (o / "news/config.json").write_text("{}")
    (o / "news/holiday.mp4").write_bytes(b"h")
    (r / "outside").mkdir()
    (r / "outside/final.mp4").write_bytes(b"one" * 99)
    (o / R(6)).symlink_to(r / "outside")
    n = News()
    n.h = {R(3)}
    return r, o, n, Broom(o, r / "vault", n, "on")


def tree(r):
    return {
        str(p.relative_to(r)): (os.readlink(p) if p.is_symlink() else p.read_bytes() if p.is_file() else None)
        for p in r.rglob("*")
    }


def rules():
    r, o, n, b = world()
    go, stay = b.plan()
    assert [(s["kind"], s["run"][:10]) for s in go] == [
        ("draft", "2026-10-01"),
        ("reel", "2026-10-01"),
        ("reel", "2026-10-05"),
    ], go
    why = {(s["kind"], s["run"][:10]): s["why"] for s in stay}
    assert (
        "only copy" in why["draft", "2026-10-02"]
        and "review" in why["draft", "2026-10-03"]
        and "review" in why["reel", "2026-10-03"]
        and "failed" in why["draft", "2026-10-04"]
        and "differs" in why["draft", "2026-10-05"]
        and "not there" in why["draft", "2026-10-06"]
        and why["draft", NEW[:10]] == "too new"
    )
    t = tree(r)
    b.mode = "report"
    assert [b.do(s) for s in go] == ["only counted"] * 3 and tree(r) == t  # a report touches nothing
    b.mode = "on"
    b.moves = False
    assert [s["kind"] for s in b.plan()[0]] == ["draft"] and b.do(go[1]).startswith("left") and tree(r) == t
    b.moves = True
    assert [b.do(s) for s in go] == ["deleted", "moved", "moved"]
    a = tree(r)
    gone = set(t) - set(a)
    assert all(g.startswith(f"output/{OLD}") for g in gone), gone
    assert (r / "vault" / f"{OLD}.mp4").read_bytes() == b"one" * 99 == (o / "news" / f"{OLD}.mp4").read_bytes()
    assert {
        k: v
        for k, v in a.items()
        if k in t and not k.endswith(("news/2026-10-01-120000.mp4", "news/2026-10-05-120000.mp4"))
    } == {
        k: v
        for k, v in t.items()
        if k not in gone and not k.endswith(("news/2026-10-01-120000.mp4", "news/2026-10-05-120000.mp4"))
    }
    assert not b.plan()[0]  # nothing left, links are not moved again


def trouble():
    r, o, n, b = world()
    go, _ = b.plan()
    t = tree(r)
    same = lambda: {k: v for k, v in tree(r).items() if k != "vault"} == t
    n.b = True
    assert all(b.do(s).startswith("left") for s in go) and same()
    try:
        b.plan()
        assert False
    except RuntimeError:
        pass
    n.b = False
    n.h = None
    assert all(b.do(s).startswith("left") for s in go) and same()  # the news app does not answer: nothing goes
    n.h = {OLD}
    assert b.do(go[0]).startswith("left") and b.do(go[1]).startswith("left") and same()
    n.h = set()  # came up for review in the meantime
    n.p = False
    assert "not play" in b.do(go[1]) and same()
    n.p = True
    b.mount = str(r)
    assert "not there" in b.do(go[1]) and same()
    b.mount = None
    old = shutil.copy2
    shutil.copy2 = lambda s, d: Path(d).write_bytes(b"half")
    x = b.do(go[1])
    shutil.copy2 = old
    assert "not right" in x and same()

    def boom(*a):
        raise OSError("disk")

    shutil.copy2 = boom
    x = b.do(go[1])
    shutil.copy2 = old
    assert x.startswith("left") and same()
    (r / "vault" / f"{OLD}.mp4").write_bytes(b"other")
    assert "something else" in b.do(go[1])
    (r / "vault" / f"{OLD}.mp4").unlink()
    assert same()
    (o / "news" / f"{OLD}.mp4").write_bytes(b"changed")
    assert "differs" in b.do(go[0])
    (o / "news" / f"{OLD}.mp4").unlink()
    assert "only copy" in b.do(go[0]) and (o / OLD / "final.mp4").exists()
    s = o / "news/2026-10-05-120000.mp4"
    v = s.read_bytes()
    s.rename(s.with_suffix(".moving"))
    s.symlink_to(r / "nowhere")
    b.mend()
    assert not s.is_symlink() and s.read_bytes() == v
    for bad in ("../outside", "news", "keep-me", "", "2026-10-01-120000/../news"):
        assert b.do(dict(kind="draft", run=bad)).startswith("left") and b.do(dict(kind="reel", run=bad)).startswith(
            "left"
        )
    assert (o / "keep-me/final.mp4").exists() and (r / "outside/final.mp4").exists()


def play(mode="report", secs=25):
    r, o, n, b = world()
    b.mode = mode
    t = tree(r)
    root = Path(tempfile.mkdtemp())
    shutil.copy(ROOT / "practice.json", root)
    told = []

    class Desk:
        n_look = n_read = 0
        public = None
        playing = changed = None

        def q(s, *a):
            return []

        def hand_over(s):
            pass

        def file_report(s, title, text):
            assert not g.cond._is_owned()
            told.append((title, text))

    g = Game(root, Script(), Script(), speed=600, seed=5, roam_minutes=1e9, broom=b, desk=None)
    g.desk = None
    report = Desk()
    g.sweep_desk = report
    old = g.sweep_end

    def end(c):
        g.desk = report
        old(c)
        g.desk = None

    g.sweep_end = end
    ts = [threading.Thread(target=g.hero_loop, args=(h,), daemon=True) for h in HEROES] + [
        threading.Thread(target=g.direct, daemon=True)
    ]
    for x in ts:
        x.start()
    t0 = time.time()
    while time.time() - t0 < secs * patience() and not told:
        s = json.dumps(g.state())
        assert str(r) not in s
        time.sleep(0.01)
    time.sleep(1)
    g.stop = True
    g.touch()
    time.sleep(0.3)
    assert len(told) == 1, told
    print(told[0][0] + "\n" + told[0][1])
    assert [x["kind"] for x in g.lines].count("sweep") == 1
    assert (tree(r) == t) == (mode == "report")
    g2 = Game(root, Script(), Script(), speed=600, seed=5, broom=b)
    g2.sweep_look()
    time.sleep(0.3)
    assert g2.chore is None and g2.swept["day"]  # once a day, also after a restart
    shutil.rmtree(root)
    shutil.rmtree(r)


T = dict(rules=rules, trouble=trouble, report=play, real=lambda: play("on"))
if __name__ == "__main__":
    for n in sys.argv[1:] or T:
        T[n]()
        land.restore()
        print(n, "ok", flush=True)
