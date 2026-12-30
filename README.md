# mindsim: stages 1 to 3, and slow thinking

A tick-based agent with a body, innate reflexes, value learning and habit. Optionally
it also has mood, memory of events, and deliberation; only deliberation uses a language model.
One tick is one simulated minute in the toy world; the mind works in minutes, so other worlds may
use shorter ticks. Everything is seeded, so any life can be replayed or forked.

## Run it

Needs Python 3.9+. Only `charts.py` needs matplotlib.

    python run.py --days 10 --seed 2              # one life
    python run.py --days 10 --seed 2 --off habit  # same life, no habit module
    python run.py --days 2 --seed 2 --think lives/a.jsonl                # with Sonnet; recorded
    python run.py --days 2 --seed 2 --think lives/a.jsonl --replay       # again, no calls
    python watch.py --seed 2 --agents ada bob     # drive it by hand: pause, step, look, branch
    python test_mindsim.py                        # checks
    python test_contract.py                       # checks for the line between world and mind
    python test_concerns.py                       # checks for concerns beyond the body
    python test_beliefs.py                        # checks for beliefs about places
    python test_hamlet.py                         # checks for the hamlet and its villager
    python hamlet_check.py                        # is the hamlet worth living in? under a minute
    python villager.py                            # Ada's life with and without goals; about a minute
    python test_goals.py                          # checks for curiosity, goals and skills
    python test_planning.py                       # checks for goals chosen by a model (faked)
    python test_costs.py                          # checks for the accounts of hours and stores
    python test_review.py                         # checks for the report on a whole life
    python review.py LOG --year N                 # write that report; with --ask OUT, USES OPUS TWICE
    python fake_planner.py                        # years with stand-ins for the model; counts calls
    python villager.py plan LOG                   # a real year: USES THE SUBSCRIPTION
    python test_rules.py                          # checks for rules of thumb; no network
    python situations.py                          # lives in four situations; about 1.5 minutes
    python test_skills.py                         # checks for judging new skills, in three worlds; no network
    python skills_check.py                        # the same on hundreds of skills broken at random
    python skill_trial.py ask lives/skills-62.jsonl --replay     # six skills Opus wrote, measured; no calls
    python tools_trial.py ask lives/skills-tools.jsonl --replay  # three more, in a world with tools; no calls
    python test_learning.py                       # checks for learning skills during a life; no network
    python day_view.py lives/plan-62-learns.jsonl --year 62 --reflect --learn --without "keep the night" --out lives/day-62-learns.html   # no calls; at commit 98c96a6
    python yardstick.py rehearse                  # Ada beside a stand-in for a strong agent, about 3 minutes; no calls
    python yardstick.py ask LOG --moment storm    # the real one, 7 to 18 calls a day so far: USES THE SUBSCRIPTION
    python care_check.py 8 0                      # do both make a better life? about 3 minutes; no calls
    python care_check.py idle 6 0                 # the same for idle time; also `days` for the storm and the first day
    python second_look_check.py errands           # judges 28 errands from four worlds with code; also `days`, `years`; no calls
    python second_look_check.py ask errands LOG   # the same by Jev, 28 calls: CALLS JEV
    python second_look_check.py write LOG         # 40 new errands: CALLS OPUS once
    python second_look_check.py compare LOG --new ERRANDS   # code, Jev, Jev then Sonnet, Sonnet: CALLS BOTH, 80 calls
    python test_second_look.py                    # checks for that; no network
    python unease_check.py lived                  # does she notice trouble? 12 sheets from lives, by a plain rule; also `years`; no calls
    python unease_check.py write|compare|lived LOG   # with real models: CALLS OPUS, JEV AND SONNET
    python unease_check.py famine                 # the toy famine: on the gut, well and badly advised; no calls (--ask FOLDER calls models)
    python neighbours_check.py [YEARS [FIRST]]    # two houses: does it pay to have a neighbour? hand-written policies, no mind
    python people_check.py [LIVES [FROM]]         # does Ada remember rightly what a scripted neighbour did and promised? no model
    python people_check.py property [LIVES [FROM]]  # does she leave alone what is not hers? 12 years take about 5 minutes
    python test_people.py                         # checks for people, mine and theirs, open matters; no network
    python heed_check.py rehearse [LIVES [FROM]]    # does it matter what others say and do? 20 days beside the scripted neighbour, stand-ins only
    python heed_check.py lived [LOG]                # 12 moments from her own life by a plain rule; WITH LOG IT CALLS JEV AND SONNET
    python heed_check.py write LOG                  # 40 moments from other worlds. USES THE SUBSCRIPTION: one Opus call
    python heed_check.py compare LOG --new MOMENTS  # four judges on the same 40. CALLS JEV AND SONNET
    python heed_check.py write2 LOG                 # 40 more, for what cannot wait and what words leave open. USES THE SUBSCRIPTION: one Opus call
    python heed_check.py again LOG --new MOMENTS2   # Jev and Sonnet on those, Jev on the first 40. CALLS JEV AND SONNET
    python heed_check.py tune LOG                   # all 80 by Jev alone, to choose wording and bars. CALLS JEV
    python heed_check.py write3 LOG                 # 40 more, of all kinds. USES THE SUBSCRIPTION: one Opus call
    python heed_check.py fresh LOG --new MOMENTS3   # Jev, then Sonnet on those. CALLS JEV AND SONNET
    python talk_check.py promises [LIVES [FROM]]    # do words arrive and bind? beside the scripted neighbour, stand-ins only
    python talk_check.py two [LIVES [FROM]]         # two minds who never stop talking: limits, leaks and calls; stand-ins only
    python talk_check.py look [real]                # a few sentences said to Ada, and what came of them; `real` replays its log
    python impressions_check.py lives [LIVES [FROM]]    # what one comes to think of a person, at night; stand-ins only (also `two`, `days YEAR`)
    python past_check.py [real 1|2 | plans [wood] [real] | follow [wood | first] | leave [wood] | judge 1|2 [real]]  # does the past between two people change what one does? stand-ins without `real`
    python test_past.py                             # checks for it; no network, half a minute
    python impressions_trial.py [real]              # three different neighbours judged by Opus; stand-ins without `real`. Its log no longer replays: read lives/impressions-trial.txt
    python test_impressions.py                      # checks for it; no network
    python test_talk.py                             # checks for it; no network (about a minute)
    python test_heed.py                             # checks for it; no network
    python test_neighbours.py                     # checks for the world with two houses; no network
    python test_unease.py                         # checks for that; no network
    python test_comfort.py                        # checks for that; no network
    python test_upkeep.py                         # checks for that; no network
    python test_yardstick.py                      # checks for that; no network
    python test_day_view.py                       # checks for that page; no network
    python learning_check.py 4                    # whole years of it with stand-ins, about 2 minutes
    python test_reflection.py                     # checks for nightly reflection; no network
    python test_lessons.py                        # checks for lessons
    python lessons_check.py                       # can code tell true lessons from false? 1 minute
    python test_controller.py                     # checks for pausing, snapshots and branches
    python test_recorder.py                       # checks for recordings of a mind
    python test_router.py                         # checks for routing; no network
    python test_deliberation.py                   # checks for memory and planning; no network
    python test_models.py                         # checks for model calls; no network
    python models.py sonnet                       # one real call, to test access (or: jev)
    python experiments.py                         # 20 lives per condition; slow
    python charts.py                              # redraw charts from results.json

