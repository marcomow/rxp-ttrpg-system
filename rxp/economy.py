"""Exact checks on type tables: no simulation needed."""
import math

from .rules import BASE, TYPES


def pump(price, types=TYPES):
    """Look for a loop of trades that ends with more than it started with.

    Returns (gain, loop) or None. Bellman-Ford on -log(price): a negative
    cycle is a money pump.
    """
    types = list(types)
    dist, prev = {t: 0.0 for t in types}, {t: None for t in types}
    last = None
    for _ in types:
        last = None
        for a in types:
            for b in types:
                if a == b:
                    continue
                w = -math.log(price(a, b))
                if dist[a] + w < dist[b] - 1e-9:
                    dist[b], prev[b], last = dist[a] + w, a, b
        if last is None:
            return None
    for _ in types:
        last = prev[last]
    loop, at = [last], prev[last]
    while at != last:
        loop.append(at)
        at = prev[at]
    loop.append(last)
    loop.reverse()
    gain = 1.0
    for a, b in zip(loop, loop[1:]):
        gain *= price(a, b)
    return gain, loop


def ring_is_fair(rules):
    """Every base type has the same total strength and the same total weakness."""
    out = {sum(rules.mult(a, b) for b in BASE) for a in BASE}
    inn = {sum(rules.mult(a, b) for a in BASE) for b in BASE}
    return len(out) == 1 and len(inn) == 1
