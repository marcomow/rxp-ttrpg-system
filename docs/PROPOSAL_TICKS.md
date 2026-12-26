# TRIAL: ticks as a resolution, and three stances

**Status: under test. Not agreed, and not in the rules doc.** Level 0.

## The time idea

- One clock for the whole world. 10 micro ticks are a tick, 10 ticks are a macro tick (very roughly a minute, an hour, a day).
- **Speed is a rate with a unit**: 3 per tick, 20 per micro tick, 1 per macro tick.
- **Recovery has a unit too**, and it may be a different one.
- **Zooming is only how often people decide.** Zoomed out, they repeat their last order (fast forward). The sums underneath stay the same.

In the simulator: `rxp/rates.py`, `Rules(clock="rate")`. Results: `python -m rxp.rate_experiments` (about 40 seconds) writes `results/ticks.json`. All sheets are invented; trust the direction, not the exact numbers.

## Does it remove the clash of two clocks?

Yes between micro ticks and ticks. Twins fight, and one of them decides ten times as often (2,000 fights over 100 sheets; the first twin wins 58 to 60% of even fights, ties count half):

| | even clocks | one zooms in |
|---|---|---|
| Before: a smaller tick is more power | 58% | **100%** |
| Speed as a rate | 60% | 60% |

The mayor's daughter:

| | plain ticks | small ticks at the bedside |
|---|---|---|
| Before, played session with the medicine | cured, 19 h | cured, 6.6 h |
| Rate, same session | cured, 20 h | cured, 20 h |
| Before, sword only | never cured | **always cured** |
| Rate, sword only | never cured | never cured |

So the medicine matters again. The five villages, share won (1,000 games):

| Dragon | rate, micro | rate, tick | rate, micro only in the lair | rate, macro |
|---|---|---|---|---|
| x1.4 | 45% | 47% | 47% | **96%** |
| x1.6 | 27% | 31% | 27% | 56% |
| x1.8 | 26% | 26% | 26% | 29% |

One decision per macro tick is **not** the same story: a whole fight passes on one order, for the dragon as well as for the heroes. Zoom out over quiet time, not over a fight.

Zooming out must be a fast forward. If instead a macro tick is one big action (a "lump"), it breaks: whoever acts in ticks beats a twin acting in macro ticks 100% of the time again, because nobody can put in more than they hold.

## Recovery

- It needs a unit, and it has to count all the time worked, or small steps earn more than big ones.
- Same speed, recovery per micro tick, tick or macro tick: 68%, 60%, 14% of fights won against a twin who recovers per tick.
- **Speed and recovery units do different jobs.** A spell of 12 beside a sword, against six foes ten ticks apart: cast at once and back after a day wins every game; a spell that takes a day to *cast* wins none, and neither does 12 more sword. With the six foes right behind each other all of them lose. So "recharges once a day" is a slow recovery, not a slow speed. A slow speed is a ritual.
- A finer unit at the same flow (2 per micro against 20 per tick) wins every even fight, because its harm lands first. Ten percent more Resources on the other side turns that around.

## Does full speed still always win?

**No** (corrected on 26 December; an earlier version of this page said yes). One full-speed blow per tick used to beat small careful actions in 90% of fights. With rates it wins 43%: many small, quick actions use the same flow and land sooner. Slow, heavy actions still lose every fight, even when recovery counts all the time they took.

## Three stances for entities without goals

Negative harms whoever is there. Positive helps whoever is there and needs it. Neutral does nothing by itself.

**The storm.** Same harm per tick on average, in blows every 1, 2, 4 or 8 ticks; the weak pilgrim must arrive. Share won on a road of 8 ticks (1,000 games):

| Victim | every tick | every 2 | every 4 | every 8 |
|---|---|---|---|---|
| by chance | 84% | 67% | 73% | 48% |
| everyone in turn | 100% | 100% | 100% | 100% |
| master picks the weakest | 0% | 0% | 0% | 0% |

A slow speed gives the rhythm, so no "random" stance is needed. It does **not** make the storm fair: that depends on who picks the victim. Rare big blows are closer to a coin toss. A negative entity also needs to be marked as something that can't be fought: heroes who stop to fight the storm lose every time.

**The shepherds**, with the hungry dragon:

| Shepherds are | shepherds dead, no heroes | heroes come to help: won | shepherds dead |
|---|---|---|---|
| negative | 3 of 3 | 86% | 3 of 3 |
| neutral | 0 | 100% | 0 |
| "fights whoever takes the sheep" | 3 of 3 | 100% | 0 |

Negative shepherds attack the heroes who came to help. **A stance needs a "towards whom".** The fever already works like that: negative, towards the daughter.

**Positive helps everybody**, villains too: a fountain in the dragon's lair stills its hunger, and it never comes for the sheep. That is a third peaceful solution nobody wrote.

## The handful of farmers (from PROPOSAL_GOALS.md)

Dragon of 150 with a goal; share won with 3, 5, 10 and 20 farmers:

| Farmers | 3 | 5 | 10 | 20 |
|---|---|---|---|---|
| brave | 100% | 100% | 100% | 100% |
| run home when one of them dies | 0% | 0% | 0% | 100% |
| doubt as big as half the dragon | 100% | 0% | 0% | 0% |

Running home stops the cheap shield best. Against the smaller dragon of 90 it changes little.
