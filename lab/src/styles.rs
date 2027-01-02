//! Ways to play against each other, with the same heroes on both sides: every
//! team plays each of the two ways once, so only the way makes a difference.
use crate::hero::{Case, Hero, below, table};
use dice::Dice;
use game::{Game, NEGATIVE, PARTY, Story};
use interactions::Times;
use players::{Brain, Policy, Scripts};
use serde::Deserialize;
use world::Setting;

#[derive(Deserialize, Clone)]
#[serde(deny_unknown_fields)]
pub struct Styles {
    case: Case,
    /// Steps each hero has behind them.
    steps: usize,
    ways: [String; 2],
    games: usize,
}

/// Share won by the first way, share without a winner, ticks.
pub fn styles(s: &Styles) -> (f64, f64, f64) {
    let mut dice = Dice::new(s.case.seed);
    let (prices, team) = (s.case.prices(1), s.case.team);
    let ways = s.ways.each_ref().map(|w| Policy::Brain(Brain::parse(w).unwrap()));
    let policies = [0, 1].map(|swap| (0..2 * team).map(|who| ways[(who / team + swap) % 2].clone()).collect::<Vec<_>>());
    let (mut won, mut none, mut ticks) = (0.0, 0.0, 0);
    let mut story = Story { table: table(), times: Times::default(), cast: vec![], targets: vec![], end: None, limit: s.case.max_ticks,
                            settings: vec![Setting { name: "here".into(), links: vec![], scale: 10 }] };
    for _ in 0..s.games {
        story.cast = (0..2 * team).map(|who| {
            let h = Hero::born(&s.case, &prices, s.steps, &mut dice);
            h.cast([PARTY, NEGATIVE][who / team], &h.now, h.now.clone(), 100 * who)
        }).collect();
        let seed = below(&mut dice, 1 << 30) as u64;
        for (swap, policies) in policies.iter().enumerate() {
            let mut g = Game::new(&story, seed);
            let end = g.run(&mut Scripts::new(policies));
            ticks += g.time.now;
            match g.winner(end) {
                Some(w) => won += ((w == PARTY) == (swap == 0)) as i64 as f64,
                None => (won, none) = (won + 0.5, none + 1.0),
            }
        }
    }
    let n = 2.0 * s.games as f64;
    (won / n, none / n, ticks as f64 / n / 10.0)
}
