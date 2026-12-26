"""The gauges, on a stand-in dashboard only.   python3 tests/test_gauges.py [group ...]"""

from root import ROOT, code_file  # first: the way to the game's code
import copy, http.server, json, re, shutil, sys, tempfile, threading, time
from pathlib import Path
from heroworld.atlas import startmap  # first: the tests do not depend on how far the world has grown
from tools.same_code import page as dense_page
from heroworld.outside import gauges
from heroworld.atlas import land
from heroworld.outside.gauges import AREAS, Meter, read
from heroworld.game.world import Game, Script, HEROES

HERE = ROOT
NOW = time.time()
NAME = "example.test"
iso = lambda t: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def board(
    now=NOW,
    hours=None,
    p50=240,
    p90=430,
    events=0,
    threats=0,
    codes=None,
    done=60,
    token=40,
    cert=60,
    steps=None,
    zone=None,
):
    """A dashboard's state on an ordinary day: 40 requests an hour, a quick origin, no errors."""
    hours = hours or [40] * 72
    codes = codes or {200: 900, 404: 40, 301: 10}
    return dict(
        summary=dict(
            finished=iso(now - done),
            zone_name=NAME,
            steps=dict({"zone": dict(ok=True), "analytics_1h": dict(ok=True)}, **(steps or {})),
        ),
        poller=dict(interval_s=300),
        token_verify=dict(result=dict(status="active", expires_on=iso(now + 86400 * token))),
        zone=dict(result=dict(zone or dict(status="active", paused=False))),
        ssl=dict(
            result=dict(certificate_packs=dict(result=[dict(certificates=[dict(expires_on=iso(now + 86400 * cert))])]))
        ),
        analytics_1h=dict(
            zone=dict(
                series=[
                    dict(
                        dimensions=dict(datetime=iso(now - 3600 * (len(hours) - i))),
                        sum=dict(requests=r, pageViews=r // 2, threats=0),
                        uniq=dict(uniques=r // 4),
                    )
                    for i, r in enumerate(hours)
                ],
                totals24=[
                    dict(
                        sum=dict(
                            requests=sum(hours[-24:]),
                            pageViews=sum(hours[-24:]) // 2,
                            threats=threats,
                            bytes=84_000_000,
                            cachedBytes=6_000_000,
                            cachedRequests=sum(hours[-24:]) // 10,
                            encryptedRequests=sum(hours[-24:]),
                        )
                    )
                ],
            )
        ),
        analytics_1d=dict(zone=dict(series=[dict(uniq=dict(uniques=246))])),
        origin=dict(
            zone=dict(
                origin_series=[
                    dict(
                        count=6,
                        dimensions=dict(datetimeFifteenMinutes=iso(now - 900 * i)),
                        quantiles=dict(originResponseDurationMsP50=p50, originResponseDurationMsP90=p90),
                    )
                    for i in range(8, 0, -1)
                ]
            )
        ),
        dimensions=dict(
            zone=dict(
                edge_status=[dict(count=n, dimensions=dict(edgeResponseStatus=k)) for k, n in codes.items()],
                origin_status=[dict(count=n, dimensions=dict(originResponseStatus=k)) for k, n in codes.items()],
            )
        ),
        firewall=dict(
            zone=dict(
                events=[{}] * events, by_action=[dict(count=events, dimensions=dict(action="block"))] if events else []
            )
        ),
        dns_analytics=dict(zone=dict(by_hour=[dict(count=70)] * 24)),
    )


def states(**kw):
    return {a["key"]: a["state"] for a in read(board(**kw), NOW)}


def judged():
    """Code decides what a figure means. Each area turns on its own figures and on nothing else."""
    a = read(board(), NOW)
    assert [(x["key"], x["hero"]) for x in a] == list(AREAS) and all(
        x["state"] == "fine" and x["line"] and x["figures"] for x in a
    ), a
    only = lambda key, state, **kw: (
        states(**kw) == dict({k: "fine" for k, _ in AREAS}, **{key: state})
        or (_ for _ in ()).throw(AssertionError((key, state, states(**kw))))
    )
    only("traffic", "watch", hours=[40] * 70 + [200, 3])
    only("traffic", "act", hours=[40] * 70 + [5000, 3])
    only("traffic", "fine", hours=[40] * 70 + [110, 900])  # the hour still running is not judged
    only("traffic", "watch", hours=[40] * 68 + [0, 0, 0, 7])
    only("traffic", "fine", hours=[1] * 68 + [0, 0, 0, 0])
    only("traffic", "fine", hours=[2] * 70 + [30, 1])  # a road that is always still; a few visitors more
    only("speed", "watch", p90=3000)
    only("speed", "act", p50=6000, p90=9000)
    assert (
        read(
            dict(
                board(),
                origin=dict(
                    zone=dict(
                        origin_series=[
                            dict(
                                count=5,
                                dimensions=dict(datetimeFifteenMinutes=iso(NOW - 9000)),
                                quantiles=dict(originResponseDurationMsP50=9999),
                            )
                        ]
                    )
                ),
            ),
            NOW,
        )[1]["state"]
        == "fine"
    )
    only("threats", "watch", events=30)
    only("threats", "act", events=250)
    only("threats", "watch", threats=2)
    only("errors", "act", codes={200: 1418, 504: 398, 404: 349})
    only("errors", "watch", codes={200: 970, 502: 30})
    only("errors", "fine", codes={200: 2, 500: 1})  # one error among three answers is no alarm
    only("upkeep", "act", done=7200)
    only("upkeep", "watch", done=1200)
    only("upkeep", "watch", token=10)
    only("upkeep", "act", token=2)
    only("upkeep", "watch", cert=5)
    only("upkeep", "act", zone=dict(status="active", paused=True))
    only("upkeep", "watch", steps=dict(logpush=dict(ok=False)))
    assert (
        read(board(steps=dict(logpush=dict(ok=False))), NOW, ignore=("logpush",))[5]["state"] == "fine"
    )  # what the token was never allowed to read
    assert read(board(p90=3000), NOW, limits=dict(slow_ms=4000))[1]["state"] == "fine"  # your own limits
    line = read(board(codes={200: 1418, 504: 398}), NOW)[3]
    assert "504" in line["line"] and ["Status 504", "398"] in line["figures"]
    print("  six areas, each judged by its own figures")


def trouble():
    """A dashboard that says nothing, or nonsense, never breaks the reading; and the reader only ever asks, and only the one address."""
    for junk in (
        {},
        dict(
            analytics_1h=None,
            origin=7,
            dimensions=dict(zone=[]),
            summary=dict(steps="x", finished="yesterday"),
            token_verify=dict(result=dict(expires_on=12)),
            ssl=dict(result="no"),
        ),
        dict(board(), firewall=dict(zone=dict(events="many"))),
    ):
        a = read(junk, NOW)
        assert [x["key"] for x in a] == [k for k, _ in AREAS] and all(x["state"] in gauges.RANK for x in a)
    assert {x["key"]: x["state"] for x in read({}, NOW)} == dict(
        traffic="watch", speed="fine", threats="fine", errors="watch", cache="fine", upkeep="act"
    )
    asked = []
    body = [json.dumps(board(now=time.time())).encode()]

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(s):
            asked.append((s.command, s.path, s.headers.get("Cookie"), s.headers.get("Authorization")))
            s.send_response(200)
            s.send_header("Content-Length", str(len(body[0])))
            s.end_headers()
            s.wfile.write(body[0])

        do_POST = do_PUT = do_DELETE = do_GET

        def log_message(s, *a):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    m = Meter(f"http://127.0.0.1:{srv.server_port}/api/state")
    name, areas = m.look()
    assert name == NAME and len(areas) == 6 and asked == [("GET", "/api/state", None, None)], asked
    for bad in (b"[1, 2]", b"not json", b" " * 16_000_002):
        body[0] = bad
        try:
            m.look()
            raise SystemExit("taken for a dashboard")
        except (ValueError, json.JSONDecodeError):
            pass
    srv.shutdown()
    print("  nonsense and silence are survived; the reader only asks")


class Board:
    """A meter whose dashboard the test holds in its hand."""

    def __init__(s):
        s.kw, s.down, s.n = {}, False, 0

    def look(s):
        s.n += 1
        if s.down:
            raise OSError("refused")
        return NAME, read(board(now=time.time(), **s.kw))


def play(secs=40):
    """Two scripted heroes: they walk to the camp, check three areas each and file one report. The watch page gets words only."""
    root = Path(tempfile.mkdtemp())
    shutil.copy(HERE / "practice.json", root)
    told = []
    m = Board()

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

    g = Game(
        root, Script(), Script(), speed=600, seed=5, roam_minutes=1e9, gauges=dict(meter=m, every_hours=6), desk=None
    )
    g.desk = None
    report = Desk()
    heard = []
    tell = g.tell

    def hear(who, text, *a, **k):
        heard.append(dict(who=who, text=text))
        return tell(who, text, *a, **k)  # the feed itself only keeps the latest lines

    g.tell = hear
    old = g.gauges_end

    def end(r):
        g.desk = report
        old(r)
        g.desk = None

    g.gauges_end = end
    ts = [threading.Thread(target=g.hero_loop, args=(h,), daemon=True) for h in HEROES] + [
        threading.Thread(target=g.direct, daemon=True)
    ]
    for x in ts:
        x.start()

    def until(what, why):
        t0 = time.time()
        while time.time() - t0 < secs and not what():
            s = g.state()
            page = json.dumps(s.get("gauges"))
            assert (
                NAME not in json.dumps(s)
                and "figures" not in page
                and "line" not in page
                and not re.search(r"\d", page.replace(json.dumps((s.get("gauges") or {}).get("left")), "", 1))
            ), page
            time.sleep(0.01)
        with g.cond:  # when it fails: where everybody is and what the game thinks is going on
            now = dict(
                phase=g.phase,
                reading=g.reading and {k: g.reading[k] for k in ("todo", "busy", "alarm")},
                areas={a["key"]: a["state"] for a in g.gauge["areas"]},
                why=g.gauge["why"],
                asked=m.n,
                on=g.gauge_on,
                heroes={h: [v["place"], v["doing"], round(v["food"]), round(v["energy"])] for h, v in g.h.items()},
                options={h: g.options(h)[:4] for h in HEROES},
                last=[f"{f['who']} {f['text']}"[:70] for f in heard[-6:]],
            )
        assert what(), (why, now)

    def look():
        n = m.n
        g.gauge_t = 0
        g.gauges_look()
        t0 = time.time()
        while (m.n == n or g.gauge_on) and time.time() - t0 < secs:
            time.sleep(0.01)  # the dashboard has been asked and the answer is in
        assert m.n > n and not g.gauge_on

    until(lambda: told, "no report")
    title, text = told[0]
    print(title + "\n" + text)
    assert (
        title == f"The gauges of {NAME}: all is as usual"
        and all(k.upper() + ": fine (checked by " in text for k, _ in AREAS)
        and "Requests, usual hour: 40" in text
        and g.reading is None
        and g.gauge["read"]
    )
    feed = [f for f in heard if "gauge" in f["text"] and f["who"] != "Village purse"]
    said = [f for f in feed if f["who"] in HEROES]
    # with one gauge left, both heroes may set out for it: the one who comes second says so, and that is all they do
    late = [f for f in said if f["text"] == "went to check a gauge, but it had been checked already"]
    said = [f for f in said if f not in late]
    assert len(said) == 6 and all(f["text"].endswith("gauge: all is as usual") for f in said), feed
    assert not any(re.search(r"\d", f["text"]) or NAME in f["text"] for f in feed), feed
    by = dict(re.findall(r"(\w+): fine \(checked by (\w+)\)", text))
    assert len(by) == 6 and set(by.values()) <= set(HEROES), by
    with g.cond:  # their own three first, then their partner's
        g.reading = dict(todo=[k for k, _ in AREAS], done=[], busy=0, alarm=False)
        assert g.gauges_mine("Fern")[0] == "traffic" and g.gauges_mine("Moss")[0] == "errors"
        g.reading["todo"] = ["cache"]
        assert g.gauges_mine("Fern") == ["cache"]
        g.reading = None
    assert (
        g.state()["gauges"] == dict(areas=[dict(key=k, hero=h, state="fine") for k, h in AREAS], left=0)
        and g.gauges_desk()["areas"][0]["figures"]
    )
    # not again before its time; but an area that turns to "act" rings the bell at once, and once a day
    look()
    assert g.reading is None and len(told) == 1
    m.kw = dict(codes={200: 1418, 504: 398})
    look()
    until(lambda: len(told) == 2, "no report after the alarm")
    title, text = told[1]
    assert (
        title == f"The gauges of {NAME}: this needs a look"
        and "ERRORS: act" in text
        and "Status 504: 398" in text
        and any(f["who"] == "Village bell" and f["text"].startswith("The errors gauge needs a look") for f in heard)
    )
    bells = lambda: sum(f["who"] == "Village bell" and "needs a look" in f["text"] for f in heard)
    n = bells()
    look()
    assert bells() == n == 1 and g.reading is None
    # a dashboard that does not answer is upkeep's affair; the last figures stay
    m.down = True
    look()
    until(lambda: len(told) == 3, "no report when the dashboard was down")
    d = g.gauges_desk()
    assert (
        "UPKEEP: act" in told[2][1]
        and "does not answer" in told[2][1]
        and d["why"]
        and d["areas"][0]["figures"]
        and "refused" not in json.dumps(g.state())
    )
    g.stop = True
    g.touch()
    time.sleep(0.3)
    assert [x["kind"] for x in g.lines].count("gauges") == 1  # three readings, one day's pay
    g2 = Game(root, Script(), Script(), speed=600, seed=5, gauges=dict(meter=m))
    assert g2.gauge["read"] == g.gauge["read"] and g2.gauge["areas"]  # kept over a restart
    off = Game(Path(tempfile.mkdtemp()), Script(), Script(), speed=600, seed=5, save=False)
    off.gauges_look()
    assert off.state()["gauges"] is None and off.gauges_desk() is None and not off.gauges_options("Fern", "camp")
    shutil.rmtree(root)


def pull():
    """An alarm leaves a fit hero nothing else to do; an ordinary reading only once it has waited its time, and not in the evening."""
    from heroworld.atlas.land import SPOTS

    g = Game(
        Path(tempfile.mkdtemp()),
        Script(),
        Script(),
        speed=1,
        seed=5,
        save=False,
        gauges=dict(meter=Board(), patience_minutes=30),
    )
    g.phase = "roam"
    g.evening = lambda: False

    def at(h, p, energy=90, food=90):
        g.h[h].update(place=p, dest=None, path=[], pos=SPOTS[p][HEROES.index(h)], energy=energy, food=food)

    def opened(alarm, ago=0):
        g.reading = dict(todo=[k for k, _ in AREAS], done=[], busy=0, alarm=alarm, t=time.time() - ago)

    at("Fern", "camp")
    at("Moss", "pond")
    assert g.gauges_must("Fern") is None and "check the traffic gauge" not in g.options("Fern")
    opened(False)
    o = g.options("Fern")
    assert (
        "check the traffic gauge" in o
        and len(o) > 1
        and g.gauges_must("Moss") is None
        and "wait to be checked" in g.gauges_view("Fern")
    )  # one thing among many
    opened(True)
    assert (
        g.options("Fern") == ["check the traffic gauge"]
        and g.options("Moss") == ["go to the camp"]
        and "Check them at the camp now: errors, cache, upkeep." in g.view("Moss", g.options("Moss"))
    )
    at("Fern", "camp", energy=20)
    at("Moss", "pond", food=20)
    assert (
        g.gauges_must("Fern") is None and g.gauges_must("Moss") is None and len(g.options("Moss")) > 1
    )  # first themselves
    at("Fern", "camp")
    at("Moss", "pond")
    g.evening = lambda: True
    assert g.options("Fern") == ["check the traffic gauge"]
    g.evening = lambda: False  # an alarm also in the evening
    opened(False, ago=29 * 60)
    assert g.gauges_must("Fern") is None
    opened(False, ago=31 * 60)
    assert g.options("Fern") == ["check the traffic gauge"] and g.options("Moss") == ["go to the camp"]
    g.evening = lambda: True
    assert g.gauges_must("Fern", True) is None and len(g.options("Fern")) > 1
    g.evening = lambda: False
    g.reading["todo"] = ["cache"]
    assert g.options("Fern") == ["check the cache gauge"]
    g.reading["todo"] = []
    assert g.gauges_must("Fern") is None and g.gauges_must("Moss") is None  # nothing left: free again
    # an area that turns to "act" while an ordinary reading is open makes that reading pressing
    opened(False)
    g.meter.kw = dict(codes={200: 1418, 504: 398})
    n = g.meter.n
    g.gauges_look()
    t0 = time.time()
    while (g.meter.n == n or g.gauge_on) and time.time() - t0 < 20:
        time.sleep(0.01)
    assert g.reading["alarm"] and g.options("Moss") == ["go to the camp"]
    g.phase = "quest"
    assert "go to the camp" not in g.options("Moss") or len(g.options("Moss")) > 1
    print("  an alarm pulls both to the camp at once; an ordinary reading after half an hour")


def kept():
    """An open reading is still open after a restart, and an alarm is still an alarm; what was checked stays checked."""
    root = Path(tempfile.mkdtemp())
    make = lambda: Game(root, Script(), Script(), speed=1, seed=5, gauges=dict(meter=Board(), patience_minutes=30))
    g = make()
    keys = [k for k, _ in AREAS]
    g.gauge["areas"] = [dict(key=k, hero=HEROES[i % 2], state="fine") for i, k in enumerate(keys)]
    assert make().reading is None  # nothing was open
    g.reading = dict(todo=keys[1:], done=[dict(key=keys[0], by="Fern", state="fine")], busy=1, alarm=True, t=123.0)
    g.reading["todo"].remove(keys[1])  # one of them is in the middle of the second gauge
    g.gauges_keep()
    g2 = make()
    r = g2.reading
    assert r and r["alarm"] and r["busy"] == 0 and r["t"] == 123.0 and [d["key"] for d in r["done"]] == [keys[0]]
    assert r["todo"] == keys[1:], r["todo"]  # the one that was being checked is checked again
    assert "open" not in g2.gauge and "open" not in json.dumps(g2.gauges_desk() or {})
    g2.phase = "roam"
    g2.h["Fern"].update(energy=90, food=90)
    assert g2.gauges_pressing()  # at once, not after another half hour
    g.reading = dict(todo=[], done=[dict(key=k, by="Moss", state="fine") for k in keys], busy=0, alarm=False, t=5.0)
    g.gauges_keep()
    assert make().reading is None  # all were done: nothing left to open
    (root / "gauges.json").write_text(json.dumps(dict(g.gauge, open=dict(done="x"))))
    assert make().reading is None  # a damaged entry is left out
    g.reading = None
    g.gauges_keep()
    assert make().reading is None and json.loads((root / "gauges.json").read_text())["open"] is None
    # many savers at once: none takes another's file away (that once ended a reading without its report)
    failed = []

    def saver():
        try:
            [g.gauges_keep() for _ in range(150)]
        except Exception as e:
            failed.append(repr(e))

    ts = [threading.Thread(target=saver) for _ in range(8)]
    [x.start() for x in ts]
    [x.join() for x in ts]
    assert not failed and json.loads((root / "gauges.json").read_text())["open"] is None, failed[:2]
    # a save that cannot be written says so in the log and breaks nothing
    (root / "gauges.tmp").mkdir()
    g.gauges_keep()
    (root / "gauges.tmp").rmdir()


def page():
    js, era1, g, d = [
        dense_page(n) for n in ("art.js", "era1.js", "game.js", "desk.js")
    ]  # dense: the layout is not what is tested
    assert (
        'SIGN["checking the gauges"]=' in era1
        and "gauges" not in js
        and '"checking the gauges"(c,X,Y,f)' in era1
        and "S.gauges" in g
        and "figures" not in g
        and "A.gauges" in d
        and 'id="gauges"' in (HERE / "static/index.html").read_text()
        and 'id="g-areas"' in (HERE / "static/desk.html").read_text()
    )
    assert (
        "gauges={}" in code_file("config.py").read_text()
        and "`gauges`" in (HERE / "MANUAL.md").read_text()
        and "gauges.json" in (HERE / ".gitignore").read_text()
    )
    print("  the sign, the panel and the settings are there")


T = dict(judged=judged, trouble=trouble, play=play, pull=pull, kept=kept, page=page)
if __name__ == "__main__":
    for n in sys.argv[1:] or T:
        T[n]()
        land.restore()
        print(n, "ok", flush=True)
