use connections::*;
use game::{Act, Deed::*, WAIT};

#[test]
fn a_hit_drains_the_waiting_effort_first() {
    // The longsword: 6 at speed 1, hit for 4 on the way, lands for 2.
    let s = stage(vec![vec![c(5, 20, 6, 0, 1)], vec![c(5, 30, 4, 0, 4)]]);
    let mut g = known(&s);
    g.declare(0, act(Destroy, 6, 1));
    g.declare(1, act(Destroy, 4, 0));
    assert_eq!(next(&mut g), 20);
    assert_eq!((amount(&g, 0, 0), g.time.flight(0).unwrap().effort), (16, 2));
    assert_eq!(next(&mut g), 120);
    assert_eq!((amount(&g, 0, 0), amount(&g, 1, 0), g.who[0].lost), (16, 28, 4));
}

#[test]
fn an_action_drained_to_nothing_fails() {
    let s = stage(vec![vec![c(5, 20, 6, 0, 1)], vec![c(5, 30, 9, 0, 9)]]);
    let mut g = known(&s);
    g.declare(0, act(Destroy, 6, 1));
    g.declare(1, act(Destroy, 8, 0));
    next(&mut g);
    next(&mut g);
    assert_eq!((amount(&g, 0, 0), amount(&g, 1, 0), g.who[0].lost, g.who[0].spent), (12, 30, 8, 0));
}

#[test]
fn each_interaction_waits_its_own_time() {
    for (what, times) in [(Give, 1), (Destroy, 2), (Reveal, 2), (Take, 4)] {
        for (effort, ticks) in [(1, 1), (3, 1), (4, 2), (9, 3)] {
            let s = stage(vec![vec![c(0, 30, 0, 0, 3)], vec![c(0, 30, 0, 0, 3)]]);
            let mut g = known(&s);
            g.declare(0, act(what, effort, 1));
            assert_eq!(next(&mut g), 10 * ticks * times, "{what:?}");
        }
    }
}

#[test]
fn effort_leaves_the_pool_only_on_landing() {
    let s = stage(vec![vec![c(0, 10, 0, 0, 1)], vec![c(0, 10, 0, 0, 1)]]);
    let mut g = known(&s);
    g.declare(0, act(Destroy, 3, 1));
    assert_eq!(total(&g), 20);
    // Dropped: nothing lost but the time.
    g.time.clear(0);
    assert!(g.time.next().is_none() && total(&g) == 20 && g.who[0].lost == 0);
}

#[test]
fn a_trade_lands_when_the_slower_side_is_ready() {
    for (mine, theirs) in (1..6).flat_map(|a| (1..6).map(move |b| (a, b))) {
        let s = stage(vec![vec![c(5, 30, 9, 0, mine)], vec![c(5, 30, 9, 0, theirs)]]);
        let mut g = known(&s);
        g.declare(0, Act { what: Trade, effort: 6, to: 1, on: Some(0), much: 6, ..WAIT });
        let ticks = (6 + mine - 1) / mine;
        assert_eq!(next(&mut g), 10 * ticks.max((6 + theirs - 1) / theirs));
        assert_eq!((amount(&g, 0, 0), amount(&g, 1, 0), g.who[1].spent), (30, 30, 6));
    }
}