`--off` accepts `reflex`, `value` and `habit`, in any combination. With `--think` it also accepts
`mood`, `memory`, `router` and `deliberation`. `--cap` and `--opus-cap` limit real calls (20 and 5).

## Files

- `world.py`: places, night, cold, and what each action does to the body
- `toy.py`: puts that world behind the contract
- `contract.py`: checks for what may cross between a world and a mind; see `CONTRACT.md`
- `mind.py`: the modules; knows no particular world
- `goals.py`: goals and skills; plain code
- `costs.py`: where the hours went, goal by goal, and what came of them; plain code
- `learning.py`, `learning_check.py`: learning a skill during a life, and a rehearsal of it with stand-ins
- `skill_writer.py`, `skill_trial.py`: the question that asks the strongest model for a missing skill, and a trial of its answers
- `tools_trial.py`: the same in a small world with tools and crafting, without examples
- `skills.py`, `skills_check.py`: whether a newly written skill can work, in any world; plain code, not used by a life yet
- `diary.py`: closes each day with an account of it; plain code
- `reflection.py`: which nights deserve a thought, what the model is asked, and checks on its lessons
- `lessons.py`, `lessons_check.py`: counts whether what an actor thinks it learned keeps holding; plain code
- `planning.py`: when a model is asked for goals, what it is told, and checks on its answer
- `review.py`: a detailed report on a whole life, and what Opus would change
- `controller.py`: the clock, conditions, slow thoughts, snapshots, branches, looking inside
- `sim.py`: the controller for the toy world, with seeding and a log
- `watch.py`: a console for the controller
- `unease.py`: every few hours, is something going wrong? Jev, then Sonnet; `unease_check.py` tests it; design in `docs/design/unease.md`
- `second_look.py`: a judge (code, Jev, or Sonnet when Jev is unsure) looks at an errand as she sets out; `second_look_check.py` tests both; design in `docs/design/second-look.md`
- `comfort.py`: learns what being somewhere costs the body, so that she does not idle where it does harm
- `upkeep.py`: learns how long what one does lasts and does it again before the end; off, as it did harm in the hamlet
- `care_check.py`: her years with goals that give way to needs, and with `upkeep.py`
- `yardstick.py`: the same day lived by the gut, by Ada and by a strong model that decides every act; design in `docs/design/yardstick.md`
- `day_view.py`, `day.html`: any day of a planned life in the hamlet as one page: map, needs, every act and why, every thought
- `recorder.py`, `view.html`: write down a whole mind at every tick; look at it in a browser
- `memory.py`: mood, episodic memory and recall; plain code
- `router.py`: what deserves thought, and from which tier
- `deliberation.py`: asks the chosen tier for a plan; how the plan reaches the gut
- `describe.py`: puts the situation into words for any model
- `models.py`: the only door to outside models, with recording and replay
- `experiments.py`, `charts.py`, `results.json`: the experiments and their output

## Add or swap a module

Subclass `Module`, give it a `name`, and return the fields it owns from `step()`. Modules see
only last tick's state. Two modules writing the same field raises an error. Add the class to
`MODULES`. To influence choices, publish a dict of bids and list it in `Executive.GAIN`.

## Pausing, snapshots and branches

The world stands still unless told to move. In `watch.py`: `step`, `run`, `until hurt|thinks|
decides|dies`, `look`, `why`, `routes`, `branch`, `use`, `save`. Ctrl-C pauses. From Python:

    s = Sim(2, agents=("ada", "bob"), models=Models("lives/x.jsonl"))
    s.run_until(thinks(), hurt("bob"))        # or any function of the controller
    s.look("ada")                             # needs, mood, urges and where they come from, plan
    b = s.branch(empty_orchard)               # change one thing, compare two futures
    s.save("lives/x.snapshot"); Sim.open("lives/x.snapshot", Models("lives/x.jsonl"))

- A pause or a slow model never changes a life. The world is held only when an answer falls due.
- If a model call fails, the world is held at that tick; advancing again retries.
- A branch shares the call log, so both lives get equal answers to equal questions. With
  `afresh=True` it asks the models anew.
- Saving waits for thoughts under way and stores their answers.

## Concerns
A concern is something that matters: how it should be, how it is, and what helps. The bodily needs
are concerns built from the world's manifest. Others come from the actor's profile, in
`temperament["concerns"]`. The only one so far is `PROVIDER` in `toy.py`, which cares about food put
by at home. All of it is plain code. It needs a world with a larder:

    Sim(2, world=World(places=places_with_larder()), temperament=PROVIDER)

The actor goes by the stock it last saw, and `weight` caps how hard the concern pulls.

**Caring about more than the body can kill.** Without a brake, some actors died in ordinary times
although well fed. They went back to the thornbush for food to store until their health ran out:
falling health pulls towards nothing, so it held nothing back, and habit never sees harm.

**The brake** (`Caution` in `mind.py`; `brake=True` in `Sim`, `--brake` in `run.py`; off by default)
learns which places cost health, and pushes away from them as hard as health has fallen. Compared
on the gut alone, the same 20 seeds per cell, 2026-12-27:

| Weight of stored food | Alive after 20 ordinary days: no brake | with brake | Days lived once the orchard then empties (median): no brake | with brake |
|---|---|---|---|---|
| no such concern | 20 | 20 | 1.3 | 1.2 |
| 0.25 | 19 | 20 | 3.1 | 3.1 |
| 0.5 (`PROVIDER`) | 17 | 20 | 5.7 | 4.2 |
| 1.0 | 15 | 20 | 6.8 | 8.3 |

