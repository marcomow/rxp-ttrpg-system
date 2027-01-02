"""The worked examples of the rules document, checked against the engine."""
import glob
import itertools

import pytest

from rxp.batch import run_many
from rxp.economy import pump, ring_is_fair
from rxp.engine import Game, IllegalAction, play
from rxp.model import World, load
from rxp.play import step
from rxp.experiments import one
from rxp.rules import AGREED, AS_WRITTEN, BASE, COMMON, KEY, OLD_GIFTS, PROPOSED, TYPES
from rxp.zoom import zoom


def script(*acts):
    left = list(acts)
    return lambda game, e: left.pop(0) if left else {"do": "wait"}


def ent(name, *chars, **kw):
    keys = ("name", "type", "amount", "speed", "fixed", "variable")
    return {"name": name, "chars": [dict(zip(keys, c)) for c in chars], **kw}


def game(entities, acts, rules=AS_WRITTEN, **spec):
    pol = {n: script(*a) for n, a in acts.items()}
    # A second idle seat keeps the game open until the actions have landed.
    g = Game({"entities": entities, **spec}, rules, 0, pol)
    g.result_ = g.run()
    return g


def harm(put, to="B", with_="a", **kw):
    return {"do": "harm", "with": with_, "to": to, "put": put, **kw}


def test_worked_example_speed_3_recovery_3_plus_d2():
    """10 Resources, speed 3, recovery 3+d2, swings for 6: lands on tick 2, ends on 8 or 9."""
    ends = set()
    for seed in range(30):
        g = Game({"entities": [ent("A", ("a", "physical", 10, 3, 3, 2)),
                               ent("B", ("b", "physical", 99))]}, AS_WRITTEN, seed,
                 {"A": script(harm(6)), "B": script()})
        r = g.run()
        a = g.world.entities["A"]
        assert r["ticks"] == 2
        assert a.xp == 10 - a.total
        ends.add(a.total)
    assert ends == {8, 9}


@pytest.mark.parametrize("speed,tick", [(1, 6), (2, 3), (3, 2), (6, 1), (4, 2)])
def test_ticks_to_land_round_up(speed, tick):
    g = game([ent("A", ("a", "physical", 10, speed)), ent("B", ("b", "physical", 99))],
             {"A": [harm(6)], "B": []})
    assert g.result_["ticks"] == tick


def test_longsword_hit_first_lands_for_what_is_left():
    """Swing for 6 at speed 1; a quicker hit of 4 leaves 2 to land."""
    g = game([ent("A", ("a", "social", 6, 1), ("rest", "social", 5)),
              ent("B", ("b", "social", 50, 4))],
             {"A": [harm(6)], "B": [harm(4, "A", "b", pool="a")]},
             AS_WRITTEN.with_(same=1.0))
    assert g.world.entities["A"].chars["a"].amount == 0
    assert g.world.entities["B"].total == 50 - 4 - 2


def test_drained_to_zero_disarms():
    g = game([ent("A", ("a", "social", 6, 1), ("rest", "social", 5)),
              ent("B", ("b", "social", 50, 6))],
             {"A": [harm(6)], "B": [harm(6, "A", "b", pool="a")]},
             AS_WRITTEN.with_(same=1.0))
    assert g.world.entities["B"].total == 44


@pytest.mark.parametrize("typ,put", [("physical", 30), ("supernatural", 8)])
def test_magic_lock_costs_a_warrior_30_and_a_mage_8(typ, put):
    for n, opens in ((put, True), (put - 1, False)):
        g = game([ent("A", ("a", typ, 40, 40)), ent("B", ("ward", "supernatural", 15))],
                 {"A": [harm(n)], "B": []})
        assert (g.world.entities["B"].total == 0) is opens


