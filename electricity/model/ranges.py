"""
Step 2: a range for every estimate, for example 230 to 270 units instead of only 250.

The idea: look at homes the model never saw, and see how far the real remaining units were from the guess.
If 80 of 100 bills used between 0.75 and 1.3 times the guess, then we give a new home that same range.
Everything is tested as in new_days.py: new homes and new days. The families' page has no internet, so here the
model gets only the normal temperature of each date, never the real one. Run (about 1.5 minutes):
    electricity/.venv/Scripts/python.exe electricity/model/ranges.py
"""
from pathlib import Path

import pandas as pd
from joblib import Parallel, delayed
from sklearn.model_selection import GroupKFold

from compare_models import percent_error, svm                   # also makes first_test.py importable
from first_test import CHECK_DAYS, build_table, by_day, load
from new_days import add_start, guess_homes

SURE = 0.80                                                     # 80 of 100 bills should fall inside the range
ENDS = [(1 - SURE) / 2, (1 + SURE) / 2]                         # 10% may be below the range and 10% above it


def normal_only(weather):
    """The same weather table, but every recent day gets the normal temperature of its date (average of 2013-2022)."""
    past = weather[weather.date < "2023-01-01"]
    normal = past.groupby(["city", past.date.dt.dayofyear]).tmean.mean()
    normal = {c: normal[c].rolling(15, center=True, min_periods=1).mean() for c in weather.city.unique()}
    recent = weather[weather.date >= "2023-05-01"].copy()
    recent["tmean"] = [normal[c][d] for c, d in zip(recent.city, recent.date.dt.dayofyear)]
    return pd.concat([past, recent])


def times_guess(guess, t):
    """How many times the guess the home really used in the remaining days. 1 is a perfect guess."""
    return (t.total - t.used) / (guess[t.index] - t.used)


def add_range(guess, t, factors):
    """Lowest and highest units of the month, from the two factors of each check day."""
    rest = guess[t.index] - t.used
    return t.used + rest * t.day.map(factors[ENDS[0]]), t.used + rest * t.day.map(factors[ENDS[1]])


def learn_factors(guess, t):
    """The two factors of every check day: 80% of the bills in t were between them."""
    return times_guess(guess, t).groupby(t.day).quantile(ENDS).unstack()


def test_group(train, test):
    """Learns the range inside the training homes only, then uses it for homes the model never saw."""
    inside = [guess_homes(train.iloc[a], train.iloc[b], svm(), {})[0]
              for a, b in GroupKFold(3).split(train, groups=train.home)]
    guess = guess_homes(train, test, svm(), {})[0]
    result = {"guess": guess}
    result["low"], result["high"] = add_range(guess, test, learn_factors(pd.concat(inside), train))
    result["simple_low"], result["simple_high"] = add_range(test.simple, test, learn_factors(train.simple, train))
    return pd.DataFrame(result)


def main():
    daily, weather, _ = load()
    t = add_start(build_table(daily, normal_only(weather)), daily)
    homes = GroupKFold(10).split(t, groups=t.home)
    r = pd.concat(Parallel(n_jobs=4)(delayed(test_group)(t.iloc[a], t.iloc[b]) for a, b in homes)).reindex(t.index)

    t.join(r)[["city", "home", "start", "day", "used", "total", "guess", "low", "high"]].round(2).to_csv(
        Path(__file__).with_name("range_guesses.csv"), index=False)                       # for the chart

    line = lambda name, values: print(f"  {name:44s}{by_day(values, t)}  {values.mean():5.1f}")
    print("New homes and new days, normal weather only" + " " * 3 + "  ".join(f"{k:5d}" for k in CHECK_DAYS) + "    all")
    line("average error in %, simple rule", percent_error(t.simple, t))
    line("average error in %, SVM", percent_error(r.guess, t))
    inside = t.total.between(r.low, r.high) * 100.0
    line("bills inside the 80% range in %", inside)
    line("bills below the range in %", (t.total < r.low) * 100.0)
    line("bills above the range in %", (t.total > r.high) * 100.0)
    line("width of the range in % of the guess, SVM", (r.high - r.low) / r.guess * 100)
    line("width in %, same method on the simple rule", (r.simple_high - r.simple_low) / t.simple * 100)
    line("  inside that range in %", t.total.between(r.simple_low, r.simple_high) * 100.0)

    print("\nBills inside the range in %, in smaller groups")
    size = pd.cut(t.simple, [0, 100, 200, 300, 500, 9999], labels=["0-100", "101-200", "201-300", "301-500", "over 500"])
    month = t.start.dt.strftime("%m")
    for name, group in (("city", t.city), ("units expected", size), ("month in which the bill starts", month)):
        print(f"  {name}: " + ", ".join(f"{g} {v:.0f}" for g, v in inside.groupby(group, observed=True).mean().items()))
    per_home = inside.groupby(t.home).mean()
    print(f"  homes with less than 60% inside: {(per_home < 60).sum()} of {len(per_home)}, lowest {per_home.min():.0f}%")


if __name__ == "__main__":
    main()
