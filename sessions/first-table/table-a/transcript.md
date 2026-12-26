# The hungry dragon, difficulty 9 of 10

## Preparation (the master's side)

Difficulty **9 of 10**. Same campaign, same dice seed and same briefing as the two other tables; only the strength of the negative and neutral side differs. The players were not told the number.

The scripted heroes win about 100% at 2, 68% at 5 and 18% at 9.

| Place | Who | Holds | Stance |
|---|---|---|---|
| crossroads | Knight | 18 physical | hero |
| crossroads | Bard | 16 social | hero |
| crossroads | Scholar | 16 psychological | hero |
| Ashford | Raiders of Ashford | 23 psychological | negative |
| Ashford | Old lady with a medallion | 13 physical | positive, once the trouble there is over |
| Birchwood | Council of Birchwood | 47 social | neutral |
| Birchwood | Father who lost his son | 11 social | positive, once the trouble there is over |
| Copperhill | Raiders of Copperhill | 17 social | negative |
| Copperhill | Smith with a spare blade | 15 psychological | positive, once the trouble there is over |
| sanctuary | Hermit's hearth | 13 physical, 13 social, 13 psychological | positive |
| mountain pass | Ambushers | 24 physical | negative |
| lair | Dragon | 67 psychological | has a goal: keep its strength at 80% |
| lair | Hunger | 9 common | eats at the dragon |
| crossroads | People | 67 psychological | neutral, prey of the dragon |

Roads, in ticks: crossroads to sanctuary 3, mountain pass 4, Ashford 5, Birchwood 4, Copperhill 3; sanctuary to crossroads 3; mountain pass to crossroads 4, lair 4; lair to mountain pass 4; Ashford to crossroads 5; Birchwood to crossroads 4; Copperhill to crossroads 3

The heroes win when the Dragon is at zero while somebody at the crossroads still lives, after any two of the three villages have been helped. They lose when the people are gone or all heroes are out.

The engine is the referee and plays the dragon, the raiders and everybody else by their goals and stances. One agent speaks for all three heroes. It got only the players' briefing (`briefing.md`).

## The session

Times are in ticks. *(hidden)* marks what the players could not see.

**Knight** `0.0`: Copperhill first. Three ticks down the road, raiders at the end of it. We go together, we hit them together, nobody dies.

**Bard** `0.0`: All three of us, to shout at the same raiders? My words slide off a man with an axe. There is a council in Birchwood, and councils are my whole trade. Let me go alone.

**Scholar** `0.0`: I dislike splitting before we know anything. We have no idea how strong either trouble is, or how soon the dragon moves.

**Knight** `0.0`: I dislike it too. If a councillor has guards and a temper, Bard, you are sixteen heartbeats from the grave.

**Bard** `0.0`: Then I will study the room before I open my mouth, and run if it stinks. But every tick we walk in a clump is a tick the dragon gets hungrier. Two villages, two parties. It is arithmetic.

**Scholar** `0.0`: Arithmetic, he says, stealing my lines. Very well: my arts bite hard on brutes, so I go with the Knight. Bard takes Birchwood. We regroup here, or at the hermit's hearth if anyone is bleeding.

**Knight** `0.0`: One condition. Small blows. Threes, not nines. We get our breath back between them, and nobody is caught in mid-swing with nothing left.

**Scholar** `0.0`: Agreed. And if the people in Copperhill or Birchwood offer a gift, the one it suits stays to take it. We will need it for the dragon.

**Bard** `0.0`: And Ashford?

**Knight** `0.0`: Ashford waits. I hate saying it. Two villages is what we need, and the crossroads is what we would lose.

**Knight** `0.0`: Scholar, stay a step behind me.

*Thinking:* Copperhill is nearest, raiders are probably physical and I should be strong against them; two of us end it faster.

Decision: `{"do": "travel", "to": "Copperhill"}`

Standing: Knight 18 at crossroads; Bard 16 at crossroads; Scholar 16 at crossroads; Raiders of Ashford 23 at Ashford; Council of Birchwood 47 at Birchwood; Raiders of Copperhill 17 at Copperhill; Ambushers 24 at mountain pass; Dragon 67 at lair; People 67 at crossroads

**Bard** `0.0`: Save me a dragon!

*Thinking:* Council is probably social or psychological, I am strong against both. Splitting saves a lot of ticks.

