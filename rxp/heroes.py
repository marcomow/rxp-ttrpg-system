"""Scripted heroes (and hunters) who follow the rules a player follows.

1. They know only what they have seen: what is free on entering a place, what
   they paid to perceive, and what everybody sees happen. The rest is a guess.
2. In a fight they compare harm, stealing, perceiving, hitting the blow that is
   on its way, and leaving, all on one yardstick: the share of the enemy that
   goes, plus their own share gained or lost, per tick.
3. They leave only when they are losing and survive the last hit, and only once:
   whoever follows has to be fought.
4. Outside a fight they work on the goal by gift, trade, stealing or harm. They
   rest below half, when nobody is after them and a bed still has something.

These are measuring tools, not rules.
"""
from types import SimpleNamespace

from .policies import WAIT, foes, haul, safe_max, source, thankful, travel_step, usable

TICK = 10


def knows(e, t, x, what="all"):
    return (t.name, x.name, what) in e.known


def share(game, e):
    """Telling the others in the same place is free."""
    for o in game.here(e):
        if o.side == e.side:
            e.known |= o.known


def guess(e, t, x):
    """What `e` believes about a characteristic. An unknown one is taken to be
    like the average of its own, less what was seen to be knocked off."""
    if knows(e, t, x):
        return x
    n = len(e.chars)
    return SimpleNamespace(
        amount=0 if x.amount <= 0 else max(1, round(sum(c.full for c in e.chars.values()) / n) - x.hurt),
        level=max(1, round(sum(c.level for c in e.chars.values()) / n)))


def back(c, put):
    return min(put, c.fixed + ((1 + c.variable) / 2 if c.variable else 0))


def sizes(c, top, extra=0, least=1):
    s = c.speed + extra
    out = set(range(1, c.speed + 1)) | {least} | {2 * c.speed, 3 * c.speed, s, 2 * s}
    return sorted(p for p in out if 1 <= p <= top)


def expected(game, e, t):
    """(blow, when it lands) that `t` has on its way to `e`, or else the last one
    seen, taken to come again."""
    p = game.pending.get(t.name)
    if p:
        act, due = p.act, p.due
    else:
        act = game.last.get(t.name)
        if act is None or t.chars[act["with"]].amount < act["put"]:
            return None
        due = game.tick + game.duration(t, t.chars[act["with"]], act["put"])
    return (act, due) if act["do"] in ("harm", "steal") and act["to"] == e.name else None


def options(game, e, targets, steals=True, only=None, greed=1.0, harms=True):
    """(score, action, hit per tick) for everything `e` could do to `targets`."""
    r, me = game.rules, max(1, e.total)
    for t in targets:
        xs = [x for x in t.chars.values() if x.amount > 0 and (only is None or x.name == only)]
        them = {x.name: guess(e, t, x) for x in t.chars.values()}
        total = max(1, sum(g.amount for g in them.values()))
        for c in usable(e):
            top = safe_max(game, e, c)
            for x in xs:
                g = them[x.name]
                if not knows(e, t, x, "type"):
                    # Three of five types are weak to any given one: 1.4 on average.
                    put = min(top, c.speed)
                    if put > 0:
                        hit = min(g.amount, 1.4 * put)
                        d = (game.duration(e, c, put, do="perceive") + game.duration(e, c, put)) / TICK
                        yield ((hit / total - (put - back(c, put)) / me) / d,
                               {"do": "perceive", "with": c.name, "to": t.name, "pool": x.name, "put": put}, hit / d)
                    continue
                m = r.mult(c.type, x.type)
                flying = game.pending.get(t.name)
                for do in ("harm",) * harms + ("steal",) * steals:
                    extra = g.level if do == "steal" and r.steal_time == "level" else 0
                    for put in sizes(c, top, extra, round(1 / min(1, m))):
                        hit = min(g.amount, r.round(put * m))
                        if hit < 1:
                            continue
                        # With "minus" whoever tries sees at once that it is too slow.
                        real = x if r.steal_time.startswith("minus") else g
                        d = game.duration(e, c, put, real if do == "steal" else None, do)
                        if d is None:
                            continue
                        met = 0
                        blow = expected(game, e, t) if r.same_tick == "parry" else None
                        if blow and blow[1] == game.tick + d:
                            full, theirs = hit, game.effect(t, blow[0], blow[0]["put"])
                            hit, met = max(0, hit - theirs), min(full, theirs)
                        value = (hit / total) + (met - put + back(c, put)) / me
                        if do == "steal":
                            value += greed * hit / me
                        if hit >= total:
                            value += 1
                        if (flying and flying.act.get("with") == x.name and flying.act["do"] in ("harm", "steal")
                                and knows(e, t, x) and game.tick + d < flying.due + (r.same_tick == "order" and game.order(e) < game.order(t))):
                            aim = e.chars.get(flying.act.get("pool")) if flying.act["to"] == e.name else None
                            if aim:
                                value += min(hit, flying.act["put"]) * r.mult(x.type, aim.type) / me
                        d /= TICK
                        yield (value / d, {"do": do, "with": c.name, "to": t.name, "pool": x.name, "put": put}, hit / d)


