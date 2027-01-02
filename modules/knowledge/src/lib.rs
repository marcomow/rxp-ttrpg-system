//! 5. Knowledge. Who knows what? Some things you see for free, the rest you
//! reveal.
//!
//! Always true: revealing never touches the target's Resources. Here that holds
//! by itself: this module only ever reads entities.
use entities::Entity;

/// What one entity knows about another: a bit per characteristic.
#[derive(Clone, Copy, Default, PartialEq, Debug)]
struct Seen {
    kinds: u64,
    all: u64,
}

/// What everybody knows about everybody.
pub struct Knowledge {
    n: usize,
    seen: Vec<Seen>,
}

impl Knowledge {
    pub fn new(entities: usize) -> Self {
        Knowledge { n: entities, seen: vec![Seen::default(); entities * entities] }
    }
    #[inline]
    pub fn kind(&self, who: usize, about: usize, c: usize) -> bool {
        self.seen[who * self.n + about].kinds >> c & 1 == 1
    }
    #[inline]
    pub fn all(&self, who: usize, about: usize, c: usize) -> bool {
        self.seen[who * self.n + about].all >> c & 1 == 1
    }
    fn learn(&mut self, who: usize, about: usize, c: usize, all: bool) {
        assert!(c < 64, "more than 64 characteristics");
        let s = &mut self.seen[who * self.n + about];
        s.kinds |= 1 << c;
        s.all |= (all as u64) << c;
    }
    /// What you see for free. Same type, and a level at least as high: everything.
    /// Same type, lower level: the type. No such type: nothing.
    pub fn glance(&mut self, who: usize, eye: &Entity, about: usize, it: &Entity) {
        for (i, c) in it.list.iter().enumerate() {
            let best = eye.list.iter().filter(|m| m.kind == c.kind).map(|m| m.level()).max();
            if let Some(best) = best {
                self.learn(who, about, i, best >= c.level());
            }
        }
    }
    /// A reveal landed. It always shows the type, and everything if its effect
    /// reaches the level.
    pub fn reveal(&mut self, who: usize, about: usize, it: &Entity, c: usize, effect: i64) {
        self.learn(who, about, c, effect >= it.list[c].level());
    }
    /// Telling somebody else is free.
    pub fn share(&mut self, from: usize, to: usize) {
        for about in 0..self.n {
            let s = self.seen[from * self.n + about];
            let mine = &mut self.seen[to * self.n + about];
            mine.kinds |= s.kinds;
            mine.all |= s.all;
        }
    }
    /// Somebody who knows all there is to know, for tests.
    pub fn show(&mut self, who: usize, about: usize, it: &Entity) {
        (0..it.list.len()).for_each(|c| self.learn(who, about, c, true));
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use dice::Dice;
    use entities::Characteristic;

    fn one(kind: usize, level: i64) -> Entity {
        Entity::new(vec![Characteristic { speed: level, ..Characteristic::new(0, kind, 5) }])
    }
    fn what(k: &Knowledge, who: usize, about: usize) -> (bool, bool) {
        (k.kind(who, about, 0), k.all(who, about, 0))
    }

    #[test]
    fn at_a_glance_it_takes_the_type_and_the_level() {
        for (mine, theirs) in (0..12).flat_map(|a| (0..12).map(move |b| (a, b))) {
            for kind in 0..2 {
                let mut k = Knowledge::new(2);
                k.glance(0, &one(0, mine), 1, &one(kind, theirs));
                assert_eq!(what(&k, 0, 1), (kind == 0, kind == 0 && mine >= theirs));
                assert_eq!(what(&k, 1, 0), (false, false), "it says nothing about who was looking");
            }
        }
    }

    #[test]
    fn a_reveal_shows_the_type_and_all_of_it_at_the_level() {
        for (effect, level) in (0..12).flat_map(|a| (0..12).map(move |b| (a, b))) {
            let mut k = Knowledge::new(2);
            k.reveal(0, 1, &one(3, level), 0, effect);
            assert_eq!(what(&k, 0, 1), (true, effect >= level));
        }
    }

    #[test]
    fn nothing_known_is_ever_lost_and_knowing_all_means_knowing_the_type() {
        let mut dice = Dice::new(1);
        for _ in 0..300 {
            let n = dice.between(2, 5) as usize;
            let who: Vec<Entity> = (0..n).map(|_| one(dice.between(0, 2) as usize, dice.between(0, 9))).collect();
            let mut k = Knowledge::new(n);
            for _ in 0..40 {
                let old = k.seen.clone();
                let (a, b) = (dice.die(n as i64) as usize - 1, dice.die(n as i64) as usize - 1);
                match dice.die(3) {
                    1 => k.glance(a, &who[a], b, &who[b]),
                    2 => k.reveal(a, b, &who[b], 0, dice.between(0, 9)),
                    _ => {
                        k.share(a, b);
                        assert!((0..n).all(|t| (!k.kind(a, t, 0) || k.kind(b, t, 0)) && (!k.all(a, t, 0) || k.all(b, t, 0))));
                    }
                }
                for (o, s) in old.iter().zip(&k.seen) {
                    assert!(o.kinds & !s.kinds == 0 && o.all & !s.all == 0 && s.all & !s.kinds == 0);
                }
            }
        }
    }
}
