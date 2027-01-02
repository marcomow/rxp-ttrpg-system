//! The scripted heroes, foes, beds and helpers that play the tests. They know
//! only what their entity knows. These are measuring tools, not rules: how they
//! weigh things says nothing about how people should play.
use entities::Characteristic;
use game::{Act, Deed, Game, PARTY, Players, SOURCE, WAIT};
use interactions::{carrier, effect, effort_for};
use time::TICK;
use world::Stance;

/// How somebody thinks, and what it is willing to do.
#[derive(Clone, Debug)]
pub struct Brain {
    pub takes: bool,
    pub destroys: bool,
    pub trades: bool,
    /// Goes to bed when half its Resources are gone.
    pub rests: bool,
    /// Runs away from a fight it is losing.
    pub leaves: bool,
    /// Goes after whoever ran away.
    pub follows: bool,
    pub sees_all: bool,
    /// How much a taken Resource counts.
    pub greed: f64,
    /// How often it takes any of its options instead of the best.
    pub slips: f64,
    /// How much a Resource counts that a friend gets in a fight.
    pub helps: f64,
    pub stance: Stance,
}
impl Brain {
    pub fn hero() -> Brain {
        Brain { takes: true, destroys: true, trades: true, rests: true, leaves: true, follows: false, sees_all: false,
                greed: 1.0, slips: 0.0, helps: 0.0, stance: Stance::Negative }
    }
    pub fn hunter() -> Brain {
        Brain { leaves: false, follows: true, ..Brain::hero() }
    }
    /// Defends itself, and leaves when it is losing.
    pub fn neutral() -> Brain {
        Brain { stance: Stance::Neutral, ..Brain::hero() }
    }
    /// "hero" or "hunter", with switches: "hunter:follows=0,slips=0.1". A switch
    /// without a value is off.
    pub fn parse(text: &str) -> Result<Brain, String> {
        let (kind, rest) = text.split_once(':').unwrap_or((text, ""));
        let mut b = match kind {
            "hero" => Brain::hero(),
            "hunter" => Brain::hunter(),
            "neutral" => Brain::neutral(),
            _ => return Err(format!("unknown player {kind:?}")),
        };
        for item in rest.split(',').filter(|s| !s.is_empty()) {
            let (k, v) = item.split_once('=').unwrap_or((item, "0"));
            let v: f64 = v.parse().map_err(|_| format!("bad switch {item:?}"))?;
            let on = v != 0.0;
            match k {
                "takes" => b.takes = on,
                "destroys" => b.destroys = on,
                "trades" => b.trades = on,
                "rests" => b.rests = on,
                "leaves" => b.leaves = on,
                "follows" => b.follows = on,
                "sees_all" => b.sees_all = on,
                "greed" => b.greed = v,
                "slips" => b.slips = v,
                "helps" => b.helps = v,
                _ => return Err(format!("unknown switch {k:?}")),
            }
        }
        Ok(b)
    }
}

#[derive(Clone, Debug)]
pub enum Policy {
    /// A door, a lock, a sick child: never acts.
    Thing,
    /// A bed, a spring: gives to whoever is there. With a target, only once
    /// that is met.
    Source(Option<usize>),
    /// Once a target is met: spends its own item on somebody.
    Cures { target: usize, item: usize, who: usize, into: usize },
    Brain(Brain),
}
impl Policy {
    pub fn acts(&self) -> bool {
        !matches!(self, Policy::Thing)
    }
}

/// What a player keeps in mind between decisions.
#[derive(Default, Clone)]
struct Mind {
    /// Whoever it was fighting last.
    after: Vec<usize>,
    left: bool,
    rest: bool,
    rested: bool,
    /// When the fight began, and how much it had been hurt by then.
    met: Option<(i64, i64)>,
}

/// One policy for everybody in the story.
pub struct Scripts<'p> {
    policies: &'p [Policy],
    minds: Vec<Mind>,
}
impl<'p> Scripts<'p> {
    pub fn new(policies: &'p [Policy]) -> Self {
        Scripts { policies, minds: vec![Mind::default(); policies.len()] }
    }
}

struct Choice {
    score: f64,
    act: Act,
    /// How much it takes away per tick.
    rate: f64,
}

/// What comes back on average.
fn back(c: &Characteristic, effort: i64) -> f64 {
    let die = if c.variable > 0 { (1 + c.variable) as f64 / 2.0 } else { 0.0 };
    (effort as f64).min(c.fixed as f64 + die)
}

