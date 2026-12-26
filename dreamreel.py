"""The morning reel: about a minute made of the night's dreams, with the heroes' own beep voices. dreammaker.py makes it; this part decides when.

The night is cut into eight equal parts. When a part is over, its best dream gets a moving picture (a shared, bad or returning one first), so the
work is spread over the night: 2.5 minutes an hour on the 16 GB card, only while nobody uses the chat model, no news reel is being made and there is
room beside the chat model, which is never sent away for this. The reel is put together after the last dream and is ready when they wake.
Nothing is uploaded. Clips and reels are in <desk_dir>/dreams, 14 nights, and are not part of the backup."""

import json, math, os, random, re, shutil, signal, subprocess, sys, time
from datetime import datetime, timedelta
from pathlib import Path

HERE, NIGHT = Path(__file__).parent, re.compile(r"\d{4}-\d\d-\d\d")
WATCH = "watch the dream reel"
CLIPS, LEAST, TRIES, KEEP = 8, 4, 3, 14  # clips in a reel, fewest that make one, attempts, nights kept
CLIP_ROOM = 5600  # MB a clip needs on the card: 4.75 GB measured, with some air
LATE, PATIENCE = 3, 900  # hours after waking when it is made of what there is; seconds one step may take


class Reel:
    """The part of Game about the morning reel. Its own thread, dream_loop, does the work; the heroes only watch."""

    def reel_setup(self, films=None, free=None, setup=None):
        self.dream_setup = setup or {}
        self.dream_films = Path(films) if films else None
        self.dream_free = free or (lambda: True)
        self.clip_on = False
        self.dream_reels, self.dream_miss, self.dream_seat = [], {}, set()
        if not self.dream_films:
            return
        self.dream_films.mkdir(parents=True, exist_ok=True)
        for f in sorted(self.dream_films.glob("*.json")):
            try:
                r = json.loads(f.read_text())
                assert (
                    NIGHT.fullmatch(r["id"])
                    and f.stem == r["id"]
                    and type(r["at"]) in (int, float)
                    and type(r["seconds"]) in (int, float)
                    and type(r["dreams"]) is int
                    and type(r["seen"]) is list
                )
                if self.dream_film(r["id"]):
                    self.dream_reels.append(r)
            except Exception as e:
                print("dream reel record unreadable", f.name, repr(e), flush=True)

    # --- which dreams ---------------------------------------------------------------------------------
    def slots(self):
        return math.ceil(((self.dawn - self.bed) % 24) * 60 / self.dream_every)

    def reel_picks(self, name, over):
        """The best dream of every part of the night that is over."""
        D = [d for d in self.dreams if d["night"] == name]
        every = max(1, math.ceil(self.slots() / CLIPS))
        now = int(self.slot()[0])
        out = []
        for k in sorted({d["slot"] // every for d in D}):
            g = [d for d in D if d["slot"] // every == k]
            last = min(k * every + every, self.slots()) - 1
            if over or now > last or g[-1]["slot"] == last:
                out.append(
                    max(
                        g,
                        key=lambda d: (
                            4 * bool(d.get("bad")) + 3 * bool(d.get("both")) + bool(d.get("again")),
                            random.Random(f"{name}{d['slot']}").random(),
                        ),
                    )
                )
        return out

    # --- making it ----------------------------------------------------------------------------------------
    def dream_loop(self):
        while not self.stop:
            try:
                self.dream_tick()
            except Exception as e:
                print("dream reel:", repr(e)[:400], flush=True)
                time.sleep(min(20, 600 / self.speed))
            time.sleep(min(5, 60 / self.speed))

    def dream_tick(self):
        """At most one step: a clip, or the reel."""
        if not self.night_on or not self.dream_films or not self.dreams:
            return
        name = self.dreams[-1]["night"]
        D = [d for d in self.dreams if d["night"] == name]
        if self.dream_film(name) or self.dream_miss.get(name, 0) >= TRIES:
            return
        asleep = self.night_due() and self.night_name() == name
        t = self.local()
        since = (
            (t.replace(tzinfo=None) - datetime.fromisoformat(name)).total_seconds() / 3600 - 24 - self.dawn
        )  # hours since they got up
        if since > 24:
            return  # an old night without a reel stays without one
        picks = self.reel_picks(name, not asleep)
        d = self.dream_films / name
        d.mkdir(exist_ok=True)
        clip = lambda x: d / f"{x['slot']}.webp"
        todo = [x for x in picks if not clip(x).is_file() and self.dream_miss.get((name, x["slot"]), 0) < TRIES]
        if todo and since < LATE:
            x = todo[0]
            c = self.paper["cur"]
            if c and c["stage"] == "making" or not self.dream_free():
                return
            self.clip_on = True
            try:
                self.dream_make(
                    "clip",
                    d / "clip.json",
                    dict(
                        text=x["text"],
                        seed=random.Random(f"{name}{x['slot']}").randrange(1, 2**31),
                        out=str(clip(x)),
                        setup=self.dream_setup,
                    ),
                )
            except Exception:
                self.dream_miss[(name, x["slot"])] = self.dream_miss.get((name, x["slot"]), 0) + 1
                raise
            finally:
                self.clip_on = False
            return
        if asleep and D[-1]["slot"] < self.slots() - 1:
            return  # more dreams to come
        have = [x for x in picks if clip(x).is_file()]
        if len(have) < LEAST:
            self.dream_miss[name] = TRIES
            print(f"dream reel: only {len(have)} clips for {name}, no reel", flush=True)
            return
        at = lambda x: f"{datetime.fromtimestamp(x['t'], self.zone):%H:%M}"
        day = datetime.fromisoformat(name)
        try:
            made = self.dream_make(
                "reel",
                d / "reel.json",
                dict(
                    title=f"{day:%B} {day.day}",
                    of=len(D),
                    out=str(self.dream_films / f"{name}.mp4"),
                    dreams=[
                        dict(
                            text=x["text"],
                            who=x["who"],
                            at=at(x),
                            both=bool(x.get("both")),
                            bad=bool(x.get("bad")),
                            clip=str(clip(x)),
                        )
                        for x in have
                    ],
                ),
            )
        except Exception:
            self.dream_miss[name] = self.dream_miss.get(name, 0) + 1
            raise
        self.dream_done(name, len(have), len(D), made["seconds"])

    def dream_done(self, name, n, of, seconds):
        r = dict(id=name, at=self.wall(), seconds=seconds, dreams=n, of=of, seen=[])
        with self.cond:
            self.dream_reels = [x for x in self.dream_reels if x["id"] != name] + [r]
            self.dream_keep(r)
            self.touch()
        self.tell("Village bell", f"The night's dreams are a reel now, {n} of {of}", "note")
        for f in sorted(self.dream_films.iterdir()):  # only what this part made itself, by its name
            if (
                NIGHT.fullmatch(f.name[:10])
                and f.name[:10] < f"{datetime.fromisoformat(name) - timedelta(days=KEEP - 1):%F}"
                and not f.is_symlink()
            ):
                if f.is_dir() and NIGHT.fullmatch(f.name):
                    shutil.rmtree(f)
                elif f.name[10:] in (".mp4", ".json"):
                    f.unlink()
        with self.cond:
            self.dream_reels = [x for x in self.dream_reels if self.dream_film(x["id"])]
            self.touch()

    def dream_keep(self, r):
        f = self.dream_films / f"{r['id']}.json"
        t = f.with_suffix(".tmp")
        t.write_text(json.dumps(r))
        t.replace(f)

    def dream_make(self, what, job, data):
        """Runs dreammaker.py and waits; ends it when the game stops or it takes too long. Tests put their own function here."""
        job.write_text(json.dumps(data))
        end = time.time() + PATIENCE
        p = subprocess.Popen(
            [sys.executable, "-B", str(HERE / "dreammaker.py"), what, str(job)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True,
        )
        while True:
            try:
                out, err = p.communicate(timeout=1)
                break
            except subprocess.TimeoutExpired:
                if self.stop or time.time() > end:
                    os.killpg(p.pid, signal.SIGKILL)
                    p.communicate()
                    raise RuntimeError(f"{what} stopped: " + ("the game ends" if self.stop else "it took too long"))
        if p.returncode:
            raise RuntimeError(f"{what}: {err.decode(errors='replace')[-300:]}")
        return json.loads(out or b"{}")

    # --- watching it ------------------------------------------------------------------------------------------
    def dream_film(self, name):
        f = self.dream_films / f"{name}.mp4" if self.dream_films and NIGHT.fullmatch(name) else None
        return f if f and f.is_file() and not f.is_symlink() else None

    def dream_unseen(self, h):
        """Last night's reel, if this hero has not watched it yet today."""
        r = self.dream_reels[-1] if self.dream_reels else None
        return (
            r
            if r
            and h not in r["seen"]
            and self.wall() - r["at"] < 12 * 3600
            and not self.evening()
            and not self.night_due()
            else None
        )

    def dream_must(self, h):
        return [WATCH] if self.phase == "roam" and self.h[h]["place"] == "camp" and self.dream_unseen(h) else None

    def dream_do(self, h, a):
        if a != WATCH:
            return False
        with self.cond:
            r = self.dream_unseen(h)
            if not r:
                return True
            self.dream_seat.add(h)
            self.touch()
        try:
            self.busy_for(h, "watching", 45)
        finally:
            with self.cond:
                self.dream_seat.discard(h)
                self.touch()
        with self.cond:
            r["seen"] = sorted({*r["seen"], h})
            self.dream_keep(r)
            self.touch()
        self.tell(h, "watched the reel of last night's dreams")
        return True

    def reel_state(self):
        return dict(
            seat=sorted(self.dream_seat),
            reels=[
                dict(id=r["id"], seconds=r["seconds"], dreams=r["dreams"], of=r["of"])
                for r in list(reversed(self.dream_reels))[:7]
            ],
        )