Decision: `{"do": "travel", "to": "Birchwood"}`

Standing: Knight 18 at crossroads; Bard 16 at crossroads; Scholar 16 at crossroads; Raiders of Ashford 23 at Ashford; Council of Birchwood 47 at Birchwood; Raiders of Copperhill 17 at Copperhill; Ambushers 24 at mountain pass; Dragon 67 at lair; People 67 at crossroads

**Scholar** `0.0`

*Thinking:* Psychological is strong against physical, so with the Knight I double up on the raiders and we focus them down.

Decision: `{"do": "travel", "to": "Copperhill"}`

Standing: Knight 18 at crossroads; Bard 16 at crossroads; Scholar 16 at crossroads; Raiders of Ashford 23 at Ashford; Council of Birchwood 47 at Birchwood; Raiders of Copperhill 17 at Copperhill; Ambushers 24 at mountain pass; Dragon 67 at lair; People 67 at crossroads

- `1.5` Hunger puts 2 hunger on Dragon: -1 (left 66) *(hidden)*
- `3.0` Knight arrives at Copperhill
- `3.0` Scholar arrives at Copperhill
- `3.0` Hunger puts 2 hunger on Dragon: -1 (left 65) *(hidden)*

**Knight** `3.0`: You there! Leave the smithy be, or meet me!

*Thinking:* A small blow costs nothing after recovery, and its effect should tell us as much as studying them would.

Decision: `{"do": "harm", "with": "gift", "to": "Raiders of Copperhill", "put": 3}`

Standing: Knight 18 at Copperhill; Bard 16 at crossroads; Scholar 16 at Copperhill; Raiders of Ashford 23 at Ashford; Council of Birchwood 47 at Birchwood; Raiders of Copperhill 17 at Copperhill; Ambushers 24 at mountain pass; Dragon 65 at lair; People 67 at crossroads

**Scholar** `3.0`: Let me read them while you swing.

*Thinking:* Level 1 probably, so 3 is plenty. Knowing the amount and speed decides whether we can stay in this fight.

Decision: `{"do": "perceive", "with": "gift", "to": "Raiders of Copperhill", "pool": "strength", "put": 3}`

Standing: Knight 18 at Copperhill; Bard 16 at crossroads; Scholar 16 at Copperhill; Raiders of Ashford 23 at Ashford; Council of Birchwood 47 at Birchwood; Raiders of Copperhill 17 at Copperhill; Ambushers 24 at mountain pass; Dragon 65 at lair; People 67 at crossroads

