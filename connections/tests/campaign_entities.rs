use campaign::{Condition, Target};
use connections::*;
use game::{Deed::*, End};
use players::{Brain, Policy, Scripts};

fn target(who: usize, least: bool, value: i64, needs: Vec<usize>) -> Target {
    Target { name: String::new(), conditions: vec![Condition { who, what: 0, least, value }], any_of: needs.len(), needs }
}

#[test]
fn a_target_is_met_the_moment_the_resources_say_so() {
    let mut s = stage(vec![vec![c(5, 90, 4, 0, 4)], vec![c(5, 10, 0, 0, 1)], vec![c(5, 0, 0, 0, 1), c(5, 1, 0, 0, 1)]]);
    // A lock of 10 that gives way at 2, and something behind it that is long done.
    s.targets = vec![target(1, false, 2, vec![]), target(2, false, 0, vec![0])];
    let mut g = known(&s);
    for left in [6, 2] {
        assert!(g.progress.is_open(0) && !g.progress.is_open(1));
        g.declare(0, act(Destroy, 4, 1));
        next(&mut g);
        assert_eq!(amount(&g, 1, 0), left);
    }
    assert_eq!((g.progress.met(0), g.progress.met(1)), (Some(40), Some(40)));
    assert!(!g.who[1].out, "the lock is open, not destroyed");
}

#[test]
fn a_target_that_had_to_live_and_is_out_is_lost() {
    let mut s = stage(vec![vec![c(5, 9, 0, 0, 1)], vec![c(5, 2, 0, 0, 1)], vec![c(5, 90, 4, 0, 4)]]);
    s.cast[1].acts = false;
    s.targets = vec![target(1, true, 50, vec![])];
    s.end = Some(0);
    let mut g = known(&s);
    g.declare(2, act(Destroy, 4, 1));
    next(&mut g);
    assert!(g.who[1].out);
    let all = [Policy::Brain(Brain::hero()), Policy::Thing, Policy::Brain(Brain::hero())];
    assert_eq!(g.run(&mut Scripts::new(&all)), End::Defeat);
}
