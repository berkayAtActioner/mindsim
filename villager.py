"""Who lives in the hamlet: a grown person with a profile, and a life to run.

    python villager.py [YEARS]      her life with and without goals; no model is called
    python villager.py plan LOG [--year N] [--days N] [--cap N] [--opus-cap N] [--replay]
        One life in which Sonnet and Opus choose her goals. USES THE SUBSCRIPTION, unless
        --replay. Stopped by a cap or an error, it goes on from LOG when run again.
"""
import argparse
import json
import os
import random
import sys
from multiprocessing import Pool

from controller import Controller
from comfort import Comfort
from enough import Enough
from costs import Costs
from deliberation import slow_modules
from describe import tell_skill
from diary import Diary
from hamlet import DAY, FORAGE, HEARTH, LARDER, THINGS, YEAR, Hamlet
from goals import Goals
from learning import Learning, tell_record
from lessons import Lessons, tell_lesson
from mind import Beliefs, Caution, Curiosity, Mind
from models import ModelError, Models
from planning import Planner, tell_goal_whole
from reflection import Reflection
from second_look import SecondLook
from unease import Unease
from upkeep import Upkeep

_LOADED = {"carrying": ["food", "grain", "wood"]}       # do not put these down for something else

# ---- tests for skills and goals, written short (see goals.py)
_carry = lambda *what: {"sense": "carrying", "is": list(what)}
_season = lambda *which: {"sense": "season", "is": list(which)}
_looks = lambda thing, *kinds: {"thing": thing, "looks": list(kinds)}
_state = lambda thing, what, **more: {"thing": thing, "state": what, **more}
_rule = lambda verb, thing, *tests: {"if": list(tests), "do": [verb, thing]}
_ROOM = {"sense": "arms_full", "is": [False]}
_LIGHT, _DARK = {"sense": "dark", "is": [False]}, {"sense": "dark", "is": [True]}
_DRY = {"sense": "sky", "is": ["clear", "clouds gathering"]}
_FREE = _carry("nothing", "water", "boards")


# Before starting something else, use what is in hand: it would be dropped and lost.
_USE_UP = [_rule("mend", "roof", _carry("boards"), _looks("roof", "worn roof")),
           _rule("tend", "field", _carry("water"), _LIGHT, _state("field", "dry", **{"is": [True]}),
                 _looks("field", "growing field", "unripe field"))]


def _haul(source, verb, what, home, *when, anytime=False):
    """Go there, fill your arms, bring it home. By day and in dry weather, unless `anytime`."""
    fit = () if anytime else (_LIGHT, _DRY)
    return [_rule(verb, source, _carry(what), _ROOM, {"at": source}, *when),
            _rule("store", home, _carry(what)), *_USE_UP,
            _rule(verb, source, _FREE, *fit, *when)]


_FOOD_FROM = [("berry bushes", "gather", [_season("summer"), _looks("berry bushes", "berries", "bare bushes"),
                                          {"last": ["gather", "berry bushes"], "days": 2}]),
              ("old fruit tree", "gather", [_looks("old fruit tree", "fruit")]),
              ("nut trees", "gather", [_season("autumn"), _looks("nut trees", "nuts")]),
              ("river", "fish", [])]
