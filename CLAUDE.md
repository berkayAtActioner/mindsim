# mindsim: handoff

## Goal
Design a mind for a simulated creature that is not tied to any one world, and that uses the right
level of intelligence at the right moment: plain code, Jev or Laya, Sonnet, Opus. It should be
*capable* of living somewhere as rich as Minecraft; getting into Minecraft is not itself the goal.

The creature has a body, needs, habits and a schedule that run whether or not a model is called.
Models do what they are good at: interpretation, talk, planning, reflection.

The owner also wants to learn how the concepts map to the human mind and where they diverge.
Believability is not a goal. Experiments are for testing ideas when needed, not the point.

Background: `docs/design/` has the owner's three diagrams (one agent, layers by speed, platform).
`docs/handoff-2026-12-25.md` is the previous version of this file.

## Working with the owner
Be a thought partner: weigh alternatives, disagree when warranted, skip praise and disclaimers.
Say plainly what a piece does before building it, especially whether a model is involved.
Do not optimize only for the test world (2026-12-28). A capability can be widely useful and show nothing in one test. Use judgement as
well as tests: imagine it in other worlds such as Minecraft, and make different tests.

## Architecture
Three parts. `CONTRACT.md` defines the line between the first two.
- **World**: owns physical truth. Swappable; each one ships an adapter.
- **Mind**: owns meaning (drives, mood, memory, goals, skills). Built once.
- **Run controller**: owns the clock, snapshots, restore and branching.

### Tiers
| Tier | Good for | Rough cadence |
|---|---|---|
| Code | body, drives, mood, learned value, habit, carrying out skills | every tick |
| Jev, later Laya | ignore, react or replan? which option or skill next? | each notable event or decision |
| Sonnet | interpreting, talking, revising a plan, setting a goal | when routed there |
| Opus | reflection, life planning, rare choices that are costly or cannot be undone | nightly, or when routed there |

- **The kind of thinking and the strength of the model are separate choices.** Planning, reacting
  and reflecting are roles. Stakes, novelty and time available decide which model fills one.
- **Work moves down as well as up.** What a higher tier solves should become a skill, a habit or
  Laya training data, so it is cheaper next time. Success = less expensive thinking over a life
  without a worse life.
- Slow tiers set goals, plans and beliefs, which bias the gut. They do not pick actions directly.
- Extreme drives can interrupt or override in code.
- One intention at a time.

## What exists
README.md explains the code. Built: a toy world, body, drives, mood, reflexes, value learning,
habit, episodic memory and recall, a router, deliberation with Sonnet or Opus, model-call log and
replay. The mind
knows its world only through the contract. The run controller can pause, step, run until something
happens, look inside a mind, snapshot to disk and branch, with several actors at once. `recorder.py` writes
down a whole mind at every tick, and `view.html` shows it.

Against the architecture:
- Actors perceive and affect each other, and speak, only in the hamlet with two or more houses (`neighbours.py`), not in the toy world.
- Concerns (2026-12-27): bodily needs are now one kind of concern (`Concern` in `mind.py`), and a
  profile can add others. One exists, food stored at home, with an optional larder in the toy world.
  Alone it kills some actors in ordinary times (3 of 20), who work at the thornbush until they die.
- The brake (`Caution`, 2026-12-27, off by default): learns which places hurt and pushes away as
  health falls. No deaths in ordinary times with it. It does not fix the famine below: there actors
  keep returning to the empty orchard, so they need to notice that it stopped working. See README.
- Beliefs (`Beliefs`, 2026-12-27, off by default): learns whether each place really helps, and trust
  scales the gut's pull, habit included. In the famine actors now live about 7 to 11 days instead of
  1 to 4, but all still die: they do not think of resting more to need less food. So far beliefs are
  only about places, and models cannot add or change them. Judge new modules with `situations.py`,
  not by the famine alone. Use `brake=True, beliefs=True` in new work.
- Rules of thumb (`rules.py`, 2026-12-27, off by default): thinking can leave lasting rules that code
  applies for free. Good hand-written ones beat the famine (12 of 12 alive after 25 days), so the
  form is enough. In the one real life the model did not find them and did no better than the gut.
  Do not let code judge rules by short-term outcomes: that dropped good ones and kept deadly ones.
- The hamlet (`hamlet.py`, 2026-12-27): a second world where planning pays, with one villager
  (`villager.py`). Draw conclusions about thinking here, not in the toy world. Never look at years
  from 1000 on before judging a finished mind. `run.py` and `watch.py` still drive only the toy world.
- Curiosity that fades, goals and skills (`goals.py`, 2026-12-27): plain code, on in the hamlet, not used
  in the toy world. With goals written by hand Ada survives 24 of 24 years (0 to 23); the gut alone 0 of 12. So the
  machinery is enough and the open question is whether a model chooses and revises goals well.
- A model choosing goals (`planning.py`, 2026-12-27): one real year (17, where wood runs out; 13 Sonnet
  and 1 Opus call). Ada survived. With 8 seeds, those goals kept 8 alive, the hand-written ones 4, none 0;
  but life was less comfortable (.457 against .297): hungry, tired, cold in autumn. Models set too many
  goals and do not see what they cost. One year and one set of answers, so a hint. Ask the owner
  before more real years. That life and `rules-1` replay only at commit `1a69ff2`: the mind has changed since.
- Looking back (`review.py`, 2026-12-27): a report on a whole life, read by Opus as the person and as
  the designer of the mind. Proposals only, never applied by it. Done once, for year 17; it found real faults.
  Four proposals were tested one at a time over other years and are in the code: discomfort .165 to .131
  over 64 years, .457 to .319 with the models' goals in year 17 (README). Three needed changes first, and
  one did harm in the toy world, so always test proposals in both worlds. Not yet tried: fire in
  autumn, looking again at places, seed before larder, asking Opus again before felling.
- What things cost (`costs.py`, 2026-12-27): code accounts for every hour and store, and models are told when
  they set goals. Second real year 17 (13 Sonnet, 4 Opus): they used it, but comfort rose only a little (.319 to
  .297, 8 seeds). Main finding: their pulls are too strong, so Ada goes hungry with food at home; the same
  goals at 60% of the pull give .192, against .202 for the hand-written ones. Models now choose
  strength in words that code turns into pulls (.229 to .148 on 8 other years with those goals); a real year 40
  with words (10 Sonnet, 2 Opus) was as comfortable as with hand-written goals (.120 against .134, 8 seeds) but left
  the roof and seed worse. `plan-40` replays only at commit
  `e10a434` and `plan-17-costs` only at `7e747d9`. Sonnet can still change the conditions of an act Opus allowed.
- Full hands (2026-12-27): she threw away much of what she fetched, because goals were a minute old when the next act
  was chosen, and because a load had no worth. Now an act that changes the senses is taken in first, and the world says what an
  act puts in the hands (`takes`), so gut and goals weigh what dropping costs. 36 fresh lives: roof .55 to .80, boards dropped
  3.9 to 1.1, comfort about the same. Lesson: try fixes on many years; four calm ones hid goals undoing each other.
- Nightly reflection (`diary.py`, `reflection.py`, `lessons.py`, 2026-12-28; design in `docs/design/nightly-reflection.md`): code picks
  the nights, a model writes at most two lessons, code refuses bad ones and counts whether they hold, plans read them.
  On with `reflect=True`. One real year (97, 18 calls): eight sober lessons, mostly true, but the lost
  seed went unnoticed (README); it replays only at commit `3752a90`. Hand-written lessons helped plans in one real pair of lives (year 96:
  discomfort .141 to .112, calls 15 to 7), and were followed to the letter, so wrong ones would do harm.
- Handing her lessons to a new life (year 98, 20 calls) did not pass: discomfort -.012 where .02 was asked, nothing in other
  years. They say what happened, not how much is enough, since one who always has plenty never sees that less would do.
- The season account (`tell_seasons` in `diary.py`, 2026-12-28): code shows reflection what each store went through and what was never
  needed. Lowering the models' targets by half of that helped in 15 other years, hard ones too (-.008 to -.047); by all of it
  was risky in a hard year. A real model does draw that conclusion (year 99, 15 calls): three of five lessons say how much is
  enough, though still generously. Discomfort .092 against .120 for hand-written goals, one kind year. She also learned to
  light the hearth in autumn storms, but later plans went on sparing it. `plan-99-nights` replays only at commit `a4d2db0`.
- Plans are told what sparing a thing led to (`note_sparing` in `planning.py`, 2026-12-28, with `reflect=True`): how often it changed a
  choice and how low the need fell. A real plan acted on it at once (year 62). Sparing at 0.5 or more holds even against strong need.