The brake ended the deaths in ordinary times. It does not help in a famine, where actors keep going
back to the empty orchard: that is a failure to notice that something stopped working, not a lack
of restraint. The famine columns count only actors still alive when the orchard emptied.

## Beliefs
`Beliefs` in `mind.py` (`beliefs=True` in `Sim`, `--beliefs` in `run.py`; off by default) learns
whether each place really helps each concern. Plain code. One failure after a good history lowers
trust to about 0.75, three in a row to below half, and old evidence fades by half each day, so the
actor checks again. Trust scales the gut's whole pull towards a place, habit included, but not a
plan's. When no known place is trusted for a need, the pull to explore grows. Models are told which
places the actor doubts.

`situations.py` compares lives with and without it. 20 lives per row, gut only, brake on, trouble
from day 8, watched until day 18 (2026-12-27). "Provider" also cares about stored food.

| Situation | Actor | Alive at day 18: without | with | Discomfort: without | with |
|---|---|---|---|---|---|
| Ordinary life | plain | 20 | 20 | .031 | .031 |
| | provider | 20 | 20 | .030 | .030 |
| Orchard empty for good | plain | 0 | 0 | 1.18 | 1.08 |
| | provider | 0 | 16 | .49 | .51 |
| Orchard empty half a day in every two | plain | 20 | 20 | .087 | .074 |
| | provider | 20 | 20 | .040 | .050 |
| Another grove starts bearing, then the orchard stops | plain | 18 | 20 | .101 | .041 |
| | provider | 17 | 20 | .034 | .035 |

In the famine, life after the orchard empties lasts about 7 days instead of 1.2 (plain) and 10.7
instead of 4.2 (provider), but **every actor still dies within 15 days**. They do switch to the
thornbush, which costs more health than it leaves time to regain. The hand-written policy lives on
the same food by resting more, and nothing in the gut would think of that.

## Rules of thumb
`rules.py` (`rules=True` in `Sim`, `--rules` in `run.py`; off by default, needs `--think`) lets
thinking leave something that lasts. While Sonnet or Opus is thinking anyway, it may add up to two
rules, such as "when food is above 15, avoid the thornbush", or take rules back. Plain code then
applies them at every choice. While a rule fits and health has not fallen since it was made, the
hand-set router thinks a third as often.

- **The form can carry a life.** Four hand-written rules (avoid the orchard; go to the thornbush
  below 15 food and keep away above it; otherwise rest) kept 12 of 12 actors alive for 25 days of
  famine, on the gut with brake and beliefs. Without them all died in 5 to 9 days.
- **Rules can also kill.** Two of those rules without the other two killed 12 of 12 in 1.7 days.
- **Code does not judge rules.** A first version did, by how the actor felt three hours after each
  choice. It dropped the good set (deaths after 10 to 14 days) and never dropped the deadly one.
  Now code only keeps the record, and the model judges it when it next thinks.
- **One real life so far** (`lives/rules-1.jsonl`, seed 2, two days, orchard empty from midday on
  day 1; 8 Sonnet calls, 1 Opus; replays only with the code of commit `1a69ff2`). The model made three rules and took two back when the orchard
  failed. It never thought of resting to need less food, and spent its effort looking for new
  places. It ended with food 54 and health 71; the same life on the gut alone ended with 60 and 74.
  One life proves nothing either way, but thinking has not yet paid for itself here.

## The hamlet
`hamlet.py` is a second world, built because the toy world asks too little. Plain code. Thirteen things
in seven places joined by paths, twelve acts besides walking and waiting, a year of 48 days, and
weather that differs by year. Sowing in spring decides the winter, some acts cannot be undone, and
storms and frost give warning. `docs/design/hamlet.md` has the plan. The toy world stays as a fast
regression test.

`hamlet_check.py` asks whether planning pays there, with hand-written policies and no mind
(24 years, 2026-12-27; discomfort: lower is better):

| Policy | Alive after a year | Discomfort |
|---|---|---|
| Chance | 0 of 24 | 1.82 |
| Simple: answers the lowest need, keeps a little food and wood | 14 | .435 |
| Forager: also stocks up for winter, without farming | 21 | .399 |
| Farmer: also stocks up, sows, tends and harvests | 22 | .377 |
| Heedful: a farmer who acts on turning leaves and dusty soil | 24 | .379 |

No plan is best in every year: among the last three, 12 years went to the farmer, 7 to the heedful
one and 5 to the forager. Those counts are from just before the order of acts was changed, which
affected only Chance.

`villager.py` holds Ada's profile (what she knows, believes, cares about; one belief is wrong) and
`Life`, which runs people in the hamlet.

### Curiosity, goals and skills
All plain code, 2026-12-27. `Life(goals=..., curiosity=...)` switches them; both are on there. The toy
world does not use them.

**Curiosity** (`Curiosity` in `mind.py`): wandering that finds nothing new appeals less each time. What
it loses, staying put gains, so there is a way to do nothing. Things not seen for days draw the actor
back for a look. A need that is nearly met is no longer a reason to act.

**Skills** (`goals.py`) are ordered lists of "if this holds, do that". The first line that fits is the next
step, worked out afresh each time, so an interruption needs no special care. **Goals** name a skill,
when it applies and how strongly it pulls, and may name things to leave alone. They compete with the
gut and do not replace it: hunger can break into long work, and real hunger still eats the seed grain.
Ada's skills and eight goals are written by hand in `villager.py`. A model can choose the goals
instead; see below.

`python villager.py`, years 0 to 11, no model called:

| Mind | Alive after a year | Median days | Discomfort |
|---|---|---|---|
| Gut | 0 of 12 | 37 | .504 |
| Gut, curiosity fades | 0 | 43 | .238 |
| Goals | 11 | 48 | .234 |
| Goals, curiosity fades | 12 | 48 | .129 |

In years 12 to 23, 12 of 12 lives with both survived (.114). So the machinery is enough when the goals
are good. These figures include the four changes under "Looking back on a life"; those in the next two
notes and under "How much the learning matters" are from before them. What still goes wrong:
- In 13 of 64 years (32 to 95) she kept no seed for the next spring, though a goal says to.
- Goals do not change. The profile's pulls and limits were set by hand while watching years 0 to 7.
- Stocking up for winter did not pay: without those two goals 8 of 8 lives survived in more comfort
  (.104, years 8 to 15).

**How much the learning matters** (goals on, years 24 to 31, 8 lives a row, so only a hint): with all of it 8
alive and discomfort .161; without learned value and habit 8 and .201; without beliefs and caution 6 and .179;
without all four 6 and .184. On the gut alone (5 years) learning did not help.

