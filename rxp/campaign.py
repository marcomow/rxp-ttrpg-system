"""A campaign from one dial and a theme.

    make("dragon", number=5)            -> a campaign at that difficulty, 1 to 10
    make("plague", 8, villages=4, boss=1.2, gifts=0.8)   -> the mixing desk

The master picks the number. The campaign is the same for every number, only the opposition's strength changes.

The numbers come first, the names second: a campaign is a budget of negative,
positive and neutral Resources, in proportion to the party. The simulator then
plays it and scales everything negative until the dial is right.
"""
import json
import random
from dataclasses import dataclass, replace
from itertools import combinations
from math import exp, log
from statistics import mean

from . import sheets
from .batch import run_many, summary
from .build import build as build_sheet
from .rates import TICK, rates
from .rules import FIRST_CLOCK as AGREED, AS_WRITTEN

THEMES = {
    "dragon": {
        "hub": "crossroads", "villages": ["Ashford", "Birchwood", "Copperhill", "Dunmere", "Eastwatch"],
        "rest": ("sanctuary", "Hermit's hearth"), "road": ("mountain pass", "Ambushers"),
        "lair": ("lair", "Dragon"), "foe": "Raiders", "doubter": "Council",
        "givers": ["Old lady with a medallion", "Father who lost his son", "Smith with a spare blade",
                   "Miller's daughter", "Retired captain"]},
    "plague": {
        "hub": "market square", "villages": ["Hospital", "Harbour", "Monastery", "Tannery", "Palace"],
        "rest": ("herb garden", "Clean water"), "road": ("sewers", "Rat swarm"),
        "lair": ("old well", "The Sickness"), "foe": "Looters", "doubter": "Frightened crowd",
        "givers": ["Nurse", "Ship's surgeon", "Abbot", "Dyer", "Court physician"]},
    "heist": {
        "hub": "back room", "villages": ["Docks", "Opera", "Casino", "Bank", "Embassy"],
        "rest": ("safe house", "Quiet night"), "road": ("service tunnel", "Guards"),
        "lair": ("vault", "The Warden"), "foe": "Rival crew", "doubter": "Nervous insider",
        "givers": ["Forger", "Singer", "Card dealer", "Clerk", "Driver"]},
}

HEROES = [
    {"name": "Knight", "type": "physical", "amount": 18, "fixed": 3, "variable": 2, "speed": 3},
    {"name": "Bard", "type": "social", "amount": 16, "fixed": 3, "variable": 2, "speed": 3},
    {"name": "Scholar", "type": "psychological", "amount": 16, "fixed": 3, "variable": 2, "speed": 3},
    {"name": "Mage", "type": "supernatural", "amount": 14, "fixed": 2, "variable": 4, "speed": 4},
    {"name": "Merchant", "type": "economic", "amount": 18, "fixed": 2, "variable": 3, "speed": 3},
]


@dataclass(frozen=True)
class Desk:
    """The mixing desk. Every volume is 1 by default; the dial moves `threat`."""
    threat: float = 1.0      # everything negative
    boss: float = 1.0        # single instruments, on top of the threat
    ambush: float = 1.0
    troubles: float = 1.0
    gifts: float = 1.0       # what each village gives
    rest: float = 1.0        # what the sanctuary holds
    distance: float = 1.0
    villages: int = 3        # places that can help
    needed: int = 2          # how many the heroes look for before the end
    luck: float = 0.0        # 1: negative recovery is all dice instead of fixed
    # One (road, trouble, gift, type) per village, to balance each way through:
    # three volumes, and the type of the gift (None: as drawn).
    places: tuple = ()

    def with_(self, **kw):
        return replace(self, **kw)


def party_of(n):
    return HEROES[:n]


