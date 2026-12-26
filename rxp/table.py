"""A session at the table: players decide, the engine is the referee, and
everything is written down.

    python -m rxp.table DIR                      what the players see now
    python -m rxp.table DIR act '[{...}, ...]'   decisions, in the order asked
    python -m rxp.table DIR debrief 'text'       afterwards

DIR holds campaign.json, table.json ({"seed", "seats", "title"}), and optionally
prep.md. A decision names the hero: {"hero": "Knight", "do": "harm", ...}. It may
carry "say" (in character), "why" (the player's reasoning), "times" (repeat while
nothing changes) and, with "wait", "ticks". Without "do" it is only talk.

The session is replayed from its seed and its decisions, like `rxp.play`, and
transcript.md is written anew each time.
"""
import json
import os
import re
import sys

from .engine import Game, IllegalAction
from .play import NeedDecision, view
from .policies import WAIT
from .rates import TICK
from .rules import AGREED

EXTRA = ("hero", "say", "why", "times", "ticks")


class TableGame(Game):
    """A game that remembers who could see what."""

    def __init__(self, spec, seats, decisions, seed):
        self.seats, self.left, self.used = seats, list(decisions), 0
        self.story, self.standing = [], {}
        super().__init__(spec, AGREED, seed, {n: self.seat for n in seats}, log=True)

    def note(self, text):
        super().note(text)
        heroes = [self.world.entities[n] for n in self.seats]
        places = {h.setting for h in heroes if h.out_at is None or h.out_at == self.tick}
        # The longest name first: "People" is not "People of the hills".
        who = next((e for n, e in sorted(self.world.entities.items(), key=lambda x: -len(x[0]))
                    if text.startswith(n)), None)
        seen = None
        if who is None or who.name in self.seats or who.setting in places:
            seen = text
            hit = re.search(r" on (.+): -\d+ \(left (\d+)\)$", text)
            t = hit and self.world.entities.get(hit[1])
            if t and t.name not in self.seats and not self.known(t):
                seen = text[:text.rindex(" (left")]
        self.story.append(("event", self.tick, text, seen))

    def known(self, t):
        """The players tell each other what they know."""
        return all(any((t.name, c, "all") in self.world.entities[n].known for n in self.seats) for c in t.chars)

    def seat(self, game, e):
        near = frozenset(o.name for o in self.here(e) if o.total > 0)
        s = self.standing.get(e.name)
        if s:
            act, times, until, was = s
            if act["do"] == "wait" and self.tick < until and was == near:
                return WAIT
            if act["do"] != "wait" and times > 0 and was == near and self.fits(e, act):
                self.standing[e.name] = (act, times - 1, until, was)
                return act
            del self.standing[e.name]
        while self.left and not self.left[0].get("do"):
            self.story.append(("talk", self.tick, self.left.pop(0)))
            self.used += 1
        if not self.left:
            raise NeedDecision(e.name)
        d = self.left[0]
        if d.get("hero") != e.name:
            raise IllegalAction(f"it is {e.name}'s decision now, not {d.get('hero')}'s")
        act = {k: v for k, v in d.items() if k not in EXTRA}
        if act["do"] != "wait" and act["do"] != "travel":
            t = self.world.entities.get(act.get("to"))
            if t and act["do"] in ("harm", "perceive") and act.get("pool") is None and t.chars:
                act["pool"] = next(iter(t.chars))
        # Checked here, so that a wrong decision is refused before it counts.
        if act["do"] == "travel":
            if act.get("to") not in self.world.settings[e.setting].links:
                raise IllegalAction(f"no way from {e.setting} to {act.get('to')}")
        elif act["do"] != "wait":
            self.declare(e, act)
            del self.pending[e.name]
        self.left.pop(0)
        self.used += 1
        self.story.append(("decision", self.tick, d, self.sheet()))
        until = self.tick + max(1, int(d.get("ticks", 1))) * TICK
        self.standing[e.name] = (act, int(d.get("times", 1)) - 1, until, near)
        return act

    def _next(self):
        """Whoever waits is woken on time, even when nothing else happens."""
        soon = [until for n, (act, _, until, _) in self.standing.items()
                if act["do"] == "wait" and until > self.tick and self.world.entities[n].out_at is None]
        usual = super()._next()
        return min(soon + ([usual] if usual is not None else [])) if soon or usual is not None else None

    def fits(self, e, act):
        t = self.world.entities.get(act.get("to"))
        c = e.chars.get(act.get("with"))
        return bool(t and c and t.total > 0 and t.side != e.side and 0 < act["put"] < e.total
                    and act["put"] <= c.amount and t.setting == e.setting)

    def sheet(self):
        """Where everybody stands, for the master's side of the transcript."""
        return "; ".join(f"{e.name} {e.total} at {e.setting}" for e in self.world.entities.values()
                         if e.side != "source" and e.on is None and e.out_at is None)


def clock(t):
    return f"{t / TICK:.1f}"


def replay(spec, conf, decisions):
    g = TableGame(spec, conf["seats"], decisions, conf["seed"])
    try:
        return g, "done", g.run()
    except NeedDecision as need:
        return g, "decide", need.who
    except IllegalAction as why:
        return g, "refused", str(why)


