"""The end of a world, and what the heroes carry out of it. No model.   python3 tests/test_cataclysm.py [group ...]"""

from root import ROOT, copy_game, patience  # first: the way to the game's code
import http.client, json, shutil, subprocess, sys, tempfile, threading, time
from pathlib import Path
from heroworld.atlas import startmap  # first: the tests do not depend on how far the world has grown
from heroworld.atlas import land
from heroworld.game import cataclysm
from heroworld.game.cataclysm import KINDS, STAGES, WORLD, lore_text
from heroworld.game.eras import ERAS, LESSONS
from heroworld.game.world import Game, Script, HEROES

F, M = HEROES


def make(root=None, speed=3000, **more):
    root = root or Path(tempfile.mkdtemp())
    if not (root / "practice.json").exists():
        shutil.copy(ROOT / "practice.json", root)
    more.setdefault("cataclysm", dict(warn_minutes=1))
    land.restore()
    return Game(
        root, Script(), Script(), speed=speed, seed=3, growth={}, tidy=None, works={}, eras={}, roam_minutes=600, **more
    ), root


def run(g):
    t = threading.Thread(target=g.direct, daemon=True)
    t.start()
    for h in HEROES:
        threading.Thread(target=g.hero_loop, args=(h,), daemon=True).start()
    return t


def wait(what, secs=40):
    end = time.time() + secs * patience()
    while not what() and time.time() < end:
        time.sleep(0.003)
    assert what()


said = lambda g: [f"{f['who']}: {f['text']}" for f in g.feed]


def rules():
    """Every way a world ends has its words, its shelter and its three drawings; the page loads them."""
    assert set(KINDS) == {"flood", "fire", "sky", "riders", "blast", "winter"}
    js, index = (ROOT / "static/doom.js").read_text(), (ROOT / "static/index.html").read_text()
    for k, v in KINDS.items():
        assert set(v) == {"name", "coming", "sign", "cry", "shelter", "where", "strike", "after"} and all(v.values()), k
        assert v["shelter"] in v["cry"] and v["shelter"] in v["where"], (
            k
        )  # they call everyone to the shelter that is drawn
        part = js[js.index(f"\n  {k}: {{") :]
        part = part[: part.index("\n  }")]
        assert all(f"\n    {d}(c, " in part for d in ("shelter", "signs", "strike")) and "tint:" in part, k
    assert f"DOOM_STRIKE = {cataclysm.STRIKE}" in js
    assert index.index("/imps.js") < index.index("/doom.js") < index.index("/game.js") and 'id="doom"' in index
    assert '"/doom.js"' in (ROOT / "heroworld/page.py").read_text()
    assert (
        "journal.json" in WORLD
        and "atlas.json" in WORLD
        and not {"dreams.jsonl", "sieges.jsonl", "lore.json"} & set(WORLD)
    )
    g, _ = make()
    s = g.state()
    assert s["doom"] is None and s["world"] == 1 and g.doom_on and g.lore == [] and g.quicker() == 0
    assert g.lessons("fire") == LESSONS and g.deeds_needed(ERAS[1]) == ERAS[1]["deeds"]
    d = g.doom_desk()
    assert d["state"] == "idle" and d["world"] == 1 and len(d["kinds"]) == 6 and d["next"] == 10 and d["worlds"] == []
    json.dumps(d)


