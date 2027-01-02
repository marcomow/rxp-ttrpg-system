//! Makes heroes out of a pool of XP and lets them fight, to find out what a
//! step in each property should cost.
//!
//! A hero is grown from a recipe: which types, and how its XP and Resources are
//! split. Recipes that win are kept and varied for a few generations, so what
//! is left at the end shows what a price really favours. Groups that each stick
//! to one idea (most XP into speed, only one characteristic) can grow side by
//! side; a price is fair when none of them beats the others.
use crate::engine::Game;
use crate::rng::Rng;
use crate::spec::{brain, Char, Condition, Entity, Goal, Name, Names, Policy, Setting, Spec, Times};
use serde::{Deserialize, Serialize};

pub const FIXED: usize = 0;
pub const VARIABLE: usize = 1;
pub const SPEED: usize = 2;

#[derive(Deserialize, Clone)]
#[serde(deny_unknown_fields)]
pub struct Case {
    /// The base price of each type: opening a characteristic costs this, and a
    /// step costs base x coefficient x the value the property reaches.
    common: i64,
    special: i64,
    /// Coefficients of fixed recovery, variable recovery and speed.
    cost: [f64; 3],
    /// Opening a characteristic costs base x this.
    #[serde(default = "even")]
    open: f64,
    xp: i64,
    resources: i64,
    /// XP one Resource costs on top of the free ones; 0: can't be bought.
    #[serde(default)]
    buy: f64,
    /// What to compare: "properties", "counts", "types", or nothing.
    #[serde(default)]
    groups: String,
    /// Heroes on each side.
    #[serde(default = "one")]
    team: usize,
    #[serde(default = "four")]
    most: usize,
    #[serde(default = "crowd")]
    heroes: usize,
    #[serde(default = "twenty")]
    fights: usize,
    #[serde(default = "twenty")]
    generations: usize,
    #[serde(default)]
    seed: u64,
    #[serde(default = "far")]
    max_ticks: i64,
    /// How everybody fights, see `brain`: "hunter" only knows what it saw,
    /// "hunter:sees_all=1" knows every number.
    #[serde(default = "hunter")]
    players: String,
}
fn one() -> usize { 1 }
fn ten() -> i64 { 10 }
fn even() -> f64 { 1.0 }
fn four() -> usize { 4 }
fn twenty() -> usize { 20 }
fn crowd() -> usize { 160 }
fn far() -> i64 { 1000 }
fn hunter() -> String { "hunter".into() }

/// One characteristic of a recipe; every number is a share of what there is.
#[derive(Clone)]
struct Gene {
    kind: usize,
    want: [f64; 3],
    xp: f64,
    res: f64,
}

/// A recipe: its characteristics and the share of XP that buys Resources.
#[derive(Clone)]
struct Recipe {
    genes: Vec<Gene>,
    buys: f64,
}

/// A characteristic as bought: Resources, the three properties, XP paid for each.
#[derive(Clone, Debug)]
pub struct Made {
    pub kind: usize,
    pub amount: i64,
    pub has: [i64; 3],
    pub paid: [i64; 3],
    pub open: i64,
}

impl Case {
    fn base(&self, kind: usize) -> i64 {
        if kind == 5 { self.common } else { self.special }
    }
    /// What the next step in `what` costs.
    pub fn step(&self, c: &Made, what: usize) -> i64 {
        ((self.base(c.kind) * (c.has[what] + 1)) as f64 * self.cost[what]).round() as i64
    }

    fn grow(&self, recipe: &Recipe) -> Vec<Made> {
        let (mut xp, mut free) = (self.xp, self.resources);
        if self.buy > 0.0 {
            let n = (self.xp as f64 * recipe.buys / self.buy) as i64;
            xp -= (n as f64 * self.buy).ceil() as i64;
            free += n;
        }
        let mut made: Vec<(Made, &Gene)> = vec![];
        for g in &recipe.genes {
            let open = (self.base(g.kind) as f64 * self.open).round() as i64;
            if open <= xp {
                xp -= open;
                made.push((Made { kind: g.kind, amount: 0, has: [0; 3], paid: [0; 3], open }, g));
            }
        }
        // Without speed nobody can act, so the first step is always that.
        if let Some((c, _)) = made.first_mut() {
            let cost = self.step(c, SPEED);
            if cost <= xp {
                xp -= cost;
                c.has[SPEED] = 1;
                c.paid[SPEED] = cost;
            }
        }
        // The part furthest behind its share comes first, if it can be paid.
        loop {
            let mut best: Option<((f64, f64), usize, usize, i64)> = None;
            for (i, (c, g)) in made.iter().enumerate() {
                let spent = (c.open + c.paid.iter().sum::<i64>()) as f64 / g.xp;
                for what in 0..3 {
                    let cost = self.step(c, what);
                    let behind = (spent, c.paid[what] as f64 / g.want[what]);
                    if g.want[what] > 0.0 && cost <= xp && best.as_ref().is_none_or(|b| behind < b.0) {
                        best = Some((behind, i, what, cost));
                    }
                }
            }
            let Some((_, i, what, cost)) = best else { break };
            made[i].0.has[what] += 1;
            made[i].0.paid[what] += cost;
            xp -= cost;
        }
        // Resources by share, the rest one by one to whoever is furthest behind.
        let all: f64 = made.iter().map(|m| m.1.res).sum();
        for (c, g) in &mut made {
            c.amount = (free as f64 * g.res / all) as i64;
        }
        let mut rest = free - made.iter().map(|m| m.0.amount).sum::<i64>();
        while rest > 0 && !made.is_empty() {
            let i = (0..made.len()).min_by(|&a, &b| {
                let part = |i: usize| made[i].0.amount as f64 / made[i].1.res;
                part(a).total_cmp(&part(b))
            }).unwrap();
            made[i].0.amount += 1;
            rest -= 1;
        }
        made.into_iter().map(|m| m.0).collect()
    }
}

struct Dice(Rng);
impl Dice {
    fn below(&mut self, n: usize) -> usize {
        self.0.die(n as i64) as usize - 1
    }
    /// A share: small ones are as likely as big ones, and never quite nothing.
    fn share(&mut self) -> f64 {
        (3.0 * (self.0.random() - 1.0)).exp()
    }
    fn gene(&mut self) -> Gene {
        Gene { kind: self.below(6), want: [self.share(), self.share(), self.share()], xp: self.share(), res: self.share() }
    }
    fn recipe(&mut self, most: usize) -> Recipe {
        let n = 1 + self.below(most);
        Recipe { genes: (0..n).map(|_| self.gene()).collect(), buys: 0.98 * self.0.random() }
    }
    fn vary(&mut self, r: &Recipe, most: usize) -> Recipe {
        let mut r = r.clone();
        match self.below(8) {
            0 if r.genes.len() < most => r.genes.push(self.gene()),
            1 if r.genes.len() > 1 => {
                let i = self.below(r.genes.len());
                r.genes.remove(i);
            }
            2 => {
                let i = self.below(r.genes.len());
                r.genes[i].kind = self.below(6);
            }
            3 => r.buys = (r.buys + 0.4 * (self.0.random() - 0.5)).clamp(0.0, 0.98),
            _ => {
                let i = self.below(r.genes.len());
                let by = (2.0 * (self.0.random() - 0.5)).exp();
                match self.below(5) {
                    3 => r.genes[i].xp *= by,
                    4 => r.genes[i].res *= by,
                    w => r.genes[i].want[w] *= by * by,
                }
            }
        }
        r
    }
    fn shuffle(&mut self, n: usize) -> Vec<usize> {
        let mut out: Vec<usize> = (0..n).collect();
        for i in (1..n).rev() {
            out.swap(i, self.below(i + 1));
        }
        out
    }
}

