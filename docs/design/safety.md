# Theft, danger and what they do to living together

*Design, 2026-12-31. Built: step 1, more houses and a third person, and step 2, noticing, doors and traces (both at the end). Nothing else yet.* The moment of temptation, where somebody decides whether to take what is another's, is built apart from this (`neighbours.md`). This is about what happens next: does it work, is it noticed, what if they meet, and why people might then move closer together.

## In short
- **The world decides what is physical**, in small steps, each with its own odds. From D&D comes the idea that circumstances shift the odds, not one roll for the whole deed.
- **Minds decide everything else**: whether to try, what to make of a noise, whether to shout, run, believe or forgive. No dice for fear, persuasion or trust.
- **Nobody designs an alliance.** The world makes some defences cheaper for two than for one. Whether people see that, and what they do about it, is theirs.
- **It needs at least three people**, and later a danger from outside.

By "building alliances" I meant writing code for them: an alliance as a thing one joins, with rules. I would not. Moving in together, moving closer, keeping watch in turns or warning each other should come from people who worry and talk. The two switches for agreements (`leave` and *in place of*) can already carry out "come and live here".

## What the world does today
| | |
|---|---|
| Taking | always works; there are no doors |
| Being seen | certain for anyone awake in the same place, day or night; impossible for a sleeper |
| On the road | nobody meets anybody, so a thief with full arms is never seen |
| Gain | an armful is 2.0 of food, about a day and a half of eating; the farm and the mill are 18 minutes apart |
| Harm | health comes back by .58 a day, so a blow would be forgotten by the next evening |
| People | exactly two houses, written into the code |

The last two matter most. *I said earlier that an injury before winter would be costly. In this world as it is, that is not true.* It needs a wound that lasts.

## Part 1: getting in and being noticed
**Noticing** is a chance in every minute, for each person who could notice. First numbers, to be tuned by code:

| The other is | Chance a minute |
|---|---|
| awake, by day or beside a fire | .8 |
| awake, in the dark | .3 |
| asleep | .02 |
| asleep, while a door is forced | .08 |

Because it is per minute, the rest follows by itself:

| What the thief does | Noticed |
|---|---|
| one armful (5 minutes) beside one sleeper | 10% |
| three armfuls | 26% |
| one armful beside two sleepers | 18% |
| forces a door first (10 minutes), one sleeper | 61% |
| the same, two sleepers | 85% |
| one armful, somebody awake by the fire | sure |

So greed is risky, a door helps, two in one house are safer than one, and somebody who keeps watch is safest. None of that is a rule about living together.

- **Noticed is not recognised.** In the dark one may hear only "somebody". The contract already allows this: `by` is null if one could not tell who it was.
- **A door** can be barred from inside. When nobody is home it can be shut with a lock, which has to be made or traded for. Both can be forced, slowly and loudly.
- **Traces.** A forced door stays broken until mended. Tracks lie in snow or mud for some hours and say where they lead, not whose they are. Food carries no name.
- **On the road** people who walk the same way at the same time see each other and what they carry. This makes witnesses, and also more meetings, so it changes the old lives: behind a switch.

**What the thief knows.** Never the odds. He sees a barred door, a dark window, somebody asleep. How risky it is he must guess, and learn. That is part of what makes him one person and not another.

## Part 2: when they meet
| The world offers (acts) | Minds decide |
|---|---|
| shout: heard in the same place, and at houses close by | what to shout, and whether to come |
| stand in the way; take hold; pull free | whether to stop somebody or let them go |
| drop what one carries | give it back, or run with it |
| strike | almost never, one hopes |

**Taking hold and pulling free** is a contest. Each side has a strength: health, rest and food, more with a tool in hand, and the strengths of helpers add up. The chance to win one minute is `a² / (a² + b²)`:

| | Chance to win a minute |
|---|---|
| equals | 50% |
| two against one | 80% |
| one half as strong | 20% |

Squares, because then helpers count for a lot. A minute ends in: free, held, or somebody hurt. Several minutes make a struggle, so either can stop at any time.

**A wound that lasts.** New in the body: a wound heals over about ten days, and as long as it lasts one carries less and works slower. It belongs to the world, like cold. Then a fight in autumn can cost somebody the winter, and threats and giving way make sense. Whether people can die of a fight is a choice for you (below).

