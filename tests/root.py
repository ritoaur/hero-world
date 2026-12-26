"""For the tests: import this first. It opens the way to the game's code from wherever a test is run, and knows where
the game's folder and its files are."""

import fnmatch, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [p for p in (str(ROOT), str(ROOT / "tests")) if p not in sys.path]
CODE = [ROOT / "server.py", *sorted(f for f in (ROOT / "heroworld").rglob("*.py") if f.name != "__init__.py")]


def code_file(name):
    """The file of one of the game's modules, by its name: code_file("news.py")."""
    return next(f for f in CODE if f.name == name)


def copy_game(to, *leave):
    """A copy of the game's folder to run a game of its own in. `leave`: what of the folder itself stays behind, by
    name or by a pattern like "*.jsonl"; the code in its folders is always copied whole."""
    out = (*leave, ".git", ".ruff_cache")
    gone = lambda d, n: n == "__pycache__" or (Path(d) == ROOT and any(fnmatch.fnmatch(n, x) for x in out))
    return shutil.copytree(ROOT, to, ignore=lambda d, names: [n for n in names if gone(d, n)])