/// Two sides in one place. 1: the first side wins; nothing: nobody does.
struct Arena<'a> {
    case: &'a Case,
    table: Vec<f64>,
    games: u64,
    draws: u64,
    ticks: i64,
}

const KINDS: [&str; 6] = ["physical", "economic", "social", "psychological", "supernatural", "common"];

impl Arena<'_> {
    /// One hero against one after the other, without rest in between: foes who
    /// fight back, or locks that only have to be opened. How many it gets past,
    /// as a share. Whoever takes longer than the time limit on one is stuck.
    fn journey(&mut self, hero: &Vec<Made>, others: &[&Vec<Made>], share: f64, locks: bool, seed: u64) -> f64 {
        let mut names = Names::default();
        let (party, source, negative) = (names.id("party"), names.id("source"), names.id("negative"));
        let as_char = |names: &mut Names, who: &str, i: usize, c: &Made, amount: i64| Char {
            name: names.id(&format!("{who}.{i}")), kind: c.kind, amount, level: c.has.iter().sum(), fixed: c.has[FIXED],
            variable: c.has[VARIABLE], speed: c.has[SPEED], full: c.amount, per: 10, hurt: 0,
        };
        let mut mine: Vec<Char> = hero.iter().enumerate().map(|(i, c)| as_char(&mut names, "hero", i, c, c.amount)).collect();
        for (n, other) in others.iter().enumerate() {
            // Locks have one characteristic, with everything the other had.
            let parts = if locks { 1 } else { other.len() };
            let all: i64 = other.iter().map(|c| c.amount).sum();
            let theirs: Vec<Char> = other[..parts].iter().enumerate().map(|(i, c)| {
                let amount = if locks { all } else { c.amount };
                as_char(&mut names, &n.to_string(), i, c, ((amount as f64 * share).round() as i64).max(1))
            }).collect();
            let brain = || Policy::Brain(brain(&self.case.players).unwrap());
            let goals = if !locks { vec![] } else {
                vec![Goal { name: "open".into(), needs: vec![], any_of: 0,
                            conditions: vec![Condition { who: 1, what: theirs[0].name, least: false, value: 0 }] }]
            };
            let hero = Entity { name: "hero".into(), side: party, setting: 0, chars: mine.clone(), accepts: vec![], scale: None, on: None,
                                policy: if locks { Policy::Brain(crate::spec::brain("hero").unwrap()) } else { brain() } };
            let other = Entity { name: "other".into(), side: negative, setting: 0, chars: theirs, accepts: vec![], scale: None, on: None,
                                 policy: if locks { Policy::Passive } else { brain() } };
            let end = locks.then_some(0);
            let spec = Spec { names: names.clone(), kinds: KINDS.map(String::from).to_vec(), table: self.table.clone(), gifts_convert: false, effort: true, times: Times::default(),
                              settings: vec![Setting { name: "here".into(), links: vec![], scale: 10 }],
                              entities: vec![hero, other], goals, end, max_ticks: self.case.max_ticks, party, source, negative };
            let mut game = Game::new(&spec, seed + n as u64);
            let out = game.run();
            self.games += 1;
            self.ticks += out.ticks;
            if out.winner.as_deref() != Some("party") {
                return n as f64 / others.len() as f64;
            }
            mine = game.who[0].chars.clone();
            names = game.names.clone(); // stolen characteristics may have new ones
        }
        1.0
    }

    fn play(&mut self, a: &[&Vec<Made>], b: &[&Vec<Made>], seed: u64) -> Option<f64> {
        let mut names = Names::default();
        let (party, source, negative) = (names.id("party"), names.id("source"), names.id("negative"));
        let mut entities = vec![];
        for (side, group) in [(party, a), (negative, b)] {
            for h in group {
                let who = entities.len();
                let chars = h.iter().enumerate().map(|(i, c)| Char {
                    name: names.id(&format!("{who}.{i}")), kind: c.kind, amount: c.amount, level: c.has.iter().sum(),
                    fixed: c.has[FIXED], variable: c.has[VARIABLE], speed: c.has[SPEED], full: c.amount, per: 10, hurt: 0,
                }).collect();
                entities.push(Entity { name: who.to_string(), side, setting: 0, policy: Policy::Brain(brain(&self.case.players).unwrap()),
                                       chars, accepts: vec![], scale: None, on: None });
            }
        }
        let spec = Spec { names, kinds: KINDS.map(String::from).to_vec(), table: self.table.clone(), gifts_convert: false, effort: true, times: Times::default(),
                          settings: vec![Setting { name: "here".into(), links: vec![], scale: 10 }],
                          entities, goals: vec![], end: None, max_ticks: self.case.max_ticks, party, source, negative };
        let out = Game::new(&spec, seed).run();
        self.games += 1;
        self.ticks += out.ticks;
        match out.winner.as_deref() {
            Some("party") => Some(1.0),
            Some(_) => Some(0.0),
            None => {
                self.draws += 1;
                None
            }
        }
    }
}

/// The ring and common, the way `type_table` in rxp/rules.py has them.
fn table() -> Vec<f64> {
    let mut t = vec![0.5; 36];
    for a in 0..5 {
        for d in 0..3 {
            t[a * 6 + (a + d) % 5] = 2.0;
        }
        t[a * 6 + 5] = 2.0;
    }
    t[35] = 1.0;
    t
}

#[derive(Serialize, Default)]
pub struct Shape {
    /// Shares of the XP: opening, fixed, variable, speed, Resources.
    open: f64,
    fixed: f64,
    variable: f64,
    speed: f64,
    bought: f64,
    /// Characteristics per hero, and how many of them are common.
    chars: f64,
    common: f64,
    /// Properties of the characteristic with most XP in it.
    main: [f64; 3],
    resources: f64,
}