On the way, two faults of the mind itself came to light. It could not learn that an act was impossible, so
it tried to light an empty hearth until it froze; now it tries once or twice and beliefs take note. And
with nothing to do it did something at random, which burned the winter's wood.

### Goals chosen by a model
`planning.py`, 2026-12-27; `Life(plans=True)`. Ada starts with her skills and no goals. Code decides when to ask: at the start, when the
season changes, at a sign such as turning leaves, when a goal has got nowhere for 2 days, and when her
life is in danger. At most once a day unless in danger. The model sees what a villager knows about a
year (`LORE`), how things stand, what she did since, how each goal is doing, and her skills in words.
It answers with a whole new list of goals. Code refuses what does not fit and says so next time.

Sonnet answers, or Opus when life is in danger or the same goal is stuck again. If Sonnet picks a skill
with an act the world marks `forever` (felling the tree), nothing changes until Opus has judged it.
Not covered: eating all the seed is also final, but the gut does that a bite at a time.

**What things cost** (`costs.py`, 2026-12-27, after the real life below). Code keeps accounts, and each
question now says how the 24 hours of a day were spent since the last one:

    - larder food: 15.2 (was 12.04; rose 8.15 and fell 5.01 in all, 4.1 of it by your own use)
    - 5.2 h: lay up nuts, fruit and fish for winter; had something to do in 11.0 h; fish river 10 times, ...
    - 2.5 h: build the winter woodpile; had something to do in 10.2 h; gather fallen wood 10 times, ...

So a model can see a store that rots as fast as it is filled, and tell a goal that was crowded out from one
with nothing to do. It also gets the average level of each need, and a line on how to read all this.
The accounts change nothing in a life by themselves (4 lives came out identical). What models did with
them is under "A second real year". Known limit: when several goals want the same
act, it is credited to the one served last, or else the strongest, which can be the wrong one. Farming is
credited with putting fish away because its own skill has that step and pulls harder.

With stand-ins, years 16 to 23 (`python fake_planner.py`):

| Stand-in | Alive | Sonnet calls a year | Opus calls a year |
|---|---|---|---|
| Always answers with the hand-written goals | 8 of 8 | 5 to 8 | 0 to 2 |
| The same, and fells the tree when out of wood | 8 of 8 | 5 to 9 | 0 to 3 |
| Never sets a goal | 0 of 8 | 1 to 9 | 1 or 2 |

**One real life**, year 17, in which the forest runs out of wood (`lives/plan-17.jsonl`; 13 Sonnet calls
and 1 Opus call). It replays only with the code of commit `1a69ff2`: a fault was fixed since, see below. Ada
survived. To see how much was luck, the same year was lived with 8 seeds, without new calls. The
models' goals were given on the days they came in the real life, so in 7 of the 8 they were not
fitted to what was happening:

| Year 17, 8 seeds | Alive | Discomfort | After the four changes below |
|---|---|---|---|
| No goals | 0 | .427 (short lives) | not rerun |
| Hand-written goals | 4 | .297 | 8 alive, .202 |
| The models' goals | 8 | .457 | 8 alive, .319 |

The notes below are about the lives before those changes.

- They were better at staying alive: far more wood was stacked for winter, and Opus added felling the
  tree as a last resort, which was used near the end of the real life.
- They were worse at living well. Ada was hungry and tired for most of the year, with more goals than hours.
- They made her cold in autumn: to save wood they told her to leave the hearth alone. They eased that on
  day 25 when she was cold, but she stayed cold until about day 34.
- They noticed in autumn that the seed was gone, too late to matter. They kept hoping for boards from
  ruins that were empty for good, which nobody had told them.
- Once Opus has allowed an act that cannot be undone, Sonnet may change its conditions without asking.
This is one year, picked because it is hard, and one set of answers.

The fault: having more than the target counted as a lack. With 139 wood against a target of 60 the models read
"firewood: -32" out of 100, from day 20 to 36, and the gut felt a shortage too. This may have fed their hunger
for wood. The table was made after the fix, but the models' goals in it were chosen before.

### A second real year
Year 17 again, 2026-12-27, with the accounts and the warning about the failing roof
(`lives/plan-17-costs.jsonl`; 13 Sonnet and 4 Opus calls). It replays only with the code of commit
`7e747d9`, from before strength in words, below. Ada survived without felling the tree, and kept
seed for spring. Both sets of goals were then lived with 8 seeds on the same code:

| Year 17, 8 seeds, same code | Alive | Discomfort | with pulls at 60% | Seed kept | Tree felled |
|---|---|---|---|---|---|
| Hand-written goals | 8 | .202 | .174 | 1 | 0 |
| Models' goals, first real year | 8 | .319 | .221 | 3 | 5 |
| Models' goals, second real year | 8 | .297 | .192 | 5 | 0 |

- **They used the accounts.** Opus on day 18: "Fishing took over 10 hours a day for little gain, while the
  quick work of stacking wood was crowded out". They aimed for at most 26 food at home instead of 42, and
  noticed that food spoils. On day 34 Opus saw that the roof goal only cut fishing trips short.
- **The gain in comfort is small**: .022 with a standard error of about .012, better with 5 of 8 seeds. It is one set
  of answers against another, so chance in the answers is not covered.
- **The warning about the roof did not save it.** It came on day 14, with 5 boards left in the ruins. She mended
  three times more, until the boards ran out for good on day 25, and the roof still wore away in winter.
  Over the 8 seeds it was no better on average than with the first goals (.69 against .71).
- **They still set 9 to 12 goals.**
- **They pull too hard, and that is most of the remaining discomfort.** Ada was below 50 food for 28% of the year,
  and every minute of it there was food at home. Work outbid eating. The same goals at 60% of their
  pull are as comfortable as the hand-written ones. So the models choose *what* to do well and *how strongly*
  badly: a number between 0 and 1.5 means little to them. Tried on this one year only.

### Strength in words
`planning.py`, 2026-12-27. Models no longer give a number for how hard a goal pulls. They pick a word, and code
turns it into a pull: "when there is time" .25, "steady" .35, "important" .45, "urgent" 1.0. They are also told
how often each need was below 50, and how often they knew of something that would have helped then.

The values were chosen by sorting the numbers in three sets of goals into the four words and living them
again (no model called). Discomfort, one life a year:

| Goals | Years 40 to 47, not used for choosing: numbers | words | Year 17, 6 seeds: numbers | words |
|---|---|---|---|---|
| Hand-written | .170 (7 of 8 alive) | .137 | .205 | .157 |
| Models', first real year | .274 | .175 | .326 | .222 |
| Models', second real year | .229 | .148 | .291 | .215 |

