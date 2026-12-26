"""Turns dreams into clips and a morning reel. A program of its own, started by the game (dreamreel.py) or by hand:
    python3 heroworld/dreams/dreammaker.py clip clip.json       one dream, a moving picture of 16 frames (AnimateDiff, stable-diffusion.cpp; about 2.5 minutes on an RX 7600 XT)
    python3 heroworld/dreams/dreammaker.py reel reel.json       the clips with captions and the heroes' own beep voices, 1080x1920 mp4 (needs no graphics card)
Everything stays on this machine. The rough look of the clips is wanted. Programs and models come from "clips" in config.json; by hand, put the
same settings into the job as "setup". The reel needs ffmpeg, Pillow and numpy.

The voices: every one of the 69 speech sounds has its tone (its place among the powers of 3 modulo 257), folded into
one octave per hero. voices.dict.gz is the CMU Pronouncing Dictionary, see voices.LICENSE."""

import functools, gzip, json, math, os, random, re, subprocess, sys, tempfile, wave
from pathlib import Path

HERE = Path(__file__).parent
W, H, FPS, RATE = 1080, 1920, 12, 48000

# --- the voices ------------------------------------------------------------------------------------------
BASE = "AA AE AH AO AW AY B CH D DH EH ER EY F G HH IH IY JH K L M N NG OW OY P R S SH T TH UH UW V W Y Z ZH".split()
VOWELS = set("AA AE AH AO AW AY EH ER EY IH IY OW OY UH UW".split())
IDS = {
    p: i + 1 for i, p in enumerate(t for p in BASE for t in ([p + str(s) for s in range(3)] if p in VOWELS else [p]))
}
LOG = {pow(3, i, 257): i for i in range(256)}
LOW = {"Fern": 392.0, "Moss": 196.0}  # the bottom of each hero's octave
LETTER = dict(
    zip("abcdefghijklmnopqrstuvwxyz", "AE1 B K D EH1 F G HH IH1 JH K L M N AO1 P K R S T AH1 V W K Y Z".split())
)


@functools.lru_cache(1)
def words():
    out = {}
    for l in gzip.open(HERE / "voices.dict.gz", "rt", encoding="utf-8", errors="replace"):
        w, *p = l.split("#")[0].split() or [""]
        if w and "(" not in w and p and all(x in IDS for x in p):
            out.setdefault(w.lower(), p)
    return out


def phones(word):
    """How a word sounds: from the dictionary, else as two words of it (Silver-peak), else letter by letter."""
    d, w = words(), word.lower().strip("'")
    if w in d:
        return d[w]
    if w.endswith("'s"):
        return phones(w[:-2]) + ["Z"]
    cut = [i for i in range(3, len(w) - 2) if w[:i] in d and w[i:] in d]
    if cut:
        i = min(cut, key=lambda i: abs(i - len(w) / 2))
        return d[w[:i]] + d[w[i:]]
    return [LETTER[c] for c in w if c in LETTER]


def tone(phone, low):
    f = 20 * 1000 ** (LOG[IDS[phone]] / 255)
    while f < low:
        f *= 2
    while f >= 2 * low:
        f /= 2
    return f


def speech(text, who, slow=1.0):
    """([(start, seconds, hz)], [when each word begins], seconds in all)"""
    t, tones, starts = 0.0, [], []
    for w in text.split():
        starts.append(t)
        for p in phones(re.sub(r"[^A-Za-z']", "", w)):
            s = (0.095 if p[-1].isdigit() and p[-1] != "0" else 0.06) * slow
            tones.append((t, s, tone(p, LOW[who])))
            t += s
        t += (0.34 if w[-1] in ".!?" else 0.16 if w[-1] in ",;:" else 0.075) * slow
    return tones, starts, t


