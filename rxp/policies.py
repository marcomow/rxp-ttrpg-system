"""Who decides. A policy is a function (game, entity) -> action dict.

Scripted policies make big batches possible; `rxp.play` lets a person or an AI
agent take the same seat, one decision at a time.
"""
from collections import deque

WAIT = {"do": "wait"}


def foes(game, e):
    """Hostile entities in reach: any acting entity of another side."""
    return [o for o in game.here(e) if o.side not in (e.side, "source")
            and game.policies[o.name] is not None and o.total > 0]


def usable(e):
    return [c for c in e.chars.values() if c.amount > 0 and c.speed > 0]


def best_pool(game, c, target):
    """Attacker's favourite pool: best type multiplier, then the biggest."""
    pools = [x for x in target.chars.values() if x.amount > 0]
    return max(pools, key=lambda x: (game.rules.mult(c.type, x.type), x.amount))


def safe_max(game, e, c):
    """The most `e` can commit without spending itself out of play."""
    if game.rules.out_check == "before" and e.total == c.amount:
        return c.amount - 1
    return c.amount


def expected_back(rules, c, put, mult):
    back = c.fixed + ((1 + c.variable) / 2 if c.variable else 0)
    if rules.efficiency_on == "recovery":
        back *= mult
    return min(back, put)


def sizes(c, top):
    """Commitments worth weighing: whole ticks of speed, what recovery covers, all."""
    out = {k * c.speed for k in range(1, 7)}
    out |= {c.fixed, c.fixed + c.variable, top}
    return sorted(s for s in out if 1 <= s <= top)


def fight(style):
    def policy(game, e):
        targets = foes(game, e)
        if not targets:
            return WAIT
        if style == "random":
            t = game.rng.choice(targets)
            cs = [c for c in usable(e) if safe_max(game, e, c) > 0]
            if not cs:
                return WAIT
            c = game.rng.choice(cs)
            return {"do": "harm", "with": c.name, "to": t.name,
                    "pool": best_pool(game, c, t).name,
                    "put": game.rng.randint(1, safe_max(game, e, c))}
        best, choice = None, WAIT
        for t in targets:
            for c in usable(e):
                top = safe_max(game, e, c)
                if top < 1:
                    continue
                x = best_pool(game, c, t)
                m = game.rules.mult(c.type, x.type)
                if style == "allin":
                    options = [top]
                elif style == "patient":
                    options = [max(1, min(top, c.fixed))]
                elif style == "tempo":
                    options = [min(top, c.speed)]
                elif style == "heavy":
                    options = [min(top, c.speed * 3)]
                else:
                    # One tick at a time: batches showed that slower, bigger
                    # actions lose to this nearly always (docs/FINDINGS.md).
                    options = range(1, min(top, c.speed) + 1)
                for put in options:
                    s = score(game, e, c, t, x, m, put)
                    if best is None or s > best:
                        best, choice = s, {"do": "harm", "with": c.name, "to": t.name,
                                           "pool": x.name, "put": put}
        return choice
    return policy


