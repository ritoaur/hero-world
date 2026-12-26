"""Pages read from their picture: an OCR model looks at each page of a PDF and writes it as Markdown, instead of the heroes' model guessing at
the marks from flat text. Off unless config.json has "ocr". The model runs behind a llama.cpp server that this file starts when a page is to
be read and stops when none has been asked for a while, so the card is free again; or it is a server of your own ("url").

Three guards. The picture of a page is made in a side process with limits on memory and time (a PDF is a file from outside). What the
model wrote is compared with the text the PDF itself carries, where it carries any: a page that does not agree stays that plain text.
And the server steps aside at once when one of the units in "yield_to" starts a picture, and does not start without room on the card.
"""

import atexit, base64, difflib, json, os, re, subprocess, threading, time, unicodedata, urllib.request
from pathlib import Path

SETUP = dict(
    python="",
    model="",
    mmproj="",
    server="llama-server",
    args=[],
    env={},
    url="",
    port=11497,
    card="",
    room_mb=6500,
    yield_to=[],
    idle=120,
    name="The OCR model",
    dots=1280,
    prompt="Convert the document to markdown.",
    max_tokens=2048,
)
ROOM, CPU = (
    3,
    120,
)  # GB of memory and seconds of work the side process may take for one document's text or one page's picture
ROMAN = r"(?=[ivxlc])c{0,3}(?:xc|xl|l?x{0,3})(?:ix|iv|v?i{0,3})"  # i to ccclxxxix: the pages before page 1
FOOT = re.compile(
    rf"(?:\d{{1,4}}|{ROMAN})\s*\|\s*\S.{{0,80}}|\S.{{0,80}}?\s*\|\s*(?:\d{{1,4}}|{ROMAN})|(?:[-–—]\s*)?(?:page\s+)?(?:\d{{1,4}}|{ROMAN})(?:\s*[-–—])?",
    re.I,
)
SIDE = """import resource, sys, json
room, cpu = int(sys.argv[1]), int(sys.argv[2])
resource.setrlimit(resource.RLIMIT_AS, (room << 30, room << 30)); resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu))
import pypdfium2
doc = pypdfium2.PdfDocument(sys.argv[3])
if sys.argv[4] == "text":
    out = []
    for p in doc:
        t = p.get_textpage(); out.append(t.get_text_range()); t.close(); p.close()
    sys.stdout.write(json.dumps(out))
else:
    p = doc[int(sys.argv[4])]; w, h = p.get_size()
    img = p.render(scale=int(sys.argv[5]) / max(w, h)).to_pil().convert("RGB")
    if img.convert("L").getextrema()[0] < 160: img.save(sys.stdout.buffer, "PNG")      # nothing dark on it: an empty page, and nothing is written
"""


class Unreadable(Exception):
    pass


def letters(s):
    """The words of a text as letters and digits only, small, with ligatures and wide forms opened up."""
    return re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", s).lower())


def bare(md):
    """Markdown without what is mark and not text: tags, the language on a code fence."""
    md = re.sub(r"\]\((?:[^()\s]|\([^()\s]*\))*\)", "] ", md)  # where a link goes is no text of the page
    return re.sub(
        r"(?im)</?(?:table|thead|tbody|tr|td|th|br|sub|sup|b|i|u|p|div|span|center)\b[^<>\n]{0,60}>|<\|[^|\n]*\|>|^[ \t]*(?:```|~~~)[ \t]*[\w+#.-]{0,20}[ \t]*$",
        " ",
        md,
    )


