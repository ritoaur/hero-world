"""Asking your own bigger chat model, a few times a day and only while nobody else needs it.

Ordinary questions go through the chat page's API (/ui/api/*), with code running, files, memory and every search box switched off. The page
keeps each chat and copies it to the shared store, so the chat is deleted again right after the answer. A private question must not get
there at all: it goes to the same model through the gatekeeper's plain /api/chat, which keeps no text.
Only the model that is already loaded is asked, so nothing is swapped. A stand-in's answer (the gatekeeper falls back to a tiny model while
a picture is made) is refused. The question is all that is sent: never anything the heroes read."""

import glob, http.client, json, os, re, socket, threading, time, urllib.parse
from pathlib import Path

ASK = (
    "Question from the two heroes of Hero World, a small program on this machine that collects answers for its owner: {q}\n\nPlease answer in plain words, in at most 200 words. Start with the answer "
    "itself, then the most important reasons or details. Say openly where you are not sure or do not know, and do not make up names, numbers, dates, links or sources. Do not write or run code for this, "
    "do not ask anything back, and do not save anything with remember tags. This is a question to be answered in text; no picture is wanted."
)  # over 60 words: the page never turns such a message into a picture
OFF = dict(
    run_code=False,
    think=False,
    kb=False,
    arxiv=False,
    map=False,
    memory=False,
    picture=False,
    datasets=[],
    agent="",
    attachments=[],
)  # every switch of the chat page; more of yours: "chat_off" in config.json
USE = {
    "/api/chat",
    "/api/generate",
    "/v1/chat/completions",
    "/v1/completions",
    "/gk/slot",
    "/gk/image",
    "/ui/api/send",
    "/ui/api/run",
    "/ui/api/select",
    "/chat",
}
MOST = 4000


class NotNow(Exception):
    """Somebody else needs the card. The question waits."""


def engines(pci):
    """Nanoseconds of work each of this user's programs has done on a card. (The card's own "busy" figure can stick at 100%.)"""
    out = {}
    for p in glob.glob("/proc/[0-9]*/fd/*"):
        try:
            if not os.readlink(p).startswith("/dev/dri/"):
                continue
            t = dict(l.split(":", 1) for l in Path(p.replace("/fd/", "/fdinfo/")).read_text().splitlines() if ":" in l)
        except (OSError, ValueError):
            continue
        if t.get("drm-pdev", "").strip() == pci:
            out[p.split("/")[2], t.get("drm-client-id", "").strip()] = sum(
                int(v.split()[0]) for k, v in t.items() if k.startswith("drm-engine-") and v.split()[0].isdigit()
            )
    return out


def card_busy(device="", secs=2):
    d = next(
        (
            Path(c) / "device"
            for c in glob.glob("/sys/class/drm/card[0-9]")
            if (Path(c) / "device/device").exists() and (Path(c) / "device/device").read_text().strip() == device
        ),
        None,
    )
    if not d:
        raise RuntimeError("the chat card was not found")
    pci = os.path.basename(os.path.realpath(d))
    a = engines(pci)
    t = time.time()
    time.sleep(secs)
    b = engines(pci)
    return sum(v - a.get(k, 0 if k not in a else v) for k, v in b.items()) / 1e9 / (time.time() - t) > 0.02


