"""python test_skills.py     (no network, no subscription use)

The checker must not be made for one world. So the skills here are for three: the hamlet, the
toy world, and a small made-up one with an inventory, tools and crafting, as in Minecraft.
"""
import random

from contract import VERSION, check_manifest, check_observation
from describe import tell_skill
from hamlet import DAY
from mind import Mind
from sim import Sim
from skill_writer import as_answer, question, read
from skills import Moments, check, implies, never_looks_again, requirements, vocabulary
from villager import ADA, SKILLS, Life

rule = lambda verb, thing, *tests: {"if": list(tests), "do": [verb, thing]}
sense = lambda s, *v: {"sense": s, "is": list(v)}
looks = lambda t, *v: {"thing": t, "looks": list(v)}
amount = lambda t, s, **k: {"thing": t, "state": s, **k}
need = lambda n, **k: {"need": n, **k}


def skill(then, *rules, name="new", within=1):
    return {"name": name, "rules": list(rules), "for": {"then": then, "within": within}}


# ---- a world with tools and crafting. Nothing is carried in the hands: there is a pack.

class Mine:
    AT = {"oak": "wood", "table": "camp", "furnace": "camp", "chest": "camp", "bed": "camp",
          "rock": "hill", "cows": "meadow", "tnt": "hill"}
    VERBS = {
        "go_to": {"text": "walk to a thing"}, "wait": {"text": "stay", "minutes": 1},
        "chop": {"text": "chop a log", "on": ["oak tree"], "minutes": 1},
        "saw": {"text": "make four planks of a log", "on": ["pack"], "minutes": 1},
        "craft_pickaxe": {"text": "make a pickaxe of three planks", "on": ["crafting table"], "minutes": 1},
        "mine": {"text": "break stone with a pickaxe", "on": ["stone"], "minutes": 1},
        "hunt": {"text": "get raw meat", "on": ["cow"], "minutes": 2},
        "cook": {"text": "cook raw meat with a log", "on": ["furnace"], "minutes": 3},
        "eat": {"text": "eat cooked meat", "on": ["pack"], "serves": ["food"], "minutes": 1},
        "sleep": {"text": "sleep until day", "on": ["bed"], "serves": ["health"], "minutes": 300},
        "stash": {"text": "put stone in the chest", "on": ["chest"], "minutes": 1},
        "blow_up": {"text": "blow up the hill", "on": ["tnt"], "minutes": 1, "forever": True}}
    COSTS = {"saw": "logs", "mine": "pickaxes", "cook": "raw meat", "eat": "cooked meat", "stash": "stone"}

    def __init__(self, breaks=0.2):
        self.breaks = breaks                    # how often mining costs the pickaxe
        self.t, self.place, self.food, self.trees = 0, "camp", 14.0, 3
        self.pack = {"logs": 0, "planks": 0, "pickaxes": 0, "stone": 0, "raw meat": 0, "cooked meat": 0}
        self.stashed = 0

    def manifest(self):
        body = lambda text, **m: {"range": [0, 20], "best": 20, "text": text, **m}
        return {"contract": VERSION, "tick_seconds": 60, "verbs": self.VERBS,
                "supports": {"step": True, "snapshot": False, "realtime": False},
                "body": {"food": body("how well fed"), "health": body("death at 0", vital=True)}}

    def things(self):
        kinds = {"oak": "oak tree" if self.trees else "sapling", "table": "crafting table", "furnace": "furnace",
                 "chest": "chest", "bed": "bed", "rock": "stone", "cows": "cow", "tnt": "tnt"}
        out = [{"id": "pack", "kind": "pack", "minutes_away": 0, "state": dict(self.pack)}]
        for t, p in self.AT.items():
            if p == self.place:
                out.append({"id": t, "kind": kinds[t], "minutes_away": 0,
                            **({"state": {"stone": self.stashed}} if t == "chest" else {})})
        return out

    def night(self):
        return self.t % DAY >= 720

    def can(self, verb, kind):
        d, p = self.VERBS[verb], self.pack
        return kind in d.get("on", ()) and p.get(self.COSTS.get(verb), 1) > 0 and (
            verb != "craft_pickaxe" or p["planks"] >= 3) and (verb != "cook" or p["logs"]) and (
            verb != "sleep" or self.night())

    def observe(self):
        things = self.things()
        return {"tick": self.t, "body": {"food": self.food, "health": 20}, "senses": {
                    "night": self.night(), "weather": "rain" if self.t % 5000 > 4000 else "clear"},
                "things": things, "paths": {t: 0 if p == self.place else 3 for t, p in self.AT.items()},
                "affordances": [{"verb": "go_to", "target": "any"}] + [
                    {"verb": v, "target": t["id"]} for t in things for v in self.VERBS if self.can(v, t["kind"])],
                "events": []}

    def do(self, verb, rng):
        p = self.pack
        gain = {"chop": "logs", "mine": "stone", "hunt": "raw meat", "cook": "cooked meat"}.get(verb)
        if verb in self.COSTS and verb != "mine":
            p[self.COSTS[verb]] -= 1
        if gain:
            p[gain] += 1
        p["logs"] -= verb == "cook"
        p["planks"] += 4 * (verb == "saw") - 3 * (verb == "craft_pickaxe")
        p["pickaxes"] += (verb == "craft_pickaxe") - (verb == "mine" and rng.random() < self.breaks)
        self.stashed += verb == "stash"
        self.food = min(20, self.food + 5 * (verb == "eat"))
        self.trees = 3 if rng.random() < 0.05 else max(0, self.trees - (verb == "chop"))

    def lived(self, days=6, never=("blow_up",)):
        """What someone remembers who tried this and that for a few days, but `never` some acts."""
        rng, mind, moments, known = random.Random(1), Mind(self.manifest()), Moments(gap=10, most=900), {}
        did = []
        for _ in range(days * DAY):
            o = self.observe()
            o["events"] = [{"type": "action_done", "action": c["id"], "text": "done"} for c in did]
            percept = mind.sense(o, [])
            known.update({k: {**v} for k, v in percept["seen"].items()})
            moments.step({"known": known, "commands": did}, percept, rng)
            did = []
            acts = [a for a in o["affordances"] if a["verb"] not in ("go_to", *never)]
            if rng.random() < 0.3:
                self.place = rng.choice(sorted(set(self.AT.values())))
            elif acts:
                act = rng.choice(acts)
                self.do(act["verb"], rng)
                did = [{"id": f"a{self.t}", "do": act["verb"], "target": act["target"]}]
            self.food = max(0, self.food - 0.02)
            self.t += 1
        self.known = known
        return moments, mind.nature


