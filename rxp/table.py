"""A session at the table: players decide, the engine is the referee, and
everything is written down.

    python -m rxp.table DIR                      what the players see now
    python -m rxp.table DIR act '[{...}, ...]'   decisions, in the order asked
    python -m rxp.table DIR debrief 'text'       afterwards

DIR holds campaign.json, table.json ({"seed", "seats", "title"}), and optionally
prep.md. A decision names the hero: {"hero": "Knight", "do": "harm", ...}. It may
carry "say" (in character), "why" (the player's reasoning), "times" (repeat while
nothing changes) and, with "wait", "ticks". Without "do" it is talk, or XP spent:
{"hero", "improve": "sword", "what": "speed"} or {"hero", "learn": name, "type"}.
The party stays together: when one travels, everybody goes. Talk needs somebody
in the same setting, and the players only know what is there.

The session is replayed from its seed and its decisions, like `rxp.play`, and
transcript.md is written anew each time.
"""
import json
import os
import re
import sys

from .engine import Game, IllegalAction
from .build import price
from .play import NeedDecision
from .policies import WAIT
from .rates import TICK
from .rules import FIRST_CLOCK as AGREED, PRESETS

EXTRA = ("hero", "say", "why", "times", "ticks")


class TableGame(Game):
    """A game that remembers who could see what."""

    def __init__(self, spec, seats, decisions, seed, rules=AGREED):
        self.seats, self.left, self.used = seats, list(decisions), 0
        self.story, self.standing, self.march = [], {}, {}
        super().__init__(spec, rules, seed, {n: self.seat for n in seats}, log=True)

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

    def aside(self, e, d):
        """Talk, or XP spent: takes no turn."""
        speaker = self.world.entities.get(d.get("hero"))
        if speaker is None or speaker.name not in self.seats or speaker.out_at is not None:
            raise IllegalAction(f"{d.get('hero')} can't speak or act")
        if speaker.setting != e.setting:
            raise IllegalAction(f"{speaker.name} is somewhere else; nobody here can hear them")
        self.story.append(("talk", self.tick, d))
        if "improve" in d:
            self.improve(speaker, d["improve"], d.get("what"))
        elif "learn" in d:
            self.learn(speaker, d["learn"], d.get("type"))

    def _declare_all(self):
        super()._declare_all()
        for n, act in self.march.items():        # those who had already decided
            e = self.world.entities[n]
            self._drop(e)
            self.declare(e, act)
        self.march = {}

    def seat(self, game, e):
        if e.name in self.march:
            return self.march.pop(e.name)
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
            self.aside(e, self.left[0])
            self.left.pop(0)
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
            if act.get("whole") and act.get("with") in e.chars:
                act["put"] = e.chars[act["with"]].amount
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
        if act["do"] == "travel":
            for n in self.seats:
                h = self.world.entities[n]
                if h is not e and h.out_at is None and h.setting == e.setting:
                    self.march[n] = act
                    self.standing.pop(n, None)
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
        """Who stands where with what, around the party, for the transcript."""
        places = {self.world.entities[n].setting for n in self.seats if self.world.entities[n].out_at is None}
        return "; ".join(f"{e.name} ({', '.join(f'{c.name} {c.amount}' for c in e.chars.values())})"
                         for e in self.world.entities.values()
                         if e.setting in places and e.out_at is None and e.on is None)


def clock(t):
    return f"{t / TICK:.1f}"


def replay(spec, conf, decisions):
    rules = PRESETS["agreed"].with_(**conf.get("rules", {}))
    g = TableGame(spec, conf["seats"], decisions, conf["seed"], rules)
    try:
        return g, "done", g.run()
    except NeedDecision as need:
        return g, "decide", need.who
    except IllegalAction as why:
        return g, "refused", str(why)


def recovery(c):
    return f"{c.fixed}+d{c.variable}" if c.variable else str(c.fixed)


