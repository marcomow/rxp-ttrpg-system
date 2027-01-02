use connections::*;
use dice::Dice;
use game::Deed::*;

#[test]
fn zero_is_checked_before_recovery() {
    let mut d = Dice::new(1);
    for _ in 0..500 {
        // All in, with a recovery that would bring everything back.
        let all = d.between(1, 20);
        let spare = d.between(0, 1);
        let s = stage(vec![vec![c(0, all, 20, 0, 20), c(1, spare, 9, 9, 1)], vec![c(0, 99, 0, 0, 1)]]);
        let mut g = known(&s);
        g.declare(0, act(Destroy, all, 1));
        next(&mut g);
        assert_eq!(g.who[0].out, spare == 0);
        assert_eq!(amount(&g, 0, 0), if spare == 0 { 0 } else { all });
    }
}

#[test]
fn whoever_is_out_lands_nothing_more() {
    let s = stage(vec![vec![c(0, 50, 9, 0, 9)], vec![c(0, 6, 9, 0, 1)]]);
    let mut g = known(&s);
    g.declare(1, act(Destroy, 6, 0));
    g.declare(0, act(Destroy, 9, 1));
    next(&mut g);
    assert!(g.who[1].out && g.time.next().is_none());
    assert_eq!(amount(&g, 0, 0), 50);
}

#[test]
fn initiative_decides_who_lands_first() {
    for bigger in 0..2 {
        let size = |i| if i == bigger { 30 } else { 10 };
        let s = stage((0..2).map(|i| vec![c(0, size(i), 0, 0, 5)]).collect());
        let mut g = known(&s);
        g.declare(0, act(Destroy, 4, 1));
        g.declare(1, act(Destroy, 4, 0));
        next(&mut g);
        // The smaller one's four were gone before they could land.
        assert_eq!((amount(&g, bigger, 0), amount(&g, 1 - bigger, 0)), (26, 2));
    }
}
