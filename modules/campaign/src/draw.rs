//! Building a campaign, first version: a budget of negative, neutral and
//! positive Resources in proportion to the party, spread over places that can
//! help, a sanctuary, an ambush on the road and a lair. The names, the story and
//! the fine-tuning by playing it are not part of this.
use crate::targets::{Condition, Target};
use dice::Dice;
use entities::{Characteristic, Entity, Kind};
use world::Setting;

/// The mixing desk. 1 is as written.
#[derive(Clone, Debug)]
pub struct Desk {
    /// Everything that isn't positive.
    pub threat: f64,
    pub boss: f64,
    pub ambush: f64,
    pub troubles: f64,
    pub gifts: f64,
    pub rest: f64,
    pub distance: f64,
    /// Places that can help, and how many of them are enough.
    pub places: usize,
    pub needed: usize,
}
impl Default for Desk {
    fn default() -> Self {
        Desk { threat: 1.0, boss: 1.0, ambush: 1.0, troubles: 1.0, gifts: 1.0, rest: 1.0, distance: 1.0, places: 3, needed: 2 }
    }
}

/// How strong the opposition is at a difficulty from 1 to 10: 5 is as written,
/// each step is a twentieth.
pub fn strength(difficulty: i64) -> f64 {
    assert!((1..=10).contains(&difficulty), "the difficulty is a whole number from 1 to 10");
    1.0 + 0.05 * (difficulty - 5) as f64
}

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Role {
    Hero,
    Negative,
    Neutral,
    Positive,
    /// Gives once a target is met.
    Thanks(usize),
}

#[derive(Clone, Debug)]
pub struct Placed {
    pub name: String,
    pub setting: usize,
    pub role: Role,
    pub entity: Entity,
}

#[derive(Clone, Debug)]
pub struct Draft {
    pub settings: Vec<Setting>,
    /// The party first.
    pub cast: Vec<Placed>,
    pub targets: Vec<Target>,
    pub end: usize,
}

const TICK: i64 = 10;
const HUB: usize = 0;
const REST: usize = 1;
const ROAD: usize = 2;
const LAIR: usize = 3;

