"""Hero World's code. `server.py` beside this folder starts it; README.md and MANUAL.md say how it works.

    atlas/     the land: made, kept and read
    things/    what can be owned, and the record each made thing carries
    game/      the rules of the world and the heroes' turns
    dreams/    nights, dreams and the morning reel
    outside/   where the game meets something real outside it
    desk/      the Desk, its web side and its settings
    computer/  the camp's computer: arXiv, datasets, a bigger chat model
    app.py     the game put together from the settings
    page.py    the web side: the watch page and the door to the Desk
    config.py  every setting and its value as delivered
    mind.py    the model that plays the heroes
    days.py    one calendar for everything that counts by the day
    kept.py    an answer built once for all who ask

ROOT is the game's folder: `config.json`, the map and the lived world are kept there, beside the code and not in it."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
