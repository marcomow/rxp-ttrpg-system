//! 3. Interactions. What does an action do? You take, give, destroy or reveal.
//!
//! Always true: Resources only move or leave the world, and recovery is never
//! more than the effort.
//!
//! Each function is the landing of one action. Nothing comes back (`None`) when
//! the action fails, and then it has cost nothing.
use entities::{Characteristic, Entity};
use types::Table;

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Interaction {
    Take,
    Give,
    Destroy,
    Reveal,
}

/// How many times the base time each interaction lasts.
#[derive(Clone, Debug, PartialEq)]
pub struct Times {
    pub take: i64,
    pub give: i64,
    pub destroy: i64,
    pub reveal: i64,
}
impl Default for Times {
    fn default() -> Self {
        Times { take: 4, give: 1, destroy: 2, reveal: 2 }
    }
}
impl Times {
    pub fn of(&self, what: Interaction) -> i64 {
        match what {
            Interaction::Take => self.take,
            Interaction::Give => self.give,
            Interaction::Destroy => self.destroy,
            Interaction::Reveal => self.reveal,
        }
    }
}

/// Keeps a fifth or a third, times five or three, from falling under a whole number.
const HAIR: f64 = 1e-9;

/// The effect of an effort: times the type, rounded down.
#[inline]
pub fn effect(effort: i64, multiplier: f64) -> i64 {
    (effort as f64 * multiplier + HAIR) as i64
}
/// The least effort with at least this effect.
#[inline]
pub fn effort_for(effect: i64, multiplier: f64) -> i64 {
    (effect as f64 / multiplier - HAIR).ceil() as i64
}

/// What an action did: the effort that was spent, and the effect it had. For a
/// reveal the effect is what the Knowledge module holds against the level; for
/// the others it is how many Resources moved.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Landed {
    pub effort: i64,
    pub effect: i64,
}

/// Nobody can spend more than is there.
fn spend(c: &mut Characteristic, effort: i64) -> Option<i64> {
    let effort = effort.min(c.amount);
    (effort > 0).then(|| {
        c.amount -= effort;
        effort
    })
}

/// Work out of `me`'s characteristic `with` on `it`'s characteristic `on`.
fn remove(t: &Table, me: &mut Entity, with: usize, it: &mut Entity, on: usize, effort: i64) -> Option<Landed> {
    let target = it.list.get_mut(on).filter(|c| c.amount > 0)?;
    let c = &mut me.list[with];
    let effort = spend(c, effort)?;
    let n = target.amount.min(effect(effort, t.multiplier(c.kind, target.kind)));
    target.amount -= n;
    Some(Landed { effort, effect: n })
}

/// Theirs, out of the world.
pub fn destroy(t: &Table, me: &mut Entity, with: usize, it: &mut Entity, on: usize, effort: i64) -> Option<Landed> {
    remove(t, me, with, it, on, effort)
}

/// Theirs, to you.
pub fn take(t: &Table, me: &mut Entity, with: usize, it: &mut Entity, on: usize, effort: i64) -> Option<Landed> {
    let landed = remove(t, me, with, it, on, effort)?;
    me.receive(it.list[on].name, it.list[on].kind, landed.effect);
    Some(landed)
}

/// Yours, to them: `with` makes the effort, `from` is what goes over. It goes
/// into `into` if that is of the same type.
#[allow(clippy::too_many_arguments)]
pub fn give(t: &Table, me: &mut Entity, with: usize, from: usize, it: &mut Entity, into: Option<usize>, effort: i64) -> Option<Landed> {
    if me.list[from].amount <= 0 {
        return None;
    }
    let m = t.multiplier(me.list[with].kind, me.list[from].kind);
    let effort = spend(&mut me.list[with], effort)?;
    let n = me.list[from].amount.min(effect(effort, m));
    hand(me, from, it, into, n);
    Some(Landed { effort, effect: n })
}

fn hand(me: &mut Entity, from: usize, it: &mut Entity, into: Option<usize>, n: i64) {
    let c = &mut me.list[from];
    c.amount -= n;
    let (name, kind) = (c.name, c.kind);
    match into.filter(|&i| it.list.get(i).is_some_and(|x| x.kind == kind)) {
        Some(i) => it.list[i].amount += n,
        None => {
            it.receive(name, kind, n);
        }
    }
}

/// Nothing moves; what comes out is knowledge. Only the one who looks pays.
pub fn reveal(t: &Table, me: &mut Entity, with: usize, it: &Entity, on: usize, effort: i64) -> Option<Landed> {
    let c = &mut me.list[with];
    let m = t.multiplier(c.kind, it.list.get(on)?.kind);
    let effort = spend(c, effort)?;
    Some(Landed { effort, effect: effect(effort, m) })
}

