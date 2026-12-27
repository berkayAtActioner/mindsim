# Walkthrough: one broken promise, two minds

Draft, 2026-12-26. Nothing here is built. It traces one event through the proposed design (profile,
appraisal, emotion, layered memory, nightly reflection) to find where the design is weak. All
numbers run from 0 to 1 and are invented for illustration.

## The event

A storm is due tonight. Mara promised to help mend a roof before dusk. She does not come. The
reason, which nobody else knows: her brother fell ill.

We run this twice, once with Ilse's roof and once with Tomas's. Everything else is the same.

## The two people

| | Ilse, 58 | Tomas, 24 |
|---|---|---|
| Situation | Has lived here all her life, widowed | Arrived last spring |
| Cares most about | Standing on her own feet; people keeping their word | Belonging here; being useful |
| Temperament | Slow to anger, slow to let go | Feels things fast, recovers fast |
| Belief about people | "They help when it suits them" (0.7) | "If they stay away, it is something I did" (0.6) |
| Trust in Mara | 0.5 | 0.8 |
| Formative memory | After her husband died, neighbours promised to help with the harvest. Nobody came. | Mara gave him a bed on his first night. |
| Skill at roofing | High | Low |

## Step by step

### 1. The promise is made (morning)
Mara says she will come. Each mind stores an **expectation**: who, what, by when, which concern it
serves, and how sure they are. Ilse is 0.5 sure and lays out enough tools to work alone. Tomas is
0.8 sure and waits.

*Runs on:* Sonnet, once, to turn the spoken sentence into an expectation. Code from then on.

### 2. Dusk comes and nothing happens
The world sends no event, because nothing occurred. Code in the mind notices that the expectation
has lapsed and raises an event of its own: "Mara did not come."

*Runs on:* code.

### 3. Something comes to mind
The lapse calls up memories before it is judged. Ilse gets the harvest. Tomas gets his first night,
and a recent remark of his that Mara did not laugh at.

*Runs on:* code. Recall matches on people, concerns and feelings, not only on bodily needs as now.

### 4. Appraisal: what does this mean to me?

| Question | Judge | Ilse | Tomas |
|---|---|---|---|
| Which concern does it touch? | code, from the expectation | Keeping one's word | Belonging |
| How unexpected was it? | code, from how sure they were | Somewhat (0.5) | Very (0.8) |
| Whose doing is it? | Jev | Mara chose not to: 0.7 | Something I did: 0.5 |
| Can I still do something? | code, from skills | Yes, alone | Not really |

Jev sees the event, the recalled memories and the relevant beliefs. It does not know the real reason.

### 5. Emotion
Fixed rules in code turn the answers into an emotion with a target:

- **Ilse:** anger at Mara, 0.4. It rises slowly and will fade slowly.
- **Tomas:** shame, 0.6, and worry about Mara's opinion of him, 0.5. Both will fade within a day.

### 6. What the emotion does at once

| | Ilse | Tomas |
|---|---|---|
| Urge | Do it herself; keep away from Mara | Hide, and also go to Mara |
| Attention | On the roof | On signs of being disliked |
| Memory | Stored strongly | Stored strongly |
| Thinking needed? | No. A practised skill covers it. | Yes. Two strong urges conflict. |

Ilse mends the roof in the rain. She ends the night dry, cold and exhausted, which darkens her mood.
No model stronger than Jev was called for her this evening.

### 7. Tomas thinks
The router sends the conflict to Sonnet, with Tomas's concerns, feelings, beliefs and memories. It
returns an interpretation and an intention, not an action: "I may have annoyed her, but I don't know.
Ask her tomorrow, without accusing." The roof leaks and he sleeps badly.

### 8. The next morning
Tomas's intention pulls him to Mara. He asks, and hears about her brother. The event is appraised
again: not his doing, not hers. Shame drops, and concern for Mara takes its place.

Ilse's anger steers her away from Mara, so **she never hears the reason**. Her belief shaped her
behavior, and her behavior protected the belief.

*Runs on:* Sonnet for each side of the conversation, Jev for the second appraisal.

### 9. Night
Reflection reads the day and proposes changes to beliefs. Code limits how far one day can move them.

| | Before | After |
|---|---|---|
| Ilse: trust in Mara | 0.5 | 0.35 |
| Ilse: "They help when it suits them" | 0.7 | 0.73 |
| Tomas: trust in Mara | 0.8 | 0.83 |
| Tomas: "It is something I did" | 0.6 | 0.55 |

Tomas also gains a small lesson: "Asking was better than guessing."

*Runs on:* Sonnet on an ordinary night, Opus when something central to the person moved.

### 10. Three weeks later
Mara asks each of them for help. Ilse has forgotten most of that evening but not that Mara let her
down, so she asks for something in return first. Tomas goes at once.

If Mara mended something of Ilse's unasked, it would contradict a strong belief. That is the kind of
event that should wake Opus, and the kind that changes a person.

## How this maps to people

| Here | In people | Where it diverges |
|---|---|---|
| Appraisal, then emotion | Appraisal theories: feelings follow what an event means to you | In people the influence also runs back, from feeling to judgment, continuously |
| Ilse reads neglect as intent | Attribution bias, shaped by past experience | Ours is an explicit belief we can read and edit |
| Meaning outlasts detail | Gist memory outlasts verbatim memory | People also rebuild and distort details; this draft does not |
| Night-time belief change | Sleep helps consolidate memories | People also change their minds while awake |

## What would prove the state matters

Branch just before dusk, change one thing, and run several copies of each branch, since choices are
partly random. Predictions, written before running:

1. **Remove Ilse's harvest memory.** She blames Mara less and is more likely to ask her.
2. **Raise Tomas's roofing skill.** He feels less helpless, though still ashamed.
3. **Switch emotion off.** Ilse should no longer avoid Mara. If she still does, emotion is decoration.
4. **Swap the two profiles but keep the names.** Behavior should follow the profile, not the name.
5. **Have someone tell Ilse the reason.** Anger drops quickly, trust recovers only partly.

## Weak spots this exposed

1. **Things that don't happen.** The mind reacts only to what the world reports. Without
   expectations there are no broken promises, no waiting and no disappointment. This is the most
   important missing piece, and it is mostly plain code.
2. **Where options come from.** Today an option is a known place or wandering. "Ask without
   accusing" is neither. Proposed: skills and people offer a short list of standard acts (ask, avoid,
   help, refuse, confront), and Sonnet adds a new one only when none fits. **This is the hardest
   open problem.**
3. **Beliefs that protect themselves.** Ilse's mistake is human, but if nothing pushes back, every
   actor hardens over time. Chance meetings, gossip and slowly fading confidence could counter it.
4. **Whose voice Sonnet has.** Tomas's sensible plan may be Sonnet's good sense, not his. If Ilse and
   Tomas in the same position get the same advice, the profile is not doing its job.
5. **Made-up numbers.** Models are poor at choosing "0.35". Proposed: the model picks a direction and
   "slightly", "clearly" or "deeply", and code turns that into a limited step.
6. **I wrote the profiles to fit the story.** Each formative memory happens to match the event. For a
   fair test, profiles must be written before anyone knows what will happen.

## Choices for the owner

1. **Does the world know about promises?** Decided 2026-12-26: no. The world carries only the words
   spoken. Each mind keeps its own version, so two people can honestly disagree about what was
   promised.
2. **Who decides blame?** Proposed: Jev, with Sonnet only when Jev is unsure and the stakes are high.
3. **Are emotions a fixed list?** Proposed: yes, about ten, each with defined effects in code.
   Models may describe a feeling in richer words, but only the listed ones change behavior.
