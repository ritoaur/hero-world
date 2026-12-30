"""The news studio: what Fern and Moss do on screen while the pipeline really makes a reel. One anchors, the other works the camera, and they swap
with each reel. Every step is read from the run's own files, so nothing is shown that has not happened. No model is asked here, and the reel's
words go to the page only: the heroes' lines are about the craft, never about the story, because news is often grim."""

import io, json, time

STEPS = (
    ("script", "Write the script"),
    ("pictures", "Take the pictures"),
    ("voice", "Record the voice"),
    ("captions", "Make the cue cards"),
    ("edit", "Cut the film"),
)
NEEDS = (
    ("script", ("topic", "script", "metadata", "image_prompts")),
    ("pictures", ("images",)),
    ("voice", ("audio",)),
    ("captions", ("subtitles",)),
    ("edit", ("assembly",)),
)
DOING = dict(
    script=("writing the script", "setting the lights"),
    wait=("waiting for the light", "warming up the camera"),
    pictures=("standing at the news desk", "taking the pictures"),
    voice=("reading the news", "filming"),
    captions=("following the cue cards", "holding the cue cards"),
    edit=("cutting the film", "splicing the film"),
    done=("taking a bow", "taking a bow"),
    static=("looking at a blank screen", "shaking the camera"),
)
SAYS = dict(
    script=(
        ("Scribble, scribble.", "Shorter sentences.", "Where did my quill go?"),
        ("A little more light here.", "This lamp is warm.", "Mind the cable."),
    ),
    wait=(("Is the light ready?",), ("Not yet, nearly.",)),
    pictures=(
        ("Which way do I look?", "Is my cloak straight?", "Another one?", "I can hold still all day."),
        ("Hold still... there!", "Mind the light.", "One more angle.", "Chin up a little.", "That one is a keeper."),
    ),
    voice=(("Testing, testing.", "Slow and clear."), ("Quiet on set!", "We are recording.")),
    captions=(("Bigger letters, please.",), ("Next card.",)),
    edit=(
        ("Snip here.", "A little shorter.", "Now the next piece."),
        ("Splice it in.", "Hold that end.", "Careful with the scissors."),
    ),
    done=(("That's a wrap!",), ("Good work, partner.",)),
    static=(("The screen went blank.",), ("Then we do it again.",)),
)
# the same steps the way of an era: what they do, what they say, how the step is called on the page. An era without an entry uses the studio above
FIRE = dict(
    doing=dict(
        script=("finding the words", "fetching firewood"),
        wait=("waiting for the light", "blowing on the embers"),
        pictures=("holding up the torch", "painting the pictures on the wall"),
        voice=("telling the story", "beating a soft drum"),
        captions=("following the signs", "holding up the painted hide"),
        edit=("laying the story in order", "laying the story in order"),
        done=("taking a bow", "taking a bow"),
        static=("looking at the cold ashes", "poking at the ashes"),
    ),
    says=dict(
        script=(
            ("How does it begin?", "Shorter. They must remember it.", "I will scratch it in the ash."),
            ("More wood for the fire.", "This branch is dry.", "Mind the smoke."),
        ),
        wait=(("Is the fire ready?",), ("Not yet, nearly.",)),
        pictures=(
            ("A little higher with the light?", "I can hold this all day.", "Red earth or black coal?"),
            ("Hold the torch still.", "One more line here.", "The colour runs a little.", "That one is a keeper."),
        ),
        voice=(("Come closer to the fire.", "Slow and clear."), ("Hush, listen.", "I keep the beat.")),
        captions=(("Bigger signs, please.",), ("Next hide.",)),
        edit=(
            ("This stone comes first.", "A little shorter.", "Now the next piece."),
            ("Then this one.", "These two belong together.", "Careful, they roll."),
        ),
        done=(("That is the whole tale!",), ("Good work, partner.",)),
        static=(("The fire went out.",), ("Then we light it again.",)),
    ),
    steps=("Find the words", "Paint the pictures", "Tell it by the fire", "Paint the signs", "Lay it in order"),
    name="story fire",
    sits=("sits down by the story fire", "takes up the paints by the story fire"),
)
ROOM = dict(
    doing=DOING,
    says=SAYS,
    steps=tuple(x for _, x in STEPS),
    name="news studio",
    sits=("sits down at the news desk", "takes the camera in the news studio"),
)
HERALD = dict(
    doing=dict(
        script=("writing on wet clay", "kneading fresh clay"),
        wait=("waiting for the kiln", "stoking the kiln"),
        pictures=("holding the next tile", "painting the tiles"),
        voice=("reading the news aloud", "holding the scroll"),
        captions=("following the signs", "holding up the big tablet"),
        edit=("laying the tablets in order", "laying the tablets in order"),
        done=("taking a bow", "taking a bow"),
        static=("looking at a cracked tile", "looking into the cold kiln"),
    ),
    says=dict(
        script=(
            ("How shall it begin?", "Short, or the clay dries.", "Where did my reed go?"),
            ("More water in this one.", "Smooth as a river stone.", "The next tablet is ready."),
        ),
        wait=(("Is it hot enough?",), ("Not yet, nearly.",)),
        pictures=(
            ("Here is the next tile.", "Blue or red for this one?", "I can hold it all day."),
            ("Hold it level.", "One more line here.", "The blue runs a little.", "That one is a keeper."),
        ),
        voice=(("Hear, hear!", "Slow and clear."), ("Quiet in the square!", "I hold, you read.")),
        captions=(("Bigger signs, please.",), ("Next tablet.",)),
        edit=(
            ("This one comes first.", "A little shorter.", "Now the next piece."),
            ("Then this one.", "These two belong together.", "Careful, they break."),
        ),
        done=(("So it is told!",), ("Good work, partner.",)),
        static=(("It cracked in the fire.",), ("Then we make it again.",)),
    ),
    steps=("Write it on clay", "Paint the tiles", "Read it aloud", "Press the signs", "Lay it in order"),
    name="herald's square",
    sits=("steps up to the speaking stone", "unrolls the scroll in the herald's square"),
)
CRIER = dict(
    doing=dict(
        script=("writing with a quill", "mixing the ink"),
        wait=("waiting by the candle", "trimming the candle"),
        pictures=("holding the next page", "painting the pages"),
        voice=("calling out the news", "holding up the sheet"),
        captions=("following the letters", "lettering the big sheet"),
        edit=("binding the book", "binding the book"),
        done=("taking a bow", "taking a bow"),
        static=("looking at the spilt ink", "mopping up the ink"),
    ),
    says=dict(
        script=(
            ("How shall it begin?", "Short, or the ink runs out.", "Where did my quill go?"),
            ("More gall in this one.", "Black as a raven.", "The next sheet is ready."),
        ),
        wait=(("Is the candle burnt down?",), ("Not yet, nearly.",)),
        pictures=(
            ("Here is the next page.", "Red or blue for this one?", "I can hold it all day."),
            ("Hold it flat.", "One more leaf of gold.", "The red runs a little.", "That one is a keeper."),
        ),
        voice=(("Hear ye, hear ye!", "Slow and clear."), ("Quiet in the market!", "I hold, you call.")),
        captions=(("Bigger letters, please.",), ("Next line.",)),
        edit=(
            ("This page comes first.", "A little shorter.", "Now the next sheet."),
            ("Then this one.", "These two belong together.", "Mind the thread."),
        ),
        done=(("So it is cried!",), ("Good work, partner.",)),
        static=(("The ink is all over it.",), ("Then we write it again.",)),
    ),
    steps=("Write it with a quill", "Paint the pages", "Call it out", "Letter the big sheet", "Bind the book"),
    name="market square",
    sits=("steps up to the market cross", "takes up the quill in the market square"),
)
LOOKS = {1: FIRE, 2: HERALD, 3: CRIER}
FIT = 25  # below this a hero eats or sleeps first; the partner carries on alone
PATIENT = 120  # so many seconds they wait for the picture card before they go out again
THUMB = (48, 84)
YOUNG = 20  # a picture changed this few seconds ago may still be in the writing: an unreadable one is looked at again


