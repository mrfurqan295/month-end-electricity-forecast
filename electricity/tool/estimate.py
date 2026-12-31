"""
The finished tool: a few meter readings in; units, range, bill and safe units per day out.

It trains the chosen model (SVM, step 1) on all homes and adds the range of step 2. The families' page does the same
work in the browser; build_page.py puts the numbers of this file into it. Run an example (about 45 seconds):
    electricity/.venv/Scripts/python.exe electricity/tool/estimate.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "model"))
from compare_models import svm                                  # also makes first_test.py importable
from first_test import CHECK_DAYS, INPUTS, build_table, cold, heat, load
from new_days import add_start, guess_new_days
from ranges import ENDS, learn_factors, normal_only

from bill import answer, bill, goal, lines, safe_per_day


def tool_table():
    """The table of all homes with normal weather, and the normal temperature of every city and date."""
    daily, weather, _ = load()
    weather = normal_only(weather)
    recent = weather[weather.date >= "2023-05-01"]
    normal = {c: g.groupby(g.date.dt.dayofyear).tmean.first().to_dict() for c, g in recent.groupby("city")}
    return add_start(build_table(daily, weather), daily), normal


def train(table):
    """One SVM per check day from all homes, and the range from homes that the model did not see."""
    models = {k: svm().fit(table[table.day == k][INPUTS], table[table.day == k].target) for k in CHECK_DAYS}
    factors = learn_factors(guess_new_days(table, svm())[0], table)
    return models, factors


def inputs(normal, city, start, days, used, last_3=None, last_units=None, month_days=30):
    """The same inputs as build_table in first_test.py, made from what a family knows."""
    start = pd.Timestamp(start)
    temps = lambda a, b: [normal[city][(start + pd.Timedelta(days=i)).day_of_year] for i in range(a, b)]
    so_far, to_come, before = temps(0, days), temps(days, month_days), temps(-30, 0)
    per_day = used / days
    known = last_units is not None
    return pd.DataFrame([{
        "last_bill": np.clip(np.log(last_units / 30 / per_day), -1.5, 1.5) if known else 0.0,
        "has_last_bill": int(known),
        "last_3_days": np.log(max(last_3, 0.5) / 3 / per_day) if last_3 is not None else 0.0,
        "heat_change": np.log(heat(to_come) / heat(so_far)),
        "cold_change": np.log(cold(to_come) / cold(so_far)),
        "heat_since_last_bill": np.log(heat(so_far) / heat(before)) if known else 0.0,
        "cold_since_last_bill": np.log(cold(so_far) / cold(before)) if known else 0.0,
        "home_size": np.log(per_day * 30 / 300),
    }])[INPUTS]


def between(days):
    """The check days around this day and their shares. Day 12 is 60% day 10 and 40% day 15."""
    day = min(max(days, CHECK_DAYS[0]), CHECK_DAYS[-1])
    low = max(k for k in CHECK_DAYS if k <= day)
    high = min(k for k in CHECK_DAYS if k >= day)
    share = (day - low) / (high - low) if high > low else 0
    return [(low, 1 - share), (high, share)]


def estimate(tool, normal, city, start, days, used, last_3=None, last_units=None, month_days=30, protected=True, kw=0):
    """Everything a family sees. days is the number of days already used, used is the units since the last bill."""
    models, factors = tool
    x = inputs(normal, city, start, days, used, last_3, last_units, month_days)
    mix = between(days)
    change = sum(share * models[k].predict(x)[0] for k, share in mix if share)
    rest = used / days * np.exp(change) * (month_days - days)
    low, high = (used + rest * sum(share * factors.loc[k, end] for k, share in mix) for end in ENDS)
    units = used + rest
    limit = goal(used, units, protected)
    return {"units": units, "low": low, "high": high, "bill": bill(units, protected, kw),
            "bill_low": bill(low, protected, kw), "bill_high": bill(high, protected, kw),
            "pay": lines(units, protected, kw)["total"], "pay_low": lines(low, protected, kw)["total"],
            "pay_high": lines(high, protected, kw)["total"], "limit": limit,
            "answer": answer(low, high, limit) if limit else None, "per_day_now": used / days,
            "per_day_safe": safe_per_day(used, month_days - days, limit) if limit else None}


def main():
    table, normal = tool_table()
    result = estimate(train(table), normal, "Lahore", "2026-04-10", days=12, used=78, last_3=24, last_units=150, kw=1)
    print("Lahore, protected, 1 kW. Day 12 of the month: 78 units so far, 24 of them in the last 3 days, 150 last month.")
    for name, value in result.items():
        print(f"  {name:13s}{value if isinstance(value, str) else round(value, 1)}")


if __name__ == "__main__":
    main()
