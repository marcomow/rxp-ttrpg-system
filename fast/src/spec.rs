//! What comes in: the same scenario dicts the Python version takes. A field or
//! a policy this engine doesn't know is an error, never silently ignored.
use serde::Deserialize;
use serde_json::{Map, Value};
use std::collections::HashMap;

pub type Name = usize;

/// Every name used in a scenario gets a number.
#[derive(Clone, Default)]
pub struct Names {
    list: Vec<String>,
    index: HashMap<String, Name>,
}

impl Names {
    pub fn id(&mut self, s: &str) -> Name {
        if let Some(&i) = self.index.get(s) {
            return i;
        }
        self.list.push(s.to_string());
        self.index.insert(s.to_string(), self.list.len() - 1);
        self.list.len() - 1
    }
    pub fn text(&self, n: Name) -> &str {
        &self.list[n]
    }
    pub fn len(&self) -> usize {
        self.list.len()
    }
}

#[derive(Deserialize)]
pub struct Input {
    pub workers: Option<usize>,
    pub jobs: Vec<Job>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Job {
    spec: SpecIn,
    /// The type table: [acting type, target type, multiplier].
    table: Vec<(String, String, f64)>,
    /// Before 27 December 2026, 15:36 UTC a gift turned into the type it landed in.
    #[serde(default)]
    gifts_convert: bool,
    #[serde(default)]
    effort: bool,
    #[serde(default)]
    pub seed: u64,
    pub games: u64,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct SpecIn {
    #[serde(default)]
    settings: Vec<SettingIn>,
    entities: Vec<EntityIn>,
    #[serde(default)]
    goals: Vec<GoalIn>,
    end: Option<String>,
    #[serde(default = "thousand")]
    max_ticks: i64,
    #[serde(default)]
    #[allow(dead_code)]
    clock: Option<String>,
}

fn thousand() -> i64 {
    1000
}
fn one() -> i64 {
    1
}
fn ten() -> i64 {
    10
}
fn here() -> String {
    "here".into()
}
fn passive() -> String {
    "passive".into()
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct SettingIn {
    name: String,
    #[serde(default)]
    links: Map<String, Value>,
    #[serde(default = "one")]
    scale: i64,
    #[serde(default)]
    #[allow(dead_code)]
    flavor: String,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct EntityIn {
    name: String,
    side: Option<String>,
    #[serde(default = "here")]
    setting: String,
    #[serde(default = "passive")]
    policy: String,
    chars: Vec<CharIn>,
    #[serde(default)]
    accepts: Vec<String>,
    scale: Option<i64>,
    on: Option<String>,
    #[serde(default = "one")]
    count: i64,
    #[serde(default)]
    #[allow(dead_code)]
    flavor: String,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct CharIn {
    name: String,
    r#type: String,
    amount: i64,
    #[serde(default = "one")]
    level: i64,
    #[serde(default)]
    fixed: i64,
    #[serde(default)]
    variable: i64,
    #[serde(default = "one")]
    speed: i64,
    full: Option<i64>,
    #[serde(default = "ten")]
    per: i64,
    #[serde(default)]
    #[allow(dead_code)]
    flavor: String,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct GoalIn {
    name: String,
    #[serde(default)]
    conditions: Vec<(String, String, String, i64)>,
    #[serde(default)]
    needs: Vec<String>,
    any_of: Option<usize>,
}

#[derive(Clone)]
pub struct Char {
    pub name: Name,
    pub kind: usize,
    pub amount: i64,
    pub level: i64,
    pub fixed: i64,
    pub variable: i64,
    pub speed: i64,
    pub full: i64,
    pub per: i64,
    /// Taken by others so far; everybody can see that.
    pub hurt: i64,
}

#[derive(Clone)]
pub struct Setting {
    pub name: String,
    pub links: Vec<(usize, i64)>,
    pub scale: i64,
}

#[derive(Clone)]
pub struct Condition {
    pub who: usize,
    pub what: Name,
    /// true: "at least", false: "at most"
    pub least: bool,
    pub value: i64,
}

#[derive(Clone)]
pub struct Goal {
    pub name: String,
    pub conditions: Vec<Condition>,
    pub needs: Vec<usize>,
    pub any_of: usize,
}

#[derive(Clone)]
pub struct Brain {
    pub steals: bool,
    pub leaves: bool,
    pub follows: bool,
    pub trades: bool,
    pub rests: bool,
    pub harms: bool,
    pub sees_all: bool,
    pub greed: f64,
    /// How often it takes any of its options instead of the best (Rust only).
    pub slips: f64,
    /// How much a Resource counts that a friend gets in a fight (Rust only).
    pub helps: f64,
}

#[derive(Clone)]
pub enum Policy {
    Passive,
    Source,
    Brain(Brain),
    /// Once a goal is met: hands a whole item to the weakest hero there.
    HandsOver { goal: usize, item: Name },
    /// Once a goal is met: spends its own item on somebody.
    Cures { goal: usize, item: Name, who: usize, into: Name },
}

pub struct Entity {
    pub name: String,
    pub side: Name,
    pub setting: usize,
    pub policy: Policy,
    pub chars: Vec<Char>,
    pub accepts: Vec<Name>,
    pub scale: Option<i64>,
    pub on: Option<usize>,
}

/// How many times effort / speed each interaction lasts.
#[derive(Deserialize, Clone)]
#[serde(deny_unknown_fields, default)]
pub struct Times {
    pub take: f64,
    pub destroy: f64,
    pub give: f64,
    pub reveal: f64,
    /// Counted in micro ticks, so that one tick can be halved. Otherwise rounded
    /// up to whole ticks.
    pub micro: bool,
}
impl Default for Times {
    fn default() -> Self {
        Times { take: 4.0, destroy: 2.0, give: 1.0, reveal: 2.0, micro: false }
    }
}
impl Times {
    /// Before giving took effort.
    fn before() -> Self {
        Times { take: 2.0, destroy: 1.0, give: 1.0, reveal: 1.0, micro: false }
    }
}

pub struct Spec {
    pub names: Names,
    pub kinds: Vec<String>,
    pub table: Vec<f64>,
    pub gifts_convert: bool,
    /// Since 27 December 2026, 21:56 UTC: giving and trading take effort too.
    pub effort: bool,
    pub times: Times,
    pub settings: Vec<Setting>,
    pub entities: Vec<Entity>,
    pub goals: Vec<Goal>,
    pub end: Option<usize>,
    pub max_ticks: i64,
    pub party: Name,
    pub source: Name,
    pub negative: Name,
}

fn find<'a>(what: &str, name: &str, mut all: impl Iterator<Item = &'a str>) -> Result<usize, String> {
    all.position(|n| n == name).ok_or_else(|| format!("unknown {what} {name:?}"))
}

pub fn brain(name: &str) -> Result<Brain, String> {
    let (kind, rest) = name.split_once(':').unwrap_or((name, ""));
    let mut b = Brain { steals: true, leaves: kind == "hero", follows: kind == "hunter", trades: true,
                        rests: true, harms: true, sees_all: false, greed: 1.0, slips: 0.0, helps: 0.0 };
    for item in rest.split(',').filter(|s| !s.is_empty()) {
        let (k, v) = item.split_once('=').unwrap_or((item, ""));
        let v: f64 = if v.is_empty() { 0.0 } else { v.parse().map_err(|_| format!("bad switch {item:?}"))? };
        let on = v != 0.0;
        match k {
            "steals" => b.steals = on,
            "leaves" => b.leaves = on,
            "follows" => b.follows = on,
            "trades" => b.trades = on,
            "rests" => b.rests = on,
            "harms" => b.harms = on,
            "sees_all" => b.sees_all = on,
            "greed" => b.greed = v,
            "slips" => b.slips = v,
            "helps" => b.helps = v,
            _ => return Err(format!("unknown switch {k:?}")),
        }
    }
    Ok(b)
}

impl Job {
    pub fn build(self) -> Result<Spec, String> {
        let s = self.spec;
        let mut names = Names::default();
        let (party, source, negative) = (names.id("party"), names.id("source"), names.id("negative"));

        let mut kinds: Vec<String> = vec![];
        for (a, b, _) in &self.table {
            for t in [a, b] {
                if !kinds.contains(t) {
                    kinds.push(t.clone());
                }
            }
        }
        let mut table = vec![f64::NAN; kinds.len() * kinds.len()];
        for (a, b, m) in &self.table {
            let (i, j) = (kinds.iter().position(|k| k == a).unwrap(), kinds.iter().position(|k| k == b).unwrap());
            table[i * kinds.len() + j] = *m;
        }
        if table.iter().any(|m| m.is_nan() || *m <= 0.0) {
            return Err("the type table needs a multiplier above 0 for every pair of types".into());
        }

        let mut places = s.settings;
        if places.is_empty() {
            places.push(SettingIn { name: here(), links: Map::new(), scale: 1, flavor: String::new() });
        }
        let place = |n: &str| find("setting", n, places.iter().map(|p| p.name.as_str()));
        let mut settings = vec![];
        for p in &places {
            let mut links = vec![];
            for (to, far) in &p.links {
                links.push((place(to)?, far.as_i64().ok_or("a link needs a whole number of ticks")?));
            }
            settings.push(Setting { name: p.name.clone(), links, scale: p.scale });
        }

        let mut everybody = vec![];
        for e in &s.entities {
            for i in 0..e.count {
                everybody.push((if e.count == 1 { e.name.clone() } else { format!("{} {}", e.name, i + 1) }, e));
            }
        }
        let who = |n: &str| find("entity", n, everybody.iter().map(|(n, _)| n.as_str()));
        let goal = |n: &str| find("goal", n, s.goals.iter().map(|g| g.name.as_str()));

        let mut entities = vec![];
        for (name, e) in &everybody {
            let mut chars: Vec<Char> = vec![];
            for c in &e.chars {
                chars.push(Char {
                    name: names.id(&c.name),
                    kind: find("type", &c.r#type, kinds.iter().map(|k| k.as_str()))?,
                    amount: c.amount, level: c.level, fixed: c.fixed, variable: c.variable, speed: c.speed,
                    full: c.full.unwrap_or(c.amount), per: c.per, hurt: 0,
                });
            }
            let (kind, arg) = e.policy.split_once(':').unwrap_or((&e.policy, ""));
            let parts: Vec<&str> = arg.split('/').collect();
            let policy = match (kind, parts.as_slice()) {
                ("passive" | "neutral", [""]) => Policy::Passive,
                ("source" | "positive", [""]) => Policy::Source,
                ("hero" | "hunter", _) => Policy::Brain(brain(&e.policy)?),
                ("hands_over", [g, item]) => Policy::HandsOver { goal: goal(g)?, item: names.id(item) },
                ("cures", [g, item, t, into]) =>
                    Policy::Cures { goal: goal(g)?, item: names.id(item), who: who(t)?, into: names.id(into) },
                _ => return Err(format!("unknown policy {:?}", e.policy)),
            };
            entities.push(Entity {
                side: names.id(e.side.as_ref().unwrap_or(&e.name)),
                setting: place(&e.setting)?,
                policy, chars,
                accepts: e.accepts.iter().map(|a| names.id(a)).collect(),
                scale: e.scale.filter(|&n| n != 0),
                on: e.on.as_ref().map(|o| who(o)).transpose()?,
                name: name.clone(),
            });
        }

        let mut goals = vec![];
        for g in &s.goals {
            let mut conditions = vec![];
            for (n, c, op, v) in &g.conditions {
                let (n, c) = (who(n)?, names.id(c));
                if !entities[n].chars.iter().any(|x| x.name == c) {
                    return Err(format!("goal {}: no {:?} on {}", g.name, names.text(c), entities[n].name));
                }
                let least = match op.as_str() { ">=" => true, "<=" => false, _ => return Err(format!("unknown comparison {op:?}")) };
                conditions.push(Condition { who: n, what: c, least, value: *v });
            }
            let needs = g.needs.iter().map(|n| goal(n)).collect::<Result<Vec<_>, _>>()?;
            goals.push(Goal { name: g.name.clone(), conditions, any_of: g.any_of.unwrap_or(needs.len()), needs });
        }
        let end = s.end.as_ref().map(|n| goal(n)).transpose()?;
        Ok(Spec { names, kinds, table, gifts_convert: self.gifts_convert, effort: self.effort, times: if self.effort { Times::default() } else { Times::before() }, settings, entities, goals, end, max_ticks: s.max_ticks, party, source, negative })
    }
}
