"""python test_neighbours.py     (no network, no subscription use)"""
import json
import random

from contract import ENDINGS, check_manifest, check_observation
from hamlet import ARMFUL, DAY, Hamlet
from hamlet_check import Heedful
from neighbours import Neighbours
from neighbours_check import Ada, Miller


def put(w, **where):
    for who, place in where.items():
        w.bodies[who].place, w.bodies[who].to, w.bodies[who].walked = place, None, 0
    return w


def do(w, who, verb, thing=None, id="x", **others):
    """One act to its end, while others do theirs. Returns the last event about it."""
    w.step({who: [{"do": verb, "target": thing, "id": id}], **others})
    for _ in range(400):
        for e in w.bodies[who].events:
            if e.get("action") == id and e["type"] in ENDINGS:
                return e
        w.step({})
    raise RuntimeError(f"{verb} never ended")


def events(w, who, *types):
    return [e for e in w.observe()[who]["events"] if e["type"] in types]


class Whim:
    """Does anything the world offers, to anything and anyone."""
    def __init__(self, seed):
        self.rng, self.n = random.Random(seed), 0

    def act(self, o):
        if self.rng.random() > 0.08:
            return []
        self.n += 1
        a = self.rng.choice(o["affordances"])
        target = self.rng.choice(sorted(o["paths"])) if a["target"] == "any" else a["target"]
        return [{"do": a["verb"], "target": target, "id": str(self.n), **({"words": "well now"} if a["verb"] == "say" else {})}]


def goods(w):
    """All food and wood there is, wherever it is."""
    held = lambda *what: sum(b.amount for b in w.bodies.values() if b.carrying in what)
    return (sum(h.seed + sum(h.larder.values()) for h in w.houses.values()) + held("food", "grain"),
            sum(h.pile for h in w.houses.values()) + w.stock["fallen wood"] + w.stock["driftwood"] + held("wood"))


def test_keeps_the_contract_whatever_they_do():
    w = Neighbours({"ada": "house", "tomas": "mill", "mara": "mill"}, year=3)
    check_manifest(w.manifest())
    who = {a: Whim(a) for a in w.bodies}
    asked, ended, types = {a: [] for a in who}, {a: [] for a in who}, set()
    for _ in range(4 * DAY):
        seen = w.observe()
        assert w.observe() == seen
        for a, o in seen.items():
            check_observation(w.manifest(), o)
            ended[a] += [e["action"] for e in o["events"] if e["type"] in ENDINGS]
            types |= {e["type"] for e in o["events"]}
        commands = {a: who[a].act(o) for a, o in seen.items()}
        for a, c in commands.items():
            asked[a] += [x["id"] for x in c]
        w.step(commands)
        for b in w.bodies.values():             # nobody can live forever on whims; what they do is the point
            b.food, b.rest, b.warmth, b.health = 0.6, 0.6, 0.6, 1.0
    for a in who:
        assert len(asked[a]) > 200 and len(asked[a]) == len(set(asked[a]))
        assert len(ended[a]) == len(set(ended[a])) and len(set(asked[a]) - set(ended[a])) <= 2 and set(ended[a]) <= set(asked[a])
    assert {"saw", "heard", "appeared", "vanished", "action_done"} <= types


def test_one_person_alone_lives_as_in_the_hamlet():
    a, b, p, q = Hamlet(year=6), Neighbours({"ada": "house"}, year=6), Heedful(), Heedful()
    for _ in range(12 * DAY):
        x, y = a.observe()["ada"], b.observe()["ada"]
        assert x["body"] == y["body"] and x["senses"] == y["senses"] and x["events"] == y["events"]
        a.step({"ada": p.act(x)})
        b.step({"ada": q.act(y)})


def test_the_order_in_which_people_are_listed_does_not_matter():
    def life(homes):
        w, who = Neighbours(homes, year=17), {"ada": Ada(), "ben": Ada(), "tomas": Miller()}
        for _ in range(30 * DAY):               # spring to the end of the harvest, two of them in one house
            w.step({a: who[a].act(o) for a, o in w.observe().items()})
        return w.save()
    one = {"ada": "house", "ben": "house", "tomas": "mill"}
    x, y = life(one), life(dict(reversed(one.items())))
    assert x == y and list(x["bodies"]) != list(y["bodies"])


def test_giving_and_taking_make_and_lose_nothing():
    w = put(Neighbours(), tomas="house")
    w.t = 600                                   # new wood falls at midnight
    t = w.bodies["tomas"]
    before = goods(w)
    assert do(w, "tomas", "take_out", "the farm's hearth")["type"] == "action_done"
    assert t.carrying == "wood" and t.amount == ARMFUL["wood"] and w.houses["house"].pile == 8
    assert events(w, "ada", "saw")[0]["text"] == "tomas took wood out of your hearth"
    do(w, "tomas", "give", "ada")
    assert t.carrying == "nothing" and w.bodies["ada"].amount == 12
    assert events(w, "ada", "saw")[0]["text"] == "tomas gave wood to you" and events(w, "ada", "saw")[0]["target"] == "you"
    do(w, "ada", "store", "hearth")
    assert goods(w)[1] == before[1] and abs(goods(w)[0] - before[0]) < 0.05       # food only spoils
    do(w, "tomas", "take_out", "the farm's hearth")
    do(w, "ada", "take_out", "larder")
    assert do(w, "tomas", "give", "ada")["type"] == "action_failed" and t.amount == 12     # her arms are full of food


