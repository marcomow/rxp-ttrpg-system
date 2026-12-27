"""Entities, characteristics, settings and goals, built from plain dicts/JSON."""
import json


class Characteristic:
    __slots__ = ("name", "type", "amount", "level", "fixed", "variable",
                 "speed", "full", "refill", "refill_every", "flavor",
                 "per", "recover_per", "owed", "window", "closed", "paid", "hurt")

    def __init__(self, name, type, amount, level=1, fixed=0, variable=0,
                 speed=1, full=None, refill=0, refill_every=0, flavor="",
                 per=10, recover_per=None, paid=None):
        self.name, self.type, self.amount, self.level = name, type, amount, level
        self.fixed, self.variable, self.speed = fixed, variable, speed
        self.full = amount if full is None else full
        # A source (bed, spring) refills by the clock: proposed, not in the rules.
        self.refill, self.refill_every = refill, refill_every
        self.flavor = flavor
        # Trial (rules.clock == "rate"): speed is so many Resources per `per`
        # micro ticks, recovery comes once per `recover_per` micro ticks.
        self.per, self.recover_per = per, recover_per or per
        # XP spent on each property, for characteristics made by `build`.
        self.paid = dict(paid or {})
        # Spent since the last recovery, and when that stretch began.
        self.owed, self.window, self.closed = 0, None, 0
        self.hurt = 0  # taken by others so far; everybody can see that


class Entity:
    __slots__ = ("name", "side", "setting", "chars", "policy", "accepts",
                 "initiative", "growth", "xp", "xp_total", "lost", "gained",
                 "spent", "out_at", "flavor", "known", "scale",
                 "goals", "on", "joins", "hit_by", "parallel", "free", "left", "plan")

    def __init__(self, name, chars, side=None, setting="here", policy="passive",
                 accepts=(), initiative=0, growth=(), flavor="", scale=None,
                 goals=(), on=None, joins=None, parallel=False,
                 plan=(), spare=0):
        self.name = name
        self.side = side if side is not None else name
        self.setting, self.policy = setting, policy
        self.chars = {c["name"]: Characteristic(**c) for c in chars}
        # Characteristics this entity is willing to trade away.
        self.accepts = tuple(accepts)
        self.initiative, self.flavor = initiative, flavor
        # Its own tick size, for things that run by the clock (a fever).
        self.scale = scale
        # PROPOSAL: special entities have goal states of their own, in order of
        # importance, written like campaign conditions.
        self.goals = [tuple(g) for g in goals]
        # Tied to another entity and always in the same place (an illness).
        self.on = on
        # Its own condition [characteristic, op, value] for changing sides.
        self.joins = tuple(joins) if joins else None
        self.hit_by = None
        # TRIAL: a pack. Every characteristic acts for itself, all at once.
        # `free` is the one that is choosing right now.
        self.parallel, self.free = parallel, None
        # Repeating plan of advancements: [["sword", "fixed"], ["sword", "speed"]]
        self.growth = [tuple(g) for g in growth]
        # What to buy with XP during play (see `build.choose`); a player decides alone.
        self.plan = plan
        self.xp = self.xp_total = self.lost = self.gained = self.spent = 0
        self.xp = spare
        self.out_at = None
        self.left = None  # (from where, when, what may still hit) on the road
        self.known = set()

    @property
    def total(self):
        return sum(c.amount for c in self.chars.values())


class Setting:
    """A place. `scale` is how many world ticks one local tick lasts."""
    __slots__ = ("name", "parent", "links", "scale", "flavor")

    def __init__(self, name, parent=None, links=None, scale=1, flavor=""):
        self.name, self.parent, self.links = name, parent, dict(links or {})
        self.scale, self.flavor = scale, flavor


class Goal:
    """A state of the world: its own conditions plus the goals it builds on.

    dependent: `needs` lists goals that must be met first.
    codependent: `needs` with `any_of: 3` asks for any 3 of them.
    independent: no `needs`.
    """
    __slots__ = ("name", "conditions", "needs", "any_of", "met_at")

    def __init__(self, name, conditions=(), needs=(), any_of=None):
        self.name, self.needs = name, tuple(needs)
        self.conditions = [tuple(c) for c in conditions]
        self.any_of = len(self.needs) if any_of is None else any_of
        self.met_at = None


class World:
    def __init__(self, spec):
        self.settings = {s["name"]: Setting(**s) for s in
                         spec.get("settings", [{"name": "here"}])}
        self.entities = {}
        for e in spec["entities"]:
            e = dict(e)
            count = e.pop("count", 1)
            for i in range(count):
                name = e["name"] if count == 1 else f"{e['name']} {i + 1}"
                self.entities[name] = Entity(**{**e, "name": name,
                                                "side": e.get("side", e["name"])})
        self.goals = {g["name"]: Goal(**g) for g in spec.get("goals", [])}
        self.end = spec.get("end")
        self.max_ticks = spec.get("max_ticks", 1000)
        self._check()

    def _check(self):
        for e in self.entities.values():
            if e.setting not in self.settings:
                raise ValueError(f"{e.name} is in unknown setting {e.setting!r}")
        for s in self.settings.values():
            for to in s.links:
                if to not in self.settings:
                    raise ValueError(f"{s.name} links to unknown setting {to!r}")
        for g in self.goals.values():
            for n in g.needs:
                if n not in self.goals:
                    raise ValueError(f"goal {g.name} needs unknown goal {n!r}")
            for ent, char, op, _ in g.conditions:
                if ent not in self.entities or char not in self.entities[ent].chars:
                    raise ValueError(f"goal {g.name}: no {char!r} on {ent!r}")
                if op not in ("<=", ">="):
                    raise ValueError(f"goal {g.name}: unknown comparison {op!r}")
        if self.end is not None and self.end not in self.goals:
            raise ValueError(f"unknown end goal {self.end!r}")

    def inside(self, setting, root):
        while setting is not None:
            if setting == root:
                return True
            setting = self.settings[setting].parent
        return False

    def budget(self, setting):
        """Resources per type in a setting and everything nested in it."""
        out = {}
        for e in self.entities.values():
            if self.inside(e.setting, setting):
                for c in e.chars.values():
                    out[c.type] = out.get(c.type, 0) + c.amount
        return out


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)
