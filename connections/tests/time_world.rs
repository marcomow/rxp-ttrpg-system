use connections::*;
use game::{Act, Deed::*, Game, Players, WAIT};

#[test]
fn travelling_takes_the_length_of_the_road() {
    for far in [1, 10, 35, 400] {
        let mut s = stage(vec![vec![c(0, 30, 0, 0, 3)], vec![c(0, 30, 0, 0, 3)]]);
        s.settings[0].links = vec![(1, far)];
        let mut g = open(&s);
        g.declare(0, travel(1));
        assert!(g.here(0).count() == 0 && g.here(1).count() == 0 && g.world.place(0) > 1);
        assert_eq!((next(&mut g), g.world.place(0)), (far, 1));
    }
}

/// Hits once for 1, and counts how often it is asked.
struct Counts(usize);
impl Players for Counts {
    fn decide(&mut self, _: &mut Game, who: usize) -> Act {
        if who == 1 {
            return WAIT;
        }
        self.0 += 1;
        act(Destroy, 1, 1)
    }
}

#[test]
fn zoomed_out_people_repeat_their_order() {
    for (scale, asked) in [(1, 10), (20, 10), (100, 2), (200, 1)] {
        let mut s = stage(vec![vec![c(5, 90, 1, 0, 1)], vec![c(5, 90, 0, 0, 1)]]);
        s.settings[0].scale = scale;
        s.limit = 199;
        let (mut g, mut players) = (known(&s), Counts(0));
        g.run(&mut players);
        assert_eq!((players.0, amount(&g, 1, 0)), (asked, 81), "how often people decide, not how strong they are");
    }
}
