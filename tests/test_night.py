"""Night and dreams. No model.   python3 tests/test_night.py [group ...]"""

from root import ROOT, code_file  # first: the way to the game's code
import json, sys, tempfile, threading, time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from heroworld.atlas import startmap  # first: the tests do not depend on how far the world has grown
import re
from tools.same_code import page as dense_page
from heroworld.game import craft
from heroworld.dreams import night
from heroworld.atlas.land import LAND, SPOTS
from heroworld.dreams.night import sound
from heroworld.game.world import Game, Paused, Script, HEROES

F, M = HEROES
NY = ZoneInfo("America/Toronto")
HERE = ROOT
CFG = dict(timezone="America/Toronto")
at = lambda s, fold=0: datetime.fromisoformat(s).replace(tzinfo=NY, fold=fold).timestamp()


class Siege:
    siege = None


def make(root=None, when="2026-12-24T12:00", cfg=CFG, **kw):
    new = root is None
    root = root or Path(tempfile.mkdtemp())
    g = Game(root, Script(), Script(), speed=kw.pop("speed", 1), seed=5, night=cfg, **kw)
    g.now = at(when)
    g.wall = lambda: g.now
    g.did = lambda *a: None
    nap, g.nap = g.nap, lambda s: None
    if new:
        [g.raise_it(F, k, (0, 0)) for k in craft.VILLAGE]
        g.shelf = {"blue feather": 2, "honey bun": 1}
    g.nap = nap
    return g, root


def wait(ok, s=20):
    end = time.time() + s
    while not ok():
        assert time.time() < end, "waited too long"
        time.sleep(0.02)


def bed(g):
    """Puts them to bed in a thread of its own; returns it."""
    t = threading.Thread(target=g.night, daemon=True)
    t.start()
    wait(lambda: g.phase == "night")
    return t


def hours():
    g, _ = make()
    for when, due, eve in (
        ("2026-12-24T12:00", 0, 0),
        ("2026-12-24T21:59", 0, 0),
        ("2026-12-24T22:00", 0, 1),
        ("2026-12-24T22:59", 0, 1),
        ("2026-12-24T23:00", 1, 0),
        ("2026-12-25T00:00", 1, 0),
        ("2026-12-25T06:59", 1, 0),
        ("2026-12-25T07:00", 0, 0),
        ("2026-07-01T23:00", 1, 0),
        ("2026-07-01T07:00", 0, 0),
    ):
        g.now = at(when)
        assert (g.night_due(), g.evening()) == (bool(due), bool(eve)), when
    g.now = at("2026-12-24T23:30")
    assert g.night_name() == "2026-12-24"
    g.now = at("2026-12-25T06:30")
    assert g.night_name() == "2026-12-24"
    g.now = at("2026-12-25T23:30")
    assert g.night_name() == "2026-12-25"
    day, _ = make(cfg=dict(CFG, **{"from": 1, "to": 8, "evening": 0}))
    day.now = at("2026-12-24T00:30")
    assert day.evening() and not day.night_due()
    day.now = at("2026-12-24T03:00")
    assert day.night_due() and day.night_name() == "2026-12-23"
    for bad in (None, dict(off=1), dict(timezone="Moon/Base"), {"from": 7, "to": 7}):
        x, _ = make(cfg=bad, when="2026-12-25T02:00")
        assert not x.night_due() and not x.evening() and x.night_state() is None and x.dream_due() is None
    x, _ = make(cfg={"from": "x", "to": 99, "dream_minutes": -1, "timezone": "America/Toronto"})
    assert (x.bed, x.dawn, x.dream_every) == (23, 7, 15)


