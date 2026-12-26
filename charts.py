"""Draw charts from results.json.  Usage: python charts.py"""
import json
from statistics import mean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, SOFT, GRID = "#191919", "#666666", "#e6e6e6"
BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
plt.rcParams.update({
    "font.size": 10, "text.color": INK, "axes.edgecolor": GRID,
    "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": .6, "axes.axisbelow": True,
    "axes.titlelocation": "left", "axes.titlesize": 12, "figure.dpi": 150,
    "legend.frameon": False})


def save(fig, name):
    fig.tight_layout()
    fig.savefig(name, facecolor="white")
    plt.close(fig)


def avg(xs):
    xs = [x for x in xs if x is not None]
    return mean(xs) if xs else float("nan")


def life(res):
    log = res["life"]["log"]
    h = [(r[0] - log[0][0]) / 60 for r in log]
    fig, ax = plt.subplots(3, 1, figsize=(9, 8), height_ratios=(3, 1.5, 2.4))
    for i, (name, c) in enumerate((("Food", BLUE), ("Rest", ORANGE),
                                   ("Warmth", AQUA), ("Health", YELLOW)), 1):
        ax[0].plot(h, [r[i] for r in log], color=c, lw=2, label=name)
    ax[0].set(title="Body state over the last three days (1 = fully satisfied)",
              ylim=(0, 1.05), xlim=(0, 72))
    ax[0].legend(ncol=4, loc="lower left")
    rows = ["Sleep", "Eat orchard", "Eat thornbush", "Move or wander"]
    def row(r):
        if r[6] == "sleep": return 0
        if r[6] == "eat": return 1 if r[7] == "orchard" else 2
        return 3
    for k in range(4):
        x = [t for t, r in zip(h, log) if row(r) == k]
        ax[1].plot(x, [k] * len(x), "|", color=BLUE, ms=11, mew=.8)
    ax[1].set(yticks=range(4), yticklabels=rows, xlim=(0, 72), ylim=(3.6, -.6),
              title="What it was doing", xlabel="Hours (shaded = night)")
    ax[1].grid(axis="y", visible=False)
    for a in ax[:2]:
        a.set_xticks(range(0, 73, 12))
        for d in range(4):
            a.axvspan(max(0, d * 24 - 3), min(72, d * 24 + 6), color="#efefef", lw=0, zorder=0)
    v = res["life"]["values"]
    days = range(1, len(v) + 1)
    ax[2].plot(days, [x[1] for x in v], color=BLUE, lw=2, label="Orchard")
    ax[2].plot(days, [x[0] for x in v], color=ORANGE, lw=2, label="Thornbush (harmful)")
    ax[2].set(title="Learned value of each food when hungry", xlabel="Day of life",
              xlim=(1, len(v)))
    ax[2].legend(loc="upper left")
    save(fig, "chart_1_one_life.png")


def lesions(res):
    L = res["lesion"]
    names = list(dict.fromkeys(r["label"] for r in L))
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.9), width_ratios=(1, 1.25))
    n = [sum(r["days"] >= 30 for r in L if r["label"] == k) for k in names]
    ax[0].barh(names, n, color=BLUE, height=.55)
    for i, v in enumerate(n):
        ax[0].text(v + .3, i, str(v), va="center", color=INK)
    ax[0].invert_yaxis()
    ax[0].grid(axis="y", visible=False)
    ax[0].set(title="Lives that reached day 30, of 20", xlim=(0, 22))
    for k, c in (("Everything on", BLUE), ("No habit", ORANGE),
                 ("No value learning", AQUA), ("Reflexes only", YELLOW)):
        rows = [r["bush_daily"] for r in L if r["label"] == k]
        y = [100 * avg([r[d] for r in rows if d < len(r)]) for d in range(30)]
        ax[1].plot(range(1, 31), y, color=c, lw=2, label=k)
    ax[1].set(title="Share of eating done at the harmful bush, %",
              xlabel="Day of life", ylim=(0, None), xlim=(1, 30))
    ax[1].legend(loc="upper left", ncol=2, fontsize=9)
    lo, hi = ax[1].get_ylim()
    ax[1].set_ylim(0, hi * 1.25)
    save(fig, "chart_2_switching_parts_off.png")


def rhythm(res):
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.9), sharey=True)
    for a, on in zip(ax, (True, False)):
        for cold, c, lab in ((True, BLUE, "Cold nights"), (False, ORANGE, "Nights never cold")):
            rows = [r["sleep"] for r in res["rhythm"]
                    if r["cold"] == cold and r["habit"] == on]
            a.plot(range(24), [100 * avg([r[h] for r in rows]) for h in range(24)],
                   color=c, lw=2, label=lab)
        a.axvspan(0, 6, color="#efefef", lw=0, zorder=0)
        a.axvspan(21, 23, color="#efefef", lw=0, zorder=0)
        a.set(title="Habit on" if on else "Habit off", xlim=(0, 23), ylim=(0, 80),
              xlabel="Hour of day (shaded = night)", xticks=range(0, 24, 3))
    ax[0].set_ylabel("Share of the hour asleep, %")
    ax[1].legend(loc="upper center")
    save(fig, "chart_3_daily_rhythm.png")


def habits(res):
    fig, ax = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)
    for a, d in zip(ax, (5, 25)):
        rows = [r for r in res["habit"] if r["trained"] == d]
        for keep, c in (("kept", BLUE), ("cut", ORANGE)):
            for world, ls in (("swapped", "-"), ("same", ":")):
                a.plot(range(1, 15),
                       [100 * avg([r[f"{world},{keep}"]["orchard"][i] for r in rows])
                        for i in range(14)], color=c, lw=2, ls=ls,
                       label=f"Habit {keep}, foods " + ("swapped" if world == "swapped" else "unchanged"))
        a.set(title=f"After {d} days of ordinary life", xlabel="Day after the change",
              xlim=(1, 14), ylim=(0, 100))
    ax[0].set_ylabel("Share of eating at the old favorite, %")
    h, l = ax[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=2)
    fig.tight_layout(rect=(0, .14, 1, 1))
    fig.savefig("chart_4_habit_persistence.png", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    with open("results.json") as f:
        res = json.load(f)
    for draw in (life, lesions, rhythm, habits):
        draw(res)
