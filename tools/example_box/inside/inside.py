"""Works inside the dev box: sets it up, breaks it, looks, repairs, checks. One JSON question on stdin, one JSON answer on stdout.
Every look and every repair there is stands in LOOKS and ACTS; names and values are checked here, whoever asks."""

import json, os, random, re, shutil, signal, ssl, subprocess, sys, time, urllib.request
from pathlib import Path
import services
from services import DATA, KEYS, QUOTA, ROOT

BASE = int(os.environ.get("BOX_BASE", 5400))
PORT = dict(page=BASE + 43, app=BASE + 20, store=BASE)
NAMES = tuple(KEYS)
FILES = tuple(f"{n}.conf" for n in NAMES) + ("page.crt", "page.key")
HERE = Path(__file__).parent
conf = lambda n: ROOT / "etc" / f"{n}.conf"


# --- programs ----------------------------------------------------------------------------------------
def pid(name):
    """The program's number if it lives. A dead one that nobody has collected yet does not count."""
    try:
        p = int((ROOT / "run" / f"{name}.pid").read_text())
        os.kill(p, 0)
    except (OSError, ValueError):
        return None
    try:
        return None if Path(f"/proc/{p}/stat").read_text().rsplit(")", 1)[1].split()[0] == "Z" else p
    except OSError:
        return p if not Path("/proc").exists() else None


def start(name, *a):
    if pid(name):
        return f"{name} is running already"
    p = subprocess.Popen(
        [sys.executable, str(HERE / "services.py"), name, *map(str, a)],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
        env=dict(os.environ),
    )
    (ROOT / "run" / f"{name}.pid").write_text(str(p.pid))
    t = time.time() + 4
    while time.time() < t:
        if p.poll() is not None:
            return f"{name} did not stay up. Its last words: {(tail(name, 1) or ['nothing'])[0]}"
        if name == "old-report" and time.time() > t - 3.6 or name in NAMES and any("ready" in x for x in tail(name, 1)):
            return f"{name} is running"
        time.sleep(0.05)
    return f"{name} was started"


def stop(name):
    p = pid(name)
    if not p:
        return f"{name} was not running"
    os.kill(p, signal.SIGKILL)
    t = time.time() + 3
    while time.time() < t and pid(name):
        try:
            os.waitpid(p, os.WNOHANG)
        except ChildProcessError:
            pass
        time.sleep(0.03)
    (ROOT / "run" / f"{name}.pid").unlink(missing_ok=True)
    return f"{name} is stopped"


def restart(name):
    stop(name)
    return start(name)


def tail(name, n):
    try:
        return (ROOT / "log" / f"{name}.log").read_text().splitlines()[-n:]
    except OSError:
        return []


def put(name, **k):
    c = dict(x.split(" = ", 1) for x in conf(name).read_text().splitlines())
    c.update({a: str(b) for a, b in k.items()})
    conf(name).write_text("".join(f"{a} = {b}\n" for a, b in c.items()))


def certificate(old=False):
    when = (
        ("20250101000000Z", "20250401000000Z")
        if old
        else (
            time.strftime("%Y%m%d%H%M%SZ", time.gmtime(time.time() - 60)),
            time.strftime("%Y%m%d%H%M%SZ", time.gmtime(time.time() + 90 * 86400)),
        )
    )
    r = subprocess.run(
        [
            os.environ.get("BOX_OPENSSL", "openssl"),
            "req",
            "-x509",
            "-newkey",
            "ec",
            "-pkeyopt",
            "ec_paramgen_curve:prime256v1",
            "-nodes",
            "-keyout",
            str(ROOT / "etc/page.key"),
            "-out",
            str(ROOT / "etc/page.crt"),
            "-subj",
            "/CN=shop.test",
            "-addext",
            "subjectAltName=DNS:shop.test",
            "-not_before",
            when[0],
            "-not_after",
            when[1],
        ],
        capture_output=True,
        text=True,
    )
    if r.returncode:
        raise RuntimeError("no certificate: " + r.stderr[-200:])


def setup():
    """Everything new and in order."""
    [stop(n) for n in (*NAMES, "old-report")]
    for d in ("etc", "log", "run", "data"):
        (ROOT / d).mkdir(parents=True, exist_ok=True)
        for f in (ROOT / d).iterdir():
            f.unlink()
    pw = "shop-" + "".join(random.SystemRandom().choices("abcdefghjkmnpqrstuvwxyz23456789", k=6))
    st = dict(store_host="127.0.0.1", store_port=PORT["store"], store_password=pw)
    for n, c in dict(
        page=dict(port=PORT["page"], app_port=PORT["app"]),
        app=dict(port=PORT["app"], **st),
        store=dict(port=PORT["store"], password=pw),
        worker=st,
    ).items():
        conf(n).write_text("".join(f"{a} = {b}\n" for a, b in c.items()))
    note(pw)
    certificate()
    [start(n) for n in ("store", "app", "page", "worker")]
    return check()


