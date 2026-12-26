"""Night and dreams. From `from` to `to` by the user's own clock (config "night", with its time zone) the heroes sleep in their cottages. The model
rests too and is woken only for a dream, one every quarter of an hour, taking turns. An alarm, a quest or a Desk question for right now gets them up.

Code picks what a dream is made of: things and places from this world only, never Desk material and never news. The model writes the words.
Dreams are read by nobody but the user: they change nothing, earn nothing and reach no decision. They are kept in dreams.jsonl for 14 nights."""

import json, re, time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from heroworld.atlas.land import LAND

KEEP, TRIES = 14, 3  # nights kept, attempts at one dream
#        the first half of the night stays close to the day, the second half gets strange
MILD = (
    "it is as big as a house",
    "it is warm like fresh bread",
    "it hums a tune nobody taught it",
    "it is where it should not be",
    "it follows you everywhere",
    "nobody else can see it",
    "it is snowing, but the snow is soft and warm",
    "you have a whole cupboard full of them",
)
STRANGE = (
    "it can talk, but only asks questions",
    "time runs backwards",
    "the sky is below your feet",
    "two places have become one",
    "everyone you meet has your face",
    "it turns into something else whenever you look away",
    "you are as small as a beetle",
    "the ground is made of water and you walk on it",
    "you can fly, but only very slowly",
    "the colours make sounds",
)
BAD = (
    "it is far too big and it is looking for you",
    "your legs will not run",
    "the bell rings and nobody comes",
    "every door leads back to it",
)
hour = lambda v, d: v if type(v) in (int, float) and 0 <= v < 24 else d
clock = lambda h: f"{int(h):02}:{round(h % 1 * 60):02}"


def sound(text):
    """The dream if it can be shown: 6 to 45 words in plain letters that end where a sentence ends. Otherwise None."""
    t = " ".join(str(text or "").replace("’", "'").replace("—", ", ").split()).strip('"“”* ')
    t = re.sub(r"\s+,", ",", t)
    return t if re.fullmatch(r"[A-Za-z][A-Za-z ,.;:'!?\-]*[.!?]", t) and 6 <= len(t.split()) <= 45 else None


