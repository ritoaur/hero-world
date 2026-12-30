"""The Desk's web side: sign-in and the requests of static/desk.js. Everything but the empty page itself needs the key.

The key is in secrets/desk_key (made on first start, readable by the owner only). To change it: delete the file and restart; every
signed-in browser is then signed out. The cookie holds a value derived from the key, never the key."""

import hashlib, hmac, ipaddress, json, os, re, secrets, socket, time, urllib.parse, urllib.request
from pathlib import Path

from heroworld.desk import settings
from heroworld.desk.drillbook import No
from heroworld.desk.desk import Bad, MAX_FILE, extract
from heroworld.desk.workdirs import Work, link

KINDS = {
    "text/html": ".html",
    "application/xhtml+xml": ".html",
    "application/pdf": ".pdf",
    "text/plain": ".txt",
    "text/markdown": ".md",
    "application/json": ".json",
    "text/csv": ".csv",
    "application/xml": ".xml",
    "text/xml": ".xml",
}


class SameHost(urllib.request.HTTPRedirectHandler):
    """A link may send us on, but only within its own site."""

    def redirect_request(self, req, fp, code, msg, headers, new):
        if urllib.parse.urlsplit(new).netloc != urllib.parse.urlsplit(req.full_url).netloc:
            raise Bad("That link sends on to another site. Use the address it ends at.")
        return super().redirect_request(req, fp, code, msg, headers, new)


SET = ("/desk/api/settings", "/desk/api/restart")
SESSION = 90 * 86400  # a sign-in to the Desk holds this long
LOCAL_LINKS = False  # may "Read into it" open an address inside: this machine, your network? (`local_links`)


def outside(url):
    """Refuses a link that leads inside: to this machine, the network around it, or a hosting company's own service."""
    try:
        found = {a[4][0].split("%")[0] for a in socket.getaddrinfo(urllib.parse.urlsplit(url).hostname, None)}
    except (OSError, UnicodeError):
        raise Bad("That link's name is not known.")
    if not LOCAL_LINKS and any(not ipaddress.ip_address(a).is_global for a in found):
        raise Bad("That link leads into your own network. `local_links` in config.json allows such links.")


def fetch(url, most=MAX_FILE, timeout=30):
    """What is at a web address, once, because you pressed for it: (a file name for it, its bytes). Nothing in the game calls this by itself."""
    outside(url)
    try:
        with urllib.request.build_opener(SameHost, urllib.request.ProxyHandler({})).open(
            urllib.request.Request(
                url,
                headers={
                    "User-Agent": "desk-reader/1.0",
                    "Accept": "text/html,text/plain,application/pdf;q=0.9,*/*;q=0.5",
                },
            ),
            timeout=timeout,
        ) as r:
            data = r.read(most + 1)
            kind = (r.headers.get("Content-Type") or "").split(";")[0].strip().lower()
    except Bad:
        raise
    except Exception as e:
        raise Bad(f"That link could not be opened: {str(getattr(e, 'reason', e))[:120]}")
    if len(data) > most:
        raise Bad("What is at that link is over 20 MB.")
    u = urllib.parse.urlsplit(url)
    name = urllib.parse.unquote(u.path.rstrip("/").rsplit("/", 1)[-1])[:80] or u.hostname
    ext = KINDS.get(kind) or (".pdf" if data[:5] == b"%PDF-" else "")
    if ext and not name.lower().endswith(ext):
        name += ext
    return name, data


ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"


