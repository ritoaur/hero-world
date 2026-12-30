"""The world: quest rules and the two heroes' turns. No model and no web code in here."""

import json, random, re, threading, time
from collections import deque
from pathlib import Path

from heroworld import days
from heroworld.things import items, runes
from heroworld.desk import scrolls
from heroworld.things import stores
from heroworld.atlas import land
from heroworld.atlas.land import LAND, SPOTS, SCREENS, NEAR, FAR, route, area_at, neighbours
from heroworld.game.wild import Wild
from heroworld.game.boss import Boss
from heroworld.game.cataclysm import Cataclysm
from heroworld.dreams.night import Night
from heroworld.dreams.dreamreel import Reel

HEROES = ("Fern", "Moss")


class Paused(Exception):
    """The heroes' mind is away (picture being drawn, nobody watching, ...). Nothing is lost; try again later."""


def check_quest(q):
    """A quest from the inbox, checked. Raises ValueError with the reason if it cannot be used."""
    if not isinstance(q, dict):
        raise ValueError("not a JSON object")
    if not isinstance(q.get("title"), str) or not q["title"].strip():
        raise ValueError("title is missing")
    if q.get("kind") not in ("sort", "write"):
        raise ValueError("kind must be sort or write")
    it = q.get("items")
    if not isinstance(it, list) or not 1 <= len(it) <= 40:
        raise ValueError("items must be a list of 1 to 40")
    if not all(isinstance(t, str) and 0 < len(t.strip()) <= 4000 for t in it):
        raise ValueError("each item must be text, up to 4000 characters")
    if q["kind"] == "sort":
        b = q.get("boxes")
        if (
            not isinstance(b, dict)
            or not 2 <= len(b) <= 8
            or not all(isinstance(v, str) and re.fullmatch(r"[\w -]{1,30}", k) for k, v in b.items())
        ):
            raise ValueError("boxes must name 2 to 8 boxes, each with a description")
    elif not isinstance(q.get("instruction"), str) or not q["instruction"].strip():
        raise ValueError("instruction is missing")
    if "max_tokens" in q and not (type(q["max_tokens"]) is int and 50 <= q["max_tokens"] <= 2000):
        raise ValueError("max_tokens must be a number from 50 to 2000")
    if type(q.get("same_words", False)) is not bool:
        raise ValueError("same_words must be true or false")
    j = q.get("join")
    if j is not None and not (
        isinstance(j, dict)
        and all(isinstance(j.get(k), str) and j[k] for k in ("task", "source", "base"))
        and all(type(j.get(k)) is int for k in ("part", "of"))
        and 1 <= j["part"] <= j["of"] <= 99
    ):
        raise ValueError("join is not understood")
    return q


