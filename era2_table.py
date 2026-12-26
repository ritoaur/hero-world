"""The second era as the engine reads it: goes into eras.py (ERAS[2], GOODS, MAKING). First numbers, to be weighed when the item catalogue is done.
A good that has to be learnt carries the name of its skill: that is how the engine finds out whether they can make it."""

ERA2 = dict(
    name="the Ancient world",
    deeds=80,
    areas=8,
    stand=2,
    learn={
        "mud bricks": (
            "moulding mud bricks",
            dict(clay=2, reeds=1),
            ("treading the clay", "filling the mould", "turning them in the sun"),
            "they can make mud bricks there now",
        ),
        "pots": (
            "throwing pots",
            dict(clay=2, wood=1),
            ("centring the clay", "drawing up the wall", "firing it in the embers"),
            "they can make pots there now",
        ),
        "writing": (
            "writing on clay",
            dict(clay=2, reeds=1),
            ("flattening a tablet", "cutting a reed", "pressing the first signs"),
            "they can keep what they learn on tablets now",
        ),
        "arches": (
            "building arches",
            dict(stone=3, wood=2),
            ("setting up the wooden bow", "laying stone against stone", "dropping in the keystone"),
            "stone will carry water for them now",
        ),
    },
    build={
        "brick house": (
            {"mud bricks": 10, "wood": 4, "reeds": 4},
            "mud bricks",
            (4, 3),
            "to sleep cool by day and warm by night",
        ),
        "pottery": ({"mud bricks": 6, "clay": 6, "wood": 4}, "pots", (4, 3), "so mud bricks and pots come out better"),
        "tablet house": (
            {"stone": 14, "clay": 6, "pots": 2},
            "writing",
            (4, 3),
            "to shelve what they find out for the Desk",
        ),
        "herald stone": ({"stone": 12, "wood": 4, "pots": 1}, "writing", (4, 3), "to read the news aloud to the land"),
    },
    great=("aqueduct", 12, {"stone": 6, "mud bricks": 2}, (8, 5)),
    #      which building serves what, and their words for what is done there
    bed="brick house",
    bench="pottery",
    study="tablet house",
    news="herald stone",
    say=dict(
        part="raise a part of the {name}",
        part_no="wanted to raise a part of the aqueduct, but it was not the moment for it",
        part_began="began to raise part {i} of {n} of the {name}",
        part_done="set part {i} of {n} of the {name}",
        part_last="set the last part: water runs down the {name}!",
        raising=(
            "setting up the wooden frame",
            "hauling the stone up",
            "lowering it into place",
            "setting it in mortar",
            "taking the frame down",
        ),
        tell="read out the news at the herald stone",
        telling="heralding",
        tell_stages=("sounding the horn", "reading aloud", "reading aloud"),
        tell_no="wanted to read out the news, but there was none",
        told="read out the news at the herald stone",
        untold="A finished news reel has not been read out yet",
        seek="seek the answer at the tablet house",
        seeking="at the tablet house",
        kept="where every note becomes a tablet",
        rush="Something must be found out right away. To the tablet house!",
        dance="dancing under the arches",
    ),
)
GOODS2 = {"mud bricks": (dict(clay=2, reeds=1), 3, "@mud bricks"), "pots": (dict(clay=2, wood=1), 2, "@pots")}
MAKING2 = {k: ERA2["learn"][k][2] for k in GOODS2}
