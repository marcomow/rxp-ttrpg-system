//! The games of the old engine (rules of 2 January 2027), kept as a reference
//! while the new core is built: same questions, byte for byte the same answers.
use std::io::Write;
use std::process::{Command, Stdio};

fn same(name: &str, args: &[&str]) {
    let at = |end: &str| format!("{}/tests/reference/{name}{end}", env!("CARGO_MANIFEST_DIR"));
    let mut p = Command::new(env!("CARGO_BIN_EXE_rxp-fast")).args(args)
        .stdin(Stdio::piped()).stdout(Stdio::piped()).spawn().unwrap();
    p.stdin.take().unwrap().write_all(&std::fs::read(at(".json")).unwrap()).unwrap();
    let out = p.wait_with_output().unwrap();
    assert!(out.status.success());
    assert!(out.stdout == std::fs::read(at(".out.json")).unwrap(), "{name}: the games have changed");
}

#[test]
fn games() {
    same("games", &[]);
}
#[test]
fn careers() {
    same("career", &["career"]);
}
#[test]
fn styles() {
    same("styles", &["styles"]);
}
