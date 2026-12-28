# Design: nightly reflection

Draft, 2026-12-28. The owner took the three choices at the end as proposed. Built so far: the part that counts
whether a lesson holds (`lessons.py`), which passed test 1. Test 2 is passed too. The whole of it is built
(`diary.py`, `reflection.py`) and tested with stand-ins. Test 3 is half done: see below.

## What is missing
Ada's gut learns what places are worth, and each plan is told what happened since the last one. After that one
reading the account is gone. Nothing she lives through becomes something she *knows*: in autumn she plans with the same
nine notes on life here (her lore) that she had in spring, even where her own year has shown one to be wrong.

Reflection turns days into a few lasting lessons. It looks back; planning looks ahead. It never picks acts, sets goals
or changes the gut. Lessons reach her only through what the next plan is told.

## The idea: separate what is true from what to do
Rules of thumb failed because code judged advice by how she felt soon after. "Rest more" feels bad for days
and then saves a life. Whether advice was good can take a season to show, and other things change meanwhile.

Whether a *fact* is true can be counted. So each lesson has two parts:

| Part | Example | Who judges it |
|---|---|---|
| **What I expect** | "When it is autumn, the ruins hold fewer than 1 board" | Code, by counting |
| **What I make of it** | "Fetch boards in spring and summer" | A model only, when it plans or at the year's end |

The first part uses the conditions goals already have (a sense, how a thing looks, an amount above or below a level),
and says within how many days it should show. Each time the condition holds and she is where she can see the outcome,
code adds a hit or a miss. How she feels is never counted. Advice falls with the fact it stands on.

## A night, step by step
1. **The account (code, every night).** Where the hours went, what rose and fell, what was fetched and what became of it.
   Ordinary days are merged: "days 5 to 11: as usual".
2. **Is it worth a thought? (code)** Any of these:
   - **A plan's expectation failed.** When a model sets goals it also says what it expects, such as "20 food in the
     larder by day 36". Code compares.
   - **Steady waste.** At least half of some load came to nothing over 4 days, twice or more.
   - **A close call.** Health fell far, or a need reached a new low.
   - **A season ended.** Reflection comes just before the plan for the next one.
3. **If so, one question to a model.** It gets the account, the lore, and the lessons with their counts. It may add up to
   two lessons, reword or drop some, or say **"nothing new"**, which should be a common answer.
4. **Checks (code).** A lesson must name the days that show it, and those days must be in the account. It must
   be countable, and not repeat one she has. At most 10 are kept.

Sonnet answers. Opus does after a close call and at the end of the year.

## Which nights: what a trial showed
Tried on 8 lives with today's code and 8 with the code from before the full-hands fix, no model called:
- **"Unlike the days before" is the wrong test.** With a strict limit it picked 2 to 5 nights in 48, with a loose one 12 to
  20. But of the 31 strict ones, 22 were the woodpile or the seed changing, such as stacking, harvest and the first fires of
  winter. Those are news only to someone without a plan. Hence expectations.
- **Steady waste never stands out**, because every day is alike. Its own check found the dropped loads in all 8 old
  lives, first between day 4 and day 39, and raised no alarm in the 8 new ones.

I expect 6 to 10 calls a year, besides the 10 to 14 for planning. That is a guess until expectations exist. Cap: 12.

## How a lesson lives
- **New:** "seen once". Plans are told so. One night can never make her sure.
- **Counted:** plans see "held 5 of 6 times", not a verdict.
- **Dropped by code**, by what it claims. "Always" falls at the second failure. "Mostly" falls when it has failed more often
  than it held, over at least 8 occasions. (First plan: one rule for both, at 3 occasions. It could not see that one
  summer storm breaks "only in winter", and it dropped true lessons after three unlucky tries.)
- **Never tested:** kept, marked as such, and the first to go when the list is full.
- **Against the lore:** both are shown side by side. Lore is what she was told; a lesson is what she saw.

## What it cannot do
- **Repair the mind.** She could have noticed that boards get lost, but no lesson would have made her hands hold on to
  them. Such findings go on a list for us, as with `review.py`.
- **Learn what never happens twice.** With one winter a year, a lesson about winter gets one test a year.
- **Prove it was experience.** Models know farming. Requiring days as evidence helps; it does not settle it.

## How to test it, cheapest first
Each step can stop the work.
1. **Can code tell true from false? (no calls)** Write 10 true and 10 false lessons by hand and live 16 years. Stop if more
   than 1 in 10 true ones is dropped, or fewer than 8 in 10 false ones that were tested at least 3 times.
   **Passed 2026-12-28**: 0 of 145 true ones dropped, and 111 of 111 false ones tested often enough. But 49 false ones were
   not settled in a year: what happens once a year, or in a place she no longer visits, stays open.
2. **Would perfect lessons help? (about 25 calls)** One real year with good hand-written lessons and the same year
   without, each set of goals then lived with 8 seeds. If the best lessons we can write do not help, a model's will not
   either, and reflection is not worth building in this world.
   **Passed 2026-12-28** (22 calls, year 96): discomfort .141 without and .112 with four lessons, better for all 8 seeds, and
   7 calls instead of 15. Models followed the lessons to the letter, so a wrong one would do harm. One pair of answers.
3. **Does it find good ones? (about 25 calls)** One real year with reflection. Read every lesson against what really
   happened, then hand them to a new life in another year.
   **First half done 2026-12-28** (year 97, 18 calls): eight lessons, all resting on real numbers; five true, three with a
   wrong cause or half the story. Three true ones were refused by a check that was too strict, now corrected. No lesson
   was about the lost seed, the biggest loss of the year. 
   **Second half done 2026-12-28** (year 98, 20 calls), **not passed**: discomfort -.012 where .02 was asked, and no difference in
   other years. Her lessons say what happened, seldom how much is enough. See README.

Step 2 is one year against one year, so only a large difference means anything.

**A limit of the hamlet:** it lasts one year, and lessons pay off mostly in the next. Handing them to a new life
stands in for that. If step 3 works, the world should get a second year.

## Built differently
- Lessons may speak of whole days and of needs, as facts ("the day's food lowest is above 30"). Otherwise "8 food is enough"
  could not be counted. Code still does not judge advice by how she feels.
- Ordinary days are not merged; each is one line, and at most 12 are shown.
- Disproved lessons are remembered, shown at night, and refused if they come back.
- "Seen once" is told as "not tested yet": only days after the lesson count.

- When a season turns, code also shows what each store went through and what was never needed (added after test 3 failed).

## Test 3 again, with the season account
**First half passed 2026-12-28** (year 99, 15 calls): three of five lessons say how much is enough.
**Second half not passed** (year 62, 38 calls): +.001 where -.02 was asked. The life without lessons learned as much by day 12, and
aimed lower than the amounts handed on. Within a year reflection may help; across years, lessons in this form do not. See README.

## Next to the human mind
- **Alike:** memory is reworked during sleep, surprising events are kept better than ordinary ones, and routine days blur
  into one.
- **Different:** people do not count misses. They notice what fits what they believe, which is part of what
  makes them who they are. Ada would be a fairer judge of her beliefs than any person. For human-like minds we
  may later want her to miss some of the misses, more so for beliefs close to her heart (`broken-promise.md`).

## Choices for the owner
1. **Only countable lessons?** Proposed: yes. It shuts out "I was happier when I worked less", which may matter
   once there are other people. Loosen it then.
2. **May a lesson reach the gut directly?** Proposed: no, only through plans. Rules of thumb took the direct way and
   could kill.
3. **Fair judge, or human bias?** Proposed: fair first, since bias can only be studied against something that works.
