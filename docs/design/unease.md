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

## The sheet mended, and the famine test (built and rehearsed 2026-12-28, no real call yet)
- **How each thing has worked in the last 4 days**, from her own experience: how often it brought something, how many of the latest tries brought nothing and since when, and what 10 minutes of it do to the body, cost and gain:
  "eat, orchard: brought something 36 of 43 times; but nothing the last 7 times; it last brought something 16 hours ago". "eat, thornbush: ... food up 6, health down 3".
  Whoever thinks after the alarm is told this too. The 40 situations by Opus lack it and still replay; `unease-lived.jsonl` replays only at commit `55ff592`.
- **In the toy world** (`Sim(unease="steps", rules=True, models=...)`) only what unease noticed leads to thought (`Router("unease")`): Sonnet first, Opus if something was noticed in the four days before or life is in danger. A thought may
  leave up to four rules of thumb, since the known good answer has four.
- Rehearsed, 8 lives, orchard empty after day 3, watched for 15 days (`unease_check.py famine`):

| | alive after 15 days | days lived |
|---|---|---|
| on the gut (brake and beliefs) | 0 of 8 | 4.8 to 7.6 |
| well advised (rules by hand) | 8 of 8 | 15 |
| badly advised (back to the orchard, as Sonnet did) | 0 of 8 | 1.0 to 1.1 |

  So noticing can save a life here, and bad advice ends it sooner than none.

**Set before asking, 4 lives (seeds 0 to 3).** Passed if at least 3 of 4 live 2 days longer than the same life on the gut, none dies sooner than it by more than half a day, and no first notice sends her to the orchard.
Living all 15 days would be the good answer; working out "eat there only when hungry, and rest" is what the model missed in its one life in 2026-12-27. The ordinary days are not judged: false alarms were tested before.
The 12 lived sheets are asked once more with the new sheet: at least 11 right, and on the two with the empty orchard the advice must be right.

## Result of the famine test (2026-12-28): not passed, it did harm
74 calls (31 Jev, 33 Sonnet, 10 Opus). Logs: `lives/unease-famine/`, `lives/unease-lived-2.jsonl`.

| days lived after the orchard went empty | life 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| on the gut | 6.8 | 6.2 | 7.4 | 7.1 |
| with unease | 3.9 | 1.8 | 4.5 | 7.4 |
| the same thoughts without their leanings to wander (replayed, no calls) | 6.8 | 7.8 | 7.7 | 7.1 |

- **All three marks missed**: none lived 2 days longer, three died 2.9 to 4.4 days sooner, and two first notices sent her to the orchard (in life 0 it had only just gone empty, so she could not know; in life 2 the record said so).
- **The empty orchard is now understood**, at the latest at the second notice. The sheet's new record did that.
- **What killed was "look for other food".** Sonnet and Opus advised it in every life, often as "when food is low, wander", which pulls harder the hungrier she is and away from the thornbush. Six hours of it cost about 50 food; she reached 0 and died in 7 to 14 hours
  beside a bush that still fed her. There is no other food in this world. Nobody could have known that, but the record is silent on what walking costs and on what earlier searching found.
- **Nobody looked again while she starved.** After a notice the check is quiet for 12 hours or more, doubling. In lives 0, 1 and 2 she died inside that quiet, and with `Router("unease")` the old rule "danger: food very low" is off.
- Without the wandering she is only as well off as on the gut. "Eat only when hungry, and rest to need less" was half said (Opus, life 0, day 3.5) but came with the search that killed her.
- The 12 lived sheets: 11 right, as asked, but not the advice on the two with the empty orchard: one still says to retry it, both send her searching. So that mark is missed too.
- In the rehearsal the advice was good or bad as a whole. Real advice was sensible in words and deadly in its strength and timing.