def slots():
    """32 dreams in an ordinary night, taking turns, also over the two nights the clocks change."""
    for start, end, n in (
        ("2026-12-24T23:00", "2026-12-25T07:00", 32),
        ("2026-10-31T23:00", "2026-11-01T07:00", 32),
        ("2026-03-07T23:00", "2026-03-08T07:00", 28),
    ):
        g, _ = make(when=start, save=False)
        g.phase = "night"
        while g.now < at(end):
            k = g.dream_due()
            if k is not None:
                g.dream_one(k)
                assert g.dream_due() is None
            g.now += 60
        assert (
            len(g.dreams) == n
            and len({d["night"] for d in g.dreams}) == 1
            and all(d["who"] == HEROES[d["slot"] % 2] for d in g.dreams)
        ), (start, len(g.dreams))
    g.phase = "roam"
    assert g.dream_due() is None


def words():
    for t in (
        "I held the shell while the sky rose up to meet my feet.",
        "The honey bun shivered and spoke. It turned into a tree instead!",
        '"Where was the pond? I walked and walked."',
        "I’d lost the bell — it hummed all night long.",
    ):
        assert sound(t), t
    for t in (
        "",
        None,
        "I fell.",
        "I walked along the river and then the big old bridge was",
        "I saw the 猫 sleeping by the warm fire tonight.",
        "I read http://x.y/z in the big book of dreams.",
        "<b>I flew</b> over the pond and the mill.",
        "word " * 50 + "end.",
    ):
        assert sound(t) is None, t


def parts():
    """Only this world goes in; later is stranger; things return; an alarm brings one bad dream."""
    g, _ = make(when="2026-12-24T23:10", save=False)
    g.phase = "night"
    g.visited = {"pond": 1, "nowhere": 2}
    known = set(g.shelf) | {b["kind"] for b in g.built}
    seen = []
    g.quest = dict(title="PRIVATE")
    g.journal = [dict(t=1, who=F, place="pond", text="JOURNAL")]
    for n in range(400):
        p = g.dream_parts(F, n % 32)
        seen.append((n % 32, p))
        assert (
            set(p["things"]) <= known
            and p["place"] == "pond"
            and p["twist"] in (night.STRANGE if n % 32 >= 16 else night.MILD)
            and not p["again"]
            and not p["bad"]
        )
    assert 20 < sum(p["both"] for _, p in seen) < 110 and "PRIVATE" not in str(seen) and "JOURNAL" not in str(seen)
    g.dream_one(0)
    first = g.dreams[0]["things"][0]
    back = [p for _ in range(200) if (p := g.dream_parts(M, 1))["again"]]
    assert 30 < len(back) < 120 and all(p["things"][0] == first for p in back)
    g.scare = "the mud giant"
    g.now += 900
    g.dream_one(1)
    d = g.dreams[-1]
    assert (
        d["bad"] and d["things"][0] == "the mud giant" and d["twist"] in night.BAD and not d["both"] and g.scare is None
    )
    assert not g.dream_parts(F, 2)["bad"]
    g.scare = "the mud giant"
    g.brain = type("Bad", (Script,), {"dream": lambda *a: "no end"})()
    g.dream_one(2)
    assert g.scare == "the mud giant" and len(g.dreams) == 2  # not lost when the words fail


def failing():
    g, root = make(when="2026-12-24T23:08")
    g.phase = "night"
    n = [0]

    def say(*a):
        n[0] += 1
        raise (Paused() if n[0] < 3 else ValueError("x"))

    g.brain = type("Bad", (Script,), {"dream": say})()
    for _ in range(9):
        if g.dream_due() is not None:
            g.dream_one(g.dream_due())
    assert (
        n[0] == 5 and not g.dreams and g.dream_due() is None and not (root / "dreams.jsonl").exists()
    )  # a taken card is no failure; three failures are enough
    g.now += 900
    g.brain = Script()
    g.dream_one(g.dream_due())
    assert len(g.dreams) == 1
    g.phase = "boss"
    g.now += 900
    g.dream_one(2)
    assert len(g.dreams) == 1  # an alarm in the middle of a dream
    with open(root / "dreams.jsonl", "a") as f:
        f.write('{"who": "Eve"}\n{"torn')
    g, _ = make(root, when="2026-12-25T00:10")
    assert len(g.dreams) == 1
    g.phase = "night"
    g.dream_one(4)
    g, _ = make(root)
    assert len(g.dreams) == 2 and g.night_state()["night"] == "2026-12-24"


