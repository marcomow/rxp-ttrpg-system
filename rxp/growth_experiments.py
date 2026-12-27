"""TRIAL of 27 December 2026: which prices let a hero improve about once a scene?

Run with: python -m rxp.growth_experiments   (needs the Rust engine and numpy,
a minute or two, writes results/growth.json)

Heroes start small and live through 30 scenes. The scenes aren't picked by hand:
whatever a hero can do (wear down, take, give, find out, nothing of the kind) is
crossed with whatever the others can do (hit, nothing, give), which makes 15
kinds, and the mixes of these are spread over everything from one kind only to
all alike. (A trade belongs to "nothing": it costs and teaches nothing.) They earn 1 XP for every Resource they lose (a gift earns nothing) and
spend it as soon as they can afford what they want next. They run when a fight
looks lost; whoever ends at 0 is dead for good, and the rest of the party goes on. Prices are compared
in the same lives, spread evenly over the mix of scenes, danger, party size,
foes, Resources, how much comes back between scenes, and how well people play.
"""
import json
import time

import numpy as np

from .survey_experiments import ask, spread

# XP for every Resource lost, at common 1 and special 2. Ten times the XP is the
# same as a tenth of the prices.
EARN = (0.1, 0.5, 1, 2, 4, 6, 8, 10, 15, 20)
USUAL = 10
COEFFICIENTS = [(f, v, s) for f in (3, 6, 9) for v in (2, 4) for s in (1, 2, 3)]
SCENES = 30
DOES, THEY = ("wear down", "take", "give", "find out", "nothing"), ("hit", "do nothing", "give")
KINDS = [f"{d}, others {t}" for d in DOES for t in THEY]
AGES = {"scenes 1-5": (0, 5), "6-10": (5, 10), "11-20": (10, 20), "21-30": (20, 30)}


def lives(n, seed=5):
    out = []
    for i, u in enumerate(spread(n, 8 + len(KINDS), seed)):
        # From nearly one kind only to all kinds alike.
        mix = (-np.log(1 - u[8:] * 0.999)) ** (0.5 + 5 * ((i * 0.618) % 1))
        out.append(dict(resources=round(15 * (100 / 15) ** u[0]), team=1 + int(5 * u[1]), foes=1 + int(5 * u[2]), most=1 + int(4 * u[3]),
                        refill=0.25 + 0.75 * u[4], danger=0.1 + 0.8 * u[5], steps=3 + int(10 * u[6]),
                        slips=max(0, u[7] - 0.4) / 0.6 * 0.4, mix=(mix / mix.sum()).tolist(), seed=i))
    return out


def case(d, base, cost, earn=1, uses=0, gifts=0, blind=False):
    return dict(case=dict(common=10, special=20, cost=[c * base / 10 for c in cost], xp=0, resources=d["resources"], team=d["team"],
                          most=d["most"], heroes=120, seed=d["seed"], max_ticks=1000, players=f"hero:slips={d['slips']:.2f}"),
                steps=d["steps"], scenes=SCENES, foes=d["foes"], mix=d["mix"], size=[0.5 * d["danger"], 1.5 * d["danger"]], refill=d["refill"], earn=earn, uses=uses, gifts=gifts, blind=blind)


def total(tallies):
    """Averages per hero and scene over a list of tallies."""
    n = max(1, sum(t["n"] for t in tallies))
    out = {k: round(sum(t[k] for t in tallies) / n, 3) for k in ("steps", "grew", "xp", "done", "died", "free", "ticks")}
    out["fixed, variable, speed"] = [round(sum(t["main"][i] for t in tallies) / n, 1) for i in range(3)]
    return out


def summary(got):
    out = {k: total([t for g in got for t in g["ages"][a:b]]) for k, (a, b) in AGES.items()}
    out["all"] = total([t for g in got for t in g["ages"]])
    # Averaged over lives, so that long and short ones count the same.
    out["alive after 10, 20, 30 scenes"] = [round(float(np.mean([(g["ages"][a - 1]["n"] - g["ages"][a - 1]["died"]) / g["ages"][0]["n"] for g in got])), 2)
                                            for a in (10, 20, 30)]
    for i, k in enumerate(KINDS):
        out[k] = total([t for g in got for t in g["kinds"][i]])
    for i, k in enumerate(("pays for acting", "acts for free")):
        out[k] = total([kind[i] for g in got for kind in g["kinds"]])
    return out


def main(n=300):
    start, out = time.time(), {}
    all_ = lives(n)
    options = [(e, (3, 2, 3)) for e in EARN] + [(USUAL, c) for c in COEFFICIENTS if c != (3, 2, 3)]
    got = ask("career", [case(d, 1 / min(1, e), c, max(1, e)) for e, c in options for d in all_])
    for j, (e, c) in enumerate(options):
        out[f"{e} XP per Resource, coefficients {c}"] = summary(got[j * n:(j + 1) * n])
        # How far apart the lives are: steps per scene in the slowest and fastest.
        pace = [total(g["ages"])["steps"] for g in got[j * n:(j + 1) * n]]
        out[f"{e} XP per Resource, coefficients {c}"]["spread of steps (5, 25, 50, 75, 95 %)"] = np.quantile(pace, [0.05, 0.25, 0.5, 0.75, 0.95]).round(2).tolist()
    # What else sets the pace?
    one = got[EARN.index(USUAL) * n:][:n]
    keys = {"resources": (25, 45, 70), "danger": (0.3, 0.5, 0.7), "team": (2, 3, 4, 5), "refill": (0.5, 0.75), "slips": (0.01, 0.2), "most": (2, 3, 4)}
    values = {k: [d[k] for d in all_] for k in keys}
    for i, k in enumerate(THEY):
        keys[f"share of scenes where others {k}"] = (0.2, 0.4, 0.6)
        values[f"share of scenes where others {k}"] = [sum(d["mix"][i::3]) for d in all_]
    for key, cuts in keys.items():
        group = np.digitize(values[key], cuts)
        for g in range(len(cuts) + 1):
            out[f"{key} " + (f"below {cuts[0]}" if g == 0 else f"from {cuts[g - 1]}")] = summary([one[i] for i in range(n) if group[i] == g])
    scenes = sum(t["n"] for j in range(len(options)) for g in got[j * n:(j + 1) * n] for t in g["ages"])
    out["run"] = {"scenes times heroes": round(scenes), "seconds": round(time.time() - start)}
    with open("results/growth.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    for k, v in out.items():
        if k == "run":
            print(v)
            continue
        print(k.ljust(48), [v[a]["steps"] for a in AGES], "all", v["all"]["steps"], v.get("spread of steps (5, 25, 50, 75, 95 %)", ""), "died", v["all"]["died"],
              "free", v["all"]["free"], "| pay/free: steps", v["pays for acting"]["steps"], v["acts for free"]["steps"], "died", v["pays for acting"]["died"],
              v["acts for free"]["died"], "end", v["21-30"]["fixed, variable, speed"], "alive", v["alive after 10, 20, 30 scenes"])
    for k in KINDS:
        print(k.ljust(30), out[f"{USUAL} XP per Resource, coefficients (3, 2, 3)"][k])


if __name__ == "__main__":
    main()