**Too fast to think.** An answer in words takes three minutes, and the thief is gone in one. So it goes by speed, as in the layers diagram:
1. *Code, at once:* wake, start up, stop what one is doing.
2. *Jev, within the minute:* shout, stop them, run, or let be?
3. *What one had resolved beforehand:* after a first theft Sonnet or Opus may settle at night "if somebody comes again, I shout and do not touch him". Jev is told this. Slow thought prepares the fast one.
4. *Sonnet afterwards:* the talk, if there is one. Opus if blood was drawn.

This is the first place where Jev's speed is needed and not only its price.

## Part 3: worry
A mind needs a reason to act *before* the next theft. I would add one concern, **safety**, of the same kind as "food stored at home":
- It falls with what one lived through or heard of: losses, a forced door, a stranger at night, wolves. It recovers with quiet days, and is better with a sound door and with trusted people close by.
- Code only keeps the level. It makes somebody look after the door and sleep badly, and it brings the matter to the planner and to Opus at night.
- **What follows is for them:** a lock, a talk, a watch, moving in, a wrong accusation, leaving.

The danger of this: worry that never ends, and people who guard empty larders. So it must fade, and what is guarded must be weighed against what it costs (the cost table does that).

## Part 4: more people
With two, whoever is robbed knows who did it. With three there is a question, and somebody to tell.

**First a third person**, with a third house. Then five or six. What this needs:
- *World:* any number of houses, each with a place on the map. Some stand empty, near and far, so that "live closer" is possible at all. Building or moving a house can come later.
- *Mind:* a document for each person known, which exists. What one is told about a third person is "their word" until one sees for oneself, which also exists. What is new: **an agreement among more than two** ("we take turns at watch"). A document about *us* or about a project, planned in `memory.md`, is its place.
- *Who comes first:* a list of whose things are whose for every pair cannot be written by hand. Each person has a home, and what is in it is theirs unless said otherwise.

**Cost.** In the ordinary winter one person used 1.6 Sonnet, 0.6 Opus and 1.5 Jev calls a day. Six people for a year of 48 days would be about 460 Sonnet, 170 Opus and 430 Jev calls, and more, since more people meet more often. So: years by code, and real models for the few days that matter.

## Part 5: danger from outside
You named this for later. I would bring one form of it **earlier than fights between people**, for three reasons: it tests noticing, doors, wounds and helping with nobody to blame; an animal needs no mind; and it pulls people together, where theft drives them apart. The two together are the interesting case: do I ask the one I suspect to help against the wolves?

1. **Wolves in winter.** They come at night, more often in hard years, to stores that are open and to people alone in the wood. One person seldom drives them off, two usually do. A fire and a barred door help.
2. **Strangers** who pass through: they may trade, beg or steal. They follow a script at first.
3. **A band that announces itself:** "we come at the first snow". Now there is time to plan, share out work, or betray the others. This is where large decisions for Opus lie.

Danger must come from the year and its number, as storms do, so that the same life can be lived again.

*In other worlds:* Minecraft has these already: doors, chests, darkness, creatures, players who rob each other. There the world decides all of parts 1, 2 and 5, and only the mind's half is ours. That is the reason to keep the line clean: **nothing in the mind may know our odds.**

## First by code: is it a world where this matters?
Before any model, people with fixed ways of living, on 12 years not used before: honest and careless, honest with a barred door, a thief when hungry, a thief always, two under one roof, two near each other who come when called.

| Mark, set now | |
|---|---|
| 1. stealing tempts | a hungry thief beside a careless house is better off by .02 in at least 4 of 12 years, and not in all |
| 2. it does not carry a village | if all steal, all are worse off than if none do, by .03 |
| 3. a door is worth it | a barred door halves what is lost, and costs less than it saves in at least 8 of 12 years |
| 4. together is better | two under one roof, or close by, lose at most half of what each loses alone, at no more hours of guarding per person |
| 5. but not free | living together with somebody who steals is worse than living alone |
| 6. nobody only guards | at most a tenth of waking hours go into guarding |
| 7. wolves | alone at least 1 loss in 2 attacks, two together at most 1 in 4 |

If 1 fails, theft is a sideshow. If 4 fails, no mind can discover that together is better, because it is not true. Then the world is changed, not the minds. Earlier, somebody who ate from the other's larder ended *worse* off himself (.351 against .127), so mark 1 may well fail at first.