@pytest.mark.parametrize("typ,put", [("physical", 8), ("supernatural", 2)])
def test_perceiving_a_level_4_lock(typ, put):
    for n, sees in ((put, True), (put - 1, False)):
        g = game([ent("A", ("a", typ, 40, 40)),
                  {"name": "B", "chars": [{"name": "ward", "type": "supernatural",
                                           "amount": 15, "level": 4}]}],
                 {"A": [{"do": "perceive", "with": "a", "to": "B", "pool": "ward", "put": n}],
                  "B": []})
        assert (("B", "ward", "all") in g.world.entities["A"].known) is sees
        assert g.world.entities["B"].total == 15


def test_zero_total_is_out_before_recovery():
    specs = [ent("A", ("a", "physical", 10, 10, 5)), ent("B", ("b", "physical", 99))]
    before = game(specs, {"A": [harm(10)], "B": []})
    after = game(specs, {"A": [harm(10)], "B": []}, AS_WRITTEN.with_(out_check="after"))
    assert before.world.entities["A"].out_at == 1
    assert after.world.entities["A"].total == 5


def test_being_hit_does_not_trigger_recovery():
    g = game([ent("A", ("a", "physical", 10, 1, 9)), ent("B", ("b", "social", 9, 1))],
             {"A": [], "B": [harm(1, "A", "b")]}, AS_WRITTEN.with_(weak=1.0))
    assert g.world.entities["A"].total == 9


def test_a_gift_moves_resources_without_recovery_or_xp():
    """Agreed 26 December 2026: moved is not used up, whoever receives it."""
    for side in ("party", "farmer"):
        g = game([ent("A", ("a", "social", 9, 9, 3), side="party"),
                  ent("B", ("b", "social", 1), side=side), ent("C", ("c", "social", 1))],
                 {"A": [{"do": "gift", "with": "a", "to": "B", "into": "b", "put": 3}],
                  "B": [], "C": []})
        assert g.world.entities["A"].xp == 0
        assert g.world.entities["A"].total == 6 and g.world.entities["B"].total == 4


def test_one_coin_buys_two_spoons_and_two_spoons_buy_one_coin():
    seller = ent("B", ("spoon", COMMON, 9), accepts=["spoon"])
    buy = {"do": "exchange", "with": "coin", "to": "B", "want": "spoon", "put": 1}
    g = game([ent("A", ("coin", "economic", 5)), seller], {"A": [buy], "B": []})
    assert g.world.entities["A"].chars["spoon"].amount == 2
    assert AS_WRITTEN.price(COMMON, "economic") == 0.5


def test_common_and_key_types():
    r = AS_WRITTEN
    assert all(r.mult(COMMON, t) == 0.5 and r.mult(t, COMMON) == 2 for t in BASE)
    assert all(r.mult(KEY, t) == 2 and r.mult(t, KEY) == 0.5 for t in BASE)
    assert all(PROPOSED.mult(KEY, t) == 0.5 and PROPOSED.mult(t, KEY) == 0.5 for t in BASE)
    assert ring_is_fair(r)


def test_ring_prices_are_a_money_pump_and_ladder_prices_are_not():
    gain, loop = pump(AS_WRITTEN.with_(exchange_table="ring").price)
    assert gain > 1 and loop[0] == loop[-1]
    assert pump(AS_WRITTEN.price) is None


def test_goals_any_three_of_five():
    vote = [ent(f"V{i}", ("no", "social", 5)) for i in range(5)]
    goals = [{"name": f"g{i}", "conditions": [[f"V{i}", "no", "<=", 0]]} for i in range(5)]
    goals.append({"name": "war", "needs": [f"g{i}" for i in range(5)], "any_of": 3})
    acts = [harm(5, f"V{i}") for i in (4, 0, 2, 1)]
    g = game([ent("A", ("a", "social", 50, 5), side="party")] + vote, {"A": acts},
             goals=goals, end="war")
    assert g.result_["end"] == "goal" and g.result_["ticks"] == 3
    assert g.world.goals["g1"].met_at is None


