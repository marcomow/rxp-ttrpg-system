//! When something is achieved: the threshold lives in the entities' Resources,
//! not in a separate clock.

#[derive(Clone, Debug, PartialEq)]
pub struct Condition {
    pub who: usize,
    /// Which of its characteristics.
    pub what: usize,
    /// At least this much (giving), or at most (taking and destroying).
    pub least: bool,
    pub value: i64,
}

/// Met when all its conditions are true at once. It opens once any `any_of` of
/// the targets it needs are met.
#[derive(Clone, Debug, PartialEq)]
pub struct Target {
    pub name: String,
    pub conditions: Vec<Condition>,
    pub needs: Vec<usize>,
    pub any_of: usize,
}

/// Which targets were met, and when. What is met stays met.
#[derive(Clone, Debug)]
pub struct Progress<'a> {
    targets: &'a [Target],
    met: Vec<Option<i64>>,
}

impl Condition {
    pub fn holds(&self, amount: impl Fn(usize, usize) -> i64) -> bool {
        let n = amount(self.who, self.what);
        if self.least { n >= self.value } else { n <= self.value }
    }
}

impl<'a> Progress<'a> {
    pub fn new(targets: &'a [Target]) -> Self {
        Progress { targets, met: vec![None; targets.len()] }
    }
    pub fn met(&self, target: usize) -> Option<i64> {
        self.met[target]
    }
    pub fn is_open(&self, target: usize) -> bool {
        let t = &self.targets[target];
        self.met[target].is_none() && t.needs.iter().filter(|&&n| self.met[n].is_some()).count() >= t.any_of
    }
    /// The targets there is something to do about.
    pub fn open(&self) -> impl Iterator<Item = usize> + '_ {
        (0..self.met.len()).filter(|&t| self.is_open(t))
    }
    /// Notes what has been reached. One target can unlock the next on the spot.
    pub fn update(&mut self, now: i64, amount: impl Fn(usize, usize) -> i64) {
        loop {
            let mut more = false;
            for t in self.open().collect::<Vec<_>>() {
                if self.targets[t].conditions.iter().all(|c| c.holds(&amount)) {
                    self.met[t] = Some(now);
                    more = true;
                }
            }
            if !more {
                return;
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use dice::Dice;

    fn target(conditions: Vec<Condition>, needs: Vec<usize>, any_of: usize) -> Target {
        Target { name: String::new(), conditions, needs, any_of }
    }

    #[test]
    fn targets_point_down_or_up() {
        let c = |least| Condition { who: 0, what: 0, least, value: 5 };
        assert_eq!([4, 5, 6].map(|n| (c(false).holds(|_, _| n), c(true).holds(|_, _| n))), [(true, false), (true, true), (false, true)]);
    }

    #[test]
    fn any_two_of_three_open_the_end() {
        for which in 0..8 {
            let one = |i| target(vec![Condition { who: i, what: 0, least: false, value: 0 }], vec![], 0);
            let all = [one(0), one(1), one(2), target(vec![Condition { who: 3, what: 0, least: false, value: 0 }], vec![0, 1, 2], 2)];
            let mut p = Progress::new(&all);
            p.update(1, |who, _| if who < 3 { 1 - (which >> who & 1) } else { 9 });
            assert_eq!(p.is_open(3), (which as u32).count_ones() >= 2);
        }
    }

    #[test]
    fn what_is_met_stays_met_and_nothing_is_met_before_it_opens() {
        let mut dice = Dice::new(1);
        for _ in 0..1000 {
            let n = dice.between(1, 6) as usize;
            let all: Vec<Target> = (0..n).map(|i| {
                let needs: Vec<usize> = (0..i).filter(|_| dice.random() < 0.5).collect();
                let any = dice.between(0, needs.len() as i64) as usize;
                target(vec![Condition { who: i, what: 0, least: dice.random() < 0.5, value: 3 }], needs, any)
            }).collect();
            let mut p = Progress::new(&all);
            for now in 0..10 {
                let (old, amounts) = (p.met.clone(), (0..n).map(|_| dice.between(0, 6)).collect::<Vec<_>>());
                p.update(now, |who, _| amounts[who]);
                for t in 0..n {
                    assert!(old[t].is_none() || p.met(t) == old[t]);
                    if p.met(t).is_some() {
                        assert!(all[t].needs.iter().filter(|&&x| p.met(x).is_some_and(|m| m <= p.met(t).unwrap())).count() >= all[t].any_of);
                    }
                }
            }
        }
    }
}