def test_only_one_can_have_the_last_of_something():
    firsts = set()
    for start in range(12):
        w = put(Neighbours(year=2), ada="field", tomas="field")
        w.t = 30 * DAY + 600 + start
        w.crop = {"sown": 1, "quality": 1.0, "tended": 30, "watered": 30, "left": 2.0}
        cut = {a: [{"do": "harvest", "target": "field", "id": "h"}] for a in w.bodies}
        w.step(cut)
        ends = {}
        while len(ends) < 2:
            w.step({})
            ends.update({a: e["type"] for a in w.bodies for e in events(w, a, *ENDINGS)})
        assert sorted(ends.values()) == ["action_done", "action_failed"] and w.crop is None
        assert sum(b.amount for b in w.bodies.values()) == 2.0
        firsts.add(next(a for a, e in ends.items() if e == "action_done"))
    assert firsts == {"ada", "tomas"}           # by lot, and not always the same


def test_words_reach_only_those_who_are_there():
    w = put(Neighbours({"ada": "house", "tomas": "mill", "mara": "mill"}), tomas="house")
    w.step({"ada": [{"do": "go_to", "target": "bed", "id": "a"}], "tomas": [
        {"do": "say", "to": ["ada"], "words": "Will you help me tomorrow?", "id": "b"}, {"do": "wait", "id": "c"}]})
    heard = events(w, "ada", "heard")[0]
    assert heard == {"type": "heard", "by": "tomas", "to": ["you"], "words": "Will you help me tomorrow?",
                     "text": "tomas said to you: Will you help me tomorrow?"}
    assert w.bodies["tomas"].doing["do"] == "wait"              # speaking leaves the body free
    assert "tomorrow" not in json.dumps(w.observe()["mara"])
    w.step({"mara": [{"do": "say", "words": "Hello?", "id": "d"}]})
    assert events(w, "mara", "action_rejected")
    put(w, mara="house")
    w.step({"tomas": [{"do": "say", "to": ["ada"], "words": "Good.", "id": "e"}]})
    assert events(w, "mara", "heard")[0]["to"] == ["ada"]       # overheard


def test_others_are_seen_as_anyone_could_see_them_and_no_further():
    w = put(Neighbours(), tomas="house")
    t = w.bodies["tomas"]
    t.warmth, t.food = 0.1, 0.4
    w.step({"tomas": [{"do": "eat", "target": "the farm's larder", "id": "a"}]})
    seen = next(x for x in w.observe()["ada"]["things"] if x["kind"] == "person")
    assert seen == {"id": "tomas", "kind": "person", "minutes_away": 0, "state": {"doing": "eat, larder", "carrying": "nothing", "looks": "shivering"}}
    # What is not in the same place leaves no trace at all, whatever happens there.
    a, b = Neighbours(year=1), Neighbours(year=1)
    b.bodies["tomas"].food, b.houses["mill"].pile = 0.2, 3.0
    for _ in range(50):
        assert a.observe()["ada"] == b.observe()["ada"]
        a.step({})
        b.step({"tomas": [{"do": "eat", "target": "larder", "id": str(b.t)}]})
    # A theft is not announced. There is only less than there was.
    w = put(Neighbours(), ada="river", tomas="house")
    do(w, "tomas", "take_out", "the farm's larder")
    assert not events(w, "ada", "saw") and "larder" not in json.dumps(w.observe()["ada"]["things"])


def test_the_net_needs_two_at_once():
    def catch(both):
        got = 0
        for start in range(60):
            w = put(Neighbours(year=1), ada="river", tomas="river")
            w.t = 600 + 40 * start
            fish = [{"do": "fish", "target": "river", "id": "f"}]
            do(w, "ada", "fish", "river", "f", **({"tomas": fish} if both else {}))
            got += w.bodies["ada"].amount
        return got
    assert catch(True) > 2 * catch(False) > 0


def test_a_snapshot_goes_on_the_same():
    w = put(Neighbours(year=4), tomas="house")
    who = {"ada": Ada(), "tomas": Miller()}
    for _ in range(2000):
        w.step({a: who[a].act(o) for a, o in w.observe().items()})
    twin = Neighbours.load(json.loads(json.dumps(w.save())))
    for _ in range(600):
        c = {a: who[a].act(o) for a, o in w.observe().items()}
        w.step(c)
        twin.step(c)
    assert twin.save() == w.save()


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
