"""The land as the game uses it: loads atlas.json (made by worldgen.py on first use) and finds ways through it."""

from collections import deque
from heroworld import ROOT
from heroworld.atlas import worldgen
from heroworld.atlas.worldgen import SW, SH, SOLID

ATLAS = worldgen.load(ROOT / "atlas.json")
SCREENS = {tuple(map(int, k.split(","))): s for k, s in ATLAS["screens"].items()}
_C, _R = [c for c, r in SCREENS] + list(worldgen.BOUNDS[:2]), [r for c, r in SCREENS] + list(worldgen.BOUNDS[2:])
X0, Y0 = (
    min(_C) * SW,
    min(_R) * SH,
)  # world tiles may be negative: home's corner is (0, 0). Room for all the land there can be, so these never change
W, H = (max(_C) + 1) * SW - X0, (max(_R) + 1) * SH - Y0
_g = [["T"] * W for _ in range(H)]
for (c, r), s in SCREENS.items():
    for y, row in enumerate(s["rows"]):
        _g[r * SH + y - Y0][c * SW - X0 : (c + 1) * SW - X0] = row
COMPUTER = (10, 10)  # the world computer, on the camp's table; not in the atlas, so every atlas has it
SOLID = SOLID | {"E"}
_g[COMPUTER[1] - Y0][COMPUTER[0] - X0] = "E"
BARE = ["".join(r) for r in _g]
GRID = BARE[:]  # GRID: with what the heroes have built


def restore():
    GRID[:] = BARE


def put(cells, t):
    for x, y in cells:
        r = GRID[y - Y0]
        GRID[y - Y0] = r[: x - X0] + t + r[x - X0 + 1 :]


def _lift(cr, p):
    return (p[0] + cr[0] * SW, p[1] + cr[1] * SH)


# more to be had than the atlas knows of, so every atlas has it, also the areas that are still to come
MORE = {
    "pond": ["dig clay", "cut reeds"],
    "cave": ["mine ore"],
    "ice cave": ["mine crystals"],
    "beach": ["dig sand"],
    "ruins": ["mine ore"],
}
LIKE = [
    ("marsh", "windfall", "cut reeds"),
    ("marsh", "herb patch", "cut reeds"),
    ("marsh", "mushroom hollow", "dig clay"),
    ("marsh", "herb patch", "dig clay"),
    ("marsh", "quiet pool", "dig clay"),
    ("", "stone field", "mine ore"),
    ("desert", "", "dig sand"),
    ("coast", "rocky point", "dig sand"),
]
LAND, SPOTS, FIND_AT = {}, {}, {}


def _settle(cr, s):
    """The places of one area."""
    for n, v in [(n, p["spots"]) for n, p in s["places"].items()] + list(s.get("stands", {}).items()):
        SPOTS[n] = tuple(_lift(cr, p) for p in v)
    for n, p in s["places"].items():
        FIND_AT[n] = _lift(cr, p["find"])
    for n, p in s["places"].items():
        LAND[n] = dict(
            p,
            area=cr,
            offers=p["offers"]
            + [
                a
                for a in dict.fromkeys(
                    MORE.get(n, []) + [a for b, end, a in LIKE if s["biome"].startswith(b) and n.endswith(end)]
                )
                if a not in p["offers"]
            ],
        )


for cr, s in SCREENS.items():
    _settle(cr, s)
SPOTS["computer"] = ((10, 11), (11, 11))
NEAR, FAR = (
    ("cave", "ruins", "pond"),
    ("hollow tree", "beach", "ice cave"),
)  # the iron key hides in two near places or a far one


def _nodes():
    """The trees, rocks and bushes around a place that show how much is left there: {place: {what: tiles}}."""
    out = {}
    used = set()
    for n, p in LAND.items():
        for a in p["offers"]:
            k = {
                "wood": "TPONQK",
                "stone": "Rr",
                "ore": "RrM",
                "crystals": "M",
                "berries": "yU",
                "herbs": "+",
                "mushrooms": "m",
                "reeds": "+",
            }.get(a.split()[-1], "")
            x, y = SPOTS[n][0]
            near = sorted(
                (abs(i) + abs(j), x + i, y + j)
                for i in range(-6, 7)
                for j in range(-5, 6)
                if area_at((x + i, y + j)) == p["area"] and 0 < (x + i) % SW < SW - 1 and 0 < (y + j) % SH < SH - 1
            )
            cells = [(i, j) for _, i, j in near if BARE[j - Y0][i - X0] in k and (i, j) not in used][:4]
            used.update(cells)
            if k and cells:
                out.setdefault(n, {})[a] = cells
    return out


def tile(x, y):
    return GRID[y - Y0][x - X0]


def area_at(pos):
    return (pos[0] // SW, pos[1] // SH)


def neighbours(cr):
    return [tuple(map(int, k.split(","))) for k in SCREENS[cr]["open"]]


def route(a, b, closed=()):
    """Shortest walk from a to b, or None. closed: letters that are shut right now (G gate, D library door)."""
    bad = SOLID | set(closed)
    a, b = (a[0] - X0, a[1] - Y0), (b[0] - X0, b[1] - Y0)
    seen, q = {a: None}, deque([a])
    while q:
        c = q.popleft()
        if c == b:
            out = []
            while c:
                out.append((c[0] + X0, c[1] + Y0))
                c = seen[c]
            return out[::-1]
        x, y = c
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if n in seen or not (0 <= n[0] < W and 0 <= n[1] < H) or GRID[n[1]][n[0]] in bad:
                continue
            seen[n] = c
            q.append(n)
    return None


NODES = _nodes()


def built():
    return {
        (x + X0, y + Y0)
        for y, (a, b) in enumerate(zip(GRID, BARE))
        if a != b
        for x in range(W)
        if a[x] != b[x] and a[x] in SOLID
    }


def extend(atlas):
    """Takes over an atlas that has areas more than this one, while the game runs: all the tables stay the same objects. Call with the game's lock held."""
    for k, s in atlas["screens"].items():
        cr = tuple(map(int, k.split(",")))
        old = SCREENS.get(cr)
        SCREENS[cr] = s
        for y, row in enumerate(s["rows"]):
            was = old["rows"][y] if old else None
            if row == was:
                continue
            i, x0 = cr[1] * SH + y - Y0, cr[0] * SW - X0
            g, b = list(GRID[i]), list(BARE[i])
            for x, t in enumerate(row, x0):
                if was and was[x - x0] == t:
                    continue  # the computer and the like stay
                if g[x] == b[x]:
                    g[x] = t  # what has been built stays
                b[x] = t
            GRID[i], BARE[i] = "".join(g), "".join(b)
        if not old:
            _settle(cr, s)
    ATLAS["screens"] = atlas["screens"]
    new = _nodes()
    NODES.clear()
    NODES.update(new)
