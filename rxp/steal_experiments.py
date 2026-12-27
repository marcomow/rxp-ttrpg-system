"""TRIAL of 27 December 2026: gifts that ignore types, and stealing.

Run with: python -m rxp.steal_experiments   (writes results/stealing.json)
All sheets are invented: two characteristics of different types each, and a
level that counts the steps in recovery and speed, as in the rules document.
"""
import json
import random
from statistics import mean, median

from .batch import run_many
from .engine import Game
from .rules import AGREED, BASE

# The day's first round still had trades by type and gifts 1:1 as its base.
AGREED = AGREED.with_(gift_types="flat", exchange_table="ring")
GIFTS = {"flat": AGREED, "halved": AGREED.with_(gift_types="table"),
         "doubled": AGREED.with_(gift_types="table", gift_max_one=False)}
STEAL = ("double", "level", "level_slows")
GREED = (0, 0.25, 0.5, 1)
_rng = random.Random(27)


def char(name, type, amount, fixed, variable, speed):
    return dict(name=name, type=type, amount=amount, fixed=fixed, variable=variable,
                speed=speed, level=fixed + variable + speed)


def sheet(lo=8, hi=18):
    return [char(n, t, _rng.randint(lo, hi), _rng.randint(0, 3), _rng.randint(0, 2), _rng.randint(1, 4))
            for n, t in zip("ab", _rng.sample(BASE, 2))]


PAIRS = [(sheet(), sheet()) for _ in range(200)]


def duel(a, b, pa, pb):
    return {"clock": "rate", "max_ticks": 3000, "settings": [{"name": "here", "scale": 10}],
            "entities": [{"name": n, "side": n, "policy": p, "chars": c}
                         for n, p, c in (("A", pa, a), ("B", pb, b))]}


def rate(rs, side="A"):
    return round(mean(1 if r["winner"] == side else 0.5 if r["winner"] is None else 0 for r in rs), 3)


def share_of(rs, who, what):
    n = sum(v for k, v in ((k, v) for r in rs for k, v in r["did"].items()) if k[0] == who and k[1] in ("harm", "steal", "perceive"))
    return round(sum(r["did"].get((who, what), 0) for r in rs) / max(1, n), 3)


def script(acts):
    left = list(acts)
    return lambda game, e: left.pop(0) if left else {"do": "wait"}


def handing(rules, ta, tb, times=10):
    """Two friends with 10 each hand 2 back and forth; how much is there after each time?"""
    spec = {"clock": "rate", "max_ticks": 10 ** 4, "settings": [{"name": "here", "scale": 10}],
            "entities": [{"name": n, "side": n, "chars": [char("x", t, 10, 3, 0, 2)]} for n, t in (("A", ta), ("B", tb))]}
    g = Game(spec, rules, 0, {"A": script([]), "B": script([])})
    a, b = g.world.entities["A"], g.world.entities["B"]
    out = [20]
    for i in range(times):
        f, t = (a, b) if i % 2 == 0 else (b, a)
        g._gift(f, f.chars["x"], t, 2, {"do": "gift", "into": "x"})
        out.append(a.total + b.total)
    return out


def circle(rules, rounds=3):
    """One trader walks 8 Resources around the ring: physical, social, supernatural, physical."""
    n, out = 8, [8]
    for _ in range(rounds):
        for a, b in (("physical", "social"), ("social", "supernatural"), ("supernatural", "physical")):
            n = rules.round(n * rules.price(a, b))
            out.append(n)
    return out


