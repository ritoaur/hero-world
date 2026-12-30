"""The news studio, with a stand-in run that grows step by step.   python3 tests/test_studio.py [group ...]"""

from root import ROOT, patience  # first: the way to the game's code
import os, json, struct, sys, threading, time, zlib
from pathlib import Path
from heroworld.atlas import startmap  # first: the tests do not depend on how far the world has grown
import re
from tools.same_code import page as dense_page
from heroworld.atlas import land
from heroworld.outside import news, studio
from test_news import make, upto, at, F, M, FakePress
from heroworld.game.world import Script, HEROES

RUN = "2026-12-23-000001"
WORDS = "ZEBRAWORD opened a bridge. It cost 9 crowns. The end."


def png(p, w=80, h=140, c=(200, 90, 40)):
    raw = b"".join(b"\0" + bytes(c) * w for _ in range(h))
    k = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    p.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + k(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
        + k(b"IDAT", zlib.compress(raw))
        + k(b"IEND", b"")
    )


def put(root, done, pics=0, **k):
    d = root / "out" / RUN
    (d / "images").mkdir(parents=True, exist_ok=True)
    (d / "state.json").write_text(
        json.dumps(dict(completed_steps=done, script=WORDS, image_prompts=[{}] * 5, status="in_progress", **k))
    )
    for i in range(pics):
        if not (f := d / "images" / f"img_{i}.png").exists():
            png(f)
    return d


BASE = ["topic", "script", "metadata", "image_prompts"]


def filming(**k):
    g, r, p, c = make(**k)
    upto(g, "making")
    g.paper["cur"].update(run=RUN, tries=1, made=time.time())
    [g.h[h].update(place="camp", pos=land.SPOTS["camp"][i]) for i, h in enumerate(HEROES)]
    return g, r, p, c


