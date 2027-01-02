//! Heroes for the lab: a taste for certain types and properties, and what has
//! become of it so far.
use dice::Dice;
use entities::{Characteristic, Entity};
use game::Cast;
use growth::{PROPERTIES, Prices, Property, improve, open};
use serde::Deserialize;
use types::{COMMON, RARE, Table};

/// What all kinds of heroes have in common.
#[derive(Deserialize, Clone)]
#[serde(deny_unknown_fields)]
pub struct Case {
    /// The base price of a step in common and in special types, and the
    /// coefficients of fixed recovery, variable recovery and speed.
    common: i64,
    special: i64,
    cost: [f64; 3],
    /// Resources a hero starts with.
    pub resources: i64,
    /// Heroes in a party.
    pub team: usize,
    /// Characteristics a hero has, at most.
    pub most: usize,
    #[serde(default)]
    pub heroes: usize,
    pub seed: u64,
    /// In micro ticks.
    #[serde(default = "far")]
    pub max_ticks: i64,
    /// How heroes play, see `players::Brain::parse`.
    #[serde(default = "hunter")]
    pub players: String,
}
fn far() -> i64 { 1000 }
fn hunter() -> String { "hunter".into() }

impl Case {
    pub fn prices(&self, earn: i64) -> Prices {
        let base = (0..=RARE).map(|k| if k == COMMON { self.common } else { self.special }).collect();
        Prices { base, cost: self.cost, open: 10, earn }
    }
}

/// One characteristic of somebody's taste; every number is a share.
#[derive(Clone)]
struct Wish {
    kind: usize,
    want: [f64; 3],
    xp: f64,
    res: f64,
}

pub fn below(dice: &mut Dice, n: usize) -> usize {
    dice.die(n as i64) as usize - 1
}
/// Small shares are as likely as big ones, and never quite nothing.
fn share(dice: &mut Dice) -> f64 {
    (3.0 * (dice.random() - 1.0)).exp()
}

/// A hero in the middle of its life.
#[derive(Clone)]
pub struct Hero {
    taste: Vec<Wish>,
    /// As it is when rested.
    pub sheet: Entity,
    /// XP paid so far for each property.
    paid: Vec<[i64; 3]>,
    /// The Resources it has right now.
    pub now: Vec<i64>,
    pub xp: i64,
    pub dead: bool,
}

impl Hero {
    /// Anybody at all, with no steps behind them yet.
    fn anybody(case: &Case, dice: &mut Dice) -> Hero {
        let n = 1 + below(dice, case.most);
        let taste: Vec<Wish> = (0..n).map(|_| Wish {
            kind: below(dice, 6), want: [share(dice), share(dice), share(dice)], xp: share(dice), res: share(dice) }).collect();
        // One more throw that earlier tests used to buy Resources with XP.
        dice.random();
        let all: f64 = taste.iter().map(|g| g.res).sum();
        let list: Vec<Characteristic> = taste.iter().enumerate()
            .map(|(i, g)| Characteristic::new(i, g.kind, ((case.resources as f64 * g.res / all).round() as i64).max(1))).collect();
        let now = list.iter().map(|c| c.amount).collect();
        Hero { paid: vec![[0; 3]; n], taste, sheet: Entity::new(list), now, xp: 0, dead: false }
    }
    /// Anybody at all, with this many steps behind them.
    pub fn born(case: &Case, prices: &Prices, steps: usize, dice: &mut Dice) -> Hero {
        let mut h = Hero::anybody(case, dice);
        for step in 0..steps.max(1) {
            // Nobody can act without speed, so that comes first.
            let (i, what) = if step == 0 { (0, Property::Speed) } else { h.wish() };
            h.xp += prices.step(&h.sheet.list[i], what);
            h.grow(i, what, prices);
        }
        h
    }
    /// Made the way a player makes one: a pool of XP opens characteristics and
    /// improves them. What is left over stays in the pool.
    pub fn made(case: &Case, prices: &Prices, xp: i64, dice: &mut Dice) -> Hero {
        let mut h = Hero::anybody(case, dice);
        let (wanted, mut sheet) = (h.sheet, Entity::default());
        h.xp = xp;
        for c in &wanted.list {
            // The first needs a step of speed on top, or nobody can act.
            let keep = if sheet.list.is_empty() { prices.step(&Characteristic::new(0, c.kind, 0), Property::Speed) } else { 0 };
            if h.xp < prices.open + keep || open(&mut sheet, c.name, c.kind, &mut h.xp, prices).is_none() {
                break;
            }
        }
        assert!(!sheet.list.is_empty(), "too little XP for a single characteristic");
        // The rules don't say yet where a new hero's Resources come from; here
        // they are given, and spread by taste.
        let all: f64 = h.taste[..sheet.list.len()].iter().map(|g| g.res).sum();
        for (c, g) in sheet.list.iter_mut().zip(&h.taste) {
            c.amount = ((case.resources as f64 * g.res / all).round() as i64).max(1);
        }
        h.now = sheet.list.iter().map(|c| c.amount).collect();
        h.taste.truncate(sheet.list.len());
        h.paid.truncate(sheet.list.len());
        h.sheet = sheet;
        assert!(h.grow(0, Property::Speed, prices));
        h.learn(prices);
        h
    }
    fn grow(&mut self, i: usize, what: Property, prices: &Prices) -> bool {
        let cost = improve(&mut self.sheet.list[i], what, &mut self.xp, prices);
        self.paid[i][what as usize] += cost.unwrap_or(0);
        cost.is_some()
    }
    /// What it wants next: the part furthest behind its share.
    fn wish(&self) -> (usize, Property) {
        let mut best = ((f64::INFINITY, 0.0), 0, Property::Speed);
        for (i, (paid, g)) in self.paid.iter().zip(&self.taste).enumerate() {
            for what in PROPERTIES {
                let w = what as usize;
                let key = (paid.iter().sum::<i64>() as f64 / g.xp, paid[w] as f64 / g.want[w]);
                if key < best.0 {
                    best = (key, i, what);
                }
            }
        }
        (best.1, best.2)
    }
    /// Spends what XP it has, as long as it lasts. How many steps that made.
    pub fn learn(&mut self, prices: &Prices) -> i64 {
        let mut steps = 0;
        loop {
            let (i, what) = self.wish();
            if !self.grow(i, what, prices) {
                return steps;
            }
            steps += 1;
        }
    }
    pub fn full(&self) -> i64 {
        self.sheet.total()
    }
    pub fn steps(&self) -> i64 {
        self.sheet.list.iter().map(|c| c.level()).sum()
    }
    /// The characteristic with most XP in it.
    pub fn main(&self) -> &Characteristic {
        let i = (0..self.paid.len()).max_by_key(|&i| self.paid[i].iter().sum::<i64>()).unwrap();
        &self.sheet.list[i]
    }
    /// On stage with `amounts`, of which `full` is all it can want. `first` keeps
    /// the names of different people apart.
    pub fn cast(&self, side: usize, amounts: &[i64], full: Vec<i64>, first: usize) -> Cast {
        let list = self.sheet.list.iter().zip(amounts).enumerate()
            .map(|(i, (c, &amount))| Characteristic { name: first + i, amount, ..c.clone() }).collect();
        Cast { side, setting: 0, entity: Entity::new(list), full, acts: true, sells: vec![] }
    }
}

/// The base game's table; rare isn't used by these heroes.
pub fn table() -> Table {
    Table::base(5.0)
}
