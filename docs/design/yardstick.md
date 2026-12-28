# How good is Ada?
2026-12-28. Built (`yardstick.py`), rehearsed, and two real days lived by each of two agents.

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

## The heavy agent
Now the default; the light one above stays as `--light`, so its two days still replay.
- At most three acts an answer, each at most four times in a row. The light one could order ten, each twenty times.
- Woken whenever something it can see changes: the sky, the light, or the look of a thing where it is, such as the fire going out. What it does itself is no news.
- No advice to be sparing. It is asked to weigh the next hours, the night and the rest of the year.
- With plain rules in its place it asks 64 to 74 times a day, one act at a time. Opus needed 18 and 7.
- The errors printed to the year's end leave out that the agent lives its day only once. The same plain rules with slightly other timing moved spring from .127 to .117. So do not
  read differences of about .01 there, whatever the error says.

## Two real days with the heavy agent (25 calls)
`lives/yardstick-heavy-storm.jsonl` (18 calls), `lives/yardstick-heavy-spring.jsonl` (7). Lived once each.

| Discomfort | storm: that day | to year's end | spring: that day | to year's end |
|---|---|---|---|---|
| Gut | .150 | .122 | .074 | .135 |
| Ada | .110 | .133 | .340 | .116 |
| Light Opus | .081 | .127 | .263 | .122 |
| Heavy Opus | **.030** | .100 | .168 | .113 |
| Careful, best of its forms | .055 | .112 | .052 | .117 |

- **Storm: Ada is at 34 (± 10)** between her gut and this agent. It is the first to beat plain rules there. It went home as the storm broke, and once it knew how long a fire
  lasts it fed it *before* it went out. Ada and the plain rules only act once it is cold.
- **Spring: the same kind of work for half the discomfort.** It sowed, fished and mended the roof, but ate as soon as it was half hungry (food never below 46, Ada's 23).
  Ada spends about as long at work and lets food and rest fall to about 25 and 36 first. To the year's end no clear difference.
- **Being woken at the right moment was worth more than being asked often**: the light agent had the same model and knowledge, and was asked 6 times in the storm, not 18.
- Cost: about 12 calls a day, so some 600 a year if all days were like these, against about 20 for Ada.
- Not quite fair to Ada: the agent is told that being very low counts most. She is not.

What Ada seemed to lack (the second was wrong, see below) is not planning: **looking after herself while she works**, and **acting before a known thing runs out**. Both could be cheap code.

## Both tried in code (no calls)
`python care_check.py`. Both are plain code, off by default, and say nothing about fires or larders.

**Goals give way to needs** (`Life(yields=(0.2, 0.6))`, in `goals.py`). A goal loses its pull as a bodily need goes from 20 to 60% short, but only if something known
can meet that need now: with an empty larder she still goes fishing. It works.

| Discomfort, 12 unused years (32 to 43) | goals by hand | a model's goals |
|---|---|---|
| Before | .116 | .088 |
| Giving way from 0.35 to 0.75 | .103 | .083 |
| Giving way from 0.2 to 0.6 | **.087** (-.029 ± .003) | **.073** (-.015 ± .003) |

All lived, and kept their seed; stores ended about as full. The first spring day went from .340 to .223 (Opus: .168), and to the year's end from .116 to .100.

**Keeping things going** (`Life(upkeep=True)`, `upkeep.py`). It learns how long what one does lasts, and does it again before the end. It does harm: in years 20 to 31 discomfort
went from .097 to .136 with a model's goals, and winter from .075 to .222, because the wood ran out. That is with a reserve (only while the store is enough for ten more times). Only
where a need had really suffered: still slightly worse (+.005 ± .002, 8 years). Opus could afford it: four days of the year were left and the stack was full. So whether to keep
a fire going is a question of supply until spring, which is planning. The module stays, off, for worlds where the means are not short.

**The storm was misread.** It did not improve (.110 to .120, within chance). Her fire is not the trouble: with nothing pressing she strolls out into the storm, and stands about there while
warmth falls from 100 to 50. Look at the day itself before naming a cause.

## Idle time (`comfort.py`, no calls)
`Life(comfort=True)`, off by default. She learns from her body how fast each need gets worse, at each spot and under way, in each kind of condition (all that the senses tell but
for what the hands hold). That cost comes off idle pulls only: strolling, staying put, going to look at something. One who idles in a bad spot is drawn to a better one,
if she knows it in these very conditions and it is worth the way there. Conditions not met before are judged by the most similar.

| Discomfort | storm: that day | to year's end | spring: that day | to year's end |
|---|---|---|---|---|
| Ada as she was | .110 | .133 | .340 | .116 |
| Goals give way | .120 | .111 | .223 | .100 |
| And no idling in harm | **.064** (± .004) | .073 | .216 | .077 |
| Heavy Opus (then Ada as she was) | .030 | .100 | .168 | .113 |

Do not compare the year's end with Opus: after its day the old Ada took over. For these days she had taken in how weather feels all year, without acting on it.
12 unused years (56 to 67), against goals that give way: .089 to .073 (± .003) with goals by hand, .071 to .062 (± .002) with a model's; winter .068 to .041 and .058 to .039.

The first form looked good over the years (-.006, -.009) and was bad in the storm (.213): she left home, where the fire had gone out, for a ruin that had felt fine in
fair weather. So look at hard days beside averages; a gain on most days can hide harm on the worst.

## Next
In the storm she still goes fishing three times, though nobody catches anything then: errands do not count what the weather costs, nor learn that it spoils the catch.
Always show "careful" beside the agent: if plain rules do as well, the lesson is about Ada's gut and not about thinking.
