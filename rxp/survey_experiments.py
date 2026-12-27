"""TRIAL of 27 December 2026: everything about growing heroes varied at once.

Run with: python -m rxp.survey_experiments   (needs the Rust engine and numpy,
about 20 minutes, writes results/survey.json)

Instead of a few hand-picked fights, 16 numbers are spread evenly over their
whole range, all together: every price, the starting XP, what a Resource costs,
and what kind of adventure the heroes live through. For every setup heroes are
bred who are good at that life. The foes grow or shrink until about half the
waves are got past, so no setup is simply too easy or too hard. What the good
heroes buy shows what the prices do, and which numbers matter at all.

Then a few prices are compared side by side, in the same fresh adventures.
"""
import json
import subprocess
import sys
import time

import numpy as np

from .fast import BINARY

# (lowest, highest) on a logarithmic scale. Fixed recovery costs 3: only the
# ratios between prices matter, a common characteristic's base is 10.
WIDE = {"variable": (0.5, 6), "speed": (0.75, 12), "special": (1, 6), "opening": (0.5, 8), "xp": (150, 5000),
        "resource": (0.5, 30), "clock": (20, 400)}
NAMES = ["variable", "speed", "special", "opening", "xp", "resource", "team", "foes", "waves", "_", "still", "rivals", "knows",
         "slips", "most", "clock"]
PRICES = [(v, s) for v in (1, 2, 3) for s in (1, 2, 3, 4, 6)]


def ask(what, cases, chunk=200):
    out = []
    for i in range(0, len(cases), chunk):
        p = subprocess.run([BINARY, what], input=json.dumps(cases[i:i + chunk]).encode(), stdout=subprocess.PIPE, check=True)
        out += json.loads(p.stdout)
    return out


def spread(n, dimensions, seed):
    """Points that fill the space evenly (the additive recurrence R_d)."""
    x = 2.0
    for _ in range(50):
        x = (1 + x) ** (1 / (dimensions + 1))
    return (0.5 + seed * 0.37 + np.arange(1, n + 1)[:, None] * (1 / x) ** np.arange(1, dimensions + 1)) % 1


def setups(n, seed):
    out = []
    for row in spread(n, len(NAMES), seed):
        u = dict(zip(NAMES, row))
        d = {k: a * (b / a) ** u[k] for k, (a, b) in WIDE.items()}
        d.update(team=1 + int(5 * u["team"]), foes=1 + int(5 * u["foes"]), waves=1 + int(8 * u["waves"]), most=1 + int(5 * u["most"]),
                 still=min(1, max(0, (u["still"] - 0.4) / 0.45)), rivals=bool(u["rivals"] < 0.5), knows=bool(u["knows"] < 0.5),
                 slips=max(0, (u["slips"] - 0.4) / 0.6 * 0.4))
        out.append(d)
    return out


def life(d, seed):
    return dict(case=dict(common=10, special=round(10 * d["special"]), cost=[d.get("fixed", 3), d["variable"], d["speed"]], open=d["opening"],
                          xp=int(d["xp"]), resources=0, buy=d["resource"], team=d["team"], most=d["most"], heroes=60, fights=6,
                          generations=14, seed=seed, max_ticks=10 * round(d["clock"]),
                          players=f"hunter:sees_all={int(d['knows'])},slips={d['slips']:.2f}"),
                foes=d["foes"], waves=d["waves"], share=2 * d["team"] / (d["foes"] * d["waves"] ** 0.5), still=d["still"], rivals=d["rivals"])


def spent(hero):
    """Share of a full action the hero's main characteristic really loses."""
    acts = [c for c in hero if c[2][2] > 0]
    f, v, s = max(acts, key=lambda c: c[1])[2]
    return 1 - np.mean([min(s, f + k) for k in (range(1, v + 1) if v else [0])]) / s