/// Efforts worth weighing, from small to large: everything up to one tick's
/// worth, two and three ticks' worth, and the least that does anything.
fn sizes(c: &Characteristic, top: i64, least: i64) -> impl Iterator<Item = i64> + Clone {
    let s = c.speed;
    let mut more = [least, 2 * s, 3 * s];
    more.sort_unstable();
    let more = more.into_iter().scan(s, |last, n| Some((n > std::mem::replace(last, n.max(*last))).then_some(n))).flatten();
    (1..=s.min(top)).chain(more.filter(move |&n| n <= top))
}

/// The least that still makes a difference of one.
fn unit(m: f64) -> i64 {
    (1.0 / m.min(1.0)).round_ties_even() as i64
}

fn go(to: usize) -> Act {
    Act { what: Deed::Travel, to, ..WAIT }
}

/// The most `e` can commit without spending itself out of play.
fn safe(g: &Game, e: usize, c: &Characteristic) -> i64 {
    c.amount - (g.who[e].total() == c.amount) as i64
}

/// The best way for `e` to give up to `n` of characteristic `from`: one tick's
/// effort, or enough for one to arrive, and never everything it has.
fn haul(g: &Game, e: usize, from: usize, n: i64, to: usize, into: Option<usize>) -> Option<Act> {
    let me = &g.who[e];
    let it = &me.entity.list[from];
    let mut best: Option<(f64, i64, Act)> = None;
    for (with, c) in me.entity.list.iter().enumerate().filter(|(_, c)| c.can_act()) {
        let m = g.mult(c.kind, it.kind);
        let top = effort_for(n, m).min(c.speed.max(effort_for(1, m)));
        for effort in (1..=top).rev() {
            let moves = effect(effort, m).min(n);
            let fits = if with == from { effort + moves <= it.amount } else { effort <= c.amount && moves <= it.amount };
            if moves >= 1 && fits && me.total() - effort - moves >= 1 {
                if best.as_ref().is_none_or(|b| (m, c.amount) > (b.0, b.1)) {
                    best = Some((m, c.amount, Act { what: Deed::Give, with, effort, to, on: into, from, much: moves }));
                }
                break;
            }
        }
    }
    best.map(|b| b.2)
}

/// What `e` believes `t` has. Something unknown is taken to be like the average
/// of its own, less what was seen to be knocked off.
fn guess(g: &Game, e: usize, t: usize) -> Vec<i64> {
    let n = g.who[e].entity.list.len();
    let full: i64 = (0..n).map(|c| g.full(e, c)).sum();
    let usual = (full as f64 / n as f64).round_ties_even() as i64;
    g.who[t].entity.list.iter().enumerate().map(|(i, x)| {
        if g.knows.all(e, t, i) { x.amount }
        else if x.amount <= 0 { 0 }
        else { (usual - g.knocked(t, i)).max(1) }
    }).collect()
}

