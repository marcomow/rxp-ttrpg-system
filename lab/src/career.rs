//! Whole lives: heroes are made, go through scene after scene of every kind, and
//! grow from what they lose. Whoever is out is dead for good; the rest of the
//! party goes on without them.
use crate::hero::{Case, Hero, below, table};
use campaign::{Condition, Target};
use dice::Dice;
use entities::{Characteristic, Entity};
use game::{Cast, Game, NEGATIVE, PARTY, SOURCE, Story};
use interactions::Times;
use players::{Brain, Policy, Scripts};
use serde::{Deserialize, Serialize};
use world::Setting;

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
    /// XP for every Resource lost.
    #[serde(default = "one")]
    earn: i64,
    /// Share of what is left after a scene that heroes waste on purpose, in
    /// safety, only to learn from it.
    #[serde(default)]
    practice: f64,
}
fn one() -> i64 { 1 }

/// Sums over heroes and scenes.
#[derive(Serialize, Default, Clone)]
pub struct Tally {
    pub n: f64,
    pub xp: f64,
    pub steps: f64,
    /// At least one step.
    pub grew: f64,
    /// Fight won, obstacle gone, need met.
    pub done: f64,
    pub died: f64,
    /// Heroes whose recovery covers a full action.
    pub free: f64,
    pub main: [f64; 3],
    /// The part of `xp` from what others destroyed, and from practising.
    pub hit: f64,
    pub drill: f64,
    pub ticks: f64,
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
    /// By kind of scene, first for heroes who pay for acting, then for those who
    /// act for free.
    pub kinds: Vec<[Tally; 2]>,
    /// By scene, for whoever is still alive.
    pub ages: Vec<Tally>,
}

/// Does recovery cover a full action, on average, but for a twentieth?
fn free(c: &Characteristic) -> bool {
    let (f, v, s) = (c.fixed, c.variable, c.speed);
    let back = if v == 0 { s.min(f) as f64 } else { (1..=v).map(|k| s.min(f + k)).sum::<i64>() as f64 / v as f64 };
    s > 0 && back > 0.95 * s as f64
}

/// What the party is there for, by the first part of the kind of scene.
const DESTROY: usize = 0;
const GIVE: usize = 2;
const REVEAL: usize = 3;

/// One scene: the story, who plays it, and the people in the party.
fn scene(life: &Career, party: &[usize], all: &[Hero], does: usize, they: usize, own: &Policy, dice: &mut Dice) -> (Story, Vec<Policy>) {
    let ours: i64 = party.iter().map(|&i| all[i].full()).sum();
    let size = ours as f64 * (life.size[0] + dice.random() * (life.size[1] - life.size[0]));
    // Of a few others, the one who has grown about as much as the party.
    let level = party.iter().map(|&i| all[i].steps()).sum::<i64>() as f64 / party.len() as f64;
    let foes: Vec<&Hero> = (0..life.foes).map(|_| {
        let near = (0..6).map(|_| below(dice, all.len())).min_by(|&a, &b| {
            let off = |i: usize| (all[i].steps() as f64 - level).abs();
            off(a).total_cmp(&off(b))
        });
        &all[near.unwrap()]
    }).collect();
    let share = size / foes.iter().map(|h| h.full()).sum::<i64>() as f64;

    let mut cast: Vec<Cast> = party.iter().enumerate().map(|(k, &i)| {
        let full = all[i].sheet.list.iter().map(|c| c.amount).collect();
        all[i].cast(PARTY, &all[i].now, full, 100 * k)
    }).collect();
    let mut policies = vec![own.clone(); cast.len()];
    let mut conditions = vec![];
    for (f, h) in foes.iter().enumerate() {
        let amounts: Vec<i64> = h.sheet.list.iter().map(|c| ((c.amount as f64 * share).round() as i64).max(1)).collect();
        // Wearing down, taking and finding out are about them, unless they hit back.
        if (does < GIVE || does == REVEAL) && they > 0 {
            conditions.extend((0..amounts.len()).map(|what| Condition { who: cast.len(), what, least: false, value: 0 }));
        }
        let policy = match they {
            0 => Policy::Brain(Brain { follows: false, ..Brain::hunter() }),
            1 => Policy::Thing,
            _ => Policy::Source(None),
        };
        let side = if they == 2 { SOURCE } else { NEGATIVE };
        cast.push(Cast { acts: policy.acts(), ..h.cast(side, &amounts, amounts.clone(), 100 * (party.len() + f)) });
        policies.push(policy);
    }
    if does == GIVE {
        // Somebody needs what one of the party has, up to as much as the others are worth.
        let giver = &all[party[below(dice, party.len())]].sheet.list;
        let value = 1 + (size * dice.random()).round().max(1.0) as i64;
        conditions.push(Condition { who: cast.len(), what: 0, least: true, value });
        let need = Characteristic::new(100 * cast.len(), giver[below(dice, giver.len())].kind, 1);
        cast.push(Cast { side: SOURCE, setting: 0, entity: Entity::new(vec![need]), full: vec![value], acts: false, sells: vec![] });
        policies.push(Policy::Thing);
    }
    let targets = if conditions.is_empty() { vec![] } else { vec![Target { name: "done".into(), needs: vec![], any_of: 0, conditions }] };
    // There is a way out, for whoever sees that a fight is lost, but not back in.
    let settings = [("here", vec![(1, 10)]), ("away", vec![])].map(|(n, links)| Setting { name: n.into(), links, scale: 10 }).to_vec();
    let end = (!targets.is_empty()).then_some(0);
    (Story { table: table(), times: Times::default(), settings, cast, targets, end, limit: life.case.max_ticks }, policies)
}