def test_only_the_same_setting_can_interact():
    spec = [ent("A", ("a", "social", 5), setting="x"), ent("B", ("b", "social", 5), setting="y")]
    with pytest.raises(IllegalAction):
        game(spec, {"A": [harm(1)], "B": []}, settings=[{"name": "x"}, {"name": "y"}])


def test_nested_settings_add_up():
    w = World({"settings": [{"name": "village"}, {"name": "tavern", "parent": "village"}],
               "entities": [ent("A", ("a", "social", 5), setting="tavern"),
                            ent("B", ("b", "social", 2), setting="village")]})
    assert w.budget("village") == {"social": 7} and w.budget("tavern") == {"social": 5}


def test_a_coarser_setting_has_longer_ticks():
    g = game([ent("A", ("a", "social", 9, 3)), ent("B", ("b", "social", 99))],
             {"A": [harm(6)], "B": []}, settings=[{"name": "here", "scale": 10}])
    assert g.result_["ticks"] == 20


@pytest.mark.parametrize("path", sorted(glob.glob("scenarios/*.json")))
def test_scenarios_never_break_the_books(path):
    """Pools stay whole and never negative, and every Resource that appears or
    disappears is accounted for."""
    spec = load(path)
    for rules in (AS_WRITTEN, PROPOSED):
        for seed in range(40):
            g = Game(spec, rules, seed)
            start = sum(e.total for e in g.world.entities.values())
            g.run()
            assert (sum(e.total for e in g.world.entities.values())
                    == start + sum(g.created.values()))
            for e in g.world.entities.values():
                for c in e.chars.values():
                    assert isinstance(c.amount, int) and c.amount >= 0


def test_same_seed_same_game_whatever_the_workers():
    spec = load("scenarios/five_villages.json")
    cases = {"a": (spec, PROPOSED)}
    assert run_many(cases, 60, workers=1) == run_many(cases, 60, workers=4, size=7)


def test_an_agent_can_play_and_replay():
    spec = load("scenarios/magic_lock.json")
    kind, view, _ = step(spec, AS_WRITTEN, 1, ["Mage"], [])
    assert kind == "decide" and view["here"][0]["characteristics"][0]["type"] == "supernatural"
    kind, res, _ = step(spec, AS_WRITTEN, 1, ["Mage"], [harm(6, "Lock", "magic")])
    assert kind == "done" and res["winner"] == "party"
    kind, why, _ = step(spec, AS_WRITTEN, 1, ["Mage"], [harm(99, "Lock", "magic")])
    assert kind == "illegal" and "1 to 20" in why


def test_recorded_session_still_ends_the_same_way():
    spec = load("scenarios/mayors_daughter.json")
    kind, res, _ = step(spec, PROPOSED, 7, ["Hero"], load("sessions/mayors_daughter_seed7.json"))
    assert kind == "done" and res["winner"] == "party"


@pytest.mark.parametrize("path", sorted(glob.glob("scenarios/*.json")))
def test_the_same_tick_size_everywhere_changes_nothing_but_the_clock(path):
    spec = load(path)
    for seed in range(20):
        plain, scaled = play(spec, PROPOSED, seed), play(zoom(spec), PROPOSED, seed)
        assert scaled.pop("ticks") == 10 * plain.pop("ticks")
        assert scaled.pop("goals") == {g: t and 10 * t for g, t in plain.pop("goals").items()}
        assert scaled == plain


def test_a_fever_keeps_its_own_clock():
    spec = zoom(load("scenarios/mayors_daughter.json"), ["forest", "manor"])
    g = Game(spec, PROPOSED, 0, {"Hero": "passive"})
    g.run()
    assert g.world.entities["Daughter"].out_at == 240


def traders(types):
    clock = one("Clock", side="z", policy="passive", amount=1)
    clock["chars"][0].update(full=999, refill=1, refill_every=1)
    people = [{**one(n, t, "barter", side=s, amount=10, fixed=3, variable=2, speed=5),
               "accepts": ["main"]} for n, t, s in zip("ABC", types, ("party", "party", "farmers"))]
    return {"entities": people + [clock], "max_ticks": 60,
            "goals": [{"name": "never", "conditions": [["Clock", "main", "<=", -1]]}], "end": "never"}


