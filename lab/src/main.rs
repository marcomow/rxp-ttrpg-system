//! lab games|career|campaigns|styles < questions.json > answers.json
//! lab speed career|campaigns|styles
use std::io::Read;

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let args: Vec<&str> = args.iter().map(|a| a.as_str()).collect();
    if let ["speed", what] = args[..] {
        println!("{}", lab::speed(what));
        return;
    }
    let mut text = String::new();
    std::io::stdin().read_to_string(&mut text).expect("reading the questions");
    match lab::answer(args.first().unwrap_or(&""), &text) {
        Ok(out) => print!("{out}"),
        Err(e) => {
            eprintln!("lab: {e}");
            std::process::exit(2);
        }
    }
}
