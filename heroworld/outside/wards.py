"""Watches services on this machine, listed in a file of yours (see wards.example.json). When one really is down, a siege opens (boss.py makes it
a fight): scout, repair if that is allowed, check, report. The commands are all written here; neither the heroes, the model nor a log can add or change one.

Nothing is ever restarted unless config.json says "wards_repair": true. Even then never: anything not marked `repair`, anything that was stopped by hand, anything when several services fail at once,
anything whose check asks an address this machine does not have at that moment (the network link is down: the service is not what is broken, and one restarted
without its address can stay deaf after the link is back), anything after 2 tries in one siege or 3 in a day. Pages on other servers (sites.py) are looked at and reported, and touched only where you set up a gate for one. "wards": "" in config.json turns it all off."""

import errno, ipaddress, json, re, shutil, socket, subprocess, threading, time, urllib.error, urllib.parse, urllib.request
from collections import deque

NEEDS = {
    "key": r"[\w][\w .-]{0,40}",
    "boss": r"[^\n<>]{2,40}",
    "kind": r"container|unit",
    "name": r"[A-Za-z0-9][\w.@-]*",
    "leans": r"[^\n<>]{0,120}",
}


def load(path):
    """The services to watch, from a file like wards.example.json. A mistake in it raises ValueError and names the entry."""
    out = json.loads(path.read_text())
    if type(out) is not list:
        raise ValueError(f"{path.name}: a list of services is expected")
    for n, w in enumerate(out, 1):
        at = f"{path.name}, entry {n}"
        if type(w) is not dict:
            raise ValueError(f"{at}: not understood")
        w.setdefault("leans", "nothing noted")
        for k, form in NEEDS.items():
            if type(w.get(k)) is not str or not re.fullmatch(form, w[k]):
                raise ValueError(f"{at}: {k} is missing or not understood")
        for k in ("repair", "big", "nginx"):
            if type(w.setdefault(k, False)) is not bool:
                raise ValueError(f"{at}: {k} must be true or false")
        c = w.setdefault("check", ["state"])
        if not (
            c == ["state"]
            or type(c) is list
            and all(type(x) is str for x in c)
            and (
                len(c) == 2
                and c[0] == "http"
                and re.fullmatch(r"https?://[^\s@]+", c[1])
                or len(c) == 3
                and c[0] == "dns"
                and all(re.fullmatch(r"[A-Za-z0-9][\w.:-]*", x) for x in c[1:])
            )
        ):
            raise ValueError(f'{at}: check must be ["state"], ["http", "http://..."] or ["dns", name, server]')
    if len({w["key"] for w in out}) < len(out):
        raise ValueError(f"{path.name}: the same key twice")
    return out


SCOUT = ("status", "logs", "machine", "allies")
EVERY, FAILS, TRIES, A_DAY, MASS, BELL = (
    30,
    3,
    2,
    3,
    4,
    150,
)  # seconds between checks, failures in a row, restarts per siege and day, services at once that mean the machine itself, seconds before the bell acts for idle heroes
SECRET = re.compile(
    r"(?i)((?:pass(?:word|wd)?|secret|token|api[-_]?key|authorization|cookie|bearer|private[-_]?key)[\"']?\s*[:=]?\s*(?:bearer\s+|basic\s+)?)(\"[^\"]*\"|'[^']*'|[^\s,;&]+)"
)
LONG = re.compile(
    r"\b(?:eyJ[\w.-]{20,}|sk-[\w-]{12,}|gh[pousr]_\w{20,}|glpat-[\w-]{12,}|[A-Fa-f0-9]{40,}|[A-Za-z0-9+/]{48,}={0,2})"
)
URLPW = re.compile(r"(://[^\s:/@]+:)[^\s@/]+@")
AWAY = "The address its check asks is not on this machine right now. That points at the network link, not at the service, so nothing was restarted."


