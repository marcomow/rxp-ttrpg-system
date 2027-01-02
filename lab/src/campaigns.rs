//! From character creation to the end of the last campaign: heroes are made out
//! of a pool of XP, play one drawn campaign after the other, and grow in between
//! from what they lost. Dead heroes stay dead.
use crate::hero::{Case, Hero, below, table};
use campaign::{Desk, Role, draw, strength};
use dice::Dice;
use entities::{Entity, Kind};
use game::{Cast, End, Game, NEGATIVE, PARTY, SOURCE, Story};
use interactions::Times;
use players::{Brain, Policy, Scripts};
use serde::{Deserialize, Serialize};

#[derive(Deserialize, Clone)]
#[serde(deny_unknown_fields)]
pub struct Campaigns {
    case: Case,
    /// The pool every hero is made from.
    xp: i64,
    /// XP for every Resource lost.
    earn: i64,
    difficulty: i64,
    /// How many campaigns a party plays in a row, as long as somebody is alive.
    row: usize,
    parties: usize,
}

/// One campaign in the row, summed over all parties that got to it.
#[derive(Serialize, Default, Clone, Debug, PartialEq)]
pub struct Played {
    pub parties: i64,
    pub won: i64,
    pub out_of_time: i64,
    pub heroes: i64,
    pub died: i64,
    pub lost: i64,
    pub steps: i64,
    pub ticks: i64,
}

/// The story as it was drawn, ready to play.
pub fn stage(party: &[&Hero], difficulty: i64, limit: i64, players: &str, seed: u64) -> (Story, Vec<Policy>) {
    let now: Vec<Entity> = party.iter().map(|h| h.sheet.clone()).collect();
    let theme: Vec<Kind> = now.iter().flat_map(|e| &e.list).map(|c| c.kind).collect();
    let draft = draw(&now, &Desk { threat: strength(difficulty), ..Desk::default() }, &theme, seed);
    let (mut cast, mut policies) = (vec![], vec![]);
    for (i, p) in draft.cast.iter().enumerate() {
        let (side, policy) = match p.role {
            Role::Hero => (PARTY, Policy::Brain(Brain::parse(players).unwrap())),
            Role::Negative => (NEGATIVE, Policy::Brain(Brain::hunter())),
            Role::Neutral => (3 + i, Policy::Brain(Brain::neutral())),
            Role::Positive => (SOURCE, Policy::Source(None)),
            Role::Thanks(target) => (SOURCE, Policy::Source(Some(target))),
        };
        let mut entity = p.entity.clone();
        entity.list.iter_mut().enumerate().for_each(|(j, c)| c.name = 100 * i + j);
        let full = entity.list.iter().map(|c| c.amount).collect();
        if p.role == Role::Hero {
            entity.list.iter_mut().zip(&party[i].now).for_each(|(c, &n)| c.amount = n);
        }
        cast.push(Cast { side, setting: p.setting, entity, full, acts: true, sells: vec![] });
        policies.push(policy);
    }
    (Story { table: table(), times: Times::default(), settings: draft.settings, cast, targets: draft.targets, end: Some(draft.end), limit }, policies)
}

pub fn campaigns(q: &Campaigns) -> Vec<Played> {
    let (case, prices) = (&q.case, q.case.prices(q.earn));
    let mut dice = Dice::new(case.seed);
    let mut out = vec![Played::default(); q.row];
    for _ in 0..q.parties {
        let mut party: Vec<Hero> = (0..case.team).map(|_| Hero::made(case, &prices, q.xp, &mut dice)).collect();
        for played in &mut out {
            let (story, policies) = stage(&party.iter().collect::<Vec<_>>(), q.difficulty, case.max_ticks, &case.players, below(&mut dice, 1 << 30) as u64);
            let mut g = Game::new(&story, below(&mut dice, 1 << 30) as u64);
            let end = g.run(&mut Scripts::new(&policies));
            played.parties += 1;
            played.won += (end == End::Goal) as i64;
            played.out_of_time += matches!(end, End::Time | End::Stalemate) as i64;
            played.heroes += party.len() as i64;
            played.ticks += g.time.now / time::TICK;
            for (h, b) in party.iter_mut().zip(&g.who) {
                h.dead = b.out;
                if !b.out {
                    played.lost += b.lost;
                    h.xp += prices.xp(b.lost);
                    played.steps += h.learn(&prices);
                    // Rested before the next one; loot isn't kept.
                    h.now = h.sheet.list.iter().map(|c| c.amount).collect();
                }
            }
            played.died += party.iter().filter(|h| h.dead).count() as i64;
            party.retain(|h| !h.dead);
            if party.is_empty() {
                break;
            }
        }
    }
    out
}
