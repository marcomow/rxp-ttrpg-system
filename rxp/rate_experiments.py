"""TRIAL: ticks as a resolution, speed as a rate (docs/PROPOSAL_TICKS.md).

Run with: python -m rxp.rate_experiments
"""
import json
from itertools import product
from statistics import mean

from .batch import run_many, summary
from .engine import play
from .experiments import SHEETS, duel, one, over_sheets
from .goal_experiments import army, dragon_world, storm_world
from .model import load
from .rates import MACRO, MICRO, TICK, rates
from .rules import AS_WRITTEN, PROPOSED
from .zoom import zoom

# Everything in proportion: recovery counts all the time that was worked.
RATE = AS_WRITTEN.with_(clock="rate", recover_per_tick=True)
LUMP = RATE.with_(zoom_out="lump")
SIZES = {"micro": MICRO, "tick": TICK, "macro": MACRO}


def zoomed_duels(n):
    """Twins; A decides every micro tick, B every tick (or macro tick)."""
    def make(za, zb, old):
        def spec(s):
            a, b = one("A", **s), one("B", **s)
            if old:
                return duel({**a, "scale": za}, {**b, "scale": zb}, 5000)
            w = rates(duel(a, b))
            for e, z in zip(w["entities"], (za, zb)):
                e["scale"] = z
            return w
        return spec
    cases = {}
    for (la, za), (lb, zb) in (((x, SIZES[x]), (y, SIZES[y])) for x, y in
                               (("tick", "tick"), ("micro", "tick"), ("tick", "macro"))):
        cases[f"{la} against {lb}, tick size changes power (before)"] = (make(za, zb, True), AS_WRITTEN)
        cases[f"{la} against {lb}, speed is a rate"] = (make(za, zb, False), RATE)
        cases[f"{la} against {lb}, rate, but one big lump"] = (make(za, zb, False), LUMP)
    return {k: v["score"] for k, v in over_sheets(cases, n).items()}


def replay(spec, rules):
    """The recorded choices, then the sword until the fever is gone. A choice
    that no longer fits (less money left) is cut to what there is."""
    session = load("sessions/mayors_daughter_seed7.json")
    left = list(session)

    def hero(game, e):
        while True:
            act = dict(left.pop(0) if left else session[-1])
            if "put" not in act:
                return act
            have = e.chars[act["with"]].amount if act["with"] in e.chars else 0
            t = game.world.entities[act["to"]]
            if have > 0 and t.out_at is None and t.setting == e.setting:
                return {**act, "put": min(act["put"], have)}
            if not left:
                return {"do": "wait"}
    r = play(spec, rules, 7, {"Hero": hero})
    return {"cured": r["winner"] == "party", "end": r["end"], "ticks": r["ticks"] / TICK}


def stories(n):
    girl, war = load("scenarios/mayors_daughter.json"), load("scenarios/five_villages.json")
    near = {"forest": MICRO, "manor": MICRO}
    # The session was recorded with the PROPOSED variant, so it is replayed there.
    rate = PROPOSED.with_(clock="rate", recover_per_tick=True)
    out = {"daughter, played session": {
        "before, plain ticks": replay(zoom(girl, ()), PROPOSED),
        "before, small ticks at the bedside": replay(zoom(girl, tuple(near)), PROPOSED),
        "rate, ticks": replay(rates(girl), rate),
        "rate, micro ticks at the bedside": replay(rates(girl, zooms=near), rate),
        "rate, micro ticks everywhere": replay(rates(girl, MICRO), rate)}}
    cases = {("daughter, sword only", "before, plain ticks"): (zoom(girl, ()), AS_WRITTEN),
             ("daughter, sword only", "before, small ticks at the bedside"): (zoom(girl, tuple(near)), AS_WRITTEN)}
    for k, z in SIZES.items():
        cases["daughter, sword only", f"rate, {k}"] = (rates(girl, z), RATE)
    for size in (1.4, 1.6, 1.8):
        s = {**war, "entities": [dict(e) for e in war["entities"]]}
        d = next(e for e in s["entities"] if e["name"] == "Dragon")
        d["chars"] = [{**c, "amount": round(c["amount"] * size)} for c in d["chars"]]
        name = f"villages, dragon x{size}"
        cases[name, "before, plain ticks"] = (zoom(s, ()), AS_WRITTEN)
        cases[name, "before, small ticks in the lair"] = (zoom(s, ("lair",)), AS_WRITTEN)
        for k, z in SIZES.items():
            cases[name, f"rate, {k}"] = (rates(s, z), RATE)
        cases[name, "rate, micro only in the lair"] = (rates(s, TICK, {"lair": MICRO}), RATE)
        cases[name, "rate, macro in one lump"] = (rates(s, MACRO), LUMP)
    for (story, k), r in run_many(cases, n, size=25).items():
        m = summary(r, "party")
        out.setdefault(story, {})[k] = {"win": m["win"], "ticks": m["ticks"] / TICK}
    return out


