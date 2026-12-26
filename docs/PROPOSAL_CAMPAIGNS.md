# a campaign from one dial and a theme

**Status: agreed on 26 December 2026 as a first version; in the rules doc.** The numbers below were made before the agreed rules were all switched on; see the end.

## The idea

The numbers come first, the names second. A campaign is a budget of negative, positive and neutral Resources, in proportion to the party, spread over settings: villages that can help, a sanctuary, an ambush on the road, a lair. The master sets **one dial** (how many campaigns out of ten the heroes lose) and picks a theme. Everything else has a default.

    python -m rxp campaign --danger 3 --theme dragon --party 3 --save my.json
    python -m rxp campaign --danger 3 --desk villages=4 --desk boss=1.2 --desk gifts=0.8

The second line is the mixing desk: `boss, ambush, troubles, gifts, rest, distance, villages, needed, luck`. Themes so far: dragon, plague, heist. A theme only changes names.

The tool drafts six campaigns, plays each, keeps the one that is on target with the best worst route, and prints a sheet: per setting, how much of what, with an easier and a harder number. About fifteen seconds.

**Not a railroad**: any 2 of 3 or 4 villages are enough, nothing is locked, and a lost village can be replaced by another.

## Does it land where the dial says?

30 campaigns, uneven parties of 2 to 4, replayed with 300 fresh games each:

| Asked: won | average won | typical miss | same, from a fixed table |
|---|---|---|---|
| 90% | 90% | 5 points | 24 |
| 70% | 70% | 8 | 31 |
| 50% | 48% | 9 | 37 |
| 30% | 28% | 8 | 35 |

So the campaign has to be played by the tool before the table plays it. Budgets alone are not enough: which types meet decides too much. From easy (80% won) to hard (20%) takes about 40% more negative Resources.

The players are one script. Same campaigns, danger 3: patient heroes 66%, heroes who rest late 70%, heroes who split up 18%, heroes who act at random 0%.

## More than one way through (danger 3, 24 campaigns)

- Two or more routes above a third: 100% of campaigns. Every route above a third: 38%.
- Best route 100%, worst 24%. Choosing the best of six drafts lifts the worst only to 28% once the dial is kept honest. **Not solved.** Part of the danger sits in choosing the wrong villages, not in the dice.
- One village lost and nothing done about it: 52%. Lost, and they look for another: 71%.
- Straight to the end without help: 27%. All villages: 86%.

## The mixing desk (danger 3, 72% as tuned)

| | a quarter less | a quarter more |
|---|---|---|
| last enemy | 88% | 37% |
| troubles in villages | 80% | 50% |
| ambush | 82% | 60% |
| gifts | 54% | 81% |
| rest, distance | 72% | 72% |

## With the agreed rules (the default since 26 December 2026)

One clock, rates, and a last enemy with a goal; troubles are one big characteristic. Ten campaigns, 150 fresh games each:

| Asked | Won | Typical miss | Worst route, average |
|---|---|---|---|
| 70% (danger 3) | 67% | 5 points | 12% |
| 50% (danger 5) | 46% | 7 points | 3% |

The dial holds. **The routes got more uneven**: with an enemy that comes to town, a slow or badly suited route is close to lost.

## Every route balanced on its own

Why routes failed (63 routes): the heroes ran out of time or Resources on the way. On the 11 weak ones (3% won), a road cut to 40% gave 77% and a trouble cut to 60% gave 76%; a doubled gift only 23%, a gift of the type that suits the last enemy 5%.

A second finding: **with exact numbers a route is nearly always won or nearly always lost.** One Resource tips it, so "70% won" meant that the heroes happened to pick a good road. The generator now looks at a band of strengths, about a fifth either way, and the master rolls once per campaign for how strong the negative and neutral side is. A saved scenario holds the middle strength only.

The generator eases a weak village (smaller trouble, richer gift) and does the opposite to a strong one, until all routes can bear the same threat. Roads stay as drawn: a long way becomes generous, a short one dangerous. Then it sets the dial again with fresh dice.

Six campaigns, 21 routes, fresh dice and strengths:

| Asked | Whole campaign | Typical miss | Worst route, average | Weakest route of all | Best route, average | Routes within 15 points |
|---|---|---|---|---|---|---|
| 70% | 71% | 4 points | 64% | 53% | 79% | 81% |
| 50% | 54% | 7 points | 39% | 27% | 65% | 52% |

For comparison, eight campaigns at 70% over the same kind of band without balancing: worst route 43% on average, the weakest 9%.

One campaign takes about 25 seconds. Scripted players only.

## One scale from 1 to 10

The dial and the roll are one thing: the master picks a number or rolls a ten-sided die. The campaign stays the same; 5 is as written and each step makes everything negative and neutral a twentieth weaker or stronger (1: a fifth weaker, 10: a quarter stronger). The generator sets 5 so that a rolled number wins 70% on average for the scripts.

    python -m rxp campaign --difficulty 5 --theme dragon --seed 1

After the first agent sessions one fault was fixed: ambushers used to kill the dragon's hunger. That campaign now gives, from 1 to 10: 100, 96, 100, 100, 100, 62, 87, 46, 4, 6% won. The tables further up were made with the fault.