def whole():
    """From the Desk's word to the new world: warned, written down, sheltered, struck; the files moved aside, a new land,
    and in the next world they remember."""
    cataclysm.STRIKE = 0.3  # the page's show is not what is tested here
    g, root = make()
    for f in ("dreams.jsonl", "sieges.jsonl"):
        (root / f).write_text("")  # not the world's own: they stay
    called = []
    g.anew = lambda: called.append(1)
    t = run(g)
    wait(lambda: g.phase == "roam")
    with g.cond:
        g.era["learnt"].update(fire=LESSONS, flint=1)
    seen, touch = [], g.touch

    def noted():  # every stage is told to the page as it begins
        s = g.doom_state()
        if s and s["stage"] not in seen:
            seen.append(s["stage"])
            assert s["kind"] == "fire" and s["n"] == 1 and s["where"] == KINDS["fire"]["where"]
        touch()

    g.touch = noted
    near, far = (
        sorted(land.LAND)[2],
        sorted(land.LAND)[-2],
    )  # those who live in the land: one place each, and one with no way to it
    g.doom_stops = lambda: [
        (near, "the cat folk"),
        (far, "everyone at the settlement"),
        ("no such place", "the far ones"),
    ]
    g.doom_begin("fire")
    g.doom_begin("flood")  # asked twice: the first stands
    wait(lambda: not t.is_alive())
    assert seen == list(STAGES) and g.stop and called == [1] and g.phase == "doom", seen
    told = "\n".join(said(g))
    k = KINDS["fire"]
    for words in (
        k["sign"],
        f"rang the bell at the camp: {k['cry']}",
        f"Fern: warned the cat folk: {k['cry']}",
        f"Moss: warned everyone at the settlement: {k['cry']}",
        "Fern: called the warning across the hills to the far ones",
        "wrote down everything",
        k["where"],
        k["strike"],
    ):
        assert words in told, words
    assert all(g.h[h]["place"] == "camp" for h in HEROES)  # and back in time for the shelter
    to = root / "worlds/001-fire"
    assert (to / "journal.json").exists() and not (root / "journal.json").exists()
    assert all(not (root / f).exists() or f == "atlas.json" for f in WORLD)
    assert (root / "dreams.jsonl").exists() and (root / "sieges.jsonl").exists() and (root / "practice.json").exists()
    assert json.loads((root / "atlas.json").read_text())["seed"] != land.ATLAS["seed"]  # new land around the same home
    w = json.loads((root / "lore.json").read_text())["worlds"]
    assert len(w) == 1 and w[0]["kind"] == "fire" and w[0]["skills"] == {"fire": ERAS[1]["learn"]["fire"][0]}
    assert w[0]["age"] == ERAS[1]["name"] and w[0]["woke"] is False
    assert json.loads((to / "carried.json").read_text())["skills"] == w[0]["skills"]
    assert "keeping a fire" in lore_text(w[0]) and "a wall of fire" in lore_text(w[0])
    assert g.doom_desk()["state"] == "over"
    # the next world
    g2, _ = make(root)
    assert g2.state()["world"] == 2 and g2.state()["doom"] is None and len(g2.lore) == 1
    assert g2.lessons("fire") == LESSONS - 1 and g2.lessons("flint") == LESSONS and g2.remembered("fire")
    assert g2.quicker() == 0.1 and g2.deeds_needed(ERAS[1]) == round(ERAS[1]["deeds"] * 0.9)
    assert g2.era["learnt"] == {} and not g2.knows("fire") and g2.built == [] and g2.journal == []
    assert g2.era_state()["need"] == g2.deeds_needed(ERAS[1])
    assert {s["name"]: s["of"] for s in g2.era_state()["skills"]}[ERAS[1]["learn"]["fire"][0]] == LESSONS - 1
    with g2.cond:
        g2.era["learnt"]["fire"] = LESSONS - 1
    assert g2.knows("fire")
    for _ in range(30):  # never the same end twice in a row
        g2.doom_begin()
        assert g2.doom_asked["kind"] != "fire"
        g2.doom_off()
    d = g2.doom_desk()
    assert d["world"] == 2 and d["quicker"] == 10 and d["next"] == 20 and d["worlds"][0]["name"] == "a wall of fire"
    run(g2)
    wait(lambda: any("World 2 begins" in x for x in said(g2)))
    assert sum("World 2 begins" in x for x in said(g2)) == 1 and any(
        "they still know keeping a fire" in x for x in said(g2)
    )
    g2.stop = True
    assert json.loads((root / "lore.json").read_text())["worlds"][0]["woke"] is True
    g3, _ = make(root)
    g3.doom_wake()
    assert not any("begins" in x for x in said(g3))  # said once
    g3.lore = g3.lore * 5
    assert g3.quicker() == 0.3 and g3.deeds_needed(ERAS[1]) == round(ERAS[1]["deeds"] * 0.7)  # and no further
    g4, _ = make(root, cataclysm=dict(quicker=0))
    assert g4.deeds_needed(ERAS[1]) == ERAS[1]["deeds"] and g4.lessons("fire") == LESSONS - 1


