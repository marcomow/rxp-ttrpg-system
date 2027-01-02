# The rules as the simulator understands them

The default rules are `agreed` (`rxp/rules.py`), in line with the rules document as of 27 December 2026. `first_clock` is what the campaign generator, the table and the experiments of 26 December were made with; they still use it and need retuning. `as_written` is older still (`docs/FINDINGS.md`). Where the sections below differ from this list, the list counts:

- An action takes whole units of its speed. Recovery comes once, when it lands, with no time unit of its own.
- Within a tick: declared Resources land, zero is checked, recovery is applied.
- A hit on the characteristic in use drains the committed Resources first; the action lands with the rest, or fails.
- First goes who has more Resources in total, then more speed in total, then a coin.
- Sources don't refill. What moves keeps its type. A gift arrives 1:1; in a trade a wrong type buys half and everything else buys 1:1.
- Stealing removes what harm would, takes twice as long, and everything it removes goes to the thief.
- The first strike at something whose type you don't know is a perception.
- A type you lack opens a characteristic with everything else at 0.
- The type table is an input (`table`, `type_table()`). Rare acts on rare at its own multiplier, and between rare and everything else it is one over that, both ways. The default is 5, agreed 27 December 2026 after these tests (`python -m rxp.rare_567`, 20 seconds; with every challenge a share of the party, three to five heroes, against one foe or one each, `python -m rxp.share_experiments`; with heroes who play less well, `python -m rxp.skill_experiments`).
- Assumed: a whole characteristic (an item) can change hands with all its properties.
- Assumed: an action aimed at a characteristic that is already empty fails and costs nothing.

`python -m rxp.leveling_experiments` (3 minutes) looks for fair prices: a step costs base x coefficient x the value the property reaches (the prices in `rxp/build.py` are older and no longer apply). Heroes are made in `fast/src/workshop.rs`.

`python -m rxp.survey_experiments` (20 minutes) varies 16 numbers at once, every price and every kind of adventure, and shows
which of them matter; `python -m rxp.duel_formula` checks a formula for duels against the engine. Because a step costs the value
it reaches, heroes split their XP in nearly the same way whatever the prices are. A price only decides how high a value gets, and
values grow with the square root of the XP, so the ratios between them stay the same at every size of hero.

`python -m rxp.growth_experiments` (a minute) lets heroes live through 30 scenes, in even mixes of all 15 kinds, and grow from the XP they earn, to find the
prices that give about one improvement per scene; `python -m rxp.used_experiments` does the same for other ways to earn XP.

`rxp/heroes.py` holds heroes who know only what they saw. `python -m rxp.steal_experiments` (10 seconds) compares the gift and stealing rules, `python -m rxp.parry_experiments` (40 seconds) weakness-only trade, stealing at speed minus level and blows that parry each other. In a trade the payer pays in full and the seller keeps all of it; a parry is only between two who strike each other, and compares effects after types.

Source: the rules document, "TTRPG system rules", as of 26 December 2026. The simulator covers the base game only (level 0). Opacity and degradation are expansions (level 1) and are not in it.

## A tick

1. Sources whose clock is due refill.
2. Actions due on this tick land, in initiative order (then the higher total of Resources, then a coin toss).
3. Any entity with no Resources left is out for good.
4. The actors whose actions landed recover.
5. Goals are checked.
6. Whoever is idle declares the next action.

## An action

| Step | Formula |
|---|---|
| Lands after | `put ÷ speed`, rounded up, times the setting's scale |
| Really spent | `min(put, what is left in the pool when it lands)` |
| Harm done | `spent × type multiplier`, rounded down, at most what the target's pool holds |
| Recovered | `fixed + die` once per its own unit of time, counting all the time worked, at most what was spent (`as_written`: once per action) |
| XP | Resources lost after recovery, whether spent or taken by others |
| Perception | succeeds when `spent × type multiplier ≥ target's level` |

An advancement costs `new level × 10` XP, three times that for fixed recovery.

The document's two XP options (5 XP per lost Resource with level × 10, or 1 XP with level × 2) are the same speed: both need 2 lost Resources per level. The worked example (1 XP per Resource, with level × 10) is five times slower. The simulator uses the worked example.

## Types

