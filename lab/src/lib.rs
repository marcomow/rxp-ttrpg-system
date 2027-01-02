//! The laboratory: asks the game big questions and counts the answers.
pub mod campaigns;
pub mod career;
pub mod hero;
pub mod job;
pub mod styles;

use serde::{Serialize, de::DeserializeOwned};
use std::sync::atomic::{AtomicUsize, Ordering};

/// Answers every question, on all processors. The order and the answers never
/// depend on how many there are.
pub fn ask<Q: Sync, A: Send>(questions: &[Q], answer: impl Fn(&Q) -> A + Sync) -> Vec<A> {
    let next = AtomicUsize::new(0);
    let work = || {
        let mut done = vec![];
        while let Some(q) = { let i = next.fetch_add(1, Ordering::Relaxed); questions.get(i).map(|q| (i, q)) } {
            done.push((q.0, answer(q.1)));
        }
        done
    };
    let workers = std::thread::available_parallelism().map_or(1, |n| n.get()).min(questions.len().max(1));
    let mut done: Vec<(usize, A)> = std::thread::scope(|s| {
        let all: Vec<_> = (0..workers).map(|_| s.spawn(work)).collect();
        all.into_iter().flat_map(|h| h.join().unwrap_or_else(|e| std::panic::resume_unwind(e))).collect()
    });
    done.sort_by_key(|d| d.0);
    done.into_iter().map(|d| d.1).collect()
}

fn questions<Q: DeserializeOwned>(text: &str) -> Result<Vec<Q>, String> {
    serde_json::from_str(text).map_err(|e| e.to_string())
}
fn answers<A: Serialize>(all: &[A]) -> Result<String, String> {
    serde_json::to_string(all).map_err(|e| e.to_string())
}

/// JSON in, JSON out: "games", "career", "campaigns" or "styles".
pub fn answer(what: &str, text: &str) -> Result<String, String> {
    match what {
        "games" => {
            let jobs = questions::<job::Job>(text)?.into_iter().enumerate().map(|(i, j)| {
                let (seed, games) = (j.seed, j.games);
                Ok((j.build().map_err(|e| format!("story {i}: {e}"))?, seed, games))
            }).collect::<Result<Vec<_>, String>>()?;
            answers(&ask(&jobs, |(ready, seed, games)| (0..*games).map(|i| ready.play(seed + i)).collect::<Vec<_>>()))
        }
        "career" => answers(&ask(&questions(text)?, career::career)),
        "campaigns" => answers(&ask(&questions(text)?, campaigns::campaigns)),
        "styles" => answers(&ask(&questions(text)?, styles::styles)),
        _ => Err(format!("unknown question {what:?}: games, career, campaigns or styles")),
    }
}

/// How many hero scenes (career), duels (styles) or campaigns it plays in a second,
/// always the same ones: the best of three tries.
pub fn speed(what: &str) -> u64 {
    let case = |seed: usize, ticks: i64| serde_json::json!({"common": 10, "special": 10, "cost": [3, 1, 2], "resources": 40,
        "team": 1 + seed % 5, "most": 1 + seed % 4, "heroes": 60, "seed": seed, "max_ticks": ticks, "players": "hero"});
    let all: Vec<_> = (0..200).map(|i| match what {
        "career" => serde_json::json!({"case": case(i, 1000), "steps": 10, "scenes": 15, "foes": 2, "mix": vec![1.0; 15], "size": [0.3, 1.0], "refill": 0.5}),
        "styles" => serde_json::json!({"case": case(i, 2000), "steps": 10, "ways": ["hunter:follows=0", "hunter:follows=0,takes"], "games": 40}),
        _ => serde_json::json!({"case": case(i, 15000), "xp": 400, "earn": 5, "difficulty": 5, "row": 3, "parties": 40}),
    }).collect();
    let text = serde_json::to_string(&all).unwrap();
    let played: f64 = match what {
        "career" => {
            let out: Vec<serde_json::Value> = serde_json::from_str(&answer(what, &text).unwrap()).unwrap();
            out.iter().flat_map(|l| l["ages"].as_array().unwrap()).map(|a| a["n"].as_f64().unwrap()).sum()
        }
        "styles" => 200.0 * 80.0,
        _ => {
            let out: Vec<Vec<serde_json::Value>> = serde_json::from_str(&answer(what, &text).unwrap()).unwrap();
            out.iter().flatten().map(|p| p["parties"].as_f64().unwrap()).sum()
        }
    };
    (0..3).map(|_| {
        let start = std::time::Instant::now();
        answer(what, &text).unwrap();
        (played / start.elapsed().as_secs_f64()) as u64
    }).max().unwrap()
}
