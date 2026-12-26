"""For the tests: import this before `land` and the world is the starting map, made from its seed, however far the real one beside the code has grown."""

from pathlib import Path
from heroworld import ROOT
from heroworld.atlas import worldgen

HERE, _load = ROOT / "atlas.json", worldgen.load


def load(path, *a):
    return (
        worldgen.fill(dict(seed=1223, screens={}), (-2, 2), (-2, 1))
        if Path(path).resolve() == HERE
        else _load(path, *a)
    )


worldgen.load = load
