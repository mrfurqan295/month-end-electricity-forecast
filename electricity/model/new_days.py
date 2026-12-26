"""
Step 1, a harder test: days the model never saw. It also gives the settings of the chosen model.

In compare_models.py the test home is new, but the training part still has other homes with bills from the same days.
They tell the model what the weather of those days really did. In real life those days are still to come.
Here the home is new and no training bill has a day in common with the test bill. The settings are chosen in the
same way, inside the training homes. Run (about 1.5 minutes):
    electricity/.venv/Scripts/python.exe electricity/model/new_days.py
"""
from collections import Counter

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.base import clone
from sklearn.model_selection import GridSearchCV, GroupKFold

from compare_models import MODELS, percent_error, scaled, show  # also makes first_test.py importable
from first_test import CHECK_DAYS, INPUTS, build_table, load


def add_start(table, daily):
    """Adds the first day of every bill. Same rules and same order as build_table, one row per check day."""
    start = []
    for _, g in daily.groupby(["city", "home"]):
        units = g.set_index("date").kwh.asfreq("D")              # one row per day, days without a reading are empty
        start += [units.index[s] for s in range(0, len(units) - 29, 10) if units[s:s + 30].notna().sum() >= 28]
    return table.assign(start=np.repeat(start, len(CHECK_DAYS)))


def in_steps(bills, months):
    """The bills month by month (or per 2 months), because every step needs its own training part."""
    step = (bills.start.dt.year * 12 + bills.start.dt.month - 1) // months
    return [b for _, b in bills.groupby(step)]


def apart(train, test):
    """Only the training bills that have no day in common with the test bills."""
    month = pd.Timedelta(days=30)
    return train[(train.start + month <= test.start.min()) | (train.start >= test.start.max() + month)]


def best_settings(model, settings, train):
    """Plays the same test inside the training homes, in 3 groups of homes, and returns the settings that did best."""
    t = train[train.day == 10].reset_index(drop=True)            # one check day is enough for this and saves time
    parts = [(apart(t.iloc[a], now).index.to_numpy(), now.index.to_numpy())
             for a, b in GroupKFold(3).split(t, groups=t.home) for now in in_steps(t.iloc[b], 2)]
    search = GridSearchCV(model, settings, cv=parts, scoring="neg_mean_absolute_error", refit=False)
    return search.fit(t[INPUTS], t.target).best_params_


def guess_homes(train, test, model, settings):
    """Guesses for one group of new homes, and the settings that were used."""
    chosen = best_settings(model, settings, train) if settings else {}
    model = clone(model)                                         # an own copy, because several groups run at once
    guess = []
    for k in CHECK_DAYS:
        for now in in_steps(test[test.day == k], 1):
            past = apart(train[train.day == k], now)
            change = model.set_params(**chosen).fit(past[INPUTS], past.target).predict(now[INPUTS])
            guess.append(now.used + now.simple / 30 * np.exp(change) * (30 - k))          # as in guess_unseen
    return pd.concat(guess), chosen


def guess_new_days(table, model, settings=None):
    """Guesses every bill with a model that saw neither the home nor the days. Also counts the chosen settings."""
    homes = [(table.iloc[train], table.iloc[test]) for train, test in GroupKFold(10).split(table, groups=table.home)]
    done = Parallel(n_jobs=4)(delayed(guess_homes)(train, test, model, settings) for train, test in homes)
    return pd.concat([guess for guess, _ in done]), Counter(str(chosen) for _, chosen in done)


def main():
    daily, weather, _ = load()
    t = add_start(build_table(daily, weather), daily)
    print("Average error in %. No training bill has a day in common with the test bill.")
    error, chosen = {"simple rule": percent_error(t.simple, t)}, {}
    for name, (model, settings) in MODELS.items():
        guess, chosen[name] = guess_new_days(t, scaled(model), settings)
        error[name] = percent_error(guess, t)
    show("New homes and new days", error, "SVM", t)
    print("\nHow often the SVM settings were chosen:")
    for settings, times in chosen["SVM"].most_common():
        print(f"  {times:2d} of 10 times: {settings}")


if __name__ == "__main__":
    main()
