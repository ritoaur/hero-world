"""Watches public pages of yours on other servers, by the rules in a file like sites.example.md (only you edit it). It looks (GET) and tells; nothing is ever
restarted or changed there, with one exception that you set up yourself: a page whose rule says `mend`, when config.json names a gate (see Gate). check_sites.py
decides pass or fail; the heroes and the model only see the outcome.

It runs on a clock of its own, so slow pages never hold up the watch over this machine, and its alarms wait behind this machine's (see `raise_alarm` in wards.py).
Pages that begin to fail together are one boss; when every page of a server fails, the boss is the server. Turn it off with "sites": "" in config.json."""

import json, re, socket, subprocess, threading, time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from heroworld.outside import check_sites
from heroworld.outside.wards import redact

PAGE, SERVER = "the Cobweb Herald", "the Drowned Lighthouse"
NEEDS = {
    "url": r"https://[\w.-]+(/\S*)?",
    "expect": r"\d{3}",
    "every_minutes": r"[1-9]\d*",
    "fails_before_alarm": r"[1-9]\d*",
    "max_seconds": r"\d+(\.\d+)?",
    "cert_days": r"\d+",
}
MAY = {
    "mend": r"[a-z]{1,12}",
    "mends_a_day": r"[1-9]\d?",
}  # rules a page may have: its name at the gate, mending tries in 24 hours
MEND = {
    "start": "start it: for a page whose service is not running",
    "restart": "stop it and start it again: for a service that runs but does not answer",
    "restore": "put the last good pages back: for a service that answers with a wrong, empty or forbidden page",
}
A_DAY = 6


class Gate:
    """The way to a server of yours: for each hero a command of yours (say ssh with a key that may run one program there and nothing else). It is given
    two more words, one of `check`, `logs`, `start`, `restart`, `restore` and the page's `mend` name, and answers with one line of JSON: {"ok": true or
    false, "say": a line or a list of lines}. What each word does is decided on your server, by your program; nothing else is ever sent."""

    def __init__(self, commands, timeout=75):
        self.commands, self.timeout = {k: [str(x) for x in v] for k, v in commands.items()}, timeout

    def __call__(self, who, word, part):
        argv = self.commands.get(who) or next(
            iter(self.commands.values())
        )  # the village bell rings with the first hero's key
        try:
            p = subprocess.run(
                argv + [word, part],
                capture_output=True,
                text=True,
                errors="replace",
                timeout=self.timeout,
                stdin=subprocess.DEVNULL,
            )
            a = json.loads(p.stdout.strip().splitlines()[-1])
            say = a["say"]
            return a["ok"] is True, "\n".join(map(str, say)) if isinstance(say, list) else str(say)
        except Exception as e:
            return False, f"The gate did not answer ({type(e).__name__})."


def online():
    """Is this machine's own way out working? If not, a failing page says nothing about the page."""
    try:
        socket.create_connection(("1.1.1.1", 443), timeout=5).close()
        return bool(check_sites.public_ip("cloudflare.com"))
    except Exception:
        return False


def rules_in(text):
    """The rules, or a ValueError that names what is wrong with them."""
    rules = check_sites.load(text)
    names = [r["name"] for r in rules]
    if not rules or len(set(names)) < len(names):
        raise ValueError("no pages, or the same name twice")
    for r in rules:
        for k, form in NEEDS.items():
            if not re.fullmatch(form, r.get(k, "")):
                raise ValueError(f"{r['name']}: {k} is missing or not understood")
        for k, form in MAY.items():
            if k in r and not re.fullmatch(form, r[k]):
                raise ValueError(f"{r['name']}: {k} is not understood")
    return rules


