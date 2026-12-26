"""Does the campaign generator deliver what its dial says?

Run with: python -m rxp.campaign_experiments [part ...]
"""
import json
import os
import random
import sys
from itertools import combinations
from statistics import mean, median

from .batch import run_many, summary
from .campaign import Desk, THEMES, build, curves, even, party_of, threat_for
from .rules import AS_WRITTEN

DIALS = (1, 3, 5, 7)
OUT = "results/campaigns.json"


def drafts(n=30, seed=2026, **desk):
    """Different campaigns: party of 2 to 4 with uneven sheets, 2 to 4 villages."""
    rng, out = random.Random(seed), {}
    for i in range(n):
        size, villages = 2 + i % 3, rng.choice((3, 3, 4))
        party = [{**h, "amount": round(h["amount"] * rng.uniform(0.7, 1.4))} for h in party_of(size)]
        out[i] = (Desk(villages=villages, needed=2, **desk), rng.choice(sorted(THEMES)), party, i)
    return out


def wins(cases, games, seed=10_000):
    """Fresh games: never the ones used for tuning."""
    return {k: summary(r, "party")["win"] for k, r in run_many(cases, games, seed=seed, size=50).items()}


def tuned(asks, games=100, dials=DIALS):
    c = curves(asks, games, AS_WRITTEN)
    return {(k, d): asks[k][0].with_(threat=threat_for(c[k], 1 - d / 10)) for k in asks for d in dials}, c


def landing(pairs):
    """pairs: [(asked share won, real share won)]"""
    off = [abs(a - b) for a, b in pairs]
    return {"asked": pairs[0][0], "average": mean(b for _, b in pairs), "typical_miss": mean(off),
            "within_10": mean(o <= 0.1 for o in off), "within_20": mean(o <= 0.2 for o in off)}


def dial():
    asks = drafts()
    desks, c = tuned(asks)
    got = wins({(k, d): (build(x, *asks[k][1:]), AS_WRITTEN) for (k, d), x in desks.items()}, 300)
    out = {"played and tuned": {d: landing([(1 - d / 10, got[k, d]) for k in asks]) for d in DIALS}}
    # The paper version: one number per party size, learned on the other half.
    paper = {}
    for (k, d), x in desks.items():
        other = [desks[j, d].threat for j in asks if j % 2 != k % 2 and len(asks[j][2]) == len(asks[k][2])]
        paper[k, d] = (build(x.with_(threat=median(other)), *asks[k][1:]), AS_WRITTEN)
    got = wins(paper, 300)
    out["table on paper"] = {d: landing([(1 - d / 10, got[k, d]) for k in asks]) for d in DIALS}
    out["negative Resources from 80% to 20% won, as a factor"] = median(
        threat_for(c[k], 0.2) / threat_for(c[k], 0.8) for k in asks)
    out["threat per party size, danger 3"] = {
        n: [round(f([desks[k, 3].threat for k in asks if len(asks[k][2]) == n]), 2) for f in (min, median, max)]
        for n in (2, 3, 4)}
    return out


def routes():
    out = {}
    for luck in (0.0, 1.0):
        asks = drafts(24, luck=luck)
        desks, _ = tuned(asks, dials=(3,))
        cases = {}
        for k in asks:
            d = desks[k, 3]
            for r in combinations(range(d.villages), 2):
                cases[k, "route", r] = (build(d, *asks[k][1:], route=r), AS_WRITTEN)
            for i in range(d.villages):
                cases[k, "one village lost", i] = (build(d, *asks[k][1:], broken=(i,)), AS_WRITTEN)
                cases[k, "one lost, but they look for another", i] = (
                    build(d, *asks[k][1:], route=[j for j in range(d.villages) if j != i]), AS_WRITTEN)
            cases[k, "straight to the end", 0] = (build(d.with_(needed=0), *asks[k][1:]), AS_WRITTEN)
            cases[k, "all villages", 0] = (build(d.with_(needed=d.villages), *asks[k][1:]), AS_WRITTEN)
        got = wins(cases, 100)
        part = {w: mean(v for (k, x, _), v in got.items() if x == w)
                for w in ("one village lost", "one lost, but they look for another", "straight to the end", "all villages")}
        by = {k: sorted(v for (j, x, _), v in got.items() if j == k and x == "route") for k in asks}
        part.update({"best route": mean(v[-1] for v in by.values()), "worst route": mean(v[0] for v in by.values()),
                     "campaigns with two routes above a third": mean(sum(x > 1 / 3 for x in v) >= 2 for v in by.values()),
                     "campaigns with every route above a third": mean(v[0] > 1 / 3 for v in by.values())})
        out["dice in the negative recovery" if luck else "plain"] = part
    return out


def drafted():
    """Danger 3, one draft against the best of six."""
    asks, out = drafts(15), {}
    for label, n in (("first draft", 1), ("best of six drafts", 6)):
        chosen = even(3, asks, AS_WRITTEN, drafts=n)
        cases = {}
        for k, (d, t, p, s, _) in chosen.items():
            cases[k, "any"] = (build(d, t, p, s), AS_WRITTEN)
            for r in combinations(range(d.villages), 2):
                cases[k, r] = (build(d, t, p, s, route=r), AS_WRITTEN)
        got = wins(cases, 100)
        by = {k: sorted(v for (j, r), v in got.items() if j == k and r != "any") for k in asks}
        out[label] = {"won": mean(got[k, "any"] for k in asks),
                      "typical_miss": mean(abs(got[k, "any"] - 0.7) for k in asks),
                      "best route": mean(v[-1] for v in by.values()), "worst route": mean(v[0] for v in by.values()),
                      "every route above a third": mean(v[0] > 1 / 3 for v in by.values())}
    return out


def desk():
    asks = drafts(24)
    desks, _ = tuned(asks, dials=(3,))
    knobs = ("boss", "ambush", "troubles", "gifts", "rest", "distance")
    cases = {(k, "as tuned", 1): (build(desks[k, 3], *asks[k][1:]), AS_WRITTEN) for k in asks}
    for k in asks:
        for kn in knobs:
            for x in (0.75, 1.25):
                cases[k, kn, x] = (build(desks[k, 3].with_(**{kn: x}), *asks[k][1:]), AS_WRITTEN)
    out = {}
    for (k, kn, x), v in wins(cases, 60).items():
        out.setdefault(kn, {}).setdefault(x, []).append(v)
    return {kn: {x: mean(v) for x, v in d.items()} for kn, d in out.items()}


def players():
    """The dial is tuned on one script. Other tables, same campaigns."""
    asks = drafts(24)
    desks, _ = tuned(asks, dials=(3,))
    cases = {}
    for k in asks:
        for p in ("band", "band_patient", "band_tired", "quest", "band_random"):
            s = build(desks[k, 3], *asks[k][1:])
            for e in s["entities"]:
                if e["side"] == "party":
                    e["policy"] = p
            cases[k, p] = (s, AS_WRITTEN)
    got = wins(cases, 60)
    return {p: mean(v for (_, q), v in got.items() if q == p) for p in dict.fromkeys(q for _, q in got)}


if __name__ == "__main__":
    parts = {"dial": dial, "routes": routes, "drafted": drafted, "desk": desk, "players": players}
    old = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    for name in sys.argv[1:] or parts:
        old[name] = parts[name]()
        print("##", name)
        for a, b in old[name].items():
            print("  ", a, b)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(old, f, indent=1)
