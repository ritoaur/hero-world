"""Hero World: the web page (view only), the Desk behind its key, and the world behind it. See README.md and MANUAL.md."""

import copy, ipaddress, os, re, json, signal, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from heroworld import days
from heroworld.desk import desk as desk_
from heroworld.desk import deskweb, pages, scrolls
from heroworld.outside import wards as wards_
from heroworld import ROOT
from heroworld.atlas.land import SCREENS, FIND_AT, NODES
from heroworld.outside.sweep import Broom, News
from heroworld.outside.gauges import Meter
from heroworld.outside.news import Card, Press
from heroworld.dreams.dreamreel import CLIP_ROOM
from heroworld.game.world import Game, Script, HEROES
from heroworld.mind import Mind
from heroworld.desk.desk import Desk
from heroworld.computer.papers import Papers
from heroworld.computer.data_sets import DataSets
from heroworld.computer.elder import Elder, card_busy
from heroworld.outside.wards import Wards
from heroworld.outside.sites import Sites
from heroworld.desk.deskweb import DeskWeb, load_key
from heroworld.outside.devbox import Gate
from heroworld.desk.drillbook import Book
from heroworld.outside.drills import Keeper
from heroworld.kept import Kept
from heroworld.desk.settings import Panel

# every setting there is, with its value when config.json does not name it: whatever reaches beyond this folder is off
CFG = dict(
    speed=1,
    farm={},
    tidy={},
    growth={},
    works={},
    eras={},
    night=None,
    coins={},
    sites="",
    sweep="",
    sweep_move=False,
    news_a_day=0,
    news_gap_hours=2,
    news_patience_minutes=30,
    news_card="own",
    news_pictures="",
    big_card="",
    news_output="",
    news_vault="",
    news_mount="",
    news_url="",
    wards="",
    wards_repair=False,
    disks=["/"],
    ntfy="",
    practice_boss_hours=0,
    datasets="",
    gatekeeper="",
    chat_asks_a_day=5,
    chat_quiet_minutes=10,
    chat_off=[],
    arxiv="",
    arxiv_live=False,
    desk_dir="desk",
    store="",
    backup_dir="",
    host="127.0.0.1",
    port=8330,
    model="",
    mind={},
    clips={},
    pdf_python="",
    ocr={},
    gauges={},
    drills={},
    errands={},
    run_unwatched=True,
    explore_unwatched=False,
    roam_minutes=10,
    max_viewers=30,
    viewers_each=10,
    names=[],
    local_links=False,
    desk_settings="edit",
)
DELIVERED = copy.deepcopy(CFG)
given = json.loads((ROOT / "config.json").read_text()) if (ROOT / "config.json").exists() else {}
if set(given) - set(CFG):
    raise SystemExit(
        f"config.json: {', '.join(sorted(set(given) - set(CFG)))} is not known. MANUAL.md lists the settings."
    )
CFG.update(given)
SCRIPTED = "--scripted" in sys.argv or not (CFG["model"] or CFG["mind"].get("url"))
if SCRIPTED and "--scripted" not in sys.argv:
    print(
        'No model is set in config.json, so the heroes follow a simple script. See README.md, "Give them a mind".',
        flush=True,
    )
NAMES = {str(n).strip().lower() for n in CFG["names"]} | {"localhost"}
MOST_OPEN = 200  # connections at once; more are turned away at the door
deskweb.LOCAL_LINKS = CFG["local_links"] is True
if CFG["pdf_python"]:
    desk_.PDF_PYTHON = CFG["pdf_python"]
viewers, vlock, last_seen = set(), threading.Lock(), 0.0

