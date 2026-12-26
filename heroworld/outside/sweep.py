"""The sweep: Fern and Moss clear out the news pipeline's old video files, one visible step at a time. Code decides what may go, the heroes only do
it. "report" (the default) counts and writes the list to the Desk but touches nothing; "on" does it, and only the user turns that on.
What may go: a run folder over 7 days old whose final.mp4 is byte for byte the saved copy; a saved video over 30 days old moves to the archive.
What never goes: an only copy, a video that waits for review or publishing, failed runs, pictures, settings, anything not named like a run."""

import hashlib, json, os, re, shutil, threading, time, urllib.request
from datetime import datetime, timezone
from pathlib import Path
from heroworld import days

RUN = re.compile(r"\d{4}-\d\d-\d\d-\d{6}")
DRAFT, REEL = "sweep out an old draft", "carry an old reel to the vault"
COUNT = {DRAFT: "count an old draft", REEL: "count an old reel"}
AT = "library"
DAYS = {"draft": 7, "reel": 30}


def digest(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def plain(p):
    return p.is_file() and not p.is_symlink()


def same(a, b):
    return plain(a) and plain(b) and a.stat().st_size == b.stat().st_size and digest(a) == digest(b)


class News:
    """What the news app says about itself. Only ever asks, never changes anything there."""

    def __init__(self, url):
        self.url = url.rstrip("/")

    def get(self, path, **h):
        with urllib.request.urlopen(urllib.request.Request(self.url + path, headers=h), timeout=8) as r:
            return r.status, r.read(4_000_000)

    def held(self):
        """Runs that wait for review or publishing. Raises if that is not clear: then nothing is swept."""
        d = json.loads(self.get("/news/api/ui/review")[1])
        rows = d["pending"] + d["approved"]
        if len(d["pending"]) >= 50:
            raise ValueError("the review list is cut off")
        return {r["mp_v2_run_id"] for r in rows}

    def busy(self):
        return any(r["status"] not in ("completed", "failed") for r in json.loads(self.get("/api/runs")[1])["runs"])

    def plays(self, run):
        try:
            return self.get(f"/news/videos/{run}.mp4", Range="bytes=0-0")[0] in (200, 206)
        except Exception:
            return False


class Broom:
    def __init__(self, output, vault, news, mode="report", mount=None, clock=time.time, move=True, films=None):
        self.films = films and Path(films)  # the reels on the Desk count as saved copies too
        self.out, self.vault, self.news, self.mode, self.mount, self.clock, self.moves = (
            Path(output),
            Path(vault),
            news,
            mode,
            mount,
            clock,
            move,
        )

    def old(self, name, p, days):
        """By its name and by its date on the disk: both have to be old."""
        t = datetime.strptime(name, "%Y-%m-%d-%H%M%S").replace(tzinfo=timezone.utc).timestamp()
        return self.clock() - max(t, p.stat().st_mtime) > days * 86400

    def copy_of(self, run):
        return next(
            (
                p
                for p in (
                    self.out / "news" / f"{run}.mp4",
                    self.vault / f"{run}.mp4",
                    *([self.films / f"{run}.mp4"] if self.films else []),
                )
                if plain(p)
            ),
            None,
        )

    def check(self, kind, run, held):
        """Why this must stay, or None if it may go. Asked again right before anything happens."""
        try:
            if not RUN.fullmatch(run) or self.out.is_symlink() or (self.out / "news").is_symlink():
                return "not a run"
            p = self.out / run if kind == "draft" else self.out / "news" / f"{run}.mp4"
            if p.is_symlink() or not (p.is_dir() if kind == "draft" else p.is_file()):
                return "not there"
            if kind == "reel" and not self.moves:
                return "moving is switched off"
            if run in held:
                return "waits for review or publishing"
            if kind == "draft":
                if not (p / "final.mp4").exists():
                    return "failed run without a video"
                if not self.old(run, p, DAYS[kind]):
                    return "too new"
                c = self.copy_of(run)
                if not c:
                    return "the only copy of this video"
                return None if same(p / "final.mp4", c) else "differs from the saved copy"
            return None if self.old(run, p, DAYS[kind]) else "too new"
        except (OSError, ValueError) as e:
            return f"could not be checked ({type(e).__name__})"

    def size(self, kind, run):
        p = self.out / run if kind == "draft" else self.out / "news" / f"{run}.mp4"
        return sum(f.lstat().st_size for f in p.rglob("*") if not f.is_dir()) if kind == "draft" else p.stat().st_size

    def plan(self):
        """(what may go, what stays and why). Raises if the news app cannot be asked or is making a video."""
        if self.news.busy():
            raise RuntimeError("a video is being made")
        held, go, stay = self.news.held(), [], []
        names = [("draft", d.name) for d in sorted(self.out.iterdir()) if RUN.fullmatch(d.name)] + [
            ("reel", f.stem)
            for f in sorted((self.out / "news").glob("*.mp4"))
            if RUN.fullmatch(f.stem) and not f.is_symlink()
        ]
        for kind, run in names:
            why = self.check(kind, run, held)
            (stay if why else go).append(
                dict(kind=kind, run=run, bytes=self.size(kind, run), **({"why": why} if why else {}))
            )
        return go, stay

    def do(self, step):
        """One step for real. Returns what happened; raises nothing that would leave half a job behind."""
        if self.mode != "on":
            return "only counted"
        kind, run = step["kind"], step["run"]
        try:
            if self.news.busy():
                return "left: a video is being made"
            why = self.check(kind, run, self.news.held())
            if why:
                return "left: " + why
            return self.drop(run) if kind == "draft" else self.move(run)
        except Exception as e:
            print("sweep:", repr(e), flush=True)
            return f"left: {type(e).__name__}"

    def drop(self, run):
        shutil.rmtree(self.out / run)
        return "deleted"  # rmtree does not follow links

    def move(self, run):
        """Copy, compare, put a link in its place, see that it still plays, and only then let the original go."""
        src, dst = self.out / "news" / f"{run}.mp4", self.vault / f"{run}.mp4"
        part, aside = dst.with_suffix(".part"), src.with_suffix(".moving")
        if self.mount and not os.path.ismount(self.mount):
            return "left: the archive disk is not there"
        if shutil.disk_usage(self.mount or self.vault.parent).free < 5e9:
            return "left: the archive disk is nearly full"
        self.vault.mkdir(parents=True, exist_ok=True)
        if dst.exists() and not same(src, dst):
            return "left: something else has that name in the archive"
        if not dst.exists():
            shutil.copy2(src, part)
            with open(part, "rb") as f:
                os.fsync(f.fileno())
            if not same(src, part):
                part.unlink()
                return "left: the copy was not right"
            part.replace(dst)
        src.rename(aside)
        try:
            src.symlink_to(dst)
            ok = self.news.plays(run) and same(aside, dst)
        except Exception:
            ok = False
        if ok:
            aside.unlink()
            return "moved"
        if src.is_symlink():
            src.unlink()
        aside.rename(src)
        dst.unlink()
        return "left: it would not play from the archive"

    def mend(self):
        """After a crash in the middle of a move: the original goes back."""
        for a in (self.out / "news").glob("*.moving"):
            s = a.with_suffix(".mp4")
            if RUN.fullmatch(a.stem) and plain(a) and (s.is_symlink() or not s.exists()):
                if s.is_symlink():
                    s.unlink()
                a.rename(s)


class Sweep:
    """The part of Game about the sweep. The disk is only looked at from a thread of its own, or in a hero's own step, never with the lock held."""

    def sweep_setup(self, broom=None):
        self.broom, self.chore, self.chore_t, self.chore_on = broom, None, 0, False
        f = self.root / "sweep.json"
        try:
            self.swept = json.loads(f.read_text())
        except Exception:
            self.swept = {}
        if broom and broom.mode == "on":
            try:
                broom.mend()
            except Exception as e:
                print("sweep:", repr(e), flush=True)

    def sweep_look(self):
        """Once in a while: is there something to sweep today? One sweep a day, and a report is made once for each list."""
        if (
            not self.broom
            or self.chore
            or self.chore_on
            or time.time() - self.chore_t < 900 / self.speed
            or self.swept.get("day") == days.day(time.time())
        ):
            return
        self.chore_t, self.chore_on = time.time(), True

        def look():
            try:
                go, stay = self.broom.plan()
                key = hashlib.sha256(json.dumps([[s["kind"], s["run"]] for s in go]).encode()).hexdigest()
                if go and not (self.broom.mode == "report" and self.swept.get("told") == key):
                    with self.cond:
                        self.chore = dict(todo=go, stay=stay, done=[], busy=0, key=key, all=len(go))
                        self.touch()
                    self.tell(
                        "Village bell",
                        f"Old reels and drafts are piling up in the {AT}: {len(go)} to "
                        + ("clear out" if self.broom.mode == "on" else "count"),
                        "note",
                    )
            except Exception as e:
                print("nothing to sweep:", repr(e), flush=True)
            finally:
                self.chore_on = False

        threading.Thread(target=look, daemon=True).start()

    def sweep_word(self, step):
        a = DRAFT if step["kind"] == "draft" else REEL
        return a if self.broom.mode == "on" else COUNT[a]

    def sweep_options(self, h, at):
        return (
            [self.sweep_word(self.chore["todo"][0])]
            if self.chore and self.chore["todo"] and at == AT and not self.weary(h)
            else []
        )

    def sweep_goals(self, h):
        return [AT] if self.chore and self.chore["todo"] and self.h[h]["place"] != AT and not self.weary(h) else []

    def sweep_view(self):
        c = self.chore
        return (
            f" In the {AT} {len(c['todo'])} old reels and drafts wait to be {'cleared out' if self.broom.mode == 'on' else 'counted'}, a job for you two today."
            if c and c["todo"]
            else ""
        )

    def sweep_do(self, h, a):
        if a not in (DRAFT, REEL, *COUNT.values()):
            return False
        with self.cond:
            c = self.chore
            ok = c and c["todo"] and self.h[h]["place"] == AT and self.sweep_word(c["todo"][0]) == a
            if ok:
                s = c["todo"].pop(0)
                c["busy"] += 1
                self.touch()
        if not ok:
            self.tell(h, "looked for old drafts, but there were none left", "fail")
            return True
        try:
            self.busy_for(h, "sweeping", 6)
            r = self.broom.do(s)
        except BaseException:
            with self.cond:
                c["todo"].insert(0, s)
                c["busy"] -= 1
            raise
        n, day = f"{s['bytes'] / 1e6:.0f} MB", s["run"][:10]
        what = f"an old draft from {day}" if s["kind"] == "draft" else f"the reel from {day}"
        self.spend(h, 2, 1)
        self.tell(
            h,
            {
                "deleted": f"swept out {what}, {n}",
                "moved": f"carried {what} to the vault, {n}",
                "only counted": f"counted {what}, {n}",
            }.get(r, f"left {what} where it was"),
        )
        with self.cond:
            c["done"].append(dict(s, by=h, result=r))
            c["busy"] -= 1
            end = not c["todo"] and not c["busy"]
            self.touch()
        if end:
            self.sweep_end(c)
        return True

    def sweep_end(self, c):
        on = self.broom.mode == "on"
        mb = lambda x: sum(s["bytes"] for s in x) / 1e6
        day = days.day(time.time())
        did = [s for s in c["done"] if s["result"] in ("deleted", "moved", "only counted")]
        row = lambda s: (
            f"- {'output/' + s['run'] + '/' if s['kind'] == 'draft' else 'output/news/' + s['run'] + '.mp4'}  {s['bytes'] / 1e6:.0f} MB  "
        )
        verb = lambda s: {
            "draft": "deleted" if on else "would be deleted",
            "reel": "moved" if on else "would move to the archive",
        }[s["kind"]]
        text = "\n".join(
            [
                f"The sweep of {day}: "
                + (
                    f"{len(did)} done, {mb(did):.0f} MB."
                    if on
                    else f"only counted, nothing was touched. {len(did)} would go, {mb(did):.0f} MB."
                ),
                "",
                *[row(s) + (verb(s) if s in did else s["result"]) + f" ({s['by']})" for s in c["done"]],
                "",
                "Stays:",
                *[row(s) + s["why"] for s in c["stay"]],
            ]
        )
        with self.cond:
            self.swept = dict(day=day, told=c["key"])
            self.chore = None
        if self.save:
            f = self.root / "sweep.json"
            t = f.with_suffix(".tmp")
            t.write_text(json.dumps(self.swept))
            t.replace(f)
        if self.desk:
            try:
                self.desk.file_report("The news sweep" if on else "The news sweep: what would go", text)
            except Exception as e:
                print("sweep report:", repr(e), flush=True)
        print(text, flush=True)
        self.tell(
            "Village bell",
            f"The {AT} is tidy again: {len(did)} old things {'cleared out' if on else 'counted'}, {mb(did):.0f} MB",
            "win",
        )
        self.paid("sweep", day)

    def sweep_state(self):
        c = self.chore
        return c and dict(all=c["all"], left=len(c["todo"]), only_counting=self.broom.mode != "on")
