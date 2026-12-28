"""The watch over pages on other servers, against stand-ins: no page is asked for.   python3 tests/test_sites.py [group ...]"""

from root import ROOT  # first: the way to the game's code
import contextlib, io, json, sys, threading, time
from pathlib import Path
from heroworld.outside import sites, wards
from heroworld.outside.sites import Sites, rules_in
from test_boss import House, make, report, rounds, scout
from heroworld.atlas import startmap
from heroworld.game.world import Game, Script, HEROES

HERE = ROOT
DEF = "## defaults\nevery_minutes: 5\nfails_before_alarm: 3\nmax_seconds: 3\ncert_days: 14\nserver: {}\n"


def text(n, server="harbor"):
    return DEF.format(server) + "".join(
        f"## page{i}.example\nurl: https://page{i}.example/\nexpect: 200\n" for i in range(n)
    )


def world(n=4, gate=None, more=""):
    """Wards with stand-in services, and n pages that fail when their name is in `bad`."""
    w, h, d, t, root = make()
    f = root / "sites.md"
    f.write_text(text(n) + more)
    bad = {}
    net = [True]
    s = Sites(
        f,
        w,
        check=lambda r: ([bad[r["name"]]], ["500"]) if r["name"] in bad else ([], ["200", "0.10s"]),
        online=lambda: net[0],
        clock=lambda: t[0],
        pause=lambda x: None,
        gate=gate,
    )
    return w, h, d, s, bad, net, f


def go(s, n=3):
    for _ in range(n):
        s.round()


def end(w):
    scout(w)
    e = w.siege["end"]
    w.leave(w.siege)
    return e


def alarms():
    w, h, d, s, bad, net, f = world()
    o = io.StringIO()
    with contextlib.redirect_stdout(o):
        go(s, 5)
    assert (
        not w.siege and o.getvalue() == "sites: 4 of 4 pages pass\n"
    )  # one line shows the watch is alive, not one a round
    bad["page1.example"] = "status 500, expected 200"
    go(s, 2)
    assert not w.siege
    bad.clear()
    go(s, 1)
    bad["page1.example"] = "status 500, expected 200"
    go(s, 2)
    assert not w.siege
    n = len(h.cmds)
    go(s, 1)
    x = w.siege
    assert (
        x["boss"] == sites.PAGE
        and x["ward"]["key"] == "page1.example"
        and w.todo() == list(wards.SCOUT)
        and not w.step("repair", "Fern")
    )
    scout(w)
    assert (
        x["end"] == "retreated"
        and "nothing is touched" in x["why"]
        and w.sent == ["page1.example"]
        and len(h.cmds) == n
    )  # not one command was given
    r = report(d)
    assert (
        r["private"] == 1
        and "status 500, expected 200" in r["result"]
        and "page1.example failed its check" in r["title"]
    )
    d.overview()
    assert "page1" not in json.dumps(d.public)
    w.leave(x)
    go(s, 9)
    assert not w.siege  # told once, not again and again
    bad.clear()
    go(s, 1)
    bad["page1.example"] = "slow"
    go(s, 3)
    assert w.siege
    bad.clear()
    go(s, 1)
    scout(w)
    assert w.siege["end"] == "won" and "by itself" in w.siege["why"]


def server():
    w, h, d, s, bad, net, f = world()
    bad.update({f"page{i}.example": "no answer" for i in range(4)})
    go(s, 3)
    x = w.siege
    assert x["boss"] == sites.SERVER and x["big"] and x["ward"]["key"] == "server harbor" and not w.waiting
    assert end(w) == "retreated"
    go(s, 6)
    assert not w.siege and w.sent == ["server harbor"]
    del bad["page0.example"]
    go(s, 1)
    bad["page0.example"] = "no answer"
    go(s, 2)
    assert not w.siege
    go(s, 1)
    assert w.siege["ward"]["key"] == "server harbor"  # one good answer in between is no new alarm at once
    # some that begin to fail together are one boss, and one that joins later is told too
    w, h, d, s, bad, net, f = world()
    bad.update({"page1.example": "certificate has 13 days left", "page2.example": "certificate has 13 days left"})
    go(s)
    assert w.siege["ward"]["pages"] == ["page1.example", "page2.example"] and not w.waiting
    end(w)
    bad["page3.example"] = "slow"
    go(s)
    assert w.siege["ward"]["key"] == "page3.example" and not w.waiting
    # each server for itself
    w, h, d, s, bad, net, f = world(2)
    f.write_text(
        text(2)
        + "## other\nurl: https://other.example/\nexpect: 200\nserver: moon\n## other2\nurl: https://other2.example/\nexpect: 200\nserver: moon\n"
    )
    bad.update({"other": "x", "other2": "x"})
    go(s)
    assert w.siege["ward"]["key"] == "server moon"


