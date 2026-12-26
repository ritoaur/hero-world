"""The gauges: the figures of a traffic dashboard of yours, read by the heroes in six areas. Set "gauges": {"url": ...} in config.json to the
address where the dashboard gives its state as JSON (a Cloudflare zone poller: hourly and daily requests, origin timing, status codes,
firewall events, token and certificate). The game only reads that address (GET) and never sends anything to it or to anyone else.

Code decides what each figure means: fine, watch or act. The heroes and the model never see a number. A few times a day the two walk to the
camp and check the gauges, three areas each, and file one report on the Desk. When an area turns to "act" in between, the village bell says
so and they go at once. The watch page only ever says the area and one of the three words; the figures are behind the Desk's key.

    Fern   traffic   requests and visitors, against the usual hour
           speed     how long the origin takes to answer
           threats   what the firewall stopped
    Moss   errors    answers that were errors, at the edge and from the origin
           cache     how much came from the cache, and the bandwidth
           upkeep    the token, the certificates, the zone, and whether the dashboard itself still reads
"""

import json, statistics, threading, time, urllib.request
from datetime import datetime, timezone
from heroworld import days

AT = "camp"
AREAS = (
    ("traffic", "Fern"),
    ("speed", "Fern"),
    ("threats", "Fern"),
    ("errors", "Moss"),
    ("cache", "Moss"),
    ("upkeep", "Moss"),
)
WORDS = dict(fine="all is as usual", watch="worth keeping an eye on", act="this needs a look")
RANK = dict(fine=0, watch=1, act=2)
KEEPING = threading.Lock()  # the gauges' file has one writer at a time
LIMITS = dict(
    surge=3,
    surge_act=10,
    slow_ms=2000,
    slow_act_ms=5000,
    errors=0.02,
    errors_act=0.10,
    events=20,
    events_act=200,
    token_days=14,
    token_act_days=4,
    cert_days=14,
    stale=3,
    stale_act_s=3600,
)
CHECK = lambda area: f"check the {area} gauge"


def when(text):
    try:
        return datetime.fromisoformat(str(text).replace("Z", "+00:00")).astimezone(timezone.utc).timestamp()
    except (ValueError, TypeError):
        return None


def n(x):
    return f"{x:,.0f}"


def share(a, b):
    return a / b if b else 0.0


def dates(v, key="expires_on"):
    """Every value of that key anywhere inside, as times."""
    if isinstance(v, dict):
        return [t for k, x in v.items() for t in ([when(x)] if k == key and isinstance(x, str) else dates(x, key)) if t]
    if isinstance(v, list):
        return [t for x in v for t in dates(x, key)]
    return []