def best(game, e, targets, **kw):
    return max(options(game, e, targets, **kw), key=lambda o: o[0], default=None)


def losing(game, e, targets, rate):
    """Would `e` be out well before they are, going by what was seen so far?"""
    m = game.__dict__.setdefault("minds", {}).setdefault(e.name, {})
    hurt = sum(c.hurt for c in e.chars.values())
    since = m.setdefault("met", (game.tick, hurt))
    took, ticks = hurt - since[1], (game.tick - since[0]) / TICK
    if took <= 0 or ticks < 2:
        return False
    theirs = sum(guess(e, t, x).amount for t in targets for x in t.chars.values())
    last = took / max(1, round(ticks))
    return e.total * max(rate, 0.1) * 1.3 < theirs * (took / ticks) and e.total > 2 * last


def brain(steals=True, leaves=True, follows=False, trades=True, rests=True,
          harms=True, greed=1.0, sees_all=False):
    """`greed`: how much a stolen Resource counts next to one taken away."""
    how = dict(steals=steals, harms=harms, greed=greed)

    def policy(game, e):
        if sees_all:
            e.known |= {(o.name, x.name, w) for o in game.here(e) for x in o.chars.values() for w in ("type", "all")}
        share(game, e)
        mind = game.__dict__.setdefault("minds", {}).setdefault(e.name, {})
        near = foes(game, e)
        if near:
            o = best(game, e, near, **how)
            ways = game.world.settings[e.setting].links
            if leaves and ways and not mind.get("left") and o and losing(game, e, near, o[2]):
                mind["left"] = True
                mind["after"] = [t.name for t in near]
                return {"do": "travel", "to": min(ways, key=ways.get)}
            mind["after"] = [t.name for t in near]
            return o[1] if o and o[0] > -1 else WAIT
        mind.pop("met", None)
        if follows:
            for n in mind.get("after", ()):
                t = game.world.entities[n]
                step = t.out_at is None and travel_step(game, e.setting, t.setting)
                if step:
                    return {"do": "travel", "to": step}
            return WAIT
        if e.side != "party" and game.world.goals:
            return WAIT  # the open goals are the party's
        chased = any(game.world.entities[n].out_at is None and n in game.pending
                     and game.pending[n].act["do"] == "travel" for n in mind.get("after", ()))
        if chased:
            return WAIT  # it has to be dealt with first
        full = sum(c.full for c in e.chars.values())
        if e.total < 0.5 * full or mind.get("left") and not mind.get("rested"):
            mind["rest"] = True
        if e.total >= 0.95 * full:
            mind["rest"] = False
        if rests and mind.get("rest"):
            act = rest(game, e)
            if act:
                return act
        mind["rested"], mind["rest"] = True, False
        if thankful(game, e):
            return WAIT  # somebody is about to hand something over
        return errand(game, e, how, trades)
    return policy