class Sites:
    def __init__(
        self, path, wards, check=check_sites.check, online=online, clock=time.time, pause=time.sleep, gate=None
    ):
        self.path, self.wards, self.check, self.online, self.clock, self.pause, self.gate = (
            Path(path),
            wards,
            check,
            online,
            clock,
            pause,
            gate,
        )
        self.rules, self.mtime, self.seen, self.held, self.line, self.stop, self.lock = (
            [],
            None,
            {},
            set(),
            "",
            False,
            threading.Lock(),
        )
        self.told_bad = None
        wards.sites = self

    def load(self):
        """Reads the rules again when the file has changed. A file with a mistake in it changes nothing."""
        try:
            m = self.path.stat().st_mtime_ns
            if m == self.mtime:
                return
            self.mtime = m
            rules = rules_in(self.path.read_text())
        except (OSError, ValueError) as e:
            print("site rules not taken over:", e, flush=True)
            return
        with self.lock:
            self.rules = rules
            names = {r["name"] for r in rules}
            self.seen = {n: v for n, v in self.seen.items() if n in names}
            self.held &= names | {self.of(r) for r in rules}

    def of(self, r):
        return "server " + (r.get("server") or "?")

    def one(self, r):
        try:
            return self.check(r)
        except Exception as e:
            print("page not checked:", type(e).__name__, flush=True)  # our own trouble: no verdict

    def round(self):
        """Every page once, then the alarms that are due."""
        self.load()
        rules = self.rules
        if not rules:
            return
        with ThreadPoolExecutor(4) as pool:
            out = list(pool.map(self.one, rules))
        if any(x and x[0] for x in out) and not self.online():
            self.line = "This machine itself had no way out at the last round, so that round did not count."
            return
        self.line = "This machine's own way out works."
        now = self.clock()
        with self.lock:
            for r, x in zip(rules, out):
                if not x:
                    continue
                v = self.seen.setdefault(r["name"], dict(fails=0, past=deque(maxlen=12)))
                v.update(
                    bad=x[0], got=x[1], at=now, fails=v["fails"] + 1 if x[0] else 0, since=self.began(v, x[0], now)
                )
                v["past"].append((now, x[0], x[1]))
                if not x[0]:
                    self.held -= {r["name"], self.of(r)}
            due = []
            fails = lambda r: self.seen.get(r["name"], {}).get("fails", 0)
            for s in dict.fromkeys(map(self.of, rules)):
                mine = [r for r in rules if self.of(r) == s]
                names = [r["name"] for r in mine]
                new = [
                    r["name"] for r in mine if fails(r) >= int(r["fails_before_alarm"]) and r["name"] not in self.held
                ]
                if not new:
                    continue
                if len(mine) > 1 and all(map(fails, mine)):
                    self.held |= {s, *names}
                    due.append(self.ward(s, names, SERVER, True))
                else:
                    self.held |= set(new)
                    one = next(r for r in mine if r["name"] == new[0]) if len(new) == 1 else {}
                    due.append(
                        self.ward(
                            new[0] if len(new) == 1 else f"{len(new)} pages on {s}",
                            new,
                            PAGE,
                            False,
                            one.get("mend"),
                            int(one.get("mends_a_day", A_DAY)),
                        )
                    )
        bad = [r["name"] for r in rules if fails(r)]
        if bad != self.told_bad:
            self.told_bad = bad
            print(
                f"sites: {len(rules) - len(bad)} of {len(rules)} pages pass"
                + (", failing: " + ", ".join(bad) if bad else ""),
                flush=True,
            )  # only when it changes
        for w in due:
            self.wards.raise_alarm(w, self.state(w)[0])

    def ward(self, key, pages, boss, big, mend=None, a_day=A_DAY):
        """One page alone may be mended, if its rule says so. Several pages at once, or a whole server, are only looked at."""
        return dict(
            key=key, pages=pages, boss=boss, big=big, kind="site", name=key, repair=False, mend=mend, a_day=a_day
        )

    # --- mending: only a page whose rule says `mend`, only through the gate, only its fixed words ---
    def mends(self, w):
        return bool(self.gate and w.get("mend"))

    def passes(self, w):
        """Looks at the ward's pages now, and writes down what it saw. No verdict is no pass."""
        with self.lock:
            rules = [r for r in self.rules if r["name"] in w["pages"]]
        out = [self.one(r) for r in rules]
        now = self.clock()
        with self.lock:
            for r, x in zip(rules, out):
                if x:
                    v = self.seen.setdefault(r["name"], dict(fails=0, past=deque(maxlen=12)))
                    v.update(
                        bad=x[0], got=x[1], at=now, fails=v["fails"] + 1 if x[0] else 0, since=self.began(v, x[0], now)
                    )
                    v["past"].append((now, x[0], x[1]))
        return bool(rules) and all(x and not x[0] for x in out)

    def why_not(self, w, tried, past):
        """The reason this page may not be mended (any more), or None."""
        if not self.mends(w):
            return "It runs on another server, where nothing is touched from here."
        if len(tried) >= len(MEND):
            return "Every way of mending it was tried."
        if sum(p["ward"] == w["key"] and p["at"] > self.clock() - 86400 for p in past) >= w["a_day"]:
            return f"It was already mended {w['a_day']} times in the last 24 hours."

    def mend(self, w, who, found, tried, brain=None):
        """One word at the gate that was not tried yet: the model's choice from what the looks found, else the next in line."""
        left = [k for k in MEND if k not in tried]
        word = None
        if brain and hasattr(brain, "pick_mend") and len(left) > 1:
            try:
                word = brain.pick_mend(
                    "\n\n".join(f"{k}:\n{v}" for k, v in found.items())[:4000], {k: MEND[k] for k in left}
                )
            except Exception as e:
                print("mending word not chosen by the model:", type(e).__name__, flush=True)
        word = word if word in left else left[0]
        tried.append(word)
        ok, say = self.gate(who, word, w["mend"])
        return word, ok, say[:400]

    # --- what the heroes' four looks find: the records of the rounds, so a look cannot change a verdict. For a page that may be mended,
    # --- two of the looks also ask the gate, with words that only read ---
    def told(self, n, past=None):
        t, bad, got = past or (self.seen[n]["at"], self.seen[n]["bad"], self.seen[n]["got"])
        return f"{time.strftime('%H:%M:%S', time.gmtime(t))}  {n}: {'FAILS, ' + '; '.join(bad) if bad else 'passes'}{' (' + ', '.join(got) + ')' if got else ''}"

    def state(self, w):
        with self.lock:
            there = [n for n in w["pages"] if n in self.seen]
            bad = [n for n in there if self.seen[n]["bad"]]
            return ("broken" if bad or not there else "running"), f"{len(bad)} of {len(there)} pages fail their rule."

    @staticmethod
    def began(v, bad, now):
        """When a page that fails began to fail; None for one that passes."""
        return (v.get("since") or now) if bad else None

    def ailing(self):
        """When each page that fails its rule now began to fail."""
        with self.lock:
            names = {r["name"] for r in self.rules}
            return [v["since"] for n, v in self.seen.items() if n in names and v.get("bad") and v.get("since")]

    def down(self, pages):
        """True while one of these pages fails its rule, False when all that are still watched pass, None before they were looked at."""
        with self.lock:
            mine = [self.seen[n] for n in pages if n in self.seen]
            if not mine:
                return None if any(r["name"] in pages for r in self.rules) else False
            return any(v.get("bad") for v in mine)

    def see(self, k, w, who=""):
        at_gate = lambda word, title: (
            f"\n{title}: {redact(self.gate(who, word, w['mend'])[1])[:3000]}" if self.mends(w) else ""
        )
        if k == "status":
            line = self.state(w)[1]
            with self.lock:
                text = "\n".join([line] + [self.told(n) for n in w["pages"] if n in self.seen])
            return text + at_gate("check", "Its own server says")
        if k == "logs":
            with self.lock:
                text = (
                    "\n".join(
                        self.told(n, p)
                        for n in w["pages"][:4]
                        if n in self.seen
                        for p in list(self.seen[n]["past"])[-6:]
                    )
                    or "No checks are written down."
                )
            return text + at_gate("logs", "From its log on its own server")
        with self.lock:
            if k == "machine":
                return self.line
            rest = [n for n in self.seen if n not in w["pages"]]
            bad = [n for n in rest if self.seen[n]["bad"]]
            return f"Other pages: {len(rest) - len(bad)} pass" + (f"; failing: {', '.join(bad)}" if bad else "") + "."

    def watch(self):
        self.pause(90)
        while not self.stop:
            t = self.clock()
            try:
                self.round()
            except Exception as e:
                print("site round failed", repr(e), flush=True)
            every = 60 * min((int(r["every_minutes"]) for r in self.rules), default=5)
            while not self.stop and self.clock() - t < every:
                self.pause(1)
