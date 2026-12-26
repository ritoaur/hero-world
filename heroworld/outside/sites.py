"""Watches public pages of yours on other servers, by the rules in a file like sites.example.md (only you edit it). It looks (GET) and tells; nothing is ever
restarted or changed there. check_sites.py decides pass or fail; the heroes and the model only see the outcome.

It runs on a clock of its own, so slow pages never hold up the watch over this machine, and its alarms wait behind this machine's (see `raise_alarm` in wards.py).
Pages that begin to fail together are one boss; when every page of a server fails, the boss is the server. Turn it off with "sites": "" in config.json."""

import re, socket, threading, time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from heroworld.outside import check_sites

PAGE, SERVER = "the Cobweb Herald", "the Drowned Lighthouse"
NEEDS = {
    "url": r"https://[\w.-]+(/\S*)?",
    "expect": r"\d{3}",
    "every_minutes": r"[1-9]\d*",
    "fails_before_alarm": r"[1-9]\d*",
    "max_seconds": r"\d+(\.\d+)?",
    "cert_days": r"\d+",
}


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
    return rules


class Sites:
    def __init__(self, path, wards, check=check_sites.check, online=online, clock=time.time, pause=time.sleep):
        self.path, self.wards, self.check, self.online, self.clock, self.pause = (
            Path(path),
            wards,
            check,
            online,
            clock,
            pause,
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
                v.update(bad=x[0], got=x[1], at=now, fails=v["fails"] + 1 if x[0] else 0)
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
                    due.append(self.ward(new[0] if len(new) == 1 else f"{len(new)} pages on {s}", new, PAGE, False))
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

    def ward(self, key, pages, boss, big):
        return dict(key=key, pages=pages, boss=boss, big=big, kind="site", name=key, repair=False)

    # --- what the heroes' four looks find: the records of the rounds, so a look costs no time and cannot change a verdict ---
    def told(self, n, past=None):
        t, bad, got = past or (self.seen[n]["at"], self.seen[n]["bad"], self.seen[n]["got"])
        return f"{time.strftime('%H:%M:%S', time.gmtime(t))}  {n}: {'FAILS, ' + '; '.join(bad) if bad else 'passes'}{' (' + ', '.join(got) + ')' if got else ''}"

    def state(self, w):
        with self.lock:
            there = [n for n in w["pages"] if n in self.seen]
            bad = [n for n in there if self.seen[n]["bad"]]
            return ("broken" if bad or not there else "running"), f"{len(bad)} of {len(there)} pages fail their rule."

    def see(self, k, w):
        if k == "status":
            line = self.state(w)[1]
            with self.lock:
                return "\n".join([line] + [self.told(n) for n in w["pages"] if n in self.seen])
        with self.lock:
            if k == "logs":
                return (
                    "\n".join(
                        self.told(n, p)
                        for n in w["pages"][:4]
                        if n in self.seen
                        for p in list(self.seen[n]["past"])[-6:]
                    )
                    or "No checks are written down."
                )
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