def read(s, now=None, limits=None, ignore=()):
    """The dashboard's state as six areas, each dict(key, hero, state, line, figures=[[what, value]]). Whatever is missing in the state
    is left out of its area; an area with nothing to go by says so and is "watch"."""
    L = dict(LIMITS, **(limits or {}))
    now = now or time.time()
    out = {}

    def at(v, *path):
        for p in path:
            if not (
                isinstance(v, dict) and p in v if isinstance(p, str) else isinstance(v, list) and -len(v) <= p < len(v)
            ):
                return None
            v = v[p]
        return v

    lst = lambda v: [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []
    dct = lambda v: v if isinstance(v, dict) else {}
    num = lambda v: v if isinstance(v, (int, float)) and not isinstance(v, bool) else 0

    def area(key, state, line, figures):
        out[key] = dict(
            key=key,
            hero=dict(AREAS)[key],
            state=state,
            line=line,
            figures=[[a, b] for a, b in figures if b is not None],
        )

    worst = lambda *st: max(st, key=RANK.get)

    # traffic: the last whole hour against the usual hour of the three days before
    hours = lst(at(s, "analytics_1h", "zone", "series"))
    reqs = [num(at(r, "sum", "requests")) for r in hours]
    day = {
        k: num(v)
        for k, v in dct(at(s, "analytics_1h", "zone", "totals24", 0, "sum")).items()
        if not isinstance(v, (list, dict))
    }
    today = dct(at(s, "analytics_1d", "zone", "series", -1))
    if len(reqs) >= 6:
        last, usual = reqs[-2], statistics.median(reqs[:-2])
        quiet = len(reqs) >= 8 and usual >= 5 and not any(reqs[-4:-1])
        st = (
            "act"
            if last > L["surge_act"] * max(usual, 5) and last >= 500
            else "watch"
            if last > L["surge"] * max(usual, 5) and last - usual >= 50 or quiet
            else "fine"
        )
        line = (
            "Nothing came in for three hours, on a road that is never that still."
            if quiet
            else f"The last hour brought {n(last)} requests; the usual hour brings {n(usual)}."
            + ("" if st == "fine" else " That is a crowd.")
        )
        area(
            "traffic",
            st,
            line,
            [
                ["Requests, last whole hour", n(last)],
                ["Requests, usual hour", n(usual)],
                ["Requests, 24 hours", day.get("requests") is not None and n(day["requests"]) or None],
                ["Page views, 24 hours", day.get("pageViews") is not None and n(day["pageViews"]) or None],
                [
                    "Visitors today",
                    at(today, "uniq", "uniques") is not None and n(num(at(today, "uniq", "uniques"))) or None,
                ],
            ],
        )
    else:
        area("traffic", "watch", "The dashboard has no hours of traffic to show.", [])

    # speed: what reached the origin in the last hour
    rows = [
        r
        for r in lst(at(s, "origin", "zone", "origin_series"))
        if (when(at(r, "dimensions", "datetimeFifteenMinutes")) or 0) > now - 4500 and num(at(r, "count"))
    ]
    if rows:
        q = lambda k: [num(at(r, "quantiles", k)) for r in rows if at(r, "quantiles", k) is not None]
        p50, p90 = q("originResponseDurationMsP50"), q("originResponseDurationMsP90")
        mid, slow = (statistics.median(p50) if p50 else 0), (max(p90) if p90 else 0)
        st = "act" if mid > L["slow_act_ms"] else "watch" if slow > L["slow_ms"] else "fine"
        area(
            "speed",
            st,
            f"The origin answers in {n(mid)} ms as a rule, and in {n(slow)} ms on its slow turns.",
            [
                ["Origin answer, middle", f"{n(mid)} ms"],
                ["Origin answer, slowest tenth", f"{n(slow)} ms"],
                ["Requests that reached it, last hour", n(sum(num(at(r, "count")) for r in rows))],
            ],
        )
    else:
        area("speed", "fine", "Nothing reached the origin in the last hour, so there was nothing to time.", [])

    # threats: what the firewall saw in a day
    ev = at(s, "firewall", "zone", "events")
    threats = day.get("threats") or 0
    events = len(ev) if isinstance(ev, list) else 0
    acts = lst(at(s, "firewall", "zone", "by_action"))
    st = "act" if events >= L["events_act"] else "watch" if events >= L["events"] or threats else "fine"
    area(
        "threats",
        st,
        f"The firewall noted {n(events)} events and {n(threats)} threats in a day.",
        [
            ["Firewall events, 24 hours", n(events)],
            ["Threats, 24 hours", n(threats)],
            *[[f"Action: {str(at(a, 'dimensions', 'action'))[:30]}", n(num(at(a, "count")))] for a in acts[:5]],
        ],
    )

    # errors: answers of 500 and up, at the edge and from the origin
    def codes(rows, key):
        c = {}
        for r in lst(rows):
            k = at(r, "dimensions", key)
            if isinstance(k, int) and not isinstance(k, bool):
                c[k] = c.get(k, 0) + num(at(r, "count"))
        return c

    edge, origin = (
        codes(at(s, "dimensions", "zone", "edge_status"), "edgeResponseStatus"),
        codes(at(s, "dimensions", "zone", "origin_status"), "originResponseStatus"),
    )
    if edge:
        all_, bad = sum(edge.values()), {k: v for k, v in edge.items() if k >= 500}
        part = share(sum(bad.values()), all_)
        ob = share(sum(v for k, v in origin.items() if k >= 500), sum(v for k, v in origin.items() if k))
        st = (
            "act"
            if part >= L["errors_act"] and sum(bad.values()) >= 20
            else "watch"
            if part >= L["errors"] and sum(bad.values()) >= 5
            else "fine"
        )
        top = sorted(bad.items(), key=lambda kv: -kv[1])[:3]
        area(
            "errors",
            st,
            f"{part:.0%} of the answers in a day were server errors" + (f", most of them {top[0][0]}." if top else "."),
            [
                ["Answers, 24 hours (sampled)", n(all_)],
                ["Server errors at the edge", f"{n(sum(bad.values()))} ({part:.1%})"],
                *[[f"Status {k}", n(v)] for k, v in top],
                ["Error answers the origin itself gave", f"{ob:.1%}" if origin else None],
                ["Not found (404)", n(edge.get(404, 0))],
            ],
        )
    else:
        area("errors", "watch", "The dashboard has no status codes to show.", [])

    # cache: figures only, nothing to judge
    if day.get("requests"):
        area(
            "cache",
            "fine",
            f"{share(day.get('cachedRequests') or 0, day['requests']):.0%} of the requests were answered from the cache.",
            [
                ["Requests from the cache", f"{n(day.get('cachedRequests') or 0)} of {n(day['requests'])}"],
                ["Bandwidth, 24 hours", f"{(day.get('bytes') or 0) / 1e6:,.1f} MB"],
                ["Of it from the cache", f"{(day.get('cachedBytes') or 0) / 1e6:,.1f} MB"],
                ["Encrypted requests", f"{share(day.get('encryptedRequests') or 0, day['requests']):.0%}"],
            ],
        )
    else:
        area("cache", "fine", "No requests in a day, so nothing came from the cache.", [])

    # upkeep: is the dashboard itself still reading, and what runs out
    notes, st = [], "fine"
    done = when(at(s, "summary", "finished"))
    every = num(at(s, "poller", "interval_s")) or 300
    token = when(at(s, "token_verify", "result", "expires_on"))
    certs = [t for t in dates(at(s, "ssl", "result")) if t > now - 86400 * 400]
    steps = dct(at(s, "summary", "steps"))
    failing = sorted(
        str(k)[:40] for k, v in steps.items() if isinstance(v, dict) and not v.get("ok") and k not in ignore
    )
    zone = dct(at(s, "zone", "result"))
    if done is None or now - done > L["stale_act_s"]:
        st = worst(st, "act")
        notes.append(
            "The dashboard has not read anything for over an hour."
            if done
            else "The dashboard has not finished a reading yet."
        )
    elif now - done > L["stale"] * every:
        st = worst(st, "watch")
        notes.append("The dashboard's last reading is late.")
    if at(s, "token_verify", "result", "status") not in (None, "active"):
        st = worst(st, "act")
        notes.append("The token is not active any more.")
    if token:
        d = (token - now) / 86400
        if d < L["token_days"]:
            st = worst(st, "act" if d < L["token_act_days"] else "watch")
            notes.append(f"The token runs out in {max(0, d):.0f} days." if d > 0 else "The token has run out.")
    if certs and (min(certs) - now) / 86400 < L["cert_days"]:
        st = worst(st, "watch")
        notes.append(f"A certificate runs out in {max(0, (min(certs) - now) / 86400):.0f} days.")
    if zone and (zone.get("status") != "active" or zone.get("paused")):
        st = worst(st, "act")
        notes.append("The zone is paused or not active.")
    if failing:
        st = worst(st, "watch")
        notes.append(f"{len(failing)} of the dashboard's own readings fail: {', '.join(failing[:4])}.")
    dns = sum(num(at(r, "count")) for r in lst(at(s, "dns_analytics", "zone", "by_hour")))
    area(
        "upkeep",
        st,
        " ".join(notes) or "The dashboard reads on time, and nothing runs out soon.",
        [
            ["Last reading", done and f"{max(0, now - done) / 60:.0f} minutes ago" or None],
            ["Token runs out in", token and f"{(token - now) / 86400:.0f} days" or None],
            ["Next certificate runs out in", certs and f"{(min(certs) - now) / 86400:.0f} days" or None],
            ["Zone", isinstance(zone.get("status"), str) and zone["status"][:30] or None],
            ["Readings that fail", ", ".join(failing) or "none"],
            ["Name lookups, 24 hours", n(dns) if dns else None],
        ],
    )
    return [out[k] for k, _ in AREAS]


class Meter:
    """Reads the dashboard's address. Nothing but a GET, to the one address in your settings."""

    def __init__(self, url, limits=None, ignore=(), timeout=12):
        self.url, self.limits, self.ignore, self.timeout = url, limits or {}, tuple(ignore), timeout

    def look(self):
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(
            urllib.request.Request(self.url, headers={"Accept": "application/json"}), timeout=self.timeout
        ) as r:
            raw = r.read(16_000_001)
        if len(raw) > 16_000_000:
            raise ValueError("the dashboard's state is over 16 MB")
        s = json.loads(raw)
        if not isinstance(s, dict):
            raise ValueError("the dashboard's state is not what was expected")
        return str(s.get("summary", {}).get("zone_name") or "the site")[:80], read(
            s, limits=self.limits, ignore=self.ignore
        )


class Gauges:
    """The part of Game about the gauges. The dashboard is only asked from a thread of its own, never with the lock held."""

    def gauges_setup(self, meter=None, every_hours=6, patience_minutes=30):
        self.meter, self.reading, self.gauge_t, self.gauge_on, self.gauge_every, self.gauge_patience = (
            meter,
            None,
            0,
            False,
            3600 * every_hours,
            60 * patience_minutes,
        )
        self.gauge = dict(t=0, read=0, name="", areas=[], told={}, why="")
        try:
            self.gauge.update(json.loads((self.root / "gauges.json").read_text()))
        except Exception:
            pass
        o = self.gauge.pop("open", None)  # a reading that was open at a restart stays open, an alarm stays an alarm
        if self.meter and isinstance(o, dict) and isinstance(o.get("done"), list) and self.gauge["areas"]:
            done = [d for d in o["done"] if isinstance(d, dict) and {"key", "by", "state"} <= set(d)]
            todo = [a["key"] for a in self.gauge["areas"] if a["key"] not in {d["key"] for d in done}]
            if todo:  # whoever was in the middle of one checks it again
                self.reading = dict(todo=todo, done=done, busy=0, alarm=bool(o.get("alarm")), t=float(o.get("t") or 0))

    def gauges_keep(self):
        """Saves the gauges and an open reading. One saver at a time: two at once take each other's file away. Never called
        with the game's lock held. A save that fails is said in the log and breaks nothing: the reading and its report go on."""
        if not self.save:
            return
        with KEEPING:
            with self.cond:
                r = self.reading
                text = json.dumps(dict(self.gauge, open=r and dict(done=r["done"], alarm=r["alarm"], t=r["t"])))
            try:
                f = self.root / "gauges.json"
                t = f.with_suffix(".tmp")
                t.write_text(text)
                t.replace(f)
            except OSError as e:
                print("gauges: could not be saved:", repr(e)[:160], flush=True)

    def gauges_look(self):
        """Every quarter of an hour: ask the dashboard. A reading is opened when one is due, or at once when an area has turned to "act"."""
        if not self.meter or self.gauge_on or time.time() - self.gauge_t < 900 / self.speed:
            return
        self.gauge_t, self.gauge_on = time.time(), True

        def look():
            try:
                try:
                    name, areas = self.meter.look()
                    why = ""
                except Exception as e:
                    name, areas, why = (
                        self.gauge["name"],
                        [
                            dict(a, state="act", line="The dashboard does not answer.") if a["key"] == "upkeep" else a
                            for a in self.gauge["areas"]
                        ]
                        or [
                            dict(
                                key="upkeep",
                                hero="Moss",
                                state="act",
                                line="The dashboard does not answer.",
                                figures=[],
                            )
                        ],
                        repr(e)[:160],
                    )
                day = days.day()
                told = {k: v for k, v in self.gauge["told"].items() if v == day}
                new = [a["key"] for a in areas if a["state"] == "act" and a["key"] not in told]
                with self.cond:
                    self.gauge.update(
                        t=time.time(), name=name, areas=areas, why=why, told=dict(told, **{k: day for k in new})
                    )
                    due = time.time() - self.gauge["read"] >= self.gauge_every / self.speed and not (
                        self.night_due() or self.evening()
                    )
                    if self.reading and new:
                        self.reading["alarm"] = True  # an open reading becomes pressing too
                    if not self.reading and (new or due) and len(areas) > 1:
                        self.reading = dict(
                            todo=[a["key"] for a in areas], done=[], busy=0, alarm=bool(new), t=time.time()
                        )
                        opened = True
                    else:
                        opened = False
                    self.touch()
                self.gauges_keep()
                if new:
                    self.tell(
                        "Village bell",
                        f"The {' and the '.join(new)} gauge {'needs' if len(new) == 1 else 'need'} a look. The figures are on the Desk",
                        "note",
                    )
                elif opened:
                    self.tell("Village bell", "Time to check the gauges at the camp", "note")
            except Exception as e:
                print("gauges:", repr(e), flush=True)
            finally:
                self.gauge_on = False

        threading.Thread(target=look, daemon=True).start()

    def gauges_mine(self, h):
        """What is left for this hero to check: their own areas first, then their partner's."""
        todo = self.reading["todo"] if self.reading else []
        own = [k for k in todo if dict(AREAS)[k] == h]
        return own or todo

    def gauges_options(self, h, at):
        return (
            [CHECK(self.gauges_mine(h)[0])]
            if self.reading and self.reading["todo"] and at == AT and not self.weary(h)
            else []
        )

    def gauges_goals(self, h):
        return [AT] if self.reading and self.reading["todo"] and self.h[h]["place"] != AT and not self.weary(h) else []

    def gauges_view(self, h):
        if not (self.reading and self.reading["todo"]):
            return ""
        return (
            (
                f" The village bell rang for the gauges: one of them needs a look. Check them at the {AT} now: "
                if self.gauges_pressing()
                else f" At the {AT} the gauges wait to be checked: "
            )
            + ", ".join(self.gauges_mine(h))
            + "."
        )

    def gauges_pressing(self, late=False):
        """An alarm does not wait, at any hour of the day. An ordinary reading has waited long enough after patience_minutes (30), but not in the evening."""
        r = self.reading
        return bool(
            r
            and r["todo"]
            and (r["alarm"] or not late and time.time() - r.get("t", 0) >= self.gauge_patience / self.speed)
        )

    def gauges_must(self, h, late=False):
        """While a reading presses, a hero who is fit has nothing else on offer: the check when at the camp, else the way there."""
        me = self.h[h]
        if me["energy"] < 25 or me["food"] < 25 or not self.gauges_pressing(late):
            return None
        return self.gauges_options(h, me["place"]) or ([f"go to the {AT}"] if me["place"] != AT else None)

    def gauges_do(self, h, a):
        if not a.startswith("check the ") or not a.endswith(" gauge"):
            return False
        key = a[10:-6]
        with self.cond:
            r = self.reading
            ok = r and key in r["todo"] and self.h[h]["place"] == AT
            if ok:
                r["todo"].remove(key)
                r["busy"] += 1
                self.touch()
        if not ok:
            self.tell(h, "went to check a gauge, but it had been checked already", "fail")
            return True
        try:
            self.busy_for(h, "checking the gauges", 5)
        except BaseException:
            with self.cond:
                r["todo"].insert(0, key)
                r["busy"] -= 1
            raise
        with self.cond:
            area = next((x for x in self.gauge["areas"] if x["key"] == key), None)
            state = area["state"] if area else "watch"
        self.spend(h, 1, 1)
        self.tell(
            h, f"checked the {key} gauge: {WORDS[state]}", "act" if state == "fine" else "note"
        )  # the word only: the figures stay behind the Desk's key
        with self.cond:
            r["done"].append(dict(key=key, by=h, state=state))
            r["busy"] -= 1
            end = not r["todo"] and not r["busy"]
            self.touch()
        if end:
            self.gauges_end(r)
        else:
            self.gauges_keep()
        return True

    def gauges_end(self, r):
        with self.cond:
            areas, name = list(self.gauge["areas"]), self.gauge["name"]
            self.gauge["read"] = time.time()
            self.reading = None
            by = {d["key"]: d["by"] for d in r["done"]}
        self.gauges_keep()
        bad = [a for a in areas if a["state"] != "fine"]
        worst = max((a["state"] for a in areas), key=RANK.get, default="fine")
        text = "\n".join(
            [
                f"The gauges of {name}, read on {days.day()}. "
                + (
                    "Everything is as usual."
                    if not bad
                    else f"{len(bad)} of {len(areas)} areas are not as usual: {', '.join(a['key'] for a in bad)}."
                ),
                "",
                *[
                    line
                    for a in areas
                    for line in (
                        f"{a['key'].upper()}: {a['state']} (checked by {by.get(a['key'], a['hero'])})",
                        a["line"],
                        *[f"- {k}: {v}" for k, v in a["figures"]],
                        "",
                    )
                ],
                "Counts from the status codes and the origin are sampled by the provider, so they are estimates.",
            ]
        )
        if self.desk and (
            bad or r["alarm"] or self.gauge.get("filed") != days.day()
        ):  # a quiet reading is filed once a day; one that found something, every time
            try:
                self.desk.file_report(f"The gauges of {name}: {WORDS[worst]}", text)
                self.gauge["filed"] = days.day()
                self.gauges_keep()
            except Exception as e:
                print("gauges report:", repr(e), flush=True)
        self.tell(
            "Village bell",
            "The gauges are checked: "
            + (
                "all is as usual"
                if not bad
                else f"the {' and the '.join(a['key'] for a in bad)} gauge {'is' if len(bad) == 1 else 'are'} not as usual. The figures are on the Desk"
            ),
            "win" if not bad else "note",
        )
        self.paid("gauges", days.day())  # the first reading of a day is paid, like the sweep

    def gauges_state(self):
        """For the watch page: areas and words, no figures and no name."""
        return (
            dict(
                areas=[dict(key=a["key"], hero=a["hero"], state=a["state"]) for a in self.gauge["areas"]],
                left=len(self.reading["todo"]) if self.reading else 0,
            )
            if self.meter and self.gauge["areas"]
            else None
        )

    def gauges_desk(self):
        """For the Desk: everything."""
        with self.cond:
            return (
                dict(
                    name=self.gauge["name"],
                    t=self.gauge["t"],
                    read=self.gauge["read"],
                    why=self.gauge["why"],
                    areas=list(self.gauge["areas"]),
                )
                if self.meter
                else None
            )
