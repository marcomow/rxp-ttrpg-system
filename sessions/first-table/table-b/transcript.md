# The hungry dragon, difficulty 2 of 10

## Preparation (the master's side)

Difficulty **2 of 10**. Same campaign, same dice seed and same briefing as the two other tables; only the strength of the negative and neutral side differs. The players were not told the number.

The scripted heroes win about 100% at 2, 68% at 5 and 18% at 9.

| Place | Who | Holds | Stance |
|---|---|---|---|
| crossroads | Knight | 18 physical | hero |
| crossroads | Bard | 16 social | hero |
| crossroads | Scholar | 16 psychological | hero |
| Ashford | Raiders of Ashford | 17 psychological | negative |
| Ashford | Old lady with a medallion | 13 physical | positive, once the trouble there is over |
| Birchwood | Council of Birchwood | 33 social | neutral |
| Birchwood | Father who lost his son | 11 social | positive, once the trouble there is over |
| Copperhill | Raiders of Copperhill | 12 social | negative |
| Copperhill | Smith with a spare blade | 15 psychological | positive, once the trouble there is over |
| sanctuary | Hermit's hearth | 13 physical, 13 social, 13 psychological | positive |
| mountain pass | Ambushers | 17 physical | negative |
| lair | Dragon | 48 psychological | has a goal: keep its strength at 80% |
| lair | Hunger | 9 common | eats at the dragon |
| crossroads | People | 48 psychological | neutral, prey of the dragon |

Roads, in ticks: crossroads to sanctuary 3, mountain pass 4, Ashford 5, Birchwood 4, Copperhill 3; sanctuary to crossroads 3; mountain pass to crossroads 4, lair 4; lair to mountain pass 4; Ashford to crossroads 5; Birchwood to crossroads 4; Copperhill to crossroads 3

The heroes win when the Dragon is at zero while somebody at the crossroads still lives, after any two of the three villages have been helped. They lose when the people are gone or all heroes are out.

The engine is the referee and plays the dragon, the raiders and everybody else by their goals and stances. One agent speaks for all three heroes. It got only the players' briefing (`briefing.md`).

## The session

Times are in ticks. *(hidden)* marks what the players could not see.

**Knight** `0.0`: Copperhill is three ticks off and it is raiders. All three of us walk in, we break them, we take the next village. Nobody walks alone.

**Bard** `0.0`: And who feeds the clock while we stroll together? The dragon is hungry now. Birchwood has a council, not raiders. Councils are what I am for. Let me go there alone.

**Scholar** `0.0`: Raiders are most likely physical. The Bard hits those at half strength, and I would be at half against a council. Splitting by type wastes nobody.

**Knight** `0.0`: I do not like it. If that council turns on you, you have sixteen and no one behind you.

**Bard** `0.0`: If it goes badly I walk home. Besides, you are strong against social folk too, Knight. If Copperhill falls quickly, come and find me.

**Scholar** `0.0`: One more rule for us all: put in three at a time. It lands after a single tick and recovery pays it all back. Big swings are for finishing.

**Knight** `0.0`: Small blows, then. Fine. But we wait in the village long enough to take what they offer, and we rest at the sanctuary before the pass. No heroics with half a heart.

**Bard** `0.0`: Rest if the dragon lets us. If the crossroads burns while we nap, I am writing that song about you.

**Scholar** `0.0`: Agreed: Copperhill for the Knight and me, Birchwood for the Bard. Meet at the crossroads, then the hermit, then the pass together.

**Knight** `0.0`: Copperhill. Stay on my left, Scholar.

*Thinking:* Nearest village, and raiders are probably physical, which I hit double.

Decision: `{"do": "travel", "to": "Copperhill"}`

Standing: Knight 18 at crossroads; Bard 16 at crossroads; Scholar 16 at crossroads; Raiders of Ashford 17 at Ashford; Council of Birchwood 33 at Birchwood; Raiders of Copperhill 12 at Copperhill; Ambushers 17 at mountain pass; Dragon 48 at lair; People 48 at crossroads

**Bard** `0.0`: Keep the kettle warm.

*Thinking:* A council should be social, where I hit double; going in parallel saves about eight ticks over going together.

Decision: `{"do": "travel", "to": "Birchwood"}`

Standing: Knight 18 at crossroads; Bard 16 at crossroads; Scholar 16 at crossroads; Raiders of Ashford 17 at Ashford; Council of Birchwood 33 at Birchwood; Raiders of Copperhill 12 at Copperhill; Ambushers 17 at mountain pass; Dragon 48 at lair; People 48 at crossroads

**Scholar** `0.0`: On your left, then.

*Thinking:* Psychological is strong against physical raiders and weak against a social council, so I belong with the Knight.

Decision: `{"do": "travel", "to": "Copperhill"}`

Standing: Knight 18 at crossroads; Bard 16 at crossroads; Scholar 16 at crossroads; Raiders of Ashford 17 at Ashford; Council of Birchwood 33 at Birchwood; Raiders of Copperhill 12 at Copperhill; Ambushers 17 at mountain pass; Dragon 48 at lair; People 48 at crossroads

