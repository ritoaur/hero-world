"""The rune every made thing bears: one of 43 words, picked by the thing's own record, so the same thing always bears the same rune.
Nothing in the game depends on a rune and no rune has a meaning in the code. The heroes are told the word; what they make of it is theirs."""

import hashlib

from heroworld.things import relics

# The place on the tablet and the word. A changed list changes the runes of things that already exist: add at the end only.
RUNES = [
    (0, "SEED"),
    (5, "ANCHOR"),
    (9, "ACE"),
    (12, "BEE"),
    (19, "EGG"),
    (22, "ARC"),
    (27, "OAK"),
    (28, "FOG"),
    (30, "PEACE"),
    (31, "ECHO"),
    (32, "DEW"),
    (33, "PEAK"),
    (36, "FIELD"),
    (37, "SEAL"),
    (38, "GOLD"),
    (38, "DEATH"),
    (40, "MIND"),
    (41, "KEY"),
    (44, "HOPE"),
    (46, "BRANCH"),
    (48, "RING"),
    (50, "JOY"),
    (51, "WAVE"),
    (52, "EARTH"),
    (54, "SUN"),
    (55, "SKY"),
    (56, "LIGHT"),
    (57, "MOON"),
    (58, "STAR"),
    (59, "ISLAND"),
    (67, "WATER"),
    (68, "ROOT"),
    (73, "CROWN"),
    (75, "SPIRAL"),
    (79, "FLOWER"),
    (81, "TOWER"),
    (82, "QUEST"),
    (83, "WISDOM"),
    (85, "SILVER"),
    (87, "LOTUS"),
    (91, "MIRROR"),
    (98, "SUNSET"),
    (105, "SUNRISE"),
]
WORDS = [w for _, w in RUNES]
UNTOLD = ("room",)  # made things the tale says nothing about


def _pick(data):
    d = hashlib.sha256(b"hero-world rune:" + data).digest()
    return WORDS[int.from_bytes(d[:4], "big") % len(WORDS)]


def rune(x):
    """The rune of a thing with a record, or None. Only the part of the record that never changes is asked, so an invention keeps its rune when it is improved."""
    try:
        return _pick(bytes(relics.burst(x)[10:24]))
    except Exception:
        return None


def shard(seed, n):
    """The rune on the n-th rune shard found in this world."""
    return _pick(f"shard:{seed}:{n}".encode())


def name(x):
    """How the tale calls the thing: with "the", except for what is somebody's."""
    n = f"{x['word']} {x['form']}" if x.get("kind") == "invention" else x.get("name") or x["kind"]
    return n if "'s " in n else f"the {n}"
