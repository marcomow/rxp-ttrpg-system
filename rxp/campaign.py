"""PROPOSAL under test: a campaign from one dial and a theme.

    make(danger=3, theme="dragon")      -> a campaign heroes lose 3 times in 10
    make(3, "plague", villages=4, boss=1.2, gifts=0.8)   -> the mixing desk

The numbers come first, the names second: a campaign is a budget of negative,
positive and neutral Resources, in proportion to the party. The simulator then
plays it and scales everything negative until the dial is right.
"""
import json
import random
from dataclasses import dataclass, replace
from itertools import combinations

from .batch import run_many, summary
from .rates import rates
from .rules import AS_WRITTEN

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

    def with_(self, **kw):
        return replace(self, **kw)


def party_of(n):
    return HEROES[:n]


def build(desk=Desk(), theme="dragon", party=3, seed=0, route=None, broken=(), together=False):
    """One campaign as a scenario. Same arguments, same campaign.

    route: only these villages count (to test one way through).
    broken: villages whose help is lost.
    together: every trial at once. Speeds and recoveries are rates on one
        clock, troubles are packs, and the last enemy has a goal of its own: a
        hunger is tied to it and it feeds on the hub, which has to survive.
    """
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
        v, d = t["villages"][i], far(2, 5)
        links[v] = d
        settings.append({"name": v, "links": {hub: d}})
        if (i + seed) % 2:
            who = f"{t['foe']} of {v}"
            entities.append(negative(who, v, bad * 0.35 * desk.troubles, 0.35, rng.choice(types)))
        else:
            who = f"{t['doubter']} of {v}"
            entities.append({"name": who, "side": "neutral", "setting": v, "policy": "neutral", "chars": [
                {"name": "strength", "type": rng.choice(types), "amount": some(bad * 0.5 * desk.troubles)}]})
        kind = types[i % len(types)] if i < len(types) else rng.choice(types)
        entities.append({"name": t["givers"][i], "side": "source", "setting": v, "policy": f"thanks:{who}",
                         "chars": [{"name": "help", "type": kind, "speed": 99, "full": 0,
                                    "amount": 0 if i in broken else some(size * 0.25 * desk.gifts)}]})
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
    return all_on(spec, hub, boss) if together else spec


