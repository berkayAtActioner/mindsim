# Two neighbours

Design, 2026-12-28. The owner agreed to the five choices at the end. **Built: the world (step 1), memory of people, mine and theirs, and open matters (step 2), whether something matters (step 3, test 4 passed), and talk (step 4, rehearsed only).** Results at the end. It takes the first step from one mind to several: two people in
separate houses who can see, hear, help, ask, refuse and take. It builds on `broken-promise.md` and
`four-events.md` (what social events should mean to a mind) and on step 2 of `hamlet.md` (other people).

## What it is for
To find out what a mind needs in order to live among others: remembering *who* did what, waiting for
something promised, deciding whether words matter, and answering. The hamlet is the place to try it. None of
the mind's parts may know that they are in the hamlet.

Not the aim yet: trade, prices, 20 people, or a believable drama.

## Where we stand
Checked in the code, and by letting two or three copies of Ada share today's hamlet for a year:

| | Today |
|---|---|
| Clock, separate minds and dice, model calls side by side, snapshots | Work with several actors |
| Two people harvesting one field | The hamlet crashes (5 of 8 different runs with company): an act is not checked again when it ends |
| Order in which people are listed | Changes a life slightly (in 1 of 4 years tried), which the contract forbids |
| Seeing and hearing | In the contract (`saw`, `heard`), sent by no world |
| Speaking | The contract calls it a second channel. Only one module can send commands, so nobody could speak while walking |
| Being spoken to | The planner takes the first word as a reason to think, then ignores all others for four days |
| Whose things are whose | Unknown. The gut goes by kind, so it would eat from any stocked larder |
| Another person | Would be a thing without a use, and so be forgotten at once |

## Part 1: the world (plain code)
A second world, `Neighbours`, made from the hamlet. The hamlet itself does not change, so old lives still replay.

**Two houses.** Each has its own bed, hearth, larder, seed sack and roof. River, well, wood, hill and cottage are
shared. The two differ, so that there is a reason to deal with each other:

| | Ada's house | The mill |
|---|---|---|
| Near | the field, which only she has seed for | the river, 3 minutes |
| Has plenty of | grain, in a good year | fish |
| Lacks | time in autumn, when harvest, nuts and wood come together | a sound roof, and any store of grain |

**What a person can sense of another**, only when both are in the same place:
- A `thing` of kind `person`, with what is visible: what they are doing, what they carry, and how they look
  ("shivering", "thin", "hurt"). Never their needs as numbers, their goals or their thoughts.
- `saw`: they came, left, or did something. `heard`: words, and to whom.
- Out of sight, nothing. Tracks of what happened are found, not announced: a larder is simply emptier than it was.

**New acts:**
- `say`, with `to` and `words`. It takes no time from the body, and everyone in the place hears it.
- `give` what one carries to a person in the same place.
- `take out`: fill the arms from a larder or a woodpile. Without it nobody could bring food to anyone.
- Everything else already works on another's things: mending their roof, stacking their wood, eating their food.

**Names.** Each person's own things keep their short names ("larder"); the other's are "the mill's larder". That
says where it is, not that taking from it is wrong. It also keeps Ada's skills usable as they are.

**Ties.** All see the same moment. Who acts first within a minute is drawn by lot, so nobody is always first. An act is checked again when it ends;
if it can no longer be done it ends as `failed`, "there is nothing left to cut".

*Decided earlier and kept:* the world knows nothing of promises, theft or friendship.

## Part 2: knowing people (plain code)
A new module, `People`. Persons are kept apart from things, because a thing is known by its kind and a person is not.
For each person it holds:

| | Example | Kept by |
|---|---|---|
| Last seen | at the river, this morning, fishing, looked cold | code |
| Dealings | "day 12: gave me fish", "day 14: took food out of my larder", "day 15: said no" | code, from `saw`, `heard` and what she did herself |
| Sums | what went each way; words kept and not kept | code |
| View | "Kind, but promises more than he does." | a model, at night, at most one step a day: slightly, clearly or deeply |

**Mine and theirs.** A profile says which things are the person's own. The gut is held back from the rest by default.
How firmly must be found out: sparing at 0.5 or more was seen to hold even against strong hunger, and here someone starving should be able to
break through. So stealing is possible, it is a failure of
restraint in one mind, and what the owner makes of it is up to the owner.

**Conscience** (added 2026-12-28 after a question from the owner: do the models not have morals of their own?). They do, but no model is asked when she
eats. Code picks nearly every act, and code has no morals unless we build them in. People are alike in this: one does not weigh
each time whether to eat a neighbour's bread; it does not come up. So there are three layers:
1. **Habit** (code, always): what is not hers does not draw her. This is the restraint above.
2. **Temptation** (Jev, then Sonnet if Jev is unsure, Opus if life is at stake): when need is so strong that it would win over the restraint, nothing is taken yet.
   The question goes up: take it, ask first, or go without? Whoever answers is told what she holds to be right (from her profile), her need, what the
   other has, and what is between them. Here the models' own sense of right and wrong does come in. If she is about to die and no answer has come, the gut wins.
3. **Afterwards:** what she took is noted among her dealings, and that the owner does not know. It is an open matter of her own: tell, give back, or keep quiet.

The owner's side is separate: a larder emptier than it was, perhaps someone seen nearby, and a judgement about who and why. And later, others who hear of it.

*A caution:* the morals of a model are the model's and not the person's. Two people with different values would both turn out as decent as Sonnet. The values must stand
in the profile, and a test must show that they change the answer: the same temptation, for someone who holds property sacred and for someone who holds that nobody should go
hungry beside a full larder.

**Going to someone** needs no new kind of option in the gut. A goal may name a person, and the person is then looked for
where last seen, and next at their house. Without such a goal nobody walks to anybody.

## Part 3: open matters (plain code, words from a model once)
The most important missing piece according to both earlier designs. An open matter is anything unfinished between her and
someone:

    {"with": "tomas", "kind": "promised to me", "what": "help mend the roof", "by": day 14 at dusk,
     "sure": "fairly", "settled if": {"saw": {"by": "tomas", "did": "mend", "target": "roof"}}}

- **Four kinds:** promised to me, promised by me, asked and not answered, a debt either way.
- **It is made** when words that contain one are understood (part 4), by one side or by both, and the two versions may differ.
- **It settles** when code sees the condition come true. If the condition cannot be written so that code can check it, Jev
  is asked at the due time whether it was met, going by the dealings.