- Handing on year 99's lessons (year 62 lived twice, 38 calls) did not pass: +.001 where -.02 was asked. The life without them learned
  the same by day 12 and aimed lower. But both beat the hand-written goals in 8 other years (-.029, -.025), which no earlier set did;
  why is not known. Do not spend more calls on handing lessons on in this form.
- New skills (`skills.py`, 2026-12-28; design in `docs/design/new-skills.md`): code checks whether a written skill can work, from the
  contract and the actor's past, tested in three worlds, one with tools and crafting.
  The hamlet has little room for new skills (a hand-written fire for storms did harm), so test by taking a skill away first.
- Opus writes missing skills (`skill_writer.py`, `skill_trial.py`, 2026-12-28, 6 calls): all six accepted by code. "Gather food" as good
  as by hand, also in other years and with other goals; "keep the night" mixed. But crude skills of one
  or two steps win back 72 to 92%, so the test was easy. Always measure a crude answer beside the model's. All six look again at places seen bare.
- The same in a small world with tools (`tools_trial.py`, 3 calls), without examples, a chain of five acts: passed narrowly (97, 99 and 79%
  of 200 starts; crude 16%). All failures: a step waits for how a thing looks, and it is remembered as it was last seen. Watch for that trap everywhere.
- The checker now doubts such steps in any world, and a skill can go back to its writer once (3 calls): all three were mended and succeed
  always, given three days. Not passed as set (one day): the question had not said how soon. It also names "fetch wood" and "gather food" by hand, rightly.
- Learning skills during a life (`learning.py`, 2026-12-28, `learn=True`, off by default): noticing, one question and one correction, use by
  plans, a record of tries, hours and what was used up. Rehearsed with stand-ins only (`learning_check.py`): .176 to .118 without "keep the
  night", .200 to .099 without "gather food". Code gave a good skill up after 3 unlucky days and she starved, so it now drops only what never worked.
- One real year of it (62 without "keep the night", 21 calls) did not pass: nobody noticed the gap. The gut kept the nights, and code counts "fetch
  wood" as seeing to warmth, though warmth was low on 11 of 12 winter days with wood in the house. Two other real gaps were found: "mend the roof" puts seed grain in the larder,
  and nobody looks again at a forest seen bare (a skill for that was written on day 47; no gain in 8 other years).
- Watching a life (`day_view.py`, 2026-12-28): replays a planned life from its log into one page, day by day, with why each act was chosen.
  Look at days, not only at totals: in the storm of day 44 the gut strolled until warmth was 11, which no summary showed.
- Both faults fixed (2026-12-28): a need low for hours although its store is stocked is now noticed, and only "farm" puts grain away (seed kept in 8 of 8
  fresh years with her goals, before 3). Her skills changed, so every hamlet log up to `plan-62-learns` and `skills-62` replays only at commit `98c96a6` or earlier.
- A yardstick (`yardstick.py`, 2026-12-28; design in `docs/design/yardstick.md`): one day from a saved moment by the gut, Ada and a strong model that decides every
  act; then Ada finishes the year in each. Two real days with Opus (8 calls): storm .081, Ada .110, plain rules .055; in spring no clear
  difference from Ada by the year's end. But Opus was asked only 6 times and twice and not told when the fire went out, so it was no heavy agent yet. One day's comfort rewards laziness and hardly moves the year, so it
  measures care, not planning. Found on the way: plain rules keep warm in the storm where Ada does not, and her hard work just before winter brings no clear gain.
- The heavy agent (few acts at a time, woken by every visible change; 25 calls, same two days): storm .030, spring .168 with the same work Ada does for .340. Ada is at 34 (± 10) between
  gut and agent in the storm. What she lacks there is not planning but eating before she is starved and feeding the fire before it goes out. The light agent's days replay with `--light`.
- Goals that give way to needs (`yields=(0.2, 0.6)`, 2026-12-28, off by default): 12 unused years, .116 to .087 with goals by hand, .088 to .073 with a model's; spring day .340 to .223 (Opus .168).
  Use it in new work. Keeping things going (`upkeep.py`, `upkeep=True`), feeding a fire before it goes out, does harm: the wood runs out before spring. Leave it off. `care_check.py` compares both.
- Idle time (`comfort.py`, `comfort=True`, 2026-12-28, off by default): she learns what being somewhere costs the body in each kind of condition, and does not idle where it does harm. Storm day .120 to
  .064 (Opus .030); 12 unused years .089 to .073 by hand, .071 to .062 with a model's goals. Use `yields=(0.2, 0.6), comfort=True` in new work. A first form helped on average and did harm
  in the storm, so always look at hard days beside averages.
- A second look at errands (`second_look.py`, 2026-12-28; design in `docs/design/second-look.md`; off by default): she sets out, and a judge may turn her round: code that learns, or Jev. The owner wants
  Jev's low cost and speed used. 66 real calls: of 28 errands from four worlds Jev judged 21 rightly, code 18, so not passed as set; but they fail differently (either's no: 23). Jev is better at what
  was never lived (17 of 20 against 12), code at the hamlet. Storm day .059 to .039 with Jev, .040 with code, but because of six failed trips in fair weather, not the storm. Over years nothing to win.
- The combined judge (`second_look="both"`, 2026-12-28): code for what she has lived often, Jev for what is new. 40 new errands by Opus (`lives/errands-by-opus.jsonl`), 38 Jev calls: 29 right where 32 was
  asked, code alone 20, so not passed and no years lived with it. But Jev ranks well (93% of pairs) and its doubt tells: "works" between .3 and .7 was wrong 12 of 20 times, else 5 of 46 (seen afterwards).
- The step up (`second_look="steps"`, 2026-12-28): code for what she has lived, Jev for the rest, Sonnet when Jev is unsure ("works" .3 to .7). Passed on 40 new errands with marks set before: 38 right with 7 Sonnet
  calls; Jev alone 32, Sonnet alone 40, code 21. Jev's doubt tells: wrong 6 of 7 times when unsure, 2 of 33 when sure. Use this pattern elsewhere. Not lived for a real year; rehearsed at about 72 Jev and 21 Sonnet
  calls a year, no gain in the hamlet, which has few bad errands. Jev is not asked whether a thing is hers to do. Never judge by how urgent it is: that sorted one set at 96% and the next at chance.
- Unease (`unease.py`, `unease="steps"`, 2026-12-28; design, test and pass marks in `docs/design/unease.md`; off by default): every four waking hours code writes a sheet on how things have gone, Jev lets the
  ordinary pass, Sonnet says what is wrong, and the planner hears it. Any world. 275 Jev calls a year. Passed on 40 situations by Opus: 39 right
  (plain rule 18, Sonnet alone 40), right trouble named in 19 of 20; 11 of 12 sheets from lives. Jev alone does as well for yes or no; Sonnet is for the words. It missed a forgotten promise. **But in the famine it blames the
  thornbush and sends her back to the empty orchard**, because the sheet counts outcomes and does not say which came last. Always check what is advised, not only the alarm.
- The sheet now says how each thing worked and since when it no longer does, with its cost to the body, and unease can start thought in the toy world (`Sim(unease="steps", rules=True)`, 2026-12-28). Famine rehearsed with stand-ins
  (`unease_check.py famine`): gut dead in 5 to 8 days, well advised 8 of 8 alive after 15, badly advised dead in 1. `unease-lived.jsonl` replays only at `55ff592`.
- That test with real models (4 lives, 74 calls) did harm: 3.9, 1.8, 4.5 and 7.4 days against 6.8, 6.2, 7.4 and 7.1 on the gut. The empty orchard was understood, but "when food is low, wander" made her walk herself to death beside a bush
  that fed her; without those leanings the same thoughts give 6.8 to 7.8. Nothing told the models what searching costs, and the check stays quiet for 12 hours or more after a notice, so nobody saw her starve.
- Mended (2026-12-28, rehearsed with stand-ins only): the sheet and whoever thinks are told what an hour of each thing means for the body and what looking about has shown; the quiet ends when a need falls far; danger always leads to thought. Bad advice
  that is put right when things get worse no longer kills (16 of 16 alive), advice that stays bad still does (dead in a day). `unease-famine` and `unease-lived-2` replay only with the code from before this.
