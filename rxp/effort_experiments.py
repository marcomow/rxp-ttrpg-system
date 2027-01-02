"""TRIAL of 27 December 2026: take, give, destroy and reveal, tested through and through.

Run with: python -m rxp.effort_experiments [part ...]   (needs the Rust engine and
numpy, a few minutes for everything, writes results/effort-<part>.json)

loops    Friends who do anything to each other at random: can anybody make
         Resources or XP out of nothing?
moving   What it costs to move Resources, for every small characteristic and type.
styles   Takers against destroyers, and teams who help each other against teams
         who don't, with the same heroes on both sides.
lives    30 scenes in a row over all kinds of scenes (see growth_experiments), for
         every XP per lost Resource with every set of prices.
practice Heroes who waste Resources in safety, only to learn from it.
away     The same, when running away takes twice as long too.
multiplied  Giving as the base time and everything else a multiple of it.
times    Revealing or giving in half the time.
rest     The same, by how much comes back for nothing between two scenes.
"""
import json
import random
import sys
import time

import numpy as np

from .engine import Game
from .growth_experiments import AGES, KINDS, case, lives, summary, total
from .rules import EFFORT, TYPES
from .survey_experiments import ask, spread

EARN = (1, 2, 3, 5, 8, 10, 12, 15, 20, 30)
PRICES = [(f, v, s) for f in (3, 6) for v in (1, 2, 4) for s in (1, 3, 5)]


def anything(game, e):
    """Any legal action at all, to a friend."""
    rng = game.rng
    mine = [c for c in e.chars.values() if c.amount > 0 and c.speed > 0]
    others = [o for o in game.here(e)]
    if not mine or not others:
        return {"do": "wait"}
    c, o = rng.choice(mine), rng.choice(others)
    act = {"with": c.name, "to": o.name, "put": rng.randint(1, c.amount)}
    x, do = rng.choice(list(o.chars.values())), rng.choice(("steal", "gift", "exchange", "perceive"))
    held = rng.choice([m for m in e.chars.values()])
    if do == "gift":
        return {**act, "do": do, "from": held.name, "into": x.name}
    if do == "exchange":
        n = rng.randint(1, 6)
        if held.amount < 1 or game.carrier(o, x, n) is None:
            return {"do": "wait"}
        return {**act, "do": do, "from": held.name, "want": x.name, "much": n}
    return {**act, "do": do, "pool": x.name}


def loops(n=4000):
    rng, wrong, moved, whole = random.Random(1), 0, 0, 0
    gone, start = [], []
    for i in range(n):
        friends = rng.randint(2, 6)
        kinds = rng.sample(TYPES, rng.randint(1, 4))
        people = []
        for k in range(friends):
            chars = [{"name": t, "type": t, "amount": rng.randint(1, 40), "level": rng.randint(0, 6), "fixed": rng.randint(0, 6),
                      "variable": rng.randint(0, 6), "speed": rng.randint(1, 8)} for t in rng.sample(kinds, rng.randint(1, len(kinds)))]
            people.append({"name": f"f{k}", "side": f"s{k}", "accepts": kinds, "chars": chars})
        g = Game({"entities": people, "max_ticks": 600}, EFFORT, i, {f"f{k}": anything for k in range(friends)})
        for e in g.world.entities.values():
            e.accepts = set(TYPES) & set(kinds)
        before = sum(e.total for e in g.world.entities.values())
        g.run()
        after = sum(e.total for e in g.world.entities.values())
        xp = sum(e.xp_total for e in g.world.entities.values())
        # Whoever spends its last Resource is out before it can learn from it.
        safe = all(e.out_at is None for e in g.world.entities.values())
        whole += safe
        wrong += xp > before - after or safe and xp != before - after or after > before
        moved += sum(g.did.values())
        gone.append(xp)
        start.append(before)
    return {"groups": n, "actions": moved, "groups where nobody went out": whole,
            "groups with more XP or Resources than there should be": wrong, "XP per Resource at the start": round(sum(gone) / sum(start), 3)}