def hamlet(days=14):
    """Spring and the first days of summer with the goals written by hand."""
    x, moments = Life(33, seed=33), Moments()
    x.minds["ada"].modules.append(moments)
    x.run(days)
    return moments, x.minds["ada"].nature


def toy():
    x, moments = Sim(seed=1), Moments()
    x.minds["ada"].modules.append(moments)
    x.step(3 * DAY)
    return moments, x.minds["ada"].nature


LIGHT, FREE = sense("dark", False), sense("carrying", "nothing")
SOUND = {
    "hamlet": {
        "a fire in a storm": skill(looks("hearth", "burning hearth"), rule(
            "light", "hearth", sense("sky", "storm"), looks("hearth", "cold hearth"), amount("hearth", "wood", above=0))),
        "a fire when cold": skill(need("warmth", above=60), rule(
            "light", "hearth", need("warmth", below=50), looks("hearth", "cold hearth"), amount("hearth", "wood", above=0))),
        "berries straight from the bush": skill(need("food", above=60), rule(
            "eat", "berry bushes", need("food", below=60), looks("berry bushes", "berries"))),
        "a winter fire at night": skill(looks("hearth", "burning hearth"), rule(    # in summer, never seen yet
            "light", "hearth", sense("season", "winter"), sense("dark", True), looks("hearth", "cold hearth"))),
        "boards before they are needed": skill(amount("roof", "sound", above=0.8),
            rule("mend", "roof", sense("carrying", "boards"), looks("roof", "worn roof")),
            rule("gather", "cottage ruins", FREE, LIGHT, looks("cottage ruins", "boards"), amount("roof", "sound", below=0.85))),
    },
    "toy": {
        "eat when hungry": skill(need("food", above=60), rule("eat", "orchard", need("food", below=50))),
        "sleep when tired or cold": skill(need("rest", above=60), rule("sleep", "bed", need("rest", below=40)),
                                          rule("sleep", "bed", need("warmth", below=40))),
    },
    "mine": {
        "a pickaxe from nothing": skill(amount("pack", "pickaxes", above=0),
            rule("craft_pickaxe", "table", amount("pack", "pickaxes", below=1), amount("pack", "planks", above=2)),
            rule("saw", "pack", amount("pack", "pickaxes", below=1), amount("pack", "logs", above=0)),
            rule("chop", "oak", amount("pack", "pickaxes", below=1), looks("oak", "oak tree"))),
        "bring home stone": skill({"thing": "chest", "state": "stone", "rises": 5},
            rule("stash", "chest", amount("pack", "stone", above=8)),
            rule("mine", "rock", amount("pack", "pickaxes", above=0))),
        "a cooked meal": skill(need("food", above=70),
            rule("eat", "pack", amount("pack", "cooked meat", above=0), need("food", below=70)),
            rule("cook", "furnace", amount("pack", "raw meat", above=0), amount("pack", "logs", above=0)),
            rule("hunt", "cows", amount("pack", "raw meat", below=1), sense("night", False)),
            rule("chop", "oak", amount("pack", "logs", below=1), looks("oak", "oak tree"))),
        "always chopping": skill({"thing": "pack", "state": "logs", "rises": 3}, rule("chop", "oak")),
    }}
