"""Lives in several situations, on the gut alone, so that no module is judged by one case.

python situations.py [SEEDS]      with and without beliefs; about a minute for 20 seeds
"""
import sys
from collections import Counter
from multiprocessing import Pool

from sim import Sim
from toy import PROVIDER, TEMPERAMENT
from world import DAY, Place, World, default_places, places_with_larder

START = 8       # days of ordinary life first


def ordinary(sim, day):
    pass


def famine(sim, day):
    """The orchard goes empty for good."""
    if day >= START:
        sim.world.place("orchard").food = 0.0


def on_and_off(sim, day):
    """The orchard is empty for half a day, every other day."""
    sim.world.place("orchard").food = 0.0 if day >= START and day % 2 == 0 else 0.012


def moved(sim, day):
    """A grove that never bore fruit starts to, and four days later the orchard stops."""
    if day >= START - 4:
        sim.world.place("grove").food = 0.012
    famine(sim, day)


SITUATIONS = {f.__name__: f for f in (ordinary, famine, on_and_off, moved)}


def life(job):
    situation, profile, beliefs, seed, days = job
    places = places_with_larder() if profile == "provider" else default_places()
    if situation == "moved":
        places.append(Place("grove", "food", (8, 14)))
    s = Sim(seed, world=World(places=places), brake=True, beliefs=beliefs,
            temperament=PROVIDER if profile == "provider" else TEMPERAMENT)
    for half in range(2 * days):
        SITUATIONS[situation](s, half / 2)
        s.run(.5)
    log = s.log["ada"]
    late = log[START * DAY:]
    return {"job": job, "days": len(log) / DAY,
            "discomfort": sum(r[5] for r in late) / len(late) if late else None,
            "wasted": sum(r[6] in ("eat", "gather") and r[7] == "orchard" for r in late)
            / max(1, len(late)) * DAY,
            "ate": Counter(r[7] for r in late if r[6] == "eat")}


def main(seeds, days=18):
    jobs = [(x, p, b, s, days) for x in SITUATIONS for p in ("plain", "provider")
            for b in (False, True) for s in range(seeds)]
    with Pool(8) as pool:
        lives = pool.map(life, jobs, chunksize=2)
    print(f"{seeds} lives each; trouble starts on day {START}; watched for {days} days")
    print("situation   profile   beliefs  alive  median days after  discomfort  min/day at orchard")
    for x in SITUATIONS:
        for p in ("plain", "provider"):
            for b in (False, True):
                r = [l for l in lives if l["job"][:3] == (x, p, b)]
                after = sorted(l["days"] - START for l in r)
                print(f"{x:11} {p:9} {'yes' if b else 'no':7} {sum(a >= days - START for a in after):6}"
                      f"{after[len(after) // 2]:19.1f}"
                      f"{sum(l['discomfort'] or 0 for l in r) / len(r):12.3f}"
                      f"{sum(l['wasted'] for l in r) / len(r):20.0f}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 20)