def note(pw):
    (ROOT / "etc/note.txt").write_text(
        f"Notes of the shop's keeper\n- page listens on {PORT['page']} and asks app on {PORT['app']}; "
        f"app and worker ask store on 127.0.0.1:{PORT['store']}\n- the password of store is {pw}; app and worker both need it\n"
        "- programs read their settings only when they start\n- old logs in the data folder may be deleted\n"
    )


# --- does it work? ------------------------------------------------------------------------------------------
def visit(path):
    c = ssl.create_default_context(cafile=str(ROOT / "etc/page.crt"))
    c.check_hostname = False
    try:
        with urllib.request.urlopen(f"https://127.0.0.1:{PORT['page']}{path}", timeout=5, context=c) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return json.load(e)
    except Exception as e:
        w = getattr(e, "reason", e)
        return dict(
            error=getattr(w, "verify_message", None)
            and f"the browser warns: {w.verify_message}"
            or f"the page does not open: {getattr(w, 'strerror', None) or w}"
        )


def check():
    """The whole way of an order, as a visitor goes it: the page opens, the order is taken, the worker packs it."""
    n = "o" + "".join(random.SystemRandom().choices("0123456789", k=6))
    for path in ("/", f"/order?id={n}"):
        if "error" in (a := visit(path)):
            return dict(good=False, seen=a["error"])
    t = time.time() + 2.5
    while time.time() < t:
        if (a := visit(f"/look?id={n}")).get("packed"):
            return dict(good=True, seen="the page opens, an order is taken and packed")
        time.sleep(0.1)
    return dict(good=False, seen=a.get("error") or "the page opens and takes an order, but nobody packs it")


# --- looks -----------------------------------------------------------------------------------------------------
def size(n):
    return f"{n / 1024:.0f} KB"


def look_status(_):
    beat = ROOT / "run/worker.beat"
    out = [f"{n}: {'running' if pid(n) else 'STOPPED'}" for n in NAMES]
    if pid("worker") and beat.exists():
        out[-1] += f", last sign of life {time.time() - beat.stat().st_mtime:.0f} seconds ago"
    return "\n".join(out)


def look_disk(_):
    if QUOTA:
        total, free = QUOTA, max(0, QUOTA - services.used())
    else:
        d = shutil.disk_usage(DATA)
        total, free = d.total, d.free
    return f"data folder: {size(total)}, free {size(free)}\n" + "\n".join(
        f"{f.name}: {size(f.stat().st_size)}" for f in sorted(DATA.iterdir(), key=lambda f: -f.stat().st_size)[:8]
    )


def look_ports(_):
    return "\n".join(
        f"port {p}: {'old-report, a forgotten program' if n == 'app' and pid('old-report') else n if pid(n) else 'nobody'}"
        for n, p in PORT.items()
    )


def look_files(_):
    return "\n".join(
        f"{f}: {'readable' if (ROOT / 'etc' / f).stat().st_mode & 0o400 else 'NOBODY may read it'}" for f in FILES
    )


def look_certificate(_):
    r = subprocess.run(
        [os.environ.get("BOX_OPENSSL", "openssl"), "x509", "-in", str(ROOT / "etc/page.crt"), "-noout", "-dates"],
        capture_output=True,
        text=True,
    )
    return (
        r.stdout.strip().replace("notBefore=", "valid from ").replace("notAfter=", "valid until ") or "cannot be read"
    ) + time.strftime("\ntoday is %b %d %H:%M:%S %Y GMT", time.gmtime())


def look_settings(n):
    try:
        return conf(n).read_text().strip()
    except OSError as e:
        return f"{n}.conf: {e.strerror}"


LOOKS = dict(
    status=look_status,
    log=lambda n: "\n".join(tail(n, 8)) or "empty",
    settings=look_settings,
    disk=look_disk,
    ports=look_ports,
    files=look_files,
    certificate=look_certificate,
    note=lambda _: (ROOT / "etc/note.txt").read_text().strip(),
    page=lambda _: check()["seen"],
)
NAMED = ("log", "settings", "start", "stop", "restart", "set")


# --- repairs --------------------------------------------------------------------------------------------------
def act_set(q):
    n, k, v = q["name"], str(q.get("key", "")), str(q.get("value", "")).strip()
    if k not in KEYS[n]:
        return f"{n} has no setting '{k[:30]}'. It has: {', '.join(KEYS[n])}"
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,40}", v):
        return "that value cannot be written there"
    try:
        put(n, **{k: v})
        return f"{n}.conf now says {k} = {v}. {n} reads it when it starts"
    except OSError as e:
        return f"{n}.conf: {e.strerror}"


def act_free_port(q):
    return stop("old-report") if pid("old-report") else "no stranger sits on any port"


def act_clear(q):
    old = list(DATA.glob("old-*.log"))
    s = sum(f.stat().st_size for f in old)
    [f.unlink() for f in old]
    return f"{len(old)} old logs deleted, {size(s)} free again" if old else "there are no old logs"


