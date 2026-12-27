//! Plays many games at once. Jobs come in as JSON on stdin; for each job a list
//! with one result per game goes out on stdout. Game i of a job uses seed
//! `seed + i`, so the number of workers never changes a result.
mod engine;
mod players;
mod rng;
mod spec;
mod workshop;

use engine::{Game, Outcome};
use std::io::{Read, Write};
use std::sync::atomic::{AtomicUsize, Ordering};

/// Games a worker takes at a time.
const CHUNK: u64 = 50;

fn main() {
    let mut text = String::new();
    std::io::stdin().read_to_string(&mut text).expect("reading the jobs");
    let answer = match std::env::args().nth(1).as_deref() {
        Some("workshop") => workshop(&text, workshop::run),
        Some("worth") => workshop(&text, workshop::worth),
        Some("live") => workshop(&text, workshop::live),
        Some("career") => workshop(&text, workshop::career),
        Some("styles") => workshop(&text, workshop::styles),
        Some("duel") => workshop(&text, workshop::duel),
        _ => play(&text),
    };
    match answer {
        Ok(out) => std::io::stdout().write_all(&out).expect("writing the results"),
        Err((code, e)) => {
            eprintln!("rxp-fast: {e}");
            std::process::exit(code);
        }
    }
}

/// One answer per question, see workshop.rs.
fn workshop<Q, A>(text: &str, ask: fn(&Q) -> A) -> Result<Vec<u8>, (i32, String)>
where Q: serde::de::DeserializeOwned + Sync, A: serde::Serialize + Send {
    let cases: Vec<Q> = serde_json::from_str(text).map_err(|e| (2, e.to_string()))?;
    let next = AtomicUsize::new(0);
    let workers = std::thread::available_parallelism().map_or(1, |n| n.get());
    let mut done: Vec<(usize, A)> = std::thread::scope(|s| {
        let all: Vec<_> = (0..workers).map(|_| s.spawn(|| {
            let mut done = vec![];
            loop {
                let i = next.fetch_add(1, Ordering::Relaxed);
                let Some(case) = cases.get(i) else { return done };
                done.push((i, ask(case)));
            }
        })).collect();
        all.into_iter().map(|h| h.join().map_err(|_| (3, "a fight broke the rules, see above".to_string())))
            .collect::<Result<Vec<_>, _>>().map(|v| v.into_iter().flatten().collect())
    })?;
    done.sort_by_key(|d| d.0);
    serde_json::to_vec(&done.into_iter().map(|d| d.1).collect::<Vec<_>>()).map_err(|e| (3, e.to_string()))
}

/// Error 2: a scenario this engine can't play. Error 3: something went wrong in a game.
fn play(text: &str) -> Result<Vec<u8>, (i32, String)> {
    let input: spec::Input = serde_json::from_str(text).map_err(|e| (2, e.to_string()))?;
    let workers = input.workers.or_else(|| std::thread::available_parallelism().ok().map(|n| n.get())).unwrap_or(1);
    let mut jobs = vec![];
    for (i, job) in input.jobs.into_iter().enumerate() {
        let (seed, games) = (job.seed, job.games);
        jobs.push((job.build().map_err(|e| (2, format!("job {i}: {e}")))?, seed, games));
    }
    let chunks: Vec<(usize, u64, u64)> = jobs.iter().enumerate()
        .flat_map(|(j, &(_, seed, games))| (0..games).step_by(CHUNK as usize).map(move |a| (j, seed + a, seed + games.min(a + CHUNK))))
        .collect();
    let next = AtomicUsize::new(0);
    let work = || {
        let mut done: Vec<(usize, Vec<Outcome>)> = vec![];
        loop {
            let i = next.fetch_add(1, Ordering::Relaxed);
            let Some(&(j, from, to)) = chunks.get(i) else { return done };
            done.push((i, (from..to).map(|s| Game::new(&jobs[j].0, s).run()).collect()));
        }
    };
    let mut done: Vec<(usize, Vec<Outcome>)> = std::thread::scope(|s| {
        let all: Vec<_> = (0..workers.max(1)).map(|_| s.spawn(work)).collect();
        all.into_iter().map(|h| h.join().map_err(|_| (3, "a game broke the rules, see above".to_string())))
            .collect::<Result<Vec<_>, _>>().map(|v| v.into_iter().flatten().collect())
    })?;
    done.sort_by_key(|d| d.0);
    let mut out: Vec<Vec<Outcome>> = jobs.iter().map(|_| vec![]).collect();
    for (i, results) in done {
        out[chunks[i].0].extend(results);
    }
    serde_json::to_vec(&out).map_err(|e| (3, e.to_string()))
}