def outcomes(lives):
    out = {k: np.array([r["shape"][k] for r in lives]) for k in ("open", "fixed", "variable", "speed", "bought", "chars", "common", "resources")}
    for i, k in enumerate(("fixed reached", "variable reached", "speed reached")):
        out[k] = np.array([r["shape"]["main"][i] for r in lives])
    out["spent"] = np.array([spent(r["best"]) for r in lives])
    out["free"] = (out["spent"] < 0.05) * 1.0
    out["late"] = np.array([r["late"] for r in lives])
    out["variety"] = np.array([sum(r["differ"][1:]) / 4 for r in lives])
    return out


def matters(x, y, bins=8):
    """Share of the differences in y that each number explains on its own."""
    out = []
    for col in x.T:
        values = np.unique(col)
        b = np.searchsorted(values if len(values) <= bins else np.quantile(col, np.linspace(0, 1, bins + 1)[1:-1]), col)
        parts = [y[b == q] for q in np.unique(b)]
        within = sum(((p - p.mean()) ** 2).sum() for p in parts) / (len(y) - len(parts))
        out.append(max(0, 1 - within / y.var(ddof=1)))
    return out


def laws(designs, lives):
    keep = np.array([0.2 < r["all"] < 0.8 for r in lives])
    names = [n for n in NAMES if n != "_"]
    x = np.array([[np.log(d[n]) if n in WIDE else float(d[n]) for n in names] for d in designs])[keep]
    o = {k: v[keep] for k, v in outcomes(lives).items()}
    line = np.column_stack([np.ones(len(x)), x])
    out = {"setups": len(lives), "used": int(keep.sum()), "average": {k: round(float(v.mean()), 3) for k, v in o.items()}}
    out["share explained by"] = {k: dict(zip(names, np.round(matters(x, v), 2).tolist())) for k, v in o.items()}
    out["exponents"] = {k: dict(zip(names, np.linalg.lstsq(line, np.log(o[k] + (0 if k == "resources" else 0.3)), rcond=None)[0][1:].round(2).tolist()))
                        for k in ("fixed reached", "variable reached", "speed reached", "resources")}
    return out


def side_by_side(change, options, n=80, seed=7):
    """The same fresh adventures again for every option."""
    base = setups(n, seed)
    cases = [life({**d, "variable": 2, "speed": 3, "special": 2, "opening": 1, "slips": 0.1, **change(o)}, 10 ** 7 + i)
             for o in options for i, d in enumerate(base)]
    lives, out = ask("live", cases), {}
    for j, o in enumerate(options):
        got = outcomes(lives[j * n:(j + 1) * n])
        out[str(o)] = {k: round(float(v.mean()), 3) for k, v in got.items()}
    return out, sum(r["games"] for r in lives)


# Fixed recovery dearer, to see whether that stops heroes from acting for free.
DEARER = [(f, v, s) for f in (6, 9) for v in (2, 4) for s in (1, 2, 3)]


def main(n=3200):
    start, out = time.time(), {}
    part = sys.argv[1] if len(sys.argv) > 1 else ""
    games = 0
    if part in ("", "all"):
        designs = setups(n, 1)
        lives = ask("live", [life(d, 10 ** 6 + i) for i, d in enumerate(designs)])
        out["laws"], games = laws(designs, lives), sum(r["games"] for r in lives)
    if part in ("", "prices"):
        out["prices (variable, speed)"], g = side_by_side(lambda o: {"variable": o[0], "speed": o[1]}, PRICES)
        games += g
    if part in ("", "fixed"):
        out["prices (fixed, variable, speed)"], g = side_by_side(lambda o: dict(zip(("fixed", "variable", "speed"), o)), DEARER)
        games += g
    if part in ("", "types"):
        out["price of special"], g = side_by_side(lambda o: {"special": o}, [1, 1.5, 2, 2.5, 3, 4, 6])
        games += g
    if part in ("", "resources"):
        out["XP per Resource"], g = side_by_side(lambda o: {"resource": o, "xp": 1000}, [1, 2, 3, 5, 10, 20])
        games += g
    out["run"] = {"games": games, "seconds": round(time.time() - start)}
    with open(f"results/survey{'-' * bool(part) + part}.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    for k, v in out.items():
        print(k)
        for a, b in v.items():
            print("  ", str(a).ljust(18), b)


if __name__ == "__main__":
    main()