def errand(hero, friend, foe, mate="hero"):
    """Two heroes, a foe at the pass, a friend who needs 12 to live, one bed."""
    return {"clock": "rate", "max_ticks": 3000,
            "settings": [{"name": "village", "scale": 10, "links": {"pass": 20, "inn": 10}},
                         {"name": "inn", "scale": 10, "links": {"village": 10}},
                         {"name": "pass", "scale": 10, "links": {"village": 20}}],
            "entities": [
                {"name": "One", "side": "party", "setting": "village", "policy": mate, "chars": hero},
                {"name": "Two", "side": "party", "setting": "village", "policy": mate, "chars": friend},
                {"name": "Child", "side": "child", "setting": "village", "policy": "passive",
                 "chars": [char("strength", "physical", 4, 0, 0, 1)]},
                {"name": "Foe", "side": "negative", "setting": "pass", "policy": "hunter", "chars": foe},
                {"name": "Bed", "side": "source", "setting": "inn", "policy": "positive",
                 "chars": [char("rest", "physical", 13, 0, 0, 3)]}],
            "goals": [{"name": "child", "conditions": [["Child", "strength", ">=", 12]]},
                      {"name": "won", "needs": ["child"], "conditions": [["Foe", c["name"], "<=", 0] for c in foe]}],
            "end": "won"}


def robbery(hero, how, people=5):
    """Five ordinary people who don't fight back."""
    return {"clock": "rate", "max_ticks": 2000, "settings": [{"name": "here", "scale": 10}],
            "entities": [{"name": "Robber", "side": "party", "policy": how, "chars": hero}]
            + [{"name": f"P{i}", "side": "people", "policy": "passive", "chars": [char("purse", "economic", 5, 1, 0, 1)]}
               for i in range(people)],
            "goals": [{"name": "all", "conditions": [[f"P{i}", "purse", "<=", 0] for i in range(people)]}], "end": "all"}


def many(cases, games):
    """cases: {label: ([spec, ...], rules)}: every spec `games` times, together."""
    res = run_many({(k, i): (s, r) for k, (specs, r) in cases.items() for i, s in enumerate(specs)}, games)
    return {k: [x for i in range(len(specs)) for x in res[k, i]] for k, (specs, _) in cases.items()}


