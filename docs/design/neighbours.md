# Two neighbours

Design, 2026-12-28. The owner agreed to the five choices at the end. **Built: the world (step 1), and memory of people, mine and theirs, and open matters (step 2).** Results at the end. It takes the first step from one mind to several: two people in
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