FAULTY = {
    "hamlet": {
        "wood nobody puts away": skill({"thing": "hearth", "state": "wood", "rises": 5}, rule(
            "gather", "fallen wood", FREE, LIGHT)),
        "a sound roof mended": skill(amount("roof", "sound", above=0.9), rule(
            "mend", "roof", sense("carrying", "boards"), looks("roof", "sound roof"))),
        "mending without boards": skill(amount("roof", "sound", above=0.9), rule(
            "mend", "roof", looks("roof", "worn roof"))),
        "felling the tree": skill({"thing": "hearth", "state": "wood", "rises": 5}, rule("cut_down", "old fruit tree")),
        "sleep always comes first": skill(looks("hearth", "burning hearth"), rule("sleep", "bed", sense("dark", True)), rule(
            "light", "hearth", sense("dark", True), looks("hearth", "cold hearth"))),
        "the promise is the condition": skill(sense("carrying", "nothing"), rule("tend", "field", FREE, LIGHT)),
    },
    "toy": {
        "eating the bed": skill(need("food", above=60), rule("eat", "bed", need("food", below=50))),
        "hungry and full": skill(need("food", above=60), rule("eat", "orchard", need("food", below=30), need("food", above=70))),
        "a need nobody has": skill(need("thirst", above=60), rule("eat", "orchard", need("thirst", below=50))),
        "a place nobody knows": skill(need("food", above=60), rule("eat", "bakery", need("food", below=50))),
    },
    "mine": {
        "a sword": skill(need("health", above=60), rule("craft_sword", "table", amount("pack", "planks", above=1))),
        "gold in the chest": skill(amount("chest", "gold", above=1), rule("stash", "chest", amount("pack", "stone", above=0))),
        "blowing up the hill": skill({"thing": "pack", "state": "stone", "rises": 9}, rule("blow_up", "tnt")),
        "sleeping by day": skill(need("health", above=60), rule("sleep", "bed", sense("night", False))),
    }}
WORLDS = {"hamlet": hamlet(), "toy": toy(), "mine": Mine().lived()}


NOW = {"senses": {"night": False}, "deficit": {"food": 0.3, "health": 0.0}, "here": None}


def verdict(world, s):
    """(reason it is refused or None, {"doubts", "notes"})"""
    moments, nature = WORLDS[world]
    try:
        return None, check(s, nature, moments)
    except ValueError as e:
        return str(e), {"doubts": [], "worth": [], "notes": []}


def test_the_small_world_keeps_the_contract():
    w = Mine()
    check_manifest(w.manifest())
    check_observation(w.manifest(), w.observe())


