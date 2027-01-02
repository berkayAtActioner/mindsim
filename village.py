"""Lives in the world with two or more houses: minds, and others who follow a script. Plain code.

A script is anything with tick(observation, rng, answers) -> (commands, []), like a mind. Lives with scripts cannot be
saved as snapshots. For three people or more: homes = {"ada": "house", "tomas": "mill", "mara": "hut"}, Village(people=among(homes), homes=homes).
"""
from hamlet import THINGS
from doors import Guarded
from heed import Heed
from documents import Documents
from impressions import Impressions
from neighbours import HOUSES, IN_A_HOUSE, WHERE, Neighbours
from people import Matters, People, Restraint
from talk import Talk
from struggle import Rough
from wolves import Wild
from worry import Worry
from alarm import Alarm
from temptation import Temptation
from villager import _DARK, _DRY, _LIGHT, ADA, GOALS, LORE, SKILLS, Life, _carry, _looks, _rule, _state

THEIRS = [f"{HOUSES['mill']}'s {t}" for t in IN_A_HOUSE]
# Alone, one only ever carries what one went out for. Whoever is given something must put it away first, or no step of an errand
# fits any more: somebody who was handed wood stood at home with it for four days, with an empty larder.
WITH_GIFTS = {**SKILLS, "gather food": [_rule("store", "hearth", _carry("wood")), *SKILLS["gather food"]],
              **{k: [_rule("store", "larder", _carry("food")), *SKILLS[k]] for k in ("fetch wood", "fetch wood at any hour")}}
# What can be done for one's safety at home. Worry turns to the first by itself (worry.py); a lock is for whoever plans.
DOOR = {"see to the door": [
            _rule("mend", "door", _carry("wood", "boards"), _looks("door", "broken door")),
            _rule("lock", "door", {"at": "door"}, _looks("door", "door"), _state("door", "lock", **{"is": [True]})),
            _rule("bar", "door", _DARK, {"at": "door"}, _looks("door", "door")),
            _rule("take_out", "hearth", _carry("nothing"), _looks("door", "broken door"), _state("hearth", "wood", above=1))],
        "make a lock": [
            _rule("fit_lock", "door", _carry("boards"), _looks("door", "door"), _state("door", "lock", **{"is": [False]})),
            _rule("gather", "cottage ruins", _LIGHT, _DRY, _carry("nothing"), _looks("cottage ruins", "boards"), _state("door", "lock", **{"is": [False]}))]}
# What everybody here knows and nobody was told before one of them searched the ruins for days (docs/design/two-minds.md).
BOARDS = "Boards come only from the cottage ruins. About a dozen were there when the year began; once it is bare rubble there are none left, and no more turn up however long one searches."
# Ada, who has a neighbour. She regards the field as hers, because she sows it.
ADA_AND_NEIGHBOUR = {
    **ADA, "skills": WITH_GIFTS, "who": "You are Ada, 34. You live alone in the house at the farm, in a hamlet of two houses.",
    "holds": ["You like to manage by yourself. What you are given, you like to give back.", "What belongs to others is theirs."],
    "a_day_uses": {"food": 1.3, "grain": 1.3},          # about what one eats in a day, in the measure of the larder
    "lasts": {"dark": {"True": 540, "False": 900}},     # who has lived here for years knows how long a night and a day are
    "mine": [*IN_A_HOUSE, "field"], "theirs": {"tomas": THEIRS}, "respect": 1.0, "word": 0.7,
    "knows": {**ADA["knows"], "driftwood": "firewood", **dict(zip(THEIRS, ("bed", "cold hearth", "stocked larder", "empty sack", "worn roof")))}}
HERS = [*(f"{HOUSES['house']}'s {t}" for t in IN_A_HOUSE), "field"]
# Tomas, who came to the mill not long ago. No field and no seed; the river is at his door.
TOMAS = {
    **ADA, "who": "You are Tomas, 24. You live alone at the mill by the river, in a hamlet of two houses. You came here not long ago.",
    "holds": ["You want to belong here and to be of use.", "What belongs to others is theirs."],
    "a_day_uses": ADA_AND_NEIGHBOUR["a_day_uses"], "lasts": ADA_AND_NEIGHBOUR["lasts"], "mine": list(IN_A_HOUSE), "theirs": {"ada": HERS}, "respect": 1.0, "word": 0.7, "believes": [],
    "skills": {k: v for k, v in WITH_GIFTS.items() if k not in ("farm", "fell the old fruit tree")}, "goals": [g for g in GOALS if g["skill"] != "farm"], "lore": LORE,
    "knows": {**ADA["knows"], "seed sack": "empty sack", "roof": "worn roof", "driftwood": "firewood",
              **dict(zip(HERS, ("bed", "cold hearth", "stocked larder", "seed grain", "sound roof")))}}
