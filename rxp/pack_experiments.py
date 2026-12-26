"""TRIAL: a pack as one entity, and what a pack does by stance.

Run with: python -m rxp.pack_experiments
"""
import json
from itertools import product
from statistics import mean

from .batch import run_many, summary
from .experiments import one
from .goal_experiments import dragon_world
from .rules import AS_WRITTEN

HERO = dict(amount=30, fixed=2, variable=2, speed=4)
GOBLIN = dict(amount=5, fixed=0, variable=2, speed=1)


def pack(k, parallel=True, policy="negative", **kw):
    return {"name": "Goblins", "policy": policy, "parallel": parallel, "chars": [
        {"name": f"goblin {i + 1}", "type": "physical", **GOBLIN} for i in range(k)], **kw}


def shapes(n):
    """The same goblins, written four ways, against one hero."""
    forms = {
        "separate goblins, one side": lambda k: [{**one("Goblin", policy="negative", **GOBLIN), "count": k}],
        "separate goblins, each negative to all": lambda k: [
            one(f"Goblin {i}", policy="negative", **GOBLIN) for i in range(k)],
        "one pack, all characteristics at once": lambda k: [pack(k)],
        "one pack, one characteristic at a time": lambda k: [pack(k, False)],
        "one pack, one big characteristic": lambda k: [one(
            "Goblins", policy="negative", amount=5 * k, fixed=0, variable=2, speed=k)]}
    cases = {(f, k): ({"entities": [one("Hero", **HERO)] + make(k), "max_ticks": 500}, AS_WRITTEN)
             for f, make in forms.items() for k in (3, 5, 6, 8)}
    out = {}
    for (f, k), r in run_many(cases, n).items():
        out.setdefault(f, {})[k] = {"hero_wins": summary(r, "Hero")["win"],
                                    "hero_left": mean(x["left"].get("Hero", 0) for x in r)}
    return out


def many_or_one(n):
    """If everybody may act with all characteristics at once: does splitting
    one characteristic into several pay? Same totals on both sides."""
    whole = one("A", amount=36, fixed=3, speed=6)
    out = {}
    for parallel, parts in product((False, True), (2, 3)):
        b = {"name": "B", "policy": "tempo", "parallel": parallel, "chars": [
            {"name": f"part {i}", "type": "physical", "amount": 36 // parts, "fixed": 3 // parts or 1,
             "speed": 6 // parts} for i in range(parts)]}
        # The same speed in every part: what a player would buy.
        fast = {**b, "chars": [{**c, "speed": 6, "fixed": 3} for c in b["chars"]]}
        for label, x in (("same totals", b), ("each part as fast as the whole", fast)):
            r = run_many({0: ({"entities": [whole, x], "max_ticks": 500}, AS_WRITTEN)}, n)[0]
            out[f"{parts} parts, {'all at once' if parallel else 'one at a time'}, {label}"] = summary(r, "B")["score"]
    return out


def stances(n):
    """A pack of five in a town; the hero attacks it, or only waits there."""
    out, cases = {}, {}
    for hero, (label, p) in product(("tempo", "neutral"), (
            ("negative: fights to the end", "negative"), ("neutral: defends, leaves below 3/4", "defend:0.75"),
            ("neutral: defends, leaves below half", "defend:0.5"), ("neutral: defends, leaves below 1/4", "defend:0.25"),
            ("neutral: defends to the end", "defend:0"))):
        for k in (5, 8):
            h = {**one("Hero", side="party", policy="attacker" if hero == "tempo" else "bystander", **HERO), "setting": "town"}
            s = {"settings": [{"name": "town", "links": {"woods": 2}}, {"name": "woods"}],
                 "entities": [h, pack(k, policy=p, setting="town")], "max_ticks": 60,
                 "goals": [{"name": "never", "conditions": [["Hero", "main", "<=", -1]]}], "end": "never"}
            cases[hero, label, k] = (s, AS_WRITTEN)
    for (hero, label, k), r in run_many(cases, n).items():
        out.setdefault("hero attacks" if hero == "tempo" else "hero only stands there", {})[f"{k} goblins, {label}"] = {
            "hero_survives": mean(x["left"].get("party", 0) > 0 for x in r),
            "hero_left": mean(x["left"].get("party", 0) for x in r),
            "goblins_left_of": f"{mean(x['left'].get('Goblins', 0) for x in r):.1f} of {5 * k}"}
    return out


def shepherds(n):
    """Not a stance but a goal: keep the sheep."""
    out, cases = {}, {}
    # Asked for all 60 sheep, they give their own strength to the herd.
    for who, keep in (("negative", 0), ("guard", 0), ("keeper", 1), ("keeper", 60)):
        s = dragon_world()
        for e in s["entities"]:
            if e["name"] == "Shepherd":
                e["policy"] = who
                if who == "keeper":
                    e["goals"] = [["Herd", "sheep", ">=", keep]]
            if e.get("side") == "party":
                e["setting"] = "pasture"
        cases[f"goal: at least {keep} sheep" if keep else who] = (s, AS_WRITTEN)
    for who, r in run_many(cases, n).items():
        out[who] = {"won": summary(r, "party")["win"],
                    "shepherds_dead": mean(sum(x["lost"].get(f"Shepherd {i}", 0) >= 6 for i in (1, 2, 3)) for x in r)}
    return out


def everything(n=1000):
    return {"shapes": shapes(n), "many_or_one": many_or_one(n), "stances": stances(n), "shepherds": shepherds(n // 5)}


if __name__ == "__main__":
    out = everything()
    with open("results/packs.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    for k, v in out.items():
        print("##", k)
        for a, b in v.items():
            print("  ", a, b)
