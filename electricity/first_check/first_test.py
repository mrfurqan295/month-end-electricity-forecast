"""
First honest test: part-way through a month, how well can we guess the total units of the month?

Every home is tested by a model that never saw that home. Everything is compared with the simple rule
"units so far / days so far x 30". Run (under 1 minute):
    electricity/.venv/Scripts/python.exe electricity/first_check/first_test.py
"""
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import RidgeCV
from sklearn.model_selection import GroupKFold, LeaveOneGroupOut
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR

warnings.filterwarnings("ignore")
DATA = Path(__file__).resolve().parents[1] / "data" / "daily"

LIMIT = 200                        # a setting, because the 200-unit rule may change
CHECK_DAYS = (5, 10, 15, 20, 25)   # days of the month on which we make the guess
INPUTS = ["last_bill", "has_last_bill", "last_3_days", "heat_change", "cold_change",
          "heat_since_last_bill", "cold_since_last_bill", "home_size"]
# A family only needs: the reading at the start of the month, 3 days ago and today, last month's units, and the city.
# Also tried, no gain: the number of ACs, and how much the daily units go up and down.


def heat(temps):
    """How much cooling weather there was. The 5 keeps ratios calm when there was none."""
    return 5 + np.maximum(np.asarray(temps, float) - 24, 0).mean()


def cold(temps):
    return 5 + np.maximum(14 - np.asarray(temps, float), 0).mean()


def load():
    daily = pd.read_csv(DATA / "daily_units.csv", parse_dates=["date"])
    weather = pd.read_csv(DATA / "weather_daily.csv", parse_dates=["date"])
    good = daily[daily.hours >= 22]
    days_off = good.groupby("home").kwh.agg(lambda units: (units <= 0.3).mean())
    left_out = sorted(days_off[days_off > 0.25].index)            # meter off on more than a quarter of the days
    return good[(good.kwh > 0.3) & ~good.home.isin(left_out)], weather, left_out


def build_table(daily, weather):
    """One row per home, 30-day bill and check day. A new bill starts every 10 days."""
    past = weather[weather.date < "2023-01-01"]
    normal = past.groupby(["city", past.date.dt.dayofyear]).tmean.mean()
    normal = {c: normal[c].rolling(15, center=True, min_periods=1).mean() for c in weather.city.unique()}
    actual = {c: g.set_index("date").tmean for c, g in weather[weather.date >= "2023-05-01"].groupby("city")}

    rows = []
    for (city, home), g in daily.groupby(["city", "home"]):
        units = g.set_index("date").kwh
        units = units.reindex(pd.date_range(units.index.min(), units.index.max()))
        for start in range(0, len(units) - 29, 10):
            month = units.iloc[start:start + 30]
            if month.notna().sum() < 28:
                continue
            before = units.iloc[start - 30:start] if start >= 30 else units.iloc[:0]
            has_last = len(before) == 30 and before.notna().sum() >= 25
            x = month.fillna(month.mean()).to_numpy()
            seen = actual[city].reindex(month.index).to_numpy()
            # For days still to come only the normal weather is used, never the real future weather.
            expected = normal[city].reindex(month.index.dayofyear).to_numpy()
            seen_before = actual[city].reindex(before.index).to_numpy() if has_last else None
            for k in CHECK_DAYS:
                per_day = x[:k].mean()
                rows.append({
                    "city": city, "home": f"{city}{home}", "day": k,
                    "used": x[:k].sum(), "simple": per_day * 30, "total": x.sum(),
                    "last_bill": np.clip(np.log(before.mean() / per_day), -1.5, 1.5) if has_last else 0.0,
                    "has_last_bill": int(has_last),
                    "last_3_days": np.log(x[max(0, k - 3):k].mean() / per_day),
                    "heat_change": np.log(heat(expected[k:]) / heat(seen[:k])),
                    "cold_change": np.log(cold(expected[k:]) / cold(seen[:k])),
                    "heat_since_last_bill": np.log(heat(seen[:k]) / heat(seen_before)) if has_last else 0.0,
                    "cold_since_last_bill": np.log(cold(seen[:k]) / cold(seen_before)) if has_last else 0.0,
                    "home_size": np.log(per_day * 30 / 300),
                })
    t = pd.DataFrame(rows)
    # What the model learns: will the remaining days use more or less per day than the days so far?
    t["target"] = np.log((t.total - t.used) / (30 - t.day) / (t.simple / 30)).clip(-1.5, 1.5)
    return t