class Night:
    """The part of Game about the night. Uses its lock, shelf, buildings, places and helpers."""

    wall = staticmethod(time.time)  # a test puts its own clock here

    def night_setup(self, config=None):
        c = config if isinstance(config, dict) else {}
        self.night_on = config is not None and not c.get("off")
        try:
            self.zone = ZoneInfo(str(c.get("timezone") or "UTC"))
        except Exception as e:
            print("night: unknown time zone, the heroes keep no nights:", repr(e), flush=True)
            self.zone, self.night_on = ZoneInfo("UTC"), False
        self.bed, self.dawn, self.dusk = hour(c.get("from"), 23), hour(c.get("to"), 7), hour(c.get("evening"), 22)
        if self.bed == self.dawn:
            self.night_on = False
        m = c.get("dream_minutes")
        self.dream_every = m if type(m) in (int, float) and 2 <= m <= 240 else 15
        self.dreams, self.missed, self.scare = [], {}, None
        try:
            lines = (self.root / "dreams.jsonl").read_text().splitlines()
        except OSError:
            lines = []
        for n, l in enumerate(lines, 1):
            try:
                x = json.loads(l)
                assert (
                    x["who"] in self.h
                    and re.fullmatch(r"\d{4}-\d\d-\d\d", x["night"])
                    and type(x["slot"]) is int
                    and type(x["t"]) in (int, float)
                    and sound(x["text"]) == x["text"]
                )
                self.dreams.append(x)
            except Exception as e:
                print(f"dreams.jsonl line {n} skipped:", repr(e), flush=True)

    # --- what time it is ---------------------------------------------------------------------------
    def local(self):
        return datetime.fromtimestamp(self.wall(), self.zone)

    def between(self, a, b):
        t = self.local()
        h = t.hour + t.minute / 60 + t.second / 3600
        return self.night_on and (a <= h < b if a < b else h >= a or h < b)

    def night_due(self):
        return self.between(self.bed, self.dawn)

    def evening(self):
        return self.dusk != self.bed and self.between(self.dusk, self.bed) and not self.night_due()

    def night_name(self):
        return f"{self.local().replace(tzinfo=None) - timedelta(hours=self.dawn):%F}"  # the day the night began on

    def slot(self):
        t = self.local()
        return divmod(((t.hour + t.minute / 60 + t.second / 3600 - self.bed) % 24) * 60, self.dream_every)

    def woken(self):
        return bool(self.alarm() or self.inbox() or self.urgent())

    def dream_due(self):
        """The number of the dream that is due now, or None. Dreams come in the middle of their quarter of an hour; a missed one is not made up for."""
        if self.phase != "night" or not self.night_due():
            return None
        n, gone = self.slot()
        n, name = int(n), self.night_name()
        return (
            None
            if gone < self.dream_every / 2
            or self.missed.get((name, n), 0) >= TRIES
            or any(d["night"] == name and d["slot"] == n for d in self.dreams[-300:])
            else n
        )

    # --- the evening: whatever they do, they stay around home --------------------------------------------
    def evening_options(self, h, out):
        """In the last hour before bed nobody sets out any more: the way home if they are away, otherwise everything there is to do at home."""
        home = LAND["camp"]["area"]
        if LAND[self.h[h]["place"]]["area"] != home:
            return [a for a in out if a.startswith("eat ")] + ["go to the camp"]
        return [a for a in out if not a.startswith("go to the ") or LAND.get(a[10:], {}).get("area") == home]

    def night_view(self):
        return "\nIt is late in the evening. You two stay around home now and soon go to bed." if self.evening() else ""

    # --- the night ----------------------------------------------------------------------------------------
    def night(self):
        """From going to bed until morning, or until something gets them up. They stand at the camp when this begins and when it ends."""
        t0 = self.wall()
        back = self.night_name() == getattr(self, "slept", None)
        self.slept = self.night_name()
        with self.cond:
            self.quest, self.items = None, []
            self.gate = self.free = True
            self.lever = self.key = None
            self.events.clear()
            for h in self.h:
                self.h[h].update(
                    say="", think="", by="", doing="sleeping", home=h if self.has(f"{h}'s cottage") else None
                )
            self.phase = "night"
            self.touch()
        self.tell(
            "Village bell",
            "All is quiet again. Fern and Moss go back to bed"
            if back
            else f"The night bell rings. Fern and Moss go to bed until {clock(self.dawn)}",
            "note",
        )
        try:
            while not self.stop and self.night_due() and not self.woken():
                n = self.dream_due()
                if n is not None and self.has_time():
                    self.dream_one(n)
                with self.cond:
                    self.cond.wait(min(1, 6 / self.speed))
        finally:
            foe = self.wards.siege.get("boss") if self.alarm() else None
            self.scare = foe or self.scare
            slept = max(0, self.wall() - t0) / 3600
            with self.cond:
                for h, me in self.h.items():
                    me.update(
                        say="",
                        think="",
                        doing="resting",
                        home=None,
                        energy=round(min(100, me["energy"] + 15 * slept), 1),
                    )
                self.phase = "rest"
                self.free = False
                self.touch()
        if not self.stop and not self.night_due():
            self.scare = None
            self.tell("Village bell", "Good morning! Fern and Moss are up", "note")
            self.dreams_tidy()
        elif not self.stop:
            self.tell("Village bell", "Up, up! Something cannot wait until morning", "note")
        self.keep_journal()

    # --- dreaming -------------------------------------------------------------------------------------------
    def dream_parts(self, h, n):
        """What this dream is made of. Later dreams are stranger; things return; now and then both dream the same; a night with an alarm brings a bad one."""
        R = self.rng
        name = self.night_name()
        before = [d for d in self.dreams if d["night"] == name]
        half = n * self.dream_every >= (self.dawn - self.bed) % 24 * 30
        things = sorted(set(self.shelf)) + sorted({b["kind"] for b in self.built}) or ["campfire"]
        places = sorted(p for p in self.visited if p in LAND) or ["camp"]
        a, b = R.choice(things), R.choice([x for x in things if x not in ("campfire",)] or things)
        again = bool(before) and R.random() < 0.35
        if again:
            a = before[-1]["things"][0]
        if self.scare:
            a, twist, bad, self.scare = self.scare, R.choice(BAD), True, None
        else:
            twist, bad = R.choice(STRANGE if half else MILD), False
        return dict(
            things=[a] + [b] * (b != a),
            place=R.choice(places),
            twist=twist,
            both=not bad and R.random() < 0.15,
            bad=bad,
            again=again and not bad,
        )

    def dream_one(self, n):
        """One dream, by the hero whose turn it is. Called by the night itself, so there is never more than one at a time."""
        h = list(self.h)[n % 2]
        name = self.night_name()
        p = self.dream_parts(h, n)
        try:
            text = sound(self.brain.dream(h, self.other(h), p))
        except Exception as e:
            if type(e).__name__ == "Paused":
                return  # the card is taken: later in this quarter of an hour, perhaps
            print("night: no dream", repr(e), flush=True)
            text = None
        if not text:
            self.missed[(name, n)] = self.missed.get((name, n), 0) + 1
            self.scare = p["things"][0] if p["bad"] else self.scare
            return
        x = dict(night=name, slot=n, t=self.wall(), who=h, text=text, **p)
        with self.cond:
            if self.phase != "night":
                return
            self.dreams.append(x)
            for k in self.h:
                self.h[k].update(say=text if k == h or p["both"] else "", say_t=time.time())
            if self.save:
                f = self.root / "dreams.jsonl"
                torn = f.exists() and f.stat().st_size and not f.read_bytes().endswith(b"\n")
                with open(f, "a") as o:
                    o.write("\n" * bool(torn) + json.dumps(x, ensure_ascii=False) + "\n")
            self.touch()

    def dreams_tidy(self):
        """Once a morning: only the last nights are kept."""
        with self.cond:
            keep = set(sorted({d["night"] for d in self.dreams})[-KEEP:])
            old = len(self.dreams)
            self.dreams = [d for d in self.dreams if d["night"] in keep]
            self.missed = {}
            if self.save and len(self.dreams) != old:
                f = self.root / "dreams.jsonl"
                t = f.with_suffix(".tmp")
                t.write_text("".join(json.dumps(d, ensure_ascii=False) + "\n" for d in self.dreams))
                t.replace(f)

    def night_state(self):
        if not self.night_on:
            return None
        last = self.dreams[-1]["night"] if self.dreams else None
        return dict(
            **self.reel_state(),
            asleep=self.phase == "night",
            evening=self.evening(),
            bed=clock(self.bed),
            dawn=clock(self.dawn),
            night=last,
            dreams=[
                dict(
                    who=d["who"],
                    text=d["text"],
                    at=f"{datetime.fromtimestamp(d['t'], self.zone):%H:%M}",
                    both=bool(d.get("both")),
                    bad=bool(d.get("bad")),
                )
                for d in self.dreams
                if d["night"] == last
            ],
        )