def steps():
    """The scene is what the run's files say, and nothing else."""
    g, r, p, c = filming()
    see = lambda: g.studio_state()
    g.scene_look(RUN)
    assert see() is None  # no files, no scene
    g.speed = 1
    d = put(r, [])
    g.scene_look(RUN)
    assert see()["step"] == "script" and see()["at"] == 0
    for done, step in (
        (BASE, "pictures"),
        (BASE + ["images"], "voice"),
        (BASE + ["images", "audio"], "captions"),
        (BASE + ["images", "audio", "subtitles"], "edit"),
        (BASE + ["images", "audio", "subtitles", "assembly"], "edit"),
    ):
        put(r, done)
        g.scene_look(RUN)
        assert see()["step"] == step, (done, see())
    put(r, BASE)
    g.scene_look(RUN)
    (d / "images" / ".img_9.png.staging.png").write_bytes(b"x")
    (d / "images" / "img_9.json").write_text("{}")
    g.scene_look(RUN)
    assert see()["shots"] == []  # still being judged, or rejected
    n = len(g.feed)
    put(r, BASE, 2)
    g.scene_look(RUN)
    s = see()
    assert (
        s["shots"] == [True, True]
        and s["of"] == 5
        and [x["text"] for x in list(g.feed)[n:]]
        == ["Picture 1 of 5 of the reel is in", "Picture 2 of 5 of the reel is in"]
    )
    g.scene_look(RUN)
    assert len(g.feed) == n + 2
    b = g.backdrop(RUN, 1)
    assert (
        b[:4] == b"\x89PNG"
        and struct.unpack(">II", b[16:24]) == studio.THUMB
        and g.backdrop(RUN, 2) is None
        and g.backdrop("2026-12-23-000002", 0) is None
    )
    # a picture that is still being written is not given up: it is looked at again, and nothing is said of it yet
    whole = (d / "images" / "img_1.png").read_bytes()
    (d / "images" / "img_7.png").write_bytes(whole[: len(whole) // 2])
    n = len(g.feed)
    g.scene_look(RUN)
    assert see()["shots"] == [True, True] and len(g.feed) == n
    (d / "images" / "img_7.png").write_bytes(whole)
    g.scene_look(RUN)
    assert see()["shots"] == [True, True, True] and g.backdrop(RUN, 2)[:4] == b"\x89PNG" and len(g.feed) == n + 1
    # one that stays unreadable is shown plain once it is no longer young
    (d / "images" / "img_8.png").write_bytes(b"not a picture")
    g.scene_look(RUN)
    assert see()["shots"] == [True, True, True]
    os.utime(d / "images" / "img_8.png", (time.time() - 60,) * 2)
    g.scene_look(RUN)
    assert see()["shots"] == [True, True, True, False] and g.backdrop(RUN, 3) is None
    (d / "state.json").write_text('{"completed_st')
    g.scene_look(RUN)
    assert see()["step"] == "pictures"  # half written: what was known stays
    for odd in ("[]", "3", '{"completed_steps": null, "image_prompts": "x", "script": null}'):
        (d / "state.json").write_text(odd)
        g.scene_look(RUN)
        json.dumps(g.state())
    g.scene_end("done")
    assert see()["step"] == "done" and see()["at"] == 5
    g.flash["until"] = 0
    assert see() is None and not g.scene_on() and g.backdrop(RUN, 0) is None
    g.scene("script", run=None)
    assert see()["shots"] == [] and see()["script"] == []  # the next reel starts with bare walls


def roles():
    g, r, p, c = filming()
    put(r, BASE)
    g.scene_look(RUN)
    a = {}
    for n in (1, 2, 3):
        g.paper["cur"]["id"] = f"2026-12-23-{n}"
        a[n] = g.studio_state()["anchor"]
        assert {g.role(F), g.role(M)} == {0, 1}
    assert a[1] == a[3] != a[2]
    assert set(studio.DOING) == set(studio.SAYS) and all(len(x) == 2 and x[0] and x[1] for x in studio.SAYS.values())
    src = dense_page("art.js")  # dense, one statement to a line: the layout is not what is tested
    assert all(
        f"{k}:[" in src.split("const DESKS=")[1].split("\n")[0]
        and f"{k}:[" in src.split("const FACE=")[1].split("\n")[0]
        for k in studio.DOING
    )


def dress():
    """The same steps the way of Prehistory: own words, own names, same signals. Without an era the studio is what it was."""
    g, r, p, c = filming()
    put(r, BASE)
    g.scene_look(RUN)
    assert g.studio_state()["era"] == 0 and g.studio_state()["steps"] == [x for _, x in studio.STEPS]
    here = ROOT / "static"
    src = "".join(dense_page(f"era{n}.js") for n in studio.LOOKS)
    for look in studio.LOOKS.values():
        assert (
            set(look) == set(studio.ROOM)
            and set(look["doing"]) == set(look["says"]) == set(studio.DOING)
            and len(look["steps"]) == len(studio.STEPS)
            and all(len(x) == 2 and x[0] and x[1] for k in ("doing", "says") for x in look[k].values())
        )
        words = json.dumps(look).lower()
        assert not [w for w in ("camera", "microphone", "studio", "film", "screen", "lamp", "scissors") if w in words]
    assert all(
        f"{k}:[" in src.split(f"const {n}=")[1].split("\n")[0]
        for n in [f"{x}{e}" for x in ("DESKS", "FACE") for e in studio.LOOKS]
        for k in studio.DOING
    )
    g.era_on, g.era = True, dict(n=1)
    s = g.studio_state()
    assert (
        s["era"] == 1
        and s["step"] == "pictures"
        and s["steps"][1] == "Paint the pictures"
        and s["name"] == "story fire"
    )
    [g.turn(h) for h in HEROES]
    assert {g.h[h]["doing"] for h in HEROES} == set(studio.FIRE["doing"]["pictures"])
    assert sum("story fire" in x["text"] for x in g.feed) == 2
    g.era = dict(n=2)
    s = g.studio_state()
    assert s["era"] == 2 and s["steps"][1] == "Paint the tiles" and s["name"] == "herald's square"
    [g.turn(h) for h in HEROES]
    assert {g.h[h]["doing"] for h in HEROES} == set(studio.HERALD["doing"]["pictures"])
    g.era = dict(n=3)
    s = g.studio_state()
    assert s["era"] == 3 and s["steps"][4] == "Bind the book" and s["name"] == "market square"
    g.era = dict(n=4)  # an era without a scene of its own uses the studio
    assert g.studio_state()["era"] == 0
    g.era_on = False
    assert g.studio_state()["name"] == "news studio"


def beats():
    """They come, play their part without a model and without getting hungry, and go."""

    class Mute(Script):
        def decide(self, *a):
            raise AssertionError("a model was asked in the studio")

    g, r, p, c = filming()
    g.brain = Mute()
    put(r, BASE)
    g.scene_look(RUN)
    g.h[F]["place"] = "pond"
    g.h[F]["pos"] = land.SPOTS["pond"][0]
    g.turn(F)
    assert g.h[F]["place"] == "camp" and not g.h[F]["set"]
    e = {h: (g.h[h]["energy"], g.h[h]["food"]) for h in HEROES}
    said = set()
    for _ in range(400):
        for h in HEROES:
            g.turn(h)
            said.add(g.h[h]["say"])
        time.sleep(0.0005)
    assert (
        all(g.h[h]["set"] for h in HEROES)
        and e == {h: (g.h[h]["energy"], g.h[h]["food"]) for h in HEROES}
        and {g.h[h]["doing"] for h in HEROES} == set(studio.DOING["pictures"])
        and len(said) > 4
        and "said" not in g.state()["heroes"][F]
    )
    assert (
        sum("camera" in x["text"] or "news desk" in x["text"] for x in g.feed) == 2
    )  # told once, not every few seconds
    g.brain = Script()
    g.h[M]["energy"] = 20
    assert not g.scene_call(M) and g.scene_call(F)
    g.turn(M)
    assert not g.h[M]["set"] and g.h[F]["set"]  # a tired one goes to rest, the partner carries on
    g.set = None
    g.turn(F)
    assert not g.h[F]["set"] and g.h[F]["doing"] not in studio.DOING["pictures"]
    g.speed = 1
    g.scene("wait", run=None)
    assert g.scene_on()
    g.set["t"] -= studio.PATIENT + 1
    assert not g.scene_on()
    g.scene("wait", run=None)
    assert not g.scene_on()
    put(r, BASE)
    g.scene_look(RUN)
    assert g.scene_on()


def pulled():
    """Danger and the user's own work go first; practice waits."""
    g, r, p, c = filming()
    put(r, BASE)
    g.scene_look(RUN)
    [g.turn(h) for h in HEROES]
    assert g.h[F]["set"]
    for ph in ("boss", "quest", "study", "home"):
        g.phase = ph
        assert not g.scene_call(F)
    g.phase = "roam"
    g.walk(F, "pond", "pond", "pond")
    assert not g.h[F]["set"] and g.scene_call(F)
    g.practice_hours, g.trained = 1, 0
    g.gear = lambda: (1, 1)
    assert not g.want_practice()
    g.set = None
    assert g.want_practice()


def secret():
    """The reel's words are for the page. No model ever reads them from the scene."""
    g, r, p, c = filming()
    put(r, BASE, 1)
    g.scene_look(RUN)
    [g.turn(h) for h in HEROES]
    assert g.h[F]["set"] and g.h[M]["set"] and "ZEBRAWORD" in json.dumps(g.state())
    g.set = dict(g.set)
    seen = (
        "".join(g.view(h, g.options(h)) for h in HEROES)
        + "".join(g.events)
        + json.dumps(list(g.feed))
        + json.dumps(g.journal)
    )
    assert "ZEBRAWORD" not in seen


def harmless():
    """A scene that breaks does not break the reel, and a run found again after a restart is not announced anew."""
    old = studio.Studio.scene_look, studio.Studio.scene, studio.Studio.scene_end

    def bad(*a, **k):
        raise KeyError("show")

    try:
        studio.Studio.scene_look = studio.Studio.scene = studio.Studio.scene_end = bad
        g, r, p, c = make()
        upto(g, "making")
        g.news_tick()
        assert g.paper["cur"]["stage"] == "check" and c.log == ["up", "down"] and p.n == 1
    finally:
        studio.Studio.scene_look, studio.Studio.scene, studio.Studio.scene_end = old
    g, r, p, c = filming()
    put(r, BASE, 3)
    p.status = lambda run: (setattr(g, "stop", True), "in_progress")[1]
    n = len(g.feed)
    g.news_tick()
    assert (
        len(g.studio_state()["shots"]) == 3 and not any("Picture" in x["text"] for x in list(g.feed)[n:]) and p.n == 0
    )
    g, r, p, c = make()
    p.fail = 1
    upto(g, "making")
    g.speed = 10
    g.news_tick()
    assert g.on_now()["step"] == "static" and g.paper["cur"]["stage"] == "making"  # a failed run shows a blank screen
    g, r, p, c = make()
    p.down = 99
    upto(g, "making")
    [g.news_tick() for _ in range(7)]
    assert g.paper["cur"] is None and g.set is None


class SlowPress(FakePress):
    """A run that takes its time and writes the same files as the real one. On a busy machine it takes longer, as a real run
    would: the studio looks in on it now and then, and must not be outrun by a clock that knows nothing of the load."""

    pace = 1

    def make(s, a, prep=None):
        run = super().make(a, prep)
        s.t0 = time.time()
        (s.out / run / "images").mkdir()
        s.status(run)
        return run

    def status(s, run):
        t = (time.time() - s.t0) / (0.25 * s.pace)
        k = min(8, int(t))
        d = s.out / run
        for i in range(min(5, k + 1)):
            if not (f := d / "images" / f"img_{i}.png").exists():
                png(f, 8, 14)
        done = BASE + ["images", "audio", "subtitles", "assembly"][: max(0, k - 4)]
        t = d / "s.tmp"
        t.write_text(json.dumps(dict(completed_steps=done, script=s.words, image_prompts=[{}] * 5)))
        t.replace(d / "state.json")
        return "completed" if k >= 8 else "in_progress"


def play(secs=50):
    """Two reels with everything running: every real step is seen, in order, and the day goes on afterwards."""
    g, r, p, c = make(press=None)
    g.phase = "rest"
    p = SlowPress(r / "out")
    p.pace = patience()
    secs *= p.pace
    g.press = p
    g.roam_minutes = 1e9
    g.a_day = 2
    import shutil

    shutil.copy(ROOT / "practice.json", r)
    del g.nap
    seen, doing, both = [], set(), 0
    # every step, written down where the studio sets it: looking at the state now and then can miss a short one
    scene, scene_end = g.scene, g.scene_end

    def note(step):
        if step and (not seen or seen[-1] != step):
            seen.append(step)

    g.scene = lambda step, **k: (note(step), scene(step, **k))[1]
    g.scene_end = lambda step=None: (note(step), scene_end(step))[1]
    ts = [
        threading.Thread(target=f, args=a, daemon=True)
        for f, a in ((g.hero_loop, (F,)), (g.hero_loop, (M,)), (g.direct, ()), (g.news_loop, ()))
    ]
    [t.start() for t in ts]
    t0 = time.time()
    while time.time() - t0 < secs and g.paper["done"] < 2:
        s = json.loads(json.dumps(g.state()))
        n = s["news"]["set"]
        on = [h for h in HEROES if s["heroes"][h]["set"]]
        if n and len(on) == 2:
            both += 1
            doing |= {s["heroes"][h]["doing"] for h in on}
        time.sleep(0.004)
    time.sleep(0.6)
    g.stop = True
    g.touch()
    assert g.paper["done"] == 2, g.paper
    one = [x for x in seen if x not in ("wait", "script")]
    assert (
        one == ["pictures", "voice", "captions", "edit", "done"] * 2
        or one[-1] != "done"
        and one == (["pictures", "voice", "captions", "edit", "done"] * 2)[: len(one)]
    ), seen
    assert both > 20 and not any(g.h[h]["set"] for h in HEROES) and len(doing) >= 6, (both, doing)
    print(f"  two reels in {time.time() - t0:.0f} s, {len(doing)} things done in the studio, {seen}")


T = dict(steps=steps, roles=roles, dress=dress, beats=beats, pulled=pulled, secret=secret, harmless=harmless, play=play)
if __name__ == "__main__":
    for n in sys.argv[1:] or T:
        T[n]()
        land.restore()
        print(n, "ok", flush=True)