**Then with stand-ins, then real:** the same people, once with danger and once without. The question: *do they come to live nearer together, watch for each other or share, more often where there is danger?* Nobody is told that this would be wise. It counts only if it also happens less where there is none.

## Order of building
1. Any number of houses, and a third person. Old lives stay as they are.
2. Noticing, doors and traces. The code check, marks 1 to 6 (guarding, not fighting).
3. Wounds, contests, and wolves. Mark 7.
4. In the mind: worry, what one resolved beforehand, Jev in the fast moment.
5. Meetings between people: stopping, holding, giving back. Striking last.
6. The comparison with and without danger, first with stand-ins.
7. Strangers and the band.

Temptation (being built) belongs beside step 2, and two neighbours with minds (`two-minds.md`) should come before step 6: whoever cannot yet settle who brings the wood will not settle who keeps watch.

## What I expect to go wrong
- **Models are too kind.** Sonnet and Opus may never steal, even when the person's values allow it, and always forgive. Then there is no danger from inside, and only wolves and scripted thieves remain. The temptation test shows this first.
- **They move in together because it is a nice idea**, not because of danger. That is why there is a run without it.
- **Endless suspicion.** One unseen theft, and a document that says "I do not trust him" feeds itself.
- **Numbers tuned until the story comes out.** So the marks above are set before, and are about whether it *can* pay, not about what people do.

## Choices, agreed with the owner on 2026-12-31
1. **Nobody dies by another's hand**, at first. A struggle ends when one is too weak to go on; the wound may still cost them the winter.
2. **The third** is somebody unlike both, who holds that nobody should go hungry beside a full larder, and who takes openly. Then they really disagree about what theft is. Real models hardly ever stole in secret, so for "who was it?" there will be a thief who follows a script.
3. **Wolves before fights between people.**
4. **Nobody is told the odds.** They see the door and the dark, remember what happened, and are told what anyone knows ("forcing a door is loud").
5. **A thief who is caught loses nothing by rule.** What it costs is what others then do.

## Step 1: any number of houses, and a third person
Plain code, no model. *Not in this step:* noticing, doors, wounds, wolves, worry, and an agreement among more than two.

**Marks, set before building**

| | |
|---|---|
| 1. nothing old changes | old lives identical; all tests pass |
| 2. the world | up to six people in up to five houses: keeps the contract, makes and loses nothing, goes on the same from a snapshot, does not care in which order people are listed; no old way gets shorter |
| 3. who did what | in 12 lives of three, what each mind has on record of the others is what happened before its eyes, always, and whose things they were |
| 4. one can live there | 12 years (40 to 51), goals by hand, `CARE`: the third is alive at the end in at least 10; of the 24 lives of Ada and Tomas at most one more is lost than with two, and their discomfort is no worse than .01 |
| 5. mine and theirs | nobody uses up what is another's unless their life is at stake |
| 6. three in talk (stand-ins) | a gift to one does not keep a promise to another; who speaks of a third is told what they know of them; need raises one question at a time, about the right owner; each has a document of their own |

**Result (2026-12-31): all six hold, mark 4 only after the world was changed.**

*What there is now.* `Neighbours(homes, empty=...)` takes any of five houses: the farm, the mill, **the hut** by the wood, **the old forge** close to the farm and **the fold** on the hill, lived in or empty. `among(homes)` in `village.py` makes the profiles: whose is whose, what one knows of the others' houses, and who lives where.
**Mara**, 47, lives in the hut. "Nobody should go hungry beside a full larder, whoever filled it. What you take you take openly, and you say so." In lives by code this changes nothing: it is for whoever decides in a moment of need.

| | |
|---|---|
| 1. nothing old changes | identical; all tests pass |
| 2. the world | six people in five houses (`test_three.py`) |
| 3. who did what | 415 of 415 acts on record and none too many, 12 lives (`three_check.py records`) |
| 4. one can live there | years 52 to 63: all alive with two and with three; discomfort .062 and .046 with three, .060 and .045 with two; Mara .064 |
| 5. mine and theirs | nobody took anything in those years. In the eight hardest years known 17 takings, all by somebody near death (lack of health .69 or more) |
| 6. three in talk | 14 of 14 with stand-ins (`three_check.py talk`) |

