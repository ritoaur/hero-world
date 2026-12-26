"""The morning reel. No model, no card. Making a real video needs ffmpeg and Pillow, otherwise that part says so.   python3 tests/test_reel.py [group ...]"""

from root import code_file  # first: the way to the game's code
import json, random, re, shutil, subprocess, sys, tempfile, threading, time
from tools.same_code import page as dense_page
from pathlib import Path
from test_night import F, M, HERE, at, make as game
from heroworld.dreams import dreammaker, dreamreel
from heroworld.atlas import land
from heroworld.dreams.dreamreel import WATCH

T = "I held the shell while the sky rose up to meet my feet. It sang."


def make(root=None, when="2026-12-24T23:01", ok=True, **kw):
    root = root or Path(tempfile.mkdtemp())
    g, _ = game(root, when, reel=dict(films=root / "films", free=lambda: g.card), **kw)
    g.card = True
    g.jobs = []

    def do(what, job, data):
        g.jobs.append((what, data, g.now))
        assert g.clip_on == (what == "clip")
        if not (ok(what, data) if callable(ok) else ok):
            raise RuntimeError("broken")
        Path(data["out"]).write_bytes(b"x")
        return dict(seconds=61.5)

    g.dream_make = do
    return g, root


def dream(g, slot, night="2026-12-24", **k):
    g.dreams.append(
        dict(
            night=night,
            slot=slot,
            t=at("2026-12-24T23:07") + slot * 900,
            who=(F, M)[slot % 2],
            text=T,
            things=["x"],
            **k,
        )
    )


def tick(g):
    try:
        g.dream_tick()
    except RuntimeError:
        pass


def picks():
    g, _ = make(when="2026-12-25T01:05")
    [dream(g, i) for i in range(9)]
    g.dreams[2]["both"] = True
    g.dreams[5]["again"] = True
    g.dreams[7]["bad"] = True
    assert [d["slot"] for d in g.reel_picks("2026-12-24", False)] == [2, 7]
    assert len(g.reel_picks("2026-12-24", True)) == 3 and g.reel_picks("2026-12-24", True) == g.reel_picks(
        "2026-12-24", True
    )
    g, _ = make(when="2026-12-24T23:50")
    [dream(g, i) for i in range(4)]
    assert (
        len(g.reel_picks("2026-12-24", False)) == 1
    )  # the last dream of a part closes it, without waiting for the clock


def night():
    """A whole night by the minute: the work is spread out, and the reel is there before they wake."""
    g, root = make()
    g.phase = "night"
    while g.now < at("2026-12-25T07:00"):
        k = g.dream_due()
        if k is not None:
            g.dream_one(k)
        n = len(g.jobs)
        g.dream_tick()
        assert len(g.jobs) - n <= 1
        g.now += 60
    clips = [j for j in g.jobs if j[0] == "clip"]
    assert (
        len(clips) == 8
        and [j[0] for j in g.jobs][-1] == "reel"
        and len(g.jobs) == 9
        and all(b[2] - a[2] > 3000 for a, b in zip(clips, clips[1:]))
    ), [(j[0], (j[2] - at("2026-12-24T23:00")) / 60) for j in g.jobs]
    r = g.jobs[-1][1]
    assert (
        r["title"] == "December 24"
        and r["of"] == 32
        and len(r["dreams"]) == 8
        and [d["at"] for d in r["dreams"]] == sorted((d["at"] for d in r["dreams"]), key=lambda a: (a < "12", a))
        and len({c[1]["seed"] for c in clips}) == 8
    )
    s = g.state()["night"]
    json.dumps(s)
    assert s["reels"] == [dict(id="2026-12-24", seconds=61.5, dreams=8, of=32)] and g.dream_film("2026-12-24")
    g.dream_tick()
    assert len(g.jobs) == 9
    g, _ = make(root, when="2026-12-25T08:00")
    assert [r["id"] for r in g.dream_reels] == ["2026-12-24"]
    g.dream_tick()
    assert not g.jobs


def waits():
    """The card belongs to others first; the reel is then made of what there is, or not at all."""
    g, _ = make(when="2026-12-25T01:05")
    [dream(g, i) for i in range(8)]
    g.card = False
    g.dream_tick()
    assert not g.jobs
    g.card = True
    g.paper["cur"] = dict(stage="making")
    g.dream_tick()
    assert not g.jobs
    g.paper["cur"] = dict(stage="check")
    g.dream_tick()
    assert len(g.jobs) == 1
    g.dream_tick()
    g.dream_tick()
    assert len(g.jobs) == 2
    [dream(g, i) for i in range(8, 32)]
    g.now = at("2026-12-25T07:30")
    [g.dream_tick() for _ in range(3)]
    assert len(g.jobs) == 5
    g.card = False
    g.dream_tick()
    assert len(g.jobs) == 5
    g.now = at("2026-12-25T10:01")
    g.dream_tick()
    assert g.jobs[-1][0] == "reel" and len(g.jobs[-1][1]["dreams"]) == 5
    g, _ = make(when="2026-12-25T10:01")
    [dream(g, i) for i in range(32)]
    g.dream_tick()
    g.dream_tick()
    assert not g.jobs and not g.dream_reels
    g, _ = make(when="2026-12-26T08:00")
    [dream(g, i) for i in range(32)]
    g.dream_tick()
    assert not g.jobs  # yesterday's
    g, _ = make(when="2026-12-25T02:00")
    [dream(g, i) for i in range(8)]
    [g.dream_tick() for _ in range(5)]
    assert [j[0] for j in g.jobs] == ["clip"] * 2  # woken in the middle: the night goes on
    x, _ = game(when="2026-12-25T08:00")
    dream(x, 1)
    x.dream_tick()
    assert x.night_state()["reels"] == [] and x.dream_film("2026-12-24") is None  # switched off


