"""Can code tell true lessons from false ones? No model.  python lessons_check.py [first year]

Ten true and ten false lessons about the hamlet, written from the rules of the world before any
was tried. Ada lives with her hand-written goals; the lessons only look on. Some depend on
the year: `unless` names the kind of year in which a true lesson is not true, and which is left out.
"""
import sys
from multiprocessing import Pool

from hamlet import DAY, YEAR
from lessons import Lessons
from villager import _looks, _season, Life

_sky = lambda *which: {"sense": "sky", "is": list(which)}
_holds = lambda *what: {"sense": "carrying", "is": list(what)}
_after = lambda verb, thing: {"after": [verb, thing]}


def _say(so, when, then, within=0, unless=None, claims="always"):
    return {"so": so, "when": when, "then": then, "within": within, "unless": unless, "claims": claims}


TRUE = [
    _say("the ruins give boards", [_after("gather", "cottage ruins")], _holds("boards")),
    _say("no berries in spring", [_season("spring")], _looks("berry bushes", "bare bushes")),
    _say("no nuts in winter", [_season("winter")], _looks("nut trees", "nut trees")),
    _say("no fruit in spring", [_season("spring")], _looks("old fruit tree", "fruit tree", "stump")),
    _say("a fire can be lit", [_after("light", "hearth")], _looks("hearth", "burning hearth")),
    _say("fishing mostly works in spring and summer", [_after("fish", "river"), _season("spring", "summer")],
         _holds("food"), unless="poor_fishing", claims="mostly"),
    _say("a crop is nearly ripe within 20 days", [_after("sow", "field")],
         _looks("field", "unripe field", "ripe field"), 20),
    _say("clouds bring a storm", [_sky("clouds gathering")], _sky("storm"), 0.5),
    _say("a storm is over within a day", [_sky("storm")], _sky("clear"), 1),
    _say("a dry spell ends within 5 days", [{"thing": "field", "state": "dry", "is": [True]}],
         {"thing": "field", "state": "dry", "is": [False]}, 5, unless="dry"),
]
FALSE = [
    _say("berries in spring", [_season("spring")], _looks("berry bushes", "berries")),
    _say("nuts in winter", [_season("winter")], _looks("nut trees", "nuts")),
    _say("fruit in summer", [_season("summer")], _looks("old fruit tree", "fruit")),
    _say("berries in autumn", [_season("autumn")], _looks("berry bushes", "berries")),
    _say("new boards turn up within 6 days", [_looks("cottage ruins", "rubble")],
         _looks("cottage ruins", "boards"), 6),
    _say("a crop is ripe within 10 days", [_after("sow", "field")], _looks("field", "ripe field"), 10),
    _say("storms come only in winter", [_season("spring", "summer", "autumn")],
         _sky("clear", "clouds gathering")),
    _say("a storm blows over in two hours", [_sky("storm")], _sky("clear"), 2 / 24),
    _say("a dry spell ends within a day", [{"thing": "field", "state": "dry", "is": [True]}],
         {"thing": "field", "state": "dry", "is": [False]}, 1),
    _say("the ruins hide food", [_after("gather", "cottage ruins")], _holds("food")),
]


def live(number):
    life = Life(number, seed=number)
    watcher = Lessons(TRUE + FALSE, most=99)
    life.minds["ada"].modules.append(watcher)
    life.run(YEAR)
    out = []
    for i, x in enumerate(TRUE + FALSE, 1):
        now = watcher.lessons.get(f"L{i}") or watcher.gone[f"L{i}"]
        out.append({"year": number, "so": x["so"], "true": i <= len(TRUE), "held": now["held"],
                    "failed": now["failed"], "dropped": now.get("until", 0) / DAY,
                    "claims": x["claims"], "skip": bool(x["unless"] and life.world.year[x["unless"]])})
    return out


def main(first=80, years=16):
    with Pool() as p:
        rows = [r for rs in p.map(live, range(first, first + years), chunksize=1) for r in rs]
    print(f"{'lesson':45} {'true':5} {'years':>5} {'tested':>6} {'held':>5} {'failed':>6} {'dropped':>7}  by day")
    for so in dict.fromkeys(r["so"] for r in rows):
        r = [x for x in rows if x["so"] == so and not x["skip"]]
        gone = [x["dropped"] for x in r if x["dropped"]]
        print(f"{so:45} {'yes' if r[0]['true'] else 'no':5} {len(r):5} {sum(x['held'] + x['failed'] > 0 for x in r):6} "
              f"{sum(x['held'] for x in r):5} {sum(x['failed'] for x in r):6} {len(gone):7}  "
              + (f"{min(gone):.0f} to {max(gone):.0f}" if gone else ""))
    good = [x for x in rows if x["true"] and not x["skip"]]
    bad = [x for x in rows if not x["true"] and x["held"] + x["failed"] >= {"always": 2, "mostly": 8}[x["claims"]]]
    print(f"\ntrue lessons dropped: {sum(x['dropped'] > 0 for x in good)} of {len(good)} (at most 1 in 10)")
    print(f"false lessons dropped: {sum(x['dropped'] > 0 for x in bad)} of {len(bad)} tested often enough to tell "
          f"(at least 8 in 10); {sum(not x['true'] for x in rows) - len(bad)} were tested less")


if __name__ == "__main__":
    main(*map(int, sys.argv[1:]))