@pytest.mark.parametrize("rules", [AS_WRITTEN, PROPOSED, *(OLD_GIFTS.with_(gift_rule=g) for g in ("plain", "group", "net"))])
def test_random_traders_never_lose_track_of_a_resource(rules):
    """Also covers people who receive something named like what they own."""
    for seed, types in enumerate(itertools.product(TYPES, repeat=3)):
        g = Game(traders(types), rules, seed)
        start = sum(e.total for e in g.world.entities.values())
        g.run()
        assert sum(e.total for e in g.world.entities.values()) == start + sum(g.created.values())


def test_moved_resources_are_never_multiplied_and_teach_nothing():
    rules = AS_WRITTEN
    for seed, types in enumerate(itertools.product(TYPES, repeat=3)):
        g = Game(traders(types), rules, seed)
        g.run()
        people = [g.world.entities[n] for n in "ABC"]
        vanished = 30 - sum(e.total for e in people)
        assert vanished >= 0 and sum(e.xp_total for e in people) == vanished


def test_no_loop_of_gifts_and_trades_pays():
    r = PROPOSED
    assert pump(lambda a, b: max(r.price(a, b), r.gift_mult(a, b))) is None


# PROPOSAL: goals for special entities (docs/PROPOSAL_GOALS.md)

def test_a_villain_with_a_goal_needs_no_master_and_leaves_people_alone_when_fed():
    from rxp.goal_experiments import dragon_world
    hungry = play(dragon_world(heroes=False), AS_WRITTEN, 1)
    alone = play(dragon_world(heroes=False, guarded=False), AS_WRITTEN, 1)
    content = play(dragon_world(heroes=False, hungry=False), AS_WRITTEN, 1)
    assert hungry["lost"]["Shepherd 1"] >= 6          # they attacked it, it answered
    assert alone["left"].get("shepherds", 0) == 0     # it ate the herd
    assert content["left"]["shepherds"] == 78         # no hunger, no reason to come


def test_what_is_tied_to_somebody_travels_along():
    from rxp.engine import Game
    from rxp.goal_experiments import dragon_world
    g = Game(dragon_world(heroes=False), AS_WRITTEN, 1)
    g.run()
    e = g.world.entities
    assert e["Dragon"].setting == e["Hunger"].setting != "lair"


@pytest.mark.parametrize("how", ["persuasion", "pay"])
def test_people_join_and_a_crowd_costs_time(how):
    from rxp.goal_experiments import army
    few = play(army(5, how, 90, True), AS_WRITTEN, 1)
    many = play(army(100, how, 90, True), AS_WRITTEN, 1)
    assert few["winner"] == "party"
    assert many["end"] == "defeat"                    # the herd was gone before they left


def test_a_fixed_nature_picks_the_same_kind_of_victim():
    from rxp.goal_experiments import storm_world
    r = play(storm_world("weather:strongest", 6), AS_WRITTEN, 1)
    assert r["lost"]["Knight"] > 0 and r["lost"]["Pilgrim"] == 0


# Ticks as a resolution, and the three stances (docs/PROPOSAL_TICKS.md)

RATE = AS_WRITTEN.with_(clock="rate", recover_per_tick=True)


def _cure(clock_zoom):
    from rxp.rate_experiments import replay
    from rxp.rates import rates
    return replay(rates(load("scenarios/mayors_daughter.json"), clock_zoom),
                  PROPOSED.with_(clock="rate", recover_per_tick=True))


def test_zooming_in_gives_the_same_story():
    assert _cure(1) == _cure(10)
    assert _cure(10)["cured"]