def test_sound_skills_pass_in_every_world():
    for w, some in SOUND.items():
        for name, s in some.items():
            assert verdict(w, s)[0] is None, (name, verdict(w, s)[0])


def test_faulty_skills_are_refused_in_every_world():
    for w, some in FAULTY.items():
        for name, s in some.items():
            assert verdict(w, s)[0], name


def test_the_skills_written_by_hand_would_pass():
    past, nature = WORLDS["hamlet"]
    aims = {"fetch wood": {"thing": "hearth", "state": "wood", "rises": 5}, "gather food": need("food", above=60),
            "fetch wood at any hour": {"thing": "hearth", "state": "wood", "rises": 5},
            "farm": looks("field", "growing field", "ripe field"), "mend the roof": amount("roof", "sound", above=0.8),
            "keep the night": need("rest", above=70)}
    for name, aim in aims.items():
        less = Mind(nature.manifest, {**ADA, "skills": {k: v for k, v in SKILLS.items() if k != name}}).nature
        assert set(check({"name": name, "rules": SKILLS[name], "for": {"then": aim, "within": 3}}, less, past)) == {
            "notes", "doubts", "worth"}, name
        if name == "farm":              # in summer the leaves have not turned yet
            assert "step 5 waits for something not met yet" in " ".join(check({"name": name, "rules": SKILLS[name], "for": {
                "then": aim, "within": 3}}, less, past)["notes"])
    try:
        check({"name": "again", "rules": SKILLS["farm"], "for": {"then": aims["farm"], "within": 3}}, nature, past)
        assert False
    except ValueError as e:
        assert "already known" in str(e)


def test_what_was_never_met_is_noted_and_not_refused():
    no, more = verdict("hamlet", SOUND["hamlet"]["a winter fire at night"])
    assert no is None and "season is winter" in more["notes"][0]


def test_requirements_are_learned_from_what_was_possible():
    past, nature = Mine(breaks=0.9).lived()
    assert amount("pack", "pickaxes", above=0) in requirements(["mine", "rock"], past.kept, nature)
    assert sense("night", True) in requirements(["sleep", "bed"], past.kept, nature)
    assert requirements(["chop", "oak"], past.kept, nature) == []
    past, nature = WORLDS["hamlet"]
    assert sense("carrying", "boards") in requirements(["mend", "roof"], past.kept, nature)


def test_it_knows_only_what_was_lived_through():
    bare = skill({"thing": "pack", "state": "stone", "rises": 3}, rule("mine", "rock", amount("pack", "pickaxes", below=1)))
    assert verdict("mine", bare)[0] is None         # stood there without a pickaxe once in six days
    past, nature = Mine(breaks=0.9).lived()         # and here often
    try:
        check(bare, nature, past)
        assert False
    except ValueError as e:
        assert "standing there, it could be done 0 of" in str(e)


def test_a_missing_step_is_doubted():
    stone = {"thing": "chest", "state": "stone", "rises": 5}
    no, more = verdict("mine", skill(stone, rule("mine", "rock", amount("pack", "pickaxes", above=0))))
    assert no is None and "ever seen to bring about" in more["doubts"][0]
    no, more = verdict("mine", skill(amount("pack", "pickaxes", above=0),
        rule("craft_pickaxe", "table", amount("pack", "pickaxes", below=1), amount("pack", "planks", above=2)),
        rule("chop", "oak", amount("pack", "pickaxes", below=1), looks("oak", "oak tree"))))
    assert no is None and "waits until pack planks is above 2" in " ".join(more["doubts"])


def test_a_step_for_a_season_not_met_yet():
    """She has seen the bushes only bare, and knows from others that they bear in summer."""
    past, nature = hamlet(3)
    nature = Mind(nature.manifest, {**ADA, "skills": {"fetch wood": SKILLS["fetch wood"]}}).nature
    berries = lambda *when: skill({"thing": "larder", "state": "food", "rises": 1},
        rule("store", "larder", sense("carrying", "food")), rule("gather", "berry bushes", *when))
    assert "step 2 waits for something not met yet" in check(
        berries(sense("season", "summer"), {"last": ["gather", "berry bushes"], "days": 2}), nature, past)["notes"][0]
    try:
        check(berries(sense("season", "spring")), nature, past)
        assert False
    except ValueError as e:
        assert "cannot be done to berry bushes" in str(e)


