"""The settings, for the Desk: every setting with what it does, what config.json says and what the game runs with, and a
checked way to change the file.

Nothing here reaches into the running game. A change is checked, the file as it was is kept as a copy beside it, the new
one is written, and the game reads it at its next start. Three kinds of setting never go through the Desk, whoever holds
its key: `desk_settings` itself; a setting that holds a key or a password, which is not even shown; and, unless
`desk_settings` is "all", a setting that decides what the game runs or which folders outside its own it writes to or
clears, because whoever can change those can do as the game's user what they like."""

import collections, copy, ipaddress, json, os, re, socket, threading, time, zoneinfo
from pathlib import Path

from heroworld.desk.desk import Bad

MODES = ("view", "edit", "all")
KEEP = 10  # copies of earlier files that are kept beside config.json
# A name that says "this is a key": a telling word anywhere in it (PGPASSWORD, secretKey), or a short one that stands
# alone (api_key, X-Api-Key, but not monkey or compass). Rather one setting too many hidden than a key shown.
SECRET = re.compile(
    r"passw|pwd|passphrase|secret|token|credential|bearer|signature|private|apikey|accesskey|authoriz"
    r"|(?:^|[^a-z])(?:key|pass|passfile|auth|cookie|sig|hft)s?(?:$|[^a-z])",
    re.I,
)
CAMEL = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")  # accessKey is read as access_Key
WITH_PASSWORD = re.compile(r"://[^/\s]*@")  # anything before an @ in an address: a name alone may be the key
NAMED = re.compile(r"([\w.\-]+)\s*[=:]")  # name=value or Name: value inside a text
LONG = re.compile(r"[A-Za-z0-9_\-]{24,}")  # in an address, a long run of letters and digits is likely a key
SPOKEN = re.compile(r"\b(?:bearer|basic)\s+[\w+/=.~\-]{6,}", re.I)
GROUPS = (
    "The page",
    "The heroes' model",
    "Play",
    "Nights and dreams",
    "The Desk and its documents",
    "Watches and bosses",
    "The game's own rules",
    "Parts that need services of your own",
)
F = collections.namedtuple("F", "name group kind help lock", defaults=("",))
# kind: text, int, number, bool, list (of words or lines), json. lock: "runs" decides what the game runs, or which
# folders outside its own it writes to or clears; "file" is changed in the file only; "secret" is never shown.
FIELDS = [
    F(
        "host",
        0,
        "text",
        "The address the page is served at. 127.0.0.1: only this machine can open it. 0.0.0.0: your whole network can, and the watch page has no login.",
    ),
    F("port", 0, "int", "The port the page is served at."),
    F(
        "names",
        0,
        "list",
        "The names the game is reached by, such as hero.example.org, one on a line. By an address or as localhost it always answers.",
    ),
    F("max_viewers", 0, "int", "Open watch pages at once."),
    F(
        "viewers_each",
        0,
        "int",
        "Open watch pages at once from one address. Behind a proxy set it as high as max_viewers.",
    ),
    F(
        "model",
        1,
        "text",
        "Path of a GGUF model for the heroes. Empty, and no mind.url: the heroes follow a simple script.",
    ),
    F("mind.name", 1, "text", "What the page calls the model, such as Qwen."),
    F(
        "mind.url",
        1,
        "text",
        "Use a llama-server that already runs, such as http://127.0.0.1:8080. Nothing is started or stopped then.",
    ),
    F(
        "mind.card",
        1,
        "text",
        "PCI device id of an AMD card, such as 0x73ff: its free memory is looked at before the model starts, and the page shows its watts and warmth.",
    ),
    F(
        "mind.only_card",
        1,
        "text",
        "A word that must be in the server's list of devices. A wrong card then stops the start.",
    ),
    F("mind.not_card", 1, "text", "A word that must not be in the server's list of devices."),
    F("mind.needs_mb", 1, "int", "Card memory the model takes, in MB."),
    F("mind.port", 1, "int", "The port of the game's own model server."),
    F(
        "mind.yield_to",
        1,
        "list",
        "systemd user units of picture servers, one on a line. The heroes rest while one of them makes a picture.",
    ),
    F(
        "mind.host_file",
        1,
        "text",
        "A file that says host while the card belongs to this machine, for a card that is sometimes handed to a virtual machine.",
    ),
    F("mind.server", 1, "text", "The llama-server program of llama.cpp: a path, or a name on your PATH.", "runs"),
    F("mind.args", 1, "list", "More arguments for the server, one on a line.", "runs"),
    F("mind.env", 1, "json", "Environment for the server, such as the variables that pick a card.", "runs"),
    F(
        "big_card",
        1,
        "text",
        "PCI device id of a second, bigger card, for the morning reel, the news reels and the chat model.",
    ),
    F("speed", 2, "number", "How fast the game's waits pass: 1 as delivered, more for a trial."),
    F("run_unwatched", 2, "bool", "A real quest is played with nobody watching."),
    F("explore_unwatched", 2, "bool", "Free time is lived with nobody watching too."),
    F("roam_minutes", 2, "int", "Free time between two practice quests. 0: never roam."),
    F("practice_boss_hours", 2, "number", "How often rested, well-equipped heroes fight a practice boss. 0: never."),
    F(
        "night",
        3,
        "json",
        'Nights and dreams: {"timezone": "Europe/Lisbon"} turns them on; further keys from, to, evening, dream_minutes, reel. null: no nights.',
    ),
    F("clips", 3, "json", "Programs and models for the dream clips: sd, model, motion, backend, env.", "runs"),
    F("desk_dir", 4, "text", "The folder where the Desk keeps its texts, films and database.", "runs"),
    F("backup_dir", 4, "text", "A folder, best on another disk, for the nightly backups. Empty: none.", "runs"),
    F(
        "local_links",
        4,
        "bool",
        "May Read into it on the Desk open an address inside your own network or on this machine?",
        "file",
    ),
    F(
        "pdf_python",
        4,
        "text",
        "A Python that has pypdf, for PDFs on the Desk. Empty: the one the game runs on.",
        "runs",
    ),
    F(
        "ocr",
        4,
        "json",
        "An OCR model that reads PDF pages from their pictures. See the manual, Reading the pages with an OCR model.",
        "runs",
    ),
    F(
        "desk_settings",
        4,
        "text",
        "What this page may do: view (read only), edit, or all (also the settings that name a program).",
        "file",
    ),
    F(
        "wards",
        5,
        "text",
        "A file like wards.example.json that lists the services the heroes guard. Empty: no bosses from outages.",
        "runs",
    ),
    F("wards_repair", 5, "bool", "May the heroes restart a listed service that is down?", "runs"),
    F("disks", 5, "list", "The folders whose free space a report names, one on a line."),
    F("ntfy", 5, "text", "Where a word is sent when a boss appears.", "secret"),
    F("sites", 5, "text", "A file like sites.md with the web sites to check. Empty: none.", "runs"),
    F(
        "sites_gate",
        5,
        "json",
        "For each hero a command of yours through which a page marked `mend` in the sites file may be mended. Empty: pages are only looked at.",
        "runs",
    ),
    F("coins", 6, "json", "Rules of the purse. The manual's section names the keys."),
    F("farm", 6, "json", "Rules of the farm."),
    F("tidy", 6, "json", "Rules of tidying."),
    F("growth", 6, "json", "Rules of how the world grows."),
    F("works", 6, "json", "Rules of building and long work."),
    F("eras", 6, "json", "Rules of the eras."),
    F(
        "cataclysm",
        6,
        "json",
        "The end of a world, begun on the Desk: warn_minutes, quicker and most (percent fewer deeds in the next world).",
    ),
    F(
        "gauges",
        7,
        "json",
        "The figures of a traffic dashboard of yours, read by the heroes: url, every_hours, patience_minutes, ignore, limits.",
    ),
    F(
        "drills",
        7,
        "json",
        "The store of the dev box's drills, and the command that reaches the box: database, passfile, box.",
        "runs",
    ),
    F("errands", 7, "json", "Errands that another program on this machine may ask of the heroes: kinds, patience."),
    F(
        "ledger",
        7,
        "json",
        "A page of what the heroes finished, written to the folder ledger: every_minutes, source (a link to show), and to (user@host:folder) with url if it is copied to a server of yours. Empty: off.",
        "runs",
    ),
    F("store", 7, "text", "The address of a note store of your own. Empty: notes stay on the Desk."),
    F("arxiv", 7, "text", "The folder of your own copy of arXiv. Empty: none.", "runs"),
    F("arxiv_live", 7, "bool", "May arxiv.org itself be asked?"),
    F(
        "helper",
        7,
        "json",
        "A bigger model on another machine of yours that takes the reading and writing of studies while it is free: url (Ollama's address there), name, rest_seconds, slow_seconds, away_minutes, model. Empty: none.",
        "runs",
    ),
    F("datasets", 7, "text", "A JSON file that lists your datasets.", "runs"),
    F("gatekeeper", 7, "text", "The folder of a gatekeeper in front of your chat model. Empty: off.", "runs"),
    F("chat_asks_a_day", 7, "int", "How often in a day a hero may ask your chat model. 0: never."),
    F("chat_quiet_minutes", 7, "int", "The chat model is asked only when nobody used it for this long."),
    F("chat_off", 7, "list", "Words in a chat model's name that rule it out, one on a line."),
    F("news_a_day", 7, "int", "News reels in a day. 0: off."),
    F("news_gap_hours", 7, "number", "Hours between two news reels."),
    F(
        "news_patience_minutes",
        7,
        "int",
        "How long a step of a news reel may wait before it is all the heroes are offered.",
    ),
    F(
        "news_card",
        7,
        "text",
        "own: a picture server on big_card, up only while a reel is made. shared: one that is always there.",
    ),
    F("news_pictures", 7, "text", "Passed to your news pipeline: where its pictures come from."),
    F("news_url", 7, "text", "The address of your news pipeline."),
    F("news_output", 7, "text", "The folder where your news pipeline puts its videos.", "runs"),
    F("news_vault", 7, "text", "The folder that old videos are moved to.", "runs"),
    F("news_mount", 7, "text", "The disk the videos are on, for the sweep's free-space figure."),
    F("sweep", 7, "text", "The folder of the news pipeline whose leftovers the heroes sweep. Empty: off.", "runs"),
    F("sweep_move", 7, "bool", "Also move saved videos over 30 days old to news_vault.", "runs"),
]
BY = {f.name: f for f in FIELDS}
INSIDE = {"mind.server": "llama-server", "mind.port": 11479, "mind.needs_mb": 5300}  # delivered, where it is not empty
RANGE = {"port": (1, 65535), "mind.port": (1, 65535), "max_viewers": (1, 10000), "viewers_each": (1, 10000)}
WHY = dict(
    file="File only.",
    secret="File only: it holds a key or a password, so it is not shown here.",
    runs="File only: it decides what the game runs or which folders it changes.",
    view='"desk_settings" in config.json is "view": this page only shows.',
)