def test_one_lump_per_tick_is_the_old_clock():
    from rxp.rates import rates
    s = load("scenarios/five_villages.json")
    for seed in range(5):
        old = play(s, AS_WRITTEN, seed)
        new = play(rates(s), AS_WRITTEN.with_(clock="rate", zoom_out="lump"), seed)
        assert (old["end"], old["ticks"] * 10) == (new["end"], new["ticks"])


def test_a_day_spell_comes_back_after_a_day_and_never_more_than_was_spent():
    from rxp.rates import MACRO, MICRO, rates
    a = one("A", policy="passive", side="party", amount=20, fixed=50, speed=12)
    b = one("B", policy="passive", amount=999)
    w = rates({"entities": [a, b], "max_ticks": 30, "end": "x",
               "goals": [{"name": "x", "conditions": [["B", "main", "<=", 0]]}]},
              MICRO, units={"main": (MICRO, MACRO)})
    seen = {}

    def once(game, e):
        seen[game.tick] = e.total
        return {"do": "harm", "with": "main", "to": "B", "put": 12} if game.tick == 0 else {"do": "wait"}
    Game(w, RATE, 1, {"A": once}).run()
    assert seen == {0: 20, 1: 8, 100: 20}


def test_stances():
    from rxp.engine import Game
    w = {"entities": [one("Stone", policy="neutral", amount=9),
                      one("Storm", policy="negative", amount=9, fixed=1),
                      one("Walker", policy="passive", side="party", amount=9)], "max_ticks": 3,
         "goals": [{"name": "x", "conditions": [["Stone", "main", "<=", -1]]}], "end": "x"}
    g = Game(w, AS_WRITTEN, 1)
    g.run()
    e = g.world.entities
    assert e["Stone"].spent == 0 and e["Storm"].spent == 3
    assert e["Stone"].lost + e["Walker"].lost == 6


# PROPOSAL: campaigns from one dial, and packs

def test_a_theme_changes_names_and_nothing_else():
    from rxp.campaign import THEMES, build
    ends = {t: [(r["winner"], r["ticks"]) for r in (play(build(theme=t, seed=3), AS_WRITTEN, s) for s in range(10))]
            for t in THEMES}
    assert len(set(map(tuple, ends.values()))) == 1


def test_more_danger_means_fewer_wins():
    from rxp.campaign import Desk, build
    from rxp.batch import summary
    won = [summary(run_many({0: (build(Desk(threat=x), seed=2), AS_WRITTEN)}, 40)[0], "party")["win"] for x in (0.5, 3)]
    assert won == [1, 0]


def test_every_member_of_a_pack_acts_and_a_neutral_one_waits():
    from rxp.pack_experiments import pack
    wall = one("Wall", policy="neutral", amount=99)
    for policy, on, spent in (("negative", True, 5), ("negative", False, 1), ("defend:0.5", True, 0)):
        g = Game({"entities": [wall, pack(5, on, policy)], "max_ticks": 1, "end": "x",
                  "goals": [{"name": "x", "conditions": [["Wall", "main", "<=", 0]]}]}, AS_WRITTEN, 1)
        g.over = lambda g=g: "time" if g.tick >= 1 else None
        g.run()
        assert g.world.entities["Goblins"].spent == spent


def test_nobody_hurts_somebody_who_just_joined():
    from rxp.goal_experiments import army
    from rxp.rates import rates
    s = army(3, "persuasion", 90, False)
    r = play(rates(s), RATE, 1, log=True)
    gone = [t for t, x in r["log"] if x.startswith("Farmer") and x.endswith("is out")]
    assert not gone or min(gone) > 60


def test_an_easier_village_is_smaller_and_richer_and_keeps_its_road():
    from rxp.campaign import Desk, THEMES, build, eased
    plain, d = Desk(), eased(Desk(), [0.5, 0, 0])
    a, b = build(plain), build(d)
    village, giver = THEMES["dragon"]["villages"][0], THEMES["dragon"]["givers"][0]

    def held(spec, name):
        return next(e["chars"][0]["amount"] for e in spec["entities"] if name in e["name"])
    assert held(b, f"of {village}") < held(a, f"of {village}")
    assert held(b, giver) > held(a, giver)
    assert held(b, "Dragon") == held(a, "Dragon")
    assert a["settings"] == b["settings"]


