"""The ledger: the page of what was finished, from books made up here; nothing is sent anywhere.   python3 tests/test_ledger.py [group ...]"""

from root import ROOT  # first: the way to the game's code
import json, sys, tempfile
from pathlib import Path
from heroworld.outside import ledger
from heroworld.outside.ledger import Ledger, entries, page

DAY = 1798070400  # 2026-12-24 00:00 UTC
ERAS = {1: "Prehistory", 2: "Ancient"}


def books(root, sieges=True):
    """A folder with the game's books as the game writes them."""
    w = lambda name, rows: (root / name).write_text("".join(json.dumps(r) + "\n" for r in rows))
    deed = lambda id, t, era=1: dict(id=id, kind=id.split(":")[0], points=1, era=era, t=DAY + t)
    w(
        "deeds.jsonl",
        [
            deed("small:invent-47", 100),
            deed("small:improve-47-2", 200),
            deed("small:house-Saltbell boathouse", 300),
            deed("desk:scroll-md-secretplans-ce2e41aa", 400),
            deed("desk:quest-open-list-20261223:2026-12-24", 450),
            deed("news:2026-12-24-2", 500),
            deed("build:1:signal rock", 600),
            deed("gauges:2026-12-24", 700),
            deed("small:tidy-1798158193", 800),
            deed("great:1:stone circle", 900),
            deed("boss:front-proxy:2026-12-24", 950),
            deed("build:2:<script>alert(1)</script>", 86400 + 50, 2),
            deed("small:invent-999", 86400 + 60, 2),
            deed("odd:thing", 86400 + 70, 2),
        ],
    )
    coin = lambda kind, id, t, **k: dict(id=id, kind=kind, t=DAY + t, coins={"Fern": 1}, **k)
    w(
        "coins.jsonl",
        [
            coin("open", "open", 0),
            coin("sweep", "sweep:2026-12-23", 10),
            coin("sale", "sale:1798061693.6", 20),
            coin("invent", "invent:47", 101),
            coin("invent", "invent:48", 150),
            coin("news", "news:2026-12-24-2", 501),
            coin("news", "news:2026-12-24-3", 560),
            coin("buy", "buy:Fern:trim:silver", 570, item="trim:silver", who="Fern"),
            coin("escape", "escape:chat:2026-12-24", 580),
        ],
    )
    w(
        "made.jsonl",
        [
            dict(n=47, kind="invention", form="lamp", of="crystal", word="Dusk", by="Fern"),
            dict(n=48, kind="invention", form="kite", of="reed", word="<b>Sky</b>", by="Moss"),
        ],
    )
    if sieges:
        w(
            "sieges.jsonl",
            [
                dict(t=DAY + 86400 + 500, began=DAY + 86400 + 80, ward="chat", kind="unit", end="won", tries=1),
                dict(t=DAY + 86400 + 900, began=DAY + 86400 + 800, ward="pages", kind="unit", end="won", tries=0),
                dict(
                    t=DAY + 86400 + 1500,
                    began=DAY + 86400 + 1000,
                    ward="ledger.example",
                    kind="site",
                    end="won",
                    tries=3,
                ),
                dict(
                    t=DAY + 86400 + 2000,
                    began=DAY + 86400 + 1900,
                    ward="shop.example",
                    kind="site",
                    end="retreated",
                    tries=3,
                ),
            ],
        )
    (root / "deeds.jsonl").open("a").write("not json\n")
    return root


def told():
    """Every finished thing once, with a name only where the game made it up; nothing private gets out."""
    root = books(Path(tempfile.mkdtemp()))
    found = entries(root, ERAS, "ledger.example")
    texts = [x["text"] for x in found]
    assert found == sorted(found, key=lambda x: x["t"]) and len(texts) == len(set(zip(texts, (x["t"] for x in found))))
    for want in (
        "Invented a crystal lamp, named Dusk",
        "Improved the crystal lamp, named Dusk",
        "Invented a reed kite, named bSkyb",
        "Invented a thing",
        "Built the Saltbell boathouse",
        "Built the signal rock",
        "Finished the great work: the stone circle",
        "Read the gauges",
        "Tidied the land",
        "Swept up the leftovers",
        "Beat an outage",
        "Beat an outage at the first try, 7 minutes after the alarm",
        "Mended this very page after it broke at the third try, 8 minutes after the alarm",
    ):
        assert want in texts, (want, texts)
    assert texts.count("Made a news reel") == 2 and texts.count("Finished a piece of work from the Desk") == 2
    assert texts.count("Invented a crystal lamp, named Dusk") == 1  # in the coin book and among the deeds: one entry
    assert sum(x["kind"] == "Outage" for x in found) == 3  # the old one from the deeds, and the two that a repair won
    assert [x.get("era") for x in found if x["text"].startswith("Built the signal")] == ["Prehistory"]
    whole = json.dumps(found) + page(found, "https://example.org/code")
    for secret in (
        "secretplans",
        "open-list",
        "front-proxy",
        "chat",
        "shop.example",
        "ledger.example",
        "trim",
        "sale",
        "odd",
        "<script>",
        "<b>Sky",
    ):
        assert secret not in whole, secret
    assert "scriptalert1script" in whole  # a name is letters, digits, spaces, ' and - only
    # without the book of sieges the deeds tell of outages, as they did before
    old = entries(books(Path(tempfile.mkdtemp()), sieges=False), ERAS)
    assert [x["text"] for x in old if x["kind"] == "Outage"] == ["Beat an outage"]
    assert entries(Path(tempfile.mkdtemp())) == []


