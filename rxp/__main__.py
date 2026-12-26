import argparse
import json
import random
import sys

from .batch import run_many, summary
from .engine import play
from .model import World, load
from .rates import MICRO, rates
from .rules import PRESETS
from .zoom import zoom


def rules_from(args):
    r = PRESETS[args.rules]
    for item in args.set or []:
        k, _, v = item.partition("=")
        if not hasattr(r, k) or not v:
            sys.exit(f"unknown rule switch: {item}")
        old = getattr(r, k)
        if isinstance(old, bool):
            if v.lower() not in ("true", "false"):
                sys.exit(f"{k} is true or false")
            v = v.lower() == "true"
        else:
            v = type(old)(v)
        r = r.with_(**{k: v})
    return r


def main():
    p = argparse.ArgumentParser(prog="rxp")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, text in (("run", "one game, with its story"), ("batch", "many games, summarised"),
                       ("budget", "Resources per type in each setting"),
                       ("play", "take a seat, one decision at a time")):
        q = sub.add_parser(name, help=text)
        q.add_argument("scenario")
        q.add_argument("--rules", choices=sorted(PRESETS), default="agreed")
        q.add_argument("--set", action="append", metavar="SWITCH=VALUE")
        q.add_argument("--seed", type=int, default=0)
        q.add_argument("--fine", action="append", metavar="SETTING",
                       help="act in small ticks there, ten to a regular tick")
        if name == "batch":
            q.add_argument("--games", type=int, default=10000)
            q.add_argument("--side", default="party")
        if name == "play":
            q.add_argument("--seat", action="append", required=True)
            q.add_argument("--decisions", help="JSON file with the list of decisions so far")
    q = sub.add_parser("experiments", help="the standard set of balance questions")
    q.add_argument("--games", type=int, default=1000)
    q.add_argument("--out", default="results/experiments.json")
    q = sub.add_parser("campaign", help="a campaign from one dial and a theme")
    q.add_argument("--difficulty", default="5", help="1 to 10, or 'roll'")
    q.add_argument("--theme", default="dragon")
    q.add_argument("--party", type=int, default=3, help="how many heroes, 1 to 5")
    q.add_argument("--seed", type=int, default=0)
    q.add_argument("--desk", action="append", metavar="KNOB=VALUE",
                   help="fine-tune: boss, ambush, troubles, gifts, rest, distance, villages, needed, luck")
    q.add_argument("--save", help="write the scenario here, for run, batch and play")
    a = p.parse_args()

    if a.cmd == "campaign":
        from .campaign import Desk, make, save
        knobs = {}
        for item in a.desk or []:
            k, _, v = item.partition("=")
            if k not in Desk.__dataclass_fields__ or k in ("threat", "places") or not v:
                sys.exit(f"unknown knob: {item}")
            knobs[k] = type(getattr(Desk, k))(v)
        if a.difficulty == "roll":
            number = random.randint(1, 10)
        elif a.difficulty.isdigit() and 1 <= int(a.difficulty) <= 10:
            number = int(a.difficulty)
        else:
            sys.exit("the difficulty is a whole number from 1 to 10, or 'roll'")
        spec, text = make(a.theme, number, a.party, a.seed, **knobs)
        print(text)
        if a.save:
            save(spec, a.save)
        return

    if a.cmd == "experiments":
        from .experiments import everything
        out = everything(a.games)
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=1)
        return
    spec, rules = load(a.scenario), rules_from(a)
    if rules.clock == "rate":
        if spec.get("clock") != "rate":
            spec = rates(spec, zooms={s: MICRO for s in a.fine or ()})
    elif a.fine:
        spec = zoom(spec, a.fine)
    if a.cmd == "run":
        res = play(spec, rules, a.seed, log=True)
        for t, line in res.pop("log"):
            print(f"{t:>5}  {line}")
        print(json.dumps(res, indent=1))
    elif a.cmd == "batch":
        res = run_many({"x": (spec, rules)}, a.games, a.seed)["x"]
        print(json.dumps(summary(res, a.side), indent=1))
    elif a.cmd == "budget":
        w = World(spec)
        for s in w.settings:
            print(s, w.budget(s))
    else:
        from .play import step
        decisions = load(a.decisions) if a.decisions else []
        kind, data, log = step(spec, rules, a.seed, a.seat, decisions)
        print(json.dumps({"status": kind, "log": log[-12:], kind: data}, indent=1))


if __name__ == "__main__":
    main()