def test_no_easing_changes_nothing():
    from rxp.campaign import Desk, build, eased
    assert build(eased(Desk(), [0, 0, 0]), seed=4) == build(Desk(), seed=4)


def test_ambushers_do_not_cure_the_dragon_of_its_hunger():
    from rxp.campaign import Desk, build
    from rxp.rules import FIRST_CLOCK as AGREED
    log = play(build(Desk(threat=1.2), seed=3, together=True), AGREED, 1, log=True)["log"]
    assert any("arrives at mountain pass" in line and "Dragon" in line for _, line in log)
    assert not any("Ambushers" in line and "on Hunger" in line for _, line in log)


def test_whoever_waits_at_the_table_is_woken_on_time():
    from rxp.table import replay
    spec = {"clock": "rate", "max_ticks": 1000, "entities": [
        {"name": "Hero", "side": "party", "chars": [{"name": "arm", "type": "physical", "amount": 5}]},
        {"name": "Wall", "chars": [{"name": "stone", "type": "physical", "amount": 5}]}],
        "goals": [{"name": "through", "conditions": [["Wall", "stone", "<=", 0]]}], "end": "through"}
    g, kind, who = replay(spec, {"seats": ["Hero"], "seed": 1}, [{"hero": "Hero", "do": "wait", "ticks": 4}])
    assert (kind, who, g.tick) == ("decide", "Hero", 40)


def test_running_away_costs_one_last_blow():
    from rxp.retreat_experiments import leaves_after, place, tries
    left = {rule: 18 - tries(place(1, bed=False), leaves_after(1), rule, 1)[0]["lost"]["Knight"]
            for rule in ("stay", "one", "gone")}
    assert left == {"stay": 0, "one": 6, "gone": 12}


# ---- 27 December 2026: the simulator in line with the rules document -------
from rxp.rules import AGREED as NOW


def char(name, typ, amount, speed, fixed=0, variable=0, level=1):
    return dict(name=name, type=typ, amount=amount, speed=speed, fixed=fixed, variable=variable, level=level)


def table(a, b, acts, rules=NOW, policy_b="passive", **kw):
    """A acts by script on B; both know each other's types."""
    spec = {"clock": "rate", "settings": [{"name": "here", "scale": 1}], "max_ticks": 500,
            "entities": [{"name": "A", "chars": a}, {"name": "B", "chars": b}]}
    g = Game(spec, rules, 0, {n: script(*x) for n, x in acts.items()} | {n: script() for n in "AB" if n not in acts}, log=True)
    for x, y in ("AB", "BA"):
        e = g.world.entities[x]
        e.known |= {(y, c.name, "type") for c in g.world.entities[y].chars.values()}
    g.result_ = g.run()
    return g, g.world.entities["A"], g.world.entities["B"]


def test_recovery_comes_once_when_the_action_lands():
    g, a, b = table([char("a", "physical", 10, 1, fixed=2)], [char("b", "physical", 99, 1)], {"A": [harm(6, pool="b")]})
    assert (a.total, a.xp, b.total) == (6, 4, 87)  # six ticks of work, one recovery


def test_a_hit_drains_the_committed_resources_first():
    # B swings 6 of 12 for 6 ticks; A takes 4 off it first, so 2 of the 6 land.
    g, a, b = table([char("a", "physical", 30, 2)], [char("b", "physical", 12, 1)],
                    {"A": [harm(2, pool="b")], "B": [harm(6, to="A", with_="b", pool="a")]})
    assert a.total == 30 - 2 - 4 and b.total == 12 - 4 - 2


def test_a_drained_action_fails_and_costs_nothing_more():
    g, a, b = table([char("a", "physical", 30, 3)], [char("b", "physical", 12, 1)],
                    {"A": [harm(3, pool="b")], "B": [harm(6, to="A", with_="b", pool="a")]})
    assert a.total == 27 and b.total == 6