def full_speed(n):
    """Does going full speed every tick still beat the other plans?"""
    out = {}
    for label, rules in (("one recovery per action", RATE.with_(recover_per_tick=False)),
                         ("recovery for all the time worked", RATE)):
        out[label] = {k: v["score"] for k, v in over_sheets(
            {p: (lambda s, p=p: rates(duel(one("A", policy=p, **s), one("B", policy="tempo", **s))), rules)
             for p in ("patient", "heavy", "allin", "random")}, n).items()}
    return out


def recovery_unit(n):
    """Same speed per tick; recovery comes per micro tick, tick or macro tick."""
    def spec(s, unit):
        w = rates(duel(one("A", **s), one("B", **s)))
        w["entities"][0]["chars"][0]["recover_per"] = unit
        return w
    out = {f"recovery per {k}": v["score"] for k, v in over_sheets(
        {k: (lambda s, z=z: spec(s, z), RATE) for k, z in SIZES.items()}, n).items()}

    # The same flow, written in two units: 2 per micro tick or 20 per tick.
    def flow(a, b, more=1.0):
        def ent(name, unit, amount=200):
            k = unit
            return {**one(name, amount=round(amount), fixed=k, speed=2 * k), "scale": MICRO}
        w = rates(duel(ent("A", a), ent("B", b, 200 * more)))
        for e, u in zip(w["entities"], (a, b)):
            e["scale"] = MICRO
            e["chars"][0]["per"] = e["chars"][0]["recover_per"] = u
        return w
    more = (1.0, 1.1, 1.2, 1.3, 1.5)
    for m, r in run_many({m: (flow(MICRO, TICK, m), RATE) for m in more}, 100).items():
        out[f"same flow, 2 per micro against 20 per tick with x{m} Resources"] = summary(r, "A")["score"]
    return out


def day_spell(n):
    """A spell of 12, once a day, beside a sword; against a sword alone.

    "recharge": cast at once, comes back after a macro tick.
    "ritual": speed 12 per macro tick, so the first casting takes a day.
    The foes come one after another, `gap` ticks apart.
    """
    def spec(kind, foes, gap):
        chars = [{"name": "sword", "type": "physical", "amount": 18, "fixed": 3, "variable": 2, "speed": 3}]
        if kind == "more sword":
            chars[0]["amount"] = 30
        elif kind != "sword only":
            chars.append({"name": "spell", "type": "supernatural", "amount": 12, "fixed": 12, "speed": 12})
        rooms = [{"name": f"room {i}", "links": {f"room {i + 1}": gap} if i < foes else {}} for i in range(foes + 1)]
        es = [{"name": "Mage", "side": "party", "setting": "room 0", "policy": "quest", "chars": chars}]
        es += [{**one(f"Foe {i}", policy="smart", side="foe", amount=12, fixed=2, variable=2, speed=2),
                "setting": f"room {i}"} for i in range(1, foes + 1)]
        w = {"settings": rooms, "entities": es, "max_ticks": 500, "end": "through",
             "goals": [{"name": "through", "conditions": [[f"Foe {i}", "main", "<=", 0] for i in range(1, foes + 1)]}]}
        units = {"recharge": (MICRO, MACRO), "ritual": (MACRO, MACRO)}.get(kind)
        return rates(w, units={"spell": units} if units else None)
    cases = {(k, f, g): (spec(k, f, g), RATE) for k in ("sword only", "more sword", "recharge", "ritual")
             for f, g in ((1, 1), (3, 1), (3, 10), (6, 1), (6, 10))}
    out = {}
    for (k, f, g), r in run_many(cases, n, size=50).items():
        out.setdefault(k, {})[f"{f} foes, {g} ticks apart"] = summary(r, "party")["win"]
    return out


