"""PROPOSAL under test: only special entities have goals; the rest have a nature.

Run with: python -m rxp.goal_experiments
"""
import json
from itertools import product
from statistics import mean

from .batch import run_many, summary
from .model import load
from .rules import AS_WRITTEN


def dragon_world(dragon=44, herd=60, hungry=True, heroes=True, guarded=True):
    s = load("scenarios/hungry_dragon.json")
    out = []
    for e in s["entities"]:
        e = {**e, "chars": [dict(c) for c in e["chars"]]}
        if (e["name"] == "Hunger" and not hungry or e.get("side") == "party" and not heroes
                or e["name"] == "Shepherd" and not guarded):
            continue
        if e["name"] == "Dragon":
            e["chars"][0]["amount"] = dragon
            e["goals"] = [["Dragon", "strength", ">=", round(dragon * 0.8)]]
        if e["name"] == "Herd":
            e["chars"][0]["amount"] = herd
        out.append(e)
    s["entities"] = out
    if not heroes:
        # Nobody to win: just watch the world for 100 ticks.
        s["goals"], s["max_ticks"] = [], 100
        s["goals"] = [{"name": "never", "conditions": [["Dragon", "strength", "<=", -1]]}]
        s["end"] = "never"
        s["entities"].append({"name": "Watcher", "side": "party", "setting": "village",
                              "chars": [{"name": "eyes", "type": "social", "amount": 1}]})
    return s


def villain_alone(n):
    """No heroes, no master: does the dragon's goal alone explain what it does?"""
    cases = {}
    for label, kw in (("hungry, guarded herd", {}), ("hungry, nobody guards the herd", {"guarded": False}),
                      ("never hungry", {"hungry": False})):
        cases[label] = (dragon_world(heroes=False, **kw), AS_WRITTEN)
    out = {}
    for k, res in run_many(cases, n).items():
        dead = [sum(v >= 6 for w, v in r["lost"].items() if w.startswith("Shepherd")) for r in res]
        out[k] = {"shepherds_killed": mean(dead),
                  "sheep_eaten": mean(60 - r["left"].get("shepherds", 0)
                                      + sum(6 - r["lost"].get(f"Shepherd {i}", 6) for i in (1, 2, 3)) for r in res)}
    return out


def storm_world(who, walk):
    def hero(name, amount):
        return {"name": name, "side": "party", "setting": "pass", "policy": "quest", "chars": [
            {"name": "strength", "type": "physical", "amount": amount, "fixed": 2, "variable": 2, "speed": 3}]}
    return {"settings": [{"name": "pass", "links": {"shrine": walk}}, {"name": "shrine"}],
            "entities": [hero("Knight", 24), hero("Pilgrim", 12),
                         {"name": "Storm", "setting": "pass", "policy": who, "chars": [
                             {"name": "wind", "type": "supernatural", "amount": 60, "fixed": 1, "speed": 1}]},
                         {"name": "Seal", "setting": "shrine", "chars": [
                             {"name": "ward", "type": "physical", "amount": 6}]}],
            # The pilgrim has to get there alive.
            "goals": [{"name": "opened", "conditions": [["Seal", "ward", "<=", 0],
                                                        ["Pilgrim", "strength", ">=", 1]]}],
            "end": "opened", "max_ticks": 60}


def storm(n):
    """The same storm on the same road: by its nature, or as the master likes."""
    who = {"nature: anyone, by chance": "weather:anyone", "nature: the strongest": "weather:strongest",
           "master is kind (never strikes)": "passive", "master is cruel (always the weakest)": "weather:weakest"}
    cases = {(k, w): (storm_world(p, w), AS_WRITTEN) for k, p in who.items() for w in (4, 6, 8, 10, 12)}
    out = {}
    for (k, w), r in run_many(cases, n).items():
        out.setdefault(k, {})[f"road of {w} ticks"] = summary(r, "party")["win"]
    return out


def army(farmers, how, dragon, hungry, herd=60):
    """The two heroes first win over `farmers` people in the village.

    persuasion: wear down a doubt of 10 (harm: what recovers is free).
    pay: each wants 3 coins (a gift: nothing comes back). The purse holds enough.
    train: nobody is recruited; the same coins became the Knight's strength.
    """
    s = dragon_world(dragon, herd, hungry)
    for e in s["entities"]:
        if e["name"] == "Bard":
            purse = next(c for c in e["chars"] if c["type"] == "economic")
            purse["amount"] = 3 * farmers + 12 if how == "pay" else 1
        if e["name"] == "Knight" and how == "train":
            e["chars"][0]["amount"] += 3 * farmers
        if e.get("side") == "party" and farmers and how != "train":
            e["policy"] = f"recruit:{farmers}"
    if farmers and how != "train":
        want = {"name": "doubt", "type": "social", "amount": 10} if how == "persuasion" else \
            {"name": "coins", "type": "economic", "amount": 0, "full": 3}
        s["entities"].append({"name": "Farmer", "side": "farmers", "count": farmers, "setting": "village",
                              "policy": f"won_over:{farmers}",
                              "joins": [want["name"], "<=", 0] if how == "persuasion" else ["coins", ">=", 3],
                              "chars": [{"name": "fork", "type": "physical", "amount": 5, "fixed": 0,
                                         "variable": 2, "speed": 1}, want]})
    s["max_ticks"] = 2000
    return s


NUMBERS = (0, 1, 2, 3, 5, 10, 20, 50, 100)


def hundred_farmers(n):
    out, cases = {}, {}
    for how, (label, hungry), dragon, k in product(
            ("persuasion", "pay", "train"), (("dragon waits", False), ("dragon has a goal", True)),
            (60, 90, 150), NUMBERS):
        cases[how, label, dragon, k] = (army(k, how, dragon, hungry), AS_WRITTEN)
    for (how, label, dragon, k), res in run_many(cases, n, size=10).items():
        s = summary(res, "party")
        out.setdefault(f"{how}, {label}, dragon {dragon}", {})[k] = {
            "win": s["win"], "ticks": mean(r["ticks"] for r in res), "ends": s["ends"],
            "heroes_lost": mean(r["lost"]["Knight"] + r["lost"]["Bard"] for r in res),
            "farmers_dead": mean(sum(w.startswith("Farmer") and v >= (15 if how == "persuasion" else 5)
                                     for w, v in r["lost"].items()) for r in res),
            "coins": mean(r["spent"]["Bard"] for r in res) if how == "pay" else 0}
    return out


def everything(n=200):
    return {"villain_alone": villain_alone(n), "storm": storm(5 * n), "hundred_farmers": hundred_farmers(max(20, n // 5))}


if __name__ == "__main__":
    out = everything()
    with open("results/goals.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    for k, v in out.items():
        print("##", k)
        for a, b in v.items():
            print("  ", a)
            for x, y in b.items():
                print("     ", x, y)
