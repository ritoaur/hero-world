"""Errands: another program on this machine asks the heroes for a hand and waits a moment for one of them.

Off unless "errands" in config.json names at least one kind, see MANUAL.md. It works through files in the folder `errands`
beside the save, so nothing new listens on the network. tools/errand.py is the asker's side, ready to use.

    open          touched by the game about once a second while the heroes are up and can take an errand
    <id>.ask      written by the asker: {"kind": "<a kind from config.json>"}; <id> is 6 to 32 of a-z and 0-9
    <id>.taken    the same file, renamed by the game the moment a hero takes the errand

The asker waits for <id>.taken as long as it cares to, then does its work whether a hero came or not, and removes both
names when the work is done. The hero stays with the errand until then. An ask nobody took is cleared away.

The heroes are free to leave it: a waiting errand is one more thing they may do on their turn, offered first. A hero in
the middle of long work is called away from it once for each ask, as for anything pressing, so that the offer reaches
them in time, and they are told what the bell said; what they do then is theirs to decide. The game learns the kind
only. What the errand is about (the words of a picture, say) never reaches it, so those words can neither
steer the heroes nor show on the watch page.
"""

import json, os, re, stat, threading, time

ID = re.compile(r"[a-z0-9]{6,32}")
WORDS = ("action", "doing", "done", "bell")  # what config.json says for each kind
MOST = 4096  # bytes an ask may have
MANY = 64  # asks that are looked at in one go
LONGEST = 300  # seconds a hero stays with an errand whose asker never says that the work is done


class Errands:
    """The part of Game about errands from outside. The seconds here are real ones: the asker lives outside the game."""

    def errands_setup(self, kinds=None, patience=45):
        self.errand_kinds = {
            k: v
            for k, v in (kinds or {}).items()
            if isinstance(v, dict) and all(isinstance(v.get(w), str) and 0 < len(v[w]) <= 120 for w in WORDS)
        }
        self.errand_dir, self.errand_patience, self.errand_rung = self.root / "errands", patience, set()
        self.errand_seen = {}  # ask: the heroes who had it offered
        self.errand_me = threading.local()  # .h: the hero whose turn runs on this thread
        if self.errand_kinds:
            self.errand_dir.mkdir(exist_ok=True)
            for f in self.errand_dir.iterdir():  # what a run that was stopped left behind
                if f.suffix in (".ask", ".taken") or f.name == "open":
                    self.errand_clear(f)

    def errand_clear(self, f):
        """Away with it, whatever it is. An empty folder of that name too; one with things in it is left and said."""
        try:
            f.rmdir() if f.is_dir() and not f.is_symlink() else f.unlink(missing_ok=True)
        except OSError as e:
            print("errands: could not clear", f.name[:60], repr(e)[:100], flush=True)

    def errands_waiting(self):
        """The asks that can be taken now, oldest first: [(file, kind)]."""
        out, now = [], time.time()
        if not self.errand_kinds:
            return out
        for n, f in enumerate(self.errand_dir.glob("*.ask")):
            if n >= MANY:
                break  # a folder full of asks is not read through on every turn
            try:
                s = os.lstat(f)
                if not stat.S_ISREG(s.st_mode) or s.st_size > MOST:
                    continue  # a pipe, a link or a heap of text is no ask, and reading it could hold the game up
                t, kind = s.st_mtime, json.loads(f.read_text()).get("kind")
            except (OSError, ValueError, AttributeError, RecursionError):
                continue  # gone already, not whole yet, or brackets a thousand deep
            known = isinstance(kind, str) and kind in self.errand_kinds
            if ID.fullmatch(f.stem) and known and now - t <= self.errand_patience:
                out.append((t, f, kind))
        return [(f, k) for _, f, k in sorted(out)]

    def errands_look(self, up=True):
        """About once a second while the heroes roam: says that they are up, rings the bell for a new ask and clears away
        what nobody took. Outside of this the file `open` grows old, and an asker does not wait."""
        if not self.errand_kinds:
            return
        try:
            mark = self.errand_dir / "open"
            mark.touch() if up else self.errand_clear(mark)
            now, waiting = time.time(), self.errands_waiting()
            for f, kind in waiting:
                if up and f.stem not in self.errand_rung:
                    self.errand_rung.add(f.stem)
                    self.tell("Village bell", self.errand_kinds[kind]["bell"], "note")
            ok = {f for f, _ in waiting}
            for f in [*self.errand_dir.glob("*.ask"), *self.errand_dir.glob("*.taken")]:
                try:
                    age = now - os.lstat(f).st_mtime  # the thing itself: a link that leads nowhere has an age too
                except OSError:
                    continue
                if f.suffix == ".ask" and f not in ok and age > 2 or age > LONGEST + 60:
                    self.errand_clear(f)  # unknown, damaged or too old; 2 s: one being written is left alone
            here = {f.stem for f in self.errand_dir.iterdir()}
            self.errand_rung &= here
            self.errand_seen = {k: v for k, v in self.errand_seen.items() if k in here}
        except OSError as e:
            print("errands:", repr(e)[:160], flush=True)

    def errands_offer(self, h, opts):
        """This turn's options, with a waiting errand first."""
        self.errand_me.h = h
        if self.phase == "roam":
            waiting = self.errands_waiting()
            for f, _ in waiting:
                self.errand_seen.setdefault(f.stem, set()).add(h)
            for _, kind in waiting:
                a = self.errand_kinds[kind]["action"]
                if a not in opts:
                    return [a] + list(opts)
        return opts

    def errands_view(self, h):
        """What the hero's model is told about a waiting errand: the bell's words, and that it can be done on the spot."""
        if self.phase != "roam":
            return ""
        for _, kind in self.errands_waiting():
            w = self.errand_kinds[kind]
            return (
                f" The village bell rang just now: {w['bell']}. Someone is waiting for it this minute, "
                f'and you can "{w["action"]}" right where you stand.'
            )
        return ""

    def errands_call(self):
        """Is there an ask that the hero on this thread has not had offered yet? Then their long moment ends early."""
        h = getattr(self.errand_me, "h", None)
        if not h or not self.errand_kinds:
            return False
        return any(h not in self.errand_seen.get(f.stem, ()) for f, _ in self.errands_waiting())

    def errands_do(self, h, a):
        """Takes the errand if `a` is one, and stays with it until the asker's work is done."""
        kind = next((k for k, v in self.errand_kinds.items() if v["action"] == a), None)
        if kind is None:
            return False
        taken = None
        for f, k in self.errands_waiting():
            if k == kind:
                try:
                    f.rename(f.with_suffix(".taken"))  # fails when the asker gave up, or the partner was quicker
                    taken = f.with_suffix(".taken")
                    break
                except OSError:
                    pass
        words = self.errand_kinds[kind]
        if not taken:
            self.tell(h, f"wanted to {a}, but it was no longer needed", "fail")
            return True
        with self.cond:
            self.h[h]["doing"] = words["doing"]
            self.touch()
        t0 = time.time()
        while taken.exists() and time.time() - t0 < LONGEST and not self.stop:
            time.sleep(0.2)
        taken.unlink(missing_ok=True)
        with self.cond:
            self.h[h]["doing"] = "thinking"
        self.tell(h, words["done"], "act")
        return True
