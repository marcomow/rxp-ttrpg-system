# Trial: running away

**Status: a trial on the branch `retreat-trial`. Not agreed, not in the rules doc, and not the default.** Switch: `--set leaving=one`.

In the first agent sessions nobody could get away: the simulator let everybody at the old place hit a traveller until they arrived. That was an assumption, not a rule. Versions:

| `leaving` | What can still hit whoever leaves |
|---|---|
| `stay` | everything, until they arrive (as before) |
| `one` | the first blow that was already on its way |
| `in_flight` | every blow that was already on its way |
| `gone` | nothing |

On the road nobody else can reach you. The same holds for villains.

## Results

**A knight (18) against raiders of the wrong type**, leaving after one exchange (`python -m rxp.retreat_experiments`): dies with `stay`; gets away with 6 (`one`, `in_flight`) or 12 (`gone`). From two or three weaker foes, `one` keeps two more Resources than `in_flight`. From five they come out the same.

**The agent sessions, replayed to the fatal moment.** Difficulty 5: the Knight leaves Ashford after the first blow and reaches the crossroads with 6 instead of dying. Difficulty 9: the Scholar gets out of Copperhill with 4 instead of dying.

**Balance.** Four balanced campaigns, all ten numbers, 30 games each: scripts that never run win 66% before, 69% with any of the three versions. No retuning needed.

**Abuse.** Hit, run, rest, come back, against a foe that beats the knight in a straight fight: 0% before, 100% with `one` when the knight leaves early enough, but it takes about 136 ticks. A hungry dragon comes after 25 to 30. In whole campaigns, scripts that run early win less often than those that stand:

| Runs when somebody is below | `stay` | `one` | `gone` |
|---|---|---|---|
| never | 66% | 69% | 69% |
| 40% | 47% | 44% | 43% |
| 60% | 28% | 26% | 23% |
| 75% | 19% | 19% | 16% |

So a clock keeps running away honest. Without one, a patient hero beats any single foe.

A side effect: who leaves at once misses a gift. The scripts had to learn to wait for the thanks.

**Not tested:** being followed (a chase), and agents playing with this rule.
