"""Every rule that is open, ambiguous or worth testing is a switch here.

`AS_WRITTEN` holds what is agreed, read literally. `PROPOSED` adds ways to close
the other holes the simulations found (see docs/FINDINGS.md); those are not
decided. `OLD_GIFTS` is the gift rule from before 26 December 2026, kept to
compare with.
"""
from dataclasses import dataclass, replace

BASE = ("physical", "economic", "social", "psychological", "supernatural")
COMMON, KEY = "common", "key"
TYPES = BASE + (COMMON, KEY)

# Five types in a ring. Each is strong against the next two and weak against
# the previous two, so no base type is better than another overall.
_RING = ("physical", "economic", "social", "psychological", "supernatural")
STRONG = {t: (_RING[(i + 1) % 5], _RING[(i + 2) % 5]) for i, t in enumerate(_RING)}


@dataclass(frozen=True)
class Rules:
    # What a type advantage multiplies: the "effect" (a lock of 15 costs a
    # warrior 30) or the actor's "recovery" ("efficiency acts on recovery").
    efficiency_on: str = "effect"
    # TRIAL, not agreed: what can still hit somebody who leaves a place.
    # "stay": everything, until they arrive. "one": the first blow that was on
    # its way. "in_flight": every blow that was on its way. "gone": nothing.
    leaving: str = "stay"
    strong: float = 2.0
    weak: float = 0.5
    # Same type against same type, for the five base types.
    same: float = 2.0
    # The plot type: "mirror" is the exact opposite of common (strong against
    # all, resisted by nobody). "key" is strong only against key targets and
    # weak elsewhere, so a medicine is no sword. Key targets resist every other
    # type in both modes.
    key_mode: str = "mirror"
    # The type table itself: {(acting type, target type): multiplier}. A campaign
    # can bring its own types and relations. None: the ring above.
    table: dict | None = None
    # A gift arrives 1:1 at best. False: it can multiply, like harm.
    gift_max_one: bool = True
    # A gift never brings more than selling would (spoons into gold).
    gift_below_price: bool = False
    gift_recovers: bool = False
    # AGREED 26 December 2026: "moved". The others are kept for comparison.
    # How gifts are kept from making something out of nothing:
    # "plain": the switches around this one; gifts inside a side earn no XP.
    # "group": inside a side a gift is a 1:1 exchange, outside it is plain.
    # "net": only what the giver really loses, after recovery, arrives.
    # "moved": Resources that change hands give no recovery and no XP; only
    #          Resources that are used up do. Nobody asks who is in a group.
    gift_rule: str = "moved"
    exchange_recovers: bool = False
    # Whether recovery and gifts stop at a characteristic's full value.
    cap_full: bool = False
    # Exchange prices: "ladder" (common < base < key), "ring" (the type ring)
    # "flat" (1:1) or "weak" (1:1, half into a type yours is weak against).
    exchange_table: str = "ladder"
    # Who picks the pool that harm comes out of: attacker, defender, in_flight.
    harm_pool: str = "attacker"
    # Harm beyond a pool's content carries on into the target's next pool.
    spill: bool = False
    # Out of play is checked "before" or "after" recovery on the same tick.
    out_check: str = "before"
    round_up: bool = False
    # Two ideas to make big, slow actions worth it. Off by default.
    # Recovery once per tick the action took, instead of once per action.
    recover_per_tick: bool = False
    # Every hit loses the target's level before it counts.
    level_guards: bool = False
    # What a tick is. "setting": every setting has its own tick size and speed
    # means "per local tick". "rate" (trial): one clock of micro ticks for all;
    # each speed and each recovery has its own unit (rxp/rates.py).
    clock: str = "setting"
    # With "rate", what a setting's scale does. "forward": it only says how
    # often people decide; in between they repeat their last order. "lump": one
    # action is one local tick or more, and lands in one piece.
    zoom_out: str = "forward"
    # AGREED 27 December 2026 (all of it in AGREED below).
    # An action lands on whole units of its speed: 1 at speed 3 per tick takes
    # a tick, not a third of one.
    whole_units: bool = False
    # Recovery: "landing" once, when the action lands; "clock" the old trial
    # with a time unit of its own.
    recovery: str = "clock"
    # A hit on the characteristic in use drains the committed Resources first.
    committed_first: bool = False
    # Who goes first: "value" (a number of its own) or "total" (Resources, then
    # speed, then a coin).
    initiative: str = "value"
    # TRIAL: two blows on the same tick: "order" (the first one drains the other)
    # "together" (both land as they were) or "parry" (two who strike each other
    # cancel out: only the difference between the two effects lands).
    same_tick: str = "order"
    # Sources never refill.
    finite_sources: bool = False
    # Acting on something whose type you don't know is a perception first.
    must_perceive: bool = False
    # What a gift does with types. "keeps" (agreed): it stays what it is, 1:1,
    # and lands in a characteristic of its own type. The others turn it into the
    # type it lands in: "table" (see gift_max_one) or "flat" (always 1:1).
    gift_types: str = "table"
    # Resources of a type the receiver lacks open a characteristic with nothing
    # else on it. False: it copies level and speed from where they came from.
    opens_empty: bool = False
    # AGREED 27 December 2026, 21:56 UTC. "effort": giving mirrors taking. You
    # spend effort, and effort times type (against what is given) is how much
    # goes over; the effort recovers and teaches like any other. A trade is two
    # such gives, one for one here, that land together. "none": before that,
    # what is given moves by itself and costs nothing.
    giving: str = "none"
    # How long stealing takes. "double" (agreed): twice as long as harm. "level":
    # speed + the level of what is stolen from. "level_slows": as long as harm
    # plus one unit per level. "same": as long as harm. "minus": speed minus
    # the level of what is stolen from; at 0 or less it can't be stolen.
    # "minus_1": the same, but never slower than 1.
    # Only without "effort" giving; with it, see TIMES.
    steal_time: str = "double"
    xp_per_loss: float = 1.0
    level_cost: int = 10
    fixed_cost: int = 3
    variable_cost: int = 1
    speed_cost: int = 1

    def with_(self, **kw):
        return replace(self, **kw)

    def mult(self, a, b):
        """Type multiplier of `a` acting on `b`."""
        if self.table is not None:
            return self.table[a, b]
        if a == KEY:
            if b == KEY or self.key_mode == "mirror":
                return self.strong
            return self.weak
        if b == KEY or a == COMMON:
            return 1.0 if a == b else self.weak
        if b == COMMON:
            return self.strong
        if a == b:
            return self.same
        return self.strong if b in STRONG[a] else self.weak

    def gift_mult(self, a, b):
        if self.gift_types == "keeps":
            return float(a == b)  # nothing turns into another type
        if self.gift_types == "flat":
            return 1.0
        m = self.mult(a, b)
        if self.gift_max_one:
            m = min(1.0, m)
        return min(m, self.price(a, b)) if self.gift_below_price else m

    def price(self, a, b):
        """How many `b` one `a` buys."""
        if self.exchange_table == "flat":
            return 1.0
        if self.exchange_table == "weak":
            return min(1.0, self.mult(a, b))
        if self.exchange_table == "ladder":
            worth = {COMMON: 1.0, KEY: self.strong ** 2}
            return worth.get(a, self.strong) / worth.get(b, self.strong)
        if a == b:
            return 1.0
        return self.mult(a, b)

    def round(self, x):
        # The epsilon keeps thirds and the like from falling under a whole number.
        return int(x + 0.5) if self.round_up else int(x + 1e-9)