def ours():
    """This machine's own trouble is never blamed on a page, and never has to wait for one."""
    w, h, d, s, bad, net, f = world()
    net[0] = False
    bad.update({f"page{i}.example": "no public address" for i in range(4)})
    go(s, 9)
    assert not w.siege and not s.seen
    net[0] = True
    go(s, 2)
    assert not w.siege
    go(s, 1)
    assert w.siege
    x = w.siege
    w.mass = False
    h.st["pihole"] = "deaf"
    rounds(w)
    assert w.siege is x and not w.mass and w.pressed()
    [w.bell() for _ in range(4)]
    assert x["end"]  # the bell hurries at once
    w.leave(x)
    assert w.siege["ward"]["key"] == "pihole"
    w.leave(x)
    assert w.siege["ward"]["key"] == "pihole"  # letting go of the old one twice does not drop the new one
    scout(w)
    w.step("repair", "Moss")
    w.check()
    assert w.siege["end"] == "won" and len(h.restarts()) == 1
    w, h, d, s, bad, net, f = world()
    h.st["pihole"] = "deaf"
    rounds(w)
    bad["page1.example"] = "x"
    go(s)
    h.st["gitlab"] = "loop"
    rounds(w)
    assert [q["ward"]["key"] for q in w.waiting] == ["page1.example", "gitlab"]
    w.leave(w.siege)
    assert w.siege["ward"]["key"] == "gitlab"
    w.leave(w.siege)
    assert w.siege["ward"]["key"] == "page1.example"
    w.leave(w.siege)
    assert not w.siege
    w, h, d, s, bad, net, f = world()
    s.check = lambda r: 1 / 0
    go(s, 5)
    assert not w.siege  # a check that breaks is no verdict


def rules():
    """The owner's own file is understood; a mistake in it leaves the last good rules standing."""
    mine = rules_in((HERE / "sites.example.md").read_text())
    assert len(mine) == 2 and all(r["server_ip"] for r in mine) and mine[1]["mend"] == "shop" and "mend" not in mine[0]
    w, h, d, s, bad, net, f = world()
    go(s, 1)
    assert len(s.rules) == 4
    for wrong in (
        "",
        text(2).replace("expect: 200", "expect: fine"),
        text(2).replace("https://page1", "http://page1"),
        text(2) + "## page0.example\nurl: https://a.b/\nexpect: 200\n",
        text(2).replace("cert_days: 14", ""),
        text(2) + "mend: Shop one\n",
        text(2) + "mends_a_day: many\n",
    ):
        f.write_text(wrong)
        s.mtime = None
        go(s, 1)
        assert len(s.rules) == 4, wrong
    bad["page3.example"] = "x"
    go(s)
    assert "page3.example" in s.held
    f.write_text(text(2))
    s.mtime = None
    go(s, 1)
    assert len(s.rules) == 2 and set(s.seen) == {"page0.example", "page1.example"} and not s.held


def fight():
    """The heroes come, scout it from four sides, and it slips away; the open page never learns which page it was."""
    w, h, d, s, bad, net, f = world()
    g = Game(f.parent, Script(), Script(), speed=200, seed=4, roam_minutes=1e9, desk=d, wards=w)
    ts = [threading.Thread(target=g.hero_loop, args=(n,), daemon=True) for n in HEROES] + [
        threading.Thread(target=g.direct, daemon=True)
    ]
    [x.start() for x in ts]
    time.sleep(0.3)
    bad.update({f"page{i}.example": "no answer" for i in range(4)})
    go(s)
    x = w.siege
    names = set()
    t0 = time.time()
    while time.time() - t0 < 25 and not (x["end"] and g.foe is None):
        q = json.dumps(g.state())
        assert not any(b in q for b in (".example", "harbor", "http"))
        b = g.state()["boss"]
        b and names.add(b["name"])
        time.sleep(0.01)
    g.stop = True
    g.touch()
    time.sleep(0.2)
    assert x["end"] == "retreated" and names == {sites.SERVER} and w.siege is None and not g.slain
    assert any(n + ": looked" in str(x["steps"]) for n in HEROES), x["steps"]
    assert not h.restarts()