fn shape(case: &Case, heroes: &[&Vec<Made>]) -> Shape {
    let n = heroes.len() as f64;
    let mut s = Shape::default();
    for h in heroes {
        let sum = |f: &dyn Fn(&Made) -> i64| h.iter().map(f).sum::<i64>() as f64;
        let bought = (sum(&|c| c.amount) as i64 - case.resources).max(0) as f64 * case.buy;
        let all = (sum(&|c| c.open + c.paid.iter().sum::<i64>()) + bought).max(1.0);
        s.open += sum(&|c| c.open) / all / n;
        s.fixed += sum(&|c| c.paid[FIXED]) / all / n;
        s.variable += sum(&|c| c.paid[VARIABLE]) / all / n;
        s.speed += sum(&|c| c.paid[SPEED]) / all / n;
        s.bought += bought / all / n;
        s.chars += h.len() as f64 / n;
        s.common += sum(&|c| (c.kind == 5) as i64) / n;
        s.resources += sum(&|c| c.amount) / n;
        if let Some(m) = h.iter().max_by_key(|c| c.open + c.paid.iter().sum::<i64>()) {
            for w in 0..3 {
                s.main[w] += m.has[w] as f64 / n;
            }
        }
    }
    s
}

#[derive(Serialize)]
pub struct Group {
    name: String,
    /// Share of games won against the other groups, each counting the same.
    score: f64,
    against: Vec<f64>,
    /// What its better half looks like, and its best hero: per characteristic
    /// the type, Resources and properties.
    shape: Shape,
    best: Vec<(usize, i64, [i64; 3])>,
}

#[derive(Serialize)]
pub struct Report {
    groups: Vec<Group>,
    draws: f64,
    ticks: f64,
    games: u64,
}

/// The groups that compete for a question; every group only ever breeds within
/// itself, so each shows the best it can do under the same prices.
fn groups(case: &Case) -> Vec<String> {
    match case.groups.as_str() {
        "properties" => ["fixed", "variable", "speed", "even"].map(String::from).to_vec(),
        "counts" => (1..=case.most).map(|n| n.to_string()).collect(),
        "types" => ["common", "special", "both"].map(String::from).to_vec(),
        _ => vec!["any".into()],
    }
}

/// Bends a recipe until it belongs to its group.
fn fit(case: &Case, r: &mut Recipe, group: &str, dice: &mut Dice) {
    let heavy = ["fixed", "variable", "speed"].iter().position(|&w| w == group);
    for g in &mut r.genes {
        if let Some(w) = heavy {
            // Six tenths into one property, the rest shared by the other two.
            let others: f64 = (0..3).filter(|&o| o != w).map(|o| g.want[o]).sum();
            (0..3).for_each(|o| g.want[o] = if o == w { 0.6 } else { 0.4 * g.want[o] / others });
        }
        match group {
            "even" => g.want = [1.0 / 3.0; 3],
            "common" => g.kind = 5,
            "special" if g.kind == 5 => g.kind = dice.below(5),
            _ => {}
        }
    }
    if case.groups == "counts" {
        let n: usize = group.parse().unwrap();
        r.genes.truncate(n);
        while r.genes.len() < n {
            let g = dice.gene();
            r.genes.push(g);
        }
    }
    if group == "both" && r.genes.iter().all(|g| g.kind == 5) {
        r.genes[0].kind = dice.below(5);
    }
    if group == "both" && r.genes.iter().all(|g| g.kind != 5) {
        if r.genes.len() == case.most {
            r.genes.pop();
        }
        let g = dice.gene();
        r.genes.push(Gene { kind: 5, ..g });
    }
}

pub fn run(case: &Case) -> Report {
    let mut dice = Dice(Rng::new(case.seed));
    let mut arena = Arena { case, table: table(), games: 0, draws: 0, ticks: 0 };
    let (names, team) = (groups(case), case.team);
    // `size` heroes in each group, in whole teams of one group.
    let size = (case.heroes / names.len()).next_multiple_of(2 * team);
    let n = size * names.len();
    let new = |g: usize, dice: &mut Dice, old: Option<&Recipe>| {
        let mut r = match old {
            Some(old) => dice.vary(old, case.most),
            None => dice.recipe(case.most),
        };
        fit(case, &mut r, &names[g], dice);
        let made = case.grow(&r);
        (r, made)
    };
    let mut heroes: Vec<(Recipe, Vec<Made>)> = (0..n).map(|i| new(i / size, &mut dice, None)).collect();
    let mut won = vec![0.0; n];
    // Between groups only: how often each beats each other one.
    let mut met = vec![vec![(0.0, 0u32); names.len()]; names.len()];
    for g in 0..=case.generations {
        let last = g == case.generations;
        won = vec![0.0; n];
        for _ in 0..case.fights * if last { 4 } else { 1 } {
            let mut teams: Vec<Vec<usize>> = vec![];
            for k in 0..names.len() {
                let mix = dice.shuffle(size);
                teams.extend(mix.chunks_exact(team).map(|c| c.iter().map(|i| k * size + i).collect::<Vec<_>>()));
            }
            let mix = dice.shuffle(teams.len());
            for pair in mix.chunks_exact(2) {
                let (a, b) = (&teams[pair[0]], &teams[pair[1]]);
                let pick = |side: &[usize]| side.iter().map(|&i| &heroes[i].1).collect::<Vec<_>>();
                let w = arena.play(&pick(a), &pick(b), dice.below(1 << 30) as u64);
                // Nobody learns from a fight without a winner.
                let (x, y) = w.map_or((0.0, 0.0), |w| (w, 1.0 - w));
                a.iter().for_each(|&i| won[i] += x);
                b.iter().for_each(|&i| won[i] += y);
                if last {
                    let (ka, kb) = (a[0] / size, b[0] / size);
                    for (p, q, v) in [(ka, kb, w.unwrap_or(0.5)), (kb, ka, 1.0 - w.unwrap_or(0.5))] {
                        met[p][q].0 += v;
                        met[p][q].1 += 1;
                    }
                }
            }
        }
        if last {
            break;
        }
        // The better half of every group stays; varied copies take the other places.
        for k in 0..names.len() {
            let mut order: Vec<usize> = (k * size..(k + 1) * size).collect();
            order.sort_by(|&a, &b| won[b].total_cmp(&won[a]));
            for i in 0..size / 2 {
                let (from, to) = (order[i], order[size / 2 + i]);
                let old = heroes[from].0.clone();
                heroes[to] = new(k, &mut dice, (i % 10 != 9).then_some(&old));
            }
        }
    }
    let mut report = Report { groups: vec![], draws: arena.draws as f64 / arena.games as f64,
                              ticks: arena.ticks as f64 / arena.games as f64 / 10.0, games: arena.games };
    for (k, name) in names.iter().enumerate() {
        let mut order: Vec<usize> = (k * size..(k + 1) * size).collect();
        order.sort_by(|&a, &b| won[b].total_cmp(&won[a]));
        let top: Vec<&Vec<Made>> = order[..size / 2].iter().map(|&i| &heroes[i].1).collect();
        let against: Vec<f64> = met[k].iter().map(|&(w, n)| w / n.max(1) as f64).collect();
        let others: Vec<f64> = (0..names.len()).filter(|&o| o != k).map(|o| against[o]).collect();
        report.groups.push(Group {
            name: name.clone(), score: others.iter().sum::<f64>() / others.len().max(1) as f64, against,
            shape: shape(case, &top),
            best: top[0].iter().map(|c| (c.kind, c.amount, c.has)).collect(),
        });
    }
    report
}

