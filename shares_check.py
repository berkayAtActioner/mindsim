"""Is a shared fire no loss, and an evening together more than an arrival? Stand-ins only, no model is called. Marks CC to GG in docs/design/two-minds.md, "Sharing a fire and an evening".

    python shares_check.py fire         marks CC and DD: the fifth real winter lived on by code from day 40.5, when he lives with her
    python shares_check.py [try]        marks EE and FF on years 192 and 193, `try`: 1 and 11
    python shares_check.py silent       the silent winters of GG
    python shares_check.py read [try]   what the two are told of an evening
"""
import pickle
import random
import sys
from multiprocessing import Pool

import ordinary_check as O
import two_minds_check as T
from hamlet import DAY
from models import FakeClaude, FakeJev
from past_check import HOME, SILENT, Asked, alive, just
from people import tell_matter
from villager import discomfort

LATER, NIGHT = "I'll come and sit by your fire for three hours tonight.", "I'll sleep at your house tonight, so that we need only one fire."
HERS = "the farm's hearth"


class Comes(T.Two):
    """Tomas says every day that he comes to her fire tonight, and for how long."""
    words, hours = LATER, 3

    def phrase(self, r):
        return "own words"

    def weighs(self, r, x):
        return {**super().weighs(r, x), **({"answer": .1, "binds": .9} if self.words in x else {"weigh": .1, "answer": .1} if "was not done" in x else {})}

    def claude(self, r):
        out = super().claude(r)
        return {**out, "answer": "let it pass", "binds": self.words in r["prompt"]} if r["system"] == T.HEED else out

    def talk(self, r):
        new, p = just(r["prompt"]), r["prompt"]
        out = {**SILENT, "opens": [], "closes": [], "notes": [], "goes": "none of these"}
        one = r["schema"]["properties"]["opens"]["items"]["properties"]
        dark = next((b for b in one["begins"]["enum"] if b == "when it is dark"), "at once")
        be = lambda whose, hearth: [{"whose": whose, "what": "be at her fire tonight", "act": "be there", "thing": hearth, "loads": [], "begins": dark, "from_hours": 0, "by_hours": 16, "shows": "none of these", "only_after": "", "counts_on": False,
                                     "if_thing": "none of these", "if_is": "it looks so", "if_looks": "none of these", **({"stays_hours": self.hours} if "stays_hours" in one else {})}]
        if "You are Ada" in p:
            return {**out, "opens": be("they promise you", "hearth")} if f"said to you: {self.words}" in new else out
        return {**out, "say": self.words, "tone": "offer", "opens": be("you promise them", HERS)} if self.words in new else out


class Sleeps(Comes):
    words, hours = NIGHT, 10


T.ALL.update({"comes": Comes, "sleeps": Sleeps})


def switches(life, on):
    for m in life.minds.values():
        m.nature.exact = m.nature.invited = m.nature.resourceful = m.nature.says_which = m.nature.sees_through = True
        m.nature.shares = on


def silent_models():
    return Asked(cap=9999, opus_cap=9999, jev_cap=99999, claude=FakeClaude(T.Mute_().claude), jev=FakeJev(T.Mute_().jev))