def shown():
    """The page: one file without scripts, the newest day first, and the words a check can look for."""
    found = entries(books(Path(tempfile.mkdtemp())), ERAS, "ledger.example")
    p = page(found, "https://example.org/code?a=1&b=2")
    assert p.startswith("<!doctype html>") and ledger.MARK in p and "<script" not in p and "http://" not in p
    assert p.index("<h2>2026-12-25</h2>") < p.index("<h2>2026-12-24</h2>") and "(Prehistory)" in p and "(Ancient)" in p
    assert f"<b>{len(found)}</b> finished since 2026-12-24" in p and "<b>3</b> Outage" in p
    assert 'href="https://example.org/code?a=1&amp;b=2"' in p
    empty = page([])
    assert ledger.MARK in empty and "Nothing is written down yet" in empty and "<a " not in empty
    many = [dict(t=DAY + i, kind="Tidying", text="Tidied the land") for i in range(ledger.SHOWN + 5)]
    p = page(many)
    assert p.count("<li>") == ledger.SHOWN and f"the newest {ledger.SHOWN}" in p and f"<b>{len(many)}</b>" in p


def sent():
    """What is copied where: the two files and nothing else, `good` always, `www` only while the page shows the ledger."""
    root = books(Path(tempfile.mkdtemp()))
    calls, up = [], [True]
    run = lambda argv, limit=90: (calls.append(argv), (True, ""))[1]
    l = Ledger(
        root,
        ERAS,
        to="me@far.example:site",
        url="https://ledger.example/",
        run=run,
        shows=lambda u: up[0],
        every_minutes=5,
    )
    assert l.write() and not l.write()  # written once, and again only when the books changed
    assert sorted(f.name for f in (root / "ledger").iterdir()) == ["index.html", "ledger.json"]
    assert json.loads((root / "ledger/ledger.json").read_text()) == entries(root, ERAS, "ledger.example")
    assert "Mended this very page" in (root / "ledger/index.html").read_text()
    with (root / "sieges.jsonl").open("a") as f:
        f.write(
            json.dumps(
                dict(t=DAY + 3 * 86400, began=DAY + 3 * 86400 - 60, ward="chat", kind="unit", end="won", tries=2)
            )
            + "\n"
        )
    l.round()
    assert "at the second try, 1 minute after" in (root / "ledger/index.html").read_text()
    assert [c[-1] for c in calls] == ["me@far.example:site/good/", "me@far.example:site/www/"]
    for c in calls:
        assert (
            c[0] == "rsync"
            and "--delete" not in " ".join(c)
            and [Path(x).name for x in c[-3:-1]] == ["index.html", "ledger.json"]
        )
    up[0] = False  # the page is broken: `www` is left as it is, for the heroes to mend
    calls.clear()
    l.round()
    assert [c[-1] for c in calls] == ["me@far.example:site/good/"] and "www left alone" in l.said
    # no address: the files are written here and nothing is sent
    calls.clear()
    Ledger(root, ERAS, run=run).round()
    assert not calls
    # a failing copy is told and stops nothing
    l = Ledger(
        root, ERAS, to="me@far.example:site", run=lambda a, limit=90: (False, "ssh: no route"), shows=lambda u: True
    )
    l.round()
    assert "good not sent: ssh: no route" in l.said
    for wrong in ("-e sh:x", "far.example", "me@far.example:site; rm x", "me@far.example:-x y"):
        try:
            Ledger(root, to=wrong)
        except SystemExit as e:
            assert "ledger" in str(e)
        else:
            raise AssertionError(wrong)
    for wrong in ("http://ledger.example/", "https://ledger.example/?x=1", "file:///etc/passwd"):
        try:
            Ledger(root, url=wrong)
        except SystemExit:
            pass
        else:
            raise AssertionError(wrong)


T = dict(told=told, shown=shown, sent=sent)
if __name__ == "__main__":
    for n in sys.argv[1:] or T:
        T[n]()
        print(n, "ok")
