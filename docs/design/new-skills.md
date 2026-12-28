# Design: new skills

Draft, 2026-12-28. The owner agreed with the three choices at the end, and added two points:
- **Do not build only for the test world.** Something may be widely useful and show nothing in one test. Use judgement as well as
  tests, imagine other worlds such as Minecraft, and make different tests.
- **Use the strongest model more.** It will keep getting better. Later, try Fable in that role.

Built so far: conditions about needs, the checker (`skills.py`), the question to the strongest model (`skill_writer.py`), and learning
during a life (`learning.py`), rehearsed with stand-ins only: see "Learning during a life".
Tests 1 and 2 passed; the first half of test 2 was too easy. See "What the checker showed", "What Opus wrote" and "A chain nobody showed".

## What is missing
Models choose goals, but only from seven skills written by hand. When a model works out *how* to do something, the
answer is lost: it can set a goal, spare a thing, or leave a lesson, and none of these is a new way of acting. So work does
not move down. The next time the same trouble comes, a model has to think again, and still has no way to act on it.

A skill learned this way would be used for free from then on, by plain code.

## What a trial by hand showed first
Eight years (80 to 87), goals of year 62, no model called. Each skill was taken away in turn, with the goals that use it:

| Change | Discomfort (.098 as it is) | |
|---|---|---|
| without "gather food" | +.183 ± .096 | 4 of 8 die |
| without "keep the night" | +.040 ± .012 | wood runs out, no seed is kept * |
| without "fetch wood" | +.008 ± .007 | the gut fetches some by itself |
| without "farm" | +.001 ± .006 | but no seed for next year |
| without "mend the roof" | -.004 ± .004 | roof .77 instead of .84 |
| without the other two | .000 | hardly ever used |
| with a new one, "light a fire in a storm" | **+.015 ± .007** | wood runs short before winter ends |

\* Those goals also spared the seed sack, so not all of this is the skill.

- **A sensible new skill did harm.** Fire in a storm looked like the obvious gap. With two of three sets of goals it made
  life worse, and with the third it changed nothing. A skill can do just what it says and still be a bad idea.
- **The hamlet has little room for new skills.** The ones written by hand cover it. So a real year with skill learning
  would most likely show nothing, whether the idea works or not. That says something about the hamlet, not about skills:
  in a world with tools and crafting, nearly everything worth doing is a chain nobody can write down beforehand.

Hence the main proposal: **test it by taking a skill away and seeing whether a model can write it back.** Then we know
that a good answer exists and what it is worth.

## What a skill is
The form exists (`goals.py`): an ordered list of rules, "if these conditions hold, do this act to this thing". The first
that holds is the next step. A new skill is a new arrangement of acts the world already offers. It is data, not program
code, so it can be read, checked and told in words, and it cannot do anything the world does not allow.

Three things are added to each learned skill:
- **For:** what it is meant to bring about, in a form code can count, such as "within 1 day, hearth wood rises".
- **Because:** the trouble it answers, and the days that showed it.
- **Record:** times taken up, times it brought what it promised, hours spent.

**One gap in the form.** Conditions can speak of the season, the sky, amounts and what the hands hold, but not of the body.
"When I am cold" cannot be said. Proposed: allow needs as conditions in skills. Rules of thumb used needs too, but they pushed
the gut directly; a skill only acts through a goal that competes with the gut.

## From trouble to skill
1. **Notice (code).** Any of these, and at most two a season:
   - A plan says so. The planning answer gets one optional line: "what I would do if I knew how".
   - A goal got nowhere twice, though the things it needs were at hand.
   - A need was often low while something known would have helped (`costs.py` counts this already).
2. **Write (the strongest model).** It is rare, lasts long, and is hard to undo in its effects. The question holds the trouble, the acts and what each
   needs, the present skills as examples, and what happened on those days. "No new skill" is a good answer. It may also
   write a **variant** of a skill she has, under a new name. The old one stays. If code refuses or doubts the skill, the writer
   hears why and gets one more try.