# Only "farm" puts grain away: it fills the seed sack first. Others used to clear their hands of it into the larder,
# and then nothing was left to sow.
SKILLS = {
    "fetch wood": _haul("fallen wood", "gather", "wood", "hearth",
                        _looks("fallen wood", "firewood")),
    "fetch wood at any hour": _haul("fallen wood", "gather", "wood", "hearth",
                                    _looks("fallen wood", "firewood"), anytime=True),
    "gather food": [_rule(v, t, _carry("food"), _ROOM, {"at": t}, *w) for t, v, w in _FOOD_FROM]
    + [_rule("store", "larder", _carry("food"))] + _USE_UP
    + [_rule(v, t, _FREE, _LIGHT, _DRY, *w) for t, v, w in _FOOD_FROM],
    "farm": [
        _rule("store", "seed sack", _carry("grain"), _state("seed sack", "grain", below=1.9)),
        _rule("store", "larder", _carry("grain", "food")),
        _rule("sow", "field", _season("spring"), _LIGHT, _looks("field", "bare field"),
              _looks("seed sack", "seed grain")),
        _rule("harvest", "field", _LIGHT, _DRY, _looks("field", "ripe field")),
        _rule("harvest", "field", _LIGHT, _looks("field", "unripe field"),
              {"heard": "leaves", "days": 4}),
        _rule("tend", "field", _carry("water"), _LIGHT, _looks("field", "growing field", "unripe field"),
              _state("field", "dry", **{"is": [True]}), {"last": ["tend", "field"], "days": 1}),
        _rule("gather", "well", _LIGHT, _looks("field", "growing field", "unripe field"),
              _state("field", "dry", **{"is": [True]}), {"last": ["tend", "field"], "days": 1}),
        _rule("tend", "field", _LIGHT, _looks("field", "growing field", "unripe field"),
              {"last": ["tend", "field"], "days": 2})],
    "mend the roof": [
        _rule("gather", "cottage ruins", _carry("boards"), _ROOM, {"at": "cottage ruins"}),
        _rule("store", "larder", _carry("food")),
        _rule("store", "hearth", _carry("wood")),
        _rule("mend", "roof", _carry("boards")),
        _rule("gather", "cottage ruins", _LIGHT, _DRY, _looks("cottage ruins", "boards"),
              _looks("roof", "worn roof"))],                    # a sound roof cannot be mended
    "keep the night": [
        _rule("light", "hearth", _DARK, _season("winter"), _looks("hearth", "cold hearth"),
              _state("hearth", "wood", above=0)),
        _rule("sleep", "bed", _DARK)],
    "fell the old fruit tree": [
        _rule("store", "larder", _carry("food")),
        _rule("cut_down", "old fruit tree", _LIGHT, _looks("old fruit tree", "fruit", "fruit tree"))],
}
# What a grown villager knows about a year here. All of it is true; what to make of it is not said.
LORE = [
    "The story begins on the first morning of spring. Spring, summer, autumn and winter last 12 days "
    "each. The aim is to be well through all of it, and to be able to go on after.",
    "You eat a bit more than 1 food a day. Fish, berries, nuts and fruit lose a tenth of their worth each "
    "day in the larder. Grain keeps.",
    "Berries grow in summer, nuts in autumn, and the old tree bears fruit early in autumn. There is "
    "fish all year, less in winter and in some years.",
    "Grain can be sown only in spring. It is ripe 26 days later, but not before day 28. Cut unripe it gives "
    "half. A good crop is about 26 food. It suffers if not weeded every 3 days, and from drought unless "
    "watered.",
    "The first frost ruins grain still standing. It mostly comes at the start of winter, in some years "
    "soon after autumn begins. The leaves turn a few days before.",
    "Wood burns for an hour apiece, and an armful is 12. Autumn nights are cold; winter is cold day "
    "and night. A burning hearth keeps the house warm.",
    "A few pieces of wood fall in the forest each day, more in storms. What lies there can run out.",
    "Storms wear the roof down. A bad roof lets in the cold, and wet that spoils stored grain.",
    "Felling the old fruit tree gives about 40 pieces of wood at once, and no more fruit ever.",
]
# What good lessons from earlier years could be, written by hand to see whether any would help. Each was
# checked first: goals set by models in other years were changed to follow it (README).
LEARNED = [
    "Fish bite all winter, even in years when fishing is poor. A larder of about 8 food was enough in "
    "every season. In years when you laid in 14 or 20, much of it rotted, and the hours it took left you hungrier "
    "and more tired than it ever saved.",
    "A winter day burns about 18 wood. With 130 stacked when winter came, and more fetched on fair days, "
    "there was always some left at the end. More than that was work for nothing.",
    "The cottage ruins hold about twelve boards, and once they are gone no more turn up. One board mends a "
    "fifth of the roof. A roof can be mended only when it is below 80% sound.",
    "The seed for next spring was sometimes eaten or forgotten. It was kept more often in years when you "
    "decided early to leave the seed sack alone.",
]
# A sensible year, written by hand. Later a model may choose and revise these.
GOALS = [
    {"aim": "sleep when it is dark, by a fire in winter", "skill": "keep the night", "pull": 0.4},
    {"aim": "never be without wood in winter", "skill": "fetch wood at any hour", "pull": 1.2,
     "while": [_season("winter"), _state("hearth", "wood", below=4)]},
    {"aim": "have a few days of food at home", "skill": "gather food", "pull": 0.5,
     "while": [_state("larder", "food", below=5)]},
    {"aim": "have a few days of wood at home", "skill": "fetch wood", "pull": 0.5,
     "while": [_state("hearth", "wood", below=16)]},
    {"aim": "bring in a crop and keep seed for next year", "skill": "farm", "pull": 0.55,
     "spare": {"seed sack": 0.7}},
    {"aim": "keep the roof sound", "skill": "mend the roof", "pull": 0.45,
     "while": [_state("roof", "sound", below=0.6)]},
    {"aim": "fill the larder for winter", "skill": "gather food", "pull": 0.35,
     "while": [_season("summer", "autumn"), _state("larder", "food", below=20)]},
    {"aim": "stack wood for winter", "skill": "fetch wood", "pull": 0.35,
     "while": [_season("summer", "autumn"), _state("hearth", "wood", below=125)]},
]
# Ada, 34, has lived here alone since her aunt died two winters ago. Every field
# below changes what she does; a trait that changed nothing would not belong here.
ADA = {
    "coarse": {"warmth": [0.4]},
    "knows": {"bed": "bed", "hearth": "cold hearth", "larder": "stocked larder",
              "seed sack": "seed grain", "roof": "sound roof", "field": "bare field",
              "fallen wood": "firewood", "nut trees": "nut trees", "old fruit tree": "fruit tree",
              "river": "river", "well": "well", "berry bushes": "bare bushes",
              "cottage ruins": "boards"},
    # Not all true: the bushes let her down in one bad summer, and she took it to heart.
    "believes": [["berry bushes", "food", 0, 2], ["berry bushes", "stored food", 0, 2]],
    "concerns": {
        "stored food": {
            "text": "food put by at home, enough for two weeks", "thing": "larder", "state": "food",
            "range": [0, 20], "best": 20, "believed": 6, "weight": 0.5, "lines": [0.5],
            "helps": [{"verb": "store", "on": list(LARDER), "if": {"carrying": "food"}},
                      {"verb": "store", "on": list(LARDER), "if": {"carrying": "grain"}},
                      {"verb": "gather", "on": list(FORAGE), "unless": _LOADED},
                      {"verb": "fish", "unless": _LOADED},
                      {"verb": "harvest", "on": ["ripe field"], "unless": _LOADED}]},
        "firewood": {
            "text": "wood stacked by the hearth", "thing": "hearth", "state": "wood",
            "range": [0, 60], "best": 60, "believed": 20, "weight": 0.35, "lines": [0.6],
            "helps": [{"verb": "store", "on": list(HEARTH), "if": {"carrying": "wood"}},
                      {"verb": "gather", "on": ["firewood"], "unless": _LOADED}]},
        "sound roof": {
            "text": "a roof that keeps the weather out", "thing": "roof", "state": "sound",
            "range": [0, 1], "best": 1, "believed": 0.8, "weight": 0.5, "lines": [0.4],
            "helps": [{"verb": "mend", "if": {"carrying": "boards"}},
                      {"verb": "gather", "on": ["boards"],
                       "unless": {"carrying": ["food", "grain", "wood", "boards"]}}]}},
    "skills": SKILLS, "goals": GOALS, "lore": LORE, "turning_points": ["season"],
}


