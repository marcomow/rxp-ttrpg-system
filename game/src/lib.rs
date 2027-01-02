//! Where the eight modules meet: the loop that lets a story happen tick by tick.
//! It holds no rules of its own; what it does is the order of things, and that
//! is written down in connections/SPEC.md.
use campaign::{Progress, Target};
use dice::Dice;
use entities::Entity;
use interactions::{Interaction, Landed, Offer, Times};
use knowledge::Knowledge;
use time::{Flight, Initiative, Timeline, wait};
use types::Table;
use world::{Setting, World};

/// Sides are numbered: these three, then any others.
pub const PARTY: usize = 0;
pub const SOURCE: usize = 1;
pub const NEGATIVE: usize = 2;

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Deed {
    Wait,
    Travel,
    Destroy,
    Take,
    Reveal,
    Give,
    Trade,
}
impl Deed {
    pub const EACH: [Deed; 7] = [Deed::Wait, Deed::Travel, Deed::Destroy, Deed::Take, Deed::Reveal, Deed::Give, Deed::Trade];
    pub fn text(self) -> &'static str {
        ["wait", "travel", "destroy", "take", "reveal", "give", "trade"][self as usize]
    }
    /// Does it work against somebody?
    pub fn hits(self) -> bool {
        matches!(self, Deed::Destroy | Deed::Take)
    }
    fn interaction(self) -> Interaction {
        match self {
            Deed::Destroy => Interaction::Destroy,
            Deed::Take => Interaction::Take,
            Deed::Reveal => Interaction::Reveal,
            // A trade is two gives.
            Deed::Give | Deed::Trade => Interaction::Give,
            Deed::Wait | Deed::Travel => unreachable!("no interaction"),
        }
    }
}

/// What somebody declares.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Act {
    pub what: Deed,
    /// The characteristic that makes the effort, and how much.
    pub with: usize,
    pub effort: i64,
    /// An entity, or a setting when travelling.
    pub to: usize,
    /// The characteristic of theirs it is about. A gift can leave that open.
    pub on: Option<usize>,
    /// Giving and trading: what goes over, and in a trade how much is offered.
    pub from: usize,
    pub much: i64,
}
pub const WAIT: Act = Act { what: Deed::Wait, with: 0, effort: 0, to: 0, on: None, from: 0, much: 0 };

/// Somebody in a story, before it begins.
#[derive(Clone)]
pub struct Cast {
    pub side: usize,
    pub setting: usize,
    pub entity: Entity,
    /// What each characteristic holds when rested.
    pub full: Vec<i64>,
    /// Things like doors never act.
    pub acts: bool,
    /// Characteristics it is willing to trade away.
    pub sells: Vec<usize>,
}

pub struct Story {
    pub table: Table,
    pub times: Times,
    pub settings: Vec<Setting>,
    pub cast: Vec<Cast>,
    pub targets: Vec<Target>,
    /// The target that ends it. Without one, the last side standing wins.
    pub end: Option<usize>,
    /// In micro ticks.
    pub limit: i64,
}

/// Somebody during a game.
pub struct Being {
    pub side: usize,
    pub entity: Entity,
    pub out: bool,
    /// Resources it lost for good, and the part of them that others destroyed.
    pub lost: i64,
    pub hit: i64,
    pub spent: i64,
    /// What others took or destroyed, per characteristic; everybody can see that.
    pub knocked: Vec<i64>,
    /// Who ever worked against it.
    pub foes: Vec<usize>,
    pub did: [i64; 7],
    coin: f64,
    order: Option<(Act, i64)>,
}
impl Being {
    pub fn total(&self) -> i64 {
        self.entity.total()
    }
}

/// Who decides. They get to see the whole game; to play fair they only use what
/// `knows` says their entity knows.
pub trait Players {
    fn decide(&mut self, game: &mut Game, who: usize) -> Act;
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum End {
    Goal,
    Defeat,
    LastSide,
    Time,
    Stalemate,
}

pub struct Game<'a> {
    pub story: &'a Story,
    pub who: Vec<Being>,
    pub world: World<'a>,
    pub time: Timeline<Act>,
    pub knows: Knowledge,
    pub progress: Progress<'a>,
    pub dice: Dice,
    /// Everything that recovery brought back.
    pub recovered: i64,
}