def beds(game):
    return {o.setting for o in game.world.entities.values()
            if game.policies[o.name] is source and o.out_at is None and any(c.amount > 1 for c in o.chars.values())}


def rest(game, e):
    places = beds(game)
    if not places:
        return None
    if e.setting in places:
        return WAIT
    steps = [travel_step(game, e.setting, s) for s in sorted(places)]
    steps = [s for s in steps if s]
    return {"do": "travel", "to": steps[0]} if steps else None


def errand(game, e, how, trades):
    r = game.rules
    for g in sorted(game.open_goals(), key=lambda g: g.name == game.world.end):
        for name, char, op, value in g.conditions:
            t = game.world.entities[name]
            x = t.chars[char]
            if t.out_at is not None or ((x.amount <= value) if op == "<=" else (x.amount >= value)):
                continue
            if op == "<=" and trades and knows(e, t, x, "type"):
                act = trade(game, e, x.type)
                if act:
                    return act
            if t.setting != e.setting:
                step = travel_step(game, e.setting, t.setting)
                if step:
                    return {"do": "travel", "to": step}
                continue
            if op == "<=":
                o = best(game, e, [t], only=char, **how)
                if o:
                    return o[1]
                continue
            if r.giving == "effort":
                mine = sorted((c for c in e.chars.values() if c.type == x.type and c.amount > 0), key=lambda c: -c.amount)
                act = next(filter(None, (haul(game, e, c, value - x.amount, t, char) for c in mine)), None)
                if act:
                    return act
                continue
            # Enough at once for at least one to arrive.
            unit = lambda c: round(1 / min(1, r.gift_mult(c.type, x.type)))
            cs = [c for c in usable(e) if r.gift_mult(c.type, x.type) > 0 and safe_max(game, e, c) >= unit(c)]
            if cs:
                c = max(cs, key=lambda c: (r.gift_mult(c.type, x.type), c.amount))
                m = r.gift_mult(c.type, x.type)
                if any(r.gift_mult(o.type, x.type) > m for f in game.here(e) if f.side == e.side for o in usable(f)):
                    continue  # leave it to the one who has the cure
                need = max(1, -(-(value - x.amount) // m))
                put = int(min(need, max(c.speed, 2), safe_max(game, e, c)))
                return {"do": "gift", "with": c.name, "to": name, "into": char,
                        "put": max(unit(c), put - put % unit(c))}
    return WAIT


def trade(game, e, against):
    """Turn a type that is bad against `against` into one that is good."""
    r, out = game.rules, None
    for w in game.here(e):
        for want in w.accepts:
            x = w.chars[want]
            if x.amount < 1 or not any(c.type == x.type and c.speed > 0 for c in e.chars.values()):
                continue
            if r.giving == "effort":
                for c in e.chars.values():
                    worth = r.mult(x.type, against) / r.mult(c.type, against)
                    if c.type == x.type or c.amount < 1 or worth <= 1 or out and worth <= out[0]:
                        continue
                    act = haul(game, e, c, x.amount, w, want)
                    if act and game.carrier(w, x, act["much"]):
                        out = worth, {**act, "do": "exchange", "want": want}
                continue
            for c in usable(e):
                put = min(c.speed, safe_max(game, e, c))
                if c.type == x.type or put < 1 or r.round(put * r.price(c.type, x.type)) < 1:
                    continue
                worth = r.price(c.type, x.type) * r.mult(x.type, against) / r.mult(c.type, against)
                if worth > 1 and (out is None or worth > out[0]):
                    out = worth, {"do": "exchange", "with": c.name, "to": w.name, "want": want, "put": put}
    return out[1] if out else None


def named(name):
    """hero, hunter, or with switches: "hero:steals,sees_all=1,greed=0.5"
    (a bare name switches something off)."""
    kind, _, rest = name.partition(":")
    how = {"leaves": kind == "hero", "follows": kind == "hunter"}
    for item in filter(None, rest.split(",")):
        k, _, v = item.partition("=")
        how[k] = float(v) if v else False
    return brain(**how)