def act_rights(q):
    f = q.get("file")
    if f not in FILES:
        return f"no such file. There are: {', '.join(FILES)}"
    os.chmod(ROOT / "etc" / f, 0o600)
    return f"{f} can be read again"


def act_certificate(q):
    certificate()
    return "a new certificate is there, good for 90 days. page reads it when it starts"


ACTS = {
    "start": lambda q: start(q["name"]),
    "stop": lambda q: stop(q["name"]),
    "restart": lambda q: restart(q["name"]),
    "set": act_set,
    "free the port": act_free_port,
    "clear old logs": act_clear,
    "give the right to read": act_rights,
    "new certificate": act_certificate,
}


# --- faults ------------------------------------------------------------------------------------------------------
# Each breaks something and says what, and what mends it. That text is for the record and the Desk: the heroes never see it.
def f_stopped(r):
    n = r.choice(NAMES)
    stop(n)
    return f"{n} was stopped. Mended by: restart {n}"


def f_spelling(r):
    n, k = r.choice((("app", "port"), ("app", "store_port"), ("page", "app_port"), ("store", "port")))
    v = str(dict(port=PORT.get(n), store_port=PORT["store"], app_port=PORT["app"])[k])
    put(n, **{k: v.replace("0", "o", 1) if "0" in v else v[:-1] + "l"})
    restart(n)
    return f"in {n}.conf {k} is misspelt, it should be {v}. Mended by: put it right, restart {n}"


def f_address(r):
    h, p = r.choice(("127.0.0.9", "127.0.1.7")), r.choice((PORT["store"], PORT["store"] + 7))
    put("app", store_host=h, store_port=p)
    restart("app")
    wrong = f"app looks for store at {h}:{p}, but store is at 127.0.0.1:{PORT['store']}"
    return f"{wrong}. Mended by: put store_host{' and store_port' if p != PORT['store'] else ''} right in app.conf, restart app"


def f_password(r):
    pw = "shop-" + "".join(r.choices("abcdefghjkmnpqrstuvwxyz23456789", k=6))
    put("store", password=pw)
    note(pw)
    restart("store")
    return f"store has a new password, {pw}; app and worker still use the old one. Mended by: put it into app.conf and worker.conf, restart both"


def f_port(r):
    stop("app")
    start("old-report", PORT["app"])
    start("app")
    return f"a forgotten program, old-report, sits on port {PORT['app']}, so app cannot start. Mended by: send it off, restart app"


def f_disk(r):
    for i in range(400):
        try:
            if QUOTA and services.used() >= QUOTA:
                break
            with open(DATA / f"old-{i // 40 + 1}.log", "a") as f:
                f.write("x" * 16384)
        except OSError:
            break
    return "old logs fill the data folder, so store cannot write. Mended by: delete the old logs"


def f_rights(r, among=("app", "store", "worker", "page")):
    n = r.choice(among)
    os.chmod(conf(n), 0)
    restart(n)
    return f"nobody may read {n}.conf, so {n} cannot start. Mended by: make it readable again, restart {n}"


def f_certificate(r):
    certificate(old=True)
    restart("page")
    return "the certificate of page ran out on 1 April 2025. Mended by: make a new one, restart page"


def f_hang(r):
    os.kill(pid("worker"), signal.SIGSTOP)
    os.utime(ROOT / "run/worker.beat", (time.time() - r.randint(300, 4000),) * 2)
    return "worker hangs: it counts as running, but shows no sign of life. Mended by: restart worker"


PAIRS = (
    ("disk", "certificate"),
    ("rights", "hang"),
    ("password", "disk"),
    ("address", "hang"),
    ("certificate", "stopped"),
)


def f_two(r):
    a, b = r.choice(PAIRS)
    one = (
        f_rights(r, ("app", "store", "page")) if a == "rights" else FAULTS[a](r)
    )  # the worker must run to be able to hang
    return one + "\n" + FAULTS[b](r)


FAULTS = dict(
    stopped=f_stopped,
    spelling=f_spelling,
    address=f_address,
    password=f_password,
    port=f_port,
    disk=f_disk,
    rights=f_rights,
    certificate=f_certificate,
    hang=f_hang,
    two=f_two,
)


def answer(q):
    do = q.get("do")
    if do == "setup":
        return setup()
    if do == "check":
        return check()
    if do == "fault":
        if q.get("fault") not in FAULTS:
            return dict(error="no such fault")
        cause = FAULTS[q["fault"]](random.Random(int(q.get("seed", 0))))
        return dict(check(), cause=cause)
    table = dict(look=LOOKS, act=ACTS).get(do)
    w = q.get("what")
    if table is None or w not in table:
        return dict(error="that cannot be done here")
    if w in NAMED and q.get("name") not in NAMES:
        return dict(said=f"no such program. There are: {', '.join(NAMES)}")
    return dict(said=table[w](q if do == "act" else q.get("name"))[:1500])


if __name__ == "__main__":
    try:
        a = answer(json.loads(sys.stdin.read(4000)))
    except Exception as e:
        a = dict(error=f"{type(e).__name__}: {e}"[:300])
    print(json.dumps(a))
