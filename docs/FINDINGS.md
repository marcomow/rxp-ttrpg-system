# First findings

26 December 2026, from `python -m rxp experiments` (numbers in `results/experiments.json`). [MODEL.md](MODEL.md) says how the rules were read and what was assumed.

## Holds up

- **The document's examples work.** Landing ticks, the longsword hit in mid-swing, the lock that costs a warrior 30 and a mage 8, and any 3 of 5 villages all run as tests.
- **The five types are fair.** In a ring where each beats two and loses to two, no base type is better overall.
- **Being surrounded matters.** Five goblins one at a time cost the hero about 2 Resources of 30. All five at once cost 22, and six at once win.
- **Goals work without a script.** Parties went to the villages in any order and used 16 different alliances to reach the dragon.
- **Common works as described.** It lost to every base type, and a coin buys two spoons.

## Breaks the game

**1. There is only one good move: your full speed, every tick.** Players who did that beat those who put in three ticks' worth in practically every one of 100,000 duels. An exact search over 100 sheets found something better in only 1. So "how much do I put in?" has no real answer to weigh, and the ten-tick spell is never worth it. Big actions are hit while they wait, and get only one recovery.

*Tested fixes.* Giving recovery for every tick an action took changes nothing. Making each hit lose the target's level before it counts (level as armour) lifts the big action from 0% to 25%. It adds no new property, but needs tuning.

**2. Gifts create Resources from nothing.** *(Solved: see "Gifts without groups".)* Two friends with 20 Resources who pass a gift back and forth ten times end with 100. With 1:1 gifts they still reach 50, because giving triggers recovery. With 1:1 gifts and no recovery on gifts they stay at 20.

**3. The type ring can't set prices.** If a strong type buys double, a full lap of the five types turns 1 Resource into 32. Prices need a ladder (common 1, base 2, key 4), where no loop makes a profit. The spoon and coin idea already is one.

## Needs a decision

**4. Patience is free.** When recovery is at least your speed, you act for ever at no cost: 34 of 100 random sheets could. A warrior opened the magic lock with no loss in 12 ticks, instead of losing 6 Resources in 8. Obstacles that don't push back only cost time, so something has to make time matter.

**5. The dice hardly matter.** In 96 of 100 random match-ups the winner was certain before the first roll. That suits a strategic game, but there is little suspense.

**6. Speed is the best purchase by far.** For the same 60 XP against an identical twin, speed scored 92%, a bigger die 59%, fixed recovery 52% (50% means no gain). At 300 XP it was 93, 67 and 72.

**7. Type outweighs everything else.** The weak side needs three to four times the Resources to be even, because it hits for half and is hit for double.

**8. Whoever wins the initiative has a big edge.** Identical twins: the first scored 85%.

**9. As the exact opposite of common, the plot type is the best weapon in the game.** It beat every base type in all duels. If it is strong only against its own kind and weak elsewhere, it is average as a weapon (50%), and the medicine still does its job.

## The mayor's daughter

The fever is an entity that takes strength from her every tick, so the deadline comes from the ordinary rules. In "key" mode, with the hero at her bedside, the medicine saved her when she had 8 strength left. Without it, 24 was not enough and 32 was. The other way still exists, and it is much harder.

An AI agent played the hero once, from the village, with 24 strength on the clock. It went to the forest, fought the wolf, paid for the medicine and cured her on tick 19. The scripted hero stayed at the bedside and lost her in all 200 games.

## Time scale (added the same day, a trial)

The runs above use one plain tick for everything. Here a regular tick is one hour and a small tick six minutes. Fights use small ticks; travel, the inn and the fever keep regular ones. These sizes are not agreed.

| Mayor's daughter (24 hours to live) | Cured after | Scripted hero, no medicine |
|---|---|---|
| Regular ticks everywhere | 19 hours | dies, always |
| Small ticks in the forest | 14 hours | dies, always |
| Small ticks at the bedside too | 6.6 hours | cured in under 4 hours, always |

| Five villages, chance to win | Dragon | Dragon +20% | Dragon +40% |
|---|---|---|---|
| Regular ticks everywhere | 100% | 82% | 28% |
| Small ticks in the lair | 100% | 77% | 10% |

- **Fast fights punish a split party.** Arriving an hour apart used to cost one tick alone with the dragon. Now it costs ten. The scripted heroes travel separately; against the +40% dragon, those who arrived together won every time.
- **Small ticks are free power.** Sheets keep the same numbers at every size, so in small ticks a hero does ten times as much per hour against anything that runs on the regular clock. At the bedside that makes the medicine pointless. Whoever picks the zoom decides the result, so the rules need to say which size applies when two clocks meet.
- **Inside one place, scale changes nothing.** If everybody there uses the same tick, the same side wins. This is now a test.

## Gifts without groups (agreed 26 December 2026, now the rule the simulator plays)

The earlier idea was that a gift inside a group counts as an exchange. It stops friends from earning XP, but not from making Resources: trades give recovery too, so 20 still became 50. Two friends who call themselves two groups get around it completely.

A rule that needs no groups worked: **what changes hands is moved, not used up. Only what is used up gives recovery and XP.** A gift arrives 1:1 at best, and a weak type loses half on the way.

| Rule | 20 passed back and forth, same group | Different groups | Random gifts and trades that made Resources |
|---|---|---|---|
| Before | 100, no XP | 100, 20 XP | 100% of games |
| 1:1 gifts | 50, no XP | 50, 20 XP | 99% |
| Inside a group it is an exchange | 50, no XP | 50, 20 XP | 100% |
| Same, and trades give no recovery | 20, no XP | 50, 20 XP | 58% |
| Only what the giver loses arrives | 20, 20 XP | 20, 20 XP | 0%, but XP for nothing |
| **Moved is not used up** | 20, no XP | 20, no XP | 0%, and no free XP |

3,430 random games per rule, with every combination of types. What it changes in the rules document: helping a farmer no longer earns XP by itself, and paying for something no longer gives part of the price back.

The same test found that spoons given into gold were worth more than spoons sold for it, so a gift now never beats the price.

## Limits

- The players are scripts. People, and better AI players, may find other tactics.
- Most tests are duels with one characteristic per side. Speed may be worth less outside fights.
- The dragon campaign is one hand-made example: its win rate falls from 100% to 28% when the dragon grows by 40%.

## What already exists

- [Machinations](https://machinations.io/articles/balancing-f2p-economies-simulating-player-personas-and-progression-curves-with-machinations) simulates game economies as flows between sources, pools and drains. It is the closest relative, but has no tick-by-tick duels or types.
- [GEEvo](https://arxiv.org/html/2404.18574v1) balances such economies automatically with an evolutionary search. A good next step once the rules settle.
- [PyTAG](https://arxiv.org/pdf/2405.18123) runs AI players on more than 20 tabletop games.
- [Pokémon balance work](https://arxiv.org/pdf/2409.07340) ran about 450,000 simulated battles to predict the effect of a rule change.
- [D&D Agents](https://neurips.cc/virtual/2025/128312) has language models play D&D combat through function calls. The same split is used here: the engine enforces the rules, the agent only chooses.

Nothing found runs a system like this one directly, so the engine is new.