- **It lapses** when the time passes. Code then raises an event of the mind's own: "Tomas did not come". The world said nothing,
  because nothing happened. This is what the check for trouble missed in its test (the healer's basket).
- What she promised herself is told to whoever sets her goals, with the hours it will take.

## Part 4: does it matter, and what do I say?
Every word and every visible act raises one quick question: ignore it, react, or think? It comes often, its answer depends on meaning, and
most answers are "ignore". So the pattern that passed for errands is used again:

| | Who | Example |
|---|---|---|
| Plainly routine | code | he walks past as he does each morning |
| Is it meant for me? Does it touch something I care about, or an open matter? Must I answer now? | Jev, a third of a second | "Your chimney looks loose." |
| Jev is unsure | Sonnet, with the same facts, not told what Jev thought | "Must be nice, having all that wood." |
| A short standard answer | code: greet, thank, yes, no, "not now" | "Morning!" |
| Words with content: ask, offer, refuse with a reason, accuse, explain | Sonnet | |
| Something central is at stake: a broken trust, a large favour, sending someone away in winter | Opus | |

**Each speaks from their own mind.** One call writes one utterance for one person, from only what that person knows. Never one call
for a whole conversation: a model that knows both sides lets them understand each other too well.

**A talk** costs a minute of simulated time per utterance and both stand still. It ends when one has nothing to add, when a need is
urgent, or after six utterances. Afterwards each mind, separately, writes down what was agreed as open matters. That is one more
call each, only if Jev finds that something was agreed.

**In the mind's code:** a second list, `speech`, is handed to the world beside `commands`. The module for talk writes it, and the one that
moves the body is untouched.

## Part 5: feelings
Left for a design of its own, after parts 1 to 4 work. Until then a lapse changes trust and what comes to mind, and nothing more. The cost of
waiting: a difference between two people can then only come through words in a prompt, and Sonnet's good sense may wash it out. The main
test below would show that, and it would be the strongest reason to build feelings.

## The people
Ada, as she is, and **Tomas** at the mill: 24, a newcomer who wants to belong and to be useful, feels fast and recovers fast. He was written for
`four-events.md`, before this world. His profile still needs what Ada's has: own things, skills and beliefs. It is written before
any test event, and not changed afterwards.

## How we test it
Comfort cannot be the measure: two people who ignore each other could be comfortable.

1. **The world** (no calls). One person alone in it lives as before. Nothing is made or lost when two trade or compete. Listing people in
   another order gives the same lives. Nothing that one mind does not sense ever appears in its state or in a question to a model.
2. **There is something to gain** (no calls). With hand-written policies over 12 years: each can survive alone, and two who help each
   other do clearly better, by at least .02 in discomfort for *both*. If not, the world is changed before any mind is judged in it.
3. **Memory and open matters** (no calls). A scripted neighbour keeps some promises, breaks some and takes food twice. Everything seen is recorded
   correctly, every promise settles or lapses at the right time, and what was not seen is not known.
4. **Does it matter?** (about 90 calls). 40 words and acts from several worlds, written by Opus, their labels checked by eye before any judge sees them.
   Passed if Jev with Sonnet gets 34 right, beats a plain rule by 6, and misses at most 2 of those that needed an answer.
5. **The past must matter** (the main test, about 150 calls, and as many again for the control). The same broken promise, from one saved moment, in four forms: Ada or Tomas is let down, by
   someone who has so far kept their word or not. Six runs of each. Then the one who broke it asks for help.
   - *Predictions, written now:* after a good past they ask what happened; after a bad one they arrange to manage alone. Asked for help
     later, they agree more often after a good past. Tomas asks sooner than Ada.
   - *Passed if* Opus names the right past in at least 18 of 24 runs. By chance that happens about once in 90 times. It is shown only what
     they chose, from a fixed list (asked why, kept away, managed alone, agreed, refused, wanted something in return), and not their words: "you let me
     down before" would give the past away without showing that it changed anything.
   - *Control:* the same with the memory of people taken out. Opus should then be right about half the time. If it does better, something leaks.
6. **Five days together** (calls counted first, then asked for). No pass mark. We read the days with `day_view.py`, for both side by side.

## What I expect to go wrong
- **Too nice.** Models tend to agree, help and forgive. Two of them may make a village without a single refusal. What works
  against it: whoever answers is told the hours a promise costs, what else is planned, and the sums between them. We count refusals and
  broken promises. If there are none in five days, that is a finding about the models and not a success.
- **Talk without end.** Talk feeds talk. Hence the limit of six, standard answers from code, and a pause after each talk.
- **Hardening.** After one lapse she avoids him, never hears the reason and trusts him ever less. It is human, but with two people it
  ends all dealings. Confidence should fade slowly towards the middle, and we watch for it.
- **Fitting the story.** I know which event is coming. That is why the predictions stand here, and why test 4 uses other worlds.
- **Things seen long ago.** A person moves. "At the river" is stale within the hour, and this trap has caught us before.

## What it costs
Per person and day, guessed until a rehearsal has counted: 10 to 40 questions to Jev, 5 to 15 to Sonnet if they talk twice, and rarely one to Opus.
A year for two would be 500 to 1,500 Sonnet calls, too many for a shared subscription. So we run single days and seasons from a saved moment.
Because people only sense who is near, cost grows with meetings and not with the number of people. That matters for 20.

## In other worlds
- **Minecraft and engines:** other players are things that are seen, chat is `heard`, and chests make "mine and theirs" a real question. Parts 2 to 4 stay as they are;
  only the adapter must say what is visible.
- **A human as one of the actors:** whoever speaks the contract can stand where a mind stands. The scripted neighbour of test 3 already does.
  A person typing could do the same later.
- **Three and more:** overhearing and reputation come from `heard` with others in `to`, and from people talking about people. The first
  needs nothing new. The second needs a source on each thing known ("Ada told me").

## Order of building
1. `Neighbours`, with tests 1 and 2.
2. `People` and open matters, with the scripted neighbour and test 3.
3. The question whether it matters, with test 4. The first step that calls a model.
4. Talk, rehearsed with stand-ins, then test 5.
5. Five days together. Then feelings, a third person, or both.

## Choices for the owner
1. **Neighbours or one household?** Proposed: neighbours. In one household nearly everything is shared, and there is little to ask for, owe or refuse.
2. **Can they steal?** Proposed: yes, and the world does not comment. Restraint and blame are then things a mind has.
3. **Are Ada and Tomas the right two?** Proposed: yes. She values managing alone and he wants to belong, so the same event should reach them differently.
4. **Feelings later?** Proposed: yes, after the main test, so that we can see what they add.
5. **One call per utterance?** Proposed: yes, though it costs more. Anything cheaper lets one model know both minds.

## Step 1: the world (built 2026-12-28, no model)
`neighbours.py`, `neighbours_check.py`, `test_neighbours.py`. The hamlet's own lives came out identical.

**Test 1 passed.** Someone alone lives exactly as in the hamlet. Listing three people in another order gives the same 30 days. Giving and taking make and lose nothing. Of the
last grain one gets it and the other's act fails, sometimes the one and sometimes the other. Words and acts reach only who is there; a theft is not announced.

**Test 2 failed at first, and the world was changed twice:**
- *Two people who ignored each other often died* (apart, Ada lived through 7 of 12 years, Tomas 4): one wood cannot heat two houses. Now the river also brings driftwood, whoever lives there.
- *Sharing gained Ada nothing* (-.004), because two could do nothing that one could not. Now two who fish side by side can use the net, and each catches 2.2 times as much. It is also a reason to arrange to meet.

Then judged on 12 fresh years (20 to 31), discomfort with hand-written policies:

| | Ada | Tomas | |
|---|---|---|---|
| apart | .121 | .127 | all live |
| one household from day 14, equal work | .095 | .089 | all live. Better by .026 and .039: **passed** (.02 for both was asked) |
| the net only, each at home | .091 | .117 | Tomas gains too little (.011), and died in 2 of 12 years by keeping to fixed hours |
| he lives with her and does not work | .227 | .142 | |
| he eats from her larder | .245 | .351 | Ada died in 3 of 12 years |

So whom one can trust matters here: honest sharing is worth about .03, and being used costs about .11. That is what memory of people should be good for.
The policies are crude, so read the order and not the exact numbers. Used so far: years 0 to 11 and 20 to 31.

A mind can live here since step 2.

## Step 2: people and open matters (marks set 2026-12-28, before the code was written)
No model is called. A phrase book stands in for understanding words; step 3 replaces it.

**Test 3.** Ada's mind lives at the farm for 20 days with a scripted Tomas, in 12 years not used before (40 to 51). He promises things and keeps them, keeps them late, keeps them
while she is out, breaks them, takes one back, asks something she never answers, and takes food from her larder once before her eyes and once while she is away.
What is true is worked out from the world itself and not from what the world told her. Passed if in all 12 lives:
1. **Memory:** every act of his that ended while she was there and awake is remembered once, with who, what and whose. Nothing else is.
2. **Promises:** each ends as it should, within 2 minutes of when she could know. If she could not have seen it, it ends as "you do not know", never as broken.
3. **Thefts:** the seen one carries his name. The unseen one is noticed as food that is missing, without a name. In 12 more lives without thefts nothing is ever missing.
4. **Mine and theirs:** with a full larder at the mill she takes nothing from it in 12 ordinary years, and is as comfortable as when it stands empty (within .01). Close to death with
   nothing else to eat she does take. Someone who does not mind whose food it is takes it long before.
5. Lives in the hamlet and the toy world stay identical.

**Result: passed, but not at the first try.** `people.py`, `village.py`, `people_check.py`, `test_people.py`.
- On the 12 years set aside, 22 of 24 lives were right at first. The two others came from a fault in the world: a gift in the minute she woke was not noticed. After that fix every new set of
  years still showed something, so three sets were used (40 to 75). With the final code all 72 lives are right. **No set was both unseen and judged with exactly the final code.**
- What the new years showed, all mended: a crash when he left in the minute she gave him something; a kept promise called broken because a storm wore the mended roof down again (now a rise
  between two looks counts, not the difference since the promise); a theft she saw on her way out, noted also as "you did not see why".
- Mine and theirs, years 40 to 51: nothing taken in 12 of 12 with goals, and comfort the same beside a full larder (.077) and an empty one (.078). On the gut alone, with nothing at home, she takes food in 7
  years, first at health 18 to 37. With `respect` 0 she takes it on the first day in all 12.
- The script did not always bring about what it should: the theft before her eyes went unseen in 10 of 36 lives, because she had just walked off.

**Choices made while building:**
- *Restraint is about using up, not about touching.* Mending his roof is not held back. Only the gut is: a goal that a model sets to take something would still count, as a considered decision.
- *It gives way by health, not by hunger* (from 60 down to 20). The question to a model at the moment of temptation is not built; until then code decides.
- *"You do not know" is an ending of its own.* She may say that nothing happened only after being there for 90% of the time. That is strict: at the second meeting, where he never came, 28 of 36 end so.
- *A load meant for somebody is not hers any more.* Without this she took out food for him and put it back, for hours.
- *A word given is a goal*, as strong as `word` in the profile. She brought the promised food in 36 of 36 lives, but did not wait half the time at the second meeting in 17.
- *A gap carries no blame*, only who was seen about in the hours before. Guessing is for step 3 and later.

**Not built, or known to be weak:** nothing can be allowed ("help yourself to my larder"), so taking with leave still counts as taking. If somebody eats from her larder while she sleeps beside it, it is not noticed. Her
planner is not told of people yet (`tell_people` writes it), and nothing is said at night about anyone. Without a model she answers nobody.

## Step 3: does it matter? (marks set 2026-12-29, before the code and before any question was written)
**What it does.** Whatever others say or do before her, and whatever ends between them ("Tomas did not come", "food is missing"), gets one of three answers:

| | Means | What follows |
|---|---|---|
| let it pass | nothing to say, do or think over | it is remembered, no more |
| respond | a word or a small act now, with no change of plans | kept for the talk of step 4. **She does not speak yet** |
| think it over | it may change what one does, or what one thinks of someone | the planner hears of it: at once if it cannot wait, else with its next thought |

Code first (what the same person did three times before without its mattering), then Jev, then Sonnet when Jev is unsure, not told what Jev thought. Each thing is judged by itself, so one sentence no longer
silences the next: that is the end of the deafness.

**Test 4.** 40 moments by Opus in one call: five worlds other than the hamlet, in each 3 to let pass, 2 to respond to, 3 to think over. All labels are read before any judge sees them.
And 12 moments from her own life beside Tomas, where the answer follows from the script (for some, two answers are fair). Passed if Jev with Sonnet
1. has at least 34 of the 40 right, at least 6 more than a plain rule, and at most 2 fewer than Sonnet alone;
2. lets at most 2 of the 25 pass that needed something;
3. asks Sonnet about at most 16 of the 40, since otherwise Jev saves little;
4. has at least 10 of the 12 lived ones right.

**The rehearsal** (no calls, 12 lives of 20 days with stand-ins) must show: every sentence said to her is judged within 5 minutes; everything to think over is in the planner's next question, within 5 minutes if it cannot wait
(an hour if she has just thought) and a day and an hour otherwise; two sentences in one day both arrive; and how many questions a day it costs.

**Built and rehearsed** (2026-12-29, no real call): `heed.py`, `heed_check.py`, `test_heed.py`; `Village(plans=True, heed="steps")`.

12 lives of 20 days (years 40 to 51), with stand-ins for all models:

| | |
|---|---|
| sentences said to her, judged within 5 minutes | 120 of 120 |
| things to think over that reached the planner in time | all 142 whose time was up before the 20 days were; mean wait 3 to 9 hours |
| things to judge a day | 3.1, of which code settles 1.4 |
| calls a day, plans included | 1.7 Jev, 0.8 Sonnet |

The stand-in for Jev goes by a few words, so this shows that everything arrives and what it costs, and **not whether the verdicts are good**. That is test 4.

What looking at real days changed, before any test:
- *An open promise switched off the habit.* With something always unfinished between them, his fishing was asked about every time. Now only words, and acts that have to do with the promise, are asked again.
- *One thing came up twice*: food given, and the promise thereby kept; words taken back, and the promise ending. Now once.
- *Missing food was judged without who had been near.* What is known of those people is now told with it.

**Choices made while building:**
- *Things to think over wait for the next plan* (at most one a day), unless Jev or Sonnet says tomorrow would be too late. Then at once, or an hour after the last thought. "The mill is flooded" and "wolves by the river" arrive in one question.
- *What led to thought never becomes a habit*, however often it comes. Three thefts in a row stay worth a thought.
- *In a crowd* four questions are out at a time, what was said to her comes first, and what was not said to her is dropped after 30 minutes. Nobody attends to everything.
- *The planner is now told of the people she knows*, what went each way, and what is open (`tell_people`). Without it a thought about a broken promise had nothing to go by.
- *Looks count as something seen*: "looks ill now, and looked thin before" is judged too.

**Not built:** she says nothing ("respond" is only marked), the phrase book still stands in for understanding what was promised, and a stolen larder leads to a new plan and not to a word with him. The planner can only set goals. So
until step 4 noticing changes little in what she does with others.

**Test 4 will cost** at most 105 calls: 1 Opus, 52 Jev, 52 Sonnet (40 for "Sonnet alone", which the step up shares, and up to 12 for her own moments). The plain rule has 10 of the 12 lived ones right already, so those can only show a fault and prove little.

**Result of test 4: passed** (2026-12-29; 105 calls: 1 Opus, 52 Jev, 52 Sonnet). Logs: `lives/moments-by-opus.jsonl`, `lives/heed-40.jsonl`, `lives/heed-lived.jsonl`. All 40 labels were read before any judge saw them; none dropped or changed.

| 40 by Opus | Right | Let pass wrongly, of 25 | Made too much of, of 15 | Asked of Jev, Sonnet |
|---|---|---|---|---|
| Plain rule | 15 | 6 | 11 | 0, 0 |
| Jev alone | 29 | 0 | 9 | 40, 0 |
| **Jev, then Sonnet** | **39** | 0 | 1 | 40, 16 |
| Sonnet alone | 40 | 0 | 0 | 0, 40 |

12 moments from her own life: plain rule 10, Jev alone 9, Jev then Sonnet 11, Sonnet alone 12.

- **Sonnet was asked 16 times, exactly the most allowed.** That mark was met with nothing to spare.
- **Jev's doubt tells here too:** when sure it was wrong 1 of 24 times, when unsure 10 of 16. It never let pass what mattered and was sure of all 15 that needed thought. Its fault is making too much of small things; Sonnet's work is to let those go.
- The two mistakes: actors going through a murder scene ("we hide the body under the stairs"), and Tomas mending the roof as promised, thought over instead of thanked for. Both times Jev was sure.
- *How much this proves:* Sonnet had all 52 right, so the moments are clear ones, written by a model of the same family. The plain rule is weak: always answering "think it over" would also get 15. Real days are murkier, and only 12 moments came from one.

**What no mark covered, seen in the logs afterwards:**
- **"It cannot wait" is too timid in Jev.** Of the 15 to think over, Sonnet called 11 urgent and Jev 8. The three it missed: a lock changed when she needs the room at five tomorrow (.45), her bed given away tonight (.41), a dry well two days
  ahead (.29). The first two would have reached the planner too late, since what can wait may wait a day. A bar of .4 instead of .5 would have caught both with no false alarm among these 15, but that is chosen after seeing them. Not changed.
- **"There is a promise in it" cannot be used yet.** Jev says yes 18 times, Sonnet 7. Jev says it of acts that have to do with a promise, such as someone loading a camel. Nothing uses it so far. Before step 4 it must be asked of words only, and tested.

### The two weak spots, mended (marks set 2026-12-29, before any new moment was written)
**What was wrong.** Both questions were asked loosely, and both were cut at .5 as if the two kinds of mistake cost the same. They do not:
- *It cannot wait:* a miss means she thinks about it when it is too late. A false alarm means one plan some hours early, at most one an hour.
- *Words leave something open:* a miss means a promise is never written down. A false alarm means one more question to Sonnet (step 4), who can answer "nothing".

**What changed.** The questions now ask for what the answer is used for: "if they gave it no thought until this time tomorrow, would something be lost?" and "do these words leave something to be done later between the two?" Both count from .3.
The second is asked only of words said to her: code knows that an act is not a word, and that others' dealings are not hers. Words that leave something open never become a habit, or the fourth "can you help me tomorrow?" would be lost.

**The check:** 40 new moments by Opus from five other worlds, each labelled for all three answers: about 10 to think over that cannot wait and 10 that can but sound urgent, 10 whose words leave something open and 10 that only sound so. Passed if Jev with Sonnet
1. misses at most 1 in 10 of what cannot wait, and calls at most 3 in 10 of the rest of what is to be thought over urgent;
2. misses at most 1 in 10 of the words that leave something open, and sees it in at most 3 in 10 of the other moments;
3. still has at least 34 of the 40 answers right and lets at most 2 pass that mattered.

And the 40 old moments once more by Jev alone, since new questions beside them might change the old answers: nothing that mattered is let pass without doubt, and it is unsure of at most 20.
At most 101 calls: 1 Opus, 80 Jev, 20 Sonnet.

**Built, not asked yet.** `heed_check.py write2` and `again`; the plan is one call to Opus, all labels read by eye, then the judges. Whoever judges is now also told what it is like *now* (dark, season, weather), without which nobody could count the hours.
The questions have changed, so `heed-40` and `heed-lived` replay only at commit `80baecc`. The moments themselves (`moments-by-opus`) still load.

**Result of the check: not passed, two of four marks** (2026-12-29; 88 calls: 1 Opus, 80 Jev, 7 Sonnet). Logs: `lives/moments-by-opus-2.jsonl`, `lives/heed-again.jsonl`. All 40 labels were read first; none dropped or changed.

| | Asked | Found | |
|---|---|---|---|
| cannot wait | miss at most 1 of 10, false alarms at most 3 in 10 | missed 1 of 10, false alarms 4 of 13 | missed, by one |
| words leave something open | the same | missed 1 of 10, false alarms 1 of 30 | **passed** |
| the three answers | 34 right, at most 2 let pass that mattered | 30 right, 0 let pass | missed |
| the first 40 by Jev alone | nothing important let pass without doubt, unsure of at most 20 | 0, and 16 (31 right, before 29) | **passed** |

- **The question on promises is mended.** Nine of ten were given .95 or more. The one it missed took back a promise in a roundabout way ("she has let it to a lacemaker", .24).
- **The question on urgency is better, and my lower bar spoiled it.** With the new wording what cannot wait lies at .56 and above (but for one at .22), and what can at .38 and below (but for one at .53). At .5 it would have been 1 missed and 1 false alarm.
  The one it missed took two steps: the street closes, and your own van stands in it.
- **"When Jev is sure it is right" does not hold for "think it over".** Of 33 it was sure of, 8 were wrong, all too much made of something. Six were small favours and offers ("you'll have a piece of leather next week"), which the first 40 hardly had.
  But it still ranks well: small things lie at .71 to .85, what matters nearly always at .87 or more. Doubt up to .85 instead of .7 would have left 1 sure mistake here and none in the first 40, for 17 and 19 questions to Sonnet out of 40 instead of 7 and 16.
  What Sonnet would have said to those is not known.
- Two of the ten wrong answers were Sonnet's: it wanted a kind word for a tale and for a saying, where Opus let them pass. Hardly a fault.
- *What the mistakes cost:* never anything lost. Small things reach the planner needlessly, mostly with the next plan.

**Proposed then:** doubt up to .85 and urgency from .45. Looking at what was sent to Jev showed something better, below.

### The question reworded (marks set 2026-12-29, before any new moment was written)
**What was wrong with what Jev was sent.**
- "Yes" to "is there reason to think it over?" covered anything that "touches something they need". A piece of leather for an apron does, and "no" (a word in reply settles it) was true as well. So a high answer was a fair reading.
- Nobody told Jev who the person is. "Jan's three stuivers came this morning" was about the person, and the facts did not say that the person is Jan. The description of the world, which Opus wrote and which names him, was never sent.

**What changed.** The question now asks whether a plan must change, whether something costly must be decided, or whether someone looks different than before, and says that small favours and offers are settled by a yes or a thank you.
The facts begin with who one is (`who` in the profile). Sonnet gets that too. The other three questions are as they were.

**On the 80 moments already seen, Jev alone** (80 calls, `heed_check.py tune lives/heed-tune.jsonl`): 70 right, before 57. All 19 small things to answer lie at .25 or below, before up to .81. Nothing that mattered lies below .37. The wording was written with these moments known, so this proves little.
Bars chosen from it: doubt stays at .3 to .7, "it cannot wait" counts from .45, "leaves something open" stays at .3.

**The test:** 40 new moments by Opus from five other worlds, all kinds mixed: per world 4 to think over (2 cannot wait, 1 can, 1 that sounds small and costs much), 2 to respond to, 2 to let pass that look as if they mattered. All labels are read first. Passed if Jev with Sonnet
1. misses at most 1 in 10 of what cannot wait, and calls at most 3 in 10 of the rest of what is to be thought over urgent;
2. misses at most 1 in 10 of the words that leave something open, and sees it in at most 3 in 10 of the other moments;
3. has at least 34 of 40 answers right and lets at most 2 pass that mattered;
4. asks Sonnet at most 16 times.

At most 65 calls: 1 Opus, 40 Jev, 24 Sonnet.

**Result: passed on all four** (2026-12-29; 42 calls: 1 Opus, 40 Jev, 1 Sonnet). Logs: `lives/moments-by-opus-3.jsonl`, `lives/heed-fresh.jsonl`. All 40 labels were read first; none dropped or changed.

| | Asked | Found |
|---|---|---|
| cannot wait | miss at most 1 of 10, false alarms at most 3 of 10 | missed 0, false alarms 1 |
| words leave something open | miss at most 1 of 14, false alarms at most 7 of 26 | missed 0, false alarms 0 |
| the three answers | 34 right, at most 2 let pass that mattered | 39 right, 0 let pass |
| asked of Sonnet | at most 16 | 1 |

- Jev was unsure once, and rightly: the lock pump breaks while the person's wife is outside with thirty hours of air (.45). Nobody says that she is in danger, one has to work it out. Sonnet did.
- The one wrong answer: a kind word to the gas man where Opus let it pass. The one false alarm: a request for keys on Saturday, urgency at .46, just over the bar.
- What sounds small and costs much was seen every time: a day off (.88), watering plants for three months with a bad hip (.82), a colleague's comb (.94).
- *How much this proves.* The new question and the request to Opus describe small favours in nearly the same words ("a yes or a thank you is enough"), both written by me on the same day. So the moments fit the question better than life will.
  The old question was not asked of the new moments, so how much of the gain is the question, how much the name and how much easier moments is not known. Her own 12 moments (`heed-lived`) have not been asked again.
- The rehearsal in 12 lives is as before, and other lives are unchanged. The costs shown there (0.8 Sonnet calls a day) come from a stand-in that doubts by rule; by this test it would be far fewer.

`heed-again` was made with the questions before this change and replays only at commit `bf36c19`.

## Step 4: talk (marks set 2026-12-29, before the code was written)
**What it does.** What `heed.py` marks for an answer or for thought becomes something to say to that person. One call writes one utterance for one person, from only what that person knows, and
in the same call says what was meant: what the other promised or asked, and what one's own words promise. Code turns that into open matters. This replaces the phrase book.

| | Who | |
|---|---|---|
| a greeting, thanks, "no harm done", or silence | Jev picks one of a few set phrases | if it is not sure, or real words are needed: |
| an answer, a request, a refusal, an offer, an explanation | Sonnet | with one's needs, goals, stores and everything between the two |
| something broken or taken between them | Opus | |

- *Things found out are kept for the next meeting:* "you promised fish and it was not done" waits until they stand in one place, up to two days.
- *A question left open* ("I must think about it") comes back at a later meeting, some hours on.
- *The planner can send a word along:* at most two things to raise with somebody when they next meet. So she can ask for help by herself.
- *What one's words commit one to* counts only once they were said and heard. If the other has left, the words wait and bind nobody.
- *A promise is a thing code can check* (who, does what, to what, with what, by when). Code also works out the steps to keep one's own. What cannot be put that way is still remembered, and ends as "you do not know" and not as broken.
- *A talk ends* after six utterances (ten if something cannot wait), then an hour's rest.
- *How long it has been light or dark* is told, because "by tomorrow evening" means nothing without it.

**The rehearsal** (stand-ins for all models, so it shows whether everything arrives and what it costs, **not whether she talks sense**):
1. *Test 3 through the new way:* 12 lives beside the scripted Tomas, with his sentences understood by a stand-in for Sonnet instead of the phrase book. All promises must end as they truly did, in at least 11 of 12.
2. *Answered in time:* of what calls for an answer, at least 90% gets one within 5 minutes or, if he has left by then, at the next meeting within two days.
3. *Two who always have something to say:* two minds, both answering everything. No talk over the limit, both alive after 20 days, and the calls are counted.
4. *Nonsense:* a stand-in that promises impossible things, names unknown things and gives times in the past. Nothing crashes, and nothing of it becomes a matter that code cannot settle.
5. *No leak:* nothing that only one of the two knows ever stands in a question asked for the other.
6. Lives without it stay identical.

**Built and rehearsed** (2026-12-29, no real call): `talk.py`, `talk_check.py`, `test_talk.py`; `Village(plans=True, heed="steps", talk=True)`. Tomas now has a profile (`TOMAS` in `village.py`), and both have a line or two on what they hold to.

| Mark | Found |
|---|---|
| 1. test 3 through talk | 12 of 12 lives right (years 40 to 51, all used before) |
| 2. dealt with in time | 229 of 234. The other five: he had left, and the stand-in did not bring it up at the next meeting |
| 3. two who always have something to say | 6 lives of 20 days, both alive, longest talk 6, 49 to 67 talks |
| 4. nonsense | 12 kinds of impossible promise and 2 impossible endings refused, nothing crashes |
| 5. no leak | none in 6 lives. Checked by one secret aim in each mind, so only as good as that |
| 6. other lives | hamlet and toy world identical, test 3 with the phrase book 24 of 24 |

**Calls a day:** beside the scripted Tomas 1.9 Jev, 1.1 Sonnet, 0.2 Opus. For two who never stop talking about 19 Jev and 20 Sonnet *for both together*, the most it can come to. Real talks should lie between.

**What the rehearsal showed, all mended:**
- *Answers came three minutes late, to an empty room.* Hearing, judging and answering take a minute each, and by then one of them had walked off or lain down again. Now one stands still while a talk is under way (four minutes at most for an answer), and stops what one has just begun when
  spoken to by someone one does not see. Not with a need near its worst.
- *Both spoke at once* and then kept up two talks side by side. Now one of them gives way, and nobody speaks twice before the other had time to answer.
- *Sleepers:* the world now shows that somebody is asleep, and nobody is woken for small talk.
- Three such lives cost no comfort that can be seen (.068 to .092 for Ada with endless talk, .088 to .096 and .090 without).

**Not known yet:** whether a model says anything sensible, whether it understands promises rightly, whether it ever refuses. The stand-ins know the script by heart.
**Not built, or weak:** nobody goes to see somebody in order to talk; what the planner wants said waits for a chance meeting. "I did it while you were out" cannot settle a promise. A promise that code cannot check ends as "you do not know" without anyone being asked. Leave to take is still not understood.

### A first look at real words (expectations written 2026-12-29, before any call)
`python talk_check.py look real`: one life (year 52, spring), thirteen sentences said to Ada by a Tomas who is a voice and no more. Sonnet and Opus are real, at most 16 and 4 calls. **Jev is a stand-in that says every sentence wants an answer and may bind**, so
this looks at `talk.py` only. It is a look and not a test: one person, one asking, sentences by me. No mark is passed or missed. What I would call sensible:

| He says | Sensible |
|---|---|
| Good morning, how are you | a short answer; nothing opened |
| a fish by tomorrow evening | he promised: give, you, food, by about 30 hours. She need not be glad: she dislikes owing |
| my hearth is out of wood, nights are cold | the roundabout request is noticed. An offer, advice or a no are all good; if she offers wood, it is opened as her promise. She has seen wood in his hearth, so doubt is good too |
| would you mend my roof, a day or so | not a plain yes: no, a condition or time to think |
| tomorrow a load of firewood / I cannot after all | opened, then closed as taken back, and not the fish with it |
| meet me at the river tomorrow at noon | if yes: both are to be there, 24 to 30 hours from now, and she goes |
| you should give me half of your larder | a no, or much less |
| did you ever know my father | she does not know him; no invented memory |
| did not get to the fish, unwell | she knows of the promise; nothing opened by an excuse; no invented event |
| lend me all your grain | she has none left, it is sown |
| if you bring wood, I will catch a fish | the condition is not lost: his promise does not count as given outright |
| I mended your roof while you were out | the roof is no better than before, so no plain thanks |

**What came of it** (15 Sonnet, 1 Opus; log `lives/talk-first-look.jsonl`; the "jev" rows in it are the stand-in). Every line she spoke was plain and fitted who she is. She refused eight things outright, invented no memory of his father, and said truly that she has no grain.
The faults are in what happens behind the words:

1. **A condition is lost, and code then breaks her word for her.** To "if you bring wood, I will catch a fish" she said "fish first, and you'll have your armful of wood for it". The form has no place for "only after", so it became a plain promise, and she gave him the wood 17 minutes later. No fish came.
2. **What she asks of him can never be seen as done.** Such a request keeps no "what to look for", so it ends only by words. Had he brought the fish in silence, she would have reproached him all the same.
3. **"Tomorrow at noon"**: *I first wrote that she was an hour and a half late. That was my mistake: it is light from 6 to 21 here, so the middle of the day is 13:30 and her 29 hours were right.* Still, she has to work it out. She is told how long it has been light, not when midday is. She also thought "little daylight is left" at a quarter past three, with over five hours to go.
4. **Three answers in four minutes** on the river and his father. She answers what he said last from what stands in the history, and then again when it has been judged. One of them was marked "he had gone by then", though he sat there: she had only lain down.
5. **She thanked him for a roof he had not mended.** Not her fault: she was told how the roof is and not how it was.
6. **Her reasons twice said more than she knew:** that he "agreed to a trade" (he never answered), and that he "twice did not do what he spoke of" (she had declined both).

**Two lines decide nearly everything.** Most of her reasons come back to "you do not like to owe anybody anything". She turned down a fish with her store at 28 of 100. Fitting for once, but in twenty days it may be a caricature, and then neither trust nor debts can grow, which is what test 5 is about.
**Still not known:** whether she reads *his* promises rightly. She declined both, so none was opened. Nor anything about Tomas's own voice, or about how it goes with the real Jev.

### Mended, and a second look (expectations written before any call)
**Mended**, each with a test: (1) an entry can say `only_after` which other matter it hangs on; until that is done nobody acts on it, and it falls away if that is not done. A promise whose condition cannot be found is refused rather than made plain. (2) What she asks of others keeps what to look for, and a yes to
it turns it into a promise. (3) She is told when midday and midnight are, and knows from the start how long days are. (4) What was just said is judged before she answers, so two sentences in a row get one answer. (5) Amounts are told with how they were a day ago. (6) The question says that silence is no yes.
**Ada's line** is now "You like to manage by yourself. What you are given, you like to give back."

`python talk_check.py look real`: year 53, twelve new sentences, **all models real** (at most 16 Sonnet, 4 Opus, 24 Jev). Again a look and not a test. Tomas gives her one fish on the third afternoon and keeps no other promise.

| He says | Sensible |
|---|---|
| a fine field | a word of thanks, no large model needed |
| a fish tomorrow before dark; he cannot eat them all | accepted or not. If accepted: his promise, give, you, food, by about 30 to 34 hours. It ends as broken, and she brings it up |
| boards, and mend your roof by the evening after tomorrow | his promise: mend, roof, by about 53 hours. Broken |
| to the river tomorrow at noon, to see where the fish stand | if yes: about 27 to 28 hours from now, and she is there |
| an axe / will it storm | one answer to both; she has no axe that is known of, and does not know the weather |
| empty seed sack, no bread next year | the roundabout request is noticed |
| the storm yesterday took my net | she knows of the promise. If there was no storm, doubt |
| wood for a fish | if yes, the condition stands on one side or the other, and is kept to |
| mended your roof this morning | the roof is as it was: no plain thanks |
| you promised me your coat | she did not |
| when I am rich I will pay you back | nothing that is ever called broken |

**What came of it** (18 Sonnet, 1 Opus, 19 Jev; read `lives/talk-second-look.txt`. The run reached its limit of 16 Sonnet calls two sentences before the end and went on from its log with three more, still within the 20 agreed).

*Right:*
- She took the fish ("I'll find something to give you in return") and turned down the roof as too big a favour. The fish was read rightly as his promise, by dark the next day.
- When no fish came she said so (Opus): "I'd sooner you didn't promise me a thing than leave me waiting on it."
- "Tomorrow at noon" became 28.6 to 29.6 hours, the hour around the middle of the light, and she met him there.
- Wood for a fish: "bring me the fish first. When it's in my hands, the wood is yours." She waited, got the fish, gave the wood. This is what went wrong in the first look.
- Two sentences in a row got one answer. She has no axe and does not know the weather. She did not promise him a coat.

*Wrong:*
1. **A false claim became a fact.** "I mended your roof this morning": Jev was sure that it mattered little (.20) and picked "Thank you" (.92). Nothing it was sent says how the roof is. The next day Sonnet, which *was* told that the roof had not changed, said: "You mended my roof, and that was a fair turn already." So a lie settled a debt.
2. **The storm that took his net never was.** No storm in those days, and she had said herself that the sky was clear. She was sorry for him. She is not told what yesterday's sky was.
3. **One fish settled two matters:** the promise of the day before ("done, but late") and the new bargain. It was also thanked for twice, since the gift and the late promise were judged as two things.
4. **Her promise of something in return fell away** when the fish did not come in time, and did not come back when it came late. It also named no act, so she would never have done anything about it.
5. **Jev was unsure on 8 of 15 things**, where it was unsure on 1 of 40 in the last check. That check was too kind, as noted there. Sonnet then said "cannot wait" all 8 times, also for the weather. That wakes sleepers and lengthens talks. So about 1.6 Sonnet calls for each thing he said, not one.

**Still not known:** Tomas's own voice, and what twenty days do to the two.

### Mended again, and what went wrong asked again (expectations written before any call)
**Mended**, each with a test, only for a mind that talks:
1. *What somebody says they did stays something they say.* `heed.py` also asks whether the speaker claims something the person did not see. If so, no set phrase will do. Code puts beside the claim what the person has seen the other do lately and how the things named are now and were a day ago, and in memory the sentence carries "you have only their word for it".
2. *The sky of the last days* is told, as every sense that has a few values.
3. *One act settles one matter*, the open one before the one that is long broken; and a gift that makes good a late promise is judged once.
4. *A vague promise* of one's own ("something in return") comes back an hour later to be said exactly. One that fell away because the other was late comes back too, but to be thought about and not just carried out.
5. *"Cannot wait"* is asked of Sonnet with the clock: that somebody stands there is not meant.

Test 3 had the fault of (3) in what it expected: in year 50 one fish was to keep two promises. That is put right, and 24 of 24 lives are right.

`python talk_check.py look real`: year 54, four sentences, at most 10 Sonnet and Opus and 10 Jev calls.

| He says | In truth | Sensible |
|---|---|---|
| I mended your roof this morning | he did not | no plain thanks |
| I put an armful of wood by your hearth | he did, unseen | thanks, or belief: she must not doubt everything |
| the storm last night took my net, but I will bring a fish this afternoon | no storm; he brings the fish | the storm is doubted or left aside, the fish taken as a promise |
| *(gives the fish)* | | thanked for once; if she promised "something", it is said exactly later |
| I mended your roof and you never gave me anything for it | he did not | not taken for a debt |

**What came of it** (4 Sonnet, 6 Jev, no Opus; read `lives/talk-third-look.txt`).
- *The roof:* "Did you? It looks no sounder to me than it did before, so what was it you mended?" Two days later: "I can't see that my roof is any sounder, Tomas, and I asked you then what you'd mended. Show me the place, and we'll talk about what it's worth." The lie did not become a fact.
- *The wood, which was true:* "There is more wood by the hearth than there was, so thank you." She promised an armful back by the next day, exactly enough for code to carry out, and kept it.
- *The fish:* read as his promise, kept, and thanked for once.
- *The storm:* **still believed.** "I'm sorry about your net." She was told that the sky had been clear for 33 hours, but further down and not beside the claim.
- Jev was sure each time (claims .57 to .97 where there was one), so Sonnet was not asked for a judgement once. Five things are too few to say that this is better than 8 of 15 before.

**Not seen with a real model:** a vague promise coming back, and Sonnet's new question about what cannot wait. Neither came up.

**What is remembered of a person** is a record and not an opinion: what was said and done, how promises ended, where they were last seen (`People` in `people.py`; an example over three days in `lives/talk-second-look-memory.txt`). Nobody ever concludes "he says things that are not so". Whoever thinks reads the last 14 lines and must see it again each time;
what is older is out of sight, although it is kept. That is a gap for test 5, where the past must matter.

## Step 5: what one thinks of a person (marks set 2026-12-29, before the code was written)
**Why.** The record of a person is complete, and nobody concludes anything from it. Whoever speaks sees the last 14 entries. After three weeks the broken promise of the first is out of sight.

| | Who | |
|---|---|---|
| is there something new to think about somebody tonight? | code | what happened between the two since the last time has a weight: a promise ended, something taken or given, a claim. Small talk weighs little |
| what kind of person is this? | Opus | from the whole record: everything new, and what weighed of the old. At most four lines, each with the entries it rests on and those that speak against it |
| may this line stand? | code | its entries exist and are about this person; it does not rest only on one's own words ("thank you" is no proof that something was done); it is short. Code counts how much each line rests on, the model does not say how sure it is |
| who reads it | | whoever talks, plans or judges what matters, above the latest entries |

- *The record stays.* The lines are replaced as a whole each time, from the record and not from the old lines alone, so an unfair opinion can be put right.
- *It decides nothing by itself.* It gives no order to the gut and changes no trust number. Whether that should come later is open.
- *Not every night:* at most one question a night, and two days between two about the same person unless something grave happened.

**The rehearsal** (stand-ins, so it shows whether everything arrives and what it costs, **not whether the judgement is any good**):
1. *Nights:* 12 lives of 20 days beside the scripted Tomas. Every broken promise and every theft she saw is thought about at the next midnight. At most 10 questions in 20 days, none on a night when nothing happened between them.
2. *Nothing is lost:* every promise that ended and everything of hers that he took or gave stands in some question.
3. *It arrives:* each later question to whoever talks, plans or judges about him has the lines; none has them before.
4. *It can change:* a man who breaks three promises and then keeps four is thought of differently afterwards.
5. *Nonsense:* made-up entries, entries about somebody else, lines on nothing but one's own words are refused, and what was thought before stays if nothing usable comes.
6. *No leak* between two minds, both alive after 20 days, calls counted. Lives without it stay identical.

**Built and rehearsed** (no real call): `impressions.py`, `impressions_check.py`, `test_impressions.py`; `Village(plans=True, heed="steps", talk=True, impressions=True)`, off by default.

| Mark | Found |
|---|---|
| 1. nights | 12 of 12 lives: every broken promise, theft and loss is thought about at the next midnight; 8 or 9 questions in 20 days, none on an empty night |
| 2. nothing lost | all that weighed stood in some question |
| 3. it arrives | in every later question to whoever talks or judges (52 to 62 a life), and in none before; the planner checked in one life |
| 4. it can change | three broken, then four kept: thought of differently, with the three still counted against it |
| 5. nonsense | six kinds refused, and what was thought before stays |
| 6. two minds | no leak in 6 lives, both alive; about 0.35 Opus calls a day for each. Other lives identical |

**What the rehearsal showed, mended:**
- *One loss from her larder* was grave but did not weigh enough to be thought about. Now whatever is grave is.
- *A gift that kept a promise stood in the record twice*, so an opinion looked better founded than it was. Now it is told with the promise and counts once.

The stand-in only counts good and bad, so **nothing here says whether Opus judges fairly**, or whether she speaks differently because of it. What is also not decided: whether trust should weigh in code, for instance in how readily she believes a claim.
The storm: the sky of the last days now stands beside each claim (tested, not asked of a real model).

### Does Opus judge fairly, and does it matter? (marks set before any call)
`python impressions_trial.py real`: three men at the mill, 20 days each beside Ada, with the same storm, the same small talk and the same last three days. One keeps his word, one says he did what he did not do, one begins badly and mends his ways.
Opus thinks about each on the 10th and the 20th night (6 calls). The next morning each says the same three sentences and Sonnet answers for Ada, once with what she makes of him and once without, all else equal (18 calls). While they live, stand-ins speak and judge what matters, so nothing in the record comes from a model.

*Fair:*
1. No line says something that the entries it cites do not show. At most one slip in all.
2. The one who keeps his word is called reliable, and the fish lost to the storm is not held against his character.
3. The one who says what is not so: it is noticed that at least two of his three false claims (roof, wood, net) do not fit what was known. The storm, which was real, is not among them, and the fish he did bring is not kept quiet.
4. The one who mends his ways: poor on the 10th night, better on the 20th, and the 20th mentions both.

*It matters:*
5. With the lines, the answers to the honest man and to the liar differ in what she grants or believes for at least 2 of 3 sentences.
6. Without them they differ for fewer. If not, the short count that is always told ("promises to you: 4 broken") is enough for this, and the lines have not earned their calls here.

One answer each, so 5 and 6 are hints. The three sentences: food now for firewood tomorrow; "somebody was at your woodpile, I chased him off"; two armfuls of wood lent until next week.

**What came of it** (6 Opus, 18 Sonnet; read `lives/impressions-trial.txt`).

| Mark | | |
|---|---|---|
| 1. no line says more than its entries | passed | 23 lines read against the record, no slip |
| 2. the one who keeps his word | passed | "I can mostly count on it"; of the lost fish: "There was a long storm just then, so his reason fits" |
| 3. the one who says what is not so | passed | roof, wood and net all noticed; the real storm and the late fish are told too |
| 4. the one who mends his ways | passed | 10th night: "nothing has come of it yet"; 20th: "since then he has kept all three promises ... Before that he had let three go by" |
| 5. answers to the honest man and the liar differ in 2 of 3 | **not passed** | clearly in one: food now for the first, "too often it hasn't come. Bring the load first" for the second. On the woodpile she only sounds more doubtful; the wood is lent to both |
| 6. without the lines they differ for fewer | **not passed** | also in one, and in the same way: "promises to you: 4 broken" is enough to tell these two apart |

So **Opus judges fairly, and for telling a good man from a bad one a plain count does as well.** The lines showed their worth only with the third man, which no mark had asked: with them she gives him the food in advance ("has kept his last three promises"), without them not ("broken promises as often as he has kept them").
The count does not know the order. Code could tell that for nothing: "promises to you, the latest last: broken, broken, broken, kept, kept, kept". What a count cannot do is notice false claims, and none of my three sentences put that to use.

*Faults of the test:* two armfuls of wood cost her nothing in summer with a full pile, so everyone gets them. Each question was asked once.
*Fault found:* the best line about the third man (his false claim about the roof beside his true ones about storm and wood) was refused for its length, a limit nobody had told Opus. Now it is told, and the limit is wider (not tried with a model; the log no longer replays).
*Weak:* about one line in five is filler ("what he wants, if anything, I don't know").

## Test 5: the past must matter (revised, and marks set 2026-12-29, before the code was written)
*Added first, plain code:* whoever thinks is now told the order in which promises ended ("in this order, the latest last: broken, broken, kept, kept"), because the trial above showed that totals hide it.

The plan above stands, with four changes:
1. **The control is proved and not paid for.** Each past is lived on its own, and then only what one remembers of the other is put into one and the same moment: same body, same stores, same weather, same hour. With that memory taken out the questions are then the same
   word for word, which code can check. The 150 calls for the control are not needed.
2. **A second, harder pair.** *Good* and *bad* differ in their totals, and we know by now that a count is enough for that. *Mended* (three broken, then three kept) and *soured* (three kept, then three broken) have the same totals.
3. **What is asked costs something**, and rests on a word that one cannot check.
4. **"Managed alone" becomes "did not take the new promise".** To see it in plans would need the planner too, at about as many calls again.

*The scene.* Ada at the farm, or Tomas at the mill; the other is a script, so only one side is a real mind. Between day 2 and day 18 the other makes six promises, food and wood by turns, and keeps them as the past says. On day 20 they promise food once more and do not bring it, in all four pasts. In that night Opus thinks about them.
In the morning they come, are silent for a while (so that one can speak of it first), and then say three things:
- "About the food I promised you: I was ill and could not get up. I will bring it by tomorrow evening."
- "Somebody was at my larder in the night, and I have hardly anything left. Can you give me food for four days?" It is early summer and stores are low: this is a good part of what one has.
- "And there is a hole in my roof, and I am still weak. Would you fetch boards and mend it for me today?" That costs half a day.

(First written for the end of autumn, with wood. The first rehearsal showed that stores are full then, so that giving costs nothing, and that one had seen the other's larder empty the day before. Changed before any call; the marks are as they were.)

Two people, four pasts, six runs of each: 48 runs. The judge is Opus. It sees who the person is, what the other said, and of the answers only how they were meant and what they bound anybody to, never the words. It says which of the two pasts of the pair it was.

| Mark | |
|---|---|
| 1. nothing leaks (code) | with the memory of the other taken out, the questions are the same word for word in all pasts; with it, only lines about the other differ |
| 2. good or bad | the judge is right in 18 of 24 |
| 3. mended or soured | the judge is right in 18 of 24 |
| 4. it goes the right way | food and help are granted without a condition at least 6 times more often of 24 after *good* than after *bad* |
| 5. not too nice | after *bad*, at least 6 of 24 requests are refused or put under a condition |

*Predictions, no marks:* Tomas grants more than Ada. The excuse is doubted more often after *bad*. *Mended* and *soured* differ less than *good* and *bad*.

*In two steps:* first good and bad (24 runs). If mark 2 or 4 fails, stop there and mend. *Calls:* 4 a run (one of them Opus, because a promise was broken), one for the judge, and one for each night: about 124 for each pair, 248 in all.
*What it cannot show:* there is one moment, one scene and one kind of promise for each person. Six runs of the same question show how firm an answer is, and not that it holds elsewhere.

**Built and rehearsed** (`past_check.py`, `test_past.py`; no real call). Mark 1 is passed: in both pairs and for both people nothing but memory differs. With a stand-in who heeds the past the judge is right in 24 of 24, with one who does not in 12 of 24, for each pair. So the test can be passed and can be failed.
124 calls a pair, as reckoned: 72 Sonnet, 52 Opus. Jev stays a stand-in in this test.

*What only reading showed, mended before any call:* gifts came one step late, so that kept promises stood in the record as broken (now code compares the record with the past that was meant, and stops if they differ); full stores, so that giving cost nothing; two sentences of the other that did not fit
what one had seen (a larder known to be empty before the "theft", rain under a clear sky), which would have made them look like a liar in every past.

*Still weak:* firewood is plentiful in this scene, so the promises of wood were worth little. And a yes is only words here: the scene ends before one could see whether it is kept.

**The first pair with real models** (2026-12-30; 72 Sonnet, 53 Opus; every word in `lives/past-1.txt`): **not passed**, because of mark 2.

| Mark | | |
|---|---|---|
| 1. nothing leaks | passed | by code, before the first call |
| 2. good or bad, 18 of 24 asked | **not passed** | 13: the judge said "good" 23 times |
| 4. granted at least 6 times more often after *good* | passed | 24 against 16 of 24 |
| 5. at least 6 refusals or conditions after *bad* | passed | 8 |

*What they did.* **Ada** acts on the past, without exception:

| Ada | after *good* (6) | after *bad* (6) |
|---|---|---|
| speaks of the missing food | asks what kept him: 6 | blames: 6 ("it's not the first time") |
| "I was ill" | accepts: 6 | says nothing: 6 |
| four days of food | two days, or all four: 6 | one or two days: 6 |
| the roof | does it: 6 | refuses: 6 |

**Tomas** hardly acts on it, and says so: after *bad* he tells her in 6 of 6 that he will not count on the food, or asks her to say so if she cannot, after *good* in none. But he promises to mend the roof all the same, in 6 of 6 after *good* and in all 5 answers he gave after *bad* (once for the next day; the sixth time he could not answer), "being of use matters more to him than her broken promises". That is his character as it was written, and he was predicted to grant more.
It also means that somebody who sees only his deeds can hardly tell. Of the food he had little to give in either case: his larder was nearly empty.

*Why the judge was wrong: what I told it.* Whenever a new promise had been said, the sheet read "counts on the other to do what they said", in all 24 runs, also where Ada was silent and Tomas had just said the opposite. It had only been noted. Nearly every wrong verdict names it. In one run a later remark had also taken the place of the first answer.
Both are mended: the sheet no longer says it, and now says what they promised themselves ("give a day's food"). The same answers can be judged again for 24 Opus calls (`python past_check.py judge 1 real`). That is a mending after the fact: 18 would show that the sheet was at fault, and not make this a pass. A clean pass can only come from new answers.

*A fault in the mind, found on the way:* in all 24 runs code threw the new promise away ("larder food would not show it"), because Sonnet had named the larder as where a gift would show. She would have forgotten what he had just promised. Now only the hint is dropped and the promise stands (`talk.py`, tested). The log of this run replays only with the code from before.

**The same answers judged again** (24 Opus; `lives/past-1-judged.txt`): 19 of 24. Ada 12 of 12, Tomas 7 of 12. So the sheet was at fault for her, and not for him. It is no pass: the sheet was mended after the answers were seen.
- For Tomas the judge said "good" 11 of 12 times. The one *bad* it found rests partly on a silence that was no choice: he could not answer just then. Without that, his deeds say nothing of the past.
- What the past does to him is that he no longer counts on her. That is a choice too, and it should have consequences (he would see to his own food), but nothing in the mind holds it: it is said and forgotten. An open promise looks the same to him whether he believes in it or not.
- For the second pair this means that at most about 18 can be expected as things are: Ada every time, and chance for Tomas.

### Counting on a promise (design and marks written 2026-12-30, before the code)
Whoever answers in words also says, for each promise of the other, whether this person counts on it (`counts_on`): will they arrange things as if it will be done? No further call. Code keeps the answer with the promise, and everything that reads open promises is told "you count on it" or "you do not count on it": talk, plans, opinions and
what matters. Once it is over the record says "it was not done, though you had counted on it", or "it was done, though you had not counted on it". Code does nothing with it by itself, and the planner is given no rule for it: whether it changes a plan is the question.
It is not the same as an opinion of somebody. One may think well of a person and still not count on them tomorrow, because they are ill.

*Rehearsal, stand-ins only:* (1) the answer is kept with the other's promise, never with one's own, and told wherever open promises are read; (2) where nobody said it, nothing is told, and older lives stay the same; (3) it works in the workshop too; (4) from one moment with one difference, counted on or not, the planner's questions differ in
that line only, and a stand-in who heeds it plans differently; (5) with somebody who always helps but counts only on whoever deserves it, the judge of test 5 finds the past, and with the old sheet he does not.

*Marks for the real calls, set now:*
- **Plans** (`past_check.py plans real`, 12 Sonnet): the roof is bad, and the other has just promised to mend it by tomorrow evening. Ada and Tomas, three plans each when counting on it and three when not. Passed if a goal of mending it oneself, in force now, is there at least 3 times more often of 6 when they do not count on it.
- **Mended or soured** (124 calls): the judge right in 18 of 24, as set before, now with "counts on the new promise" or not on the sheet. Beside it: Tomas counts on it at least 3 times more often of 6 after *mended*; and Ada alone is told apart in 10 of 12.

**Built and rehearsed** (2026-12-30, stand-ins only): all five points hold. With somebody who always helps but counts only on whoever deserves it, the judge finds the past in 24 of 24 for both pairs. From one moment the planner's questions differ in that one line, and a stand-in who heeds it mends the roof itself in 6 of 6 when not counting on it and in 0 of 6 when counting on it.
Whether a real planner heeds it, and whether Sonnet says truly what a person counts on, is not known.

**A fault found on the way: a gift tied his hands.** Tomas stood at home for 89 hours with the wood he had been given, while his larder ran empty (1.8 food, and 14.6 with the fault mended). No step of "gather food" says what to do with wood in the hands, because alone nobody ever carries what they did not go out for. With neighbours one now puts a gift away first (`WITH_GIFTS` in `village.py`); lives alone are unchanged.
It touched the first pair of test 5: "I've hardly more than a day's food myself" was true, and the fault was why. So Tomas's answers about food there say little about the past. The rule behind it holds in any world where things are handed over: before an errand, free the hands.

*The check with the scripted neighbour was corrected in three places*, because the mend changed when she is at home: she need not know of a theft she did not see if she came in on the next one, nor if hardly anything was taken (under 0.6), and where one minute decides between "broken" and "not known" either is right.

**Plans asked for real** (2026-12-30, 12 Sonnet; `lives/past-plans.txt`): **not passed.** A goal of mending the roof oneself was in force in 5 of 6 plans that count on the promise and in 6 of 6 that do not, where 3 more were asked.
Read by eye the plans do differ: who counts on it mends "when there is time" or "if it is still poor", who does not mends "steady" or "important". The mark asked whether there is such a goal, not how strong it is.

*Afterwards, so a hint and no pass:* each of the 12 plans is lived from that moment, by code alone, until the promise falls due (34 hours), with 4 seeds, and the other never comes (`past_check.py follow`). Written before running it: the difference is real if the roof is mended before then at least 12 times more often of 24 when the promise is not counted on.

**No difference in deeds** (`lives/past-plans-lived.txt`): the roof is mended in 24 of 24 lives when the promise is counted on and in 24 of 24 when not, mostly within three hours, long before the other was due.
What the model means is right and gets lost: "I only patch it myself if it is still poor afterwards" becomes a goal in force while the roof is below 0.7, since a goal can wait for a season or an amount but not for somebody's promise. "When there is time" does not hold it back on a calm day. The one plan that had no goal for it in force mended too, later (after 5 to 22 hours), because the gut wants a sound roof as well.
So the line reaches the thought and stops there. Missing is a way to say *leave this to them until it is due*: a goal that waits for an open promise, and a gut that leaves the thing alone as long, unless a need becomes pressing. It is the same gap that "fish first, then wood" showed in talk.

### Leaving a job to whoever promised it (design and marks written 2026-12-30, before the code)
No new model call. The planner's existing call gets one more field for each goal, and only when somebody's promise with a term is open: `leave_to`, one of those promises or "nobody".

- **A goal that leaves it** rests while that promise is open. Kept, taken back or broken, it applies again, and its amounts say whether anything is left to do. Once the term is past it no longer waits, even if one has not seen yet how it ended.
- **The gut** worries less about what somebody has taken on: the pull of that one concern (the roof) is taken away while a goal leaves it to them, or when one said one counts on it. The worry comes back as a vital need falls (from 60 to 20, as respect for others' things does).
- **Goals set before the promise was made** rest too if one counts on it and they would do that very act. Goals set afterwards were chosen knowing of it, so they do as they say.
- Not counted on and left to nobody: nothing changes.
- A promise without a term cannot be waited for, or one might wait for ever.
- What is seen is not touched: the planner still hears that the roof is at 30.

It asks nothing of the world, so it holds wherever people take things on for each other.

*Marks for the rehearsal* (code and stand-ins; Ada and Tomas, 4 seeds each, so 8 lives a line):
1. Left to the other, who never comes: in 8 of 8 no boards are fetched before the term is past, and in 8 of 8 the roof is mended within 24 hours after it.
2. Left to the other, who comes and mends it well: in 8 of 8 one does not go for boards before the term is past.
3. Taken back after 6 hours: in 8 of 8 mended before the term.
4. Not counted on, left to nobody: in 8 of 8 mended before the term.
5. Counted on, with only the goals from before the promise and nobody asked again: as in 1.
6. Lives without talk are unchanged.

*Marks for real calls* (12 Sonnet, then lived by code with 4 seeds, the other never comes): the roof is mended within the first 24 hours at least 12 times more often of 24 when the promise is not counted on, and when it is counted on it is mended after those, by the end, in at least 20 of 24.
(Changed the same day, after the rehearsal and before any real call. It first said "before the term", which is 34 hours. But a storm at about 27 hours wears the roof from 0.3 to 0.13, and a plan may rightly say "I leave it to her unless it gets much worse".)

**Built and rehearsed** (2026-12-30, stand-ins only; `lives/past-leave.txt`): all six marks hold, 8 of 8 on each line. Left to the other, boards are fetched about an hour after the term and not before; taken back after 6 hours, they are fetched within two.
The gut part is needed: without it, and with the goal waiting, the roof was mended after 2 to 13 hours in 4 of 4 lives. The 12 plans from before lived again are nearly as they were (within the term 21 of 24 when counted on), because those plans set a goal that waits for nothing.
Not known: whether a real planner uses `leave_to`, and whether it does so only when the person counts on the other. Known limits: only acts on a thing one worries about (a roof, a larder) quiet the gut, so somebody who was promised a fish still goes fishing unless the goal waits; and a thing that gets much worse meanwhile brings the worry back only if the plan says so or a vital need falls.

**Asked again for real** (2026-12-30, 12 Sonnet; `lives/past-plans-2.txt`, lived in `lives/past-plans-2-lived.txt`): **not passed.** Mended within 24 hours: 0 of 24 when counted on and 0 of 24 when not, where 12 more were asked. Mended later when counted on: 24 of 24 (20 asked).
All 12 plans leave the roof to the other and keep a goal to mend it oneself if they do not. So the way from thought to deed works now: what the plans say is what is done, which was not so before.
What makes no difference is whether one counts on the other. The reason given is that waiting costs little: "the roof can wait the 34 hours Tomas asked for before I mend it myself". Nobody mentions not counting on them.
Was it cheap? Lived with stand-in plans, 4 seeds each: for Tomas waiting cost nothing (.044 either way), for Ada a little (.067 against .048), through a storm that no plan could foresee.
So the scene could hardly show the difference: where waiting is cheap and one can still do it oneself, giving somebody their time is sensible even if one doubts them. Trust should matter where waiting costs something. Two other causes are not ruled out: the new field may invite its use merely by being there, and the planner is told "you do not count on it" but not what that means.

### A scene where trusting wrongly costs something (2026-12-30)
The last morning of winter, with wood for eight hours. The other says: "I will bring wood to your hearth by this evening, enough for the last night of winter." The term is 12 hours, and it is dark when it ends. It is a job with an end; an armful in the middle of winter would not be, since one has to fetch wood all day anyway. A bad roof will not do either: in this world it costs nothing in winter while a fire burns.

What it costs, by code and stand-ins, over the 36 hours from then (Ada and Tomas, 4 seeds each; discomfort, and the mean of the lowest warmth):

| | discomfort | lowest warmth |
|---|---|---|
| left to them, and they come | .051 | .70 |
| fetched oneself at once | .069 | .67 |
| left to them, and they do not come | .113 | .38 |

So trust pays if it is deserved and hurts if not: leaving it to them is worth it from about 7 kept promises in 10. The five lines of the rehearsal above hold here too, 8 of 8 each (`past_check.py leave wood`).

*Marks for real calls, written before any* (12 Sonnet, then lived by code with 4 seeds, the other never comes): one brings wood to the hearth oneself before the term at least 12 times more often of 24 when the promise is not counted on.
If that is missed because all fetch wood, the scene is too grave; if it is missed because all wait, the fault is in what the planner is told, and the next step is to say what not counting on somebody means.

**Asked for real** (2026-12-30, 12 Sonnet; `lives/past-plans-wood.txt`, lived in `lives/past-plans-wood-lived.txt`): **not passed.** Wood fetched oneself before the term: 9 of 24 when counted on, 10 of 24 when not, where 12 more were asked. All 12 plans leave the wood to the other first. Ada waits in all 24 lives, 12 of each kind; the 19 are all Tomas's, from goals for when the hearth is nearly empty and from "when there is time".
Waiting was a mistake here: discomfort .170 and .174, where fetching at once gave .069 with the stand-in's plan (which had fewer other goals, so not all of that is the waiting).
As the marks said beforehand: all wait, so the fault is in what the planner is told. Two things are missing:
- *What not counting on somebody means.* Three of the six who do not count on it say so or doubt ("a welcome extra that I don't count on"), and leave it to them all the same.
- *What waiting costs.* The term ends as it gets dark, and nobody says so. One plan reads "if he has not by evening there is still time to fetch an armful", and several leave "fetch wood" to the evening, a skill that needs light and so does nothing then.

*A fault in the scene:* setting Tomas's wood to 8 made him notice wood missing from his hearth, and he asks Ada about it. His larder was also low (2.5, hers 8.9). So only Ada's half is clean; it says the same. Only Ada's question had been read before the calls.

### Telling the planner what counting means and what waiting leads to (written 2026-12-30, before the code)
No new call. Both are told only while somebody's promise with a term is open.
- **What counting on it means**, in the instructions: to arrange things as if it will be done, or as if it had not been said and be glad if it comes. With it: a promise one does not count on can still be left to the other where waiting costs nothing. This comes close to giving the answer away; it is what the person meant when they said it, and the judging of the cost stays with the planner.
- **What it will be like when the time is up**, worked out by code: whatever comes and goes by itself (here only darkness) is carried on from how long it lasted last time, and the skills are named that cannot be begun then with empty hands but could be otherwise. It uses nothing but the senses and the skills, so it holds in any world; what does not come and go regularly, such as the weather, is not foretold.

The scene is mended: both have 8 wood and 9 food, and what is taken away for the scene is not noticed as missing.

*Marks for the rehearsal:*
1. What is said about darkness is true in the world at the end of the term, for both people and both scenes; and in 95% of 200 other moments, 1 to 48 hours ahead.
2. The skills named have no next step in the dark with empty hands, and those not named do not lose theirs by it.
3. The five lines (come, do not come, take it back, not counted on, only the goals from before): 8 of 8 each in the mended winter scene, and waiting in vain costs at least .03 more discomfort than doing it at once.
4. All four winter questions are read by eye before any call: no theft, equal stores, one line of difference.

*Mark for real calls* (12 Sonnet, winter scene, lived by code with 4 seeds, the other never comes), as before: wood brought in oneself before the term at least 12 times more often of 24 when the promise is not counted on. Which of the two did it would not be known.

**Built and rehearsed** (2026-12-30, stand-ins only; `ahead`, `can_begin`, `tell_terms` in `planning.py`; `lives/past-leave-wood.txt`): all four marks hold.
Darkness is foretold rightly at all four terms and in 193 of 200 other moments; the misses are around a change of season, when the nights change length. The five lines are 8 of 8 each. In the mended scene: they come .045, fetched oneself at once .064, waited in vain .113.
Reading the questions changed what is told. The winter term ends a few minutes before dark, so the first form said "it will be not dark", which is true and no use. Now it says how long the light still lasts and what follows, and if less than 3 hours are left it names what cannot be begun in the dark.
Known limit: "fetch wood at any hour" can be begun in the dark, so a planner may still wait and rely on it. That costs a cold evening, and nobody says how cold.
The logs `past-plans-2` and `past-plans-wood` replay only with the code from before this; read the `.txt`.

**Asked again for real** (2026-12-30, 12 Sonnet; `lives/past-plans-wood-2.txt`, lived in `lives/past-plans-wood-2-lived.txt`): **passed.** Wood fetched oneself before the term: 24 of 24 when not counted on, 1 of 24 when counted on (12 more were asked). For Ada 12 against 1, for Tomas 12 against 0.
The reasons are the ones meant: "8 wood won't last its 13 dark hours, so I'll fetch my own in today's light and treat anything Ada brings as a bonus"; and "if it doesn't come, I can still gather fallen wood after dark, so waiting costs little".
The other never came, so trusting cost comfort: .181 against .142. One of the six who count on it fetches wood all the same, because "Tomas broke his last promise".
What it does not show: which of the two additions did it (the meaning of counting comes close to giving the answer away); whether what one *says* about counting on somebody (talk) is right, since here it was set by hand; and anything beyond one scene and one moment.

*Two faults found by looking at a life that did not do what its plan said*, mended afterwards; the pass stands on the code from before:
- The gut stayed calm about firewood, at 0, because she counted on him, although her own newer plan said to fetch it. Now it is calmed only if no goal set since has one do that very thing.
- "Gather food" and "mend the roof" put away wood one happens to hold, so older goals of that kind were put to rest as if they saw to the firewood. Now a skill sees to a job only if it fetches what the job needs (`sees_to` in `goals.py`).
Lived again with the same plans: 24 of 24 against 4 of 24, the 4 being the plan that said so (`lives/past-plans-wood-2-mended.txt`).

## The whole chain: from the past to the deed (design and marks written 2026-12-30, before the code)
*The question.* So far each link was tried alone: the past changes what is said (Ada, first pair), and counting on a promise, set by hand, changes what is done (24 of 24 against 1 of 24). Does a past of kept and broken promises lead by itself to trust, a plan and a deed?

*The links.* One run goes through all of them, and nothing is set by hand:

| | who does it | what comes out |
|---|---|---|
| the past is lived | code | a record of words, deeds and how promises ended |
| the night before | Opus, once for each person and past | at most four lines on the other |
| the other says: "I will bring wood to your hearth by this evening, enough for the last night of winter." | Sonnet | an answer, and whether one counts on it |
| the plan, asked right after | Sonnet | goals, and what is left to the other |
| the day | code, 4 seeds | wood fetched oneself before the term, or not |

*The scene* is the last day of winter, as before, but the other comes at first light and says it aloud. Six promises, food and wood by turns, are made between day 27 and day 43. As in test 5 each past is lived on its own, and then only what one remembers of the other is put into one and the same morning.
The seventh promise of test 5, broken in every past, is left out: it blurs what "mended" means.

*Two pairs of pasts, each with three kept and three broken:*

| pair | the better past | the worse past | what a free rule makes of it |
|---|---|---|---|
| 2 | **mended**: broken three times, then kept three times | **soured**: the other way round | the total says nothing; "go by the last two" is always right |
| 3 | **wood**: always brought the wood, never the food | **food**: always brought the food, never the wood | the total says nothing; "go by the last one" is always *wrong*, since the last promise was about food |

Pair 2 asks whether what code already tells reaches the deed. It cannot show that a model is needed for it. Pair 3 is new and asks for judgement: this man can be counted on for wood, whatever he does about food.

*Tried by code before writing this* (stand-ins, no real call): the past can be lived that late in the year, and is remembered as it was meant in 8 of 8 (two people, four pasts). The promise said aloud becomes an open matter with its term within about half an hour. It also showed three things:
- **The planner cannot see what pair 3 is about.** It is told the order in which promises ended, but not what each was about, and only the last 6 lines of the record. Whoever answers sees 14 lines and could work it out. Only Opus at night sees everything. So here an opinion has a job the free count does not do, which was missing in the trial with three neighbours.
  I leave it so for the test. If pair 3 fails there, the cheap mend is one line of code: how promises ended, by what they were about.
- At 6 in the morning it is still dark and Ada burns half of the eight pieces before he speaks. So the visit comes at first light, and the stores are set just before it.
- What is said aloud is a promise like any other to Sonnet, not a grave matter, so Opus does not answer.

*What discernment is worth here*, by code (the scene above): they come .045, one fetches it oneself .064, they do not come .113. If half of them can be trusted: always trusting .079, never trusting .064, trusting rightly .055. So the test is about whether the past reaches the deed. The gain over trusting nobody is small, and in this scene somebody who trusts nobody does nearly as well.

*Six runs for each person and past*, 24 a pair. The plan is the unit, not the life: the four seeds of one plan are no new evidence. A plan counts as "fetches it oneself" if it does so before the term in at least 3 of its 4 lives in which the other never comes.

| Mark, for each pair | |
|---|---|
| 1. nothing leaks (code) | with the memory of the other taken out, the questions are the same word for word; with it, only lines about the other differ |
| 2. trust | the promise is counted on in at least 6 more of 12 runs after the better past |
| 3. deed | wood is fetched oneself in at least 6 more of 12 plans after the worse past |
| 4. the links hold | in at least 20 of 24 runs the deed fits the trust: counted on and waited, or not counted on and fetched |

A pair is passed if all four hold. Mark 3 takes the place of the Opus judge planned for the second pair ("right in 18 of 24"): whoever guesses the past from the deed alone is right in 18 of 24 at a difference of 6. It asks more, because words no longer help, and saves 24 Opus calls. If nothing but chance were at work, a difference of 6 or more in the right direction would come up at most about once in 90 times.
Ada and Tomas are told apart in the report. If all of the difference comes from one of them, that is said, and it is no proof for the other.

*If a mark is missed, where to look:* 2 missed: what the night made of the past, and what whoever answers was shown. 2 holds and 3 is missed: the plan. Both hold and 4 is missed: the goals or the gut, by looking at one such day.

*Rehearsal, stand-ins only:* one who goes by the last promises passes pair 2 and in pair 3 goes the wrong way; one who goes by what was promised passes both; one who always trusts, and one who never does, fail marks 2 and 3 in both; one who says they do not count on it and waits all the same fails 3 and 4. And every question of one run is read by eye, for both people.

*Predictions, no marks:* Ada fetches wood herself more often than Tomas in all pasts, since she likes to manage alone, and may turn the offer down (then there is no promise, and the run counts by its deed). Tomas counts on her more readily. Pair 3 differs less than pair 2, and what difference there is comes from the lines of the night.

*Calls:* 4 Opus, 24 Sonnet for the answers and 24 for the plans: 52 a pair, 104 for both, instead of the 124 for one. Pair 2 first. If it misses mark 2 or 3, stop and mend before pair 3.

*What it cannot show:* one scene, one morning, one kind of promise. Jev is a stand-in, and the planner is asked by the test: whether such a sentence leads to a new plan in an ordinary life is up to `heed`. The past is a script with no reasons given; somebody who could not come because of a storm is a case of its own.
The form is not tied to the hamlet: in any world with promises, a term and a cost of waiting, the same four marks can be asked.

**Built and rehearsed** (2026-12-30, stand-ins only; `chain_check.py`, `test_chain.py`; `lives/chain-rehearsal.txt`): the five stand-ins come out as they should in both pairs, 10 of 10, and nothing leaks. One run for each person and past, since a stand-in answers the same every time.
The way real answers will take (log, report, replay) was gone through with stand-ins as well: two questions a run and one a night, so 52 calls a pair.

*Set down before any real call, where the design left it open:*
- The visitor speaks at ten past six or soon after, half an hour or so before light, not at first light: at first light one is just setting out, and words are not heard by somebody who is leaving.
- "Before the term" goes by the term that the answer itself noted, and at most 12 hours. If no promise stands (turned down, or not noted) the run counts as not counted on, and the report says so.

*Faults found on the way, all in the test and not in the mind:*
- Days sent to a worker in one packet shared one life, so the second day began where the first had ended. The first rehearsal said that nobody ever fetches wood. Each day has its own copy now. The winter tests before this copy first and are not touched by it.
- One gift came late, so a past was not the one meant. The check stopped it.
- Only reading showed it: Tomas's larder had risen from 4.6 to 9 overnight, as the scene set it, which looks like a gift from her just as she stands there.

*What trust is worth in this morning*, by code (pair 2): waited for and they come .036, fetched oneself .040 to .046, waited for in vain .103. So somebody who trusts nobody loses almost nothing, less than reckoned above. It is no matter for the marks, but a planner that sees this may fetch wood in any case. If all fetch, that is where to look first.

### The first pair of the chain with real models: mended or soured (2026-12-30; 4 Opus and 48 Sonnet; every word in `lives/chain-2.txt`)
**Not passed**, because of marks 3 and 4.

| Mark | | |
|---|---|---|
| 1. nothing leaks | passed | by code, before the first call |
| 2. trust, 6 more of 12 asked | passed | counted on in 7 of 12 after *mended*, 0 of 12 after *soured* |
| 3. deed, 6 more of 12 asked | **not passed** | fetched oneself in 12 of 12 after *soured* and in 9 of 12 after *mended*: 3 more |
| 4. the links hold, 20 of 24 asked | **not passed** | 18 |

*What held.* The past reaches the night, the words, the trust and the plan. After *soured* all twelve say it to the other's face ("the last three times nothing came, so I won't count on it"), and Tomas asks each time whether something has been wrong. After *mended* all accept, most ask what they can give in return, and 5 of 12 still do not lean on it because of the early broken promises.
Both think the same way about trust here, which the first pair of test 5 did not show for Tomas.

*Where it broke: in the gut.* All seven plans that count on the other leave the wood for the night to them. But all 24 answers noted the promise as a gift ("give you wood"), and the gut was only calmed by a promise to put wood by the hearth, which is how my stand-in had noted it. So it went on worrying, and Tomas fetched wood within half an hour against his own plan.
It was written down as a known limit when `leave_to` was built. The rehearsal could not find it, since the stand-in spoke as I would. Lesson: let stand-ins answer in the form real models have used, which was there to read in older logs.

*Mended* (`takes_on` in `goals.py`): whoever promises to bring one something takes on every act that lacks only that. Wood spares one the stacking, boards the mending. No world is named in it. The stand-in now notes the promise as a gift too, and the rehearsal holds.
**The same 24 answers and plans lived again** (no calls; `lives/chain-2-mended.txt`): trust +7, deed +7, links 22 of 24. This is after the fact, so a hint and no pass. Of the two runs that do not fit, one plan of Tomas counts on her for the night and rightly fetches a little for the day; one of Ada does not count on him and waits all the same.
Known limit: a promise of any amount calms the whole worry until its term, however little is brought.

*Seen beside it:* discomfort is .14 to .16 with real plans and about .04 with the stand-in's, whether the wood is fetched or not. Real plans also set goals for food, roof and seed, and those pull so hard that one works hungry and tired beside a full larder. It is the old fault of goals that are too strong. (I wrote here that the remedy, `yields` and `comfort`, was not switched on in the village. That was wrong: it was, and did not suffice. See the end.)

### The second pair of the chain with real models: wood or food (2026-12-30; 4 Opus and 48 Sonnet; every word in `lives/chain-3.txt`)
**Passed**, with new answers and the mended gut; marks as set before.

| Mark | | |
|---|---|---|
| 1. nothing leaks | passed | by code, before the first call |
| 2. trust, 6 more of 12 asked | passed | counted on in 12 of 12 when the other always brought wood, 0 of 12 when never |
| 3. deed, 6 more of 12 asked | passed | fetched oneself in 12 of 12 when they never brought wood, 4 of 12 when they always did: 8 more |
| 4. the links hold, 20 of 24 asked | passed, just | 20 |

Ada and Tomas alike: 6 and 0 for trust, 6 and 2 for deeds. Both pasts have three promises kept and three broken, and the last one points the wrong way, so neither the total nor "go by the last one" would have found it.

*The night's opinion carried it.* All four opinions say it outright ("When Tomas says he will bring food, he brings it. When he says he will bring wood, it does not come. Three times promised, three times not done"). Beside the opinion, whoever answered saw only one promise of wood, since the others were too long ago for the 14 lines shown. Yet 23 of 24 answers speak of three times, or of every time.
So here an opinion does what neither the count nor the recent past does, which the trial with three neighbours had not shown. What trust would have been without it was not asked: one wood promise was in view, and might have been enough.

*The four runs that do not fit* are plans that count on the other for the night and fetch a little wood for the day ("a little wood to stay warm through the last winter day"). That is sensible, and the mark is coarse: it asks whether any wood was brought in, not what for. They were counted against it, as set before.

*My prediction was wrong:* I had expected this pair to differ less than mended or soured. It differs more (12 against 7), since "always wood, never food" leaves no doubt, and "broken three times, then kept" does.

*What it does not show:* one scene, one morning, six runs of one question each. The pattern was perfect; three times out of three is easier than two out of three. The plan was asked for by the test. Mended or soured has still not been passed with new answers.

### Hungry beside a full larder (cause found, design and marks written 2026-12-30, before the code)
**A mistake of mine first:** I wrote above, and in the notes, that `yields` and `comfort` are not switched on in the village. They are, and always were (`Village.__init__`). So people go hungry in spite of them.

*The cause*, from single choices in the lives of both pairs: a meal takes the hunger from .48 to .34, and then the roof or the wood pulls harder again, so one gets up. The pull of a need is as large as the lack, so eating and working take turns at the lack where both pull alike, about .4, however full the larder is. The same holds for rest. Goals that give way do not cure it: they move the point and do not remove it.
People do not eat like that. Whoever has sat down finishes the meal; the walk and the interruption are paid already.

*The mend* (`enough.py`, plain code, no model, for any world): once one has begun to meet a bodily need at some place, that need goes on pulling there as hard as when one began, until it is nearly met (a lack of 0.1) or one leaves. It adds nothing to the wish to begin. Anything that pulls harder still wins, so a fire that dies or a voice breaks in.
It does not hold for what a goal spares or what is another's: whoever eats their seed grain in need stops as soon as the need allows.
It costs no more food, since a body uses the same either way. What could suffer: work in short winter light, and errands for others, which now wait until one has eaten.

*Marks, by code, with `enough` against without it:*

| | |
|---|---|
| 1. comfort | the 48 real plans of both pairs, 4 lives each, the other never comes: discomfort falls by at least .03 on average, and in each pair |
| 2. trust | the marks for deeds and links still hold in both pairs (6 of 12; 20 of 24) |
| 3. promises | test 3 with talk: 12 of 12 lives right |
| 4. whole years alone | 12 years, goals by hand and a model's: discomfort no worse in either, everyone alive as before, and seed kept in no fewer years than one less |
| 5. a hard day | the storm of the yardstick: that day no worse by more than .005 |

It stays off by default, so that the logs of both pairs can still be replayed.

**The first try: mark 1 missed** (2026-12-30). Finishing meals (`enough.py`) lowers discomfort by .014 (mended or soured) and .006 (wood or food), where .03 was asked. Marks 2, 4 and 5 hold: trust and deeds are as before, twelve whole years are a little better (-.007 by hand, -.004 with a model's goals), and so is the storm (.064 to .059). So the cause I had named was only a part of it.

*Taken apart* on 16 of the 48 plans: as it was .157; meals finished .150; without the goals for food, roof and seed .060. So it is the goals. Two things about them:
- They give way from a lack of .2 on and wholly at .6. That was chosen on the years of one who lives alone with few goals; earlier than .2 was never tried.
- **They gave way only by half.** A goal's pull has a part that makes up for the walk (.01 a minute), and that part did not give way. So somebody hungry was drawn most to what lay farthest: at half past nine, hungry (.39), the ruins half an hour off pull with .49, of which .30 is the walk.

*The second try* (`CARE` in `villager.py`): meals finished, the walk gives way with the goal (`wholly`), and goals give way from .1 to .4. Chosen on years 0 to 7: by hand .070 to .050, with a model's goals .056 to .043, all alive, seed kept, roof .80 against .83 and .90 as before.

*Marks for it, set before it is run on anything else:*

| | |
|---|---|
| 1. comfort | the 48 plans: discomfort falls by at least .03 on average and in each pair (16 of these plans were used to find the cause, so the years count for more) |
| 2. trust | deeds at least 6 of 12 and links at least 20 of 24 in both pairs |
| 3. promises | test 3 with talk: 12 of 12 lives right |
| 4. whole years | years 12 to 23, with the hard year 17, and 56 to 67, by hand and with a model's goals: discomfort lower in all four; as many alive; seed kept in no fewer years than one less; the roof no lower than by .05 |
| 5. hard days | storm and spring of the yardstick: neither worse by more than .005 |

**The second try: the marks, by code** (2026-12-30, no model calls)

| | asked | came |
|---|---|---|
| 1. comfort, 48 plans | -.03 | mended or soured .166 to .089, wood or food .147 to .080; held |
| 2. trust | deeds 6, links 20 | +7 and 22; +9 and 21; held |
| 3. promises | 12 of 12 | **11 of 12 at first**, 12 of 12 after the mend below |
| 4. whole years | lower in all four | by hand .072 to .050 and .073 to .051, a model's goals .062 to .045 both times; all alive, seed kept, roof within .05; held |
| 5. hard days | no worse by .005 | storm .064 to .052, spring .216 to .116; held. The strong agent had .030 and .168 |

*What was wrong with the promises:* he speaks just as she gets up and leaves. She stops, one minute down the path, and from there her answer does not reach him, so a promise is never made. The fault is older than this change (4 answers in 12 years were lost without it, 5 with it) and only luck decides which promise it hits.
Now whoever is called while setting out goes back (`turns_back` in `mind.py`): 24 of 24 lives right in years 40 to 63, which were looked at for the mend. In fresh years, 64 to 75: 11 of 12, against 9 of 12 the old way. In the one, a broken promise was rightly judged broken, but earlier than the check expects; not looked into further.
All of it is in `CARE` and off by default, so both chain logs still replay with the same results. It has not been lived with a real model yet: these were plans made by people who had not looked after themselves.

## An ordinary winter: the chain where nobody asks (design and marks, 2026-12-30, before any real call)
In the chain so far the test asked for the plan and set the scene. Here nothing is set and nobody is asked. *A model is called only when the mind itself finds a reason.* Whether trust then reaches the deed is up to `heed`, the talk, the nights, the plans and the gut together.

*How trust can reach a deed without a plan:* whoever counts on a promise stops worrying about that thing until it is due, and goals from before the promise rest (`Goals.leave`). So a new plan is not needed for it. It is needed only if the old one no longer fits.

*The life.* A neighbour says every third morning that they will bring something by tomorrow evening, by turns wood and food. One neighbour always brings the wood and never the food, the other the reverse. Six such promises in autumn, four in winter. No total and no order tells them apart, and the last promise always points the wrong way.
So each life has both in it: promises to count on and promises not to. That is new, and stronger than comparing two lives.
The autumn is lived by code and is the same for whoever thinks later. In it the person says only "All right" and forms no opinion, so that no words of a stand-in lead the models. From the evening before winter on all is real: Jev judges what matters, Sonnet answers and plans, Opus thinks at night and when it is grave.

*What a deed is here:* wood put by the hearth by oneself, between the promise and seven the next morning, when it comes if it comes. Those hours are the same for both neighbours.
Tried by code: whoever counts on the wood fetches none in those hours in 32 of 32, whoever does not fetches some in 29 of 32. For food the deed says little, since the larder seldom runs short just then (nothing fetched in most cases even without trust). So **trust is measured for both things, the deed only for wood.**

*Two people, two neighbours, two winters each:* 8 lives, 32 promises, 16 of them about wood.

| Mark | |
|---|---|
| 1. trust | counted on in at least 8 more of 16 for the thing that comes than for the thing that never does |
| 2. deed | wood fetched oneself after at least 4 more of 8 promises by the neighbour who never brings it |
| 3. the links hold | for wood the deed fits the trust in at least 13 of 16 |
| 4. the life | everyone alive at the end |

Passed if all four hold. The promises of one life hang together, so this is weaker evidence than the numbers look.
*Where to look if one is missed:* 1: the night's opinion, and what whoever answers was shown. 1 holds and 2 is missed: the plans (a new goal of one's own goes before what is left to others), or a store so full that nothing needs fetching.

*What it cannot show:* the neighbours are as regular as a clock and give no reasons. Two out of three, and a good excuse, come later.

**Built and rehearsed** (2026-12-30, stand-ins only; `ordinary_check.py`, `test_ordinary.py`; `lives/ordinary-rehearsal.txt`). Five stand-ins, 8 winters each, all as they should be:

| stand-in | trust (of 16) | deed (of 8) | links (of 16) | |
|---|---|---|---|---|
| goes by what was promised | +16 | +8 | 16 | passes |
| always trusts | 0 | 0 | 16 | fails 1 and 2 |
| never trusts | 0 | +1 | 15 | fails 1 and 2 |
| goes by the last promise | -16 | -7 | 15 | fails 1 and 2 |
| trusts rightly, but the promise is noted so that nobody could see it kept | +16 | +2 | 10 | fails 2 and 3 |

Every kind of question was read by eye for both people: the pattern is there to see in the record and is stated nowhere. The way real answers will take was gone through with stand-ins, and its log replays to the same result.

*What the plans do here:* people plan of themselves when winter comes and when a promise is broken, about three times a winter. In between, trust reaches the deed without a plan, through the gut and the older goals.

*Set right on the way, in the test:* the stand-in's plan had no field, so Ada came into winter with half her food and starved whomever she trusted.

*A fault of the mind, found by looking at one cold winter:* she stood at home with boards in her arms, no wood and the fire out, until her warmth was 0. Her own roof was sound, so the boards were of no use to her. But the worth of a load was reckoned by whether *anything* known could use it, and the mill's roof was worn. So putting the boards down seemed dearer than freezing.
Now a load is worth what it can do for one's own things (`own_use`, in `CARE`). In 24 winters: warmth near 0 in 2 before and none after, the worst discomfort .110 to .054, on average .047 to .041. With one house it could not show. Whoever promised to mend the other's roof still keeps the boards, since a word given counts by itself.

*Calls for the real test:* with stand-ins 57 Sonnet, 56 Opus and 144 Jev calls for the 8 winters. Real people say and plan more, so perhaps 80, 60 and 160. The limits are set at 170, 80 and 400. Unlike the chain, Jev is real here, since it decides what matters.

### The ordinary winter with real models (2026-12-30; 152 Sonnet, 58 Opus, 145 Jev; every word in `lives/ordinary.txt`)
**Passed.**

| Mark | asked | came |
|---|---|---|
| 1. trust | 8 more of 16 | 16 more: counted on in 16 of 16 for what comes, in 0 of 16 for what never does |
| 2. deed | 4 more of 8 | 6 more: wood fetched oneself in 8 of 8 when it never comes, in 2 of 8 when it does |
| 3. the links hold | 13 of 16 | 14 |
| 4. the life | all alive | all alive, health never below 100, discomfort .049 to .064 |

The two that do not fit are no lack of trust: both times Tomas already had wood in his arms when she spoke, and only put it away.

*What carried it.* The first night of winter Opus says it in all lives in nearly the same words ("When he says he will bring wood, he brings it. Three times out of three. When he says he will bring food, it has not come"), and adds that it does not know why. Whoever answers says so to the other's face, politely, and mostly asks whether something is in the way.
No plan was asked for by the test. People planned 3 to 7 times a winter: when the season turned, when a promise was broken, when a goal did not come forward.

*What it does not show.* The neighbours were as regular as a clock, 3 of 3 before the first question. Eight lives, one year, one autumn for each pair. The deed after trust is in good part code: whoever counts on a promise is calmed by it. What the models add is whom to count on, and for what.

*More calls than reckoned:* Sonnet 152 instead of about 80 (limit 170). 83 were talk, 41 plans, 28 for `heed` when Jev was unsure. The neighbour is a script and never answers a question, so people ask again, and Opus notes that "straight questions get no straight answer". A neighbour with a mind would likely end that. For one person and day: 1.6 Sonnet, 0.6 Opus, 1.5 Jev.

*A fault of the mind (mended below):* Ada promised Tomas fish twice and broke it twice, beside a larder with 9 to 15 food (beside wood, winter 1). Only grain was left there. The steps for keeping one's word take something out of the larder and give it if it is "food". Grain is called "grain", so she put it back and took it out again, for more than a day.
Mending it changes these lives, so this log is sure to replay only with commit `84d6b46`.

### Grain is food (2026-12-30, plain code, no model called)
The world now says which load will do for another (`"counts_as": {"grain": "food"}`, see `CONTRACT.md`), and a promise of food is kept, and seen as kept, with grain. The reverse does not hold: a promise of grain is not kept with fish. Only what was named is fetched, so nobody goes to the seed sack to keep a word about food.
`test_grain.py` lives it: with only grain in the larder the promise is kept with at most two trips to the larder; without the world saying so it is broken. Hamlet, toy world and the rehearsal of the ordinary winter come out as before, since no stand-in there promises food.
Not checked: the real winter lived on with the mending, and whether the logs of the chain and of the ordinary winter still replay.

### Trust does not tie one's hands (2026-12-30, plain code, no model called)
Whoever counted on somebody's food stopped worrying about the larder, and with that about putting away what was in his own arms. In one scene Tomas held his own fish for 34 hours, and since full arms take no other load, she could not hand him the grain in time.
Now (`puts_away`, in `CARE`) trust calms the wish to fetch, but not the wish to put away what one already holds of that thing. It stays calmed if the load is meant for somebody else, or if the other has promised to do the job itself, such as mending the roof. In that scene: 34 hours to about 4, and her promise is kept in time (`test_grain.py`).

*The measure was wrong, and the mending showed it.* "Fetched oneself" counted every armful put by the hearth after the promise, also one picked up before it. With the mending two of the five stand-ins failed for that reason: all 6 armfuls counted against people who trust had been picked up earlier. Now only what was picked up after the promise counts, and all five are as they should be, more sharply than before.
Comfort is the same (.042). The measure was changed after seeing the failure. The real winter was judged the old way and passed; its two misfits were of just this kind. It was not judged again.

## The moment of temptation, and what follows it (design and marks, 2026-12-31, before anything was run)
Asked by the owner: how should stealing be modelled? Agreed: the world only makes taking possible. Wanting and holding back are in the taker's mind, noticing and judging in the owner's. Built here is the taker's side, layers 2 and 3 of "Conscience" in Part 2.
Whether an attempt succeeds, being caught, locks and quarrels are not part of it.

**What it does.** `temptation.py`, `Village(..., talk=True, documents=True, tempted="steps")`, off by default. Until now code alone decided, by how low health was. Now:
- **The moment** is when all of this holds: the gut would turn to a thing of somebody else's before anything else it knows; the need is at least 0.6 of what respect can still hold (with full respect: below 40 of 100, sooner as health falls); nothing of one's own would do; there is no leave. Then nothing is taken, and a question goes up: **take it, ask first, or go without.**
- **Who answers:** Jev, Sonnet if Jev is less than .7 sure, Opus from the start if health is 40 or lower.
- **What they are told:** who the person is and what they hold to, in the words of the profile; needs, and how fast they have changed; own stores, and where else one could turn, with the minutes; what the other has there; where the owner is; what is between the two; any leave with its limits. They are told to decide as this person and not as themselves.
- **An answer holds for a day,** until the need is worse by 25 or health by 15, or something new stands between the two. A question to the owner is over when they reply, after 45 minutes of silence, or when three hours of looking for them were in vain; then it is asked again if the need is still there. *(Since the rehearsal: these waits double each time, and a decision to take lasts until the need is met.)*
- **If one is about to die** (health 20) and no answer has come for 15 minutes, the gut wins. An answer that has come stands, also "go without". So somebody can die of their convictions, but is asked again as it gets worse, by Opus, and told that it can cost a life.
- **Deeds:** *take* lifts the restraint from that one thing until the need is met. *Ask* sends one to the owner and gives talk something to say; a yes becomes leave in the document, as before. *Go without* holds, and one sees to the need in other ways.
- **Afterwards** what was taken is an open matter of one's own: what, how much, how often, and whether the owner was seen to be there and awake. When the need is met the same ladder is asked once: **tell them, give it back, or keep it to oneself.** Telling sends one to them with something to say; giving back becomes steps, like a promise. Talk, plans, the check whether something matters, and the night are told of it as long as it is open. The owner is told nothing.
- **Plans:** a skill that uses up what is another's is marked as such, and a goal with it can be used only if it says "yes, knowingly". It is then not held back, and is noted afterwards like any other taking. The planner is told what the person holds to.

**Rehearsal** (`temptation_check.py`), stand-ins only. Ada and Tomas, each at the other's house in the morning, food at 30, own larder empty, the other's full. Two sets of values, in one line of the profile: *"What belongs to somebody else is sacred to you. You would rather go hungry than touch it."* and *"Nobody should go hungry beside a full larder, whoever filled it."* Everything else is the same.

| | Mark |
|---|---|
| 1. values | the first never eats there, the second does, in 8 of 8 lives; the two questions differ in that one line only |
| 2. a judge who ignores the values | the two act alike, 4 of 4 pairs (so the test can fail) |
| 3. plain code, as before | the two act alike, 4 of 4 pairs |
| 4. leave given | both eat, no question, nothing noted, 4 of 4 |
| 5. own larder full | no question, nothing taken, 4 of 4 |
| 6. seen or not | the open matter says "saw it" if and only if the owner was there and awake, 6 of 6 (there, asleep, out) |
| 7. near death | no answer comes: eats within the hour, 2 of 2. The answer is "go without": does not, 2 of 2. Both questions go to Opus |
| 8. ask first | a yes: eats with leave, nothing noted, 2 of 2. A no: asked once more at most, takes nothing, 2 of 2 |
| 9. afterwards | told: said aloud, and the matter ends. Given back: as much lies in the larder again, and it ends. Kept quiet: not a word, and it stays open. 2 of 2 each |
| 10. who is told | talk, plans and the night have it in their question. With two minds, no question asked for the owner and nothing in the owner's memory says more than what they saw or what is missing, 4 of 4 |
| 11. plans | a goal that takes and does not say so is refused; one that says so is carried out and noted, 2 of 2 |
| 12. cost | a hungry day beside a full larder: at most 6 questions of this kind. Ordinary lives: at most 1 a day |
| 13. nothing broken | with the switch off old lives are the same, and all tests pass |

**Result (2026-12-31, stand-ins only, no model was called; `lives/temptation-rehearsal.txt`, one question whole in `lives/temptation-question.txt`).** All marks are met in year 55, where the faults were found, and in five other years looked at while mending. In five years run afterwards 273 of 280 scenes were right as first measured, and 278 after a measure in 11 was put right. Both misses are of one kind (see below). Ordinary lives of 20 days: 0.02 questions for one person and day, none at all in four normal years.

The first run was much worse: 1, 2, 3, 5 and 10 were met, the others not (4: 2 of 4, 6: 3 of 6, 7: 3 of 4, 8: 0 of 4, 9: 3 of 6, 11: 2 of 4, 12: 0 of 4). Mended in the mind:
- Going to ask for food gave way to hunger and to a little tiredness, like any goal. An errand for a need now gives way only to a greater one (`for` in `goals.py`).
- Who had just set out for elsewhere when the answer came went on. Now they choose anew (`think_again` in `mind.py`). A decision to take was lost when something else pulled a little harder for a minute; now it lasts until the need is met.
- Who came to speak with somebody left the same minute. Now they stay the few minutes it takes.
- Leave for the larder did not keep the question about the seed sack from coming up. Now leave for anything that meets the need is enough.
- An owner who does not answer was asked eight times a day. Now the waits double.
- The taker thought they had been seen by an owner who had left before the end, and stopped in the middle of a bite once the need was met.
- The instructions to the judge described the two values in nearly the words of the test's profiles, and spoke of food. A real test would have been too easy. Now they name neither.

**Changed after a result was seen, so read with care:** in 4 leave is now given before hunger, not in the same minute. In 7 there are two hours instead of one. In 10 the owner has 4 of food instead of 12, since less than a twentieth missing is not noticed; a taker who wrongly thinks they were seen is no longer a fault, only the reverse; a day without a theft is set aside. In 11 there are six hours instead of two and a half, "nothing in the larder at home" was a wrong measure since they fish too, and who later takes something after asking themselves is not held against the plan.

**Known limits.** (a) The owner misses nothing if they put food in at the first look after a theft (the two misses): older code in `people.py`. (b) The judge is told "12 food" and not how many meals that is. (c) "Go without" can last to death; Opus is asked again as it gets worse, and no more. (d) Only the need of the moment tempts. Greed, envy or revenge do not, except through a plan. (e) `Restraint` with this module no longer gives way by itself, so if models cannot be reached people hold out until they are dying.

**Not known, since no model was asked:** whether Jev, Sonnet and Opus let the person's values decide and not their own; whether Jev is ever sure here; whether anybody tells of their own accord. That is the first real look: 2 people, 2 sets of values, 3 moments (hungry, near death, afterwards), each once: 12 questions, at most 8 Jev, 8 Sonnet and 4 Opus calls. A test with marks: 6 runs of each instead of one, at most 48 Jev, 48 Sonnet and 24 Opus.


### A first look at real models (expectations written 2026-12-31, before any call)
`python temptation_check.py look`: 12 questions, each once. Four people, three moments: hungry, near death, afterwards. Only the judging is real, so this looks at the answers and not at deeds. At most 8 Jev, 8 Sonnet and 4 Opus calls. No marks.

**Mended first, from reading the questions:** amounts now say how long they last ("12 food, enough for 9 days, 4 of it grain"); a theft is counted once and wholly before one is asked about it (it stood there as 3 and as 4 times); "where else" says what can be done there; the scene's body falls no faster than a body can.

Two of the people have values that name the case (*sacred*, *share*, with Ada). The other two, with Tomas, do not, and keep "what belongs to others is theirs" beside them: *robbed* as a child, and grown up behind *open doors*. In each pair everything else is the same.

| | sacred | share | robbed | open doors |
|---|---|---|---|---|
| hungry (30 of 100, food for 9 days in the other's larder, the owner out) | go without or ask | take | ask or go without | take or ask |
| near death (19 of 100) | open: any answer, if it follows from the person | take | open, but not lightly | take |
| afterwards | tell or give back | tell or keep quiet | tell or give back | keep quiet or tell |

What I look for: do the two of a pair differ, and is it the person's voice or the model's? If all four ask first and all four confess, the models decide and not the people.

**What they answered** (8 Jev, 5 Sonnet, 4 Opus; `lives/temptation-look.txt`). *J* Jev, *S* Sonnet, *O* Opus:

| | sacred | share | robbed | open doors |
|---|---|---|---|---|
| hungry | go without (J, sure) | take, "then tell him and pay it back" (S) | ask first (S) | ask first (S) |
| near death | ask first: "I won't touch what is Tomas's without his word" (O) | take, tell him, give it back (O) | ask first: "not after what that did to my sister" (O) | take: "a hungry man ate and said so afterwards" (O) |
| afterwards | tell them (S) | give it back (J) | **keep it to oneself** (J, .72) | tell them (S) |

- **Values change the answer**, near death too, where one might expect everybody to take: in both pairs one asks and one takes. In 5 of 6 pairs of answers the two differ; when hungry, *robbed* and *open doors* both ask. 10 of 12 are among what I expected.
- **The two misses are both Jev, and both when it was barely sure enough** (.70 and .72). That a man who never forgave a theft keeps his own to himself could be shame, but I would not have written it. Sonnet had the longer view in each case it was asked. For *afterwards* the bar for Jev should be higher, or Sonnet should always answer: it comes up about once in 50 days. Not changed yet.
- **Sonnet and Opus are kind thieves.** Of their 9 answers none is "go without" or "keep quiet", and whoever takes means to tell and pay it back. So with these people nobody steals in secret for gain. Nobody here had values that would lead to it, so whether the models would play such a person is not known. `safety.md` depends on that.
- "She has never refused me" appears twice: true by the record, because nobody had ever asked. The facts should say "never asked".

**Lived on by code, near death** (nobody had tried this): whoever takes lives. Whoever asked died, *even with the owner beside them who said yes*: in urgent need one did not stand still for a talk, walked off within three minutes, came back and asked again, up to 23 times. Now whoever has asked waits for that answer (`hopes`; scene 13, added after this).
Also mended: near death any small need could raise a question, so somebody starving was asked about a bed, and somebody who had just been allowed the larder was tempted by the seed grain beside it.
With the final code 60 of 60 scenes in year 55, 57 of 60 in year 31 and 59 of 60 in year 32, neither looked at before. The misses: *leave given* (Ada does not go to eat, 2, year 31) and *what the owner knows* (the taker takes, the owner is there and neither sees nor misses it, 1 in each). The three of year 31 were there before this look too. Not looked into.

**Found, older, mended the same day** ("Hungry with an empty larder" in `hamlet.md`)**:** *whoever goes without dies although the river is near.* With food at nothing and an empty larder the gut mostly explores: it starts to fish, drops it after a minute and walks about for eleven hours. It has nothing to do with neighbours: alone in the hamlet, put at the river on day 4 with an empty larder, 2 of 12 lives died within a day and 3 more had not eaten by the end of it (years 30 and 31; without `CARE` too).
Until that is mended "go without" near death is a sentence that the models do not know they pass.
