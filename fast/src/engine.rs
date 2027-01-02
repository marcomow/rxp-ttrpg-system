//! The rules, tick by tick: due actions land in order of initiative, whoever
//! has nothing left goes out, those who acted recover, goals are checked and
//! whoever is idle declares. The same steps in the same order as
//! rxp/engine.py under the agreed rules.
use crate::players::Mind;
use crate::rng::Rng;
use crate::spec::*;
use std::collections::BTreeMap;

/// Ten micro ticks are one tick.
pub const TICK: i64 = 10;
/// What somebody knows about a characteristic.
pub const TYPE: u8 = 1;
pub const ALL: u8 = 2;

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Do {
    Wait,
    Travel,
    Harm,
    Steal,
    Perceive,
    Gift,
    Exchange,
}

impl Do {
    pub const EACH: [Do; 7] = [Do::Wait, Do::Travel, Do::Harm, Do::Steal, Do::Perceive, Do::Gift, Do::Exchange];
    pub fn text(self) -> &'static str {
        ["wait", "travel", "harm", "steal", "perceive", "gift", "exchange"][self as usize]
    }
    pub fn blow(self) -> bool {
        matches!(self, Do::Harm | Do::Steal)
    }
}

/// `to` is an entity, or a setting when travelling. `aim` is the characteristic
/// it is about.
#[derive(Clone, Copy, Debug)]
pub struct Act {
    pub what: Do,
    pub with: Name,
    pub to: usize,
    pub aim: Name,
    pub put: i64,
    pub whole: bool,
    /// Giving and trading by effort: `with` makes the effort, this is what goes
    /// over, and in a trade how much of it is offered.
    pub from: Name,
    pub much: i64,
}

pub const WAIT: Act = Act { what: Do::Wait, with: 0, to: 0, aim: 0, put: 0, whole: false, from: 0, much: 0 };

#[derive(Clone, Copy)]
pub struct Pending {
    pub act: Act,
    pub due: i64,
    start: i64,
}

/// An entity during a game.
pub struct Being {
    pub side: Name,
    pub setting: usize,
    pub chars: Vec<Char>,
    pub out: bool,
    pub known: Vec<u8>,
    pub lost: i64,
    pub spent: i64,
    /// Spent on actions that recover, so without gifts and trades.
    pub used: i64,
    /// The part of `used`, and of `lost`, that went into perceiving.
    pub looked: [i64; 2],
    /// The part of `lost` that others destroyed.
    pub hit: i64,
    looking: bool,
    /// (from where, when, how many blows may still hit) while on the road.
    left: Option<(usize, i64, i64)>,
    order: Option<(Act, i64)>,
    did: [i64; 7],
    tiebreak: f64,
}

impl Being {
    pub fn total(&self) -> i64 {
        self.chars.iter().map(|c| c.amount).sum()
    }
    pub fn full(&self) -> i64 {
        self.chars.iter().map(|c| c.full).sum()
    }
    pub fn at(&self, name: Name) -> Option<usize> {
        self.chars.iter().position(|c| c.name == name)
    }
    pub fn get(&self, name: Name) -> Option<&Char> {
        self.chars.iter().find(|c| c.name == name)
    }
}

pub struct Game<'a> {
    pub spec: &'a Spec,
    pub names: Names,
    pub settings: Vec<Setting>,
    pub who: Vec<Being>,
    pub pending: Vec<Option<Pending>>,
    pub minds: Vec<Mind>,
    pub met: Vec<Option<i64>>,
    pub tick: i64,
    pub rng: Rng,
    recovery: i64,
    interaction: i64,
    burned: i64,
    /// The other side of a trade recovers too: (who, characteristic, effort).
    partners: Vec<(usize, usize, i64)>,
}

pub fn round(x: f64) -> i64 {
    // The epsilon keeps thirds and the like from falling under a whole number.
    (x + 1e-9) as i64
}

fn ceil_div(a: i64, b: i64) -> i64 {
    (a + b - 1) / b
}

type Landed = Option<(usize, i64, Option<f64>)>;

