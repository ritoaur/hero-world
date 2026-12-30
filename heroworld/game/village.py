"""The village's records in one look, for the Desk's part "Village": the coins and where they came from, what the merchant would
take, how the fights went and what they broke, and how far the age has come. Reading only: nothing here changes the game.

The Desk is behind its key, so the names of what was down are shown here. None of this goes to the watch page."""

import json, time

from heroworld import days
from heroworld.game import leftovers
from heroworld.game.eras import ERAS
from heroworld.game.purse import WHY, name
from heroworld.things import items

LAST = 12  # lines of the coin book and of the book of fights
HEAPS = 40  # heaps of leftovers at most
LEVELS = ("cracked", "smoking", "in rubble")


def coins(g):
    today = days.day(time.time())
    earned = {}
    for x in g.lines:
        if x["kind"] in ("open", "buy"):
            continue
        e = earned.setdefault(x["kind"], dict(why=WHY[x["kind"]], times=0, coins=0, today=0))
        n = sum(x["coins"].values())
        e["times"] += 1
        e["coins"] += n
        e["today"] += n * (days.day(x["t"]) == today)
    buys = [x for x in g.lines if x["kind"] == "buy"]
    goal = lambda w: g.goals[w] and dict(name=name(g.goals[w]), price=g.price(g.goals[w]))
    return dict(
        purses=[
            dict(
                who=w if w in g.h else "The village",
                coins=g.coins(w),
                goal=goal(w),
                owns=sum(x["who"] == w for x in buys),
            )
            for w in (*g.h, "fund")
        ],
        earned=sorted(earned.values(), key=lambda e: -e["coins"]),
        spent=-sum(sum(x["coins"].values()) for x in buys),
        bought=len(buys),
        last=[
            dict(
                t=x["t"],
                why=WHY[x["kind"]] + (f" {name(x['item'])}" if x["kind"] == "buy" else ""),
                coins=sum(x["coins"].values()),
                who=x.get("who") if x["kind"] == "buy" else None,
            )
            for x in reversed(g.lines[-LAST - 1 :])
            if x["kind"] != "open"
        ][:LAST],
    )


def merchant(g):
    at = leftovers.offered()
    every = g.leftovers(limit=False)
    sales = [x for x in g.lines if x["kind"] == "sale"]
    each, most = g.pay_of["sale"]
    shelf = g.shelf
    return dict(
        g.leftovers_state(),
        a_day=most * each,
        room=max(0, most * each - sum(sum(x["coins"].values()) for x in g.today("sale"))),
        sold=dict(times=len(sales), coins=sum(sum(x["coins"].values()) for x in sales)),
        kinds=len(every),
        heaps=[
            dict(
                thing=k,
                n=n,
                each=w,
                what=f"{leftovers.rarity(k, at)}, {leftovers.sort(k)}" if where == "shelf" else items.kind(k),
                where=where,
            )
            for k, n, w, where in every[:HEAPS]
        ],
        held=dict(
            trophies=sum(n for k, n in shelf.items() if k.endswith(" trophy")),
            marked=sum(n for k, n in shelf.items() if k in leftovers.HELD),
            pairs=sum(
                min(n, leftovers.KEEP_EACH)
                for k, n in shelf.items()
                if not k.endswith(" trophy") and k not in leftovers.HELD
            ),
        ),
    )


def fights(g):
    try:
        rows = [json.loads(line) for line in (g.root / "sieges.jsonl").read_text().splitlines() if line.strip()]
    except (OSError, ValueError):
        rows = []
    rows = [r for r in rows if isinstance(r, dict) and isinstance(r.get("t"), (int, float))]
    kinds = {b["n"]: b["kind"] for b in g.built}
    return dict(
        beaten=g.slain,
        real=len(rows),
        won=sum(r.get("end") == "won" for r in rows),
        on=bool(g.foe and not g.foe["over"]),
        book=[
            dict(
                t=r["t"],
                took=max(0, round(r["t"] - r.get("began", r["t"]))),
                ward=str(r.get("ward", "")),
                kind=str(r.get("kind", "")),
                end=str(r.get("end", "")),
                tries=r.get("tries", 0),
            )
            for r in reversed(rows[-LAST:])
        ],
        broken=sorted(
            (
                dict(
                    kind=kinds.get(int(n), "building"),
                    level=LEVELS[max(1, min(3, e["level"])) - 1],
                    free=bool(e.get("free")),
                    by=e.get("ward", {}).get("key", ""),
                )
                for n, e in g.wreck.items()
            ),
            key=lambda b: b["kind"],
        ),
        rebuilt=sum(d["id"].startswith("rebuilt-") for d in g.deeds),
    )


def age(g):
    s = g.era_state()
    if not s:
        return None
    today = days.day(time.time())
    by = {}
    for d in g.deeds:
        if d["era"] == s["n"]:
            b = by.setdefault(d["kind"], dict(kind=d["kind"], times=0, points=0))
            b["times"] += 1
            b["points"] += d["points"]
    return dict(
        {k: s[k] for k in ("n", "name", "deeds", "need", "areas", "of", "stand", "builds", "stones", "parts", "great")},
        place=s["place"],
        skills=s["skills"],
        ended=s["ended"],
        feast=s["feast"],
        began=g.era["t"],
        today=sum(d["points"] for d in g.deeds if d["era"] == s["n"] and days.day(d["t"]) == today),
        by=sorted(by.values(), key=lambda b: -b["points"]),
        past=[dict(n=q["n"], name=ERAS[q["n"]]["name"], place=q["place"], began=q["t"]) for q in g.past],
    )


def village(g):
    with g.cond:
        return dict(coins=coins(g), merchant=merchant(g), fights=fights(g), age=age(g), end=g.doom_desk())
