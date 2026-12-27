"""The ledger: a page for anyone to read of what the heroes really finished. It is made from the game's own books (deeds, coins, inventions, sieges)
and shows a kind, a time and a name that the game itself made up, nothing else: never a text from the Desk, the name of a document, of a service or
of a page of yours, or what a news reel said.

It is written to ledger/ in the game's folder. With "to" in config.json it is also copied to a server of yours, into two folders there: `good`
always, and `www` only while the page at "url" shows the ledger. So a page that you broke on purpose stays broken until it is mended (sites.py),
and `good` is what a mending puts back. "ledger": {} in config.json turns it all off."""

import collections, html, json, re, subprocess, time, urllib.request
from pathlib import Path
from urllib.parse import urlsplit

MARK = "Hero World ledger"  # the words a check of the page can look for
SHOWN = 500  # entries on the page; ledger.json holds them all
TO = re.compile(r"[A-Za-z0-9][\w.@-]*:[\w./~-]+")
NAME = re.compile(r"[^\w '\-]")
NTH = ("first", "second", "third")
FROM_COINS = ("sweep", "invent", "news", "desk", "gauges", "boss")
CSS = """
body { margin: 0; background: #14201b; color: #e6e0cc; font: 15px/1.5 ui-monospace, Menlo, Consolas, monospace; }
main { max-width: 46rem; margin: 0 auto; padding: 2.5rem 1.25rem 4rem; }
h1 { color: #f2c14e; font-size: 1.5rem; margin: 0 0 .5rem; }
h2 { color: #f2c14e; font-size: 1rem; margin: 2rem 0 .5rem; border-bottom: 2px solid #2c4237; padding-bottom: .25rem; }
p { color: #b7b29f; margin: .5rem 0; }
a { color: #f2c14e; }
ul { list-style: none; margin: 0; padding: 0; }
li { display: flex; gap: .75rem; padding: .2rem 0; border-bottom: 1px solid #1d2d26; }
time { color: #7f9c8c; flex: none; }
.k { flex: none; width: 6.5rem; color: #9fd8b1; }
.sum { display: flex; flex-wrap: wrap; gap: .5rem 1.25rem; margin: 1rem 0; }
.sum b { color: #f2c14e; }
@media (max-width: 30rem) { .k { width: auto; } li { flex-wrap: wrap; gap: 0 .6rem; } li span:last-child { flex-basis: 100%; } }
"""


def rows(f):
    out = []
    try:
        for l in f.read_text().splitlines():
            try:
                out.append(json.loads(l))
            except ValueError:
                pass
    except OSError:
        pass
    return out


def clean(x, n=40):
    """A name from the game's books, with nothing in it but letters, digits, spaces, ' and -."""
    return " ".join(NAME.sub("", str(x)).split())[:n]


def told(id, made):
    """(kind for the reader, what happened) for an entry of the books, or None for what is not shown."""
    kind, _, rest = id.partition(":")
    if kind in ("build", "great"):
        what = clean(rest.partition(":")[2])
        return (
            ("Building", f"Built the {what}")
            if kind == "build"
            else ("Great work", f"Finished the great work: the {what}")
        )
    if kind == "small":
        what, _, n = rest.partition("-")
        if what in ("invent", "improve"):
            m = made.get(n.partition("-")[0]) or {}
            name = " ".join(x for x in (clean(m.get("of", "")), clean(m.get("form", ""))) if x)
            word = clean(m.get("word", ""), 20)
            called = f"{name or 'thing'}{', named ' + word if word else ''}"
            return "Invention", (f"Invented a {called}" if what == "invent" else f"Improved the {called}")
        if what == "house":
            return "Building", f"Built the {clean(n)}"
        return ("Tidying", "Tidied the land") if what == "tidy" else None
    return {
        "news": ("News", "Made a news reel"),
        "desk": ("Desk", "Finished a piece of work from the Desk"),
        "gauges": ("Gauges", "Read the gauges"),
        "sweep": ("Sweep", "Swept up the leftovers"),
        "boss": ("Outage", "Beat an outage"),
    }.get(kind)


def entries(root, eras=None, own=""):
    """Everything finished, the oldest first: dicts of t, kind, text and, where the books say it, era."""
    made = {str(r.get("n")): r for r in rows(root / "made.jsonl")}
    sieges = [s for s in rows(root / "sieges.jsonl") if s.get("end") == "won" and s.get("tries")]
    since = min((s["t"] for s in sieges), default=None)  # from then on the sieges tell of outages, each one of them
    out = {}

    def add(id, t, era=None):
        x = told(id, made)
        if not x or id in out or (x[0] == "Outage" and since is not None and t >= since):
            return
        out[id] = dict(t=t, kind=x[0], text=x[1], **({"era": (eras or {}).get(era, f"era {era}")} if era else {}))

    for d in rows(root / "deeds.jsonl"):
        add(str(d.get("id", "")), float(d.get("t", 0)), d.get("era"))
    for c in rows(root / "coins.jsonl"):
        if c.get("kind") in FROM_COINS:
            id = str(c.get("id", ""))
            add("small:invent-" + id.partition(":")[2] if c["kind"] == "invent" else id, float(c.get("t", 0)))
    for s in sieges:
        mins = max(1, round((s["t"] - s.get("began", s["t"])) / 60))
        how = f" at the {NTH[min(s['tries'], 3) - 1]} try, {mins} minute{'s' * (mins != 1)} after the alarm"
        mine = own and s.get("ward") == own
        out[f"siege:{s['t']}"] = dict(
            t=s["t"], kind="Outage", text=("Mended this very page after it broke" if mine else "Beat an outage") + how
        )
    return sorted(out.values(), key=lambda e: e["t"])


