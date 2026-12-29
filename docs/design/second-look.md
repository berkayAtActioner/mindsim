# A second look at errands
2026-12-28. Built (`second_look.py`), rehearsed, and Jev asked once (66 calls).

## Why
Nothing in the mind used Jev, though a judgement that takes a third of a second and costs almost nothing should have a place. A small judgement that is needed often and depends on
meaning is what it is for. A known failure to start with: Ada goes fishing in storms, when nobody catches anything.

## How
- She sets out at once. The judge looks while she takes the first steps. On a no she turns round and leaves that thing alone for two hours, or until conditions change. An extreme need overrides it.
- Looked at: errands of five minutes' walk or more. Not: eating, sleeping, lighting a fire, or bringing home what is in her hands. About 170 looks a year.
- **Code** knows what she has lived: how often this brought something in conditions like these, and what being out costs her body now.
- **Jev** gets the same facts in words, and three questions: is it likely to work, would it do serious harm, can it wait? No: if it will hardly work (below .3), or does harm (.6) and can wait (.5).
  These lines were set before asking it.

## The test
1. 28 errands from four worlds (hamlet, blocks with monsters, a moon station, a town), 14 good and 14 not, what is right set down beforehand by common sense. Neither judge was built for most of them.
2. The storm day, 8 times, with a stand-in that always knows as the ceiling.
3. Whole years, to see that it does no harm.

| Without calls | errands right | held back rightly / wrongly | storm day | 8 years |
|---|---|---|---|---|
| No second look | 14 of 28 | 0 / 0 | .059 | .056 |
| Code | 18 of 28 | 4 of 14 / 0 of 14 | .040 (-.019 ± .008) | .056 |
| One who always knows | | | .039 | .056 |

- **Over a year there is nothing to win**, even for one who always knows: she sets out to fish in a storm only 3 to 6 times. Do not judge Jev by that.
- On the storm day code does as well as can be (but see below: not because of the storm). What it cannot do is judge what it has never lived. That is what Jev has to show.
- The first form of the code judge refused to fish on a clear day after three failures in storms. Tries now count by how alike conditions were.

## What would count as success
Errands: clearly more than 18 of 28, with at most 2 of the 14 good ones held back. Storm day: no worse than code. Years: no harm.

## What Jev did (66 calls; `lives/second-look-errands.jsonl`, `lives/second-look-storm/`)
28 answers one after the other took under 5 seconds.

| | errands right | held back rightly / wrongly | storm day |
|---|---|---|---|
| Code | 18 of 28 | 4 / 0 | .040 (± .004) |
| Jev | 21 of 28 | 8 / 1 | .039 (± .010) |
| No if either says no (worked out afterwards) | 23 of 28 | 10 / 1 | |

- **Not passed as set.** 21 is not clearly more than 18: Jev alone was right 6 times, code alone 3 times, which can be chance.
- They fail differently. Jev was right on 17 of 20 in the worlds nobody built for (code 12): wrong tool, unripe wheat, rain on the washing, an empty battery. In the hamlet it got 4 of 8 (code 6).
- Its misses: a bakery at 23:40 on a Sunday (works .72), a visit at three in the morning (.55), fishing in a storm (.41). For the solar storm it saw the harm (.73) but my line "and it can wait"
  let her go. In the hamlet, three failures in storms put it off fishing on a clear day, the same mistake as the first form of the code.
- **The storm day tests less than it seemed.** In all 38 questions her last six tries at the river had failed, under clear skies. Jev said no for that (works .07 to .18, before the storm
  too), not for the weather; the code judge has the same record. So this day shows that giving up on a bad river helps, not that anyone understood the storm.
- A fault in what Jev is told: only the last six tries. Six failures in a row happen by chance in a poor winter. It should be told how often it worked in conditions like these.