All other lives survived. The models' goals did better in all 8 of the unused years. They were made for year 17,
so in other years they stand for "goals of this kind", not good goals. Weaker words (.2, .3, .4) looked
best in the easier years 32 to 39, but in year 17 they killed 1 or 2 of 6 lives with the hand-written goals.

**A real year with words**: year 40 (`lives/plan-40.jsonl`, 2026-12-27; 10 Sonnet and 2 Opus calls). A mild year:
the first frost came on day 37. The goals were then lived with 8 seeds, without new calls:

| Year 40, 8 seeds | Alive | Discomfort | Below 50 food | Roof at the end | Seed kept |
|---|---|---|---|---|---|
| No goals | 0 | .229 (short lives) | 6% | .03 | 0 |
| Hand-written goals | 8 | .134 | 4% | .74 | 8 |
| The same, in words | 8 | .106 | 2% | .64 | 8 |
| The models' goals | 8 | .120 | 3% | .11 | 4 |
| The same, with pulls as strong as models used to set | 8 | .191 | 16% | .09 | 3 |

- **They use the words sensibly.** Of 136 goals over the year, 73 were "steady", 54 "important", 6 "urgent" (a
  nearly dead fire, a badly worn roof) and 3 "when there is time".
- **Life is about as comfortable as with hand-written goals**, for the first time. The last row is our guess at the
  numbers they would have given, so it is an illustration. One year and one set of answers.
- **They leave less for next year**: hardly any roof, and seed in half the lives.
- **Half the boards are still thrown away** (6 of 12 in the real life, 2 of 11 with the hand-written goals). In three
  cases the gut picked berries, nuts or wood with boards in hand, once farming fetched water, and twice a spare board
  was left after mending. Fixed below. The log replays only at commit `e10a434`, from before that fix.

### Hands that are full
2026-12-27, plain code. Ada threw away much of what she fetched. The gut was first blamed, but caused only about 2 of
some 25 dropped boards. There were two faults, and both needed fixing:
- **Goals were a minute old.** When an act ends, the next is chosen from goals worked out before it ended, so she
  had "empty hands" just after filling them. Now, if an act changed what she senses, she first takes that in.
- **A load had no worth.** The world now says what an act puts in the hands (`takes` in `CONTRACT.md`), and both gut
  and goals count what dropping the load costs: the use it has now, for a need or a goal, plus the minutes to
  fetch it again. Without this, two goals undid each other in year 48: boards dropped for water, water for
  boards, until all ten boards were gone and the roof fell in.

Old against new code, on lives not used to choose the fix: years 56 to 63 with three sets of goals, and year 17
with two sets and 6 seeds.

| 36 lives | Alive | Discomfort | Roof at the end | Seed kept | Dropped per life: boards | wood | food |
|---|---|---|---|---|---|---|---|
| Before | 35 | .146 | .55 | 18 | 3.9 | 32 | 5.8 |
| After | 36 | .138 | .80 | 25 | 1.1 | 2 | 0 |

- **The gain is in what lasts**, not in comfort: discomfort changed by -.007 ± .005. It fell in year 17 (-.020 and -.028) but
  rose by .014 ± .005 with the goals from year 40, better in 1 of 8 years. Why is not known; one guess is that
  goals which no longer fail take more time from eating and rest.
- In year 40 itself, with the models' goals, the roof ends at .77 instead of .11, and discomfort falls from .120 to .105.
- Lives in the toy world are unchanged: nothing there says `takes`, and there are no goals.

### Lessons that can be counted
`lessons.py`, 2026-12-28, plain code. The first piece of nightly reflection (`docs/design/nightly-reflection.md`). A
lesson says "when this holds, that holds too, always or mostly", in the terms goals already use, plus what the actor
makes of it. Code counts only the first part, and only when the actor can see for itself. It never asks how the actor
felt: rules of thumb failed that way. The counts change nothing by
themselves; since reflection was built (below), plans are told them.

Ten true and ten false lessons, written from the rules of the world before any was tried, with hand-written goals
(`python lessons_check.py`):

| | Years 64 to 79, one rule for all | Years 80 to 95, "always" and "mostly" apart |
|---|---|---|
| True lessons dropped | 2 of 151 | 0 of 145 |
| False lessons dropped, if tested often enough | 91 of 105 | 111 of 111 |
| False lessons not settled in a year | 55 | 49 |

- **Most of these were easy**: always true or never true. The hard ones decided the rule: "storms come only in
  winter" holds on most days, and "fishing mostly works" can start with three bad tries.
- **Once a year is too rarely.** That a crop is ripe in 10 days failed every time, but only once a year. Nor did she
  ever go back to the empty ruins to see whether boards had turned up.

**Do good lessons help?** (2026-12-28) Four were written by hand (`LEARNED` in `villager.py`): 8 food is enough all
year, 130 wood is enough for winter, the ruins hold about twelve boards, leave the seed sack alone. The advice was checked
first by changing goals from earlier years to follow it. Then year 96 (poor fishing, many storms) was lived twice for
real, planning with and without them (`lives/plan-96-learned.jsonl`, replay with `--learned`, and `lives/plan-96.jsonl`).
Each set of goals was then lived again without calls:

| | Real calls | Year 96, 8 seeds: discomfort | roof at the end | Years 80 to 87: discomfort |
|---|---|---|---|---|
| Hand-written goals | 0 | .131 | .75 | |
| Models, without lessons | 11 Sonnet, 4 Opus | .141 | .83 | .140 |
| Models, with lessons | 7 Sonnet | **.112** | .68 | **.107** |

- All lives survived, and all kept seed in year 96. Discomfort was lower with lessons for all 8 seeds (-.029 ± .005) and in
  all 8 other years (-.033 ± .006). The limit set beforehand was .02.
- **Fewer calls**, because modest goals get stuck less often.
- **The lessons were followed to the letter**: 8 food and 130 wood, against up to 30 and 400 without. A wrong lesson
  would probably be followed as faithfully, so checking them matters.
- One pair of answers from the models: the ranges cover chance in the lives, not in what models answer.
- These are the best lessons we could write, knowing the world. Whether a model finds such lessons is not tested.

### Nightly reflection
`Life(plans=True, reflect=True)`, or `villager.py plan LOG --reflect`; 2026-12-28. Off by default; lives without it are unchanged. Four steps:
1. **The diary** (code) closes each day: needs, what rose, was used or lost, what was done, loads dropped.
2. **Is the night worth a thought?** (code) Yes when a season turned, a plan's expectation failed, half of some load came to
   nothing, or a need fell lower than ever. To allow this, plans now also say what they expect.