def moving():
    """Moving `n` out of a big pile with one characteristic, in steps of `put`."""
    out, cases = {}, 0
    for m in (5, 2, 1, 0.5, 0.2):
        free, best_cost, fast_cost, fast_time = [], [], [], []
        for f in range(7):
            for v in range(9):
                for s in range(1, 9):
                    rows = []
                    for put in range(1, 41):
                        got = int(put * m + 1e-9)
                        if not got:
                            continue
                        back = np.mean([min(put, f + k) for k in range(1, v + 1)]) if v else min(put, f)
                        rows.append(((put - back) / got, -(-put // s) / got))
                        cases += 1
                    free.append(min(r[0] for r in rows) < 1e-9)
                    best_cost.append(min(rows)[0])
                    fast = min(rows, key=lambda r: (round(r[1], 6), r[0]))
                    fast_cost.append(fast[0])
                    fast_time.append(fast[1])
        out[f"x{m}"] = {"can move for free": round(np.mean(free), 2), "lost per Resource moved, slow and careful": round(np.mean(best_cost), 2),
                        "lost per Resource moved, as fast as possible": round(np.mean(fast_cost), 2),
                        "ticks per Resource moved, as fast as possible": round(np.mean(fast_time), 2)}
    out["cases"] = cases
    return out


WAYS = {"only takes": "harms", "only destroys": "steals", "does both": ""}


def styles(n=240, games=60):
    points = []
    for i, u in enumerate(spread(n, 5, 3)):
        points.append((dict(common=1, special=2, cost=[3, 2, 3], xp=0, resources=round(12 * (120 / 12) ** u[0]), team=1 + int(5 * u[1]),
                            most=1 + int(5 * u[2]), seed=i, max_ticks=2000), 3 + int(28 * u[3]), max(0, u[4] - 0.5) * 0.8))
    asks, keys = [], []
    way = lambda w, slips, more="": "hunter:follows=0" + (f",{WAYS[w]}" if WAYS[w] else "") + f",slips={slips:.2f}" + more
    for slow in (1, 1.5, 2, 3):
        for a, b in (("only takes", "only destroys"), ("does both", "only destroys"), ("does both", "only takes")):
            for c, steps, slips in points:
                keys.append((f"{a} against {b}, taking x{slow}", c))
                asks.append(dict(case=c, steps=steps, ways=[way(a, slips), way(b, slips)], games=games, times=BEFORE | {"take": slow}))
    for h in (0.25, 0.5, 1, 2, 4):
        for c, steps, slips in points:
            if c["team"] > 1:
                keys.append((f"helps each other ({h}) against doesn't", c))
                asks.append(dict(case=c, steps=steps, ways=[way("does both", slips, f",helps={h}"), way("does both", slips)], games=games))
    out = {}
    for (k, c), (won, none, ticks) in zip(keys, ask("styles", asks)):
        out.setdefault(k, []).append((won, none, ticks, c))
    res = {}
    for k, v in out.items():
        res[k] = {"wins": round(np.mean([x[0] for x in v]), 3), "nobody wins": round(np.mean([x[1] for x in v]), 3),
                  "ticks": round(np.mean([x[2] for x in v]), 1), "wins in the 5, 50, 95 % of setups": np.quantile([x[0] for x in v], [0.05, 0.5, 0.95]).round(2).tolist()}
        for name, cut in (("team", 3), ("resources", 40), ("most", 3)):
            res[k][f"{name} below / from {cut}"] = [round(float(np.mean([x[0] for x in v if (x[3][name] >= cut) == up] or [np.nan])), 2) for up in (False, True)]
    res["games"] = len(asks) * games * 2
    return res


def more(got):
    """`summary`, plus where the XP comes from."""
    out = summary(got)
    every = [t for g in got for t in g["ages"]]
    xp = max(1, sum(t["xp"] for t in every))
    # Everything a hero ever learned, the dead included.
    out["steps in a whole life"] = round(float(np.mean([sum(t["steps"] for t in g["ages"]) / g["ages"][0]["n"] for g in got])), 2)
    out["share of XP from being hit, from practice"] = [round(sum(t[k] for t in every) / xp, 3) for k in ("hit", "drill")]
    out["spread of steps (5, 25, 50, 75, 95 %)"] = np.quantile([total(g["ages"])["steps"] for g in got], [0.05, 0.25, 0.5, 0.75, 0.95]).round(2).tolist()
    return out


def lived(options, n):
    """options: {name: (earn, coefficients, extra)}, all in the same lives."""
    all_ = lives(n)
    asks = [{**case(d, 1, cost, earn), **extra} for earn, cost, extra in options.values() for d in all_]
    got = ask("career", asks)
    out = {k: more(got[j * n:(j + 1) * n]) for j, k in enumerate(options)}
    out["hero scenes"] = round(sum(t["n"] for g in got for t in g["ages"]))
    return out


def lives_(n=150):
    return lived({f"{e} XP, {c}": (e, c, {}) for e in EARN for c in PRICES}, n)


def practice(n=300):
    return lived({f"wastes {w}, {e} XP": (e, (3, 2, 3), {"practice": w}) for e in (1, 10, 15) for w in (0, 0.25, 0.5, 0.75, 0.95)}, n)


def rest(n=300):
    """The same waste, by how much comes back for nothing between two scenes."""
    return lived({f"{b} comes back, wastes {w}": (1, (3, 2, 3), {"practice": w, "refill": b})
                  for b in (0, 0.1, 0.25, 0.5, 1) for w in (0, 0.25, 0.5, 0.95)}, n)


# The times until 2 January 2027; the engine now has give 1, destroy 2, reveal 2, take 4.
BEFORE = {"give": 1, "destroy": 1, "reveal": 1, "take": 2}
TIMES = {"as agreed": {}, "reveal half, whole ticks": {"reveal": 0.5}, "reveal half, exact": {"reveal": 0.5, "micro": True},
         "give half, whole ticks": {"give": 0.5}, "give half, exact": {"give": 0.5, "micro": True},
         "both half, exact": {"give": 0.5, "reveal": 0.5, "micro": True}}


def times(n=300, games=100):
    """Revealing or giving in half the time. "Whole ticks": rounded up, so what
    takes one tick still does. "Exact": counted in micro ticks."""
    out = lived({f"{k}, {e} XP": (e, (3, 2, 3), {"times": BEFORE | t}) for e in (1, 10) for k, t in TIMES.items()}, n)
    asks, keys = [], []
    for i, u in enumerate(spread(240, 5, 4)):
        c = dict(common=1, special=2, cost=[3, 2, 3], xp=0, resources=round(12 * 10 ** u[0]), team=1 + int(5 * u[1]), most=1 + int(5 * u[2]),
                 seed=i, max_ticks=2000)
        way = f"hunter:follows=0,slips={max(0, u[4] - 0.5) * 0.8:.2f}"
        for k, t in TIMES.items():
            pairs = {"knows everything": ",sees_all=1"} if "give" not in k else {}
            if "reveal" not in k and c["team"] > 1:
                pairs.update({f"helps ({h})": f",helps={h}" for h in (0.25, 0.5, 1, 2)})
            for name, more_ in pairs.items():
                keys.append(f"{name} against doesn't, {k}")
                asks.append(dict(case=c, steps=3 + int(28 * u[3]), ways=[way + more_, way], games=games, times=BEFORE | t))
    got = {}
    for k, r in zip(keys, ask("styles", asks)):
        got.setdefault(k, []).append(r)
    for k, v in got.items():
        out[k] = {"wins": round(float(np.mean([x[0] for x in v])), 3), "ticks": round(float(np.mean([x[2] for x in v])), 1)}
    out["duels"] = len(asks) * games * 2
    return out


MULTIPLIED = {"as agreed": {}, "give half, exact": {"give": 0.5, "micro": True},
              "give 1, destroy 2, reveal 2, take 4": {"give": 1, "destroy": 2, "reveal": 2, "take": 4},
              "give 1, destroy 2, reveal 1, take 4": {"give": 1, "destroy": 2, "reveal": 1, "take": 4},
              "give 1, destroy 2, reveal 2, take 3": {"give": 1, "destroy": 2, "reveal": 2, "take": 3}}


def away(n=300):
    """Is it running away, still one tick, that makes the multiplied times safer?"""
    all_, t = lives(n), MULTIPLIED["give 1, destroy 2, reveal 2, take 4"]
    asks = [{**case(d, 1, (3, 2, 3), 10), "times": t, "away": a} for a in (10, 20) for d in all_]
    for a in asks:
        a["case"]["max_ticks"] *= 2
    got = ask("career", asks)
    return {"running away takes 1 tick": more(got[:n]), "running away takes 2 ticks": more(got[n:])}


def multiplied(n=300, games=100):
    """2 January 2027: never divide, so giving is the base and the others are
    multiplied. Where everything takes longer, the time limit is doubled too."""
    clock = lambda t: 2 if t.get("destroy") == 2 else 1
    options, all_ = [(e, k) for e in (1, 10) for k in MULTIPLIED], lives(n)
    asks = []
    for e, k in options:
        for d in all_:
            a = {**case(d, 1, (3, 2, 3), e), "times": BEFORE | MULTIPLIED[k]}
            a["case"]["max_ticks"] *= clock(MULTIPLIED[k])
            asks.append(a)
    got = ask("career", asks)
    out = {f"{k}, {e} XP": more(got[j * n:(j + 1) * n]) for j, (e, k) in enumerate(options)}
    out["hero scenes"] = round(sum(t["n"] for g in got for t in g["ages"]))
    asks, keys = [], []
    for i, u in enumerate(spread(240, 5, 4)):
        for k, t in MULTIPLIED.items():
            c = dict(common=1, special=2, cost=[3, 2, 3], xp=0, resources=round(12 * 10 ** u[0]), team=1 + int(5 * u[1]),
                     most=1 + int(5 * u[2]), seed=i, max_ticks=2000 * clock(t))
            way = f"hunter:follows=0,slips={max(0, u[4] - 0.5) * 0.8:.2f}"
            pairs = {"knows everything": (",sees_all=1", ""), "only takes against only destroys": (",harms", ",steals"),
                     "does both against only destroys": ("", ",steals")}
            if c["team"] > 1:
                pairs.update({f"helps ({h})": (f",helps={h}", "") for h in (0.25, 0.5, 1, 2)})
            for name, (a, b) in pairs.items():
                keys.append(f"{name}, {k}")
                asks.append(dict(case=c, steps=3 + int(28 * u[3]), ways=[way + a, way + b], games=games, times=BEFORE | t))
    duels = {}
    for k, r in zip(keys, ask("styles", asks)):
        duels.setdefault(k, []).append(r)
    for k, v in duels.items():
        out[k] = {"wins": round(float(np.mean([x[0] for x in v])), 3), "nobody wins": round(float(np.mean([x[1] for x in v])), 3),
                  "ticks": round(float(np.mean([x[2] for x in v])), 1)}
    out["duels"] = len(asks) * games * 2
    return out


PARTS = {"away": away, "multiplied": multiplied, "times": times, "rest": rest, "loops": loops, "moving": moving, "styles": styles, "lives": lives_, "practice": practice}


def main(parts):
    for name in parts or PARTS:
        start = time.time()
        out = PARTS[name]()
        out["seconds"] = round(time.time() - start, 1)
        with open(f"results/effort-{name}.json", "w", encoding="utf-8") as f:
            json.dump(out, f, indent=1, default=float)
        print(name, out["seconds"], "s")


if __name__ == "__main__":
    main(sys.argv[1:])
