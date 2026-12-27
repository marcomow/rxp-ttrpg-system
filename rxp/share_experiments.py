"""TRIAL of 27 December 2026: every challenge is a share of the party's Resources.

Run with: python -m rxp.share_experiments   (writes results/share.json)

One adventure for three to five heroes, with one and two as edge cases: a foe who hunts them, a bed that runs out
and a child who is ill with something rare. The heroes always beat the foe
first. Then the elder heals the child with medicine, or the heroes do it
themselves with Resources of other types.
"""
import json
from statistics import mean

from .rules import GIFTS_CONVERT as AGREED  # the rules this trial was made with
from .rules import KEY, type_table
from .steal_experiments import char, many, sheet

SIZES, ILLNESS, HEROES = (5, 7, 8, 10), (0.05, 0.10, 0.15), (1, 2, 3, 4, 5)
USUAL = (3, 4, 5)
BED = 0.25  # of the party's Resources
AIM = 0.70  # four heroes, with the medicine
NAMES = ("One", "Two", "Three", "Four", "Five")


def scaled(sheet, total):
    """The same sheet with `total` Resources; level, recovery and speed stay."""
    a, b = sheet
    first = max(1, min(total - 1, round(total * a["amount"] / (a["amount"] + b["amount"]))))
    return [{**a, "amount": first}, {**b, "amount": total - first}]


def adventure(heroes, foes, foe_share, ill, medicine, who="hero"):
    """`foes` together have `foe_share` of the party's Resources, in equal parts."""
    total = sum(c["amount"] for h in heroes for c in h)
    need = max(1, round(ill * total))
    foes = [scaled(f, max(2, round(foe_share * total / len(foes)))) for f in foes]
    ents = [{"name": n, "side": "party", "setting": "village", "policy": who, "chars": h} for n, h in zip(NAMES, heroes)]
    ents += [{"name": "Child", "side": "child", "setting": "village", "policy": "passive", "chars": [char("life", KEY, 1, 0, 0, 1)]},
             {"name": "Bed", "side": "source", "setting": "inn", "policy": "positive",
              "chars": [char("rest", "physical", max(2, round(BED * total)), 0, 0, 3)]}]
    ents += [{"name": f"Foe {i}", "side": "negative", "setting": "pass", "policy": "hunter", "chars": f} for i, f in enumerate(foes)]
    if medicine:
        ents.append({"name": "Elder", "side": "elder", "setting": "village", "policy": "cures:foe/medicine/Child/life",
                     "chars": [char("medicine", KEY, need, 0, 0, 2), char("years", "social", 5, 0, 0, 1)]})
    beat = {"name": "foe", "conditions": [[f"Foe {i}", c["name"], "<=", 0] for i, f in enumerate(foes) for c in f]}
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


def against(g, n, many_foes):
    return g[5:5 + n] if many_foes else g[5:6]


def foe_shares(groups, shares, heroes=(4,), games=2):
    """How often the party wins with the medicine, for each size of foe."""
    r = AGREED.with_(table=type_table(7))
    res = many({(n, s): ([adventure(g[:n], against(g, n, True), s, 0.10, True) for g in groups], r) for n in heroes for s in shares}, games)
    return {k: round(mean(x["end"] == "goal" for x in v), 3) for k, v in res.items()}


def main(groups=200, games=2):
    groups = [[sheet() for _ in range(10)] for _ in range(groups)]
    totals = {n: [sum(c["amount"] for h in g[:n] for c in h) for g in groups] for n in HEROES}
    tried = foe_shares(groups[:100], [x / 10 for x in range(3, 13)], games=games)
    share = min(tried, key=lambda k: abs(tried[k] - AIM))[1]
    # One foe with as much as the party, or one foe per hero, sized for AIM.
    sides = {"one foe": (False, 1.0), "a foe each": (True, share)}
    cases = {}
    for who, (lots, size) in sides.items():
        for n in HEROES:
            for ill in ILLNESS if n in USUAL else (0.10,):
                for m in ("medicine", *SIZES):
                    r = AGREED.with_(table=type_table(7 if m == "medicine" else m))
                    cases[who, n, ill, m] = ([adventure(g[:n], against(g, n, lots), size, ill, m == "medicine") for g in groups], r)
    res = many(cases, games)
    rows = {k: row(v, totals[k[1]], games) for k, v in res.items()}
    out = {"foes tried": {str(k[1]): v for k, v in tried.items()}, "foes": share, "rows": {" / ".join(map(str, k)): v for k, v in rows.items()}}
    with open("results/share.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    print("foes:", share, out["foes tried"])
    for who in sides:
        for ill in ILLNESS:
            print(f"{who}, illness {ill:.0%}: won / left / ticks, medicine then x5 x7 x8 x10")
            for n in HEROES:
                if (who, n, ill, 5) in rows:
                    print("  ", n, "  |  ".join(f"{x['won']:.3f} {x['left']:.2f} {x['ticks']:.0f}" for x in (rows[who, n, ill, m] for m in ("medicine", *SIZES))))
            print("   kept without medicine, 3 to 5 heroes:", *(f"x{m} {mean(rows[who, n, ill, m]['won'] / rows[who, n, ill, 'medicine']['won'] for n in USUAL):.3f}" for m in SIZES))


if __name__ == "__main__":
    main()