/// Somebody who made an effort, waiting for recovery: who, with what, how much.
type Efforts = Vec<(usize, usize, i64)>;

impl<'a> Game<'a> {
    pub fn new(story: &'a Story, seed: u64) -> Self {
        let n = story.cast.len();
        let mut dice = Dice::new(seed);
        let who = story.cast.iter().map(|c| Being {
            side: c.side, entity: c.entity.clone(), out: false, lost: 0, hit: 0, spent: 0, knocked: vec![0; c.entity.list.len()],
            foes: vec![], did: [0; 7], coin: dice.random(), order: None }).collect();
        let mut g = Game {
            story, who, world: World::new(&story.settings, story.cast.iter().map(|c| c.setting).collect()), time: Timeline::new(n),
            knows: Knowledge::new(n), progress: Progress::new(&story.targets), dice, recovered: 0 };
        (0..n).filter(|&i| story.cast[i].acts).for_each(|i| g.look(i));
        g
    }

    // ---- what anybody can see ------------------------------------------
    /// Everybody else in the same place who isn't out.
    pub fn here(&self, e: usize) -> impl Iterator<Item = usize> + '_ {
        (0..self.who.len()).filter(move |&o| o != e && self.world.together(o, e) && !self.who[o].out)
    }
    pub fn initiative(&self, e: usize) -> Initiative {
        Initiative::of(&self.who[e].entity, self.who[e].coin)
    }
    /// What a characteristic held at the start; 0 for one that was opened since.
    pub fn full(&self, e: usize, c: usize) -> i64 {
        self.story.cast[e].full.get(c).copied().unwrap_or(0)
    }
    pub fn knocked(&self, e: usize, c: usize) -> i64 {
        self.who[e].knocked.get(c).copied().unwrap_or(0)
    }
    pub fn mult(&self, effort: usize, on: usize) -> f64 {
        self.story.table.multiplier(effort, on)
    }
    /// Micro ticks until `effort` lands.
    pub fn duration(&self, e: usize, with: usize, effort: i64, what: Deed) -> i64 {
        wait(&self.who[e].entity.list[with], effort, self.story.times.of(what.interaction()))
    }
    pub fn holds(&self, c: &campaign::Condition) -> bool {
        c.holds(|who, what| self.who[who].entity.list[what].amount)
    }

    // ---- declaring -----------------------------------------------------
    /// Free perception on entering a place, both ways.
    fn look(&mut self, e: usize) {
        for o in 0..self.who.len() {
            if o != e && self.world.together(o, e) && !self.who[o].out {
                self.knows.glance(e, &self.who[e].entity, o, &self.who[o].entity);
                self.knows.glance(o, &self.who[o].entity, e, &self.who[e].entity);
            }
        }
    }

    pub fn declare(&mut self, e: usize, act: Act) {
        match act.what {
            Deed::Wait => (),
            Deed::Travel => {
                let far = self.world.way(e, act.to).expect("there is no way there");
                self.world.set_off(e, self.time.now);
                self.time.declare(e, act, None, 0, far);
            }
            _ => {
                let c = &self.who[e].entity.list[act.with];
                assert!(act.effort >= 1 && act.effort <= c.amount, "you must hold the Resources you spend");
                assert!(c.speed > 0, "nothing happens without speed");
                assert!(act.to != e && self.world.together(act.to, e) && !self.who[act.to].out, "they can't be reached");
                assert!(act.what == Deed::Give || act.on.is_some(), "it has to be about something");
                let mut far = self.duration(e, act.with, act.effort, act.what);
                if act.what == Deed::Trade {
                    // Both land together, once the slower one is ready.
                    let on = act.on.unwrap();
                    assert!(self.story.cast[act.to].sells.contains(&on), "not for trade");
                    let (i, effort) = interactions::carrier(&self.story.table, &self.who[act.to].entity, on, act.much).expect("they can't hand it over");
                    far = far.max(self.duration(act.to, i, effort, act.what));
                }
                self.time.declare(e, act, Some(act.with), act.effort, far);
            }
        }
    }

    // ---- landing -------------------------------------------------------
    fn pair(&mut self, a: usize, b: usize) -> (&'a Table, &mut Being, &mut Being) {
        let [x, y] = self.who.get_disjoint_mut([a, b]).expect("nobody works on themselves");
        (&self.story.table, x, y)
    }

    fn land(&mut self, e: usize, f: Flight<Act>, done: &mut Efforts) {
        let act = f.what;
        if act.what == Deed::Travel {
            self.world.arrive(e, act.to);
            self.look(e);
            return;
        }
        let (to, hits) = (act.to, act.what.hits());
        if f.effort <= 0 || self.who[e].entity.list[act.with].amount <= 0 || self.who[to].out {
            return;
        }
        if !self.world.together(e, to) && !(hits && self.world.last_hit(e, to, f.since)) {
            return;
        }
        // Harm and help never mix: nobody destroys what a friend has.
        if act.what == Deed::Destroy && self.who[to].side == self.who[e].side {
            return;
        }
        let landed = match act.what {
            Deed::Destroy | Deed::Take => self.strike(e, act, f.effort),
            Deed::Reveal => self.reveal(e, act, f.effort),
            Deed::Give => {
                let (t, me, it) = self.pair(e, to);
                interactions::give(t, &mut me.entity, act.with, act.from, &mut it.entity, act.on, f.effort)
            }
            Deed::Trade => {
                let (t, me, it) = self.pair(e, to);
                let offer = Offer { with: act.with, from: act.from, effort: f.effort, much: act.much };
                interactions::trade(t, &mut me.entity, offer, &mut it.entity, act.on.unwrap()).map(|(mine, i, theirs)| {
                    it.spent += theirs.effort;
                    done.extend([(e, act.with, mine.effort), (to, i, theirs.effort)]);
                    me.spent += mine.effort;
                });
                return;
            }
            Deed::Wait | Deed::Travel => None,
        };
        if let Some(l) = landed {
            self.who[e].spent += l.effort;
            done.push((e, act.with, l.effort));
        }
    }

    fn reveal(&mut self, e: usize, act: Act, effort: i64) -> Option<Landed> {
        let on = act.on.unwrap();
        let (t, me, it) = self.pair(e, act.to);
        let l = interactions::reveal(t, &mut me.entity, act.with, &it.entity, on, effort)?;
        self.knows.reveal(e, act.to, &self.who[act.to].entity, on, l.effect);
        Some(l)
    }

    /// Taking and destroying.
    fn strike(&mut self, e: usize, act: Act, effort: i64) -> Option<Landed> {
        let (on, to) = (act.on.unwrap(), act.to);
        if self.who[to].entity.list[on].amount <= 0 {
            return None;
        }
        if !self.knows.kind(e, to, on) {
            // Interacting reveals: the first one only shows what it is.
            return self.reveal(e, act, effort);
        }
        let (t, me, it) = self.pair(e, to);
        let l = if act.what == Deed::Take {
            interactions::take(t, &mut me.entity, act.with, &mut it.entity, on, effort)?
        } else {
            let l = interactions::destroy(t, &mut me.entity, act.with, &mut it.entity, on, effort)?;
            it.lost += l.effect;
            it.hit += l.effect;
            l
        };
        if it.knocked.len() <= on {
            it.knocked.resize(on + 1, 0);
        }
        it.knocked[on] += l.effect;
        if !it.foes.contains(&e) {
            it.foes.push(e);
        }
        self.time.drain(to, on, l.effect);
        Some(l)
    }

    fn recover(&mut self, e: usize, with: usize, effort: i64) {
        let (dice, b) = (&mut self.dice, &mut self.who[e]);
        let back = interactions::recover(&mut b.entity.list[with], effort, |n| dice.die(n));
        b.lost += effort - back;
        self.recovered += back;
    }

    // ---- the loop ------------------------------------------------------
    fn outs(&mut self) {
        for (e, b) in self.who.iter_mut().enumerate() {
            if !b.out && b.entity.is_out() {
                b.out = true;
                self.time.clear(e);
            }
        }
    }

    fn goals(&mut self) {
        let who = &self.who;
        self.progress.update(self.time.now, |e, c| who[e].entity.list[c].amount);
    }

    fn over(&self) -> Option<End> {
        if let Some(end) = self.story.end {
            if self.progress.met(end).is_some() {
                return Some(End::Goal);
            }
            // Nobody comes back from zero, so a target who had to live is lost.
            if self.story.targets[end].conditions.iter().any(|c| c.least && c.value > 0 && self.who[c.who].out)
                || !self.who.iter().any(|b| b.side == PARTY && !b.out) {
                return Some(End::Defeat);
            }
        } else {
            let mut sides = self.who.iter().zip(&self.story.cast).filter(|(b, c)| c.acts && !b.out).map(|(b, _)| b.side);
            let first = sides.next();
            if sides.all(|s| Some(s) == first) {
                return Some(End::LastSide);
            }
        }
        (self.time.now >= self.story.limit).then_some(End::Time)
    }

    /// Zoomed out, everybody repeats their last order while it still makes sense.
    fn again(&self, e: usize) -> Option<Act> {
        let (act, until) = self.who[e].order?;
        if self.time.now >= until || act.what != Deed::Destroy {
            return None;
        }
        let (me, it) = (&self.who[e], &self.who[act.to]);
        let amount = me.entity.list[act.with].amount;
        let top = amount - (me.total() == amount) as i64;
        if it.out || !self.world.together(act.to, e) || top < 1 || it.side == me.side || it.entity.list[act.on?].amount <= 0 {
            return None;
        }
        Some(Act { effort: act.effort.min(top), ..act })
    }

    fn in_order(&self, mut who: Vec<(Initiative, usize)>) -> Vec<(Initiative, usize)> {
        who.sort_by(|a, b| a.0.order(&b.0));
        who
    }

    fn declare_all(&mut self, players: &mut impl Players) {
        let idle = (0..self.who.len()).filter(|&e| self.story.cast[e].acts && self.time.flight(e).is_none() && !self.who[e].out && self.who[e].total() > 0)
            .map(|e| (self.initiative(e), e)).collect();
        for (_, e) in self.in_order(idle) {
            let act = self.again(e).unwrap_or_else(|| {
                let act = players.decide(self, e);
                self.who[e].order = Some((act, self.time.next_decision(self.world.scale(e))));
                act
            });
            self.declare(e, act);
            self.who[e].did[act.what as usize] += 1;
        }
    }

    /// Everything that lands now: in order of initiative, then zero is checked,
    /// then recovery.
    pub fn tick(&mut self) {
        let due = self.time.landing().map(|e| (self.initiative(e), e)).collect();
        let due = self.in_order(due);
        let mut done = Efforts::new();
        for &(_, e) in &due {
            // Read only now: an earlier hit may have drained it.
            let f = *self.time.flight(e).unwrap();
            self.land(e, f, &mut done);
        }
        due.iter().for_each(|&(_, e)| self.time.clear(e));
        self.outs();
        for (e, with, effort) in done {
            if !self.who[e].out {
                self.recover(e, with, effort);
            }
        }
        self.goals();
    }

    pub fn run(&mut self, players: &mut impl Players) -> End {
        self.goals();
        loop {
            if let Some(end) = self.over() {
                return end;
            }
            self.declare_all(players);
            match self.time.next() {
                None => return End::Stalemate,
                Some(next) if next > self.story.limit => {
                    self.time.now = self.story.limit;
                    return End::Time;
                }
                Some(next) => self.time.now = next,
            }
            self.tick();
        }
    }

    /// The side that won, if any.
    pub fn winner(&self, end: End) -> Option<usize> {
        match end {
            End::Goal => Some(PARTY),
            End::LastSide => self.who.iter().zip(&self.story.cast).filter(|(_, c)| c.acts).map(|(b, _)| b)
                .find(|b| self.who.iter().zip(&self.story.cast).any(|(x, c)| c.acts && x.side == b.side && x.total() > 0)).map(|b| b.side),
            _ => None,
        }
    }
}
