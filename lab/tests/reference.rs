//! Saved questions and their answers. The answers were given by the engine
//! before this one, so they also prove that the move changed nothing. They may
//! only change together with a rule.
fn same(what: &str) {
    let at = |end: &str| std::fs::read_to_string(format!("{}/tests/reference/{what}{end}", env!("CARGO_MANIFEST_DIR"))).unwrap();
    assert!(lab::answer(what, &at(".json")).unwrap() == at(".out.json"), "{what}: the games have changed");
}

#[test]
fn games() {
    same("games");
}
#[test]
fn careers() {
    same("career");
}
#[test]
fn styles() {
    same("styles");
}