# How somebody looks after themselves: `Life(year, **CARE)`. Use it in new work. Older logs were lived without `enough`, `wholly`, `turns_back`, `own_use`, `puts_away` and `by_way`.
CARE = {"yields": (0.1, 0.4), "wholly": True, "comfort": True, "enough": True, "turns_back": True, "own_use": True, "puts_away": True, "by_way": True}


class Life(Controller):
    """People living in the hamlet, with a short record of how they fare."""
    World = Hamlet

    def __init__(self, year=0, people=None, seed=0, models=None, router="code", rules=False,
                 goals=True, curiosity=True, plans=False, reflect=False, learn=False, yields=None, upkeep=False, comfort=False, second_look=None, unease=None, enough=False, wholly=False, turns_back=False, own_use=False, puts_away=False, by_way=False, resourceful=False, by_state=False):
        """`curiosity`: whether the pull to wander fades. `goals`: whether they act on theirs.
        `plans`: they start with no goals, and a model chooses them (see planning.py). That
        replaces the slow thinking of deliberation.py, to keep the two apart. `reflect`: with
        plans, they also look back at night (see reflection.py). `learn`: with both, they can come
        to new skills (see learning.py). `yields`: goals give way to needs, and `wholly`: the walk too (see goals.py). `upkeep`: they
        learn how long things last and act before the end (see upkeep.py). `comfort`: they do not idle where it does harm (see comfort.py). `by_way`: a need that nothing known meets passes its urgency on to the store that would (`by_way_of` in mind.py). `enough`: once begun, they eat and rest until it is enough (see enough.py). `turns_back`: called while setting out, they go back to whoever calls. `own_use`: a load is worth what it can do for their own things, not for the neighbour's. `puts_away`: counting on somebody to bring a thing, they still put away what they hold of it (see goals.py).
        `second_look`: "code" or "jev" judges errands as they set out (see second_look.py);
        the models are then for that, not for deliberation.py. `unease`: "steps" looks every few hours whether something is going wrong,
        by Jev and then Sonnet (see unease.py); its words reach the planner, so it wants `plans`."""
        if learn and not (plans and reflect):
            raise ValueError("learning skills needs plans and reflection")
        people = people or {"ada": ADA}
        if plans:
            people = {a: {**p, "goals": []} for a, p in people.items()}
        world = self.make_world(people, year)
        super().__init__(world, {
            a: Mind(world.manifest(), profile, extra=(
                [Costs(), Planner(expecting=reflect, learning=learn, talking=getattr(self, "talk", False))] if plans
                else slow_modules(router, rules) if models and not (second_look or unease or getattr(self, "heed", None)) else [])
                 + ([Diary(), Lessons(profile.get("lessons", ())), Reflection()] if plans and reflect else [])
                 + [Learning()] * learn + self.more()
                 + [Caution(), Beliefs()]
                 + [Curiosity()] * curiosity + [Goals(yields, wholly)] * goals + [Upkeep()] * upkeep + [Comfort()] * comfort + [Enough()] * enough + ([SecondLook(second_look)] if second_look else []) + ([Unease(unease)] if unease else []))
            for a, profile in people.items()},
            {a: random.Random(f"{seed}-{a}") for a in people}, models)
        for m in self.minds.values():
            m.module("executive").turns_back, m.nature.own_use, m.nature.by_way = turns_back, own_use, by_way
            m.nature.resourceful = resourceful      # other sources of the same will do, and what was gone may be back (goals.py)
            m.nature.by_state = by_state            # comfort remembers whether the fire burned there (comfort.py)
            if goals:
                m.module("goals").puts_away = puts_away
        self.log = {a: [] for a in people}

    def make_world(self, people, year):
        return Hamlet(tuple(people), year)

    def more(self):
        """Further modules, for lives of another kind (see village.py)."""
        return []

    def after_tick(self, t, who_lived):
        for a in who_lived:
            b = self.world.bodies[a]
            self.log[a].append((t, b.food, b.rest, b.warmth, b.health,
                                (b.doing or {}).get("do")))

    def run(self, days):
        return self.step(int(days * DAY))

    def snapshot(self):
        return {**super().snapshot(), "log": {a: [list(r) for r in rows]
                                              for a, rows in self.log.items()}}

    def last_night(self):
        """Let the thought about the year's end finish. The record of how they fared stays as it is."""
        log = {a: list(rows) for a, rows in self.log.items()}
        self.step(2)
        while any(m.module("reflection").waiting for m in self.minds.values()):
            self.step(1)
        self.step(2)
        self.log = log
        return self

    @classmethod
    def restore(cls, bundle, models=None):
        new = super().restore(bundle, models)
        new.log = {a: [tuple(r) for r in rows] for a, rows in bundle["log"].items()}
        return new


