# Two neighbours

Design, 2026-12-28. The owner agreed to the five choices at the end. **Built: the world (step 1), memory of people, mine and theirs, and open matters (step 2), and whether something matters (step 3, test 4 passed).** Results at the end. It takes the first step from one mind to several: two people in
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
