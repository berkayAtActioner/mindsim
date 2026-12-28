# How good is Ada?
2026-12-28. Built (`yardstick.py`), rehearsed, and two real days lived.

## What a level is
Not one number. Three things:
1. **Quality against cost.** The gut at 0, a strong model that decides every act at 100: how far up is Ada, and for how many calls?
2. **A profile of abilities**, on the same situations for all: noticing, planning, coping, learning, using it elsewhere. From more than one world. Not built.
3. **Change over a life.** The strong agent costs the same in year three as in year one. Ada should need fewer calls and live no worse. Not tested.

The strong agent is a reference, not the ceiling: it can be bad at some of this, and it brings knowledge from its training. None of this
says whether a mind is human-like.

## The comparison
- A life runs to a telling moment and is saved. From there the gut, Ada and the agent each live one day. Then the ordinary Ada finishes the year in every branch.
- The agent takes the place of `Executive` only. Memory, beliefs and body go on, so Ada knows afterwards what was done.
- It is told what she senses, remembers and wants, and what a villager knows. It orders up to ten acts at a time and says when to be woken.
- It is favoured: thinking takes one minute, and it is told that being very low counts most. Ada is not told that.
- Ada and the gut live the day 8 times with different luck, the agent once. The rest of the year is lived 8 times for all.
- Ada's goals are the ones a model really set in an earlier year 62 (`lives/goals-62.json`), so she needs no calls.

## What the rehearsal showed, without any model
A stand-in with plain rules ("careful": fire, food, sleep, else wait) took the agent's place.

| Discomfort | spring, day 1: that day | to year's end | leaves, day 35 | to year's end | storm, day 44 | to year's end |
|---|---|---|---|---|---|---|
| Gut | .074 | .135 | .023 | .117 | .150 | .122 |
| Ada | .340 | .116 | .283 | .124 | .110 | .133 |
| Careful | .056 | .127 | .050 | .123 | .056 | .112 |

- **One day's comfort rewards laziness.** On most days doing little beats Ada. Read the second number too.
- **One day hardly moves the year.** The errors there are about as large as the differences. Only spring is clear: Ada's hard first day pays off against the gut.
  So a day in the agent's hands measures care in the moment, and planning only a little. Planning needs a longer stretch: a winter would be about 300 calls.
- **Ada's drive before winter looks wasted.** She goes hungry and tired on day 35 for a fuller larder, with no clear gain after. Her goals pull too hard there.
- **The storm has room for care**: warmth fell to 36 with Ada, 22 with the gut, 100 with plain rules.
- The day of the harvest was dropped: all fared alike. `yardstick.py scan` tries every day of a year.

## Two real days with Opus (8 calls)
`lives/yardstick-storm.jsonl` (6 calls), `lives/yardstick-spring.jsonl` (2). One day each, so hints.

| Discomfort | storm: that day | to year's end | spring: that day | to year's end |
|---|---|---|---|---|
| Gut | .150 | .122 | .074 | .135 |
| Ada | .110 | .133 | .340 | .116 |
| Opus | .081 | .127 | .263 | .122 |
| Careful | .055 | .112 | .056 | .127 |

- **Storm:** Ada is at 59 (± 18) between her gut and Opus. Opus did worse than plain rules: it went out fishing before the storm, and twice
  the fire went out while it waited or slept. It learned from that in its notes ("goes out within hours, so relight every 4 h or so").
- **Spring:** Opus sowed and fished much as Ada does, less harshly. By the year's end there is no clear difference between them; both beat the gut.
- **This was not yet a heavy agent.** It ordered hours of acts at a time and was asked only 6 times and twice. The instructions tell it to be sparing, and
  nothing told it that the fire had gone out, which Ada's gut sees at once. So 100 on this scale is "Opus asked now and then", not the best that thinking can do.
- It shows what the layers are for: thinking makes a sound plan, but something fast has to watch the fire.
- Correction: the stand-in first relit the fire by its remaining fuel, which nobody can see. With only what can be seen it does as well (.055, before .056).

## Next
A truly heavy agent: woken whenever something within reach changes its look, only a few acts an answer, and no advice to be sparing. About 25 to 40 calls a day.
Always show "careful" beside it: if plain rules do as well, the lesson is about Ada's gut and not about thinking.
