"""A helper elsewhere: a bigger model on another machine of yours that takes the long reading and writing of a study off the
heroes' hands while it is free. The game asks it the same questions it asks its own model (mind.py), over Ollama's /api/chat.

It is used only: for studies, never for anything private; with the model that is already loaded there (nothing is loaded or
swapped); one question at a time, with a rest in between; and while it answers briskly. If it does not answer, has no model
loaded, or takes long (somebody else is at it, or it is hot), it is left alone for a while and the heroes carry on themselves.
"helper" in config.json: {"url": "http://host:11434", "name": "the scribe"}. Empty: none."""

import json, random, time, urllib.error, urllib.request

from heroworld.desk.desk import Away
from heroworld.mind import Mind

_open = urllib.request.build_opener(urllib.request.ProxyHandler({})).open
SETUP = dict(url="", name="the scribe", rest_seconds=2, slow_seconds=120, away_minutes=10, model="")


class Helper:
    GUARD = Mind.GUARD
    take_notes, summarize = Mind.take_notes, Mind.summarize
    study_questions, study_chapter, study_agent = Mind.study_questions, Mind.study_chapter, Mind.study_agent

    def __init__(self, setup, clock=time.time):
        odd = set(setup) - set(SETUP)
        if odd:
            raise ValueError(f"config.json, helper: {', '.join(sorted(odd))} is not known")
        s = {**SETUP, **setup}
        if not str(s["url"]).startswith(("http://", "https://")):
            raise ValueError("config.json, helper: url must begin with http:// or https://")
        self.url, self.name, self.rest = s["url"].rstrip("/"), str(s["name"])[:40] or "the scribe", s["rest_seconds"]
        self.slow, self.away, self.want = s["slow_seconds"], 60 * s["away_minutes"], s["model"]
        self.clock, self.until, self.model, self.why, self.done = clock, 0, "", "not asked yet", 0

    @property
    def byline(self):
        return self.model

    def leave(self, why):
        self.until, self.why = self.clock() + self.away, why

    def free(self):
        """Is it there, with a model loaded, and not left alone for now? Asks only which models are loaded."""
        if self.clock() < self.until:
            return False
        try:
            with _open(self.url + "/api/ps", timeout=8) as r:
                names = [m.get("name") or m.get("model") for m in json.load(r).get("models") or []]
        except Exception as e:
            self.leave(f"it does not answer ({type(e).__name__})")
            return False
        names = [n for n in names if n and (not self.want or n == self.want)]
        if not names:
            self.leave("no model is loaded there" if not self.want else f"{self.want} is not loaded there")
            return False
        self.model, self.why = names[0], ""
        return True

    def ask(self, system, user, n, schema=None, temp=0.6, wait=None):  # its patience is its own: slow_seconds
        b = dict(
            model=self.model,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            stream=False,
            think=False,
            options=dict(temperature=temp, top_p=0.95, num_predict=n, seed=random.randrange(1 << 30)),
        )
        if schema:
            b["format"] = schema
        t = self.clock()
        try:
            with _open(
                urllib.request.Request(
                    self.url + "/api/chat", json.dumps(b).encode(), {"Content-Type": "application/json"}
                ),
                timeout=self.slow,
            ) as r:
                d = json.load(r)
        except Exception as e:
            self.leave(f"a question failed ({type(e).__name__})")
            raise Away(self.why) from e
        c = (d.get("message") or {}).get("content") or ""
        if not c.strip():
            self.leave("it gave an empty answer")
            raise Away(self.why)
        if self.clock() - t > self.slow / 2:  # it answered, but slowly: somebody else is at it, or it is hot
            self.leave("it answers slowly")
        self.done += 1
        return c.strip(), "stop" if d.get("done_reason", "stop") == "stop" else "length"

    def state(self):
        """For the Desk's health page. No address."""
        return dict(
            name=self.name,
            model=self.model,
            why=self.why,
            done=self.done,
            away=max(0, round(self.until - self.clock())),
        )
