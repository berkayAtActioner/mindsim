# Plan: the hamlet, a second world

Approved and step 1 built 2026-12-27. The world is plain code; no model runs it. Built differently
from this plan: things such as the hearth and roof are targets of their own, so acts needed no extra
field; the profile got its skills later the same day; and winter is milder, or habit would not survive. Results are in
README.

## Why
The toy world asks too little. Its lowest need tells almost the whole story, six of its nine places
are scenery that can never do anything, and its one crisis falls to four fixed rules. The hamlet
should make planning, making things and, later, other people matter. Anything that does not call for
some part of the mind stays out.

## Step 1: one adult, one year

**A year is 48 days**, four seasons of 12. Long enough for sowing in spring to decide the winter,
short enough to run many lives. One tick is one minute.

**Seven places, joined by paths with walking times, no grid**

| Place | What it offers |
|---|---|
| House | Bed, hearth, larder, a roof that wears |
| Field | Sow, tend, harvest; the grain is next year's seed too |
| Wood | Firewood, autumn nuts, one old fruit tree |
| River | Fish, plentiful in some weeks and scarce in others |
| Well | Water for the field in a dry spell; later, where people meet |
| Hill | Berries in summer; from here a storm shows hours ahead |
| Old cottage | Shelter when caught in a storm; boards and nails to salvage |

**Twelve acts besides walking and waiting:** eat, sleep, look, gather, fish, sow, tend, harvest,
store, light a fire, mend, cut down.

**The body stays as it is:** food, rest, warmth, health.

**What makes it harder than the toy world**
- **Delay:** grain sown in spring feeds you in autumn. Wood cut in summer warms you in winter.
- **Warning:** clouds before a storm, a drip before the roof fails, leaves turning before the cold.
- **Several steps:** a warm night needs wood, carried home, and a lit fire, under a sound roof.
- **No way back:** eat the seed grain and there is no crop. Cut down the fruit tree for a cold night's
  wood and its fruit is gone for good.
- **Different years:** each life draws its own mix of dry spring, poor fishing, early frost or storms, so
  no fixed set of rules fits them all.

**The person** starts as an adult with a profile: skills, habits, some beliefs about the place (not all
true), and concerns such as a sound roof, stored food and seed for spring.

## What it needs from the contract
- **Paths:** without positions, the mind remembers how far a place was from where it last saw it, which
  is wrong once it has moved. The world would send walking times from here to every place the actor knows.
- **Acts with an object:** "mend the roof with boards" needs one more field than verb and target.
- Season, weather and light fit in `senses`; the state of roof, field and hearth in a thing's `state`.
  Both exist.

## What it will show about the mind
I expect today's mind to die in its first winter. Its gut goes to one place for one need and is paid at
once, so it has no reason to sow. That points to the next parts of the mind to build:
1. **Goals and skills:** hold an aim for weeks and carry out its steps, with code doing the steps.
2. **A sense of what things cost,** worked out by code from the actor's own days.
3. **Nightly reflection:** what happened, what it means for the season ahead.

## How we will know the world is good enough
Checked with hand-written policies, before any mind lives there:
1. A **simple** policy (react to the lowest need, keep some food and wood) survives the year in most lives,
   but thin and cold.
2. A **planning** policy does clearly better in the same years. The gap between them is the room for
   thinking to matter. No gap, no use.
3. The best policy for one kind of year is not the best for another.
4. Choosing at random dies in the first winter at the latest.
5. The mind runs in it unedited except for the contract changes above, and lives in the toy world stay
   identical.
6. A year on gut alone runs in under 15 seconds.

**Against fitting to the world:** we develop on one set of years and judge on another that we do not
look at until the end.

## Step 2: other people (after step 1 passes)
Three neighbours, each with a profile, sharing the well, the river and one good fishing net. They can see,
hear, speak, give, lend, refuse and take. This is where appraisal, emotion and memory of people come in.
Conversation needs shorter ticks, which the mind already allows.

## Left out on purpose
More bodily needs, animals, combat, a bigger map, money, detailed physics, and graphics beyond the
existing viewer.

## The costs
- About twice the code of the toy world, and time not spent on the mind.
- A year is 48 days. The last real life used 9 model calls in 2 days, so a whole year at that rate would be
  over 200 calls. We would mostly run single seasons from a snapshot, always with a cap.
- Models know a great deal about farming. A good harvest may show Sonnet's knowledge, not the actor's
  experience. The profile must say what this person knows, and we should compare with a model that sees no
  memories.