3. **One question** to Sonnet, or to Opus after a close call and at the year's end. Up to two lessons, or none.
4. **Checks** (code). Refused: what cannot be counted, names no days, is true by definition, is contradicted by the
   days so far, or was disproved before. From then on `lessons.py` counts, and plans read each lesson with its record.

Plans wait until the night's thought is done, except in danger. Lessons can now speak of whole days ("the day's larder food
lost is above 1"), since "8 food is enough" could not be counted before.

With stand-ins, years 16 to 23: 7 to 9 nights with a thought a year, one of them Opus, besides 5 to 6 calls for planning.
A stand-in that offers true and false lessons whatever happened showed that a disproved lesson came straight back, so
the mind now remembers those. Weak spot: a false lesson offered late in the year is not tested before it ends.

**One real year** (97: poor fishing, frost on day 27; `lives/plan-97-nights.jsonl`; 14 Sonnet and 4 Opus calls, of which 6 and 1
at night). Ada lived. Seven nights led to a thought. Two taught nothing, and the model said so. The others gave eight
lessons, checked here against the true state of the world:

| Lesson | Code said | In truth |
|---|---|---|
| A buffer of 7 food loses only 0.25 to 0.3 a day | accepted; later taken back by the model | True only because most of it was grain, which keeps |
| The roof wears about 0.01 a day | accepted; taken back | True on calm days; storms were missing |
| A long storm takes far more off the roof (0.13) | **refused** | **True and useful** |
| Summer stacking brings about 5 wood a day, more with more time | accepted | The number is right. More time would not help: the lying wood was gone on day 6, and 3 a day fall |
| 8 to 9 "fish and berries" lose 0.45 to 0.5 a day | accepted | Half of it was grain. Fresh food alone loses twice that |
| In late autumn the forest gives about 3 wood a day | accepted | True and useful |
| Winter burns about 19 wood a day; have 230 stacked | **refused** | **True count.** The advice is cautious: 130 and topping up was enough in other years |
| Winter fishing brings about 1 food a day | **refused** | **True and useful** (in a year of poor fishing) |

- **The check was wrong, not the model.** It wanted every named day to show a "mostly" lesson, and none that the lesson is
  silent about. Corrected: all eight now pass. So this log replays only at commit `3752a90`.
- **Lessons were sober**: numbers from the account, nothing invented. Both wrong causes come from what she cannot see: the
  larder shows one number for grain and fresh food, and nothing shows how much wood is lying about.
- **The biggest loss went unnoticed.** After sowing, no grain went back into the seed sack: no seed in 8 of 8 lives with these
  goals, against 6 of 8 kept with the hand-written ones. No night asked about it and no lesson names it.
- Discomfort with these goals .131, with the hand-written ones .117 (8 seeds). Whether reflection helped within the year is
  not known: the year was not lived without it.

**Handing the lessons on did not help enough** (2026-12-28). A new life in year 98 was planned with the six lessons she still
held (`lives/lessons-97.json`; two she had replaced herself), and once without (`lives/plan-98-learned.jsonl`, replay with
`--learned lives/lessons-97.json`, and `lives/plan-98.jsonl`; 8 Sonnet and 2 Opus calls each).

| | Year 98, 8 seeds: discomfort | Years 80 to 87: discomfort | seed kept |
|---|---|---|---|
| Hand-written goals | .135 | .127 | 6 |
| Models, no lessons | .146 | .139 | 5 |
| Models, her six lessons | .133 | .137 | 3 |

- **The limit set beforehand was missed**: -.012 ± .003 in year 98 where .02 was asked, and -.001 ± .011 in other years. Calls did
  not fall either. The four hand-written lessons gave -.029 and -.033 (in year 96, so not the same test).
- **She learned what happened, not what was needed.** The plans did use her lessons: "about 230 wood" comes back in most of
  them, and she aimed for more food. The hand-written lessons said how much is *enough*, which came from trying less in
  many lives. Someone who always had plenty never sees that less would have done.

**The season account** (2026-12-28, `tell_seasons` in `diary.py`; plain code, no model). When a season turns, the nightly question
now also shows each store by season: at first, at the end, how low it fell, what came in and for how many hours of work, what
was used. Then what was never needed, counted from the store's highest point on, so a pile still being built for winter is
not called too much. For the goals of year 97: "larder food was highest on day 30, at 25.1. Since then it never fell
below 12.2", while winter put 53 hours into 9.9 more food. The lost seed shows too: "2 at first, 0 at the end; nothing came in".

Would acting on it help? Tested without models: the goals models set in years 97 and 98, with food and wood targets lowered
by half or all of what the account calls not needed, over 15 other years. Change in discomfort:

| | 7 hard years, half | all | 8 easy years, half | all |
|---|---|---|---|---|
| Goals of year 97 | -.031 ± .007 | -.042 ± .007 | -.018 ± .003 | -.029 ± .004 |
| Goals of year 98 | -.047 ± .006 | -.038 ± .011 | -.008 ± .006 | -.011 ± .004 |

Hard means poor fishing and an early frost or drought. All lived. But with all of it gone, health fell to .49 in one hard year, so
the question asks for "a step lower, not the lowest that would just have done". Most of it shows only at the year's end, so it helps the next year, not this one. The new
question means `lives/plan-97-nights.jsonl` still replays only at `3752a90`.

**A real year with the account** (99: stormy, good fishing; `lives/plan-99-nights.jsonl`, replay with `--reflect`; 13 Sonnet and
2 Opus calls, 6 of them at night). The mark set beforehand: at least one accepted lesson must say how much is enough. Three do
(`lives/lessons-99.json`). None was refused. Checked in 12 other years lived with the same goals:

| Lesson | Its countable part held |
|---|---|
| In spring and summer 7 to 8 food is enough; the hours can go elsewhere (learned on day 12) | 283 of 285 |
| A storm takes less than .2 off the roof; at .8 there is no need to mend first | 121 of 122 |
| In autumn, light the hearth when a storm comes | 15 of 17 |
| About 200 wood when winter comes is enough, "do not go much lower" | 118 of 144 |
| About 19 food when winter comes is enough; winter fishing can mostly stop | 96 of 144 |

- **Comfort:** .092 with these goals against .120 with the hand-written ones (8 seeds each), the first time the models' goals
  did better. One kind year, and not lived without reflection, so it does not show that the account did it.
