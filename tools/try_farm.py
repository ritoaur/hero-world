"""A separate copy of the world to watch the farm grow in one sitting:   python3 tools/try_farm.py [pens that already stand, 0 to 4] [address] [port]
Scripted heroes, no graphics card, short days, everything outside switched off. Lives in a folder of its own that is removed at the end."""

import json, shutil, signal, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent  # the game's folder
CFG = dict(host="127.0.0.1", port=8330)  # as heroworld/config.py has them when config.json names neither
if (HERE / "config.json").exists():
    CFG.update(json.loads((HERE / "config.json").read_text()))
n = int(sys.argv[1]) if len(sys.argv) > 1 else 0
host = sys.argv[2] if len(sys.argv) > 2 else CFG["host"]
port = int(sys.argv[3]) if len(sys.argv) > 3 else 8331
if not 0 <= n <= 4 or port == CFG["port"]:
    raise SystemExit("Between 0 and 4 pens, and not on the port of the real world.")
box = Path(tempfile.mkdtemp(prefix="hero-farm-"))
game = box / "game"


def stop(*a):
    raise KeyboardInterrupt


for s in (signal.SIGTERM, signal.SIGHUP):
    signal.signal(s, stop)
p = None
try:
    game.mkdir()
    [shutil.copy(f, game) for f in [*HERE.glob("*.py"), *HERE.glob("atlas.json"), HERE / "practice.json"]]
    for d in ("heroworld", "static"):
        shutil.copytree(HERE / d, game / d, ignore=shutil.ignore_patterns("__pycache__"))
    (game / "quests").mkdir()
    if (HERE / "secrets/desk_key").exists():
        (game / "secrets").mkdir(mode=0o700)
        (game / "secrets/desk_key").symlink_to(HERE / "secrets/desk_key")  # the same key opens its Desk
    # nothing of the real one's settings but the address: no store, no backups, no services, no news, no chat model
    (game / "config.json").write_text(
        json.dumps(
            dict(
                host=host,
                port=port,
                model="",
                desk_dir="desk",
                store="",
                backup_dir="",
                arxiv="",
                arxiv_live=False,
                datasets="",
                gatekeeper="",
                chat_asks_a_day=0,
                wards="",
                sweep="",
                news_a_day=0,
                practice_boss_hours=0,
                roam_minutes=100000,
                run_unwatched=True,
                explore_unwatched=True,
                speed=2,
                farm=dict(day_hours=0.2, good_days=1),
            )
        )
    )
    ready = """
import json, sys, time; sys.path.insert(0, ".")
from heroworld.game import craft; from heroworld.game.husbandry import *; from pathlib import Path; from heroworld.game.world import Game, Script, HEROES
g = Game(Path("."), Script(), Script(), farm={}); g.nap = lambda s: None; g.did = lambda *a: None; g.walk = lambda *a: True
[g.raise_it(HEROES[0], k, (0, 0)) for k in craft.VILLAGE if not g.has(k)]
for h in HEROES: g.homes[h]["rooms"] = [dict(g.new_thing("room", (0, 0), h), name=n, level=i + 2, t=time.time()) for i, n in enumerate(("hearth room",))]
for k in list(KINDS)[:int(sys.argv[1])]:
    for h in HEROES: g.farm["lessons"][h][k] = [dict(note=c[1], tries=1, ok=True) for c in LESSONS[k]]
    p = g.farm["pens"][k] = g.new_thing(KINDS[k]["pen"], AREA, HEROES[0], plot=list(g.find_plot(k)), names=list(NAMES[k][:KINDS[k]["n"]]), fed=time.time() - 900, rounds=4, last=-1); g.fence(p)
g.pack = {k: 24 for k in ("planks", "stone", "bricks", "glass", "metal", "reeds", "sand", "clay", "berries", "vegetables", "herbs", "wood", "meal")}; g.keep_journal()"""
    subprocess.run([sys.executable, "-B", "-c", ready, str(n)], cwd=game, check=True, stdout=subprocess.DEVNULL)
    p = subprocess.Popen([sys.executable, "-B", "server.py", "--scripted"], cwd=game, stdout=subprocess.DEVNULL)
    print(f"Watch at http://{host}:{port} (ends after two hours, or with Ctrl-C)", flush=True)
    p.wait(7200)
except (KeyboardInterrupt, subprocess.TimeoutExpired):
    pass
finally:
    if p and p.poll() is None:
        p.terminate()
        p.wait(10)
    shutil.rmtree(box, ignore_errors=True)
    print("Gone again.", flush=True)