def main():
    out = {"handing": {k: {"same": handing(r, "physical", "physical"),
                           "wrong": handing(r, "physical", "supernatural")} for k, r in GIFTS.items()},
           "circle": circle(AGREED)}
    trios = [(sheet(), sheet(), sheet(16, 26)) for _ in range(150)]
    res = many({k: ([errand(*t) for t in trios], r) for k, r in GIFTS.items()}, 6)
    out["errand"] = {k: {"won": rate(v, "party"), "gifts": round(mean(r["did"].get(("One", "gift"), 0) + r["did"].get(("Two", "gift"), 0) for r in v), 2)}
                     for k, v in res.items()}

    # The same two sheets, seen from both sides, so who has the better sheet cancels out.
    def both(pa, pb, pairs=PAIRS):
        return [duel(x, y, pa, pb) for a, b in pairs for x, y in ((a, b), (b, a))]
    harm = "hero:steals"
    cases = {(t, g): (both(f"hero:greed={g}", harm), AGREED.with_(steal_time=t)) for t in STEAL for g in GREED}
    cases |= {(t, "only"): (both("hero:harms", harm), AGREED.with_(steal_time=t)) for t in STEAL}
    cases["none", 0] = (both(harm, harm), AGREED)
    res = many(cases, 5)
    out["duels"] = {f"{t} {g}": {"score": rate(v), "steals": share_of(v, "A", "steal"), "ticks": round(median(r["ticks"] for r in v) / 10),
                                 "left": round(mean(r["left"].get("A", 0) for r in v if r["winner"] == "A"), 1)}
                    for (t, g), v in res.items()}

    heroes = [a for a, _ in PAIRS]
    cases = {"harm": ([robbery(h, harm) for h in heroes], AGREED)}
    for t in STEAL:
        cases[t] = ([robbery(h, "hero:harms") for h in heroes], AGREED.with_(steal_time=t))
    res = many(cases, 3)
    start = [sum(c["amount"] for c in h) for h in heroes for _ in range(3)]
    out["robbery"] = {t: {"gain": round(mean(r["left"]["party"] - s for r, s in zip(v, start)), 1),
                          "ticks": round(mean(r["ticks"] for r in v) / 10, 1), "done": round(mean(r["end"] == "goal" for r in v), 2)}
                      for t, v in res.items()}

    # Same sheet on both sides, one more Resource for A: is it the Resource, or going first?
    lead = [duel([{**a[0], "amount": a[0]["amount"] + 1}, a[1]], a, harm, harm) for a, _ in PAIRS]
    second = [{**d, "entities": [d["entities"][0], {**d["entities"][1], "initiative": 1}]} for d in lead]
    res = many({"one more, goes first": (lead, AGREED), "one more, goes second": (second, AGREED.with_(initiative="value")),
                "one more, both land": (lead, AGREED.with_(same_tick="together"))}, 10)
    out["first"] = {k: rate(v) for k, v in res.items()}

    # The new heroes.
    strong = [(a, b, sheet(12, 22)) for a, b in PAIRS]
    alone = lambda t, me, foe: {"clock": "rate", "max_ticks": 3000,
        "settings": [{"name": "camp", "scale": 10, "links": {"inn": 10}}, {"name": "inn", "scale": 10, "links": {"camp": 10}}],
        "entities": [{"name": "One", "side": "party", "setting": "camp", "policy": me, "chars": t[0]},
                     {"name": "Foe", "side": "negative", "setting": "camp", "policy": foe, "chars": t[2]},
                     {"name": "Bed", "side": "source", "setting": "inn", "policy": "positive",
                      "chars": [char("rest", t[0][0]["type"], 13, 0, 0, 3)]}],
        "goals": [{"name": "won", "conditions": [["Foe", c["name"], "<=", 0] for c in t[2]]}], "end": "won"}
    # A lock that is weak to the hero's second type and resists the first; a trader stands beside it.
    locks = []
    for _ in range(150):
        ward = _rng.choice(BASE)
        good = [b for b in BASE if AGREED.mult(b, ward) > 1]
        bad = [b for b in BASE if AGREED.mult(b, ward) < 1]
        hero = [char("bad", _rng.choice(bad), 18, 1, 1, 2), char("good", _rng.choice(good), 6, 1, 1, 2)]
        locks.append({"clock": "rate", "max_ticks": 3000, "settings": [{"name": "here", "scale": 10}],
                      "entities": [{"name": "One", "side": "party", "policy": "hero", "chars": hero},
                                   {"name": "Lock", "side": "lock", "policy": "passive", "chars": [char("ward", ward, 30, 1, 1, 1)]},
                                   {"name": "Trader", "side": "trader", "policy": "passive", "accepts": [b for b in BASE],
                                    "chars": [char(b, b, 12, 0, 0, 1) for b in BASE]}],
                      "goals": [{"name": "open", "conditions": [["Lock", "ward", "<=", 0]]}], "end": "open"})
    using = lambda p: [{**l, "entities": [{**l["entities"][0], "policy": p}, *l["entities"][1:]]} for l in locks]
    res = many({"old against new": (both("smart", harm), AGREED),
                "sees everything against new": (both("hero:steals,sees_all=1", harm), AGREED),
                "stays, foe follows": ([alone(t, "hero:steals,leaves", "hunter:steals") for t in strong], AGREED),
                "leaves, foe follows": ([alone(t, harm, "hunter:steals") for t in strong], AGREED),
                "leaves, foe stays": ([alone(t, harm, "hunter:steals,follows") for t in strong], AGREED),
                "lock, no trade": (using("hero:steals,trades"), AGREED),
                "lock, trade by type": (using(harm), AGREED),
                "lock, trade 1:1": (using(harm), AGREED.with_(exchange_table="flat"))}, 6)
    out["heroes"] = {k: {"score": rate(v, "A" if "against" in k else "party"),
                         "perceives": share_of(v, "B" if "against" in k else "One", "perceive"),
                         "trades": round(mean(r["did"].get(("One", "exchange"), 0) for r in v), 2),
                         "ticks": round(mean(r["ticks"] for r in v) / 10, 1),
                         "left": round(mean(r["left"].get("party", 0) for r in v), 1),
                         "left the place": round(mean(r["did"].get(("One", "travel"), 0) > 0 for r in v), 2)}
                     for k, v in res.items()}
    with open("results/stealing.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    for k in ("errand", "duels", "robbery", "first", "heroes"):
        print(k)
        for name, v in out[k].items():
            print("  ", name, v)


if __name__ == "__main__":
    main()