/// Same party, desk, types and seed: same campaign. `theme` is the types that
/// belong to this story.
pub fn draw(party: &[Entity], desk: &Desk, theme: &[Kind], seed: u64) -> Draft {
    assert!(desk.needed >= 1 && desk.places > desk.needed, "there has to be more than one route");
    let mut dice = Dice::new(seed);
    let size: i64 = party.iter().map(|e| e.total()).sum();
    let speed: i64 = party.iter().map(|e| e.speed()).sum();
    let bad = desk.threat * size as f64;
    let some = |x: f64| (x.round() as i64).max(1);
    let pick = |dice: &mut Dice| theme[dice.die(theme.len() as i64) as usize - 1];
    let far = |dice: &mut Dice, a, b| some(dice.between(a, b) as f64 * desk.distance) * TICK;
    // Speed follows the party too, so that one foe can stand up to several heroes.
    let foe = |kind, amount: f64, share: f64| {
        let v = some(speed as f64 * share);
        Entity::new(vec![Characteristic { fixed: v / 2, variable: 2, speed: v, ..Characteristic::new(0, kind, some(amount)) }])
    };
    let beaten = |who| vec![Condition { who, what: 0, least: false, value: 0 }];

    let place = |name: &str| Setting { name: name.into(), links: vec![], scale: TICK };
    let mut settings = ["hub", "sanctuary", "road", "lair"].map(place).to_vec();
    let join = |settings: &mut Vec<Setting>, a: usize, b: usize, far| {
        settings[a].links.push((b, far));
        settings[b].links.push((a, far));
    };
    for (a, b, near, most) in [(HUB, REST, 2, 3), (HUB, ROAD, 3, 5), (ROAD, LAIR, 2, 4)] {
        let d = far(&mut dice, near, most);
        join(&mut settings, a, b, d);
    }

    let mut cast: Vec<Placed> = party.iter().enumerate()
        .map(|(i, e)| Placed { name: format!("hero {}", i + 1), setting: HUB, role: Role::Hero, entity: e.clone() }).collect();
    let mut targets = vec![];
    for i in 0..desk.places {
        let here = settings.len();
        settings.push(place(&format!("place {}", i + 1)));
        let d = far(&mut dice, 2, 5);
        join(&mut settings, HUB, here, d);
        let kind = pick(&mut dice);
        let (role, trouble) = if i % 2 == 0 { (Role::Negative, foe(kind, 0.35 * bad * desk.troubles, 0.35)) } else {
            (Role::Neutral, Entity::new(vec![Characteristic { speed: 1, ..Characteristic::new(0, kind, some(0.5 * bad * desk.troubles)) }]))
        };
        targets.push(Target { name: format!("place {} helps", i + 1), conditions: beaten(cast.len()), needs: vec![], any_of: 0 });
        cast.push(Placed { name: format!("trouble {}", i + 1), setting: here, role, entity: trouble });
        let gift = Characteristic { speed: 99, ..Characteristic::new(0, pick(&mut dice), some(0.25 * size as f64 * desk.gifts)) };
        cast.push(Placed { name: format!("giver {}", i + 1), setting: here, role: Role::Thanks(i), entity: Entity::new(vec![gift]) });
    }
    let mut kinds: Vec<Kind> = party.iter().flat_map(|e| &e.list).map(|c| c.kind).collect();
    kinds.sort_unstable();
    kinds.dedup();
    let bed = kinds.iter().enumerate()
        .map(|(i, &k)| Characteristic { speed: 3, ..Characteristic::new(i, k, some(0.25 * size as f64 * desk.rest)) }).collect();
    cast.push(Placed { name: "rest".into(), setting: REST, role: Role::Positive, entity: Entity::new(bed) });
    cast.push(Placed { name: "ambush".into(), setting: ROAD, role: Role::Negative, entity: foe(pick(&mut dice), 0.35 * bad * desk.ambush, 0.35) });
    targets.push(Target { name: "the end".into(), conditions: beaten(cast.len()), needs: (0..desk.places).collect(), any_of: desk.needed });
    cast.push(Placed { name: "boss".into(), setting: LAIR, role: Role::Negative, entity: foe(pick(&mut dice), bad * desk.boss, 0.6) });
    Draft { end: targets.len() - 1, settings, cast, targets }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn party(dice: &mut Dice) -> Vec<Entity> {
        (0..dice.between(1, 5)).map(|_| Entity::new((0..dice.between(1, 4)).map(|i| Characteristic {
            speed: dice.between(1, 6), fixed: dice.between(0, 4), ..Characteristic::new(i as usize, dice.between(0, 5) as usize, dice.between(1, 40)) }).collect())).collect()
    }

    #[test]
    fn there_is_always_more_than_one_route_and_every_place_can_be_reached() {
        let mut dice = Dice::new(1);
        for seed in 0..2000 {
            let p = party(&mut dice);
            let places = dice.between(2, 5) as usize;
            let desk = Desk { places, needed: dice.between(1, places as i64 - 1) as usize, threat: strength(dice.between(1, 10)), ..Desk::default() };
            let d = draw(&p, &desk, &[0, 3, 5], seed);
            let end = &d.targets[d.end];
            assert!(end.needs.len() > end.any_of && end.any_of >= 1);
            let world = world::World::new(&d.settings, vec![]);
            assert!((1..d.settings.len()).all(|s| world.step(HUB, s).is_some() && world.step(s, HUB).is_some()));
            for t in &d.targets {
                assert!(t.conditions.iter().all(|c| d.cast[c.who].entity.list[c.what].amount > c.value), "nothing is reached beforehand");
            }
            assert!(d.cast.iter().zip(&p).all(|(c, e)| c.role == Role::Hero && c.entity == *e));
        }
    }

    #[test]
    fn a_higher_difficulty_is_never_weaker_and_changes_nothing_else() {
        let mut dice = Dice::new(2);
        for seed in 0..500 {
            let p = party(&mut dice);
            let at = |n| draw(&p, &Desk { threat: strength(n), ..Desk::default() }, &[1, 2], seed);
            for n in 1..10 {
                let (a, b) = (at(n), at(n + 1));
                for (x, y) in a.cast.iter().zip(&b.cast) {
                    if matches!(x.role, Role::Negative | Role::Neutral) {
                        assert!(x.entity.total() <= y.entity.total());
                    } else {
                        assert_eq!(x.entity, y.entity);
                    }
                }
                assert_eq!(a.targets, b.targets);
            }
        }
    }
}