- `2.1` Hunger puts 2 hunger on Dragon: -1 (left 47) *(hidden)*
- `3.0` Knight arrives at Copperhill
- `3.0` Scholar arrives at Copperhill

**Scholar** `3.0`: Odd. Neither of us recognises them, so they are not physical and not of my kind. Greedy rather than strong, perhaps. Let me read them.

**Knight** `3.0`: They bleed the same.

*Thinking:* A three-put lands in one tick and recovery refunds it; if they are social or economic I still hit double.

Decision: `{"do": "harm", "with": "gift", "to": "Raiders of Copperhill", "put": 3}`

Standing: Knight 18 at Copperhill; Bard 16 at crossroads; Scholar 16 at Copperhill; Raiders of Ashford 17 at Ashford; Council of Birchwood 33 at Birchwood; Raiders of Copperhill 12 at Copperhill; Ambushers 17 at mountain pass; Dragon 47 at lair; People 48 at crossroads

**Scholar** `3.0`

*Thinking:* We guessed physical and were wrong. One cheap tick tells us whether my blows are worth anything here.

Decision: `{"do": "perceive", "with": "gift", "to": "Raiders of Copperhill", "pool": "strength", "put": 3}`

Standing: Knight 18 at Copperhill; Bard 16 at crossroads; Scholar 16 at Copperhill; Raiders of Ashford 17 at Ashford; Council of Birchwood 33 at Birchwood; Raiders of Copperhill 12 at Copperhill; Ambushers 17 at mountain pass; Dragon 47 at lair; People 48 at crossroads