def thumb(path, quiet=False):
    """A picture of the run, shrunk to the world's own size. None if it cannot be read: the page then draws a plain backdrop."""
    try:
        if path.stat().st_size > 30_000_000:
            return None
        from PIL import Image

        with Image.open(path) as i:
            small = i.convert("RGB").resize(THUMB, Image.BOX).quantize(32)
        b = io.BytesIO()
        small.save(b, "PNG")
        return b.getvalue()
    except Exception as e:
        quiet or print("studio: picture unread:", repr(e), flush=True)
        return None


class Studio:
    """The part of Game about the studio. `news_make` says what happens, the heroes' turns ask `scene_call`."""

    def studio_setup(self):
        self.set, self.flash, self.shots = None, None, []
        for h in self.h:
            self.h[h].update(set=False, said=0)

    # --- told by the thread that makes the reel ----------------------------------------------
    def show(self, f, *a, **k):
        """The scene is only a show: whatever goes wrong in it must not touch the reel."""
        try:
            f(*a, **k)
        except Exception as e:
            print("studio:", repr(e), flush=True)

    def scene(self, step, **k):
        with self.cond:
            s = self.set or {}
            run = k.get("run", s.get("run"))
            if not s or s.get("run") != run:
                self.shots = []
            self.set = {
                "script": [],
                "of": 0,
                **s,
                **k,
                "step": step,
                "t": s["t"] if s.get("step") == step else time.time(),
            }
            self.touch()

    def scene_end(self, step=None):
        """The work is over. `step` is shown a moment longer: a bow, or a blank screen."""
        with self.cond:
            if self.set and step:
                self.flash = dict(self.set, step=step, until=time.time() + 14 / self.speed)
            self.set = None
            self.touch()

    def scene_look(self, run):
        """Where the run is, from its own files. A picture has its final name only after the pipeline's checks, so a rejected one never hangs here."""
        d = self.press.out / run
        fresh = not self.set or self.set.get("run") != run
        try:
            s = json.loads((d / "state.json").read_text())
        except (OSError, ValueError):
            return  # being written just now: next time
        if not isinstance(s, dict):
            return
        done = set(s.get("completed_steps") or [])
        step = next((n for n, need in NEEDS if not done.issuperset(need)), "edit")
        try:
            files = sorted((d / "images").glob("img_*.png"), key=lambda p: p.stat().st_mtime)[:8]
        except OSError:
            files = []
        from heroworld.outside.news import lines

        self.scene(
            step,
            run=run,
            script=[x[:300] for x in lines(str(s.get("script") or ""))],
            of=min(8, len(s["image_prompts"]) if isinstance(s.get("image_prompts"), list) else 0),
        )
        has = {n for n, _ in self.shots}
        for f in files:
            if f.stem in has:
                continue
            try:
                young = time.time() - f.stat().st_mtime < YOUNG
            except OSError:
                continue  # gone again
            b = thumb(f, quiet=young)
            if b is None and young:
                break  # half written: next time, and the later ones after it, so the order stays
            with self.cond:
                self.shots.append((f.stem, b))
                n = len(self.shots)
                self.touch()
            if not fresh:
                self.tell(
                    "Village bell",
                    f"Picture {n}" + (f" of {self.set['of']}" if self.set["of"] >= n else "") + " of the reel is in",
                    "note",
                )

    # --- the heroes ------------------------------------------------------------------------------
    def stage_era(self):
        return self.era["n"] if getattr(self, "era_on", False) and self.era["n"] in LOOKS else 0

    def stage_look(self):
        return LOOKS.get(self.stage_era(), ROOM)

    def on_now(self):
        f = self.flash
        return f if f and f["until"] > time.time() else self.set

    def scene_on(self):
        s = self.on_now()
        return bool(s and (s["step"] != "wait" or time.time() - s["t"] < PATIENT / self.speed))

    def role(self, h):
        """0 anchors, 1 works the camera."""
        c = self.paper["cur"]
        n = int(c["id"].rsplit("-", 1)[-1]) if c else self.paper["begun"]
        return (list(self.h).index(h) + n + 1) % 2

    def scene_call(self, h):
        return self.phase == "roam" and self.scene_on() and self.h[h]["energy"] >= FIT and self.h[h]["food"] >= FIT

    def scene_leave(self, h):
        with self.cond:
            if self.h[h]["set"]:
                self.h[h].update(set=False, doing="thinking")
                self.touch()

    def scene_beat(self, h):
        """A few seconds in the studio. Costs neither food nor energy: a long render should not punish them."""
        me = self.h[h]
        if me["place"] != "camp":
            n = self.stage_look()["name"]
            self.tell(h, f"heads to the {n}")
            self.walk(h, "camp", "camp", n) or self.nap(5)
            return
        with self.cond:
            s = self.on_now()
            if not s or self.phase != "roam":
                return
            r, new = self.role(h), not me["set"]
            me.update(set=True, doing=self.stage_look()["doing"][s["step"]][r])
            says = self.stage_look()["says"][s["step"]][r]
            slot = int(time.time() * self.speed / 15)
            if slot % 2 == r and slot != me["said"] or s["step"] in ("done", "static") and me["said"] != -1:
                me.update(
                    say=self.rng.choice([x for x in says if x != me["say"]] or says),
                    say_t=time.time(),
                    think="",
                    by="",
                    said=-1 if s["step"] in ("done", "static") else slot,
                )
            self.touch()
        if new:
            self.tell(h, self.stage_look()["sits"][r])
        self.nap(3)

    # --- the page ----------------------------------------------------------------------------------
    def backdrop(self, run, n):
        with self.cond:
            s = self.on_now()
            return self.shots[n][1] if s and s.get("run") == run and 0 <= n < len(self.shots) else None

    def studio_state(self):
        s = self.on_now()
        if not s:
            return None
        at = (
            [n for n, _ in STEPS].index(s["step"])
            if s["step"] in dict(STEPS)
            else len(STEPS)
            if s["step"] == "done"
            else -1
            if s["step"] == "static"
            else 1
        )  # the card comes after the script
        return dict(
            step=s["step"],
            at=at,
            steps=list(self.stage_look()["steps"]),
            era=self.stage_era(),
            name=self.stage_look()["name"],
            run=s.get("run"),
            shots=[b is not None for _, b in self.shots],
            of=s["of"],
            script=s["script"],
            anchor=next(h for h in self.h if self.role(h) == 0),
            since=(self.paper["cur"] or {}).get("made") if s.get("run") else None,
        )