def guess_unseen(table, make_model, group):
    """Guess every row with a model that was trained without that row's home (or city)."""
    split = GroupKFold(10) if group == "home" else LeaveOneGroupOut()
    guess = pd.Series(index=table.index, dtype=float)
    for k in CHECK_DAYS:
        t = table[table.day == k]
        for train, test in split.split(t, groups=t[group]):
            model = make_model().fit(t.iloc[train][INPUTS], t.iloc[train].target)
            e = t.iloc[test]
            guess[e.index] = e.used + e.simple / 30 * np.exp(model.predict(e[INPUTS])) * (30 - k)
    return guess


def by_day(values, table):
    return "  ".join(f"{v:5.1f}" for v in values.groupby(table.day.loc[values.index]).mean())


def main():
    daily, weather, left_out = load()
    t = build_table(daily, weather)
    bills = t[t.day == 10].total
    print(f"{t.home.nunique()} homes, {len(bills)} bills of 30 days. Left out, meter mostly off: homes {left_out}")
    print(f"Bills at or under 200 units: {(bills <= 200).sum()}, 201-300: {bills.between(200, 300, 'right').sum()}, "
          f"over 300: {(bills > 300).sum()}")

    linear = lambda: make_pipeline(StandardScaler(), RidgeCV(np.logspace(-1, 3, 9)))
    svm = lambda: make_pipeline(StandardScaler(), SVR(C=0.3, epsilon=0.05, gamma=0.03))
    boost = lambda: HistGradientBoostingRegressor(max_depth=3, learning_rate=0.05, max_iter=100,
                                                  min_samples_leaf=25, l2_regularization=1)
    guess = {"simple rule": t.simple, "linear regression": guess_unseen(t, linear, "home"),
             "SVM": guess_unseen(t, svm, "home"), "gradient boosting": guess_unseen(t, boost, "home")}
    guess["average of the three"] = (guess["linear regression"] + guess["SVM"] + guess["gradient boosting"]) / 3

    error = {n: (g - t.total).abs() / t.total * 100 for n, g in guess.items()}
    print("\nAverage error in %, homes never seen          day " + "  ".join(f"{k:5d}" for k in CHECK_DAYS))
    for n, e in error.items():
        print(f"  {n:46s}  {by_day(e, t)}")
    city = guess_unseen(t, linear, "city")
    print(f"  {'linear regression, a whole city never seen':46s}  {by_day((city - t.total).abs() / t.total * 100, t)}")

    small = t.total <= 300
    print("\nAverage error in units, bills up to 300 units")
    for n in ("simple rule", "average of the three"):
        print(f"  {n:46s}  {by_day((guess[n] - t.total).abs()[small], t)}")

    print("\nHow sure is the gain? Error of the average model, compared with the simple rule (homes drawn again 2000 times)")
    rng = np.random.default_rng(0)
    for k in CHECK_DAYS:
        g = pd.DataFrame({"home": t.home, "a": error["simple rule"], "b": error["average of the three"]})[t.day == k]
        g = g.groupby("home").sum().to_numpy()
        gain = lambda s: 100 * (1 - s[..., 1] / s[..., 0])
        low, high = np.percentile(gain(g[rng.integers(0, len(g), (2000, len(g)))].sum(1)), [2.5, 97.5])
        print(f"  day {k:2d}: {gain(g.sum(0)):.0f}% smaller error (95% range {low:.0f} to {high:.0f})")

    near = t[t.total.between(100, 400)]
    print(f"\nWill the bill cross {LIMIT}? Only bills of 100-400 units. Both make the same number of false alarms.")
    for k in CHECK_DAYS:
        e = near[near.day == k]
        crossed = e.total > LIMIT
        rule, model = e.simple, guess["average of the three"][e.index]
        false_alarms = (rule[~crossed] > LIMIT).mean()
        quiet = model[~crossed].sort_values(ascending=False)
        line = quiet.iloc[min(round(false_alarms * len(quiet)), len(quiet) - 1)]
        print(f"  day {k:2d}: false alarms {false_alarms * 100:2.0f}%, crossings caught: "
              f"simple rule {(rule[crossed] > LIMIT).mean() * 100:.0f}%, model {(model[crossed] > line).mean() * 100:.0f}%")


if __name__ == "__main__":
    main()
