# What the designer would change

The person lived, but ended the year with little left to go on with: roof 0, no seed grain, the fruit tree felled, 32 wood and 7.9 food. Some of this was bad luck. The leaves turned on day 23, before the grain could ripen (day 28 at the earliest), and there were many storms. Most of the decline came through the roof. It was mended only twice, on days 10 and 12, and was still 0.80 on day 20. Two loads of boards fetched between days 14.7 and 20.8 were never used. After that the ruins were never visited again in 27 days, although a roof goal pulled at up to 1.05. The skill needs the ruins to "look like boards", and that is judged from an old memory which nothing refreshes. The roof goal instead spent 1 to 2.4 hours a day putting fish and wood away. On day 23 it very probably also sent the seed grain to the larder. Because those chores counted as progress, the planner was never told that the roof goal was stuck.

With the roof going, the cold did the harm. On days 28-29 warmth averaged 14-15 and health fell to 75, with 144 wood by the hearth. No time at all went to lighting it on day 28, which was partly spent wandering because the mind had probably come to doubt that the hearth helps. In autumn 8 to 13 hours a day went to a food store that barely grew, because fish spoils: 22.9 to 24.4 over days 31-35. Fallen wood was forgotten in the same way as the boards. None was picked up from day 34.5 to 36, then nearly 15 net pieces on day 36. The woodpile was empty on day 46, and the tree was felled on day 47, about a day before spring.

## 1. Go and look again when a goal rests on an old memory
*new ability, sure 0.8*

**Evidence.** Goals.holds judges 'looks' by what was last seen. Once a place was seen empty, every rule about it fails until the person happens to pass by. From day 20.8 to 48 there is no gather, look or failed gather at the cottage ruins, while the roof fell from 0.80 to 0 under goals with pulls of 0.68 to 1.05. Wood shows the same: days 33-35 had 14 hours of storm, which drops wood, yet the wood goal (pull 0.85) got no time from day 34.5 to 36. On day 36, with some wandering, the pile rose from 131.6 to 146.3. In later periods wood was again picked up only when there was also wandering. 'Nothing came of the woodpile' was reported on days 14.7, 20.8, 31.3, 34.4 and 44.1. Curiosity is capped at 0.25 and loses to the goals.

**Change.** In goals.py keep self.seen_at[thing] = clock, updated from percept['seen']. In next_step, if no rule holds, go through the rules again. Take the first rule whose only failing tests are 'looks' tests on its own target, where that target is not within reach and was last seen at least 1 day ago. Return ['look', target] for it, or just the walk there if that kind has no 'look'. All other tests (daylight, sky, season, hands) must still hold. After a vain look, double the waiting time for that thing (1, 2, 4 days). Reset it to 1 day when the place is found useful or after a storm. Do not count a look as progress on the goal.

**Expect.** Fallen wood is collected soon after it falls, and boards are found if they come back. The roof and woodpile should be better at the start of winter, with fewer 'stuck' calls to the models. It costs a walk every day or few when the place really is empty.

**Wrong if.** In other years the looks nearly always find nothing, and wood and roof at the start of winter are no better while hours of walking go up.

## 2. The roof skill should not put things away when there are no boards
*skills, sure 0.82*

**Evidence.** Rules 2 and 3 of 'mend the roof' (store larder, store hearth) fire whenever something is carried, even if no mending can follow. From day 23 on, every act credited to the roof goals was a store: for example 31 at the larder and 7 at the hearth from day 25 to 31.3, and no mend. On day 23 one 'store larder' was credited to the roof goal (pull 0.7) although farm pulled at 1.05. With food or grain in hand, farm itself wants the larder unless its rule 1 wants the seed sack. So that load was almost certainly grain meant for seed. The larder got the roof goal's 0.7 plus strong hunger (food fell to 7 that day) and outbid the sack. No 'store seed sack' appears anywhere, and seed stayed at 0.

**Change.** In 'mend the roof', add the condition 'cottage ruins looks like boards' to rules 2 and 3, and remove 'grain' from rule 2. As a general rule for all skills: a step that only empties the hands must carry the conditions of the step it makes room for.

**Expect.** Seed is kept for the next spring, and the roof goal pulls only when it can do something. Food and wood are still put away by their own skills. A load may be held a little longer when only the roof goal is active.

