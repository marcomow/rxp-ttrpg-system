# Rxp

A tabletop role-playing system where everything is an entity: a container of characteristics that hold Resources. The rules are kept in a separate document; they are the intention. This repository is the implementation that tests them, in Rust, and has the same parts.

| Package | Answers |
|---|---|
| `modules/entities` | What is there? |
| `modules/types` | What works well on what? |
| `modules/interactions` | What does an action do? |
| `modules/time` | When does it happen? |
| `modules/knowledge` | Who knows what? |
| `modules/growth` | What do losses teach? |
| `modules/world` | Who is where, and what does each one want? |
| `modules/campaign` | What are we trying to reach, and how hard is it? |
| `connections` | What happens between modules: `SPEC.md`, one test per line |
| `game` | The loop that lets the modules work together |
| `players` | Scripted players, for measuring; not rules |
| `lab` | Asks big questions: single games, hero careers, whole campaigns |
| `dice` | The same seed always throws the same dice |

## Testing

    ./check          only what the current change needs
    ./check all      everything
    ./check speed    is it still as fast?

A change inside a module runs its own tests, the connections that touch it, and the whole games. If its contract changes, `./check --promise <module>` adds the modules that use it. The saved games in `lab/tests/reference` may only change together with a rule.

Numbers that aren't decided yet are parameters. Expansions will be switches, off by default.

The earlier Python version and the first Rust engine, their trials and results are on the branch `archive-python-2027-01-02`.