- `4.0` Knight puts 3 gift on Raiders of Copperhill: -6 (left 6) *(the players don't see what is left)*
- `4.0` Bard arrives at Birchwood
- `4.0` Scholar studies Raiders of Copperhill's strength
- `4.0` Raiders of Copperhill puts 3 strength on Scholar: -6 (left 7)

**Knight** `4.0`: They go for you, Scholar! Get your head down, I will finish them.

*Thinking:* They are down to about seven; six from me plus the Scholar's scratch should end it this tick.

Decision: `{"do": "harm", "with": "gift", "to": "Raiders of Copperhill", "put": 3}`

Standing: Knight 18 at Copperhill; Bard 16 at Birchwood; Scholar 10 at Copperhill; Raiders of Ashford 17 at Ashford; Council of Birchwood 33 at Birchwood; Raiders of Copperhill 6 at Copperhill; Ambushers 17 at mountain pass; Dragon 47 at lair; People 48 at crossroads

**Bard** `4.0`: Honoured councillors! A dragon is about to eat your best customers. Let me explain at length.

*Thinking:* Social against social doubles, they are slow (speed 1), and three at a time costs me nothing.

Decision: `{"do": "harm", "with": "gift", "to": "Council of Birchwood", "put": 3, "times": 2}`

Standing: Knight 18 at Copperhill; Bard 16 at Birchwood; Scholar 10 at Copperhill; Raiders of Ashford 17 at Ashford; Council of Birchwood 33 at Birchwood; Raiders of Copperhill 6 at Copperhill; Ambushers 17 at mountain pass; Dragon 47 at lair; People 48 at crossroads

**Scholar** `4.0`: Your captain has already left you, you know.

*Thinking:* Only half effect against social, but the last point or two could be exactly what the Knight lacks.

Decision: `{"do": "harm", "with": "gift", "to": "Raiders of Copperhill", "put": 3}`

Standing: Knight 18 at Copperhill; Bard 16 at Birchwood; Scholar 10 at Copperhill; Raiders of Ashford 17 at Ashford; Council of Birchwood 33 at Birchwood; Raiders of Copperhill 6 at Copperhill; Ambushers 17 at mountain pass; Dragon 47 at lair; People 48 at crossroads

- `4.2` Hunger puts 2 hunger on Dragon: -1 (left 46) *(hidden)*
- `5.0` Knight puts 3 gift on Raiders of Copperhill: -6 (left 0) *(the players don't see what is left)*
- `5.0` Bard puts 3 gift on Council of Birchwood: -6 (left 27)
- `5.0` Scholar puts 3 gift on Raiders of Copperhill: -0 (left 0) *(the players don't see what is left)*
- `5.0` Raiders of Copperhill's action fails
- `5.0` Raiders of Copperhill is out
- `5.0` goal met: Copperhill helps

**Knight** `5.0`: One village free, and it cost you six, Scholar. The smith is looking at you, not me. Take what he has. I am already thinking about Ashford.

**Scholar** `5.0`: Two villages are enough for the dragon to count. Ashford is ten ticks there and back.

**Knight** `5.0`: And if the smith has a gift for you, and the Bard gets one in Birchwood, whose is in Ashford? Mine, I would bet. I will look at the crossroads first and decide there.

**Knight** `5.0`: I will be on the road.

*Thinking:* The smith is not my type, so waiting here gains me nothing; the crossroads is on the way to everything.

Decision: `{"do": "travel", "to": "crossroads"}`

Standing: Knight 18 at Copperhill; Bard 16 at Birchwood; Scholar 10 at Copperhill; Raiders of Ashford 17 at Ashford; Council of Birchwood 27 at Birchwood; Ambushers 17 at mountain pass; Dragon 46 at lair; People 48 at crossroads

**Scholar** `5.0`: Good smith, I am told you have something with an edge.

*Thinking:* The smith is psychological like me, so the offer should suit me; a tick is a small price.

Decision: `{"do": "wait", "ticks": 1}`

Standing: Knight 18 at Copperhill; Bard 16 at Birchwood; Scholar 10 at Copperhill; Raiders of Ashford 17 at Ashford; Council of Birchwood 27 at Birchwood; Ambushers 17 at mountain pass; Dragon 46 at lair; People 48 at crossroads

- `5.2` Smith with a spare blade gives 15 help: Scholar's gift +15
- `5.2` Smith with a spare blade is out

**Scholar** `5.2`: Twenty-five! I have never felt so sharp. Wait for me, Knight.

*Thinking:* Everything useful at Copperhill is done, and the people at the crossroads are alone.

Decision: `{"do": "travel", "to": "crossroads"}`

Standing: Knight 18 at Copperhill; Bard 16 at Birchwood; Scholar 25 at Copperhill; Raiders of Ashford 17 at Ashford; Council of Birchwood 27 at Birchwood; Ambushers 17 at mountain pass; Dragon 46 at lair; People 48 at crossroads

- `6.0` Bard puts 3 gift on Council of Birchwood: -6 (left 21)

**Bard** `6.0`: Point the second. Point the second has eleven parts. No, councillor, please, sit.

*Thinking:* Exactly four more small arguments break them, and each one is refunded.

Decision: `{"do": "harm", "with": "gift", "to": "Council of Birchwood", "put": 3, "times": 4}`

Standing: Knight 18 at Copperhill; Bard 16 at Birchwood; Scholar 25 at Copperhill; Raiders of Ashford 17 at Ashford; Council of Birchwood 21 at Birchwood; Ambushers 17 at mountain pass; Dragon 46 at lair; People 48 at crossroads

- `6.3` Hunger puts 2 hunger on Dragon: -1 (left 45) *(hidden)*
- `7.0` Bard puts 3 gift on Council of Birchwood: -6 (left 15)
- `8.0` Knight arrives at crossroads
- `8.0` Bard puts 3 gift on Council of Birchwood: -6 (left 9)

**Knight** `8.0`: The Bard cannot be back before fourteen anyway. I am going to Ashford alone. If those raiders are like the last ones, they barely scratch me.

**Scholar** `8.0`: You will be back at twenty-one or later. If the dragon arrives at eighteen, it is me and a lute against it.

**Knight** `8.0`: Then you hold three ticks, with twenty-five in you and your kind of mind strong against its kind of body. I come back half again as big. I think that is the better trade.

**Scholar** `8.0`: I think it is a gamble. But I would rather gamble on the village than on the dragon. Go.

**Knight** `8.0`: Hold the crossroads.

*Thinking:* The Bard needs until 14 to return, so Ashford costs only about seven real ticks, helps a third village in case, and probably has the gift that suits a physical hero.

Decision: `{"do": "travel", "to": "Ashford"}`

Standing: Knight 18 at crossroads; Bard 16 at Birchwood; Scholar 25 at Copperhill; Raiders of Ashford 17 at Ashford; Council of Birchwood 9 at Birchwood; Ambushers 17 at mountain pass; Dragon 45 at lair; People 48 at crossroads

- `8.2` Scholar arrives at crossroads

**Scholar** `8.2`: Listen, all of you. Bar the doors, count the children, fill the buckets. You are stronger than you think.

*Thinking:* I have time to spare until the others return. A three-point gift should be refunded by recovery, so the crowd grows for free. I want to see whether that holds while I am above my normal sixteen.

Decision: `{"do": "gift", "with": "gift", "to": "People", "into": "lives", "put": 3}`

Standing: Knight 18 at crossroads; Bard 16 at Birchwood; Scholar 25 at crossroads; Raiders of Ashford 17 at Ashford; Council of Birchwood 9 at Birchwood; Ambushers 17 at mountain pass; Dragon 45 at lair; People 48 at crossroads

- `8.4` Hunger puts 2 hunger on Dragon: -1 (left 44) *(hidden)*
- `9.0` Bard puts 3 gift on Council of Birchwood: -6 (left 3)
- `9.2` Scholar gives 3 gift: People's lives +3

**Scholar** `9.2`: Note for the others: what I carry above sixteen does not grow back. The smith's gift is a purse, not a well.

**Scholar** `9.2`: I will keep watch on the pass road.

*Thinking:* The surplus is not refunded, so giving more away now is a real cost. Scouting the pass alone would waste it on an ambush.

Decision: `{"do": "wait", "ticks": 2}`

Standing: Knight 18 at crossroads; Bard 16 at Birchwood; Scholar 22 at crossroads; Raiders of Ashford 17 at Ashford; Council of Birchwood 3 at Birchwood; Ambushers 17 at mountain pass; Dragon 44 at lair; People 51 at crossroads

- `10.0` Bard puts 3 gift on Council of Birchwood: -3 (left 0)
- `10.0` Council of Birchwood is out
- `10.0` goal met: Birchwood helps

**Bard** `10.0`: The council agrees, unanimously, that I may stop talking. You at the back, sir. You have been wanting to say something.

*Thinking:* The father is social like me, so his gift suits me; the Scholar got his within a fraction of a tick.

Decision: `{"do": "wait", "ticks": 1}`

Standing: Knight 18 at crossroads; Bard 16 at Birchwood; Scholar 22 at crossroads; Raiders of Ashford 17 at Ashford; Ambushers 17 at mountain pass; Dragon 44 at lair; People 51 at crossroads

- `10.2` Father who lost his son gives 11 help: Bard's gift +11
- `10.2` Father who lost his son is out

**Bard** `10.2`: I will carry his name to the lair, and yours with it.

*Thinking:* Two villages are done, so the end counts now. Regroup with the Scholar at the crossroads.

Decision: `{"do": "travel", "to": "crossroads"}`

Standing: Knight 18 at crossroads; Bard 27 at Birchwood; Scholar 22 at crossroads; Raiders of Ashford 17 at Ashford; Ambushers 17 at mountain pass; Dragon 44 at lair; People 51 at crossroads

- `10.5` Hunger puts 2 hunger on Dragon: -1 (left 43) *(hidden)*
- `12.6` Hunger puts 2 hunger on Dragon: -1 (left 42) *(hidden)*

**Scholar** `12.6`: Was that smoke over the pass, or weather?

*Thinking:* The Bard is two ticks out. Holding position keeps the surplus intact.

Decision: `{"do": "wait", "ticks": 1}`

Standing: Knight 18 at crossroads; Bard 27 at Birchwood; Scholar 22 at crossroads; Raiders of Ashford 17 at Ashford; Ambushers 17 at mountain pass; Dragon 42 at lair; People 51 at crossroads

- `13.0` Knight arrives at Ashford

**Scholar** `13.0`

*Thinking:* Still waiting for the Bard; nothing here needs doing.

Decision: `{"do": "wait", "ticks": 1}`

Standing: Knight 18 at Ashford; Bard 27 at Birchwood; Scholar 22 at crossroads; Raiders of Ashford 17 at Ashford; Ambushers 17 at mountain pass; Dragon 42 at lair; People 51 at crossroads

**Knight** `13.0`: Copperhill sends its regards. Madam, step behind me.

*Thinking:* Old lady is physical, so the gift is mine. The raiders are probably social like the last band: I hit double, they hit me at half.

Decision: `{"do": "harm", "with": "gift", "to": "Raiders of Ashford", "put": 3}`

Standing: Knight 18 at Ashford; Bard 27 at Birchwood; Scholar 22 at crossroads; Raiders of Ashford 17 at Ashford; Ambushers 17 at mountain pass; Dragon 42 at lair; People 51 at crossroads

- `14.0` Knight puts 3 gift on Raiders of Ashford: -1 (left 16) *(the players don't see what is left)*
- `14.0` Raiders of Ashford puts 3 strength on Knight: -6 (left 9)

**Knight** `14.0`: I was wrong. My blade slides off them and every word they say goes through my armour. These are your kind, Scholar, not the Bard's. Two more of those and I am dead.

**Scholar** `14.0`: Then run! A medallion is worth nothing to a corpse.

**Scholar** `14.0`: I cannot reach him. Five ticks. I cannot reach him.

*Thinking:* Ashford is five ticks away, far too late to help; the Bard arrives in a fraction of a tick and we need to decide together.

Decision: `{"do": "wait", "ticks": 1}`

Standing: Knight 12 at Ashford; Bard 27 at Birchwood; Scholar 22 at crossroads; Raiders of Ashford 16 at Ashford; Ambushers 17 at mountain pass; Dragon 42 at lair; People 51 at crossroads

**Knight** `14.0`: I am sorry, madam. I will send someone better suited. Riding now!

*Thinking:* I do 1 a tick, they do 6: staying is certain death at tick 16. I do not know whether they can hit me on the way out, but leaving is the only line where I may live.

Decision: `{"do": "travel", "to": "crossroads"}`

Standing: Knight 12 at Ashford; Bard 27 at Birchwood; Scholar 22 at crossroads; Raiders of Ashford 16 at Ashford; Ambushers 17 at mountain pass; Dragon 42 at lair; People 51 at crossroads

- `14.2` Bard arrives at crossroads

**Bard** `14.2`: Two councils of listeners fewer, eleven more reasons to fight. Where is the Knight?

**Scholar** `14.2`: Running from Ashford with raiders behind him. Physical against psychological. I told him two villages were enough.

**Bard** `14.2`: You also told him to go. We both like him. We wait for him.

**Bard** `14.2`

*Thinking:* Whether the Knight lives decides if we go to Ashford, the sanctuary or the pass, and we learn that within two ticks.

Decision: `{"do": "wait", "ticks": 1}`

Standing: Knight 12 at Ashford; Bard 27 at crossroads; Scholar 22 at crossroads; Raiders of Ashford 16 at Ashford; Ambushers 17 at mountain pass; Dragon 42 at lair; People 51 at crossroads

**Scholar** `14.2`

*Thinking:* Same: hold the surplus and find out whether the Knight got clear.

Decision: `{"do": "wait", "ticks": 1}`

Standing: Knight 12 at Ashford; Bard 27 at crossroads; Scholar 22 at crossroads; Raiders of Ashford 16 at Ashford; Ambushers 17 at mountain pass; Dragon 42 at lair; People 51 at crossroads

- `14.7` Hunger puts 2 hunger on Dragon: -1 (left 41) *(hidden)*
- `15.0` Raiders of Ashford puts 3 strength on Knight: -6 (left 6)
- `16.0` Raiders of Ashford puts 3 strength on Knight: -6 (left 0)
- `16.0` Knight is out

**Bard** `16.0`: ...The birds have stopped over Ashford way. He is gone, is he not.

**Scholar** `16.0`: He is. And I let him go with a guess about raiders, after our first guess about raiders had already been wrong. Scout before you strike. That was the lesson of Copperhill, and I did not say it aloud.

**Bard** `16.0`: Then we go up now, angry, and finish it. For him.

**Scholar** `16.0`: No. That is the same mistake with a better tune. The pass is an ambush we know of. The dragon is starving and must come here. Every tick it waits, we get stronger and it does not get fed.

**Bard** `16.0`: You want to make these people bait.

**Scholar** `16.0`: They are bait already. I want them to be bait with a wall around them. You carry eleven that will never grow back. Pour it into me, and once you are down to sixteen, everything you give is refunded. You become a spring.

**Bard** `16.0`: A spring. He would have laughed at that. All right, but I am singing his name while I do it, and if the dragon has not come soon, I go up that road.

**Bard** `16.0`: There was a knight who went alone...

*Thinking:* Social into psychological is 1 to 1, so the surplus is moved, not lost. Once I am at my normal 16, three a tick is free growth for the party.

Decision: `{"do": "gift", "with": "gift", "to": "Scholar", "into": "gift", "put": 3, "times": 4}`

Standing: Bard 27 at crossroads; Scholar 22 at crossroads; Raiders of Ashford 15 at Ashford; Ambushers 17 at mountain pass; Dragon 41 at lair; People 51 at crossroads

**Scholar** `16.0`

*Thinking:* I am above my cap, so acting costs me and waiting does not. Let the Bard fill me up.

Decision: `{"do": "wait", "ticks": 2}`

Standing: Bard 27 at crossroads; Scholar 22 at crossroads; Raiders of Ashford 15 at Ashford; Ambushers 17 at mountain pass; Dragon 41 at lair; People 51 at crossroads

- `16.8` Hunger puts 2 hunger on Dragon: -1 (left 40) *(hidden)*
- `17.0` Bard gives 3 gift: Scholar's gift +3

**Bard** `17.0`: ...with a shield as wide as a door...

*Thinking:* Keep moving the surplus; three more and I am at the point where it becomes free.

Decision: `{"do": "gift", "with": "gift", "to": "Scholar", "into": "gift", "put": 3, "times": 3}`

Standing: Bard 24 at crossroads; Scholar 25 at crossroads; Raiders of Ashford 15 at Ashford; Ambushers 17 at mountain pass; Dragon 40 at lair; People 51 at crossroads

- `18.0` Bard gives 3 gift: Scholar's gift +3

**Scholar** `18.0`: Keep going. It feels like remembering things I never learned.

*Thinking:* Anything I do above 16 is paid from the surplus. Waiting is the efficient choice.

Decision: `{"do": "wait", "ticks": 3}`

Standing: Bard 21 at crossroads; Scholar 28 at crossroads; Raiders of Ashford 15 at Ashford; Ambushers 17 at mountain pass; Dragon 40 at lair; People 51 at crossroads

**Bard** `18.0`: ...and he never once let anyone else go first.

*Thinking:* Two more ticks of surplus, then the spring starts.

Decision: `{"do": "gift", "with": "gift", "to": "Scholar", "into": "gift", "put": 3, "times": 3}`

Standing: Bard 21 at crossroads; Scholar 28 at crossroads; Raiders of Ashford 15 at Ashford; Ambushers 17 at mountain pass; Dragon 40 at lair; People 51 at crossroads

- `18.9` Hunger puts 2 hunger on Dragon: -1 (left 39) *(hidden)*
- `19.0` Bard gives 3 gift: Scholar's gift +3

**Bard** `19.0`: Second verse, then. The one with his terrible jokes.

*Thinking:* This one is partly refunded, the next ones fully: from here the party grows by three a tick.

Decision: `{"do": "gift", "with": "gift", "to": "Scholar", "into": "gift", "put": 3, "times": 4}`

Standing: Bard 18 at crossroads; Scholar 31 at crossroads; Raiders of Ashford 15 at Ashford; Ambushers 17 at mountain pass; Dragon 39 at lair; People 51 at crossroads

- `20.0` Bard gives 3 gift: Scholar's gift +3

> Refused by the rules: `{"hero": "Scholar", "do": "wait", "ticks": 3, "say": "Quiet. Listen. No, nothing yet.", "why": "Still the receiver; still watching the pass."}`: it is Bard's decision now, not Scholar's

**Bard** `20.0`: Now let us see if the well fills itself.

*Thinking:* I am at 15 of 16. If the refund works, this costs nothing; if I drop to 12 the theory was wrong and we go up the road.

Decision: `{"do": "gift", "with": "gift", "to": "Scholar", "into": "gift", "put": 3, "times": 4}`

Standing: Bard 15 at crossroads; Scholar 34 at crossroads; Raiders of Ashford 15 at Ashford; Ambushers 17 at mountain pass; Dragon 39 at lair; People 51 at crossroads

- `21.0` Bard gives 3 gift: Scholar's gift +3
- `21.0` Hunger puts 2 hunger on Dragon: -1 (left 38) *(hidden)*

**Scholar** `21.0`: Stop. Stop! You are at twelve. It did not come back. A gift is gone from the giver, only effort is refunded. My theory was wrong and you paid three for it.

**Bard** `21.0`: So I am a purse too. Lovely. Seven a tick of theory, and I have the hangover.

**Scholar** `21.0`: I have thirty-seven. I will stand in front.

*Thinking:* With 37 I am now the shield; spending any of it before the dragon shows itself is waste.

Decision: `{"do": "wait", "ticks": 2}`

Standing: Bard 12 at crossroads; Scholar 37 at crossroads; Raiders of Ashford 15 at Ashford; Ambushers 17 at mountain pass; Dragon 38 at lair; People 51 at crossroads

**Bard** `21.0`: Let me at least learn their names while I catch my breath.

*Thinking:* Cheap test: does working at something ordinary bring back any of what I gave away? If not, only the hermit can.

Decision: `{"do": "perceive", "with": "gift", "to": "People", "pool": "lives", "put": 3}`

Standing: Bard 12 at crossroads; Scholar 37 at crossroads; Raiders of Ashford 15 at Ashford; Ambushers 17 at mountain pass; Dragon 38 at lair; People 51 at crossroads

- `22.0` Bard studies People's lives

**Bard** `22.0`: Twelve still. All right. The hermit is three ticks away. I can be back by thirty, whole again.

**Scholar** `22.0`: We could both go, and you could pour and rest and pour. But then nobody stands between the dragon and fifty-one people.

**Bard** `22.0`: One of us has to be here if it comes. You have thirty-seven and I have twelve; it is not a hard sum. Do not fight it alone for long.

**Bard** `22.0`: If you hear wings, shout. I will hear you.

*Thinking:* Nothing here heals me, and at 12 a couple of dragon blows end me. Six or seven ticks away is a gamble the Scholar can cover.

Decision: `{"do": "travel", "to": "sanctuary"}`

Standing: Bard 12 at crossroads; Scholar 37 at crossroads; Raiders of Ashford 15 at Ashford; Ambushers 17 at mountain pass; Dragon 38 at lair; People 51 at crossroads

- `23.1` Hunger puts 2 hunger on Dragon: -1 (left 37) *(hidden)*

**Scholar** `23.1`: Everyone to the cellar who fits in the cellar.

*Thinking:* Guard duty. My strength only goes down when I act.

Decision: `{"do": "wait", "ticks": 3}`

Standing: Bard 12 at crossroads; Scholar 37 at crossroads; Raiders of Ashford 15 at Ashford; Ambushers 17 at mountain pass; Dragon 37 at lair; People 51 at crossroads

- `25.0` Bard arrives at sanctuary

**Scholar** `25.0`

*Thinking:* Holding the crossroads until the Bard returns.

Decision: `{"do": "wait", "ticks": 2}`

Standing: Bard 12 at sanctuary; Scholar 37 at crossroads; Raiders of Ashford 15 at Ashford; Ambushers 17 at mountain pass; Dragon 37 at lair; People 51 at crossroads

**Bard** `25.0`: Hermit, you look like a man who enjoys silence. I will try.

*Thinking:* Resting at the hearth should restore me; one tick first to see how fast it works.

Decision: `{"do": "wait", "ticks": 1}`

Standing: Bard 12 at sanctuary; Scholar 37 at crossroads; Raiders of Ashford 15 at Ashford; Ambushers 17 at mountain pass; Dragon 37 at lair; People 51 at crossroads

- `25.2` Hunger puts 2 hunger on Dragon: -1 (left 36) *(hidden)*
- `26.0` Hermit's hearth gives 3 physical: Bard's gift +3

**Bard** `26.0`: Three embers, and all of them busy. One more breath, hermit.

*Thinking:* One more tick fills me, and I will see whether the hearth overfills like the villagers did.

Decision: `{"do": "wait", "ticks": 1}`

Standing: Bard 15 at sanctuary; Scholar 37 at crossroads; Raiders of Ashford 15 at Ashford; Ambushers 17 at mountain pass; Dragon 36 at lair; People 51 at crossroads

- `26.4` Hermit's hearth gives 1 physical: Bard's gift +1
- `27.1` Dragon arrives at mountain pass *(hidden)*

**Scholar** `27.1`

*Thinking:* Bard will be back about tick 30.

Decision: `{"do": "wait", "ticks": 3}`

Standing: Bard 16 at sanctuary; Scholar 37 at crossroads; Raiders of Ashford 15 at Ashford; Ambushers 17 at mountain pass; Dragon 36 at mountain pass; People 51 at crossroads

**Bard** `27.1`: Thank you, hermit. Worst audience of my life, best soup.

*Thinking:* The hearth stops exactly at my normal sixteen, so staying gains nothing more.

Decision: `{"do": "travel", "to": "crossroads"}`

Standing: Bard 16 at sanctuary; Scholar 37 at crossroads; Raiders of Ashford 15 at Ashford; Ambushers 17 at mountain pass; Dragon 36 at mountain pass; People 51 at crossroads

- `27.3` Hunger puts 2 hunger on Dragon: -1 (left 35) *(hidden)*
- `28.1` Ambushers puts 3 strength on Hunger: -6 (left 3) *(hidden)*
- `28.8` Ambushers puts 2 strength on Hunger: -3 (left 0) *(hidden)*
- `28.8` Hunger is out *(hidden)*
- `30.1` Bard arrives at crossroads

**Bard** `30.1`: Sixteen again. Now can we go up?

**Scholar** `30.1`: Up there is an ambush of unknown kind, and then a dragon of unknown kind in its own house. Here there is only the dragon, and we strike first when it lands.

**Bard** `30.1`: And if it does not come? Or comes by another road while we sit?

**Scholar** `30.1`: The story says it comes here. Give me ten ticks. If the sky is still empty at forty, I will walk up the pass in front of you.

**Bard** `30.1`: Ten. I am counting them out loud.

**Scholar** `30.1`

*Thinking:* Defending skips the ambush and lets us both strike as the dragon lands. We are as strong as we can get, except for costly round trips.

Decision: `{"do": "wait", "ticks": 5}`

Standing: Bard 16 at crossroads; Scholar 37 at crossroads; Raiders of Ashford 15 at Ashford; Ambushers 17 at mountain pass; Dragon 35 at mountain pass; People 51 at crossroads

**Bard** `30.1`: One. Two. Three...

*Thinking:* I would rather go, but I promised ten ticks and nobody should be alone again.

Decision: `{"do": "wait", "ticks": 5}`

Standing: Bard 16 at crossroads; Scholar 37 at crossroads; Raiders of Ashford 15 at Ashford; Ambushers 17 at mountain pass; Dragon 35 at mountain pass; People 51 at crossroads

- `31.1` Dragon arrives at crossroads

**Scholar** `31.1`: NOW! You are tired, old thing. You are so very tired.

*Thinking:* It is not of my kind or the Bards, so physical or supernatural, and my type is strong against both. Small quick blows.

Decision: `{"do": "harm", "with": "gift", "to": "Dragon", "put": 3}`

Standing: Bard 16 at crossroads; Scholar 37 at crossroads; Raiders of Ashford 15 at Ashford; Ambushers 17 at mountain pass; Dragon 35 at crossroads; People 51 at crossroads

**Bard** `31.1`: One to one, he said. Let me see what you are made of.

*Thinking:* If it is supernatural I hit double, if physical only half. Learning its amount and level is worth one tick, and we never scouted Ashford.

Decision: `{"do": "perceive", "with": "gift", "to": "Dragon", "pool": "strength", "put": 3}`

Standing: Bard 16 at crossroads; Scholar 37 at crossroads; Raiders of Ashford 15 at Ashford; Ambushers 17 at mountain pass; Dragon 35 at crossroads; People 51 at crossroads

- `32.1` People gives 4 lives: Dragon's strength +4
- `32.1` Scholar puts 3 gift on Dragon: -6 (left 33) *(the players don't see what is left)*
- `32.1` Bard studies Dragon's strength

**Bard** `32.1`: It is one of yours, Scholar! All hunger and dread, no scales worth the name. Thirty-three, and the crowd is feeding it four a tick. My words cut it double!

**Scholar** `32.1`: Then together. You were never hungry. You were only afraid of being empty.

*Thinking:* We take twelve a tick between us and it regains four; it runs out in four or five ticks, long before the people do.

Decision: `{"do": "harm", "with": "gift", "to": "Dragon", "put": 3, "times": 2}`

Standing: Bard 16 at crossroads; Scholar 37 at crossroads; Raiders of Ashford 15 at Ashford; Ambushers 17 at mountain pass; Dragon 33 at crossroads; People 47 at crossroads

**Bard** `32.1`: There was a knight who went alone, with a shield as wide as a door!

*Thinking:* Social is strong against psychological: six per blow at no lasting cost.

Decision: `{"do": "harm", "with": "gift", "to": "Dragon", "put": 3, "times": 2}`

Standing: Bard 16 at crossroads; Scholar 37 at crossroads; Raiders of Ashford 15 at Ashford; Ambushers 17 at mountain pass; Dragon 33 at crossroads; People 47 at crossroads

- `33.1` People gives 4 lives: Dragon's strength +4
- `33.1` Scholar puts 3 gift on Dragon: -6 (left 31)
- `33.1` Dragon puts 5 strength on Scholar: -10 (left 24)
- `33.1` Bard puts 3 gift on Dragon: -6 (left 20)
- `34.1` People gives 4 lives: Dragon's strength +4
- `34.1` Scholar puts 3 gift on Dragon: -6 (left 22)
- `34.1` Dragon puts 5 strength on Bard: -2 (left 14)
- `34.1` Bard puts 3 gift on Dragon: -6 (left 11)

**Scholar** `34.1`: That one hurt. Keep singing, it is listening!

*Thinking:* Fourteen left, refilled by four a tick; two more rounds should end it and I can take two more hits like that.

Decision: `{"do": "harm", "with": "gift", "to": "Dragon", "put": 3, "times": 2}`

Standing: Bard 14 at crossroads; Scholar 27 at crossroads; Raiders of Ashford 15 at Ashford; Ambushers 17 at mountain pass; Dragon 14 at crossroads; People 39 at crossroads

**Bard** `34.1`: And he never once let anyone else go first!

*Thinking:* Its attacks barely touch me and mine cut double; just keep the rhythm.

Decision: `{"do": "harm", "with": "gift", "to": "Dragon", "put": 3, "times": 2}`

Standing: Bard 14 at crossroads; Scholar 27 at crossroads; Raiders of Ashford 15 at Ashford; Ambushers 17 at mountain pass; Dragon 14 at crossroads; People 39 at crossroads

- `35.1` People gives 4 lives: Dragon's strength +4
- `35.1` Scholar puts 3 gift on Dragon: -6 (left 12)
- `35.1` Dragon puts 5 strength on Bard: -2 (left 12)
- `35.1` Bard puts 3 gift on Dragon: -6 (left 1)
- `35.9` Dragon puts 4 strength on Bard: -2 (left 10)
- `36.1` People gives 4 lives: Dragon's strength +4
- `36.1` Scholar puts 3 gift on Dragon: -5 (left 0)
- `36.1` Bard puts 3 gift on Dragon: -0 (left 0)
- `36.1` Dragon is out
- `36.1` goal met: the end

## The end

**The heroes win** at tick 36.1 (goal).

```
{
 "end": "goal",
 "winner": "party",
 "ticks": 361,
 "left": {
  "party": 37,
  "negative": 32,
  "source": 52,
  "hunger": 0,
  "neutral": 31
 },
 "lost": {
  "Knight": 18,
  "Bard": 6,
  "Scholar": 16,
  "Raiders of Ashford": 2,
  "Old lady with a medallion": 0,
  "Father who lost his son": 0,
  "Raiders of Copperhill": 12,
  "Smith with a spare blade": 0,
  "Hermit's hearth": 0,
  "Ambushers": 0,
  "Dragon": 64,
  "Hunger": 9,
  "People": 0
 },
 "spent": {
  "Knight": 9,
  "Bard": 51,
  "Scholar": 24,
  "Raiders of Ashford": 9,
  "Old lady with a medallion": 0,
  "Father who lost his son": 11,
  "Raiders of Copperhill": 3,
  "Smith with a spare blade": 15,
  "Hermit's hearth": 4,
  "Ambushers": 5,
  "Dragon": 19,
  "Hunger": 26,
  "People": 20
 },
 "xp": {
  "Knight": 18.0,
  "Bard": 6.0,
  "Scholar": 16.0,
  "Raiders of Ashford": 2.0,
  "Old lady with a medallion": 0,
  "Father who lost his son": 0.0,
  "Raiders of Copperhill": 12.0,
  "Smith with a spare blade": 0.0,
  "Hermit's hearth": 0.0,
  "Ambushers": 0.0,
  "Dragon": 64.0,
  "Hunger": 9.0,
  "People": 0.0
 },
 "goals": {
  "Ashford helps": null,
  "Birchwood helps": 100,
  "Copperhill helps": 50,
  "the end": 361
 },
 "created": {
  "recovery": 119,
  "refill": 4,
  "interaction": 0,
  "burned": -283
 }
}
```

## Debrief

We won at tick 36.1, but lost the Knight at 16.

What decided it: two choices. Sending the Knight alone to Ashford on the guess that all raiders are alike killed him in two blows; he did 1 a tick and they did 6. Afterwards we stayed at the crossroads instead of climbing the pass. The dragon came to us, we skipped the ambush, and both survivors happened to hit it double. The fight lasted five ticks.

Difficulty felt: 5 of 10. Ashford was a 9, the villages before it a 2, the dragon a 4.

Meaningful: splitting the party, who goes to Ashford, moving the Bard's surplus to the Scholar, going for healing while the dragon might land, defend or attack. Automatic: every single attack. Three points per tick is the best answer in every fight, because it is refunded and lands at once. I never saw a reason to swing bigger.

Unclear: gifts are not refunded, although the rules say recovery returns what you put in, and the Bard paid three points to find out. Nothing says you can be hit while leaving; travel gives no escape, so the Knight was dead the moment he saw the enemy's type. Resources above the maximum are allowed but not explained. Waits end at odd times. It is not said that the people feed the dragon rather than being hit.

Broken or exploitable: waiting for the dragon at home looks clearly better than the lair and the pass, so a third of the map can be ignored. The dragon spends its turns on heroes and drains the crowd only slowly. The referee also shows the Knight what the Scholar can see far away. Repeats stop whenever anything changes nearby, which makes long fights chatty.

One change: make leaving a fight possible at a price, for example one last blow and then you are away. Wrong guesses would then hurt instead of being an instant death sentence, and scouting would still be worth its tick.