def all_on(spec, hub, boss):
    for e in spec["entities"]:
        c = e["chars"][0]
        if e["side"] == "negative" and e["name"] != boss:
            k = min(c["speed"], 5)  # one member per point of speed
            e["parallel"] = True
            e["chars"] = [{**c, "name": f"member {i + 1}", "speed": c["speed"] // k + (i < c["speed"] % k),
                           "amount": c["amount"] // k + (i < c["amount"] % k),
                           "fixed": c["fixed"] // k + (i < c["fixed"] % k), "variable": 0} for i in range(k)]
        if e["name"] == boss:
            big = c["amount"]
            e["policy"], e["goals"] = "driven", [[boss, "strength", ">=", round(0.8 * big)]]
            lair, typ = e["setting"], c["type"]
    # Hunger takes about a hundredth of it per tick; the town lasts about 100.
    spec["entities"] += [
        {"name": "Hunger", "on": boss, "side": "hunger", "setting": lair, "policy": f"afflict:{boss}",
         "chars": [{"name": "hunger", "type": "common", "amount": 9, "fixed": 2, "speed": 2,
                    "per": max(1, round(1000 / big)), "recover_per": max(1, round(1000 / big))}]},
        {"name": "People", "side": "neutral", "setting": hub, "policy": f"feed:{boss}",
         "chars": [{"name": "lives", "type": typ, "amount": big, "speed": max(1, big // 10)}]}]
    # A pack is beaten when every member is.
    packs = {e["name"]: [c["name"] for c in e["chars"]] for e in spec["entities"] if e.get("parallel")}
    for g in spec["goals"]:
        g["conditions"] = [x for n, c, op, v in g["conditions"]
                           for x in ([[n, m, op, v] for m in packs[n]] if n in packs else [[n, c, op, v]])]
    spec["goals"][-1]["conditions"].append(["People", "lives", ">=", 1])
    return rates(spec)


GRID = tuple(round(0.45 * 1.09 ** i, 3) for i in range(22))   # 0.45 to about 2.7


def curves(asks, games=100, rules=AS_WRITTEN, grid=GRID, seed=0):
    """asks: {key: (desk, theme, party, seed)} -> {key: [(threat, share won)]}."""
    cases = {(k, x): (build(d.with_(threat=x), t, p, s), rules)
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


def even(danger, asks, rules=AS_WRITTEN, games=60, drafts=6):
    """Several drafts of each campaign; keep the one whose worst route is best.

    asks as in `curves`. Returns {key: (desk, theme, party, seed, worst route)}.
    """
    want = min(0.97, max(0.03, 1 - danger / 10))
    many = {(k, i): (d, t, p, 1000 * s + i) for k, (d, t, p, s) in asks.items() for i in range(drafts)}
    c = curves(many, games, rules, GRID[::2])
    desks = {k: many[k][0].with_(threat=round(threat_for(c[k], want), 3)) for k in many}
    cases = {(k, r): (build(desks[k], *many[k][1:], route=r), rules) for k in many
             for r in combinations(range(desks[k].villages), desks[k].needed)}
    each = {}
    for (k, _), res in run_many(cases, games, seed=5000, size=50).items():
        each.setdefault(k, []).append(summary(res, "party")["win"])

    def good(k):
        # First on target, then fair: the worst way through as good as possible.
        miss = abs(sum(each[k]) / len(each[k]) - want)
        return (miss <= 0.12, min(each[k]) if miss <= 0.12 else -miss)
    out = {}
    for k in asks:
        i = max(range(drafts), key=lambda i: good((k, i)))
        out[k] = (desks[k, i], *many[k, i][1:], min(each[k, i]))
    return fine(want, out, rules)


def fine(want, chosen, rules, games=200):
    """Small steps around the first guess; keep what lands closest."""
    steps = [1 + x / 100 for x in range(-10, 11, 2)]
    cases = {(k, x): (build(d.with_(threat=d.threat * x), t, p, s), rules)
             for k, (d, t, p, s, _) in chosen.items() for x in steps}
    got = {k: summary(r, "party")["win"] for k, r in run_many(cases, games, seed=7000, size=50).items()}
    out = {}
    for k, (d, *rest) in chosen.items():
        x = min(steps, key=lambda x: (abs(got[k, x] - want), abs(x - 1)))
        out[k] = (d.with_(threat=round(d.threat * x, 3)), *rest)
    return out


def make(danger=3, theme="dragon", party=3, seed=0, rules=AS_WRITTEN, **desk):
    """The whole thing: one dial (campaigns lost out of ten), a theme, and
    whatever should be fine-tuned. Returns (scenario, sheet for the master)."""
    d, _, _, seed, worst = even(danger, {0: (Desk(**desk), theme, party, seed)}, rules)[0]
    curve = curves({0: (d, theme, party, seed)}, 100, rules)[0]
    want = min(0.97, max(0.03, 1 - danger / 10))
    spec = build(d, theme, party, seed)
    softer, harder = (threat_for(curve, min(0.97, max(0.03, want + x))) for x in (0.2, -0.2))
    return spec, sheet(spec, danger, d, min(softer, d.threat), max(harder, d.threat), worst)


def sheet(spec, danger, desk, softer, harder, worst):
    """What the master reads: per setting, how much of what."""
    word = {"negative": "negative", "source": "positive", "neutral": "neutral", "party": "party"}
    lines = [f"Danger {danger:g}: scripted heroes lose about {danger:g} in 10.", ""]
    for s in spec["settings"]:
        there = [e for e in spec["entities"] if e["setting"] == s["name"] and e["side"] != "party"]
        lines.append(f"{s['name']} (roads: {', '.join(f'{k} {v}' for k, v in s['links'].items())})")
        for e in there:
            for c in e["chars"]:
                n, more = c["amount"], ""
                if e["side"] != "source":
                    more = f" ({round(n * softer / desk.threat)} easier, {round(n * harder / desk.threat)} harder)"
                lines.append(f"  {word[e['side']]}: {e['name']}, {n} {c['type']}{more}")
    lines += ["", f"Any {desk.needed} of {desk.villages} places are enough before the end. "
              f"The hardest way through is won {round(10 * worst)} times in 10."]
    return "\n".join(lines)


def save(spec, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(spec, f, indent=1)
