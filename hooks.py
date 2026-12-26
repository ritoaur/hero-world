"""What the heroes' activities mean outside the game. Every one is empty for now: fill in the ones you want, then
    systemctl --user restart hero-world

Each function is called after the heroes did that thing, one call at a time, on a thread of its own: a slow one (a web search,
say) never holds up the game, and an error only goes to the log. `event` is a dict:

    activity  explore, gather, hunt, fish, cook, camp, sleep, read, lookup, mine, dig, cut, pick, make, build, invent, improve, buy, sell, learn, tend, tidy, trail   who  Fern or Moss
    what      berries, wood, deer, fish ...; the note for explore       amount  how many (0 = came back with nothing)
    place     "Barleydown windmill"      area  "Barleydown"             biome   meadow, forest, autumn, marsh, snow, coast, desert
    time      seconds since 1970

Return a short text and it is shown on the page as a discovery and kept in discoveries.jsonl; return None for nothing.
The model playing the heroes never sees that text, so what comes from the web cannot steer them.

    def hunt(event):
        title, link = my_arxiv_search(event["what"])
        return f"{title} {link}"
"""


def explore(event):
    return None


def gather(event):
    return None


def hunt(event):
    return None


def fish(event):
    return None


def cook(event):
    return None


def camp(event):
    return None


def sleep(event):
    return None


def read(event):
    return None  # what: the title ("a sealed book" when private); amount: pieces read


def lookup(event):
    return None  # what: the question put to the camp's computer ("a sealed question" when private)


def mine(event):
    return None  # ore, crystals


def dig(event):
    return None  # clay, sand


def cut(event):
    return None  # reeds


def pick(event):
    return None  # vegetables from the garden


def make(event):
    return None  # what: planks, bricks, "stone axe" ...


def invent(event):
    return None  # what: "Thorn bench" ...


def improve(event):
    return None  # what: "Thorn bench"; amount: which version it is now


def buy(event):
    return None  # what: "straw hat" ...


def sell(event):
    return None  # what: "fish, mushrooms"; amount: coins


def learn(event):
    return None  # what: "hens: Grit"; amount: 1 when it was understood


def tend(event):
    return None  # what: hens, bees, goats, sheep; amount: eggs, honey, milk or wool


def tidy(event):
    return None  # what: litter, camp, sorting; amount: pieces


def trail(event):
    return None  # what: the name of the new area that was opened


def discover(event):
    return None  # what: the old skill they have mastered


def era(event):
    return None  # what: the age that has ended


def mend(event):
    return None  # what: tools; amount: how many


def tune(event):
    return None  # played by a fire


def build(event):
    return None  # what: kiln, shelter, bridge ...
