"""The end of a world, and what the heroes carry out of it. Asked for on the Desk, never by the game itself. At the next calm
moment the heroes see it coming, go round and warn everyone who lives in the land, write down what they have learnt, and all
go to a shelter that fits what is coming. Then it strikes. The world's own files are moved aside whole into `worlds/` (nothing
is deleted), a new land is made from another seed, and the program starts anew. What they knew is kept in `lore.json`: in the
next world a skill of the ages they had mastered takes one lesson fewer, and every age asks for fewer deeds.

Until it strikes it can be called off, on the Desk; an alarm of the real house calls it off by itself."""

import json, threading, time

from heroworld.atlas import worldgen
from heroworld.atlas.land import SPOTS
from heroworld.game.eras import ERAS, LESSONS
from heroworld.game.neighbours import PEOPLES

#  what comes, and that it comes; what is seen first; what the heroes cry; the shelter in a word and in full; how it strikes; how it ended
KINDS = {
    "flood": dict(
        name="a great flood",
        coming="A great flood is coming",
        sign="The rain does not stop, and the river climbs over its banks",
        cry="A flood is coming! Everyone to the ark!",
        shelter="ark",
        where="the ark on the hill",
        strike="The water rises over the fields, over the roofs, over the trees",
        after="the water went down",
    ),
    "fire": dict(
        name="a wall of fire",
        coming="A wall of fire is coming",
        sign="Smoke stands over the whole horizon, and the wind blows this way",
        cry="Fire is coming! Everyone into the wet cave!",
        shelter="wet cave",
        where="the wet cave behind the spring",
        strike="The fire runs through the land from one end to the other",
        after="the ashes were cold",
    ),
    "sky": dict(
        name="strangers from the sky",
        coming="Strangers from the sky are coming",
        sign="Lights that are no stars hang over the land, and they come lower",
        cry="They come from the sky! Everyone down into the burrow!",
        shelter="burrow",
        where="the burrow under the old roots",
        strike="The lights come down, and their beams sweep the land bare",
        after="the lights were gone",
    ),
    "riders": dict(
        name="a horde of riders",
        coming="A horde of riders is coming",
        sign="Dust stands over the plain, and the ground drums with hooves",
        cry="Riders are coming! Everyone up to the hill fort!",
        shelter="hill fort",
        where="the hill fort behind its stakes",
        strike="The riders pour over the land and leave nothing standing",
        after="the riders had moved on",
    ),
    "blast": dict(
        name="a blast brighter than the sun",
        coming="A blast brighter than the sun is coming",
        sign="The old watch horns sound without end: something terrible is on its way",
        cry="The great blast is coming! Everyone into the deep cellar!",
        shelter="deep cellar",
        where="the deep cellar under the rock",
        strike="A light brighter than the sun, then a wind that takes everything with it",
        after="the dust had settled",
    ),
    "winter": dict(
        name="a winter without end",
        coming="A winter without end is coming",
        sign="Snow falls in midsummer, and the lake freezes over in one night",
        cry="The long winter is coming! Everyone into the snow house!",
        shelter="snow house",
        where="the snow house with its stores",
        strike="Ice closes over the land, and it stays",
        after="the ice drew back",
    ),
}
STAGES = ("warn", "shelter", "strike", "over")
#  the world's own files: what is moved aside. Dreams, the record of real outages, the ledger and all of the Desk stay.
WORLD = ("journal.json", "atlas.json", "coins.jsonl", "deeds.jsonl", "made.jsonl", "discoveries.jsonl")
STRIKE = 14  # seconds the page has for showing it: by the wall clock, whatever the game's speed


