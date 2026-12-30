"""The Desk's health tiles: how each part that runs beside the game is doing, in one line each."""

import time
from pathlib import Path
from heroworld.desk import scrolls


def health(app):
    """For the Desk: one line for each part that runs beside the game. state is ok, wait (nothing wrong, not doing anything now), warn or off."""
    root, cfg, mind, game, desk, wards, reader = app.root, app.cfg, app.mind, app.game, app.desk, app.wards, app.reader
    out = []
    now = time.time()

    def age(t):
        s = now - t
        return (
            "never"
            if not t
            else f"{int(s // 60)} minutes ago"
            if s < 5400
            else f"{int(s // 3600)} hours ago"
            if s < 172800
            else f"{int(s // 86400)} days ago"
        )

    def row(name, f):
        try:
            state, text = f()
        except Exception as e:
            state, text = "warn", f"This could not be looked at: {repr(e)[:120]}"
        out.append(dict(name=name, state=state, text=text))

    def code():
        g = root / ".git"
        ref = (g / "HEAD").read_text().strip() if (g / "HEAD").is_file() else ""
        at = ""
        if ref.startswith("ref: "):
            f = g / ref[5:]
            at = (
                f.read_text().strip()
                if f.is_file()
                else next(
                    (l.split()[0] for l in (g / "packed-refs").read_text().splitlines() if l.endswith(" " + ref[5:])),
                    "",
                )
                if (g / "packed-refs").is_file()
                else ""
            )
        return "ok", f"Started {age(app.born)}" + (
            f", version {(at or ref)[:7]}" + (f" on {ref[5:].rsplit('/', 1)[-1]}" if ref.startswith("ref: ") else "")
            if ref
            else ""
        )

    def model():
        if app.scripted:
            return "off", "No model is set: the heroes follow a simple script."
        return ("ok" if mind.state == "awake" else "wait"), f"{mind.setup['name']}: {mind.state}" + (
            f". {mind.why}" if mind.why else ""
        )

    def ocr():
        if not reader:
            return "off", 'Not set up: documents are read by their text ("ocr" in config.json).'
        return (
            ("ok", f"{reader.s.get('name') or 'The OCR model'} is on the card, reading pages.")
            if reader.alive()
            else (
                "wait",
                f"{reader.s.get('name') or 'The OCR model'} is ready and off the card until a page is asked for.",
            )
        )

    def docs():
        t = scrolls.task(root)
        if not t:
            return "off", "Off: there is no prompt for documents, or it says use: off."
        d = scrolls.folders(root)
        held = len(list(d["held"].glob("*.json")))
        out_ = len(list((root / "quests/inbox").glob("md-*.json")))
        last = max((p.stat().st_mtime for p in d["done"].glob("*.md")), default=0)
        return (
            ("ok" if held or out_ else "wait"),
            f"{held} {'quest waits' if held == 1 else 'quests wait'}, {'one is with the heroes' if out_ else 'none is with the heroes'}; the last document was finished {age(last)}. Rest between quests: {t['rest']} minutes.",
        )

    def backup():
        if not cfg["backup_dir"]:
            return "warn", 'No backup folder is set ("backup_dir" in config.json).'
        last = max((p.stat().st_mtime for p in Path(cfg["backup_dir"]).glob("world-*.tar.gz")), default=0)
        return (
            "ok" if now - last < 93600 else "warn"
        ), f"The last nightly copy of the world and the Desk was made {age(last)}."

    def store():
        if not cfg["store"]:
            return "off", "No shared store is set: kept notes stay on the Desk."
        return ("warn", desk.trouble) if desk.trouble else ("ok", "Kept notes reach the shared store.")

    def watch():
        if not wards:
            return "off", "No services or sites are watched."
        s = wards.siege
        n = len(wards.wards) if hasattr(wards, "wards") else 0
        return (
            ("warn", f"{s['ward']['key']} is failing: {str(s.get('why', ''))[:160]}")
            if s
            else ("ok", f"{n} services and sites are watched; none is failing." if n else "Nothing is failing.")
        )

    def nights():
        if not game.dream_films:
            return "off", "Dream reels are off."
        r = game.dream_reels
        return ("ok" if r else "wait"), f"{len(r)} dream {'reel' if len(r) == 1 else 'reels'} kept" + (
            f"; the last one is of {r[-1]['id']}." if r else "."
        )

    def news():
        if not game.press:
            return "off", "News reels are off."
        return (
            "ok",
            f"{len(game.reels)} news {'reel' if len(game.reels) == 1 else 'reels'} kept. Nothing is published from here.",
        )

    def helper():
        h = app.helper
        if not h:
            return "off", "No helper on another machine is set."
        s = h.state()
        n = f"{s['done']} {'question' if s['done'] == 1 else 'questions'} answered since the start"
        if s["away"]:
            return (
                "wait",
                f"Left alone for {max(1, s['away'] // 60)} more minutes: {s['why']}. The heroes carry on themselves. {n}.",
            )
        return ("ok" if s["model"] else "wait"), (
            f"{s['model']} takes the reading and writing of studies. {n}." if s["model"] else "Not asked yet."
        )

    for name, f in (
        ("The game", code),
        ("The heroes' model", model),
        ("The OCR model", ocr),
        ("Helper for studies", helper),
        ("Documents", docs),
        ("Backup", backup),
        ("Shared store", store),
        ("Watch", watch),
        ("Dream reels", nights),
        ("News reels", news),
    ):
        row(name, f)
    return out
