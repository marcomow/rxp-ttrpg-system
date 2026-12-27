"""TRIAL of 27 December 2026: rare at 5, 6 or 7, with everything agreed so far.

Run with: python -m rxp.rare_567   (writes results/rare567.json)
"""
import json
from statistics import mean

from .parry_experiments import fight
from .rare_experiments import plain, rare
from .rules import GIFTS_CONVERT as AGREED  # the rules this trial was made with
from .rules import KEY, type_table
from .steal_experiments import PAIRS, char, errand, many, rate, sheet

SIZES = (5, 6, 7)
HERO = "hero"  # everything on, stealing too
NAMES = ("One", "Two", "Three")


def armed(item, foe_item):
    """Every pair from both sides: A carries `item`, B `foe_item` on top."""
    return [fight(x + [item(x)], y + [foe_item(y)], HERO, HERO) for a, b in PAIRS for x, y in ((a, b), (b, a))]


def party(sheets):
    return [{"name": n, "side": "party", "policy": HERO, "chars": s} for n, s in zip(NAMES, sheets)]


def task(sheets, size, heal):
    """A lock of `size` to open, or somebody ill who needs `size` more."""
    start, op, goal = (4, ">=", 4 + size) if heal else (size, "<=", 0)
    return {"clock": "rate", "max_ticks": 5000, "settings": [{"name": "here", "scale": 10}],
            "entities": party(sheets) + [{"name": "It", "side": "it", "policy": "passive", "chars": [char("it", KEY, start, 0, 0, 1)]}],
            "goals": [{"name": "done", "conditions": [["It", "it", op, goal]]}], "end": "done"}


def adventure(trio, way):
    """The child needs 4 more of something rare, and a foe holds the pass.
    "strength": heal her first, then the foe. "strength later": the other way
    round. "medicine": the foe first; the elder then hands over the medicine,
    a whole item of 5 rare, and that heals her."""
    s = errand(*trio, mate=HERO)
    ents = {e["name"]: e for e in s["entities"]}
    ents["Child"] = {**ents["Child"], "chars": [char("life", KEY, 4, 0, 0, 1)]}
    child = {"name": "child", "conditions": [["Child", "life", ">=", 8]]}
    foe = {"name": "foe", "conditions": s["goals"][1]["conditions"]}
    first, then = (child, foe) if way == "strength" else (foe, child)
    if way == "medicine":
        ents["Elder"] = {"name": "Elder", "side": "elder", "setting": "village", "policy": "hands_over:foe/medicine",
                         "chars": [char("medicine", KEY, 5, 0, 0, 2), char("years", "social", 5, 0, 0, 1)]}
    return {**s, "entities": list(ents.values()), "end": then["name"], "goals": [first, {**then, "needs": [first["name"]]}]}


def main():
    groups = [[sheet() for _ in range(3)] for _ in range(200)]
    trios = [(g[0], g[1], sheet(14, 22)) for g in groups]
    cases = {}
    for m in SIZES:
        r = AGREED.with_(table=type_table(m))
        for n in (1, 2, 3):
            for size in (5, 10, 15):
                cases["lock", size, n, m] = ([task(g[:n], size, False) for g in groups], r)
            for size in (2, 4, 6):
                cases["illness", size, n, m] = ([task(g[:n], size, True) for g in groups], r)
        for n in (2, 4, 8):
            for back in (0, 1, 2):
                cases["fight", n, back, m] = (armed(rare(n, back), plain(n, back)), r)
        for way in ("strength", "strength later", "medicine"):
            cases["adventure", way, "", m] = ([adventure(t, way) for t in trios], r)
    res, out = many(cases, 3), {}
    for (kind, a, b, m), v in res.items():
        won = rate(v) if kind == "fight" else mean(r["end"] == "goal" for r in v)
        row = {"won": round(won, 3), "ticks": round(mean(r["ticks"] for r in v) / 10, 1)}
        if kind == "fight":
            row["never ends"] = round(mean(r["end"] != "last_side" for r in v), 3)
        else:
            row["left"] = round(mean(r["left"].get("party", 0) for r in v), 1)
        out.setdefault(kind, {}).setdefault(f"{a} / {b}", {})[m] = row
    with open("results/rare567.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    for kind, rows in out.items():
        print(kind)
        for k, v in rows.items():
            print("  ", k.ljust(20), "  |  ".join(" ".join(f"{x}" for x in v[m].values()) for m in SIZES))


if __name__ == "__main__":
    main()
