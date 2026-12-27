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
use crate::spec::{brain, Char, Condition, Entity, Goal, Names, Policy, Setting, Spec};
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
    cost: [i64; 3],
    xp: i64,
    resources: i64,
    /// XP one Resource costs on top of the free ones; 0: can't be bought.
    #[serde(default)]
    buy: i64,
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
}
fn one() -> usize { 1 }
fn four() -> usize { 4 }
fn twenty() -> usize { 20 }
fn crowd() -> usize { 160 }
fn far() -> i64 { 1000 }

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
        self.base(c.kind) * self.cost[what] * (c.has[what] + 1)
    }

    fn grow(&self, recipe: &Recipe) -> Vec<Made> {
        let (mut xp, mut free) = (self.xp, self.resources);
        if self.buy > 0 {
            let n = (self.xp as f64 * recipe.buys) as i64 / self.buy;
            xp -= n * self.buy;
            free += n;
        }
        let mut made: Vec<(Made, &Gene)> = vec![];
        for g in &recipe.genes {
            let open = self.base(g.kind);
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
        Recipe { genes: (0..n).map(|_| self.gene()).collect(), buys: 0.8 * self.0.random() }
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
            3 => r.buys = (r.buys + 0.4 * (self.0.random() - 0.5)).clamp(0.0, 0.9),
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
            let brain = || Policy::Brain(brain("hunter").unwrap());
            let goals = if !locks { vec![] } else {
                vec![Goal { name: "open".into(), needs: vec![], any_of: 0,
                            conditions: vec![Condition { who: 1, what: theirs[0].name, least: false, value: 0 }] }]
            };
            let hero = Entity { name: "hero".into(), side: party, setting: 0, chars: mine.clone(), accepts: vec![], scale: None, on: None,
                                policy: if locks { Policy::Brain(crate::spec::brain("hero").unwrap()) } else { brain() } };
            let other = Entity { name: "other".into(), side: negative, setting: 0, chars: theirs, accepts: vec![], scale: None, on: None,
                                 policy: if locks { Policy::Passive } else { brain() } };
            let end = locks.then_some(0);
            let spec = Spec { names: names.clone(), kinds: KINDS.map(String::from).to_vec(), table: self.table.clone(), gifts_convert: false,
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
                entities.push(Entity { name: who.to_string(), side, setting: 0, policy: Policy::Brain(brain("hunter").unwrap()),
                                       chars, accepts: vec![], scale: None, on: None });
            }
        }
        let spec = Spec { names, kinds: KINDS.map(String::from).to_vec(), table: self.table.clone(), gifts_convert: false,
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
        let bought = ((sum(&|c| c.amount) as i64 - case.resources).max(0) * case.buy) as f64;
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
    let case = Case { common: 0, special: 0, cost: [0; 3], xp: 0, resources: w.resources, buy: 0,
                      groups: String::new(), team: w.team, most: w.most, heroes: 0, fights: 0, generations: 0,
                      seed: 0, max_ticks: w.max_ticks };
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
