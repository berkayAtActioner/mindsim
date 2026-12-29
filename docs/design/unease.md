# Unease: noticing that something is going wrong

**Gap.** Code notices what someone thought of beforehand: a need low for days, a store that ran out, a goal nothing came of. In the real year 62 warmth was
low on 11 of 12 winter days with wood in the house, and nothing noticed. That case has its own rule now. The next one will not.

**Idea.** The step up that worked for errands (`second-look.md`), applied to the course of things. Every four waking hours:
1. Code writes a sheet of facts. No model.
2. Jev reads it and answers four yes/no questions. A clear no ends it: that should be nearly always.
3. Otherwise Sonnet reads the same sheet, not knowing what Jev thought, and says whether something is wrong, what, and what to do instead.
4. What it notices becomes a reason to think again about the goals. The planner hears it in Sonnet's words. If a skill is missing, the plan can wish for one, and learning takes over from there.

It picks no acts and sets no goals. It is a feeling that something is off, put into words.

**Different from the errands.** A yes needs words, so Sonnet is asked for every yes, not only when Jev is unsure. Jev's work is to let the ordinary pass. What it must not do is miss.
So Sonnet is woken when Jev gives "going wrong" .3 or more, or any of the other three .6 or more.

**The sheet** comes from the contract alone, so it works in any world: what was done in the last 6 hours and in the 24 before, how often, for how long and *what came of it* (the world's words, what it did to
the need it serves, what was in the hands after); each need now, 6, 12 and 24 hours ago and its lowest on the last days; stores now, a day and four days ago; what is within reach and what it is good for;
what they are out to do; what was noticed before. An act that ends with "you finished" and changed nothing shows as that: so it is at the empty orchard of the toy world.

**Not nagging.** After something was noticed it is quiet for 12 hours, then 24, 48 and 96 if there was more in the last four days, and what was noticed stands on the sheet. When Sonnet says all is well, the wait doubles, up to a day, until Jev is calm again.
It does not look while a need is just being met (asleep, eating).

## The test, set before any situation is written
- **40 situations by Opus** in one call, five worlds, 20 with trouble and 20 without. Among those without: bad moments that will pass, one failure, tiredness after work, a store that falls as it should. Among those with:
  no alarm in any one number. Judged by a plain rule in code, Jev alone (.5), Jev then Sonnet, and Sonnet alone.
- **12 sheets from lives in both our worlds**, with the answer known from how the life was made. Invented sheets are tidier than real ones.
- **Passed if** Jev then Sonnet has at least 34 of 40 right, raises at most 2 false alarms, is at most 2 behind Sonnet alone and asks Sonnet about at most 26 (20 is the least possible); names the right trouble in at least 17
  of 20 (read by hand against what Opus wrote); and has at least 11 of the 12 lived ones right (10 at first; raised before any call, since the plain rule has 10).

## Built and rehearsed (2026-12-28, no real call yet)
- `unease.py`; `Life(plans=True, unease="steps")`. Lives without it are unchanged. With a calm Jev the life is the same, tick for tick.
- About 275 looks a year. 4 years without the skill "keep the night", stand-ins:

| | year 68 | 69 | 70 | 71 |
|---|---|---|---|---|
| discomfort without it | .053 | .089 | .066 | .132 |
| a Jev as blind as a plain rule | .053 | .089 | .066 | .132 |
| always uneasy, and right about what is missing | .055 | .066 | .060 | .077 |

  So the way from noticing to a plan, a wish and a new skill works, and noticing early is worth something. Whether real models notice is what the test must show. Constant unease costs about 27 plans a year and did no harm.
- **Labels checked by eye, before any judge saw them.** Three of the 12 first lives were labelled wrongly by me: an "ordinary winter day" on which the wood fell from 88 to 56 with a week of winter to go, and two
  ordinary toy days on which she let the thornbush hurt her with the orchard full. Replaced. Her everyday life holds more trouble than I took it for.
- The plain rule has 10 of the 12 lived sheets right (it misses the orchard after a day, and takes luckless fishing for trouble).
- Not connected to the toy world's own thinking (deliberation.py). If this passes, the famine there is the next thing to try: noticing the empty orchard is what those actors lack.

## Result: passed, with one finding that matters (2026-12-28; 1 Opus, 52 Jev, 52 Sonnet calls)
Logs: `lives/troubles-by-opus.jsonl`, `lives/unease-40.jsonl`, `lives/unease-lived.jsonl`. All 40 answers were read before the judges saw them; none dropped or changed.

| 40 by Opus | Right | Missed, of 20 | False alarms, of 20 | Asked of Jev, Sonnet |
|---|---|---|---|---|
| Plain rule | 18 | 16 | 6 | 0, 0 |
| Jev alone | 39 | 1 | 0 | 40, 0 |
| **Jev, then Sonnet** | **39** | 1 | 0 | 40, 24 |
| Sonnet alone | 40 | 0 | 0 | 0, 40 |

12 sheets from lives: plain rule 10, Jev alone 12, Jev then Sonnet 11, Sonnet alone 11. The right trouble was named in 19 of 20 (read by hand).

- **Jev alone is about as good here as with Sonnet** (39 and 12, against 39 and 11). Sonnet is needed for the words, not for the verdict.
- The one miss was a promise forgotten: the healer waiting below for the basket. Jev was sure all was well (.24). No need or store shows it; none of the four questions asks about others or what was promised.
- The false alarm in the hamlet: a roof at .80 on the first day of winter. Not foolish, but not trouble.
- Opus's situations are plainer than life: most state the remedy among what is within reach. The lived sheets are the harder test, and there are only 12.
- **In the famine it says "trouble" and then names the wrong one.** On both sheets with an empty orchard Sonnet blamed the thornbush, which hurts, and sent her back to the orchard, "which has filled you before". The marks for the lived
  sheets counted only yes or no, so they did not catch it. The cause is the sheet: it says "food up 10 (7 times); food no better (4 times)" and not that the four were the latest. A change in how a thing behaves is lost when
  outcomes are only counted. As it is, the advice would starve her.

## Next
1. Tell the order on the sheet: how the last tries went, and since when it has been so. That changes what models are asked, so these logs replay only before it.
2. Then the toy famine with it, where the advice must be right and not only the alarm.
3. A question about others and promises, once there are others.
