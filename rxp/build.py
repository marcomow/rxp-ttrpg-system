"""How an entity is made, player or not: a pool of spare XP, spent step by step.

A step either opens a new characteristic or improves one: more Resources, more
recovery (fixed or variable) or more speed. Improving gets dearer with the
characteristic's level, so at some point a new one is the better buy.

    level = 1 + every step taken in recovery and speed

which is what Marko's example sheets say: fixed 2, variable 1, speed 2 is level 5;
fixed 3, speed 1 is level 4.

From the rules document: a step to level L costs L x 10 XP, three times that for
fixed recovery. ASSUMED here, because the document has no price for them:
Resources cost 2 XP times the level each and don't raise it; opening costs the 10
XP of level 1 and brings 5 Resources and speed 1.
"""
OPEN_COST, OPEN_WITH = 10, 5
RESOURCE_COST = 2
STEPS = {"fixed": 3, "variable": 1, "speed": 1}
MIX = {"amount": 0.4, "fixed": 0.25, "speed": 0.2, "variable": 0.15}


def new(name, type):
    return {"name": name, "type": type, "amount": OPEN_WITH, "level": 1, "fixed": 0, "variable": 0,
            "speed": 1, "paid": {"amount": OPEN_COST}}


def price(level, what):
    """What one more of `what` costs a characteristic of this level."""
    return RESOURCE_COST * level if what == "amount" else 10 * (level + 1) * STEPS[what]


def value(char):
    """The XP that went into a characteristic."""
    return sum(char["paid"].values())


def choose(chars, plan, xp):
    """The next purchase for `plan`: ("open", item, cost), (what, name, cost) or
    None. plan: [{"name", "type", "share", "mix"}]. The part that is furthest
    behind its share comes first; if it is too dear, the next affordable one."""
    options = []
    for item in plan:
        c = chars.get(item["name"])
        if c is None:
            options.append((0, 0, "open", item, OPEN_COST))
            continue
        paid = c["paid"]
        spent = sum(paid.values()) / item["share"]
        for what, part in (item.get("mix") or MIX).items():
            if part:
                options.append((spent, paid.get(what, 0) / part, what, item["name"], price(c["level"], what)))
    options.sort(key=lambda o: o[:2])
    return next(((what, which, cost) for _, _, what, which, cost in options if cost <= xp), None)


def improve(c, what, cost):
    c[what] += 1
    c["level"] += what != "amount"
    c["paid"][what] = c["paid"].get(what, 0) + cost


def build(plan, xp):
    """Spend a pool of XP. Returns (characteristics, what is spare, the steps)."""
    chars, steps = {}, []
    while (step := choose(chars, plan, xp)) is not None:
        what, which, cost = step
        if what == "open":
            chars[which["name"]] = new(which["name"], which["type"])
            steps.append(f"open {which['name']} ({which['type']}): {cost} XP")
        else:
            improve(chars[which], what, cost)
            steps.append(f"{which} {what} to {chars[which][what]}: {cost} XP")
        xp -= cost
    return list(chars.values()), xp, steps


def show(name, chars, spare):
    """A sheet the way Marko writes it."""
    lines = [f"{name} (spare XP {spare})"]
    for c in chars:
        lines.append(f"- {c['name'].capitalize()} ({c['type']}): Level {c['level']}, Resources {c['amount']}, "
                     f"Recovery (fixed {c['fixed']}, variable {c['variable']}), Speed {c['speed']}")
    return "\n".join(lines)
