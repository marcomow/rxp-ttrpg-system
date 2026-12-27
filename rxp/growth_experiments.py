"""TRIAL of 27 December 2026: which prices let a hero improve about once a scene?

Run with: python -m rxp.growth_experiments   (needs the Rust engine and numpy,
about a minute, writes results/growth.json)

Heroes start small, play 30 scenes in a row (one fight each), earn 1 XP for
every Resource they lose, and spend it as soon as they can afford what they
want next. Their foes are heroes who have grown just as much. The base price
(common : special = 1 : 2) and the coefficients are compared in the same
adventures, spread evenly over party size, foes, Resources, how much of them
comes back between scenes, and how well people play.
"""
import json
import time

import numpy as np

from .survey_experiments import ask, spread

BASES = (0.5, 1, 1.5, 2, 3, 5, 10)
COEFFICIENTS = [(3, 1, 3), (3, 2, 1), (3, 2, 2), (3, 2, 3), (3, 2, 4)]
SCENES = 30


def adventures(n, seed=3):
    out = []
    for i, u in enumerate(spread(n, 9, seed)):
        out.append(dict(resources=round(15 * (100 / 15) ** u[0]), team=1 + int(5 * u[1]), foes=1 + int(5 * u[2]), most=1 + int(4 * u[3]),
                        refill=(1.0, 0.75, 0.5)[int(3 * u[4])], middle=0.3 + 0.7 * u[5], steps=3 + int(10 * u[6]),
                        slips=max(0, u[7] - 0.4) / 0.6 * 0.4, knows=int(u[8] < 0.5), seed=i))
    return out


def case(d, base, cost):
    return dict(case=dict(common=10, special=20, cost=[c * base / 10 for c in cost],
                          xp=0, resources=d["resources"], team=d["team"], most=d["most"], heroes=60, seed=d["seed"], max_ticks=1000,
                          players=f"hunter:sees_all={d['knows']},slips={d['slips']:.2f}"),
                steps=d["steps"], scenes=SCENES, foes=d["foes"], size=[0.6 * d["middle"], 1.4 * d["middle"]], refill=d["refill"])


def table(careers, key):
    """Average per scene (rows are careers)."""
    return np.array([[s[key] for s in c] for c in careers])


PARTS = {"scenes 1-5": (0, 5), "6-10": (5, 10), "11-20": (10, 20), "21-30": (20, 30)}


def row(careers):
    out = {"steps per scene, " + k: round(float(table(careers, "steps")[:, a:b].mean()), 2) for k, (a, b) in PARTS.items()}
    for key in ("grew", "xp", "drained", "won", "free", "steps_free", "steps_other"):
        out[key] = round(float(table(careers, key).mean()), 2)
    out["fixed, variable, speed at the end"] = np.round(table(careers, "main")[:, -1].mean(0), 1).tolist()
    return out


def main(n=240):
    start, out = time.time(), {}
    all_ = adventures(n)
    options = [("base", b, (3, 2, 3)) for b in BASES] + [("coefficients", 1, c) for c in COEFFICIENTS]
    careers = ask("career", [case(d, b, c) for _, b, c in options for d in all_])
    for j, (what, b, c) in enumerate(options):
        out[f"{what}: common {b}, special {2 * b}, coefficients {c}"] = row(careers[j * n:(j + 1) * n])
    # At common 1, special 2: what else sets the pace?
    one = careers[BASES.index(1) * n:][:n]
    for key, cuts in (("resources", (25, 45, 70)), ("team", (2, 3, 4, 5)), ("refill", (0.6, 0.9)), ("middle", (0.5, 0.75)), ("most", (2, 3, 4)), ("slips", (0.01, 0.2))):
        group = np.digitize([d[key] for d in all_], cuts)
        for g in range(len(cuts) + 1):
            here = [i for i in range(n) if group[i] == g]
            name = f"{key} " + (f"below {cuts[0]}" if g == 0 else f"from {cuts[g - 1]}")
            out[name] = row([one[i] for i in here])
    games = sum(60 // d["team"] for d in all_) * SCENES * len(options)
    out["run"] = {"games": games, "seconds": round(time.time() - start)}
    with open("results/growth.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    for k, v in out.items():
        print(k.ljust(62), list(v.values()))


if __name__ == "__main__":
    main()