mind = Mind(CFG["model"], CFG["mind"], log=str(ROOT / "llama.log"))
papers = Papers(CFG["arxiv"], CFG["arxiv_live"]) if CFG["arxiv"] and Path(CFG["arxiv"], "arxiv.db").exists() else None
data = DataSets(CFG["datasets"], papers and papers.tool) if CFG["datasets"] and Path(CFG["datasets"]).exists() else None
elder = (
    Elder(
        CFG["gatekeeper"],
        quiet=60 * CFG["chat_quiet_minutes"],
        busy=lambda: card_busy(CFG["big_card"]),
        off=CFG["chat_off"],
    )
    if CFG["gatekeeper"] and CFG["chat_asks_a_day"]
    else None
)
days.use((CFG["night"] or {}).get("timezone"))
desk = Desk(
    ROOT / CFG["desk_dir"], ROOT, CFG["store"], CFG["backup_dir"] or None, papers, data, elder, CFG["chat_asks_a_day"]
)
desk.model = str(CFG["mind"].get("name", ""))
web = DeskWeb(desk, load_key(ROOT))
web.reels = lambda: game.reel_list()
web.farm = lambda: game.farm_school()
web.work.heroes_apply()  # what you changed of the heroes' prompts on the Desk
wards = (
    Wards(
        ROOT,
        mind,
        desk,
        wards_.load(ROOT / CFG["wards"]) if CFG["wards"] else (),
        ntfy=CFG["ntfy"],
        repairs=CFG["wards_repair"] is True,
        disks=CFG["disks"],
    )
    if CFG["wards"] or CFG["sites"]
    else None
)
sites = Sites(ROOT / CFG["sites"], wards) if wards and CFG["sites"] else None
game = Game(
    ROOT,
    Script() if SCRIPTED else mind,
    Script(),
    roam_minutes=CFG["roam_minutes"],
    has_time=lambda: SCRIPTED or mind.state == "awake",
    desk=desk,
    wards=wards,
    practice_hours=CFG["practice_boss_hours"],
    coins=CFG["coins"],
    farm=CFG["farm"],
    tidy=CFG["tidy"],
    growth=CFG["growth"],
    works=CFG["works"],
    eras=CFG["eras"],
    errands=CFG["errands"],
    night=CFG["night"],
    speed=CFG["speed"],
    broom=Broom(
        CFG["news_output"],
        CFG["news_vault"],
        News(CFG["news_url"]),
        CFG["sweep"],
        CFG["news_mount"],
        move=CFG["sweep_move"],
        films=ROOT / CFG["desk_dir"] / "reels",
    )
    if CFG["sweep"] in ("report", "on")
    else None,
    news=dict(
        press=Press(CFG["news_url"], CFG["news_output"], CFG["news_pictures"]),
        card=Card(
            CFG["news_card"],
            lambda: Path(CFG["gatekeeper"], "secrets/access_key").read_text().strip(),
            device=CFG["big_card"],
        ),
        films=ROOT / CFG["desk_dir"] / "reels",
        gap=CFG["news_gap_hours"],
        a_day=CFG["news_a_day"],
        patience=CFG["news_patience_minutes"],
    )
    if CFG["news_a_day"]
    else None,
    gauges=dict(
        meter=Meter(CFG["gauges"]["url"], CFG["gauges"].get("limits"), CFG["gauges"].get("ignore", ())),
        every_hours=CFG["gauges"].get("every_hours", 6),
        patience_minutes=CFG["gauges"].get("patience_minutes", 30),
    )
    if CFG["gauges"].get("url")
    else None,
    devbox=dict(
        gate=Gate(CFG["drills"]["box"]),
        ask=lambda *question: mind.ask(*question)[0],
        keeper=Keeper(ROOT, CFG["drills"].get("database", ""), CFG["drills"].get("passfile", "")),
        name=mind.setup["name"],
        **{k: CFG["drills"][k] for k in ("a_day", "hours", "gap", "wait", "run") if k in CFG["drills"]},
    )
    if CFG["drills"].get("box") and not SCRIPTED
    else None,
    reel=dict(
        films=ROOT / CFG["desk_dir"] / "dreams",
        setup=CFG["clips"],
        free=lambda: (
            (not CFG["big_card"] or Card(device=CFG["big_card"]).room() >= CLIP_ROOM << 20)
            and not (elder and elder.recent())
        ),
    )
    if (CFG["night"] or {}).get("reel") and CFG["clips"]
    else None,
)
reader = (
    pages.Reader(dict(dict(server=CFG["mind"].get("server", "llama-server")), **CFG["ocr"]), log=str(ROOT / "ocr.log"))
    if CFG["ocr"]
    else None
)  # PDF pages read by an OCR model
game.reader = reader


def watched():
    return bool(viewers) or time.time() - last_seen < 20


def real_work():
    q = game.quest
    return CFG["run_unwatched"] and (
        bool(q and not q["practice"] and game.phase == "quest") or bool(game.inbox()) or game.urgent() or game.alarm()
    )


def wanted():
    if game.phase == "night":
        return real_work() or game.dream_due() is not None  # the card sleeps too, except for a dream
    return watched() or real_work() or CFG["explore_unwatched"]


mind.wanted, mind.changed = wanted, game.touch


def build():
    return max(
        int(f.stat().st_mtime) for f in [*(ROOT / "static").iterdir()]
    )  # open pages reload when this changes; new land they fetch by themselves


BORN = time.time()