## The combined judge (`second_look="both"`, built and rehearsed)
- Code judges where she has lived enough of the like (three tries' worth in each of the present conditions) or already sees harm.
  At first many clear days made the first storm count as familiar, and Jev was not asked: 3 bad errands caught a year, not 8. Jev judges what is new to her.
- Jev is told how often the errand worked in conditions like these and in others, not the last six tries. "Can it wait?" became "would they be worse off not going?", and grave
  harm holds her back unless they would. "jev" stays as it was, so its 66 answers replay.
- Rehearsed with one who always knows in Jev's place, 8 years: winter .038 to .033 (.032 if she is asked about everything), the year .056 to .055; about 73 calls a year instead of 178 looks.
  In two poor years code held her back 45 times, and one of them ended with little food (1.8). Watch that.
- New errands: 40 in five worlds (a ship in the ice, a Roman harbour, the sea floor, islands in the sky, a salt caravan), 20 good and 20 not, written by Opus in one call
  (`lives/errands-by-opus.jsonl`) after the judge was finished. They come in pairs that differ in one telling fact: the same well, with and without a rope. All 40 answers were read before
  Jev saw any, and none dropped. Code gets 20 of 40, like a coin.
- **Set before asking:** passed with at least 32 of 40 right and at most 3 of the 20 good ones held back.

## What Jev did with the 40 (38 calls, under 6 seconds; `lives/second-look-errands-2.jsonl`)
**Not passed: 29 of 40, where 32 was asked.** So no years were lived with it. Code alone 20.
- It let every good errand it was asked about go (19 of 19). The one good errand stopped was stopped by code, for tiredness.
- It let 10 of 20 bad ones go. Most need one inference from a fact: no rope at the well, forty minutes of air for an hour's work, a fish seen through the window of a "dry" room.
- **It ranks well; the line was wrong.** Taking a good and a bad errand at random, "works" is higher for the good one in 93% of pairs (88% in the first 28). But bad ones often get .35 to .65, above
  my line of .3.
- **It knows when it does not know.** Of the two sets together (66 answers), where "works" lay between .3 and .7 and she was let go: 20 answers, 12 wrong. All others: 46, 5 wrong. The band
  was drawn after seeing the answers, so it needs new errands to count.
- "Needed" sorts these 40 even better (96%), but do not decide by it: the good ones here were nearly all urgent. Ordinary useful work is not, and she would stay in bed.

## The step up (`second_look="steps"`, built and rehearsed, no real call yet)
Code judges what she has lived often. Jev judges the rest. Sonnet is asked when Jev would let her go but is unsure ("works" between .3 and .7) or sees serious harm.
- A clear no from Jev stands. Of 33 good errands it judged, Jev stopped one, so a second opinion there would buy little.
- Sonnet gets the same facts and is not told that Jev was asked or what it thought, so its view is its own.
- Code no longer says no to errands she has not lived: in the last test it stopped a good one for tiredness, blind to what it was for.
- She keeps walking while she is judged, so a slow answer costs a few steps, not a wait.
- Rehearsed, 8 years, with a Jev that is unsure in every storm and all winter and a Sonnet that knows: 175 looks, 72 calls to Jev and 21 to Sonnet a year; food unharmed (6.9 against 6.6), comfort the same (.056).

**The test, set before the errands exist.** Opus writes 40 new ones, told this time that urgency must not give the answer away: half of the good ones ordinary with no hurry, half of the bad ones badly
wanted (`WRITE_ORDINARY`). Code, Jev alone, Jev then Sonnet, and Sonnet alone judge all of them, from one log (at most 80 calls). Passed if Jev then Sonnet
- has at least 34 of 40 right and stops at most 2 of the 20 good ones,
- is at most 2 behind Sonnet alone, and
- asks Sonnet about at most 20 of the 40.

If Sonnet alone does no better than Jev alone, stepping up buys nothing, whatever the marks say.

## Result: passed (2026-12-28; 1 Opus, 40 Jev, 40 Sonnet calls; `lives/errands-by-opus-2.jsonl`, `lives/second-look-steps.jsonl`)
All 40 answers by Opus were read before the judges saw them; none dropped or changed.

| | Right, of 40 | Good ones stopped | Bad ones let go | Asked of Jev, Sonnet |
|---|---|---|---|---|
| Code alone | 21 | 0 | 19 | 0, 0 |
| Jev alone | 32 | 0 | 8 | 40, 0 |
| **Jev, then Sonnet** | **38** | 0 | 2 | 40, 7 |
| Sonnet alone | 40 | 0 | 0 | 0, 40 |

- **Jev's doubt is real.** The band was fixed beforehand this time: of 7 unsure answers 6 were wrong, of 33 sure ones 2. Seven Sonnet calls bought six of the eight points between Jev and Sonnet.
- What it misses, it misses while sure: a scraper in a cave that a bear went into (.74), and looking through a guest's trunk (.81). The second *would* work; it is not hers to do. None of the three
  questions asks whether it is right to do, so Jev could not say. That is a gap in the questions, not in Jev alone.
- "Needed" sorted the last set at 96% and this one at 54%, which is chance: urgency had given the answer away there. Right not to have decided by it.
- Limits: 40 errands, each with a clear answer. Sonnet got all of them, so the set cannot tell Sonnet from Opus. Labels and Sonnet come from related models. Nothing here says that a life gets better.

## Next
- A fourth question for Jev: is it theirs to do, would others mind? It needs new errands, and matters once there are other people.
- Whole years with it only show that it does no harm; the hamlet has few bad errands. A richer world would show the gain.
- The same step up (cheap judge, its doubt, a dearer judge) for other choices: noticing that something is going wrong, and what other people's words mean.
