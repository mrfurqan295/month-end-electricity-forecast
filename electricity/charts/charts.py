"""
Step 4: the charts for the notebook, the report and the slides.

The numbers come from the results that the test scripts wrote, so a chart never shows anything that was not measured.
Run (5 seconds), it writes the PNG files in this folder:
    electricity/.venv/Scripts/python.exe electricity/charts/charts.py
"""
import re
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
for folder in ("first_check", "model", "tool"):
    sys.path.insert(0, str(HERE.parent / folder))
from bill import bill
from first_test import CHECK_DAYS, load
from settings import LIMIT

BLUE, ORANGE, LIGHT_BLUE, GREY = "#257de0", "#f47230", "#9dc8f7", "#b9bec2"
INK, QUIET, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 11, "text.color": INK, "axes.edgecolor": GRID,
                     "axes.labelcolor": QUIET, "xtick.color": QUIET, "ytick.color": QUIET, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.spines.left": False, "xtick.major.size": 0, "ytick.major.size": 0,
                     "axes.axisbelow": True, "savefig.dpi": 200, "figure.facecolor": "white"})
TESTS = ["Homes never seen", "A whole city never seen", "New homes and new days"]


def results(title):
    """One table of model/results.txt: a row per method, a column per check day and the average of all days."""
    text = (HERE.parent / "model" / "results.txt").read_text(encoding="utf-8")
    lines = text[text.index(title):].splitlines()[1:6]
    rows = {re.match(r"  (.{28})", line)[1].strip(): [float(v) for v in line[30:].split()[:6]] for line in lines}
    return pd.DataFrame(rows, index=[*CHECK_DAYS, "all"]).T


def titled(title, subtitle, size=(8, 4.5), room="\n", **options):
    fig, axes = plt.subplots(figsize=size, layout="constrained", **options)
    fig.suptitle(title + room, x=0.01, ha="left", fontsize=14, fontweight="bold")
    fig.text(0.01, 1 - 0.47 / size[1], subtitle, ha="left", va="top", color=QUIET)
    return fig, axes


def error_by_day():
    t = results("New homes and new days")
    fig, ax = titled("The estimate gets better every day, and SVM stays ahead of the simple rule",
                     "Average error of the month total in %, for new homes on new days")
    for name, color, up in (("simple rule", ORANGE, 9), ("SVM", BLUE, -17)):
        y = t.loc[name, list(CHECK_DAYS)]
        ax.plot(CHECK_DAYS, y, color=color, lw=2, marker="o", ms=8, mec="white", mew=2, label=name.replace("simple", "Simple"))
        for x, v in zip(CHECK_DAYS, y):
            ax.annotate(f"{v:.1f}", (x, v), (0, up), textcoords="offset points", ha="center")
    ax.set(xlabel="Day of the month on which the estimate is made", ylim=(0, 21), xticks=CHECK_DAYS, yticks=[0, 5, 10, 15, 20])
    ax.grid(axis="y", color=GRID)
    ax.legend(frameon=False, loc="upper right")
    return fig


def compare_models():
    fig, axes = titled("SVM has the smallest error in all three tests", "Average error in %, all check days together",
                       (9, 3.7), "\n\n", ncols=3, sharey=True)
    for ax, test in zip(axes, TESTS):
        v = results(test)["all"][::-1]
        ax.barh(range(len(v)), v, height=0.42, color=[BLUE if n == "SVM" else GREY for n in v.index])
        for i, x in enumerate(v):
            ax.text(x + 0.15, i, f"{x:.1f}", va="center")
        ax.set_yticks(range(len(v)), [n[0].upper() + n[1:] for n in v.index], color=INK)
        ax.set_title(test, loc="left", fontsize=11, color=INK)
        ax.set(xlim=(0, 12.5), xticks=[])
        ax.spines["bottom"].set_visible(False)
    return fig


def ranges(count=60):
    t = pd.read_csv(HERE.parent / "model" / "range_guesses.csv")
    t = t[(t.day == 10) & (t.guess < 500)].sample(count, random_state=0).sort_values("guess").reset_index(drop=True)
    inside = t.total.between(t.low, t.high)
    fig, ax = titled(f"The real units were inside the 80% range for {inside.sum()} of these {count} bills",
                     "Bills drawn at random, estimated on day 10 at under 500 units. New homes and new days", room="\n\n")
    ax.vlines(t.index, t.low, t.high, color=LIGHT_BLUE, lw=5, label="80% range")
    for mask, color, marker, name in ((inside, BLUE, "o", "Real units, inside"), (~inside, ORANGE, "D", "Real units, outside")):
        ax.plot(t.index[mask], t.total[mask], marker, color=color, ms=7, mec="white", mew=1, label=name)
    ax.axhline(LIMIT, color=QUIET, lw=1.5, ls=(0, (6, 4)), zorder=0)
    ax.text(count - 0.5, LIMIT - 8, f"limit {LIMIT}", ha="right", va="top", color=QUIET)
    ax.set(ylabel="Units in the month", xlabel="Bills, from the smallest to the largest estimate", xticks=[], ylim=(0, None))
    ax.grid(axis="y", color=GRID)
    ax.legend(frameon=False, loc="upper left")
    return fig


