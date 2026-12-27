"""TRIAL of 27 December 2026: every challenge is a share of the party's Resources.

Run with: python -m rxp.share_experiments   (writes results/share.json)

One adventure for one to four heroes: a foe who hunts them, a bed that runs out
and a child who is ill with something rare. The heroes always beat the foe
first. Then the elder heals the child with medicine, or the heroes do it
themselves with ordinary Resources.
"""
import json
from statistics import mean

from .rules import AGREED, KEY, type_table
from .steal_experiments import char, many, sheet

SIZES, ILLNESS, HEROES = (5, 7, 8, 10), (0.05, 0.10, 0.15), (1, 2, 3, 4)
BED = 0.25  # of the party's Resources
AIM = 0.70  # two heroes, with the medicine
NAMES = ("One", "Two", "Three", "Four")


def scaled(sheet, total):
    """The same sheet with `total` Resources; level, recovery and speed stay."""
    a, b = sheet
    first = max(1, min(total - 1, round(total * a["amount"] / (a["amount"] + b["amount"]))))
    return [{**a, "amount": first}, {**b, "amount": total - first}]


def adventure(heroes, foe, foe_share, ill, medicine):
    total = sum(c["amount"] for h in heroes for c in h)
    need, foe = max(1, round(ill * total)), scaled(foe, max(2, round(foe_share * total)))
    ents = [{"name": n, "side": "party", "setting": "village", "policy": "hero", "chars": h} for n, h in zip(NAMES, heroes)]
    ents += [{"name": "Child", "side": "child", "setting": "village", "policy": "passive", "chars": [char("life", KEY, 1, 0, 0, 1)]},
             {"name": "Foe", "side": "negative", "setting": "pass", "policy": "hunter", "chars": foe},
             {"name": "Bed", "side": "source", "setting": "inn", "policy": "positive",
              "chars": [char("rest", "physical", max(2, round(BED * total)), 0, 0, 3)]}]
    if medicine:
        ents.append({"name": "Elder", "side": "elder", "setting": "village", "policy": "cures:foe/medicine/Child/life",
                     "chars": [char("medicine", KEY, need, 0, 0, 2), char("years", "social", 5, 0, 0, 1)]})
    beat = {"name": "foe", "conditions": [["Foe", c["name"], "<=", 0] for c in foe]}
    heal = {"name": "child", "conditions": [["Child", "life", ">=", 1 + need]]}
    return {"clock": "rate", "max_ticks": 5000,
            "settings": [{"name": "village", "scale": 10, "links": {"pass": 20, "inn": 10}},
                         {"name": "inn", "scale": 10, "links": {"village": 10}},
                         {"name": "pass", "scale": 10, "links": {"village": 20}}],
            "entities": ents, "goals": [beat, {**heal, "needs": ["foe"]}], "end": "child"}


def row(v, totals, games):
    left = [r["left"].get("party", 0) / totals[i // games] for i, r in enumerate(v)]
    return {"won": round(mean(r["end"] == "goal" for r in v), 3), "left": round(mean(left), 3),
            "ticks": round(mean(r["ticks"] for r in v) / 10, 1)}


def foe_shares(groups, shares, heroes=(2,), games=2):
    """How often the party wins with the medicine, for each size of foe."""
    r = AGREED.with_(table=type_table(7))
    res = many({(n, s): ([adventure(g[:n], g[4], s, 0.10, True) for g in groups], r) for n in heroes for s in shares}, games)
    return {k: round(mean(x["end"] == "goal" for x in v), 3) for k, v in res.items()}


def main(groups=300, games=2):
    groups = [[sheet() for _ in range(5)] for _ in range(groups)]
    totals = {n: [sum(c["amount"] for h in g[:n] for c in h) for g in groups] for n in HEROES}
    tried = foe_shares(groups, [x / 20 for x in range(8, 41, 2)], games=games)
    foe = min(tried, key=lambda k: abs(tried[k] - AIM))[1]
    cases = {}
    for n in HEROES:
        for ill in ILLNESS:
            cases[n, ill, "medicine", 7] = ([adventure(g[:n], g[4], foe, ill, True) for g in groups], AGREED.with_(table=type_table(7)))
            for m in SIZES:
                r = AGREED.with_(table=type_table(m))
                cases[n, ill, "strength", m] = ([adventure(g[:n], g[4], foe, ill, False) for g in groups], r)
    res = many(cases, games)
    out = {"foe tried": {str(k[1]): v for k, v in tried.items()}, "foe": foe, "rows": {}}
    for (n, ill, way, m), v in res.items():
        out["rows"][f"{n} heroes, illness {ill:.0%}, {way}" + (f" x{m}" if way == "strength" else "")] = row(v, totals[n], games)
    with open("results/share.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    print("foe:", foe, out["foe tried"])
    for ill in ILLNESS:
        print(f"illness {ill:.0%}: won / left, medicine then x5 x7 x8 x10")
        for n in HEROES:
            cells = [res[n, ill, "medicine", 7]] + [res[n, ill, "strength", m] for m in SIZES]
            print("  ", n, "  |  ".join(f"{x['won']:.3f} {x['left']:.2f} {x['ticks']:.0f}" for x in (row(v, totals[n], games) for v in cells)))


if __name__ == "__main__":
    main()
