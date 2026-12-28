"""The daily news quests: Fern and Moss agree on an article, read it, have a news pipeline make a reel of it, check the reel's words
against the article, judge it, and put it on the Desk. Four a day. Three walls hold whatever the model says: the pipeline is only ever asked
to make a video with upload false; nothing here approves or publishes; and article text never chooses an action, the heroes pick from lists."""

import hashlib, http.client, json, re, shutil, subprocess, time, urllib.error, urllib.request
from pathlib import Path
from heroworld import days
from heroworld.outside.studio import Studio

RUN = re.compile(r"\d{4}-\d\d-\d\d-\d{6}")
BEGIN, CHOOSE, READ, CHECK, JUDGE, WATCH = (
    "look for today's news story",
    "choose the story for a reel",
    "read the story for the reel",
    "check a line of the reel",
    "judge the reel",
    "watch the new reel",
)
WHERE = {BEGIN: "camp", CHOOSE: "camp", READ: "library", CHECK: "library", JUDGE: "library", WATCH: "camp"}
STAGE = {
    "collecting": "The news is being fetched",
    "choose": "Choosing a story",
    "read": "Reading the story",
    "making": "The reel is being made",
    "check": "Checking the reel's words",
    "judge": "Judging the reel",
    "posting": "Putting the reel on the Desk",
}
WAITS = "The reel waits: something is down"
KEEP, AGAIN = "keep", "try again"
FITS = {
    "supported": None,
    "not in the article": "not in the article",
    "contradicts the article": "contradicts the article",
}
ROOM = 7500 << 20  # what a picture needs on the card, measured with some air
HOLD = 3600  # no reel is begun while something watched is down, for this long at most: what you stop on purpose must not stop the news
SPARED = 2  # so often a reel that broke during an outage is made again without that counting against its story


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def flat(t):
    return " ".join(re.sub(r"[‘’]", "'", re.sub(r"[“”]", '"', t)).lower().split())


def bare(t):
    return " ".join(re.sub(r"[\"'`]", "", flat(t)).split()).strip(
        " .…"
    )  # the model swaps kinds of quote marks; the words must still match


def lines(script):
    return [
        s.strip() for s in re.split(r"(?<=[.!?])[\"”']?\s+(?=[A-Z\"“'0-9])", " ".join(script.split())) if s.strip()
    ][:14]


def facts(line, article):
    """Numbers and names in the line that the article does not have. Plain code: it knows nothing, but it does not miss a changed number."""
    a = flat(article)
    plain = a.replace(",", "")
    has = set(re.findall(r"\d+(?:\.\d+)?", plain))
    out = [n for n in re.findall(r"\d+(?:\.\d+)?", line.replace(",", "")) if n not in has]
    words = re.findall(r"[A-Za-zÀ-ž][\w'’]*", line)
    names = [re.sub(r"['’]s$", "", w) for w in words[1:] if w[0].isupper() and len(w) > 2]
    return list(dict.fromkeys(out + [w for w in names if flat(w) not in a]))


