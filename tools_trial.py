"""Can a model work out a chain of acts nobody showed it? The harder half of test 2 in new-skills.md.

    python tools_trial.py show              the question; no call
    python tools_trial.py rehearse          only the skills written by hand; no call
    python tools_trial.py ask LOG           3 calls to the strongest model. USES THE SUBSCRIPTION
    python tools_trial.py ask LOG --replay  the same from the log
    python tools_trial.py again LOG NEW     each skill in LOG goes back to its writer once, with the doubts code
                                            has: 3 more calls, kept in NEW. Also with --replay

The small world with tools from test_skills.py. Someone has lived there for six days, but never made
a pickaxe, mined, or put stone away. They have no skills, so there are no examples. The new one
must bring 20 stone to the chest: chop logs, saw planks, craft a pickaxe, mine, put away.
Trees run out for a while, and pickaxes break at random. Each skill is carried out from 40
beginnings, half of them with empty hands. There are no gut and no goals here, only the skill.
"""
import random
import sys

from describe import tell_skill
from hamlet import DAY
from mind import Mind
from models import FakeClaude, Models
from skill_writer import again, as_answer, question, read
from skills import Then, check, vocabulary
from test_skills import Mine, amount, looks, rule

WANTED = 20
NEW = ("craft_pickaxe", "mine", "stash", "blow_up")         # acts never done before
AT_ROCK, AT_CHEST = {"at": "rock"}, {"at": "chest"}
pack = lambda what, **k: amount("pack", what, **k)
CHAIN = [rule("craft_pickaxe", "table", pack("planks", above=2)), rule("saw", "pack", pack("logs", above=0))]
CHOP = rule("chop", "oak", looks("oak", "oak tree"))
BY_HAND = {
    "crude": [rule("stash", "chest", pack("stone", above=0)), rule("mine", "rock")],
    "plain chain": [rule("stash", "chest", pack("stone", above=0)), rule("mine", "rock", pack("pickaxes", above=0)),
                    *CHAIN, CHOP],
    "careful": [rule("stash", "chest", AT_CHEST, pack("stone", above=0)),
                rule("mine", "rock", AT_ROCK, pack("pickaxes", above=0), pack("stone", below=WANTED)),
                rule("stash", "chest", pack("stone", above=9)), rule("mine", "rock", pack("pickaxes", above=0)),
                *CHAIN, rule("stash", "chest", pack("stone", above=0)),
                # Not "if it looks like an oak": the last one felled is remembered as a sapling, for ever.
                rule("chop", "oak")]}


def ask_about():
    w = Mine()
    past, nature = w.lived(never=NEW)
    percept = Mind(w.manifest()).sense(w.observe(), [])
    request = question(
        [f"there is no stone in the chest, and {WANTED} are needed there for a wall",
         "none of the skills brings any", "So a skill is needed that sees to chest stone."],
        [f"chest stone is below {WANTED} (steady)"], {"known": w.known}, percept, past, nature, [], ())
    return request, nature, past, vocabulary(past.kept, nature)


def carry_out(rules, start, days=1):
    """Minutes until enough stone is in the chest, or None if that takes more than so many days."""
    rng, w = random.Random(start), Mine()
    mind, known = Mind(w.manifest()), {}
    w.t, w.food = rng.randrange(DAY), rng.uniform(5, 20)
    for w.place in sorted(set(w.AT.values())):          # they have seen all of it once
        known.update(mind.sense(w.observe(), [])["seen"])
    w.place = rng.choice(sorted(set(w.AT.values())))
    if start % 2:
        w.pack = {k: rng.choice([0, 0, 1, 3, 6]) for k in w.pack}
    minute, last = 0, {}
    while minute < days * DAY:
        o = w.observe()
        percept = mind.sense(o, [])
        known.update(percept["seen"])
        if w.stashed >= WANTED:
            return minute
        n = Then({"clock": minute, "last": last, "heard": {}, "things": known, "near": [
            k for k, t in percept["seen"].items() if t.get("minutes") == 0], "senses": percept["senses"],
            "deficit": {k: percept["deficit"][k] for k in percept["body"]}}, mind.nature).rule(rules)
        spent = 1
        if n is not None:
            verb, thing = rules[n]["do"]
            if w.AT.get(thing, w.place) != w.place:
                spent = o["paths"][thing]
                w.place = w.AT[thing]
            elif {"verb": verb, "target": thing} in o["affordances"]:
                w.do(verb, rng)
                last[f"{verb} {thing}"], spent = minute, w.VERBS[verb]["minutes"]
        for _ in range(spent):                          # trees grow back meanwhile
            w.trees = 3 if rng.random() < 0.05 else w.trees
        minute, w.t, w.food = minute + spent, w.t + spent, max(0, w.food - 0.02 * spent)
    return None


