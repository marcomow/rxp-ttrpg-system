"""TRIAL of 27 December 2026: 1 XP for every Resource used, plus 15 for every one not recovered?

Run with: python -m rxp.used_experiments   (needs the Rust engine and numpy,
about a minute, writes results/used.json)

The same lives as in growth_experiments, with other ways to earn XP. "Used" is
what goes into an action that can recover (harm, stealing, perceiving), so gifts
and trades don't count. "Not recovered" is what is really gone: the part of an
action that doesn't come back, and whatever others take away.
"""
import json
import time

import numpy as np

from .growth_experiments import AGES, KINDS, case, lives, summary, total
from .survey_experiments import ask

# (XP per Resource used, XP per Resource not recovered, base price of common), and
# if it matters: XP per Resource given away, and whether perceiving gives none.
OPTIONS = [(0, 1, 1), (0, 15, 1), (1, 0, 1), (1, 1, 1), (1, 5, 1), (1, 10, 1), (1, 15, 1), (1, 30, 1), (5, 15, 1),
           (1, 15, 2), (1, 15, 3), (1, 15, 5), (1, 15, 10),
           (1, 15, 1, 0, True), (1, 15, 1, 1, True), (1, 15, 1, 16, True)]


def main(n=300):
    start, out, scenes = time.time(), {}, 0
    all_ = lives(n)
    got = ask("career", [case(d, b, (3, 2, 3), e, u, *more) for u, e, b, *more in OPTIONS for d in all_])
    for j, (u, e, b, *more) in enumerate(OPTIONS):
        part = got[j * n:(j + 1) * n]
        name = f"{u} used + {e} not recovered, common {b}" + (f", {more[0]} given, none for perceiving" if more else "")
        v = out[name] = summary(part)
        v["spread of steps (5, 25, 50, 75, 95 %)"] = np.quantile([total(g["ages"])["steps"] for g in part], [0.05, 0.25, 0.5, 0.75, 0.95]).round(2).tolist()
        scenes += sum(t["n"] for g in part for t in g["ages"])
        print(name.ljust(40), [v[a]["steps"] for a in AGES], "all", v["all"]["steps"], "grew", v["all"]["grew"], v["spread of steps (5, 25, 50, 75, 95 %)"],
              "| pay/free", v["pays for acting"]["steps"], v["acts for free"]["steps"], "| free", v["all"]["free"], "died", v["all"]["died"],
              "end", v["21-30"]["fixed, variable, speed"], "alive", v["alive after 10, 20, 30 scenes"])
    for name in ("0 used + 15 not recovered, common 1", "1 used + 15 not recovered, common 1",
                 "1 used + 15 not recovered, common 1, 1 given, none for perceiving", "1 used + 15 not recovered, common 1, 16 given, none for perceiving"):
        print(name)
        for k in KINDS:
            print("  ", k.ljust(30), {a: out[name][k][a] for a in ("xp", "steps", "grew", "died")})
    out["run"] = {"scenes times heroes": round(scenes), "seconds": round(time.time() - start)}
    print(out["run"])
    with open("results/used.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