class Press:
    """The news pipeline's own web requests. The only two that start anything are here."""

    def __init__(self, url, output, card=""):
        self.url, self.out, self.card = url.rstrip("/"), Path(output), card

    def http(self, path, body=None, timeout=30):
        r = urllib.request.Request(
            self.url + path, None if body is None else json.dumps(body).encode(), {"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(r, timeout=timeout) as f:
            return json.loads(f.read(8_000_000))

    def collect(self):
        self.http("/news/api/collect", {})

    def collected(self):
        return self.http("/news/api/collect")

    def prepare(self, a, stop=lambda: False, limit=1500, nap=5):
        """The pipeline's own preparation, as its scheduler always did it: script, category, tone and scenes. None if it fails; the run then does
        without the category's look."""
        if not re.fullmatch(r"[\w-]{1,64}", a["id"]):
            return None
        try:
            try:
                self.http(
                    "/api/preprocess",
                    dict(
                        article_id=a["id"],
                        article_title=a["title"],
                        article_content=a["text"][:5000],
                        script_sentences=5,
                        featured_image_url=a.get("image") or "",
                    ),
                )
            except urllib.error.HTTPError as e:
                if e.code != 409:
                    raise  # 409: it is being prepared already, after a restart of ours
            end = time.time() + limit
            while time.time() < end and not stop():
                j = self.http("/api/preprocess/" + a["id"])
                if j.get("status") == "completed":
                    return j.get("result")
                if j.get("status") == "failed":
                    raise RuntimeError(str(j.get("error"))[:200])
                time.sleep(nap)
        except Exception as e:
            print("news: no preparation:", repr(e), flush=True)
        return None

    def make(self, a, prep=None):
        m = (prep or {}).get("metadata") or {}
        more = (
            dict(
                preprocess_data=prep,
                article_id=a["id"],
                style_preset=str(m.get("category") or "").strip().lower() or None,
                tone=str(m.get("tone") or "").strip().lower() or None,
            )
            if prep
            else {}
        )
        r = self.http(
            "/api/generate",
            dict(
                more,
                mode="article",
                upload=False,
                pictures=self.card,
                article_title=a["title"],
                article_content=a["text"][:5000],
                article_url=a["url"],
                article_source=a["source"],
                featured_image_url=a.get("image") or "",
            ),
            60,
        )
        if not RUN.fullmatch(str(r.get("run_id"))):
            raise RuntimeError("the pipeline gave no run")
        return r["run_id"]

    def status(self, run):
        return self.http(f"/api/runs/{run}")["status"]

    def film(self, run):
        return self.out / run / "final.mp4"

    def looks(self, run):
        """What a hero cannot see in the words: subtitles that misheard a name, and pictures the pipeline gave up on."""
        out = []
        d = self.out / run
        try:
            s = json.loads((d / "state.json").read_text())
            has = set(re.findall(r"\w+", flat(str(s.get("script") or ""))))
            text = " ".join(
                x
                for x in (d / "subtitles.srt").read_text(errors="replace").splitlines()
                if "-->" not in x and not x.strip().isdigit()
            )
            odd = [
                w
                for w in dict.fromkeys(re.findall(r"[^\W\d_]{4,}", re.sub(r"<[^>]*>|\{[^}]*\}", "", text)))
                if w[0].isupper() and w.lower() not in has
            ]
            if odd:
                out.append(
                    "The subtitles say "
                    + ", ".join(f"“{w}”" for w in odd[:6])
                    + ", which the script does not have: probably misheard"
                )
            n = len({w.get("scene") for w in s.get("scene_warnings") or [] if w.get("action") == "safe_scene"})
            if n:
                out.append(
                    f"{n} {'picture' if n == 1 else 'pictures'} did not pass the pipeline's check and became a plain scene that may not fit the story"
                )
        except Exception as e:
            print("news: looks unread:", repr(e), flush=True)
        return out

    def script(self, run):
        return str(json.loads((self.out / run / "state.json").read_text()).get("script") or "")


class Card:
    """The picture server for the reels, up only while one is made. "own": a unit of its own on the card that also holds the chat model, beside it if
    there is room; else the gatekeeper takes the chat model off for as long as the line to it stays open, and if this program dies the line drops and
    the chat model comes back. "shared": a picture server that is always there, nothing to do here. `device`: the card's PCI id, such as "0x7480"."""

    UNIT, PORT = "news-pictures", 7862

    def __init__(self, which="own", key=None, gate=("127.0.0.1", 11434), device=""):
        self.which, self.key, self.gate, self.device, self.line = which, key, gate, device, None

    def ctl(self, *a):
        return subprocess.run(["systemctl", "--user", *a, self.UNIT], capture_output=True, timeout=60).returncode == 0

    def room(self):
        for d in Path("/sys/class/drm").glob("card[0-9]/device"):
            try:
                if self.device and (d / "device").read_text().strip() == self.device:
                    return int((d / "mem_info_vram_total").read_text()) - int((d / "mem_info_vram_used").read_text())
            except OSError:
                pass
        return 0

    def answers(self):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{self.PORT}/sdapi/v1/sd-models", timeout=3).read()
            return True
        except Exception:
            return False

    def up(self, alone=False):
        if self.which != "own" or self.ctl("is-active") and self.answers():
            return
        if alone or self.room() < ROOM:
            self.take()
        if not self.ctl("start"):
            raise RuntimeError("the picture server did not start")
        end = time.time() + 90
        while not self.answers():
            if time.time() > end:
                raise RuntimeError("the picture server does not answer")
            time.sleep(1)

    def take(self):
        if self.line:
            return
        c = http.client.HTTPConnection(*self.gate, timeout=420)
        c.request(
            "POST", "/gk/card", b"{}", {"Authorization": "Bearer " + self.key(), "Content-Type": "application/json"}
        )
        r = c.getresponse()
        ok = r.status == 200 and json.loads(r.readline() or b"{}").get("ok")
        if not ok:
            r.close()
            c.close()
            raise RuntimeError("the chat card is busy")
        self.line = (c, r)
        print("news: the chat model left its card for a reel", flush=True)

    def down(self):
        if self.which == "own":
            self.ctl("stop")
        if self.line:
            for x in reversed(self.line):
                x.close()
            self.line = None
            print("news: the chat model gets its card back", flush=True)


class Paper(Studio):
    """The part of Game about the news quests. Requests and files are the work of news_loop, a thread of its own; the heroes' steps only think."""

    def news_setup(self, press=None, card=None, films=None, gap=2, a_day=4, patience=30):
        self.press, self.newscard, self.films, self.gap, self.a_day = (
            press,
            card,
            films and Path(films),
            gap * 3600,
            a_day,
        )
        self.patience = patience * 60
        self.taken, self.reels, self.showing = set(), [], {}
        self.studio_setup()
        self.paper = dict(day="", done=0, begun=0, next=0, used=[], turn=0, watched=[], cur=None)
        if not press:
            return
        try:
            old = json.loads((self.root / "news.json").read_text())
            self.paper.update({k: old[k] for k in self.paper if k in old})
        except FileNotFoundError:
            pass
        except Exception as e:
            print("news.json unreadable, starting over:", repr(e), flush=True)
        self.films.mkdir(parents=True, exist_ok=True)
        for f in sorted(self.films.glob("*.json"))[-60:]:
            try:
                self.reels.append(json.loads(f.read_text()))
            except Exception as e:
                print("reel record unreadable", f.name, repr(e), flush=True)

    def news_keep(self):
        if self.save:
            f = self.root / "news.json"
            t = f.with_suffix(".tmp")
            t.write_text(json.dumps(self.paper, ensure_ascii=False))
            t.replace(f)
        self.touch()

    def news_day(self):
        d = days.day(time.time())
        if self.paper["day"] != d:
            self.paper.update(day=d, done=0, begun=0)

    def news_stage(self, stage, **k):
        with self.cond:
            self.paper["cur"].update(stage=stage, t=time.time(), **k)
            self.taken.clear()
            self.news_keep()

    # --- what the heroes can do -------------------------------------------------------------------
    def news_step(self, h):
        """What this hero could do for the news now, or None."""
        if not self.press:
            return None
        c = self.paper["cur"]
        if not c:
            self.news_day()
            return (
                BEGIN
                if not self.evening()
                and self.paper["done"] < self.a_day
                and self.paper["begun"] < self.a_day + 2
                and time.time() >= self.paper["next"]
                and "begin" not in self.taken
                else WATCH
                if self.unwatched(h)
                else None
            )
        s = c["stage"]
        if s == "choose" and h not in c["picks"]:
            return CHOOSE
        if s == "read" and self.free_part(len(c["parts"]), c["read"]) is not None:
            return READ
        if s == "check" and self.free_part(len(c["lines"]), [int(k) for k in c["checks"]]) is not None:
            return CHECK
        if s == "judge" and h not in c["verdicts"]:
            return JUDGE
        return WATCH if self.unwatched(h) else None

    def free_part(self, n, done):
        return next((i for i in range(n) if i not in done and i not in self.taken), None)

    def unwatched(self, h):
        return next(
            (
                r
                for r in reversed(self.reels)
                if time.time() - r["at"] < 86400 and f"{h}:{r['id']}" not in self.paper["watched"]
            ),
            None,
        )

    def news_options(self, h, at):
        s = None if self.weary(h) else self.news_step(h)
        return [s] if s and WHERE[s] == at else []

    def news_goals(self, h):
        s = self.news_step(h)
        return [WHERE[s]] if s else []

    def news_must(self, h):
        """The quests are to be done: when a step has waited long enough (news_patience_minutes, 30), a hero who is fit has nothing else on offer."""
        s = self.news_step(h)
        me = self.h[h]
        if not s or s == WATCH or me["energy"] < 25 or me["food"] < 25:
            return None
        since = self.paper["cur"]["t"] if self.paper["cur"] else max(self.paper["next"], self.news_open)
        return (
            None
            if time.time() - since < self.patience / self.speed
            else [s]
            if me["place"] == WHERE[s]
            else [f"go to the {WHERE[s]}"]
        )

    prepped = (None, None)
    news_open = float("inf")  # set when the loop starts, so a restart does not hurry them

    def news_view(self, h):
        s = self.news_step(h)
        c = self.paper["cur"]
        if s == BEGIN:
            return f" The daily news quest waits at the camp's computer: {self.paper['done']} of {self.a_day} reels are done today."
        if s == WATCH:
            return " A finished reel waits to be watched at the camp."
        return (
            f" News quest: {STAGE[c['stage']].lower()}"
            + (f". You can {s} at the {WHERE[s]}." if s else ", there is nothing to do for it yet.")
            if c
            else ""
        )

    def news_do(self, h, a):
        if a not in WHERE:
            return False
        with self.cond:
            ok = self.news_step(h) == a and self.h[h]["place"] == WHERE[a]
        if not ok:
            self.tell(h, "wanted to help with the news, but that was done already", "fail")
            return True
        {
            BEGIN: self.news_begin,
            CHOOSE: self.news_choose,
            READ: self.news_read,
            CHECK: self.news_check,
            JUDGE: self.news_judge,
            WATCH: self.news_watch,
        }[a](h)
        return True

    def news_begin(self, h):
        with self.cond:
            if self.paper["cur"]:
                return
            self.paper["begun"] += 1
            n = self.paper["done"] + 1
            self.paper["cur"] = dict(
                id=f"{self.paper['day']}-{self.paper['begun']}", n=n, stage="collecting", t=time.time(), by=h, tries=0
            )
            self.taken.clear()
            self.news_keep()
        self.tell(h, "sent for the news at the computer")
        self.busy_for(h, "at the computer", 4)

    def news_part(self, what):
        """Marks a piece as taken while a hero thinks about it. Gives it back if the model has to rest."""
        g = self

        class Take:
            def __enter__(s):
                return what

            def __exit__(s, *e):
                with g.cond:
                    g.taken.discard(what)

        return Take()

    def news_choose(self, h):
        o = self.other(h)
        with self.cond:
            c = self.paper["cur"]
            menu = c["menu"] if c["round"] == 1 else [c["menu"][i] for i in c["pair"]]
            idx = list(range(len(c["menu"]))) if c["round"] == 1 else c["pair"]
            because = (
                []
                if c["round"] == 1
                else [f"{n} wanted {'ABCDEF'[idx.index(p['i'])]}: {p['why']}" for n, p in c["first"].items()]
            )
            self.h[h]["doing"] = "at the computer"
            self.touch()
        order = list(range(len(menu)))
        self.rng.shuffle(order)
        if because:
            order = list(range(len(menu)))  # the letters in their reasons have to fit
        d = self.brain.pick_story(h, o, [f"{menu[k]['title']} ({menu[k]['source']})" for k in order], because)
        i = idx[order["ABCDEF".index(d["which"])]]
        with self.cond:
            if self.paper["cur"] is not c or c["stage"] != "choose" or h in c["picks"]:
                return
            c["picks"][h] = dict(i=i, why=d.get("why", ""))
            both = len(c["picks"]) == 2
            ps = [c["picks"][n]["i"] for n in self.h if n in c["picks"]]
            self.news_keep()
        self.says(h, d.get("why"))
        self.tell(h, f"would make a reel of “{c['menu'][i]['title']}”")
        if not both:
            return
        if ps[0] != ps[1] and c["round"] == 1:
            with self.cond:
                c.update(round=2, first=c["picks"], picks={}, pair=sorted(ps), t=time.time())
                self.news_keep()
            self.tell("Village bell", "The two want different stories and talk it over", "note")
            return
        if ps[0] != ps[1]:
            with self.cond:
                w = list(self.h)[self.paper["turn"] % 2]
                self.paper["turn"] += 1
                pick = c["picks"][w]["i"]
        else:
            w, pick = None, ps[0]
        a = c["menu"][pick]
        from_ = desk_split(a["text"])
        self.paper["used"] = (self.paper["used"] + [a["id"]])[-400:]
        self.news_stage("read", story=a, whose=w, parts=from_, read=[], notes=[])
        self.tell(
            "Village bell", f"The story is chosen: “{a['title']}”" + (f". This time {w} decides" if w else ""), "win"
        )

    def news_read(self, h):
        with self.cond:
            c = self.paper["cur"]
            i = self.free_part(len(c["parts"]), c["read"])
            self.taken.add(i)
            self.h[h]["doing"] = "reading"
            self.touch()
        with self.news_part(i):
            ns = self.brain.take_notes(
                c["story"]["title"], c["parts"][i], "What happened, who was involved, and why does it matter?"
            )
            self.nap(3)
        t = bare(c["parts"][i])
        ns = [
            dict(claim=" ".join(n["claim"].split())[:240], quote=n["quote"], by=h)
            for n in ns
            if len(bare(n["quote"])) >= 16 and bare(n["quote"]) in t
        ]
        with self.cond:
            if c["stage"] != "read" or i in c["read"]:
                return
            c["read"].append(i)
            c["notes"] += ns
            done = len(c["read"]) == len(c["parts"])
            self.news_keep()
        self.tell(
            h, f"read part {i + 1} of {len(c['parts'])} of the story, {len(ns)} {'note' if len(ns) == 1 else 'notes'}"
        )
        if done:
            self.news_stage("making", run=None)
            self.tell("Village bell", "The story is read. Now the reel is being made, which takes a while", "note")

    def news_check(self, h):
        with self.cond:
            c = self.paper["cur"]
            i = self.free_part(len(c["lines"]), [int(k) for k in c["checks"]])
            self.taken.add(i)
            self.h[h]["doing"] = "reading"
            self.touch()
        line, text = c["lines"][i], c["story"]["title"] + "\n" + c["story"]["text"]
        with self.news_part(i):
            v = self.brain.check_line(text, line)
            self.nap(2)
        bad = facts(line, text)
        why = "; ".join(filter(None, [FITS.get(v), bad and "the article does not have: " + ", ".join(bad)]))
        with self.cond:
            if c["stage"] != "check" or str(i) in c["checks"]:
                return
            c["checks"][str(i)] = dict(by=h, why=why)
            done = len(c["checks"]) == len(c["lines"])
            self.news_keep()
        self.tell(h, f"checked line {i + 1} of the reel: " + ("something is off" if why else "it fits the article"))
        if done:
            self.news_stage("judge")

    def news_flags(self, c):
        return [
            f"“{c['lines'][int(k)]}”: {v['why']}"
            for k, v in sorted(c["checks"].items(), key=lambda q: int(q[0]))
            if v["why"]
        ]

    def news_judge(self, h):
        with self.cond:
            c = self.paper["cur"]
            self.h[h]["doing"] = "watching"
            self.touch()
        d = self.brain.judge_reel(
            h, self.other(h), c["story"]["title"], " ".join(c["lines"]), self.news_flags(c), c["tries"]
        )
        self.nap(3)
        with self.cond:
            if self.paper["cur"] is not c or c["stage"] != "judge" or h in c["verdicts"]:
                return
            c["verdicts"][h] = d["verdict"]
            vs = list(c["verdicts"].values())
            self.news_keep()
        self.says(h, d.get("say"))
        self.tell(h, "would keep the reel" if d["verdict"] == KEEP else "thinks the reel needs work")
        if len(vs) < 2:
            return
        with self.cond:
            v = vs[0]
            if vs[0] != vs[1]:
                v = c["verdicts"][list(self.h)[self.paper["turn"] % 2]]
                self.paper["turn"] += 1
        if v == AGAIN and c["tries"] < 2:
            self.news_stage("making", run=None)
            self.tell("Village bell", "The heroes want a better reel. It is made once more", "note")
        else:
            self.news_stage("posting", verdict=v)

    def news_watch(self, h):
        with self.cond:
            r = self.unwatched(h)
            if not r:
                return
            self.showing[h] = r["id"]
            self.touch()
        try:
            self.busy_for(h, "watching", 45)
        finally:
            with self.cond:
                self.showing.pop(h, None)
                self.touch()
        with self.cond:
            self.paper["watched"] = (self.paper["watched"] + [f"{h}:{r['id']}"])[-200:]
            self.news_keep()
        self.tell(h, f"watched the reel “{r['title']}”")

    # --- the work behind it ---------------------------------------------------------------------------
    def news_loop(self):
        self.news_open = time.time()
        if not (self.paper["cur"] or {}).get("run"):
            self.news_safe(self.newscard.down)  # nothing left running from before
        while not self.stop:
            try:
                self.news_tick()
            except Exception as e:
                print("news:", repr(e), flush=True)
                time.sleep(min(20, 600 / self.speed))
            time.sleep(min(5, 60 / self.speed))

    def news_safe(self, f):
        try:
            f()
        except Exception as e:
            print("news:", repr(e), flush=True)

    def news_drop(self, why, wait=3600):
        with self.cond:
            self.paper.update(cur=None, next=time.time() + wait / self.speed)
            self.taken.clear()
            self.news_keep()
        self.tell("Village bell", why, "note")

    def news_tick(self):
        c = self.paper["cur"]
        if not c:
            return
        s = c["stage"]
        if s == "collecting":
            if not c.get("asked"):
                self.press.collect()
                c["asked"] = True
            r = self.press.collected()
            if r["state"] == "running" and time.time() - c["t"] < 1200:
                return
            used = set(self.paper["used"])
            by = {}
            for a in r["articles"]:
                if a["id"] not in used and len(a["text"]) >= 1000 and a["title"].strip():
                    by.setdefault(a["source"], []).append(a)
            menu = []
            while by and len(menu) < 6:
                for k in self.rng.sample(sorted(by), len(by)):
                    if len(menu) < 6:
                        menu.append(
                            {
                                x: str(by[k][0].get(x) or "")[:5000]
                                for x in ("id", "title", "source", "url", "image", "text")
                            }
                        )
                        by[k].pop(0)
                    if not by[k]:
                        del by[k]
            if len(menu) < 2:
                return self.news_drop("There is too little fresh news. The heroes try again later")
            for m in menu:
                m["title"] = " ".join(m["title"].split())[:160]
            self.news_stage("choose", menu=menu, picks={}, round=1)
            self.tell("Village bell", f"The news is in: {len(menu)} stories to choose from at the camp", "note")
        elif s == "making":
            if not c.get("run") and self.news_wait(c) or self.alarm():
                return  # a run that is on its way goes on by itself; it is looked after again when the fight is over
            self.news_make(c)
        elif s == "posting":
            self.news_post(c)

    def news_held(self):
        """Something that is watched is down: a fight is on, or a service or page has been failing for less than HOLD."""
        return self.alarm() or bool(self.wards and self.wards.ailing(HOLD))

    def news_wait(self, c):
        """Before a reel is begun. True: not now, the realm is in trouble. Says so once, and once more when the reel is picked up."""
        held = self.news_held()
        if held != bool(c.get("held")):
            with self.cond:
                c["held"] = held
                self.news_keep()
            self.tell(
                "Village bell",
                "Something in the realm is down. The reel waits until that is over"
                if held
                else "The reel is picked up again",
                "note",
            )
        return held

    def news_make(self, c):
        ok = hurt = False
        if not c.get("run") and self.prepped[0] != (
            c["id"],
            c["tries"],
        ):  # done before the card is touched; kept while the card is busy
            self.show(self.scene, "script", run=None, script=[], of=0)
            p = self.press.prepare(c["story"], lambda: self.stop)
            if self.stop:
                return
            self.prepped = ((c["id"], c["tries"]), p)
        try:
            self.show(self.scene_look, c["run"]) if c.get("run") else self.show(self.scene, "wait", run=None)
            while self.clip_on and not self.stop:
                time.sleep(1)  # a dream is being drawn on the same card: a minute or two
            self.newscard.up(alone=c["tries"] > 0 and not c.get("run") and bool(c.get("broke")))
            if not c.get("run"):
                run = self.press.make(c["story"], self.prepped[1])
                with self.cond:
                    c.update(run=run, tries=c["tries"] + 1, made=time.time())
                    self.news_keep()
            while not self.stop:
                hurt = hurt or self.news_held()
                st = self.press.status(c["run"])
                if st in ("completed", "failed") or time.time() - c["made"] > 2700:
                    ok = st == "completed" and self.press.film(c["run"]).is_file()
                    break
                for _ in range(4):
                    self.show(self.scene_look, c["run"])
                    time.sleep(min(2.5, 15 / self.speed))  # the short steps take only seconds
            if self.stop:
                return
            words = lines(self.press.script(c["run"])) if ok else []
        except Exception as e:
            print("news: making failed:", repr(e), flush=True)
            if c.get("run") is None:  # nothing was started: try again soon, but not for ever
                c["waits"] = c.get("waits", 0) + 1
                if c["waits"] > 6:
                    self.show(self.scene_end)
                    self.news_drop("The reel could not be made today. The heroes try another story later")
                else:
                    time.sleep(min(120, 600 / self.speed))
                return
            words = []
        finally:
            if not self.stop:
                self.news_safe(self.newscard.down)
        self.show(self.scene_end, "done" if words else "static")
        if words:
            self.news_stage("check", lines=words, checks={}, verdicts={})
            self.tell("Village bell", "A new reel is ready. Its words want checking in the library", "win")
        elif hurt and c.get("spared", 0) < SPARED:
            with self.cond:  # it broke while the realm was in trouble: that try does not count against the story
                c.update(run=None, tries=c["tries"] - 1, spared=c.get("spared", 0) + 1)
                self.news_keep()
            self.tell(
                "Village bell",
                "The reel did not come out while the realm was in trouble. It is made again once all is well",
                "note",
            )
        elif c["tries"] < 2:
            with self.cond:
                c.update(run=None, broke=True)
                self.news_keep()
            self.tell("Village bell", "The reel did not come out. It is made once more", "note")
        else:
            self.news_drop("The reel did not come out. The heroes try another story later")

    def news_post(self, c):
        src, dst = self.press.film(c["run"]), self.films / f"{c['run']}.mp4"
        part = dst.with_suffix(".part")
        a = c["story"]
        if not dst.exists():
            shutil.copyfile(src, part)
            if digest(src) != digest(part):
                part.unlink()
                raise RuntimeError("the copy of the reel was not right")
            part.replace(dst)
        r = dict(
            id=c["run"],
            at=time.time(),
            title=a["title"],
            source=a["source"],
            url=a["url"],
            verdict=c["verdict"],
            verdicts=c["verdicts"],
            flags=self.news_flags(c) + self.press.looks(c["run"]),
            script=" ".join(c["lines"]),
            notes=c["notes"],
            tries=c["tries"],
            picks={h: p["why"] for h, p in (c.get("first") or c["picks"]).items()},
        )
        f = dst.with_suffix(".json")
        t = f.with_suffix(".tmp")
        t.write_text(json.dumps(r, ensure_ascii=False))
        t.replace(f)
        with self.cond:
            self.reels = [x for x in self.reels if x["id"] != r["id"]] + [r]
            self.news_day()
            self.paper.update(done=self.paper["done"] + 1, next=time.time() + self.gap / self.speed, cur=None)
            self.taken.clear()
            self.news_keep()
        self.tell(
            "Village bell",
            f"The reel “{a['title']}” is on the Desk"
            + ("" if r["verdict"] == KEEP else ", marked as needing work")
            + f". That makes {self.paper['done']} of {self.a_day} today",
            "win",
        )
        self.paid("news", c["id"])

    def reel_file(self, run):
        f = self.films / f"{run}.mp4" if self.films and RUN.fullmatch(run) else None
        return f if f and f.is_file() and not f.is_symlink() else None

    def reel_list(self):
        return [{**r, "flags": r.get("flags", [])} for r in reversed(self.reels)][:40]

    def news_state(self):
        if not self.press:
            return None
        c, d = self.paper["cur"], days.day(time.time())
        return dict(
            done=self.paper["done"] if self.paper["day"] == d else 0,
            of=self.a_day,
            stage=(WAITS if c["stage"] == "making" and c.get("held") else STAGE[c["stage"]]) if c else None,
            title=c and (c.get("story") or {}).get("title"),
            showing=dict(self.showing),
            set=self.studio_state(),
            reels=[
                dict(id=r["id"], title=r["title"], source=r["source"], at=r["at"], ok=r["verdict"] == KEEP)
                for r in list(reversed(self.reels))[:4]
            ],
        )


def desk_split(text):
    from heroworld.desk.desk import split

    return split(text)[:6]
