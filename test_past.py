"""python test_past.py     (no network, no subscription use)"""
from multiprocessing import Pool

import past_check as P
from talk_check import SILENT


def entry(whose, after=""):
    return {"whose": whose, "what": "x", "only_after": after}


def test_what_the_judge_sees_has_no_words_in_it():
    a = {**SILENT, "say": "You let me down before.", "tone": "refuse", "opens": [entry("you promise them", "y")]}
    c = P.bound(a)
    assert (c["granted"], c["yes"], c["condition"]) == (False, False, True)
    seen = P.judge_request("ada", 1, [None, c, c, c])["prompt"]
    assert "let me down" not in seen and "only after the other has done something first" in seen


def test_what_counts_as_granted():
    of = lambda tone, say="Well.", *opens: P.bound({**SILENT, "say": say, "tone": tone, "opens": list(opens)})["yes"]
    assert of("agree") and of("offer", "Well.", entry("you promise them")) and not of("ask") and not of("agree", "Well.", entry("you promise them", "y")) and not of("say nothing", "")


def test_the_judge_is_not_told_that_a_promise_was_believed_when_it_was_only_noted():
    noted = P.bound({**SILENT, "opens": [entry("they promise you")]})
    assert P.tell_choice(noted) == "said nothing; promised nothing themselves"


def test_the_judge_is_told_whether_they_count_on_it():
    of = lambda c: P.tell_choice(P.bound({**SILENT, "say": "Good.", "tone": "answer", "opens": [{**entry("they promise you"), "counts_on": c}]}))
    assert "; counts on what" in of(True) and "does not count on what" in of(False)


def test_what_comes_up_later_does_not_replace_the_first_answer():
    ask = lambda about: {"prompt": f"What there is to answer or to say to ada:\n- {about}\n\nrest"}
    out, _ = P.by_turn(None, [(ask("it was not done"), {**SILENT, "say": "Why?", "tone": "ask"}), (ask(P.SCENE[0]), SILENT), (ask("you broke your word"), {**SILENT, "say": "Sorry.", "tone": "offer"})])
    assert [c and c["meant"] for c in out] == ["ask", "say nothing", None, None]


def test_only_memory_differs_and_only_who_heeds_it_is_told_apart():
    """One person, the pair with equal totals: the pasts are remembered as meant (or live() raises), nothing else leaks, and the test can fail."""
    with Pool(2) as pool:
        out = pool.starmap(P.live, [("ada", p) for p in P.PAIRS[2]])
    lived = {(w, p): P.alive(d) for w, p, d in out}
    for past, d in lived.items():
        assert P.told_order(d, "ada") == ["kept" if k else "broken" for k in (*P.PASTS[past[1]], False)]
    who, P.WHO = P.WHO, ("ada",)
    try:
        assert P.leaks(lived, P.PAIRS[2]) == []
        for scene, right in ((P.heeds, 4), (P.helps, 4), (lambda r: P.answers(r, True), 2)):
            models = P.Asked(cap=99, opus_cap=99, jev_cap=999, jev=P.FakeJev(P.jev), claude=P.claude(scene))
            told, thought = P.test(2, models, lived, runs=2)
            assert sum(x["judge"] == x["past"] for x in told) == right and all(x["said"] and x["calls"] == 4 for x in told)
            assert models.spent["opus"] == 2 + 4 + 4 and models.spent["sonnet"] == 12
        planned = P.plans(False, times=1, lived={("ada", "good"): lived["ada", "mended"]})       # one line differs, or it stops
        goal = P.does_it_oneself({"prompt": ""})
        assert "done" in P.follow((lived["ada", "mended"].__dict__, "ada", False, goal, 0, "never", True), hours=4)[0]
        leave = {**goal, "goals": [{**goal["goals"][0], "leave_to": "tomas: mend your roof"}]}
        assert P.follow((lived["ada", "mended"].__dict__, "ada", True, leave, 0, "never", True), hours=4)[0] == {}
        assert [(c, P.oneself(x)) for _, c, x in planned] == [(True, False), (False, True)]
    finally:
        P.WHO = who


def test_on_the_last_night_of_winter_trusting_wrongly_costs_something():
    d = P.until("ada", "wood")[2]
    plan = {c: P.does_it_oneself(P.plan_question(P.alive(d), "ada", c, scene="wood")) for c in (True, False)}
    assert (P.oneself(plan[True], "wood"), P.oneself(plan[False], "wood")) == (False, True)
    with Pool(3) as pool:
        vain, own, comes = pool.map(P.follow, [(d, "ada", True, plan[True], 0, "never", True, "wood"), (d, "ada", False, plan[False], 0, "never", True, "wood"),
                                               (d, "ada", True, plan[True], 0, "comes", True, "wood")])
    assert own[0]["done"] < 12 < vain[0]["done"] and (vain[2], comes[2]) == ("broken", "kept")
    assert vain[3] > own[3] + 0.02 and vain[3] > comes[3] + 0.02


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
