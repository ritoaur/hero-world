"""Makes the land, screen by screen, and keeps it in atlas.json. Home and its three neighbours are drawn by hand; the rest is
generated from the seed. A screen that is in the atlas is never made again: growing the world only adds screens and opens
passages in the old edges.

    python3 -m heroworld.atlas.worldgen                 make atlas.json if it is not there
    python3 -m heroworld.atlas.worldgen grow west       a whole column at once (or east), or a row (north), with the game stopped
The game itself opens one area at a time, see growth.py.
Tiles are letters, drawn by static/game.js. Screen (0, 0) is home, so home's tiles are also the world's tiles there."""

import copy, heapq, json, random, sys
from pathlib import Path

SW, SH = 40, 24
BOUNDS = (-5, 4, -6, 1)  # how far the mainland can grow: columns, rows. South of it is open sea
FIRST_LAND = (-2, 2, -2, 1)  # what every world starts with
# spots: where Fern and Moss stand, in the screen's own tiles
LOCAL = {
    "home": {
        "camp": ((5, 12), (7, 12)),
        "cave": ((5, 3), (7, 3)),
        "ruins": ((5, 19), (7, 19)),
        "pond": ((12, 19), (12, 18)),
        "gate": ((23, 12), (23, 13)),
        "hall": ((27, 12), (27, 14)),
        "library": ((35, 12), (36, 12)),
        "lever": ((28, 7), (28, 7)),
        "chest": ((36, 16), (36, 16)),
        "bridge": ((19, 12), (20, 12)),
        "old well": ((11, 8), (12, 8)),
        "standing stone": ((16, 9), (15, 9)),
        "north meadow": ((31, 2), (33, 2)),
        "castle garden": ((29, 21), (31, 21)),
    },
    "forest": {
        "hollow tree": ((9, 5), (10, 5)),
        "mushroom ring": ((6, 18), (7, 18)),
        "forest shrine": ((31, 6), (33, 6)),
        "fallen log": ((31, 19), (32, 19)),
    },
    "sea": {
        "bakery": ((31, 7), (32, 7)),
        "harbor": ((20, 18), (21, 18)),
        "lighthouse": ((34, 14), (33, 14)),
        "beach": ((8, 15), (9, 15)),
    },
    "snow": {
        "ice cave": ((30, 3), (32, 3)),
        "frozen lake": ((9, 16), (10, 16)),
        "lookout": ((21, 19), (23, 19)),
        "hot spring": ((29, 15), (29, 14)),
    },
}
SOLID = set("T~CrFt#kdLhWSBUPNYMXvOKRy")
# hand-made places: what each is like, and what may be lying around there
LAND = {
    "camp": ("two tents and a campfire", ["warm ember stone", "lost button"]),
    "cave": ("a dark, dripping cave", ["glowing mushroom", "quartz chip"]),
    "ruins": ("broken pillars on mossy flagstones", ["old coin", "carved tile"]),
    "pond": ("still water with reeds", ["spiral shell", "heron feather"]),
    "bridge": ("a creaky plank bridge over the river", ["river pebble", "paper boat"]),
    "old well": ("a stone well nobody uses", ["wishing penny", "tiny bucket"]),
    "standing stone": ("one tall stone with worn runes", ["rune shard", "crow feather"]),
    "north meadow": ("a windy meadow with a beehive, behind the castle", ["honeycomb", "four-leaf clover"]),
    "castle garden": ("sunflowers along the south wall", ["sunflower seed", "rusty key ring"]),
    "hall": ("the echoing castle hall with banners", ["red thread", "chess knight"]),
    "library": ("tall shelves and a green rug", ["pressed flower", "forgotten bookmark"]),
    "hollow tree": ("a giant old tree with a door-sized hollow", ["owl pellet", "amber drop"]),
    "mushroom ring": ("a ring of red mushrooms on dark moss", ["spotted cap", "silver bell"]),
    "forest shrine": ("a small mossy shrine with a blue flame", ["blue candle stub", "stone fox"]),
    "fallen log": ("a long fallen log covered in ferns", ["snail shell", "acorn cup"]),
    "bakery": ("a warm bakery with a striped awning", ["honey bun", "cookie cutter"]),
    "harbor": ("a wooden pier with a moored boat", ["brass hook", "message in a bottle"]),
    "lighthouse": ("a red and white lighthouse on the shore", ["lens shard", "gull feather"]),
    "beach": ("soft sand and a half-finished sandcastle", ["starfish", "sea glass"]),
    "ice cave": ("a glittering cave of blue ice", ["ice crystal", "frozen leaf"]),
    "frozen lake": ("a wide frozen lake that hums underfoot", ["lost skate", "silver fish scale"]),
    "lookout": ("a high lookout with a brass telescope", ["cloud map", "red scarf"]),
    "hot spring": ("a steaming hot spring among the snow", ["smooth warm stone", "bath duck"]),
}
FIND = {
    "camp": (6, 13),
    "cave": (6, 4),
    "ruins": (6, 20),
    "pond": (11, 18),
    "bridge": (21, 12),
    "old well": (10, 8),
    "standing stone": (17, 9),
    "north meadow": (32, 2),
    "castle garden": (30, 21),
    "hall": (28, 13),
    "library": (34, 14),
    "hollow tree": (11, 5),
    "mushroom ring": (6, 19),
    "forest shrine": (32, 7),
    "fallen log": (33, 19),
    "bakery": (33, 7),
    "harbor": (20, 16),
    "lighthouse": (34, 15),
    "beach": (7, 14),
    "ice cave": (31, 4),
    "frozen lake": (8, 17),
    "lookout": (22, 20),
    "hot spring": (29, 16),
}
OFFERS = {
    "pond": ["fish here"],
    "bridge": ["fish here"],
    "north meadow": ["gather herbs"],
    "ruins": ["gather stone"],
    "castle garden": ["gather berries"],
    "standing stone": ["gather wood"],
    "hollow tree": ["gather wood"],
    "mushroom ring": ["gather mushrooms"],
    "fallen log": ["gather wood", "hunt rabbits"],
    "harbor": ["fish here"],
    "beach": ["gather driftwood"],
    "frozen lake": ["fish here"],
    "lookout": ["hunt snow hares"],
    "hot spring": ["gather herbs"],
    "ice cave": ["gather stone"],
}
HAND = {
    "0,0": ("home", "Heartland", "meadow", "the Heartland, green fields around the castle"),
    "0,-1": ("forest", "Whispering Wood", "forest", "the Whispering Wood, an old forest north of the castle"),
    "0,1": ("sea", "Saltbell", "coast", "Saltbell, a small seaside village in the south"),
    "1,0": ("snow", "Frostspine", "snow", "the Frostspine, snowy mountains in the east"),
}
HAND_OBJECTS = {
    "home": [],
    "forest": [["hollowtree", 8, 2, 4, 3], ["shrine", 31, 3, 3, 3], ["log", 30, 18, 4, 1]],
    "sea": [
        ["house", 8, 4, 4, 3, 0],
        ["house", 15, 4, 4, 3, 1],
        ["bakery", 30, 4, 4, 3],
        ["lighthouse", 35, 11, 2, 4],
        ["sandcastle", 10, 14, 1, 1],
        ["stall", 12, 11, 2, 1],
        ["boat", 23, 18, 3, 2],
    ],
    "snow": [["telescope", 22, 18, 1, 1]],
}

