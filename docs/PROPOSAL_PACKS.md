# packs, and everything at once

**Status: agreed on 26 December 2026: one action with one characteristic at a time, and a pack is one entity with one big characteristic.** Packs whose members all act were tested and not taken.

## A pack as one entity

**What the rules assume.** The rules doc never says it in one sentence, but it works with one action at a time per entity: the actor "then picks the next action", and a mage who wants to block has to drop the spell. Speed and recovery belong to the characteristic. The simulator assumes one action at a time too. So a pack whose members all act is an exception that has to be written down.

One hero (30) against goblins of 5; share won by the hero (1,000 games):

| Goblins | 5 | 6 | 8 |
|---|---|---|---|
| separate, on one side | 100% (8 left) | 0% | 0% |
| pack, every characteristic acts | 51% (4 left) | 0% | 0% |
| pack, one characteristic at a time | 100% (28 left) | 100% | 100% |
| pack, one big characteristic | 100% (9 left) | 52% | 0% |
| separate, each negative to all | 100% (24 left) | 100% | 100% |

- Written as one entity under today's rule, a pack is harmless.
- If every characteristic acts, it matches separate goblins closely, slightly stronger.
- The cheapest way to write it is one big characteristic: 25 Resources, speed 5. One line on the sheet, no new rule, nearly the same fight.
- Separate negative goblins do turn on each other, as feared.
- If heroes could also use all characteristics at once, two characteristics as fast as one would win every fight. So it must stay a property of packs.

## By stance

Pack of 5, every characteristic acts:

| | hero attacks: hero left (of 30) | goblins left (of 25) | hero just stands there |
|---|---|---|---|
| negative | 4, survives half the time | 4 | hero dies |
| neutral, leaves below 3/4 | 22 | 5 | nothing happens |
| neutral, leaves below half | 18 | 0 | nothing happens |
| neutral, never leaves | 15 | 0 | nothing happens |

The stance alone is enough to run it. But "defend, then leave when losing" only saves anybody if they leave early: leaving takes ticks, and they can be hit meanwhile.

**Shepherds need no "towards whom".** With the goal "keep at least one sheep" they fight whoever takes sheep and leave the heroes alone: heroes win, no shepherd dies. Negative shepherds: heroes win, all three die.

## Everything at once

`python -m rxp.together_experiments`. Alone = each trial on the agreed rules. Together = gift rule, goals, stances, packs, speed and recovery as rates.

Which test had what before this:
- The gift rule was under everything since it was agreed. Goals and the farmers were first tested without rates. The storm, the shepherds and the daughter already ran with rates. Packs and the campaign generator ran **without** rates and goals; the first day's questions ran with none of it.

These numbers had packs whose members all act, which was not taken. The generator now uses one big characteristic; its current numbers are in PROPOSAL_CAMPAIGNS.md.

What changed:
- **Campaigns get much harder.** Tuned without the additions, 71% won; the same campaigns with everything on, 22%. Tuned again with everything on: 62% where 70% was asked, typical miss 9 points instead of 4.
- **Time finally costs something**, because the last enemy has a goal and comes to town. Half the distance: 99% won. Before, distance changed nothing. Rest still changes nothing.
- **Farmers:** five now win against the big dragon as before, three no longer do. Running home when one dies still stops five, but not ten.
- **Full speed is no longer the best plan.** One full-speed blow per tick beat small careful actions 90% of the time; with rates it wins 43%. Many small, quick actions use the same flow and land sooner. Big slow ones still lose every time.
- Goblins, being surrounded, prices of advancement (speed is still the best buy, 92%) and the daughter: unchanged.
- **Persuasion** needed a fix in the simulator: with rates, two heroes persuading one farmer could hurt them after they had already agreed.