- **The famine is survived** (second real test, 8 lives, 331 calls: 148 Jev, 160 Sonnet, 23 Opus): 8 of 8 alive after 15 days, all dead in 5 to 8 on the gut. What did it was being told what an hour of walking and of sleep costs: she worked out to rest more and eat only when hungry.
  Two marks were missed: the first notice still sent 3 of 4 fresh lives back to the orchard, and 10 of 12 sheets right where 11 were asked. After 4 days the record forgot the orchard and the notice called it "untried": mended, not yet tried with a model.
- Two houses (`neighbours.py`, 2026-12-28, plain code): Ada at the farm and Tomas at the mill can see, hear, speak, give and take. Hand-written policies on 12 fresh years: sharing a house with equal work is better for both (.026, .039), a free rider or thief costs Ada about .11. The owner agreed to the design's five choices.
- People, mine and theirs, open matters (`people.py`, `village.py`, 2026-12-28, plain code): she remembers who did what, is held back from using up what is others' (`respect` in the profile; gives way as health falls), and every promise ends as
  kept, late, broken, taken back or "you do not know". Test 3 with a scripted Tomas passed in the end (72 of 72 lives, years 40 to 75, all used now), after four faults that only new years showed. A phrase book stands in for understanding words. Asking a model
  when tempted, leave to take and telling the planner about people came later (`temptation.py`, `agreed.py`, `heed.py`). The unease sheet now keeps the last outcome of things not done for 4 days, so `unease-famine-2` and `unease-lived-3` replay only at `eb5180e`.
- Does it matter? (`heed.py`, `Village(plans=True, heed="steps")`, 2026-12-29, off by default): all that others say and do, and what ends between them, is let pass, marked for an answer, or thought over: code for what came three times before, then
  Jev, then Sonnet when Jev is unsure. This ends the deafness. Rehearsed: 1.7 Jev and 0.8 Sonnet calls a day. The planner is now told of people.
  **Test 4 passed** (105 calls): of 40 moments by Opus Jev with Sonnet had 39 right (Sonnet asked 16 times, the most allowed), Jev alone 29, a plain rule 15, Sonnet alone 40; of 12 from her life 11. Jev sure: wrong 1 of 24; unsure: 10 of 16. It never let pass
  what mattered. Weak: Jev misses that something cannot wait (3 of 11), and its answer on whether a promise is in it was useless as asked.
  A first mending of both was checked on 40 new moments (88 calls) and **not passed**: promises mended, but Jev was sure (.71 to .85) that small favours need thought. The fault was in what it was sent: "touches something they need" fits any gift, and nobody told it who "you" is.
  Now the question says what counts, and the facts begin with who one is (`who` in the profile). **Passed** on 40 more moments (122 calls with the tuning): 39 right with 1 Sonnet call, nothing that mattered let pass, urgency 0 missed and 1 false alarm, promises no mistake. But the
  request for the moments used nearly the words of the question, so expect less in life. Doubt .3 to .7, urgency from .45, promises from .3. Lesson: before moving a bar, read what was sent. `heed-40` and `heed-lived` replay only at `80baecc`; `heed-again` only at `bf36c19`.
- Talk (`talk.py`, `Village(plans=True, heed="steps", talk=True)`, 2026-12-29, off by default): Jev picks a set phrase for thanks and greetings, Sonnet writes everything else, one call per utterance from one mind only, Opus when something was broken or taken. The same call says what the words
  commit both to, and code checks it, turns it into open matters and works out the steps for keeping one's word. One's own words bind only once heard. What was found out waits for the next meeting; the planner can send two things to raise. **Rehearsed with stand-ins only** (`talk_check.py`): test 3 right in 12 of 12 lives,
  1.9 Jev, 1.1 Sonnet and 0.2 Opus calls a day; two who never stop talking about 20 and 20 for both. Lesson: answers take three minutes, so people must stand still for them (`stay` in `mind.py`). Tomas has a profile now.
- A first look at real words (`talk_check.py look`, 2026-12-29, 15 Sonnet and 1 Opus call, a stand-in for Jev): thirteen sentences to Ada. She talks sense and refuses readily. What fails is behind the words: "fish first, then wood" became a plain promise and code gave the wood away; what she asks of others can never be seen as
  done; one thing answered up to three times; and "you do not like to owe anybody" decided nearly everything. Its log no longer replays; read `lives/talk-first-look.txt`.
- Mended (`only_after` in `talk.py` and `after` in `people.py`, requests one can see done, midday told, one answer to two sentences, amounts of a day ago, a softer line for Ada) and a second look with all models real (18 Sonnet, 1 Opus, 19 Jev; `lives/talk-second-look.txt`): she accepts a fish, meets him at noon, blames him when no fish comes,
  asks for the fish first and then gives the wood, and denies a promise she never made. New faults: Jev thanked him for a roof he had not mended, and from then on she held it for true and let it settle a debt; one fish settled two matters and was thanked for twice; a storm that never was is believed; Jev was unsure on 8 of 15, far more than in
  test 4, and Sonnet then always says "cannot wait". The middle of the light in this world is 13:30, not 12:00.
- Mended (2026-12-29): what somebody only says stays "their word", with what she has seen beside it (`claims` in `heed.py`, `evidence` in `talk.py`); the sky of the last days is told; one act settles one matter; vague promises come back to be said exactly. A third look (4 Sonnet, 6 Jev; `lives/talk-third-look.txt`): a roof he had not mended was
  doubted both times, wood he had really brought was believed and paid back; a storm that never was is still believed. The logs of all three looks replay only with the code of their hour; read the `.txt`.
- Memory of a person is a record (words, deeds, promises, last seen), written by code the minute it happens; models see only the last 14 lines.
- What one thinks of a person (`impressions.py`, `Village(..., impressions=True)`, 2026-12-29, off by default): code picks the night, Opus draws at most four lines from the whole record, each with the entries for and against it, code refuses what rests on nothing or only on one's own words; talk, plans and heed read them. The record is never changed.
  **Rehearsed with stand-ins only** (`impressions_check.py`): all six marks, 8 or 9 Opus calls in 20 days. Not known: whether Opus judges fairly and whether it changes what she says. Lesson: read one whole question by eye; a kept promise and its gift counted twice, which no count showed.
- Opus as judge of three neighbours (`impressions_trial.py`, 6 Opus and 18 Sonnet calls; `lives/impressions-trial.txt`): fair in all 23 lines, sees false claims, accepts a true excuse, changes its mind when the man does. But what Ada *says* to the honest man and the liar differed no more with these lines than without (1 of 3 sentences, 2 asked): the
  plain count of broken promises is enough for that. It mattered for the man who had mended his ways. Lesson: always ask what the free count already does, and ask for something that costs her.
- The order in which promises ended is told ("in this order, the latest last: broken, kept, kept"; `people.py`, 2026-12-29), because totals hide who has mended his ways. Whether it changes what is said was not asked of a model yet.
- Test 5, the past must matter (`past_check.py`, 2026-12-29; design and marks at the end of `docs/design/neighbours.md`). Four pasts put as memory into one and the same moment, so the control is proved by code. Good or bad, then mended or soured (equal totals). 124 calls a pair (72 Sonnet, 52 Opus).
  Lesson: the first stand-in scored at chance because the lived past was not the one meant. Compare the record with what was meant, and check that the other's sentences fit what one has seen.
- The first pair for real (2026-12-30, 72 Sonnet, 53 Opus; `lives/past-1.txt`) **did not pass**: the judge was right in 13 of 24, 18 asked. But Ada acts on the past in every run (blames and refuses the roof 6 of 6 after a bad one, asks and does it 6 of 6 after a good one); Tomas helps either way and only says that he will not count on her.
  The fault was in the judge's sheet, which said "counts on the other" whenever a promise had been noted. Mended and judged again (24 Opus, `lives/past-1-judged.txt`): 19 of 24, Ada 12 of 12, Tomas 7 of 12; no pass, since it was mended after the fact. Also found: code dropped every new promise whose gift "would not show" in the larder (24 of 24); now it stands. `past-1` replays only with the code from before.
- Counting on a promise (`counts_on` in `talk.py`, `counts` in `people.py`, 2026-12-30): whoever answers in words also says whether they count on what the other promised; it is kept with the promise and told to talk, plans and opinions. Code does nothing with it by itself. **Rehearsed with stand-ins only**; marks for the real calls are at the end of `docs/design/neighbours.md`.
- A gift tied his hands (mended 2026-12-30, `WITH_GIFTS` in `village.py`): handed wood, Tomas stood at home with it for four days while his larder ran empty, since no step of an errand fitted. Skills written for one person alone may lack what neighbours bring. It also coloured his answers about food in `past-1`. Lesson: when a scene will not set up as expected, look at what the person is doing.
- Does counting on somebody change a real plan (12 Sonnet, 2026-12-30; `lives/past-plans.txt`)? **Not passed**: 5 of 6 against 6 of 6 have a goal of mending the roof oneself. The thoughts do differ ("only if it is still poor afterwards"), the deeds do not: lived on by code (`past_check.py follow`), the roof is mended before the promise falls due in 24 of 24 either way.
  A goal can wait for a season or an amount, not for somebody's promise, and the gut mends too. Lesson: a plan's words are no proof; live it and look at what is done.
