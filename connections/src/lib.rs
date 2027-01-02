//! Small stages to try the modules on together. What is tried is in SPEC.md.
use dice::Dice;
use entities::{Characteristic, Entity};
use game::{Act, Cast, Deed, Game, Players, Story, WAIT};
use interactions::Times;
use types::Table;
use world::Setting;

/// A characteristic: type, Resources, fixed recovery, variable recovery, speed.
pub fn c(kind: usize, amount: i64, fixed: i64, variable: i64, speed: i64) -> Characteristic {
    Characteristic { fixed, variable, speed, ..Characteristic::new(kind, kind, amount) }
}

/// Everybody in the same place, each on a side of its own.
pub fn stage(people: Vec<Vec<Characteristic>>) -> Story {
    let cast = people.into_iter().enumerate().map(|(i, list)| Cast {
        side: i, setting: 0, full: list.iter().map(|c| c.amount).collect(), sells: (0..list.len()).collect(), entity: Entity::new(list), acts: true }).collect();
    let settings = vec![Setting { name: "here".into(), links: vec![(1, 30)], scale: 1 }, Setting { name: "there".into(), links: vec![(0, 30)], scale: 1 }];
    Story { table: Table::base(5.0), times: Times::default(), settings, cast, targets: vec![], end: None, limit: 100_000 }
}

/// An action with the first characteristic on their first.
pub fn act(what: Deed, effort: i64, to: usize) -> Act {
    Act { what, effort, to, on: Some(0), much: 1, ..WAIT }
}
pub fn travel(to: usize) -> Act {
    Act { what: Deed::Travel, to, ..WAIT }
}

pub fn open<'a>(story: &'a Story) -> Game<'a> {
    Game::new(story, 1)
}
/// The same, and everybody knows everything.
pub fn known<'a>(story: &'a Story) -> Game<'a> {
    let mut g = Game::new(story, 1);
    let n = g.who.len();
    (0..n * n).filter(|i| i / n != i % n).for_each(|i| g.knows.show(i / n, i % n, &story.cast[i % n].entity));
    g
}
/// Goes on to the next landing. Returns the tick.
pub fn next(g: &mut Game) -> i64 {
    g.time.now = g.time.next().expect("nothing is on its way");
    g.tick();
    g.time.now
}
pub fn amount(g: &Game, who: usize, c: usize) -> i64 {
    g.who[who].entity.list[c].amount
}
pub fn total(g: &Game) -> i64 {
    g.who.iter().map(|b| b.total()).sum()
}

/// Does anything at all that is allowed, without any sense.
pub struct Anything(pub Dice);
impl Players for Anything {
    fn decide(&mut self, g: &mut Game, who: usize) -> Act {
        let d = &mut self.0;
        let pick = |d: &mut Dice, n: usize| d.die(n as i64) as usize - 1;
        let here: Vec<usize> = g.here(who).collect();
        let ways = g.world.links(g.world.place(who));
        if d.die(10) == 1 && !ways.is_empty() {
            return travel(ways[pick(d, ways.len())].0);
        }
        let mine = &g.who[who].entity.list;
        let can: Vec<usize> = (0..mine.len()).filter(|&i| mine[i].can_act()).collect();
        if here.is_empty() || can.is_empty() {
            return WAIT;
        }
        let (with, to, from) = (can[pick(d, can.len())], here[pick(d, here.len())], pick(d, mine.len()));
        let on = pick(d, g.story.cast[to].entity.list.len());
        let what = [Deed::Destroy, Deed::Take, Deed::Reveal, Deed::Give, Deed::Trade][pick(d, 5)];
        let much = d.between(1, 6);
        if what == Deed::Trade && (mine[from].amount < 1 || interactions::carrier(&g.story.table, &g.who[to].entity, on, much).is_none()) {
            return WAIT;
        }
        Act { what, with, effort: d.between(1, mine[with].amount), to, on: Some(on), from, much }
    }
}

/// Anybody: up to four characteristics of any type.
pub fn anybody(d: &mut Dice) -> Vec<Characteristic> {
    (0..d.between(1, 4)).map(|i| Characteristic { name: i as usize, ..c(d.between(0, 6) as usize, d.between(1, 40), d.between(0, 6), d.between(0, 6), d.between(1, 8)) }).collect()
}
