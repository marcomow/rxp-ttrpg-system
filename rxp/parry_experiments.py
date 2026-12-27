"""TRIAL of 27 December 2026, second round: weakness only for what moves,
stealing at speed minus level, and blows that parry each other.

Run with: python -m rxp.parry_experiments   (writes results/parry.json)
"""
import json
from itertools import product
from statistics import mean, median

from .rules import AGREED, BASE
from .steal_experiments import (PAIRS, _rng, char, duel, errand, many, rate, robbery, share_of, sheet)

HARM = "hero:steals"
WEAK = AGREED.with_(gift_types="table", exchange_table="weak")
TICKS = ("order", "together", "parry")


def fight(a, b, pa, pb):
    """Whoever isn't done after 100 ticks won't be."""
    return {**duel(a, b, pa, pb), "max_ticks": 1000}


def both(pa, pb, pairs=PAIRS):
    return [fight(x, y, pa, pb) for a, b in pairs for x, y in ((a, b), (b, a))]


def circles(rules):
    """The most that 8 Resources become over any round trip of up to 5 trades."""
    top = 0
    for n in range(2, 6):
        for way in product(BASE, repeat=n):
            have = 8
            for a, b in zip(way, way[1:] + way[:1]):
                have = rules.round(have * rules.price(a, b))
            top = max(top, have)
    return top


def quality(rs):
    return {"score": rate(rs), "undecided": round(mean(r["winner"] is None for r in rs), 3),
            "ticks": round(median(r["ticks"] for r in rs) / 10)}


def main():
    out = {"circles": {k: circles(AGREED.with_(exchange_table=k)) for k in ("ring", "flat", "weak")},
           "cure": {b: {"flat": 8, "weak": round(8 / WEAK.gift_mult(b, "physical"))} for b in BASE}}
    trios = [(sheet(), sheet(), sheet(16, 26)) for _ in range(300)]
    res = many({"flat": ([errand(*t) for t in trios], AGREED.with_(exchange_table="flat")),
                "weak": ([errand(*t) for t in trios], WEAK)}, 6)
    out["errand"] = {k: {"won": rate(v, "party"), "ticks": round(mean(r["ticks"] for r in v) / 10, 1)} for k, v in res.items()}

    lead = [fight([{**a[0], "amount": a[0]["amount"] + 1}, a[1]], a, HARM, HARM) for a, _ in PAIRS]
    twins = [fight(a, a, HARM, HARM) for a, _ in PAIRS]
    cases = {}
    for s in TICKS:
        r = AGREED.with_(same_tick=s)
        cases["one more", s] = (lead, r)
        cases["twins", s] = (twins, r)
        cases["mixed", s] = (both(HARM, HARM), r)
        for how in ("double", "minus", "minus_1"):
            q = r.with_(steal_time=how)
            for g in (0.25, 1):
                cases[f"steal {how} greed {g}", s] = (both(f"hero:greed={g}", HARM), q)
            cases[f"steal {how} only", s] = (both("hero:harms", HARM), q)
    res = many(cases, 5)
    out["fights"] = {f"{k} / {s}": quality(v) | {"steals": share_of(v, "A", "steal")} for (k, s), v in res.items()}

    can = [a["speed"] > b["level"] for x, y in PAIRS for p, q in ((x, y), (y, x)) for a in p for b in q]
    out["can steal at all"] = round(mean(can), 3)
    heroes = [a for a, _ in PAIRS]
    res = many({"harm": ([robbery(h, HARM) for h in heroes], AGREED)} | {
        t: ([robbery(h, "hero:harms") for h in heroes], AGREED.with_(steal_time=t)) for t in ("double", "minus", "minus_1")}, 3)
    start = [sum(c["amount"] for c in h) for h in heroes for _ in range(3)]
    out["robbery"] = {t: {"gain": round(mean(r["left"]["party"] - s for r, s in zip(v, start)), 1),
                          "ticks": round(mean(r["ticks"] for r in v) / 10, 1), "done": round(mean(r["end"] == "goal" for r in v), 2)}
                      for t, v in res.items()}
    out["examples"] = PAIRS[:3]
    with open("results/parry.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    for k, v in out.items():
        print(k)
        for n, x in (v.items() if isinstance(v, dict) else enumerate(v) if isinstance(v, list) else [("", v)]):
            print("  ", n, x)


if __name__ == "__main__":
    main()
