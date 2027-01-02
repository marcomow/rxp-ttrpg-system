//! Every line of SPEC.md has its test, and every test its line.
use std::collections::BTreeSet;

#[test]
fn the_spec_and_the_tests_say_the_same() {
    let root = env!("CARGO_MANIFEST_DIR");
    let (mut lines, mut file) = (BTreeSet::new(), String::new());
    for line in std::fs::read_to_string(format!("{root}/SPEC.md")).unwrap().lines() {
        if let Some(pair) = line.strip_prefix("## ") {
            file = pair.to_lowercase().replace(" and ", "_");
        } else if let Some(rest) = line.strip_prefix("- `") {
            assert!(lines.insert((file.clone(), rest.split('`').next().unwrap().to_string())), "twice: {line}");
        }
    }
    let mut tests = BTreeSet::new();
    for f in std::fs::read_dir(format!("{root}/tests")).unwrap() {
        let path = f.unwrap().path();
        let name = path.file_stem().unwrap().to_str().unwrap().to_string();
        let text = std::fs::read_to_string(&path).unwrap();
        for part in text.split("#[test]\nfn ").skip(1).filter(|_| name != "spec") {
            tests.insert((name.clone(), part.split('(').next().unwrap().to_string()));
        }
    }
    assert!(!lines.is_empty());
    assert_eq!(lines, tests);
}
