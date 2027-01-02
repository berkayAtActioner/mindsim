# The contract between a world and a mind

**Agreed and built 2026-12-26 for stepped worlds.** `contract.py` checks it, `toy.py` is the first
world behind it. Not built: interviews, real-time worlds. It says what crosses the line between any world and
any mind, so one mind can live in a grid, a text world, Minecraft or Unity.

Which model thinks about what is *not* part of the contract. A world cannot tell whether a choice
came from code or from Opus.

## Rules
1. **The world owns facts; the mind owns meaning.** The world says food is 0.3. The mind makes
   that hunger.
2. **The mind knows only what it is sent.** Limits on the senses are part of the experiment, so
   the adapter applies them deliberately and never passes "everything nearby" for convenience.
3. **Everything that crosses is plain data** (JSON), so it can be logged, replayed and saved.
4. **Extras are welcome.** Worlds may send events and actions beyond the core. Each carries a
   plain `text` description, so a mind that has no code for it can still think about it.

## 1. Manifest: sent once, at the start
```json
{"contract": "0.1",
 "tick_seconds": 60,
 "supports": {"step": true, "snapshot": true, "realtime": false},
 "body": {
   "food":   {"range": [0, 1], "best": 1, "text": "how well fed"},
   "health": {"range": [0, 1], "best": 1, "vital": true, "text": "death at 0"}},
 "verbs": {
   "go_to": {"text": "walk to a thing or position"},
   "eat":   {"text": "eat at a place", "on": ["food"], "serves": ["food"], "minutes": 10},
   "sleep": {"text": "sleep in a bed", "on": ["bed"], "serves": ["rest", "warmth"], "minutes": 30}},
 "area": [20, 20]}
```
`tick_seconds` is how much simulated time one tick covers. The mind keeps its own time in minutes
from it, so memory, learning and thinking last equally long whatever the tick.

The mind builds one drive per `body` entry instead of having four written in. `serves` is what the
creature knows from birth: which kind of act helps which need, never which place is better. `on` lists the kinds of thing a
verb works on, so the mind can plan for a place it remembers but cannot see.

To wander, a mind picks a random spot in `area`. A world without positions leaves `area` out and
offers a `wander` verb instead. Two more names mean something to a mind: `wait` (stay put, no target)
and `look` (a harmless act on a thing). A world may leave them out.

Where hands hold one kind of thing at a time, a verb says what it puts in them, by kind of thing:
`"takes": {"firewood": "wood", "well": "water"}`. The sense `carrying` then names what they hold, or `"nothing"`, and
`arms_full` whether more fits. Taking something else drops the load, and the mind weighs that. All optional.

Where one load will also do for another, the world says so once: `"counts_as": {"grain": "food"}` in the manifest. Then a promise of food is kept with grain,
but one of grain not with fish. Needed wherever an act can put something else in the hands than its `takes` says, such as a larder with only grain in it.

A store may hold several things. A verb that says `"choose": true` lets a command name what will do, best first: `{"do": "take_out", "target": "larder", "what": ["grain"]}`.
The world hands over the first of these that is there; if none is, the act fails and nothing is taken. Without `what` the world decides.

What merely being beside a thing does, without any act, the world may say too: `"beside": {"burning hearth": ["warmth"]}` in the manifest. It uses nothing up, so a guest may do it where the wood is not theirs to take.

A verb may name what it uses of the actor's own from afar: `"spends": ["seed sack"]` for sowing. Otherwise an empty sack at home looks like a theft.

A verb that uses up what lies in the thing itself may say how that shows: `"into": {"what": "wood", "shows": "burning hearth", "at_most": 8}` for feeding a fire. Whoever finds less wood beside a burning fire then knows where it most likely went, if it is no more than `at_most`.

A verb during which one sees nobody says `"unaware": true`, such as sleeping. Otherwise somebody who was there all night seems to have gone.

A verb that damages what it is done to says what becomes of it: `"spoils": {"locked door": "broken door"}`. It then counts as using up what is another's, and the owner can tell that something was broken. A verb that closes a way in says `"shuts": true`, one that opens it `"opens": true`: in a moment of danger the mind knows by this what would keep others out.

A verb marked `"forever": true` does something that cannot be undone. A mind should think harder first.

## 2. Observation: every tick
```json
{"tick": 5120,
 "body": {"food": 0.31, "rest": 0.74, "warmth": 0.90, "health": 0.98},
 "senses": {"dark": false, "position": [15, 13]},
 "things": [{"id": "orchard", "kind": "food", "minutes_away": 1, "position": [16, 13]}],
 "affordances": [
   {"verb": "eat", "target": "orchard", "minutes": 10},
   {"verb": "go_to", "target": "any"}],
 "events": [{"type": "action_done", "action": "a41", "text": "you arrived"}]}
```
- `things` lists only what is sensed now. Remembering the rest is the mind's job.
- A thing may carry `state`, plain facts visible from where the actor stands, such as
  `{"stock": 0.4}` for a larder.
- `paths` is optional: walking minutes from here to every thing the actor knows the way to. A world
  without positions needs it, or the mind would go by how far a thing was when last seen.
- `position` is optional, since a text world may have none. `minutes_away` is what choices use.
- `affordances` lists what can be done now with what is in reach. In a rich world the adapter
  sends the nearby or relevant ones, not thousands.
- Minds and models see names as the world sends them. An experiment that must hide them does so in
  the adapter.

## 3. Events
Core types: `appeared`, `vanished`, `hurt`, `heard`, `saw`, and the action events below. `hurt`
means damage, not a need running down by itself; it is the mind's only source of pain. Anything
else is an extra and needs `text`. Events say what happened, never how important it is. Judging
importance belongs to the mind; it is the first question the router answers.