def screen(g, conf, who):
    """What the players see when it is `who`'s turn to decide: only what is in
    the same setting, and what they know about it."""
    e = g.world.entities[who]
    out = [f"Tick {clock(g.tick)}. {who} decides, at {e.setting}.", "", "The party:"]
    for n in g.seats:
        h = g.world.entities[n]
        if h.out_at is not None:
            out.append(f"  {n}: out of play")
            continue
        if h.setting != e.setting:
            out.append(f"  {n}: not here")
            continue
        busy, doing = g.pending.get(n), "idle"
        if busy:
            a = busy.act
            doing = f"{a['do']} {a['to']}" + (f" with {a['put']} from {a['with']}" if "put" in a else "") + \
                f", lands at {clock(busy.due)}"
        out.append(f"  {n} (XP to spend {h.xp:g}; {doing})")
        for c in h.chars.values():
            cost = ", ".join(f"{name} {price(c.level, k)}" for name, k in
                             (("Resource", "amount"), ("fixed", "fixed"), ("variable", "variable"), ("speed", "speed")))
            out.append(f"    {c.name} ({c.type}): level {c.level}, Resources {c.amount} of {c.full}, "
                       f"recovery {recovery(c)}, speed {c.speed}" + (f"  [one more, in XP: {cost}]" if n == who else ""))
    out.append("Here:")
    for t in g.here(e):
        if t.name in g.seats or t.total <= 0:
            continue
        out.append(f"  {t.name}" + (" (is doing something)" if t.name in g.pending else ""))
        for x in t.chars.values():
            what = {w for n in g.seats if g.world.entities[n].setting == e.setting
                    for (a, b, w) in g.world.entities[n].known if (a, b) == (t.name, x.name)}
            facts = [x.type] if what else ["you can't tell its type"]
            if "all" in what:
                facts += [f"level {x.level}", f"Resources {x.amount}", f"recovery {recovery(x)}", f"speed {x.speed}"]
            out.append(f"    {x.name}: {', '.join(facts)}")
    out.append("Ways out: " + ", ".join(f"{k} ({x // TICK} ticks)"
                                        for k, x in g.world.settings[e.setting].links.items()))
    met = [x.name for x in g.world.goals.values() if x.met_at is not None]
    out.append("Done: " + (", ".join(met) or "nothing yet"))
    return "\n".join(out)


def told(d):
    """A decision in plain words."""
    do, put = d.get("do"), d.get("put")
    if "improve" in d:
        return f"spends XP: one more {'Resource' if d.get('what') == 'amount' else d.get('what')} for {d['improve']}"
    if "learn" in d:
        return f"spends XP: learns {d['learn']} ({d.get('type')})"
    more = f", {d['times']} times" if d.get("times", 1) > 1 else ""
    if do == "harm":
        return f"harm: {put} Resources from {d.get('with')} against {d.get('to')}" + \
            (f" ({d['pool']})" if d.get("pool") else "") + more
    if do == "gift" and d.get("whole"):
        return f"gift: hands {d.get('with')} to {d.get('to')}"
    if do == "gift":
        return f"gift: {put} Resources from {d.get('with')} into {d.get('to')}'s {d.get('into')}{more}"
    if do == "perceive":
        return f"perception: {put} Resources from {d.get('with')} to study {d.get('to')}" + \
            (f" ({d['pool']})" if d.get("pool") else "")
    if do == "travel":
        return f"the party travels to {d.get('to')}"
    if do == "wait":
        return f"waits {d.get('ticks', 1)} ticks"
    return ", ".join(f"{k} {v}" for k, v in d.items())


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
            out += ["", f"> Refused by the rules: {bad['decision'].get('hero')}, {told(bad['decision'])}. {bad['reason']}."]
        n += 1
        order = {k: v for k, v in item.items() if k not in ("hero", "say", "why")}
        out += ["", f"**{item.get('hero', 'Table')}** `{clock(tick)}`" + (f": {item['say']}" if item.get("say") else "")]
        if item.get("why"):
            out += ["", f"*Thinking:* {item['why']}"]
        if order:
            out += ["", f"**Decision:** {told(order)}", ""] + ([f"Here now: {more[0]}", ""] if more else [])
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
        print(screen(g, conf, data))


if __name__ == "__main__":
    main(sys.argv[1:])