/// Weighs everything `e` could do to `targets`: the share of the enemy that
/// goes, plus its own share gained or lost, per tick.
fn best(g: &Game, e: usize, targets: &[usize], b: &Brain, only: Option<usize>, mut all: Option<&mut Vec<Act>>) -> Option<Choice> {
    let (my, me) = (&g.who[e].entity.list, g.who[e].total().max(1) as f64);
    let mut best: Option<Choice> = None;
    let mut weigh = |score: f64, act: Act, rate: f64| {
        if let Some(all) = &mut all {
            all.push(act);
        }
        if best.as_ref().is_none_or(|b| score > b.score) {
            best = Some(Choice { score, act, rate });
        }
    };
    for &t in targets {
        let them = guess(g, e, t);
        let total = them.iter().sum::<i64>().max(1);
        let flying = g.time.flight(t).filter(|f| f.what.what.hits());
        let first = flying.is_some_and(|_| g.initiative(e).order(&g.initiative(t)).is_lt()) as i64;
        for (with, c) in my.iter().enumerate().filter(|(_, c)| c.can_act()) {
            let top = safe(g, e, c);
            for (on, x) in g.who[t].entity.list.iter().enumerate().filter(|(i, x)| x.amount > 0 && only.is_none_or(|n| *i == n)) {
                let act = |what, effort| Act { what, with, effort, to: t, on: Some(on), ..WAIT };
                if !g.knows.kind(e, t, on) {
                    // Three of five types are weak to any given one: 1.4 on average.
                    let effort = top.min(c.speed);
                    if effort > 0 {
                        let hit = (them[on] as f64).min(1.4 * effort as f64);
                        let d = (g.duration(e, with, effort, Deed::Reveal) + g.duration(e, with, effort, Deed::Destroy)) as f64 / TICK as f64;
                        weigh((hit / total as f64 - (effort as f64 - back(c, effort)) / me) / d, act(Deed::Reveal, effort), hit / d);
                    }
                    continue;
                }
                let m = g.mult(c.kind, x.kind);
                // Knocking out what is about to hit me.
                let stop = flying.filter(|f| f.with == Some(on) && f.what.to == e && g.knows.all(e, t, on));
                let sizes = sizes(c, top, unit(m));
                for (what, does) in [(Deed::Destroy, b.destroys), (Deed::Take, b.takes)] {
                    if !does {
                        continue;
                    }
                    for effort in sizes.clone() {
                        let hit = them[on].min(effect(effort, m));
                        if hit < 1 {
                            continue;
                        }
                        let d = g.duration(e, with, effort, what);
                        let mut value = hit as f64 / total as f64 + (-effort as f64 + back(c, effort)) / me;
                        if what == Deed::Take {
                            value += b.greed * hit as f64 / me;
                        }
                        if hit >= total {
                            value += 1.0;
                        }
                        if let Some(f) = stop.filter(|f| g.time.now + d < f.lands + first) {
                            value += hit.min(f.effort) as f64 * g.mult(x.kind, my[f.what.on.unwrap()].kind) / me;
                        }
                        let d = d as f64 / TICK as f64;
                        weigh(value / d, act(what, effort), hit as f64 / d);
                    }
                }
            }
        }
    }
    best
}

/// Giving to a friend in a fight, on the same yardstick.
fn help(g: &Game, e: usize, counts: f64, found: &mut Option<Choice>) {
    let me = &g.who[e];
    let mine = me.total().max(1) as f64;
    for o in g.here(e).filter(|&o| g.who[o].side == me.side) {
        let theirs = g.who[o].total().max(1) as f64;
        for (from, it) in me.entity.list.iter().enumerate() {
            for n in [it.amount / 4, it.amount / 2].into_iter().filter(|&n| n > 0) {
                let Some(act) = haul(g, e, from, n, o, None) else { continue };
                let d = g.duration(e, act.with, act.effort, Deed::Give) as f64 / TICK as f64;
                let cost = act.effort as f64 - back(&me.entity.list[act.with], act.effort);
                let score = (act.much as f64 * (counts / theirs - 1.0 / mine) - cost / mine) / d;
                if found.as_ref().is_none_or(|b| score > b.score) {
                    *found = Some(Choice { score, act, rate: found.as_ref().map_or(0.0, |b| b.rate) });
                }
            }
        }
    }
}

/// Any of the options, for whoever isn't thinking it through.
fn any(g: &mut Game, e: usize, targets: &[usize], b: &Brain, only: Option<usize>) -> Option<Act> {
    let mut all = vec![];
    best(g, e, targets, b, only, Some(&mut all))?;
    Some(all[g.dice.die(all.len() as i64) as usize - 1])
}

/// Turn a type that is bad against `against` into one that is good.
fn trade(g: &Game, e: usize, against: usize) -> Option<Act> {
    let mine = &g.who[e].entity.list;
    let mut out: Option<(f64, Act)> = None;
    for w in g.here(e) {
        for &on in &g.story.cast[w].sells {
            let x = &g.who[w].entity.list[on];
            if x.amount < 1 || !mine.iter().any(|c| c.kind == x.kind && c.speed > 0) {
                continue;
            }
            for (from, c) in mine.iter().enumerate().filter(|(_, c)| c.kind != x.kind && c.amount > 0) {
                let worth = g.mult(x.kind, against) / g.mult(c.kind, against);
                if worth > 1.0 && out.as_ref().is_none_or(|o| worth > o.0)
                    && let Some(act) = haul(g, e, from, x.amount, w, Some(on))
                    && carrier(&g.story.table, &g.who[w].entity, on, act.much).is_some() {
                    out = Some((worth, Act { what: Deed::Trade, ..act }));
                }
            }
        }
    }
    out.map(|o| o.1)
}

