"""The web side: the watch page (view only) with its files, the state, the map and the films, and the door to the Desk
(desk/deskweb.py), which is behind its key. `Page.app` is the game it serves (app.py); server.py sets it."""

import ipaddress, json, re, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MOST_OPEN = 200  # connections at once; more are turned away at the door


class Page(BaseHTTPRequestHandler):
    app = None  # the game that is served: set once, at the start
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
        "/pieces3.js": ("pieces3.js", "text/javascript; charset=utf-8"),
        "/era3.js": ("era3.js", "text/javascript; charset=utf-8"),
        "/folk_pieces.js": ("folk_pieces.js", "text/javascript; charset=utf-8"),
        "/folk.js": ("folk.js", "text/javascript; charset=utf-8"),
        "/imps.js": ("imps.js", "text/javascript; charset=utf-8"),
        "/doom.js": ("doom.js", "text/javascript; charset=utf-8"),
        "/villagers.js": ("villagers.js", "text/javascript; charset=utf-8"),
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
            return name in self.app.names

    def do_GET(self):
        app = self.app
        game, web = app.game, app.web
        if not self.known():
            return web.refuse(self, 403, "The game does not know itself by this name. See `names` in MANUAL.md.")
        if self.headers.get("Transfer-Encoding") or (self.headers.get("Content-Length") or "0").strip() != "0":
            self.close_connection = True  # a GET with a body: what follows on this line is not read as a request
        p = self.path.split("?")[0]
        if p in self.FILES:
            self.reply(200, (app.root / "static" / self.FILES[p][0]).read_bytes(), self.FILES[p][1])
        elif p == "/map":
            self.reply(200, app.map_now(), "application/json")
        elif p == "/inventions":
            self.reply(200, json.dumps(game.invented()).encode(), "application/json")
        elif p == "/state":
            self.reply(200, app.state_now(), "application/json")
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
        web = self.app.web
        p = self.path.split("?")[0]
        if not self.known():
            web.refuse(self, 403, "The game does not know itself by this name. See `names` in MANUAL.md.")
        elif p.startswith("/desk/api/"):
            web.post(self, p)
        else:
            web.refuse(self, 404, "Not here.")

    def events(self):
        app = self.app
        game, viewers = app.game, app.viewers
        with app.vlock:
            mine = sum(v.client_address[0] == self.client_address[0] for v in viewers)
            if len(viewers) >= app.cfg["max_viewers"] or mine >= app.cfg["viewers_each"]:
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
                self.wfile.write(b"data: " + app.state_now() + b"\n\n")
                self.wfile.flush()
                time.sleep(0.08)
        except OSError:
            pass
        finally:
            with app.vlock:
                viewers.discard(self)
                app.last_seen = time.time()
            game.touch()


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True
    open_now, door = 0, threading.Lock()

    def process_request(self, request, client_address):
        with self.door:
            full = self.open_now >= MOST_OPEN
            self.open_now += not full
        if full:
            return self.shutdown_request(request)
        try:
            super().process_request(request, client_address)
        except Exception:
            with self.door:
                self.open_now -= 1
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            with self.door:
                self.open_now -= 1

    def handle_error(self, request, who):  # a viewer that went away is no error
        if not isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError)):
            super().handle_error(request, who)