impl<'a> Game<'a> {
    pub fn new(spec: &'a Spec, seed: u64) -> Self {
        let n = spec.entities.len();
        let mut rng = Rng::new(seed);
        let who: Vec<Being> = spec.entities.iter().map(|e| Being {
            side: e.side, setting: e.setting, chars: e.chars.clone(), out: false,
            known: vec![0; n * spec.names.len()], lost: 0, spent: 0, used: 0, looked: [0; 2], hit: 0, looking: false, left: None, order: None,
            did: [0; 7], tiebreak: rng.random(),
        }).collect();
        // A place of its own on the road for everybody.
        let mut settings = spec.settings.clone();
        for e in &spec.entities {
            settings.push(Setting { name: format!("the road ({})", e.name), links: vec![], scale: 1 });
        }
        let mut g = Game {
            spec, names: spec.names.clone(), settings, who, pending: vec![None; n],
            minds: (0..n).map(|_| Mind::default()).collect(),
            met: vec![None; spec.goals.len()], tick: 0, rng, recovery: 0, interaction: 0, burned: 0, partners: vec![],
        };
        for i in 0..n {
            if g.acts(i) {
                g.see(i);
            }
        }
        g
    }

    // ---- queries -------------------------------------------------------
    pub fn mult(&self, a: usize, b: usize) -> f64 {
        self.spec.table[a * self.spec.kinds.len() + b]
    }
    /// Trades: a wrong type buys less, the right one gains nothing.
    pub fn price(&self, a: usize, b: usize) -> f64 {
        self.mult(a, b).min(1.0)
    }
    /// How much of a gift of `a` arrives as `b`: what moves keeps its type.
    pub fn gift_mult(&self, a: usize, b: usize) -> f64 {
        if self.spec.gifts_convert { self.price(a, b) } else if a == b { 1.0 } else { 0.0 }
    }
    pub fn policy(&self, i: usize) -> &'a Policy {
        &self.spec.entities[i].policy
    }
    pub fn acts(&self, i: usize) -> bool {
        !matches!(self.policy(i), Policy::Passive)
    }
    pub fn here(&self, e: usize) -> impl Iterator<Item = usize> + '_ {
        let at = self.who[e].setting;
        (0..self.who.len()).filter(move |&o| o != e && self.who[o].setting == at && !self.who[o].out)
    }
    pub fn knows(&self, e: usize, t: usize, x: Name, what: u8) -> bool {
        self.who[e].known.get(x * self.who.len() + t).is_some_and(|k| k & what != 0)
    }
    pub fn learn(&mut self, e: usize, t: usize, x: Name, what: u8) {
        let at = x * self.who.len() + t;
        let known = &mut self.who[e].known;
        if at >= known.len() {
            known.resize(at + 1, 0);
        }
        known[at] |= what;
    }
    /// Does `a` go before `b`?
    pub fn before(&self, a: usize, b: usize) -> bool {
        self.rank(a, b) == std::cmp::Ordering::Less
    }
    fn rank(&self, a: usize, b: usize) -> std::cmp::Ordering {
        let (x, y) = (&self.who[a], &self.who[b]);
        let speed = |e: &Being| e.chars.iter().map(|c| c.speed).sum::<i64>();
        y.total().cmp(&x.total())
            .then_with(|| speed(y).cmp(&speed(x)))
            .then_with(|| x.tiebreak.total_cmp(&y.tiebreak))
    }
    pub fn holds(&self, c: &Condition) -> bool {
        let n = self.who[c.who].get(c.what).map_or(0, |x| x.amount);
        if c.least { n >= c.value } else { n <= c.value }
    }
    pub fn open_goals(&self) -> Vec<usize> {
        (0..self.met.len()).filter(|&g| {
            let goal = &self.spec.goals[g];
            self.met[g].is_none() && goal.needs.iter().filter(|&&n| self.met[n].is_some()).count() >= goal.any_of
        }).collect()
    }
    fn local(&self, e: usize) -> i64 {
        self.spec.entities[e].scale.unwrap_or(self.settings[self.who[e].setting].scale)
    }
    /// Micro ticks until `put` lands. Taking takes twice as long.
    pub fn duration(&self, c: &Char, put: i64, what: Do) -> i64 {
        let (units, t) = (ceil_div(put, c.speed), &self.spec.times);
        let times = match what {
            Do::Steal => t.take,
            Do::Gift | Do::Exchange => t.give,
            Do::Perceive => t.reveal,
            Do::Harm => t.destroy,
            _ => return units * c.per,
        };
        if t.micro { (units as f64 * times * c.per as f64 - 1e-9).ceil() as i64 }
        else { (units as f64 * times - 1e-9).ceil() as i64 * c.per }
    }
    /// The effort it takes to move `n` of `kind`.
    pub fn effort(&self, c: &Char, kind: usize, n: i64) -> i64 {
        (n as f64 / self.mult(c.kind, kind) - 1e-9).ceil() as i64
    }
    /// Which characteristic of `e` moves `n` out of `from` best, and with what effort.
    pub fn carrier(&self, e: usize, from: usize, n: i64) -> Option<(usize, i64)> {
        let me = &self.who[e];
        let it = &me.chars[from];
        let mut best: Option<(f64, i64, usize, i64)> = None;
        for (i, c) in me.chars.iter().enumerate().filter(|(_, c)| c.speed > 0) {
            let put = self.effort(c, it.kind, n);
            let left = if i == from { c.amount - n } else { c.amount };
            let m = self.mult(c.kind, it.kind);
            if it.amount >= n && put <= left && best.is_none_or(|b| (m, c.amount) > (b.0, b.1)) {
                best = Some((m, c.amount, i, put));
            }
        }
        best.map(|b| (b.2, b.3))
    }

    /// Free perception on entering a place, both ways.
    fn see(&mut self, e: usize) {
        for o in self.here(e).collect::<Vec<_>>() {
            self.glance(e, o);
            self.glance(o, e);
        }
    }
    fn glance(&mut self, e: usize, o: usize) {
        for i in 0..self.who[o].chars.len() {
            let c = self.who[o].chars[i].clone();
            if let Some(best) = self.who[e].chars.iter().filter(|m| m.kind == c.kind).map(|m| m.level).max() {
                self.learn(e, o, c.name, if best >= c.level { TYPE | ALL } else { TYPE });
            }
        }
    }

    // ---- declaring -----------------------------------------------------
    fn declare(&mut self, e: usize, act: Act) {
        let name = |g: &Self, i: usize| g.spec.entities[i].name.clone();
        let far = match act.what {
            Do::Wait => return,
            Do::Travel => {
                let at = self.who[e].setting;
                let far = self.settings[at].links.iter().find(|l| l.0 == act.to)
                    .unwrap_or_else(|| panic!("{}: no way there", name(self, e))).1;
                self.set_off(e);
                far.max(1)
            }
            _ => {
                let c = self.who[e].get(act.with).unwrap_or_else(|| panic!("{} lacks it", name(self, e)));
                assert!(act.put >= 1 && act.put <= c.amount, "{} can put 1 to {}, not {}", name(self, e), c.amount, act.put);
                assert!(c.speed > 0, "{}: no speed", name(self, e));
                let t = &self.who[act.to];
                assert!(act.to != e && t.setting == self.who[e].setting && !t.out, "{} can't reach it", name(self, e));
                assert!(act.what == Do::Gift || t.at(act.aim).is_some(), "{}: nothing like that there", name(self, e));
                assert!(act.what != Do::Exchange || self.spec.entities[act.to].accepts.contains(&act.aim), "not for trade");
                assert!(!act.whole || act.what == Do::Gift && act.put == c.amount, "only a whole gift");
                let mut far = self.duration(c, if act.whole { 1 } else { act.put }, act.what);
                if self.spec.effort && act.what == Do::Exchange {
                    // Two gives that land together, once the slower one is ready.
                    let (i, put) = self.carrier(act.to, t.at(act.aim).unwrap(), act.much).expect("they can't hand it over");
                    far = far.max(self.duration(&t.chars[i], put, act.what));
                }
                far
            }
        };
        self.pending[e] = Some(Pending { act, due: self.tick + far, start: self.tick });
    }

    /// On the road nobody new can reach `e`; one blow already on its way can.
    fn set_off(&mut self, e: usize) {
        let road = self.spec.settings.len() + e;
        self.settings[road].scale = self.local(e);
        self.who[e].left = Some((self.who[e].setting, self.tick, 1));
        self.move_to(e, road);
    }
    fn move_to(&mut self, e: usize, place: usize) {
        for o in 0..self.who.len() {
            if o == e || self.spec.entities[o].on == Some(e) {
                self.who[o].setting = place;
            }
        }
    }
    /// Was this blow already on its way when `t` left?
    fn parting(&mut self, e: usize, p: &Pending) -> bool {
        let from = self.who[e].setting;
        match &mut self.who[p.act.to].left {
            Some((start, when, blows)) if p.act.what.blow() && *start == from && p.start <= *when && *blows > 0 => {
                *blows -= 1;
                true
            }
            _ => false,
        }
    }

    // ---- landing -------------------------------------------------------
    /// Resolve one action: (index of the characteristic, spent, multiplier).
    fn land(&mut self, e: usize, p: Pending) -> Landed {
        let act = p.act;
        if act.what == Do::Travel {
            self.move_to(e, act.to);
            self.who[e].left = None;
            self.see(e);
            return None;
        }
        let t = act.to;
        let c = self.who[e].at(act.with)?;
        let put = act.put.min(self.who[e].chars[c].amount);
        if put <= 0 || self.who[t].out || self.who[t].setting != self.who[e].setting && !self.parting(e, &p) {
            return None;
        }
        if act.what == Do::Harm && self.who[t].side == self.who[e].side {
            return None;
        }
        match act.what {
            Do::Harm | Do::Steal => {
                // An action at something already empty fails and costs nothing.
                let x = self.who[t].at(act.aim)?;
                if self.who[t].chars[x].amount <= 0 {
                    return None;
                }
                if !self.knows(e, t, act.aim, TYPE) {
                    self.perceive(e, c, t, x, put)
                } else {
                    self.strike(e, c, t, x, put, act.what == Do::Steal)
                }
            }
            Do::Perceive => {
                let x = self.who[t].at(act.aim)?;
                self.perceive(e, c, t, x, put)
            }
            Do::Gift if self.spec.effort && !act.whole => self.give(e, c, t, act, put),
            Do::Exchange if self.spec.effort => self.trade_gives(e, c, t, act, put),
            Do::Gift => self.gift(e, c, t, act, put),
            Do::Exchange => self.exchange(e, c, t, act.aim, put),
            Do::Wait | Do::Travel => None,
        }
    }

    fn kinds(&self, e: usize, c: usize, t: usize, x: usize) -> f64 {
        self.mult(self.who[e].chars[c].kind, self.who[t].chars[x].kind)
    }
    fn spend(&mut self, e: usize, c: usize, n: i64) {
        self.who[e].chars[c].amount -= n;
        self.who[e].spent += n;
    }

    /// Harm, or stealing: what harm would remove goes to the thief.
    fn strike(&mut self, e: usize, c: usize, t: usize, x: usize, put: i64, steals: bool) -> Landed {
        let m = self.kinds(e, c, t, x);
        self.spend(e, c, put);
        let it = &mut self.who[t].chars[x];
        let hit = it.amount.min(round(put as f64 * m));
        let (name, kind) = (it.name, it.kind);
        // Take it out of the characteristic, committed Resources first.
        it.amount -= hit;
        it.hurt += hit;
        if let Some(p) = &mut self.pending[t] {
            if p.act.what != Do::Travel && p.act.with == name {
                p.act.put = (p.act.put - hit).max(0);
            }
        }
        self.burned -= put;
        if steals {
            self.receive(e, name, kind, hit);
        } else {
            self.learn(e, t, name, TYPE);
            self.who[t].lost += hit;
            self.who[t].hit += hit;
            self.burned -= hit;
        }
        Some((c, put, Some(m)))
    }

    fn perceive(&mut self, e: usize, c: usize, t: usize, x: usize, put: i64) -> Landed {
        self.spend(e, c, put);
        self.who[e].looking = true;
        self.burned -= put;
        let m = self.kinds(e, c, t, x);
        let (name, level) = (self.who[t].chars[x].name, self.who[t].chars[x].level);
        self.learn(e, t, name, if put as f64 * m >= level as f64 { TYPE | ALL } else { TYPE });
        Some((c, put, Some(1.0)))
    }

    /// Giving mirrors taking: effort times type is how much goes over.
    fn give(&mut self, e: usize, c: usize, t: usize, act: Act, put: i64) -> Landed {
        let f = self.who[e].at(act.from)?;
        if self.who[e].chars[f].amount <= 0 {
            return None;
        }
        let kind = self.who[e].chars[f].kind;
        let m = self.mult(self.who[e].chars[c].kind, kind);
        self.spend(e, c, put);
        self.burned -= put;
        let n = self.who[e].chars[f].amount.min(round(put as f64 * m));
        self.hand(e, f, t, act.aim, n);
        Some((c, put, Some(m)))
    }

    /// `n` of a characteristic change hands and keep their type.
    fn hand(&mut self, e: usize, f: usize, t: usize, into: Name, n: i64) {
        let (name, kind) = (self.who[e].chars[f].name, self.who[e].chars[f].kind);
        self.who[e].chars[f].amount -= n;
        match self.who[t].at(into).filter(|&x| self.who[t].chars[x].kind == kind) {
            Some(x) => self.who[t].chars[x].amount += n,
            None => self.receive(t, name, kind, n),
        }
    }

    /// A trade: both give, one for one, each with an effort of its own.
    fn trade_gives(&mut self, e: usize, c: usize, t: usize, act: Act, put: i64) -> Landed {
        let (f, x) = (self.who[e].at(act.from)?, self.who[t].at(act.aim)?);
        let (mine, theirs) = (&self.who[e].chars[f], &self.who[t].chars[x]);
        let m = self.mult(self.who[e].chars[c].kind, mine.kind);
        let have = mine.amount - if f == c { put } else { 0 };
        let mut n = act.much.min(have).min(round(put as f64 * m)).min(theirs.amount);
        let (i, back) = loop {
            if n < 1 {
                return None;
            }
            match self.carrier(t, x, n) {
                Some(found) => break found,
                None => n -= 1,
            }
        };
        self.spend(e, c, put);
        self.spend(t, i, back);
        self.burned -= put + back;
        self.hand(e, f, t, act.from, n);
        self.hand(t, x, e, act.aim, n);
        self.partners.push((t, i, back));
        Some((c, put, Some(m)))
    }

    fn gift(&mut self, e: usize, c: usize, t: usize, act: Act, put: i64) -> Landed {
        if act.whole {
            // An item changes hands: the characteristic itself moves.
            let mut it = self.who[e].chars.remove(c);
            if self.who[t].at(it.name).is_some() {
                let new = format!("{} of {}", self.names.text(it.name), self.spec.entities[e].name);
                it.name = self.names.id(&new);
            }
            self.learn(t, t, it.name, ALL);
            self.who[t].chars.push(it);
            return None;
        }
        self.spend(e, c, put);
        let (name, kind) = (self.who[e].chars[c].name, self.who[e].chars[c].kind);
        match self.who[t].at(act.aim) {
            Some(x) if self.spec.gifts_convert || self.who[t].chars[x].kind == kind => {
                let got = round(put as f64 * self.gift_mult(kind, self.who[t].chars[x].kind));
                self.who[t].chars[x].amount += got;
                self.interaction += got - put;
                // What vanished on the way teaches the giver.
                self.who[e].lost += (put - got).max(0);
            }
            _ => self.receive(t, name, kind, put),
        }
        Some((c, put, None))
    }

    fn exchange(&mut self, e: usize, c: usize, t: usize, want: Name, put: i64) -> Landed {
        let x = self.who[t].at(want)?;
        let (name, kind) = (self.who[e].chars[c].name, self.who[e].chars[c].kind);
        let it = self.who[t].chars[x].clone();
        let rate = self.price(kind, it.kind);
        let got = it.amount.min(round(put as f64 * rate));
        if got <= 0 {
            return None;
        }
        let paid = put.min((got as f64 / rate - 1e-9).ceil() as i64);
        self.spend(e, c, paid);
        self.who[t].chars[x].amount -= got;
        self.receive(t, name, kind, paid);
        self.receive(e, it.name, it.kind, got);
        Some((c, paid, None))
    }

    /// Resources arrive in a characteristic of that type, or open an empty one.
    fn receive(&mut self, e: usize, name: Name, kind: usize, n: i64) {
        let named = self.who[e].at(name);
        let mine = named.filter(|&i| self.who[e].chars[i].kind == kind)
            .or_else(|| self.who[e].chars.iter().position(|c| c.kind == kind));
        let i = mine.unwrap_or_else(|| {
            let name = if named.is_none() { name } else {
                let new = format!("{} ({})", self.names.text(name), self.spec.kinds[kind]);
                self.names.id(&new)
            };
            self.who[e].chars.push(Char { name, kind, amount: 0, level: 0, fixed: 0, variable: 0,
                                          speed: 0, full: 0, per: TICK, hurt: 0 });
            self.who[e].chars.len() - 1
        });
        self.who[e].chars[i].amount += n;
    }

    // ---- loop ----------------------------------------------------------
    /// Recovery comes once per landed action, never more than was spent.
    fn recover(&mut self, e: usize, c: usize, spent: i64) {
        let it = &self.who[e].chars[c];
        let mut back = it.fixed;
        if it.variable > 0 {
            back += self.rng.die(it.variable);
        }
        let back = back.min(spent);
        self.who[e].chars[c].amount += back;
        self.who[e].lost += spent - back;
        self.who[e].used += spent;
        if std::mem::take(&mut self.who[e].looking) {
            self.who[e].looked[0] += spent;
            self.who[e].looked[1] += spent - back;
        }
        self.recovery += back;
    }

    fn outs(&mut self) {
        for e in 0..self.who.len() {
            if !self.who[e].out && self.who[e].total() <= 0 {
                self.who[e].out = true;
                self.pending[e] = None;
            }
        }
    }

    fn goals(&mut self) {
        loop {
            let mut moved = false;
            for g in self.open_goals() {
                if self.spec.goals[g].conditions.iter().all(|c| self.holds(c)) {
                    self.met[g] = Some(self.tick);
                    moved = true;
                }
            }
            if !moved {
                return;
            }
        }
    }

    fn over(&self) -> Option<&'static str> {
        if let Some(end) = self.spec.end {
            if self.met[end].is_some() {
                return Some("goal");
            }
            // Nobody comes back from zero, so a target who had to live is lost.
            if self.spec.goals[end].conditions.iter().any(|c| c.least && c.value > 0 && self.who[c.who].out)
                || !self.who.iter().any(|e| e.side == self.spec.party && !e.out) {
                return Some("defeat");
            }
        } else {
            let mut sides = (0..self.who.len()).filter(|&e| self.acts(e) && !self.who[e].out).map(|e| self.who[e].side);
            let first = sides.next();
            if sides.all(|s| Some(s) == first) {
                return Some("last_side");
            }
        }
        (self.tick >= self.spec.max_ticks).then_some("time")
    }

    /// Fast forward: the standing order, while it still makes sense.
    fn again(&self, e: usize) -> Option<Act> {
        let (act, until) = self.who[e].order?;
        if self.tick >= until || act.what != Do::Harm {
            return None;
        }
        let (me, t) = (&self.who[e], &self.who[act.to]);
        let c = me.get(act.with)?;
        let top = c.amount - (me.total() == c.amount) as i64;
        if t.out || t.setting != me.setting || top < 1 || t.side == me.side
            || t.get(act.aim).is_some_and(|x| x.amount <= 0) {
            return None;
        }
        Some(Act { put: act.put.min(top), ..act })
    }

    fn declare_all(&mut self) {
        let mut idle: Vec<usize> = (0..self.who.len())
            .filter(|&e| self.acts(e) && self.pending[e].is_none() && !self.who[e].out && self.who[e].total() > 0)
            .collect();
        idle.sort_by(|&a, &b| self.rank(a, b));
        for e in idle {
            let act = self.again(e).unwrap_or_else(|| {
                let act = self.decide(e);
                let local = self.local(e);
                self.who[e].order = Some((act, self.tick + local - self.tick % local));
                act
            });
            self.declare(e, act);
            self.who[e].did[act.what as usize] += 1;
        }
    }

    /// One action on its own, landing and recovery included.
    #[cfg(test)]
    pub fn once(&mut self, e: usize, act: Act) {
        self.declare(e, act);
        let p = self.pending[e].take().unwrap();
        if let Some((c, spent, Some(_))) = self.land(e, p) {
            self.recover(e, c, spent);
        }
    }

    pub fn run(&mut self) -> Outcome {
        self.goals();
        let mut end = self.over();
        while end.is_none() {
            self.declare_all();
            let Some(next) = self.pending.iter().flatten().map(|p| p.due).min() else {
                end = Some("stalemate");
                break;
            };
            if next > self.spec.max_ticks {
                self.tick = self.spec.max_ticks;
                end = Some("time");
                break;
            }
            self.tick = next;
            let due_now = |p: &Option<Pending>| p.is_some_and(|p| p.due == next);
            let mut due: Vec<usize> = (0..self.who.len()).filter(|&e| due_now(&self.pending[e])).collect();
            due.sort_by(|&a, &b| self.rank(a, b));
            let mut landed = vec![];
            for &e in &due {
                // Read it only now: an earlier blow may have drained it.
                let p = self.pending[e].unwrap();
                if let Some((c, spent, Some(_))) = self.land(e, p) {
                    landed.push((e, c, spent));
                    landed.append(&mut self.partners);
                }
            }
            for e in due {
                self.pending[e] = None;
            }
            self.outs();
            for (e, c, spent) in landed {
                if !self.who[e].out {
                    self.recover(e, c, spent);
                }
            }
            self.outs();
            self.goals();
            end = self.over();
        }
        self.outcome(end.unwrap())
    }

    fn outcome(&self, end: &'static str) -> Outcome {
        let movers: Vec<usize> = (0..self.who.len()).filter(|&e| self.acts(e)).collect();
        let mut left: BTreeMap<String, i64> = BTreeMap::new();
        for &e in &movers {
            *left.entry(self.names.text(self.who[e].side).into()).or_default() += self.who[e].total();
        }
        let winner = match end {
            "goal" => Some("party".into()),
            "last_side" => movers.iter().map(|&e| self.names.text(self.who[e].side)).find(|s| left[*s] > 0).map(String::from),
            _ => None,
        };
        let each = |f: fn(&Being) -> i64| movers.iter().map(|&e| (self.spec.entities[e].name.clone(), f(&self.who[e]))).collect();
        Outcome {
            end, winner, ticks: self.tick, left,
            lost: each(|e| e.lost), spent: each(|e| e.spent),
            goals: self.spec.goals.iter().zip(&self.met).map(|(g, m)| (g.name.clone(), *m)).collect(),
            created: BTreeMap::from([("recovery", self.recovery), ("refill", 0),
                                     ("interaction", self.interaction), ("burned", self.burned)]),
            did: movers.iter().flat_map(|&e| Do::EACH.iter().map(move |&d| (e, d)))
                .filter(|&(e, d)| self.who[e].did[d as usize] > 0)
                .map(|(e, d)| (self.spec.entities[e].name.clone(), d.text(), self.who[e].did[d as usize])).collect(),
        }
    }
}

#[derive(serde::Serialize)]
pub struct Outcome {
    end: &'static str,
    pub winner: Option<String>,
    pub ticks: i64,
    left: BTreeMap<String, i64>,
    lost: BTreeMap<String, i64>,
    spent: BTreeMap<String, i64>,
    goals: BTreeMap<String, Option<i64>>,
    created: BTreeMap<&'static str, i64>,
    did: Vec<(String, &'static str, i64)>,
}