3. **Check (code).** Refused if:
   - an act, thing or condition is unknown, or the act cannot be done to that thing;
   - it holds an act that cannot be undone;
   - it goes in circles, such as storing and taking out the same thing;
   - held against her own past, a step could not be done when it was due, or its conditions never met.

   What only looks odd is told, not refused: see below.
4. **Try (code and plans).** Plans see it marked "NEW", with its record. (A new skill may be used at any strength: hunger does not wait.)
5. **Keep or drop.** See below.

Checking against the past uses only what she saw. She has no copy of the world to practise in, and should not get one: that
would hand her the truth about the world, which the contract keeps from minds.

## What the checker showed (test 1)
It knows a world only through the contract and what the actor has lived through. Tried in three: the hamlet, the toy world, and
a small made-up one with an inventory, tools and crafting (`test_skills.py`).

- **By hand:** 11 sound and 15 faulty skills, written before the first run. That run accepted 9 and refused 13. Now all 11 pass and
  14 are refused; the last one passes because she had hardly ever been in the situation that shows the fault.
- **At random (`skills_check.py`):** sound skills broken by chance, and then really carried out. Of 423 that still work, 2 were
  refused (each had a useless step such as "eat the oak tree") and 21 doubted. Of 550 that fail, 382 were refused, 133 doubted,
  and 35 passed. This is one small world, and the checker was improved on earlier samples from it.

Thinking of Minecraft changed the design in several places, and the tests agreed:
- **Never due so far** is a note, not a refusal. A skill for winter written in autumn has never been due.
- **Not met yet** is a note as well. The first version refused a storm she had not seen, and then the hand-written "farm", because
  the leaves had not turned yet.
- **Already so** is a doubt. Many good skills keep something up, such as a full larder.
- **Always due** is a note too. "Mine stone" is always possible; the goal says when it is enough.
- **What an act needs is learned.** The contract does not say that mining takes a pickaxe. Code sees that it was never possible
  without one, and refuses a skill that ignores it.
- **What an act brings is learned,** but only gives a doubt. Some effects take days, such as a tree from a sapling.

**Limits.** Skills name things ("the oak"), not kinds ("any oak tree"). The hamlet has one of each; Minecraft has thousands, so
skills there must speak of kinds. And a skill cannot use another skill as a step, which long chains will need.
Both are changes to `goals.py`, better made with a world that needs them.

**Two faults found while preparing test 2.** Asked in spring, it refused "gather food", because she had only seen the bushes bare. And
it took chance for a rule: wood had been put away only under a clear sky. Both are fixed; the figures above came out the same.

## What Opus wrote (test 2, 2026-12-28)
Six calls (`skill_trial.py`, `lives/skills-62.jsonl`), each answer taken as it came. Opus was told the trouble as code found it, and
neither the name of the missing skill nor what its goals call themselves. The checker accepted all six, with no doubts.
How much of the lost comfort came back, compared with a crude skill of one or two steps ("fish by day, put it away"; "sleep when dark"):

| | lost | crude | Opus, three answers |
|---|---|---|---|
| gather food, years 80 to 87 | .183 | 92% | 99 to 100% |
| gather food, 9 other years | .122 | 84% | 99 to 100% |
| gather food, years 80 to 87 with the goals of year 99 | .125 | 72% | 102 to 103% |
| keep the night, years 80 to 87 | .048 | 92% | 87 to 108% |
| keep the night, 9 other years | .058 | 88% | 78 to 90% |
| keep the night, years 80 to 87 with the goals of year 99 | .020 | 78% | 129 to 219% |