def bill_steps():
    fig, ax = titled(f"One unit above {LIMIT} makes the bill almost three times as high",
                     "Bill in rupees, before the fixed charge, taxes, surcharges and adjustments")
    units = np.arange(1, 401)
    for protected, color, name in ((False, ORANGE, "Not protected"), (True, BLUE, f"Protected (up to {LIMIT} units)")):
        rupees = np.array([bill(u, protected) for u in units], float)
        rupees[[99, 199, 299, 399] if not protected else [199]] = np.nan                  # a gap where the price jumps
        shown = units <= LIMIT if protected else units > 0
        ax.plot(units[shown], rupees[shown], color=color, lw=2, label=name)
    for u, protected in ((LIMIT, True), (LIMIT + 1, False)):
        ax.plot(u, bill(u, protected), "o", ms=8, color=BLUE if protected else ORANGE, mec="white", mew=2)
        ax.annotate(f"{u} units: Rs {bill(u, protected):,.0f}", (u, bill(u, protected)), (10, -4), textcoords="offset points")
    ax.set(xlabel="Units in the month", xlim=(0, 400), ylim=(0, 15500))
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:,.0f}")
    ax.grid(axis="y", color=GRID)
    ax.legend(frameon=False, loc="upper left")
    return fig


def weather():
    daily, temps, _ = load()
    d = daily.merge(temps, on=["city", "date"])
    d["compared"] = d.kwh / d.groupby(["city", "home"]).kwh.transform("mean") * 100
    d = d[d.city != "Skardu"]                                   # the mountains have cold days only and other habits
    g = d.groupby((d.tmean // 3 * 3 + 1.5)).compared.agg(["mean", "size"])
    g = g[g["size"] >= 100]
    fig, ax = titled("Homes use far more electricity on hot days", "Units of the day compared with the home's own average (100), "
                     f"{d.groupby(['city', 'home']).ngroups} homes in five cities")
    ax.plot(g.index, g["mean"], color=BLUE, lw=2, marker="o", ms=8, mec="white", mew=2)
    for x in (g.index[0], g["mean"].idxmin(), g["mean"].idxmax()):
        ax.annotate(f"{g['mean'][x]:.0f}", (x, g["mean"][x]), (0, 10), textcoords="offset points", ha="center")
    ax.axhline(100, color=QUIET, lw=1.5, ls=(0, (6, 4)), zorder=0)
    ax.text(g.index[-1] + 1, 97, "the home's average, 100", ha="right", va="top", color=QUIET)
    ax.set(xlabel="Average temperature of the day in °C", ylim=(0, 195), yticks=[0, 50, 100, 150])
    ax.grid(axis="y", color=GRID)
    return fig


def tool_answers():
    text = (HERE.parent / "tool" / "results.txt").read_text(encoding="utf-8")
    found = {said: (int(n), int(p)) for said, n, p in re.findall(r"(safe|may cross|will cross) +(\d+) times, and +(\d+)%", text)}
    order = ["will cross", "may cross", "safe"]
    fig, ax = titled(f"What the tool said, and how many homes then really crossed {LIMIT} units",
                     f"{sum(n for n, _ in found.values())} families that were still under {LIMIT} units on a random day. Homes the tool never saw", (8, 2.9), "\n\n")
    ax.barh(range(3), [found[o][1] for o in order], height=0.4, color=BLUE)
    for i, o in enumerate(order):
        ax.text(found[o][1] + 1, i, f"{found[o][1]}%", va="center")
    ax.set_yticks(range(3), [f"“{o[0].upper() + o[1:]}” ({found[o][0]} times)" for o in order], color=INK)
    ax.set(xlim=(0, 110), xticks=[])
    ax.spines["bottom"].set_visible(False)
    return fig


CHARTS = [weather, error_by_day, compare_models, ranges, bill_steps, tool_answers]

if __name__ == "__main__":
    plt.switch_backend("Agg")
    for chart in CHARTS:
        chart().savefig(HERE / f"{chart.__name__}.png")
        print(f"{chart.__name__}.png")
