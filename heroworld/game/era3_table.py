"""The third era as the engine reads it: goes into eras.py (ERAS[3], GOODS, MAKING). First numbers, to be weighed once the heroes have played it.
It is the era of wood and iron. Its parchment is made of hides, a skill of the first era: what was learnt in an older settlement is still made there."""

ERA3 = dict(
    name="the Middle Ages",
    deeds=100,
    areas=8,
    stand=2,
    learn={
        "beams": (
            "framing with beams",
            dict(wood=4),
            ("squaring the trunk", "cutting the joint", "driving in the peg"),
            "they can make beams there now",
        ),
        "ironwork": (
            "forging iron",
            dict(ore=1, wood=2),
            ("working the bellows", "hammering the glowing iron", "cooling it in the trough"),
            "they can make ironwork there now",
        ),
        "copying": (
            "copying books",
            dict(hides=1, herbs=1),
            ("smoothing the parchment", "mixing the ink", "copying a page by candlelight"),
            "they can keep what they learn in books now",
        ),
        "mill work": (
            "building a water wheel",
            dict(wood=3, stone=2),
            ("laying out the wheel", "fitting the paddles", "letting in the water"),
            "water will work for them now",
        ),
    },
    build={
        "timber house": ({"beams": 8, "reeds": 6, "clay": 4}, "beams", (4, 3), "to sleep under a thatched roof"),
        "smithy": (
            {"stone": 10, "beams": 4, "ironwork": 2},
            "ironwork",
            (4, 3),
            "so beams and ironwork come out better",
        ),
        "scriptorium": (
            {"stone": 12, "beams": 4, "hides": 4},
            "copying",
            (4, 3),
            "to write down in books what they find out for the Desk",
        ),
        "bell tower": (
            {"beams": 8, "stone": 6, "ironwork": 3},
            "ironwork",
            (4, 3),
            "to ring out the news and call it through the streets",
        ),
    },
    great=("towered bridge", 12, {"stone": 6, "beams": 1, "ironwork": 1}, (8, 5)),
    #      which building serves what, and their words for what is done there
    bed="timber house",
    bench="smithy",
    study="scriptorium",
    news="bell tower",
    say=dict(
        part="raise a part of the {name}",
        part_no="wanted to raise a part of the towered bridge, but it was not the moment for it",
        part_began="began to raise part {i} of {n} of the {name}",
        part_done="set part {i} of {n} of the {name}",
        part_last="set the last part: the wheel turns under the {name}!",
        raising=(
            "driving the piles",
            "hauling the stone on the crane",
            "setting it on the pier",
            "pinning it with iron",
            "striking the scaffold",
        ),
        tell="ring out the news from the bell tower",
        telling="crying the news",
        tell_stages=("ringing the bell", "calling it out", "calling it out"),
        tell_no="wanted to ring out the news, but there was none",
        told="rang out the news from the bell tower",
        untold="A finished news reel has not been rung out yet",
        seek="seek the answer at the scriptorium",
        seeking="at the scriptorium",
        kept="where every note becomes a book",
        rush="Something must be found out right away. To the scriptorium!",
        dance="dancing on the bridge",
    ),
)
GOODS3 = {"beams": (dict(wood=3), 2, "@beams"), "ironwork": (dict(ore=2, wood=2), 2, "@ironwork")}
MAKING3 = {k: ERA3["learn"][k][2] for k in GOODS3}
