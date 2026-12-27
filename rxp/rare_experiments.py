"""TRIAL of 27 December 2026: how strong should the rare type be?

Rare acts on rare at the multiplier, everything else acts on rare at one over
it, and rare acts on everything else one to one. Run with: python -m rxp.rare_experiments   (writes results/rare.json)
"""
import json
from statistics import mean

from .parry_experiments import fight
from .rules import GIFTS_CONVERT as AGREED  # the rules this trial was made with
from .rules import KEY, TYPES, type_table
from .steal_experiments import PAIRS, char, errand, many, rate, sheet

HARM = "hero:steals"
SIZES = (5, 6, 7, 8, 10)
TIMES = {m: AGREED.with_(table=type_table(m, 1)) for m in SIZES}


def armed(item, foe_item):
    """Every pair from both sides: A carries `item`, B `foe_item` on top."""
    return [fight(x + [item(x)], y + [foe_item(y)], HARM, HARM) for a, b in PAIRS for x, y in ((a, b), (b, a))]


def plain(n, back=0):
    return lambda s: char("item", s[0]["type"], n, back, 0, 2)


def rare(n, back=0):
    return lambda s: char("item", KEY, n, back, 0, 2)


def cure(trio, medicine=False):
    """The child needs 4 more of something rare. Two heroes and a bed; the foe
    stays at the pass. With the medicine, hero One holds 4 rare."""
    s = errand(*trio)
    ents = {e["name"]: e for e in s["entities"]}
    ents["Child"] = {**ents["Child"], "chars": [char("life", KEY, 4, 0, 0, 1)]}
    if medicine:
        ents["One"] = {**ents["One"], "chars": ents["One"]["chars"] + [char("medicine", KEY, 5, 0, 0, 2)]}
    return {**s, "entities": list(ents.values()), "end": "child",
            "goals": [{"name": "child", "conditions": [["Child", "life", ">=", 8]]}]}


def lock(hero, key=False):
    chars = hero + ([char("key", KEY, 5, 0, 0, 2)] if key else [])
    return {"clock": "rate", "max_ticks": 5000, "settings": [{"name": "here", "scale": 10}],
            "entities": [{"name": "One", "side": "party", "policy": HARM, "chars": chars},
                         {"name": "Lock", "side": "lock", "policy": "passive", "chars": [char("ward", KEY, 10, 0, 0, 1)]}],
            "goals": [{"name": "open", "conditions": [["Lock", "ward", "<=", 0]]}], "end": "open"}


def main():
    out = {}
    trios = [(sheet(), sheet(), sheet(16, 26)) for _ in range(200)]
    heroes = [a for a, _ in PAIRS]
    cases = {}
    for m, r in TIMES.items():
        cases["weapon, runs out", m] = (armed(rare(4), plain(4)), r)
        cases["weapon, recovers", m] = (armed(rare(4, 2), plain(4, 2)), r)
        # The same item where rare also acts on everything else at one over it.
        apart = AGREED.with_(table=type_table(m, 1 / m))
        cases["weapon, recovers, weak both ways", m] = (armed(rare(4, 2), plain(4, 2)), apart)
        cases["weapon, runs out, weak both ways", m] = (armed(rare(4), plain(4)), apart)
        cases["cure without", m] = ([cure(t) for t in trios], r)
        cases["cure with", m] = ([cure(t, True) for t in trios], r)
        cases["lock without", m] = ([lock(h) for h in heroes], r)
        cases["lock with", m] = ([lock(h, True) for h in heroes], r)
    # Why it wins: the same table, but rare can be hit like anything else.
    soft = type_table(5, 1)
    soft |= {(t, KEY): 1 for t in TYPES}
    cases["weapon, recovers, no armour", 5] = (armed(rare(4, 2), plain(4, 2)), AGREED.with_(table=soft))
    res = many(cases, 3)
    for (k, m), v in res.items():
        side = "A" if "weapon" in k else "party"
        out.setdefault(k, {})[m] = {"score": rate(v, side) if side == "A" else round(mean(r["end"] == "goal" for r in v), 3), "unfinished": round(mean(r["end"] == "time" or r["end"] == "stalemate" for r in v), 3),
                                    "ticks": round(mean(r["ticks"] for r in v) / 10, 1),
                                    "left": round(mean(r["left"].get(side, 0) for r in v), 1),
                                    "lost": round(mean(sum(x for n, x in r["lost"].items() if n in ("One", "Two")) for r in v), 1)}
    out["party holds"] = round(mean(sum(c["amount"] for h in t[:2] for c in h) for t in trios), 1)
    out["hero holds"] = round(mean(sum(c["amount"] for c in h) for h in heroes), 1)
    with open("results/rare.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    for k, v in out.items():
        print(k)
        for n, x in v.items() if isinstance(v, dict) else [("", v)]:
            print("  ", n, x)


if __name__ == "__main__":
    main()
