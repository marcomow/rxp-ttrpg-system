//! Stories written as JSON: read one, play it a number of times, write down what
//! happened. A field or a policy the lab doesn't know is an error, never ignored.
use campaign::{Condition, Target};
use entities::{Characteristic, Entity};
use game::{Cast, Deed, End, Game, NEGATIVE, PARTY, SOURCE, Story};
use interactions::Times;
use players::{Brain, Policy, Scripts};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
use types::Table;
use world::Setting;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Job {
    spec: Spec,
    /// The type table: [type of the effort, type it works on, multiplier].
    table: Vec<(String, String, f64)>,
    #[serde(default)]
    pub seed: u64,
    pub games: u64,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Spec {
    #[serde(default)]
    settings: Vec<SettingIn>,
    entities: Vec<EntityIn>,
    #[serde(default)]
    goals: Vec<GoalIn>,
    end: Option<String>,
    #[serde(default = "thousand")]
    max_ticks: i64,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct SettingIn {
    name: String,
    #[serde(default)]
    links: serde_json::Map<String, serde_json::Value>,
    #[serde(default = "one")]
    scale: i64,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct EntityIn {
    name: String,
    side: Option<String>,
    #[serde(default = "here")]
    setting: String,
    #[serde(default = "thing")]
    policy: String,
    chars: Vec<CharIn>,
    #[serde(default)]
    accepts: Vec<String>,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct CharIn {
    name: String,
    r#type: String,
    amount: i64,
    #[serde(default)]
    fixed: i64,
    #[serde(default)]
    variable: i64,
    #[serde(default)]
    speed: i64,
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
fn thousand() -> i64 { 1000 }
fn one() -> i64 { 1 }
fn here() -> String { "here".into() }
fn thing() -> String { "thing".into() }

/// A story ready to play, with the names people know it by.
pub struct Ready {
    pub story: Story,
    pub policies: Vec<Policy>,
    names: Vec<String>,
    sides: Vec<String>,
}

fn find<'a>(what: &str, name: &str, mut all: impl Iterator<Item = &'a String>) -> Result<usize, String> {
    all.position(|n| n == name).ok_or_else(|| format!("unknown {what} {name:?}"))
}
/// The number of a name; a new one gets the next.
fn number(all: &mut Vec<String>, name: &str) -> usize {
    all.iter().position(|n| n == name).unwrap_or_else(|| {
        all.push(name.into());
        all.len() - 1
    })
}

impl Job {
    pub fn build(self) -> Result<Ready, String> {
        let s = self.spec;
        let mut kinds = vec![];
        for (a, b, _) in &self.table {
            number(&mut kinds, a);
            number(&mut kinds, b);
        }
        let mut cells = vec![f64::NAN; kinds.len() * kinds.len()];
        for (a, b, m) in &self.table {
            cells[number(&mut kinds, a) * kinds.len() + number(&mut kinds, b)] = *m;
        }
        let table = Table::new(kinds.len(), cells)?;

        let mut places = s.settings;
        if places.is_empty() {
            places.push(SettingIn { name: here(), links: serde_json::Map::new(), scale: 1 });
        }
        let place = |n: &str| find("setting", n, places.iter().map(|p| &p.name));
        let settings = places.iter().map(|p| Ok(Setting { name: p.name.clone(), scale: p.scale,
            links: p.links.iter().map(|(to, far)| Ok((place(to)?, far.as_i64().ok_or("a link needs a whole number of micro ticks")?))).collect::<Result<_, String>>()? })).collect::<Result<Vec<_>, String>>()?;

        let names: Vec<String> = s.entities.iter().map(|e| e.name.clone()).collect();
        let who = |n: &str| find("entity", n, names.iter());
        let what = |e: usize, n: &str| find("characteristic", n, s.entities[e].chars.iter().map(|c| &c.name));
        let goal = |n: &str| find("goal", n, s.goals.iter().map(|g| &g.name));

        let mut sides = vec![String::new(); 3];
        (sides[PARTY], sides[SOURCE], sides[NEGATIVE]) = ("party".into(), "source".into(), "negative".into());
        let (mut called, mut cast, mut policies) = (vec![], vec![], vec![]);
        for (i, e) in s.entities.iter().enumerate() {
            let list = e.chars.iter().map(|c| Ok(Characteristic {
                fixed: c.fixed, variable: c.variable, speed: c.speed,
                ..Characteristic::new(number(&mut called, &c.name), find("type", &c.r#type, kinds.iter())?, c.amount)
            })).collect::<Result<Vec<_>, String>>()?;
            let (kind, arg) = e.policy.split_once(':').unwrap_or((&e.policy, ""));
            let policy = match (kind, arg.split('/').collect::<Vec<_>>().as_slice()) {
                ("thing", [""]) => Policy::Thing,
                ("source", [""]) => Policy::Source(None),
                ("source", [g]) => Policy::Source(Some(goal(g)?)),
                ("cures", [g, item, t, into]) =>
                    Policy::Cures { target: goal(g)?, item: what(i, item)?, who: who(t)?, into: what(who(t)?, into)? },
                _ => Policy::Brain(Brain::parse(&e.policy)?),
            };
            cast.push(Cast {
                side: number(&mut sides, e.side.as_ref().unwrap_or(&e.name)), setting: place(&e.setting)?,
                full: list.iter().map(|c| c.amount).collect(), entity: Entity::new(list), acts: policy.acts(),
                sells: e.accepts.iter().filter_map(|a| what(i, a).ok()).collect() });
            policies.push(policy);
        }

        let mut targets = vec![];
        for g in &s.goals {
            let conditions = g.conditions.iter().map(|(e, c, op, value)| {
                let least = match op.as_str() { ">=" => true, "<=" => false, _ => return Err(format!("unknown comparison {op:?}")) };
                Ok(Condition { who: who(e)?, what: what(who(e)?, c)?, least, value: *value })
            }).collect::<Result<Vec<_>, _>>()?;
            let needs = g.needs.iter().map(|n| goal(n)).collect::<Result<Vec<_>, _>>()?;
            targets.push(Target { name: g.name.clone(), conditions, any_of: g.any_of.unwrap_or(needs.len()), needs });
        }
        let end = s.end.as_ref().map(|n| goal(n)).transpose()?;
        Ok(Ready { story: Story { table, times: Times::default(), settings, cast, targets, end, limit: s.max_ticks }, policies, names, sides })
    }
}

#[derive(Serialize)]
pub struct Outcome {
    end: &'static str,
    winner: Option<String>,
    ticks: i64,
    /// Resources left, by side.
    left: BTreeMap<String, i64>,
    lost: BTreeMap<String, i64>,
    spent: BTreeMap<String, i64>,
    goals: BTreeMap<String, Option<i64>>,
    recovered: i64,
    did: Vec<(String, &'static str, i64)>,
}

impl Ready {
    pub fn play(&self, seed: u64) -> Outcome {
        let mut g = Game::new(&self.story, seed);
        let end = g.run(&mut Scripts::new(&self.policies));
        let movers: Vec<usize> = (0..g.who.len()).filter(|&e| self.story.cast[e].acts).collect();
        let mut left = BTreeMap::new();
        for &e in &movers {
            *left.entry(self.sides[g.who[e].side].clone()).or_default() += g.who[e].total();
        }
        let each = |f: fn(&game::Being) -> i64| movers.iter().map(|&e| (self.names[e].clone(), f(&g.who[e]))).collect();
        Outcome {
            end: match end { End::Goal => "goal", End::Defeat => "defeat", End::LastSide => "last_side", End::Time => "time", End::Stalemate => "stalemate" },
            winner: g.winner(end).map(|s| self.sides[s].clone()), ticks: g.time.now, left,
            lost: each(|b| b.lost), spent: each(|b| b.spent),
            goals: self.story.targets.iter().enumerate().map(|(i, t)| (t.name.clone(), g.progress.met(i))).collect(),
            recovered: g.recovered,
            did: movers.iter().flat_map(|&e| Deed::EACH.map(|d| (e, d))).filter(|&(e, d)| g.who[e].did[d as usize] > 0)
                .map(|(e, d)| (self.names[e].clone(), d.text(), g.who[e].did[d as usize])).collect(),
        }
    }
}