## Choices for the owner
1. **A short year of 48 days?** Proposed: yes. A full year is truer to life but costs about eight times as
   much to run.
2. **What may the person die of?** Proposed: only cold, hunger and exhaustion, slowly enough to be noticed.
   Sudden death teaches the mind nothing.
3. **How hard should it be?** Proposed: survivable by habit, comfortable only by planning.


## Hungry with an empty larder (2026-12-31)
**The fault.** Hungry, nothing at home, the river beside one: many people started to fish, dropped it and walked about, some until they died. The gut looks for what stills hunger *itself*. Here only a filled larder does. The empty one does not, so it took itself for somebody who knows of no food at all,
and the urge to go and look grows with the need: at the worst .9, against .6 to .8 for fishing. That the river fills the larder was known to it, but only as "food put by", a small concern that does not grow with hunger.

**The mend** (`by_way`, in `CARE`): *a need passes its urgency on.* If nothing known meets a need, but a store of one's own would once there is something in it, then filling that store is as urgent as the need, and as long as one knows how, there is nothing to go and look for. Plain code; it names neither fish nor larder and reads both from what one cares about and what the world says that things are good for.

**Before the mend**, 12 years: of 96 starving 7 die and 10 have not eaten within 6 hours; of 96 hungry 13. So it is rarer than the 5 of 12 that I first saw in two years. Mark 1 first asked for 9 in 10, which was nearly met already; I made it stricter before writing the mend.

**Marks, set before the mend was written** (`starving_check.py`; years 30 and 31 were looked at while searching for the fault):

| | |
|---|---|
| 1. the day | from the same mornings in four seasons, 12 years: at most half as many as before are dead after a day, and at most half as many have not eaten within 6 hours although a plain rule (fish, carry home, eat) did |
| 2. fresh years | the same in 8 other years |
| 3. whole years | 24 years, goals by hand and a model's: nobody more dies, discomfort no worse than .003 |
| 4. hard days | storm and spring no worse than .005 |
| 5. all else | old lives identical without the switch; the rehearsals with two houses as before |

**Result: all five marks hold**, the first one narrowly. With `CARE`; "late" is not fed within 6 hours although the plain rule was:

| | before | now |
|---|---|---|
| 12 years (0 to 11), 192 mornings | 5 dead, 17 late | 2 dead, 8 late |
| 8 fresh years (32 to 39), 128 mornings | 4 dead, 17 late | 1 dead, 7 late |
| 24 whole years, goals by hand / a model's | discomfort .050 / .044, 24 of 24 alive | .049 / .043, 24 of 24 alive |
| storm / spring day | .052 / .116 | .057 / .116 |

**Corrected later the same day:** the last line first said "the same". The check had never switched the mend on for those two days, so both columns were one and the same life. Measured properly the storm is .005 worse (± .004), just at the limit of mark 4, and spring the same. So mark 4 holds only barely, if at all; the whole years stand.

The first form gave 7 to 4 dead and 23 to 13 late, not enough. Three things were changed after looking at single days of years 3 to 9, so years 32 to 39 are the ones that count:
- **The scene was unfair.** The check makes the body hungry from one minute to the next, and the mind took that for the doing of the place where she stood: she fled from the river, and one felt drawn to the well. Mended in the check, for both sides; that is why "before" is 5 and 17 here and not 7 and 23.
- **What one spares is not food.** The seed grain could be eaten, so hunger counted as met and passed nothing on.
- **How much looking about promises.** Two or three failed tries at the river, which is ordinary bad luck there, made her doubt the river and search elsewhere, although years of searching had shown her nothing. The wish to search that comes from doubt now counts only as much as looking about has turned up. In a world where searching finds things it stays as it was.

**In two houses.** Whoever wondered whether to take or ask for the other's food now went off to fish meanwhile (temptation scenes 54 of 60). So a need passes nothing on while it is being settled with somebody (`settling` in `temptation.py`); after "go without" it does.
An answer that comes in the very minute one sets out now makes one choose anew. Scenes: year 55 60 of 60, year 31 60 (before 57), year 32 56 (before 59). Three of the four in year 32 are one case: the answer comes as she starts to fish, she finishes, and takes the food after the hour the scene lasts; with two hours all three are right. The fourth was there before.

**Left:** those who still die have bad luck at the river with hardly any life left; the plain rule loses 25 of 96 of them, since it does not keep warm.
