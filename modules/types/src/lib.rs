//! 2. Types. What works well on what? One table answers for the whole game.
//!
//! Always true: types never change speed, recovery or what a Resource is. Here
//! that holds by itself: all that ever comes out is a multiplier.

/// The special types, in the order of the ring.
pub const SPECIAL: [&str; 5] = ["physical", "economic", "social", "psychological", "supernatural"];
pub const COMMON: usize = 5;
pub const RARE: usize = 6;

#[derive(Clone, Debug)]
pub struct Table {
    kinds: usize,
    cells: Vec<f64>,
}

impl Table {
    /// Any table at all: one row per type of effort, one cell per type it works on.
    pub fn new(kinds: usize, cells: Vec<f64>) -> Result<Table, String> {
        if cells.len() != kinds * kinds || cells.iter().any(|m| m.is_nan() || *m <= 0.0) {
            return Err("the type table needs a multiplier above 0 for every pair of types".into());
        }
        Ok(Table { kinds, cells })
    }

    /// The base game: five special types in a ring, common, and rare with its own
    /// multiplier.
    pub fn base(rare: f64) -> Table {
        let n = RARE + 1;
        let cell = |a: usize, b: usize| match (a, b) {
            (RARE, RARE) => rare,
            (RARE, _) | (_, RARE) => 1.0 / rare,
            (COMMON, COMMON) => 1.0,
            (COMMON, _) => 0.5,
            (_, COMMON) => 2.0,
            // Strong against itself and the next two.
            _ => if (b + 5 - a) % 5 < 3 { 2.0 } else { 0.5 },
        };
        Table { kinds: n, cells: (0..n * n).map(|i| cell(i / n, i % n)).collect() }
    }

    /// Effort of type `a` working on a Resource of type `b`.
    #[inline]
    pub fn multiplier(&self, a: usize, b: usize) -> f64 {
        self.cells[a * self.kinds + b]
    }
    pub fn kinds(&self) -> usize {
        self.kinds
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use dice::Dice;

    #[test]
    fn special_types_are_strong_against_themselves_and_the_next_two() {
        let t = Table::base(5.0);
        for a in 0..5 {
            let row: Vec<f64> = (0..5).map(|d| t.multiplier(a, (a + d) % 5)).collect();
            assert_eq!(row, [2.0, 2.0, 2.0, 0.5, 0.5]);
        }
    }

    #[test]
    fn common_is_weak_against_every_other_type_and_even_with_itself() {
        let t = Table::base(5.0);
        for a in 0..5 {
            assert_eq!((t.multiplier(COMMON, a), t.multiplier(a, COMMON)), (0.5, 2.0));
        }
        assert_eq!(t.multiplier(COMMON, COMMON), 1.0);
    }

    #[test]
    fn rare_has_its_full_multiplier_only_on_rare() {
        for rare in [2.0, 5.0, 7.0] {
            let t = Table::base(rare);
            assert_eq!(t.multiplier(RARE, RARE), rare);
            for a in 0..RARE {
                assert_eq!((t.multiplier(RARE, a), t.multiplier(a, RARE)), (1.0 / rare, 1.0 / rare));
            }
        }
    }

    #[test]
    fn any_complete_table_works_and_no_other() {
        let mut dice = Dice::new(1);
        for _ in 0..1000 {
            let n = dice.between(1, 9) as usize;
            let mut cells: Vec<f64> = (0..n * n).map(|_| 0.1 + 5.0 * dice.random()).collect();
            let t = Table::new(n, cells.clone()).unwrap();
            let (a, b) = (dice.die(n as i64) as usize - 1, dice.die(n as i64) as usize - 1);
            assert_eq!(t.multiplier(a, b), cells[a * n + b]);
            cells[a * n + b] = 0.0;
            assert!(Table::new(n, cells.clone()).is_err());
            cells.pop();
            assert!(Table::new(n, cells).is_err());
        }
    }
}
