//! 7. World. Who is where, and what does each one want?
//!
//! Always true: you can only work on somebody who is in the same place, except
//! for the one last hit that whoever runs away still takes.
use std::collections::VecDeque;

#[derive(Clone, Debug)]
pub struct Setting {
    pub name: String,
    /// Where you can go from here, and how many micro ticks that takes.
    pub links: Vec<(usize, i64)>,
    /// How often people decide here, in micro ticks (zooming in and out).
    pub scale: i64,
}

/// What an entity without goals of its own wants.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Stance {
    /// Works against anybody else in its setting.
    Negative,
    /// Gives to whoever is there.
    Positive,
    /// Works against nobody first, but defends itself.
    Neutral,
}
impl Stance {
    /// Would it work against somebody who did, or didn't, work against it?
    pub fn works_against(self, provoked: bool) -> bool {
        match self {
            Stance::Negative => true,
            Stance::Positive => false,
            Stance::Neutral => provoked,
        }
    }
}

#[derive(Clone, Copy, Debug)]
struct Road {
    from: usize,
    since: i64,
    hit: bool,
}

/// Who is where. Everybody on the road is in a place of their own.
pub struct World<'a> {
    pub settings: &'a [Setting],
    place: Vec<usize>,
    road: Vec<Option<Road>>,
}

impl<'a> World<'a> {
    pub fn new(settings: &'a [Setting], place: Vec<usize>) -> Self {
        World { settings, road: vec![None; place.len()], place }
    }
    #[inline]
    pub fn place(&self, who: usize) -> usize {
        self.place[who]
    }
    #[inline]
    pub fn together(&self, a: usize, b: usize) -> bool {
        self.place[a] == self.place[b]
    }
    pub fn links(&self, place: usize) -> &'a [(usize, i64)] {
        self.settings.get(place).map_or(&[], |s| &s.links)
    }
    pub fn scale(&self, who: usize) -> i64 {
        self.settings[self.road[who].map_or(self.place[who], |r| r.from)].scale
    }
    /// How far it is, if there is a way.
    pub fn way(&self, who: usize, to: usize) -> Option<i64> {
        self.links(self.place[who]).iter().find(|l| l.0 == to).map(|l| l.1.max(1))
    }
    /// From now on nobody new can reach `who`.
    pub fn set_off(&mut self, who: usize, now: i64) {
        self.road[who] = Some(Road { from: self.place[who], since: now, hit: false });
        self.place[who] = self.settings.len() + who;
    }
    pub fn arrive(&mut self, who: usize, to: usize) {
        self.place[who] = to;
        self.road[who] = None;
    }
    /// Running away costs one last hit: does this one, on its way since `since`,
    /// still reach `who`? Only the first one does.
    pub fn last_hit(&mut self, by: usize, who: usize, since: i64) -> bool {
        let from = self.place[by];
        match &mut self.road[who] {
            Some(r) if r.from == from && since <= r.since && !r.hit => {
                r.hit = true;
                true
            }
            _ => false,
        }
    }
    /// The first step of the shortest way from one setting to another.
    pub fn step(&self, start: usize, goal: usize) -> Option<usize> {
        if start >= self.settings.len() || goal >= self.settings.len() {
            return None;
        }
        let mut seen = vec![false; self.settings.len()];
        seen[start] = true;
        let mut queue = VecDeque::from([(start, None)]);
        while let Some((at, first)) = queue.pop_front() {
            if at == goal {
                return first;
            }
            for &(to, _) in self.links(at) {
                if !std::mem::replace(&mut seen[to], true) {
                    queue.push_back((to, first.or(Some(to))));
                }
            }
        }
        None
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use dice::Dice;

    /// Any map: places and random ways between them, some of them one way only.
    fn map(dice: &mut Dice) -> Vec<Setting> {
        let n = dice.between(1, 8);
        (0..n).map(|i| Setting { name: i.to_string(), scale: 10,
            links: (0..n).map(|j| (j as usize, dice.between(1, 50))).filter(|l| l.0 != i as usize && l.1 <= 15).collect() }).collect()
    }

    #[test]
    fn on_the_road_you_meet_nobody() {
        let mut dice = Dice::new(1);
        for _ in 0..1000 {
            let settings = map(&mut dice);
            let n = settings.len() as i64;
            let who = dice.between(2, 6) as usize;
            let mut w = World::new(&settings, (0..who).map(|_| dice.die(n) as usize - 1).collect());
            for now in 0..30 {
                let e = dice.die(who as i64) as usize - 1;
                match w.road[e] {
                    Some(_) => w.arrive(e, dice.die(n) as usize - 1),
                    None => w.set_off(e, now),
                }
                for (a, b) in (0..who).flat_map(|a| (0..a).map(move |b| (a, b))) {
                    let travels = w.road[a].is_some() || w.road[b].is_some();
                    assert!(!travels || !w.together(a, b));
                    assert_eq!(w.together(a, b), w.place(a) == w.place(b));
                }
            }
        }
    }

    #[test]
    fn running_away_costs_one_last_hit() {
        let settings = ["here", "there"].map(|n| Setting { name: n.into(), links: vec![], scale: 10 });
        let mut w = World::new(&settings, vec![0, 0, 0, 1]);
        w.set_off(0, 50);
        assert!(!w.last_hit(1, 0, 60), "it has to be on its way already");
        assert!(!w.last_hit(3, 0, 40), "from the place that was left");
        assert!(w.last_hit(1, 0, 40));
        assert!(!w.last_hit(2, 0, 40), "only one");
        w.arrive(0, 1);
        assert!(!w.last_hit(1, 0, 40));
    }

    #[test]
    fn following_the_steps_gets_you_there_whenever_there_is_a_way() {
        let mut dice = Dice::new(2);
        for _ in 0..3000 {
            let settings = map(&mut dice);
            let n = settings.len();
            let w = World::new(&settings, vec![]);
            // Everywhere you can get to, in how many steps.
            let mut far = vec![usize::MAX; n];
            far[0] = 0;
            for d in 0..n {
                for a in (0..n).filter(|&a| far[a] == d).collect::<Vec<_>>() {
                    settings[a].links.iter().for_each(|l| far[l.0] = far[l.0].min(d + 1));
                }
            }
            for goal in 1..n {
                let (mut at, mut steps) = (0, 0);
                while let Some(next) = w.step(at, goal) {
                    assert!(settings[at].links.iter().any(|l| l.0 == next));
                    (at, steps) = (next, steps + 1);
                }
                assert_eq!(at == goal, far[goal] != usize::MAX);
                assert!(at != goal || steps == far[goal]);
            }
        }
    }

    #[test]
    fn neutral_never_starts_and_positive_never_harms() {
        use Stance::*;
        assert_eq!([Negative, Positive, Neutral].map(|s| [false, true].map(|p| s.works_against(p))),
                   [[true, true], [false, false], [false, true]]);
    }
}