def health():
    """For the Desk: one line for each part that runs beside the game. state is ok, wait (nothing wrong, not doing anything now), warn or off."""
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
        g = ROOT / ".git"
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
        return "ok", f"Started {age(BORN)}" + (
            f", version {(at or ref)[:7]}" + (f" on {ref[5:].rsplit('/', 1)[-1]}" if ref.startswith("ref: ") else "")
            if ref
            else ""
        )

    def model():
        if SCRIPTED:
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
        t = scrolls.task(ROOT)
        if not t:
            return "off", "Off: there is no prompt for documents, or it says use: off."
        d = scrolls.folders(ROOT)
        held = len(list(d["held"].glob("*.json")))
        out_ = len(list((ROOT / "quests/inbox").glob("md-*.json")))
        last = max((p.stat().st_mtime for p in d["done"].glob("*.md")), default=0)
        return (
            ("ok" if held or out_ else "wait"),
            f"{held} {'quest waits' if held == 1 else 'quests wait'}, {'one is with the heroes' if out_ else 'none is with the heroes'}; the last document was finished {age(last)}. Rest between quests: {t['rest']} minutes.",
        )

    def backup():
        if not CFG["backup_dir"]:
            return "warn", 'No backup folder is set ("backup_dir" in config.json).'
        last = max((p.stat().st_mtime for p in Path(CFG["backup_dir"]).glob("world-*.tar.gz")), default=0)
        return (
            "ok" if now - last < 93600 else "warn"
        ), f"The last nightly copy of the world and the Desk was made {age(last)}."

    def store():
        if not CFG["store"]:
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

    for name, f in (
        ("The game", code),
        ("The heroes' model", model),
        ("The OCR model", ocr),
        ("Documents", docs),
        ("Backup", backup),
        ("Shared store", store),
        ("Watch", watch),
        ("Dream reels", nights),
        ("News reels", news),
    ):
        row(name, f)
    return out


web.health = health
web.settings = Panel(
    ROOT, DELIVERED, CFG, BORN
)  # the Desk's part "Settings": it changes config.json, never the running game
web.inventory = lambda: game.inventory()
web.gauges = lambda: game.gauges_desk()
if CFG["drills"].get("database"):  # the dev box: its drills are looked at on the Desk
    web.drills = Book(CFG["drills"]["database"], CFG["drills"].get("passfile", ""))


def busy():
    """What a new start would cut short, in a few words. Nothing: it is a calm moment, free time or rest with no boss and no news reel in the making."""
    s = game.state()
    stage = ((getattr(game, "paper", None) or {}).get("cur") or {}).get("stage")
    if s.get("boss") or s["phase"] == "boss":
        return "a boss is being fought"
    if s["phase"] not in ("roam", "rest"):
        return "the heroes sleep" if s["phase"] == "night" else "the heroes are on a quest"
    return "" if stage in (None, "check", "judge", "choose") else "a news reel is being made"


def snapshot():
    s = game.state()
    s["build"] = build()
    s["mind"] = dict(
        name=mind.setup["name"], state="scripted" if SCRIPTED else mind.state, why=mind.why, card=mind.card
    )
    s["viewers"] = len(viewers)
    return s


def world_map():
    with game.cond:
        return json.dumps(
            dict(
                areas=len(SCREENS),
                screens=[
                    dict(at=cr, era=s.get("era", 0), **{k: s[k] for k in ("name", "biome", "rows", "objects")})
                    for cr, s in SCREENS.items()
                ],
                finds=FIND_AT,
                nodes=NODES,
            )
        ).encode()


# Built once for each change of the game, for everyone who asks: see kept.py. The clock in the state is a quarter of a
# second old at most.
state_now = Kept(
    lambda: json.dumps(snapshot()).encode(),
    lambda: (game.ver, len(viewers), mind.state, mind.why, mind.card),
    age=0.25,
    least=0.04,
)
map_now = Kept(world_map, lambda: (game.ver, len(SCREENS)), least=0.5)