pub fn career(life: &Career) -> Lives {
    let (case, prices) = (&life.case, life.case.prices(life.earn));
    let mut dice = Dice::new(case.seed);
    let n = case.heroes / case.team * case.team;
    let mut heroes: Vec<Hero> = (0..n).map(|_| Hero::born(case, &prices, life.steps, &mut dice)).collect();
    let mut out = Lives { kinds: vec![Default::default(); life.mix.len()], ages: vec![Tally::default(); life.scenes] };
    // What the party is willing to do, by what it is there for.
    let own = [0, 1, 2, 3, 4].map(|does| Policy::Brain(Brain {
        destroys: does == DESTROY || does == GIVE, takes: does == 1 || does == GIVE, ..Brain::parse(&case.players).unwrap() }));
    for now in 0..life.scenes {
        let before = heroes.clone();
        for first in (0..n).step_by(case.team) {
            let party: Vec<usize> = (first..first + case.team).filter(|&i| !before[i].dead).collect();
            if party.is_empty() {
                continue;
            }
            let mut roll = dice.random() * life.mix.iter().sum::<f64>();
            let kind = (0..life.mix.len() - 1).find(|&k| { roll -= life.mix[k]; roll < 0.0 }).unwrap_or(life.mix.len() - 1);
            let (does, they) = (kind / 3, kind % 3);
            let (story, policies) = scene(life, &party, &before, does, they, &own[does], &mut dice);
            let mut game = Game::new(&story, below(&mut dice, 1 << 30) as u64);
            let end = game.run(&mut Scripts::new(&policies));
            // Nothing to win where the party only looks or stands by.
            let done = game.winner(end) == Some(PARTY) || does > GIVE;
            for (k, &i) in party.iter().enumerate() {
                let hero = &mut heroes[i];
                let (main, being) = (hero.main(), &game.who[k]);
                let free = free(main);
                let mut one = Tally { n: 1.0, done: done as i64 as f64, free: free as i64 as f64, ticks: game.time.now as f64 / 10.0,
                                      main: [main.fixed, main.variable, main.speed].map(|x| x as f64), ..Default::default() };
                if being.out {
                    one.died = 1.0;
                    hero.dead = true;
                } else {
                    // Loot isn't kept.
                    let mut left: Vec<i64> = hero.sheet.list.iter().zip(&being.entity.list).map(|(c, b)| b.amount.min(c.amount)).collect();
                    let mut wasted = 0;
                    for (c, n) in hero.sheet.list.iter().zip(&mut left).filter(|(c, _)| c.speed > 0) {
                        // What recovery gives back in full can't be lost.
                        let back = c.fixed + (c.variable > 0) as i64;
                        let waste = ((*n as f64 * life.practice) as i64).min(*n - 1 - back).max(0);
                        *n -= waste;
                        wasted += waste;
                    }
                    let earned = prices.xp(being.lost + wasted);
                    one.hit = prices.xp(being.hit) as f64;
                    one.drill = prices.xp(wasted) as f64;
                    one.xp = earned as f64;
                    hero.xp += earned;
                    one.steps = hero.learn(&prices) as f64;
                    one.grew = (one.steps > 0.0) as i64 as f64;
                    // Part of what is missing comes back.
                    for (now, (c, left)) in hero.now.iter_mut().zip(hero.sheet.list.iter().zip(left)) {
                        *now = (left + (life.refill * (c.amount - left) as f64).round() as i64).max(1);
                    }
                }
                out.kinds[kind][free as usize].add(&one);
                out.ages[now].add(&one);
            }
        }
    }
    out
}