def broken():
    g, _ = make(
        when="2026-12-25T07:05",
        ok=lambda w, d: w == "clip" and "bad.webp" not in d["out"] and not d["out"].endswith(("0.webp", "1.webp")),
    )
    [dream(g, i) for i in range(32)]
    [tick(g) for _ in range(60)]
    n = len(g.jobs)
    reel = [j for j in g.jobs if j[0] == "reel"]
    per = {}
    for j in g.jobs:
        per[j[1]["out"]] = per.get(j[1]["out"], 0) + 1
    assert max(per.values()) == 3 and len(reel) in (0, 3) and not g.dream_reels and not g.clip_on
    tick(g)
    assert len(g.jobs) == n
    g, root = game(Path(tempfile.mkdtemp()), "2026-12-25T07:05", reel=dict(films=Path(tempfile.mkdtemp())))
    job = root / "j.json"  # the real program, with a job that cannot work
    try:
        g.dream_make(
            "reel",
            job,
            dict(
                out=str(root / "o.mp4"), title="x", of=1, dreams=[dict(text=T, who=F, at="01:00", clip="/nowhere.webp")]
            ),
        )
        raise SystemExit("should have failed")
    except RuntimeError as e:
        assert "reel:" in str(e) and not list(root.glob("*.mp4"))


def ends():
    """A step that hangs is ended with everything it started when the game stops."""
    g, root = game(Path(tempfile.mkdtemp()), reel=dict(films=Path(tempfile.mkdtemp())))
    old = dreamreel.HERE
    d = Path(tempfile.mkdtemp())
    mark = f"77{random.randrange(10**6)}"
    (d / "dreammaker.py").write_text(f"import subprocess; subprocess.run(['sleep', '{mark}'])")
    dreamreel.HERE = d
    err = []

    def run():
        try:
            g.dream_make("clip", root / "j.json", {})
        except RuntimeError as e:
            err.append(str(e))

    t = threading.Thread(target=run)
    t.start()
    time.sleep(1.5)
    assert subprocess.run(["pgrep", "-f", f"sleep {mark}"], capture_output=True).stdout
    g.stop = True
    t.join(6)
    dreamreel.HERE = old
    assert (
        not t.is_alive()
        and "game ends" in err[0]
        and not subprocess.run(["pgrep", "-f", f"sleep {mark}"], capture_output=True).stdout
    )


def watch():
    g, root = make(when="2026-12-25T06:57")
    g.nap = lambda s: None
    (root / "films/2026-12-24.mp4").write_bytes(b"x")
    g.dream_done("2026-12-24", 8, 32, 60.0)
    g.phase = "roam"
    g.now = at("2026-12-25T07:01")
    money, pack = list(g.lines), dict(g.pack)
    for h in (F, M):
        g.h[h].update(place="camp", pos=land.SPOTS["camp"][0], energy=90, food=90)
    assert g.options(F) == [WATCH] == g.options(M)
    seen = []
    busy = g.busy_for
    g.busy_for = lambda h, what, s: seen.append((what, g.state()["night"]["seat"]))
    assert g.wild_do(F, WATCH)
    assert seen == [("watching", [F])] and WATCH not in g.options(F) and g.options(M) == [WATCH]
    g.wild_do(M, WATCH)
    assert (
        WATCH not in g.options(M)
        and g.reel_state()["seat"] == []
        and (list(g.lines), dict(g.pack)) == (money, pack)
        and T not in str(g.journal)
    )
    g, _ = make(root, when="2026-12-25T09:00")
    g.phase = "roam"
    assert g.dream_reels[0]["seen"] == [F, M] and not g.dream_unseen(F)
    g.dream_reels[0]["seen"] = []
    assert g.dream_unseen(F)
    g.now = at("2026-12-25T22:10")
    assert not g.dream_unseen(F)
    g.h[F]["place"] = "pond"
    g.now = at("2026-12-25T09:00")
    assert not g.dream_must(F)