def trial(models=None, times=3):
    request, nature, past, words = ask_about()
    skills = dict(BY_HAND)
    for name, rules in BY_HAND.items():
        try:
            print(name, check({"name": name, "rules": rules, "for": {"then": {
                "thing": "chest", "state": "stone", "rises": 5}, "within": 1}}, nature, past))
        except ValueError as e:
            print(name, "REFUSED:", e)
    keys = [models.key("opus", "writer, stone", request) for _ in range(times)] if models else []
    for i, a in enumerate([f.result() for f in [models.submit(k, "opus", request) for k in keys]], 1):
        print(f"\n-- answer {i}: {a['name']}\n{a['thought']}")
        try:
            skill = read(a, words)
            print("\n".join(f"  {n}. {x}" for n, x in enumerate(tell_skill(skill["rules"]), 1)))
            print("  promise:", a["promise"])
            skills[f"answer {i}"] = skill["rules"]      # carried out even if refused, to judge the checker too
            print("  code:", check(skill, nature, past))
        except ValueError as e:
            print("  REFUSED:", e)
    print(f"\n{'':12} from empty hands        from something in the pack")
    for name, rules in skills.items():
        took = [carry_out(rules, s) for s in range(40)]
        say = lambda some: f"{sum(x is not None for x in some):2} of {len(some)}, " + (
            f"{sum(x for x in some if x is not None) / max(1, sum(x is not None for x in some)):4.0f} minutes")
        print(f"{name:12} {say(took[::2]):24}{say(took[1::2])}")
    if models:
        print("\nreal calls this run:", models.spent)


def second_try(first, models, times=3, starts=range(2000, 2200)):
    """`first` replays the first answers. Every skill meets the same 200 beginnings."""
    request, nature, past, words = ask_about()
    old = [first.reason("writer, stone", request["system"], request["prompt"], request["schema"], tier="opus")
           for _ in range(times)]
    problems = [check(read(a, words), nature, past)["doubts"] for a in old]
    asks = [again(request, a, p) for a, p in zip(old, problems)]
    answers = [models.submit(models.key("opus", f"writer, stone, again {i}", r), "opus", r) for i, r in enumerate(asks, 1)]
    skills = dict(BY_HAND)
    for i, (a, p, f) in enumerate(zip(old, problems, answers), 1):
        b = f.result()
        print(f"\n-- answer {i}, sent back with:", *p, sep="\n   . ")
        print(b["thought"])
        skills[f"first {i}"] = read(a, words)["rules"]
        try:
            skill = read(b, words)
            print("\n".join(f"  {n}. {x}" for n, x in enumerate(tell_skill(skill["rules"]), 1)))
            skills[f"second {i}"] = skill["rules"]      # measured even if refused, to judge the checker too
            print("  code:", check(skill, nature, past))
        except ValueError as e:
            print("  REFUSED:", e)
    print(f"\n{len(starts)} beginnings")
    for name, rules in skills.items():
        # The first measure was one day, which the question never said. Mended skills look again after a day.
        took = [x for x in (carry_out(rules, s, days=3) for s in starts) if x is not None]
        print(f"{name:12} {100 * sum(x <= DAY for x in took) / len(starts):5.1f}% within a day, "
              f"{100 * len(took) / len(starts):5.1f}% within three; {sum(took) / max(1, len(took)):4.0f} minutes")
    print("\nreal calls this run:", models.spent)


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["show"]:
        r = ask_about()[0]
        print(r["system"], "\n\n----\n", r["prompt"], sep="")
    elif args == ["rehearse"]:
        plain = as_answer({"name": "stone", "rules": BY_HAND["plain chain"], "for": {
            "then": {"thing": "chest", "state": "stone", "rises": 5}, "within": 1}})
        trial(Models(claude=FakeClaude(lambda request: plain)), times=1)
    elif args[:1] == ["ask"] and len(args) > 1:
        trial(Models(args[1], live="--replay" not in args, cap=0, opus_cap=3, jev_cap=0))
    elif args[:1] == ["again"] and len(args) > 2:
        second_try(Models(args[1], live=False), Models(args[2], live="--replay" not in args, cap=0, opus_cap=3, jev_cap=0))
    else:
        sys.exit(__doc__)