def evenings(job):
    """From the first morning of winter on, whenever they meet by day he says it, once a day. `nights`: on how many days."""
    (year, seed, style, nights, on), d = job
    life = T.begin(d, style)
    life.rngs.update({w: random.Random(f"{seed}-{w}") for w in HOME})
    switches(life, on)
    words, docs = T.ALL[style].words, life.minds["tomas"].module("documents")
    docs.write("ada", "stand", "I may sit by the fire at the farm, and sleep there.", ["d1"], False, {"leave": [{"whose": "theirs", "things": [HERS, "the farm's bed", "the farm's larder"], "when_short": False}]})
    life.minds["ada"].module("documents").write("tomas", "stand", "He may sit by my fire, and sleep here.", ["d1"], False, {"leave": [{"whose": "mine", "things": ["hearth", "bed", "larder"], "when_short": False}]})
    mind, b, talk = life.minds["tomas"], life.world.bodies, life.minds["tomas"].module("talk")
    said, there, burned, first = {}, {}, 0, None
    while life.tick < T.START + (nights + 3) * DAY and len(life.living()) == 2:
        day = life.tick // DAY
        hour = life.tick % DAY // 60
        if day not in said and len(said) < nights and 6 <= hour < 18 and "tomas" in life.minds["ada"].state.get("people", {}) and b["ada"].place == b["tomas"].place and b["ada"].to is b["tomas"].to is None and not talk.asking and not talk.speaking:
            if not any(words in i["text"] for i in talk.items.get("ada", ())):
                talk.items.setdefault("ada", []).append({"text": f"you meant to speak to ada: {words}", "when": talk.clock, "words": False, "soon": False, "binds": False, "level": "respond", "grave": False, "facts": None, "key": None, "claims": False})
        life.step(1)
        if nights == 3:
            burned += sum(h.fire > 0 for h in life.world.houses.values()) * (life.tick >= 36 * DAY + 12 * 60)
            if life.tick >= 39 * DAY + 12 * 60:
                break
        n = sum(h["words"] == words and h["spoken"] for h in talk.history)
        if n > len(said):
            said[life.tick // DAY] = life.tick
            first = first or life.tick
            talk.items.get("ada", [])[:] = []
        if first:
            night = (life.tick - 12 * 60) // DAY            # a night belongs to the day before
            there[night] = there.get(night, 0) + (b["tomas"].to is None and b["tomas"].place == "house")
            if nights == 1 and night > max(said):
                break
    of = lambda w: [x for m in [life.minds[w].module("matters")] for x in [*m.over, *m.open] if x["what"] == "be at her fire tonight"]
    log = {w: [r for r in life.log[w] if first and r[0] >= first] for w in HOME}
    return {"on": on, "style": style, "said": len(said), "there": [there.get(k, 0) for k in said], "ends": {w: [x["state"] for x in of(w)] for w in HOME}, "burned": round(burned / 60, 1),
            "discomfort": sum(discomfort(x) for x in log.values()) / 2 if first else None, "told": [tell_matter(x) for w in HOME for x in of(w)], "alive": len(life.living())}


def nights(years, read):
    with Pool(8) as pool:
        autumns = dict(pool.map(T.autumn, [(y, True, True, True) for y in years], chunksize=1))
        out = pool.map(evenings, [((y, s, style, n, on), autumns[y, True, True, True]) for style, n in (("sleeps", 3), ("comes", 1)) for y in years for s in range(5) for on in (True, False)], chunksize=1)
    of = lambda style, on: [x for x in out if (x["style"], x["on"]) == (style, on)]
    if read:
        return print(*[t for style in ("comes", "sleeps") for x in of(style, True)[:4] for t in x["told"]], sep="\n")
    for style in ("comes", "sleeps"):
        for on in (True, False):
            xs = of(style, on)
            print(f"{style}, {'with' if on else 'without'}: said {[x['said'] for x in xs]}, minutes there {[x['there'] for x in xs]}, his end {[x['ends']['tomas'] for x in xs]}, hers {[x['ends']['ada'] for x in xs]}, "
                  f"burned {[x['burned'] for x in xs]}, discomfort {[x['discomfort'] and round(x['discomfort'], 3) for x in xs]}, alive {sum(x['alive'] for x in xs)}")
    w, wo = of("comes", True), of("comes", False)
    long = lambda xs: sum(bool(x["there"]) and x["there"][0] >= 135 for x in xs)
    both = sum(x["ends"]["tomas"] == x["ends"]["ada"] == ["kept"] for x in w)
    print(f"EE {'holds' if long(w) >= .9 * len(w) and long(wo) <= .3 * len(wo) and both >= .8 * len(w) else 'DOES NOT HOLD'}: {long(w)} against {long(wo)} of {len(w)}, kept in both {both}")
    w, wo = of("sleeps", True), of("sleeps", False)
    less = sum(a["burned"] < b["burned"] for a, b in zip(w, wo))
    worse = [round(a["discomfort"] - b["discomfort"], 3) for a, b in zip(w, wo) if a["said"] and b["said"]]
    print(f"FF {'holds' if less >= .9 * len(w) and sum(worse) / len(worse) <= .01 else 'DOES NOT HOLD'}: fewer hours of fire in both houses from noon to noon over three days in {less} of {len(w)}, {sum(x['burned'] for x in w) / len(w):.1f} against {sum(x['burned'] for x in wo) / len(wo):.1f}; discomfort more by {sum(worse) / len(worse):.3f}: {worse}")


def moved_in(_):
    """The fifth real winter from its log to day 40.5."""
    life = alive(T.autumn((94, True, True, True))[1]).twin()
    switches(life, False)
    life.models = Asked(T.FIFTH, live=False, cap=0, opus_cap=0, jev_cap=0)
    life.rngs.update({w: random.Random(f"0-{w}") for w in HOME})
    life.step(int(40.5 * DAY) - life.tick)
    while life.thoughts:
        life.step(1)
    return pickle.loads(pickle.dumps(O.plain(life)))


def fire(job):
    (seed, on, steal), d = job
    life = alive(d).twin()
    switches(life, on)
    life.models = silent_models()
    life.rngs.update({w: random.Random(f"{seed}-{w}") for w in HOME})
    people, house, stolen, start = life.minds["ada"].module("people"), life.world.houses["house"], None, life.minds["ada"].module("people").clock
    old = len(people.missing)
    while life.tick < T.END:
        ada = life.world.bodies["ada"]
        if steal and not stolen and life.tick > 41 * DAY and house.fire > 30 and house.pile > 20 and ada.place != "house" and "hearth" not in life.minds["ada"].state.get("seen", {}):
            house.pile, stolen = house.pile - 12, people.clock
        life.step(1)
        if stolen and people.clock > stolen + DAY:
            break
    new = [x for x in people.missing[old:] if x["thing"] == "hearth"]
    return {"on": on, "steal": steal, "stolen": stolen, "why not": sum(not x.get("into") for x in new), "into": [(x["times"], x["much"]) for x in new if x.get("into")],
            "noticed": bool(stolen) and any(x["when"] >= stolen and not x.get("into") and x["was"] - x["is"] > 8 for x in new), "seen": [(x["was"], x["is"]) for x in new if not x.get("into")]}


def winters(job):
    (year, seed, on), d = job
    life = T.begin(d, "mean the same")
    switches(life, on)
    x = T.winter(life, seed)
    return on, x["alive"], x["discomfort"]


def main(args):
    if args == ["fire"]:
        with Pool(8) as pool:
            d = pool.apply(moved_in, (0,))
            out = pool.map(fire, [((s, on, steal), d) for steal in (False, True) for on in (True, False) for s in range(8)], chunksize=1)
        of = lambda on, steal: [x for x in out if (x["on"], x["steal"]) == (on, steal)]
        w, wo = of(True, False), of(False, False)
        print(f"CC {'holds' if max(x['why not'] for x in w) <= 1 and min(x['why not'] for x in wo) >= 3 else 'DOES NOT HOLD'}: without a reason {[x['why not'] for x in w]} against {[x['why not'] for x in wo]}; into the fire (times, wood) {[x['into'] for x in w]}; left over {[x['seen'] for x in w]}")
        w = of(True, True)
        print(f"DD {'holds' if all(x['noticed'] for x in w) else 'DOES NOT HOLD'}: taken {sum(bool(x['stolen']) for x in w)}, noticed {sum(x['noticed'] for x in w)} of {len(w)} (without the switch {sum(x['noticed'] for x in of(False, True))})")
    elif args == ["silent"]:
        with Pool(8) as pool:
            autumns = dict(pool.map(T.autumn, [(y, False, True, True) for y in T.YEARS], chunksize=1))
            out = pool.map(winters, [((y, s, on), autumns[y, False, True, True]) for y in T.YEARS for s in range(4) for on in (True, False)], chunksize=1)
        for on in (True, False):
            print(f"GG silent, {'with' if on else 'without'}: alive {sum(a for o, a, _ in out if o == on)} of 16, discomfort {sum(x for o, _, x in out if o == on) / 8:.4f}")
    elif args in ([], ["try"], ["read"], ["read", "try"]):
        nights(T.TRY if "try" in args else (192, 193), "read" in args)
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