/// How much one more step is worth, without any price: random heroes, once as
/// they are and once with one step more, against the same opponents.
#[derive(Deserialize, Clone)]
#[serde(deny_unknown_fields)]
pub struct Worth {
    /// Properties run from 0 to this (speed from 1).
    top: i64,
    resources: i64,
    #[serde(default = "one")]
    team: usize,
    #[serde(default = "three")]
    most: usize,
    heroes: usize,
    fights: usize,
    seed: u64,
    #[serde(default = "far")]
    max_ticks: i64,
    /// How everybody fights, see `brain`: "hunter" only knows what it saw,
    /// "hunter:sees_all=1" knows every number.
    #[serde(default = "hunter")]
    players: String,
    /// "fight", or a journey past several "foes" or "locks" in a row, each with
    /// this share of a hero's Resources.
    #[serde(default)]
    kind: String,
    #[serde(default)]
    share: f64,
    #[serde(default)]
    row: usize,
}
fn three() -> usize { 3 }

#[derive(Serialize)]
pub struct Row {
    has: [i64; 3],
    amount: i64,
    chars: usize,
    common: bool,
    /// Share of games won as it is, then with one more fixed, variable, speed,
    /// and with a tenth more Resources.
    pub won: [f64; 5],
    games: u64,
}

pub fn worth(w: &Worth) -> Vec<Row> {
    let case = Case { common: 0, special: 0, cost: [0.0; 3], open: 1.0, xp: 0, resources: w.resources, buy: 0.0,
                      groups: String::new(), team: w.team, most: w.most, heroes: 0, fights: 0, generations: 0,
                      seed: 0, max_ticks: w.max_ticks, players: w.players.clone() };
    let mut dice = Dice(Rng::new(w.seed));
    let mut arena = Arena { case: &case, table: table(), games: 0, draws: 0, ticks: 0 };
    let make = |dice: &mut Dice| {
        let n = 1 + dice.below(w.most);
        let mut left = w.resources - n as i64;
        let mut h: Vec<Made> = (0..n).map(|_| Made {
            kind: dice.below(6), amount: 1, paid: [0; 3], open: 0,
            has: [dice.below(w.top as usize + 1) as i64, dice.below(w.top as usize + 1) as i64, 1 + dice.below(w.top as usize) as i64],
        }).collect();
        let part: Vec<f64> = h.iter().map(|_| dice.share()).collect();
        for (c, p) in h.iter_mut().zip(&part) {
            let n = ((w.resources - w.most as i64) as f64 * p / part.iter().sum::<f64>()) as i64;
            c.amount += n.min(left);
            left -= n.min(left);
        }
        // The first one is the biggest, and the one that grows.
        h[0].amount += left;
        h.sort_by_key(|c| -c.amount);
        h
    };
    let field: Vec<Vec<Made>> = (0..400).map(|_| make(&mut dice)).collect();
    (0..w.heroes).map(|_| {
        let hero = make(&mut dice);
        let mut kinds = vec![hero.clone(); 5];
        (0..3).for_each(|i| kinds[i + 1][0].has[i] += 1);
        let extra = (w.resources / 10).max(1);
        kinds[4][0].amount += extra;
        let journey = w.kind == "foes" || w.kind == "locks";
        let others = if journey { w.row } else { 2 * w.team - 1 };
        let friends: Vec<Vec<usize>> = (0..w.fights).map(|_| (0..others).map(|_| dice.below(field.len())).collect()).collect();
        let seeds: Vec<u64> = (0..w.fights).map(|_| dice.below(1 << 30) as u64).collect();
        let before = arena.games;
        let won = std::array::from_fn(|k| {
            (0..w.fights).map(|i| {
                if journey {
                    let row: Vec<_> = friends[i].iter().map(|&f| &field[f]).collect();
                    return arena.journey(&kinds[k], &row, w.share, w.kind == "locks", seeds[i]);
                }
                let mut mine = vec![&kinds[k]];
                mine.extend(friends[i][..w.team - 1].iter().map(|&f| &field[f]));
                let theirs: Vec<_> = friends[i][w.team - 1..].iter().map(|&f| &field[f]).collect();
                if i % 2 == 0 { arena.play(&mine, &theirs, seeds[i]).unwrap_or(0.5) }
                else { 1.0 - arena.play(&theirs, &mine, seeds[i]).unwrap_or(0.5) }
            }).sum::<f64>() / w.fights as f64
        });
        Row { has: hero[0].has, amount: hero[0].amount, chars: hero.len(), common: hero[0].kind == 5, won, games: arena.games - before }
    }).collect()
}

/// One setup out of a survey of everything at once: prices, starting XP, and
/// the kind of life the heroes lead. Heroes buy everything, Resources too, and
/// are bred for that life; what they end up buying shows what the prices do.
#[derive(Deserialize, Clone)]
#[serde(deny_unknown_fields)]
pub struct Life {
    case: Case,
    /// A party of `case.team` meets `foes` at a time, `waves` times, without rest.
    foes: usize,
    waves: usize,
    /// Each foe has this share of the Resources it would have as a hero, at
    /// first. From then on it follows how well the heroes do, so that about
    /// half the waves are got past, whatever the setup.
    share: f64,
    /// Chance that a wave doesn't fight back and only has to be got past.
    still: f64,
    /// Foes are heroes of the same breed; otherwise anything the XP can buy.
    rivals: bool,
}

#[derive(Serialize)]
pub struct Lived {
    /// Waves got past, as a share: everybody, and the better half.
    all: f64,
    top: f64,
    /// Share of parties stopped by the clock.
    late: f64,
    /// How big the foes ended up.
    share: f64,
    games: u64,
    shape: Shape,
    /// How much the better half differ among themselves: standard deviation of
    /// the XP shares, in the order opening, fixed, variable, speed, Resources.
    differ: [f64; 5],
    best: Vec<(usize, i64, [i64; 3])>,
}