def alike(text, md):
    """Whether what the model wrote says what the page's own text says: the same letters in the same order, give or take one in a hundred
    (a look-alike letter, a mark read as a letter). A word broken at a line end may be joined, and the line at the head or the foot of the page
    (the book's name, the page number) may be missing. A block may stand in another place, as long as it is all there: the eye and the PDF
    do not always agree on the order of a title page. A sentence lost, changed or added fails. Returns (ok, letters lost, letters added)."""
    a, b = letters(text), letters(bare(md))
    lines = [l for l in text.splitlines() if l.strip()]
    edge = lambda L: sum(len(letters(l)) for l in L if len(l.strip()) <= 90)
    head, foot = edge(lines[:2]), len(a) - edge(lines[-2:])
    lost = added = 0
    gone, new = [], []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        x, y = "".join(a[i1:i2]), "".join(b[j1:j2])
        if tag == "equal" or x == y:
            continue  # the same, or one word written as two
        if y:
            new.append(y)
        if x:
            gone.append(
                (x, sum(len(w) for k, w in enumerate(a[i1:i2], i1) if head <= k < foot))
            )  # a line gone from the head or foot of the page is no loss
    for x, n in gone:
        if x in new:
            new.remove(x)  # the same block, only in another place
        else:
            lost += n
    added = sum(map(len, new))
    most = slack(text)
    return lost <= most and added <= most, lost, added


