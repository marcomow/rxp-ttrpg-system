use connections::*;

#[test]
fn arriving_shows_what_is_there_both_ways() {
    for (mine, theirs) in (1..8).flat_map(|a| (1..8).map(move |b| (a, b))) {
        let mut s = stage(vec![vec![c(0, 30, 0, 0, mine)], vec![c(0, 30, 0, 0, theirs), c(4, 9, 0, 0, 1)]]);
        s.cast[1].setting = 1;
        let mut g = open(&s);
        assert!(!g.knows.kind(0, 1, 0) && !g.knows.kind(1, 0, 0), "not from afar");
        g.declare(0, travel(1));
        next(&mut g);
        assert!(g.knows.kind(0, 1, 0) && g.knows.kind(1, 0, 0) && !g.knows.kind(0, 1, 1));
        assert_eq!((g.knows.all(0, 1, 0), g.knows.all(1, 0, 0)), (mine >= theirs, theirs >= mine));
    }
}
