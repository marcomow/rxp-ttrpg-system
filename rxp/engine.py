"""The game loop: one shared timeline, resolved tick by tick.

On each tick: sources refill, due actions land in initiative order, entities
with nothing left go out, the actors that landed recover, goals are checked,
and whoever is idle declares the next action. Same spec + rules + seed always
gives the same game.
"""
import math
import random

from .rules import TIMES
from .build import OPEN_COST, OPEN_WITH, choose, price
from .model import Characteristic, World

TICK = 10
INTERACTIONS = ("harm", "gift", "exchange", "perceive", "steal")


class IllegalAction(ValueError):
    pass


class Pending:
    __slots__ = ("actor", "act", "due", "start")

    def __init__(self, actor, act, due, start=0):
        self.actor, self.act, self.due, self.start = actor, act, due, start


class Game:
    def __init__(self, spec, rules, seed=0, policies=None, log=False):
        from .policies import make
        self.world, self.rules = World(spec), rules
        self._met, self._ready = {}, {}
        self.last = {}  # everybody's last blow, seen by all
        self.did = {}  # (who, what): how often it was declared
        self.rng = random.Random(seed)
        self.tick = 0
        self.pending = {}
        self.rate = rules.clock == "rate"
        self.orders = {}  # what everybody last decided, for fast forward
        self.log = [] if log else None
        self._partners = []  # the other side of a trade recovers too
        self.created = {"recovery": 0, "refill": 0, "interaction": 0, "burned": 0}
        self.policies = {}
        for e in self.world.entities.values():
            p = (policies or {}).get(e.name, e.policy)
            self.policies[e.name] = make(p) if isinstance(p, str) else p
        self._tiebreak = {n: self.rng.random() for n in self.world.entities}
        self._movers = [n for n, p in self.policies.items() if p is not None]
        self._undecided = [e for e in self.world.entities.values() if e.joins]
        self._sources = [(e, c) for e in self.world.entities.values()
                         for c in e.chars.values() if c.refill_every and not rules.finite_sources]
        for n in self._movers:
            self._see(self.world.entities[n])

    # ---- queries -------------------------------------------------------
    def note(self, text):
        if self.log is not None:
            self.log.append((self.tick, text))

    def here(self, e):
        return [o for o in self.world.entities.values()
                if o is not e and o.setting == e.setting and o.out_at is None]

    def order(self, e):
        if self.rules.initiative == "total":
            return (-e.total, -sum(c.speed for c in e.chars.values()), self._tiebreak[e.name])
        return (-e.initiative, -e.total, self._tiebreak[e.name])

    def open_goals(self):
        g = self.world.goals
        return [x for x in g.values() if x.met_at is None
                and sum(g[n].met_at is not None for n in x.needs) >= x.any_of]

    def _see(self, e):
        """Free perception on entering a setting: same type, level >= target."""
        for o in self.here(e):
            self._glance(e, o)
            if self.rules.must_perceive:
                self._glance(o, e)

    @staticmethod
    def _glance(e, o):
        for c in o.chars.values():
            same = [m.level for m in e.chars.values() if m.type == c.type]
            if same:
                e.known.add((o.name, c.name, "type"))
                if max(same) >= c.level:
                    e.known.add((o.name, c.name, "all"))

    def local(self, e):
        """World ticks in one local tick of `e`."""
        return e.scale or self.world.settings[e.setting].scale

    def duration(self, e, c, put, stolen=None, do="harm"):
        """World ticks until `put` lands. `stolen`: the characteristic to steal from."""
        units = math.ceil(put / c.speed)
        if self.rules.giving == "effort":
            return units * TIMES[do] * c.per
        if stolen is not None:
            how = self.rules.steal_time
            slow = c.speed - stolen.level
            if how == "minus_1":
                slow = max(1, slow)
            if how in ("minus", "minus_1"):
                return math.ceil(put / slow) * c.per if slow > 0 else None
            units = {"double": 2 * units, "level_slows": units + stolen.level, "same": units,
                     "level": math.ceil(put / (c.speed + stolen.level))}[how]
        if not self.rate:
            return units * self.local(e)
        if self.rules.whole_units or stolen is not None:
            return units * c.per
        n = max(1, math.ceil(put * c.per / c.speed))
        if self.rules.zoom_out == "lump":
            size = self.local(e)
            n = math.ceil(n / size) * size
        return n

    # ---- declaring -----------------------------------------------------
    def declare(self, e, act):
        do = act.get("do")
        if do == "wait":
            return
        if do == "travel":
            links = self.world.settings[e.setting].links
            if act["to"] not in links:
                raise IllegalAction(f"no way from {e.setting} to {act['to']}")
            self.pending[e.name] = Pending(e, act, self.tick + max(1, links[act["to"]]))
            if self.rules.leaving != "stay":
                self._set_off(e)
            return
        if do not in INTERACTIONS:
            raise IllegalAction(f"unknown action {do!r}")
        c, put = e.chars.get(act.get("with")), act.get("put")
        if c is None:
            raise IllegalAction(f"{e.name} has no {act.get('with')!r}")
        if not isinstance(put, int) or not 1 <= put <= c.amount:
            raise IllegalAction(f"{e.name} can put 1 to {c.amount} {c.name}, not {put}")
        if c.speed < 1:
            raise IllegalAction(f"{c.name} has no speed")
        t = self.world.entities.get(act.get("to"))
        if t is None or t is e or t.setting != e.setting or t.out_at is not None:
            raise IllegalAction(f"{act.get('to')!r} can't be reached")
        if act.get("whole"):
            if do != "gift" or put != c.amount:
                raise IllegalAction("only a gift can hand over a whole characteristic, with all it holds")
            self.pending[e.name] = Pending(e, act, self.tick + self.duration(e, c, 1, do=do), self.tick)
            return
        need = {"gift": "into", "exchange": "want", "perceive": "pool", "steal": "pool"}.get(do)
        if do == "gift" and self.rules.opens_empty:
            need = None
        if need and act.get(need) not in t.chars:
            raise IllegalAction(f"{do} needs {need!r}: one of {list(t.chars)}")
        if do == "harm" and act.get("pool") is not None and act["pool"] not in t.chars:
            raise IllegalAction(f"{t.name} has no {act['pool']!r}")
        if do == "exchange" and act["want"] not in t.accepts:
            raise IllegalAction(f"{t.name} doesn't trade {act['want']!r}")
        stolen = t.chars[act["pool"]] if do == "steal" else None
        lasts = self.duration(e, c, put, stolen, do)
        if lasts is None:
            raise IllegalAction(f"{c.name} is too slow to steal {act['pool']}")
        if do == "exchange" and self.rules.giving == "effort":
            # Two gives that land together, once the slower one is ready.
            found = self.carrier(t, t.chars[act["want"]], act["much"])
            if found is None:
                raise IllegalAction(f"{t.name} can't hand that over")
            lasts = max(lasts, self.duration(t, *found, do=do))
        self.pending[e.name] = Pending(e, act, self.tick + lasts, self.tick)

    def effort(self, c, kind, n):
        """What it takes `c` to move `n` of `kind`."""
        return math.ceil(n / self.rules.mult(c.type, kind) - 1e-9)

    def carrier(self, e, x, n):
        """(characteristic, effort) with which `e` moves `n` out of `x` best."""
        best = None
        for c in e.chars.values():
            if c.speed < 1:
                continue
            put, m = self.effort(c, x.type, n), self.rules.mult(c.type, x.type)
            if x.amount >= n and put <= c.amount - (n if c is x else 0) and (best is None or (m, c.amount) > best[0]):
                best = (m, c.amount), c, put
        return best and best[1:]

    def _set_off(self, e):
        """On the road nobody new can reach `e`: a place of its own."""
        from .model import Setting
        road = f"the road ({e.name})"
        self.world.settings[road] = Setting(road, scale=self.local(e))
        e.left = (e.setting, self.tick, {"one": 1, "in_flight": 10 ** 9, "gone": 0}[self.rules.leaving])
        for o in self.world.entities.values():
            if o is e or o.on == e.name:
                o.setting = road

    def _parting(self, p, t):
        """Was this blow already on its way when `t` left?"""
        if t.left is None or p.act["do"] not in ("harm", "steal"):
            return False
        start, when, blows = t.left
        if p.actor.setting != start or p.start > when or blows < 1:
            return False
        t.left = (start, when, blows - 1)
        return True

    # ---- landing -------------------------------------------------------
    def _land(self, p):
        """Resolve one action. Returns (characteristic, spent, multiplier) or None."""
        e, act = p.actor, p.act
        if act["do"] == "travel":
            e.setting, e.left = act["to"], None
            for o in self.world.entities.values():
                if o.on == e.name:
                    o.setting = e.setting
            self._see(e)
            self.note(f"{e.name} arrives at {e.setting}")
            return None
        c = e.chars[act["with"]]
        t = self.world.entities[act["to"]]
        put = min(act["put"], c.amount)
        if self.rules.same_tick != "order" and act["do"] in ("harm", "steal"):
            put = self._ready.get(e.name, put)
        if put <= 0 or t.out_at is not None or t.setting != e.setting and not self._parting(p, t):
            self.note(f"{e.name}'s action fails")
            return None
        if act["do"] == "harm" and t.side == e.side:
            # Won over while the blow was on its way: nobody finishes it.
            return None
        if self.rules.must_perceive and act["do"] in ("harm", "steal"):
            x = t.chars[act["pool"]] if act.get("pool") else self._pool(t, c, act, set())
            if x is None or x.amount <= 0:
                self.note(f"{e.name}'s action finds nothing left")
                return None
            act = {**act, "pool": x.name}
            if (t.name, x.name, "type") not in e.known:
                return self._perceive(e, c, t, put, act)
        if self.rules.giving == "effort" and act["do"] in ("gift", "exchange") and not act.get("whole"):
            return self._give(e, c, t, put, act) if act["do"] == "gift" else self._two_gives(e, c, t, put, act)
        return getattr(self, "_" + act["do"])(e, c, t, put, act)

    def _spend(self, e, c, n):
        c.amount -= n
        e.spent += n

    def effect(self, e, act, put):
        """What a blow would remove, before anything meets it. 0: it only perceives."""
        t, c = self.world.entities[act["to"]], e.chars[act["with"]]
        x = t.chars.get(act.get("pool"))
        if x is None or (t.name, x.name, "type") not in e.known:
            return 0
        return self.rules.round(put * self.rules.mult(c.type, x.type))

    def _parry(self, due):
        """Two who strike each other on the same tick: {who: what meets their blow}."""
        blows = {p.actor.name: p for p in due if p.act["do"] in ("harm", "steal") and p.actor.out_at is None}
        out = {}
        for n, p in blows.items():
            o = blows.get(p.act["to"])
            if o and o.act["to"] == n:
                out[n] = self.effect(o.actor, o.act, self._ready[o.actor.name])
        return out

    def _drain(self, t, x, hit):
        """Take `hit` out of a characteristic, committed Resources first."""
        x.amount -= hit
        x.hurt += hit
        p = self.pending.get(t.name)
        if self.rules.committed_first and p and p.act.get("with") == x.name:
            p.act = {**p.act, "put": max(0, p.act["put"] - hit)}

    def _pool(self, t, c, act, tried):
        left = [x for x in t.chars.values() if x.amount > 0 and x.name not in tried]
        if not left:
            return None
        how = self.rules.harm_pool
        if how == "in_flight" and t.name in self.pending and not tried:
            busy = self.pending[t.name].act.get("with")
            for x in left:
                if x.name == busy:
                    return x
        if how == "defender":
            return min(left, key=lambda x: (self.rules.mult(c.type, x.type), -x.amount))
        for x in left:
            if x.name == act.get("pool"):
                return x
        return max(left, key=lambda x: (self.rules.mult(c.type, x.type), x.amount))

    def _harm(self, e, c, t, put, act):
        r, tried, power, dealt, first = self.rules, set(), float(put), 0, None
        put = min(put, c.amount)
        self._spend(e, c, put)
        while power > 0:
            x = self._pool(t, c, act, tried)
            if x is None:
                break
            m = r.mult(c.type, x.type)
            if first is None:
                first = m
            eff = m if r.efficiency_on == "effect" else 1.0
            guard = x.level if r.level_guards else 0
            hit = min(x.amount, max(0, r.round(power * eff) - guard - self._met.get(e.name, 0)))
            self._drain(t, x, hit)
            dealt += hit
            tried.add(x.name)
            e.known.add((t.name, x.name, "type"))
            power -= (hit + guard) / eff
            if not r.spill or x.amount > 0:
                break
        self._lose(t, dealt)
        t.hit_by = e.name
        self.created["burned"] -= put + dealt
        self.note(f"{e.name} puts {put} {c.name} on {t.name}: -{dealt} (left {t.total})")
        return c, put, first if first is not None else 1.0

    def _steal(self, e, c, t, put, act):
        """TRIAL: what harm would remove goes to the thief. Spending teaches,
        what moves doesn't."""
        x = t.chars[act["pool"]]
        m = self.rules.mult(c.type, x.type)
        hit = min(x.amount, max(0, self.rules.round(put * m) - self._met.get(e.name, 0)))
        put = min(put, c.amount)
        self._spend(e, c, put)
        self._drain(t, x, hit)
        self._receive(e, x, hit)
        t.hit_by = e.name
        self.created["burned"] -= put
        self.note(f"{e.name} spends {put} {c.name} and steals {hit} {x.name} from {t.name}")
        return c, put, m

    def _give(self, e, c, t, put, act):
        """Giving mirrors taking: effort times type is how much goes over."""
        x = e.chars.get(act["from"])
        if x is None or x.amount <= 0:
            return None
        m = self.rules.mult(c.type, x.type)
        self._spend(e, c, put)
        self.created["burned"] -= put
        n = min(x.amount, self.rules.round(put * m))
        self._hand(e, x, t, act.get("into"), n)
        self.note(f"{e.name} spends {put} {c.name} to give {t.name} {n} {x.name}")
        return c, put, m

    def _hand(self, e, x, t, into, n):
        """`n` of a characteristic change hands and keep their type."""
        x.amount -= n
        to = t.chars.get(into)
        if to is not None and to.type == x.type:
            to.amount += n
            t.gained += n
        else:
            self._receive(t, x, n)

    def _two_gives(self, e, c, t, put, act):
        """A trade: both give, one for one, each with an effort of its own."""
        mine, theirs = e.chars.get(act["from"]), t.chars[act["want"]]
        if mine is None:
            return None
        m = self.rules.mult(c.type, mine.type)
        n = min(act["much"], mine.amount - (put if mine is c else 0), self.rules.round(put * m), theirs.amount)
        found = None
        while n > 0 and found is None:
            found = self.carrier(t, theirs, n)
            n -= found is None
        if found is None:
            return None
        o, back = found
        self._spend(e, c, put)
        self._spend(t, o, back)
        self.created["burned"] -= put + back
        self._hand(e, mine, t, mine.name, n)
        self._hand(t, theirs, e, theirs.name, n)
        self._partners.append((t, o, back, 1.0, False))
        self.note(f"{e.name} and {t.name} trade {n} {mine.name} for {n} {theirs.name}, with {put} and {back} effort")
        return c, put, m

    def _gift(self, e, c, t, put, act):
        if act.get("whole"):
            # An item changes hands: the characteristic itself moves.
            del e.chars[c.name]
            name = c.name if c.name not in t.chars else f"{c.name} of {e.name}"
            c.name, t.chars[name] = name, c
            t.gained += put
            t.known |= {(o.name, x.name, "all") for o in (e, t) for x in o.chars.values() if x is c}
            self.note(f"{e.name} gives {t.name} the {name} ({c.type}, {c.amount} Resources)")
            return None
        self._spend(e, c, put)
        x, rule = t.chars.get(act.get("into")), self.rules.gift_rule
        if x is None or self.rules.gift_types == "keeps" and x.type != c.type:
            self._receive(t, c, put)
            self.note(f"{e.name} gives {put} {c.name} to {t.name}")
            return c, put, None
        m = self.rules.gift_mult(c.type, x.type)
        inside = rule == "group" and t.side == e.side
        if inside:
            m = 1.0
        back = 0
        if rule == "net":
            back = self._roll(c, put, m)
            c.amount += back
            self.created["recovery"] += back
        got = self.rules.round((put - back) * (m if self.rules.efficiency_on == "effect" else 1))
        if self.rules.cap_full:
            got = min(got, max(0, x.full - x.amount))
        x.amount += got
        t.gained += got
        self.created["interaction"] += got - put
        if getattr(self.policies[e.name], "feeds", None) == t.name:
            self.note(f"{t.name} feeds on {e.name}: {c.name} -{put}, {t.name}'s {x.name} +{got}")
        else:
            self.note(f"{e.name} gives {put} from {c.name}: {t.name}'s {x.name} +{got}")
        if rule in ("net", "moved"):
            # XP for what vanished on the way ("moved") or was lost ("net").
            self._lose(e, put - back if rule == "net" else max(0, put - got))
            return c, put, None
        if inside:
            return (c, put, m) if self.rules.exchange_recovers else (c, put, None)
        return (c, put, m) if self.rules.gift_recovers else (c, put, None)

    def _exchange(self, e, c, t, put, act):
        x = t.chars[act["want"]]
        rate = self.rules.price(c.type, x.type)
        got = min(x.amount, self.rules.round(put * rate))
        if got <= 0:
            return None
        paid = min(put, math.ceil(got / rate - 1e-9))
        self._spend(e, c, paid)
        x.amount -= got
        self._receive(t, c, paid)
        self._receive(e, x, got)
        self.note(f"{e.name} trades {paid} {c.name} for {got} {x.name} with {t.name}")
        return (c, paid, 1.0) if self.rules.exchange_recovers else (c, paid, None)

    def _receive(self, e, like, n):
        """Resources arrive in a characteristic of that type, or as a new item."""
        mine = e.chars.get(like.name)
        if mine is None or mine.type != like.type:
            mine = next((m for m in e.chars.values() if m.type == like.type), None)
        if mine is None:
            # Never overwrite something else that has the same name.
            name = like.name if like.name not in e.chars else f"{like.name} ({like.type})"
            mine = e.chars[name] = Characteristic(name, like.type, 0,
                                                       0 if self.rules.opens_empty else like.level,
                                                       speed=0 if self.rules.opens_empty else like.speed)
        mine.amount += n
        e.gained += n

    def _perceive(self, e, c, t, put, act):
        self._spend(e, c, put)
        self.created["burned"] -= put
        x = t.chars[act["pool"]]
        m = self.rules.mult(c.type, x.type)
        e.known.add((t.name, x.name, "type"))
        if put * m >= x.level:
            e.known.add((t.name, x.name, "all"))
        self.note(f"{e.name} studies {t.name}'s {x.name}")
        return c, put, 1.0

    # ---- recovery, XP --------------------------------------------------
    def _recover(self, e, c, spent, m, no_xp):
        """Never returns more than was spent. `m` None means no recovery."""
        back = 0 if m is None else self._roll(c, spent, m)
        c.amount += back
        self.created["recovery"] += back
        if not no_xp:
            self._lose(e, spent - back)

    def _owe(self, c, spent, start):
        """With "rate" recovery comes by the clock, once per `recover_per`."""
        if c.window is None:
            c.window = max(start, c.closed)
        c.owed += spent

    def _recover_by_clock(self):
        for e in self.world.entities.values():
            if e.out_at is not None:
                continue
            for c in e.chars.values():
                if c.window is None or self.tick < c.window + c.recover_per:
                    continue
                times = (self.tick - c.window) // c.recover_per if self.rules.recover_per_tick else 1
                spent, c.owed, c.window, c.closed = c.owed, 0, None, self.tick
                back = self._roll(c, spent, 1.0, times)
                c.amount += back
                self.created["recovery"] += back
                self._lose(e, spent - back)

    def _roll(self, c, spent, m, times=None):
        """What comes back after spending `spent`."""
        if times is None:
            times = math.ceil(spent / c.speed) if self.rules.recover_per_tick else 1
        back = c.fixed * times
        if c.variable:
            back += sum(self.rng.randint(1, c.variable) for _ in range(times))
        if self.rules.efficiency_on == "recovery":
            back = self.rules.round(back * m)
        back = min(back, spent)
        if self.rules.cap_full:
            back = min(back, max(0, c.full - c.amount))
        return back

    def _lose(self, e, n):
        e.lost += n
        e.xp += n * self.rules.xp_per_loss
        e.xp_total += n * self.rules.xp_per_loss

    def _grow(self, e):
        while e.growth:
            name, what = e.growth[0]
            c, r = e.chars[name], self.rules
            cost = (c.level + 1) * r.level_cost * getattr(r, what + "_cost")
            if e.xp < cost:
                return
            e.xp -= cost
            c.level += 1
            setattr(c, what, getattr(c, what) + (2 if what == "variable" and not c.variable else 1))
            e.growth.append(e.growth.pop(0))
            self.note(f"{e.name} raises {name} {what} (level {c.level})")

    def improve(self, e, name, what):
        """Buy one more of `what` for a characteristic, now."""
        c = e.chars.get(name)
        if c is None or what not in ("amount", "fixed", "variable", "speed"):
            raise IllegalAction(f"{e.name} can't improve {what!r} of {name!r}")
        cost = price(c.level, what)
        if e.xp < cost:
            raise IllegalAction(f"{what} of {name} costs {cost} XP, {e.name} has {e.xp:g}")
        e.xp -= cost
        c.paid[what] = c.paid.get(what, 0) + cost
        if what == "amount":
            c.amount += 1
            c.full += 1
        else:
            setattr(c, what, getattr(c, what) + 1)
            c.level += 1
        self.note(f"{e.name} improves {name}: {'Resources' if what == 'amount' else what} (level {c.level})")

    def learn(self, e, name, type):
        """Open a new characteristic."""
        if name in e.chars:
            raise IllegalAction(f"{e.name} already has {name!r}")
        if e.xp < OPEN_COST:
            raise IllegalAction(f"a new characteristic costs {OPEN_COST} XP, {e.name} has {e.xp:g}")
        e.xp -= OPEN_COST
        e.chars[name] = Characteristic(name, type, OPEN_WITH, per=TICK, paid={"amount": OPEN_COST})
        self.note(f"{e.name} learns {name} ({type})")

    def _advance(self, e):
        """A scripted entity follows its plan."""
        while True:
            has = {n: {"level": c.level, "paid": c.paid} for n, c in e.chars.items() if c.paid}
            step = choose(has, e.plan, e.xp)
            if step is None:
                return
            if step[0] == "open":
                self.learn(e, step[1]["name"], step[1]["type"])
            else:
                self.improve(e, step[1], step[0])

    def _drop(self, e):
        """Whatever `e` had in flight is off."""
        for k in [k for k, p in self.pending.items() if p.actor is e]:
            del self.pending[k]

    # ---- loop ----------------------------------------------------------
    def _out(self):
        for e in self.world.entities.values():
            if e.out_at is None and e.total <= 0:
                e.out_at = self.tick
                self._drop(e)
                self.note(f"{e.name} is out")

    def _join(self):
        """Whoever has been won over takes the side of the party."""
        for e in self._undecided[:]:
            char, op, v = e.joins
            n = e.chars[char].amount
            if e.out_at is None and ((n <= v) if op == "<=" else (n >= v)):
                e.side = "party"
                self._undecided.remove(e)
                self.note(f"{e.name} joins the party")

    def _goals(self):
        moved = True
        while moved:
            moved = False
            for g in self.open_goals():
                ok = all((self.world.entities[n].chars[c].amount <= v) if op == "<="
                         else (self.world.entities[n].chars[c].amount >= v)
                         for n, c, op, v in g.conditions)
                if ok:
                    g.met_at, moved = self.tick, True
                    self.note(f"goal met: {g.name}")
                    for n, *_ in g.conditions:  # won over: no hard feelings
                        self.world.entities[n].hit_by = None

    def over(self):
        w = self.world
        if w.end is not None:
            if w.goals[w.end].met_at is not None:
                return "goal"
            # Nobody comes back from zero, so a target who had to live is lost.
            if any(op == ">=" and v > 0 and w.entities[n].out_at is not None
                   for n, _, op, v in w.goals[w.end].conditions):
                return "defeat"
            if not any(e.side == "party" and e.out_at is None for e in w.entities.values()):
                return "defeat"
        else:
            sides = {w.entities[n].side for n in self._movers
                     if w.entities[n].out_at is None}
            if len(sides) <= 1:
                return "last_side"
        return "time" if self.tick >= w.max_ticks else None

    def _declare_all(self):
        idle = [self.world.entities[n] for n in self._movers if n not in self.pending]
        idle = [e for e in idle if not e.parallel or not self._leaving(e)]
        idle = [e for e in idle if e.out_at is None and e.total > 0]
        for e in sorted(idle, key=self.order):
            if e.parallel:
                self._declare_pack(e)
                continue
            act = self._again(e) if self.rate else None
            if act is None:
                act = self.policies[e.name](self, e)
                self.orders[e.name] = (act, self.tick + self.local(e) - self.tick % self.local(e))
            self.declare(e, act)
            if act["do"] in ("harm", "steal"):
                self.last[e.name] = act
            key = (e.name, act["do"])
            self.did[key] = self.did.get(key, 0) + 1

    def _leaving(self, e):
        return any(p.actor is e and p.act["do"] == "travel" for p in self.pending.values())

    def _declare_pack(self, e):
        for name in list(e.chars):
            key = f"{e.name}/{name}"
            if key in self.pending or e.chars[name].amount <= 0:
                continue
            e.free = name
            act = self.policies[e.name](self, e)
            e.free = None
            if act["do"] == "travel":
                self._drop(e)  # everybody leaves together
            self.declare(e, act)
            if e.name in self.pending:
                self.pending[key] = self.pending.pop(e.name)
            if act["do"] == "travel":
                return

    def _again(self, e):
        """Fast forward: the standing order, while it still makes sense."""
        act, until = self.orders.get(e.name, (None, 0))
        if (self.rules.zoom_out != "forward" or act is None or self.tick >= until
                or act["do"] != "harm"):
            return None
        t, c = self.world.entities[act["to"]], e.chars[act["with"]]
        top = c.amount - (e.total == c.amount)
        if t.out_at is not None or t.setting != e.setting or top < 1:
            return None
        if t.side == e.side or act.get("pool") in t.chars and t.chars[act["pool"]].amount <= 0:
            return None
        return {**act, "put": min(act["put"], top)}

    def _next(self):
        ticks = [p.due for p in self.pending.values()]
        ticks += [(self.tick // c.refill_every + 1) * c.refill_every
                  for e, c in self._sources if c.amount < c.full and e.out_at is None]
        if self.rate:
            ticks += [c.window + c.recover_per for e in self.world.entities.values()
                      if e.out_at is None for c in e.chars.values() if c.window is not None]
        return min(ticks) if ticks else None

    def run(self):
        self._goals()
        end = self.over()
        while end is None:
            self._declare_all()
            nxt = self._next()
            if nxt is None:
                end = "stalemate"
                break
            if nxt > self.world.max_ticks:
                self.tick, end = self.world.max_ticks, "time"
                break
            self.tick = nxt
            for e, c in self._sources:
                if e.out_at is None and self.tick % c.refill_every == 0 and c.amount < c.full:
                    add = min(c.refill, c.full - c.amount)
                    c.amount += add
                    self.created["refill"] += add
            due = sorted((p for p in self.pending.values() if p.due == self.tick),
                         key=lambda p: self.order(p.actor))
            landed = []
            # What each action holds as the tick begins ("together" only).
            self._ready = {p.actor.name: min(p.act["put"], p.actor.chars[p.act["with"]].amount)
                           for p in due if "with" in p.act}
            self._met = self._parry(due) if self.rules.same_tick == "parry" else {}
            by_clock = self.rate and self.rules.recovery == "clock"
            for p in due:
                res = self._land(p)
                if res:
                    # Trades, and gifts inside the party, earn no XP.
                    inside = self.rules.giving == "none" and (p.act["do"] == "exchange" or (
                        p.act["do"] == "gift" and
                        (self.rules.gift_rule in ("net", "moved") or self.world.entities[p.act["to"]].side == p.actor.side)))
                    if by_clock and res[2] is not None:
                        self._owe(res[0], res[1], p.start)
                    landed.append((p.actor, *res, inside))
                    landed += self._partners
                    self._partners = []
            for k in [k for k, p in self.pending.items() if p.due == self.tick]:
                del self.pending[k]
            if self.rules.out_check == "before":
                self._out()
            if by_clock:
                self._recover_by_clock()
            for e, c, spent, m, inside in landed:
                if e.out_at is None and not (by_clock and m is not None):
                    self._recover(e, c, spent, m, inside)
            self._out()
            for e, *_ in landed:
                if e.out_at is None and e.growth:
                    self._grow(e)
                if e.out_at is None and e.plan and e.xp >= 2:
                    self._advance(e)
            if self._undecided:
                self._join()
            self._goals()
            end = self.over()
        return self.result(end)

    def result(self, end):
        w = self.world
        left = {}
        for n in self._movers:
            e = w.entities[n]
            left[e.side] = left.get(e.side, 0) + e.total
        alive = [s for s, v in left.items() if v > 0]
        winner = None
        if end == "goal":
            winner = "party"
        elif end == "last_side" and alive:
            winner = alive[0]
        return {"end": end, "winner": winner, "ticks": self.tick, "left": left,
                "lost": {n: w.entities[n].lost for n in self._movers},
                "spent": {n: w.entities[n].spent for n in self._movers},
                "xp": {n: w.entities[n].xp_total for n in self._movers},
                "goals": {g.name: g.met_at for g in w.goals.values()},
                "created": dict(self.created), "did": dict(self.did)}


def play(spec, rules, seed=0, policies=None, log=False):
    g = Game(spec, rules, seed, policies, log)
    res = g.run()
    if log:
        res["log"] = g.log
    return res