def test_the_first_strike_at_something_unknown_only_perceives_it():
    spec = {"clock": "rate", "entities": [{"name": "A", "chars": [char("a", "physical", 10, 2)]},
                                          {"name": "B", "chars": [char("ward", "supernatural", 10, 1, level=9)]}]}
    g = Game(spec, NOW, 0, {"A": script(harm(2, pool="ward"), harm(2, pool="ward")), "B": script()})
    g.run()
    assert g.world.entities["B"].total == 9 and g.world.entities["A"].total == 6


def test_a_gift_keeps_its_type_and_opens_an_empty_characteristic():
    g, a, b = table([char("a", "physical", 10, 5, fixed=3)], [char("b", "supernatural", 4, 1)],
                    {"A": [{"do": "gift", "with": "a", "to": "B", "into": "b", "put": 5}]})
    # Nothing is lost, nothing turns into magic, and nobody recovers or learns.
    assert (a.total, b.chars["b"].amount, b.chars["a"].amount, a.xp) == (5, 4, 5, 0)
    g, a, b = table([char("a", "physical", 10, 5)], [char("b", "supernatural", 4, 1), char("arm", "physical", 1, 1)],
                    {"A": [{"do": "gift", "with": "a", "to": "B", "into": "b", "put": 5}]})
    assert {n: c.amount for n, c in b.chars.items()} == {"b": 4, "arm": 6}
    g, a, b = table([char("a", "physical", 10, 5)], [char("b", "supernatural", 4, 1)],
                    {"A": [{"do": "gift", "with": "a", "to": "B", "put": 5}]})
    new = b.chars["a"]
    assert (new.amount, new.speed, new.level, new.fixed) == (5, 0, 0, 0)


@pytest.mark.parametrize("how,tick", [("double", 4), ("level", 1), ("level_slows", 5), ("same", 2)])
def test_stealing(how, tick):
    steal = {"do": "steal", "with": "a", "to": "B", "pool": "coins", "put": 4}
    g, a, b = table([char("a", "physical", 10, 2, fixed=1)], [char("coins", "economic", 20, 1, level=3)],
                    {"A": [steal]}, NOW.with_(steal_time=how))
    # Spends 4, recovers 1, takes 8 in a type it didn't have; only the 3 it lost teach.
    assert g.log[0][0] == tick * 10
    assert (a.chars["a"].amount, a.chars["coins"].amount, a.chars["coins"].speed) == (7, 8, 0)
    assert (a.xp, b.xp, b.total) == (3, 0, 12)


@pytest.mark.parametrize("act,tick", [({"do": "gift", "from": "a", "much": 4}, 2), ({"do": "harm", "pool": "b"}, 4),
                                      ({"do": "perceive", "pool": "b"}, 4), ({"do": "steal", "pool": "b"}, 8)])
def test_giving_is_the_base_time_and_the_others_are_multiples(act, tick):
    from rxp.rules import EFFORT
    g, *_ = table([char("a", "physical", 10, 3)], [char("b", "physical", 20, 1)],
                  {"A": [{**act, "with": "a", "to": "B", "put": 4}]}, EFFORT)
    assert g.log[0][0] == tick * 10


def test_heroes_know_only_what_they_saw():
    from rxp.heroes import guess
    spec = {"clock": "rate", "entities": [{"name": "A", "chars": [char("a", "physical", 10, 2)]},
                                          {"name": "B", "chars": [char("b", "supernatural", 77, 1)]}]}
    g = Game(spec, NOW, 0, {"A": script(), "B": script()})
    a, b = g.world.entities["A"], g.world.entities["B"]
    assert guess(a, b, b.chars["b"]).amount == 10
    a.known.add(("B", "b", "all"))
    assert guess(a, b, b.chars["b"]).amount == 77