def type_table(rare=5, rare_on_others=None):
    """The agreed table as plain numbers: the ring, common, and rare, which is a
    key or a cure: `rare` on itself, 1 / `rare` between it and everything else,
    both ways. 5 is the agreed default; a campaign can bring its own."""
    if rare_on_others is None:
        rare_on_others = 1 / rare
    ring = Rules()
    out = {(a, b): ring.mult(a, b) for a in TYPES for b in TYPES}
    for t in TYPES:
        out[KEY, t], out[t, KEY] = rare_on_others, 1 / rare
    out[KEY, KEY] = rare
    return out


AS_WRITTEN = Rules()
OLD_GIFTS = Rules(gift_rule="plain", gift_max_one=False, gift_recovers=True,
                  exchange_recovers=True)
PROPOSED = Rules(key_mode="key", gift_below_price=True, cap_full=True, spill=True)
# Agreed on 26 December 2026 and partly replaced a day later; the campaign
# generator and the experiments of that day were made with it.
FIRST_CLOCK = AS_WRITTEN.with_(clock="rate", recover_per_tick=True)
# The rules document on the afternoon of 27 December 2026. Scenarios go through rates() first.
# What moves keeps its type; in a trade a wrong type buys half, everything else
# 1:1. Stealing takes twice as long as harm.
AGREED = AS_WRITTEN.with_(
    clock="rate", whole_units=True, recovery="landing", committed_first=True,
    initiative="total", finite_sources=True, must_perceive=True, leaving="one",
    exchange_table="weak", opens_empty=True, gift_types="keeps",
    table=type_table())
# As of 27 December 2026, 21:56 UTC: take, give, destroy, reveal. In the code they
# keep their older names steal, gift, harm and perceive.
EFFORT = AGREED.with_(giving="effort")
# AGREED 2 January 2027: how many times effort / speed (rounded up) each of them
# lasts when giving is "effort". Giving is the base, so nothing is ever halved.
TIMES = {"gift": 1, "exchange": 1, "harm": 2, "perceive": 2, "steal": 4}
# Until the afternoon of that day a gift turned into the type it landed in and a
# wrong type lost half. The trials of the rare type were made with it.
GIFTS_CONVERT = AGREED.with_(gift_types="table")
PRESETS = {"effort": EFFORT, "agreed": AGREED, "first_clock": FIRST_CLOCK, "as_written": AS_WRITTEN,
           "proposed": PROPOSED}
