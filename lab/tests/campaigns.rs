//! Whole campaigns, from character creation to the end of the last one.
use lab::campaigns::{Campaigns, Played, campaigns};
use serde_json::json;

fn question(difficulty: i64, team: i64, most: i64, seed: i64) -> Campaigns {
    serde_json::from_value(json!({
        "case": {"common": 10, "special": 10, "cost": [3, 1, 2], "resources": 40, "team": team, "most": most, "seed": seed,
                 "max_ticks": 15000, "players": "hero"},
        "xp": 400, "earn": 5, "difficulty": difficulty, "row": 3, "parties": 40})).unwrap()
}

#[test]
fn from_character_creation_to_the_last_campaign() {
    let all: Vec<(i64, Campaigns)> = (1..=5).flat_map(|team| (1..=4).flat_map(move |most|
        [1, 5, 10].map(|d| (d, question(d, team, most, 10 * team + most))))).collect();
    let out = lab::ask(&all, |(d, q)| (*d, campaigns(q)));
    let sum = |d: i64, f: fn(&Played) -> i64| out.iter().filter(|o| o.0 == d).map(|o| f(&o.1[0])).sum::<i64>() as f64;
    for (_, row) in &out {
        assert_eq!(row[0].parties, 40);
        for (a, b) in row.iter().zip(&row[1..]) {
            assert!(b.parties <= a.parties && b.heroes == a.heroes - a.died, "the dead stay dead");
        }
        assert!(row.iter().all(|p| p.won + p.out_of_time <= p.parties && p.died <= p.heroes));
    }
    let won = [1, 5, 10].map(|d| sum(d, |p| p.won) / sum(d, |p| p.parties));
    assert!(won[0] > won[1] && won[1] > won[2], "a higher difficulty is harder: {won:?}");
    assert!(sum(5, |p| p.steps) > 0.0, "and heroes grow from it");
}

#[test]
fn the_same_question_gives_the_same_answer() {
    let q = question(5, 3, 3, 1);
    assert_eq!(campaigns(&q), campaigns(&q));
}