class Far:
    """Stands in for the gate on another server: every call, and which word really mends the page."""

    def __init__(self, bad, cure="restore", deaf=False):
        self.bad, self.cure, self.deaf, self.calls = bad, cure, deaf, []

    def __call__(self, who, word, part):
        self.calls.append((who, word, part))
        if self.deaf:
            return False, "The gate did not answer (TimeoutExpired)."
        if word == self.cure:
            self.bad.clear()
        return True, {"check": "shop runs, but its page is not the right one", "logs": "GET / 403 token=abc123"}.get(
            word, f"did {word}"
        )


class Brain:
    def __init__(self, say):
        self.say, self.asked = say, []

    def pick_mend(self, found, ways):
        self.asked.append((found, dict(ways)))
        return self.say


MEND = "## shop.example\nurl: https://shop.example/\nexpect: 200\nmend: shop\nmends_a_day: 4\n"


def broken(gate, brain=None, n=2):
    """A world whose page shop.example has just failed often enough for its boss to rise."""
    w, h, d, s, bad, net, f = world(n, gate, MEND)
    if gate:
        gate.bad = bad
    w.brain = brain
    go(s, 1)
    bad["shop.example"] = "status 403, expected 200"
    go(s)
    assert w.siege and w.siege["ward"]["key"] == "shop.example" and w.siege["boss"] == sites.PAGE
    return w, h, d, s, bad


def mend():
    """A page whose rule says `mend` is mended through the gate, with its fixed words only; everything else stays looked at."""
    # without a gate the rule changes nothing
    w, h, d, s, bad = broken(None)
    scout(w)
    assert w.siege["end"] == "retreated" and "nothing is touched" in w.siege["why"]
    # with one: two looks ask it with words that only read, then one word after the other until the page passes
    far = Far({})
    w, h, d, s, bad = broken(far)
    x = w.siege
    scout(w)
    assert [c[1:] for c in far.calls] == [("check", "shop"), ("logs", "shop")] and x["stage"] == "repair", far.calls
    assert "Its own server says: shop runs" in x["found"]["status"] and "From its log" in x["found"]["logs"]
    assert (
        "abc123" not in x["found"]["logs"] and "token=[hidden]" in x["found"]["logs"]
    )  # a secret in a log is hidden here too
    for word in ("start", "restart"):
        assert w.step("repair", "Moss") and x["stage"] == "check" and far.calls[-1] == ("Moss", word, "shop")
        w.check()
        assert x["stage"] == "repair" and not x["end"], x
    assert w.step("repair", "Fern") and far.calls[-1] == ("Fern", "restore", "shop")
    w.check()
    assert x["end"] == "won" and x["why"].startswith("Mended") and x["tries"] == 3 and not s.seen["shop.example"]["bad"]
    assert "asked its server to restore it" in str(x["steps"]) and not h.restarts()
    row = json.loads((w.root / "sieges.jsonl").read_text().splitlines()[-1])
    assert row["end"] == "won" and row["tries"] == 3 and row["ward"] == "shop.example" and row["kind"] == "site"
    assert len((w.root / "repairs.jsonl").read_text().splitlines()) == 3
    body = report(d)["result"]
    assert "Repaired: Mended" in body and "asked its server to restart it" in body and "From its log" in body
    w.leave(x)
    # the model picks the word: only one that is on offer counts, and its pick is tried first
    brain = Brain("restore")
    far = Far({})
    w, h, d, s, bad = broken(far, brain)
    scout(w)
    assert w.step("repair", "Fern") and far.calls[-1] == ("Fern", "restore", "shop")
    assert list(brain.asked[0][1]) == ["start", "restart", "restore"] and "403" in brain.asked[0][0]
    w.check()
    assert w.siege["end"] == "won" and w.siege["tries"] == 1
    w.leave(w.siege)
    brain = Brain("rm -rf /")
    far = Far({})
    w, h, d, s, bad = broken(far, brain)
    scout(w)
    assert w.step("repair", "Fern") and far.calls[-1] == ("Fern", "start", "shop")
    w.check()
    assert w.step("repair", "Fern") and list(brain.asked[1][1]) == ["restart", "restore"]
    w.leave(w.siege)
    # nothing helps: each word once, then word is sent to you
    far = Far({}, cure="none")
    w, h, d, s, bad = broken(far)
    scout(w)
    for _ in range(3):
        assert w.step("repair", "Fern")
        w.check()
    x = w.siege
    assert x["end"] == "retreated" and "Every way of mending it was tried" in x["why"] and w.sent == ["shop.example"]
    assert [c[1] for c in far.calls[2:]] == ["start", "restart", "restore"] and not w.step("repair", "Fern")
    w.leave(x)
    # it stays held until it passes once, and the day's tries are counted: 3 are used, the rule allows 4
    go(s)
    assert not w.siege
    bad.clear()
    go(s, 1)
    bad["shop.example"] = "status 500, expected 200"
    go(s)
    scout(w)
    assert w.step("repair", "Fern")
    w.check()
    x = w.siege
    assert x["end"] == "retreated" and "already mended 4 times" in x["why"], x["why"]
    w.leave(x)
    # a gate that does not answer is told as it is and stops nothing
    far = Far({}, deaf=True)
    w, h, d, s, bad = broken(far)
    scout(w)
    assert "The gate did not answer" in w.siege["found"]["status"] and w.siege["stage"] == "repair"
    assert w.step("repair", "the village bell") and far.calls[-1][0] == "the village bell"
    w.leave(w.siege)
    # it came back by itself: nothing is asked of the gate but the two looks
    far = Far({})
    w, h, d, s, bad = broken(far)
    for k in w.todo()[:3]:
        w.step(k, "Fern")
    bad.clear()
    go(s, 1)
    w.step(w.todo()[0], "Fern")
    assert w.siege["end"] == "won" and "by itself" in w.siege["why"] and {c[1] for c in far.calls} <= {"check", "logs"}
    # a whole server down is only looked at, also when one of its pages may be mended
    far = Far({})
    w, h, d, s, bad, net, f = world(2, far, MEND)
    go(s, 1)
    bad.update({n: "no answer" for n in ("page0.example", "page1.example", "shop.example")})
    go(s)
    assert w.siege["boss"] == sites.SERVER
    scout(w)
    assert w.siege["end"] == "retreated" and "nothing is touched" in w.siege["why"] and not far.calls