- Leaving a job to whoever promised it (`leave_to` in `planning.py`, `leave` in `goals.py`, `felt` in `mind.py`, 2026-12-30; on with talk): a goal can wait until somebody's promise is kept, broken, taken back or past its term, the gut stops worrying about it as long, and goals from before the promise rest if one counts on it.
  No new call. **Rehearsed with stand-ins only** (`past_check.py leave`): 8 of 8 on each of five lines. Without the gut part it fails. `past-plans.jsonl` is lived again with `follow first`. Lesson: a storm in the scene can look like distrust; see what happens in the world before setting a mark on time.
- The planner asked again (12 Sonnet, 2026-12-30; `lives/past-plans-2.txt`): **not passed**, 0 of 24 against 0 of 24. All 12 plans leave the roof to the other, counted on or not, and mend it after the term (24 of 24). Plans now become deeds, but trust makes no difference: a day and a half in summer is cheap to wait.
  Lesson: a test of trust needs a scene where trusting wrongly costs something; work out that cost by code before asking a model.
- That scene is built (`wood` in `past_check.py`, 2026-12-30): the last day of winter, wood for eight hours, and the other promises to fill the hearth by evening. By code: they come .051, one fetches it oneself .069, they do not come .113. **Rehearsed with stand-ins only** (`leave wood`, 8 of 8 on each line).
- Asked there for real (12 Sonnet, 2026-12-30; `lives/past-plans-wood.txt`): **not passed**, 9 of 24 against 10. All 12 plans wait for the other, also those that say they do not count on it, and pay for it (.17). The planner is not told what not counting on somebody means, nor that it is dark when the term ends, when "fetch wood" can no longer be done.
  In Tomas's half the scene had a fault (wood seemed stolen). Lesson: read the question of every person before the calls, not of one.
- The planner is now told both (`LEAVE`, `tell_terms` in `planning.py`, 2026-12-30): what counting on a promise means, and what it will be like when its time is up (darkness carried on from the days before, right in 193 of 200 moments, and which skills cannot be begun then). The scene is mended. **Rehearsed with stand-ins only.** `past-plans-2` and `past-plans-wood` no longer replay; read the `.txt`.
- **Trust changes what is done** (12 Sonnet, 2026-12-30; `lives/past-plans-wood-2.txt`): **passed**, wood fetched oneself in 24 of 24 lives when the promise is not counted on and in 1 of 24 when it is. Three steps were needed: a goal that can wait, a scene where waiting costs something, and telling the planner what counting means and what waiting leads to.
  Counting was set by hand here. Two faults mended afterwards (24 against 4 then): the gut was calmed against one's own newer plan, and "gather food" passed for seeing to the firewood since it puts wood away (`sees_to` in `goals.py`).
- The whole chain at once (`chain_check.py`, 2026-12-30; design and marks at the end of `docs/design/neighbours.md`): a past of kept and broken promises, a night's opinion (Opus), an answer with trust or not (Sonnet), a plan (Sonnet), and the day lived by code. Two pairs of pasts with equal totals: mended or soured, and
  brings wood but never food or the reverse, which no free count shows to the planner. 52 calls a pair, no judge, since deeds are measured. **Rehearsed with stand-ins only** (five of them, 10 of 10 as they should). Lesson: things sent to a worker in one packet share one life; copy before living.
- Mended or soured for real (4 Opus, 48 Sonnet, 2026-12-30; `lives/chain-2.txt`): **not passed**. Trust follows the past (counted on in 7 of 12 after *mended*, 0 of 12 after *soured*), the deed did not (3 more of 12, 6 asked). Sonnet notes such a promise as a gift ("give you wood") and the gut was calmed only by "put wood by the hearth", as my stand-in had it.
  Mended (`takes_on` in `goals.py`: who brings a thing takes on what lacks only that); the same plans lived again: +7 and +7, 22 of 24 fit, a hint and no pass. Lesson: stand-ins should answer in the form real models have used; look in older logs. Real plans there again leave people hungry beside a full larder, although `yields` and `comfort` are on in the village.
- **Wood or food for real: the whole chain passed** (4 Opus, 48 Sonnet, 2026-12-30; `lives/chain-3.txt`): counted on in 12 of 12 when the other always brought wood and 0 of 12 when never, fetched oneself in 4 and in 12, 20 of 24 fit (20 asked). Totals were equal and the last promise pointed the wrong way. The night's opinion carried it: the lines shown held one promise
  of wood, but 23 of 24 answers speak of three times or every time. The pattern was perfect, so easy. Mended or soured has not been passed with new answers.
- **Looking after oneself** (`CARE` in `villager.py`, `enough.py`, `enough_check.py`, 2026-12-30, plain code, off by default): **use `**CARE` in new work**, in place of `yields=(0.2, 0.6), comfort=True`. Why people went hungry beside a full larder: a goal gave way to hunger, but the part of its pull that makes up for the walk did not, so the farthest errand called loudest.
  Now that gives way too (`wholly`), goals give way from .1 to .4, a meal or a sleep once begun is finished, and whoever is called while setting out goes back to answer (`turns_back`). The 48 real chain plans: discomfort .166 to .089 and .147 to .080, deeds still follow trust; 24 years .067 to .048; storm .064 to .052, spring .216 to .116 (strong agent .168).
  The first try, meals alone, missed its mark (-.014 and -.006 of .03), and promises stood at 11 of 12 until `turns_back`; fresh years 11 of 12 against 9 the old way. Lesson: take pulls apart one by one before naming a cause, and check in the code whether a switch is on before blaming it.
- An ordinary winter (`ordinary_check.py`, 2026-12-30; design and marks at the end of `docs/design/neighbours.md`): the chain where nobody asks and no scene is set. A neighbour always brings one thing and never the other, so each life holds promises to count on and promises not to. The autumn is code, then all is real, Jev too. Trust reaches the deed
  even without a new plan, since whoever counts on a promise stops worrying about that thing. **Rehearsed with stand-ins only**: five of them, all as they should be. The real test would be 8 winters, about 80 Sonnet, 60 Opus and 160 Jev calls. Found on the way: Ada froze with boards in her arms because the *mill's* roof was worn; now a load is worth what it does for one's own
  things (`own_use`, in `CARE`). Lesson: with two houses, ask of every rule whose thing is meant.
- **The ordinary winter passed** (152 Sonnet, 58 Opus, 145 Jev, 2026-12-30; `lives/ordinary.txt`): counted on in 16 of 16 for what the neighbour always brings and 0 of 16 for what never comes; wood fetched oneself in 8 of 8 against 2 of 8; deed fits trust in 14 of 16; all alive. Nobody was asked for a plan. Easy in that the pattern was perfect. Sonnet was asked twice as often as reckoned,
  since a scripted neighbour never answers questions and people ask again. For one person and day 1.6 Sonnet, 0.6 Opus, 1.5 Jev. `lives/ordinary.jsonl` is sure to replay only at `84d6b46`.
- Grain is food (`counts_as` in the manifest, `will_do` in `mind.py`, 2026-12-30): whoever promised food and had only grain took it out and put it back for a day and broke the promise; now the world says what will do for what (`test_grain.py`).
- Trust does not tie one's hands (`puts_away`, in `CARE`, 2026-12-30): whoever counted on another's food no longer put away what was in his own arms (34 hours in one scene, now about 4), so nothing could be handed to him. Trust now calms the wish to fetch, not the wish to put away. "Fetched oneself" in `ordinary_check.py` had counted wood picked up before the promise; mended.
  Lesson: when a stand-in fails after a mending, look at whether the measure or the mind is wrong.