/// Which characteristic moves `n` out of `from` best, and with what effort: the
/// strongest type, then the one with most Resources.
pub fn carrier(t: &Table, e: &Entity, from: usize, n: i64) -> Option<(usize, i64)> {
    let it = &e.list[from];
    let mut best: Option<(f64, i64, usize, i64)> = None;
    for (i, c) in e.list.iter().enumerate().filter(|(_, c)| c.speed > 0) {
        let m = t.multiplier(c.kind, it.kind);
        let effort = effort_for(n, m);
        let left = if i == from { c.amount - n } else { c.amount };
        if it.amount >= n && effort <= left && best.is_none_or(|b| (m, c.amount) > (b.0, b.1)) {
            best = Some((m, c.amount, i, effort));
        }
    }
    best.map(|b| (b.2, b.3))
}

/// What one side of a trade puts in: `with` makes the effort, `from` goes over.
pub struct Offer {
    pub with: usize,
    pub from: usize,
    pub effort: i64,
    /// How much of it is on offer.
    pub much: i64,
}

/// Two gives that land together, one for one. The other side hands over
/// `theirs` with whatever moves it best. Comes back: what each side did, and
/// with which characteristic the other side did it.
pub fn trade(t: &Table, me: &mut Entity, mine: Offer, it: &mut Entity, theirs: usize) -> Option<(Landed, usize, Landed)> {
    let effort = mine.effort.min(me.list[mine.with].amount);
    if effort <= 0 {
        return None;
    }
    let m = t.multiplier(me.list[mine.with].kind, me.list[mine.from].kind);
    let have = me.list[mine.from].amount - if mine.from == mine.with { effort } else { 0 };
    let most = mine.much.min(have).min(effect(effort, m)).min(it.list[theirs].amount);
    // As much as the other side can still carry.
    let (n, (i, back)) = (1..=most).rev().find_map(|n| Some((n, carrier(t, it, theirs, n)?)))?;
    me.list[mine.with].amount -= effort;
    it.list[i].amount -= back;
    hand(me, mine.from, it, None, n);
    hand(it, theirs, me, None, n);
    Some((Landed { effort, effect: n }, i, Landed { effort: back, effect: n }))
}

/// Fixed plus variable recovery, never more than the effort. `die` throws the
/// variable part. Returns what came back; the rest of the effort is gone for good.
pub fn recover(c: &mut Characteristic, effort: i64, die: impl FnOnce(i64) -> i64) -> i64 {
    let thrown = if c.variable > 0 { die(c.variable) } else { 0 };
    let back = (c.fixed + thrown).min(effort);
    c.amount += back;
    back
}

#[cfg(test)]
mod tests {
    use super::*;
    use dice::Dice;

    const CASES: usize = 20_000;

    fn any(dice: &mut Dice) -> Entity {
        let n = dice.between(1, 4);
        Entity::new((0..n).map(|i| Characteristic {
            name: i as usize, kind: dice.between(0, 6) as usize, amount: dice.between(0, 30), fixed: dice.between(0, 6),
            variable: dice.between(0, 6), speed: dice.between(0, 6), per: 10 }).collect())
    }
    fn pick(dice: &mut Dice, e: &Entity) -> usize {
        dice.die(e.list.len() as i64) as usize - 1
    }
    /// How many Resources there are of each type.
    fn sums(all: &[&Entity]) -> [i64; 7] {
        let mut out = [0; 7];
        all.iter().flat_map(|e| &e.list).for_each(|c| out[c.kind] += c.amount);
        out
    }

    #[test]
    fn strong_doubles_and_weak_halves_rounded_down() {
        assert_eq!([effect(7, 2.0), effect(7, 0.5), effect(7, 1.0), effect(1, 0.5)], [14, 3, 7, 0]);
        for rare in 2..12 {
            let m = 1.0 / rare as f64;
            (0..500).for_each(|n| assert_eq!(effect(n, m), n / rare));
        }
    }

    #[test]
    fn effort_for_is_the_least_that_will_do() {
        for m in [0.2, 0.5, 1.0, 2.0, 5.0] {
            for n in 1..200 {
                let e = effort_for(n, m);
                assert!(effect(e, m) >= n && effect(e - 1, m) < n, "{n} at {m}");
            }
        }
    }

