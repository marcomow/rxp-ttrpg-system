# goals for special entities

**Status: agreed on 26 December 2026 (goals for special entities); in the rules doc.** The "nature" of everything else became the three stances, see PROPOSAL_TICKS.md.
It would belong to the base game (level 0).

## The idea

1. **Only special entities have goals**: a villain, a big challenge. Their goals are written exactly like campaign goals: a characteristic of some entity, at or above (or at or below) a number. Several goals are listed in order; the first one not met is the one pursued.
2. **A special entity plays itself.** On its turn it answers whoever harmed it last. Otherwise it does whatever brings its first unmet goal closer. When all goals are met it leaves everybody alone.
3. **Everybody else has a nature**: one sentence saying what it does, and to whom. "A shepherd defends the flock." "A storm strikes anyone on the pass." No goals, nothing to track.
4. **A pressure can be an entity tied to somebody**: hunger to a dragon, a fever to the mayor's daughter. It goes wherever its host goes. (Without this, moving the daughter to another room would cure her.)
5. **People can change sides.** Wear down their doubt, or pay what they ask, and they act for you.

Example: *Dragon, strength 44. Goal: strength at 34 or more. Hunger is tied to it and takes strength. The herd in the pasture gives strength.* Nobody has to decide why the dragon comes.

## Tests

`python -m rxp.goal_experiments` writes `results/goals.json`. All sheets are invented for the test; percentages belong to these sheets, the direction is what matters.

### 1. A villain that plays itself

No heroes and no master, 100 ticks, 200 games each. Every game of a row ended the same way.

| Dragon | Shepherds killed (of 3) | Sheep left (of 60) |
|---|---|---|
| hungry, herd guarded | 3 | 0 |
| hungry, herd not guarded | 0 | 0 |
| not hungry | 0 | 60 |

It kills people only because they stand between it and its food. That gives players more than one way in: fight it, feed it, or end the hunger.

### 2. Fixed nature against a master who chooses

A knight (24) and a pilgrim (12) cross a pass in the same storm; the pilgrim must arrive alive. Share of 1,000 games won:

| Length of the road, in ticks | 4 | 6 | 8 | 10 | 12 |
|---|---|---|---|---|---|
| Nature: strikes anyone, by chance | 100% | 98% | 84% | 62% | 39% |
| Nature: strikes the strongest | 100% | 100% | 100% | 100% | 100% |
| Kind master: never strikes | 100% | 100% | 100% | 100% | 100% |
| Cruel master: always the weakest | 100% | 0% | 0% | 0% | 0% |

Same storm, same numbers: from six ticks on, the choice of victim alone decides between 0% and 100%. With a written nature the danger follows from the storm and the road, and players can plan around it (let the strongest walk in front).

The "master" here is only the two extremes. A real one sits in between, and would also react to the story, which this can't measure.

### 3. A hundred farmers against the dragon

Two heroes recruit in the village first, then go. A farmer has 5 Resources, 1 speed. 40 games per cell. "Goal" = the hungry dragon above, whose herd is gone after about 48 ticks; "waits" = a dragon with no goal that sits in its lair. Dragon of 90:

| Farmers | 0 | 1 | 2 | 3 | 5 | 10 | 20 | 50 | 100 |
|---|---|---|---|---|---|---|---|---|---|
| persuaded, waits: won | 0% | 0% | 0% | 100% | 100% | 100% | 100% | 100% | 100% |
| ticks | 32 | 34 | 36 | 18 | 17 | 20 | 28 | 57 | 107 |
| persuaded, goal: won | 100% | 100% | 100% | 100% | 100% | 100% | 100% | **0%** | **0%** |
| paid, waits: won | 0% | 0% | 0% | 100% | 100% | 100% | 100% | 100% | 100% |
| paid, goal: won | 0% | 100% | 100% | 100% | 100% | 100% | 100% | **0%** | **0%** |

Dragons of 60 and 150 show the same shape (150 needs three to ten farmers).

- **The hundred farmers do not cost a hundred Resources.** Persuasion wears down doubt, what is spent comes back, so with patience it costs no Resources at all, only time: about one tick a farmer.
- **Time is the price, if something is running out.** Against a dragon that just waits, a hundred farmers win every game and nobody dies. Against a dragon with a goal they lose every game: the herd is eaten while the heroes still recruit.
- **Paying has the cost expected**: at 3 coins each, about 300 coins for a hundred.
- **A handful of farmers is the strongest move of all.** Five turn a hopeless fight into a certain one. For comparison, the same coins put into the Knight's own strength only win with somewhere between 15 and 30 coins against the 90 dragon that waits, and between 60 and 150 against the 150 one; five farmers cost 15. More bodies act more often, and each blow of the dragon is wasted on somebody small: with five, two to five of them die and the heroes are hardly hurt.

So goals do stop the *huge* crowd without an argument, through time and not through Resources. They don't stop the *small* crowd, which spends farmers as shields.

## Left open

- Does a goal-less entity always follow its nature, or may the master choose? The test argues for the nature as the default.
- What makes a handful of farmers think twice: a doubt that grows with the danger, or the dead counting against the campaign goal? Neither is tested.
- A hungry dragon is also a weaker one (hunger takes strength), so the "goal" and "waits" rows differ in more than time.
- Physical is strong against social, so a sword persuades a farmer better than a song. That follows from the type ring as written.
- A referee's view for running goal-driven entities at the table: not built. The replay (`python -m rxp play`) already prints what they do, tick by tick.