def discomfort(log):
    """The same measure as hamlet_check.py uses for its policies."""
    return sum((1 - f) ** 2 + (1 - r) ** 2 + (1 - w) ** 2 + 2 * (1 - h) ** 2
               for _, f, r, w, h, _ in log) / len(log)


MINDS = {"gut": (False, False), "gut, curiosity fades": (False, True),
         "goals": (True, False), "goals, curiosity fades": (True, True)}


def _year(job):
    kind, number = job
    goals, curiosity = MINDS[kind]
    life = Life(number, seed=number, goals=goals, curiosity=curiosity)
    life.run(YEAR)
    w, log, did = life.world, life.log["ada"], {}
    for r in log:
        did[r[5] or "nothing"] = did.get(r[5] or "nothing", 0) + 24 / len(log)
    return {"kind": kind, "year": number, "days": len(log) / DAY, "discomfort": discomfort(log),
            "low": min(r[4] for r in log), "larder": sum(w.larder.values()), "wood": w.pile,
            "roof": w.roof, "seed": w.seed, "did": did}


def main(years):
    with Pool(8) as pool:
        lives = pool.map(_year, [(k, y) for k in MINDS for y in range(years)], chunksize=1)
    print("mind                    alive   days (worst, median)   discomfort   hours a day spent on")
    for k in MINDS:
        r = [x for x in lives if x["kind"] == k]
        days = sorted(x["days"] for x in r)
        did = {v: sum(x["did"].get(v, 0) for x in r) / len(r) for x in r for v in x["did"]}
        print(f"{k:23} {sum(d >= YEAR for d in days):2}/{len(r)}   {days[0]:5.1f} "
              f"{days[len(r) // 2]:5.1f}   {sum(x['discomfort'] for x in r) / len(r):18.3f}   "
              + ", ".join(f"{v} {h:.1f}" for v, h in sorted(did.items(), key=lambda x: -x[1])[:9]))
    return lives