- **Passed, but the bar was too low.** Half was asked, and a crude skill clears that. Most of the loss comes from having *no* skill.
- **"Gather food" is as good as the one written by hand,** in all three comparisons, and better than the crude one.
- **"Keep the night" is mixed.** With other goals two of three beat the hand-written one (-.020 ± .007, -.024 ± .009). With
  the goals of year 62 they are no better than "sleep when dark", and in the hard year 17 worse than the hand-written one (.135 to .202, against .109).
  They leave 1 to 29 pieces of wood at the end of the year, the hand-written one 18 to 35, and the crude one about 80.
- **It saw something we had left open.** All six go and *look again* at places last seen bare. Nobody told Opus of that; it was on our own list
  of things not tried.
- **It writes too much.** Asked for rest and warmth, it also fetched wood, which she has a skill for. Skills that can use other
  skills would help here too.
- **What this does not show:** invention. The other skills were there as examples, and one common pattern (fetch, fill up, bring home) fits.

## A chain nobody showed (harder half of test 2, 2026-12-28)
The small world with tools (`tools_trial.py`, `lives/skills-tools.jsonl`, 3 calls). The trouble: 20 stone are needed in the chest. The
person has no skills, so there were no examples, and has never made a pickaxe, mined or put stone away. The contract does
say what each act does ("make a pickaxe of three planks"). So this tests putting a chain together, not finding out how the world works.
Each skill is carried out alone, without gut or goals. Passed if two of three manage it within a day from 90% of 40 starts.

| | 40 starts | 200 new starts | minutes, from empty hands |
|---|---|---|---|
| crude: mine, put away | 7 | 16% | never |
| plain chain of five steps | 38 | 99.5% | 194 |
| careful, by hand | 40 | 100% | 110 |
| Opus 1 | 37 | 97% | 345 |
| Opus 2 | 39 | 99% | 353 |
| Opus 3 | 30 | 79% | 318 |

- **Passed, narrowly.** All three have the whole chain in the right order, make a new pickaxe when one breaks, and carry stone home in loads.
- **All failures have one cause.** She fells the last oak, remembers a sapling, and never goes back, since the step says "if it looks like
  an oak". Without that condition all three always succeed. The careful skill written by hand had the same fault at first.
  In the hamlet Opus did see this trap, where the past showed it. Here nothing did.
- **They are slow because they rest at night.** Nobody asked for that. It costs time here and might save a life in Minecraft. Without it they
  are as fast as the careful one, or nearly.
- **The checker accepted all three.** It could have known: a step waits for a look that only a visit can show, and no other step goes there.
  That can be told in any world, and is a good reason to send a skill back to its writer.

## Sent back once with doubts (2026-12-28)
New doubt (`never_looks_again` in `skills.py`): a step goes to a thing only if it looks a certain way, it has been known to look otherwise,
and no other step leads to where that would show. It names all three skills above and none of the six Opus wrote for the hamlet. It
also names "fetch wood" and "gather food" written by hand, rightly: Ada does not look again at places (open since year 17).

Each of the three went back to Opus once, with everything code doubted (`tools_trial.py again`, `lives/skills-tools-again.jsonl`, 3 calls).
Opus set the harmless doubts aside, saying why, and added a step to each that goes back to the oak. Over 200 other starts:

| | within a day, first / mended | within three days, first / mended |
|---|---|---|
| 1 | 99 / 99% | 99 / 100% |
| 2 | 98 / 98% | 98 / 100% |
| 3 | 77 / 77% | 77 / 100% |

- **Not passed as set beforehand** (all three at 98% within a day). The mended skills look again after a day, just when the trial ended. The
  question never said there was a deadline. Three days were tried afterwards; there the first versions stay stuck and the mended
  ones always finish. So the loop works, and a question must say how soon something is needed.
- **The doubt all but gives the answer.** This shows that Opus can use a finding, not that it finds the fault alone.
- **Code refused one mended skill that works.** It says "chop the sapling, once a day" to get there and see. The act is impossible as
  the thing looks then, so by the rules that is right, but the refusal should say how to do it: leave the look out.
