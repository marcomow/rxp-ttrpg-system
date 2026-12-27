"""The Rust engine (fast/), behind the same call as `batch.run_many`.

It knows the agreed rules only, with any type table (and the gifts of
GIFTS_CONVERT, so that finished trials can be repeated). Older variants and
transcripts stay with the Python engine, which gives the same game for the
same scenario and seed.

Build it once with: cargo build --release --manifest-path fast/Cargo.toml
"""
import json
import os
import subprocess

from .rules import AGREED

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fast")
BINARY = os.path.join(ROOT, "target", "release", "rxp-fast")


def available():
    return os.path.exists(BINARY)


def knows(rules):
    """Does the Rust engine have these rules?"""
    return (rules.table is not None and rules.gift_types in ("keeps", "table")
            and rules.giving in ("none", "effort")
            and rules.with_(table=AGREED.table, gift_types=AGREED.gift_types, giving=AGREED.giving) == AGREED)


def run_many(cases, games, seed=0, workers=None):
    """cases: {key: (spec, rules)}. Returns {key: [result, ...]}, in seed order."""
    for key, (_, rules) in cases.items():
        if not knows(rules):
            raise ValueError(f"{key}: only the agreed rules are in the Rust engine")
    jobs = [{"spec": spec, "table": [[a, b, m] for (a, b), m in rules.table.items()],
             "gifts_convert": rules.gift_types == "table",
             "effort": rules.giving == "effort", "seed": seed, "games": games}
            for spec, rules in cases.values()]
    p = subprocess.run([BINARY], input=json.dumps({"workers": workers, "jobs": jobs}).encode(), stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE)
    if p.returncode == 2:
        raise ValueError(p.stderr.decode())  # a scenario it can't play
    if p.returncode:
        raise RuntimeError(p.stderr.decode())
    out = json.loads(p.stdout)
    for results in out:
        for r in results:
            r["did"] = {(who, what): n for who, what, n in r["did"]}
            r["xp"] = dict(r["lost"])  # one XP for each lost Resource
    return dict(zip(cases, out))