- `4.0` Knight puts 3 gift on Raiders of Copperhill: -6 (left 11) *(the players don't see what is left)*
- `4.0` Raiders of Copperhill puts 3 strength on Scholar: -6 (left 10)
- `4.0` Bard arrives at Birchwood
- `4.0` Scholar studies Raiders of Copperhill's strength

**Scholar** `4.0`: They are not brutes at all, they are bullies! It is all threats and shame, and it goes straight through me. My arts barely scratch that.

**Knight** `4.0`: Words? Off my mail they run like rain. Go, Scholar. This one is mine alone.

*Thinking:* Raiders are social: weak against me, and I do double. The Scholar is the one who gets hurt here, so I keep hitting while he leaves.

Decision: `{"do": "harm", "with": "gift", "to": "Raiders of Copperhill", "put": 3}`

Standing: Knight 18 at Copperhill; Bard 16 at Birchwood; Scholar 10 at Copperhill; Raiders of Ashford 23 at Ashford; Council of Birchwood 47 at Birchwood; Raiders of Copperhill 11 at Copperhill; Ambushers 24 at mountain pass; Dragon 65 at lair; People 67 at crossroads

**Bard** `4.0`: Honoured councillors! A moment of your time, and perhaps all of your pride.

*Thinking:* Social is good against social and psychological; the first blow tells me whether it doubles.

Decision: `{"do": "harm", "with": "gift", "to": "Council of Birchwood", "put": 3}`

Standing: Knight 18 at Copperhill; Bard 16 at Birchwood; Scholar 10 at Copperhill; Raiders of Ashford 23 at Ashford; Council of Birchwood 47 at Birchwood; Raiders of Copperhill 11 at Copperhill; Ambushers 24 at mountain pass; Dragon 65 at lair; People 67 at crossroads

**Scholar** `4.0`: I am no use as a target. Shout if you need me.

*Thinking:* Losing 6 a tick while doing half damage is a terrible trade. From the crossroads I can reach the Bard or the hearth.

Decision: `{"do": "travel", "to": "crossroads"}`

Standing: Knight 18 at Copperhill; Bard 16 at Birchwood; Scholar 10 at Copperhill; Raiders of Ashford 23 at Ashford; Council of Birchwood 47 at Birchwood; Raiders of Copperhill 11 at Copperhill; Ambushers 24 at mountain pass; Dragon 65 at lair; People 67 at crossroads

- `4.5` Hunger puts 2 hunger on Dragon: -1 (left 64) *(hidden)*
- `5.0` Knight puts 3 gift on Raiders of Copperhill: -6 (left 5) *(the players don't see what is left)*
- `5.0` Bard puts 3 gift on Council of Birchwood: -6 (left 41)
- `5.0` Raiders of Copperhill puts 3 strength on Scholar: -6 (left 4)

**Knight** `5.0`: Scholar, RUN! You, loudmouth, look at ME!

*Thinking:* The only thing I can do for him is end this faster. A gift of mine to a mind is halved and would not outrun a 6-point hit.

Decision: `{"do": "harm", "with": "gift", "to": "Raiders of Copperhill", "put": 3}`

Standing: Knight 18 at Copperhill; Bard 16 at Birchwood; Scholar 4 at Copperhill; Raiders of Ashford 23 at Ashford; Council of Birchwood 41 at Birchwood; Raiders of Copperhill 5 at Copperhill; Ambushers 24 at mountain pass; Dragon 64 at lair; People 67 at crossroads

**Bard** `5.0`: And who among you stood up when the wells were poisoned with rumours? Nobody? I thought so.

*Thinking:* Double effect, no reply from the council, full recovery. Keep going.

Decision: `{"do": "harm", "with": "gift", "to": "Council of Birchwood", "put": 3}`

Standing: Knight 18 at Copperhill; Bard 16 at Birchwood; Scholar 4 at Copperhill; Raiders of Ashford 23 at Ashford; Council of Birchwood 41 at Birchwood; Raiders of Copperhill 5 at Copperhill; Ambushers 24 at mountain pass; Dragon 64 at lair; People 67 at crossroads

- `5.7` Raiders of Copperhill puts 2 strength on Scholar: -4 (left 0)
- `5.7` Scholar is out
- `6.0` Knight puts 3 gift on Raiders of Copperhill: -3 (left 0) *(the players don't see what is left)*
- `6.0` Bard puts 3 gift on Council of Birchwood: -6 (left 35)
- `6.0` Hunger puts 2 hunger on Dragon: -1 (left 63) *(hidden)*
- `6.0` Raiders of Copperhill is out
- `6.0` goal met: Copperhill helps

**Knight** `6.0`: Three steps. He was three steps from the gate, and I was one blow too slow. ... Smith. You had something for him, I think. Would it serve me instead?

*Thinking:* We are told it suits only the same type, and the smith reads as psychological, so probably it was meant for the Scholar. One tick to find out is cheap against losing a second gift.

Decision: `{"do": "wait", "ticks": 1}`

Standing: Knight 18 at Copperhill; Bard 16 at Birchwood; Raiders of Ashford 23 at Ashford; Council of Birchwood 35 at Birchwood; Ambushers 24 at mountain pass; Dragon 63 at lair; People 67 at crossroads

**Bard** `6.0`: I know that silence. It is the silence of men who are about to agree with me.

*Thinking:* Six more blows needed. Nothing else worth doing.

Decision: `{"do": "harm", "with": "gift", "to": "Council of Birchwood", "put": 3}`

Standing: Knight 18 at Copperhill; Bard 16 at Birchwood; Raiders of Ashford 23 at Ashford; Council of Birchwood 35 at Birchwood; Ambushers 24 at mountain pass; Dragon 63 at lair; People 67 at crossroads

- `7.0` Bard puts 3 gift on Council of Birchwood: -6 (left 29)

**Knight** `7.0`: No. It was his. Keep it by the fire, smith, and tell them a scholar held your road.

*Thinking:* The gift does not fit me. The crossroads is the hub for Ashford, the pass and the people I have to guard.

Decision: `{"do": "travel", "to": "crossroads"}`

Standing: Knight 18 at Copperhill; Bard 16 at Birchwood; Raiders of Ashford 23 at Ashford; Council of Birchwood 29 at Birchwood; Ambushers 24 at mountain pass; Dragon 63 at lair; People 67 at crossroads

**Bard** `7.0`

*Thinking:* The council does not strike back and each blow is refunded, so repeat it until something changes.

Decision: `{"do": "harm", "with": "gift", "to": "Council of Birchwood", "put": 3, "times": 5}`

Standing: Knight 18 at Copperhill; Bard 16 at Birchwood; Raiders of Ashford 23 at Ashford; Council of Birchwood 29 at Birchwood; Ambushers 24 at mountain pass; Dragon 63 at lair; People 67 at crossroads

- `7.5` Hunger puts 2 hunger on Dragon: -1 (left 62) *(hidden)*
- `8.0` Bard puts 3 gift on Council of Birchwood: -6 (left 23)
- `9.0` Bard puts 3 gift on Council of Birchwood: -6 (left 17)
- `9.0` Hunger puts 2 hunger on Dragon: -1 (left 61) *(hidden)*
- `10.0` Knight arrives at crossroads
- `10.0` Bard puts 3 gift on Council of Birchwood: -6 (left 11)

**Knight** `10.0`: Folk of the crossroads! Bar your doors. I am for Ashford, and I will be back before the beast if I have to run the skin off my feet.

**Knight** `10.0`

*Thinking:* I am at full health with no mission until the Bard finishes. Going to the pass alone, two against a dragon, looks worse than fetching a gift that might be of my type. The risk is the dragon arriving while I am 5 ticks away.

Decision: `{"do": "travel", "to": "Ashford"}`

Standing: Knight 18 at crossroads; Bard 16 at Birchwood; Raiders of Ashford 23 at Ashford; Council of Birchwood 11 at Birchwood; Ambushers 24 at mountain pass; Dragon 61 at lair; People 67 at crossroads

- `10.5` Hunger puts 2 hunger on Dragon: -1 (left 60) *(hidden)*
- `11.0` Bard puts 3 gift on Council of Birchwood: -6 (left 5)
- `12.0` Bard puts 3 gift on Council of Birchwood: -5 (left 0)
- `12.0` Hunger puts 2 hunger on Dragon: -1 (left 59) *(hidden)*
- `12.0` Council of Birchwood is out
- `12.0` goal met: Birchwood helps

> Refused by the rules: `{"hero": "Bard", "why": "Two more blows and Birchwood is ours.", "do": "harm", "with": "gift", "to": "Council of Birchwood", "put": 3, "times": 2}`: 'Council of Birchwood' can't be reached

**Bard** `12.0`: Sit with me, father. Tell me about your son. I am in no hurry that matters more than this.

*Thinking:* His help is social, my own type. Stay a tick and receive it.

Decision: `{"do": "wait", "ticks": 1}`

Standing: Knight 18 at crossroads; Bard 16 at Birchwood; Raiders of Ashford 23 at Ashford; Ambushers 24 at mountain pass; Dragon 59 at lair; People 67 at crossroads

- `12.2` Father who lost his son gives 11 help: Bard's gift +11
- `12.2` Father who lost his son is out

**Bard** `12.2`: I will carry him with me. Him and the Scholar both, though nobody has told me about the Scholar yet and I have started to guess.

*Thinking:* Birchwood is done and I hold 27. The crossroads is where the dragon will come and where the Knight will return.

Decision: `{"do": "travel", "to": "crossroads"}`

Standing: Knight 18 at crossroads; Bard 27 at Birchwood; Raiders of Ashford 23 at Ashford; Ambushers 24 at mountain pass; Dragon 59 at lair; People 67 at crossroads

- `13.5` Hunger puts 2 hunger on Dragon: -1 (left 58) *(hidden)*
- `15.0` Knight arrives at Ashford
- `15.0` Hunger puts 2 hunger on Dragon: -1 (left 57) *(hidden)*

**Knight** `15.0`: Your friends in Copperhill killed a friend of mine. I have come a long way to be in a bad mood.

*Thinking:* The old lady is physical like me, so her gift fits. The first blow will show if these raiders are like the last ones.

Decision: `{"do": "harm", "with": "gift", "to": "Raiders of Ashford", "put": 3}`

Standing: Knight 18 at Ashford; Bard 27 at Birchwood; Raiders of Ashford 23 at Ashford; Ambushers 24 at mountain pass; Dragon 57 at lair; People 67 at crossroads

- `16.0` Raiders of Ashford puts 3 strength on Knight: -6 (left 12)
- `16.0` Knight puts 3 gift on Raiders of Ashford: -1 (left 19) *(the players don't see what is left)*

> Refused by the rules: `{"hero": "Knight", "say": "Not blades. Nightmares. They are inside my helmet... Steady. Steady! Breathe. I am still here.", "why": "Psychological raiders: I do half and take double. The Scholar was hit for the whole start of his road, so a 5-tick retreat at 6 a tick is death from 12. So I steady myself: a gift to my own strength, refunded by recovery, should be worth 3 a tick and buy time for the Bard.", "do": "gift", "with": "gift", "to": "Knight", "into": "gift", "put": 3}`: 'Knight' can't be reached

**Knight** `16.0`: Not blades this time. Nightmares. They are inside my helmet... If I run, they have me on the road, like they had him. So I will not run. Lady, get behind the well!

*Thinking:* Psychological raiders: I do half and take double. The Scholar was still hit on the road, so a 5-tick retreat at 6 a tick is death from 12. A gift to myself was refused. All that is left is to hope they are few. Twos, because a halved 3 rounds down to 1 anyway and a 2 lands sooner.

Decision: `{"do": "harm", "with": "gift", "to": "Raiders of Ashford", "put": 2}`

Standing: Knight 12 at Ashford; Bard 27 at Birchwood; Raiders of Ashford 22 at Ashford; Ambushers 24 at mountain pass; Dragon 57 at lair; People 67 at crossroads

- `16.2` Bard arrives at crossroads

**Bard** `16.2`: No Knight. No Scholar. Only the wind and sixty-seven frightened faces. ... Well then. Friends! Come closer. Do you know the one about the farmer who scared a dragon with a pot lid?

*Thinking:* I am 5 ticks from Ashford and the Knight cannot last that long. The end is two things: dragon at zero and people alive. My gifts to the people are 1 to 1 and recovery refunds them, so every tick of waiting makes the crossroads sturdier for free.

Decision: `{"do": "gift", "with": "gift", "to": "People", "into": "lives", "put": 3, "times": 2}`

Standing: Knight 12 at Ashford; Bard 27 at crossroads; Raiders of Ashford 22 at Ashford; Ambushers 24 at mountain pass; Dragon 57 at lair; People 67 at crossroads

- `16.5` Hunger puts 2 hunger on Dragon: -1 (left 56) *(hidden)*
- `16.7` Knight puts 2 gift on Raiders of Ashford: -1 (left 21) *(the players don't see what is left)*
- `17.0` Raiders of Ashford puts 3 strength on Knight: -6 (left 4)
- `17.2` Bard gives 3 gift: People's lives +3
- `17.4` Knight puts 2 gift on Raiders of Ashford: -1 (left 19) *(the players don't see what is left)*

**Knight** `17.4`: Bard... if you can hear me... do not come to Ashford. Hold the crossroads. Sing something loud.

*Thinking:* One more hit kills me and I cannot escape it. I keep swinging, because raiders this quiet about their strength may be nearly done.

Decision: `{"do": "harm", "with": "gift", "to": "Raiders of Ashford", "put": 2}`

Standing: Knight 4 at Ashford; Bard 24 at crossroads; Raiders of Ashford 19 at Ashford; Ambushers 24 at mountain pass; Dragon 56 at lair; People 70 at crossroads

- `18.0` Raiders of Ashford puts 3 strength on Knight: -4 (left 0)
- `18.0` Hunger puts 2 hunger on Dragon: -1 (left 55) *(hidden)*
- `18.0` Knight is out
- `18.2` Bard gives 3 gift: People's lives +3

**Bard** `18.2`: It has gone quiet to the west. ... I heard you, old friend. I will be loud.

**Bard** `18.2`: Everybody up! Pots, pans, torches. Tonight each of you is worth two of yesterday.

*Thinking:* I notice what I hold above my maximum is not refunded, so the father's gift melts as I work whatever I do. Down at 16 every gift is free again, and the people gain 3 a tick. I will not go alone into an ambush in the pass: here the dragon has to share its attention.

Decision: `{"do": "gift", "with": "gift", "to": "People", "into": "lives", "put": 3, "times": 10}`

Standing: Bard 21 at crossroads; Raiders of Ashford 18 at Ashford; Ambushers 24 at mountain pass; Dragon 55 at lair; People 73 at crossroads

- `19.2` Bard gives 3 gift: People's lives +3
- `19.5` Hunger puts 2 hunger on Dragon: -1 (left 54) *(hidden)*
- `20.2` Bard gives 3 gift: People's lives +3
- `21.0` Hunger puts 2 hunger on Dragon: -1 (left 53) *(hidden)*
- `21.2` Bard gives 3 gift: People's lives +3
- `22.2` Bard gives 3 gift: People's lives +3
- `22.5` Hunger puts 2 hunger on Dragon: -1 (left 52) *(hidden)*
- `23.2` Bard gives 3 gift: People's lives +3
- `24.0` Hunger puts 2 hunger on Dragon: -1 (left 51) *(hidden)*
- `24.2` Bard gives 3 gift: People's lives +3

**Bard** `24.2`: My voice is gone. I have poured it all into you... I thought it would come back. It did not. Hold on, good people. I go to the hermit, and I come back with a song.

*Thinking:* I misread the rules: harm was refunded every time, but gifts are not. I burned 24 for 24. At 3 I die to a single hit, so rest at the sanctuary while the 91 lives hold.

Decision: `{"do": "travel", "to": "sanctuary"}`

Standing: Bard 3 at crossroads; Raiders of Ashford 18 at Ashford; Ambushers 24 at mountain pass; Dragon 51 at lair; People 91 at crossroads

- `25.0` Dragon arrives at mountain pass *(hidden)*
- `25.5` Hunger puts 2 hunger on Dragon: -1 (left 50) *(hidden)*
- `26.0` Ambushers puts 3 strength on Hunger: -6 (left 3) *(hidden)*
- `26.7` Ambushers puts 2 strength on Hunger: -3 (left 0) *(hidden)*
- `26.7` Hunger is out *(hidden)*
- `27.2` Bard arrives at sanctuary

**Bard** `27.2`: Hermit. May I sit?

*Thinking:* Rest one tick at a time to see how fast the hearth restores me.

Decision: `{"do": "wait", "ticks": 1}`

Standing: Bard 3 at sanctuary; Raiders of Ashford 18 at Ashford; Ambushers 23 at mountain pass; Dragon 50 at mountain pass; People 91 at crossroads

- `28.2` Hermit's hearth gives 3 physical: Bard's gift +3

**Bard** `28.2`: There were three of us, hermit. The one with the shield would have liked your fire.

*Thinking:* 3 a tick. Four more ticks bring me to full; leaving weaker would waste the only healing on the map.

Decision: `{"do": "wait", "ticks": 4}`

Standing: Bard 6 at sanctuary; Raiders of Ashford 18 at Ashford; Ambushers 23 at mountain pass; Dragon 50 at mountain pass; People 91 at crossroads

- `29.0` Dragon arrives at crossroads *(hidden)*
- `29.2` Hermit's hearth gives 3 physical: Bard's gift +3
- `30.0` People gives 6 lives: Dragon's strength +6 *(hidden)*
- `30.2` Hermit's hearth gives 3 physical: Bard's gift +3
- `31.0` People gives 6 lives: Dragon's strength +6 *(hidden)*
- `31.2` Hermit's hearth gives 3 physical: Bard's gift +3
- `31.6` Hermit's hearth gives 1 social: Bard's gift +1
- `31.9` People gives 5 lives: Dragon's strength +5 *(hidden)*

**Bard** `40.0`: Smoke over the crossroads. I dozed. Gods, I dozed! Keep banging those pots, I am coming!

*Thinking:* I asked to rest 4 ticks and it is somehow tick 40, but the news is clear: the dragon is on the people and I am at full strength. Three ticks to get there.

Decision: `{"do": "travel", "to": "crossroads"}`

Standing: Bard 16 at sanctuary; Raiders of Ashford 18 at Ashford; Ambushers 23 at mountain pass; Dragon 67 at crossroads; People 74 at crossroads

- `43.0` Bard arrives at crossroads

**Bard** `43.0`: HEY! You overgrown stove! There was a farmer once, with a pot lid. Want to hear how it ends?

*Thinking:* Harm of 3 is refunded, so I lose nothing by striking first, and the size of the first blow tells me whether its type favours me.

Decision: `{"do": "harm", "with": "gift", "to": "Dragon", "put": 3}`

Standing: Bard 16 at crossroads; Raiders of Ashford 18 at Ashford; Ambushers 23 at mountain pass; Dragon 67 at crossroads; People 74 at crossroads

- `44.0` Bard puts 3 gift on Dragon: -6 (left 61) *(the players don't see what is left)*

**Bard** `44.0`: He felt that one! It is all in his head, friends, the hunger, the terror, all of it. And heads are where I work!

*Thinking:* The dragon is psychological: I do double and it would do half to me. Exactly the fight I want, so keep striking with refunded threes and watch the numbers.

Decision: `{"do": "harm", "with": "gift", "to": "Dragon", "put": 3, "times": 3}`

Standing: Bard 16 at crossroads; Raiders of Ashford 18 at Ashford; Ambushers 23 at mountain pass; Dragon 61 at crossroads; People 74 at crossroads

- `45.0` People gives 6 lives: Dragon's strength +6
- `45.0` Dragon puts 5 strength on Bard: -2 (left 14)
- `45.0` Bard puts 3 gift on Dragon: -6 (left 56) *(the players don't see what is left)*
- `46.0` People gives 6 lives: Dragon's strength +6
- `46.0` Dragon puts 5 strength on Bard: -2 (left 12)
- `46.0` Bard puts 3 gift on Dragon: -6 (left 55) *(the players don't see what is left)*
- `47.0` People gives 6 lives: Dragon's strength +6
- `47.0` Dragon puts 5 strength on Bard: -2 (left 10)
- `47.0` Bard puts 3 gift on Dragon: -6 (left 53) *(the players don't see what is left)*

**Bard** `47.0`: No, no, no. Stop offering yourselves to it! Every wound I open, you close. Look at ME, not at him!

**Bard** `47.0`: If the Knight were here. If the Scholar were here. One more pair of hands and it would be falling already.

*Thinking:* The people feed it 6 a tick and I take 6 a tick: a stalemate that I lose, at 2 a tick from 10. Running means 6 or more ticks away while it eats all 56. Bigger blows are no faster, since speed caps me at 3 a tick. The one hope is that its 5-point strikes cost it more than it recovers, so I keep it bleeding and see.

Decision: `{"do": "harm", "with": "gift", "to": "Dragon", "put": 3, "times": 2}`

Standing: Bard 10 at crossroads; Raiders of Ashford 18 at Ashford; Ambushers 23 at mountain pass; Dragon 56 at crossroads; People 56 at crossroads

- `48.0` Dragon puts 5 strength on Bard: -2 (left 8)
- `48.0` People gives 6 lives: Dragon's strength +6
- `48.0` Bard puts 3 gift on Dragon: -6 (left 51) *(the players don't see what is left)*
- `49.0` Dragon puts 5 strength on Bard: -2 (left 6)
- `49.0` People gives 6 lives: Dragon's strength +6
- `49.0` Bard puts 3 gift on Dragon: -6 (left 49) *(the players don't see what is left)*

**Bard** `49.0`: So the farmer looks at the dragon, and he lifts up the lid, and he says...

*Thinking:* Six left. The hearth is 3 ticks away and it would hit me on the road, so running only means dying with my back turned. Two more blows, hoping it is weaker than it looks.

Decision: `{"do": "harm", "with": "gift", "to": "Dragon", "put": 3}`

Standing: Bard 6 at crossroads; Raiders of Ashford 18 at Ashford; Ambushers 23 at mountain pass; Dragon 52 at crossroads; People 44 at crossroads

- `50.0` Dragon puts 5 strength on Bard: -2 (left 4)
- `50.0` People gives 6 lives: Dragon's strength +6
- `50.0` Bard puts 3 gift on Dragon: -6 (left 47) *(the players don't see what is left)*

**Bard** `50.0`: ...he says: is that all? Is that ALL you are, you hungry, hungry thing?

*Thinking:* With 3 committed I would hold only 1 when the next bite lands, and die before my own blow. Three blows of 1 do the same damage and leave me standing one tick longer.

Decision: `{"do": "harm", "with": "gift", "to": "Dragon", "put": 1, "times": 6}`

Standing: Bard 4 at crossroads; Raiders of Ashford 18 at Ashford; Ambushers 23 at mountain pass; Dragon 50 at crossroads; People 38 at crossroads

- `50.4` Bard puts 1 gift on Dragon: -2 (left 48) *(the players don't see what is left)*
- `50.8` Bard puts 1 gift on Dragon: -2 (left 46) *(the players don't see what is left)*
- `51.0` Dragon puts 5 strength on Bard: -2 (left 0)
- `51.0` People gives 6 lives: Dragon's strength +6
- `51.0` Bard is out

## The end

**The heroes lose** at tick 51.0 (defeat).

```
{
 "end": "defeat",
 "winner": null,
 "ticks": 510,
 "left": {
  "party": 0,
  "negative": 91,
  "source": 67,
  "hunger": 0,
  "neutral": 32
 },
 "lost": {
  "Knight": 16,
  "Bard": 14,
  "Scholar": 16,
  "Raiders of Ashford": 5,
  "Old lady with a medallion": 0,
  "Father who lost his son": 0,
  "Raiders of Copperhill": 15,
  "Smith with a spare blade": 0,
  "Hermit's hearth": 0,
  "Ambushers": 1,
  "Dragon": 76,
  "Hunger": 9,
  "People": 0
 },
 "spent": {
  "Knight": 16,
  "Bard": 71,
  "Scholar": 3,
  "Raiders of Ashford": 9,
  "Old lady with a medallion": 0,
  "Father who lost his son": 11,
  "Raiders of Copperhill": 8,
  "Smith with a spare blade": 0,
  "Hermit's hearth": 13,
  "Ambushers": 5,
  "Dragon": 35,
  "Hunger": 34,
  "People": 59
 },
 "xp": {
  "Knight": 16.0,
  "Bard": 14.0,
  "Scholar": 16.0,
  "Raiders of Ashford": 5.0,
  "Old lady with a medallion": 0,
  "Father who lost his son": 0.0,
  "Raiders of Copperhill": 15.0,
  "Smith with a spare blade": 0,
  "Hermit's hearth": 0.0,
  "Ambushers": 1.0,
  "Dragon": 76.0,
  "Hunger": 9.0,
  "People": 0.0
 },
 "goals": {
  "Ashford helps": null,
  "Birchwood helps": 120,
  "Copperhill helps": 60,
  "the end": null
 },
 "created": {
  "recovery": 135,
  "refill": 13,
  "interaction": 0,
  "burned": -340
 }
}
```

## Debrief

Defeat at tick 51 with one hero left standing in the final fight. Difficulty felt: 9 out of 10.

What decided it: the raiders. At Copperhill they turned out to be social, killed the Scholar while he was already travelling away, and did it 0.3 ticks before the Knight finished them. At Ashford they were psychological, and the Knight could neither win nor leave. The Bard then met a dragon he had the perfect type against, but the people fed it 6 a tick, exactly what he dealt. One more hero would have broken that stalemate. Our own mistakes: splitting up, and sending the Knight to Ashford unscouted.

Meaningful decisions: splitting the party, sending the Scholar away, the Knight choosing Ashford over the pass, the Bard choosing between giving, resting and waiting. Automatic: every blow. Threes at speed 3 are fully refunded, so harm 3 is always right and bigger blows are never better. The council was eight identical turns with no opposition.

Unclear rules: harm is refunded by recovery but a gift is not, which the text does not say; I spent 24 on the people believing it was. A traveller stays a target at the starting place for the whole trip, so retreat is impossible. Types are hidden until you have been hit. Perceive showed only the type, not the amount, level and speed promised. Whether a gift suits you is only seen on arrival.

Felt broken: waiting 4 ticks at the sanctuary took me from 28.2 to 40, and the dragon was feeding by then. The people actively strengthen the dragon without explanation. Being out for good at tick 5.7 would leave a real player watching for the whole evening.

One change: let a traveller leave the scene at once, or after one tick. That makes scouting, perceiving and retreating real choices instead of traps.