Five base types in a ring. Each is strong (×2) against the next two and weak (×½) against the other two:

physical → economic → social → psychological → supernatural → physical

| Attacker ↓ Target → | physical | economic | social | psychological | supernatural | common | key |
|---|---|---|---|---|---|---|---|
| physical | 2 | 2 | 2 | ½ | ½ | 2 | ½ |
| economic | ½ | 2 | 2 | 2 | ½ | 2 | ½ |
| social | ½ | ½ | 2 | 2 | 2 | 2 | ½ |
| psychological | 2 | ½ | ½ | 2 | 2 | 2 | ½ |
| supernatural | 2 | 2 | ½ | ½ | 2 | 2 | ½ |
| common | ½ | ½ | ½ | ½ | ½ | 1 | ½ |
| key | 2, or ½ in "key" mode | same | same | same | same | same | 2 |

The order of the ring is a guess. Same type is ×2 because the document's mage opens a magic lock of 15 for 7 or 8. "Key" is a working name for the plot type.

Trades use their own prices: common 1, base types 2, key 4. So one coin buys two spoons.

## Gifts and trades (agreed 26 December 2026)

What changes hands is moved, not used up. Only what is used up gives recovery and XP. Since 27 December it also keeps its type: a gift arrives 1:1 in a characteristic of its own type, or opens one. (Before, a gift turned into the type it landed in, and a weak type lost half on the way; `GIFTS_CONVERT` repeats the trials made with that.) It doesn't matter who is in which group.

## Choices the document leaves open

Each is a switch in `rxp/rules.py`. "As written" is what is agreed, read literally, "proposed" closes the holes in [FINDINGS.md](FINDINGS.md). Nothing in "proposed" has been agreed beyond that.

| Question | As written | Proposed |
|---|---|---|
| Does type act on effect or on recovery? The document says recovery, but its lock example only works on effect. | effect | effect |
| Which pool does harm hit? | attacker chooses | attacker chooses, the excess carries on |
| Can a gift bring more than selling would? | yes, spoons given into the plot type | no |
| Is there a full mark? | no | yes |
| Is the plot type strong against everything? | yes | only against its own kind |

Also assumed:

- An entity does one action at a time.
- Ten micro ticks to a tick, ten ticks to a macro tick, one clock everywhere. Scenarios are written per tick. Zoomed out, an entity repeats its last order; `--fine <setting>` zooms a setting in to micro ticks.
- Entities with goals play themselves. Every other entity is negative, positive or neutral, and chance or turn order picks the victim.
- Trades earn no XP.
- Interacting reveals the type for free. The document says the actor pays for that perception.
- Sources refill by the clock (from the project's notes, not yet a rule).
- When an entity holds only one Resource, scripted players keep it rather than go out.

## How the experiments are made

Each comparison runs over the same 100 random sheets (12 to 36 Resources, speed 1 to 6, fixed recovery 0 to 3, die none to d6, level 1 to 3), so it doesn't hang on one lucky set of numbers. A draw counts as half a win. The players are simple scripts, not people.

## Take, give, destroy, reveal (27 December 2026, 21:56 UTC)

`rules.EFFORT` is the rule as agreed: giving and trading take effort like taking and destroying do, effort times
type is how much goes over, and only what leaves the world gives XP. Both engines have it (`tests/test_fast.py`
holds them against each other). In the code the four keep their older names: steal, gift, harm, perceive. All of
`fast/src/workshop.rs` plays by it now, so running `growth_experiments` or `used_experiments` again gives slightly
other numbers than the saved results wherever somebody gives.

Agreed 2 January 2027: effort divided by speed, rounded up, times 1 to give, 2 to destroy or reveal, 4 to take
(`TIMES` in `rxp/rules.py`, `Times` in `fast/src/spec.rs`). Before that taking was 2 and the rest 1; results saved
until then were made so, and `effort_experiments.py` still asks for those times where it compares them.

`rxp/effort_experiments.py` tests it, `results/effort-*.json` holds the results. Assumptions, not rules: trades go
one for one; what a hero took isn't kept after a scene; 25 to 100 % of what is missing comes back between scenes
(`rest` varies this from nothing to everything); players give with one tick's effort at a time; they never study
anything longer than one tick.
