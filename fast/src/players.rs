//! The scripted heroes, foes, beds and helpers. They know only what they have
//! seen; see rxp/heroes.py for the reasoning behind each step. These are
//! measuring tools, not rules.
use crate::engine::*;
use crate::spec::*;
use std::collections::VecDeque;

/// What a hero keeps in mind between decisions.
#[derive(Default)]
pub struct Mind {
    after: Vec<usize>,
    left: bool,
    rest: bool,
    rested: bool,
    met: Option<(i64, i64)>,
}

struct Choice {
    score: f64,
    act: Act,
    /// How much it takes away per tick.
    rate: f64,
}

struct Guess {
    name: Name,
    amount: i64,
}

fn back(c: &Char, put: i64) -> f64 {
    let die = if c.variable > 0 { (1 + c.variable) as f64 / 2.0 } else { 0.0 };
    (put as f64).min(c.fixed as f64 + die)
}

/// Amounts worth weighing.
fn sizes(c: &Char, top: i64, least: i64) -> Vec<i64> {
    let mut out: Vec<i64> = (1..=c.speed).chain([least, 2 * c.speed, 3 * c.speed]).filter(|&p| p >= 1 && p <= top).collect();
    out.sort_unstable();
    out.dedup();
    out
}

/// The least that still makes a difference of one.
fn unit(m: f64) -> i64 {
    (1.0 / m.min(1.0)).round_ties_even() as i64
}

/// Python's a // b for floats.
fn floor_div(a: f64, b: f64) -> f64 {
    let mut rest = a % b;
    let mut n = (a - rest) / b;
    if rest != 0.0 && (b < 0.0) != (rest < 0.0) {
        rest += b;
        n -= 1.0;
    }
    let _ = rest;
    if n == 0.0 {
        return 0.0;
    }
    let f = n.floor();
    if n - f > 0.5 { f + 1.0 } else { f }
}

fn go(to: usize) -> Act {
    Act { what: Do::Travel, to, ..WAIT }
}

/// The first of the largest, as Python's max() picks it.
fn first_max<T>(all: impl Iterator<Item = T>, more: impl Fn(&T, &T) -> bool) -> Option<T> {
    all.reduce(|a, b| if more(&b, &a) { b } else { a })
}