def tell_nights(mind):
    for h in mind.module("reflection").history:
        print(f"\nnight after day {h['minute'] // DAY}, {h['tier']}: {'; '.join(h['why'])}\n  {h['thought']}")
        for x in h["lessons"]:
            print(f"  + {tell_lesson({'held': 0, 'failed': 0, **x})}, from days {x['days']}")
        for x in h["refused"]:
            print(f"  refused: {x}")
        if h["drop"]:
            print(f"  taken back: {', '.join(h['drop'])}")
        if h["beyond"]:
            print(f"  beyond a plan: {h['beyond']}")
    kept = mind.module("lessons")
    print("\nlessons at the end:")
    for i, x in [*kept.lessons.items(), *kept.gone.items()]:
        print(f"  {i} {tell_lesson(x)}" + (f"  GONE: {x['why']}" if i in kept.gone else ""))


def without(skill):
    """Ada, had she never learned one of her skills."""
    return {**ADA, "skills": {k: v for k, v in SKILLS.items() if k != skill}}


def tell_learning(mind):
    kept = mind.module("learning")
    for h in kept.history:
        print(f"\nday {h['minute'] / DAY:.1f}, a skill{', second try' if h['second'] else ''}: {'; '.join(h['trouble'])}\n"
              f"  {h['thought']}")
        if h["skill"]:
            print("\n".join([f"  * {h['skill']['name']}, for {h['skill']['for']}"] + [
                f"    {i}. {x}" for i, x in enumerate(tell_skill(h["skill"]["rules"]), 1)]))
        for x in h["problems"]:
            print(f"  ! {x}")
    print("\nskills learned:")
    for name, x in [*kept.learned.items(), *kept.gone.items()]:
        print(f"  {name}, since day {x['since'] / DAY:.1f}: {tell_record(x)}" + (
            "  GIVEN UP" if name in kept.gone else ""))


