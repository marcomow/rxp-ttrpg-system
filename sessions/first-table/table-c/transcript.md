# The hungry dragon, difficulty 5 of 10

## Preparation (the master's side)

Difficulty **5 of 10**. Same campaign, same dice seed and same briefing as the two other tables; only the strength of the negative and neutral side differs. The players were not told the number.

The scripted heroes win about 100% at 2, 68% at 5 and 18% at 9.

| Place | Who | Holds | Stance |
|---|---|---|---|
| crossroads | Knight | 18 physical | hero |
| crossroads | Bard | 16 social | hero |
| crossroads | Scholar | 16 psychological | hero |
| Ashford | Raiders of Ashford | 20 psychological | negative |
| Ashford | Old lady with a medallion | 13 physical | positive, once the trouble there is over |
| Birchwood | Council of Birchwood | 39 social | neutral |
| Birchwood | Father who lost his son | 11 social | positive, once the trouble there is over |
| Copperhill | Raiders of Copperhill | 14 social | negative |
| Copperhill | Smith with a spare blade | 15 psychological | positive, once the trouble there is over |
| sanctuary | Hermit's hearth | 13 physical, 13 social, 13 psychological | positive |
| mountain pass | Ambushers | 20 physical | negative |
| lair | Dragon | 56 psychological | has a goal: keep its strength at 80% |
| lair | Hunger | 9 common | eats at the dragon |
| crossroads | People | 56 psychological | neutral, prey of the dragon |

Roads, in ticks: crossroads to sanctuary 3, mountain pass 4, Ashford 5, Birchwood 4, Copperhill 3; sanctuary to crossroads 3; mountain pass to crossroads 4, lair 4; lair to mountain pass 4; Ashford to crossroads 5; Birchwood to crossroads 4; Copperhill to crossroads 3

The heroes win when the Dragon is at zero while somebody at the crossroads still lives, after any two of the three villages have been helped. They lose when the people are gone or all heroes are out.

The engine is the referee and plays the dragon, the raiders and everybody else by their goals and stances. One agent speaks for all three heroes. It got only the players' briefing (`briefing.md`).

## The session

Times are in ticks. *(hidden)* marks what the players could not see.

**Knight** `0.0`: Copperhill is three ticks off and it has raiders. All three of us go, we hit them together, we are done by supper. Never split the party.

**Bard** `0.0`: Lovely rule, and it will get these people eaten. My songs bounce off men with axes, they only work at half. A council, though? Whether they are proud or frightened, I hit them double. Send me to Birchwood alone.

**Scholar** `0.0`: She is right about the types. Your blade and my arguments are both strong against raiders, hers are not. And brutes do only half to me, so I should stand in front, not you.

**Knight** `0.0`: The bookworm in front of the knight. My order will never hear of this. And if the council turns out to have guards, Bard? Nobody will be there to pull you out.

**Bard** `0.0`: Then I leave at the first bruise. Promise. What about Ashford? Three villages in trouble and we only need two.

**Scholar** `0.0`: Ashford is the farthest. We decide once we know how hungry the dragon is. After two villages we rest at the hearth, study the pass before walking into it, and meet the dragon at full strength.

**Knight** `0.0`: I do not like leaving anybody behind, for the record. But fine: Copperhill for us, Birchwood for you, and everybody meets back here at the crossroads.

**Knight** `0.0`: Copperhill. Keep up, Scholar.

*Thinking:* Nearest village, raiders are probably physical and I am strong against that.

Decision: `{"do": "travel", "to": "Copperhill"}`

Standing: Knight 18 at crossroads; Bard 16 at crossroads; Scholar 16 at crossroads; Raiders of Ashford 20 at Ashford; Council of Birchwood 39 at Birchwood; Raiders of Copperhill 14 at Copperhill; Ambushers 20 at mountain pass; Dragon 56 at lair; People 56 at crossroads

**Bard** `0.0`: Save me a seat at the inn.

*Thinking:* I am strong against both social and psychological, which a council must be; useless against raiders. Splitting saves time.

Decision: `{"do": "travel", "to": "Birchwood"}`

Standing: Knight 18 at crossroads; Bard 16 at crossroads; Scholar 16 at crossroads; Raiders of Ashford 20 at Ashford; Council of Birchwood 39 at Birchwood; Raiders of Copperhill 14 at Copperhill; Ambushers 20 at mountain pass; Dragon 56 at lair; People 56 at crossroads

**Scholar** `0.0`

*Thinking:* Double damage on physical raiders and I take only half from them, so I am the natural shield.

Decision: `{"do": "travel", "to": "Copperhill"}`

Standing: Knight 18 at crossroads; Bard 16 at crossroads; Scholar 16 at crossroads; Raiders of Ashford 20 at Ashford; Council of Birchwood 39 at Birchwood; Raiders of Copperhill 14 at Copperhill; Ambushers 20 at mountain pass; Dragon 56 at lair; People 56 at crossroads

- `1.8` Hunger puts 2 hunger on Dragon: -1 (left 55) *(hidden)*
- `3.0` Knight arrives at Copperhill
- `3.0` Scholar arrives at Copperhill