def slack(text):
    """How many letters of a page may differ: one in a hundred, and 8 on a short page."""
    return max(8, sum(map(len, letters(text))) // 100)


def cut_back(md, text):
    """The model likes to finish a word that the page breaks off: "fea-" at the foot of a page comes back as "features and updates". The page
    ends where it ends: what the model added is cut away and the broken word is left as the PDF has it, for the next page to go on from."""
    body = [l.strip() for l in text.splitlines() if l.strip()]
    while body and FOOT.fullmatch(body[-1]):
        body.pop()
    m = body and re.search(r"([^\W_]+)[-‐‑\u00ad]$", body[-1])
    if not m:
        return md
    frag = letters(m[1])
    spans = [(w.start(), letters(w.group())) for w in re.finditer(r"[^\W_]+", md)]
    if not frag:
        return md
    for k in range(len(spans) - 1, max(-1, len(spans) - 12), -1):
        at, w = spans[k]
        if (
            w
            and w[0].startswith(frag[0])
            and w[0] != frag[0]
            and (k == 0 or not len(letters(body[-1])) > 1 or spans[k - 1][1] == letters(body[-1])[-2:-1])
        ):
            return md[:at] + m[0].rstrip("\u00ad") + ("" if m[0].endswith(("-", "‐", "‑")) else "-")
    return md


def tidy(md, text=""):
    """What code does to a page after the model: a link becomes its words (the model makes up where it goes); a word the model finished past
    the foot of the page is cut back (needs the page's own `text`); the line at the head or foot that is only the book's name and a page number
    goes, with the rule above it; a block that starts with a shell prompt is fenced as code."""
    md = re.sub(r"(?<!!)\[([^\]\n]+)\]\((?:[^()\s]|\([^()\s]*\))*\)", r"\1", md.replace("\r\n", "\n"))
    if text:
        md = cut_back(md, text)
    L = md.strip().split("\n")
    plain = lambda l: re.sub(r"[*_`#>\s]+", " ", l).strip()
    for end in (-1, 0):
        while L and not L[end].strip():
            L.pop(end)
        if len(L) > 1 and FOOT.fullmatch(plain(L[end])) and not L[end].lstrip().startswith(("- ", "* ", "|")):
            L.pop(end)
            while L and (not L[end].strip() or re.fullmatch(r"\s*(?:-{3,}|\*{3,}|_{3,})\s*", L[end])):
                L.pop(end)
    out, block, fenced = [], [], False

    def close():
        if block and block[0].lstrip().startswith("$ ") and not fenced:
            out.extend(["```", *(l.rstrip() for l in block), "```"])
        else:
            out.extend(block)
        block.clear()

    for l in L:
        if re.match(r"\s*(```|~~~)", l):
            close()
            out.append(l)
            fenced = not fenced
        elif not l.strip():
            close()
            out.append(l)
        else:
            block.append(l)
    close()
    return "\n".join(out).strip()


def room(device):
    """Bytes free on the card with this PCI id, such as "0x7480"; 0 if it cannot be read."""
    for d in Path("/sys/class/drm").glob("card[0-9]/device"):
        try:
            if (d / "device").read_text().strip() == device:
                return int((d / "mem_info_vram_total").read_text()) - int((d / "mem_info_vram_used").read_text())
        except (OSError, ValueError):
            pass
    return 0


class Reader:
    def __init__(self, setup, log=None, say=lambda *a: print(*a, flush=True)):
        if set(setup) - set(SETUP):
            raise SystemExit(
                f'config.json, "ocr": {", ".join(sorted(set(setup) - set(SETUP)))} is not known. MANUAL.md lists the keys.'
            )
        self.s = dict(SETUP, **setup)
        self.log, self.say = log, say
        self.lock = threading.RLock()
        self.proc = None
        self.used = 0
        self.cache = (None, None)
        self.picture_since = None
        self.picture_end = 0
        self.closing = False
        if not self.s["python"]:
            raise SystemExit('config.json, "ocr": "python" is missing: a Python that has pypdfium2 and pillow.')
        if not self.s["url"] and not (self.s["model"] and self.s["mmproj"]):
            raise SystemExit(
                'config.json, "ocr": give "model" and "mmproj", or the "url" of a server that is already running.'
            )
        atexit.register(self.close)
        if self.s["yield_to"] and not self.s["url"]:
            threading.Thread(target=self.follow_pictures, daemon=True).start()

    # --- the PDF, in a side process -------------------------------------------------------
    def side(self, pdf, *a):
        try:
            r = subprocess.run(
                [self.s["python"], "-I", "-c", SIDE, str(ROOM), str(CPU), str(pdf), *map(str, a)],
                capture_output=True,
                timeout=CPU + 30,
            )
        except FileNotFoundError:
            raise Unreadable("The Python set for reading pages is missing.")
        except subprocess.TimeoutExpired:
            raise Unreadable("That PDF took too long to open.")
        if b"No module named" in r.stderr:
            raise Unreadable("The Python set for reading pages lacks pypdfium2 or pillow.")
        if r.returncode in (-24, -9) or b"MemoryError" in r.stderr:
            raise Unreadable("That PDF is too heavy to open: it needs more time or memory than is allowed.")
        if r.returncode:
            raise Unreadable("That PDF could not be opened. It may be damaged or locked with a password.")
        return r.stdout

    def texts(self, pdf):
        """The text each page carries by itself, as a list; an empty string for a page that is only a picture. Kept for the document last asked about."""
        s = os.stat(pdf)
        key = (str(pdf), s.st_size, s.st_mtime_ns)
        with self.lock:
            if self.cache[0] != key:
                self.cache = (
                    key,
                    [
                        t.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")
                        for t in json.loads(self.side(pdf, "text"))
                    ],
                )
            return self.cache[1]

    # --- the model --------------------------------------------------------------------------
    def base(self):
        return self.s["url"].rstrip("/") or f"http://127.0.0.1:{self.s['port']}"

    def busy(self):
        return (
            bool(self.picture_since and time.time() - self.picture_since < 900) or time.time() - self.picture_end < 10
        )

    def alive(self):
        return bool(self.proc and self.proc.poll() is None)

    def free(self):
        """Whether a page could be read now: nobody else is making a picture on the card, and the model is up or there is room to start it."""
        if self.s["url"]:
            return True
        if self.closing or self.busy():
            return False
        return self.alive() or not self.s["card"] or room(self.s["card"]) >= int(self.s["room_mb"]) << 20

    def healthy(self):
        try:
            with urllib.request.urlopen(self.base() + "/health", timeout=2) as r:
                return json.load(r).get("status") == "ok"
        except Exception:
            return False

    def up(self):
        if self.s["url"] or self.alive() and self.healthy():
            return
        self.stop()
        if not self.free():
            raise Unreadable("The card is busy with something else.")
        env = dict(os.environ, **{k: os.path.expanduser(str(v)) for k, v in self.s["env"].items()})
        out = open(self.log, "w") if self.log else subprocess.DEVNULL
        self.proc = p = subprocess.Popen(
            [
                self.s["server"],
                "-m",
                self.s["model"],
                "--mmproj",
                self.s["mmproj"],
                "--host",
                "127.0.0.1",
                "--port",
                str(self.s["port"]),
                "-ngl",
                "99",
                "-c",
                "8192",
                "--parallel",
                "1",
                "--chat-template",
                "deepseek-ocr",
                "--no-jinja",
                "--temp",
                "0",
                "--flash-attn",
                "off",
                "--no-warmup",
                "--no-webui",
                "--offline",
                *map(str, self.s["args"]),
            ],
            env=env,
            stdout=out,
            stderr=subprocess.STDOUT,
        )
        self.say(f"pages: {self.s['name']} is starting")
        end = time.time() + 120
        while time.time() < end and p.poll() is None and not self.busy() and not self.closing:
            if self.healthy():
                self.used = time.time()
                return
            time.sleep(1)
        self.stop()
        raise Unreadable("The OCR model did not start.")

    def stop(self):
        with self.lock:
            p, self.proc = self.proc, None
            if not p:
                return
            p.terminate()
            try:
                p.wait(3)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
            self.say(f"pages: {self.s['name']} stopped")

    def tick(self):
        """Called now and then: the model goes when no page was asked for a while, or when the card is wanted for a picture."""
        if self.proc and (
            self.busy() or time.time() - self.used > float(self.s["idle"]) or self.proc.poll() is not None
        ):
            if self.lock.acquire(blocking=self.busy()):  # never in the middle of a page, unless a picture waits
                try:
                    self.stop()
                finally:
                    self.lock.release()

    def close(self):
        self.closing = True
        self.stop()

    def read(self, pdf, n):
        """Page n (from 0) of the PDF as the model wrote it; "" for an empty page, which the model is not shown: it would make something up.
        Raises Unreadable."""
        with self.lock:
            png = self.side(pdf, n, int(self.s["dots"]))
            if not png:
                return ""
            self.up()
            ask = dict(
                temperature=0,
                max_tokens=int(self.s["max_tokens"]),
                messages=[
                    dict(
                        role="user",
                        content=[
                            dict(
                                type="image_url",
                                image_url=dict(url="data:image/png;base64," + base64.b64encode(png).decode()),
                            ),
                            dict(type="text", text=self.s["prompt"]),
                        ],
                    )
                ],
            )
            try:
                with urllib.request.urlopen(
                    urllib.request.Request(
                        self.base() + "/v1/chat/completions",
                        json.dumps(ask).encode(),
                        {"Content-Type": "application/json"},
                    ),
                    timeout=300,
                ) as r:
                    c = json.load(r)["choices"][0]
            except Exception as e:
                raise Unreadable(f"The OCR model did not answer ({type(e).__name__}).")
            finally:
                self.used = time.time()
            if c.get("finish_reason") == "length":
                raise Unreadable("The page was too long for the OCR model to finish.")
            return c["message"]["content"] or ""

    def follow_pictures(self):
        """As the heroes' own model does: the journal of a picture server says that a picture begins before it needs the card."""
        while not self.closing:
            try:
                p = subprocess.Popen(
                    [
                        "journalctl",
                        "--user",
                        *(x for u in self.s["yield_to"] for x in ("-u", u)),
                        "-f",
                        "-n",
                        "0",
                        "-o",
                        "cat",
                    ],
                    stdout=subprocess.PIPE,
                    text=True,
                    errors="replace",
                )
                for line in p.stdout:
                    if re.search(r"generate_image \d+x\d+", line):
                        self.picture_since = time.time()
                        self.tick()
                    elif (
                        "generate_image completed" in line or "listening on:" in line or "generate_image failed" in line
                    ):
                        self.picture_end = time.time()
                        self.picture_since = None
            except OSError:
                pass
            time.sleep(2)
