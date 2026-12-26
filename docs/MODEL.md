# The rules as the simulator understands them

The default rules are `agreed` (`rxp/rules.py`): `as_written` plus one clock of micro ticks, with speed and recovery as rates. `docs/FINDINGS.md` was made with `as_written`, before that was agreed on 26 December 2026.

Source: the rules document, "TTRPG system rules", as of 26 December 2026. The simulator covers the base game only (level 0). Opacity and degradation are additional modules (level 1) and are not in it.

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

What changes hands is moved, not used up. Only what is used up gives recovery and XP. A gift arrives 1:1 at best; a weak type loses half on the way, and that half counts as used up. It doesn't matter who is in which group.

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
