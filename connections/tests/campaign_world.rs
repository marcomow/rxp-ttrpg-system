use campaign::{Condition, Target};
use connections::*;
use dice::Dice;
use game::{Deed, Game, NEGATIVE, PARTY, SOURCE};
use players::{Brain, Policy, Scripts};

/// A target nobody can reach, so that the game goes on.
fn never(who: usize) -> Target {
    Target { name: String::new(), conditions: vec![Condition { who, what: 0, least: true, value: 9999 }], needs: vec![], any_of: 0 }
}

#[test]
fn sources_run_out() {
    let mut d = Dice::new(1);
    let (mut healed, mut empty) = (0, 0);
    for seed in 0..1000 {
        // Somebody hurt who never fights, and a bed.
        let mut s = stage(vec![vec![c(0, d.between(1, 20), 0, 0, 1)], vec![c(0, d.between(1, 40), 0, 0, 3)]]);
        let (now, full, bed) = (s.cast[0].entity.total(), d.between(20, 60), s.cast[1].entity.total());
        s.cast[0].full = vec![full];
        s.cast[1].side = SOURCE;
        (s.targets, s.end, s.limit) = (vec![never(0)], Some(0), 2000);
        let mut g = Game::new(&s, seed);
        g.run(&mut Scripts::new(&[Policy::Brain(Brain::neutral()), Policy::Source(None)]));
        let (got, left) = (amount(&g, 0, 0) - now, amount(&g, 1, 0));
        // Two at a time, so it can end up one over: there is no ceiling.
        assert!(got >= 0 && now + got <= full + 1 && left >= 0);
        assert_eq!(got + left + g.who[1].spent, bed, "nothing came back to the bed");
        healed += (now + got >= full) as i32;
        empty += (left < 3 && now + got < full) as i32;
    }
    assert!(healed > 100 && empty > 100, "{healed} healed, {empty} beds used up");
}

#[test]
fn neutral_never_strikes_first_and_defends_itself() {
    let mut d = Dice::new(2);
    let (mut peace, mut answers) = (0, 0);
    for seed in 0..2000 {
        let mut s = stage((0..3).map(|_| anybody(&mut d)).collect());
        s.limit = 3000;
        s.settings.iter_mut().for_each(|x| x.links.clear());
        (s.cast[0].side, s.cast[1].side, s.cast[2].side) = (PARTY, 3, NEGATIVE);
        // Half the time there is a real foe, too.
        let foe = d.die(2) == 1;
        s.cast[2].setting = !foe as usize;
        let mut g = known(&s);
        let provoked = d.die(2) == 1;
        if provoked {
            g.declare(0, act(Deed::Destroy, 1, 1));
            next(&mut g);
        }
        let hit = !g.who[1].foes.is_empty();
        g.dice = Dice::new(seed);
        g.run(&mut Scripts::new(&[Policy::Brain(Brain::hero()), Policy::Brain(Brain::neutral()), Policy::Brain(Brain::hunter())]));
        for (i, b) in g.who.iter().enumerate() {
            assert!(!b.foes.contains(&1) || g.who[1].foes.contains(&i), "the neutral one struck first");
        }
        if !hit && !foe {
            assert!(g.who[0].foes.is_empty() && g.who[1].foes.is_empty());
            peace += 1;
        }
        answers += (hit && !foe && g.who[0].foes.contains(&1)) as i32;
    }
    assert!(peace > 400 && answers > 100, "{peace} left in peace, {answers} answered");
}

#[test]
fn thanks_come_only_after_the_target() {
    for solved in [false, true] {
        let mut s = stage(vec![vec![c(0, 5, 0, 0, 3)], vec![c(0, 20, 0, 0, 9)], vec![c(0, if solved { 0 } else { 9 }, 0, 0, 1), c(1, 1, 0, 0, 1)]]);
        s.cast[0].full = vec![15];
        s.cast[1].side = SOURCE;
        s.cast[2] = game::Cast { acts: false, ..s.cast[2].clone() };
        let condition = |who, least, value| Condition { who, what: 0, least, value };
        s.targets = vec![Target { name: String::new(), conditions: vec![condition(2, false, 0)], needs: vec![], any_of: 0 },
                         Target { name: String::new(), conditions: vec![condition(0, true, 999)], needs: vec![0], any_of: 1 }];
        s.end = Some(1);
        s.limit = 500;
        let mut g = Game::new(&s, 1);
        let all = [Policy::Brain(Brain::neutral()), Policy::Source(Some(0)), Policy::Thing];
        g.run(&mut Scripts::new(&all));
        assert_eq!(amount(&g, 0, 0), if solved { 15 } else { 5 });
    }
}
