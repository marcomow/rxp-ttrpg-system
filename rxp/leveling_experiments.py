"""TRIAL of 27 December 2026: what should a step in each property cost?

Run with: python -m rxp.leveling_experiments   (needs the Rust engine, about
3 minutes, writes results/leveling.json)

A step costs base x coefficient x the value the property reaches. First, without
any price: random heroes with every mix of properties up to 5, as they are and
with one step more, in four kinds of challenge. Then heroes grow step by step at
different prices, and we count how often each property is the best next buy.
Last, heroes bred at the suggested prices: which types and how many
characteristics do well?
"""
import json
import random
import subprocess
import time
from collections import defaultdict
from statistics import mean

from .fast import BINARY

NAMES = ("fixed", "variable", "speed")
# Everybody in a row is met without rest in between.
CHALLENGES = {"one against one": dict(fights=60), "four against four": dict(team=4, fights=24),
              "five foes in a row": dict(kind="foes", share=0.4, row=5, fights=24),
              "five locks in a row": dict(kind="locks", share=1.0, row=5, fights=20)}
POOLS = [(x, r) for x in (200, 400, 800, 1600) for r in (20, 40, 80, 160)]


def ask(what, cases):
    p = subprocess.run([BINARY, what], input=json.dumps(cases).encode(), stdout=subprocess.PIPE, check=True)
    return json.loads(p.stdout)


def gains(how):
    """{(fixed, variable, speed): games won more with one step in each}."""
    rows = [x for v in ask("worth", [dict(top=5, resources=r, heroes=240, seed=1000 * r + i, **how)
                                     for r in (20, 40, 80) for i in range(12)]) for x in v]
    at = defaultdict(list)
    for x in rows:
        at[tuple(x["has"])].append([x["won"][i + 1] - x["won"][0] for i in range(3)])
    raw = {h: [mean(g) for g in zip(*v)] for h, v in at.items()}

    def smooth(h):
        near = [(1, raw[h])] + [(0.5, raw[q]) for i in range(3) for d in (-1, 1)
                                if (q := tuple(h[j] + d * (j == i) for j in range(3))) in raw]
        return [sum(w * g[i] for w, g in near) / sum(w for w, _ in near) for i in range(3)]
    return {h: smooth(h) for h in raw}, sum(x["games"] for x in rows)


def best_buys(worth, cost, slips, heroes=3000):
    """How often each property is the best buy, while heroes grow for one kind of
    challenge. `slips`: how often they buy anything instead of the best."""
    dice, best = random.Random(1), [0, 0, 0]
    for _ in range(heroes):
        table, h = dice.choice(worth), (0, 0, 1)
        while h in table and sum(h) <= 9:
            b = max(range(3), key=lambda i: table[h][i] / (cost[i] * (h[i] + 1)))
            best[b] += 1
            i = dice.randrange(3) if dice.random() < slips else b
            h = tuple(h[j] + (j == i) for j in range(3))
    return [round(n / sum(best), 2) for n in best]


def bred(special, groups, most=4, generations=15):
    cases = [dict(common=10, special=special, cost=[3, 2, 3], xp=x, resources=r, seed=i, groups=groups, most=most,
                  heroes=144, generations=generations) for i, (x, r) in enumerate(POOLS)]
    out = ask("workshop", cases)
    return out, sum(r["games"] for r in out)


def main():
    start, games, out = time.time(), 0, {}
    worth = {}
    for name, how in CHALLENGES.items():
        worth[name], n = gains(how)
        games += n
    for label, fits in (("recovery below speed", lambda f, v, s: f + v < s), ("about the same", lambda f, v, s: s <= f + v <= s + 1),
                        ("recovery well above speed", lambda f, v, s: f + v > s + 1)):
        out[f"points won by one step, {label}"] = {
            n: [round(100 * mean(g[i] for h, g in w.items() if fits(*h)), 1) for i in range(3)] for n, w in worth.items()}
    for v in (1, 2, 3):
        for s in (1, 2, 3, 4, 5, 6, 8):
            out[f"best buy at fixed 3, variable {v}, speed {s}"] = {
                f"{slips:.0%} slips": best_buys(list(worth.values()), (3, v, s), slips) for slips in (0, 0.5)}
    for special in (10, 20, 30, 40):
        res, n = bred(special, "types")
        out[f"special {special}, common 10: won by heroes with"] = {g["name"]: round(mean(r["groups"][i]["score"] for r in res), 2)
                                                                      for i, g in enumerate(res[0]["groups"])}
        games += n
    for special in (10, 20):
        res, n = bred(special, "counts", 5)
        out[f"special {special}: won by number of characteristics"] = {g["name"]: round(mean(r["groups"][i]["score"] for r in res), 2)
                                                                         for i, g in enumerate(res[0]["groups"])}
        games += n
    out["run"] = {"games": games, "seconds": round(time.time() - start)}
    with open("results/leveling.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    for k, v in out.items():
        print(k.ljust(52), v)


if __name__ == "__main__":
    main()
