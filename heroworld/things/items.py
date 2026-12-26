"""Every thing the heroes can carry or keep, listed once. The other files say what a thing costs or gives; this one says what it is.
A name in any of their tables that is not here fails a test (test_items.py), so a misspelt item is found before a hero trips over it."""

#          kind, more than one, where it is kept at home, where it comes from, what it is for
ITEMS = {
    "berries": ("food", "berries", "larder", "gathered", "eaten as they are; feed for the hens"),
    "meal": ("food", "meals", "larder", "cooked at a fire from raw food", "the food that fills"),
    "milk": ("food", "milk", "larder", "from the cow", "warm milk by a fire gives strength back"),
    "honey": ("food", "honey", "larder", "from the bees", "bread and honey by a fire"),
    "vegetables": ("raw food", "vegetables", "larder", "picked", "cooked into meals; feed for the animals"),
    "fish": ("raw food", "fish", "larder", "caught", "cooked into meals"),
    "meat": ("raw food", "meat", "larder", "hunted", "cooked into meals; made into hides"),
    "mushrooms": ("raw food", "mushrooms", "larder", "gathered", "cooked into meals"),
    "eggs": ("raw food", "eggs", "larder", "from the hens", "cooked into meals"),
    "herbs": ("material", "herbs", "larder", "gathered", "one more meal from every cooking; the garden"),
    "wood": ("material", "wood", "woodpile", "gathered", "camps, tools, planks, the kiln's fire"),
    "reeds": ("material", "reeds", "woodpile", "cut", "rods, bows, shields, pens"),
    "planks": ("good", "planks", "woodpile", "made from wood", "buildings, tools of metal, rooms"),
    "beams": ("good", "beams", "woodpile", "squared from wood at the settlement", "the Middle Ages' buildings"),
    "stone": ("material", "stone", "stone yard", "gathered", "camps, tools, buildings, flint"),
    "clay": ("material", "clay", "stone yard", "dug", "the kiln, bricks"),
    "sand": ("material", "sand", "stone yard", "dug", "glass; grit for the hens"),
    "bricks": ("good", "bricks", "stone yard", "baked in the kiln", "cottages, the forge, the light tower"),
    "flint": ("good", "flint", "stone yard", "knapped at the settlement", "the first settlement's buildings"),
    "mud bricks": (
        "good",
        "mud bricks",
        "stone yard",
        "dried in the sun at the settlement",
        "the Ancient era's buildings",
    ),
    "pots": ("good", "pots", "stone yard", "turned from clay at the settlement", "the tablet house, the herald stone"),
    "ore": ("material", "ore", "metal rack", "mined", "metal; ironwork"),
    "ironwork": (
        "good",
        "ironwork",
        "metal rack",
        "forged at the settlement",
        "the smithy, the bell tower, the towered bridge",
    ),
    "crystals": ("material", "crystals", "metal rack", "mined", "the light tower, inventions"),
    "metal": ("good", "metal", "metal rack", "smelted in the kiln", "tools, swords, shields, the forge"),
    "glass": ("good", "glass", "metal rack", "melted in the kiln", "windows for cottages and lodges"),
    "wool": ("material", "wool", "loft", "from the sheep", "the wool blanket"),
    "hides": ("good", "hides", "loft", "made from meat at the settlement", "the first settlement's buildings"),
}
#          tools wear out and are kept one by one (craft.py), not counted in a pack
TOOLS = (
    "stone axe",
    "stone pick",
    "fishing rod",
    "bow",
    "metal axe",
    "metal pick",
    "stone sword",
    "wooden shield",
    "metal sword",
    "metal shield",
)
PLACES = (
    "larder",
    "woodpile",
    "stone yard",
    "metal rack",
    "loft",
)  # the storage at home, one place for each sort of thing
#          what is not counted but kept one by one (stores.py, Things), and where: the village has three places for such things,
#          and each cottage has a chest and its places in the rooms, named (hero, place)
RACK, SHELF, BEDDING, CHEST = "tool rack", "camp shelf", "bedding", "chest"
#          and each cottage has room for a few keepsakes: finds from the camp shelf that a hero took home, named (hero, KEEPSAKES)
KEEPSAKES, KEEP_MOST = "keepsakes", 6
KEPT_ONE = {
    RACK: "the tools, each with its wear",
    SHELF: "what was found on the way, and the trophies",
    BEDDING: "the wool blanket",
    CHEST: "a hero's pieces of furniture that have no place in the rooms yet",
}
KIT = dict(
    meal=3, berries=4, wood=2, stone=1
)  # what a hero keeps on them when the rest is put away: food for the road, and a camp

kind = lambda k: ITEMS[k][0]
kept = lambda k: ITEMS[k][2]


def many(k, n=2):
    return ITEMS[k][1] if n != 1 and k in ITEMS else k


def listed(c):
    return ", ".join(f"{n} {many(k, n)}" for k, n in c.items() if n)