def sleep():
    """To bed, a dream, morning. Nothing in the world changes but their energy."""
    g, root = make(when="2026-12-24T23:01")
    [g.h[h].update(energy=30, food=60) for h in g.h]
    money, pack, deeds = list(g.lines), dict(g.pack), list(g.deeds)
    t = bed(g)
    s = g.state()
    assert (
        s["phase"] == "night"
        and s["night"]["asleep"]
        and all(h["doing"] == "sleeping" and h["home"] == n for n, h in s["heroes"].items())
        and not s["night"]["dreams"]
    )
    json.dumps(s)
    g.now = at("2026-12-24T23:08")
    wait(lambda: g.dreams)
    d = g.state()["night"]["dreams"]
    assert len(d) == 1 and d[0]["who"] == F and d[0]["at"] == "23:08" and g.h[F]["say"] == d[0]["text"]
    time.sleep(1.2)
    assert len(g.dreams) == 1
    g.now = at("2026-12-25T07:00")
    t.join(5)
    assert not t.is_alive() and g.phase == "rest" and "Good morning" in g.feed[-1]["text"]
    assert all(
        h["energy"] == 100 and h["food"] == 60 and h["home"] is None and not h["say"] and not h["think"]
        for h in g.h.values()
    ) and (list(g.lines), dict(g.pack), list(g.deeds)) == (money, pack, deeds)
    g.phase = "roam"
    text = d[0]["text"]
    views = "".join(g.view(h, g.options(h)) for h in HEROES)
    assert (
        text not in views
        and text not in str(g.journal) + str(list(g.events))
        and len(g.state()["night"]["dreams"]) == 1
        and not g.state()["night"]["asleep"]
    )


def woken():
    g, root = make(when="2026-12-25T01:00")
    g.wards = Siege()
    t = bed(g)
    g.wards.siege = dict(boss="the mud giant")
    t.join(5)
    assert (
        g.phase == "rest" and g.scare == "the mud giant" and "Up, up" in g.feed[-1]["text"] and g.h[F]["home"] is None
    )
    g.wards.siege = None
    t = bed(g)
    assert "back to bed" in g.feed[-1]["text"]
    q = root / "quests/inbox/a.json"
    q.write_text(json.dumps(dict(title="x", kind="write", instruction="y", items=["z"])))
    t.join(5)
    assert not t.is_alive() and g.phase == "rest"
    q.unlink()
    g.desk = type("Desk", (), dict(n_now=1))()
    assert g.urgent()
    u = threading.Thread(target=g.night, daemon=True)
    u.start()
    u.join(5)
    assert not u.is_alive()


def evening():
    g, _ = make(when="2026-12-24T22:10")
    g.phase = "roam"
    home = LAND["camp"]["area"]
    far = next(p for p in LAND if LAND[p]["area"] != home)
    put = lambda h, p, **k: g.h[h].update(dict(place=p, pos=SPOTS[p][HEROES.index(h)], energy=90, food=90), **k)
    put(F, far)
    put(M, "camp")
    assert g.options(F) == ["go to the camp"]
    g.inv.hand(F, meal=2)
    put(F, far, food=40)
    assert set(g.options(F)) == {"eat a meal", "go to the camp"}
    o = g.options(M)
    assert (
        len(o) > 2
        and all(LAND[a[10:]]["area"] == home for a in o if a.startswith("go to the "))
        and "late in the evening" in g.view(M, o)
    )
    g.now = at("2026-12-24T21:00")
    assert "late in the evening" not in g.view(M, g.options(M)) and len(g.options(F)) > 2
    from heroworld.outside.news import BEGIN

    g.press = object()
    g.a_day = 4
    g.paper.update(cur=None, done=0, begun=0, next=0)
    g.now = at("2026-12-24T21:00")
    assert g.news_step(F) == BEGIN
    g.now = at("2026-12-24T22:30")
    assert g.news_step(F) != BEGIN


