"""TRIAL: can you run away, and can you abuse it? (docs/TRIAL_RETREAT.md)

Run with: python -m rxp.retreat_experiments
"""
import json
from statistics import mean

from .engine import play
from .policies import WAIT, band
from .rules import FIRST_CLOCK as AGREED

LEAVING = ("stay", "one", "in_flight", "gone")


def place(foes, typ="psychological", amount=20, speed=3, bed=True, road=3):
    """A knight, a bad matchup, and a bed some way down the road."""
    chars = [{"name": "strength", "type": typ, "amount": amount, "speed": speed, "fixed": 1, "variable": 3}]
    spec = {"clock": "rate", "max_ticks": 3000,
            "settings": [{"name": "camp", "scale": 10, "links": {"inn": road * 10}},
                         {"name": "inn", "scale": 10, "links": {"camp": road * 10}}],
            "entities": [{"name": "Knight", "side": "party", "setting": "camp", "chars": [
                {"name": "sword", "type": "physical", "amount": 18, "speed": 3, "fixed": 3, "variable": 2}]}]
            + [{"name": f"Foe {i + 1}", "side": "negative", "setting": "camp", "policy": "smart", "chars": chars}
               for i in range(foes)],
            "goals": [{"name": "won", "conditions": [[f"Foe {i + 1}", "strength", "<=", 0] for i in range(foes)]}],
            "end": "won"}
    if bed:
        spec["entities"].append({"name": "Bed", "side": "source", "setting": "inn", "policy": "positive", "chars": [
            {"name": "rest", "type": "physical", "amount": 7, "speed": 3, "refill": 4, "refill_every": 80}]})
    return spec


def leaves_after(ticks):
    """Fights for a while, then only wants to get away."""
    fight = band()

    def policy(game, e):
        if e.setting == "inn":
            return WAIT
        return {"do": "travel", "to": "inn"} if game.tick >= ticks * 10 else fight(game, e)
    return policy


def tries(spec, policy, rule, games=300):
    return [play(spec, AGREED.with_(leaving=rule), s, {"Knight": policy}) for s in range(games)]


def main():
    out = {}
    for rule in LEAVING:
        away = {}
        for foes in (1, 2, 3, 5):
            res = tries(place(foes, amount=8 if foes > 1 else 20, speed=2 if foes > 1 else 3, bed=False),
                        leaves_after(1), rule, 100)
            left = [18 - r["lost"]["Knight"] for r in res]
            away[foes] = {"got away": mean(x > 0 for x in left), "left of 18": round(mean(max(0, x) for x in left), 1)}
        won = lambda policy, **kw: [mean(r["winner"] == "party" for r in tries(place(1, **kw), policy, rule)),
                                    round(mean(r["ticks"] for r in tries(place(1, **kw), policy, rule)) / 10)]
        out[rule] = {"leaves after a tick, number of foes": away,
                     "stands and fights": won(band()),
                     "runs at 12 of 18, rests, returns": won(band(flees_below=0.75))}
        print(rule, json.dumps(out[rule]))
    with open("results/retreat.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