impl Arena<'_> {
    /// Waves got past by one party, and whether it ran out of time.
    fn march(&mut self, life: &Life, party: &[&Vec<Made>], foes: &[&Vec<Made>], dice: &mut Dice) -> (f64, bool) {
        let mut names = Names::default();
        let (us, source, them) = (names.id("party"), names.id("source"), names.id("negative"));
        let mut mine: Vec<Vec<Char>> = vec![];
        for (h, hero) in party.iter().enumerate() {
            mine.push(hero.iter().enumerate().map(|(i, c)| Char {
                name: names.id(&format!("{h}.{i}")), kind: c.kind, amount: c.amount, level: c.has.iter().sum(), fixed: c.has[FIXED],
                variable: c.has[VARIABLE], speed: c.has[SPEED], full: c.amount, per: 10, hurt: 0 }).collect());
        }
        let fights = Policy::Brain(brain(&self.case.players).unwrap());
        let opens = Policy::Brain(brain(&self.case.players.replace("hunter", "hero")).unwrap());
        for (w, wave) in foes.chunks_exact(life.foes).enumerate() {
            let still = dice.0.random() < life.still;
            let theirs: Vec<Vec<Name>> = (0..life.foes).map(|f| (0..self.case.most).map(|i| names.id(&format!("{w}.{f}.{i}"))).collect()).collect();
            let mut entities: Vec<Entity> = mine.iter().map(|chars| Entity {
                name: String::new(), side: us, setting: 0, chars: chars.clone(), accepts: vec![], scale: None, on: None,
                policy: if still { opens.clone() } else { fights.clone() } }).collect();
            let mut conditions = vec![];
            for (f, foe) in wave.iter().enumerate() {
                let all: i64 = foe.iter().map(|c| c.amount).sum();
                let parts = if still { 1 } else { foe.len() };
                let chars: Vec<Char> = foe[..parts].iter().enumerate().map(|(i, c)| {
                    let amount = (((if still { all } else { c.amount }) as f64 * life.share).round() as i64).max(1);
                    if still {
                        conditions.push(Condition { who: entities.len(), what: theirs[f][i], least: false, value: 0 });
                    }
                    Char { name: theirs[f][i], kind: c.kind, amount, level: c.has.iter().sum(), fixed: c.has[FIXED],
                           variable: c.has[VARIABLE], speed: c.has[SPEED], full: amount, per: 10, hurt: 0 }
                }).collect();
                entities.push(Entity { name: String::new(), side: them, setting: 0, chars, accepts: vec![], scale: None, on: None,
                                       policy: if still { Policy::Passive } else { fights.clone() } });
            }
            let spec = Spec { names: names.clone(), kinds: KINDS.map(String::from).to_vec(), table: self.table.clone(), gifts_convert: false, effort: true, times: Times::default(),
                              settings: vec![Setting { name: "here".into(), links: vec![], scale: 10 }], entities,
                              goals: if still { vec![Goal { name: "open".into(), needs: vec![], any_of: 0, conditions }] } else { vec![] },
                              end: still.then_some(0), max_ticks: self.case.max_ticks, party: us, source, negative: them };
            let mut game = Game::new(&spec, dice.below(1 << 30) as u64);
            let out = game.run();
            self.games += 1;
            if out.winner.as_deref() != Some("party") {
                let lost = out.winner.is_some() || game.who[..mine.len()].iter().all(|e| e.out);
                return (w as f64 / life.waves as f64, !lost);
            }
            names = game.names.clone();
            mine = game.who[..mine.len()].iter().filter(|e| !e.out).map(|e| e.chars.clone()).collect();
        }
        (1.0, false)
    }
}

pub fn live(life: &Life) -> Lived {
    let mut life = life.clone();
    let case = &life.case.clone();
    let mut dice = Dice(Rng::new(case.seed));
    let mut arena = Arena { case, table: table(), games: 0, draws: 0, ticks: 0 };
    let n = case.heroes;
    let new = |dice: &mut Dice, old: Option<&Recipe>| {
        // Whoever can't act or has no Resources isn't a hero.
        for _ in 0..50 {
            let r = match old {
                Some(old) => dice.vary(old, case.most),
                None => dice.recipe(case.most),
            };
            let made: Vec<Made> = case.grow(&r).into_iter().filter(|c| c.amount > 0).collect();
            if made.iter().any(|c| c.has[SPEED] > 0) {
                return (r, made);
            }
        }
        let gene = Gene { kind: 5, want: [1.0; 3], xp: 1.0, res: 1.0 };
        let c = Made { kind: 5, amount: 1, has: [0, 0, 1], paid: [0; 3], open: 0 };
        (Recipe { genes: vec![gene], buys: 0.5 }, vec![c])
    };
    let world: Vec<Vec<Made>> = (0..if life.rivals { 0 } else { 200 }).map(|_| new(&mut dice, None).1).collect();
    let mut heroes: Vec<(Recipe, Vec<Made>)> = (0..n).map(|_| new(&mut dice, None)).collect();
    for g in 0..=case.generations {
        let last = g == case.generations;
        let (mut won, mut met, mut late) = (vec![0.0; n], 0.0, 0.0);
        for _ in 0..case.fights * if last { 3 } else { 1 } {
            for party in dice.shuffle(n).chunks_exact(case.team) {
                let mine: Vec<&Vec<Made>> = party.iter().map(|&i| &heroes[i].1).collect();
                let foes: Vec<&Vec<Made>> = (0..life.foes * life.waves).map(|_| {
                    if life.rivals { &heroes[dice.below(n)].1 } else { &world[dice.below(world.len())] }
                }).collect();
                let (got, slow) = arena.march(&life, &mine, &foes, &mut dice);
                party.iter().for_each(|&i| won[i] += got);
                met += 1.0;
                late += slow as i64 as f64;
            }
        }
        let mut order: Vec<usize> = (0..n).collect();
        order.sort_by(|&a, &b| won[b].total_cmp(&won[a]));
        if last {
            let top: Vec<&Vec<Made>> = order[..n / 2].iter().map(|&i| &heroes[i].1).collect();
            let each: Vec<Shape> = top.iter().map(|h| shape(case, &[h])).collect();
            let games = met * case.team as f64;
            let differ = [|s: &Shape| s.open, |s: &Shape| s.fixed, |s: &Shape| s.variable, |s: &Shape| s.speed, |s: &Shape| s.bought].map(|f| {
                let mean = each.iter().map(f).sum::<f64>() / each.len() as f64;
                (each.iter().map(|s| (f(s) - mean).powi(2)).sum::<f64>() / each.len() as f64).sqrt()
            });
            return Lived { all: won.iter().sum::<f64>() / games, top: order[..n / 2].iter().map(|&i| won[i]).sum::<f64>() / games * 2.0,
                           late: late / met, share: life.share, games: arena.games, shape: shape(case, &top), differ,
                           best: top[0].iter().map(|c| (c.kind, c.amount, c.has)).collect() };
        }
        let got = won.iter().sum::<f64>() / met / case.team as f64;
        life.share = (life.share * (1.5 * (got - 0.5)).exp()).clamp(0.01, 100.0);
        for i in 0..n / 2 {
            let (from, to) = (order[i], order[n / 2 + i]);
            let old = heroes[from].0.clone();
            heroes[to] = new(&mut dice, (i % 10 != 9).then_some(&old));
        }
    }
    unreachable!()
}