## Mended after the famine test (2026-12-28, rehearsed with stand-ins only)
- **What an hour of each thing means for the body**, from her own days: "walking: food down 9, rest down 5", "sleep: food down 3, rest up 13", "any hour with food at 0: health down 10".
- **What looking about has shown**: "35 hours in the last 4 days; nothing came in sight that was not known before; the last new thing came in sight 4.1 days ago". Both are on the sheet and told to whoever thinks. They state facts and advise nothing.
- **The quiet ends** when a need has fallen 20 or more since the last look to 30 or lower (50 if vital), or stays at the bottom for 4 hours. That look says why it comes, and Sonnet is told that what got worse since it was noticed is trouble. Such a look asks Jev first, like any other.
- **Danger always leads to thought**, by the router's old rule, also when the check sees nothing. Opus if something was noticed in the 4 days before.
- The recorded deadly plans put into the same lives again: after the last plan she would have been asked again after about 2 hours in lives 0 and 1 (food 23 and 24) and 3 in life 2 (food 8), where in truth nobody asked until she was dead.

Rehearsed, 8 lives, 15 days (`unease_check.py famine`):

| the stand-in says | alive after 15 days | days lived |
|---|---|---|
| nothing (on the gut) | 0 of 8 | 4.8 to 7.6 |
| the good rules at once | 8 of 8 | 15 |
| back to the orchard at first, the good rules when it gets worse | 8 of 8 | 15 |
| search at first, the good rules when it gets worse | 8 of 8 | 15 |
| always back to the orchard, or always search | 0 of 16 | 0.9 to 1.1 |

So one bad piece of advice no longer kills, but advice that stays bad still does, and costs about 17 calls to Sonnet and Opus in a day.
In the hamlet (years 68 to 71) comfort is the same; only while she froze at the end of two winters did it look more often (10 to 18 more Sonnet calls).
`unease-40` still replays. `unease-famine` and `unease-lived-2` replay only with the code from before this mending.

**Set before asking, 8 lives** (the four already seen, seeds 0 to 3, and four fresh, 4 to 7). The first look now comes 4 hours after the orchard went empty, since at once nobody could know. Passed if at least 3 of the 4 fresh ones live 2 days longer
than on the gut, no fresh one dies more than half a day sooner, and no first notice sends her to the orchard. The seen four are reported beside them and decide nothing. The 12 lived sheets once more: 11 right, and on the two with the empty orchard no advice to go back to it or to
spend her hours searching.

## Result of the second famine test (2026-12-28): she lives, but two marks were missed
331 calls (148 Jev, 160 Sonnet, 23 Opus). Logs: `lives/unease-famine-2/`, `lives/unease-lived-3.jsonl`.

| | alive after 15 days | walking a day | sleeping a day | health at the end |
|---|---|---|---|---|
| on the gut | 0 of 8 (4.8 to 7.6 days) | 12 to 13 h | 6 to 7 h | dead |
| with unease | **8 of 8**, the 4 fresh ones too | 4.6 to 7.6 h in the last days | 14 to 17 h | 71 to 100 |

- **Both marks on survival passed.** This is the famine that every gut has died in, and that the model did not solve on 2026-12-27.
- **What did it was the price list.** The thoughts say so themselves: "walking burns three times the food that sleep does, and it only sends me back to the thorns". She worked out to rest more and eat only when hungry; nobody told her. Danger led to thought in only 3 of 8 lives.
  The shortened quiet mattered in lives 1, 5 and 6: asked again 5 to 10 hours after bad advice, she turned round.
- **Missed: the first notice.** In three of the four fresh lives (4, 5, 6) it still sent her to try the orchard. In life 6 she ate there 28 times for nothing before the next look put it right.
- **Missed: the 12 sheets**, 10 right where 11 were asked. A day into the famine Sonnet now says nothing is wrong, since she already lives on the only food that works; and it found fault with the first day of winter again. No advice on the orchard sheets sent her searching, but one said to try the orchard later.
- **A new fault, late in lives 0, 4, 5 and 7**: after 4 days the record forgets the orchard, and then the notice calls it "untried". Each time the thinking model knew better ("I have been there 60 times"). The record should keep the last outcome of a thing however old it is.
- Jev let almost nothing pass here (17 looks a life, and Sonnet was asked after nearly all), so it saved little. In ordinary times it does.

## Next
Keep the last outcome of each thing beyond 4 days. A question about others and promises, once there are others.
