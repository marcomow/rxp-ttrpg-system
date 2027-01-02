use connections::*;
use game::Deed::*;

#[test]
fn you_only_reach_who_is_there() {
    let mut s = stage(vec![vec![c(0, 30, 0, 0, 3)], vec![c(0, 30, 0, 0, 3)], vec![c(0, 30, 0, 0, 3)]]);
    s.cast[2].setting = 1;
    let g = known(&s);
    assert_eq!((g.here(0).collect::<Vec<_>>(), g.here(2).count()), (vec![1], 0));
    let refused = std::panic::catch_unwind(|| known(&s).declare(0, act(Destroy, 1, 2)));
    assert!(refused.is_err());
}

#[test]
fn running_away_costs_one_last_hit() {
    for (what, hits) in [(Destroy, true), (Take, true), (Give, false), (Reveal, false)] {
        let mut s = stage((0..4).map(|_| vec![c(0, 30, 0, 0, 3)]).collect());
        s.settings[0].links = vec![(1, 100)];
        let mut g = known(&s);
        g.declare(1, act(what, 2, 0));
        g.declare(2, act(what, 2, 0));
        g.declare(0, travel(1));
        // Too late: nobody new can reach who is on the road.
        assert!(!g.here(3).any(|o| o == 0));
        while g.time.next().is_some() {
            next(&mut g);
        }
        assert_eq!(amount(&g, 0, 0), if hits { 26 } else { 30 }, "{what:?}");
        assert_eq!((1..3).filter(|&i| g.who[i].spent > 0).count(), hits as usize, "whoever misses pays nothing");
        assert_eq!(g.world.place(0), 1);
    }
}

#[test]
fn friends_are_never_destroyed() {
    let mut s = stage(vec![vec![c(0, 30, 0, 0, 3)], vec![c(0, 30, 0, 0, 3)]]);
    s.cast[1].side = s.cast[0].side;
    let mut g = known(&s);
    g.declare(0, act(Destroy, 3, 1));
    next(&mut g);
    assert_eq!((amount(&g, 0, 0), amount(&g, 1, 0)), (30, 30));
}
