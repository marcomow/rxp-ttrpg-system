use connections::*;
use game::Deed::*;
use growth::{PROPERTIES, Prices, improve};

#[test]
fn growing_makes_you_harder_to_read() {
    let p = Prices { base: vec![10; 7], cost: [3.0, 1.0, 1.0], open: 10, earn: 1 };
    for what in PROPERTIES {
        let mut them = c(4, 20, 1, 1, 2);
        for grown in [false, true] {
            if grown {
                improve(&mut them, what, &mut 1000, &p).unwrap();
            }
            // Common against supernatural: eight of effort reach level four.
            let s = stage(vec![vec![c(5, 30, 0, 0, 3)], vec![them.clone()]]);
            let mut g = open(&s);
            g.declare(0, act(Reveal, 8, 1));
            next(&mut g);
            assert_eq!(g.knows.all(0, 1, 0), !grown);
        }
    }
}
