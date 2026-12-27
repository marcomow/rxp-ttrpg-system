"""Who decides. A policy is a function (game, entity) -> action dict.

Scripted policies make big batches possible; `rxp.play` lets a person or an AI
agent take the same seat, one decision at a time.
"""
from collections import deque

WAIT = {"do": "wait"}


def foes(game, e):
    """Hostile entities in reach: any acting entity of another side, except
    those who mean no harm and what only troubles somebody else."""
    return [o for o in game.here(e) if o.side not in (e.side, "source")
            and game.policies[o.name] is not None and o.total > 0
            and not getattr(game.policies[o.name], "peaceful", False)
            # An illness is only a foe to those who care for the ill: a negative
            # entity doesn't cure the dragon of its hunger.
            and (o.on is None or e.side != "negative" and game.world.entities[o.on].side == e.side)]


def usable(e):
    return [c for c in e.chars.values() if c.amount > 0 and c.speed > 0
            and e.free in (None, c.name)]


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


def flow(game, e, c):
    """The most that lands within one local tick (or one unit of its speed)."""
    if not game.rate:
        return c.speed
    span = max(c.per, game.local(e) if game.rules.zoom_out == "lump" else 1)
    return max(1, c.speed * span // c.per)


def gain(game, e, c, put, mult):
    """(expected recovery, time) of one action, time in local or own units."""
    if not game.rate:
        return expected_back(game.rules, c, put, mult), -(-put // c.speed)
    d = game.duration(e, c, put)
    share = d / c.recover_per
    if not game.rules.recover_per_tick:
        share = min(1, share)
    roll = c.fixed + ((1 + c.variable) / 2 if c.variable else 0)
    return min(roll * share, put), d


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
                    options = [min(top, flow(game, e, c))]
                elif style == "heavy":
                    options = [min(top, flow(game, e, c) * 3)]
                else:
                    # One tick at a time: batches showed that slower, bigger
                    # actions lose to this nearly always (docs/FINDINGS.md).
                    options = range(1, min(top, flow(game, e, c)) + 1)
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
    back, ticks = gain(game, e, c, put, m)
    cost = put - back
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
            back, ticks = gain(game, e, c, put, m)
            s = (hit / gap - (put - back) / e.total) / ticks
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


def haul(game, e, x, n, to, into):
    """The best way for `e` to give up to `n` of `x`, with "effort": one tick's
    effort, or enough for one to arrive, and never everything it has."""
    best = None
    for c in usable(e):
        m, one = game.rules.mult(c.type, x.type), game.effort(c, x.type, 1)
        for put in range(min(game.effort(c, x.type, n), max(c.speed, one)), 0, -1):
            moves = min(n, game.rules.round(put * m))
            fits = put + moves <= x.amount if c is x else put <= c.amount and moves <= x.amount
            if moves >= 1 and fits and e.total - put - moves >= 1:
                if best is None or (m, c.amount) > best[0]:
                    best = (m, c.amount), {"do": "gift", "with": c.name, "from": x.name, "to": to.name,
                                           "into": into, "put": put, "much": moves}
                break
    return best and best[1]


def source(game, e):
    """A bed, a spring: gives to whoever is there and needs its type most."""
    if game.rules.giving == "effort":
        best, choice = 0, WAIT
        for o in game.here(e):
            if o.side == "source" or o.side == e.side:
                continue
            for c in e.chars.values():
                for x in o.chars.values():
                    gap = x.full - x.amount
                    if x.type == c.type and gap > 0 and gap / x.full > best:
                        act = haul(game, e, c, gap, o, x.name)
                        if act:
                            best, choice = gap / x.full, act
        return choice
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


def driven(game, e):
    """PROPOSAL: a special entity plays itself. It answers whoever attacks it,
    then works on its first unmet goal. With all goals met it leaves everybody
    alone, so it needs no master to decide what it does."""
    enemy = game.world.entities.get(e.hit_by)
    if enemy and enemy.on is None and enemy.out_at is None and enemy.setting == e.setting:
        act = strike(game, e, [enemy])
        if act is not WAIT:
            return act
    for name, char, op, value in e.goals:
        t = game.world.entities[name]
        x = t.chars[char]
        if op == ">=" and t is not e:
            # Something it wants to keep: fight whoever takes from it.
            act = guard(game, e)
            if act is not WAIT:
                return act
        if t.out_at is not None or ((x.amount <= value) if op == "<=" else (x.amount >= value)):
            continue
        if t is e:
            # It can't feed itself: go to whoever gives.
            for o in game.world.entities.values():
                if getattr(game.policies[o.name], "feeds", None) == e.name and o.out_at is None:
                    if o.setting == e.setting:
                        return WAIT
                    step = travel_step(game, e.setting, o.setting)
                    if step:
                        return {"do": "travel", "to": step}
            continue
        act = work(game, e, t, x, op, value, "smart")
        if act:
            return act[1]
    return WAIT


def keeper(game, e):
    """Goal-driven, and known to mean no harm to people: heroes leave it alone."""
    return driven(game, e)


keeper.peaceful = True


def strike(game, e, targets, put=None):
    """Full speed at the first target, with the best type for it."""
    for t in targets:
        cs = [c for c in usable(e) if safe_max(game, e, c) > 0]
        if cs:
            c = max(cs, key=lambda c: (game.rules.mult(c.type, best_pool(game, c, t).type)
                                       * min(c.speed, c.amount)))
            return {"do": "harm", "with": c.name, "to": t.name,
                    "pool": best_pool(game, c, t).name,
                    "put": min(put or c.speed, safe_max(game, e, c))}
    return WAIT


def nature(who, foe=True):
    """An entity without goals does one thing to whoever is in its setting.

    anyone: a different victim by chance. strongest / weakest: by Resources.
    foe=False: nobody fights it (weather); people try to get through it.
    """
    def policy(game, e):
        near = [o for o in game.here(e) if o.side != e.side and o.total > 0 and o.on is None]
        if not near:
            return WAIT
        t = (game.rng.choice(near) if who == "anyone" else
             max(near, key=lambda o: o.total) if who == "strongest" else
             min(near, key=lambda o: o.total))
        return strike(game, e, [t])
    policy.peaceful = not foe
    return policy


def attacker(game, e):
    """Goes for anybody of another side, whether they mean harm or not."""
    return strike(game, e, [o for o in game.here(e) if o.side != e.side and o.total > 0][:1])


def guard(game, e):
    """Fights only whoever has harmed or eaten from its own side."""
    near = [o for o in game.here(e) if o.side != e.side and o.total > 0 and (
        any(f.side == e.side and f.hit_by == o.name for f in game.world.entities.values())
        or any(getattr(game.policies[f.name], "feeds", None) == o.name for f in game.here(e)))]
    return strike(game, e, near[:1])


guard.peaceful = True


def in_turn(foe=False):
    """Harms everybody around it, one after the other, so nobody picks."""
    def policy(game, e):
        near = sorted((o for o in game.here(e) if o.side != e.side and o.total > 0 and o.on is None),
                      key=lambda o: (o.lost, game.order(o)))
        return strike(game, e, near[:1])
    policy.peaceful = not foe
    return policy


def neutral(leaves_below=0.5):
    """Harms nobody first. Answers whoever harms it, and leaves once it
    is down to that share of its full Resources."""
    def policy(game, e):
        if e.hit_by is None:
            return WAIT
        ways = list(game.world.settings[e.setting].links)
        if e.total < leaves_below * sum(c.full for c in e.chars.values()) and ways:
            e.hit_by = None
            return {"do": "travel", "to": ways[0]}
        t = game.world.entities[e.hit_by]
        if t.out_at is None and t.setting == e.setting:
            return strike(game, e, [t])
        return WAIT
    policy.peaceful = True
    return policy


def feed(who):
    """Prey: whoever hunts it takes from it, until nothing is left."""
    def policy(game, e):
        t = game.world.entities[who]
        c = next(iter(e.chars.values()))
        if t.setting != e.setting or t.out_at is not None:
            return WAIT
        for x in t.chars.values():
            gap = x.full - x.amount
            if x.type == c.type and gap > 0:
                return {"do": "gift", "with": c.name, "to": who, "into": x.name,
                        "put": min(gap, c.speed, c.amount)}
        return WAIT
    policy.peaceful, policy.feeds = True, who
    return policy


def won_over(muster, shy=False):
    """An ordinary person: does nothing until won over, then waits until
    `muster` people have joined and goes on the quest. A shy one goes home as
    soon as somebody who was won over like them dies."""
    going = quest("smart")

    def policy(game, e):
        if e.side != "party":
            return WAIT
        if shy and any(o.joins and o.out_at is not None for o in game.world.entities.values()):
            e.side = "farmers"
            step = next(iter(game.world.settings[e.setting].links), None)
            return {"do": "travel", "to": step} if step else WAIT
        return going(game, e) if gathered(game) >= muster else WAIT
    policy.peaceful = True
    return policy


def gathered(game):
    """How many people were won over so far (the dead count)."""
    return sum(o.side == "party" and o.joins is not None for o in game.world.entities.values())


def recruit(muster):
    """A hero who wins people over, one after another, before the quest."""
    going = quest("smart")

    def policy(game, e):
        if foes(game, e):
            return going(game, e)
        if gathered(game) < muster:
            left = [o for o in game.world.entities.values()
                    if o.joins and o.side != "party" and o.out_at is None]
            for t in left:
                char, op, value = t.joins
                x = t.chars[char]
                if op == ">=":
                    # Wages: the exact sum, in the kind of Resource they want.
                    owed = value - x.amount
                    c = next((c for c in usable(e) if c.type == x.type), None)
                    put = min(owed, c.speed, safe_max(game, e, c)) if c else 0
                    if put > 0 and t.setting == e.setting:
                        return {"do": "gift", "with": c.name, "to": t.name, "into": char, "put": put}
                    continue
                act = work(game, e, t, x, op, value, "patient")
                if act:
                    return act[1]
            if left:
                return WAIT  # somebody else is still paying; go together
        return going(game, e)
    return policy


def hands_over(goal, item):
    """Positive, once a goal is met: hands an item to the weakest hero there."""
    def policy(game, e):
        c = e.chars.get(item)
        near = [o for o in game.here(e) if o.side == "party" and o.total > 0]
        g = game.world.goals.get(goal)
        if c is None or g is None or g.met_at is None or not near:
            return WAIT
        return {"do": "gift", "with": item, "to": min(near, key=lambda o: (o.total, o.name)).name,
                "put": c.amount, "whole": True}
    policy.peaceful, policy.goal, policy.item = True, goal, item
    return policy


def cures(goal, item, who, into):
    """Positive, once a goal is met: spends its own `item` on somebody."""
    def policy(game, e):
        c, g, t = e.chars[item], game.world.goals[goal], game.world.entities[who]
        if game.rules.giving == "effort":
            ready = g.met_at is not None and t.setting == e.setting
            return ready and haul(game, e, c, c.amount, t, into) or WAIT
        put = min(c.amount, c.speed)
        if g.met_at is None or put < 1 or t.setting != e.setting:
            return WAIT
        return {"do": "gift", "with": item, "to": who, "into": into, "put": put}
    policy.peaceful = True
    return policy


def thanks(trouble):
    """Positive, once its trouble is over: gives all it has to a hero there."""
    def policy(game, e):
        if game.world.entities[trouble].total > 0:
            return WAIT
        c = next(iter(e.chars.values()))
        near = [(x.amount - x.full, o.name, x.name) for o in game.here(e) if o.side == "party"
                for x in o.chars.values() if x.type == c.type]
        if not near or c.amount < 1:
            return WAIT
        _, who, into = min(near)
        return {"do": "gift", "with": c.name, "to": who, "into": into, "put": c.amount}
    policy.peaceful, policy.trouble = True, trouble
    return policy


def thankful(game, e):
    """Somebody here is about to give the party something."""
    for o in game.here(e):
        trouble = getattr(game.policies[o.name], "trouble", None)
        goal = game.world.goals.get(getattr(game.policies[o.name], "goal", None))
        if goal and goal.met_at is not None and game.policies[o.name].item in o.chars:
            return True
        if trouble and o.total > 0 and game.world.entities[trouble].total <= 0:
            types = {c.type for c in o.chars.values()}
            if any(h.side == "party" and types & {c.type for c in h.chars.values()}
                   for h in [e, *game.here(e)]):
                return True
    return False


def band(style="smart", rest_below=0.6, rested=0.95, flees_below=0):
    """Heroes who stay together: one shared route, one shared rest. With
    `flees_below`, all leave a fight once one of them is that low."""
    fighting = fight(style)

    def policy(game, e):
        us = [o for o in game.world.entities.values() if o.side == "party" and o.out_at is None]
        plan = game.__dict__.setdefault("plan", {})
        if foes(game, e):
            if any(o.total < flees_below * sum(c.full for c in o.chars.values()) for o in us):
                plan["rest"] = True
            beds = sorted({o.setting for o in game.world.entities.values() if game.policies[o.name] is source})
            step = flees_below and plan.get("rest") and beds and travel_step(game, e.setting, beds[0])
            return {"do": "travel", "to": step} if step else fighting(game, e)
        # Who has left can't be thanked any more; "stay" still reaches them.
        if (game.rules.leaving != "stay" or e.plan) and thankful(game, e):
            return WAIT
        if any(o.name in game.pending and game.pending[o.name].act.get("to") == e.setting
               and game.pending[o.name].act["do"] == "travel" for o in us):
            return WAIT  # somebody is about to arrive here
        shape = (sum(min(c.amount, c.full) for o in us for c in o.chars.values())
                 / sum(c.full for o in us for c in o.chars.values()))
        if shape < rest_below:
            plan["rest"] = True
        elif shape >= rested:
            plan["rest"] = False
        if plan.get("rest"):
            places = sorted({o.setting for o in game.world.entities.values()
                             if game.policies[o.name] is source})
            if places:
                step = travel_step(game, e.setting, places[0])
                return {"do": "travel", "to": step} if step else WAIT
        goals = game.open_goals()
        order = plan.setdefault("order", {})
        for g in goals:
            order.setdefault(g.name, game.rng.random())
        # Enough help found: on to whatever the rest was for.
        end = [g for g in goals if g.name == game.world.end]
        for g in end or sorted(goals, key=lambda g: order[g.name]):
            for name, char, op, value in g.conditions:
                t = game.world.entities[name]
                if t.out_at is None and (t.chars[char].amount > value if op == "<="
                                         else t.chars[char].amount < value):
                    act = work(game, e, t, t.chars[char], op, value, style)
                    if act:
                        return act[1]
        return WAIT
    return policy


NAMED = {
    "passive": None,
    "smart": fight("smart"), "patient": fight("patient"),
    "tempo": fight("tempo"), "heavy": fight("heavy"),
    "allin": fight("allin"), "random": fight("random"),
    "quest": quest("smart"), "quest_patient": quest("patient"),
    # The three stances of an entity without goals. Neutral never acts:
    # it can still be traded with, persuaded or harmed.
    "negative": nature("anyone"), "positive": source, "neutral": None,
    # Weather: negative, but nobody can fight it.
    "storm": nature("anyone", foe=False), "storm_in_turn": in_turn(),
    "guard": guard, "keeper": keeper, "attacker": attacker, "bystander": neutral(0),
    "band": band(), "band_wary": band(flees_below=0.4), "band_patient": band("patient"),
    "band_tired": band(rest_below=0.3), "band_random": band("random"), "source": source, "barter": barter, "driven": driven,
}


def afflict(victim):
    """Something that only harms one entity: a fever, a curse, rising water.
    "Dragon/body" names the characteristic it eats at."""
    victim, _, part = victim.partition("/")

    def policy(game, e):
        t = game.world.entities[victim]
        if t.out_at is not None or t.setting != e.setting:
            return WAIT
        c = max(usable(e), key=lambda c: c.amount)
        top = min(safe_max(game, e, c), max(1, min(c.speed, c.fixed)))
        if top < 1:
            return WAIT
        return {"do": "harm", "with": c.name, "to": t.name,
                "pool": part or best_pool(game, c, t).name, "put": top}
    return policy


def make(name):
    if name.split(":")[0] in ("hero", "hunter"):
        from .heroes import named
        return named(name)
    if name.startswith("afflict:"):
        return afflict(name.split(":", 1)[1])
    kind, _, arg = name.partition(":")
    if arg:
        return {"nature": nature, "thanks": thanks, "hands_over": lambda a: hands_over(*a.split("/", 1)), "cures": lambda a: cures(*a.split("/")), "defend": lambda x: neutral(float(x)), "weather": lambda who: nature(who, foe=False), "feed": feed,
                "won_over": lambda n: won_over(int(n)),
                "shy": lambda n: won_over(int(n), shy=True),
                "recruit": lambda n: recruit(int(n))}[kind](arg)
    if name not in NAMED:
        raise ValueError(f"unknown policy {name!r}: one of {sorted(NAMED)}")
    return NAMED[name]