    /// Whatever anybody does: only the effort leaves the world, and for
    /// destroying what was destroyed. Types stay what they are.
    #[test]
    fn resources_only_move_or_leave_the_world() {
        let (t, mut dice) = (Table::base(5.0), Dice::new(1));
        let mut done = [0; 5];
        for _ in 0..CASES {
            let (mut a, mut b) = (any(&mut dice), any(&mut dice));
            let before = (a.clone(), b.clone());
            let (with, from, on, effort) = (pick(&mut dice, &a), pick(&mut dice, &a), pick(&mut dice, &b), dice.between(1, 40));
            let mut all = sums(&[&a, &b]);
            let (k, x) = (a.list[with].kind, b.list[on].kind);
            let what = dice.between(0, 4) as usize;
            let landed = match what {
                0 => take(&t, &mut a, with, &mut b, on, effort),
                1 => give(&t, &mut a, with, from, &mut b, Some(on), effort),
                2 => destroy(&t, &mut a, with, &mut b, on, effort),
                3 => reveal(&t, &mut a, with, &b, on, effort),
                _ => trade(&t, &mut a, Offer { with, from, effort, much: dice.between(1, 9) }, &mut b, on).map(|(l, i, back)| {
                    all[before.1.list[i].kind] -= back.effort;
                    l
                }),
            };
            assert!(a.list.iter().chain(&b.list).all(|c| c.amount >= 0));
            let Some(l) = landed else {
                assert_eq!((a, b), before, "a failed action costs nothing");
                continue;
            };
            done[what] += 1;
            assert!(l.effort >= 1 && l.effort <= effort && l.effort <= before.0.list[with].amount);
            all[k] -= l.effort;
            if what == 2 {
                all[x] -= l.effect;
            }
            if what == 3 {
                assert_eq!(b, before.1, "a reveal never touches the target");
            }
            assert_eq!(sums(&[&a, &b]), all);
        }
        assert!(done.iter().all(|&n| n > 1000), "{done:?}");
    }

    #[test]
    fn effect_beyond_what_is_there_is_lost_and_empty_targets_cost_nothing() {
        let t = Table::base(5.0);
        let c = |amount| Characteristic::new(0, 0, amount);
        let (mut a, mut b) = (Entity::new(vec![c(10)]), Entity::new(vec![c(3)]));
        assert_eq!(destroy(&t, &mut a, 0, &mut b, 0, 5), Some(Landed { effort: 5, effect: 3 }));
        assert_eq!(destroy(&t, &mut a, 0, &mut b, 0, 5), None);
        assert_eq!(take(&t, &mut a, 0, &mut b, 0, 5), None);
        assert_eq!(a.total(), 5);
    }

    #[test]
    fn giving_takes_effort_on_top_and_types_count() {
        let t = Table::base(5.0);
        let run = |kind, moved, effort| {
            let mut a = Entity::new(vec![Characteristic::new(0, kind, 20), Characteristic::new(1, moved, 10)]);
            let mut b = Entity::new(vec![Characteristic::new(2, moved, 1)]);
            give(&t, &mut a, 0, 1, &mut b, Some(0), effort);
            [a.list[0].amount, a.list[1].amount, b.list[0].amount]
        };
        assert_eq!(run(0, 1, 4), [16, 2, 9]); // physical is strong against economic
        assert_eq!(run(0, 3, 4), [16, 8, 3]); // and weak against psychological
        assert_eq!(run(0, 1, 8), [12, 0, 11]); // no more than there is
    }

    #[test]
    fn a_trade_is_one_for_one_and_both_pay_their_effort() {
        let t = Table::base(5.0);
        let c = |name, kind, amount| Characteristic { speed: 2, ..Characteristic::new(name, kind, amount) };
        let (mut a, mut b) = (Entity::new(vec![c(0, 0, 20)]), Entity::new(vec![c(1, 1, 20)]));
        let (l, i, back) = trade(&t, &mut a, Offer { with: 0, from: 0, effort: 2, much: 4 }, &mut b, 0).unwrap();
        assert_eq!((l, i, back), (Landed { effort: 2, effect: 4 }, 0, Landed { effort: 2, effect: 4 }));
        assert_eq!([a.list[0].amount, a.list[1].amount, b.list[0].amount, b.list[1].amount], [14, 4, 14, 4]);
    }

    #[test]
    fn recovery_is_never_more_than_the_effort() {
        let mut dice = Dice::new(2);
        for _ in 0..CASES {
            let mut c = any(&mut dice).list.remove(0);
            let (before, effort) = (c.clone(), dice.between(1, 15));
            let back = recover(&mut c, effort, |n| dice.die(n));
            let most = before.fixed + before.variable;
            let least = before.fixed + (before.variable > 0) as i64;
            assert!(back >= least.min(effort) && back <= most.min(effort));
            assert_eq!(c, Characteristic { amount: before.amount + back, ..before });
        }
    }

    #[test]
    fn taking_lasts_four_times_destroying_and_revealing_twice() {
        use Interaction::*;
        assert_eq!([Give, Destroy, Reveal, Take].map(|i| Times::default().of(i)), [1, 2, 2, 4]);
    }
}
