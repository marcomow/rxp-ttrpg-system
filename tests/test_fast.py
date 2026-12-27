"""The Rust engine has to play every game exactly like the Python engine."""
import pytest

from rxp import fast
from rxp.batch import run_many
from rxp.parry_experiments import fight
from rxp.rare_567 import adventure as errand, task
from rxp.rules import AGREED, BASE, COMMON, KEY, type_table
from rxp.share_experiments import against, adventure
from rxp.steal_experiments import char, sheet

pytestmark = pytest.mark.skipif(not fast.available(), reason="build fast/ first")


def cases():
    out = {}
    for i in range(24):
        g = [sheet() for _ in range(10)]
        r = AGREED.with_(table=type_table((5, 7, 8, 10)[i % 4]), gift_types=("keeps", "table")[i // 4 % 2])
        for n in range(1, 6):
            out["share", i, n] = adventure(g[:n], against(g, n, i % 2), 0.7 + 0.3 * (i % 3), 0.05 * (1 + i % 3), i % 5 == 0), r
        for way in ("strength", "strength later", "medicine"):
            out[way, i] = errand(g[:3], way), r
        for heal in (True, False):
            out["task", i, heal] = task(g[:1 + i % 3], 3 + i % 9, heal), r
        for who in ("hero", "hunter", "hero:steals", "hero:harms", "hero:greed=0.5", "hero:sees_all=1", "hero:leaves,rests"):
            out["duel", i, who] = fight(g[3] + [char("item", KEY, 4, i % 3, i % 2, 2)], g[4], who, "hero"), r
        s = adventure(g[:3], [g[5]], 1.0, 0.10, False)
        s["entities"].append({"name": "Trader", "side": "trade", "setting": "village", "accepts": ["x", "y"],
                              "chars": [char("x", BASE[i % 5], 20, 0, 0, 2), char("y", (COMMON, KEY)[i % 2], 9, 0, 0, 2)]})
        for gifts in ("keeps", "table"):
            out["trader", i, gifts] = s, r.with_(gift_types=gifts)
    for i in range(30):
        # A lock the hero is bad at, and somebody who trades what opens it.
        mine, good, lock = BASE[i % 5], BASE[(i + 2) % 5], BASE[(i + 3) % 5]
        out["swap", i] = {
            "entities": [{"name": "Hero", "side": "party", "policy": "hero:sees_all=1", "chars": [
                             char("own", mine, 24, i % 3, i % 4, 1 + i % 4), char("little", good, 3, i % 2, 2, 2)]},
                         {"name": "Trader", "side": "trade", "accepts": ["stock"], "chars": [
                             char("stock", good, 20, i % 2, i % 3, 1 + i % 2), char("arm", (COMMON, mine)[i % 2], 9, 1, 0, 3)]},
                         {"name": "Lock", "side": "locks", "chars": [char("bolt", lock, 8 + i % 9, 0, 0, 1)]}],
            "goals": [{"name": "open", "conditions": [["Lock", "bolt", "<=", 0]]}], "end": "open", "max_ticks": 600}, AGREED
    # Everything again with giving and trading by effort.
    out.update({("effort",) + k: (s, r.with_(giving="effort")) for k, (s, r) in list(out.items()) if r.gift_types == "keeps"})
    return out


def test_every_game_is_the_same_in_both_engines():
    c = cases()
    rust, python = (run_many(c, 2, engine=e) for e in ("rust", "python"))
    assert [k for k in c if rust[k] != python[k]] == []
    done = {what for games in python.values() for r in games for _, what in r["did"]}
    traded = {what for k, games in python.items() if k[0] == "effort" for r in games for _, what in r["did"]}
    assert done == traded == {"wait", "travel", "harm", "steal", "perceive", "gift", "exchange"}


def test_the_number_of_workers_changes_nothing():
    c = dict(list(cases().items())[:20])
    assert fast.run_many(c, 120, workers=1) == fast.run_many(c, 120, workers=4)


def test_what_it_does_not_know_is_refused():
    spec = fight(sheet(), sheet(), "hero", "driven")
    with pytest.raises(ValueError, match="driven"):
        fast.run_many({1: (spec, AGREED)}, 1)
    with pytest.raises(ValueError, match="agreed rules"):
        fast.run_many({1: (spec, AGREED.with_(same_tick="parry"))}, 1)


def test_heroes_who_slip_win_less_and_zero_slips_change_nothing():
    groups = [[sheet() for _ in range(8)] for _ in range(60)]
    wins = {}
    for who in ("hero", "hero:slips=0", "hero:slips=0.6"):
        c = {i: (adventure(g[:4], g[4:8], 0.65, 0.05, True, who), AGREED) for i, g in enumerate(groups)}
        wins[who] = sum(r["end"] == "goal" for v in fast.run_many(c, 10).values() for r in v)
    assert wins["hero"] == wins["hero:slips=0"] > wins["hero:slips=0.6"] + 60
