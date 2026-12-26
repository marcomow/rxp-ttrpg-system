# The first sessions with agents: one campaign at difficulty 2, 5 and 9

26 December 2026. Same campaign, dice seed and briefing; one AI agent spoke for all three heroes at each table and knew only [briefing.md](briefing.md). The engine was the referee and played everybody else. Each `transcript.md` holds the master's preparation, the talk, every decision with its reasons, every event (also what the players could not see), and the debrief.

| | Difficulty 2 (table B) | 5 (table C) | 9 (table A) |
|---|---|---|---|
| Result | won, tick 36.1 | won, tick 39.6 | lost, tick 51.0 |
| Heroes left | Bard, Scholar | Bard | none |
| First hero lost | tick 16.0 | tick 16.0 | tick 5.7 |
| Dragon at the start | 48 | 56 | 67 |
| How hard it felt, 1 to 10 | 5 | 7 | 9 |
| Scripted heroes win | 100% | 68% | 18% |

## What they had in common

- The same plan three times: Knight and Scholar to Copperhill, Bard to Birchwood, then **the Knight alone to Ashford, where he died every time**. Its raiders had the type that beats his, which he learned from the first blow, and leaving didn't save him.
- Two of three never went to the lair: they waited at the crossroads and let the dragon come. The third did the same with one hero left.
- Every attack was 3 Resources, full speed for one tick. All three called fights automatic for that reason.

## What decided it

At 9 the raiders of Copperhill lasted one tick longer than at 2 or 5, and that tick killed the Scholar. Later the Bard alone took 6 a tick from the dragon while the people fed it 6 a tick.

## Read with care

- Three sessions, one kind of player with nearly the same plan: this is not a win rate.
- **Played with commit a6aff63, which had two faults, both fixed since.** (1) The ambushers in the pass killed the dragon's hunger, at all three tables. That also skewed the generator, so it now writes a weaker dragon (49 instead of 56 at 5). (2) Waiting could last too long: at table A the Bard asked for 4 ticks and slept almost 12. Replayed with the fault fixed and the Bard going straight back to fight, table A still loses (tick 43.2). To replay the decisions exactly, use that commit.
- The briefing did not say that a gift earns no recovery (an agreed rule). All three tables lost Resources to that.
- "Whoever travels can be hit at the old place until arrival" is the simulator's assumption. The rules document only says that a chase starts when someone flees and someone follows.
- When a decision was refused, the ones sent after it were dropped and not kept (some dialogue at table C). They are kept from now on.