class Game(Wild, Boss, Night, Reel, Cataclysm):
    def __init__(
        self,
        root,
        brain,
        nudger,
        speed=1.0,
        seed=None,
        save=True,
        roam_minutes=10,
        has_time=lambda: True,
        desk=None,
        wards=None,
        practice_hours=0,
        coins=None,
        broom=None,
        news=None,
        farm=None,
        tidy=None,
        growth=None,
        works=None,
        eras=None,
        night=None,
        reel=None,
        gauges=None,
        devbox=None,
        errands=None,
        cataclysm=None,
    ):
        self.root, self.brain, self.nudger, self.speed, self.save = Path(root), brain, nudger, speed, save
        self.rng = random.Random(seed)
        self.cond = threading.Condition(threading.RLock())
        self.ver = 0
        self.phase = "rest"
        self.quest = None
        self.feed = deque(maxlen=60)
        self.events = deque(maxlen=8)
        self.gate = False
        self.lever = None
        self.key = None
        self.key_at = None
        self.searched = []
        self.chest = False
        self.items = []
        self.pip = None
        self.finished = 0
        self.practice_i = 0
        self.progress_t = time.time()
        self.stop = False
        self.h = {
            n: dict(
                pos=SPOTS["camp"][i],
                place="camp",
                dest=None,
                path=[],
                t0=0,
                doing="resting",
                say="",
                say_t=0,
                think="",
                by="",
                busy=False,
            )
            for i, n in enumerate(HEROES)
        }
        self.roam_minutes, self.has_time = roam_minutes, has_time
        self.sites = list(NEAR)
        self.free = False
        self.finds = {}
        self.shown = set()  # free: the castle stands open while they roam
        self.things = stores.Things()  # before anything is read: the shelf, the tools and the furniture go into it
        self.fresh = []  # things made in this turn, whose rune is still to be found
        self.journal, self.shelf, saved = [], {}, {}
        try:
            j = json.loads((self.root / "journal.json").read_text())
            self.journal, self.shelf, saved = j["entries"], j["shelf"], j.get("world", {})
        except FileNotFoundError:
            pass
        except Exception as e:
            print("journal unreadable, starting a new one", e, flush=True)
            (self.root / "journal.json").replace(self.root / "journal.unreadable.json")
        self.farm_config = farm
        self.tidy_config = tidy
        self.growth_config = growth
        self.works_config = works
        self.era_config = eras
        self.doom_setup(cataclysm)  # first: the ages ask it what the heroes remember
        self.wild_setup(saved)
        self.purse_setup(saved, coins)
        self.sweep_setup(broom)
        self.gauges_setup(**(gauges or {}))
        self.box_setup(**(devbox or {}))
        self.errands_setup(**(errands or {}))
        self.news_setup(**(news or {}))
        self.desk = desk
        self.night_setup(night)
        self.reel_setup(**(reel or {}))
        self.boss_setup(saved, wards, practice_hours)
        if desk:
            desk.changed = self.touch
            desk.said = lambda who, line: self.tell(who, line, "note")  # what a helper elsewhere did for a study
            desk.playing = lambda: self.quest["id"] if self.quest and self.phase in ("quest", "won") else None
        for d in ("quests/inbox", "quests/done", "quests/rejected", "results"):
            (self.root / d).mkdir(parents=True, exist_ok=True)

    # --- small helpers -----------------------------------------------------------------
    def touch(self):
        with self.cond:
            self.ver += 1
            self.cond.notify_all()

    def tell(self, who, text, kind="act", progress=False, heard=None):
        """`heard`: what the heroes' model reads of it among the recent events, when that is not the line itself."""
        with self.cond:
            self.feed.append(dict(t=time.time(), who=who, text=text, kind=kind))
            if kind in ("act", "fail", "win"):
                self.events.append(f"{who} {heard or text}")
            if progress:
                self.progress_t = time.time()
            self.touch()

    def nap(self, s):
        time.sleep(s / self.speed)

    def other(self, h):
        return HEROES[1 - HEROES.index(h)]

    def left(self):
        return sum(i["status"] != "done" for i in self.items)

    # --- rules -------------------------------------------------------------------------
    def options(self, h):
        me, o = self.h[h], self.other(h)
        at = me["place"]
        if self.phase == "boss":
            return self.boss_options(h)
        if self.phase == "roam":
            late = self.evening()
            must = self.news_must(h) or (self.gauges_must(h, True) if late else self.era_must(h) or self.gauges_must(h))
            if must:
                return must
            must = (
                None if late else self.dream_must(h) or self.tidy_must(h) or self.growth_must(h) or self.works_must(h)
            )
            if must:
                return must + [a for a in self.box_invite(h) if a not in must]
            out = [f"pick up the {self.finds[at]}"] if at in self.shown and at in self.finds else []
            out += self.wild_options(h)
            if time.time() - self.visited.get(at, 0) > (450 if self.helps(at, "remember") else 900) * (
                8 if self.works_on else 1
            ) / self.speed and not self.weary(h):
                out.append("look around")
            # where to: what they need, places here and next door they have not seen for longest, the nearest one never seen, the partner
            here = LAND[at]["area"]
            taken = {at, self.h[o]["dest"]}
            old = sorted((p for p in LAND if p not in taken), key=lambda p: (self.visited.get(p, 0), self.rng.random()))
            next_door = neighbours(here)
            go = [p for p in self.wild_goals(h) if p != at]
            if not self.weary(h) and not self.strolling(h):
                go += (
                    [p for p in old if LAND[p]["area"] == here][:1]
                    + ([] if at == "camp" else ["camp"])
                    + ([self.h[o]["place"]] if self.h[o]["place"] in LAND else [])
                )
            elif not self.weary(h):
                go += (
                    [p for p in old if LAND[p]["area"] == here][:2]
                    + [p for p in old if LAND[p]["area"] in next_door][:2]
                    + [self.near(at, lambda p: p not in self.visited and p not in taken)]
                )
                if self.h[o]["place"] in LAND:
                    go.append(self.h[o]["place"])
            out += [f"go to the {p}" for p in dict.fromkeys(go) if p and p != at] + ["rest a while"]
            return self.evening_options(h, out) if late else out
        if self.lever == h:
            return ["keep holding the lever", "release the lever"]
        out = []
        if self.key is None:
            busy_here = self.h[o]["doing"] == "searching" and self.h[o]["place"] == at
            if at in self.sites and at not in self.searched and not busy_here:
                out.append("search here")
            out += [f"go to the {s}" for s in self.sites if s not in self.searched and s != at]
            return out + ["wait"]
        if not self.gate:
            if at == "gate" and self.key == h:
                out.append("open the gate")
            if at != "gate":
                out.append("go to the gate")
            return out + ["wait"]
        if at == "library":
            if self.left() == 0:
                return ["open the treasure chest"]
            if any(i["status"] == "todo" for i in self.items):
                out.append("work on the next item")
            out.append("go to the hall")
        elif at == "hall":
            if self.lever is None:
                out.append("hold the lever")
            if self.lever == o:
                out.append("go to the library")
        else:
            out.append("go to the hall")
        return out + ["wait"]

    def quest_log(self):
        if not self.quest:
            return "No quest yet."
        if self.key is None:
            rest = [s for s in self.sites if s not in self.searched]
            return (
                "NOW: find the iron key. "
                + (f"Already searched, empty: {', '.join(self.searched)}. " if self.searched else "")
                + f"Still to search: {', '.join(rest)}. Search different places."
            )
        if not self.gate:
            return f"DONE: key found ({self.key} has it). NOW: {self.key} opens the gate."
        if self.left() == 0:
            return "DONE: all the work. NOW: open the treasure chest in the library."
        if self.lever is None:
            return "DONE: key found, gate open. NOW: one hero goes to the hall and holds the lever, which opens the library door."
        return f"DONE: key found, gate open. NOW: {self.lever} keeps holding the lever; {self.other(self.lever)} goes to the library and works through the remaining {self.left()} items."

    def view(self, h, opts=()):
        if self.phase == "boss":
            return self.boss_view(h)
        me, o = self.h[h], self.other(h)
        p = self.h[o]
        if self.phase == "roam":
            at = me["place"]
            here = LAND[at]["area"]
            go = [a[10:] for a in opts if a.startswith("go to the ")]
            t = [
                f"You are at the {at}: {LAND[at]['what']}, in {SCREENS[here]['words']}. {o} is "
                + (f"walking to the {p['dest']}" if p["dest"] else f"at the {p['place']}, {p['doing']}")
                + ".",
                self.wild_view(h, opts) + self.night_view(),
                "Places to go: " + ("; ".join(self.about(x, here) for x in go) or "none now") + ".",
                "Recent events: " + ("; ".join(self.events) or "none"),
            ]
            if self.journal:
                t.append(
                    f"Last journal note, by {self.journal[-1]['who']} at the {self.journal[-1]['place']}: {self.journal[-1]['text']}"
                )
            if p["say"]:
                t.append(f'{o} said: "{p["say"]}"')
            return "\n".join(t)
        where = f"walking to the {p['dest']}" if p["dest"] else f"at the {p['place']}"
        t = [
            f"You are at the {me['place']}. {o} is {where}, {p['doing']}.",
            f"Quest log: {self.quest_log()}",
            "Recent events: " + ("; ".join(self.events) or "none"),
        ]
        if p["say"]:
            t.append(f'{o} said: "{p["say"]}"')
        return "\n".join(t)

    # --- doing things ------------------------------------------------------------------
    def walk(self, h, spot, place, dest_name):
        i = HEROES.index(h)
        via = self.shortcut(self.h[h]["pos"], SPOTS[spot][i], i) if self.phase != "quest" else None
        before = 0
        if via:  # to the nearest gate stone, one step, and on from there
            before = self.stride(h, via[0], dest_name)
            if before is None:
                before = 0
            else:
                with self.cond:
                    self.h[h].update(pos=via[1], path=[], jump=time.time())
                    self.known.add(area_at(via[1]))
                    self.touch()
                self.nap(0.8)
        with self.cond:
            me = self.h[h]
            easy = (0.5 if self.helps(me["place"], "walk") else 1) * (0.75 if self.village_has("boots") else 1)
            closed = ("" if self.gate else "G") + ("" if self.lever or self.free or me["place"] == "library" else "D")
            p = route(me["pos"], SPOTS[spot][i], closed)
            if p is None:
                return False
            v = 5.5 * self.speed
            me.update(path=p, t0=time.time(), dest=dest_name, doing="walking", v=v, set=False)
            self.touch()
        time.sleep((len(p) - 1) / v)
        with self.cond:
            me.update(pos=p[-1], path=[], dest=None, place=place, doing="thinking")
            self.known |= {area_at(c) for c in p}
            self.touch()
        if self.phase == "roam":
            self.spend(h, easy * (len(p) + before) / (14 if me["food"] > 0 else 7), (len(p) + before) / 18)
        return True

    def stride(self, h, to, dest_name):
        """One stretch of a longer way, to a tile. How many steps it took, or None if there is no way."""
        with self.cond:
            me = self.h[h]
            p = route(
                me["pos"],
                to,
                ("" if self.gate else "G") + ("" if self.lever or self.free or me["place"] == "library" else "D"),
            )
            if p is None:
                return None
            v = 5.5 * self.speed
            me.update(path=p, t0=time.time(), dest=dest_name, doing="walking", v=v, set=False)
            self.touch()
        time.sleep((len(p) - 1) / v)
        with self.cond:
            self.known |= {area_at(c) for c in p}
        return len(p)

    def perform(self, h, a):
        me = self.h[h]
        if a.startswith("go to the "):
            d = a[10:]
            self.stroll(h, d) if self.phase == "roam" else None
            self.tell(h, f"heads to the {d}")
            if not self.walk(h, d, d, d):
                self.tell(h, f"could not get to the {d}: the way is shut", "fail")
        elif self.phase == "boss" or a == "catch your breath":
            self.boss_do(h, a)
        elif self.phase == "roam" and self.wild_do(h, a):
            pass
        elif a == "look around":
            self.look(h)
        elif a.startswith("pick up the "):
            with self.cond:
                t = self.finds.get(me["place"]) if me["place"] in self.shown else None
                mark = ""
                if t:
                    del self.finds[me["place"]]
                    self.shown.discard(me["place"])
                    self.things.add(items.SHELF, dict(kind=t))
                    self.hide_find(me["place"])
                    if t == "rune shard":
                        mark = (
                            f": it bears the rune {runes.shard(land.ATLAS['seed'], self.things.count(t, items.SHELF))}"
                        )
            self.tell(
                h,
                f"picked up the {t} for the camp shelf{mark}" if t else "reached for it, but it was gone",
                "act" if t else "fail",
            )
            self.keep_journal()
            self.nap(1.5)
        elif a == "rest a while":
            with self.cond:
                me["doing"] = "resting"
                self.touch()
            rest = 3 if self.works_on and self.phase == "roam" else 1
            self.linger(9 * rest) if rest > 1 else self.nap(9)
            self.spend(h, -(24 if self.helps(me["place"], "rest") else 12) * rest, 1)
            with self.cond:
                me["doing"] = "thinking"
        elif a == "search here":
            with self.cond:
                me["doing"] = "searching"
                self.touch()
            self.nap(2.5)
            with self.cond:
                me["doing"] = "thinking"
                s = me["place"]
                if s not in self.searched:
                    self.searched.append(s)
                hit = s == self.key_at and self.key is None
                if hit:
                    self.key = h
            self.tell(
                h, f"found the iron key at the {s}!" if hit else f"searched the {s} and found nothing", progress=True
            )
        elif a == "open the gate":
            with self.cond:
                me["doing"] = "unlocking"
                self.touch()
            self.nap(1.2)
            with self.cond:
                self.gate = True
                me["doing"] = "thinking"
            self.tell(h, "opened the castle gate", progress=True)
        elif a == "hold the lever":
            self.walk(h, "lever", "hall", "lever")
            with self.cond:
                ok = self.lever is None
                if ok:
                    self.lever = h
                    me["doing"] = "holding the lever"
            self.tell(
                h,
                "holds the lever: the library door opens" if ok else "reached the lever, but it was already held",
                "act" if ok else "fail",
                ok,
            )
            if not ok:
                self.walk(h, "hall", "hall", "hall")
        elif a == "keep holding the lever":
            self.wait_change(4, 14)
        elif a == "release the lever":
            with self.cond:
                self.lever = None
                me["doing"] = "thinking"
            self.tell(h, "let go of the lever: the library door shuts")
            self.walk(h, "hall", "hall", "hall")
        elif a == "work on the next item":
            self.work(h)
        elif a == "open the treasure chest":
            self.walk(h, "chest", "library", "chest")
            with self.cond:
                if self.phase != "quest" or self.chest:
                    return
                self.chest = True
                self.phase = "won"
                self.finished += 1
            self.tell(h, "opened the treasure chest. Quest complete!", "win", True)
        else:
            with self.cond:
                me["doing"] = "waiting"
                self.touch()
            self.wait_change(2, 6)
            with self.cond:
                me["doing"] = "thinking"

    def work(self, h):
        with self.cond:
            i = next((i for i in self.items if i["status"] == "todo"), None)
            if not i:
                return
            i["status"] = "doing"
            self.h[h]["doing"] = "working"
            self.touch()
        try:
            if self.h[h]["pos"] != SPOTS["library"][HEROES.index(h)]:
                self.walk(h, "library", "library", "desk")
            with self.cond:
                self.h[h]["doing"] = "working"
                self.pip = h
                self.touch()
            t = time.time()
            pages_ = (self.quest.get("join") or {}).get("ocr")
            if pages_:
                res, sure = scrolls.read_page(
                    self.root, self.quest, self.items.index(i), getattr(self, "reader", None), nap=self.nap
                )  # a page, read by the OCR model
            else:
                res, sure = self.brain.solve(self.quest, i["text"])
            if self.quest.get("same_words") and not pages_:
                if not (sure and scrolls.same_words(i["text"], res)):
                    res, sure = self.brain.solve(self.quest, i["text"])  # once more: the second try often keeps them
                if not (sure and scrolls.same_words(i["text"], res)):
                    res, sure = i["text"], False  # a word lost, changed or added: the text stays as it was
            self.nap(max(0, 1.5 - (time.time() - t)))
        except BaseException:
            with self.cond:
                i["status"] = "todo"
            raise
        finally:
            with self.cond:
                self.pip = None
                self.h[h]["doing"] = "thinking"
                self.touch()
        with self.cond:
            i.update(status="done", result=res, sure=sure, by=h)
        self.store()
        n = self.items.index(i) + 1
        if self.quest.get("private"):
            self.tell(h, f"and Pip finished item {n}", progress=True)
            return
        self.tell(
            h,
            (f"and Pip put item {n} in '{res}'" if self.quest["kind"] == "sort" else f"and Pip drafted item {n}")
            if sure
            else f"and Pip were unsure about item {n}: left for you",
            progress=True,
        )

    def look(self, h):
        me = self.h[h]
        at = me["place"]
        with self.cond:
            me["doing"] = "searching"
            before = self.visited.get(at)
            self.visited[at] = time.time()
            self.touch()
        try:
            text = self.brain.notice(
                h,
                at,
                f"{LAND[at]['what']}, in {SCREENS[LAND[at]['area']]['words']}",
                [e["text"] for e in self.journal if e["place"] == at][-3:],
            )
        except BaseException:
            with self.cond:
                if before:
                    self.visited[at] = before
                else:
                    self.visited.pop(at, None)
            raise
        finally:
            with self.cond:
                me["doing"] = "thinking"
        with self.cond:
            if text:
                self.journal.append(dict(t=time.time(), who=h, place=at, text=text))
                del self.journal[:-200]
            found = at in self.finds and at not in self.shown
            if found:
                self.shown.add(at)
        if text:
            self.tell(h, f"at the {at}: {text}", "find")
        if found:
            self.tell(h, f"spotted a {self.finds.get(at, 'something')} at the {at}")
        self.keep_journal()
        self.did("explore", h, at, text or "", 1)
        self.nap(4)

    def keep_journal(self):
        if not self.save:
            return
        with self.cond:
            f = self.root / "journal.json"
            t = f.with_suffix(".tmp")
            t.write_text(
                json.dumps(
                    dict(
                        entries=self.journal,
                        shelf=self.shelf,
                        world=dict(self.wild_saved(), slain=self.slain, wreck=self.wreck),
                    ),
                    indent=1,
                    ensure_ascii=False,
                )
            )
            t.replace(f)

    def hide_find(self, but=None):
        p = self.rng.choice([p for p in sorted(LAND) if p not in self.finds and p != but])
        self.finds[p] = self.rng.choice(LAND[p]["finds"])

    def wait_change(self, least, most):
        """Sit still: at least `least` seconds, then until something happens or `most` seconds have passed."""
        self.nap(least)
        end = time.time() + (most - least) / self.speed
        with self.cond:
            n = len(self.feed) and self.feed[-1]["t"]
            while time.time() < end and self.phase == "quest" and (len(self.feed) and self.feed[-1]["t"]) == n:
                self.cond.wait(max(0.001, end - time.time()))

    # --- turns -------------------------------------------------------------------------
    def turn(self, h):
        me = self.h[h]
        with self.cond:
            ph = self.phase
            study = ph == "study"
        if study:
            if self.desk.n_look_now and self.look_up(h, now_only=True):
                return
            if not self.read_some(h, 1, now_only=True):
                self.nap(1)
            return
        if self.scene_call(h):
            return self.scene_beat(h)
        self.scene_leave(h)
        if self.box_call(h):
            return self.box_beat(h)
        with self.cond:
            ph = self.phase
            if ph not in ("quest", "roam", "boss"):
                return
            opts = self.errands_offer(h, self.options(h))
            view = self.view(h, opts)
            stuck = ph == "quest" and time.time() - self.progress_t > 180 / self.speed
        if stuck:
            d = dict(self.nudger.decide(h, view, opts, self), by="nudge")
        else:
            d = self.brain.decide(h, view, opts, self)
        with self.cond:
            if self.phase != ph:
                return
            me.update(think=d.get("think", ""), by=d.get("by", ""))
            if d.get("say"):
                me.update(say=d["say"], say_t=time.time())
                self.feed.append(dict(t=time.time(), who=h, text=d["say"], kind="say"))
            a = d["action"]
            if a not in (opts if ph in ("roam", "boss") else self.options(h)):
                self.tell(h, f"wanted to {a}, but the moment had passed", "fail")
                return
            self.touch()
        if self.errands_do(h, a):
            return
        self.perform(h, a)
        self.runes_told()

    def hero_loop(self, h):
        while not self.stop:
            with self.cond:
                if self.phase not in ("quest", "roam", "study", "boss"):
                    self.h[h]["busy"] = False
                    self.cond.wait(1)
                    continue
                self.h[h]["busy"] = True
            try:
                self.turn(h)
            except Paused:
                with self.cond:
                    self.progress_t = time.time()
                    if self.lever != h:
                        self.h[h]["doing"] = "resting"
                    self.touch()
                time.sleep(0.5)
            except Exception as e:
                print("turn failed", h, repr(e), flush=True)
                time.sleep(1)

    # --- quests ------------------------------------------------------------------------
    def inbox(self):
        return sorted((self.root / "quests/inbox").glob("*.json"))

    def settle(self):
        """Wait until both heroes have finished what they were doing."""
        with self.cond:
            while any(self.h[h]["busy"] for h in HEROES) and not self.stop:
                self.cond.wait(1)

    def go_home(self):
        with self.cond:
            self.lever = None
            self.phase = "home"
            self.touch()
        self.settle()
        ts = [threading.Thread(target=self.walk, args=(h, "camp", "camp", "camp")) for h in HEROES]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        with self.cond:
            for h in HEROES:
                self.h[h]["doing"] = "resting"
            self.phase = "rest"
            self.free = False
            self.touch()

    def roam(self, may_run):
        """No quest waiting: the castle stands open and the heroes go where they like, until a quest arrives."""
        with self.cond:
            self.quest, self.items = None, []
            self.gate = self.free = True
            self.chest = False
            self.lever = self.key = None
            while len(self.finds) < len(LAND) // 2:
                self.hide_find()
            self.events.clear()
            for h in HEROES:
                self.h[h].update(say="", think="", doing="thinking")
            self.phase = "roam"
        self.tell("Quest board", "No quest waiting. The heroes go exploring", "note")
        spent, last = 0, time.time()
        self.doom_wake()
        while (
            not self.stop
            and not self.inbox()
            and not self.urgent()
            and not self.alarm()
            and not self.want_practice()
            and not self.doom_due()
        ):
            time.sleep(min(1, 60 / self.speed))
            now = time.time()
            if may_run() and self.has_time():
                spent += now - last  # time while nobody watches does not count
            last = now
            self.pay_desk()
            self.sweep_look()
            self.gauges_look()
            self.box_look()
            self.wreck_look()
            self.errands_look(may_run() and self.has_time())
            self.shop_look()
            self.tidy_look()
            self.era_look()
            self.neigh_look()
            with self.cond:
                self.camps = {
                    p: c for p, c in self.camps.items() if c["until"] > now or self.tidy_on
                }  # a cold camp stays until it is cleared away
            if self.night_due() and not self.scene_on():
                break
            if (
                self.roam_minutes
                and not self.scene_on()
                and not self.box_practice()
                and spent > self.roam_minutes * 60 / self.speed
            ):
                break
        if self.inbox():
            self.tell("Quest board", "A quest has arrived. The heroes head back to camp", "note")
        self.go_home()

    def urgent(self):
        return bool(self.desk and self.desk.n_now)

    def study(self):
        """The user wants something now: both heroes sit down in the library, or at the camp's computer and fire if there is something to
        look up, until it is done or a quest arrives."""
        cave = self.study_place()
        at = cave or ("camp" if self.desk.n_look_now else "library")
        with self.cond:
            self.quest, self.items = None, []
            self.gate = self.free = True
            self.lever = self.key = None
            self.phase = "gather"
            self.touch()
        self.tell(
            "Quest board",
            self.custom("rush")
            if cave
            else "Something must be looked up right away. To the computer!"
            if at == "camp"
            else "Something must be read right away. To the library!",
            "note",
        )
        ts = [threading.Thread(target=self.walk, args=(h, at, at, at)) for h in HEROES]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        with self.cond:
            self.phase = "study"
            self.touch()
        while not self.stop and self.urgent() and not self.inbox() and not self.alarm() and not self.doom_due():
            time.sleep(min(0.5, 30 / self.speed))
        if not self.urgent():
            self.tell("Quest board", "All read. The heroes close their books", "note")
        self.go_home()

    def next_quest(self):
        for f in self.inbox():
            try:
                if f.is_symlink() or f.stat().st_size > 400_000:
                    raise ValueError("file too large, or a link")
                q = check_quest(json.loads(f.read_text()))
                q.update(id=f.stem, practice=False, file=f.name)
                return q
            except Exception as e:
                f.rename(self.root / "quests/rejected" / f.name)
                (self.root / "quests/rejected" / (f.name + ".why.txt")).write_text(str(e) + "\n")
                print("quest file set aside:", f.name, str(e)[:200], flush=True)
                self.tell("Quest board", "could not read a quest file; it is set aside with the reason", "note")
        p = json.loads((self.root / "practice.json").read_text())
        q = dict(p[self.practice_i % len(p)])
        self.practice_i += 1
        q.update(id=f"practice-{self.practice_i}", practice=True)
        return check_quest(q)

    def store(self):
        q = self.quest
        if q["practice"] or not self.save:
            return
        out = dict(
            title=q["title"],
            kind=q["kind"],
            note="Drafts made by a small local model. Check before using.",
            updated=time.strftime("%F %T"),
            **({"source": q["join"]["source"]} if q.get("join") else {}),
            items=[{k: i.get(k) for k in ("text", "status", "result", "sure")} for i in self.items],
        )
        f = self.root / "results" / (q["id"] + ".json")
        t = f.with_suffix(".tmp")
        t.write_text(json.dumps(out, indent=1, ensure_ascii=False))
        t.replace(f)

    def begin(self, q):
        items = [dict(text=t, status="todo", result=None, sure=None) for t in q["items"]]
        f = self.root / "results" / (q["id"] + ".json")
        if not q["practice"] and f.exists():  # carry on after a restart
            try:
                old = {i["text"]: i for i in json.loads(f.read_text())["items"] if i["status"] == "done"}
                for i in items:
                    i.update({k: old[i["text"]][k] for k in ("status", "result", "sure")} if i["text"] in old else {})
            except Exception as e:
                print("old results unreadable", e, flush=True)
        with self.cond:
            self.quest, self.items = q, items
            self.gate = self.chest = False
            self.lever = self.key = None
            self.searched = []
            self.sites = self.rng.sample(NEAR, 2) + [self.rng.choice(FAR)]
            self.key_at = self.rng.choice(self.sites)
            self.events.clear()
            self.progress_t = time.time()
            for h in HEROES:
                self.h[h].update(say="", think="", doing="thinking")
            self.phase = "quest"
        self.tell("Quest board", "New quest: a sealed one" if q.get("private") else f"New quest: {q['title']}", "note")

    def direct(self, may_run=lambda: True):
        """Runs quest after quest."""
        while not self.stop:
            if self.night_due() and self.roam_minutes != 0 and not self.woken():
                self.night()
                continue
            if self.doom_due() and not self.night_due() and not self.alarm():
                self.cataclysm()  # asked for on the Desk: it needs no model, and nobody has to be watching
                continue
            if not may_run():
                time.sleep(0.5)
                continue
            if self.alarm():
                self.fight()
                continue
            if self.want_practice() and not self.inbox() and not self.urgent():
                self.fight(practice=True)
                continue
            if self.urgent() and not self.inbox():
                self.study()
                continue
            if not self.inbox() and self.roam_minutes != 0:
                self.roam(may_run)
                if self.stop:
                    return
                self.nap(3)
                if (
                    not may_run()
                    or self.alarm()
                    or self.night_due()
                    or self.want_practice()
                    or self.doom_due()
                    or self.urgent()
                    and not self.inbox()
                ):
                    continue
            if not self.inbox() and self.desk:
                self.desk.hand_over()  # a task that waited for a free moment
            self.begin(self.next_quest())
            with self.cond:
                while self.phase == "quest" and not self.stop:
                    self.cond.wait(1)
            self.settle()
            if self.stop:
                return
            if not self.quest["practice"]:
                self.paid(
                    "desk",
                    f"scroll-{self.quest['join']['base']}"
                    if self.quest.get("join")
                    else f"quest-{self.quest['id']}:{days.day(time.time())}",
                )  # a document counts once, however many quests it took
            if not self.quest["practice"] and self.save:
                f = self.root / "quests/inbox" / self.quest["file"]
                if f.exists():
                    f.replace(self.root / "quests/done" / f.name)
                try:
                    if scrolls.finish(self.root, self.quest, log=lambda *a: print(*a, flush=True)):
                        self.tell("Quest board", "A document is ready as Markdown, in the done folder", "note")
                except Exception as e:
                    print("scrolls:", repr(e), flush=True)
            self.nap(7)
            self.go_home()
            self.nap(5)

    def state(self):
        with self.cond:
            q = self.quest
            sealed = bool(q and q.get("private"))  # the watch page is open to the network: private work stays out of it
            return dict(
                desk=self.desk.public if self.desk else None,
                now=time.time(),
                ver=self.ver,
                phase=self.phase,
                gate=self.gate,
                lever=self.lever,
                key=self.key,
                chest=self.chest,
                free=self.free,
                shelf=self.shelf,
                journal=self.journal[-12:],
                finds={p: self.finds[p] for p in self.shown if p in self.finds},
                explored=len(self.visited),
                places=len(LAND),
                pack=dict(self.pack),
                packs={h: dict(p) for h, p in self.inv.packs.items()},
                stores={p: dict(d) for p, d in self.inv.kept.items() if d},
                village=self.craft_state(),
                purse=self.purse_state(),
                homes=self.homes_state(),
                farm=self.farm_state(),
                tidy=self.tidy_state(),
                growth=self.growth_state(),
                works=self.works_state(),
                era=self.era_state(),
                neighbours=self.neigh_state(),
                night=self.night_state(),
                sweep=self.sweep_state(),
                gauges=self.gauges_state(),
                devbox=self.box_state(),
                news=self.news_state(),
                boss=self.boss_state(),
                doom=self.doom_state(),
                world=len(self.lore) + 1,
                wreck=self.wreck_state(),
                slain=self.slain,
                camps=[dict(c, cold=c["until"] <= time.time()) for c in self.camps.values()],
                known=sorted(self.known),
                searched=self.searched[:],
                pip=self.pip,
                finished=self.finished,
                waiting=len(self.inbox()),
                quest=q
                and dict(
                    title="A sealed quest" if sealed else q["title"],
                    kind=q["kind"],
                    practice=q["practice"],
                    scroll=bool(q.get("join")),
                    log=self.quest_log(),
                    items=[
                        dict(i, text=f"Sealed note {n}", result="done" if i["status"] == "done" else None)
                        if sealed
                        else dict(i)
                        for n, i in enumerate(self.items, 1)
                    ],
                ),
                heroes={n: {k: v for k, v in d.items() if k not in ("busy", "said")} for n, d in self.h.items()},
                feed=list(self.feed)[-30:],
            )


