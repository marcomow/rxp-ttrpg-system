"""Do the findings survive when everything is switched on at once?

Alone: each trial on the agreed rules only. Together: the gift rule, goals,
stances, packs, and speed and recovery as rates on one clock.
Run with: python -m rxp.together_experiments
"""
import json
from statistics import mean

from .batch import run_many, summary
from .campaign import GRID, build, threat_for
from .campaign_experiments import drafts
from .experiments import one
from .goal_experiments import army
from .pack_experiments import GOBLIN, HERO, pack
from .rates import rates
from .rules import AS_WRITTEN

ALL = AS_WRITTEN.with_(clock="rate", recover_per_tick=True)


def farmers(n):
    out, cases = {}, {}
    for size in (90, 150):
        for k in (0, 3, 5, 10, 20, 50):
            for who in ("won_over", "shy"):
                s = army(k, "persuasion", size, True)
                for e in s["entities"]:
                    if e["name"] == "Farmer":
                        e["policy"] = f"{who}:{k}"
                    if e["name"] == "Shepherd":
                        e["policy"], e["goals"] = "keeper", [["Herd", "sheep", ">=", 1]]
                cases[size, who, k, "alone"] = (s, AS_WRITTEN)
                cases[size, who, k, "together"] = (rates(s), ALL)
    for (size, who, k, w), r in run_many(cases, n, size=10).items():
        out.setdefault(f"dragon {size}, {'brave' if who == 'won_over' else 'run when one dies'}, {w}", {})[k] = \
            summary(r, "party")["win"]
    return out


def goblins(n):
    out, cases = {}, {}
    for k in (3, 4, 5, 6):
        for f, foes in (("separate", [{**one("Goblin", policy="negative", **GOBLIN), "count": k}]),
                        ("pack, all at once", [pack(k)]), ("pack, one at a time", [pack(k, False)])):
            s = {"entities": [one("Hero", **HERO)] + foes, "max_ticks": 500}
            cases[f, k, "alone"], cases[f, k, "together"] = (s, AS_WRITTEN), (rates(s), ALL)
    for (f, k, w), r in run_many(cases, n).items():
        out.setdefault(f"{f}, {w}", {})[k] = summary(r, "Hero")["win"]
    return out


def campaigns(n):
    """The generator, tuned without and with everything on; danger 3."""
    asks, want = drafts(16), 0.7

    def wins(cases, seed):
        return {k: summary(r, "party")["win"] for k, r in run_many(cases, n, seed=seed, size=50).items()}

    def tune(on, rules):
        def spec(k, x, **kw):
            d, *rest = asks[k]
            return build(d.with_(threat=x, **kw), *rest, together=on), rules
        first = wins({(k, x): spec(k, x) for k in asks for x in GRID[::2]}, 0)
        best = {}
        near = {}
        for k in asks:
            x = threat_for([(x, first[k, x]) for x in GRID[::2]], want)
            near.update({(k, x * (1 + i / 100)): None for i in range(-10, 11, 2)})
        got = wins({kx: spec(*kx) for kx in near}, 7000)
        for (k, x), w in got.items():
            if k not in best or abs(w - want) < abs(best[k][1] - want):
                best[k] = (x, w)
        return {k: x for k, (x, _) in best.items()}, spec
    out = {}
    plain, spec0 = tune(False, AS_WRITTEN)
    full, spec1 = tune(True, ALL)

    def row(cases):
        got = wins(cases, 10_000)
        return {"won": mean(got.values()), "typical_miss": mean(abs(w - want) for w in got.values())}
    out["tuned alone, played alone"] = row({k: spec0(k, x) for k, x in plain.items()})
    out["tuned alone, only the clock added"] = row({k: (rates(spec0(k, x)[0]), ALL) for k, x in plain.items()})
    out["tuned alone, played with everything on"] = row({k: spec1(k, x) for k, x in plain.items()})
    out["tuned with everything on, played with everything on"] = row({k: spec1(k, x) for k, x in full.items()})
    for knob in ("rest", "distance", "gifts", "boss"):
        for v in (0.5, 2.0):
            out[f"alone, {knob} x{v}"] = row({k: spec0(k, x, **{knob: v}) for k, x in plain.items()})
            out[f"everything on, {knob} x{v}"] = row({k: spec1(k, x, **{knob: v}) for k, x in full.items()})
    return out


def first_day(n):
    """The very first questions, asked again on the one clock with rates."""
    from . import experiments as x
    plain, out = run_many, {}

    def on(cases, games, **kw):
        return plain({k: (rates(s), r.with_(clock="rate", recover_per_tick=True))
                      for k, (s, r) in cases.items()}, games, **kw)
    for label, runner in (("alone", plain), ("together", on)):
        x.run_many = runner
        out[label] = {f.__name__: f(n) for f in (x.types, x.handicap, x.tactics, x.luck, x.advancement, x.outnumbered,
                                                 x.harm_pool, x.first_move, x.patience, x.medicine)}
    x.run_many = plain
    return out


if __name__ == "__main__":
    import sys
    parts = {"farmers": lambda: farmers(30), "goblins": lambda: goblins(500), "campaigns": lambda: campaigns(100),
             "first_day": lambda: first_day(1000)}
    out = {}
    for name in sys.argv[1:] or parts:
        out[name] = parts[name]()
        print("##", name)
        for a, b in out[name].items():
            print("  ", a, b)
    if len(out) == len(parts):
        with open("results/together.json", "w", encoding="utf-8") as f:
            json.dump(out, f, indent=1)