/// Heroes who start small and grow scene by scene from the XP they earn: 1 for
/// every Resource lost. Prices come from `case`; its `xp` is not used. Whoever
/// is out is dead for good; the rest of the party goes on without them.
#[derive(Deserialize, Clone)]
#[serde(deny_unknown_fields)]
pub struct Career {
    case: Case,
    /// Steps a hero has bought before the first scene.
    steps: usize,
    scenes: usize,
    foes: usize,
    /// How likely each kind of scene is: what the party does (wear them down,
    /// take from them, give to somebody, find out about them, nothing of the
    /// kind) x 3 + what the others do (hit, nothing, give).
    mix: Vec<f64>,
    /// What a scene is up against, as a share of what the party has when it is
    /// rested: at least and at most.
    size: [f64; 2],
    /// Share of the missing Resources that is back before the next scene.
    refill: f64,
    /// XP for every Resource lost. Twice as much is the same as half the prices,
    /// but prices stay whole numbers.
    #[serde(default = "one")]
    earn: usize,
    /// XP for every Resource used in an action, recovered or not, on top.
    #[serde(default)]
    uses: usize,
    /// XP for every Resource given away.
    #[serde(default)]
    gifts: usize,
    /// Perceiving gives no XP at all.
    #[serde(default)]
    blind: bool,
    /// Micro ticks it takes to run away.
    #[serde(default = "ten")]
    away: i64,
    /// Share of what is left after a scene that heroes waste on purpose, in safety,
    /// only to learn from it.
    #[serde(default)]
    practice: f64,
    #[serde(default)]
    times: Times,
}

/// Sums over heroes and scenes.
#[derive(Serialize, Default, Clone)]
pub struct Tally {
    n: f64,
    xp: f64,
    steps: f64,
    /// At least one step.
    grew: f64,
    /// Fight won, obstacle gone, need met.
    done: f64,
    died: f64,
    /// Heroes whose recovery covers a full action.
    free: f64,
    main: [f64; 3],
    /// The part of `xp` from what others destroyed, and from practising.
    hit: f64,
    drill: f64,
    ticks: f64,
}

impl Tally {
    fn add(&mut self, o: &Tally) {
        self.n += o.n;
        self.xp += o.xp;
        self.steps += o.steps;
        self.grew += o.grew;
        self.done += o.done;
        self.died += o.died;
        self.free += o.free;
        self.hit += o.hit;
        self.drill += o.drill;
        self.ticks += o.ticks;
        (0..3).for_each(|i| self.main[i] += o.main[i]);
    }
}

#[derive(Serialize, Default)]
pub struct Lives {
    /// By kind of scene, first for heroes who pay for acting, then for those who act for free.
    kinds: Vec<[Tally; 2]>,
    /// By scene, for whoever is still alive.
    ages: Vec<Tally>,
}

impl Case {
    /// What this player wants next: the part furthest behind its share.
    fn wish(&self, hero: &[Made], genes: &[Gene]) -> (usize, usize) {
        let mut best = ((f64::INFINITY, 0.0), 0, SPEED);
        for (i, (c, g)) in hero.iter().zip(genes).enumerate() {
            for what in 0..3 {
                let key = (c.paid.iter().sum::<i64>() as f64 / g.xp, c.paid[what] as f64 / g.want[what]);
                if key < best.0 {
                    best = (key, i, what);
                }
            }
        }
        (best.1, best.2)
    }
}

/// Does recovery cover a full action, on average, but for a twentieth?
fn free(c: &Made) -> bool {
    let (f, v, s) = (c.has[FIXED], c.has[VARIABLE], c.has[SPEED]);
    let back = if v == 0 { s.min(f) as f64 } else { (1..=v).map(|k| s.min(f + k)).sum::<i64>() as f64 / v as f64 };
    s > 0 && back > 0.95 * s as f64
}

/// A hero in the middle of its life.
#[derive(Clone)]
struct Grown {
    genes: Vec<Gene>,
    made: Vec<Made>,
    now: Vec<i64>,
    xp: i64,
    dead: bool,
}

impl Grown {
    fn born(life: &Career, dice: &mut Dice) -> Grown {
        let case = &life.case;
        let genes = dice.recipe(case.most).genes;
        let all: f64 = genes.iter().map(|g| g.res).sum();
        let mut made: Vec<Made> = genes.iter().map(|g| Made {
            kind: g.kind, amount: ((case.resources as f64 * g.res / all).round() as i64).max(1), has: [0; 3], paid: [0; 3], open: 0 }).collect();
        for step in 0..life.steps.max(1) {
            // Nobody can act without speed, so that comes first.
            let (i, what) = if step == 0 { (0, SPEED) } else { case.wish(&made, &genes) };
            made[i].paid[what] += case.step(&made[i], what);
            made[i].has[what] += 1;
        }
        let now = made.iter().map(|c| c.amount).collect();
        Grown { genes, made, now, xp: 0, dead: false }
    }
    fn full(&self) -> i64 {
        self.made.iter().map(|c| c.amount).sum()
    }
    fn steps(&self) -> i64 {
        self.made.iter().map(|c| c.has.iter().sum::<i64>()).sum()
    }
}