class Script:
    """Rule-following heroes: for tests, and to give the model a nudge when it is stuck."""

    def decide(self, h, view, opts, g):
        o = g.h[g.other(h)]
        pick = None
        for a in (
            "open the treasure chest",
            "work on the next item",
            "open the gate",
            "search here",
            "go to the library",
            "go to the gate",
            "go to the hall",
        ):
            if a in opts and not (a == "go to the hall" and g.h[h]["place"] == "library"):
                pick = a
                break
        if g.lever == h:
            pick = opts[0]
        elif g.phase == "boss":
            pick = next(
                (a for a in opts if a.startswith(("go", "study", "read", "feel", "look", "strike", "eat"))), opts[0]
            )
        elif g.phase == "roam":
            pick = next(
                (
                    a
                    for w in (
                        "eat",
                        "sleep",
                        "look after",
                        "learn about",
                        "read lesson",
                        "clear away",
                        "put out",
                        "sort the",
                        "open the trail",
                        "work on",
                        "join the feast",
                        "practise",
                        "raise a",
                        "drum the",
                        "read out the",
                        "seek the",
                        "mend",
                        "look for",
                        "choose the story",
                        "read the story",
                        "check",
                        "judge",
                        "watch",
                        "pick",
                        "cook",
                        "sweep",
                        "carry",
                        "count",
                        "build",
                        "plan",
                        "make",
                        "invent",
                        "improve",
                        "buy",
                        "decorate",
                        "spend time",
                        "visit",
                        "choose",
                        "sell",
                        "use",
                        "play",
                        "read",
                        "look",
                        "gather",
                        "mine",
                        "dig",
                        "cut",
                        "hunt",
                        "fish",
                    )
                    for a in opts
                    if a.startswith(w)
                ),
                opts[0],
            )
        elif "hold the lever" in opts and (h == "Fern" or o["place"] not in ("hall", None)):
            pick = "hold the lever"
        elif pick is None:
            sites = [a for a in opts if a[10:] in g.sites and a[10:] not in (o["dest"], o["place"])]
            if sites:
                pick = sites[0] if h == "Fern" else sites[-1]
        return dict(action=pick or "wait", think="", say="", by="script")

    def notice(self, h, place, what, before):
        return f"Nothing but {what}."

    def dream(self, h, other, p):
        return f"I was at the {p['place']} with the {p['things'][0]}. Then I woke up a little."

    def invent(self, h, other, place, what, lack, things, words):
        return dict(what=things[0], word=words[0], say="Look what I made.")

    def save_for(self, h, other, village, coins, things):
        return dict(what=things[0], say="That one!")

    def at_home(self, h, other, what, room, things):
        return dict(what=things[0], say="Just right.")

    def farm_note(self, h, kind, card):
        return card

    def farm_quiz(self, h, other, kind, note, question, answers):
        from heroworld.game.husbandry import LESSONS

        return dict(
            answer=next(a for l in LESSONS[kind] if l[2] == question for a in answers if a == l[3]), say="I remember!"
        )

    def name_animals(self, h, other, one, lists):
        return dict({k: v[0] for k, v in lists.items()}, say="Hello, you.")

    def pick_story(self, h, other, stories, because):
        return dict(which="AB"[(h == "Moss") and not because], why="This one!")

    def check_line(self, article, line):
        return "supported"

    def judge_reel(self, h, other, title, script, flags, tries):
        return dict(verdict="keep", say="Good enough for me.")

    def improve(self, h, other, thing, maker, adds):
        return dict(what=adds[0], say="Even better now.")

    def take_notes(self, title, part, question):
        return [
            dict(claim=f"It says: {part[:60]}", quote=part[:120]),
            dict(claim="Made up", quote="these words are nowhere in the whole text"),
        ]

    def search_words(self, question):
        return question.split()

    def study_questions(self, topic, n):
        return [f"What is known about part {i} of {topic}?" for i in range(1, n + 1)]

    def study_chapter(self, topic, question, lines):
        return f"In short [1].\n\n## What the sources say\n\n{len(lines)} notes [1][{len(lines) + 5}]."

    def study_agent(self, topic, chapters):
        said = chapters[0].split("\n", 1)[1].split("\n")[0]  # the first chapter's first line, without its note numbers
        return f"## Role\n\nAn agent for {topic} [1] [99].\n\n## What it knows\n\n- {len(chapters)} chapters [1]\n- said: {said}"

    paper_words = search_words

    def pick(self, question, names):
        return names[:2]

    def summarize(self, title, lines, question):
        return (
            ("In short " + " ".join(f"[{i}]" for i in range(1, len(lines) + 3)))
            if question
            else f"{len(lines)} notes in short."
        )

    def solve(self, quest, text):
        return (next(iter(quest["boxes"])) if quest["kind"] == "sort" else "(scripted run: no draft)"), True