def test_a_whole_errand_runs_without_an_illegal_action():
    from rxp.steal_experiments import errand as trip
    hero = [char("a", "physical", 14, 2, 1, 1, 4)]
    foe = [char("c", "psychological", 24, 3, 2, 1, 6)]
    for seed in range(20):
        log = play(trip(hero, hero, foe), NOW, seed, log=True)["log"]
        assert log


def test_two_who_strike_each_other_cancel_out():
    def met(x, y):
        return table([char("a", "physical", 10, 5)], [char("b", "physical", 10, 5)],
                     {"A": [harm(x, pool="b")], "B": [harm(y, to="A", with_="b", pool="a")]},
                     NOW.with_(same_tick="parry"))[1:]
    a, b = met(5, 3)  # 10 against 6: 4 of it lands
    assert (a.total, b.total) == (10 - 5, 10 - 3 - 4)
    a, b = met(3, 3)
    assert (a.total, b.total) == (7, 7)


def test_speed_minus_level_makes_stealing_slow_or_impossible():
    steal = {"do": "steal", "with": "a", "to": "B", "pool": "b", "put": 4}
    for level, how, tick in ((1, "minus", 2), (2, "minus", 4), (5, "minus_1", 4)):
        g, *_ = table([char("a", "physical", 10, 3)], [char("b", "physical", 30, 1, level=level)], {"A": [steal]},
                      NOW.with_(steal_time=how))
        assert g.log[0][0] == tick * 10
    with pytest.raises(IllegalAction):
        table([char("a", "physical", 10, 3)], [char("b", "physical", 30, 1, level=3)], {"A": [steal]},
              NOW.with_(steal_time="minus"))


def test_weakness_only_never_makes_anything_out_of_a_round_trip():
    from rxp.parry_experiments import circles
    assert circles(NOW) == 8 < circles(NOW.with_(exchange_table="ring"))


def test_the_rare_type_can_have_a_multiplier_of_its_own():
    from rxp.rules import type_table
    r = NOW.with_(table=type_table(5))
    assert (r.mult(KEY, "physical"), r.mult("physical", KEY), r.mult(KEY, KEY)) == (0.2, 0.2, 5)
    assert r.mult("physical", "social") == 2  # the ring is untouched
    assert (r.gift_mult(KEY, "physical"), r.gift_mult("physical", KEY), r.gift_mult(KEY, KEY)) == (0, 0, 1)


def test_a_gift_can_no_longer_make_rare_out_of_something_else():
    # 10 physical for a friend with a rare key used to open a rare lock of 10.
    g, a, b = table([char("arm", "physical", 20, 10)], [char("key", KEY, 1, 1)],
                    {"A": [{"do": "gift", "with": "arm", "to": "B", "into": "key", "put": 10}]})
    assert (b.chars["key"].amount, b.chars["arm"].amount) == (1, 10)


def test_trades_still_have_a_price():
    r = NOW
    assert (r.price("economic", KEY), r.price(KEY, "economic")) == (0.2, 0.2)


def test_challenges_scale_with_the_party_and_the_elder_heals_only_after_the_foe():
    from rxp.engine import Game
    from rxp.share_experiments import adventure, scaled
    from rxp.steal_experiments import sheet
    heroes, foe = [sheet(), sheet()], sheet()
    total = sum(c["amount"] for h in heroes for c in h)
    assert sum(c["amount"] for c in scaled(foe, 37)) == 37
    spec = adventure(heroes, [foe], 0.5, 0.10, True)
    size = {e["name"]: sum(c["amount"] for c in e["chars"]) for e in spec["entities"]}
    assert (size["Foe 0"], size["Bed"]) == (round(0.5 * total), round(0.25 * total))
    for seed in range(20):
        g = Game(spec, AGREED, seed)
        r = g.run()
        if r["end"] == "goal":
            assert g.world.goals["foe"].met_at < g.world.goals["child"].met_at
        else:
            assert g.world.goals["foe"].met_at is None