/// Gives to whoever is there and lacks most, in a type it has.
fn source(g: &Game, e: usize) -> Act {
    let (mut most, mut choice) = (0.0, WAIT);
    let me = &g.who[e];
    for o in g.here(e).filter(|&o| g.who[o].side != SOURCE && g.who[o].side != me.side) {
        for from in 0..me.entity.list.len() {
            for (into, x) in g.who[o].entity.list.iter().enumerate() {
                let (full, kind) = (g.full(o, into), me.entity.list[from].kind);
                let share = (full - x.amount) as f64 / full as f64;
                if x.kind == kind && x.amount < full && share > most
                    && let Some(act) = haul(g, e, from, full - x.amount, o, Some(into)) {
                    (most, choice) = (share, act);
                }
            }
        }
    }
    choice
}

impl Players for Scripts<'_> {
    fn decide(&mut self, g: &mut Game, e: usize) -> Act {
        let policies = self.policies;
        match &policies[e] {
            Policy::Thing => WAIT,
            Policy::Source(after) if after.is_some_and(|t| g.progress.met(t).is_none()) => WAIT,
            Policy::Source(_) => source(g, e),
            &Policy::Cures { target, item, who, into } => {
                let ready = g.progress.met(target).is_some() && g.world.together(who, e);
                ready.then(|| haul(g, e, item, g.who[e].entity.list[item].amount, who, Some(into))).flatten().unwrap_or(WAIT)
            }
            Policy::Brain(b) => self.think(g, e, b),
        }
    }
}