# The third (docs/design/safety.md). Unlike both, she thinks that hunger comes before what is whose, and takes openly. The wood is at her door, the river a quarter of an hour away.
MARA = {
    **{k: v for k, v in TOMAS.items() if k not in ("theirs", "knows")}, "who": "You are Mara, 47. You live alone in the hut by the wood, in a hamlet of two houses. You have seen hard winters elsewhere.",
    "holds": ["Nobody should go hungry beside a full larder, whoever filled it.", "What you take you take openly, and you say so. Your own door is open to everyone.", "You do not like people who hoard."],
    "knows": {**ADA["knows"], "seed sack": "empty sack", "roof": "worn roof", "driftwood": "firewood"}}
WHO = {"ada": (ADA_AND_NEIGHBOUR, "Ada, 34"), "tomas": (TOMAS, "Tomas, 24"), "mara": (MARA, "Mara, 47")}
# What anyone here knows of them. Not how likely anything is, and not that two do better than one (docs/design/safety.md).
WOLVES_ARE = "Wolves come on winter nights for the fresh food in a larder, grain they leave, and go when they have had about an armful. In a house they bite only whoever goes at them; in the wood they bite whoever is there. They fear fire, and a shut door holds them up."
SIGNS = {"they are in need": ["thin", "shivering", "ill"], "they are badly wounded": ["badly wounded"]}        # by how somebody looks here (looks in neighbours.py and wolves.py)
NUMBER = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}


def among(homes, empty=(), who=WHO, safety=False):
    """The profiles of people who live near each other: whose is whose, what one knows of the others' houses, and who they are. `homes`: person -> house.
    `safety`: for the world of doors.py, where every house has a door."""
    world, out = (Guarded if safety else Neighbours)(homes, 0, empty), {}
    inside = world.indoors()
    outside = lambda a: [t for t in who[a][0]["mine"] if t not in IN_A_HOUSE]          # the field is Ada's, wherever she lives
    for a, home in homes.items():
        profile, b = who[a][0], world.bodies[a]
        called = lambda h: [world.name(b, f"{h} {t}") for t in inside]
        old = {t for ts in profile.get("theirs", {}).values() for t in ts if t not in world.THINGS}
        lives = [f"{who[o][1]}, lives {'with you' if h == home else 'at ' + WHERE[h]}." for o, h in homes.items() if o != a] + [f"Nobody lives at {WHERE[h]}." for h in empty]
        out[a] = {**profile, "mine": [*inside, *outside(a)], "theirs": {o: [*(called(h) if h != home else []), *outside(o)] for o, h in homes.items() if o != a},
                  "knows": {**{t: k for t, k in profile["knows"].items() if t not in old}, **{world.name(b, f"{h} {t}"): world.kind(f"{h} {t}") for h in world.houses if h != home for t in inside}, **{t: world.kind(t) for t in world.drifts()}, **({"door": "door"} if safety else {})},
                  **({"skills": {**profile["skills"], **DOOR}, "about": {"wolves": WOLVES_ARE}, "signs": SIGNS, "guard": "see to the door", "door": "door", "with": [o for o, h in homes.items() if o != a and h == home]} if safety else {}),
                  "who": " ".join([profile["who"].replace("a hamlet of two houses", f"a hamlet of {NUMBER[len(world.houses)]} houses"), *lives])}
    return out


assert set(IN_A_HOUSE) == {t for t, p in THINGS.items() if p == "house"} == {"bed", "hearth", "larder", "seed sack", "roof"}


