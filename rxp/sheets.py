"""What entities are made of, per theme: names, types and how the XP is shared.

Numbers come from `build`; here is only what somebody is. An entity has as many
characteristics as its story needs.
"""
from .build import build


def c(name, type, share, **mix):
    return {"name": name, "type": type, "share": share, **({"mix": mix} if mix else {})}


# Mostly there to take hits, mostly quick, or mostly steady.
BULK = dict(amount=0.6, fixed=0.15, speed=0.15, variable=0.1)
QUICK = dict(amount=0.35, speed=0.4, fixed=0.15, variable=0.1)
STEADY = dict(amount=0.4, fixed=0.6)

HERO_XP = 500
HEROES = {
    "Knight": [c("sword", "physical", 0.5), c("shield", "physical", 0.3, **STEADY), c("oath", "psychological", 0.2)],
    "Bard": [c("songs", "social", 0.5), c("wit", "psychological", 0.25), c("dagger", "physical", 0.25, **QUICK)],
    "Scholar": [c("logic", "psychological", 0.5), c("candle magic", "supernatural", 0.3), c("purse", "economic", 0.2, **BULK)],
    "Mage": [c("spells", "supernatural", 0.6), c("ward", "supernatural", 0.2, **STEADY), c("riddles", "psychological", 0.2)],
    "Merchant": [c("coin", "economic", 0.5, **BULK), c("haggling", "social", 0.3), c("cane", "physical", 0.2)],
}

THEMES = {
    "dragon": {
        "foes": [[c("axes", "physical", 0.6), c("threats", "social", 0.4)],
                 [c("night howls", "psychological", 0.6), c("knives", "physical", 0.4)],
                 [c("clubs", "physical", 0.5), c("stolen silver", "economic", 0.5)]],
        "doubters": [[c("doubt", "psychological", 0.6), c("standing", "social", 0.4)],
                     [c("pride", "social", 0.6), c("treasury", "economic", 0.4, **BULK)]],
        "ambush": [c("bows", "physical", 0.6), c("snares", "psychological", 0.4)],
        "boss": [c("body", "physical", 0.45, **BULK), c("fire", "supernatural", 0.35, **QUICK),
                 c("dread", "psychological", 0.2)],
        "prey": ("People", "lives", "physical"), "want": ("Hunger", "hunger"),
        "own": [("kindness", "social"), ("grief", "psychological"), ("forge", "physical"),
                ("chatter", "social"), ("memories", "psychological")],
        "items": [("medallion", "supernatural"), ("son's sword", "physical"), ("silver chain", "economic"),
                  ("lullaby", "psychological"), ("war horn", "social")]},
    "plague": {
        "foes": [[c("crowbars", "physical", 0.6), c("jeers", "social", 0.4)],
                 [c("panic", "psychological", 0.6), c("torches", "physical", 0.4)],
                 [c("black market", "economic", 0.5), c("clubs", "physical", 0.5)]],
        "doubters": [[c("fear", "psychological", 0.6), c("rumours", "social", 0.4)],
                     [c("old customs", "social", 0.6), c("savings", "economic", 0.4, **BULK)]],
        "ambush": [c("teeth", "physical", 0.6), c("swarming", "psychological", 0.4)],
        "boss": [c("contagion", "physical", 0.45, **BULK), c("curse", "supernatural", 0.35, **QUICK),
                 c("despair", "psychological", 0.2)],
        "prey": ("People", "health", "physical"), "want": ("Burning out", "burning"),
        "own": [("patience", "psychological"), ("sea stories", "social"), ("faith", "supernatural"),
                ("strong hands", "physical"), ("manners", "social")],
        "items": [("bandages", "physical"), ("strong rum", "psychological"), ("blessing", "supernatural"),
                  ("bolts of cloth", "economic"), ("royal letter", "social")]},
    "heist": {
        "foes": [[c("fists", "physical", 0.6), c("threats", "social", 0.4)],
                 [c("mind games", "psychological", 0.6), c("blackjacks", "physical", 0.4)],
                 [c("bribes", "economic", 0.5), c("fists", "physical", 0.5)]],
        "doubters": [[c("nerves", "psychological", 0.6), c("excuses", "social", 0.4)],
                     [c("reputation", "social", 0.6), c("debts", "economic", 0.4, **BULK)]],
        "ambush": [c("batons", "physical", 0.6), c("alarm", "psychological", 0.4)],
        "boss": [c("greed", "economic", 0.45, **BULK), c("guards", "physical", 0.35, **QUICK),
                 c("contacts", "social", 0.2)],
        "prey": ("Savings", "money", "economic"), "want": ("Upkeep", "upkeep"),
        "own": [("steady hand", "physical"), ("stage presence", "social"), ("poker face", "psychological"),
                ("ledgers", "economic"), ("reflexes", "physical")],
        "items": [("false papers", "social"), ("perfume", "psychological"), ("stack of chips", "economic"),
                  ("master key", "physical"), ("lucky charm", "supernatural")]},
}


def hero(h):
    """h: {"name", "xp"}; an older sheet with an "amount" is scaled to it."""
    old = {"Knight": 18, "Bard": 16, "Scholar": 16, "Mage": 14, "Merchant": 18}
    xp = h.get("xp") or round(HERO_XP * h["amount"] / old[h["name"]])
    chars, spare, steps = build(HEROES[h["name"]], xp)
    return {"name": h["name"], "chars": chars, "spare": spare, "plan": HEROES[h["name"]]}, xp, steps