class Page(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 30

    def log_message(self, *a):
        pass

    def reply(self, code, body, kind, extra=None):
        self.send_response(code)
        for k, v in {
            "Content-Type": kind,
            "Content-Length": len(body),
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "SAMEORIGIN",
            "Referrer-Policy": "same-origin",
            **(extra or {}),
            "Content-Security-Policy": "default-src 'none'; form-action 'self'; base-uri 'none'; frame-ancestors 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; media-src 'self'",
        }.items():
            self.send_header(k, str(v))
        self.end_headers()
        self.wfile.write(body)

    FILES = {
        "/": ("index.html", "text/html; charset=utf-8"),
        "/art.js": ("art.js", "text/javascript; charset=utf-8"),
        "/era1.js": ("era1.js", "text/javascript; charset=utf-8"),
        "/pieces.js": ("pieces.js", "text/javascript; charset=utf-8"),
        "/era2.js": ("era2.js", "text/javascript; charset=utf-8"),
        "/folk_pieces.js": ("folk_pieces.js", "text/javascript; charset=utf-8"),
        "/folk.js": ("folk.js", "text/javascript; charset=utf-8"),
        "/imps.js": ("imps.js", "text/javascript; charset=utf-8"),
        "/game.js": ("game.js", "text/javascript; charset=utf-8"),
        "/desk": ("desk.html", "text/html; charset=utf-8"),
        "/desk.js": ("desk.js", "text/javascript; charset=utf-8"),
        "/desk.css": ("desk.css", "text/css; charset=utf-8"),
        "/drills.js": ("drills.js", "text/javascript; charset=utf-8"),
        "/drills.css": ("drills.css", "text/css; charset=utf-8"),
        "/settings.js": ("settings.js", "text/javascript; charset=utf-8"),
        "/settings.css": ("settings.css", "text/css; charset=utf-8"),
        "/style.css": ("style.css", "text/css; charset=utf-8"),
    }

    def known(self):
        """Asked for by an address, or by one of the game's own names? A page elsewhere whose name was pointed here gets nothing."""
        h = (self.headers.get("Host") or "").strip().lower()
        name = h[1:].split("]")[0] if h.startswith("[") else h.rsplit(":", 1)[0] if h.count(":") == 1 else h
        try:
            ipaddress.ip_address(name)
            return True
        except ValueError:
            return name in NAMES

    def do_GET(self):
        if not self.known():
            return web.refuse(self, 403, "The game does not know itself by this name. See `names` in MANUAL.md.")
        if self.headers.get("Transfer-Encoding") or (self.headers.get("Content-Length") or "0").strip() != "0":
            self.close_connection = True  # a GET with a body: what follows on this line is not read as a request
        p = self.path.split("?")[0]
        if p in self.FILES:
            self.reply(200, (ROOT / "static" / self.FILES[p][0]).read_bytes(), self.FILES[p][1])
        elif p == "/map":
            self.reply(200, map_now(), "application/json")
        elif p == "/inventions":
            self.reply(200, json.dumps(game.invented()).encode(), "application/json")
        elif p == "/state":
            self.reply(200, state_now(), "application/json")
        elif p == "/events":
            self.events()
        elif p.startswith("/desk/api/"):
            web.get(self, p)
        elif m := re.fullmatch(r"/backdrop/([\d-]{17})/(\d)\.png", p):
            b = game.backdrop(m[1], int(m[2]))
            self.reply(200, b, "image/png") if b else self.reply(404, b"not here", "text/plain")
        elif p.startswith("/reels/") and p.endswith(".mp4"):
            self.film(game.reel_file(p[7:-4]))
        elif p.startswith("/dreams/") and p.endswith(".mp4"):
            self.film(game.dream_film(p[8:-4]))
        else:
            self.reply(404, b"not here", "text/plain")

    def film(self, f):
        """A finished reel, whole or the part the player asks for."""
        if not f:
            return self.reply(404, b"not here", "text/plain")
        n = f.stat().st_size
        m = re.fullmatch(r"bytes=(\d{0,15})-(\d{0,15})", self.headers.get("Range") or "")
        a, b = 0, n - 1
        if m and (m[1] or m[2]):
            a, b = (int(m[1]), min(int(m[2] or n - 1), n - 1)) if m[1] else (max(0, n - int(m[2])), n - 1)
            if a > b:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{n}")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
        else:
            m = None
        self.send_response(206 if m else 200)
        for k, v in {
            "Content-Type": "video/mp4",
            "Content-Length": b - a + 1,
            "Accept-Ranges": "bytes",
            "Cache-Control": "private, max-age=86400",
            "X-Content-Type-Options": "nosniff",
            **({"Content-Range": f"bytes {a}-{b}/{n}"} if m else {}),
        }.items():
            self.send_header(k, str(v))
        self.end_headers()
        try:
            with open(f, "rb") as s:
                s.seek(a)
                left = b - a + 1
                while left > 0 and (d := s.read(min(left, 1 << 18))):
                    self.wfile.write(d)
                    left -= len(d)
        except OSError:
            self.close_connection = True

    def do_POST(self):
        p = self.path.split("?")[0]
        if not self.known():
            web.refuse(self, 403, "The game does not know itself by this name. See `names` in MANUAL.md.")
        elif p.startswith("/desk/api/"):
            web.post(self, p)
        else:
            web.refuse(self, 404, "Not here.")

    def events(self):
        global last_seen
        with vlock:
            mine = sum(v.client_address[0] == self.client_address[0] for v in viewers)
            if len(viewers) >= CFG["max_viewers"] or mine >= CFG["viewers_each"]:
                return self.reply(503, b"too many viewers", "text/plain")
            viewers.add(self)
        game.touch()
        try:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True
            seen = -1
            while not game.stop:
                with game.cond:
                    if game.ver == seen:
                        game.cond.wait(2)
                    seen = game.ver
                self.wfile.write(b"data: " + state_now() + b"\n\n")
                self.wfile.flush()
                time.sleep(0.08)
        except OSError:
            pass
        finally:
            with vlock:
                viewers.discard(self)
                last_seen = time.time()
            game.touch()


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True
    open_now = 0

    def process_request(self, request, client_address):
        with vlock:
            full = self.open_now >= MOST_OPEN
            self.open_now += not full
        if full:
            return self.shutdown_request(request)
        try:
            super().process_request(request, client_address)
        except Exception:
            with vlock:
                self.open_now -= 1
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            with vlock:
                self.open_now -= 1

    def handle_error(self, request, who):  # a viewer that went away is no error
        if not isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError)):
            super().handle_error(request, who)