`heard` and `saw` are how actors perceive each other:
```json
{"type": "heard", "by": "tomas", "to": ["you"], "words": "Is everything all right?",
 "text": "Tomas said to you: Is everything all right?"}
{"type": "saw", "by": "ilse", "did": "carry", "target": "wood",
 "text": "Ilse carried wood to Mara's house"}
```
- `heard` covers being spoken to and overhearing. `to` lists whom the words were addressed to;
  "you" is the actor receiving the event. `to` is null if the actor could not tell.
- `by` is null if the actor could not tell who it was. `target` is optional.
- The world decides who could hear or see it, from physical facts such as distance and walls.
- `what` is optional: what was carried off, given or put away, such as `"what": "food"`.
- An act done to the actor has `"target": "you"`: "Tomas gave you wood".
- A person nearby is also a thing, of kind `person`. Its `state` holds what anyone could see: what they are doing and carrying, how they look, and `"asleep": true` if so.
- Somebody one has noticed but cannot make out is a thing of kind `somebody`, not `person`, with only what can be seen of them. Tracks are a thing of kind `tracks`, with `lead_to` or `of` (what left them) in their `state`. Neither is in `paths`: one cannot walk to them. A mind forgets what is not in `paths` as soon as it is out of sight, so animals belong there too (`wolves.py`).
- A verb may say `harms: true`: done to a person it is neither help nor use, but force (`struggle.py`). The extra sense `held_by` names whoever holds one; only what is among the affordances can be done then.
- An extra event `noise` (with `thing`, where it comes from) is a sound without words, such as a knock. First sent by `doors.py`.
- First sent by `neighbours.py` (2026-12-28).
- Both report only what was perceptible: the words, a raised voice, an act. Never what was
  meant: "Tomas apologized" is a reading, and belongs to the mind.

## 4. Actions
The mind sends `{"do": "eat", "target": "orchard", "id": "a42"}` or `{"cancel": "a42"}`.

    requested -> rejected
              -> started -> done | failed | interrupted

- Every request ends in exactly one of `rejected`, `done`, `failed` or `interrupted`.
- One bodily action at a time. Speech is a second channel, so an actor can talk while walking:
  `{"do": "say", "to": ["ada"], "words": "Good morning.", "id": "s3"}`. `to` may be left out. It interrupts nothing and ends at once, as `done`, or
  as `rejected` if nobody could hear.
- If two want the last of something in the same tick, the world decides by lot. An act that can no longer be completed ends as `failed`.
- A new bodily action interrupts the current one.
- `failed` carries a `reason` only if the creature could tell. Eating at an empty orchard is
  `done`, with food unchanged. If the world announced "nothing here", the puzzle would be gone.
- The world carries out one action, such as finding the way. A sequence, such as "gather wood,
  then build", is a skill and belongs to the mind.

A dead actor simply drops out of the observations.

## 5. Clock and thinking time
Each tick the controller gives the mind an observation and the mind answers **at once** with zero
or more commands. Slow thinking never blocks that answer:

1. The mind files a thought: `{"id": "t7", "cost_ticks": 15, "model": "sonnet", "request": {...}}`.
2. The gut keeps running the body meanwhile. It may choose to stand still.
3. The answer comes back in a later tick. The mind checks that it still fits before using it.

**Stepped worlds come first.** The controller owns the clock, so the world can wait for a model or
for the owner. Two kinds of time stay separate:
- **Simulated time:** a thought always costs `cost_ticks`, and its answer arrives exactly then.
- **Real time:** if the model has not replied by that tick, the controller holds the world until
  it has. The creature never notices, and neither computer speed nor a pause changes a life.

The world need not stop as soon as someone starts thinking, only when an answer falls due. With
many actors, their model calls can therefore run side by side.

**The controller offers:** pause, step N ticks, run until a tick or a condition (an actor starts
to think, is hurt, dies), look inside any mind, interview a copy, snapshot, and branch.

**Many actors:** all observe the same moment, then all actions resolve together. The order in
which actors are listed, or in which model replies come back, must not matter.

**Real-time worlds later.** The same steps apply, except that an answer arrives whenever the
model replies and is dropped if past a deadline.

## 6. Snapshots
Taken between ticks, as one JSON bundle: contract version, tick, world, every mind, every random
generator, actions in progress, undelivered events, unanswered thoughts, and position in the call
log.
- **Restore** continues the same life. **Branch** changes one thing, or asks models afresh.
- **Interview**: question a copy of the mind while the world stays paused.
- **Waiting thoughts:** the controller waits for their answers and saves them too.
- A world that cannot snapshot says so in `supports`. The mind can still be saved, but not
  restored into the same moment.

## How it was checked
- Lives without deliberation match the code from before the contract: 56 lives of 5 to 9 days, and
  the full experiment suite.
- `test_contract.py` runs the same mind, unedited, in a second world with no positions, other
  needs, other units, a need that is best at zero, and verbs it has never met. This found one
  flaw: the mind had taken any drop in a vital signal for pain.
- A real, very different world is still the true test.

## Choices made
Agreed by the owner. Each can be revisited if building shows it was wrong.

1. **Does the body carry on during slow thinking?** Yes. Real-time worlds will need it, and
   people walk while they ponder. The cost: the plan may be out of date when it arrives.
2. **Who finds the way?** The world. Engines do it well, and it says little about minds.
   The cost: the creature cannot get lost unless the adapter allows it.
3. **What is known from birth?** Which kind of act serves which need. Dropping `serves`
   gives a creature that must learn even that food helps hunger, probably dying often.
4. **Does the world explain failures?** Only what the creature could tell by itself.
5. **Are weights on needs the world's or the mind's?** The mind's. Two creatures in one
   world can then care differently, which is a start on personality.
