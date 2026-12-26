"""The standard set of questions, each answered with a batch of games."""
import random
import time
from itertools import product

from .batch import run_many, summary
from .economy import pump
from .engine import play
from .model import load
from .play import step
from .rules import AS_WRITTEN, BASE, KEY, PROPOSED, TYPES
from .zoom import zoom

STYLES = ("tempo", "patient", "heavy", "allin", "random")

# Conclusions are averaged over many different sheets, so none of them hangs on
# one lucky set of numbers.
_rng = random.Random(2026)
SHEETS = [dict(amount=_rng.randint(12, 36), fixed=_rng.randint(0, 3),
               variable=_rng.choice([0, 2, 3, 4, 6]), speed=_rng.randint(1, 6),
               level=_rng.randint(1, 3)) for _ in range(100)]


def one(name, typ="physical", policy="tempo", side=None, initiative=0, **kw):
    return {"name": name, "side": side or name, "policy": policy, "initiative": initiative,
            "chars": [{"name": "main", "type": typ, **kw}]}


def duel(a, b, max_ticks=500):
    return {"entities": [a, b], "max_ticks": max_ticks}


def over_sheets(cases, n, side="A"):
    """cases: {label: (make(sheet) -> spec, rules)}. One summary per label,
    each over all the sheets."""
    each = max(1, n // len(SHEETS))
    res = run_many({(k, i): (make(s), rules) for k, (make, rules) in cases.items()
                    for i, s in enumerate(SHEETS)}, each)
    return {k: summary([r for i in range(len(SHEETS)) for r in res[k, i]], side)
            for k in cases}


def scores(cases, n, side="A"):
    return {k: v["score"] for k, v in over_sheets(cases, n, side).items()}


def types(n):
    """Every type against every type, otherwise identical fighters."""
    variants = {"mirror": AS_WRITTEN, "key": AS_WRITTEN.with_(key_mode="key"),
                "advantage_on_recovery": AS_WRITTEN.with_(efficiency_on="recovery")}
    res = scores({(v, a, b): (lambda s, a=a, b=b: duel(one("A", a, **s), one("B", b, **s)), rules)
                  for v, rules in variants.items() for a, b in product(TYPES, TYPES)}, n // 4)
    out = {}
    for v in variants:
        table = {a: {b: res[v, a, b] for b in TYPES} for a in TYPES}
        out[v] = {"table": table,
                  "average_vs_base": {a: sum(table[a][b] for b in BASE) / 5 for a in TYPES}}
    return out


def handicap(n):
    """How much bigger must the weak side's pool be to catch up?"""
    return scores({k: (lambda s, k=k: duel(one("A", "economic", **{**s, "amount": int(s["amount"] * k)}),
                                           one("B", "physical", **s)), AS_WRITTEN)
                   for k in (1, 2, 3, 4, 5, 6, 8)}, n)


def tactics(n):
    """Does it matter how much you commit? Same sheets, different styles."""
    ideas = {"as_written": AS_WRITTEN,
             "recovery per tick": AS_WRITTEN.with_(recover_per_tick=True),
             "level guards": AS_WRITTEN.with_(level_guards=True)}
    res = scores({(i, a, b): (lambda s, a=a, b=b: duel(one("A", policy=a, **s), one("B", policy=b, **s)), rules)
                  for i, rules in ideas.items() for a, b in product(STYLES, STYLES)}, n)
    return {i: {a: {b: res[i, a, b] for b in STYLES} for a in STYLES} for i in ideas}


def best_reply():
    """Exact, no dice: can any sequence of commitments beat full speed every tick?

    B always commits one tick of speed. A tries everything (dynamic programming
    over both pools). Types neutral, B has the initiative.
    """
    better = same = 0
    for s in SHEETS:
        sp, fx = s["speed"], s["fixed"]

        def after(a, b, put):
            """Play `put` against the tempo player. Returns pools, or who is out."""
            for t in range(1, -(-put // sp) + 1):
                hit = min(sp, b - 1)
                a2, b2 = a - hit, b - hit
                if t * sp >= put and a2 > 0:
                    mine = min(put, a2)
                    a2, b2 = a2 - mine, b2 - mine
                    back = min(fx, mine)
                else:
                    back = 0
                if b2 <= 0:
                    return "win" if a2 > 0 else "draw"
                if a2 <= 0:
                    return "loss"
                a, b = a2 + back, b2 + min(fx, hit)
            return a, b
        worth, order = {}, {"win": 2, "draw": 1, "loss": 0}

        def value(a, b):
            if (a, b) in worth:
                return worth[a, b]
            best = 0
            for put in range(1, a):
                r = after(a, b, put)
                best = max(best, order[r] if isinstance(r, str) else value(*r))
                if best == 2:
                    break
            worth[a, b] = best
            return best
        a = b = s["amount"]
        plain = None
        for _ in range(500):
            r = after(a, b, min(sp, a - 1)) if a > 1 else "loss"
            if isinstance(r, str):
                plain = order[r]
                break
            a, b = r
        plain = 1 if plain is None else plain
        if value(s["amount"], s["amount"]) > plain:
            better += 1
        else:
            same += 1
    return {"sheets": len(SHEETS), "something_beats_full_speed": better, "nothing_does": same}


def luck(n):
    """How often do the dice matter? Random pairs of different sheets."""
    pairs = {i: (duel(one("A", **SHEETS[i]), one("B", **SHEETS[(i * 7 + 3) % 100])), AS_WRITTEN)
             for i in range(100)}
    res = run_many(pairs, max(50, n // 100))
    wins = [summary(r, "A")["win"] for r in res.values()]
    return {"pairs": 100, "decided_before_the_first_roll": sum(w <= 0.02 or w >= 0.98 for w in wins) / 100}


def advancement(n):
    """The same XP spent on one property, against an unimproved twin."""
    per = {"fixed": 3, "variable": 1, "speed": 1}

    def up(s, kind, xp):
        s, lv = dict(s), s["level"]
        while xp >= (lv + 1) * 10 * per[kind]:
            xp -= (lv + 1) * 10 * per[kind]
            lv += 1
            s[kind] += 2 if kind == "variable" and not s[kind] else 1
        return s
    budgets = (60, 150, 300)
    res = scores({(xp, k): (lambda s, xp=xp, k=k: duel(one("A", **up(s, k, xp)), one("B", **s)), AS_WRITTEN)
                  for xp, k in product(budgets, per)}, n)
    return {xp: {k: res[xp, k] for k in per} for xp in budgets}


def free_attacks():
    """Share of sheets that attack at full speed for ever without losing anything."""
    free = [s for s in SHEETS if s["fixed"] + (1 if s["variable"] else 0) >= s["speed"]]
    avg = [s for s in SHEETS if s["fixed"] + ((s["variable"] + 1) / 2 if s["variable"] else 0) >= s["speed"]]
    return {"always_free": len(free) / 100, "free_on_average": len(avg) / 100}


def outnumbered(n):
    """One hero against goblins, all at once or one after the other."""
    hero = one("Hero", amount=30, fixed=2, variable=2, speed=4)
    goblin = one("Goblin", amount=5, fixed=0, variable=2, speed=1)
    cases = {k: ({"entities": [hero, {**goblin, "count": k}], "max_ticks": 500}, AS_WRITTEN)
             for k in range(1, 9)}
    res = run_many(cases, n)
    alone = 30 - summary(res[1], "Hero")["left"]
    return {k: {"win": summary(v, "Hero")["win"],
                "lost_together": 30 - summary(v, "Hero")["left"],
                "lost_one_by_one": min(30, alone * k)} for k, v in res.items()}


def harm_pool(n):
    """Is one big pool worth the same as two of half the size? Types neutral."""
    flat = AS_WRITTEN.with_(strong=1.0, weak=1.0, same=1.0)

    def fight(s):
        half = {**s, "amount": s["amount"] // 2}
        broad = {"name": "Broad", "side": "Broad", "policy": "tempo", "chars": [
            {"name": "body", "type": "physical", **half}, {"name": "mind", "type": "social", **half}]}
        return duel(broad, one("Deep", "economic", **{**s, "amount": s["amount"] // 2 * 2}))
    return scores({f"{who}, {'spills' if spill else 'no spill'}":
                   (fight, flat.with_(harm_pool=who, spill=spill))
                   for who, spill in product(("attacker", "defender", "in_flight"), (False, True))},
                  n, "Broad")


def first_move(n):
    """Twins, except that A always wins the initiative."""
    def twins(s):
        return duel(one("A", initiative=1, **s), one("B", **s))
    res = over_sheets({"out before recovery": (twins, AS_WRITTEN),
                       "out after recovery": (twins, AS_WRITTEN.with_(out_check="after"))}, n)
    return {k: {x: v[x] for x in ("win", "draw", "score", "ticks")} for k, v in res.items()}


def patience(n):
    """An obstacle that doesn't push back, opened in a hurry or with patience."""
    out = {}
    spec = load("scenarios/magic_lock.json")
    for typ, style in product(("supernatural", "physical"), ("quest", "quest_patient")):
        s = {**spec, "entities": [dict(e) for e in spec["entities"]]}
        hero = s["entities"][0]
        hero["policy"] = style
        hero["chars"] = [{**hero["chars"][0], "type": typ}]
        m = summary(run_many({"x": (s, AS_WRITTEN)}, n)["x"], "party")
        out[f"{typ}, {style}"] = {"opens": m["win"], "ticks": m["ticks"],
                                  "resources_lost": 20 - m["left"]}
    return out


def gift_loop():
    """Two friends hand the same Resources back and forth ten times."""
    def pal(name):
        return one(name, "social", "passive", side="party", amount=10, fixed=3, variable=0, speed=5)
    out = {}
    variants = {
        "as written": AS_WRITTEN,
        "gifts at most 1:1": AS_WRITTEN.with_(gift_max_one=True),
        "1:1 and no recovery on gifts": AS_WRITTEN.with_(gift_max_one=True, gift_recovers=False),
        "1:1 and pools stop at full": AS_WRITTEN.with_(gift_max_one=True, cap_full=True),
        "proposed": PROPOSED}
    for label, rules in variants.items():
        turns = {"A": 0, "B": 0}

        def policy(game, e, turns=turns):
            other = "B" if e.name == "A" else "A"
            mine = game.tick % 2 == (0 if e.name == "A" else 1)
            if not mine or turns[e.name] >= 5 or e.total < 6:
                return {"do": "wait"}
            turns[e.name] += 1
            return {"do": "gift", "with": "main", "to": other, "into": "main", "put": 5}
        spec = {"entities": [pal("A"), pal("B"), one("Clock", policy="passive", amount=1)],
                "max_ticks": 12, "goals": [{"name": "never", "conditions": [["Clock", "main", "<=", -1]]}],
                "end": "never"}
        # A one-Resource ticking source keeps time moving while nobody acts.
        spec["entities"][2]["chars"][0].update(amount=1, full=99, refill=1, refill_every=1)
        res = play(spec, rules, 0, {"A": policy, "B": policy})
        out[label] = {"start": 20, "end": res["left"]["party"]}
    return out


def gift_rules(n):
    """Four gift rules against people who try to get something for nothing.

    loop: two friends pass 5 back and forth ten times, starting with 20.
    crowd: random gifts and trades among three people, two of them friends, starting with 30.
    """
    base = AS_WRITTEN.with_(gift_max_one=True)
    variants = {"as written": AS_WRITTEN,
                "1:1 only": base,
                "inside a group it is an exchange": base.with_(gift_rule="group"),
                "group, and trades give no recovery": base.with_(gift_rule="group", exchange_recovers=False),
                "only what you lose arrives": base.with_(gift_rule="net", exchange_recovers=False),
                "moved is not used up": base.with_(gift_rule="moved", exchange_recovers=False)}

    def pal(name, side, typ="social", policy="passive"):
        e = one(name, typ, policy, side=side, amount=10, fixed=3, variable=0, speed=5)
        return {**e, "accepts": ["main"]}
    clock = one("Clock", side="z", policy="passive", amount=1)
    clock["chars"][0].update(full=999, refill=1, refill_every=1)
    never = {"goals": [{"name": "never", "conditions": [["Clock", "main", "<=", -1]]}], "end": "never"}
    out = {}
    for label, rules in variants.items():
        row = {}
        for where, sides in (("inside", ("party", "party")), ("outside", ("party", "farmers"))):
            def passing(game, e):
                mine = game.tick < 10 and game.tick % 2 == (e.name == "B")
                if not mine or e.total < 6:
                    return {"do": "wait"}
                return {"do": "gift", "with": "main", "to": "B" if e.name == "A" else "A",
                        "into": "main", "put": 5}
            spec = {"entities": [pal("A", sides[0]), pal("B", sides[1]), clock], "max_ticks": 12, **never}
            res = play(spec, rules, 0, {"A": passing, "B": passing})
            row[f"loop {where} a group"] = {"end": res["left"]["party"] + res["left"].get("farmers", 0),
                                            "xp": res["xp"]["A"] + res["xp"]["B"]}
        cases = {}
        for i, (a, b, c) in enumerate(product(TYPES, repeat=3)):
            spec = {"entities": [pal("A", "party", a, "barter"), pal("B", "party", b, "barter"),
                                 pal("C", "farmers", c, "barter"), clock], "max_ticks": 60, **never}
            cases[i] = (spec, rules)
        games = [r for rs in run_many(cases, max(1, n // 100)).values() for r in rs]
        grew = [sum(r["left"].get(s, 0) for s in ("party", "farmers")) - 30 for r in games]
        row["crowd"] = {"games": len(games), "grew": sum(g > 0 for g in grew) / len(games),
                        "most_gained": max(grew),
                        "xp_beyond_what_vanished": sum(sum(r["xp"].values()) > max(0, -g) + 1e-9
                                                       for r, g in zip(games, grew)) / len(games)}
        out[label] = row
    return out


def trade_loop():
    return {t: pump(AS_WRITTEN.with_(exchange_table=t).price, BASE + (KEY, "common") if t == "ladder" else BASE)
            for t in ("ring", "ladder")}


def medicine(n):
    """The mayor's daughter: the fever weakens her every tick. Hero at her side,
    with or without the medicine, for different amounts of strength left."""
    spec = load("scenarios/mayors_daughter.json")
    days = (4, 8, 12, 16, 24, 32, 48, 64, 96, 128)
    cases = {}
    for mode, has, strength in product(("mirror", "key"), (True, False), days):
        s = {**spec, "entities": [dict(e) for e in spec["entities"]]}
        hero = s["entities"][0]
        hero["setting"] = "manor"
        if has:
            hero["chars"] = hero["chars"] + [
                {"name": "medicine", "type": KEY, "amount": 24, "speed": 4, "level": 2}]
        girl = next(e for e in s["entities"] if e["name"] == "Daughter")
        girl["chars"] = [{**girl["chars"][0], "amount": strength}]
        cases[mode, has, strength] = (s, PROPOSED.with_(key_mode=mode))
    res = run_many(cases, max(50, n // 20))
    out = {f"{mode}, {'medicine' if has else 'no medicine'}":
           {d: summary(res[mode, has, d], "party")["win"] for d in days}
           for mode, has in product(("mirror", "key"), (True, False))}
    arms = scores({(m, t): (lambda s, t=t: duel(one("A", KEY, **s), one("B", t, **s)),
                            AS_WRITTEN.with_(key_mode=m))
                   for m, t in product(("mirror", "key"), BASE)}, n)
    for m in ("mirror", "key"):
        out[f"{m}, medicine as a weapon"] = sum(arms[m, t] for t in BASE) / 5
    return out


def villages(n):
    """A campaign: any 3 of 5 villages, then the dragon, at several sizes."""
    base = load("scenarios/five_villages.json")
    cases = {}
    for size, inn in product((1, 1.2, 1.4, 1.6, 1.8, 2), (True, False)):
        s = {**base, "entities": [dict(e) for e in base["entities"] if inn or e["name"] != "Inn"]}
        dragon = next(e for e in s["entities"] if e["name"] == "Dragon")
        dragon["chars"] = [{**c, "amount": round(c["amount"] * size)} for c in dragon["chars"]]
        cases[f"dragon x{size}, {'inn' if inn else 'no inn'}"] = (s, PROPOSED)
    out = {}
    for k, res in run_many(cases, n).items():
        m = summary(res, "party")
        alliances = {tuple(sorted(g for g, t in r["goals"].items()
                                  if t is not None and g.endswith("joins"))) for r in res}
        out[k] = {"win": m["win"], "win95": m["win95"], "ticks": m["ticks"], "left": m["left"],
                  "different_alliances": len(alliances),
                  "xp": sum(sum(r["xp"][w] for w in ("Knight", "Bard")) for r in res) / len(res)}
    return out


def time_scale(n):
    """The two stories with 6-minute ticks in some settings, 1 hour elsewhere."""
    girl, war = load("scenarios/mayors_daughter.json"), load("scenarios/five_villages.json")
    talks = ("Ashford", "Birchwood", "Copperhill", "Dunmere", "Eastwatch")
    out, cases = {}, {}
    session = load("sessions/mayors_daughter_seed7.json")
    for label, fine in (("regular everywhere", ()), ("small in the forest", ("forest",)),
                        ("small in the forest and at the bedside", ("forest", "manor"))):
        s = zoom(girl, fine)
        # The recorded choices, then the sword until the fever is gone: with
        # another clock the fever may not have worn itself out yet.
        plan = list(session)
        kind, res, _ = step(s, PROPOSED, 7, ["Hero"], plan)
        while kind == "decide":
            plan.append(session[-1])
            kind, res, _ = step(s, PROPOSED, 7, ["Hero"], plan)
        out[f"daughter, played session, {label}"] = {
            "cured": kind == "done" and res["winner"] == "party", "hours": res["ticks"] / 10}
        cases[f"daughter, scripted hero without medicine, {label}"] = (s, PROPOSED)
    dragon_fight = ("lair",)
    for label, fine in (("regular everywhere", ()), ("small in the lair", dragon_fight),
                        ("small in the lair and councils", dragon_fight + talks)):
        for size in (1, 1.2, 1.4):
            s = {**war, "entities": [dict(e) for e in war["entities"]]}
            d = next(e for e in s["entities"] if e["name"] == "Dragon")
            d["chars"] = [{**c, "amount": round(c["amount"] * size)} for c in d["chars"]]
            cases[f"villages, dragon x{size}, {label}"] = (zoom(s, fine), PROPOSED)
    for k, res in run_many(cases, n).items():
        m = summary(res, "party")
        out[k] = {"win": m["win"], "hours": m["ticks"] / 10}
    return out


def everything(n=2000):
    t0, out = time.time(), {}
    for f in (types, handicap, tactics, luck, advancement, outnumbered, harm_pool,
              first_move, patience, medicine, villages, time_scale, gift_rules):
        t = time.time()
        out[f.__name__] = f(n)
        print(f"{f.__name__}: {time.time() - t:.1f}s", flush=True)
    for f in (best_reply, free_attacks, gift_loop, trade_loop):
        out[f.__name__] = f()
    out["seconds"] = time.time() - t0
    out["games_per_case"] = n
    return out