**Wrong if.** Years with a harvest still end with an empty seed sack, or loads are carried about for hours and the stores shrink.

## 3. Judge whether a goal is stuck by its amount, not by any step done
*fault in the code, sure 0.8*

**Evidence.** Goals.progress resets 'idle' when any step of the skill was done, including store larder and store hearth. The roof goal was short from day 20.8 to 48 and the roof fell from 0.80 to 0, but 'for 2 days nothing came of' was never raised for it. It was raised five times for wood. The planner's note 'Still short, and nothing done for it' was hidden in the same way. The models therefore kept repeating the roof goal at pull 0.9 to 1.05 without learning that it did nothing.

**Change.** In Goals.progress, for each goal with a 'below' test, remember the last value of that amount and the time it last rose. Set idle = clock - max(since, lack, time of last rise). Use the done steps only for goals without a measurable amount. In Planner.standing, also give the figures, for example 'roof sound 0.80 -> 0.48, not raised for 9 days'.

**Expect.** The planner hears about a failing roof about 2 days after the last mend, while there is still time to change plans. It costs a few more model calls, limited by the existing gaps of 1 and 4 days.

**Wrong if.** Calls rise clearly in other years without any change in the goals that follow or in the stores.

## 4. Do not judge a fire five minutes after lighting it
*fault in the code, sure 0.62*

**Evidence.** Beliefs.judge compares the need before and right after the errand. Lighting takes about 5 minutes, so in a cold, leaking house warmth may not have risen yet and the hearth is marked as no help. With trust 0.5, one failure lowers the expectation to about 0.33. That cuts the gut's pull to the hearth to a third and gives wandering a pull of about two thirds of the need. On day 28 warmth averaged 15, belief was the strongest pull 9 times, 9.9 hours went to walking, and wood stayed at 144.3 with no time spent lighting. On day 29 warmth averaged 14 and health fell to 75. The hearth is the only place whose belief about a bodily need ended below 1 (0.60).

**Change.** In Beliefs, when an act serves a bodily need and has just ended without improving it, keep the case open instead of recording a failure. Record a success if the need improves by more than `least` at any time in the next 60 minutes while the person is still at that place. Record a failure only if they stayed the full 60 minutes without improvement. Drop the case if they leave earlier. Judge failed acts ('could not') at once, as now.

**Expect.** The hearth is lit when the person is cold, and nobody wanders in a storm because of a false doubt. Days near 0 warmth and the loss of health in autumn should become rarer. More wood is burned in autumn, so the pile may run out sooner unless the wood and roof proposals help as well.

**Wrong if.** A log of the hearth belief shows it was not low on days like 28, or warmth stays as low in other years while wood runs out earlier.

## 5. Use the boards in hand before starting to fetch food or wood
*skills, sure 0.65*

**Evidence.** From day 14.7 to 20.8 boards were gathered twice at the ruins, but the roof was not mended once and slid from 0.83 to 0.80. The start rules of 'gather food' and 'fetch wood' allow 'carrying is nothing or water or boards'. A stronger food goal (0.68 against 0.47 for the roof) therefore starts fishing with boards in hand, and the boards are apparently dropped. Those were the last boards of the year. Over the year there were 12 gathers at the ruins and only 2 mends, and the day 12 mend raised the roof from 0.69 to 0.85.

**Change.** In 'gather food', 'fetch wood' and 'fetch wood at any hour', insert before the first rule that starts with 'carrying is nothing or water or boards': 'mend, roof: if carrying is boards and roof sound is below 0.95'. Leave the start rules as they are, so boards never block work when the roof is already sound.

**Expect.** Every load of boards fetched becomes roof. In this year that could have been one or two more mends before the storms of days 21-28. It costs about an hour of mending before food or wood work goes on.

**Wrong if.** The world's log shows boards are not lost when other work starts, or hunger gets worse without a better roof at the start of autumn.

## 6. Having more than enough is not a lack
*fault in the code, sure 0.75*

**Evidence.** Concern.deficit is abs(best - value) / worst. With 60 wood as best, 151 wood gives a deficit of 1.52 (days 23-24), against 0.65 with only about 20 wood. Stored food at 24 counts as worse than at 20. The value learner is therefore punished for every armful beyond 60 and rewarded for burning wood, just when the planner asks for 300 to 430. The gut's pull towards wood also grows with the surplus.