def small_crowd(n):
    """What makes five farmers think twice?"""
    out, cases = {}, {}
    for (label, hungry, size), how, k in product((("dragon of 90 waits", False, 90), ("dragon of 90 has a goal", True, 90),
                                             ("dragon of 150 has a goal", True, 150)),
                                           ("brave", "run when one dies", "doubt grows with the danger"),
                                           (0, 3, 5, 10, 20, 50)):
        s = army(k, "persuasion", size, hungry)
        for e in s["entities"]:
            if e["name"] == "Farmer":
                if how == "run when one dies":
                    e["policy"] = f"shy:{k}"
                if how == "doubt grows with the danger":
                    e["chars"][1]["amount"] = size // 2
        cases[label, how, k] = (s, AS_WRITTEN)
    for (label, how, k), r in run_many(cases, n, size=10).items():
        out.setdefault(f"{label}, {how}", {})[k] = {
            "win": summary(r, "party")["win"], "ticks": mean(x["ticks"] for x in r)}
    return out


def storm_stance(n):
    """A storm as a negative entity: does its speed alone give a fair rhythm?

    Every storm brings the same harm per tick on average, in bigger and rarer
    blows. Compared with a master who picks the victim.
    """
    def spec(who, every, walk):
        s = storm_world(who, walk)
        wind = s["entities"][2]["chars"][0]
        wind.update(speed=every, fixed=every)
        return rates(s, units={"wind": (TICK * every, TICK * every)})
    cases = {(f"{who}, a blow every {every} ticks", w): (spec(p, every, w), RATE)
             for who, p in (("stance, victim by chance", "storm"), ("stance, victims in turn", "storm_in_turn"),
                            ("master picks the weakest", "weather:weakest"),
                            ("master picks the strongest", "weather:strongest"))
             for every in (1, 2, 4, 8) for w in (4, 6, 8, 10, 12)}
    cases.update({("negative, and the heroes stop to fight it", w): (spec("negative", 1, w), RATE)
                  for w in (4, 6, 8, 10, 12)})
    out = {}
    for (k, w), r in run_many(cases, n).items():
        out.setdefault(k, {})[f"road of {w} ticks"] = summary(r, "party")["win"]
    return out


def stances(n):
    """The same shepherds and dragon, with one word for each shepherd."""
    out = {}
    cases = {}
    for heroes in (False, True):
        for who, p in (("negative", "negative"), ("neutral", "neutral"),
                       ("a sentence: fights whoever takes the sheep", "guard")):
            s = dragon_world(heroes=heroes)
            for e in s["entities"]:
                if e["name"] == "Shepherd":
                    e["policy"] = p
                if heroes and e.get("side") == "party":
                    # They walk to the pasture and wait for the dragon there.
                    e["setting"] = "pasture"
            cases[f"shepherds {who}, {'heroes come to help' if heroes else 'no heroes'}"] = (rates(s), RATE)
    s = dragon_world(heroes=False)
    s["entities"].append({"name": "Fountain", "side": "source", "setting": "lair", "policy": "positive",
                          "chars": [{"name": "water", "type": "physical", "amount": 20, "speed": 3,
                                     "refill": 4, "refill_every": 1}]})
    cases["shepherds negative, a positive fountain in the lair"] = (rates(s), RATE)
    for k, r in run_many(cases, n).items():
        out[k] = {"won": summary(r, "party")["win"],
                  "shepherds_dead": mean(sum(x["lost"].get(f"Shepherd {i}", 0) >= 6 for i in (1, 2, 3)) for x in r),
                  "sheep_and_shepherds_left": mean(x["left"].get("shepherds", 0) for x in r),
                  "heroes_lost": mean(x["lost"].get("Knight", 0) + x["lost"].get("Bard", 0) for x in r)}
    return out


def everything(n=2000):
    return {"zoomed_duels": zoomed_duels(n), "stories": stories(n // 2), "full_speed": full_speed(n),
            "recovery_unit": recovery_unit(n), "day_spell": day_spell(n // 4), "small_crowd": small_crowd(40),
            "storm_stance": storm_stance(n // 2), "stances": stances(n // 10)}


if __name__ == "__main__":
    out = everything()
    with open("results/ticks.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    for k, v in out.items():
        print("##", k)
        for a, b in v.items():
            print("  ", a, "" if isinstance(b, dict) else b)
            if isinstance(b, dict):
                for x, y in b.items():
                    print("     ", x, y)