def off():
    """Switched off, called off while it waits and while they warn, an alarm of the real house, and a damaged lore file."""
    for c in (None, dict(off=True)):
        g, root = make(cataclysm=c)
        assert not g.doom_on and g.doom_desk()["state"] == "off"
        try:
            g.doom_begin("flood")
            assert False
        except ValueError as e:
            assert "switched off" in str(e)
    g, root = make()
    try:
        g.doom_begin("meteor")
        assert False
    except ValueError:
        pass
    g.doom_begin("winter")
    assert g.doom_desk()["state"] == "waiting" and g.doom_desk()["kind"] == "winter" and g.doom_due()
    g.doom_off()
    assert not g.doom_due() and g.doom_desk()["state"] == "idle" and "Called off" in g.doom_desk()["note"]
    # while they warn: it ends, everyone comes out, and nothing of the world has been touched
    g, root = make(cataclysm=dict(warn_minutes=3000))
    ring = [False]
    g.alarm = lambda: bool(
        ring[0] and g.doom and not g.doom["off"]
    )  # seen once, by the cataclysm: no fight follows here
    t = run(g)
    wait(lambda: g.phase == "roam")
    for way in ("desk", "alarm"):
        g.doom_begin("riders")
        wait(lambda: g.doom and g.doom["stage"] == "warn" and any("rang the bell" in x for x in said(g)))
        assert g.phase == "doom" and g.doom_desk()["state"] == "warn"
        if way == "desk":
            g.doom_off()
        else:
            ring[0] = True
            wait(lambda: g.doom is None or g.doom["off"])
            ring[0] = False  # it stays called off, also when the alarm is over at once
            assert g.doom is None or g.doom["off"]
        wait(lambda: g.doom is None and g.phase == "roam")
        assert ("called off on the Desk" if way == "desk" else "real house") in g.doom_desk()["note"]
        assert any("The danger passes" in x for x in said(g))
        g.feed.clear()
    assert (
        t.is_alive()
        and not g.stop
        and g.lore == []
        and not (root / "worlds").exists()
        and not (root / "lore.json").exists()
    )
    g.stop = True
    # a lore file that cannot be read is set aside, and the heroes start without it
    for bad in ("{", json.dumps(dict(worlds=[dict(n=1, kind="meteor", t=1, skills={})]))):
        r = Path(tempfile.mkdtemp())
        (r / "lore.json").write_text(bad)
        g, _ = make(r)
        assert g.lore == [] and (r / "lore.unreadable.json").exists() and not (r / "lore.json").exists()