pub fn career(life: &Career) -> Lives {
    let case = &life.case;
    let mut dice = Dice(Rng::new(case.seed));
    let table = table();
    let n = case.heroes / case.team * case.team;
    let mut heroes: Vec<Grown> = (0..n).map(|_| Grown::born(life, &mut dice)).collect();
    let mut out = Lives { kinds: vec![Default::default(); life.mix.len()], ages: vec![Tally::default(); life.scenes] };
    for now in 0..life.scenes {
        let before = heroes.clone();
        for first in (0..n).step_by(case.team) {
            let party: Vec<usize> = (first..first + case.team).filter(|&i| !before[i].dead).collect();
            if party.is_empty() {
                continue;
            }
            let mut roll = dice.0.random() * life.mix.iter().sum::<f64>();
            let kind = (0..life.mix.len() - 1).find(|&k| { roll -= life.mix[k]; roll < 0.0 }).unwrap_or(life.mix.len() - 1);
            let (does, they) = (kind / 3, kind % 3);
            let mut names = Names::default();
            let (us, source, them) = (names.id("party"), names.id("source"), names.id("negative"));
            let ours: i64 = party.iter().map(|&i| before[i].full()).sum();
            let size = ours as f64 * (life.size[0] + dice.0.random() * (life.size[1] - life.size[0]));
            // Of a few others, the one who has grown about as much as the party.
            let level = party.iter().map(|&i| before[i].steps()).sum::<i64>() as f64 / party.len() as f64;
            let foes: Vec<usize> = (0..life.foes).map(|_| {
                (0..6).map(|_| dice.below(n)).min_by(|&a, &b| {
                    let off = |i: usize| (before[i].steps() as f64 - level).abs();
                    off(a).total_cmp(&off(b))
                }).unwrap()
            }).collect();
            let share = size / foes.iter().map(|&i| before[i].full()).sum::<i64>() as f64;
            let mut own = brain(&case.players).unwrap();
            own.harms = does == 0 || does == 2;
            own.steals = does == 1 || does == 2;
            let own = Policy::Brain(own);
            let mut entities = vec![];
            for (k, &i) in party.iter().enumerate() {
                let chars = before[i].made.iter().enumerate().map(|(j, c)| Char {
                    name: names.id(&format!("{k}.{j}")), kind: c.kind, amount: before[i].now[j], level: c.has.iter().sum(), fixed: c.has[FIXED],
                    variable: c.has[VARIABLE], speed: c.has[SPEED], full: c.amount, per: 10, hurt: 0 }).collect();
                entities.push(Entity { name: String::new(), side: us, setting: 0, chars, accepts: vec![], scale: None, on: None, policy: own.clone() });
            }
            let mut conditions = vec![];
            for (f, &i) in foes.iter().enumerate() {
                let chars: Vec<Char> = before[i].made.iter().enumerate().map(|(j, c)| {
                    let amount = ((c.amount as f64 * share).round() as i64).max(1);
                    let name = names.id(&format!("f{f}.{j}"));
                    // Wearing down, taking and finding out are about them.
                    if does < 2 && they > 0 || does == 3 && they > 0 {
                        conditions.push(Condition { who: entities.len(), what: name, least: false, value: 0 });
                    }
                    Char { name, kind: c.kind, amount, level: c.has.iter().sum(), fixed: c.has[FIXED],
                           variable: c.has[VARIABLE], speed: c.has[SPEED], full: amount, per: 10, hurt: 0 }
                }).collect();
                let policy = match they {
                    0 => Policy::Brain(brain("hunter:follows=0").unwrap()),
                    1 => Policy::Passive,
                    _ => Policy::Source,
                };
                entities.push(Entity { name: String::new(), side: if they == 2 { source } else { them }, setting: 0, chars,
                                       accepts: vec![], scale: None, on: None, policy });
            }
            if does == 2 {
                // Somebody needs what one of the party has, up to as much as the others are worth.
                let giver = &before[party[dice.below(party.len())]].made;
                let what = names.id("need");
                let value = 1 + (size * dice.0.random()).round().max(1.0) as i64;
                conditions.push(Condition { who: entities.len(), what, least: true, value });
                let c = Char { name: what, kind: giver[dice.below(giver.len())].kind, amount: 1, level: 0, fixed: 0, variable: 0, speed: 0,
                               full: value, per: 10, hurt: 0 };
                entities.push(Entity { name: String::new(), side: source, setting: 0, chars: vec![c], accepts: vec![], scale: None, on: None,
                                       policy: Policy::Passive });
            }
            let goals = if conditions.is_empty() { vec![] } else {
                vec![Goal { name: "done".into(), needs: vec![], any_of: 0, conditions }]
            };
            let end = (!goals.is_empty()).then_some(0);
            // There is a way out, for whoever sees that a fight is lost, but not back in.
            let settings = vec![Setting { name: "here".into(), links: vec![(1, life.away)], scale: 10 }, Setting { name: "away".into(), links: vec![], scale: 10 }];
            let spec = Spec { names, kinds: KINDS.map(String::from).to_vec(), table: table.clone(), gifts_convert: false, effort: true, times: life.times.clone(), settings, entities, goals, end,
                              max_ticks: case.max_ticks, party: us, source, negative: them };
            let mut game = Game::new(&spec, dice.below(1 << 30) as u64);
            let end = game.run();
            let won = end.winner.as_deref() == Some("party");
            // Nothing to win where the party only looks or stands by.
            let done = won || does > 2;
            for (k, &i) in party.iter().enumerate() {
                let hero = &mut heroes[i];
                let main = hero.made.iter().max_by_key(|c| c.paid.iter().sum::<i64>()).unwrap();
                let (is_free, being) = (free(main), &game.who[k]);
                let mut one = Tally { n: 1.0, done: done as i64 as f64, free: is_free as i64 as f64, ticks: end.ticks as f64 / 10.0, main: main.has.map(|x| x as f64), ..Default::default() };
                if being.out {
                    one.died = 1.0;
                    hero.dead = true;
                } else {
                    let [looked, faded] = if life.blind { being.looked } else { [0; 2] };
                    let earned = (being.lost - faded) * life.earn as i64 + (being.used - looked) * life.uses as i64
                        + (being.spent - being.used) * life.gifts as i64;
                    let mut left: Vec<i64> = (0..hero.made.len()).map(|j| being.chars[j].amount.min(hero.made[j].amount)).collect();
                    let mut drill = 0;
                    for (c, n) in hero.made.iter().zip(&mut left).filter(|(c, _)| c.has[SPEED] > 0) {
                        // What recovery gives back in full can't be lost.
                        let back = c.has[FIXED] + (c.has[VARIABLE] > 0) as i64;
                        let waste = ((*n as f64 * life.practice) as i64).min(*n - 1 - back).max(0);
                        *n -= waste;
                        drill += waste * life.earn as i64;
                    }
                    let earned = earned + drill;
                    one.hit = (being.hit * life.earn as i64) as f64;
                    one.drill = drill as f64;
                    one.xp = earned as f64;
                    hero.xp += earned;
                    loop {
                        let (i, what) = case.wish(&hero.made, &hero.genes);
                        let cost = case.step(&hero.made[i], what);
                        if cost > hero.xp {
                            break;
                        }
                        hero.xp -= cost;
                        hero.made[i].has[what] += 1;
                        hero.made[i].paid[what] += cost;
                        one.steps += 1.0;
                    }
                    one.grew = (one.steps > 0.0) as i64 as f64;
                    // Loot isn't kept; part of what is missing comes back.
                    for (j, c) in hero.made.iter().enumerate() {
                        let left = left[j];
                        hero.now[j] = (left + (life.refill * (c.amount - left) as f64).round() as i64).max(1);
                    }
                }
                out.kinds[kind][is_free as usize].add(&one);
                out.ages[now].add(&one);
            }
        }
    }
    out
}

/// Ways to play against each other, with the same heroes on both sides: every
/// team plays as each of the two ways once, so only the way makes a difference.
#[derive(Deserialize, Clone)]
#[serde(deny_unknown_fields)]
pub struct Styles {
    case: Case,
    steps: usize,
    ways: [String; 2],
    games: usize,
    #[serde(default)]
    times: Times,
}