- **Still generous:** 200 wood and 19 food are what she had, less a little. In other years 130 wood and 8 food were enough.
  She steps down as asked, so it would take several years to get there.
- The food lesson for winter counts what spoils, which depends on how much of the larder is grain. She cannot see that.
- **A lesson learned and not followed.** Two stormy autumn days left warmth at 16 with 160 wood by the hearth. She found the
  right cause. But it was her own goals that spared the hearth to save wood, and later plans went on sparing it. Without
  that, the coldest day is at 49 to 62 instead of 8 to 16 (3 seeds), and wood is still left over.

**Plans hear what sparing led to** (2026-12-28; plain code, on with `reflect=True`). Code notes each choice that would have
fallen on a spared thing, and tells the next plan if a need fell below 50 meanwhile: "You spared the hearth. 41 times you would
have turned to it otherwise, and warmth went down to 19, while there was 160 wood there." In year 99 the plan of day 12
would already have heard of 11 times in spring, long before the autumn storms. Plans are now also told that sparing at 0.5 or
more holds even against strong need: the older text said "real need can still break through", which is not so.

Loosening is not always right. With no sparing of the hearth, over 8 other years: goals of year 99, which had plenty of wood,
-.013 ± .004; of year 98, where wood ran out, +.017 ± .009; of year 97, which rarely spared it, no change. So the
message says how much was there. `plan-99-nights` replays only at commit `a4d2db0`.

**Handing on year 99's lessons: no gain** (2026-12-28). Year 62 (poor fishing, drought, storms) was lived twice for real, both with
reflection: with her five lessons (`lives/plan-62-nights-learned.jsonl`, 16 Sonnet and 3 Opus calls, replay with `--reflect
--learned lives/lessons-99.json`) and without (`lives/plan-62-nights.jsonl`, 17 and 2). The mark was -.02 again.

| Discomfort | Year 62, 8 seeds | Years 80 to 87 |
|---|---|---|
| Hand-written goals | .143 | .127 |
| Models, reflecting, no lessons | .123 | .098 |
| Models, reflecting, her five lessons | .124 | .102 |

- **Not passed**: +.001 ± .004 in year 62, +.004 ± .006 in other years, and as many calls.
- **Why, as far as the plans show:** the life without lessons found out for itself by day 12 that a small larder will do, and went lower
  (about 4 to 5 food) than the 7 to 8 handed on. An amount that was enough once became the amount to aim for. The lesson not to burn
  wood on calm days also led the first plan to spare the hearth, and a 15-hour spring storm took warmth to 0.
- **The message about sparing works**, in the one case that came up: "13 times you would have turned to it otherwise, and warmth went
  down to 10, while there was 124 wood there". That plan cut the sparing from 0.6 to 0.15, "without holding myself back from the
  hearth when cold".
- **Both beat the hand-written goals** in the same 8 other years, -.029 ± .005 and -.025 ± .008. The goals of years 97, 98 and 99 did
  not (+.004, +.012, -.004). The minds of year 62 are the first with both the season account and the message about sparing, but
  each set comes from one year, so what made the difference is not known.

### New skills
Design: `docs/design/new-skills.md`. Built (2026-12-28): `skills.py` says whether a new skill can work, from the contract and the
actor's own past, and conditions may now speak of needs ("your warmth is below 40"). Of 423 working skills made at random 2 were
refused, rightly; of 550 failing ones 533 were refused or doubted. About half of the working ones are doubted too.

A model can write a missing skill (`skill_writer.py`; `skill_trial.py` measures it). Two skills were taken away and Opus wrote each three
times, 6 calls. The checker accepted all six. "Gather food" came back as good as the hand-written one (99 to 103% of the loss, in three
comparisons); "keep the night" was mixed (78 to 219%). But a crude skill of one or two steps wins back 72 to 92%, so the test was easy.

A harder one (`tools_trial.py`, 3 calls): a small world with tools, no example skills, a chain of five acts of which three had never been
done. Over 200 starts Opus's skills managed it in 97, 99 and 79%, a careful hand-written one in all, a crude one in 16%. Every
failure had one cause: the last oak felled is remembered as a sapling, and the skill never goes back to look.

Code now doubts such steps, and `tools_trial.py again` sent each skill back to Opus once (3 calls). All three were mended and then succeed in all 200
starts within three days (before: 99, 98 and 77%). Within one day, the mark set beforehand, nothing changed: they look again after a day.

**During a life** (`learning.py`, `Life(plans=True, reflect=True, learn=True)`, off by default): code or a plan notices that a skill is missing, the
strongest model writes one and may correct it once, plans use it, and code keeps its record. Rehearsed with stand-ins (`learning_check.py`,
8 years): without "gather food" discomfort is .200 and 2 of 8 die, with learning .099 and none; without "keep the night" .176 and .118; with all skills
.092. In one real year (62, 21 calls) nobody noticed that "keep the night" was missing, but two other real gaps were found; see the design.

### Looking back on a life
`review.py`, 2026-12-27. Code follows a life minute by minute and writes a report: where the hours went,
goal by goal, what came of them, and each day in short. Opus reads it twice, once as the person, who
knows only what they lived through, and once as the designer of the mind, who also gets inner numbers
and the code. **Nothing it proposes is applied.** Done once, for the real year 17:
`lives/review-17/` has both sets of proposals and the log (made with the code of commit `1a69ff2`).

Checked against what really happened:
- **Right, and new to us.** 10 of the 12 boards were thrown away: skills for food and wood count hands
  with boards or water as free. That is why the roof was lost. 13 loads of water went the same way. A goal
  counts as busy when any step of its skill is done, so the failing roof was never reported. Beliefs judge the
  fire 5 minutes after it is lit, which made her doubt the hearth (0.45) while she froze.
- **Right, and known.** Plenty counted as a lack; no fire in autumn; Opus is not asked again before the
  tree falls; models do not see what goals cost.
- **Partly right.** Looking again would have found fallen wood on days 34 and 35, but never boards: the
  ruins were empty for good from day 19. The seed: one load of grain was thrown away for wood, the
  other went to the larder.

**Four of the proposals were tried** (2026-12-27) without model calls, and are now in the code. We
changed three of them after a first try:
- *Use what is in hand first.* Boards go on a worn roof and water on a dry field before food or wood work
  starts. Most of the gain is here. With the models' goals it helped only after a second change: fetch boards
  only when the roof is worn enough to be mended. Otherwise the load is dropped anyway.
