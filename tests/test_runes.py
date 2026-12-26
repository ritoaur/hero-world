"""The runes on made things. No model.   python3 tests/test_runes.py [words game]"""

import root  # first: the way to the game's code
import json, sys, tempfile
from pathlib import Path
from heroworld.atlas import startmap  # first: the tests do not depend on how far the world has grown
from heroworld.things import items
from heroworld.atlas import land
from heroworld.things import relics, runes
from heroworld.atlas.land import SPOTS
from heroworld.game.world import Game, Script, HEROES

F, M = HEROES


def words():
    """43 words, each thing always the same one, every word reachable, and an improved invention keeps its rune."""
    W = runes.WORDS
    assert len(W) == 43 and len(set(W)) == 43 and all(w.isalpha() and w.isupper() for w in W)
    assert "DEATH" in W and "GOLD" in W  # the two words of one place on the tablet
    at = [p for p, _ in runes.RUNES]
    assert at == sorted(at) and len(set(at)) == 42
    seen = {}
    for n in range(1, 3001):
        x = relics.make(7, n, relics.KINDS[n % 20], (0, 0), HEROES[n % 2], 0)
        w = runes.rune(x)
        assert w in W and w == runes.rune(json.loads(json.dumps(x)))
        seen[w] = seen.get(w, 0) + 1
    assert set(seen) == set(W) and max(seen.values()) < 4 * min(seen.values()), seen  # none left out, none favoured
    assert runes.rune(relics.make(7, 5, "bow", (0, 0), F, 0)) == runes.rune(relics.make(7, 5, "bow", (0, 0), F, 99))
    assert (
        len({runes.rune(relics.make(s, 5, "bow", (0, 0), F, 0)) for s in range(60)}) > 15
    )  # another world, other runes
    L = relics.INVENTIONS
    x = dict(
        n=4, kind="invention", form=L["form"][0], of="wood", word=L["word"][0], need=L["need"][0], adds=[], parent=0,
        at="camp", cell=[3, 3], area=[0, 0], by=M, t=0,
    )  # fmt: skip
    a = relics.invent(7, x)
    b = relics.invent(7, dict(a, adds=[[1, L["add"][0]], [2, L["add"][1]]]))
    assert a["c235"] != b["c235"] and runes.rune(a) == runes.rune(b)
    assert runes.rune({}) is None and runes.rune(dict(c235=["zz"])) is None
    assert runes.shard(7, 1) == runes.shard(7, 1) and len({runes.shard(7, n) for n in range(400)}) == 43
    assert runes.name(dict(kind="bridge", name="Reed bridge")) == "the Reed bridge"
    assert runes.name(dict(kind="Fern's cottage")) == "Fern's cottage"
    assert runes.name(a) == f"the {L['word'][0]} {L['form'][0]}"


def game():
    """Whoever made a thing finds its rune after the turn, once; the page gets the same word; a shard bears one."""
    g = Game(Path(tempfile.mkdtemp()), Script(), Script(), speed=1, seed=3, save=False)
    g.phase = "roam"
    g.nap = lambda s: None
    g.did = lambda *a: None
    told = lambda: [f["text"] for f in g.feed if "rune" in f["text"]]
    g.raise_it(F, "workbench", (0, 0))
    b = g.built[-1]
    assert not told() and g.fresh == [b]
    g.runes_told()
    w = runes.rune(b)
    assert told() == [f"found the rune {w} on the workbench"] and g.feed[-1]["who"] == F and not g.fresh
    assert f"{F} found the rune {w} on the workbench" in g.events  # both of them read it
    g.runes_told()
    assert len(told()) == 1  # once
    assert next(x for x in g.state()["village"]["built"] if x["n"] == b["n"])["rune"] == w
    g.fresh.append(g.new_thing("room", (0, 0), M, name="study", level=2))
    g.runes_told()
    assert len(told()) == 1 and not g.fresh  # nothing is said about a room
    t = g.new_thing("stone axe", (0, 0), M)
    g.runes_told()
    assert told()[-1] == f"found the rune {runes.rune(t)} on the stone axe" and g.feed[-1]["who"] == M
    L = relics.INVENTIONS
    x = relics.invent(
        land.ATLAS["seed"],
        dict(
            n=90,
            kind="invention",
            form=L["form"][0],
            of="wood",
            word=L["word"][0],
            need=L["need"][0],
            adds=[],
            parent=0,
            at="pond",
            cell=[5, 5],
            area=[0, 0],
            by=F,
            t=0,
        ),  # fmt: skip
    )
    g.inventions.append(x)
    assert f"It bears the rune {runes.rune(x)}." in g.invent_view("pond") and "rune" not in g.invent_view("camp")
    assert g.invented()[-1]["rune"] == runes.rune(x)
    me = g.h[F]
    me.update(place="pond", dest=None, path=[], pos=SPOTS["pond"][0])
    had = g.things.count("rune shard", items.SHELF)
    g.finds["pond"] = "rune shard"
    g.shown.add("pond")
    g.perform(F, "pick up the rune shard")
    want = runes.shard(land.ATLAS["seed"], had + 1)
    assert g.feed[-1]["text"] == f"picked up the rune shard for the camp shelf: it bears the rune {want}", g.feed[-1]
    g.finds["pond"] = "crow feather"
    g.shown.add("pond")
    g.perform(F, "pick up the crow feather")
    assert g.feed[-1]["text"] == "picked up the crow feather for the camp shelf"
    assert not any(w in json.dumps(g.options(F)) for w in ("rune", "Rune"))  # a rune asks nothing of them


T = dict(words=words, game=game)
if __name__ == "__main__":
    for n in sys.argv[1:] or T:
        T[n]()
        land.restore()
        print(n, "ok", flush=True)