def keep():
    """Fourteen nights stay; only files this part made are ever removed."""
    g, root = make()
    d = root / "films"
    for i in range(1, 25):
        n = f"2026-11-{i:02}"
        (d / n).mkdir()
        (d / n / "3.webp").write_bytes(b"x")
        (d / f"{n}.mp4").write_bytes(b"x")
        (d / f"{n}.json").write_text(json.dumps(dict(id=n, at=1.0, seconds=60.0, dreams=8, of=32, seen=[])))
    for x in ("notes.txt", "2026-11-01.txt", "2026-11-01-mine.mp4"):
        (d / x).write_text("mine")
    (d / "2026-11-20.json").write_text("{torn")
    g, _ = make(root)
    assert len(g.dream_reels) == 23
    g.dream_done("2026-11-24", 8, 32, 60.0)
    left = sorted(x.name for x in d.iterdir())
    assert (
        {"notes.txt", "2026-11-01.txt", "2026-11-01-mine.mp4"} <= set(left)
        and len([x for x in left if re.fullmatch(r"2026-11-\d\d\.mp4", x)]) == 14
        and "2026-11-10" not in left
        and "2026-11-11" in left
        and "2026-11-10" not in [r["id"] for r in g.dream_reels]
    )
    for bad in ("../2026-11-24", "2026-11-24/3", "", "2026-11-24.mp4", "9999-99-99"):
        assert g.dream_film(bad) is None
    (d / "2026-12-01.mp4").symlink_to("/etc/hosts")
    assert g.dream_film("2026-12-01") is None


def voices():
    """Every speech sound has a tone of its own in the hero's octave; every word of this world can be said; the longest dream fits."""
    from heroworld.game import craft
    from heroworld.things import relics

    assert len(dreammaker.IDS) == 69
    for h, low in dreammaker.LOW.items():
        x = {p: dreammaker.tone(p, low) for p in dreammaker.IDS}
        assert all(low <= f < 2 * low for f in x.values()) and len({round(f, 3) for f in x.values()}) > 60
    for name in [*land.LAND, *craft.VILLAGE, *(r for r in getattr(relics, "FINDS", []))]:
        for w in name.split():
            assert not re.search("[a-z]", w) or dreammaker.phones(re.sub("[^A-Za-z']", "", w)), w
    t, s, end = dreammaker.speech(T, F)
    assert len(s) == len(T.split()) and all(b[0] >= a[0] for a, b in zip(t, t[1:])) and 3 < end < 9
    assert t[0][2] == 2 * dreammaker.speech(T, M)[0][0][2]
    for size, n in ((6, 27), (5, 32)):
        assert 60 + n * 6 * size <= 1051
    assert len(dreammaker.wrap("something " * 22 + "end.", 32)) * 59 <= 590
    code = code_file("dreammaker.py").read_text() + code_file("dreamreel.py").read_text()
    assert not re.search(
        r"urllib|requests|http|socket|/gk/|newscard", code
    )  # nothing leaves this machine; the chat model is never sent away


def video():
    if not shutil.which("ffmpeg"):
        print("  no ffmpeg here: the video itself is not tested")
        return
    from PIL import Image

    d = Path(tempfile.mkdtemp())
    L = [Image.new("RGB", (512, 512), (i * 15, 80, 200 - i * 9)) for i in range(16)]
    L[0].save(d / "c.webp", save_all=True, append_images=L[1:], duration=125, lossless=True)
    job = d / "j.json"
    job.write_text(
        json.dumps(
            dict(
                title="December 24",
                of=32,
                out=str(d / "o.mp4"),
                dreams=[
                    dict(text=T, who=F, at="23:07", both=True, clip=str(d / "c.webp")),
                    dict(text=T, who=M, at="01:07", bad=True, clip=str(d / "c.webp")),
                ],
            )
        )
    )
    r = subprocess.run([sys.executable, "-B", code_file("dreammaker.py"), "reel", job], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    said = json.loads(r.stdout)["seconds"]
    p = json.loads(
        subprocess.run(
            ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", d / "o.mp4"],
            capture_output=True,
            text=True,
        ).stdout
    )
    v, a = p["streams"]
    assert (
        (v["width"], v["height"], v["codec_name"], a["codec_name"]) == (1080, 1920, "h264", "aac")
        and abs(float(p["format"]["duration"]) - said) < 0.3
        and not (d / "o.part.mp4").exists()
    )
    print(f"  {said} s, {(d / 'o.mp4').stat().st_size >> 10} KB")


def page():
    js = dense_page("game.js")  # dense: the layout is not what is tested
    html = (HERE / "static/index.html").read_text()
    srv = code_file("page.py").read_text() + (HERE / "server.py").read_text()
    assert (
        "films(N)" in js
        and 'id="dreams-r"' in html
        and "/dreams/${r.id}.mp4" in js
        and "game.dream_film(p[8:-4])" in srv
        and "target=game.dream_loop" in srv
        and "self.film(game.reel_file(" in srv
    )


ALL = ("picks", "night", "waits", "broken", "ends", "watch", "keep", "voices", "video", "page")
if __name__ == "__main__":
    for n in sys.argv[1:] or ALL:
        globals()[n]()
        print("ok", n, flush=True)