def load_key(root):
    f = Path(root) / "secrets" / "desk_key"
    f.parent.mkdir(mode=0o700, exist_ok=True)
    os.chmod(f.parent, 0o700)
    if not f.exists():
        fd = os.open(f, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as o:
            o.write("-".join("".join(secrets.choice(ALPHABET) for _ in range(5)) for _ in range(5)) + "\n")
    k = f.read_text().strip()
    if len(k) < 16:
        raise SystemExit(f"{f} is too short to be a key: delete it and start again")
    return k


class DeskWeb:
    def __init__(self, desk, key, work=None):
        self.desk = desk
        self.key = key.encode()
        self.work = work or Work(desk.root, desk)
        self.health = self.inventory = self.gauges = self.village = lambda: None
        self.drills = None  # the drills of the dev box: a drillbook.Book, or nothing
        self.settings = None  # the part "Settings": a settings.Panel, or nothing
        self.restart = dict(state="idle")  # idle, waiting (for a calm moment) or now
        self.doom = None  # the game, for the end of a world
        self.again = lambda: None  # set by the game: waits for the calm moment and starts anew

    def session(self, until):
        """The cookie of a sign-in that holds until then. Nothing is kept for it: the key and the date make it."""
        return (
            f"{until}-" + hmac.new(self.key, b"hero-world desk session 2 until %d" % until, hashlib.sha256).hexdigest()
        )

    @property
    def token(self):
        return self.session(int(time.time()) + SESSION)

    def signed_in(self, h):
        c = re.search(r"(?:^|;\s*)hw_desk=(\d{9,11})-([0-9a-f]{64})(?:;|$)", h.headers.get("Cookie") or "")
        return bool(c) and int(c[1]) > time.time() and hmac.compare_digest(f"{c[1]}-{c[2]}", self.session(int(c[1])))

    def answer(self, h, code, body, extra=None):
        h.reply(code, json.dumps(body).encode(), "application/json", extra)

    def refuse(self, h, code, why):
        h.close_connection = True
        self.answer(h, code, dict(error=why))  # the body was not read, so the connection cannot go on

    def get(self, h, path):
        if not self.signed_in(h):
            return self.refuse(h, 401, "Sign in first.")
        if path == "/desk/api/all":
            return self.answer(
                h,
                200,
                dict(
                    self.desk.overview(),
                    reels=self.reels(),
                    farm=self.farm(),
                    work=self.work.overview(),
                    heroes=self.work.heroes_view(),
                    health=self.health(),
                    gauges=self.gauges(),
                    inventory=self.inventory(),
                    village=self.village(),
                    drills=bool(self.drills),
                ),
            )
        if self.settings and path == "/desk/api/settings":
            try:
                return self.answer(h, 200, self.settings.overview(self.restart))
            except Bad as e:
                return self.answer(h, 400, dict(error=str(e)))
        if self.drills and path.startswith("/desk/api/drill"):
            return self.drill(h, path[len("/desk/api/") :])
        m = re.fullmatch(r"/desk/api/file/([a-z0-9-]{1,90})/([^/]{1,400})", path)
        if m:
            try:
                f = self.work.done_file(m[1], urllib.parse.unquote(m[2]))
            except Bad as e:
                return self.answer(h, 404, dict(error=str(e)))
            return h.reply(
                200,
                f.read_bytes(),
                "text/markdown; charset=utf-8",
                {"Content-Disposition": "attachment; filename*=UTF-8''" + urllib.parse.quote(f.name)},
            )
        m = re.fullmatch(r"/desk/api/notes/(\d{1,12})", path)
        if m:
            return self.answer(h, 200, self.desk.notes(int(m[1])))
        m = re.fullmatch(r"/desk/api/study/(\d{1,12})/([^/]{1,200})", path)
        if m:
            try:
                f = self.desk.study_file(int(m[1]), urllib.parse.unquote(m[2]))
            except Bad as e:
                return self.answer(h, 404, dict(error=str(e)))
            return h.reply(
                200,
                f.read_bytes(),
                "text/markdown; charset=utf-8",
                {"Content-Disposition": "attachment; filename*=UTF-8''" + urllib.parse.quote(f.name)},
            )
        self.answer(h, 404, dict(error="Not here."))

    def drill(self, h, path):
        """The list, one drill, or the marked ones as a file."""
        m = re.fullmatch(r"(drills)|drill/([0-9a-f-]{1,40})|drillfile/(live|trial)-([a-z]{1,12})\.jsonl", path)
        if not m:
            return self.answer(h, 404, dict(error="Not here."))
        try:
            if not m[3]:
                return self.answer(h, 200, self.drills.overview() if m[1] else self.drills.one(m[2]))
            text = self.drills.lines(m[3], m[4])
        except No as e:
            return self.answer(h, 404, dict(error=str(e)))
        name = {"Content-Disposition": f'attachment; filename="drills-{m[3]}-{m[4]}.jsonl"'}
        h.reply(200, text.encode(), "application/x-ndjson; charset=utf-8", name)

    def post(self, h, path):
        o = h.headers.get("Origin")
        if o and urllib.parse.urlsplit(o).netloc != h.headers.get("Host"):
            return self.refuse(h, 403, "Not from this page.")
        login, upload = path == "/desk/api/login", path == "/desk/api/upload"
        if not login and not self.signed_in(h):
            return self.refuse(h, 401, "Sign in first.")
        try:
            n = int(h.headers.get("Content-Length") or "")
        except ValueError:
            return self.refuse(h, 411, "Length missing.")
        if path == "/desk/api/drop":  # a document for a work directory: large, so it goes to its file piece by piece
            if n < 1 or n > 200 << 20:
                return self.refuse(h, 413, "That file is empty or over 200 MB.")
            try:
                return self.answer(
                    h,
                    200,
                    self.work.drop(
                        h.headers.get("X-Dir") or "", urllib.parse.unquote(h.headers.get("X-Name") or ""), h.rfile, n
                    ),
                )
            except Bad as e:
                return self.refuse(h, 400, str(e))
            except Exception as e:
                print("desk request failed", path, repr(e)[:300], flush=True)
                return self.refuse(h, 500, "Something went wrong. It is in the game's log.")
        if n < 0 or n > (2000 if login else MAX_FILE if upload else 13_000_000):
            return self.refuse(h, 413, "That file is over 20 MB." if upload else "Too large.")
        data = h.rfile.read(n)
        if len(data) != n:
            return self.refuse(h, 400, "The upload was cut off.")
        try:
            if upload:
                return self.answer(h, 200, self.upload(h, data))
            if (h.headers.get("Content-Type") or "").split(";")[0] != "application/json":
                return self.answer(h, 415, dict(error="JSON only."))
            b = json.loads(data)
            if not isinstance(b, dict):
                raise ValueError
            if login:
                return self.login(h, b)
            f = (
                getattr(self, "do_" + path[len("/desk/api/") :], None)
                if re.fullmatch(r"/desk/api/[a-z]+", path)
                else None
            )
            if (
                not f
                or path == "/desk/api/mark"
                and not self.drills
                or path in SET
                and not self.settings
                or path == "/desk/api/cataclysm"
                and not self.doom
            ):
                return self.answer(h, 404, dict(error="Not here."))
            self.answer(h, 200, f(b) or {})
        except (Bad, No) as e:
            self.answer(h, 400, dict(error=str(e)))
        except (ValueError, KeyError, TypeError, RecursionError):
            self.answer(h, 400, dict(error="That request could not be understood."))
        except OSError:
            raise
        except Exception as e:
            print("desk request failed", path, repr(e)[:300], flush=True)
            self.answer(h, 500, dict(error="Something went wrong. It is in the game's log."))

    def login(self, h, b):
        if not hmac.compare_digest(str(b.get("key") or "").strip().encode(), self.key):
            time.sleep(1)
            return self.answer(h, 403, dict(error="That is not the key."))
        safe = "; Secure" if (h.headers.get("X-Forwarded-Proto") or "").strip().lower() == "https" else ""
        cookie = f"hw_desk={self.token}; Path=/desk; Max-Age={SESSION}; HttpOnly; SameSite=Strict{safe}"
        self.answer(h, 200, {}, {"Set-Cookie": cookie})

    def upload(self, h, data):
        kb, name = int(h.headers.get("X-Kb") or 0), urllib.parse.unquote(h.headers.get("X-Name") or "file.txt")
        return dict(id=self.desk.add_doc(kb, name, extract(name, data)))

    def do_add(self, b):
        return dict(id=self.desk.add(b))

    def do_text(self, b):
        if not isinstance(b["text"], str):
            raise ValueError
        return dict(
            id=self.desk.add_doc(
                int(b["kb"]), b.get("name"), extract("pasted.txt", b["text"].encode("utf-8", "replace"))
            )
        )

    def do_prio(self, b):
        self.desk.set_prio(int(b["id"]), b["prio"])

    def do_review(self, b):
        self.desk.set_notes([int(i) for i in b["ids"]][:5000], b["state"])

    def do_delete(self, b):
        self.desk.delete(int(b["id"]))

    def do_prompt(self, b):
        return self.work.save(b)

    def do_back(self, b):
        self.work.reset(b)

    def do_move(self, b):
        self.work.move(b)

    def do_redo(self, b):
        return self.work.redo(b)

    def do_redoing(self, b):
        return self.work.redo(b, working=True)

    def do_heroes(self, b):
        self.work.heroes_save(b)

    def do_fetch(self, b):
        """A link of a work directory, read into a knowledge base: once, when you press for it."""
        kind, url = link(str(b["url"]))
        if kind != "web":
            raise Bad("That is a knowledge base, not a web address.")
        name, data = fetch(url)
        return dict(id=self.desk.add_doc(int(b["kb"]), name, extract(name, data)))

    def do_settings(self, b):
        """Checked, then written to config.json. The running game is not touched."""
        saved = self.settings.save(b.get("set"))
        return dict(self.settings.overview(self.restart), saved=saved)

    def do_restart(self, b):
        """A new start at the next calm moment, or no longer."""
        if self.settings.mode == "view":
            raise Bad(settings.WHY["view"])
        if b.get("cancel") not in (None, True, False):
            raise Bad("That request could not be understood.")
        if b.get("cancel") is True:
            if self.restart["state"] == "waiting":
                self.restart.update(state="idle")
        elif self.restart["state"] == "idle":
            self.restart.update(state="waiting", since=time.time(), why="")
            self.again()
        return self.settings.overview(self.restart)

    def do_cataclysm(self, b):
        """The end of the world: begun at the next calm moment, or called off, which is possible until it strikes."""
        if self.settings and self.settings.mode == "view":
            raise Bad(settings.WHY["view"])
        if b.get("off") is True:
            self.doom.doom_off()
        elif b.get("sure") is True and isinstance(b.get("kind", ""), str):
            try:
                self.doom.doom_begin(b.get("kind") or None)
            except ValueError as e:
                raise Bad(str(e))
        else:
            raise Bad("That request could not be understood.")
        return dict(end=self.doom.doom_desk())

    def do_mark(self, b):
        """Your mark on a drill of the dev box."""
        return self.drills.mark(b)

    def do_search(self, b):
        return dict(hits=self.desk.search([str(b["q"])[:300]], [int(b["kb"])], 8))