- *Judge a goal by its amount.* As proposed, it brought 7 to 11 Opus calls in year 17 instead of 1 to 3. Now
  the wait doubles each time the same lack is raised, and only the second time goes to Opus. The failing roof
  is raised on day 14 instead of never, for 12 to 14 Sonnet and 3 or 4 Opus calls. Whether a model
  then does something better is not known: that needs a real year.
- *Give a fire time.* As proposed (60 minutes) it broke something: in the toy world actors went on going to an
  empty orchard. Now 15 minutes, and leaving early counts as no help. The hamlet years alone did
  not show this; `situations.py` did.
- *Do not repeat a finished step.* Failed acts fell from about 150 a year to 21. No clear gain in comfort.

| All four together | Alive | Discomfort | Mends | Roof, average | Boards lost |
|---|---|---|---|---|---|
| Hand-written goals, years 32 to 95: before | 63 of 64 | .165 | 4.8 | .68 | 4.6 |
| after | 63 | .131 (better in 52 of 64) | 6.4 | .77 | 2.2 |
| The models' goals, year 17, 8 seeds: before | 8 of 8 | .457 | 2.1 | .44 | 8.6 |
| after | 8 | .319 (better in 8 of 8) | 7.0 | .71 | 4.5 |

Tried alone with hand-written goals, only the first made a clear difference (-.036, standard error .011, 32
years). With the models' goals the fire (-.056 ± .008, as proposed) also helped. Years 32 to 63 were
used while adjusting the changes, 64 to 95 were not, and the gain is the same in both.
The other proposals have not been tried.

Years 0 to 99 are for developing. **Years from 1000 on are for judging a finished mind; do not look
at them before.**

## Seeing a mind at every tick

A running mind exists only in memory, and `lives/*.jsonl` holds model calls, not minds. To keep every
tick, record it:

    python run.py --days 3 --seed 2 --record lives/x.ticks.jsonl      # or `record FILE` in watch.py

Then open `view.html` in a browser and pick the file: needs over time, what pulls the creature
where, its plan and memories, and everything else as stored, with this tick's changes marked. It
runs on your computer only. In Python, `Recording(path).at(tick)` gives one whole tick and
`.series("state", "deficit", "food")` one value over time.

- Each line holds what changed, with a full copy every 720 ticks. About 2 to 3 MB per simulated day.
- Recording never changes a life. A branch starts without a recorder. Existing files are refused.
- Git ignores `*.ticks.jsonl`, since the same seed and call log produce them again.

## Slow thinking

- **Memory** stores each finished errand with the change in every need. At each decision it brings
  back up to 8, scored by similarity, recency and mood. Matching is graded, unlike the value
  table. Recall does not influence the gut, so memory without deliberation changes nothing.
- **The router** decides what deserves thought and from how strong a mind. Those are two separate
  questions: is this worth thinking about, and would a mistake be grave? No to the first leaves it
  to the gut; otherwise the second picks Sonnet or Opus. It has two judges (`--router`):
  - `code` (default): hand-set rules. Danger, being stuck, a surprise, nothing similar remembered,
    or two urges nearly equal. Opus if health is very low or the same trouble came back within 12
    hours. At most one thought per 4 hours, or one per hour in danger.
  - `jev`: code notices anything that might matter, about 5 to 20 moments a day in calm lives and
    40 to 50 in a crisis; Jev answers both questions. Just after a thought it must be surer.
    Works, but has not beaten the rules yet; see below.
- **Jev against the rules** (2026-12-26; recordings in `lives/router-comparison/`). Three lives per
  judge, for 2 days after the orchard empties. Gut-only lives last about 1.2 days.

  | Judge | Alive at 2 days | Health of those alive | Thoughts in 3 lives |
  |---|---|---|---|
  | Rules, as set | 1 of 3 | 0.44 | 26 |
  | Jev | 3 of 3 | 0.04 to 0.42 | 48 |
  | Rules, thinking up to every 90 min (40 in danger) | 3 of 3 | 0.60 to 0.69 | 33 |

  Thinking more often helped, whoever decided on it. Three lives each: a hint, not a result.
- **Deliberation** puts the question to the chosen tier. The answer takes 15 simulated minutes
  from Sonnet and 30 from Opus, during which the gut carries on. If a need changed by more than 30
  points meanwhile, the answer is dropped and the question asked once more.
- **Plans** are leanings such as "when food is low, thornbush -0.4". Each adds to the gut's bids in
  proportion to the need it names and expires with the plan. The gut still picks every action.
- Models see real place names, and are told to use common sense about them but to trust experience
  where the two disagree. So a model may avoid the thornbush because of its name. To the gut a name
  is only a label. Until 2026-12-26 names were invented; the comparison above was made that way.
- Thresholds were set by hand. "Unfamiliar" and "unsure" never fired in 8 trial lives of up to 8 days.

## Model calls

`Models.reason()` asks Sonnet or Opus through Claude Code; `Models.choose()` asks Jev. Both look in the
log first and call the real model only when the answer is not there.

- Use one log file per life. Lives sharing a log would share answers and not be independent.
- A log entry is keyed by actor, hash of the request, and how many times that actor has asked it.
- `live=False` replays only and raises `NotInLog` if the life asks anything new.
- `cap`, `opus_cap` and `jev_cap` limit real calls per run, failed ones included. Forks share the cap and the log.
- Failed calls raise and are not logged. Rerun with the same log to resume.
- Known leak: Claude Code still shows Sonnet the account's email address and a line saying it is
  a Claude agent. Date, folder and machine details are switched off by environment variables
  found by inspecting version 2.1.358, so recheck them after upgrades.

## Shortcuts to know about

- Actors in one world do not perceive or affect each other.
- Recordings in `lives/old/` and `lives/router-comparison/` are from older code and cannot be replayed
  by this one. Commit `973541e` replays the comparison and `tiers-hidden-names.jsonl`. Any change to
  prompts or routing does this to earlier recordings.
- `results.json` is reproduced exactly except for 4 of 4,320 log rows, which differ in the last
  digit of discomfort (below 1e-17). The code before the contract differed the same way. Likely
  cause: a different Python version, since `sum()` rounds differently from 3.12 on. So replay
  lives with the Python version that recorded them.
- The agent is handed categories: it knows "food" from "bed" on sight.
- Its place map is perfect and never fades. Stage 3 should replace it.
- Learned values are a table, so nothing carries over to unfamiliar situations.
- It can sleep when fully rested. There is no internal clock.
- Gains, rates and world settings were set by hand, not fitted to human data. The world was
  made harsher during development because random choice survived in the first versions.