**Change.** In Concern keep `range`. In deficit(), when best is the upper end of the range return max(0, best - value) / worst, and when best is the lower end return max(0, value - best) / worst. Keep the absolute difference only when best lies inside the range. Limit the result to 1.

**Expect.** Reward, discomfort and learned values make sense for stores, and the inner numbers can be read. The gut will no longer pull towards wood beyond 60, which helped a little by accident this year, so building a winter pile then rests on the goals alone.

**Wrong if.** Woodpiles at the start of winter become clearly smaller in other years and more people run out of fuel.

## 7. Do not repeat a goal step that has just been finished
*fault in the code, sure 0.7*

**Evidence.** Modules read last tick's state. When a store is done, the Executive chooses at once using goal bids worked out while the load was still in hand. It picks the same place again and Executive.attempt fails. The day records show about 185 'could not' events in the year, mostly 'could not store larder' or 'could not store hearth', and up to 9 or 10 in a single day (days 25, 32, 47).

**Change.** In Executive.totals, for an option within reach (minutes 0) whose goal_acts verb is not among this tick's affordances for that thing, leave out its positive goal bid. In Executive.begin, do not take the verb from goal_acts in that case. Leave the gut's bids alone, so beliefs can still learn from failed tries.

**Expect.** Most of the failed acts disappear, which saves several ticks a day and makes the choice after each finished step fit the present. No model cost.

**Wrong if.** The count of 'could not' events hardly falls, or people leave a place before a step of several rounds is finished.

## 8. Think once more just before an act that cannot be undone
*when to think and who thinks, sure 0.5*

**Evidence.** Felling the fruit tree was first allowed on day 20.8 as a last resort. After that the planner treats the skill as already weighed ('g[skill] not in old') and code carries it out unasked. It was felled on day 47, about a day before spring, with health averaging 96 that day (lowest 83) and 7.9 food in the larder. The tree's fruit is lost for every later autumn, and 32 of the pieces were still unburned at the end. A goal's conditions cannot express how much of the winter is left.

**Change.** In Goals, when the next step's verb is marked 'forever' and has no recent approval, do not bid for it but publish it as 'about_to'. In Planner.notice, treat 'about_to' as a grave reason that bypasses the 1-day gap and goes to Opus: 'you are about to X, which cannot be undone; the need is Y'. If the answer keeps the goal, approve the step for 1 day. If the danger alarm is on and no answer comes within 1 hour, let the step go ahead.

**Expect.** Irreversible acts are decided on the facts of the moment, at about one Opus call in the few lives that get there. It costs a delay of about half an hour in a cold house.

**Wrong if.** Opus nearly always confirms the act, or the delay costs health or lives in hard winters.

## 9. Tell the models what each goal cost and gained
*what the models are told, sure 0.5*

**Evidence.** In autumn 8 to 13 hours a day went to food stock goals. Over days 31-35, about 40 hours of fishing moved the larder only from 22.9 to 24.4, because a tenth spoils each day (about 2.4 food at that level, more than is eaten). The models still set targets of 27 to 42. Their message gives counts of acts and old and new amounts, but no hours and no losses. Roof and wood were the real shortages by then.

**Change.** In Planner.think, add one line per goal since the last thought: hours spent on it, and how the amount in its 'below' test changed. Use the same crediting of hours to goals as the report. For each stored amount add 'put in X, lost or used Y'. Add to SYSTEM: 'If many hours barely raise an amount, a higher level will not help: lower it and use the time for what is still short.'

**Expect.** Lower targets for food that spoils, and more hours for roof, wood and looking for materials. Slightly longer messages. Some risk of too little food at the start of winter.

**Wrong if.** Models still set high targets for spoiling food, or the larder runs low in winter more often without more wood or a better roof.

## Would like to know
- Whether the ruins had boards again at any time after day 20, and what makes them reappear
- How much wood really lay in the forest each day, compared with what the person believed
- What each harvest on day 23 yielded, where that grain went, and why the larder rose only about 3 when half a crop would be about 13
- What happens to boards in hand when another gathering act begins
- The hearth belief and the bids for each option hour by hour on days 28 and 29
- Whether distant places are seen from home or only when nearby
- How fast warmth rises after lighting at different states of the roof, and how much more wood a bad roof costs
- The number and cost of model calls, and which model gave each answer