def lore_text(w):
    """One world's lore in plain words: for the Desk and for a note store."""
    k = KINDS[w["kind"]]
    some = lambda xs: ", ".join(xs) if xs else "none"
    return (
        f"World {w['n']} ended with {k['name']}. Fern and Moss went into {k['where']} and carried this out with them.\n"
        f"They had reached: {w['age'] or 'no age yet'}. Ages they had finished: {some(w['ages'])}.\n"
        f"Skills they had mastered: {some(sorted(w['skills'].values()))}.\n"
        f"What they had built: {some(w['builds'])}.\n"
        f"What they had invented: {some(w['inventions'])}.\n"
        f"Bosses beaten: {w['slain']}. Deeds done: {w['deeds']}."
    )


class Cataclysm:
    """The part of Game about the end of a world. Uses its lock, clock and helpers."""

    def doom_setup(self, config=None):
        """Before anything of the world is read: the ages ask it how much the heroes remember."""
        c = config if isinstance(config, dict) else {}
        num = lambda k, d, a, b: c[k] if type(c.get(k)) in (int, float) and a <= c[k] <= b else d
        self.doom_on = config is not None and not c.get("off")
        self.doom_warn = 60 * num("warn_minutes", 10, 0, 600)  # the least time from the first sign to the strike
        self.doom_quick = num("quicker", 10, 0, 50) / 100  # fewer deeds an age asks for, for each world lived through
        self.doom_most = num("most", 30, 0, 80) / 100
        self.doom = None  # under way: kind, stage and its times
        self.doom_asked = None  # asked for and waiting for a calm moment
        self.doom_note = ""  # how the last one ended, if it did not strike
        self.anew = None  # set by the server: starts the program anew
        self.lore = []
        f = self.root / "lore.json"
        try:
            for w in json.loads(f.read_text())["worlds"]:
                assert w["kind"] in KINDS and isinstance(w["skills"], dict) and type(w["n"]) is int
                self.lore.append(
                    dict(
                        n=w["n"],
                        kind=w["kind"],
                        t=float(w["t"]),
                        age=str(w.get("age") or ""),
                        ages=[str(x) for x in w.get("ages", [])],
                        skills={str(k): str(v) for k, v in w["skills"].items()},
                        builds=[str(x) for x in w.get("builds", [])],
                        inventions=[str(x) for x in w.get("inventions", [])],
                        slain=int(w.get("slain", 0)),
                        deeds=int(w.get("deeds", 0)),
                        woke=bool(w.get("woke")),
                        sent=bool(w.get("sent")),
                    )
                )
        except FileNotFoundError:
            pass
        except Exception as e:
            print("lore unreadable, set aside; the heroes start without it", repr(e)[:200], flush=True)
            self.lore = []
            if self.save:
                f.replace(self.root / "lore.unreadable.json")

    # --- what they carry -------------------------------------------------------------------------------
    def remembered(self, k):
        """A skill of the ages that they had mastered in a world before this one."""
        return any(k in w["skills"] for w in self.lore)

    def lessons(self, k):
        return max(1, LESSONS - 1) if self.remembered(k) else LESSONS

    def quicker(self):
        return min(self.doom_most, self.doom_quick * len(self.lore))

    def deeds_needed(self, r):
        return max(1, round(r["deeds"] * (1 - self.quicker())))

    def lore_now(self, d):
        with self.cond:
            e, past = (self.era if self.era_on else None), (self.past if self.era_on else [])
            skills = {k: v[0] for q in past for k, v in ERAS[q["n"]]["learn"].items()}
            if e:
                skills.update(
                    {k: v[0] for k, v in ERAS[e["n"]]["learn"].items() if e["learnt"].get(k, 0) >= self.lessons(k)}
                )
            return dict(
                n=d["n"],
                kind=d["kind"],
                t=time.time(),
                age=ERAS[e["n"]]["name"] if e else "",
                ages=[ERAS[q["n"]]["name"] for q in past],
                skills=skills,
                builds=sorted({b["kind"] for b in self.built}),
                inventions=[f"{x['word']} {x['form']}" for x in self.inventions if x.get("word") and x.get("form")],
                slain=int(self.slain),
                deeds=len(self.deeds) if self.era_on else 0,
                woke=False,
                sent=False,
            )

    def lore_keep(self):
        if not self.save and not (self.root / "lore.json").exists():
            return
        t = self.root / "lore.tmp"
        t.write_text(json.dumps(dict(worlds=self.lore), indent=1, ensure_ascii=False))
        t.replace(self.root / "lore.json")

    def lore_send(self):
        """A copy for you: a report on the Desk, and a fact in your note store if there is one. The game reads lore.json alone."""
        if not self.desk:
            return
        for w in self.lore:
            if w["sent"]:
                continue
            try:
                title = f"World {w['n']} ended with {KINDS[w['kind']]['name']}: what the heroes carried out"
                if not w.get("desk"):
                    w["desk"] = self.desk.file_report(title, lore_text(w))
                if getattr(self.desk, "url", ""):
                    self.desk.call(
                        "POST",
                        "/facts",
                        dict(
                            text=lore_text(w),
                            kind="fact",
                            status="unconfirmed",
                            source="hero-world",
                            written_by="hero-world: Fern and Moss",
                            tags=["hero-world", "lore"],
                            meta=dict(world=w["n"], kind=w["kind"]),
                        ),
                    )
                w["sent"] = True
            except Exception as e:
                print("lore: no copy yet, it is tried again later:", repr(e)[:200], flush=True)
                break
        with self.cond:
            self.lore_keep()

    def doom_wake(self):
        """Once, when a new world begins: they climb out and say what they still know. Also sends a copy that is still owed."""
        w = self.lore[-1] if self.lore else None
        if not w:
            return
        if not w["woke"]:
            k, known = KINDS[w["kind"]], sorted(w["skills"].values())
            w["woke"] = True
            with self.cond:
                self.lore_keep()
            self.tell(
                "Watch horn",
                f"World {w['n'] + 1} begins. When {k['after']}, Fern and Moss climbed out of {k['where']} into a land they do "
                "not know. Nothing of the old world is left",
                "note",
            )
            self.tell(
                "Fern",
                "unrolled what they wrote down before the end: "
                + (
                    "they still know " + ", ".join(known[:8]) + (" and more" if len(known) > 8 else "")
                    if known
                    else "there was little to carry, but they know how to begin"
                ),
                "win",
            )
        if not all(x["sent"] for x in self.lore) and time.time() - getattr(self, "lore_tried", 0) > 600:
            self.lore_tried = time.time()
            threading.Thread(target=self.lore_send, daemon=True).start()

    # --- asked for on the Desk -------------------------------------------------------------------------
    def doom_begin(self, kind=None):
        with self.cond:
            if not self.doom_on:
                raise ValueError("The end of the world is switched off in the settings.")
            if self.doom or self.doom_asked:
                return
            if kind in (None, "", "any"):
                last = self.lore[-1]["kind"] if self.lore else None
                kind = self.rng.choice([k for k in KINDS if k != last])  # never the same twice in a row
            if kind not in KINDS:
                raise ValueError("That is not one of the ways a world ends.")
            self.doom_asked = dict(kind=kind, t=time.time())
            self.doom_note = ""
            self.touch()

    def doom_off(self):
        with self.cond:
            if self.doom_asked:
                self.doom_asked = None
                self.doom_note = "Called off on the Desk before it began."
            elif self.doom and self.doom["stage"] in ("warn", "shelter"):
                self.doom["off"] = "it was called off on the Desk"
            self.touch()

    def doom_due(self):
        return bool(self.doom_asked)

    def doom_stopped(self, d):
        if not d["off"] and self.alarm():
            d["off"] = "something in the real house needs the heroes"  # and it stays called off when the alarm is over
        return d["off"] or self.stop

    def doom_state(self):
        """For the watch page: only what everyone may see."""
        d = self.doom
        if not d:
            return None
        k = KINDS[d["kind"]]
        return dict(
            kind=d["kind"],
            stage=d["stage"],
            name=k["name"],
            coming=k["coming"],
            cry=k["cry"],
            shelter=k["shelter"],
            where=k["where"],
            t=d["t"],
            until=d["until"],
            struck=d.get("struck"),
            n=d["n"],
            flee=d.get("fled", {}),
        )

    def doom_desk(self):
        with self.cond:
            d, a = self.doom, self.doom_asked
            why = ""
            if a:
                why = (
                    "the heroes sleep"
                    if self.night_due()
                    else "a boss is being fought"
                    if self.phase == "boss" or self.alarm()
                    else "the heroes are on a quest"
                    if self.phase == "quest"
                    else ""
                )
            return dict(
                on=self.doom_on,
                world=len(self.lore) + 1,
                state="off" if not self.doom_on else d["stage"] if d else "waiting" if a else "idle",
                kind=(d or a or {}).get("kind"),
                why=why,
                until=d["until"] if d else None,
                note=self.doom_note,
                warn=round(self.doom_warn / 60, 1),
                quicker=round(100 * self.quicker()),
                next=round(100 * min(self.doom_most, self.doom_quick * (len(self.lore) + 1))),
                kinds=[dict(key=k, name=v["name"], coming=v["coming"], shelter=v["where"]) for k, v in KINDS.items()],
                worlds=[
                    dict(
                        n=w["n"],
                        kind=w["kind"],
                        name=KINDS[w["kind"]]["name"],
                        t=w["t"],
                        age=w["age"],
                        skills=sorted(w["skills"].values()),
                        builds=len(w["builds"]),
                        inventions=len(w["inventions"]),
                        sent=w["sent"],
                    )
                    for w in reversed(self.lore)
                ],
            )

    # --- the last hour of a world ----------------------------------------------------------------------
    def shout(self, h, text):
        with self.cond:
            self.h[h].update(say=text, say_t=time.time(), doing="warning")
            self.touch()

    def doom_stops(self):
        """Everyone who lives in the land: (the place, who is told there)."""
        with self.cond:
            out = [(self.base(), "everyone at the settlement")] if self.era_on and self.base() else []
            out += [(q["place"], f"the {PEOPLES[q['people']]}") for q in self.neigh]
            out += [
                (q["place"], f"those who stayed at the old settlement of {ERAS[q['n']]['name']}")
                for q in (self.past if self.era_on else [])
                if q.get("place") and q["place"] != self.base()
            ]
            return out

    def doom_round(self, d, h, mine):
        k = KINDS[d["kind"]]
        self.shout(h, k["cry"])
        self.tell(h, f"rang the bell at the camp: {k['cry']}")
        self.nap(4)
        for place, who in mine:
            if self.doom_stopped(d):
                return
            if place not in SPOTS or self.walk(h, place, place, place) is False:  # no way there: they call it over
                self.tell(h, f"called the warning across the hills to {who}")
            else:
                self.tell(h, f"warned {who}: {k['cry']}")
                out = self.way_out(place)  # and those who live there set out for the shelter
                if out:
                    with self.cond:
                        d.setdefault("fled", {})[",".join(map(str, out[0]))] = dict(t=time.time(), way=out[1])
                        self.touch()
            self.shout(h, k["cry"])
            self.nap(5)
        if not self.doom_stopped(d):
            self.walk(h, "camp", "camp", "camp")
            self.shout(h, "")

    def cataclysm(self):
        """From the first sign to the new start. Run by the one who runs the quests, at a calm moment."""
        with self.cond:
            a, self.doom_asked = self.doom_asked, None
            if not a:
                return
            k = KINDS[a["kind"]]
            self.quest, self.items = None, []
            self.gate = self.free = True
            self.lever = self.key = None
            self.events.clear()
            self.doom = d = dict(
                kind=a["kind"],
                stage="warn",
                t=time.time(),
                until=time.time() + self.doom_warn / self.speed,
                n=len(self.lore) + 1,
                off="",
            )
            for h in self.h:
                self.h[h].update(say="", think="", by="", doing="thinking")
            self.phase = "doom"
            self.touch()
        self.settle()
        self.tell("Watch horn", f"{k['sign']}. {k['coming']}: this world is ending", "note")
        # 1. everyone is warned
        stops = self.doom_stops()
        ts = [
            threading.Thread(target=self.doom_round, args=(d, h, stops[i::2]), daemon=True)
            for i, h in enumerate(self.h)
        ]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        # 2. what they know is written down
        if not self.doom_stopped(d):
            d["lore"] = e = self.lore_now(d)
            n = len(e["skills"])
            self.tell(
                "Fern",
                "wrote down everything they have learnt, so it is not lost: "
                f"{n} {'skill' if n == 1 else 'skills'} of the ages, {len(e['inventions'])} of their own inventions, "
                f"and how {len(e['builds'])} kinds of building are raised",
            )
            self.tell("Moss", f"sealed the writing in wax and carried it to {k['where']}")
        cried = cries = 0
        while not self.doom_stopped(d) and time.time() < d["until"]:  # the warning lasts as long as the settings say
            if time.time() - cried >= 9:  # and they keep calling, in turn
                cried, cries = time.time(), cries + 1
                self.shout(list(self.h)[cries % 2], k["cry"])
            with self.cond:
                self.cond.wait(min(1, 6 / self.speed))
        # 3. all into the shelter
        if not self.doom_stopped(d):
            with self.cond:
                d["stage"] = "shelter"
                for h in self.h:
                    self.h[h].update(say="", doing="sheltering")
                self.touch()
            self.tell("Watch horn", f"Everyone is in {k['where']}. The door is shut", "note")
            self.nap(8)
        why = self.doom_stopped(d)
        if why:
            with self.cond:
                self.doom = None
                self.doom_note = "" if why is True else f"The last one did not strike: {why}."
                for h in self.h:
                    self.h[h].update(say="", doing="resting")
                self.phase = "rest"
                self.free = False
                self.touch()
            if why is not True:
                self.tell("Watch horn", f"The danger passes: {why}. Everyone comes out again", "note")
            return
        # 4. it strikes, and the world ends
        with self.cond:
            d.update(stage="strike", struck=time.time())
            self.touch()
        self.tell("Watch horn", k["strike"], "note")
        end = time.time() + STRIKE
        while not self.stop and time.time() < end:
            time.sleep(min(0.2, STRIKE))
        self.world_end(d)

    def world_end(self, d):
        """The lore is kept first, then the world's files are moved aside whole, then a new land is made."""
        self.keep_journal()
        with self.cond:
            self.lore.append(d["lore"])
            if self.save:
                self.lore_keep()
                to, i = self.root / "worlds" / f"{d['n']:03d}-{d['kind']}", 1
                while to.exists():
                    i += 1
                    to = self.root / "worlds" / f"{d['n']:03d}-{d['kind']}-{i}"
                to.mkdir(parents=True)
                (to / "carried.json").write_text(json.dumps(d["lore"], indent=1, ensure_ascii=False))
                self.save = False  # from here on nothing of the old world is written
                for f in WORLD:
                    if (self.root / f).exists():
                        (self.root / f).replace(to / f)
                # the same home, new land around it: the start map as worldgen.load makes it, from another seed
                new = worldgen.fill(dict(seed=1223 + 7919 * d["n"], screens={}), (-2, 2), (-2, 1))
                worldgen.save(self.root / "atlas.json", new)
                d["kept"] = to.name
            d["stage"] = "over"
            self.stop = True
            self.touch()
        self.lore_send()
        print(
            f"World {d['n']} ended with {KINDS[d['kind']]['name']}; its files are in worlds/{d.get('kept', '')}",
            flush=True,
        )
        if self.anew:
            self.anew()
