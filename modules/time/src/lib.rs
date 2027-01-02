//! 4. Time. When does it happen? Every action lands on one shared timeline of
//! ticks.
//!
//! Always true: there is one clock for everyone, and an entity has one action
//! in flight at a time.
use entities::{Characteristic, Entity};
use std::cmp::Ordering;

/// Time is counted in micro ticks: ten make a tick, ten ticks a macro tick.
pub const TICK: i64 = 10;
pub const MACRO: i64 = 100;

/// Micro ticks until an effort lands: effort / speed, rounded up, times the
/// interaction.
#[inline]
pub fn wait(c: &Characteristic, effort: i64, times: i64) -> i64 {
    // One step is by far the most common, and dividing is slow.
    let steps = if effort <= c.speed { 1 } else { (effort + c.speed - 1) / c.speed };
    steps * times * c.per
}

/// Initiative: total Resources, then total speed, then a coin. What comes first
/// sorts first.
#[derive(Clone, Copy, PartialEq)]
pub struct Initiative {
    total: i64,
    speed: i64,
    coin: f64,
}
impl Initiative {
    pub fn of(e: &Entity, coin: f64) -> Self {
        Initiative { total: e.total(), speed: e.speed(), coin }
    }
    pub fn order(&self, other: &Self) -> Ordering {
        other.total.cmp(&self.total).then(other.speed.cmp(&self.speed)).then(self.coin.total_cmp(&other.coin))
    }
}

/// An action on its way. `with` is the characteristic that holds its effort; a
/// journey has none.
#[derive(Clone, Copy, Debug)]
pub struct Flight<A> {
    pub what: A,
    pub with: Option<usize>,
    /// What is left of the effort.
    pub effort: i64,
    pub since: i64,
    pub lands: i64,
}

pub struct Timeline<A> {
    pub now: i64,
    flights: Vec<Option<Flight<A>>>,
}

impl<A: Copy> Timeline<A> {
    pub fn new(entities: usize) -> Self {
        Timeline { now: 0, flights: vec![None; entities] }
    }
    pub fn flight(&self, who: usize) -> Option<&Flight<A>> {
        self.flights[who].as_ref()
    }
    /// Declare an action that lands `after` micro ticks from now.
    pub fn declare(&mut self, who: usize, what: A, with: Option<usize>, effort: i64, after: i64) {
        assert!(self.flights[who].is_none(), "one action in flight at a time");
        self.flights[who] = Some(Flight { what, with, effort, since: self.now, lands: self.now + after });
    }
    /// Landed, dropped, or its owner is out. The Resources never left the pool.
    pub fn clear(&mut self, who: usize) {
        self.flights[who] = None;
    }
    /// `n` Resources went out of a characteristic: the effort that is waiting
    /// there goes first.
    pub fn drain(&mut self, who: usize, characteristic: usize, n: i64) {
        if let Some(f) = self.flights[who].as_mut().filter(|f| f.with == Some(characteristic)) {
            f.effort = (f.effort - n).max(0);
        }
    }
    /// When the next action lands.
    pub fn next(&self) -> Option<i64> {
        self.flights.iter().flatten().map(|f| f.lands).min()
    }
    /// Who lands now, in no particular order.
    pub fn landing(&self) -> impl Iterator<Item = usize> + '_ {
        self.flights.iter().enumerate().filter(|(_, f)| f.as_ref().is_some_and(|f| f.lands == self.now)).map(|(i, _)| i)
    }
    /// Zoomed out to steps of `scale`, people decide again at the next whole step.
    pub fn next_decision(&self, scale: i64) -> i64 {
        self.now + scale - self.now % scale
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use dice::Dice;

    fn with(amount: i64, speed: i64, per: i64) -> Characteristic {
        Characteristic { speed, per, ..Characteristic::new(0, 0, amount) }
    }

    #[test]
    fn effort_by_speed_rounded_up_times_the_interaction() {
        assert_eq!(wait(&with(9, 3, TICK), 7, 1), 3 * TICK);
        assert_eq!(wait(&with(9, 3, TICK), 7, 4), 12 * TICK);
        assert_eq!(wait(&with(9, 3, MACRO), 1, 2), 2 * MACRO);
        let mut dice = Dice::new(1);
        for _ in 0..10_000 {
            let (effort, speed, times) = (dice.between(1, 50), dice.between(1, 12), dice.between(1, 4));
            let t = wait(&with(0, speed, 1), effort, times);
            assert!(t % times == 0 && t / times * speed >= effort && (t / times - 1) * speed < effort);
            assert!(wait(&with(0, speed + 1, 1), effort, times) <= t, "more speed is never slower");
        }
    }

    #[test]
    fn initiative_is_resources_then_speed_then_a_coin() {
        let mut dice = Dice::new(2);
        for _ in 0..10_000 {
            let [a, b, c] = std::array::from_fn(|_| (dice.between(1, 4), dice.between(1, 3), dice.between(0, 2)));
            let of = |x: (i64, i64, i64)| Initiative::of(&Entity::new(vec![with(x.0, x.1, TICK)]), x.2 as f64);
            let key = |x: (i64, i64, i64)| (-x.0, -x.1, x.2);
            assert_eq!(of(a).order(&of(b)), key(a).cmp(&key(b)));
            if of(a).order(&of(b)).is_le() && of(b).order(&of(c)).is_le() {
                assert!(of(a).order(&of(c)).is_le());
            }
        }
    }

    #[test]
    fn everything_lands_once_in_the_order_of_one_clock() {
        let mut dice = Dice::new(3);
        for _ in 0..500 {
            let n = dice.between(1, 8) as usize;
            let mut t = Timeline::new(n);
            let (mut declared, mut landed) = (0, 0);
            for _ in 0..50 {
                for who in 0..n {
                    if t.flight(who).is_none() && dice.random() < 0.5 {
                        t.declare(who, declared, Some(0), 1, dice.between(1, 9));
                        declared += 1;
                    }
                }
                let Some(next) = t.next() else { continue };
                assert!(next > t.now, "nothing lands in the past");
                t.now = next;
                let due: Vec<usize> = t.landing().collect();
                assert!(!due.is_empty());
                landed += due.len();
                due.into_iter().for_each(|who| t.clear(who));
            }
            assert_eq!(declared, landed + (0..n).filter(|&i| t.flight(i).is_some()).count());
        }
    }

    #[test]
    #[should_panic(expected = "one action in flight")]
    fn nothing_runs_in_parallel_inside_an_entity() {
        let mut t = Timeline::new(1);
        t.declare(0, (), Some(0), 1, 5);
        t.declare(0, (), Some(1), 1, 5);
    }

    #[test]
    fn a_hit_drains_the_waiting_effort_and_only_there() {
        // The longsword: 6 on its way, hit for 4, lands for 2; then drained to nothing.
        let mut t = Timeline::new(1);
        t.declare(0, (), Some(1), 6, 120);
        t.drain(0, 0, 4);
        assert_eq!(t.flight(0).unwrap().effort, 6);
        t.drain(0, 1, 4);
        assert_eq!(t.flight(0).unwrap().effort, 2);
        t.drain(0, 1, 4);
        assert_eq!((t.flight(0).unwrap().effort, t.flight(0).unwrap().lands), (0, 120));
    }

    #[test]
    fn zoomed_out_decisions_come_at_whole_steps() {
        let mut t = Timeline::<()>::new(0);
        for now in 0..300 {
            t.now = now;
            for scale in [1, TICK, MACRO] {
                let next = t.next_decision(scale);
                assert!(next > now && next <= now + scale && next % scale == 0);
            }
        }
    }
}