/// (share won by the first way, share without a winner, ticks)
pub fn styles(s: &Styles) -> (f64, f64, f64) {
    let life = Career { case: s.case.clone(), steps: s.steps, scenes: 0, foes: 0, mix: vec![], size: [0.0; 2], refill: 0.0,
                        earn: 1, uses: 0, gifts: 0, blind: false, away: 10, practice: 0.0, times: s.times.clone() };
    let mut dice = Dice(Rng::new(s.case.seed));
    let (table, ways) = (table(), s.ways.each_ref().map(|w| Policy::Brain(brain(w).unwrap())));
    let (mut won, mut none, mut ticks) = (0.0, 0.0, 0);
    for _ in 0..s.games {
        let heroes: Vec<Vec<Made>> = (0..2 * s.case.team).map(|_| Grown::born(&life, &mut dice).made).collect();
        let seed = dice.below(1 << 30) as u64;
        for swap in 0..2 {
            let mut names = Names::default();
            let (party, source, negative) = (names.id("party"), names.id("source"), names.id("negative"));
            let entities = heroes.iter().enumerate().map(|(who, h)| {
                let side = who / s.case.team;
                let chars = h.iter().enumerate().map(|(i, c)| Char {
                    name: names.id(&format!("{who}.{i}")), kind: c.kind, amount: c.amount, level: c.has.iter().sum(), fixed: c.has[FIXED],
                    variable: c.has[VARIABLE], speed: c.has[SPEED], full: c.amount, per: 10, hurt: 0 }).collect();
                Entity { name: who.to_string(), side: [party, negative][side], setting: 0, policy: ways[(side + swap) % 2].clone(), chars,
                         accepts: vec![], scale: None, on: None }
            }).collect();
            let spec = Spec { names, kinds: KINDS.map(String::from).to_vec(), table: table.clone(), gifts_convert: false, effort: true,
                              times: s.times.clone(), settings: vec![Setting { name: "here".into(), links: vec![], scale: 10 }], entities,
                              goals: vec![], end: None, max_ticks: s.case.max_ticks, party, source, negative };
            let out = Game::new(&spec, seed).run();
            ticks += out.ticks;
            match out.winner.as_deref() {
                Some(w) => won += ((w == "party") == (swap == 0)) as i64 as f64,
                None => { won += 0.5; none += 1.0; }
            }
        }
    }
    let n = 2.0 * s.games as f64;
    (won / n, none / n, ticks as f64 / n / 10.0)
}

/// Two given sides against each other, to hold a formula against the engine.
/// Sides are lists of heroes, heroes lists of (type, Resources, properties).
#[derive(Deserialize, Clone)]
#[serde(deny_unknown_fields)]
pub struct Duel {
    sides: [Vec<Vec<(usize, i64, [i64; 3])>>; 2],
    games: usize,
    #[serde(default)]
    seed: u64,
    #[serde(default = "far")]
    max_ticks: i64,
    /// How everybody fights, see `brain`: "hunter" only knows what it saw,
    /// "hunter:sees_all=1" knows every number.
    #[serde(default = "hunter")]
    players: String,
}

/// (share won by the first side, share without a winner, ticks), on average.
pub fn duel(d: &Duel) -> (f64, f64, f64) {
    let case = Case { common: 0, special: 0, cost: [0.0; 3], open: 1.0, xp: 0, resources: 0, buy: 0.0, groups: String::new(), team: 1, most: 0,
                      heroes: 0, fights: 0, generations: 0, seed: 0, max_ticks: d.max_ticks, players: d.players.clone() };
    let mut arena = Arena { case: &case, table: table(), games: 0, draws: 0, ticks: 0 };
    let sides = d.sides.each_ref().map(|side| side.iter().map(|h| h.iter().map(|&(kind, amount, has)| {
        Made { kind, amount, has, paid: [0; 3], open: 0 }
    }).collect::<Vec<_>>()).collect::<Vec<_>>());
    let [a, b] = sides.each_ref().map(|side| side.iter().collect::<Vec<_>>());
    let won: f64 = (0..d.games).map(|i| {
        let seed = d.seed + i as u64;
        if i % 2 == 0 { arena.play(&a, &b, seed).unwrap_or(0.5) } else { 1.0 - arena.play(&b, &a, seed).unwrap_or(0.5) }
    }).sum();
    let n = d.games as f64;
    (won / n, arena.draws as f64 / n, arena.ticks as f64 / n / 10.0)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn case(xp: i64) -> Case {
        serde_json::from_value(serde_json::json!({"common": 10, "special": 20, "cost": [3, 2, 3], "xp": xp, "resources": 30})).unwrap()
    }

    #[test]
    fn a_step_costs_the_value_its_property_reaches() {
        let c = Made { kind: 0, amount: 0, has: [1, 4, 0], paid: [0; 3], open: 0 };
        assert_eq!([0, 1, 2].map(|w| case(0).step(&c, w)), [20 * 3 * 2, 20 * 2 * 5, 20 * 3]);
        assert_eq!(case(0).step(&Made { kind: 5, ..c }, FIXED), 10 * 3 * 2);
    }

    /// Giving with one characteristic out of another: (left, left, arrived, lost).
    fn give(kind: usize, moved: usize, put: i64, fixed: i64) -> [i64; 4] {
        use crate::engine::{Act, Do, WAIT};
        let mut names = Names::default();
        let ids = ["party", "source", "negative", "arm", "purse", "need"].map(|n| names.id(n));
        let char = |i: usize, kind, amount, speed| Char { name: ids[i], kind, amount, level: 0, fixed, variable: 0, speed, full: amount, per: 10, hurt: 0 };
        let one = |chars| Entity { name: String::new(), side: ids[0], setting: 0, chars, accepts: vec![], scale: None, on: None, policy: Policy::Passive };
        let spec = Spec { names, kinds: KINDS.map(String::from).to_vec(), table: table(), gifts_convert: false, effort: true, times: Times::default(),
                          settings: vec![Setting { name: "here".into(), links: vec![], scale: 10 }],
                          entities: vec![one(vec![char(3, kind, 20, 3), char(4, moved, 10, 0)]), one(vec![char(5, moved, 1, 0)])],
                          goals: vec![], end: None, max_ticks: 100, party: ids[0], source: ids[1], negative: ids[2] };
        let mut g = Game::new(&spec, 1);
        g.once(0, Act { what: Do::Gift, with: ids[3], to: 1, aim: ids[5], put, from: ids[4], ..WAIT });
        [g.who[0].chars[0].amount, g.who[0].chars[1].amount, g.who[1].chars[0].amount, g.who[0].lost]
    }

    #[test]
    fn giving_takes_effort_and_types_count() {
        assert_eq!(give(0, 1, 4, 3), [19, 2, 9, 1]); // physical is strong against economic
        assert_eq!(give(0, 3, 4, 3), [19, 8, 3, 1]); // and weak against psychological
        assert_eq!(give(5, 5, 4, 9), [20, 6, 5, 0]); // common on common; never more back than the effort
        assert_eq!(give(0, 1, 8, 0), [12, 0, 11, 8]); // no more than there is
    }

    #[test]
    fn heroes_never_spend_more_than_they_have() {
        let mut dice = Dice(Rng::new(1));
        for i in 0..500 {
            let case = case(20 + 3 * i);
            let h = case.grow(&dice.recipe(5));
            assert!(h.iter().map(|c| c.open + c.paid.iter().sum::<i64>()).sum::<i64>() <= case.xp);
            assert!(h.is_empty() || h.iter().map(|c| c.amount).sum::<i64>() == 30);
        }
    }
}
