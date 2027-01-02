//! 1. Entities. What is there? Everything in the game is a list of characteristics.
//!
//! Always true: every entity is built the same way, whether it is a character,
//! an item or a trap.

/// Types are numbered; the Types module says what they do.
pub type Kind = usize;
/// Names are numbered too, in the order a scenario mentions them.
pub type Name = usize;

#[derive(Clone, Debug, PartialEq)]
pub struct Characteristic {
    pub name: Name,
    pub kind: Kind,
    /// Resources it holds right now. There is no ceiling.
    pub amount: i64,
    pub fixed: i64,
    pub variable: i64,
    /// Resources it can put into play per unit of time...
    pub speed: i64,
    /// ...and that unit, in micro ticks.
    pub per: i64,
}

impl Characteristic {
    /// A new one: just Resources, everything else at 0.
    pub fn new(name: Name, kind: Kind, amount: i64) -> Self {
        Characteristic { name, kind, amount, fixed: 0, variable: 0, speed: 0, per: 10 }
    }
    /// Counts the steps taken in recovery and speed. Resources don't count.
    pub fn level(&self) -> i64 {
        self.fixed + self.variable + self.speed
    }
    /// Without speed or Resources it can't act.
    pub fn can_act(&self) -> bool {
        self.amount > 0 && self.speed > 0
    }
}

#[derive(Clone, Debug, Default, PartialEq)]
pub struct Entity {
    pub list: Vec<Characteristic>,
}

impl Entity {
    pub fn new(list: Vec<Characteristic>) -> Self {
        Entity { list }
    }
    /// Its health is the sum of all its Resources.
    pub fn total(&self) -> i64 {
        self.list.iter().map(|c| c.amount).sum()
    }
    pub fn speed(&self) -> i64 {
        self.list.iter().map(|c| c.speed).sum()
    }
    /// Every characteristic at zero: done for good.
    pub fn is_out(&self) -> bool {
        self.total() <= 0
    }
    /// Resources arrive in the characteristic of that type (the one with the same
    /// name, if there are several), or open a new one. Returns which.
    pub fn receive(&mut self, name: Name, kind: Kind, n: i64) -> usize {
        let same = |c: &Characteristic| c.kind == kind;
        let found = self.list.iter().position(|c| c.name == name && same(c)).or_else(|| self.list.iter().position(same));
        let i = found.unwrap_or_else(|| {
            self.list.push(Characteristic::new(name, kind, 0));
            self.list.len() - 1
        });
        self.list[i].amount += n;
        i
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use dice::Dice;

    fn any(dice: &mut Dice) -> Entity {
        let n = dice.between(1, 6);
        Entity::new((0..n).map(|i| Characteristic {
            name: i as usize, kind: dice.between(0, 6) as usize, amount: dice.between(0, 30), fixed: dice.between(0, 9),
            variable: dice.between(0, 9), speed: dice.between(0, 9), per: 10 }).collect())
    }

    #[test]
    fn out_means_every_characteristic_is_at_zero() {
        let mut dice = Dice::new(1);
        for _ in 0..5000 {
            let mut e = any(&mut dice);
            assert_eq!(e.is_out(), e.list.iter().all(|c| c.amount == 0));
            e.list.iter_mut().for_each(|c| c.amount = 0);
            assert!(e.is_out(), "whatever its recovery");
        }
    }

    #[test]
    fn level_counts_recovery_and_speed_but_not_resources() {
        let mut dice = Dice::new(2);
        for _ in 0..5000 {
            let mut c = any(&mut dice).list.remove(0);
            let level = c.level();
            c.amount += dice.between(1, 50);
            assert_eq!(c.level(), level);
            c.speed += 1;
            assert_eq!(c.level(), level + 1);
        }
    }

    #[test]
    fn what_arrives_keeps_its_type_and_nothing_else_changes() {
        let mut dice = Dice::new(3);
        for _ in 0..5000 {
            let (old, n) = (any(&mut dice), dice.between(0, 20));
            let (name, kind) = (dice.between(0, 8) as usize, dice.between(0, 8) as usize);
            let mut e = old.clone();
            let i = e.receive(name, kind, n);
            assert_eq!(e.total(), old.total() + n);
            assert_eq!(e.list[i].kind, kind);
            let opened = old.list.iter().all(|c| c.kind != kind);
            assert_eq!(e.list.len(), old.list.len() + opened as usize);
            if opened {
                assert_eq!(e.list[i], Characteristic::new(name, kind, n), "everything else at 0");
            }
            e.list.truncate(old.list.len());
            if !opened {
                e.list[i].amount -= n;
            }
            assert_eq!(e, old);
        }
    }
}