**Scholar** `3.0`: Odd. We always recognise our own kind, and neither of us recognises them. So they are not plain brutes. Greedy men, maybe. My words may work only at half.

**Knight** `3.0`: Then I cut and you watch what happens.

*Thinking:* Small strikes are repaid by recovery, so I test them for free. If they are not physical or psychological, I am probably still strong.

Decision: `{"do": "harm", "with": "gift", "to": "Raiders of Copperhill", "put": 3}`

Standing: Knight 18 at Copperhill; Bard 16 at crossroads; Scholar 16 at Copperhill; Raiders of Ashford 20 at Ashford; Council of Birchwood 39 at Birchwood; Raiders of Copperhill 14 at Copperhill; Ambushers 20 at mountain pass; Dragon 55 at lair; People 56 at crossroads

**Scholar** `3.0`: Put down the axes, gentlemen, and think about your pensions.

*Thinking:* One free probe shows whether I work at double or half.

Decision: `{"do": "harm", "with": "gift", "to": "Raiders of Copperhill", "put": 3}`

Standing: Knight 18 at Copperhill; Bard 16 at crossroads; Scholar 16 at Copperhill; Raiders of Ashford 20 at Ashford; Council of Birchwood 39 at Birchwood; Raiders of Copperhill 14 at Copperhill; Ambushers 20 at mountain pass; Dragon 55 at lair; People 56 at crossroads