def holds_secret(v):
    """Is there a key or a password in it? A name that says so at any depth; an address with a password, or with a part
    like ?token=; a variable like API_KEY=; an argument like --api-key, whose value is the next one; "Bearer ..."."""
    if isinstance(v, dict):
        return any(says_secret(str(k)) or holds_secret(x) for k, x in v.items())
    if isinstance(v, list):
        return any(holds_secret(x) or isinstance(x, str) and x.startswith("-") and says_secret(x) for x in v)
    if not isinstance(v, str):
        return False
    if WITH_PASSWORD.search(v) or SPOKEN.search(v) or any(says_secret(n) for n in NAMED.findall(v)):
        return True
    return "://" in v and any(re.search(r"\d", run) and re.search(r"[A-Za-z]", run) for run in LONG.findall(v))


def says_secret(name):
    return bool(SECRET.search(CAMEL.sub("_", name)))


def get(cfg, name):
    top, _, sub = name.partition(".")
    v = cfg.get(top)
    if not sub:
        return v
    return v.get(sub) if isinstance(v, dict) else None


def clean(f, v, delivered):
    """The value as it goes into the file, or Bad with what it has to be."""
    inside, no = "." in f.name, lambda what: Bad(f"`{f.name}`: {what}")
    if v is None and (inside or delivered is None):
        return None
    if f.kind == "bool":
        if not isinstance(v, bool):
            raise no("yes or no.")
    elif f.kind in ("int", "number"):
        if isinstance(v, bool) or not isinstance(v, (int, float) if f.kind == "number" else int):
            raise no("a whole number." if f.kind == "int" else "a number.")
        low, high = RANGE.get(f.name, (0, 10**9))
        if not low <= v <= high or f.name == "speed" and v <= 0:
            raise no(
                f"from {low} to {high}." if f.name in RANGE else "more than 0." if f.name == "speed" else "0 or more."
            )
    elif f.kind == "text":
        if not isinstance(v, str) or len(v) > 2000 or re.search(r"[\x00-\x1f\x7f]", v):
            raise no("one line of text.")
        v = v.strip()
    elif f.kind == "list":
        if (
            not isinstance(v, list)
            or len(v) > 200
            or not all(
                isinstance(x, str) and 0 < len(x.strip()) <= 500 and not re.search(r"[\x00-\x1f\x7f]", x) for x in v
            )
        ):
            raise no("a list of lines of text.")
        v = [x.strip() for x in v]
    else:
        if not isinstance(v, dict) or len(json.dumps(v)) > 100_000:
            raise no("a JSON object, in braces." + (" Or null." if delivered is None else ""))
    if holds_secret(v):
        raise no("a key or a password does not go through the Desk. Put it into config.json yourself.")
    return None if inside and v in ("", [], {}) else v