def screen(g, who):
    """What the players see when it is `who`'s turn to decide."""
    e = g.world.entities[who]
    v = view(g, e)
    for o in v["here"]:                          # knowledge is shared at the table
        t = g.world.entities[o["name"]]
        for c in o["characteristics"]:
            x = t.chars[c["characteristic"]]
            what = {w for n in g.seats for (a, b, w) in g.world.entities[n].known if (a, b) == (t.name, x.name)}
            if t.name in g.seats:
                what = {"type", "all"}
            if what:
                c["type"] = x.type
            if "all" in what:
                c.update(amount=x.amount, level=x.level, speed=x.speed)
    out = [f"Tick {clock(g.tick)}. {who} decides, at {e.setting}.", "The party:"]
    for n in g.seats:
        h = g.world.entities[n]
        c = next(iter(h.chars.values()))
        busy = g.pending.get(n)
        doing = "out of play" if h.out_at is not None else "idle"
        if busy:
            a = busy.act
            doing = f"{a['do']} {a['to']}" + (f" with {a['put']}" if "put" in a else "") + f", lands at {clock(busy.due)}"
        back = f"{c.fixed}+d{c.variable}" if c.variable else c.fixed
        out.append(f"  {n}: {c.amount} of {c.full} {c.type} ('{c.name}'), speed {c.speed}, recovery {back} per tick, "
                   f"level {c.level}, XP {h.xp:g}; at {h.setting}; {doing}")
    out.append("Here:")
    for o in v["here"]:
        if o["name"] not in g.seats:
            for c in o["characteristics"]:
                facts = ", ".join(f"{k} {c[k]}" for k in ("type", "amount", "level", "speed") if k in c)
                out.append(f"  {o['name']}, '{c['characteristic']}': {facts or 'you see nothing more'}"
                           + (" (is doing something)" if o["in_flight"] else ""))
    out.append("Ways out: " + ", ".join(f"{k} ({x // TICK} ticks)" for k, x in v["ways_out"].items()))
    out.append("Open goals: " + "; ".join(
        f"{x['goal']} ({', '.join(f'{n} {c} {op} {val}' for n, c, op, val in x['conditions'])})"
        for x in v["open_goals"]))
    boss = [o for o in g.world.entities.values() if g.policies[o.name] is not None and o.goals and o.out_at is None]
    hub = g.world.entities.get("People")
    if hub and any(b.setting == hub.setting for b in boss):
        out.append(f"News: {boss[0].name} is at {hub.setting}, feeding on the people!")
    return "\n".join(out)


def transcript(conf, prep, g, kind, data, refused, debrief):
    out = [f"# {conf['title']}", ""]
    if prep:
        out += [prep.strip(), ""]
    out += ["## The session", "", "Times are in ticks. *(hidden)* marks what the players could not see.", ""]
    n = 0
    for what, tick, item, *more in g.story:
        if what == "event":
            seen = more[0]
            extra = "" if seen == item else " *(hidden)*" if seen is None else " *(the players don't see what is left)*"
            out += [f"- `{clock(tick)}` {item}{extra}"]
            continue
        for bad in (b for b in refused if b["at"] == n):
            out += ["", f"> Refused by the rules: `{json.dumps(bad['decision'], ensure_ascii=False)}`: {bad['reason']}"]
        n += 1
        order = {k: v for k, v in item.items() if k not in ("hero", "say", "why")}
        out += ["", f"**{item.get('hero', 'Table')}** `{clock(tick)}`" + (f": {item['say']}" if item.get("say") else "")]
        if item.get("why"):
            out += ["", f"*Thinking:* {item['why']}"]
        if order:
            out += ["", f"Decision: `{json.dumps(order, ensure_ascii=False)}`", "", f"Standing: {more[0]}", ""]
        else:
            out += [""]
    if kind == "done":
        out += ["", "## The end", "", f"**{'The heroes win' if data['winner'] == 'party' else 'The heroes lose'}** "
                f"at tick {clock(data['ticks'])} ({data['end']}).", "", "```", json.dumps(data, indent=1), "```"]
    if debrief:
        out += ["", "## Debrief", "", debrief.strip()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)) + "\n"


def main(argv):
    if not argv:
        sys.exit(__doc__)
    at = lambda name: os.path.join(argv[0], name)

    def read(name, default):
        if not os.path.exists(at(name)):
            return default
        with open(at(name), encoding="utf-8") as f:
            return json.load(f) if name.endswith(".json") else f.read()

    def write(name, data):
        with open(at(name), "w", encoding="utf-8") as f:
            f.write(data if isinstance(data, str) else json.dumps(data, indent=1, ensure_ascii=False))
    spec, conf = read("campaign.json", None), read("table.json", None)
    done, refused, debrief = read("decisions.json", []), read("refused.json", []), read("debrief.md", "")
    problem = None
    g, kind, data = replay(spec, conf, done)
    before = len(g.story)
    if argv[1:2] == ["act"]:
        new = json.loads(argv[2])
        new = [new] if isinstance(new, dict) else new
        g, kind, data = replay(spec, conf, done + new)
        kept = done + new
        if kind == "refused":
            problem = data
            refused.append({"at": g.used, "decision": kept[g.used], "reason": data, "dropped": kept[g.used + 1:]})
            kept = kept[:g.used]
            g, kind, data = replay(spec, conf, kept)
        done = kept
        write("decisions.json", done)
        write("refused.json", refused)
    elif argv[1:2] == ["debrief"]:
        debrief = argv[2]
        write("debrief.md", debrief)
    write("transcript.md", transcript(conf, read("prep.md", ""), g, kind, data, refused, debrief))
    print("Since your last decision:")
    for what, tick, item, *more in g.story[before if argv[1:2] == ["act"] else -12:]:
        if what == "event" and more[0]:
            print(f"  {clock(tick)}  {more[0]}")
    if problem:
        print(f"\nREFUSED: {problem}. That decision and any after it were not taken.")
    print()
    if kind == "done":
        print(f"THE END: {'you win' if data['winner'] == 'party' else 'you lose'} at tick {clock(data['ticks'])}, {data['end']}.")
    else:
        print(screen(g, data))


if __name__ == "__main__":
    main(sys.argv[1:])