# --- a clip ------------------------------------------------------------------------------------------------
def clip(job):
    out = Path(job["out"])
    t = out.with_suffix(".part.webp")
    t.unlink(missing_ok=True)
    s = job["setup"]
    at = lambda k: os.path.expanduser(str(s[k]))
    sd = at("sd")
    env = {**os.environ, "LD_LIBRARY_PATH": os.path.dirname(sd), **{k: str(v) for k, v in (s.get("env") or {}).items()}}
    r = subprocess.run(
        [
            "nice",
            "-n",
            "10",
            sd,
            *(["--backend", s["backend"]] if s.get("backend") else []),
            "-m",
            at("model"),
            "--motion-module",
            at("motion"),
            "-p",
            job["text"],
            "-n",
            "text, watermark, blurry, nudity",
            "-M",
            "vid_gen",
            "--video-frames",
            "16",
            "--fps",
            "8",
            "-s",
            str(job["seed"]),
            "-o",
            str(t),
        ],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    if r.returncode or not t.exists():
        t.unlink(missing_ok=True)
        raise RuntimeError("sd-cli ended with %s: %s" % (r.returncode, r.stdout.decode(errors="replace")[-300:]))
    if len(frames(t)) < 8:
        t.unlink()
        raise RuntimeError("not a moving picture")
    t.replace(out)


def frames(path):
    """The frames as game dots: 128 pixels wide, 24 colours for the whole clip, drawn eight times as large."""
    from PIL import Image, ImageSequence

    S = [f.convert("RGB").resize((128, 128), Image.Resampling.BOX) for f in ImageSequence.Iterator(Image.open(path))]
    sheet = Image.new("RGB", (128 * len(S), 128))
    [sheet.paste(s, (128 * i, 0)) for i, s in enumerate(S)]
    pal = sheet.quantize(24, method=Image.Quantize.MEDIANCUT)
    return [
        s.quantize(palette=pal, dither=Image.Dither.NONE).convert("RGB").resize((1024, 1024), Image.Resampling.NEAREST)
        for s in S
    ]


# --- the reel ----------------------------------------------------------------------------------------------
INK, PAPER, DIM, SKY, RED = "#171a2e", "#fdf3cf", "#8d93b8", "#10132a", "#d8334a"
LOOK = {
    "Fern": ("#e0693f", "#a8452a", "#f3c7a0", "#b34a26"),
    "Moss": ("#5b63b7", "#3f4588", "#c98f66", "#4a4e96"),
}  # cloak, dark, skin, hair (art.js)
NAME = {"Fern": "#e8895f", "Moss": "#a9aef0"}


def words_on(im, text, x, y, size, colour):
    """Text in dots: the plain 6x11 letters, each dot `size` pixels large."""
    from PIL import Image, ImageDraw, ImageFont

    f = ImageFont.load_default_imagefont()
    a = f.getbbox(text)
    m = Image.new("L", (max(1, a[2]), 11), 0)
    ImageDraw.Draw(m).text((0, 0), text, 255, font=f)
    m = m.point(lambda v: 255 if v else 0).resize((m.width * size, m.height * size), Image.Resampling.NEAREST)
    im.paste(Image.new("RGB", m.size, colour), (int(x), int(y)), m)
    return m.width


def sleeper(im, who, x, y, size):
    """The hero asleep, as on the page (art.js, pose "rest")."""
    from PIL import ImageDraw

    d = ImageDraw.Draw(im)
    cloak, dark, skin, hair = LOOK[who]
    for a, b, w, h, c in (
        (2, 9, 12, 6, cloak),
        (2, 13, 12, 2, dark),
        (4, 4, 8, 6, skin),
        (4, 3, 8, 3, hair),
        (5, 7, 2, 1, "#3a2a1c"),
        (9, 7, 2, 1, "#3a2a1c"),
    ):
        d.rectangle((x + a * size, y + b * size, x + (a + w) * size - 1, y + (b + h) * size - 1), fill=c)


def night(seed):
    from PIL import Image, ImageDraw

    im = Image.new("RGB", (W, H), SKY)
    d = ImageDraw.Draw(im)
    r = random.Random(seed)
    for _ in range(70):
        x, y = r.randrange(W // 8) * 8, r.randrange(H // 8) * 8
        d.rectangle((x, y, x + 7, y + 7), fill=r.choice(("#232849", "#2f3560", "#454c80")))
    return im


def wrap(text, n):
    L = [""]
    for w in text.split():
        L[-1:] = [f"{L[-1]} {w}".strip()] if len(L[-1]) + len(w) < n else [L[-1], w]
    return L


def scene(d, path, seed):
    """One dream: (seconds, a function that draws the frame at a time, its tones)."""
    from PIL import ImageDraw

    F = frames(path)
    F = F + F[-2:0:-1]
    bad, both = d.get("bad"), d.get("both")
    slow = 1.3 if bad else 1.1
    T, starts, end = speech(d["text"], d["who"], slow)
    tones = [(t + 0.5, s, f / 2 if bad else f, d["who"]) for t, s, f in T]
    if both:
        other = "Moss" if d["who"] == "Fern" else "Fern"
        tones += [(t + 0.5, s, f, other) for t, s, f in speech(d["text"], other, slow)[0]]
    back = night(seed)
    g = ImageDraw.Draw(back)
    long = max(5.5, end + 1.5)
    sleeper(back, d["who"], 28, 56, 7)
    x = 160
    if both:
        sleeper(back, other, 140, 56, 7)
        x = 272
    words_on(back, "Fern and Moss" if both else d["who"], x, 72, 7, PAPER if both else NAME[d["who"]])
    a = d["at"]
    words_on(back, a, W - 28 - len(a) * 36, 80, 6, DIM)
    g.rectangle((20, 202, 1059, 1241), fill=RED if bad else PAPER)
    g.rectangle((20, 1274, 1059, 1880), fill="#3a3f66")
    g.rectangle((28, 1282, 1051, 1872), fill=INK)
    size = 6 if len(wrap(d["text"], 27)) <= 8 else 5
    lines = wrap(d["text"], 27 if size == 6 else 32)
    step = 11 * size + 4

    def draw(t):
        im = back.copy()
        im.paste(F[int(t * 6) % len(F)], (28, 210))
        n = sum(s + 0.5 <= t for s in starts)
        y = 1282 + max(24, (590 - step * len(lines)) // 2)
        for l in lines:
            w = l.split()
            if n > 0:
                words_on(im, " ".join(w[:n]), 60, y, size, PAPER)
            n -= len(w)
            y += step
        return im

    return long, draw, tones


def card(big, small, seed, seconds, tune):
    back = night(seed)
    for i, h in enumerate(("Fern", "Moss")):
        sleeper(back, h, 260 + i * 300, 640, 16)
    for t, s, y, c in ((big, 9, 1010, PAPER), (small, 6, 1140, DIM)):
        words_on(back, t, (W - len(t) * 6 * s) // 2, y, s, c)

    def draw(t):
        im = back.copy()
        for i in range(3):
            if big != "Good morning!" and t > 0.4 + i * 0.4:
                words_on(im, "z", 500 + i * 34, 640 - i * 60, 6 + i, DIM)
        return im

    return seconds, draw, [(0.3 + i * 0.22, 0.2, LOW[h] * r, h) for i, (h, r) in enumerate(tune)]


def sound(tones, seconds, path):
    import numpy as np

    out = np.zeros(int(seconds * RATE) + RATE, np.float32)
    for t, s, f, who in tones:
        n = int(s * RATE)
        x = np.arange(n) / RATE
        k = (
            [(1, 1), (3, 1 / 3), (5, 1 / 5), (7, 1 / 7)] if who == "Fern" else [(1, 1), (3, -1 / 9), (5, 1 / 25)]
        )  # a soft square for Fern, a triangle for Moss
        e = np.minimum(1, x / 0.008) * np.minimum(1, (s - x) / (s * 0.6))
        a = int(t * RATE)
        out[a : a + n] += (
            sum(v * np.sin(2 * np.pi * f * m * x) for m, v in k) * e * (0.16 if who == "Fern" else 0.34)
        ).astype(np.float32)[: len(out) - a]
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((np.clip(out[: int(seconds * RATE)], -1, 1) * 32000).astype("<i2").tobytes())


def reel(job):
    from PIL import Image

    out = Path(job["out"])
    part = out.with_suffix(".part.mp4")
    D = job["dreams"]
    parts = (
        [
            card(
                "Last night",
                job["title"],
                1,
                3.0,
                [("Moss", 1), ("Fern", 1.25), ("Moss", 1.5), ("Fern", 1.75), ("Moss", 1.5), ("Moss", 1)],
            )
        ]
        + [scene(d, d["clip"], i + 2) for i, d in enumerate(D)]
        + [
            card(
                "Good morning!",
                f"{len(D)} of {job['of']} dreams",
                99,
                2.4,
                [("Moss", 1), ("Moss", 1.25), ("Fern", 1), ("Fern", 1.5)],
            )
        ]
    )
    parts = [(math.ceil(s * FPS) / FPS, d, t) for s, d, t in parts]
    total = sum(p[0] for p in parts)
    tones, at = [], 0.0
    for s, _, T in parts:
        tones += [(at + t, l, f, h) for t, l, f, h in T if t + l < s]
        at += s
    with tempfile.TemporaryDirectory() as tmp:
        sound(tones, total, f"{tmp}/v.wav")
        p = subprocess.Popen(
            [
                "nice",
                "-n",
                "10",
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-s",
                f"{W}x{H}",
                "-r",
                str(FPS),
                "-i",
                "-",
                "-i",
                f"{tmp}/v.wav",
                "-r",
                "24",
                "-c:v",
                "libx264",
                "-preset",
                "fast",
                "-crf",
                "21",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "128k",
                "-movflags",
                "+faststart",
                "-t",
                f"{total:.3f}",
                "-map_metadata",
                "-1",
                str(part),
            ],
            stdin=subprocess.PIPE,
        )
        black = Image.new("RGB", (W, H), "#000000")
        try:
            for s, draw, _ in parts:
                n = round(s * FPS)
                for i in range(n):
                    im = draw(i / FPS)
                    dark = max(0, 1 - (i + 1) / 4, 1 - (n - i) / 4)
                    p.stdin.write((Image.blend(im, black, dark) if dark else im).tobytes())
        finally:
            p.stdin.close()
            code = p.wait()
    if code:
        part.unlink(missing_ok=True)
        raise RuntimeError(f"ffmpeg ended with {code}")
    part.replace(out)
    print(json.dumps(dict(seconds=round(total, 1), dreams=len(D))))


if __name__ == "__main__":
    try:
        {"clip": clip, "reel": reel}[sys.argv[1]](json.loads(Path(sys.argv[2]).read_text()))
    except Exception as e:
        print(repr(e)[:500], file=sys.stderr)
        sys.exit(1)