def page(found, source=""):
    """The whole page, as one file without scripts."""
    e = html.escape
    day = lambda t: time.strftime("%Y-%m-%d", time.gmtime(t))
    count = collections.Counter(x["kind"] for x in found)
    days = {}
    for x in reversed(found[-SHOWN:]):
        days.setdefault(day(x["t"]), []).append(x)
    body = "".join(
        f"<h2>{d}</h2>\n<ul>\n"
        + "".join(
            f'<li><time>{time.strftime("%H:%M", time.gmtime(x["t"]))}</time><span class="k">{e(x["kind"])}</span>'
            f"<span>{e(x['text'])}{' (' + e(x['era']) + ')' if x.get('era') else ''}</span></li>\n"
            for x in xs
        )
        + "</ul>\n"
        for d, xs in days.items()
    )
    return (
        '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{MARK}</title>\n<style>{CSS}</style>\n</head>\n<body>\n<main>\n<h1>{MARK}</h1>\n"
        "<p>Fern and Moss are two tiny heroes, played by one small language model. This is what they finished, as their game "
        "wrote it down. Times are UTC.</p>\n"
        + (
            f'<div class="sum"><span><b>{len(found)}</b> finished since {day(found[0]["t"])}</span>'
            + "".join(f"<span><b>{n}</b> {e(k)}</span>" for k, n in sorted(count.items()))
            + "</div>\n"
            if found
            else "<p>Nothing is written down yet.</p>\n"
        )
        + (f"<p>Shown: the newest {SHOWN}.</p>\n" if len(found) > SHOWN else "")
        + body
        + (f'<p><a href="{e(source, quote=True)}">The game\'s code</a></p>\n' if source else "")
        + "</main>\n</body>\n</html>\n"
    )


def run(argv, limit=90):
    try:
        r = subprocess.run(
            argv, capture_output=True, text=True, errors="replace", timeout=limit, stdin=subprocess.DEVNULL
        )
        return r.returncode == 0, (r.stdout + r.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, type(e).__name__


def shows(url):
    """Does the page there show the ledger right now?"""
    try:
        with urllib.request.urlopen(
            urllib.request.Request(url, headers={"User-Agent": "hero-world-ledger"}), timeout=10
        ) as r:
            return r.status == 200 and MARK in r.read(200_000).decode("utf-8", "replace")
    except Exception:
        return False


class Ledger:
    def __init__(
        self, root, eras=None, to="", url="", source="", every_minutes=15, run=run, shows=shows, pause=time.sleep
    ):
        if to and not TO.fullmatch(to):
            raise SystemExit('config.json: ledger "to" must look like user@host:folder')
        if url and not re.fullmatch(r"https://[\w.-]+(/[\w./~-]*)?", url):
            raise SystemExit('config.json: ledger "url" must be an https address')
        self.root, self.eras, self.to, self.url, self.source = Path(root), eras, to, url, source
        self.every, self.run, self.shows, self.pause = 60 * max(1, int(every_minutes)), run, shows, pause
        self.dir, self.stop, self.said = self.root / "ledger", False, None

    def write(self):
        """Makes the two files anew. True if they changed."""
        found = entries(self.root, self.eras, urlsplit(self.url).hostname or "")
        new = {"index.html": page(found, self.source), "ledger.json": json.dumps(found, indent=1) + "\n"}
        self.dir.mkdir(exist_ok=True)
        changed = False
        for name, text in new.items():
            f = self.dir / name
            if not f.exists() or f.read_text() != text:
                tmp = f.with_suffix(".tmp")
                tmp.write_text(text)
                tmp.replace(f)
                changed = True
        return changed

    def push(self):
        """Copies the two files over: nothing else is sent, and nothing there is removed."""
        files = [str(self.dir / n) for n in ("index.html", "ledger.json")]
        how = ["rsync", "-c", "--chmod=F644", "--timeout=30", "-e", "ssh -o BatchMode=yes -o ConnectTimeout=10"]
        out = []
        for folder in ("good", "www"):
            if folder == "www" and self.url and not self.shows(self.url):
                out.append("www left alone: the page does not show the ledger")
                continue
            ok, t = self.run(how + files + [f"{self.to}/{folder}/"])
            out.append(f"{folder} {'sent' if ok else 'not sent: ' + t[-160:]}")
        said = "; ".join(out)
        if said != self.said:
            self.said = said
            print("ledger:", said, flush=True)  # only when it changes

    def round(self):
        self.write()
        if self.to:
            self.push()

    def watch(self):
        self.pause(120)
        while not self.stop:
            t = time.time()
            try:
                self.round()
            except Exception as e:
                print("ledger round failed", repr(e), flush=True)
            while not self.stop and time.time() - t < self.every:
                self.pause(1)