- **The price.** In `skills_check.py` far more skills are doubted now: of 423 that work 200 (21 before), and of 550 that fail only 17 pass (35
  before). Most of the working ones do carry the oak trap. A doubt costs one more question, not a refusal.

## Who judges a skill
Two questions, as with lessons:

| Question | Who answers |
|---|---|
| **Does it do what it says?** | Code, by counting. Given up only if it never once worked in 8 tries. At first 3 failures were enough: see below. |
| **Is it a good idea?** | A model, when it plans, from what it cost: hours, wood, what was crowded out. |

The storm fire shows why both are needed. Code would have counted it as a success each time. The harm came
weeks later, when the wood ran out. Code must not judge that from how she feels: rules of thumb failed that way. But code
puts the cost in front of the planner: hours spent on the skill, and what it used up.

## Learning during a life (`learning.py`, 2026-12-28, stand-ins only)
`Life(plans=True, reflect=True, learn=True)`, or `villager.py plan LOG --reflect --learn [--without SKILL]`. Off by default.

- **Noticing:** a plan says what is missing (one optional line, `wish`); or a need was low on 3 of 4 days and no skill sees to it; or a
  store she lives on ran out while the need it serves was low. A wish waits until two days have been lived, so there is something to judge by.
- **Asking:** the strongest model, at most every 6 days, and each question that leads to nothing doubles the wait. One correction, only if code
  refuses the skill or has a doubt that is more than "this is new".
- **Record:** tries, how often the promise came true, hours, and what was used up. For a store, what came in counts, not what is left after eating.

Rehearsed over years 80 to 87 (`learning_check.py`). The stand-in planner sets the usual goals; the stand-in writer returns what Opus really wrote
in test 2. So this tests everything around the writing, and not whether a real plan notices or a real answer fits:

| Discomfort, 8 years | never learns | plans and code notice | only code notices |
|---|---|---|---|
| all skills | .092 | .092 | |
| without "gather food" | .200 (2 die) | .099 | .104 |
| without "keep the night" | .176 | .118 | .130 |

10 to 17 calls a year in all with these stand-ins; real plans ask more often. With all skills it asks once or not at all, late in winter when the wood runs out.

**A fault this showed.** At first code gave a skill up after 3 failures. In year 83 the fish did not bite for three days, a good skill
was dropped, and she starved. That is the old mistake of judging by short-term outcomes. Now plans judge from the record, and code
drops only what never worked. It also asked for the same thing 12 more times in that life, hence the doubling.

**One real year (62, without "keep the night", 21 calls, `lives/plan-62-learns.jsonl`): not passed.** Nobody noticed the missing skill. Alive,
discomfort .139 (.122 in the earlier real year 62 with all skills; one life each).
- **The gut kept the nights**: rest was seldom low, so there was little to notice before winter. The mark was badly chosen for this year.
- **Code was silent when it should not have been.** Warmth fell below 50 on 11 of 12 winter days. It counts "fetch wood" as seeing to warmth, though no
  skill lights the hearth and wood was there. A need that stays low while its store is not empty calls for a skill with the last act.
- **Two other gaps were noticed, both real.** On day 33 a plan wished to move grain from larder to seed sack. Opus rightly said that no act here does that.
  The cause: "mend the roof" clears the hands by putting grain in the larder (Opus blamed "gather food"). If only "farm" may put grain away, seed is kept in 8 of 8 other years
  with her goals, against 5; discomfort +.005 ± .008.
- On day 47, too late to matter, Opus wrote "check the forest for wood": go and look again once a day at a forest remembered as bare. She had believed so for whole
  days while wood lay there, but only 3 to 12 pieces. In 8 other years the skill changes nothing (-.002 ± .003).

**Two fixes after it (2026-12-28, no calls).**
- **Noticing:** if a need is low on 3 of 4 days, for 2 hours a day on average, though something was in a store that serves it, skills that only fill that store no
  longer count as seeing to it. Without the 2 hours it raised "food" in 5 of 5 lives with all skills, because she eats late; with them in 1 of 4 fresh years. In the real year
  it now raises warmth, on day 46: the hours were there about day 43, but the fruitless question of day 33 had doubled the wait to 12 days. Still too late to help that winter.
