"""TRIAL of 27 December 2026: the same adventures with heroes who play less well.

Run with: python -m rxp.skill_experiments   (needs the Rust engine)

`slips`: how often a hero takes any of their options instead of the best. In a
fight that is any characteristic, target and amount. Outside one they walk on
when they should rest, and waste part of what they give. The foes don't slip.
"""
import json
from statistics import mean

from . import fast
from .rules import GIFTS_CONVERT as AGREED  # the rules this trial was made with
from .rules import type_table
from .share_experiments import AIM, USUAL, adventure, against
from .steal_experiments import sheet

SIZES, ILLNESS, SLIPS = (5, 6, 7, 8), (0.05, 0.10), (0, 0.2, 0.4)


def won(cases, games):
    """cases: {key: ([spec, ...], rules)} -> share of adventures won."""
    flat = fast.run_many({(k, i): (s, r) for k, (specs, r) in cases.items() for i, s in enumerate(specs)}, games)
    return {k: mean(r["end"] == "goal" for i in range(len(specs)) for r in flat[k, i]) for k, (specs, _) in cases.items()}


def main(groups=200, games=5):
    groups = [[sheet() for _ in range(10)] for _ in range(groups)]
    rules = {m: AGREED.with_(table=type_table(m)) for m in SIZES}
    who = {s: f"hero:slips={s}" if s else "hero" for s in SLIPS}
    grid = [x / 20 for x in range(2, 20)]
    tried = won({(s, f): ([adventure(g[:4], against(g, 4, True), f, 0.10, True, who[s]) for g in groups], rules[7])
                 for s in SLIPS for f in grid}, 2)
    fitted = {s: min(grid, key=lambda f: abs(tried[s, f] - AIM)) for s in SLIPS}
    sides = {"easy": lambda s: (False, 1.0), "hard": lambda s: (True, fitted[0]), "fitted": lambda s: (True, fitted[s])}
    out = {"foes fitted": {str(s): f for s, f in fitted.items()}}
    for side, size in sides.items():
        cases = {}
        for s in SLIPS:
            lots, share = size(s)
            for n in USUAL:
                for ill in ILLNESS:
                    for m in ("medicine", *SIZES):
                        cases[s, n, ill, m] = ([adventure(g[:n], against(g, n, lots), share, ill, m == "medicine", who[s])
                                                for g in groups], rules[7 if m == "medicine" else m])
        res = won(cases, games)
        for s in SLIPS:
            for ill in ILLNESS:
                win = [res[s, n, ill, "medicine"] for n in USUAL]
                row = {"medicine": [round(w, 3) for w in win],
                       **{f"x{m}": round(mean(res[s, n, ill, m] for n in USUAL), 3) for m in SIZES},
                       **{f"x{m} kept": round(mean(res[s, n, ill, m] / w for n, w in zip(USUAL, win)), 3) for m in SIZES}}
                out[f"{side}, slips {s:.0%}, illness {ill:.0%}"] = row
    with open("results/skill.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    for k, v in out.items():
        print(k.ljust(34), v if "foes" in k else "  ".join(f"{a}: {b}" for a, b in v.items()))


if __name__ == "__main__":
    main()