def options(prog):
    """What a planned life is made from. `day_view.py` takes the same."""
    p = argparse.ArgumentParser(prog=prog)
    p.add_argument("log")
    for name, usual in (("year", 0), ("days", YEAR), ("cap", 20), ("opus-cap", 5)):
        p.add_argument(f"--{name}", type=int, default=usual)
    p.add_argument("--replay", action="store_true", help="only from the log; call nobody")
    p.add_argument("--learned", nargs="?", const="by hand", metavar="FILE",
                   help="she remembers lessons from earlier years: from this file, or else the hand-written ones")
    p.add_argument("--reflect", action="store_true", help="look back at night and keep lessons")
    p.add_argument("--learn", action="store_true", help="with --reflect: work out new skills")
    p.add_argument("--without", metavar="SKILL", choices=list(SKILLS), help="she never learned this one")
    return p


def planned(a):
    ada = without(a.without) if a.without else ADA
    if a.learned:
        with open(a.learned if a.learned != "by hand" else os.devnull) as f:
            told = [tell_lesson(x) for x in json.loads(f.read() or "[]")]
        ada = {**ada, "learned": told or LEARNED}
    return Life(a.year, {"ada": ada}, seed=a.year, plans=True, reflect=a.reflect, learn=a.learn, models=Models(
        a.log, live=not a.replay, cap=a.cap, opus_cap=a.opus_cap))


def plan(args):
    """One life with goals chosen by models, told thought by thought."""
    a = options("villager.py plan").parse_args(args)
    life, stopped = planned(a), None
    try:
        life.run(a.days)
        if a.reflect and life.living():
            life.last_night()
    except (ModelError, RuntimeError) as e:
        stopped = e
    for h in life.minds["ada"].module("planning").history:
        print(f"\nday {h['minute'] / DAY:.1f}, {h['tier']}: {h['reason']}\n  {h['thought']}")
        for g in h["goals"]:
            print(f"  - {tell_goal_whole(g)}")
        if h["held"]:
            print("  (held back: this cannot be undone, so Opus was asked)")
        for x in h["refused"]:
            print(f"  not used: {x}")
    if a.reflect:
        tell_nights(life.minds["ada"])
    if a.learn:
        tell_learning(life.minds["ada"])
    log, w = life.log["ada"], life.world
    print(f"\nyear {a.year}: {'alive' if life.living() else 'dead'} after {len(log) / DAY:.1f} days, "
          f"discomfort {discomfort(log) if log else 0:.3f}, larder {sum(w.larder.values()):.1f}, "
          f"wood {w.pile:.0f}, seed {w.seed:.1f}, tree felled: {w.felled}")
    print(f"real calls this run: {life.models.spent}")
    if stopped:
        print(f"stopped early: {stopped}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["plan"]:
        plan(sys.argv[2:])
    else:
        main(int(sys.argv[1]) if len(sys.argv) > 1 else 12)
