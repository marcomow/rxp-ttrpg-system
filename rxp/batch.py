"""Run many games in parallel and summarise them. Results don't depend on the
number of workers or on the engine: game i always uses seed `seed + i`."""
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from statistics import mean, quantiles

from . import fast
from .engine import play


def _chunk(job):
    key, spec, rules, seeds = job
    return key, [play(spec, rules, s) for s in seeds]


def wilson(wins, n):
    """95% interval for a win rate."""
    if not n:
        return (0.0, 1.0)
    z, p = 1.96, wins / n
    mid = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (max(0.0, mid - half), min(1.0, mid + half))


def run_many(cases, games, seed=0, workers=None, size=250, engine=None):
    """cases: {key: (spec, rules)}. Returns {key: [result, ...]}, in seed order.
    `engine`: "rust", "python", or None for Rust wherever it can play the case."""
    if engine == "rust" or engine is None and fast.available() and all(fast.knows(r) for _, r in cases.values()):
        try:
            return fast.run_many(cases, games, seed, workers)
        except ValueError as e:
            if engine:
                raise
            print(f"playing in Python instead: {e}".strip(), file=sys.stderr)
    jobs = [(k, spec, rules, range(seed + a, seed + min(a + size, games)))
            for k, (spec, rules) in cases.items() for a in range(0, games, size)]
    out = {k: [] for k in cases}
    workers = workers or os.cpu_count() or 1
    if workers == 1:
        done = map(_chunk, jobs)
        for k, rs in done:
            out[k] += rs
        return out
    with ProcessPoolExecutor(workers) as ex:
        for k, rs in ex.map(_chunk, jobs):
            out[k] += rs
    return out


def summary(results, side):
    n = len(results)
    wins = sum(r["winner"] == side for r in results)
    # Everybody out at once, or nobody able to finish: half a win each.
    draws = sum(r["winner"] is None and r["end"] != "defeat" for r in results)
    ticks = [r["ticks"] for r in results]
    left = [r["left"].get(side, 0) for r in results]
    q = quantiles(ticks, n=10) if n > 1 else ticks * 9
    ends = {}
    for r in results:
        ends[r["end"]] = ends.get(r["end"], 0) + 1
    return {"games": n, "win": wins / n, "win95": wilson(wins, n),
            "draw": draws / n, "score": (wins + draws / 2) / n,
            "ticks": mean(ticks), "ticks10": q[0], "ticks90": q[-1],
            "left": mean(left), "ends": ends}
