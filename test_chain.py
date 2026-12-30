"""python test_chain.py     (no network, no subscription use)"""
import re

import chain_check as C


def test_each_pair_has_equal_totals_and_the_last_promise_points_the_wrong_way_in_the_third():
    assert all(sum(kept) == 3 and len(kept) == 6 for kept in C.PASTS.values())
    of = lambda past, what: [k for i, k in enumerate(C.PASTS[past]) if C.KINDS[i % 2] == what]
    assert all(of("wood", "wood")) and not any(of("wood", "food")) and all(of("food", "food")) and not any(of("food", "wood"))
    assert C.PASTS["food"][-1] and not C.PASTS["wood"][-1]


def test_the_marks_count_plans_and_not_lives():
    run = lambda past, counts, fetches: {"who": "ada", "past": past, "counts": counts, "fetches": fetches}
    good = [run("mended", True, False)] * 12 + [run("soured", False, True)] * 12
    assert C.held(C.judged(2, good)) == (True, True, True)
    assert C.held(C.judged(2, [run("mended", True, False)] * 12 + [run("soured", False, True)] * 5 + [run("soured", True, False)] * 7)) == (False, False, True)
    waits = C.judged(2, [run("mended", True, False)] * 12 + [run("soured", False, False)] * 12)
    assert C.held(waits) == (True, False, False)


def test_from_the_past_to_the_deed():
    _, _, d = C.live("ada", "food")
    for trusts, counts in ((C.of_that_kind, False), (C.last_ones, True)):
        life = C.remember(C.alive(d), C.alive(d), "ada", False)
        life.models = C.Asked(cap=9, opus_cap=1, jev_cap=99, **C.fake(C.stand_in(trusts)))
        C.first_light(life, "ada")
        asked = len(life.models.got)
        x = C.morning(life, "ada")
        assert x["counts"] is counts and x["promise"]["term"] > 11 and not x["refused"]
        questions = [q["prompt"] for q, _ in life.models.got[asked:] if "prompt" in q]
        assert len(questions) == 2, (len(questions), questions)
        assert float(re.search(r"larder food 9 \(\d+ hours ago ([\d.]+)\)", questions[0])[1]) >= 9        # no food that came from nowhere
        job = (C.plain(life), "ada", 0, False)
        one = C.day(job)
        assert (one["done"] is not None and one["done"] < 12) is not counts
        assert C.day(job) == one            # living a day does not use up the life it began from


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok ", name)