def score(game, e, c, t, x, m, put):
    """Share of the enemy removed minus share of myself lost, per tick."""
    r = game.rules
    hit = min(x.amount, r.round(put * (m if r.efficiency_on == "effect" else 1)))
    cost = put - expected_back(r, c, put, m)
    ticks = -(-put // c.speed)
    value = hit / t.total - cost / e.total
    if hit >= t.total:
        value += 1
    return value / ticks


def travel_step(game, start, goal):
    """First step of the shortest route between two settings."""
    seen, q = {start}, deque([(start, None)])
    while q:
        at, first = q.popleft()
        if at == goal:
            return first
        for to in game.world.settings[at].links:
            if to not in seen:
                seen.add(to)
                q.append((to, first or to))
    return None


def quest(style="smart", rest_at=0.5):
    """A party member: fight what is hostile, rest when low, pursue open goals."""
    fighting = fight(style)

    def policy(game, e):
        if foes(game, e):
            return fighting(game, e)
        full = sum(c.full for c in e.chars.values())
        if e.total < rest_at * full:
            act = rest(game, e)
            if act:
                return act
        options = []
        for g in game.open_goals():
            for name, char, op, value in g.conditions:
                t = game.world.entities[name]
                x = t.chars[char]
                if t.out_at is not None:
                    continue
                if (x.amount <= value) if op == "<=" else (x.amount >= value):
                    continue
                act = work(game, e, t, x, op, value, style)
                if act:
                    far = t.setting != e.setting
                    options.append((act[0] - (0.5 if far else 0), game.rng.random(), len(options), act[1]))
        if options:
            return max(options)[3]
        return rest(game, e) or WAIT
    return policy


def work(game, e, t, x, op, value, style):
    """Best way for `e` to push one condition, as (score, action)."""
    if t.setting != e.setting:
        step = travel_step(game, e.setting, t.setting)
        return (0, {"do": "travel", "to": step}) if step else None
    r, best = game.rules, None
    for c in usable(e):
        top = safe_max(game, e, c)
        m = r.mult(c.type, x.type) if op == "<=" else r.gift_mult(c.type, x.type)
        gap = x.amount - value if op == "<=" else value - x.amount
        if top < 1:
            continue
        for put in ([max(1, min(top, c.fixed))] if style == "patient" else sizes(c, top)):
            hit = min(gap, r.round(put * (m if r.efficiency_on == "effect" else 1)))
            if hit <= 0:
                continue
            cost = put - expected_back(r, c, put, m)
            s = (hit / gap - cost / e.total) / -(-put // c.speed)
            if op == "<=":
                act = {"do": "harm", "with": c.name, "to": t.name, "pool": x.name, "put": put}
            else:
                act = {"do": "gift", "with": c.name, "to": t.name, "into": x.name, "put": put}
            if best is None or s > best[0]:
                best = (s, act)
    return best


def rest(game, e):
    """Go to the nearest source that can still help, and wait there."""
    low = [c for c in e.chars.values() if c.amount < c.full]
    helpful = {o.setting for o in game.world.entities.values()
               if o.side == "source" and o.out_at is None
               for s in o.chars.values() for c in low
               if game.rules.gift_mult(s.type, c.type) >= 1}
    if not helpful:
        return None
    if e.setting in helpful:
        return WAIT
    steps = [travel_step(game, e.setting, s) for s in sorted(helpful)]
    steps = [s for s in steps if s]
    return {"do": "travel", "to": steps[0]} if steps else None


def source(game, e):
    """A bed, a spring: gives to whoever is there and needs its type most."""
    best, choice = 0, WAIT
    for o in game.here(e):
        if o.side == "source" or o.side == e.side:
            continue
        for c in e.chars.values():
            spare = min(c.amount - 1, c.speed)
            if spare < 1:
                continue
            for x in o.chars.values():
                gap = x.full - x.amount
                m = game.rules.gift_mult(c.type, x.type)
                if gap > 0 and m >= 1 and gap / x.full > best:
                    best = gap / x.full
                    choice = {"do": "gift", "with": c.name, "to": o.name,
                              "into": x.name, "put": min(spare, gap)}
    return choice


def barter(game, e):
    """Hands Resources around at random, by gift or by trade."""
    others = [o for o in game.here(e) if o.accepts]
    mine = [c for c in usable(e) if safe_max(game, e, c) > 0]
    if not others or not mine:
        return WAIT
    t, c = game.rng.choice(others), game.rng.choice(mine)
    put = game.rng.randint(1, min(c.speed, safe_max(game, e, c)))
    if game.rng.random() < 0.5:
        return {"do": "gift", "with": c.name, "to": t.name,
                "into": game.rng.choice(list(t.chars)), "put": put}
    return {"do": "exchange", "with": c.name, "to": t.name, "want": t.accepts[0], "put": put}


NAMED = {
    "passive": None,
    "smart": fight("smart"), "patient": fight("patient"),
    "tempo": fight("tempo"), "heavy": fight("heavy"),
    "allin": fight("allin"), "random": fight("random"),
    "quest": quest("smart"), "quest_patient": quest("patient"),
    "source": source, "barter": barter,
}


def afflict(victim):
    """Something that only harms one entity: a fever, a curse, rising water."""
    def policy(game, e):
        t = game.world.entities[victim]
        if t.out_at is not None or t.setting != e.setting:
            return WAIT
        c = max(usable(e), key=lambda c: c.amount)
        top = min(safe_max(game, e, c), max(1, min(c.speed, c.fixed)))
        if top < 1:
            return WAIT
        return {"do": "harm", "with": c.name, "to": t.name,
                "pool": best_pool(game, c, t).name, "put": top}
    return policy


def make(name):
    if name.startswith("afflict:"):
        return afflict(name.split(":", 1)[1])
    if name not in NAMED:
        raise ValueError(f"unknown policy {name!r}: one of {sorted(NAMED)}")
    return NAMED[name]
