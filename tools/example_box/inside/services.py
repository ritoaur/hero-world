"""The four small programs of the dev box: a shop. `page` is what a visitor sees (https), `app` takes the orders, `store` keeps them, `worker` packs them.
They are real programs with settings, logs and ports, so that they can really break. Nothing in here is worth anything.   services.py NAME"""

import http.server, json, os, socket, socketserver, ssl, sys, time, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(os.environ.get("BOX_ROOT", "/run/box"))
DATA = ROOT / "data"
QUOTA = int(os.environ.get("BOX_QUOTA", 0))  # QUOTA: only for tests without a small disk of its own
KEYS = {
    "page": ("port", "app_port"),
    "app": ("port", "store_host", "store_port", "store_password"),
    "store": ("port", "password"),
    "worker": ("store_host", "store_port", "store_password"),
}


LAST = {}


def log(name, text):
    """One line. The same again and again is written once, so that it does not push out what came before."""
    if LAST.get(name) == text and not text.startswith("ready"):
        return
    LAST[name] = text
    with open(ROOT / "log" / f"{name}.log", "a") as f:
        f.write(time.strftime("%H:%M:%S ") + text + "\n")


def settings(name):
    """The settings of a program, checked. Raises ValueError or OSError with words that say what is wrong."""
    out = {}
    for n, line in enumerate((ROOT / "etc" / f"{name}.conf").read_text().splitlines(), 1):
        k, eq, v = (x.strip() for x in line.partition("="))
        if not line.strip():
            continue
        if not eq or k not in KEYS[name]:
            raise ValueError(f"{name}.conf line {n}: '{k}' is not a known setting")
        if k.endswith("port") and not v.isdigit():
            raise ValueError(f"{name}.conf line {n}: {k} is '{v}', which is not a number")
        out[k] = int(v) if k.endswith("port") else v
    if miss := [k for k in KEYS[name] if k not in out]:
        raise ValueError(f"{name}.conf: {miss[0]} is missing")
    return out


def used():
    return sum(f.stat().st_size for f in DATA.iterdir() if f.is_file())


def keep(path, text):
    """Writes a whole file anew, as a careful program does: first beside it, then in its place. On a full disk the old one stays."""
    if QUOTA and used() + len(text) > QUOTA:
        raise OSError(28, "No space left on device")
    t = path.with_suffix(".new")
    try:
        with open(t, "w") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(t, path)
    except OSError:
        t.unlink(missing_ok=True)
        raise


# --- store: one line of JSON in, one out ---------------------------------------------------------
class Store(socketserver.StreamRequestHandler):
    def handle(self):
        try:
            q = json.loads(self.rfile.readline(4000))
            s = self.server
            if q.get("password") != s.conf["password"]:
                log("store", "login refused: wrong password")
                a = dict(error="login refused: wrong password")
            else:
                a = getattr(self, "do_" + q["do"])(q, s.orders)
        except OSError as e:
            log("store", f"cannot write orders.json: {e.strerror}")
            a = dict(error=f"store cannot write: {e.strerror}")
        except Exception as e:
            a = dict(error=f"not understood: {type(e).__name__}")
        self.wfile.write(json.dumps(a).encode() + b"\n")

    def do_order(self, q, o):
        new = {**dict(list(o.items())[-30:]), str(q["id"])[:40]: False}
        keep(DATA / "orders.json", json.dumps(new))
        o.clear()
        o.update(new)
        return dict(ok=True)

    def do_take(self, q, o):
        n = next((k for k, done in o.items() if not done), None)
        if n:
            keep(DATA / "orders.json", json.dumps({**o, n: True}))
            o[n] = True
        return dict(ok=True, id=n)

    def do_look(self, q, o):
        return dict(ok=True, packed=o.get(str(q["id"])))


def ask(conf, **q):
    """A question to the store, from the app or the worker."""
    try:
        with socket.create_connection((conf["store_host"], conf["store_port"]), 1.5) as s:
            s.sendall(json.dumps(dict(q, password=conf["store_password"])).encode() + b"\n")
            a = json.loads(s.makefile().readline())
    except (OSError, ValueError) as e:
        raise RuntimeError(
            f"cannot reach the store at {conf['store_host']}:{conf['store_port']}: {getattr(e, 'strerror', None) or e or 'no answer'}"
        )
    if "error" in a:
        raise RuntimeError(a["error"])
    return a


class Web(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def say(self, code, d):
        b = json.dumps(d).encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)


class App(Web):
    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        i = urllib.parse.parse_qs(u.query).get("id", [""])[0][:40]
        try:
            self.say(200, ask(self.server.conf, do={"/order": "order", "/look": "look"}[u.path], id=i))
        except KeyError:
            self.say(404, dict(error="no such page"))
        except RuntimeError as e:
            log("app", str(e))
            self.say(500, dict(error=str(e)))


class Page(Web):
    def do_GET(self):
        if self.path == "/":
            return self.say(200, dict(ok=True, text="Welcome to the little shop"))
        p = self.server.conf["app_port"]
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{p}{self.path}", timeout=4) as r:
                self.say(200, json.load(r))
        except urllib.error.HTTPError as e:
            log("page", f"the app answered with error {e.code}")
            self.say(502, dict(error=f"the app answered with error {e.code}"))
        except Exception as e:
            w = getattr(e, "reason", e)
            log("page", f"the app does not answer on port {p}: {getattr(w, 'strerror', None) or w}")
            self.say(502, dict(error=f"the app does not answer on port {p}"))


class Server(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 32


def serve(name, handler, conf, tls=False):
    s = Server(("127.0.0.1", conf["port"]), handler)
    s.conf = conf
    s.orders = {}
    if name == "store" and (DATA / "orders.json").exists():
        s.orders = json.loads((DATA / "orders.json").read_text())
    if tls:
        c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        c.load_cert_chain(ROOT / "etc/page.crt", ROOT / "etc/page.key")
        s.socket = c.wrap_socket(s.socket, server_side=True, do_handshake_on_connect=False)
    log(name, f"ready on port {conf['port']}")
    s.serve_forever(0.2)


def worker(conf):
    log("worker", "ready")
    said = ""
    while True:
        (ROOT / "run/worker.beat").touch()
        try:
            n = ask(conf, do="take")["id"]
            said = ""
            if n:
                log("worker", f"packed order {n}")
        except RuntimeError as e:
            if str(e) != said:
                said = str(e)
                log("worker", said)
        time.sleep(0.25)


if __name__ == "__main__":
    name = sys.argv[1]
    if name == "old-report":
        serve_on = Server(("127.0.0.1", int(sys.argv[2])), socketserver.BaseRequestHandler)
        serve_on.serve_forever(0.2)  # a forgotten program that sits on a port
    try:
        conf = settings(name)
        if name == "worker":
            worker(conf)
        else:
            serve(name, dict(page=Page, app=App, store=Store)[name], conf, name == "page")
    except OSError as e:
        log(
            name,
            f"stopped: {e.strerror or e}"
            + (
                f": {Path(e.filename).name}"
                if e.filename
                else f" (port {conf['port']})"
                if "conf" in globals() and "port" in conf
                else ""
            ),
        )
        sys.exit(1)
    except ValueError as e:
        log(name, f"stopped: {e}")
        sys.exit(1)