impl Scripts<'_> {
    fn stance(&self, e: usize) -> Option<Stance> {
        match &self.policies[e] {
            Policy::Brain(b) => Some(b.stance),
            _ => None,
        }
    }

    /// Everybody here it works against: by its stance, and the party leaves a
    /// neutral one alone that hasn't been drawn in.
    fn foes(&self, g: &Game, e: usize) -> Vec<usize> {
        let (side, stance) = (g.who[e].side, self.stance(e).unwrap());
        // Did anybody of that side ever work against `o`?
        let provoked = |o: usize, by: usize| g.who[o].foes.iter().any(|&f| g.who[f].side == by);
        g.here(e).filter(|&o| {
            let it = &g.who[o];
            it.side != side && it.side != SOURCE && it.total() > 0 && stance.works_against(provoked(e, it.side))
                && match self.stance(o) {
                    None => false,
                    Some(Stance::Neutral) if side == PARTY => provoked(e, it.side) || provoked(o, side),
                    Some(_) => true,
                }
        }).collect()
    }

    /// Would `e` be out well before they are, going by what was seen so far?
    fn losing(&mut self, g: &Game, e: usize, targets: &[usize], rate: f64) -> bool {
        let hurt: i64 = g.who[e].knocked.iter().sum();
        let since = *self.minds[e].met.get_or_insert((g.time.now, hurt));
        let (took, ticks) = (hurt - since.1, (g.time.now - since.0) as f64 / TICK as f64);
        if took <= 0 || ticks < 2.0 {
            return false;
        }
        let theirs: i64 = targets.iter().flat_map(|&t| guess(g, e, t)).sum();
        let last = took as f64 / ticks.round_ties_even().max(1.0);
        let total = g.who[e].total() as f64;
        total * rate.max(0.1) * 1.3 < theirs as f64 * (took as f64 / ticks) && total > 2.0 * last
    }

    fn think(&mut self, g: &mut Game, e: usize, b: &Brain) -> Act {
        for o in g.here(e).collect::<Vec<_>>() {
            if b.sees_all {
                g.knows.show(e, o, &g.who[o].entity);
            }
            // Telling the others in the same place is free.
            if g.who[o].side == g.who[e].side {
                g.knows.share(o, e);
            }
        }
        let near = self.foes(g, e);
        let place = g.world.place(e);
        let out = g.world.links(place).iter().min_by_key(|l| l.1).map(|l| l.0);
        let slip = b.slips > 0.0 && g.dice.random() < b.slips;
        if !near.is_empty() {
            return self.fight(g, e, b, near, out, slip);
        }
        self.minds[e].met = None;
        if b.stance == Stance::Neutral {
            return WAIT;
        }
        if b.follows {
            return self.minds[e].after.iter().filter(|&&t| !g.who[t].out)
                .find_map(|&t| g.world.step(place, g.world.place(t))).map_or(WAIT, go);
        }
        if g.who[e].side != PARTY && !g.story.targets.is_empty() {
            return WAIT; // the open targets are the party's
        }
        if self.minds[e].after.iter().any(|&t| !g.who[t].out && g.time.flight(t).is_some_and(|f| f.what.what == Deed::Travel)) {
            return WAIT; // it has to be dealt with first
        }
        let full: i64 = (0..g.who[e].entity.list.len()).map(|c| g.full(e, c)).sum();
        let (total, full) = (g.who[e].total() as f64, full as f64);
        let mind = &mut self.minds[e];
        if total < 0.5 * full || mind.left && !mind.rested {
            mind.rest = true;
        }
        if total >= 0.95 * full {
            mind.rest = false;
        }
        if b.rests && mind.rest && !slip && let Some(act) = self.to_bed(g, place) {
            return act;
        }
        if !slip {
            self.minds[e].rested = true;
            self.minds[e].rest = false;
        }
        // Somebody thankful is still handing things out.
        let thankful = |o: usize| matches!(self.policies[o], Policy::Source(Some(t)) if g.progress.met(t).is_some()) && source(g, o) != WAIT;
        if g.here(e).any(thankful) {
            return WAIT;
        }
        self.errand(g, e, b, slip)
    }

    fn fight(&mut self, g: &mut Game, e: usize, b: &Brain, near: Vec<usize>, out: Option<usize>, slip: bool) -> Act {
        if slip {
            let act = any(g, e, &near, b, None);
            self.minds[e].after = near;
            return act.unwrap_or(WAIT);
        }
        let mut found = best(g, e, &near, b, None, None);
        if b.helps > 0.0 {
            help(g, e, b.helps, &mut found);
        }
        if let (Some(c), Some(out)) = (&found, out) && b.leaves && !self.minds[e].left && self.losing(g, e, &near, c.rate) {
            self.minds[e].left = true;
            self.minds[e].after = near;
            return go(out);
        }
        self.minds[e].after = near;
        // Not here to fight, and nothing left to find out.
        if let (None, Some(out)) = (&found, out) && !b.destroys && !b.takes && b.leaves {
            self.minds[e].left = true;
            return go(out);
        }
        found.filter(|c| c.score > -1.0).map_or(WAIT, |c| c.act)
    }

    fn to_bed(&self, g: &Game, from: usize) -> Option<Act> {
        let mut beds: Vec<usize> = (0..g.who.len())
            .filter(|&o| matches!(self.policies[o], Policy::Source(None)) && !g.who[o].out && g.who[o].entity.list.iter().any(|c| c.amount > 1))
            .map(|o| g.world.place(o)).collect();
        if beds.contains(&from) {
            return Some(WAIT);
        }
        beds.sort_by_key(|&s| &g.world.settings[s].name);
        beds.into_iter().find_map(|s| g.world.step(from, s)).map(go)
    }

    /// Work on the first open target that something can be done about.
    fn errand(&mut self, g: &mut Game, e: usize, b: &Brain, slip: bool) -> Act {
        let mut open: Vec<usize> = g.progress.open().collect();
        open.sort_by_key(|&t| Some(t) == g.story.end);
        let (place, story) = (g.world.place(e), g.story);
        for c in open.iter().flat_map(|&t| &story.targets[t].conditions) {
            let t = c.who;
            let (kind, amount) = (g.who[t].entity.list[c.what].kind, g.who[t].entity.list[c.what].amount);
            if g.who[t].out || g.holds(c) {
                continue;
            }
            if !c.least && b.trades && g.knows.kind(e, t, c.what) && let Some(act) = trade(g, e, kind) {
                return act;
            }
            if g.world.place(t) != place {
                match g.world.step(place, g.world.place(t)) {
                    Some(to) => return go(to),
                    None => continue,
                }
            }
            if c.least {
                let mine = &g.who[e].entity.list;
                let mut from: Vec<usize> = (0..mine.len()).filter(|&i| mine[i].kind == kind && mine[i].amount > 0).collect();
                from.sort_by_key(|&i| -mine[i].amount);
                if let Some(act) = from.iter().find_map(|&f| haul(g, e, f, c.value - amount, t, Some(c.what))) {
                    return act;
                }
            } else if slip {
                return any(g, e, &[t], b, Some(c.what)).unwrap_or(WAIT);
            } else if let Some(o) = best(g, e, &[t], b, Some(c.what), None) {
                return o.act;
            }
        }
        WAIT
    }
}
