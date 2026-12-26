"""Let a person or an AI agent take a seat, one decision at a time.

The game is replayed from its seed and the list of decisions so far, so there
is no hidden state: the same decisions always give the same session.
"""
from .engine import Game, IllegalAction
from .policies import usable


class NeedDecision(Exception):
    def __init__(self, who):
        self.who = who


def seats(names, decisions):
    left = list(decisions)

    def policy(game, e):
        if not left:
            raise NeedDecision(e.name)
        return left.pop(0)
    return {n: policy for n in names}


def view(game, e):
    """What `e` may know: types and numbers only where perception allows."""
    def seen(o, c):
        d = {"characteristic": c.name}
        if c.flavor:
            d["flavor"] = c.flavor
        if (o.name, c.name, "type") in e.known:
            d["type"] = c.type
        if (o.name, c.name, "all") in e.known:
            d.update(amount=c.amount, level=c.level, speed=c.speed,
                     recovery=f"{c.fixed}+d{c.variable}" if c.variable else str(c.fixed))
        return d
    s = game.world.settings[e.setting]
    return {
        "tick": game.tick, "you": e.name, "setting": s.name, "place": s.flavor,
        "your_characteristics": [
            {"name": c.name, "type": c.type, "amount": c.amount, "full": c.full,
             "level": c.level, "speed": c.speed, "fixed": c.fixed,
             "variable": c.variable} for c in e.chars.values()],
        "xp": e.xp,
        "here": [{"name": o.name, "flavor": o.flavor, "trades": list(o.accepts),
                  "in_flight": o.name in game.pending,
                  "characteristics": [seen(o, c) for c in o.chars.values()]}
                 for o in game.here(e)],
        "ways_out": s.links,
        "open_goals": [{"goal": g.name, "conditions": g.conditions}
                       for g in game.open_goals()],
        "can_use": [c.name for c in usable(e)],
        "actions": ["harm: with, to, pool, put", "gift: with, to, into, put",
                    "exchange: with, to, want, put", "perceive: with, to, pool, put",
                    "travel: to", "wait"],
    }


def step(spec, rules, seed, names, decisions):
    """Replay `decisions`. Returns ("decide", view, log), ("done", result, log)
    or ("illegal", reason, log) when the last decision breaks a rule."""
    g = Game(spec, rules, seed, seats(names, decisions), log=True)
    try:
        res = g.run()
        return "done", res, g.log
    except NeedDecision as need:
        return "decide", view(g, g.world.entities[need.who]), g.log
    except IllegalAction as why:
        return "illegal", str(why), g.log