class Panel:
    def __init__(self, root, delivered, running, born=0.0):
        self.file = Path(root) / "config.json"
        self.delivered, self.running, self.born = delivered, running, born
        self.mode = running.get("desk_settings")
        if self.mode not in MODES:
            raise SystemExit(f"config.json: desk_settings is one of {', '.join(MODES)}.")
        self.lock = threading.Lock()

    def given(self):
        try:
            g = json.loads(self.file.read_text()) if self.file.exists() else {}
        except (OSError, ValueError):
            g = None
        if not isinstance(g, dict):
            raise Bad("config.json cannot be read as it is now. Mend it by hand, or put a copy back.")
        return g

    def as_delivered(self, name):
        if "." in name:
            return INSIDE.get(name, {"text": "", "list": [], "json": {}}.get(BY[name].kind))
        return self.delivered[name]

    def locked(self, f, given):
        if f.lock == "file":
            return "file"
        if f.lock == "secret" or holds_secret(get(given, f.name)) or holds_secret(get(self.running, f.name)):
            return "secret"
        return "view" if self.mode == "view" else "runs" if f.lock == "runs" and self.mode != "all" else ""

    def models(self, given):
        """The GGUF files beside the model in use, to pick from."""
        try:
            d = Path(given.get("model") or self.running.get("model") or "").parent
            return sorted(str(p) for p in d.glob("*.gguf") if "mmproj" not in p.name)[:60] if str(d) != "." else []
        except OSError:
            return []

    def overview(self, restart=None):
        given = self.given()
        groups = [dict(name=g, fields=[]) for g in GROUPS]
        for f in FIELDS:
            lock, here, runs, as_d = (
                self.locked(f, given),
                get(given, f.name),
                get(self.running, f.name),
                self.as_delivered(f.name),
            )
            row = dict(name=f.name, kind=f.kind, help=f.help, lock=lock, why=WHY.get(lock, ""), set=here is not None)
            row["waits"] = (as_d if here is None else here) != (
                as_d if runs is None else runs
            )  # in the file, not yet in the game
            if lock != "secret":
                row.update(delivered=as_d, value=as_d if here is None else here)
                if f.name == "model" and not lock:
                    row["choices"] = self.models(given)
            groups[f.group]["fields"].append(row)
        return dict(
            mode=self.mode,
            groups=groups,
            born=self.born,
            restart=restart or dict(state="idle"),
            waits=[r["name"] for g in groups for r in g["fields"] if r["waits"]],
            copies=len(self.copies()),
        )

    def copies(self):
        return sorted(self.file.parent.glob("config.json.before-*"))

    def save(self, changes):
        """`changes`: name to value. All of it is checked first; then the old file is copied and the new one put in its place."""
        if not isinstance(changes, dict) or not changes or len(changes) > len(FIELDS):
            raise Bad("Nothing to save.")
        with self.lock:
            given = self.given()
            new = copy.deepcopy(given)
            for name, v in changes.items():
                f = BY.get(name)
                if not f:
                    raise Bad(f"`{str(name)[:60]}` is not a setting.")
                lock = self.locked(f, given)
                if lock:
                    raise Bad(f"`{name}`: {WHY[lock]}")
                as_d = self.as_delivered(name)
                v = clean(f, v, as_d)
                top, _, sub = name.partition(".")
                if sub:
                    d = dict(new.get(top) or {})
                    d.pop(sub, None) if v is None else d.update({sub: v})
                    new.pop(top, None) if not d and top not in given else new.update({top: d})
                elif v == as_d and top not in given:
                    new.pop(top, None)
                else:
                    new[top] = v
            self.together(new)
            if new == given:
                return False
            old = self.file.read_bytes() if self.file.exists() else None
            if old is not None:
                stamp = time.strftime("%Y%m%d-%H%M%S", time.gmtime())
                n = sum(c.name.startswith(f"config.json.before-{stamp}") for c in self.copies())  # two in one second
                self.write(self.file.with_name(f"config.json.before-{stamp}" + (f"-{n + 1}" if n else "")), old)
                for c in self.copies()[:-KEEP]:
                    c.unlink()
            self.write(self.file, (json.dumps(new, indent=2) + "\n").encode())
            return True

    def together(self, new):
        """What only shows with the settings side by side: an address that can be served, a time zone there is."""
        cfg = dict(self.delivered, **new)
        host, port = cfg["host"], cfg["port"]
        if (host, port) != (self.running.get("host"), self.running.get("port")):
            try:
                if host != "localhost":
                    ipaddress.ip_address(host)  # a name would be looked up, and by whom is not ours to choose
            except ValueError:
                raise Bad("`host`: an address of this machine, such as 127.0.0.1 or 0.0.0.0.")
            try:
                with socket.socket(socket.AF_INET6 if ":" in host else socket.AF_INET) as s:
                    s.bind((host, port if port != self.running.get("port") else 0))
            except (OSError, OverflowError) as e:
                raise Bad(
                    f"`host`, `port`: nothing can be served at {host}:{port} on this machine ({getattr(e, 'strerror', None) or e})."
                )
        zone = (cfg["night"] or {}).get("timezone")
        if zone is not None:
            try:
                zoneinfo.ZoneInfo(zone)
            except Exception:
                raise Bad(f'`night`: there is no time zone "{str(zone)[:60]}". One like Europe/Lisbon.')
        if cfg["news_card"] not in ("own", "shared"):
            raise Bad("`news_card`: own or shared.")

    def write(self, f, data):
        """Readable by the owner only, and whole or not at all."""
        tmp = f.with_name(f.name + ".tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "wb") as o:
            o.write(data)
            o.flush()
            os.fsync(o.fileno())
        os.replace(tmp, f)
