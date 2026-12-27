"""TRIAL of 27 December 2026: a rare illness as something to beat.

Run with: python -m rxp.illness_experiments   (10 seconds, writes results/illness.json)

A gift now keeps its type, so heroes without the medicine can't fill up a rare
characteristic any more. Here the illness is rare and has to go down to 0. The
size, the foes and the bed are those of `share_experiments`. Is five times
still a fair multiplier? Shares are of the games won with the medicine.
"""
import json
from statistics import mean

from .batch import run_many
from .rules import AGREED, GIFTS_CONVERT, KEY, type_table
from .share_experiments import USUAL, adventure, against
from .steal_experiments import char, sheet

SIZES, FIGHTS = (5, 7, 8), {"easy": (False, 1.0), "hard": (True, 0.65)}


def to_beat(spec, heroes, ill):
    """The same adventure, with the illness itself in place of the child."""
    need = max(1, round(ill * sum(c["amount"] for h in heroes for c in h)))
    for e in spec["entities"]:
        if e["name"] == "Child":
            e.update(name="Illness", chars=[char("fever", KEY, need, 0, 0, 1)])
    spec["goals"][1]["conditions"] = [["Illness", "fever", "<=", 0]]
    return spec


def main(groups=200, games=5):
    groups, cases = [[sheet() for _ in range(10)] for _ in range(groups)], {}
    for fight, (lots, share) in FIGHTS.items():
        for n in USUAL:
            for ill in (0.05, 0.10):
                for i, g in enumerate(groups):
                    make = lambda medicine: adventure(g[:n], against(g, n, lots), share, ill, medicine)
                    cases[fight, ill, n, "medicine", i] = make(True), AGREED
                    for m in SIZES:
                        t = type_table(m)
                        cases[fight, ill, n, f"gift x{m}", i] = make(False), GIFTS_CONVERT.with_(table=t)
                        cases[fight, ill, n, f"beat x{m}", i] = to_beat(make(False), g[:n], ill), AGREED.with_(table=t)
    res = run_many(cases, games)
    won = lambda *k: mean(r["end"] == "goal" for i in range(len(groups)) for r in res[(*k, i)])
    out = {f"{fight}, illness {ill:.0%}": {
        f"{how} x{m}": round(mean(won(fight, ill, n, f"{how} x{m}") / won(fight, ill, n, "medicine") for n in USUAL), 2)
        for how in ("gift", "beat") for m in SIZES} for fight in FIGHTS for ill in (0.05, 0.10)}
    with open("results/illness.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    for k, v in out.items():
        print(k.ljust(18), "  ".join(f"{a}: {b}" for a, b in v.items()))


if __name__ == "__main__":
    main()