def build(desk=Desk(), theme="dragon", party=3, seed=0, route=None, broken=(), together=False):
    """One campaign as a scenario. Same arguments, same campaign.

    route: only these villages count (to test one way through).
    broken: villages whose help is lost.
    together: all agreed rules, see `written`. The generator uses this; the
        other form is kept for the older experiments.
    """
    if together:
        return written(desk, theme, party, seed, route, broken)
    t, rng = THEMES[theme], random.Random(seed)
    party = party_of(party) if isinstance(party, int) else party
    if not 1 <= desk.villages <= 5 or not 0 <= desk.needed <= desk.villages:
        raise ValueError("1 to 5 villages, and no more needed than there are")
    size, speed = sum(h["amount"] for h in party), sum(h["speed"] for h in party)
    types = [h["type"] for h in party]
    bad = desk.threat * size

    def some(x):
        return max(1, round(x))

    def far(a, b):
        return some(rng.randint(a, b) * desk.distance)

    def negative(name, where, amount, share, typ):
        # Speed follows the party too, so one foe can stand up to several.
        v = some(speed * share)
        return {"name": name, "side": "negative", "setting": where, "policy": "smart", "chars": [
            {"name": "strength", "type": typ, "amount": some(amount),
             "fixed": round(v // 2 * (1 - desk.luck)), "variable": 2 + round(v * desk.luck),
             "speed": v, "level": 2}]}

    hub, (rest, bed), (road, ambush), (lair, boss) = t["hub"], t["rest"], t["road"], t["lair"]
    links = {rest: far(2, 3), road: far(3, 5)}
    settings = [{"name": hub, "links": links}, {"name": rest, "links": {hub: links[rest]}}]
    settings += [{"name": road, "links": {hub: links[road], lair: far(2, 4)}}]
    settings += [{"name": lair, "links": {road: settings[-1]["links"][lair]}}]
    entities = [{"name": h["name"], "side": "party", "setting": hub, "policy": "band",
                 "growth": [["gift", "fixed"], ["gift", "speed"]],
                 "chars": [{**h, "name": "gift", "level": 1}]} for h in party]
    goals, helps = [], []
    for i in range(desk.villages):
        near, hard, rich, wanted = desk.places[i] if desk.places else (1, 1, 1, None)
        v, d = t["villages"][i], some(rng.randint(2, 5) * desk.distance * near)
        links[v] = d
        settings.append({"name": v, "links": {hub: d}})
        if (i + seed) % 2:
            who = f"{t['foe']} of {v}"
            entities.append(negative(who, v, bad * 0.35 * desk.troubles * hard, 0.35, rng.choice(types)))
        else:
            who = f"{t['doubter']} of {v}"
            entities.append({"name": who, "side": "neutral", "setting": v, "policy": "neutral", "chars": [
                {"name": "strength", "type": rng.choice(types), "amount": some(bad * 0.5 * desk.troubles * hard)}]})
        kind = types[i % len(types)] if i < len(types) else rng.choice(types)
        entities.append({"name": t["givers"][i], "side": "source", "setting": v, "policy": f"thanks:{who}",
                         "chars": [{"name": "help", "type": wanted or kind, "speed": 99, "full": 0,
                                    "amount": 0 if i in broken else some(size * 0.25 * desk.gifts * rich)}]})
        if route is None or i in route:
            goals.append({"name": f"{v} helps", "conditions": [[who, "strength", "<=", 0]]})
            helps.append(goals[-1]["name"])
    entities.append({"name": bed, "side": "source", "setting": rest, "policy": "positive", "chars": [
        {"name": k, "type": k, "amount": some(size * 0.25 * desk.rest) + 1, "speed": 3,
         "refill": some(4 * desk.rest), "refill_every": 8} for k in dict.fromkeys(types)]})
    entities.append(negative(ambush, road, bad * 0.35 * desk.ambush, 0.35, rng.choice(types)))
    entities.append(negative(boss, lair, bad * desk.boss, 0.6, rng.choice(types)))
    goals.append({"name": "the end", "needs": helps, "any_of": min(desk.needed, len(helps)),
                  "conditions": [[boss, "strength", "<=", 0]]})
    spec = {"settings": settings, "entities": entities, "goals": goals, "end": "the end", "max_ticks": 1500}
    return spec


def written(desk, theme, party, seed, route=None, broken=()):
    """The same campaign by all agreed rules: every entity is built from a pool
    of XP and has the characteristics its story needs (`sheets`)."""
    t, own, rng = THEMES[theme], sheets.THEMES[theme], random.Random(seed)
    party = party_of(party) if isinstance(party, int) else party
    if not 1 <= desk.villages <= 5 or not 0 <= desk.needed <= desk.villages:
        raise ValueError("1 to 5 villages, and no more needed than there are")
    made = [sheets.hero(h)[:2] for h in party]
    pool = sum(xp for _, xp in made)                 # the party's XP
    size = sum(c["amount"] for h, _ in made for c in h["chars"])
    bad = desk.threat * pool

    def far(a, b, x=1):
        return max(1, round(rng.randint(a, b) * desk.distance * x))

    def entity(name, where, side, policy, plan, xp, **more):
        chars, spare, _ = build_sheet(plan, max(30, round(xp)))
        return {"name": name, "side": side, "setting": where, "policy": policy, "chars": chars, "spare": spare, **more}

    def beaten(e):
        return [[e["name"], c["name"], "<=", 0] for c in e["chars"]]

    hub, (rest, bed), (road, ambush), (lair, boss) = t["hub"], t["rest"], t["road"], t["lair"]
    links = {rest: far(2, 3), road: far(3, 5)}
    settings = [{"name": hub, "links": links}, {"name": rest, "links": {hub: links[rest]}}]
    settings += [{"name": road, "links": {hub: links[road], lair: far(2, 4)}}]
    settings += [{"name": lair, "links": {road: settings[-1]["links"][lair]}}]
    entities = [{**h, "side": "party", "setting": hub, "policy": "band"} for h, _ in made]
    goals, helps = [], []
    for i in range(desk.villages):
        near, hard, rich, _ = desk.places[i] if desk.places else (1, 1, 1, None)
        v = t["villages"][i]
        links[v] = far(2, 5, near)
        settings.append({"name": v, "links": {hub: links[v]}})
        xp = bad * desk.troubles * hard
        if (i + seed) % 2:
            who = entity(f"{t['foe']} of {v}", v, "negative", "smart", rng.choice(own["foes"]), xp * 0.3)
            over = beaten(who)
        else:
            # Won over once its first characteristic gives in; the rest stays.
            who = entity(f"{t['doubter']} of {v}", v, "neutral", "bystander", rng.choice(own["doubters"]), xp * 0.4)
            over = beaten(who)[:1]
        entities.append(who)
        goal = f"{v} helps"
        (mine, kind), (item, sort) = own["own"][i], own["items"][i]
        holds = [] if i in broken else [{"name": item, "type": sort, "speed": 3, "level": 2,
                                         "amount": max(1, round(size * 0.2 * desk.gifts * rich))}]
        entities.append({"name": t["givers"][i], "side": "source", "setting": v, "policy": f"hands_over:{goal}/{item}",
                         "chars": [{"name": mine, "type": kind, "amount": 4}] + holds})
        if route is None or i in route:
            goals.append({"name": goal, "conditions": over})
            helps.append(goal)
    types = dict.fromkeys(c["type"] for h, _ in made for c in h["chars"])
    entities.append({"name": bed, "side": "source", "setting": rest, "policy": "positive", "chars": [
        {"name": f"{k} rest", "type": k, "amount": max(1, round(size * 0.12 * desk.rest)) + 1, "speed": 3,
         "refill": max(1, round(3 * desk.rest)), "refill_every": 8} for k in types]})
    entities.append(entity(ambush, road, "negative", "smart", own["ambush"], bad * 0.3 * desk.ambush))
    last = entity(boss, lair, "negative", "driven", own["boss"], bad * desk.boss)
    main, big = last["chars"][0]["name"], last["chars"][0]["amount"]
    last["goals"] = [[boss, main, ">=", round(0.8 * big)]]
    # The want takes about a hundredth of it per tick; the town lasts about 100.
    (prey, lives, kind), (want, eats) = own["prey"], own["want"]
    slow = max(1, round(1000 / big))
    entities += [last,
                 {"name": want, "on": boss, "side": "hunger", "setting": lair, "policy": f"afflict:{boss}/{main}",
                  "chars": [{"name": eats, "type": "common", "amount": 9, "fixed": 2, "speed": 2,
                             "per": slow, "recover_per": slow}]},
                 {"name": prey, "side": "neutral", "setting": hub, "policy": f"feed:{boss}",
                  "chars": [{"name": lives, "type": kind, "amount": big, "speed": max(1, big // 10)}]}]
    goals.append({"name": "the end", "needs": helps, "any_of": min(desk.needed, len(helps)),
                  "conditions": beaten(last) + [[prey, lives, ">=", 1]]})
    return rates({"settings": settings, "entities": entities, "goals": goals, "end": "the end", "max_ticks": 1500})


GRID = tuple(round(0.45 * 1.09 ** i, 3) for i in range(22))   # 0.45 to about 2.7


def curves(asks, games=100, rules=AGREED, grid=GRID, seed=0):
    """asks: {key: (desk, theme, party, seed)} -> {key: [(threat, share won)]}."""
    cases = {(k, x): (build(d.with_(threat=x), t, p, s, together=rules.clock == "rate"), rules)
             for k, (d, t, p, s) in asks.items() for x in grid}
    res = run_many(cases, games, seed=seed, size=50)
    return {k: [(x, summary(res[k, x], "party")["win"]) for x in grid] for k in asks}


def threat_for(curve, want):
    """The threat where the share won falls through `want`."""
    # Smooth out the noise: the share won can only go down as threat goes up.
    down, blocks = [], []
    for x, w in curve:
        blocks.append([w, 1])
        while len(blocks) > 1 and blocks[-2][0] < blocks[-1][0]:
            w1, n1 = blocks.pop()
            w0, n0 = blocks.pop()
            blocks.append([(w0 * n0 + w1 * n1) / (n0 + n1), n0 + n1])
    for w, n in blocks:
        down += [w] * n
    xs = [x for x, _ in curve]
    if down[0] <= want:
        return xs[0]
    for i in range(1, len(xs)):
        if down[i] <= want:
            share = (down[i - 1] - want) / (down[i - 1] - down[i])
            return xs[i - 1] + share * (xs[i] - xs[i - 1])
    return xs[-1]


def even(danger, asks, rules=AGREED, games=60, drafts=6):
    """Several drafts of each campaign; keep the one whose worst route is best.

    asks as in `curves`. Returns {key: (desk, theme, party, seed, worst route)}.
    """
    want = min(0.97, max(0.03, 1 - danger / 10))
    many = {(k, i): (d, t, p, 1000 * s + i) for k, (d, t, p, s) in asks.items() for i in range(drafts)}
    c = curves(many, games, rules, GRID[::2])
    desks = {k: many[k][0].with_(threat=round(threat_for(c[k], want), 3)) for k in many}
    cases = {(k, r): (build(desks[k], *many[k][1:], route=r, together=rules.clock == "rate"), rules) for k in many
             for r in combinations(range(desks[k].villages), desks[k].needed)}
    each = {}
    for (k, _), res in run_many(cases, games, seed=5000, size=50).items():
        each.setdefault(k, []).append(summary(res, "party")["win"])

    def good(k):
        # First on target, then fair: the worst way through as good as possible.
        miss = abs(sum(each[k]) / len(each[k]) - want)
        return (miss <= 0.12, min(each[k]) if miss <= 0.12 else -miss)
    if rules.clock == "rate":
        # Balance the three best drafts, keep the one that comes out fairest.
        short = {(k, i): (desks[k, i], *many[k, i][1:], 0) for k in asks
                 for i in sorted(range(drafts), key=lambda i: good((k, i)))[-3:]}
        done = level(want, short, rules)
        return redial(want, {k: min((v for q, v in done.items() if q[0] == k), key=lambda v: v[0])[1]
                             for k in asks}, rules)
    out = {}
    for k in asks:
        i = max(range(drafts), key=lambda i: good((k, i)))
        out[k] = (desks[k, i], *many[k, i][1:], min(each[k, i]))
    return fine(want, out, rules)


def routes(desk):
    return list(combinations(range(desk.villages), desk.needed))


def eased(desk, ease):
    """Per village: a positive ease makes its trouble smaller and its gift
    richer. The roads stay as drawn, so a long way becomes a generous one and a
    short way a dangerous one. Only a village at the limit gets a shorter road."""
    places = []
    for e in ease:
        over = max(0, e - 1)
        places.append((round(exp(-over), 3), round(exp(-max(-0.7, min(1, e))), 3),
                       round(exp(max(-0.7, min(0.7, e / 2))), 3), None))
    return desk.with_(places=tuple(places))


STEP, REACH = 1.05, 4                     # nine strengths, from 0.82 to 1.22
BAND = [STEP ** i for i in range(-REACH, REACH + 1)]


def level(want, chosen, rules, games=10, rounds=6):
    """Balance every way through on its own, then the whole campaign.

    With exact numbers one way through is nearly always won or nearly always
    lost: a single Resource tips it. So the share won is taken over a band of
    strengths, about a fifth either way. At the table the master rolls once for
    how strong everything negative is this time.

    Each route's breaking point (the threat it can bear) is brought to the same
    height by easing its villages.
    Returns {key: (miss, (desk, theme, party, seed, worst route))}.
    """
    ways = {k: routes(c[0]) for k, c in chosen.items()}
    ease = {k: [0.0] * c[0].villages for k, c in chosen.items()}
    threat = {k: c[0].threat for k, c in chosen.items()}
    span = range(-2 * REACH, 2 * REACH + 1)
    middle = range(-REACH, REACH + 1)
    top = {}
    for n in range(rounds):
        cases = {(k, r, i): (build(eased(c[0].with_(threat=threat[k] * STEP ** i), ease[k]), *c[1:4],
                                   route=r, together=True), rules)
                 for k, c in chosen.items() for r in ways[k] + [None] for i in span}
        res = run_many(cases, games, seed=11000 + 100 * n, size=games)
        won = {q: summary(v, "party")["win"] for q, v in res.items()}
        for k, c in chosen.items():
            smooth = {r: [mean(won[k, r, i + j] for j in middle) for i in middle] for r in ways[k] + [None]}
            for at, i in enumerate(middle):
                each = [smooth[r][at] for r in ways[k]]
                # The dial is a promise, so the whole campaign counts double.
                miss = 2 * abs(smooth[None][at] - want) + max(abs(w - want) for w in each)
                if k not in top or miss < top[k][0]:
                    desk = eased(c[0].with_(threat=round(threat[k] * STEP ** i, 3)), ease[k])
                    top[k] = (miss, (desk, *c[1:4], min(each)))
            bear = {r: log(threat_for(list(zip((STEP ** i for i in middle), smooth[r])), want)) for r in smooth}
            mid = mean(bear[r] for r in ways[k])
            for i in range(len(ease[k])):
                mine = [mid - bear[r] for r in ways[k] if i in r]
                if mine and len(ways[k]) > 1:
                    ease[k][i] += 2 * 0.85 ** n * mean(mine)
            threat[k] *= exp((bear[None] + mid) / 2)
    return top


NUMBERS = range(1, 11)
TYPICAL = 0.7               # share won, averaged over the ten numbers


def strength(number):
    """How strong the opposition is at this number: 5 is as written, and each
    step is a twentieth. From a fifth weaker to a quarter stronger."""
    if number not in NUMBERS:
        raise ValueError("the difficulty is a whole number from 1 to 10")
    return 1 + 0.05 * (number - 5)


def redial(want, chosen, rules, games=10):
    """Set 5 on the scale so that the ten numbers together win `want` on average,
    with dice not used for balancing: the best of many tries looks better than it is."""
    shifts = [1.04 ** i for i in range(-5, 6)]
    cases = {(k, r, x, n): (build(c[0].with_(threat=c[0].threat * x * strength(n)), *c[1:4],
                                  route=r, together=True), rules)
             for k, c in chosen.items() for r in routes(c[0]) + [None] for x in shifts for n in NUMBERS}
    won = {q: summary(v, "party")["win"] for q, v in run_many(cases, games, seed=17000, size=games).items()}
    out = {}
    for k, (d, *rest, _) in chosen.items():
        whole = {r: [mean(won[k, r, x, n] for n in NUMBERS) for x in shifts] for r in routes(d) + [None]}
        x = threat_for(list(zip(shifts, whole[None])), want)
        at = min(range(len(shifts)), key=lambda i: abs(shifts[i] - x))
        out[k] = (d.with_(threat=round(d.threat * shifts[at], 3)), *rest, min(whole[r][at] for r in routes(d)))
    return out


def fine(want, chosen, rules, games=200):
    """Small steps around the first guess; keep what lands closest."""
    steps = [1 + x / 100 for x in range(-10, 11, 2)]
    cases = {(k, x): (build(d.with_(threat=d.threat * x), t, p, s, together=rules.clock == "rate"), rules)
             for k, (d, t, p, s, _) in chosen.items() for x in steps}
    got = {k: summary(r, "party")["win"] for k, r in run_many(cases, games, seed=7000, size=50).items()}
    out = {}
    for k, (d, *rest) in chosen.items():
        x = min(steps, key=lambda x: (abs(got[k, x] - want), abs(x - 1)))
        out[k] = (d.with_(threat=round(d.threat * x, 3)), *rest)
    return out


def make(theme="dragon", number=5, party=3, seed=0, rules=AGREED, **desk):
    """The whole thing: a theme, a difficulty from 1 to 10, and whatever should
    be fine-tuned. Returns (scenario, sheet for the master)."""
    at = strength(number)
    d, _, _, seed, worst = even(10 - 10 * TYPICAL, {0: (Desk(**desk), theme, party, seed)}, rules)[0]
    every = {n: build(d.with_(threat=d.threat * strength(n)), theme, party, seed, together=True) for n in NUMBERS}
    res = run_many({n: (spec, rules) for n, spec in every.items()}, 200, seed=23000, size=50)
    chance = {n: summary(v, "party")["win"] for n, v in res.items()}
    spec = build(d.with_(threat=d.threat * at), theme, party, seed, together=True)
    return spec, sheet(every, number, d, chance, worst)


def sheet(every, number, desk, chance, worst):
    """What the master reads: per setting, how much of what."""
    word = {"negative": "negative", "source": "positive", "neutral": "neutral",
            "hunger": "tied to the last enemy"}
    spec = every[number]

    def amounts(name, i):
        return [next(e for e in every[n]["entities"] if e["name"] == name)["chars"][i]["amount"] for n in NUMBERS]
    lines = [f"Difficulty {number} of 10.", ""]
    for s in spec["settings"]:
        roads = ", ".join(f"{k} {v // TICK}" for k, v in s["links"].items())
        lines.append(f"{s['name']} (roads: {roads})")
        for e in spec["entities"]:
            if e["setting"] != s["name"] or e["side"] == "party":
                continue
            for i, c in enumerate(e["chars"]):
                a = amounts(e["name"], i)
                more = f" (from {a[0]} at 1 to {a[-1]} at 10)" if a[0] != a[-1] else ""
                lines.append(f"  {word[e['side']]}: {e['name']}, {c['amount']} {c['type']}{more}")
    boss = next(e["name"] for e in spec["entities"] if e["policy"] == "driven")
    lines += ["", f"Any {desk.needed} of {desk.villages} places are enough before the end.", "",
              "The scale. Five is as written, each step is a twentieth more or less XP in everything",
              "negative and neutral.", "",
              f"number  {boss}  scripted heroes win"]
    lines += [f"{n:>6}  {a:>{len(boss)}}  {round(100 * chance[n])}%" for n, a in zip(NUMBERS, amounts(boss, 0))]
    lines += ["", f"All ten together: about {round(100 * mean(chance.values()))}%, and {round(100 * worst)}% by the "
              "hardest way through. At one number the scripts nearly always win or nearly always lose;",
              "people will be less predictable."]
    return "\n".join(lines)


def save(spec, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(spec, f, indent=1)