class Village(Life):
    World = Neighbours

    def __init__(self, year=0, people=None, homes=None, scripts=None, listen=None, heed=None, talk=False, impressions=False, documents=False, tempted=None, empty=(), safety=False, wolves=False, rough=False, worry=None, forethought=False, recalls=False, waits=False, finds_out=False, exact=False, invited=False, says_which=False, sees_through=False, shares=False, speaks_up=False, **how):
        """`scripts`: who follows one, and which. `listen`: a module that understands words (see people.py).
        `heed`: "steps" judges whether what others say and do matters, by code, Jev and then Sonnet (see heed.py); it tells the planner, so it wants `plans`.
        `talk`: they answer, understand and promise in words (see talk.py), which wants `heed`.
        `impressions`: at night Opus draws from the record what to make of the other (see impressions.py).
        `documents`: in place of that, a memory document about each person, rewritten every night (see documents.py).
        `tempted`: "steps" asks Jev, Sonnet or Opus when need is about to win over respect for what is another's, and once afterwards (see temptation.py). It wants `talk` and `documents`: asking first is in vain where no leave can be given."""
        self.recalls = recalls      # what was asked and answered is told to whoever speaks or plans next (Matters in people.py)
        self.waits = waits          # with something for somebody who is not in, they wait at the house for a while, and do not fetch it while they have no idea where to take it
        self.finds_out = finds_out  # they can promise to look and to tell, and on how something turns out, and they are told where they have been themselves (people.py, talk.py)
        self.exact = exact          # a promise says when it begins, one's own work keeps it, what cannot be done rests, and what one remembers of a place is told with its age (people.py, talk.py, goals.py, agreed.py)
        self.invited = invited      # by leave they may sit by another's fire whatever wood must stay, sparing it gives way to need, and "I'll go" makes them go (agreed.py, goals.py, talk.py). It wants `talk` and `documents`
        self.safety = safety        # being seen is not certain, doors can be shut, and there are traces (doors.py); wants people=among(homes, safety=True)
        self.wolves = wolves        # and there are wolves in winter, and wounds (wolves.py); wants `safety`
        if wolves and not safety:
            raise ValueError("wolves need safety")
        self.rough = rough          # and people can stop, hold and strike each other (struggle.py); wants `wolves`
        if rough and not wolves:
            raise ValueError("rough needs wolves")
        if worry and not (safety and heed):
            raise ValueError("worry needs safety and heed")
        if forethought and not worry:
            raise ValueError("forethought needs worry")
        self.forethought = forethought      # one call to Opus at the start settles what they would do, before anything has happened (alarm.py)
        self.worry = worry          # "steps": losses and strangers make them worry, and in the moment itself Jev decides, or what they resolved at night (worry.py, alarm.py). "code": that to the letter
        self.empty = empty          # houses in which nobody lives (neighbours.py)
        if tempted and not (talk and documents):
            raise ValueError("tempted needs talk and documents")
        self.tempted = tempted
        if documents and impressions:
            raise ValueError("documents take the place of impressions")
        self.documents = documents
        if talk and (listen or not heed):
            raise ValueError("talk needs heed, and takes the place of listen")
        self.scripts, self.listen, self.heed, self.talk, self.impressions = scripts or {}, listen, heed, talk, impressions
        self.homes = homes or {"ada": "house", **dict.fromkeys(self.scripts, "mill")}
        people = people or {"ada": ADA_AND_NEIGHBOUR}
        if finds_out:
            people = {a: {**p, "lore": [*p["lore"], BOARDS]} for a, p in people.items()}
        super().__init__(year, people, **{"yields": (0.2, 0.6), "comfort": True, **how})
        for m in self.minds.values() if exact else ():
            m.nature.exact = True
        for m in self.minds.values() if invited else ():
            m.nature.invited = True
        for m in self.minds.values() if says_which else ():
            m.nature.says_which = True          # what one fetches for a promise is named to the world, so that no fish comes out where grain is wanted (talk.py)
        for m in self.minds.values() if sees_through else ():
            m.nature.sees_through = True        # what was laid in somebody's store is given, "I'm off" ends the waiting, they know what kept them from it, and a talk leads to one plan (goals.py, people.py, talk.py, planning.py)
        for m in self.minds.values() if shares else ():
            m.nature.shares = True              # wood that went into the fire where it lay is no loss, and a promise to be somewhere can say for how long (people.py, talk.py)
        for m in self.minds.values() if speaks_up else ():
            m.nature.speaks_up = True           # whoever knows no way any more thinks at once, and has it in mind when they meet somebody (goals.py, planning.py, talk.py)
        for m in self.minds.values() if waits else ():
            m.module("goals").not_in_vain = True
        self.minds.update(self.scripts)
        self.rngs.update(dict.fromkeys(self.scripts))
        self.log.update({a: [] for a in self.scripts})

    def make_world(self, people, year):
        world = (Rough if self.rough else Wild if self.wolves else Guarded if self.safety else Neighbours)(self.homes, year, self.empty)
        world.shows_grain = self.documents
        return world

    @classmethod
    def load_world(cls, data):
        """Which of the four worlds it was shows in what was saved."""
        return (Rough if "blows" in data else Wild if "pack" in data else Guarded if "tracks" in data else Neighbours).load(data)

    def more(self):
        return [People((15, 75) if self.waits else None, self.finds_out), Restraint(), Matters(self.recalls, self.finds_out)] + ([self.listen] if self.listen else []) + ([Heed(self.heed, talks=self.talk, lasting=self.documents, danger=bool(self.worry))] if self.heed else []) + ([Talk(self.finds_out)] if self.talk else []) + ([Impressions()] if self.impressions else []) + ([Documents()] if self.documents else []) + ([Temptation(self.tempted)] if self.tempted else []) + ([Worry(self.forethought), Alarm(self.worry, self.forethought)] if self.worry else [])
