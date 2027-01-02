use connections::*;
use dice::Dice;
use game::{Act, Deed::*};
use growth::Prices;

#[test]
fn only_what_leaves_the_world_teaches() {
    let p = Prices { base: vec![10; 7], cost: [3.0, 1.0, 1.0], open: 10, earn: 1 };
    for (what, mine, theirs) in [(Destroy, 3, 8), (Take, 3, 0), (Give, 3, 0), (Reveal, 3, 0)] {
        // Four of effort, one comes back.
        let s = stage(vec![vec![c(0, 30, 1, 0, 4), c(1, 30, 0, 0, 1)], vec![c(0, 30, 0, 0, 1)]]);
        let mut g = known(&s);
        g.declare(0, Act { from: 1, ..act(what, 4, 1) });
        next(&mut g);
        assert_eq!((p.xp(g.who[0].lost), p.xp(g.who[1].lost)), (mine, theirs), "{what:?}");
    }
}

#[test]
fn all_the_xp_there_is_was_once_a_resource() {
    let (mut d, mut whole, mut acts) = (Dice::new(1), 0, 0);
    for seed in 0..4000 {
        let mut s = stage((0..d.between(2, 6)).map(|_| anybody(&mut d)).collect());
        s.limit = 600;
        let before: i64 = s.cast.iter().map(|c| c.entity.total()).sum();
        let mut g = game::Game::new(&s, seed);
        g.run(&mut Anything(Dice::new(seed)));
        let (after, lost) = (total(&g), g.who.iter().map(|b| b.lost).sum::<i64>());
        acts += g.who.iter().map(|b| b.did.iter().sum::<i64>()).sum::<i64>();
        // Whoever spends its last Resource is out before it can learn from it.
        if g.who.iter().any(|b| b.out) {
            assert!(after + lost <= before);
        } else {
            whole += 1;
            assert_eq!(after + lost, before);
        }
    }
    assert!(whole > 300 && acts > 50_000, "{whole} groups without losses, {acts} actions");
}