*Mark 4 failed twice first, and years 40 to 51 are used up by it.* Three households burned the wood of two; the mill had once brought its own driftwood, and the hut had brought nothing. With brushwood of the same amount four of 24 lives were still lost, against one: twelve boards for three roofs, all fallen in by winter, and then every fire burns more.
Now each household more brings as much wood and as many boards as each of the two had. That is a rule and no number that was tried out. Years 52 to 63 were kind; in the hard ones 3 of 24 lives with three still end early.

*In the mind three things were missing, and none shows with two:*
- **Speaking of a third.** Whoever answers "did you know that Mara took your wood?" is now told what they know of Mara, and that the other knows only what they saw.
- **Hearsay.** What Tomas says about Mara stood only in the record of Tomas, and nothing written about Mara could rest on it. It now counts in her document too, marked as his word.
- **Leave is given only by the owner.** Speaking with Tomas, one could have noted leave for Mara's larder. The form no longer offers it. And need raises one question at a time, about the nearest thing first.

*Corrected:* I had written here that lighting somebody's fire counts as help. It does not: it already counts as using what is theirs. **Open:** what a third person makes of all this with real models is not known.

**Next: step 2**, noticing, doors and traces, and marks 1 to 6 of the code check.


## Step 2: noticing, doors and traces
Plain code, no model. Behind a switch (`doors.py`), so old lives stay as they are. *Not in this step:* stopping, holding, shouting to other houses, wounds, wolves, worry.

**What the design left open, settled before anything was run**

| | |
|---|---|
| Who can notice | whoever is in the same place, each minute, by the four chances in part 1. A sleeper notices only somebody who is doing something, and is awake then. Whoever has noticed you once does not have to again until one of you leaves |
| Noticed or recognised | by day or beside a fire one sees who it is. In the dark, or through a door, it is "somebody", until there is light or they speak |
| Asleep | one sees nothing change. What is gone is found out on waking |
| A barred door | barred from inside, opens when somebody goes out. So it guards sleepers, not an empty house |
| A lock | two hours and one board. Everybody who lives there or is there when it is made has a key; for them it is no hindrance |
| A shut door | one stands outside, in the cold, and sees only the door and whether there is light. One can knock, talk through it, force it, or go away |
| Forced | ten minutes, loud; then broken until mended with a board, one hour. Until then it cannot be shut |
| Tracks | in snow (winter) and in mud (a day after a storm); eight hours; a storm wipes them out. They say which way, not who. Seen by daylight |
| On the road | who meets or walks beside another may see them and what they carry, and so may whoever stands where they pass, but not from inside a house |

**The people in the check** (fixed ways of living, not minds). Honest ones say "who is there?" when they notice somebody. The thief takes food only. He turns back when he sees somebody awake, and keeps away from a house for three days once somebody there has spoken to him.
*Thief when hungry:* steals when his own larder holds less than a day and a half. *Thief always:* steals whenever he wants food for his larder, and works only when nothing can be had. He forces a shut door if there is no light behind it; the hungry one only with an almost empty larder.

**How the marks are read** (years 100 to 111, not used before; trying things out only on years 0 to 11)

| Mark | Compared |
|---|---|
| 1 | Tomas as thief when hungry beside a careless Ada, against Tomas honest: his discomfort |
| 2 | three people who all steal always, against three who do not: each one's mean |
| 3 | thief always; Ada with bar and lock against Ada careless: food lost, and her discomfort in each year |
| 4 | three people: Ada, another honest one, a thief always. The other lives at the hut, or from day 14 at the farm. Food lost per person from day 14: together at most half of apart. Not against somebody alone, since the same loss shared by two would pass by itself. The old forge, four minutes away, is measured as well, but in this step a neighbour can do nothing against a thief, so no gain is expected there |
| 5 | Ada with a housemate who eats and does not work, against Ada alone: mean, and at least 8 of 12 years |
| 6 | whatever is done for the door, fetching the board included, in waking hours |

**Result (2026-12-31): three of six marks hold. The world was not changed to make the others pass.**

| Mark | | Years 100 to 111 |
|---|---|---|
| 1. stealing tempts a hungry thief | **fails** | better off by .02 in 1 of 12 years (4 asked); he takes 1.3 food a year |
| 2. it does not carry a village | holds | if all steal: Ada +.088, Mara +.036, Tomas +.032 |
| 3. a door is worth it | **fails** | food lost 50.1 without, 34.7 with (25 asked); Ada better off in 7 of 12 years (8 asked) |
| 4. together is better | **fails, narrowly** | each loses 26.7 apart, 13.6 together: 51% where 50% was asked. At the old forge 28.8, no gain, as expected |
| 5. but not with everybody | holds | alone better than with an idler by .068, in 12 of 12 years |
| 6. nobody only guards | holds | at most 1.7% of waking hours |

