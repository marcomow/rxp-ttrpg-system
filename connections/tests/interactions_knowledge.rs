use connections::*;
use game::Deed::*;
use types::Table;

#[test]
fn working_on_the_unknown_only_reveals_it() {
    for what in [Destroy, Take] {
        // Physical has never seen anything supernatural.
        let s = stage(vec![vec![c(0, 30, 0, 0, 3)], vec![c(4, 20, 0, 0, 1)]]);
        let mut g = open(&s);
        assert!(!g.knows.kind(0, 1, 0));
        g.declare(0, act(what, 3, 1));
        next(&mut g);
        assert_eq!((amount(&g, 1, 0), g.knows.kind(0, 1, 0), g.who[1].lost), (20, true, 0));
        g.declare(0, act(what, 4, 1));
        next(&mut g);
        assert_eq!(amount(&g, 1, 0), 18, "now it knows, and is weak against it");
    }
}

#[test]
fn a_reveal_has_to_reach_the_level() {
    let t = Table::base(5.0);
    for (mine, theirs, effort, level) in (0..7).flat_map(|a| (0..7).flat_map(move |b| (1..12).flat_map(move |e| (1..8).map(move |l| (a, b, e, l))))) {
        // Whoever looks has level 0 in recovery, and as little speed as can be.
        let s = stage(vec![vec![c(mine, 30, 0, 0, 1)], vec![c(theirs, 99, level - 1, 0, 1)]]);
        let mut g = open(&s);
        let before = g.knows.all(0, 1, 0);
        g.declare(0, act(Reveal, effort, 1));
        next(&mut g);
        let reached = effort as f64 * t.multiplier(mine, theirs) >= level as f64 - 1e-9;
        assert_eq!(g.knows.all(0, 1, 0), before || reached);
        assert!(g.knows.kind(0, 1, 0) && amount(&g, 1, 0) == 99);
    }
}

#[test]
fn a_reveal_costs_like_any_action() {
    let s = stage(vec![vec![c(0, 30, 2, 0, 3)], vec![c(4, 20, 0, 0, 1)]]);
    let mut g = open(&s);
    g.declare(0, act(Reveal, 5, 1));
    next(&mut g);
    assert_eq!((amount(&g, 0, 0), g.who[0].lost), (27, 3));
}