- `3.6` Hunger puts 2 hunger on Dragon: -1 (left 54) *(hidden)*
- `4.0` Knight puts 3 gift on Raiders of Copperhill: -6 (left 8) *(the players don't see what is left)*
- `4.0` Bard arrives at Birchwood
- `4.0` Scholar puts 3 gift on Raiders of Copperhill: -1 (left 7) *(the players don't see what is left)*
- `4.0` Raiders of Copperhill puts 3 strength on Scholar: -6 (left 7)

**Scholar** `4.0`: Ow. They mock better than they fight. Social, all of them, and I am exactly their kind of victim.

**Knight** `4.0`: So much for the shield. They are nearly broken. One more, together!

*Thinking:* They have about 7 left. My 6 plus the Scholar's 1 could end it this tick; their mockery only half hurts me.

Decision: `{"do": "harm", "with": "gift", "to": "Raiders of Copperhill", "put": 3}`

Standing: Knight 18 at Copperhill; Bard 16 at Birchwood; Scholar 10 at Copperhill; Raiders of Ashford 20 at Ashford; Council of Birchwood 39 at Birchwood; Raiders of Copperhill 7 at Copperhill; Ambushers 20 at mountain pass; Dragon 54 at lair; People 56 at crossroads

**Bard** `4.0`: Honoured council, a song before you say no?

*Thinking:* A free probe against the council, whose type I cannot see yet.

Decision: `{"do": "harm", "with": "gift", "to": "Council of Birchwood", "put": 3}`

Standing: Knight 18 at Copperhill; Bard 16 at Birchwood; Scholar 10 at Copperhill; Raiders of Ashford 20 at Ashford; Council of Birchwood 39 at Birchwood; Raiders of Copperhill 7 at Copperhill; Ambushers 20 at mountain pass; Dragon 54 at lair; People 56 at crossroads

**Scholar** `4.0`: One more, and then I hide behind you.

*Thinking:* I can survive one more hit, and my single point may be the one that ends it. Running takes three ticks, too long.

Decision: `{"do": "harm", "with": "gift", "to": "Raiders of Copperhill", "put": 3}`

Standing: Knight 18 at Copperhill; Bard 16 at Birchwood; Scholar 10 at Copperhill; Raiders of Ashford 20 at Ashford; Council of Birchwood 39 at Birchwood; Raiders of Copperhill 7 at Copperhill; Ambushers 20 at mountain pass; Dragon 54 at lair; People 56 at crossroads

- `5.0` Knight puts 3 gift on Raiders of Copperhill: -6 (left 1) *(the players don't see what is left)*
- `5.0` Bard puts 3 gift on Council of Birchwood: -6 (left 33)
- `5.0` Scholar puts 3 gift on Raiders of Copperhill: -1 (left 0) *(the players don't see what is left)*
- `5.0` Raiders of Copperhill's action fails
- `5.0` Raiders of Copperhill is out
- `5.0` goal met: Copperhill helps

**Knight** `5.0`: Broken. That was two swings, Scholar. Collect whatever that smith is offering, he keeps looking at you and not at me. I am going back to watch the crossroads.

*Thinking:* The smith is psychological, so his gift suits the Scholar only. I am unhurt and more useful near the people.

Decision: `{"do": "travel", "to": "crossroads"}`

Standing: Knight 18 at Copperhill; Bard 16 at Birchwood; Scholar 10 at Copperhill; Raiders of Ashford 20 at Ashford; Council of Birchwood 33 at Birchwood; Ambushers 20 at mountain pass; Dragon 54 at lair; People 56 at crossroads

**Bard** `5.0`: They frown, but they are listening. Second verse!

*Thinking:* Double damage and recovery pays it back. No reason to risk a bigger action before I know how they answer.

Decision: `{"do": "harm", "with": "gift", "to": "Council of Birchwood", "put": 3}`

Standing: Knight 18 at Copperhill; Bard 16 at Birchwood; Scholar 10 at Copperhill; Raiders of Ashford 20 at Ashford; Council of Birchwood 33 at Birchwood; Ambushers 20 at mountain pass; Dragon 54 at lair; People 56 at crossroads

**Scholar** `5.0`: A smith who reads philosophy. I will hear him out.

*Thinking:* The gift needs a hero of my type to stay a moment, and it may also heal the six points I lost.

Decision: `{"do": "wait", "ticks": 1}`

Standing: Knight 18 at Copperhill; Bard 16 at Birchwood; Scholar 10 at Copperhill; Raiders of Ashford 20 at Ashford; Council of Birchwood 33 at Birchwood; Ambushers 20 at mountain pass; Dragon 54 at lair; People 56 at crossroads

- `5.2` Smith with a spare blade gives 15 help: Scholar's gift +15
- `5.2` Smith with a spare blade is out

**Scholar** `5.2`: He gave me his notebooks as well as the blade. I have never felt so sure of anything. Knight, wait for me!

*Thinking:* 25 of 16 now, nothing left here. The crossroads is the hub for any next step.

Decision: `{"do": "travel", "to": "crossroads"}`

Standing: Knight 18 at Copperhill; Bard 16 at Birchwood; Scholar 25 at Copperhill; Raiders of Ashford 20 at Ashford; Council of Birchwood 33 at Birchwood; Ambushers 20 at mountain pass; Dragon 54 at lair; People 56 at crossroads

- `5.4` Hunger puts 2 hunger on Dragon: -1 (left 53) *(hidden)*
- `6.0` Bard puts 3 gift on Council of Birchwood: -6 (left 27)

**Bard** `6.0`: Third verse. The old one in the corner is humming.

*Thinking:* The council has not struck back, so I keep singing cheaply and stop if that changes.

Decision: `{"do": "harm", "with": "gift", "to": "Council of Birchwood", "put": 3, "times": 2}`

Standing: Knight 18 at Copperhill; Bard 16 at Birchwood; Scholar 25 at Copperhill; Raiders of Ashford 20 at Ashford; Council of Birchwood 27 at Birchwood; Ambushers 20 at mountain pass; Dragon 53 at lair; People 56 at crossroads

- `7.0` Bard puts 3 gift on Council of Birchwood: -6 (left 21)
- `7.2` Hunger puts 2 hunger on Dragon: -1 (left 52) *(hidden)*
- `8.0` Knight arrives at crossroads
- `8.0` Bard puts 3 gift on Council of Birchwood: -6 (left 15)

**Knight** `8.0`: The Bard almost has Birchwood. That leaves me with free hands, and Ashford still has raiders in it. I am going.

**Scholar** `8.0`: We only need two villages! Ashford is five ticks each way. What if the dragon comes while you are out being noble?

**Knight** `8.0`: Then you hold it until I ride back. The smith paid you handsomely. Somebody in Ashford may have a thing or two for a knight. And I said I do not leave people behind.

*Thinking:* The Bard needs about seven more ticks to win and return anyway. Ashford's helper probably suits me, and mocking raiders only half hurt me. The risk is being away when the dragon comes.

Decision: `{"do": "travel", "to": "Ashford"}`

Standing: Knight 18 at crossroads; Bard 16 at Birchwood; Scholar 25 at Copperhill; Raiders of Ashford 20 at Ashford; Council of Birchwood 15 at Birchwood; Ambushers 20 at mountain pass; Dragon 52 at lair; People 56 at crossroads

**Bard** `8.0`: Chorus, everybody!

*Thinking:* Same cheap verse, about three more needed.

Decision: `{"do": "harm", "with": "gift", "to": "Council of Birchwood", "put": 3, "times": 2}`

Standing: Knight 18 at crossroads; Bard 16 at Birchwood; Scholar 25 at Copperhill; Raiders of Ashford 20 at Ashford; Council of Birchwood 15 at Birchwood; Ambushers 20 at mountain pass; Dragon 52 at lair; People 56 at crossroads

- `8.2` Scholar arrives at crossroads

**Scholar** `8.2`: People, listen: when it comes, stay in the cellars, stay together, and do not run. Let us practise.

*Thinking:* While I wait, small gifts to the People are repaid by my recovery and they share my type, so 1 to 1. Free extra lives.

Decision: `{"do": "gift", "with": "gift", "to": "People", "into": "lives", "put": 3}`

Standing: Knight 18 at crossroads; Bard 16 at Birchwood; Scholar 25 at crossroads; Raiders of Ashford 20 at Ashford; Council of Birchwood 15 at Birchwood; Ambushers 20 at mountain pass; Dragon 52 at lair; People 56 at crossroads

- `9.0` Bard puts 3 gift on Council of Birchwood: -6 (left 9)
- `9.0` Hunger puts 2 hunger on Dragon: -1 (left 51) *(hidden)*
- `9.2` Scholar gives 3 gift: People's lives +3

**Scholar** `9.2`: Curious. The courage the smith lent me does not grow back once I hand it out. Six points of it, and after that it is my own, which does. I would rather it stands around these cellars than in my head.

*Thinking:* The surplus over 16 is not recovered, so this costs me about 6, but then every further gift is free. Roughly 20 more lives for 6 of mine while I wait for the others.

Decision: `{"do": "gift", "with": "gift", "to": "People", "into": "lives", "put": 3, "times": 2}`

Standing: Knight 18 at crossroads; Bard 16 at Birchwood; Scholar 22 at crossroads; Raiders of Ashford 20 at Ashford; Council of Birchwood 9 at Birchwood; Ambushers 20 at mountain pass; Dragon 51 at lair; People 59 at crossroads

- `10.0` Bard puts 3 gift on Council of Birchwood: -6 (left 3)

**Bard** `10.0`: And the last line, all together now.

*Thinking:* 9 left, two more verses.

Decision: `{"do": "harm", "with": "gift", "to": "Council of Birchwood", "put": 3, "times": 2}`

Standing: Knight 18 at crossroads; Bard 16 at Birchwood; Scholar 22 at crossroads; Raiders of Ashford 20 at Ashford; Council of Birchwood 3 at Birchwood; Ambushers 20 at mountain pass; Dragon 51 at lair; People 59 at crossroads

- `10.2` Scholar gives 3 gift: People's lives +3
- `10.8` Hunger puts 2 hunger on Dragon: -1 (left 50) *(hidden)*
- `11.0` Bard puts 3 gift on Council of Birchwood: -3 (left 0)
- `11.0` Council of Birchwood is out
- `11.0` goal met: Birchwood helps

**Bard** `11.0`: You lost a son to that thing, did you? Sit with me a moment. Tell me his name, and I will take it up the mountain with me.

*Thinking:* Two villages are done. The father is social like me, so his help is mine, and it takes only a moment.

Decision: `{"do": "wait", "ticks": 1}`

Standing: Knight 18 at crossroads; Bard 16 at Birchwood; Scholar 19 at crossroads; Raiders of Ashford 20 at Ashford; Ambushers 20 at mountain pass; Dragon 50 at lair; People 62 at crossroads

- `11.2` Scholar gives 3 gift: People's lives +3
- `11.2` Father who lost his son gives 11 help: Bard's gift +11
- `11.2` Father who lost his son is out

**Bard** `11.2`: His name was Tomas. Coming home, Scholar.

*Thinking:* Goal met and 27 of 16. Rejoin at the hub.

Decision: `{"do": "travel", "to": "crossroads"}`

Standing: Knight 18 at crossroads; Bard 27 at Birchwood; Scholar 16 at crossroads; Raiders of Ashford 20 at Ashford; Ambushers 20 at mountain pass; Dragon 50 at lair; People 65 at crossroads

**Scholar** `11.2`: Again, everybody: down the steps, count your children, bar the door.

*Thinking:* Back at my own 16, so gifts are now fully repaid each tick. I keep going until the Bard is here.

Decision: `{"do": "gift", "with": "gift", "to": "People", "into": "lives", "put": 3, "times": 2}`

Standing: Knight 18 at crossroads; Bard 27 at Birchwood; Scholar 16 at crossroads; Raiders of Ashford 20 at Ashford; Ambushers 20 at mountain pass; Dragon 50 at lair; People 65 at crossroads

- `12.2` Scholar gives 3 gift: People's lives +3
- `12.6` Hunger puts 2 hunger on Dragon: -1 (left 49) *(hidden)*
- `13.0` Knight arrives at Ashford

**Knight** `13.0`: Raiders of Ashford! Copperhill sends its regards.

*Thinking:* Not physical, so probably social again: I hit double, they hit half. Small strikes keep my health full and let me react.

Decision: `{"do": "harm", "with": "gift", "to": "Raiders of Ashford", "put": 3}`

Standing: Knight 18 at Ashford; Bard 27 at Birchwood; Scholar 13 at crossroads; Raiders of Ashford 20 at Ashford; Ambushers 20 at mountain pass; Dragon 49 at lair; People 68 at crossroads

- `13.2` Scholar gives 3 gift: People's lives +3

**Scholar** `13.2`: I made a mistake. What I give away is simply gone, it does not come back like effort does. I am at ten and I look like it. I am going to the hermit; I will be back about when the Knight is.

*Thinking:* I had assumed gifts are recovered like harm. They are not: I dropped to 10. With the Knight away until about tick 21, the sanctuary round trip costs no party time.

Decision: `{"do": "travel", "to": "sanctuary"}`

Standing: Knight 18 at Ashford; Bard 27 at Birchwood; Scholar 10 at crossroads; Raiders of Ashford 20 at Ashford; Ambushers 20 at mountain pass; Dragon 49 at lair; People 71 at crossroads

- `14.0` Raiders of Ashford puts 3 strength on Knight: -6 (left 12)
- `14.0` Knight puts 3 gift on Raiders of Ashford: -1 (left 16) *(the players don't see what is left)*

**Knight** `14.0`: They are whispering. Why does it hurt when they whisper? This is a fight for a singer, not for me. Back!

*Thinking:* Psychological raiders: they do double to me and I do half. Two more hits kill me and I cannot win at one or two points a swing. Retreat now, even if they may still reach me on the way out.

Decision: `{"do": "travel", "to": "crossroads"}`

Standing: Knight 12 at Ashford; Bard 27 at Birchwood; Scholar 10 at crossroads; Raiders of Ashford 19 at Ashford; Ambushers 20 at mountain pass; Dragon 49 at lair; People 71 at crossroads

- `14.4` Hunger puts 2 hunger on Dragon: -1 (left 48) *(hidden)*
- `15.0` Raiders of Ashford puts 3 strength on Knight: -6 (left 6)
- `15.2` Bard arrives at crossroads

**Bard** `15.2`: Where is everybody? The Knight should be... oh no. Not Ashford. Not alone.

*Thinking:* Ashford is five ticks away, I cannot arrive before the next blow lands. I wait one tick to know whether he makes it, because that decides the whole plan.

Decision: `{"do": "wait", "ticks": 1}`

Standing: Knight 6 at Ashford; Bard 27 at crossroads; Scholar 10 at crossroads; Raiders of Ashford 18 at Ashford; Ambushers 20 at mountain pass; Dragon 48 at lair; People 71 at crossroads

- `16.0` Raiders of Ashford puts 3 strength on Knight: -6 (left 0)
- `16.0` Knight is out
- `16.2` Scholar arrives at sanctuary
- `16.2` Hunger puts 2 hunger on Dragon: -1 (left 47) *(hidden)*

**Bard** `16.2`: He is gone. He went for people we had already decided to leave behind, and I was humming on the road.

**Scholar** `16.2`: I felt it from up here. I let him go because I wanted him to be right. Two of us, then.

**Bard** `16.2`: New plan. The dragon is coming here anyway, so why walk into an ambush for the privilege of meeting it? I hold the crossroads. You heal and come down. We fight it on our ground, with seventy people in cellars.

> Refused by the rules: `{"hero": "Scholar", "say": "I would rather stop it before it eats anybody. But two of us, one half dead, on that pass? No. You are right. Give me a moment at the hearth.", "why": "Only 10 of 16. Resting takes a tick or two and I need the health more than anything else now.", "do": "wait", "ticks": 1}`: it is Bard's decision now, not Scholar's

**Bard** `16.2`: Everybody down the steps. No, leave the piano.

*Thinking:* I guard the crossroads at 27 while the Scholar heals; the dragon must come this way and I avoid the pass alone.

Decision: `{"do": "wait", "ticks": 2}`

Standing: Bard 27 at crossroads; Scholar 10 at sanctuary; Raiders of Ashford 18 at Ashford; Ambushers 20 at mountain pass; Dragon 47 at lair; People 71 at crossroads

**Scholar** `16.2`: Hermit, one chair and no questions, please.

*Thinking:* Only 10 of 16. I need the health more than anything else now.

Decision: `{"do": "wait", "ticks": 1}`

Standing: Bard 27 at crossroads; Scholar 10 at sanctuary; Raiders of Ashford 18 at Ashford; Ambushers 20 at mountain pass; Dragon 47 at lair; People 71 at crossroads

- `17.2` Hermit's hearth gives 3 social: Scholar's gift +3

**Scholar** `17.2`: Three voices in one fire. One of them talks like me.

*Thinking:* One more tick brings me to full.

Decision: `{"do": "wait", "ticks": 1}`

Standing: Bard 27 at crossroads; Scholar 13 at sanctuary; Raiders of Ashford 18 at Ashford; Ambushers 20 at mountain pass; Dragon 47 at lair; People 71 at crossroads

- `18.0` Hunger puts 2 hunger on Dragon: -1 (left 46) *(hidden)*
- `18.2` Hermit's hearth gives 3 social: Scholar's gift +3

**Bard** `18.2`: Still nothing on the pass road. I do not like the quiet.

*Thinking:* Holding. The Scholar is not back yet.

Decision: `{"do": "wait", "ticks": 2}`

Standing: Bard 27 at crossroads; Scholar 16 at sanctuary; Raiders of Ashford 18 at Ashford; Ambushers 20 at mountain pass; Dragon 46 at lair; People 71 at crossroads

**Scholar** `18.2`: One more minute. If a grieving father can lift her above herself, perhaps the hearth can too.

*Thinking:* One tick to test whether the hearth goes past my usual 16. If so it is worth staying, if not I leave.

Decision: `{"do": "wait", "ticks": 1}`

Standing: Bard 27 at crossroads; Scholar 16 at sanctuary; Raiders of Ashford 18 at Ashford; Ambushers 20 at mountain pass; Dragon 46 at lair; People 71 at crossroads

- `19.8` Hunger puts 2 hunger on Dragon: -1 (left 45) *(hidden)*

**Scholar** `19.8`: No. The fire gives back what I was, not more. Coming down.

*Thinking:* Full at 16 and the hearth stops there. Two together beat one alone.

Decision: `{"do": "travel", "to": "crossroads"}`

Standing: Bard 27 at crossroads; Scholar 16 at sanctuary; Raiders of Ashford 18 at Ashford; Ambushers 20 at mountain pass; Dragon 45 at lair; People 71 at crossroads

- `21.6` Hunger puts 2 hunger on Dragon: -1 (left 44) *(hidden)*

**Bard** `21.6`: Take your time, professor. Actually, do not.

*Thinking:* Holding the crossroads until we are two.

Decision: `{"do": "wait", "ticks": 2}`

Standing: Bard 27 at crossroads; Scholar 16 at sanctuary; Raiders of Ashford 18 at Ashford; Ambushers 20 at mountain pass; Dragon 44 at lair; People 71 at crossroads

- `22.8` Scholar arrives at crossroads

**Bard** `22.8`: So. We could go and settle Ashford. Those raiders whisper, and whispering does very little to me. I would flatten them.

**Scholar** `22.8`: I know you would, and the medallion was meant for him, not for us. If the dragon comes while you are ten ticks away, I am one sixteen-point man with a notebook. We stay.

**Bard** `22.8`: We stay. Until it comes. Then I give it both of the names.

*Thinking:* Defending here skips the ambush at the pass and lets us both strike from the first moment. I give up time, which so far has cost us nothing.

Decision: `{"do": "wait", "ticks": 2}`

Standing: Bard 27 at crossroads; Scholar 16 at crossroads; Raiders of Ashford 18 at Ashford; Ambushers 20 at mountain pass; Dragon 44 at lair; People 71 at crossroads

**Scholar** `22.8`: When it lands, I look at it first. One breath. If I had looked at those raiders before, the Knight would be here.

*Thinking:* Same reasoning. We hold together.

Decision: `{"do": "wait", "ticks": 2}`

Standing: Bard 27 at crossroads; Scholar 16 at crossroads; Raiders of Ashford 18 at Ashford; Ambushers 20 at mountain pass; Dragon 44 at lair; People 71 at crossroads

- `23.4` Hunger puts 2 hunger on Dragon: -1 (left 43) *(hidden)*
- `25.2` Hunger puts 2 hunger on Dragon: -1 (left 42) *(hidden)*

**Bard** `25.2`

*Thinking:* Keep holding; short waits so I can react the moment something comes down the pass.

Decision: `{"do": "wait", "ticks": 2}`

Standing: Bard 27 at crossroads; Scholar 16 at crossroads; Raiders of Ashford 18 at Ashford; Ambushers 20 at mountain pass; Dragon 42 at lair; People 71 at crossroads

**Scholar** `25.2`

*Thinking:* Keep holding beside the Bard.

Decision: `{"do": "wait", "ticks": 2}`

Standing: Bard 27 at crossroads; Scholar 16 at crossroads; Raiders of Ashford 18 at Ashford; Ambushers 20 at mountain pass; Dragon 42 at lair; People 71 at crossroads

- `25.6` Dragon arrives at mountain pass *(hidden)*
- `26.6` Ambushers puts 3 strength on Hunger: -6 (left 3) *(hidden)*
- `27.0` Hunger puts 2 hunger on Dragon: -1 (left 41) *(hidden)*
- `27.3` Ambushers puts 2 strength on Hunger: -3 (left 0) *(hidden)*
- `27.3` Hunger is out *(hidden)*

**Bard** `27.3`

*Thinking:* Keep holding; short waits so I can react the moment something comes down the pass.

Decision: `{"do": "wait", "ticks": 2}`

Standing: Bard 27 at crossroads; Scholar 16 at crossroads; Raiders of Ashford 18 at Ashford; Ambushers 18 at mountain pass; Dragon 41 at mountain pass; People 71 at crossroads

**Scholar** `27.3`

*Thinking:* Keep holding beside the Bard.

Decision: `{"do": "wait", "ticks": 2}`

Standing: Bard 27 at crossroads; Scholar 16 at crossroads; Raiders of Ashford 18 at Ashford; Ambushers 18 at mountain pass; Dragon 41 at mountain pass; People 71 at crossroads

- `29.6` Dragon arrives at crossroads

**Bard** `29.6`: For the Knight, and for Tomas! Look at me, you overgrown stove, not at them!

*Thinking:* It is not social or psychological. If supernatural I do double, if physical half. Hitting shows me at once.

Decision: `{"do": "harm", "with": "gift", "to": "Dragon", "put": 3}`

Standing: Bard 27 at crossroads; Scholar 16 at crossroads; Raiders of Ashford 18 at Ashford; Ambushers 20 at mountain pass; Dragon 41 at crossroads; People 71 at crossroads

**Scholar** `29.6`: I said I would look first. Forget it. The blow itself will tell me.

*Thinking:* My harm is double against both physical and supernatural and also reveals the type, so studying it separately wastes a turn.

Decision: `{"do": "harm", "with": "gift", "to": "Dragon", "put": 3}`

Standing: Bard 27 at crossroads; Scholar 16 at crossroads; Raiders of Ashford 18 at Ashford; Ambushers 20 at mountain pass; Dragon 41 at crossroads; People 71 at crossroads

- `30.6` People gives 5 lives: Dragon's strength +5
- `30.6` Bard puts 3 gift on Dragon: -6 (left 40) *(the players don't see what is left)*
- `30.6` Scholar puts 3 gift on Dragon: -6 (left 34) *(the players don't see what is left)*

**Bard** `30.6`: It is all in the mind! It feeds on fear. Then I am the worst thing it could have met.

*Thinking:* Psychological: I do double, it does half to me. I am the one who should take its attention.

Decision: `{"do": "harm", "with": "gift", "to": "Dragon", "put": 3}`

Standing: Bard 27 at crossroads; Scholar 16 at crossroads; Raiders of Ashford 18 at Ashford; Ambushers 20 at mountain pass; Dragon 34 at crossroads; People 66 at crossroads

**Scholar** `30.6`: And I am the best thing it could have met, for its supper. Hit it hard, I will not last long if it turns to me.

*Thinking:* I do double too but also take double. We out-hurt what it eats: 12 against 5 a tick. Small hits stay free, so I keep pace.

Decision: `{"do": "harm", "with": "gift", "to": "Dragon", "put": 3}`

Standing: Bard 27 at crossroads; Scholar 16 at crossroads; Raiders of Ashford 18 at Ashford; Ambushers 20 at mountain pass; Dragon 34 at crossroads; People 66 at crossroads

- `31.6` People gives 5 lives: Dragon's strength +5
- `31.6` Dragon puts 5 strength on Scholar: -10 (left 6)
- `31.6` Bard puts 3 gift on Dragon: -6 (left 28) *(the players don't see what is left)*
- `31.6` Scholar puts 3 gift on Dragon: -6 (left 22) *(the players don't see what is left)*

**Bard** `31.6`: Professor! Get behind the well!

*Thinking:* Every hit of mine beats what it eats by one. I must not stop, a gift to the Scholar would buy less than one bite.

Decision: `{"do": "harm", "with": "gift", "to": "Dragon", "put": 3}`

Standing: Bard 27 at crossroads; Scholar 6 at crossroads; Raiders of Ashford 18 at Ashford; Ambushers 20 at mountain pass; Dragon 26 at crossroads; People 61 at crossroads

**Scholar** `31.6`: It would reach me there too. It reached the Knight on the open road. Better a short sentence, spoken quickly.

*Thinking:* The next bite does 10 and I have 6. A smaller put of 2 lands before its next bite, a put of 3 would land together with it and might be cut off.

Decision: `{"do": "harm", "with": "gift", "to": "Dragon", "put": 2}`

Standing: Bard 27 at crossroads; Scholar 6 at crossroads; Raiders of Ashford 18 at Ashford; Ambushers 20 at mountain pass; Dragon 26 at crossroads; People 61 at crossroads

- `32.3` Scholar puts 2 gift on Dragon: -4 (left 22) *(the players don't see what is left)*

**Scholar** `32.3`: You are only hunger. There is nothing else in there.

*Thinking:* One last quick point that can land no later than its bite. Nothing larger would arrive in time.

Decision: `{"do": "harm", "with": "gift", "to": "Dragon", "put": 1}`

Standing: Bard 27 at crossroads; Scholar 4 at crossroads; Raiders of Ashford 18 at Ashford; Ambushers 20 at mountain pass; Dragon 22 at crossroads; People 61 at crossroads

- `32.6` People gives 5 lives: Dragon's strength +5
- `32.6` Bard puts 3 gift on Dragon: -6 (left 21) *(the players don't see what is left)*
- `32.6` Dragon puts 5 strength on Scholar: -4 (left 0)
- `32.6` Scholar is out

**Bard** `32.6`: Professor? ... Right. Then it is a solo. Three names now. Everybody in the cellars, sing with me, I do not care how badly. If you are singing you are not afraid.

*Thinking:* I am strong against it and it only half hurts me. Running to heal would feed it thirty more lives. The only way is to keep hitting every tick and hope it was already worn down.

Decision: `{"do": "harm", "with": "gift", "to": "Dragon", "put": 3}`

Standing: Bard 27 at crossroads; Raiders of Ashford 18 at Ashford; Ambushers 20 at mountain pass; Dragon 20 at crossroads; People 56 at crossroads

- `33.6` People gives 5 lives: Dragon's strength +5
- `33.6` Bard puts 3 gift on Dragon: -6 (left 19) *(the players don't see what is left)*
- `33.6` Dragon puts 5 strength on Bard: -2 (left 22)

**Bard** `33.6`: Two points. Is that all you have for me? Birchwood was a harder audience!

*Thinking:* It takes 2 a tick from me and about 5 from the people. I outlast them, so the race is its strength against roughly ten more ticks.

Decision: `{"do": "harm", "with": "gift", "to": "Dragon", "put": 3, "times": 4}`

Standing: Bard 25 at crossroads; Raiders of Ashford 18 at Ashford; Ambushers 20 at mountain pass; Dragon 17 at crossroads; People 51 at crossroads

- `34.6` People gives 5 lives: Dragon's strength +5
- `34.6` Bard puts 3 gift on Dragon: -6 (left 16) *(the players don't see what is left)*
- `34.6` Dragon puts 5 strength on Bard: -2 (left 20)
- `35.6` People gives 5 lives: Dragon's strength +5
- `35.6` Bard puts 3 gift on Dragon: -6 (left 14) *(the players don't see what is left)*
- `35.6` Dragon puts 5 strength on Bard: -2 (left 18)
- `36.6` People gives 5 lives: Dragon's strength +5
- `36.6` Bard puts 3 gift on Dragon: -6 (left 12) *(the players don't see what is left)*
- `36.6` Dragon puts 5 strength on Bard: -2 (left 16)
- `37.6` People gives 5 lives: Dragon's strength +5
- `37.6` Bard puts 3 gift on Dragon: -6 (left 10) *(the players don't see what is left)*
- `37.6` Dragon puts 5 strength on Bard: -2 (left 14)

**Bard** `37.6`: Half the cellar has gone quiet. The rest of you, louder. It has to sleep some time, and I know every lullaby there is.

*Thinking:* Healing the people would add 3 lives a tick and cost me 6 damage, so attack is still better. They last about six more ticks and so do I.

Decision: `{"do": "harm", "with": "gift", "to": "Dragon", "put": 3, "times": 4}`

Standing: Bard 17 at crossroads; Raiders of Ashford 18 at Ashford; Ambushers 20 at mountain pass; Dragon 8 at crossroads; People 31 at crossroads

- `38.6` People gives 5 lives: Dragon's strength +5
- `38.6` Bard puts 3 gift on Dragon: -6 (left 7) *(the players don't see what is left)*
- `38.6` Dragon puts 5 strength on Bard: -2 (left 12)
- `39.6` People gives 5 lives: Dragon's strength +5
- `39.6` Bard puts 3 gift on Dragon: -6 (left 5) *(the players don't see what is left)*
- `39.6` Dragon puts 5 strength on Bard: -2 (left 10)
- `39.6` Dragon is out
- `39.6` goal met: the end

## The end

**The heroes win** at tick 39.6 (goal).

```
{
 "end": "goal",
 "winner": "party",
 "ticks": 396,
 "left": {
  "party": 13,
  "negative": 38,
  "source": 52,
  "hunger": 0,
  "neutral": 21
 },
 "lost": {
  "Knight": 18,
  "Bard": 14,
  "Scholar": 20,
  "Raiders of Ashford": 2,
  "Old lady with a medallion": 0,
  "Father who lost his son": 0,
  "Raiders of Copperhill": 14,
  "Smith with a spare blade": 0,
  "Hermit's hearth": 0,
  "Ambushers": 0,
  "Dragon": 101,
  "Hunger": 9,
  "People": 0
 },
 "spent": {
  "Knight": 9,
  "Bard": 51,
  "Scholar": 29,
  "Raiders of Ashford": 9,
  "Old lady with a medallion": 0,
  "Father who lost his son": 11,
  "Raiders of Copperhill": 3,
  "Smith with a spare blade": 15,
  "Hermit's hearth": 6,
  "Ambushers": 5,
  "Dragon": 45,
  "Hunger": 30,
  "People": 50
 },
 "xp": {
  "Knight": 18.0,
  "Bard": 14.0,
  "Scholar": 20.0,
  "Raiders of Ashford": 2.0,
  "Old lady with a medallion": 0,
  "Father who lost his son": 0.0,
  "Raiders of Copperhill": 14.0,
  "Smith with a spare blade": 0.0,
  "Hermit's hearth": 0.0,
  "Ambushers": 0.0,
  "Dragon": 101.0,
  "Hunger": 9.0,
  "People": 0.0
 },
 "goals": {
  "Ashford helps": null,
  "Birchwood helps": 110,
  "Copperhill helps": 50,
  "the end": 396
 },
 "created": {
  "recovery": 148,
  "refill": 6,
  "interaction": 0,
  "burned": -372
 }
}
```

## Debrief

What decided it: types. The Bard was strong against the council and the dragon, and took only 2 a tick from it, so she won the last seven ticks alone. Two wrong guesses about types cost the others their lives. The Knight rode alone to Ashford after both useful villages were almost won, assumed its raiders were like the social ones at Copperhill, and was dead three ticks after arriving. The Scholar died in two dragon bites. We also chose to let the dragon come to us, so nobody ever saw the pass or the lair.

Difficulty felt: 7. Tense and costly, but the final fight was won without knowing we were winning.

Meaningful decisions: splitting up, the ride to Ashford, waiting instead of crossing the pass, the Scholar's last small strikes. Automatic: put 3 every tick. It is repaid in full, while a bigger put adds no damage per tick, so there was never a reason to use one.

Unclear: harm is repaid by recovery but gifts were not, although the briefing says recovery gives back what you spent; this cost the Scholar 6. Travel does not say that you can still be hit at the place you left for the whole journey, so retreat was useless. Double damage also rounds oddly (3 at half is 1). It is unclear when experience becomes a level: 20 gave nothing. The amount left of a foe is hidden, except when it hits or, for the council, always.

Possibly exploitable: defending at the crossroads skips the pass and the lair completely, and waiting there costs nothing until the dragon arrives.

One change: let retreat work, for example leaving a place at once or after one tick, and make big actions worth something.
