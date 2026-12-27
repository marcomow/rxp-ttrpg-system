# Rxp

A tabletop role-playing system where everything is an entity made of typed characteristics that hold Resources. This repository holds the simulator that tests its rules.

- [docs/MODEL.md](docs/MODEL.md): the rules as the simulator understands them, with every open question marked
- [docs/FINDINGS.md](docs/FINDINGS.md): what the first batches showed

## Run it

Python 3.10 or later, no other packages (`pytest` for the tests).

```
python -m pytest                                        # the rules document's own examples, as tests
python -m rxp run scenarios/five_villages.json          # one game, told tick by tick
python -m rxp batch scenarios/five_villages.json --games 10000 --rules proposed
python -m rxp batch scenarios/five_villages.json --set level_guards=true
python -m rxp run scenarios/mayors_daughter.json --fine forest   # micro ticks in the forest
python -m rxp budget scenarios/five_villages.json       # Resources per type in each setting
python -m rxp experiments                               # the standard balance questions
```

Games run in parallel on all processor cores. The same scenario, rules and seed always give the same game, so any odd result can be replayed.

## Write a scenario

A scenario is a JSON file with `settings`, `entities`, `goals` and an `end` goal. See `scenarios/`. A goal can need other goals (`needs`), any number of them (`any_of`), and conditions on entities (`["Lock", "ward", "<=", 3]`).

`policy` says who decides for an entity: `passive`, `source`, `quest`, `tempo`, `patient`, `heavy`, `allin`, `random`, `smart`, `afflict:<name>`.

## Let a person or an AI agent play

```
python -m rxp play scenarios/mayors_daughter.json --rules proposed --seed 7 --seat Hero --decisions my_choices.json
```

It prints what that character may know and which actions exist. Add the choice to `my_choices.json` (a JSON list) and run it again. The engine enforces the rules; the player only chooses. `sessions/` has recorded games.

`python -m rxp.table DIR` runs a whole session for a group, with talk, reasons and a full transcript. [The first three](sessions/first-table/README.md) were played by AI agents at difficulty 2, 5 and 9.

## Trials of 27 December 2026

Gifts that ignore types, stealing, and heroes who know only what they saw: `python -m rxp.steal_experiments` (10 seconds). [What changed in the model](docs/MODEL.md).

## Agreed on 26 December 2026, with their tests

[Goals for special entities](docs/PROPOSAL_GOALS.md): villains play themselves toward a goal, everybody else follows a fixed nature. `python -m rxp.goal_experiments` (about 15 seconds).

[Ticks as a resolution, and three stances](docs/PROPOSAL_TICKS.md): speed and recovery as rates with a unit; goal-less entities are negative, positive or neutral. `python -m rxp.rate_experiments` (about 40 seconds).

[A campaign from one dial and a theme](docs/PROPOSAL_CAMPAIGNS.md): `python -m rxp campaign --difficulty 5 --theme dragon`. [Packs, and everything at once](docs/PROPOSAL_PACKS.md): `python -m rxp.together_experiments` (about 3 minutes).

## The fast engine

`fast/` holds the simulator in Rust: the agreed rules, any type table, and the
scripted heroes, foes and beds. Build it once with

    cargo build --release --manifest-path fast/Cargo.toml

From then on every batch uses it wherever it can play the case, and Python for
the rest (older rule variants, older policies, transcripts). For the same
scenario and seed both engines play exactly the same game; `tests/test_fast.py`
checks that. A new way for heroes to play may exist in Rust only.