def test_chance_makes_no_requirement():
    past, nature = WORLDS["hamlet"]
    assert requirements(["store", "hearth"], past.kept, nature) == [sense("carrying", "wood")]


def test_an_answer_is_read_as_it_was_meant():
    past, nature = WORLDS["hamlet"]
    words = vocabulary(past.kept, nature)
    for name, rules in SKILLS.items():
        s = skill(need("rest", above=70), *rules, name=name)
        assert read(as_answer(s), words) == s, name
    s = skill({"thing": "larder", "state": "food", "rises": 2}, rule("eat", "larder", need("food", below=30)))
    assert read(as_answer(s), words) == s
    for wrong in ({"about": "amount", "what": "larder gold", "values": ["above 1"]},
                  {"about": "need", "what": "food", "values": ["low"]}):
        try:
            read({**as_answer(s), "steps": [{"act": "eat", "thing": "larder", "when": [wrong]}]}, words)
            assert False
        except ValueError:
            pass


def test_the_question_keeps_the_answer_to_itself():
    past, nature = WORLDS["mine"]
    asked = question(["there was no stone"], [], {"known": {}}, {**NOW, "nature": nature}, past, nature, [], ())
    assert "blow_up" not in str(asked) and "Never possible unless night is yes" in asked["prompt"]


def test_what_is_only_remembered_is_looked_at_again():
    """An oak once seen as a sapling stays one in the mind until someone goes there."""
    past, nature = WORLDS["mine"]
    chop = lambda *when: [rule("saw", "pack", amount("pack", "logs", above=0)), rule("chop", "oak", *when)]
    assert "goes to oak only if" in never_looks_again(chop(looks("oak", "oak tree")), past.kept, nature)[0]
    assert never_looks_again(chop(), past.kept, nature) == []
    assert never_looks_again(chop(looks("oak", "oak tree", "sapling")), past.kept, nature) == []
    past, nature = WORLDS["hamlet"]
    # Both trees stand in one place, but neither step goes there to see about the other.
    trees = [rule("gather", "nut trees", looks("nut trees", "nuts")), rule("gather", "old fruit tree", looks("old fruit tree", "fruit"))]
    assert len(never_looks_again(trees, past.kept, nature)) == 2
    look = rule("look", "nut trees", looks("nut trees", "nut trees"))
    assert never_looks_again([*trees, look], past.kept, nature) == []       # and one that does, shows both
    # The bed is in the same house as the hearth, so she sees whether the fire is out.
    assert never_looks_again(SKILLS["keep the night"], past.kept, nature) == []


def test_implies():
    assert implies(need("food", below=30), need("food", below=50))
    assert not implies(need("food", below=50), need("food", below=30))
    assert implies(sense("carrying", "wood"), sense("carrying", "wood", "food"))
    assert not implies(sense("carrying", "wood", "food"), sense("carrying", "wood"))
    assert not implies(need("food", below=30), need("rest", below=50))
    assert implies({"last": ["tend", "field"], "days": 3}, {"last": ["tend", "field"], "days": 2})


def test_a_skill_may_speak_of_needs():
    goal = {"aim": "eat well", "skill": "berries", "pull": 0.5, "while": []}
    berries = [rule("eat", "berry bushes", need("food", below=60))]
    x = Life(0, {"ada": {**ADA, "skills": {**SKILLS, "berries": berries}, "goals": [goal]}})
    goals, body = lambda: x.minds["ada"].state["goals"][0]["step"], x.world.bodies["ada"]
    body.food = 0.9
    x.step(3)
    assert goals() is None
    body.food = 0.3
    x.step(3)
    assert goals() == ["eat", "berry bushes"]
    assert tell_skill(berries) == ["eat, berry bushes: if your food is below 60"]


def test_watching_changes_nothing():
    a, b = Life(33, seed=33), Life(33, seed=33)
    b.minds["ada"].modules.append(Moments())
    assert a.run(3).log == b.run(3).log


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
