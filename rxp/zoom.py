"""Two tick sizes in one world: a trial, not an agreed rule.

The world clock counts small ticks. Settings listed in `fine` act in small
ticks; everything else (other settings, travel, sources, afflictions such as a
fever) keeps regular ticks, each `factor` small ones long. With the default
factor a small tick is 6 minutes if a regular tick is an hour. Sheets keep the
same numbers at every size.
"""


def zoom(spec, fine=(), factor=10):
    settings = spec.get("settings", [{"name": "here"}])
    unknown = set(fine) - {s["name"] for s in settings}
    if unknown:
        raise ValueError(f"unknown settings: {sorted(unknown)}")
    out = {**spec, "max_ticks": spec.get("max_ticks", 1000) * factor}
    out["settings"] = [
        {**s, "scale": s.get("scale", 1) * (1 if s["name"] in fine else factor),
         "links": {k: v * factor for k, v in s.get("links", {}).items()}} for s in settings]
    out["entities"] = []
    for e in spec["entities"]:
        e = {**e, "chars": [{**c, "refill_every": c.get("refill_every", 0) * factor}
                            for c in e["chars"]]}
        if e.get("policy", "").startswith("afflict:") or e.get("policy") == "source":
            e["scale"] = (e.get("scale") or 1) * factor
        out["entities"].append(e)
    return out