if __name__ == "__main__":
    for h in HEROES:
        threading.Thread(target=game.hero_loop, args=(h,), daemon=True).start()
    threading.Thread(target=game.hook_loop, daemon=True).start()
    threading.Thread(
        target=scrolls.watch,
        args=(ROOT, lambda: game.stop, lambda: not (game.night_due() or game.evening() or game.alarm())),
        kwargs=dict(reader=reader),
        daemon=True,
    ).start()  # documents wait while the heroes sleep or fight
    if elder:
        threading.Thread(target=elder.watch, daemon=True).start()
    if wards:
        threading.Thread(target=wards.watch, daemon=True).start()
    if sites:
        threading.Thread(target=sites.watch, daemon=True).start()
    if game.dream_films:
        threading.Thread(target=game.dream_loop, daemon=True).start()
    if game.press:
        threading.Thread(target=game.news_loop, daemon=True).start()
    st = threading.Thread(target=desk.sync_loop, daemon=True)
    st.start()
    threading.Thread(target=game.direct, args=(wanted,), daemon=True).start()
    mt = threading.Thread(target=mind.run, daemon=True)
    if not SCRIPTED:
        mt.start()
    srv = Server((CFG["host"], CFG["port"]), Page)

    def bye(*a):
        if a:  # asked from outside to stop: then it stops, whatever the Desk was waiting for
            web.restart.update(state="stop")
        threading.Thread(target=srv.shutdown, daemon=True).start()

    def again(since):
        """Asked for on the Desk: a new start with the settings as config.json has them now, at the next calm moment.
        `since`: the asking this one belongs to; called off and asked again, the earlier one ends."""
        time.sleep(1)  # the answer to the one who asked goes out first
        mine = lambda: web.restart["state"] == "waiting" and web.restart.get("since") == since and not game.stop
        while mine():
            why = busy()
            with vlock:
                if not mine():
                    return
                web.restart["why"] = why
                if not why:
                    web.restart["state"] = "now"
                    return bye()
            time.sleep(1 if CFG["speed"] > 1 else 5)

    web.again = lambda: threading.Thread(target=again, args=(web.restart.get("since"),), daemon=True).start()

    signal.signal(signal.SIGTERM, bye)
    signal.signal(signal.SIGINT, bye)
    print(f"Hero World on http://{CFG['host']}:{CFG['port']}", "(scripted)" if SCRIPTED else "", flush=True)
    srv.serve_forever()
    game.stop = mind.closing = desk.stop = True
    if elder:
        elder.stop = True
    if reader:
        reader.close()
    if wards:
        wards.stop = True
    if sites:
        sites.stop = True
    game.touch()
    st.join(3)
    if not SCRIPTED:
        mt.join(8)
    if web.restart["state"] == "now":
        srv.server_close()
        mind.halt("restart")  # no model server may outlive this program: the new one starts its own
        print("Starting anew, as asked on the Desk.", flush=True)
        os.execv(sys.executable, [sys.executable, *(getattr(sys, "orig_argv", None) or ["", *sys.argv])[1:]])