class Elder:
    def __init__(
        self,
        home,
        url="http://127.0.0.1:11434",
        model_url="http://127.0.0.1:11435",
        quiet=600,
        limit=120,
        busy=card_busy,
        off=(),
    ):
        self.off = {**OFF, **{str(k): False for k in off}}
        self.home, self.url, self.model_url, self.quiet, self.limit, self.busy = (
            Path(home),
            url,
            model_url,
            quiet,
            limit,
            busy,
        )
        self.why, self.stop, self.asking, self.mine, self.model = "It has not been checked yet.", False, False, [], None
        self.facts = []  # facts the chat model wrote to the store unasked: the Desk retracts them
        self.need = lambda: False
        self.changed = lambda: None

    # --- is it free? ------------------------------------------------------------------------
    def http(self, url, method="GET", path="/", body=None, key=False, timeout=15):
        u = urllib.parse.urlsplit(url)
        c = http.client.HTTPConnection(u.hostname, u.port, timeout=timeout)
        h = {"Content-Type": "application/json", "X-Gatekeeper-Chat-Images": "0"}
        if key:
            h["Authorization"] = "Bearer " + (self.home / "secrets/access_key").read_text().strip()
        c.request(method, path, json.dumps(body).encode() if body is not None else None, h)
        r = c.getresponse()
        if r.status != 200:
            t = r.read(400).decode("utf-8", "replace")
            c.close()
            raise RuntimeError(f"{path.split('?')[0]} answered {r.status}: {t[:200]}")
        return c, r

    def call(self, *a, **k):
        c, r = self.http(*a, **k)
        try:
            return json.loads(r.read() or b"null")
        finally:
            c.close()

    def others_chat(self, since, cid=None):
        """Whether a chat on the page, other than ours, was written to since then."""
        for f in os.scandir(self.home / "chats"):
            try:
                if f.name.endswith(".json") and f.name != f"{cid}.json" and f.stat().st_mtime > since:
                    return True
            except OSError:
                pass
        return False

    def recent(self):
        """Whether anybody used the chat model within the quiet time: the page's chats, and the gatekeeper's log for all other programs."""
        since = time.time() - self.quiet
        if self.others_chat(since):
            return True
        with open(self.home / "requests.jsonl", "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 262144))
            lines = f.read().split(b"\n")[1:]
        for l in lines:
            try:
                r = json.loads(l)
                t = time.mktime(time.strptime(r["ts"], "%Y-%m-%dT%H:%M:%S"))
            except (ValueError, KeyError, TypeError):
                continue
            if (
                t > since
                and r.get("path") in USE
                and r.get("front") != "sd"
                and not r.get("denied")
                and not any(a - 1 <= t <= b + 1 for a, b in self.mine)
            ):
                return True
        return False

    def look(self):
        """Why the chat model cannot be asked right now, in words for the Desk; "" if it can."""
        try:
            m = self.call(self.model_url, path="/api/ps", timeout=8).get("models") or []
            self.model = m[0]["name"] if m else None
            if not m:
                return "No chat model is loaded."
            if self.recent():
                return "The chat model was in use a short while ago."
            return "The chat card is busy." if self.busy() else ""
        except Exception as e:
            print("chat model check:", repr(e)[:200], flush=True)
            return "The chat model could not be checked."

    def watch(self):
        last = None
        while not self.stop:
            need = bool(self.need())
            if need and not self.asking:
                w = self.look()
                if not self.asking:
                    self.why = w
            if (now := (need, self.why)) != last:
                last = now
                self.changed()
            for _ in range(20):
                if not self.stop:
                    time.sleep(0.5)

    # --- asking ---------------------------------------------------------------------------------
    def ask(self, question, private, begin):
        """(answer, model). begin(chat id or None) is called just before anything is sent, to count it and to remember the chat."""
        self.asking = True
        t0 = time.time()
        try:
            if w := self.look():
                self.why = w
                raise NotNow(w)
            t0 = time.time()
            return (self._plain if private else self._page)(question, begin, t0)
        except NotNow as e:
            self.why = str(e)
            raise
        finally:
            self.mine = [m for m in self.mine if m[1] > time.time() - 2 * self.quiet] + [(t0, time.time())]
            self.asking = False

    def _stream(self, c, r, take, cid, t0, halt):
        """Reads an answer line by line. Ends it when somebody else turns up, or at the time limit."""
        end, over = [None], threading.Event()

        def guard():
            while not over.wait(1):
                end[0] = (
                    "someone"
                    if self.others_chat(t0, cid)
                    else "time"
                    if time.time() - t0 > self.limit or self.stop
                    else None
                )
                if end[0]:
                    try:
                        halt()
                    except Exception as e:
                        print("stopping the chat model:", repr(e)[:200], flush=True)
                    if not over.wait(8):  # it did not stop by itself: hang up
                        try:
                            s.shutdown(socket.SHUT_RDWR)
                        except OSError:
                            pass
                    return

        s = c.sock or r.fp.raw._sock
        s.settimeout(self.limit + 60)
        g = threading.Thread(target=guard, daemon=True)
        g.start()
        text = ""
        try:
            for line in r:
                if not line.strip():
                    continue
                d = json.loads(line)
                text += take(d) or ""
                if len(text) > MOST and not end[0]:
                    end[0] = "long"
                    halt()
                if d.get("done") or d.get("t") in ("done", "stopped"):
                    break
        except (OSError, ValueError, http.client.HTTPException):
            if not end[0]:
                raise
        finally:
            over.set()
            c.close()
            g.join(10)
        if end[0] == "someone":
            raise NotNow("Somebody else needs the chat model.")
        text = re.sub(r"<remember>.*?(</remember>|\Z)|<think>.*?(</think>|\Z)", "", text, flags=re.S | re.I).strip()
        if end[0] and len(text) < 200:
            raise RuntimeError("the chat model did not answer in time")
        if not text:
            raise RuntimeError("the chat model gave an empty answer")
        return (text[:MOST].rsplit(".", 1)[0] + ". (cut short)") if end[0] else text

    def _page(self, q, begin, t0):
        model = self.model
        cid = self.call(self.url, "POST", "/ui/api/chats", dict(model=model), key=True)["id"]
        if not re.fullmatch(r"[a-f0-9]{16}", cid):
            raise RuntimeError("the chat page gave an odd chat id")
        begin(cid)
        facts = []
        try:
            c, r = self.http(
                self.url,
                "POST",
                "/ui/api/send",
                dict(self.off, chat=cid, message=ASK.format(q=q), model=model, front="hero-world"),
                key=True,
                timeout=self.limit + 60,
            )

            def take(d):
                k = d.get("t")
                if k == "error":
                    raise RuntimeError("the chat page said: " + str(d.get("v"))[:200])
                if k in ("image", "running"):
                    raise RuntimeError("the chat page did something else than answer")
                if k == "fact":
                    facts.append(int(d["id"]))
                return d.get("v") if k == "token" else ""

            text = self._stream(
                c, r, take, cid, t0, lambda: self.call(self.url, "POST", "/ui/api/stop", dict(chat=cid), key=True)
            )
            said = [
                m
                for m in self.call(self.url, path="/ui/api/chats/" + cid, key=True)["messages"]
                if m.get("role") == "assistant"
            ]
            if not said or said[-1].get("model") != model or said[-1].get("kind"):
                raise NotNow("The chat card is making a picture.")  # a stand-in answered
            return text, model
        finally:
            time.sleep(min(2, self.limit))  # the page sends its copies to the store in the background
            try:
                self.forget(cid)
            except Exception as e:
                print("deleting our chat, will be tried again:", repr(e)[:200], flush=True)
            self.facts += facts

    def forget(self, cid):
        self.call(self.url, "DELETE", "/ui/api/chats/" + cid, key=True, timeout=60)

    def _plain(self, q, begin, t0):
        model = self.model
        b = dict(
            model=model,
            stream=True,
            think=False,
            messages=[dict(role="user", content=ASK.format(q=q))],
            options=dict(num_predict=700),
        )
        begin(None)
        try:
            c, r = self.http(self.url, "POST", "/api/chat", b, timeout=self.limit + 60)
        except RuntimeError as e:
            if "think" not in str(e):
                raise
            b.pop("think")
            c, r = self.http(self.url, "POST", "/api/chat", b, timeout=self.limit + 60)
        if r.headers.get("X-Gatekeeper", "").startswith("fallback"):
            c.close()
            raise NotNow("The chat card is making a picture.")
        s = c.sock or r.fp.raw._sock

        def take(d):
            if d.get("error"):
                raise RuntimeError("the chat model said: " + str(d["error"])[:200])
            if d.get("model", model) != model:
                raise RuntimeError("another model answered")
            return (d.get("message") or {}).get("content")

        return self._stream(c, r, take, None, t0, lambda: s.shutdown(socket.SHUT_RDWR)), model
