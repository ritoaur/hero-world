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


def world(n=4):
    """Wards with stand-in services, and n pages that fail when their name is in `bad`."""
    w, h, d, t, root = make()
    f = root / "sites.md"
    f.write_text(text(n))
    bad = {}
    net = [True]
    s = Sites(
        f,
        w,
        check=lambda r: ([bad[r["name"]]], ["500"]) if r["name"] in bad else ([], ["200", "0.10s"]),
        online=lambda: net[0],
        clock=lambda: t[0],
        pause=lambda x: None,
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
    assert len(mine) == 1 and all(r["server_ip"] for r in mine)
    w, h, d, s, bad, net, f = world()
    go(s, 1)
    assert len(s.rules) == 4
    for wrong in (
        "",
        text(2).replace("expect: 200", "expect: fine"),
        text(2).replace("https://page1", "http://page1"),
        text(2) + "## page0.example\nurl: https://a.b/\nexpect: 200\n",
        text(2).replace("cert_days: 14", ""),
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


T = dict(alarms=alarms, server=server, ours=ours, rules=rules, fight=fight)
if __name__ == "__main__":
    for n in sys.argv[1:] or T:
        T[n]()
        print(n, "ok")
