//! 6. Growth. What do losses teach? They become XP, and XP buys characteristics,
//! for a new character as well as an old one.
//!
//! Always true: XP comes only from Resources that leave the world. It flows one
//! way: Resources to XP, XP to characteristics, never back.
use entities::{Characteristic, Entity, Kind, Name};

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Property {
    Fixed,
    Variable,
    Speed,
}
pub const PROPERTIES: [Property; 3] = [Property::Fixed, Property::Variable, Property::Speed];

pub fn value(c: &Characteristic, what: Property) -> i64 {
    match what {
        Property::Fixed => c.fixed,
        Property::Variable => c.variable,
        Property::Speed => c.speed,
    }
}
fn raise(c: &mut Characteristic, what: Property) {
    *match what {
        Property::Fixed => &mut c.fixed,
        Property::Variable => &mut c.variable,
        Property::Speed => &mut c.speed,
    } += 1;
}

/// The prices. What is still open is a parameter here, not a rule.
#[derive(Clone, Debug)]
pub struct Prices {
    /// The base price of each type. In the rules 10 for all of them; whether
    /// some should cost more is open.
    pub base: Vec<i64>,
    /// Coefficients of fixed recovery, variable recovery and speed. In the rules
    /// 3 and 1; speed is open.
    pub cost: [f64; 3],
    /// XP for a new characteristic.
    pub open: i64,
    /// XP for one lost Resource. In the rules 1; whether it should be more is open.
    pub earn: i64,
}

impl Prices {
    /// The next step: base x coefficient x the value the property reaches.
    pub fn step(&self, c: &Characteristic, what: Property) -> i64 {
        ((self.base[c.kind] * (value(c, what) + 1)) as f64 * self.cost[what as usize]).round() as i64
    }
    /// What losses teach: effort that wasn't recovered and what others destroyed.
    pub fn xp(&self, lost: i64) -> i64 {
        lost * self.earn
    }
}

/// One step better, if the XP is there. What it cost, or nothing.
pub fn improve(c: &mut Characteristic, what: Property, xp: &mut i64, prices: &Prices) -> Option<i64> {
    let cost = prices.step(c, what);
    (cost <= *xp).then(|| {
        *xp -= cost;
        raise(c, what);
        cost
    })
}

/// A new characteristic with everything at 0, Resources included.
pub fn open(e: &mut Entity, name: Name, kind: Kind, xp: &mut i64, prices: &Prices) -> Option<usize> {
    (prices.open <= *xp).then(|| {
        *xp -= prices.open;
        e.list.push(Characteristic::new(name, kind, 0));
        e.list.len() - 1
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use dice::Dice;

    fn prices() -> Prices {
        Prices { base: vec![10; 7], cost: [3.0, 1.0, 2.0], open: 10, earn: 1 }
    }

    #[test]
    fn a_step_costs_ten_by_its_coefficient_by_the_value_it_reaches() {
        let c = Characteristic { fixed: 1, variable: 1, speed: 4, ..Characteristic::new(0, 0, 9) };
        assert_eq!(PROPERTIES.map(|p| prices().step(&c, p)), [60, 20, 100]);
        let more = Characteristic { amount: 99, ..c.clone() };
        assert_eq!(prices().step(&more, Property::Fixed), 60, "Resources don't change the price");
    }

    /// Any way of spending: every XP is accounted for, and no Resource appears.
    #[test]
    fn xp_becomes_characteristics_and_never_resources() {
        let mut dice = Dice::new(1);
        for _ in 0..2000 {
            let (p, start) = (prices(), dice.between(0, 600));
            let (mut xp, mut e, mut paid) = (start, Entity::default(), 0);
            for _ in 0..40 {
                let (levels, left) = (e.list.iter().map(|c| c.level()).sum::<i64>(), xp);
                if e.list.is_empty() || dice.die(6) == 1 {
                    let opened = open(&mut e, 0, dice.between(0, 6) as usize, &mut xp, &p);
                    assert_eq!(opened.is_some(), left >= p.open);
                    paid += opened.map_or(0, |_| p.open);
                } else {
                    let i = dice.die(e.list.len() as i64) as usize - 1;
                    let what = PROPERTIES[dice.die(3) as usize - 1];
                    let cost = p.step(&e.list[i], what);
                    let got = improve(&mut e.list[i], what, &mut xp, &p);
                    assert_eq!(got, (left >= cost).then_some(cost));
                    assert_eq!(e.list.iter().map(|c| c.level()).sum::<i64>(), levels + got.is_some() as i64);
                    paid += got.unwrap_or(0);
                }
                assert!(xp >= 0 && xp + paid == start);
                assert_eq!(e.total(), 0);
            }
        }
    }

    #[test]
    fn one_lost_resource_is_one_xp() {
        assert_eq!([0, 1, 17].map(|n| prices().xp(n)), [0, 1, 17]);
    }
}