def has_address(host):
    """Is this address one of this machine's own right now? None where that cannot be told: a name, not an address."""
    try:
        a = ipaddress.ip_address(host)
    except ValueError:
        return None
    if a.is_loopback or a.is_unspecified:
        return True
    try:  # an address can be bound only while the machine has it; nothing is sent
        with socket.socket(socket.AF_INET6 if a.version == 6 else socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.bind((str(a), 0))
        return True
    except OSError as e:
        return False if e.errno == errno.EADDRNOTAVAIL else None


def redact(t):
    return LONG.sub("[hidden]", SECRET.sub(r"\1[hidden]", URLPW.sub(r"\1[hidden]@", t)))


def run(argv, limit=20):
    """(worked, what it said). A fixed command, never through a shell."""
    try:
        r = subprocess.run(
            argv, capture_output=True, text=True, errors="replace", timeout=limit, stdin=subprocess.DEVNULL
        )
        return r.returncode == 0, (r.stdout + r.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, f"{type(e).__name__}: {argv[0]}"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        return None


_open = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect).open


class Wards:
    def __init__(
        self,
        root,
        brain=None,
        desk=None,
        wards=(),
        run=run,
        ntfy="",
        repairs=False,
        disks=("/",),
        clock=time.time,
        pause=time.sleep,
        own=has_address,
    ):
        self.own = own
        self.away = set()  # those left alone because their address was gone; they get a new look once it is back
        (
            self.root,
            self.brain,
            self.desk,
            self.wards,
            self.run,
            self.ntfy,
            self.repairs,
            self.disks,
            self.clock,
            self.pause,
        ) = root, brain, desk, list(wards), run, ntfy, repairs, disks, clock, pause
        self.fails = {}
        self.held = {}
        self.since = {}  # when each one that fails now began to fail
        self.siege = None
        self.lock = threading.RLock()
        self.busy = threading.Lock()
        self.stop = False
        self.born = clock()
        self.waiting = deque()
        self.file = root / "repairs.jsonl"
        self.past = []
        try:
            self.past = [json.loads(l) for l in self.file.read_text().splitlines()[-200:]]
        except (OSError, ValueError):
            pass

    # --- looking ---------------------------------------------------------------------------
    def state(self, w):
        """running, starting, stopped (by hand), broken or unknown, and a line saying why."""
        if w["kind"] == "site":
            return self.sites.state(w)
        if w["kind"] == "container":
            ok, t = self.run(
                [
                    "docker",
                    "inspect",
                    w["name"],
                    "--format",
                    "{{.State.Status}}|{{if .State.Health}}{{.State.Health.Status}}{{end}}|{{.State.ExitCode}}|{{.State.OOMKilled}}|{{.RestartCount}}|{{.State.StartedAt}}",
                ]
            )
            if not ok:
                return (
                    ("stopped", "The container is gone.")
                    if "no such object" in t.lower()
                    else ("unknown", "Docker does not answer.")
                )
            st, health, code, oom, again, since = (t.split("\n")[-1].split("|") + [""] * 6)[:6]
            line = f"Container {st}{', ' + health if health else ''}, exit code {code}, restarted {again} times by Docker, out of memory: {oom}, started {since[:19]} UTC."
            # Docker brings these containers back by itself, so one that stays down was stopped by somebody
            return (
                "stopped"
                if st in ("exited", "created", "paused", "dead", "removing")
                else "broken"
                if st == "restarting" or health == "unhealthy"
                else "starting"
                if health == "starting"
                else "running"
            ), line
        ok, t = self.run(
            [
                "systemctl",
                "--user",
                "show",
                w["name"],
                "-p",
                "ActiveState",
                "-p",
                "SubState",
                "-p",
                "Result",
                "-p",
                "NRestarts",
                "-p",
                "LoadState",
            ]
        )
        if not ok:
            return "unknown", "systemd does not answer."
        d = dict(l.split("=", 1) for l in t.splitlines() if "=" in l)
        a = d.get("ActiveState")
        line = f"Unit {a} ({d.get('SubState')}), last result {d.get('Result')}, restarted {d.get('NRestarts')} times by systemd."
        return (
            "stopped"
            if d.get("LoadState") != "loaded" or a in ("inactive", "deactivating")
            else "broken"
            if a == "failed" or d.get("SubState") == "auto-restart"
            else "starting"
            if a in ("activating", "reloading")
            else "running"
        ), line

    def answers(self, w):
        c = w["check"]
        if c[0] == "http":
            try:
                with _open(c[1], timeout=8) as r:
                    return r.status < 500
            except urllib.error.HTTPError as e:
                return e.code < 500
            except Exception:
                return False
        if c[0] == "dns":
            ok, t = self.run(["dig", "+short", "+time=3", "+tries=2", c[1], "@" + c[2]])
            return ok and bool(re.search(r"^\d+\.\d+\.\d+\.\d+$", t, re.M))
        return self.state(w)[0] in ("running", "starting")

    def here(self, w):
        """False while the address this one's check asks is not on this machine: the network link is down, or the address
        was taken away. Then the service is not what is broken. None where that cannot be told."""
        c = w.get("check") or ["state"]
        host = c[2] if c[0] == "dns" else urllib.parse.urlsplit(c[1]).hostname if c[0] == "http" else None
        return self.own(host) if host else None

    def works(self, w):
        if w["kind"] == "site":
            return self.sites.passes(w)
        return self.state(w)[0] == "running" and self.answers(w)

    def down(self, key, kind="", pages=()):
        """For the game, long after a fight: True while it still fails, False once a look found it working (or it is no
        longer watched), None before the first look since the start."""
        if kind == "site":
            return self.sites.down(pages) if self.sites else False
        if not any(w["key"] == key for w in self.wards):
            return False
        if key not in self.fails:
            return None
        return self.fails[key] > 0 or key in self.held

    def ailing(self, within):
        """For the game: is something that is watched down now, and for less than `within` seconds? Older trouble does not count:
        what was stopped on purpose for days must not hold anything else up for good."""
        now = self.clock()
        mine = [t for k, t in list(self.since.items()) if any(w["key"] == k for w in self.wards)]
        return any(now - t < within for t in mine + (self.sites.ailing() if self.sites else []))

    # The game asks for our lock while it holds its own, so nothing here may call out (the Desk, ntfy, a command) while holding `lock`.
    def look(self):
        """One round over everything. Opens a siege for what has failed often enough."""
        bad = []
        for w in self.wards:
            if self.stop:
                return
            k = w["key"]
            st, _ = self.state(w)
            if st == "unknown" or st == "starting":
                continue  # no verdict: Docker away, or still coming up
            if st == "running" and self.answers(w):
                self.fails[k] = 0
                self.held.pop(k, None)
                self.since.pop(k, None)
                self.away.discard(k)
                continue
            self.fails[k] = self.fails.get(k, 0) + 1
            self.since.setdefault(k, self.clock())
            if k in self.away and self.here(w) is not False:
                self.away.discard(k)
                self.held.pop(
                    k, None
                )  # its address is back and it still fails: now it is the service, so a new siege may open
            if self.fails[k] >= FAILS:
                bad.append((w, st))
        self.mass = sum(self.fails.get(w["key"], 0) > 0 for w in self.wards) >= MASS
        with self.lock:
            for w, st in bad:
                if w["key"] in self.held or self.siege and self.siege["ward"] is w:
                    continue
                if any(s["ward"] is w for s in self.waiting):
                    continue
                self.held[w["key"]] = 1
                self.waiting.append(self.new(w, st))
            self.next()

    mass, sites = False, None

    def raise_alarm(self, w, st):
        """From sites.py. This machine's own services always go first."""
        with self.lock:
            self.waiting.append(self.new(w, st))
            self.next()

    def pressed(self):
        """One of this machine's services waits behind a page elsewhere."""
        s = self.siege
        return bool(s and s["ward"]["kind"] == "site" and any(x["ward"]["kind"] != "site" for x in list(self.waiting)))

    def new(self, w, st):
        return dict(
            ward=w,
            boss=w["boss"],
            big=bool(w.get("big")),
            state=st,
            stage="scout",
            found={},
            tries=0,
            born=self.clock(),
            moved=self.clock(),
            steps=[],
            end=None,
        )

    def next(self):
        with self.lock:
            if self.siege is None and self.waiting:
                self.siege = next((x for x in self.waiting if x["ward"]["kind"] != "site"), self.waiting[0])
                self.waiting.remove(self.siege)
                self.siege["moved"] = self.clock()

    # --- the steps of a siege --------------------------------------------------------------
    def todo(self):
        """What can be done now: names of steps, for the heroes to choose from."""
        with self.lock:
            s = self.siege
            if not s or s["end"]:
                return []
            if s["stage"] == "scout":
                return [k for k in SCOUT if k not in s["found"]]
            return ["repair"] if s["stage"] == "repair" else []

    def note(self, s, text):
        s["steps"].append([self.clock(), text])
        s["moved"] = self.clock()

    def step(self, k, who):
        """Does one step for real. False if it is not on offer (any more)."""
        with self.busy:
            with self.lock:
                s = self.siege
                if k not in self.todo():
                    return False
                w = s["ward"]
                s["moved"] = self.clock()
            if k == "repair":
                return self.repair(s, who)
            try:
                text = self.sites.see(k, w, who) if w["kind"] == "site" else getattr(self, "see_" + k)(w)
            except Exception as e:
                print("could not look at", k, repr(e), flush=True)
                text = f"Could not be looked at ({type(e).__name__})."  # never a reason to hold up a repair
            with self.lock:
                s["found"][k] = text
                self.note(
                    s,
                    f"{who}: looked at {dict(status='its status', logs='its log', machine='the machine', allies='what depends on it')[k]}",
                )
                all_seen = len(s["found"]) == len(SCOUT)
            if all_seen:
                self.decide(s)
            return True

    def see_status(self, w):
        st, line = self.state(w)
        gone = " The address that check asks is not on this machine right now." if self.here(w) is False else ""
        return f"{line} It {'answers' if self.answers(w) else 'does not answer'} its check.{gone}"

    def see_logs(self, w):
        ok, t = self.run(
            ["docker", "logs", "--tail", "120", w["name"]]
            if w["kind"] == "container"
            else ["journalctl", "--user", "-u", w["name"], "-n", "120", "--no-pager", "-o", "short-iso"]
        )
        t = redact(re.sub(r"\x1b\[[0-9;]*m", "", t))
        lines = [l[:300] for l in t.splitlines() if l.strip()]
        loud = [
            l
            for l in lines
            if re.search(
                r"(?i)error|fail|fatal|warn|denied|refused|panic|no space|shortage|timeout|killed|unable|cannot", l
            )
        ]
        tail = "\n".join(dict.fromkeys(loud[-12:] + lines[-8:]))[:3500]
        cause = ""
        if tail and self.brain and hasattr(self.brain, "read_log"):
            try:
                cause = self.brain.read_log(tail)
            except Exception as e:
                print("log not read by the model:", type(e).__name__, flush=True)
        return (f"What the model makes of it (a guess, check the lines): {cause}\n" if cause else "") + (
            tail or "The log is empty."
        )

    def see_machine(self, w):
        out = []
        for p in self.disks:
            try:
                d = shutil.disk_usage(p)
                d.total and out.append(f"{p} {100 * d.used // d.total}% used, {d.free // 10**9} GB free")
            except OSError:
                pass
        try:
            m = {l.split(":")[0]: int(l.split()[1]) for l in open("/proc/meminfo")}
            out.append(
                f"memory {m['MemAvailable'] // 2**20} of {m['MemTotal'] // 2**20} GB free, load {open('/proc/loadavg').read().split()[0]}, up {int(float(open('/proc/uptime').read().split()[0]) // 3600)} h"
            )
        except (OSError, KeyError):
            pass
        return "; ".join(out) + "."

    def see_allies(self, w):
        up = [x["key"] for x in self.wards if x is not w and self.works(x)]
        down = [x["key"] for x in self.wards if x is not w and x["key"] not in up]
        _, t = self.run(
            ["systemctl", "--user", "list-units", "--type=service", "--state=failed", "--no-legend", "--plain"]
        )
        return f"Depends on it: {w['leans']}. Working: {', '.join(up) or 'none'}. Not working: {', '.join(down) or 'none'}. Failed units: {', '.join(l.split()[0] for l in t.splitlines() if '.service' in l) or 'none'}."

    def why_not(self, s):
        """The reason this one may not be restarted, or None."""
        w = s["ward"]
        st, _ = self.state(w)
        if w["kind"] == "site":
            return self.sites.why_not(w, s.get("tried", ()), self.past)
        if self.here(w) is False:
            return AWAY
        if not self.repairs:
            return "Restarts are switched off, so it was only looked at."
        if not w["repair"]:
            return "It is not on the safe list, so it was only looked at."
        if st == "stopped":
            return "It was stopped by hand, so it was left as it is."
        if st == "unknown":
            return "Docker or systemd did not answer, so nothing was touched."
        if self.mass:
            return f"{MASS} or more services are down at once, which points at the machine or the network, so nothing was restarted."
        if s["tries"] >= TRIES:
            return f"{TRIES} restarts did not help."
        if sum(p["ward"] == w["key"] and p["at"] > self.clock() - 86400 for p in self.past) >= A_DAY:
            return f"It was already restarted {A_DAY} times in the last 24 hours."

    def decide(self, s):
        if s["ward"]["kind"] == "site" and self.state(s["ward"])[0] == "running":
            self.finish(s, "won", "It passed its check again by itself.")
            return
        no = self.why_not(s)
        if no:
            self.finish(s, "retreated", no)
        else:
            s["stage"] = "repair"

    def repair(self, s, who):
        w = s["ward"]
        k = w["key"]
        if self.works(w):
            self.finish(s, "won", "It came back by itself before anything was restarted.")
            return True
        no = self.why_not(s)
        if not no and w.get("nginx") and w["kind"] == "container":
            ok, t = self.run(["docker", "exec", w["name"], "nginx", "-t"])
            if not ok:
                no = (
                    "Its configuration does not pass its own test, so a restart would only make it worse: "
                    + redact(t)[-300:]
                )
        if no:
            self.finish(s, "retreated", no)
            return True
        with self.lock:
            s["tries"] += 1
            s["stage"] = "striking"
            p = dict(at=self.clock(), ward=k, who=who, attempt=s["tries"])
            self.past.append(p)
            with open(self.file, "a") as f:
                f.write(json.dumps(p) + "\n")  # written first: a crash must not lose count
            if w["kind"] != "site":
                self.note(s, f"{who}: restarted {k}")
        if w["kind"] == "site":
            word, ok, t = self.sites.mend(w, who, dict(s["found"]), s.setdefault("tried", []), self.brain)
            with self.lock:
                self.note(s, f"{who}: asked its server to {word} it. The answer: {redact(t)}")
        else:
            ok, t = self.run(
                ["docker", "restart", w["name"]]
                if w["kind"] == "container"
                else ["systemctl", "--user", "restart", w["name"]],
                120,
            )
        with self.lock:
            if not ok and w["kind"] != "site":
                self.note(s, "The restart command failed: " + redact(t)[-200:])
            s["stage"] = "check"
            s["moved"] = self.clock()
        return True

    def check(self):
        """After a restart: it counts as repaired after three good checks in a row."""
        s = self.siege
        good = 0
        for _ in range(24):
            if self.stop:
                return
            self.pause(5)
            good = good + 1 if self.works(s["ward"]) else 0
            s["good"] = good
            if good >= 3:
                self.finish(
                    s,
                    "won",
                    ("Mended" if s["ward"]["kind"] == "site" else "Restarted")
                    + ", and it passed three checks in a row.",
                )
                return
        s["good"] = 0
        no = self.why_not(s)
        if no:
            self.finish(s, "retreated", "It still does not work. " + no)
            return
        with self.lock:
            s["stage"] = "repair"
            self.note(s, "It still does not work after that")

    def finish(self, s, end, why):
        with self.lock:
            if s["end"]:
                return
            s["end"], s["why"] = end, why
            s["ended"] = self.clock()
            self.note(s, why)
            if why.endswith(AWAY):
                self.away.add(s["ward"]["key"])
            if end == "won":
                self.fails[s["ward"]["key"]] = 0
                self.held.pop(s["ward"]["key"], None)
                self.since.pop(s["ward"]["key"], None)
        try:  # the book of sieges: how each one ended, for the ledger (ledger.py)
            w = s["ward"]
            row = dict(t=s["ended"], began=s["born"], ward=w["key"], kind=w["kind"], end=end, tries=s["tries"])
            with open(self.root / "sieges.jsonl", "a") as f:
                f.write(json.dumps(row) + "\n")
        except OSError as e:
            print("siege not written down:", type(e).__name__, flush=True)
        try:
            self.report(s)
        except Exception as e:
            print("report failed", repr(e), flush=True)
        if end != "won" and s["ward"]["key"] != "ntfy":
            self.push(s)

    def report(self, s):
        w = s["ward"]
        at = lambda t: time.strftime("%H:%M:%S", time.gmtime(t))
        f = s["found"]
        body = "\n\n".join(
            [
                ("Repaired: " if s["end"] == "won" else "Needs you: ") + s["why"],
                "What was done (UTC)\n" + "\n".join(f"{at(t)}  {x}" for t, x in s["steps"]),
            ]
            + [
                f"{n}\n{f[k]}"
                for k, n in (
                    ("status", "Status"),
                    ("machine", "The machine"),
                    ("allies", "Around it"),
                    ("logs", "From its log, with secrets hidden"),
                )
                if k in f
            ]
        )
        if self.desk:
            self.desk.file_report(
                f"{w['key']} {'failed its check' if w['kind'] == 'site' else 'was down'}: {s['boss']} {'was slain' if s['end'] == 'won' else 'retreated'}",
                body,
            )
        print("siege", w["key"], s["end"], s["why"], flush=True)

    def push(self, s):
        """A push message to your ntfy topic, only the outline; the findings are on the Desk. Without an address nothing is sent."""
        if not self.ntfy:
            return
        r = urllib.request.Request(
            self.ntfy,
            f"{s['ward']['key']} {'fails its check' if s['ward']['kind'] == 'site' else 'is down'}. {s['why'][:200]} The findings are on the Desk.".encode(),
            {"Title": "Hero World needs you", "Priority": "high"},
        )
        try:
            _open(r, timeout=8).close()
        except Exception as e:
            print("ntfy:", type(e).__name__, flush=True)

    def leave(self, s=None):
        """The heroes are done with this one."""
        with self.lock:
            if s is None or s is self.siege:
                self.siege = None
                self.next()

    # --- on its own --------------------------------------------------------------------------
    def bell(self):
        """A repair never waits for tired, busy or sleeping heroes."""
        s = self.siege
        if (
            s
            and not s["end"]
            and s["stage"] != "check"
            and self.clock() - s["moved"] >= (0 if self.pressed() else BELL)
        ):
            for k in self.todo()[:1]:
                self.step(k, "the village bell")

    def watch(self):
        last = 0
        try:
            up = float(open("/proc/uptime").read().split()[0])
        except OSError:
            up = 1e9
        self.pause(max(60, min(600, 900 - up)) if up < 900 else 60)  # let the machine come up first
        while not self.stop:
            try:
                s = self.siege
                if s and s["stage"] == "check" and not s["end"]:
                    self.check()
                elif s:
                    self.bell()
                if s and s["end"] and self.clock() - s["ended"] > (30 if self.pressed() else 300):
                    self.leave(s)  # nobody came to see it
                if self.clock() - last > EVERY:
                    last = self.clock()
                    self.look()
            except Exception as e:
                print("ward failed", repr(e), flush=True)
            self.pause(1)
