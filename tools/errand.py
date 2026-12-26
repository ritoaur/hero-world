#!/usr/bin/env python3
"""The asker's side of an errand (errands.py): ask the heroes for a hand, wait a moment, do the work in any case.

In a program of your own:

    from errand import errand
    with errand("/path/to/hero-world/errands", "picture", wait=30) as how:   # "taken", "nobody" or "closed"
        draw_the_picture()                                                   # the hero stays until this block ends

From a shell, around any command:

    python3 tools/errand.py /path/to/hero-world/errands picture 30 -- convert in.png out.jpg

It never stands in the way of the work. A game that is not up, or a folder that is missing, costs nothing ("closed"); heroes
who do not come cost the wait ("nobody").
"""

import json, subprocess, sys, time, uuid
from contextlib import contextmanager
from pathlib import Path

FRESH = 5  # seconds: the game touches `open` about once a second while the heroes can take an errand


@contextmanager
def errand(folder, kind, wait=30):
    how, ask = "closed", None
    try:
        folder = Path(folder)
        if time.time() - (folder / "open").stat().st_mtime <= FRESH:
            ask = folder / (uuid.uuid4().hex[:12] + ".ask")
            tmp = ask.with_suffix(".tmp")
            tmp.write_text(json.dumps(dict(kind=kind)))
            tmp.replace(ask)
            end, taken = time.time() + wait, ask.with_suffix(".taken")
            while not taken.exists() and ask.exists() and time.time() < end:
                time.sleep(0.2)
            try:
                ask.unlink()  # nobody came in time: the ask is withdrawn
                how = "nobody"
            except FileNotFoundError:  # a hero renamed it, perhaps in this very moment; or the game cleared it away
                how = "taken" if taken.exists() else "nobody"
    except OSError:
        pass
    try:
        yield how
    finally:
        if ask:
            for f in (ask, ask.with_suffix(".taken")):
                try:
                    f.unlink()
                except OSError:
                    pass


if __name__ == "__main__":
    if "--" not in sys.argv or sys.argv.index("--") != 4:
        sys.exit("usage: errand.py <errands folder> <kind> <seconds to wait> -- <command> [arguments]")
    with errand(sys.argv[1], sys.argv[2], float(sys.argv[3])) as how:
        print("errand:", how, file=sys.stderr, flush=True)
        sys.exit(subprocess.run(sys.argv[5:]).returncode)