#          floor, trees, how many, path, words
BIOMES = {
    "meadow": (".", "T", 34, "p", "open meadows"),
    "forest": ("f", "P", 150, "p", "deep green forest"),
    "autumn": ("u", "O", 120, "p", "a forest in red and gold"),
    "marsh": ("w", "T", 40, "p", "a foggy marsh"),
    "snow": ("n", "N", 90, "j", "snowy highlands"),
    "coast": (".", "T", 24, "p", "a quiet coast"),
    "desert": ("a", "K", 34, "a", "a sunny desert"),
}
FIRST = {
    "meadow": "Amber Clover Lark Barley Sunny Bramble",
    "forest": "Thorn Fern Hollow Moon Raven Elder",
    "autumn": "Russet Ember Copper Maple Fox Cinder",
    "marsh": "Mire Heron Fog Sedge Toad Willow",
    "snow": "Frost Pale Wolf Silver Winter High",
    "coast": "Gull Pearl Drift Tide Coral Sand",
    "desert": "Dune Gold Scorpion Mirage Red Sun",
}
LAST = {
    "meadow": "field mead down lea",
    "forest": "wood shade grove thicket",
    "autumn": "wood vale holt glen",
    "marsh": "marsh fen mire pool",
    "snow": "peak fell ridge crest",
    "coast": "shore bay strand cove",
    "desert": "waste sands reach flats",
}
#             object, w, h, name, words, finds
SIGHTS = {
    "meadow": [
        ("windmill", 3, 4, "windmill", "a creaking windmill with patched sails", ["flour sack", "wooden gear"]),
        ("hut", 3, 3, "shepherd's hut", "a small empty shepherd's hut", ["wool tuft", "tin whistle"]),
    ],
    "forest": [
        ("bigtree", 4, 4, "elder tree", "an enormous tree with carved initials", ["carved heart", "green acorn"]),
        ("tower", 2, 4, "watchtower", "a leaning watchtower wrapped in ivy", ["spyglass lens", "ivy crown"]),
    ],
    "autumn": [
        ("bigtree", 4, 4, "red oak", "a giant oak dropping red leaves", ["scarlet leaf", "oak burr"]),
        ("totem", 1, 3, "fox totem", "a tall wooden totem of three foxes", ["fox charm", "painted bead"]),
    ],
    "marsh": [
        ("hut", 3, 3, "stilt house", "a crooked house on stilts, one lamp lit", ["frog button", "reed flute"]),
        ("stones", 4, 3, "sunken stones", "a ring of stones half sunk in the bog", ["bog pearl", "mossy ring"]),
    ],
    "snow": [
        ("igloo", 3, 2, "igloo", "a round igloo with a fur door", ["bone needle", "blue bead"]),
        ("cairn", 2, 3, "cairn", "a tall cairn left by travelers", ["prayer ribbon", "white stone"]),
    ],
    "coast": [
        ("wreck", 5, 2, "shipwreck", "the ribs of an old wooden ship", ["ship's bell", "gold button"]),
        ("hut", 3, 3, "fisher's hut", "a hut hung with nets and floats", ["glass float", "knotted rope"]),
    ],
    "desert": [
        ("statue", 2, 3, "stone cat", "a huge stone cat half buried in sand", ["sun coin", "clay whistle"]),
        ("totem", 1, 3, "sun pillar", "a pillar that throws a perfect shadow", ["bronze dial", "striped pebble"]),
    ],
}
#        kind: name, words, finds, offer
WILD = {
    "berries": ("berry thicket", "a thicket heavy with berries", ["blue feather"], "gather berries"),
    "herbs": ("herb patch", "a patch of sweet-smelling herbs", ["ladybug tin"], "gather herbs"),
    "wood": ("windfall", "storm-felled branches, dry and good to burn", ["bark mask"], "gather wood"),
    "stone": ("stone field", "a field of loose flat stones", ["flint"], "gather stone"),
    "mushrooms": ("mushroom hollow", "a damp hollow full of mushrooms", ["tiny ladder"], "gather mushrooms"),
    "pool": ("quiet pool", "a clear pool where fish jump", ["lost lure"], "fish here"),
    "rabbits": ("rabbit warren", "a grassy bank full of burrows", ["lucky foot charm"], "hunt rabbits"),
    "deer": ("deer trail", "a narrow trail with fresh hoofprints", ["shed antler"], "hunt deer"),
    "hares": ("hare run", "zigzag tracks across the snow", ["white tuft"], "hunt snow hares"),
    "lizards": ("lizard rocks", "warm rocks where lizards doze", ["shed skin"], "hunt lizards"),
}
GROWS = {
    "meadow": "berries herbs rabbits pool stone",
    "forest": "wood mushrooms deer berries pool",
    "autumn": "wood mushrooms deer berries",
    "marsh": "herbs mushrooms pool wood",
    "snow": "hares stone wood herbs",
    "coast": "berries rabbits herbs stone",
    "desert": "stone lizards herbs",
}
# the land that is opened later has one place more in every area, for what is rare at home. Not in GROWS: that would change the first land of a new world
WILD.update(
    {
        "crystals": (
            "crystal vein",
            "a cleft where blue crystals grow out of the rock",
            ["prism splinter"],
            "mine crystals",
        ),
        "ore": ("ore seam", "a rust-red seam running through the rocks", ["iron nugget"], "mine ore"),
        "clay": ("clay bank", "a smooth bank of heavy grey clay", ["thumb pot"], "dig clay"),
        "sand": ("dune hollow", "a hollow of fine clean sand between the dunes", ["sand rose"], "dig sand"),
        "reeds": ("reed bed", "tall reeds that whisper all day", ["reed boat"], "cut reeds"),
    }
)
RARE = {
    "meadow": "clay reeds",
    "forest": "ore clay",
    "autumn": "ore clay",
    "marsh": "reeds clay",
    "snow": "crystals ore",
    "coast": "sand reeds",
    "desert": "ore sand crystals",
}