- **Grain:** only "farm" puts grain away. Eight fresh years (40 to 47) with her goals of day 25: seed kept in 8 of 8, before 3 of 8; discomfort +.004 ± .008. With the
  hand-written goals nothing changes. Letting every skill fill the sack first gives the same, so the simpler rule stayed.

The table above is from before these fixes.

**Weak spots.** A promise such as "warmth above 40" is seldom false, so it says little (2 to 7 tries a year). Whether a
need is "seen to" is judged roughly: "farm" stores food, so hunger alone does not show that "gather food" is missing; the empty larder does.

## Moving further down
- **A skill is already the cheap end** for acting: code carries it out. What still costs calls is *choosing* it.
- **Next step down, later:** if a goal with this skill is set every autumn, code can keep it without asking, and only ask when an
  expectation fails. Seasons with the same plan twice in a row would show whether that is worth it.
- **Laya:** pairs of trouble and accepted skill are training data. Far too few from one life, so this waits for many actors.

## Other ways, and why not
- **Let models write program code.** Far more freedom, but it cannot be checked by reading conditions, it ties skills to one
  world, and one mistake can stop a life.
- **Let the gut learn sequences** by trial and reward. Close to how animals learn, but it needs many tries, and some
  mistakes here happen once a year.
- **Write more skills by hand.** Cheapest in this world, and it teaches us nothing about minds.

## How to test it, cheapest first
Each step can stop the work.
1. **Can code tell good from bad? (no calls)** Ten sound skills and ten faulty ones by hand. Stop if more than one sound one is
   refused, or more than two of the faulty ones that *cannot work* get through. Bad ideas that do work, like the
   storm fire, are expected to pass here. **Passed 2026-12-28.**
2. **Can a model write back what was taken away? (about 6 calls)** Take away "gather food", then "keep the night", leaving
   their goals' sparing in place. Better still, also ask for a skill in the small world with tools, where none was written for it. Show Opus the trouble and the acts, three times each. Live every answer for 8
   years. Passed if, for each skill, at least two of three answers win back half of what was lost. No whole life needs a model.
   Weak spot: the other skills are shown as examples, so this tests writing, not invention. **Passed 2026-12-28, too easily.**
   Harder half: the small world with tools, no examples, a chain of five acts. **Passed 2026-12-28, narrowly.**
   Then a doubt about steps that wait for what only a visit can show, and one more try for the writer: works, given time.
3. **Does it notice by itself? (about 20 to 25 calls)** One real year with a skill missing and nothing said about it. Passed if
   a working skill for it is in use before winter. Best without "keep the night": the gut makes up for much of "gather food". **Run once, not passed:** see "Learning during a life".
4. **Something nobody wrote.** This needs a world with more to discover than the hamlet has: things that combine, tools, more than one
   way to stay warm. It is a reason to build a richer world, and not before steps 2 and 3 have passed.

## Next to the human mind
- **Alike:** people first think through a new task step by step, and later do it without thinking. Knowing *that* and knowing
  *how* are separate, and here they are too: lessons and skills.
- **Different:** people get skilled by practice, a little better each time, and often cannot say how they do it. Ada's skill is
  complete the moment it is written, and she can always recite it. She will never be clumsy, and never improve with practice.
- **Also different:** people learn most skills by watching others. With several actors that may matter more than
  anything here, and the form allows it: a skill is something one mind could hand to another.

## Choices for the owner
1. **Skills as rules, not program code?** Proposed: yes.
2. **May skills speak of needs, as in "when I am cold"?** Proposed: yes, for hand-written ones too.
3. **Test by taking a skill away first?** Proposed: yes, because the hamlet has little left to discover.