def gate():
    """The command behind the gate: the hero's own, two words more, one line of JSON back; anything else is no answer."""
    import sys as _sys

    say = lambda out: [_sys.executable, "-c", f"import sys; print('noise'); print({out!r}); sys.stdout.flush()"]
    g = sites.Gate({"Fern": say('{"ok": true, "say": ["a", "b"]}'), "Moss": say('{"ok": false, "say": "no"}')})
    assert g("Fern", "check", "shop") == (True, "a\nb") and g("Moss", "check", "shop") == (False, "no")
    assert g("the village bell", "check", "shop") == (True, "a\nb")  # the first hero's command
    echo = sites.Gate(
        {"Fern": [_sys.executable, "-c", "import sys, json; print(json.dumps(dict(ok=True, say=sys.argv[1:])))"]}
    )
    assert echo("Fern", "restore", "shop") == (True, "restore\nshop")
    for out in ("not json", '{"ok": "yes", "say": "x"}', '{"say": "x"}', ""):
        r = sites.Gate({"Fern": say(out)})("Fern", "check", "shop")
        assert r[0] is False, (out, r)
    assert sites.Gate({"Fern": ["/nonexistent/program"]})("Fern", "check", "shop")[0] is False


def down():
    """Long after a fight the game asks whether a page still fails: yes, no, or not looked at yet."""
    w, h, d, s, bad, net, f = world()
    s.load()
    assert s.down(["page1.example"]) is None and w.down("page1.example", "site", ["page1.example"]) is None
    assert s.down(["gone.example"]) is False  # no longer watched: nothing to wait for
    bad["page1.example"] = "status 500"
    go(s, 1)
    assert s.down(["page1.example"]) is True and s.down(["page0.example", "page1.example"]) is True
    assert w.ailing(60) and len(s.ailing()) == 1
    w.pause(100)  # the clock goes on: long trouble no longer counts as fresh
    go(s, 1)
    assert not w.ailing(60) and w.ailing(1000)
    assert s.down(["page0.example"]) is False
    del bad["page1.example"]
    go(s, 1)
    assert w.down("page1.example", "site", ["page1.example"]) is False and not w.ailing(1000) and not s.ailing()


T = dict(alarms=alarms, server=server, ours=ours, rules=rules, fight=fight, mend=mend, gate=gate, down=down)
if __name__ == "__main__":
    for n in sys.argv[1:] or T:
        T[n]()
        print(n, "ok")
