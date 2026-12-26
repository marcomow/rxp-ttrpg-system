"""Agreed 26 December 2026: ticks as a resolution, speed as a rate.

One clock for the whole world. 10 micro ticks = 1 tick, 10 ticks = 1 macro tick
(very roughly minute, hour, day). A speed says how many Resources per which
unit: 3 per tick, 1 per macro tick, 20 per micro tick. Recovery has a unit too,
the same one unless the sheet says otherwise. Zooming only changes how often
people decide.
"""
MICRO, TICK, MACRO = 1, 10, 100


def rates(spec, zoom=TICK, zooms=None, units=None):
    """An ordinary scenario on the shared clock.

    zoom: how often people decide, everywhere. zooms: {setting: zoom} where it
    differs. units: {characteristic name: (speed unit, recovery unit)}.
    """
    zooms, units = zooms or {}, units or {}
    out = {**spec, "clock": "rate", "max_ticks": spec.get("max_ticks", 1000) * TICK}
    out["settings"] = [
        {**s, "scale": zooms.get(s["name"], zoom),
         "links": {k: v * TICK for k, v in s.get("links", {}).items()}}
        for s in spec.get("settings", [{"name": "here"}])]
    out["entities"] = []
    for e in spec["entities"]:
        # What used to be a slower personal clock is now simply a slower unit.
        own = TICK * (e.get("scale") or 1)
        chars = []
        for c in e["chars"]:
            per, back = units.get(c["name"], (c.get("per", own), c.get("recover_per", own)))
            chars.append({**c, "per": per, "recover_per": back,
                          "refill_every": c.get("refill_every", 0) * TICK})
        out["entities"].append({**{k: v for k, v in e.items() if k != "scale"}, "chars": chars})
    return out