- Memory documents (`documents.py`, `Village(..., documents=True)`, 2026-12-30, off by default, in place of `impressions`; design in `docs/design/memory.md`, the owner's idea): one document about each person one knows, in seven sections, private to whoever remembers. Opus rewrites those of the people who had a part in the day, once a night, from the old one and the day; lines that hold stay word for word; code counts promises and checks what each line rests on.
  **Rehearsed with stand-ins only** (`documents_check.py`, 25 seconds): said on day 2, buried under 60 sentences, asked on day 20: right in 18 of 18 with a document written well, 0 of 18 with the last 14 things as before, but also 18 of 18 when the whole record is shown. Lesson: live shared days once, and replay only what differs.
- From a document to the deed (`agreed.py`, 2026-12-31, on with `documents=True`): a line under "how things stand" may carry *leave* (use these things of each other's) and *in place of* (her larder instead of mine: worries, skills and goals move there). They end with the line. Whoever speaks may set leave, only Opus *in place of*; code checks whose the thing is. What would change how one lives from now on is answered by Opus,
  who may sleep on it. **Rehearsed with stand-ins only** (`documents_check.py words`, 40 seconds): deeds 18 of 18 with good documents, agreed 0 of 6 without switches. By code over 4 years (`together`), living in one house was better for both (.04 against .07 to .09; alive 8 of 8 against 6 of 8), and the house left behind falls in. Two neighbours without any agreement both freeze in year 41, as before.
  Lesson: a body moved by hand in the middle of an act leaves the mind waiting for its end; watch one life before believing a count. Not built: projects and oneself.
- A first look at real documents (`documents_check.py look`, 28 Opus and 12 Sonnet calls, 2026-12-31; `lives/documents-look.txt`, `-2.txt`): Opus wrote true lines, took no question for a yes and struck what was taken back. Deeds fitted in 7 of 9; two misses came from my form (it could name the wrong one's larder, and code then threw the words away as well), one from my expectation. Mended, the three were right.
  "Leave the grain" cannot be carried out by either switch. Easy cases, no marks set. Lesson: let a form make the wrong answer impossible rather than refuse it, and never lose the words because a switch failed. `documents-look.jsonl` no longer replays.
- Leave with limits (`agreed.py`, 2026-12-31): what must stay ("only leave the grain") and for how many days. Code keeps to both, and stops a meal when only what must stay is left. **Rehearsed with stand-ins only** (`documents_check.py harder`, 25 seconds, 26 of 26 after allowing one minute's lag in two cases): limits, a "maybe", an offer one sleeps on. Neither log of the look replays now.
- The moment of temptation (`temptation.py`, `Village(..., talk=True, documents=True, tempted="steps")`, 2026-12-31, off by default; design and result at the end of `docs/design/neighbours.md`): when need is about to win over respect for what is another's, nothing is taken yet and Jev, Sonnet if unsure, or Opus if life is at stake
  decides as that person, by what they hold to: take it, ask first, go without. If one is dying and no answer comes, the gut wins. What was taken without leave is an open matter of one's own (tell, give back, keep quiet), known to talk, plans and the night, never to the owner. A plan that takes must say so. **Rehearsed with stand-ins only** (`temptation_check.py`, 10 seconds a year):
  values alone decide in 8 of 8, five fresh years 278 of 280 (273 before one measure was put right), 0.02 questions a day in ordinary lives. Several marks were changed after results were seen (listed there). Not known: whether real models let the person's values decide and not their own. First look: at most 8 Jev, 8 Sonnet, 4 Opus calls. Not built: success, being caught, locks, quarrels.
  Lessons: one year hid 19 failures in five others; and do not describe the test's own cases in the instructions to the judge.
- A first look at real answers to temptation (`temptation_check.py look`, 8 Jev, 5 Sonnet, 4 Opus, 2026-12-31; `lives/temptation-look.txt`): values change the answer, near death too (one asks, one takes, in both pairs); Sonnet and Opus never keep quiet and always mean to pay back; Jev's two odd answers came at .70 and .72. Amounts now say how long they last (`a_day_uses` in the profile).
  Living the answers on showed that whoever asked near death walked off before the yes; mended (`hopes`). Lesson: live the answers that real models give, not only those of the stand-ins.
- Hungry with an empty larder (`by_way`, in `CARE`, `starving_check.py`, 2026-12-31, plain code; end of `docs/design/hamlet.md`): people dropped fishing and walked about, some to death, since a river fills the larder but does not still hunger. Now a need passes its urgency on to the store that would meet it. 8 fresh years: 4 to 1 dead, 17 to 7 fed late, of 128 mornings;
  24 whole years and spring no worse; the storm day .005 worse (.052 to .057, ± .004), just at the limit (first reported as "the same", because the check had never switched it on). It steps aside while one is deciding to take or ask for another's food (`settling`). `temptation-look.jsonl` no longer replays; read the `.txt`. Lessons: a new pull competes with every other one, so rerun the scenes with two houses; and a check that changes a body by hand teaches the mind that the place did it.
- Three people or more (`SITES` in `neighbours.py`, `among` in `village.py`, `three_check.py`, 2026-12-31, plain code; end of `docs/design/safety.md`): up to five houses, lived in or empty, and Mara, who holds that nobody should go hungry beside a full larder. `Village(people=among(homes), homes=homes)`. As livable as with two (years 52 to 63), records right in 415 of 415 acts.
  New in the mind: whoever speaks of a third is told what they know of them, hearsay counts in the document about the person it names, leave only from the owner, one question of temptation at a time. **Rehearsed with stand-ins only.** Lesson: one more household needs its share of everything scarce, boards as well as wood, or the third one is what kills. Years 40 to 63 are used.
- Theft, danger: design in `docs/design/safety.md` (2026-12-31; the five choices are agreed: nobody dies by another's hand at first, wolves before fights, nobody is told the odds, no punishment by rule). Its step 5 is built too (below); next there is step 6, after two neighbours with minds.
- Noticing, doors and traces (`doors.py`, `doors_check.py`, `test_doors.py`, 2026-12-31, plain code, off by default; end of `docs/design/safety.md`): `Village(safety=True, people=among(homes, safety=True), homes=homes)`. Being seen is a chance in every minute, in the dark it is "somebody", doors can be barred, locked and forced, tracks lie in snow and mud, people meet on the road.
  In the mind signs are told together with a loss, and nobody is named. **The code check held 3 of 6 marks** (years 100 to 111, used now): if all steal all are worse off, an idler in the house is worse than living alone, guarding costs little. A hungry thief gains nothing (one who steals to save work gains a lot), a door loses a third less and not half, since boards to mend it run out, and two in one house lose 51% each where 50% was asked.
  Most is stolen by day from empty houses. **Judged again** on years 112 to 123 (used now), after firewood was let mend a door and mark 1 was asked of the thief who steals to save work: 1 and 3 hold (a door cuts the loss from 52 to 16), 4 fails (62%). Living under one roof protects little by itself; taking turns at home does (loss 15.5 to 6.3 on years 0 to 7) but costs 5 to 14% of waking hours,
  so that is for people to agree on. Lesson: ask who is home by day before thinking about the night.
- Wounds, contests, wolves (`wolves.py`, `wolves_check.py`, `test_wolves.py`, 2026-12-31, plain code, off by default; end of `docs/design/safety.md`): `Village(safety=True, wolves=True, ...)`. Mark 7 holds on years 124 to 147 (used now): alone a loss in 50.2% of attacks (only just), two together in 18%. Its numbers were set on years 0 to 11 until the difference was there.
  Living apart Tomas lost 3 of 12 winters with wolves and none without; together nobody did. Fighting them pays no better than letting them eat. Minds perceive wolves and blame no neighbour, but do nothing about them yet. Lesson: before a mark is judged, count how many cases there will be; 45 would have been luck.
- Worry, resolves and the fast moment (`worry.py`, `alarm.py`, `safety_check.py`, `test_alarm.py`, 2026-12-31; end of `docs/design/safety.md`; off by default): `Village(..., safety=True, heed="steps", talk=True, plans=True, documents=True, worry="steps")`. Losses, noises and wounds raise a worry that halves in two quiet days; by itself it only makes one see to the door, and plans read it.
  At night Sonnet (Opus after a wound) settles what one will do next time. When it comes, code stops everything and Jev answers within the minute; if it is unsure or silent, the resolve holds. Nobody is told the odds. **Rehearsed with stand-ins only**: 7 of 8 marks on years 148 to 155 (used now). Missed by a hair: discomfort +.0101 where .01 was allowed, one life in which a fight with wolves
  left three bites. A scripted thief takes 23 instead of 77 with a lock and calling out, 51 with the lock alone. .19 Jev and .11 slow calls per person and winter day. Lives with doors or wolves could be saved but not restored; mended. Seen, not mended: starving at the end of winter Tomas wandered with wood in his arms. Lesson: a body moved by hand in mid-act needs its "interrupted" event.
- A first look at it with real models (`safety_check.py look`, 12 Jev, 4 Sonnet, 4 Opus, 2026-12-31; `lives/safety-look.txt`): as expected in 9 of 12 moments and 7 of 8 nights. **Jev follows a resolve like an order**: badly wounded it goes at the wolves at .97, sure of itself. The nights are sensible and nearly always say when they would do otherwise ("if I am badly hurt, I back off"); asked with 8 more Jev calls (`safety_check.py heed`): **not passed**. It heeds what has just happened ("if he turns on me": .86) but not the state of her own body ("if I am badly hurt": goes at them at .93);
  with the exception as a part of its own it lets them be at .68. So now (`EXCEPT` in `alarm.py`, `safety_check.py unless`) the night names up to two exceptions per case from a short list (badly wounded, hurt this time, broken in, little food) with what to do then; code looks whether one is true, and Jev is told only what was settled for that.
  **Rehearsed with stand-ins only**: all seven marks, no harm on years 156 to 163 (used now). The eight nights of `safety-look.jsonl` no longer replay. **Passed with real models** (`safety_check.py except`, 2 Opus, 8 Jev; `lives/safety-except.txt`): Opus names sensible exceptions, and Jev does what was settled in 8 of 8, at .91 or more; badly wounded it no longer fights (.98). Two nights and one answer each. Lesson: an order given to the body is a minute old; a wound must stop that one too.
  Values reach the night, hardly the moment. Lesson: reading every question before the calls found two faults in the mind (a knock never reached Jev) that all marks had passed over.
- Meetings between people (`struggle.py`, `struggle_check.py`, `test_struggle.py`, 2026-12-31; "Step 5" at the end of `docs/design/safety.md`; off by default): `Village(..., safety=True, wolves=True, rough=True, worry="steps")`. People can stand in the doorway, take hold, take back, pull free and strike; nobody dies of it.
  By code on years 164 to 175 (used now) all four marks hold: seizing keeps 82% of what a bold thief would carry off before her eyes, two together 97%, striking no more (.38 a visit against .34). In the mind the fast moment has these acts, and a new case: one is held, kept in or struck. One answer covers the whole deed, but after a blow that shows one is asked again.
  Force is remembered as "harmed me", never as help. **Rehearsed with stand-ins only** (`safety_check.py hands`, a minute): all marks 8 of 8. Not known: what real models do, above all whether Jev lets values decide. Not built: helping a third person in a struggle that is not about one's own things. Lessons: the first scenes passed because the thief never had anything in their arms, so check that a scene contains what it is meant to test;
  and reading the questions whole again found what no mark had (one answer meant ten minutes of blows, and the thief was not told what they had just taken).
- A first look at meetings with real models (`safety_check.py handslook`, 12 Jev, 4 Opus, 2026-12-31; `lives/safety-hands.txt`): 9 of 12 moments and 4 of 4 nights as expected. Opus tells people apart clearly (one keeps her hands to herself after a blow, one stands in the doorway, one gives back, one strikes back). **Jev without a resolve is often unsure** (five of twelve below .6): values show weakly, a starving thief is seized like any other,
  and somebody badly wounded still takes hold. With a resolve it was never below .91. So let the night settle things before the first time, and let "the other looks starving or badly hurt" be an exception; neither is built. Seen, not mended: memory does not tell a grip that was tried from one that held.
- Settled beforehand (`forethought=True` with `worry="steps"`, 2026-12-31, off by default; end of `docs/design/safety.md`): in the first minutes of a life Opus settles once, from who somebody is, what they would do in each case; a later night replaces only the cases it is asked about. And two exceptions about the other one: they look in need, they look badly wounded (`signs` in the profile say what that look is).
  **Rehearsed with stand-ins only** (`safety_check.py before`, 50 seconds): all six marks 8 of 8. Seen, not mended: a theft stopped in time leaves no worry. Found on the way: snapshots lost two switches of `CARE`, so restored lives went another way; mended (`SWITCHES` in `controller.py`): a switch set on a nature after it is made must be listed there.
  Lesson: two columns that agree to the last digit are a sign that the switch is off, not a result.
- Settled beforehand with real models (`safety_check.py foresight`, 4 Opus, 8 Jev, 2026-12-31; `lives/safety-before.txt`): four of five marks, the fifth by half, so **not counted as passed**. Opus settles sensible things and all four people name a look; Jev does what was settled in 8 of 8 (.82 or more; before about .5 to .6), lets a starving thief be and no longer lets the badly wounded take hold.
  But Ada and the proud Ada both seize a thief and part only in the exceptions, and Tomas, held with her food in his arms, runs off with it, since Opus had pictured an attack when it settled "held"; unsettled he gave it back. (`lives/safety-before.jsonl` replays only at `38de9ba`.) Lesson: a resolve made for the wrong picture is worse than none, because Jev follows it like an order.
- Caught, or held for nothing (2026-12-31, part of `forethought=True`, plain code): "you have taken something of theirs without leave" is now an exception for being held, true as long as that matter is open; and a theft stopped in time worries the owner (.15), so that the night thinks about it. **Rehearsed with stand-ins only** (`safety_check.py before`, marks 7 to 11, 8 of 8 on each line).
  With real models (`safety_check.py foresight caught`, 2 Opus, 2 Jev; `lives/safety-caught.txt`): **not passed as set**, since only one of two names the exception. Tomas does and gives the food back (.99, before he ran); the one who gives way to nobody does not and strikes (.96), which fits him. One answer each. Lesson: three of five first scenes did not hold what they were meant to (night, a grip too weak, a check stricter than its mark); look at what happened before blaming the mind.
- **Two minds, built and rehearsed** (`ledger.py`, `two_minds_check.py`, `test_two_minds.py`, 2026-12-31; end of `docs/design/two-minds.md`; off by default): `Village(..., talk=True, documents=True, recalls=True, waits=True, **CARE)`. The ledger lays both heads' notes of each promise side by side; `recalls` tells whoever speaks or plans what was asked before and what was answered.
  **Rehearsed with stand-ins only** (3 minutes; years 89 kind and 94 hard, chosen by code): marks 0 to 4 fail exactly the stand-ins they should. Mark 5 fails even the good ones: keeping about five promises each costs .02 to .03 of comfort in a hard winter, and luck is .01; .04 was agreed on 2027-01-01. A hard winter would take about 62 to 80 Sonnet, 20 to 25 Opus and 77 to 115 Jev calls, perhaps twice that.
  Found and mended: two with gifts for each other walked past each other for days (`waits`), and an offer of food counted as the answer to a request for wood. Years 76 to 95 have been looked at in silence, only 89 and 94 lived with talk. Lesson: a script that stands still hides what two who move do to each other; and before a mark on comfort is set, measure what the good case costs and how much is luck.
- **A first real winter of two minds** (`two_minds_check.py look`, 130 Sonnet, 16 Opus, 80 Jev, 2027-01-01; `lives/two-minds-94.txt`): stopped at the Sonnet limit on day 41.5, less than half way. They bargain well (two measures of seed for a mended roof, or four armloads of wood), and both documents hold the same terms. But 41 of 58 sentences speak of the ruins or the boards, and most of the talk goes round one promise: Tomas went to search the ruins 13 times,
  and his mind told him each time that it was not done, since "be there" is kept only by meeting somebody. He confessed to it and lost Ada's trust. Mended since (next entry), except new plans after each sentence; also seen: a promise to *say* something can never be kept, one question was answered twice (Opus, then Sonnet, a minute apart), whoever speaks is not told what they themselves have just done, "if there are none" is no condition, villagers do not know that boards run out.
  Lesson: stand-ins only promised to bring things; real people promise to look, to tell and to think. Before blaming a character, check where the person was.
- Looking, telling, thinking it over (`Village(..., finds_out=True)`, 2027-01-01, plain code, off by default; use it with two minds): a promise can be to go and look (kept by having been there) or to tell (kept by the words), and can hang on how something looks when one gets there ("if there are none"). Whoever speaks or plans is told where they have been themselves, and what villagers know
  about the things that come up, such as that boards run out. Nobody answers twice while their own words are on the way. **Rehearsed with stand-ins only** (`two_minds_check.py seek`, two to three minutes): been there and told "it was not done" 0 of 26 against 19 of 19 without, walks to the ruins 5 a winter against 46, all older stand-ins as they should be. Calls do not fall.
  `two-minds-94` still replays. Lesson: build the stand-in so that it fails in the old way without the mending; then it stands for the real thing.
- **The same winter again with the mends** (`two_minds_check.py again`, 128 Sonnet, 26 Opus, 91 Jev, 2027-01-01; `lives/two-minds-94-again.txt`): the whole winter was lived, and the circle is gone (3 of 58 sentences on ruins or boards, before 41), but nobody promised to search, so the main mend was hardly tried. Ada did badly (.261 against .105 in silence), half of it from one promise:
  "sow the field in spring" came without a start time, so code sent her out at once and the seed was lost; and since code sees only what people do to each other, her own sowing never counted, and she walked to the field nine hours a day to the end of winter. Shown by code. Also: memories of the other's house are told as if fresh, some steps cannot be carried out (grain into the sack is fetched from the sack),
  and she hardly used the fire she was invited to. Mended since (next entry). Lesson: look at the nights; and stand-ins must also promise for a later season.
- A promise for later (`Village(..., exact=True)`, 2027-01-01, plain code, off by default; use it with two minds, together with `finds_out`): a promise says when it begins ("when season is spring"), one's own work keeps it, what could not be done rests for six hours, what one remembers of a place is told with its age, steps can be carried out, and leave "when I have none of my own" looks at how much there is
  (an empty hearth had counted as a hearth, so Ada never used the fire she was invited to). **Rehearsed with stand-ins only** (`two_minds_check.py spring`, four minutes): all marks on years 89 and 94; sown in winter 0 of 8 against 4 of 4 without, on the road 2.9 hours a day against 8.0, no cost in comfort. `seek` holds too, after one count was mended; of the older stand-ins one ("kept from it") asked one question twice, where none is allowed. Both real winters still replay.
  Not known: whether real models fill in `begins` rightly. Lesson: all marks held in the first trial while she took fish out of the larder and put it back for five hours a day, looking for grain; look at what the days were spent on even when the marks hold.
- **The same winter a third time, with `exact`** (`two_minds_check.py exact`, 121 Sonnet, 18 Opus, 93 Jev, 2027-01-01; `lives/two-minds-94-exact.txt`): the mend works: all seven things meant for later were noted so by both heads, nobody sowed in winter, Ada 3.3 hours a day on the road as in silence. Discomfort .043 worse than in silence (.088 before; .04 allowed). But she froze at the end beside a neighbour who had asked her in:
  her plan spared his hearth just when she had no wood, "leave me twelve wood" also forbade sitting at his burning fire, "I'll go" led to no deed, and "fetch wood" knows only the forest. Mended since, all but the last (next entry). Lesson: take a cause out by hand and live it again before believing it; behind the first stood a second.
- The way to his fire (`Village(..., invited=True)`, 2027-01-01, plain code, off by default; use it with two minds, together with `exact`): whoever has leave to use a thing may be beside it even when all the wood left is to stay (`beside` in the manifest), sparing what one has leave to use gives way to need, "I'll go" makes one go (`goes` in `talk.py`), and who sits down by a fire stays until warm.
  **Rehearsed with stand-ins only** (`two_minds_check.py fireside`, three minutes): marks K to N hold. The real winter lived on from his invitation: discomfort .35 against .77, better in 8 of 8. Not known: whether real models fill in `goes`. Lessons: that she goes is not yet that it helps, so look at the hours afterwards; workers of a pool start anew, so a switch set in `main` does not reach them.
- Wood from elsewhere, and looking again (`resourceful=True` on `Life` and `Village`, `goals.py`, `wood_check.py`, 2027-01-01, plain code, off by default; use it with two minds, together with `invited`): any skill that gathers something may gather it from every other thing one knows that gives the same by the same act (never one's own stores or what is somebody else's), nearest first, and a source last seen
  bare is looked at again after a day, then after two, four and at most eight if nothing changed. **No model called.** Marks R and S hold, P and Q each miss one of two parts (the first load 10 hours sooner where 12 was asked; 14% fewer loads where 20 was asked). Fresh years 176 to 187 (used now): Ada's winters .080 to .048, all from four hard ones, and 281 wood left against 160; on years 0 to 7 no change. Older marks A to D and K to N hold with it, G and H not (2 of 12 lives):
  a larder gives fresh food before grain and nobody can say what they want out of it, so with fish in it grain is never put by; an old fault, mended since (next entry).
  The end of the third real winter is no better for it: by then there is too little wood anywhere. Lesson: before setting a mark on a difference, see what happens without the switch; the gut did much of it by itself.
- Saying what one wants out of a store (`says_which=True` on `Village`, 2027-01-01, plain code, off by default; use it with two minds): a verb that says `"choose": true` lets a command name what will do, best first (`CONTRACT.md`), and steps for a promise do so; and an empty seed sack no longer hides the grain in the larder. **Rehearsed with stand-ins only** (`which_check.py`, half a minute, years 188 and 189, used now):
  grain promised with fish in the larder is kept in 10 of 10 against 0 of 10, and F to J hold with all switches. The gut and the skills still name nothing. Lesson: the scene built for one fault failed for another; look at why it fails without the mending, not only that it does.
- **The same winter a fourth time, with every mend** (`two_minds_check.py mended`, 184 Sonnet, 25 Opus, 142 Jev, 2027-01-01; `lives/two-minds-94-mended.txt`): discomfort .072 (third winter .129), both alive, and the two shared a fire on the worst day. But nine silent winters from the same evening run from .058 to .123 (.099 on average), so one life proves little: **luck moves a winter by about .02**; compare with several silent ones, never with one.
  New fault: Tomas said four times "I'm off for the wood now" and did not go: he had seen both places bare that afternoon, so `resourceful` let him wait a day although a storm had passed; he was cold or tired; and nobody tells the one who speaks what held them back, so he promised the same again. The fourth time he did lay wood by her hearth in time, while she was out, and it counted as broken, since only handing it over keeps *give*. Failed promises also set off talk and plans (34 plans, 82 sentences). Not mended yet.
  Lesson: what the stronger mind has decided should outweigh a waiting time set by code.
- Doing what one has just said (`Village(..., sees_through=True)`, 2027-01-01, plain code, off by default; use it with two minds, with all the switches above): what is laid in somebody's store is given to them, seen or not; whoever speaks or plans is told what kept them from what they said; "I'm off to X" ends the waiting for X and outweighs small needs; one talk leads to one plan, at its end.
  **Rehearsed with stand-ins only** (`through_check.py`, one to two minutes each part; years 190 and 191, used now): off to the wood within an hour 9 of 10 against 3, kept in both heads 9 against 1, the same promise again 2 times against 5, a second plan for one talk 0 against 38. On the real last day every armful laid in time counts (4 of 4 against 0), though the mark asked for 5 of 5 and he was late once. Plans do not fall in the hard year, since people begin more talks. Older marks hold with every switch on but one (a stand-in asked again two days after a no).
  Lesson: a mark that holds without the mending too tests nothing, and that happened twice here; look at the column without the switch first.
- **The same winter a fifth time, with `sees_through`** (`two_minds_check.py fifth`, 134 Sonnet, 35 Opus, 122 Jev, 2027-01-01; `lives/two-minds-94-fifth.txt`): stopped at the Opus limit on day 45 of 48. **They decided to live together**: whoever's roof fails first moves in with the other; Tomas did on day 39. Lived on by code, the last three days cost .05 to .10 after he moved in and .23 to .39 from just before,
  better in 8 of 8, since one fire burns instead of two. Whole winter about .064 (nine silent ones .099 on average, .058 to .123). `sees_through` was hardly tried: nobody searched for wood in vain, and nobody had a broken promise to explain. New faults, not mended: wood he puts on the shared fire is told to her as "less than you had left" (8 times), and "share my hearth tonight" is kept by arriving, so before the move no wood was saved.
  Lessons: what lasts is answered by Opus, so two who agree on much need about 50 Opus calls a winter; and a copy of a life must be a deep one (`plain` is not).
- Sharing a fire and an evening (`shares=True` on `Village`, 2027-01-01, plain code, off by default; use it with two minds, with all the switches above): wood that went into a fire which burns there is told as that and is no loss where there is leave (`into` in the contract); a promise to be somewhere says for how many hours (`stays_hours`), one stays unless a need is great, and sleeps or eats there by leave;
  what one slept through is not held against the other (`unaware`). **Rehearsed with stand-ins only** (`shares_check.py`, one to two minutes each part; years 192 and 193, used now): unexplained losses 0 a life against 6 to 13, a real theft still noticed 8 of 8, three nights together 87 hours of fire against 110. One mark missed in its control half (5 of 10 linger even without it, 3 allowed). Not known: whether real models fill in `stays_hours`.
  Lesson: a length on a promise does nothing by itself; look at what pulls the person away minute by minute, and read the sentences the other is told.
- **A hard winter in another year** (`two_minds_check.py fresh`, year 198, all switches, 109 Sonnet, 12 Opus, 94 Jev, 2027-01-01; `lives/two-minds-198.txt`): lived to the end, every promise that fell due kept, discomfort .085 (nine silent ones .060 to .112, .090 on average). `shares` was not tried: nobody promised an evening. New fault, not mended: **she stood beside him and did not ask**. With the forest bare and her hearth empty she was at the river with Tomas for 137 and 226 minutes on two days,
  he had 20 wood, and she said nothing until a dripping roof made her plan. A goal with no step left is no news for two days, and meeting somebody who could help brings nothing to mind. By code, asking then would have taken her last days from .34 to .17 and from .56 to .17, at no cost to him. Also: a limit like "if my roof gets bad" became leave in her head and none in his.
  Lesson: look for what is *not* said, by listing when two are together while one is in need; the record of what was said cannot show it.
- Speaking up (`speaks_up=True` on `Village`, 2027-01-01, plain code, off by default; use it with two minds, with all the switches above): whoever is short of something important and knows no source any more (`at_a_loss` in `goals.py`; not merely dark, or not got round to) thinks at once, and has it in mind when somebody they know stands before them; whether they ask stays with the model. **Rehearsed with stand-ins only** (`speaks_check.py`, one to two minutes each part; years 214 to 217, used now):
  from day 44.5 of year 198 she asks at the first chance in 10 of 10 against 0, discomfort .146 against .301. Calls rise by 13% (52% at first, on two years; then mended and judged on two others). Not known: whether a real Sonnet asks, since Ada likes to manage by herself. Lessons: a step that only clears the hands, and the hope that something has grown back, are no way; and a trigger on "half is gone" fires again and again near zero.
- **Does she ask?** (`speaks_check.py live 1|2`, the end of year 198 twice, 60 Sonnet, 2 Opus, 41 Jev, 2027-01-02; `lives/speaks-198-1.txt`, `-2.txt`): yes, in both, at the first meeting, and she offers something for it; Tomas gives wood in one and his fire in the other. Both stopped at the Sonnet limit (day 45.6 and 47.0), since real people need about three times the calls of stand-ins. New fault, not mended: she came freezing to his
  burning fire and turned back into the storm twice, because `comfort.py` remembers what a place costs in a kind of weather and not whether a fire burned there. Taken out by hand: frozen to nothing 0 of 6 against 5 of 6. Lesson: what is learned about a place must say what state the place was in.
- What state a place was in (`by_state=True` on `Life` and `Village`, 2027-01-02, plain code, off by default; use it with two minds, with all the switches above): `comfort.py` remembers what a place costs together with whether something there helped just by being near (a burning fire; the world says so in `beside` or `into`). What it said about one place no longer counts for a decision made in another: every module reads what the others published a minute ago, so she
  turned round on his doorstep by the pull from out in the storm. And when one's own bed is a hard way off and the other's is right here, that comes up before them (`harsh`, with `speaks_up`); with leave it will do. **Rehearsed with stand-ins only** (`state_check.py`, one to three minutes each part; years 218 to 233, used now): the real night of day 46 frozen to nothing 0 of 10 against 9; hard years 224 and 225 alive 24 of 24 against 20; 12 whole years the same on average.
  One mark half missed: after the yes she still sometimes sleeps in her cold house. Lessons: with two causes the first mending can pass its mark and hide the second, so look at a fresh scene; and weighing one pull more heavily only sent her to the next one (river instead of bed), while asking solved it.
- Next for the mind: other real winters and years (from 234 on; 194 to 213 were looked at in silence), with every switch, about 50 Opus calls each and silent ones beside it. Design and marks in `docs/design/two-minds.md` (choices agreed 2026-12-30). Memory documents (`docs/design/memory.md`) have had a first look with real models, no test yet. The owner's principle: big decisions such as living together are for Sonnet and Opus, not to be designed in code; code only keeps what holds, brings it back, and offers a few general controls. Measured for it: they meet about twice a day in winter by chance, mostly at the river. Unclear patterns (two out of three) and reasons given are untested. The same step up later for other people's words. Then ask for another real year.
- The mind keeps time in minutes, whatever the tick (2026-12-27). Still assumed: where a world gives
  positions, one unit of distance is one minute's walk (`minutes_to` in `mind.py`).
- Interviewing a copy of a mind is not built.
- The router (`router.py`) has two judges: hand-set rules (default) and Jev. Compared 2026-12-26
  (table in README): Jev kept more lives alive than the rules as set, but rules allowed to think
  more often did better still, with fewer thoughts. So Jev has not earned its place as router
  yet. This world may be too simple to need it: the lowest need alone tells crisis from calm.
- Opus is used when a mistake would be grave.
- Jev does not choose actions yet.
- No sleep or sense of self.

Known failure: when the orchard goes empty, every actor starves (10 of 10, in 1.1 to 1.7 days),
although a hand-written policy lives 60 days on the other food by resting more. Keep this as a
regression test. Two single lives with thinking (rules, Sonnet and Opus), so a hint and no more:
one died after 1.6 days, against 1.2 for the same life on gut alone; the other was alive and
healing after 3.2 days when it reached the Opus limit, having worked out "eat at the thornbush only when
hungry, then rest". Both first took the thornbush for nearly empty: pain cuts meals there to about
4 minutes, and memory does not record that the actor left because it hurt.

## Build order (proposed)
1. Done: the toy world and the mind are behind the contract; old lives came out identical.
2. Done: run controller, several actors, model calls side by side.
3. Done: router and all four tiers, and Jev compared with the rules. Jev choosing actions is not
   built.
4. Goals and skills, including the path down.
5. A second, very different world, early. It is the real test of the contract.
6. Beliefs and sleep, then self, others and speech.

## Decided
- The five choices at the end of `CONTRACT.md`.
- Tick-based worlds first, where we control the clock. The world can wait for a model, and the
  owner can pause it to watch, above all with many actors. Real-time worlds come later, if ever.
- Use the full range of models, not one model for every slow role.
- Use the strongest model more, even where it does not pay yet: it will keep getting better (2026-12-28). "opus" in the code is that
  role; `MINDSIM_STRONGEST` puts another model in it. Later, compare Fable there.
- Reasoning models run through Claude Code on the owner's subscription, no API key.
- Jev before Laya, because it is stronger untrained. Laya is later trained on the actor's life.
- Body, drives, mood, learned value and the clock stay in plain code.
- Social meaning (promises, insults, debts, friendship) lives only in minds. The world carries what
  was done and said; each mind keeps its own reading. `docs/design/broken-promise.md` traces one
  example event through a draft design for human-like minds; `four-events.md` tests that design on
  four more and revises it. Of these, only concerns and
  first forms of restraint and belief are built.

## Open
- First larger experiment: the platform diagram says trade and prices among about 20 agents;
  the work so far studies one mind. Proposed: one mind first, with a contract that allows many.
- The first agent diagram includes human actors; earlier notes said all actors are AI.

## Calling Sonnet or Opus
`models.py` does this; use it rather than calling directly. It runs `claude -p --safe-mode` from
an empty directory with an allowlisted environment, so no API key or session setting leaks in.
- Do NOT use --bare: it ignores the subscription login.
- Tested with `claude-sonnet-5-6` and `claude-opus-5-6`. Both answer in about 2 to 8 seconds.
- Claude Code still shows the model the account's email. Date, folder and machine are hidden by
  environment variables found by inspecting version 2.1.358; recheck after upgrades.
- Subscription limits are shared with the owner's normal Claude use. Start with one actor for 2
  simulated days and report calls per day before running batches.

## Calling Jev
Also in `models.py`. Works; about 0.3 seconds a call. The key is in env `TYPESAFE_API_KEY`, never
in code. `python models.py jev` checks access.
- Pinned to `jev-1.14.0`, not an alias. `jev-1.16.0` also exists.
- Yes/no questions use the `noul` type, whose answer is a probability. Ask several at once.
- Up to 255 options per choice. Sample from the probabilities with the actor's seeded RNG.

## Replay
Hosted models are not reproducible. Every call is logged with its full request and reply, keyed by
actor, request hash and occurrence number. Same seed + same log = same life. One log per life.

## Names
Decided 2026-12-26: models see real names ("orchard", "thornbush") and may use common sense about
them. Before, names were invented. The cost: avoiding thorns no longer shows that the creature
learned it. In the first life with real names, Sonnet looked for shelter in the ruin because of
its name. If an experiment must separate learning from prior knowledge, rename the places for it.