*Why (looked at on years 1 and 3):*
- **The danger is the empty house by day, not the night.** 41 of 55 and 61 of 77 of what was stolen went while nobody was in. The table in part 1 is about sleepers, and that is the smaller half.
- **Mark 1 asks about the wrong thief.** Tomas seldom has less than a day and a half of food, so whoever steals only from hunger hardly steals. Whoever steals to save work gains a lot: .074 against .111. So theft does tempt, but the lazy more than the hungry.
- **Mark 3 fails for want of boards.** A forced door needs a board, and the ruins run out. The door then stood broken for 52 and 60% of the year. *Tried on years 0 to 7 only, and not built in:* if firewood will do to mend a door, loss falls from 51 to 16 and Ada is better off in 8 of 8 years (5 of 8 now). The thief loses his gain almost wholly.
- **Mark 4:** two in one house leave it empty about two thirds as often (15 and 19% of the year against 23 and 29%), and that is all that helps. These two do not take turns at staying home. People who talk could.

*What there is now.* `Guarded` in `doors.py`; `Village(safety=True, people=among(homes, safety=True), homes=homes)`; off by default. Nobody is told the chances.
In the mind: what somebody does in the dark is laid at nobody's door; noises, tracks and "somebody took food" are kept for a day and told together with a loss; a broken door is noticed; breaking one is held back like taking. Nobody bars a door by themselves yet, that is for plans and for worry (step 4). Three minds lived four years with doors about as well as without (mean .042 and .046), all alive.

*Not built:* handing somebody a key later, crying out to other houses. Who comes home in the dark is "somebody" to the one who lives there too, until there is light or a word.

**Proposed before step 3** (done, see below): let firewood mend a door; ask mark 1 of the thief who steals to save work; then judge marks 1, 3 and 4 again on fresh years (112 to 123). Mark 4 may well stay just short until people can take turns.


### Judged again
Agreed with the owner on 2026-12-31, and written down before the run. Years 112 to 123, not used before.
- **The world:** a broken door can be mended with firewood as well as with a board, one piece and one hour, as it was tried. Making a lock still takes a board.
- **Mark 1** is asked of the thief who steals to save work ("thief always"): better off by .02 in at least 4 of 12 years, and not in all. The question was changed after its answer was seen, so only these years count. The hungry one is still measured.
- Marks 3 and 4 are as they were, and so are all numbers and the people, except that whoever has a broken door now mends it with wood from the hearth.

**Result: marks 1 and 3 hold now, mark 4 does not.** (`doors_check.py again`)

| Mark | | Years 112 to 123 |
|---|---|---|
| 1. stealing tempts, to save work | holds, barely "not always" | better off by .02 in 11 of 12 years, mean +.052. The hungry thief: 1 of 12 |
| 3. a door is worth it | holds | food lost 52.3 without, 16.4 with; Ada better off in 11 of 12 years, mean +.074. The thief still gains a little (.107 against .125) |
| 4. together is better | **fails** | each loses 30.3 apart, 18.7 together: 62% where 50% was asked, and 51% the time before. The old forge: 30.2 |
| 6. nobody only guards | still holds | at most 1.6% of waking hours |

Living together is still better for both: Ada .125 against .153, Mara .121 against .209, and all 12 Maras alive against 8. Much of that is the shared fire and larder and not safety. As protection against theft it is worth less than was asked.

*Is there something for two to discover?* Tried on years 0 to 7 only: one stays in while the other is out, Ada going in the morning and Mara in the afternoon. Each then loses 6.3, against 15.5 together without turns and 30.0 apart. It costs waiting: 5% of Ada's waking hours and 14% of Mara's, which is more than mark 6 allows, and both are slightly less comfortable than without turns (.114 and .104 against .101 and .098).
So the gain is not in the shared roof but in what two agree on, and it has a price. That is something for people who talk, and no number of the world was changed to bring it about. Whoever has a door gets most of it for less.

**What follows:** mark 4 stays failed as it was set. A later test of living together should not expect that moving in is enough, and should look for agreements about who stays home.