def desk():
    """The real program: asked on the Desk, called off, asked again; the world ends and the program starts anew by itself
    into world 2. The watch page never gets the Desk's part."""
    r = Path(tempfile.mkdtemp()) / "hw"
    copy_game(r, "secrets", "desk", "journal.json", "lore.json", "worlds", "*.jsonl")
    port = 18341
    (r / "config.json").write_text(
        json.dumps(dict(host="127.0.0.1", port=port, model="", speed=1500, cataclysm=dict(warn_minutes=300)))
    )
    p = subprocess.Popen(
        [sys.executable, "server.py", "--scripted"], cwd=r, stdout=open(r / "log", "w"), stderr=subprocess.STDOUT
    )

    def ask(m, path, body=None, h={}):
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        c.request(m, path, None if body is None else json.dumps(body), {"Content-Type": "application/json", **h})
        x = c.getresponse()
        return x.status, x.read(), x.headers

    def up():
        try:
            return ask("GET", "/state")[0] == 200
        except OSError:
            return False

    state = lambda: json.loads(ask("GET", "/state")[1])
    try:
        wait(up)
        key = (r / "secrets/desk_key").read_text().strip()
        O = {"Origin": f"http://127.0.0.1:{port}"}
        assert ask("POST", "/desk/api/cataclysm", dict(sure=True, kind="flood"), O)[0] == 401  # not without the key
        st, _, hd = ask("POST", "/desk/api/login", dict(key=key), O)
        assert st == 200
        C = {"Cookie": hd["Set-Cookie"].split(";")[0], **O}
        end = lambda: json.loads(ask("GET", "/desk/api/all", h=C)[1])["village"]["end"]
        assert end()["state"] == "idle" and end()["world"] == 1 and state()["world"] == 1 and state()["doom"] is None
        for b in (
            {},
            dict(kind="flood"),
            dict(sure="yes", kind="flood"),
            dict(sure=True, kind=7),
            dict(sure=True, kind="x"),
        ):
            assert ask("POST", "/desk/api/cataclysm", b, C)[0] == 400, b
        assert end()["state"] == "idle"
        st, b, _ = ask("POST", "/desk/api/cataclysm", dict(sure=True, kind="flood"), C)
        assert st == 200 and json.loads(b)["end"]["kind"] == "flood"
        wait(lambda: end()["state"] == "warn")
        s = state()
        assert s["doom"]["kind"] == "flood" and s["phase"] == "doom" and "end" not in json.dumps(s["village"])
        assert json.loads(ask("POST", "/desk/api/cataclysm", dict(off=True), C)[1])["end"]["state"] in ("warn", "idle")
        wait(lambda: end()["state"] == "idle" and state()["doom"] is None)
        assert "called off" in end()["note"] and not (r / "worlds").exists()
        assert ask("POST", "/desk/api/cataclysm", dict(sure=True, kind=""), C)[0] == 200  # whatever comes
        kind = end()["kind"]
        assert kind in KINDS
        wait(lambda: (r / "worlds").exists() and (r / "lore.json").exists(), 60)
        wait(lambda: "Starting anew" in (r / "log").read_text(), 60)
        wait(lambda: up() and state()["world"] == 2, 60)  # the same program, started anew
        s = state()
        assert s["doom"] is None and p.poll() is None
        assert [d.name for d in (r / "worlds").iterdir()] == [f"001-{kind}"]
        st, _, hd = ask("POST", "/desk/api/login", dict(key=key), O)
        C = {"Cookie": hd["Set-Cookie"].split(";")[0], **O}
        e = end()
        assert e["state"] == "idle" and e["world"] == 2 and e["worlds"][0]["kind"] == kind and e["quicker"] == 10
        wait(lambda: end()["worlds"][0]["sent"], 30)  # the copy on the Desk
        log = (r / "log").read_text()
        assert "Traceback" not in log, log[-1500:]
    finally:
        p.terminate()
        p.wait(20)


def page():
    """The Desk's page has the card, and it asks before it begins."""
    js, html = (ROOT / "static/desk.js").read_text(), (ROOT / "static/desk.html").read_text()
    assert (
        'id="vil-end"' in html
        and 'api("cataclysm"' in js
        and "confirm(" in js[js.index("The end of this world") - 4000 :]
    )
    game = (ROOT / "static/game.js").read_text()
    assert (
        "doomShelter(g, S.doom, home)" in game
        and "doomSky(g, S.doom, now, still)" in game
        and "doomWords(S.doom)" in game
    )


T = dict(rules=rules, whole=whole, off=off, desk=desk, page=page)
if __name__ == "__main__":
    for n in sys.argv[1:] or T:
        T[n]()
        land.restore()
        print(n, "ok", flush=True)