def keep():
    g, root = make(save=True)
    g.dreams = [
        dict(night=f"2026-11-{d:02}", slot=0, t=1.0, who=F, text="I slept by the warm fire tonight.")
        for d in range(1, 21)
    ]
    g.dreams_tidy()
    assert len({d["night"] for d in g.dreams}) == 14 and g.dreams[0]["night"] == "2026-11-07"
    g, _ = make(root)
    assert len(g.dreams) == 14


def play():
    """The real loop from late afternoon to the next morning, an hour in about three seconds, with an alarm-free night and a quest in the middle of it."""
    g, root = make(when="2026-12-24T21:30", speed=60, roam_minutes=60)
    t0, w0 = time.time(), g.now
    g.wall = lambda: w0 + (time.time() - t0) * 1200
    for h in HEROES:
        threading.Thread(target=g.hero_loop, args=(h,), daemon=True).start()
    threading.Thread(target=g.direct, daemon=True).start()
    seen = []
    sent = up = False
    while time.time() - t0 < 32:
        if not seen or seen[-1] != g.phase:
            seen.append(g.phase)
        up = up or any("Good morning" in f["text"] for f in list(g.feed))
        if g.phase == "night" and len(g.dreams) >= 6 and not sent:
            sent = True
            t = root / "q.tmp"
            t.write_text(json.dumps(dict(title="At night", kind="write", instruction="y", items=["z"])))
            t.replace(root / "quests/inbox/n.json")
        time.sleep(0.02)
    g.stop = True
    g.touch()
    assert (
        "night" in seen
        and "quest" in seen[seen.index("night") :]
        and seen.count("night") >= 2
        and seen[-1] in ("roam", "home", "rest", "quest", "won")
    ), seen
    assert (root / "quests/done/n.json").exists() and 12 <= len(g.dreams) <= 32 and up, (up, len(g.dreams), seen)
    print("  phases", seen, "| dreams", len(g.dreams))


def page():
    js = dense_page("game.js")  # dense: the layout is not what is tested
    html = (HERE / "static/index.html").read_text()
    assert "dreams();" in js and all(
        f'id="{i}"' in html for i in ("dreams", "dreams-n", "dreams-t", "dreams-l", "dreams-m", "dreams-o")
    )
    assert "dreams.jsonl" in code_file("night.py").read_text()


def card():
    """The model is wanted at night only for a dream that is due, or for real work, whoever watches."""
    code = (HERE / "server.py").read_text()
    code = code[code.index("def watched()") : code.index("mind.wanted, mind.changed")]
    g, _ = make(when="2026-12-24T23:01", save=False)
    ns = dict(game=g, viewers=[1], last_seen=0, time=time, CFG=dict(run_unwatched=True, explore_unwatched=True))
    exec(code, ns)
    want = ns["wanted"]
    g.phase = "roam"
    assert want()
    g.phase = "night"
    assert not want()
    g.now = at("2026-12-24T23:08")
    assert want()
    g.dream_one(g.dream_due())
    assert not want()
    g.now = at("2026-12-24T23:20")
    assert not want()
    g.now = at("2026-12-24T23:23")
    assert want()
    g.now = at("2026-12-24T23:30")
    assert not want()
    g.desk = type("Desk", (), dict(n_now=1))()
    assert want()
    g.desk = None
    g.wards = Siege()
    g.wards.siege = dict(boss="x")
    assert want()
    ns["CFG"]["run_unwatched"] = False
    assert not want()


def bell():
    """Work that takes long ends when they are called to bed."""
    g, _ = make(when="2026-12-24T22:59", save=False)
    g.phase = "roam"
    assert not g.called()
    g.phase = "home"
    assert g.called()


if __name__ == "__main__":
    for n in sys.argv[1:] or (
        "hours",
        "slots",
        "words",
        "parts",
        "failing",
        "sleep",
        "woken",
        "evening",
        "keep",
        "page",
        "card",
        "bell",
        "play",
    ):
        globals()[n]()
        print("ok", n, flush=True)