impl Game<'_> {
    pub fn decide(&mut self, e: usize) -> Act {
        match self.policy(e) {
            Policy::Passive => WAIT,
            Policy::Source => self.source(e),
            Policy::Brain(b) => self.think(e, b),
            &Policy::HandsOver { goal, item } => self.hands_over(e, goal, item),
            &Policy::Cures { goal, item, who, into } if self.spec.effort => {
                let ready = self.met[goal].is_some() && self.who[who].setting == self.who[e].setting;
                let f = self.who[e].at(item).filter(|_| ready);
                f.and_then(|f| self.haul(e, f, self.who[e].chars[f].amount, who, into)).unwrap_or(WAIT)
            }
            &Policy::Cures { goal, item, who, into } => match self.who[e].get(item) {
                Some(c) if self.met[goal].is_some() && c.amount.min(c.speed) > 0
                    && self.who[who].setting == self.who[e].setting =>
                    Act { what: Do::Gift, with: item, to: who, aim: into, put: c.amount.min(c.speed), whole: false, ..WAIT },
                _ => WAIT,
            },
        }
    }

    /// A bed, a spring: gives to whoever is there and needs its type most.
    fn source(&self, e: usize) -> Act {
        let (mut best, mut choice) = (0.0, WAIT);
        let me = &self.who[e];
        if self.spec.effort {
            for o in self.here(e) {
                if self.who[o].side == self.spec.source || self.who[o].side == me.side {
                    continue;
                }
                for f in 0..me.chars.len() {
                    for x in self.who[o].chars.iter().filter(|x| x.kind == me.chars[f].kind && x.amount < x.full) {
                        let gap = x.full - x.amount;
                        if gap as f64 / x.full as f64 > best {
                            if let Some(act) = self.haul(e, f, gap, o, x.name) {
                                best = gap as f64 / x.full as f64;
                                choice = act;
                            }
                        }
                    }
                }
            }
            return choice;
        }
        for o in self.here(e) {
            if self.who[o].side == self.spec.source || self.who[o].side == me.side {
                continue;
            }
            for c in &me.chars {
                let spare = (c.amount - 1).min(c.speed);
                if spare < 1 {
                    continue;
                }
                for x in &self.who[o].chars {
                    let gap = x.full - x.amount;
                    if gap > 0 && self.gift_mult(c.kind, x.kind) >= 1.0 && gap as f64 / x.full as f64 > best {
                        best = gap as f64 / x.full as f64;
                        choice = Act { what: Do::Gift, with: c.name, to: o, aim: x.name, put: spare.min(gap), whole: false, ..WAIT };
                    }
                }
            }
        }
        choice
    }

    /// The best way for `e` to give up to `n` of characteristic `f`: one tick's
    /// effort, or enough for one to arrive, and never everything it has.
    fn haul(&self, e: usize, f: usize, n: i64, to: usize, aim: Name) -> Option<Act> {
        let me = &self.who[e];
        let from = &me.chars[f];
        let mut best: Option<(f64, i64, Act)> = None;
        for (i, c) in me.chars.iter().enumerate().filter(|(_, c)| c.amount > 0 && c.speed > 0) {
            let m = self.mult(c.kind, from.kind);
            let mut put = self.effort(c, from.kind, n).min(c.speed.max(self.effort(c, from.kind, 1)));
            while put > 0 {
                let moves = round(put as f64 * m).min(n);
                let fits = if i == f { put + moves <= from.amount } else { put <= c.amount && moves <= from.amount };
                if moves >= 1 && fits && me.total() - put - moves >= 1 {
                    if best.as_ref().is_none_or(|b| (m, c.amount) > (b.0, b.1)) {
                        best = Some((m, c.amount, Act { what: Do::Gift, with: c.name, to, aim, put, whole: false, from: from.name, much: moves }));
                    }
                    break;
                }
                put -= 1;
            }
        }
        best.map(|b| b.2)
    }

    fn hands_over(&self, e: usize, goal: usize, item: Name) -> Act {
        let Some(c) = self.who[e].get(item) else { return WAIT };
        let weakest = self.here(e).filter(|&o| self.who[o].side == self.spec.party && self.who[o].total() > 0)
            .min_by_key(|&o| (self.who[o].total(), &self.spec.entities[o].name));
        match weakest {
            Some(to) if self.met[goal].is_some() =>
                Act { what: Do::Gift, with: item, to, aim: item, put: c.amount, whole: true, ..WAIT },
            _ => WAIT,
        }
    }

    fn foes(&self, e: usize) -> Vec<usize> {
        let me = &self.who[e];
        self.here(e).filter(|&o| {
            let it = &self.who[o];
            it.side != me.side && it.side != self.spec.source && it.total() > 0
                && !matches!(self.policy(o), Policy::Passive | Policy::HandsOver { .. } | Policy::Cures { .. })
                && self.spec.entities[o].on.is_none_or(|on| me.side != self.spec.negative && self.who[on].side == me.side)
        }).collect()
    }

    fn usable(&self, e: usize) -> impl Iterator<Item = &Char> {
        self.who[e].chars.iter().filter(|c| c.amount > 0 && c.speed > 0)
    }

    /// The most `e` can commit without spending itself out of play.
    fn safe(&self, e: usize, c: &Char) -> i64 {
        c.amount - (self.who[e].total() == c.amount) as i64
    }

    /// What `e` believes `t` has. Something unknown is taken to be like the
    /// average of its own, less what was seen to be knocked off.
    fn guess(&self, e: usize, t: usize) -> Vec<Guess> {
        let me = &self.who[e];
        let usual = (me.full() as f64 / me.chars.len() as f64).round_ties_even() as i64;
        self.who[t].chars.iter().map(|x| Guess {
            name: x.name,
            amount: if self.knows(e, t, x.name, ALL) { x.amount }
                    else if x.amount <= 0 { 0 }
                    else { (usual - x.hurt).max(1) },
        }).collect()
    }

    /// Weighs everything `e` could do to `targets`: the share of the enemy that
    /// goes, plus its own share gained or lost, per tick.
    fn best(&self, e: usize, targets: &[usize], b: &Brain, only: Option<Name>, mut all: Option<&mut Vec<Act>>) -> Option<Choice> {
        let me = self.who[e].total().max(1) as f64;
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
            let them = self.guess(e, t);
            let total = them.iter().map(|g| g.amount).sum::<i64>().max(1);
            let flying = self.pending[t].filter(|p| p.act.what.blow());
            let first = self.before(e, t) as i64;
            for c in self.usable(e) {
                let top = self.safe(e, c);
                for x in self.who[t].chars.iter().filter(|x| x.amount > 0 && only.is_none_or(|n| x.name == n)) {
                    let amount = them.iter().find(|g| g.name == x.name).unwrap().amount;
                    let act = |what, put| Act { what, with: c.name, to: t, aim: x.name, put, whole: false, ..WAIT };
                    if !self.knows(e, t, x.name, TYPE) {
                        // Three of five types are weak to any given one: 1.4 on average.
                        let put = top.min(c.speed);
                        if put > 0 {
                            let hit = (amount as f64).min(1.4 * put as f64);
                            let d = (self.duration(c, put, Do::Perceive) + self.duration(c, put, Do::Harm)) as f64 / TICK as f64;
                            weigh((hit / total as f64 - (put as f64 - back(c, put)) / me) / d, act(Do::Perceive, put), hit / d);
                        }
                        continue;
                    }
                    let m = self.mult(c.kind, x.kind);
                    // Knocking out what is about to hit somebody.
                    let stop = flying.filter(|p| p.act.with == x.name && self.knows(e, t, x.name, ALL));
                    let sizes = sizes(c, top, unit(m));
                    for what in [Do::Harm, Do::Steal] {
                        if !(if what == Do::Harm { b.harms } else { b.steals }) {
                            continue;
                        }
                        for &put in &sizes {
                            let hit = amount.min(round(put as f64 * m));
                            if hit < 1 {
                                continue;
                            }
                            let d = self.duration(c, put, what);
                            let mut value = hit as f64 / total as f64 + (-put as f64 + back(c, put)) / me;
                            if what == Do::Steal {
                                value += b.greed * hit as f64 / me;
                            }
                            if hit >= total {
                                value += 1.0;
                            }
                            if let Some(p) = stop.filter(|p| self.tick + d < p.due + first && p.act.to == e) {
                                if let Some(aim) = self.who[e].get(p.act.aim) {
                                    value += hit.min(p.act.put) as f64 * self.mult(x.kind, aim.kind) / me;
                                }
                            }
                            let d = d as f64 / TICK as f64;
                            weigh(value / d, act(what, put), hit as f64 / d);
                        }
                    }
                }
            }
        }
        best
    }

    /// Giving to a friend in a fight, on the same yardstick.
    fn help(&self, e: usize, counts: f64, found: &mut Option<Choice>) {
        let me = &self.who[e];
        let mine = me.total().max(1) as f64;
        for o in self.here(e).filter(|&o| self.who[o].side == me.side) {
            let theirs = self.who[o].total().max(1) as f64;
            for f in (0..me.chars.len()).filter(|&f| me.chars[f].amount > 0) {
                for n in [me.chars[f].amount / 4, me.chars[f].amount / 2].into_iter().filter(|&n| n > 0) {
                    let Some(act) = self.haul(e, f, n, o, me.chars[f].name) else { continue };
                    let c = me.get(act.with).unwrap();
                    let d = self.duration(c, act.put, Do::Gift) as f64 / TICK as f64;
                    let value = act.much as f64 * (counts / theirs - 1.0 / mine) - (act.put as f64 - back(c, act.put)) / mine;
                    if found.as_ref().is_none_or(|b| value / d > b.score) {
                        *found = Some(Choice { score: value / d, act, rate: found.as_ref().map_or(0.0, |b| b.rate) });
                    }
                }
            }
        }
    }

    /// Any of the options, for whoever isn't thinking it through.
    fn any(&mut self, e: usize, targets: &[usize], b: &Brain, only: Option<Name>) -> Option<Act> {
        let mut all = vec![];
        self.best(e, targets, b, only, Some(&mut all))?;
        Some(all[self.rng.die(all.len() as i64) as usize - 1])
    }

    /// Would `e` be out well before they are, going by what was seen so far?
    fn losing(&mut self, e: usize, targets: &[usize], rate: f64) -> bool {
        let hurt: i64 = self.who[e].chars.iter().map(|c| c.hurt).sum();
        let since = *self.minds[e].met.get_or_insert((self.tick, hurt));
        let (took, ticks) = (hurt - since.1, (self.tick - since.0) as f64 / TICK as f64);
        if took <= 0 || ticks < 2.0 {
            return false;
        }
        let theirs: i64 = targets.iter().flat_map(|&t| self.guess(e, t)).map(|g| g.amount).sum();
        let last = took as f64 / ticks.round_ties_even().max(1.0);
        let total = self.who[e].total() as f64;
        total * rate.max(0.1) * 1.3 < theirs as f64 * (took as f64 / ticks) && total > 2.0 * last
    }

    /// First step of the shortest route between two settings.
    fn step(&self, start: usize, goal: usize) -> Option<usize> {
        let mut seen = vec![false; self.settings.len()];
        seen[start] = true;
        let mut queue = VecDeque::from([(start, None)]);
        while let Some((at, first)) = queue.pop_front() {
            if at == goal {
                return first;
            }
            for &(to, _) in &self.settings[at].links {
                if !seen[to] {
                    seen[to] = true;
                    queue.push_back((to, first.or(Some(to))));
                }
            }
        }
        None
    }

    fn think(&mut self, e: usize, b: &Brain) -> Act {
        if b.sees_all {
            for o in self.here(e).collect::<Vec<_>>() {
                for i in 0..self.who[o].chars.len() {
                    self.learn(e, o, self.who[o].chars[i].name, TYPE | ALL);
                }
            }
        }
        // Telling the others in the same place is free.
        for o in self.here(e).filter(|&o| self.who[o].side == self.who[e].side).collect::<Vec<_>>() {
            let theirs = std::mem::take(&mut self.who[o].known);
            let mine = &mut self.who[e].known;
            if mine.len() < theirs.len() {
                mine.resize(theirs.len(), 0);
            }
            for (m, t) in mine.iter_mut().zip(&theirs) {
                *m |= t;
            }
            self.who[o].known = theirs;
        }
        let near = self.foes(e);
        let place = self.who[e].setting;
        let slip = b.slips > 0.0 && self.rng.random() < b.slips;
        if slip && !near.is_empty() {
            let act = self.any(e, &near, b, None);
            self.minds[e].after = near;
            return act.unwrap_or(WAIT);
        }
        if !near.is_empty() {
            let mut found = self.best(e, &near, b, None, None);
            if b.helps > 0.0 {
                self.help(e, b.helps, &mut found);
            }
            if let Some(o) = &found {
                if b.leaves && !self.settings[place].links.is_empty() && !self.minds[e].left && self.losing(e, &near, o.rate) {
                    self.minds[e].left = true;
                    self.minds[e].after = near;
                    return go(self.settings[place].links.iter().min_by_key(|l| l.1).unwrap().0);
                }
            }
            self.minds[e].after = near;
            if found.is_none() && !b.harms && !b.steals && b.leaves {
                // Not here to fight, and nothing left to find out.
                if let Some(way) = self.settings[place].links.iter().min_by_key(|l| l.1) {
                    self.minds[e].left = true;
                    return go(way.0);
                }
            }
            return found.filter(|o| o.score > -1.0).map_or(WAIT, |o| o.act);
        }
        self.minds[e].met = None;
        if b.follows {
            return self.minds[e].after.iter().filter(|&&t| !self.who[t].out)
                .find_map(|&t| self.step(place, self.who[t].setting)).map_or(WAIT, go);
        }
        if self.who[e].side != self.spec.party && !self.met.is_empty() {
            return WAIT; // the open goals are the party's
        }
        if self.minds[e].after.iter().any(|&t| !self.who[t].out && self.pending[t].is_some_and(|p| p.act.what == Do::Travel)) {
            return WAIT; // it has to be dealt with first
        }
        let (total, full) = (self.who[e].total() as f64, self.who[e].full() as f64);
        let mind = &mut self.minds[e];
        if total < 0.5 * full || mind.left && !mind.rested {
            mind.rest = true;
        }
        if total >= 0.95 * full {
            mind.rest = false;
        }
        if b.rests && mind.rest && !slip {
            if let Some(act) = self.to_bed(place) {
                return act;
            }
        }
        if !slip {
            self.minds[e].rested = true;
            self.minds[e].rest = false;
        }
        let thankful = self.here(e).any(|o| matches!(*self.policy(o), Policy::HandsOver { goal, item }
            if self.met[goal].is_some() && self.who[o].at(item).is_some()));
        if thankful { WAIT } else { self.errand(e, b, slip) }
    }

    fn to_bed(&self, from: usize) -> Option<Act> {
        let mut beds: Vec<usize> = (0..self.who.len())
            .filter(|&o| matches!(self.policy(o), Policy::Source) && !self.who[o].out && self.who[o].chars.iter().any(|c| c.amount > 1))
            .map(|o| self.who[o].setting).collect();
        if beds.contains(&from) {
            return Some(WAIT);
        }
        beds.sort_by_key(|&s| &self.settings[s].name);
        beds.into_iter().find_map(|s| self.step(from, s)).map(go)
    }

    /// Work on the first open goal that something can be done about.
    fn errand(&mut self, e: usize, b: &Brain, slip: bool) -> Act {
        let mut goals = self.open_goals();
        goals.sort_by_key(|&g| Some(g) == self.spec.end);
        let place = self.who[e].setting;
        let spec = self.spec;
        for c in goals.iter().flat_map(|&g| &spec.goals[g].conditions) {
            let t = c.who;
            let Some(x) = self.who[t].get(c.what) else { continue };
            if self.who[t].out || self.holds(c) {
                continue;
            }
            if !c.least && b.trades && self.knows(e, t, x.name, TYPE) {
                if let Some(act) = self.trade(e, x.kind) {
                    return act;
                }
            }
            if self.who[t].setting != place {
                match self.step(place, self.who[t].setting) {
                    Some(to) => return go(to),
                    None => continue,
                }
            }
            if !c.least {
                if slip {
                    return self.any(e, &[t], b, Some(c.what)).unwrap_or(WAIT);
                }
                if let Some(o) = self.best(e, &[t], b, Some(c.what), None) {
                    return o.act;
                }
                continue;
            }
            if self.spec.effort {
                let mut mine: Vec<usize> = (0..self.who[e].chars.len())
                    .filter(|&i| self.who[e].chars[i].kind == x.kind && self.who[e].chars[i].amount > 0).collect();
                mine.sort_by_key(|&i| -self.who[e].chars[i].amount);
                if let Some(act) = mine.iter().find_map(|&f| self.haul(e, f, c.value - x.amount, t, c.what)) {
                    return act;
                }
                continue;
            }
            // Enough at once for at least one to arrive.
            let worth = |c: &Char| self.gift_mult(c.kind, x.kind);
            let Some(mine) = first_max(self.usable(e).filter(|c| worth(c) > 0.0 && self.safe(e, c) >= unit(worth(c))),
                                       |a, b| (worth(a), a.amount) > (worth(b), b.amount)) else { continue };
            let m = worth(mine);
            if self.here(e).any(|f| self.who[f].side == self.who[e].side && self.usable(f).any(|o| worth(o) > m)) {
                continue; // leave it to the one who has the cure
            }
            let need = (-floor_div(-((c.value - x.amount) as f64), m)).max(1.0);
            let put = need.min(mine.speed.max(2) as f64).min(self.safe(e, mine) as f64) as i64;
            let least = unit(m);
            if slip {
                // Enough to make a difference, but any amount: the rest is wasted.
                let (what, top) = (mine.name, self.safe(e, mine).min(least.max(3 * mine.speed)));
                let put = least + self.rng.die(top - least + 1) - 1;
                return Act { what: Do::Gift, with: what, to: t, aim: c.what, put, whole: false, ..WAIT };
            }
            return Act { what: Do::Gift, with: mine.name, to: t, aim: c.what, put: least.max(put - put % least), whole: false, ..WAIT };
        }
        WAIT
    }

    /// Turn a type that is bad against `against` into one that is good.
    fn trade(&self, e: usize, against: usize) -> Option<Act> {
        let mut out: Option<(f64, Act)> = None;
        for w in self.here(e) {
            for &want in &self.spec.entities[w].accepts {
                let Some(x) = self.who[w].get(want) else { continue };
                if x.amount < 1 || !self.who[e].chars.iter().any(|c| c.kind == x.kind && c.speed > 0) {
                    continue;
                }
                if self.spec.effort {
                    for (f, c) in self.who[e].chars.iter().enumerate().filter(|(_, c)| c.kind != x.kind && c.amount > 0) {
                        let worth = self.mult(x.kind, against) / self.mult(c.kind, against);
                        if worth > 1.0 && out.as_ref().is_none_or(|o| worth > o.0) {
                            if let Some(act) = self.haul(e, f, x.amount, w, want) {
                                if self.carrier(w, self.who[w].at(want).unwrap(), act.much).is_some() {
                                    out = Some((worth, Act { what: Do::Exchange, ..act }));
                                }
                            }
                        }
                    }
                    continue;
                }
                for c in self.usable(e) {
                    let put = c.speed.min(self.safe(e, c));
                    let price = self.price(c.kind, x.kind);
                    if c.kind == x.kind || put < 1 || round(put as f64 * price) < 1 {
                        continue;
                    }
                    let worth = price * self.mult(x.kind, against) / self.mult(c.kind, against);
                    if worth > 1.0 && out.as_ref().is_none_or(|o| worth > o.0) {
                        out = Some((worth, Act { what: Do::Exchange, with: c.name, to: w, aim: want, put, whole: false, ..WAIT }));
                    }
                }
            }
        }
        out.map(|o| o.1)
    }
}
