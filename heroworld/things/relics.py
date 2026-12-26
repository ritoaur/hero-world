"""The record every made thing carries: one C235 frame (c235.py), five 64-bit registers.

    burst   192 bits from the world's seed and the thing's number: what it will look like (used from phase 2 on)
    elem    what it is made of         sector  the area it was made in      die   what kind of thing it is
    stride  how well it was made       flags   bit 0: made by Moss, bits 1-7: traits, bit 8: left alone (C235's own pm_flag)
The same seed, number and fields always give the same record, so a damaged one is noticed and made again."""

import hashlib

from heroworld.things import c235

# Only ever add at the end: the numbers are in the records.
MATERIALS = ["wood", "stone", "reeds", "clay", "metal", "brick", "crystal", "glass", "wool"]
KINDS = [
    "stone axe",
    "stone pick",
    "fishing rod",
    "bow",
    "metal axe",
    "metal pick",
    "workbench",
    "storehouse",
    "kiln",
    "garden",
    "Fern's cottage",
    "Moss's cottage",
    "light tower",
    "shelter",
    "bridge",
    "forge",
    "stone sword",
    "metal sword",
    "wooden shield",
    "metal shield",
    "invention",
    "bought",
    "room",
    "hen coop",
    "bee hives",
    "goat shed",
    "sheep fold",
    "wool blanket",
    "barn",
    "forest lodge",
    "cider house",
    "reed house",
    "snow cabin",
    "boathouse",
    "well house",
    "hide tent",
    "knapping place",
    "painted cave",
    "signal rock",
    "stone circle",
    "brick house",
    "pottery",
    "tablet house",
    "herald stone",
    "aqueduct",
    "timber house",
    "smithy",
    "scriptorium",
    "bell tower",
    "towered bridge",
]
GOODS = []  # the kinds of things for sale, filled in by purse.py
INVENTIONS = {}  # the lists of forms, words, needs and additions, filled in by invent.py
MADE_OF = {
    "stone axe": "stone",
    "stone pick": "stone",
    "fishing rod": "reeds",
    "bow": "wood",
    "metal axe": "metal",
    "metal pick": "metal",
    "workbench": "wood",
    "storehouse": "wood",
    "kiln": "clay",
    "garden": "reeds",
    "Fern's cottage": "brick",
    "Moss's cottage": "brick",
    "light tower": "crystal",
    "shelter": "wood",
    "bridge": "wood",
    "forge": "brick",
    "stone sword": "stone",
    "metal sword": "metal",
    "wooden shield": "wood",
    "metal shield": "metal",
    "room": "brick",
    "hen coop": "wood",
    "bee hives": "reeds",
    "goat shed": "wood",
    "sheep fold": "stone",
    "wool blanket": "wool",
    "barn": "wood",
    "forest lodge": "wood",
    "cider house": "brick",
    "reed house": "reeds",
    "snow cabin": "wood",
    "boathouse": "wood",
    "well house": "brick",
    "hide tent": "wood",
    "knapping place": "stone",
    "painted cave": "stone",
    "signal rock": "stone",
    "stone circle": "stone",
    "brick house": "clay",
    "pottery": "clay",
    "tablet house": "stone",
    "herald stone": "stone",
    "aqueduct": "stone",
    "timber house": "wood",
    "smithy": "stone",
    "scriptorium": "stone",
    "bell tower": "wood",
    "towered bridge": "stone",
}


def _area(cr):
    return (cr[0] & 31) << 4 | cr[1] & 15  # 32 by 16 areas fit in the 9 bits


def record(seed, n, kind, area, by):
    h = hashlib.sha256(f"hero-world:{seed}:{n}".encode()).digest()
    more = hashlib.sha256(h).digest()
    better = 100 if MADE_OF[kind] in ("metal", "brick", "crystal") else 0
    return c235.pack_c235_state(
        h[:24],
        elem=MATERIALS.index(MADE_OF[kind]),
        sector=_area(area),
        die=KINDS.index(kind),
        stride=better + more[0] % (256 - better),
        flags=(by == "Moss") | (more[1] & 127) << 1,
    )


def make(seed, n, kind, area, by, now):
    r = record(seed, n, kind, area, by)
    return dict(
        n=n, kind=kind, area=list(area), by=by, t=now, quality=c235.unpack_c235_state(r)["stride"], c235=c235.hexregs(r)
    )


def invention(seed, x):
    """An invention's burst says what it is, so the record alone is enough to draw it again:
    [0] layout 1  [1] form  [2] material  [3] word  [4] need  [5] additions, one bit each  [6:8] number  [8:10] number of the parent, 0 = none  [10:24] the small details"""
    L = INVENTIONS
    h = hashlib.sha256(f"hero-world:{seed}:invention:{x['n']}".encode()).digest()
    m = MATERIALS.index(x["of"])
    burst = (
        bytes(
            [
                1,
                L["form"].index(x["form"]),
                m,
                L["word"].index(x["word"]),
                L["need"].index(x["need"]),
                sum(1 << L["add"].index(k) for k in {k for _, k in x["adds"]}),
            ]
        )
        + (x["n"] & 65535).to_bytes(2, "little")
        + (x["parent"] & 65535).to_bytes(2, "little")
        + h[:14]
    )
    better = 100 if x["of"] in ("metal", "brick", "crystal", "glass") else 0
    return c235.pack_c235_state(
        burst,
        elem=m,
        sector=_area(x["area"]),
        die=KINDS.index("invention"),
        stride=better + h[20] % (256 - better),
        flags=(x["by"] == "Moss") | (h[21] & 127) << 1,
    )


def invent(seed, x):
    r = invention(seed, x)
    return dict(x, quality=c235.unpack_c235_state(r)["stride"], c235=c235.hexregs(r))


def goods(seed, n, kind, which, by):
    """A bought thing: [0] layout 1  [1] kind  [2] which one  [6:8] number  [10:24] free for small details"""
    h = hashlib.sha256(f"hero-world:{seed}:bought:{n}".encode()).digest()
    return c235.hexregs(
        c235.pack_c235_state(
            bytes([1, GOODS.index(kind), which, 0, 0, 0]) + (n & 65535).to_bytes(2, "little") + bytes(2) + h[:14],
            elem=0,
            sector=0,
            die=KINDS.index("bought"),
            stride=h[20],
            flags=int(by == "Moss"),
        )
    )


def burst(x):
    return c235.unpack_c235_state([int(r, 16) for r in x["c235"]])["burst_bytes"]


def details(x):
    return list(burst(x)[10:])


def sound(seed, thing):
    """The thing with a good record. A damaged record is made again from the plain fields."""
    good = (
        invention(seed, thing)
        if thing["kind"] == "invention"
        else record(seed, thing["n"], thing["kind"], tuple(thing["area"]), thing["by"])
    )
    try:
        ok = c235.normalize_c235_carries([int(x, 16) for x in thing["c235"]])["normalized"] == good
    except Exception:
        ok = False
    if ok:
        return thing
    print("record of", thing["kind"], thing["n"], "was damaged: made again", flush=True)
    return dict(thing, quality=c235.unpack_c235_state(good)["stride"], c235=c235.hexregs(good))


def word(q):
    return "rough" if q < 70 else "good" if q < 150 else "fine" if q < 225 else "masterly"