def blank(c):
    return [[c] * SW for _ in range(SH)]


def rect(g, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            g[y][x] = c


def border(g, c):
    rect(g, 0, 0, SW - 1, 0, c)
    rect(g, 0, SH - 1, SW - 1, SH - 1, c)
    rect(g, 0, 0, 0, SH - 1, c)
    rect(g, SW - 1, 0, SW - 1, SH - 1, c)


def scatter(g, area, on, what, n, seed, xs=(1, SW - 1), ys=(1, SH - 1)):
    keep = {(x + a, y + b) for v in LOCAL[area].values() for x, y in v for a in (-1, 0, 1) for b in (-1, 0, 1)}
    r = random.Random(seed)
    for _ in range(n):
        x, y = r.randrange(*xs), r.randrange(*ys)
        if g[y][x] in on and ((x, y) not in keep or what not in SOLID):
            g[y][x] = what


def build_home():
    W, H = SW, SH
    SPOTS = LOCAL["home"]
    g = blank(".")
    rect(g, 19, 1, 20, 22, "~")
    rect(g, 13, 17, 18, 21, "~")  # river and pond
    for x, y in ((13, 17), (13, 21), (18, 17)):
        g[y][x] = "."
    rect(g, 2, 1, 10, 6, "C")
    rect(g, 4, 3, 8, 4, "c")
    rect(g, 6, 5, 6, 6, "c")  # cave
    rect(g, 3, 17, 8, 21, "s")  # ruins
    for x, y in ((3, 17), (5, 17), (8, 17), (3, 21), (6, 21), (8, 21), (3, 19)):
        g[y][x] = "r"
    rect(g, 3, 12, 23, 12, "p")
    rect(g, 6, 7, 6, 16, "p")
    rect(g, 12, 13, 12, 19, "p")
    rect(g, 19, 12, 20, 12, "b")
    g[11][6 - 0] = "p"
    g[10][5] = "F"
    g[9][3] = "t"
    g[9][8] = "t"  # camp
    rect(g, 24, 4, 38, 20, "#")
    rect(g, 25, 5, 30, 19, "s")
    rect(g, 32, 5, 37, 19, "s")
    g[12][24] = "G"
    g[12][31] = "D"
    g[6][28] = "L"
    rect(g, 32, 5, 37, 5, "k")
    rect(g, 32, 19, 37, 19, "k")
    rect(g, 33, 8, 34, 8, "k")
    g[11][35] = g[11][36] = "d"
    g[15][36] = "h"
    for y in range(H):
        for x in range(W):
            if x in (0, W - 1) or y in (0, H - 1):
                g[y][x] = "T"
    for x, y, c in ((11, 7, "W"), (16, 8, "S"), (32, 1, "B"), (30, 22, "U")):
        g[y][x] = c
    keep = {s for v in SPOTS.values() for s in v}
    keep |= {(x + a, y + b) for x, y in keep for a in (-1, 0, 1) for b in (-1, 0, 1)}
    r = random.Random(8)
    for _ in range(46):
        x, y = r.randrange(1, 23), r.randrange(1, H - 1)
        if g[y][x] == "." and (x, y) not in keep:
            g[y][x] = "T"
    for _ in range(60):
        x, y = r.randrange(1, W - 1), r.randrange(1, H - 1)
        if g[y][x] == ".":
            g[y][x] = ","
    rect(g, 27, 0, 28, 0, "p")
    rect(g, 25, 23, 26, 23, "p")
    rect(g, 39, 2, 39, 3, "p")  # ways to the forest, the sea and the mountains
    return g


def build_forest():
    g = blank("f")
    border(g, "P")
    rect(g, 18, 1, 19, 22, "~")
    rect(g, 6, 12, 32, 12, "p")
    rect(g, 27, 12, 28, 23, "p")
    rect(g, 10, 6, 10, 12, "p")
    rect(g, 32, 7, 32, 12, "p")
    rect(g, 18, 12, 19, 12, "b")
    rect(g, 8, 2, 11, 4, "X")
    rect(g, 31, 3, 33, 5, "X")
    rect(g, 30, 18, 33, 18, "X")
    for x, y in ((4, 17), (4, 19), (6, 16), (8, 16), (9, 18), (8, 20), (5, 20)):
        g[y][x] = "m"
    scatter(g, "forest", "f", "P", 150, 4)
    scatter(g, "forest", "f", "m", 14, 5)
    return g


def build_sea():
    g = blank(".")
    border(g, "T")
    rect(g, 0, 13, 39, 16, "a")
    rect(g, 0, 17, 39, 23, "~")
    for y in range(13, 17):
        g[y][0] = g[y][39] = "Y"
    rect(g, 25, 0, 26, 9, "p")
    rect(g, 5, 9, 35, 9, "p")
    rect(g, 20, 10, 21, 14, "p")
    rect(g, 20, 15, 21, 19, "q")
    for x in (8, 15, 30):
        rect(g, x, 4, x + 3, 6, "X")
    rect(g, 35, 11, 36, 14, "X")
    g[14][10] = "X"
    rect(g, 12, 11, 13, 11, "X")
    scatter(g, "sea", ".", "T", 22, 3, ys=(1, 12))
    scatter(g, "sea", ".", ",", 40, 6, ys=(1, 13))
    scatter(g, "sea", "a", "Y", 6, 9, ys=(13, 14))
    scatter(g, "sea", "a", "g", 14, 2, ys=(13, 17))
    return g


def build_snow():
    g = blank("n")
    border(g, "M")
    rect(g, 0, 2, 0, 3, "j")
    rect(g, 1, 3, 20, 3, "j")
    rect(g, 20, 3, 20, 18, "j")
    rect(g, 9, 9, 28, 9, "j")
    rect(g, 9, 9, 9, 13, "j")
    rect(g, 28, 9, 28, 15, "j")
    rect(g, 31, 7, 31, 9, "j")
    rect(g, 28, 9, 31, 9, "j")
    rect(g, 26, 1, 36, 6, "M")
    rect(g, 29, 3, 33, 4, "e")
    rect(g, 31, 5, 31, 6, "e")
    for y in range(12, 21):
        for x in range(3, 17):
            if ((x - 9.5) / 6) ** 2 + ((y - 16) / 3.6) ** 2 <= 1:
                g[y][x] = "i"
    rect(g, 30, 14, 33, 16, "v")
    g[18][22] = "X"
    rect(g, 34, 9, 38, 10, "M")
    rect(g, 1, 5, 4, 8, "M")
    rect(g, 12, 5, 16, 6, "M")
    scatter(g, "snow", "n", "N", 80, 7)
    return g


def first_land(c, r):
    return FIRST_LAND[0] <= c <= FIRST_LAND[1] and FIRST_LAND[2] <= r <= FIRST_LAND[3]


def biome_of(c, r, rng):
    if not first_land(c, r) and r < 1:  # farther out the land is more mixed
        return rng.choice(
            "snow snow forest marsh".split()
            if r <= -3 and c >= 1
            else "forest autumn marsh snow".split()
            if r <= -3
            else "snow snow desert meadow autumn".split()
            if c >= 3
            else "desert marsh meadow autumn".split()
        )
    if r >= 1:
        return "coast"
    if c >= 1:
        return "snow"
    if r <= -1:
        return rng.choice(["forest", "autumn", "marsh"])
    return (
        "meadow"
        if c == -1
        else rng.choice(["desert", "marsh", "meadow"])
        if c < -3
        else "desert"
        if c == -2
        else "meadow"
    )


def generate(c, r, seed, taken, again=""):
    """One new screen. taken: names already in use anywhere; again: for another try when things did not fit."""
    rng = random.Random(f"{seed}:{c}:{r}{again}")
    b = biome_of(c, r, rng)
    floor, tree, many, path, words = BIOMES[b]
    pick = lambda make: next(n for n in (make() for _ in range(999)) if n.lower() not in taken)
    try:
        name = pick(lambda: rng.choice(FIRST[b].split()) + rng.choice(LAST[b].split()))
    except StopIteration:
        name = f"{rng.choice(FIRST[b].split())}{rng.choice(LAST[b].split())} {abs(c)}{'W' if c < 0 else 'E'}{abs(r)}{'N' if r < 0 else 'S'}"
    g = blank(floor)
    border(g, "M" if b == "snow" else tree)
    low = 20
    if b == "coast":
        rect(g, 0, 13, SW - 1, 16, "a")
        rect(g, 0, 17, SW - 1, SH - 1, "~")
        low = 11
        for y in range(13, 17):
            g[y][0] = g[y][SW - 1] = "Y"
    spots, objects, places, clear = [], [], {}, set()

    def free(w, h, y1):
        for _ in range(4000):
            x, y = rng.randrange(3, SW - w - 3), rng.randrange(3, max(4, y1 - h))
            box = {(i, j) for i in range(x - 1, x + w + 1) for j in range(y - 1, y + h + 2)}
            if all(abs(x + w / 2 - sx) + abs(y + h / 2 - sy) > 9 for sx, sy in spots) and all(
                g[j][i] in floor + "a" for i, j in box
            ):
                clear.update(box)
                spots.append((x + w / 2, y + h / 2))
                return x, y
        raise RuntimeError("no room")

    kind, w, h, nm, what, finds = rng.choice(SIGHTS[b])
    x, y = (rng.randrange(6, 30), 14) if kind == "wreck" else free(w, h, low)
    if kind == "wreck":
        spots.append((x + 2, 15))
        clear |= {(i, j) for i in range(x - 1, x + 6) for j in range(13, 17)}
    rect(g, x, y, x + w - 1, y + h - 1, "X")
    objects.append([kind, x, y, w, h] + ([1] if b == "autumn" and kind == "bigtree" else []))
    hub = (x, y + h)
    places[f"{name} {nm}"] = dict(
        what=what, finds=finds, offers=[], spots=[hub, (x + 1, y + h)], find=(x + (w > 2) * 2, y + h)
    )
    kinds = GROWS[b].split()
    rng.shuffle(kinds)
    if b == "coast":
        kinds = ["pool"] + [k for k in kinds if k != "pool"]
    kinds = kinds[: 2 if b != "meadow" else 3]
    if not first_land(c, r):
        kinds.append(rng.choice(RARE[b].split()))
    for k in kinds:
        nm, what, finds, offer = WILD[k]
        if b == "coast" and k == "pool":
            x = rng.choice([i for i in range(5, 34) if all(abs(i - sx) > 7 or sy < 12 for sx, sy in spots)])
            at = [(x, 16), (x + 1, 16)]
            nm, what, f = "rocky point", "flat rocks where the waves bring fish close", (x + 2, 15)
            clear |= {(i, j) for i in range(x - 1, x + 4) for j in (15, 16)}
            spots.append((x, 16))
        else:
            x, y = free(4, 3, low)
            at = [(x + 1, y + 2), (x + 2, y + 2)]
            f = (x, y + 2)
            deco = {
                "berries": "y",
                "stone": "R",
                "lizards": "R",
                "wood": "Q",
                "herbs": "+",
                "mushrooms": "m",
                "pool": "~",
                "ore": "R",
                "reeds": "+",
            }.get(k)
            if deco:
                rect(g, x, y, x + 3, y + (1 if k == "pool" else 0), deco)
            if k in ("crystals", "clay", "sand"):
                rect(g, x, y, x + 3, y, "X")
                objects.append([dict(crystals="vein", clay="claybank", sand="dune")[k], x, y, 4, 1])
        places[f"{name} {nm}"] = dict(what=what, finds=finds, offers=[offer], spots=at, find=f)
    if b in ("meadow", "marsh", "forest", "snow"):  # a lake or two
        for _ in range(3 if b == "marsh" else 1):
            cx, cy, rx, ry = rng.randrange(6, 34), rng.randrange(5, 19), rng.uniform(2.5, 5), rng.uniform(1.6, 3)
            cells = [
                (i, j)
                for i in range(2, SW - 2)
                for j in range(2, SH - 2)
                if ((i - cx) / rx) ** 2 + ((j - cy) / ry) ** 2 <= 1
            ]
            if not any(p in clear for p in cells):
                for i, j in cells:
                    g[j][i] = "i" if b == "snow" else "~"
    for _ in range(many):
        i, j = rng.randrange(1, SW - 1), rng.randrange(1, 13 if b == "coast" else SH - 1)
        if g[j][i] == floor and (i, j) not in clear:
            g[j][i] = tree
    extra = {
        "meadow": (",", 60),
        "forest": ("m", 12),
        "coast": (",", 40),
        "desert": ("g", 16),
        "marsh": ("+", 26),
        "autumn": ("m", 10),
    }.get(b)
    for _ in range(extra[1] if extra else 0):
        i, j = rng.randrange(1, SW - 1), rng.randrange(1, 13 if b == "coast" else SH - 1)
        if g[j][i] == floor:
            g[j][i] = extra[0]
    s = dict(
        id=f"g{c}_{r}",
        name=name,
        biome=b,
        words=f"{name}, {words}",
        rows=g,
        objects=objects,
        places=places,
        open=[],
        hub=hub,
    )
    for p in places.values():
        carve(s, p["spots"][0], hub, None)
    return s


def carve(s, a, b, path, busy=()):
    """busy: tiles the heroes have built on. Make sure one can walk from a to b, through trees and rocks if need be, never through water or buildings. path: tile to lay, or None."""
    g, floor = s["rows"], BIOMES[s["biome"]][0]
    best, came, q = {a: 0}, {}, [(0, a)]
    while q:
        d, p = heapq.heappop(q)
        if p == b:
            break
        if d > best[p]:
            continue
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (p[0] + dx, p[1] + dy)
            edge = n[0] in (0, SW - 1) or n[1] in (0, SH - 1)
            if not (0 <= n[0] < SW and 0 <= n[1] < SH) or edge or n in busy:
                continue
            t = g[n[1]][n[0]]
            if t in SOLID and t not in "TPNOKYMRy":
                continue
            e = d + (1 if t in "pjb" else 1.6 if t not in SOLID else 9 if t == "M" else 5)
            if e < best.get(n, 1e9):
                best[n] = e
                came[n] = p
                heapq.heappush(q, (e, n))
    else:
        raise RuntimeError(f"no way from {a} to {b} in {s['name']}")
    p = b
    while True:
        t = g[p[1]][p[0]]
        if t in SOLID:
            g[p[1]][p[0]] = path or floor
        elif path and t in ".,fmuwn+":
            g[p[1]][p[0]] = path
        if p == a:
            return
        p = came[p]


def passage(seed, c, r, down):
    """Where the screens (c, r) and its right (or lower) neighbour join: first of two tiles along the edge."""
    known = {(0, 0, False): 2, (0, -1, True): 27, (0, 0, True): 25, (-1, 0, False): 12}
    if (c, r, down) in known:
        return known[c, r, down]
    if r >= 1 and not down:
        return 15
    return random.Random(f"{seed}:way:{c}:{r}:{down}").randrange(5, 34 if down else 18)


def join(atlas, busy=()):
    """Open the edges between neighbours that are not open yet. busy: world tiles with something built on them; the way goes around them,
    or a little farther along the edge, and an edge with no way at all stays shut."""
    S = atlas["screens"]
    for key, s in S.items():
        c, r = map(int, key.split(","))
        for down, other in ((False, f"{c + 1},{r}"), (True, f"{c},{r + 1}")):
            if other not in S or other in s["open"] or s.get("world") != S[other].get("world"):
                continue
            o, first = S[other], passage(atlas["seed"], c, r, down)
            sides = [
                (s, True, {(x - c * SW, y - r * SH) for x, y in busy}),
                (o, False, {(x - (c + (not down)) * SW, y - (r + down) * SH) for x, y in busy}),
            ]
            for k in [first] + (
                sorted(range(3, SW - 4 if down else SH - 4), key=lambda i: abs(i - first))
                if busy and (down or r < 1)
                else []
            ):
                kept = [[row[:] for row in scr["rows"]] for scr, _, _ in sides]
                try:
                    for scr, last, built in sides:
                        _open(scr, last, k, down, built)
                except RuntimeError:
                    for (scr, _, _), rows in zip(sides, kept):
                        scr["rows"] = rows
                else:
                    s["open"].append(other)
                    o["open"].append(key)
                    break
            else:
                if not busy:
                    raise RuntimeError(f"no way between {s['name']} and {o['name']}")


def _open(scr, last, k, down, busy):
    path = BIOMES[scr["biome"]][3]
    for i in (k, k + 1):
        x, y = (i, SH - 1 if last else 0) if down else (SW - 1 if last else 0, i)
        sand = scr["biome"] == "coast" and y > 12
        scr["rows"][y][x] = "a" if sand else path
    a = (k, SH - 2 if last else 1) if down else (SW - 2 if last else 1, k)
    b2 = (a[0] + 1, a[1]) if down else (a[0], a[1] + 1)
    if a in busy or b2 in busy:
        raise RuntimeError("something stands there")
    for x, y in (a, b2):
        if scr["rows"][y][x] in SOLID:
            scr["rows"][y][x] = path
    carve(scr, a, tuple(scr["hub"]), None if scr["biome"] == "coast" and a[1] > 12 else path, busy)


def hand_made(key):
    k, name, biome, words = HAND[key]
    g = dict(home=build_home, forest=build_forest, sea=build_sea, snow=build_snow)[k]()
    return dict(
        id=k,
        name=name,
        biome=biome,
        words=words,
        rows=g,
        objects=HAND_OBJECTS[k],
        open=[],
        hub=dict(home=(12, 12), forest=(27, 12), sea=(25, 9), snow=(20, 9))[k],
        places={
            n: dict(what=LAND[n][0], finds=LAND[n][1], offers=OFFERS.get(n, []), spots=v, find=FIND[n])
            for n, v in LOCAL[k].items()
            if n in LAND
        },
        stands={n: v for n, v in LOCAL[k].items() if n not in LAND},
    )


def fill(atlas, cols, rows):
    return _add(atlas, [(c, r) for r in range(rows[0], rows[1] + 1) for c in range(cols[0], cols[1] + 1)])


def _add(atlas, cells, busy=()):
    S = atlas["screens"]
    taken = {s["name"].lower() for s in S.values()}
    for c, r in cells:
        key = f"{c},{r}"
        if key in S:
            continue
        for n in range(20):
            try:
                S[key] = hand_made(key) if key in HAND else generate(c, r, atlas["seed"], taken, f":{n}" if n else "")
                break
            except RuntimeError:
                if n == 19:
                    raise
        taken.add(S[key]["name"].lower())
    for s in S.values():
        s["rows"] = [list(x) for x in s["rows"]]
    join(atlas, busy)
    for s in S.values():
        s["rows"] = ["".join(x) for x in s["rows"]]
    return atlas


def add(atlas, c, r, busy=()):
    """The atlas with one area more, next to what is there; the one given is left as it is. RuntimeError if there is no way in."""
    a = _add(copy.deepcopy(atlas), [(c, r)], set(busy))
    if not a["screens"][f"{c},{r}"]["open"]:
        raise RuntimeError(f"no way into {c},{r}")
    return json.loads(json.dumps(a))


def mainland(atlas):
    return {tuple(map(int, k.split(","))) for k, s in atlas["screens"].items() if not s.get("world")}


def load(path, seed=1223):
    path = Path(path)
    if path.exists():
        return json.loads(path.read_text())
    a = fill(dict(seed=seed, screens={}), (-2, 2), (-2, 1))
    save(path, a)
    return json.loads(path.read_text())


def save(path, atlas):
    t = Path(path).with_suffix(".tmp")
    t.write_text(json.dumps(atlas, ensure_ascii=False))
    t.replace(path)


def grow(atlas, way):
    """A whole row or column by hand, with the game stopped. Areas of another world across the sea (marked "world") are left alone."""
    C, Rr = zip(*mainland(atlas))
    cols, rows = [min(C), max(C)], [min(Rr), max(Rr)]
    if way == "west":
        cols[0] -= 1
    elif way == "east":
        cols[1] += 1
    elif way == "north":
        rows[0] -= 1
    else:
        raise SystemExit("grow west, east or north (south is open sea: it needs boats first)")
    return fill(atlas, cols, rows)


if __name__ == "__main__":
    from heroworld import ROOT

    f = ROOT / "atlas.json"
    n = 0 if not f.exists() else len(load(f)["screens"])
    a = load(f)
    if sys.argv[1:2] == ["grow"]:
        a = grow(a, sys.argv[2])
        save(f, a)
    print(
        f"{len(a['screens'])} screens ({len(a['screens']) - n} new), {sum(len(s['places']) for s in a['screens'].values())} places"
    )
