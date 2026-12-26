"""
Step 1, an idea: do the units of more past months help? Electricity bills seem to print about 12 of them.

The SVM already gets last month. Here it also gets the months before. Only bills with all those months are used,
so the same bills are guessed with and without them. (With empty months left in, the model could read the date from
"how many months are known", because most homes of the data started on the same day.) Run (about 1 minute):
    electricity/.venv/Scripts/python.exe electricity/model/past_months.py
"""
import numpy as np
import pandas as pd
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer

from compare_models import how_sure, percent_error, svm         # also makes first_test.py importable
from new_days import add_start, guess_new_days
from first_test import CHECK_DAYS, build_table, guess_unseen, load

TESTS = {"home": "homes never seen", "city": "a whole city never seen", "days": "new homes and new days"}


def older_months(table, daily, months):
    """Units per day of month 2, 3, ... before the bill, compared with the use so far. Empty if not known."""
    daily = daily.assign(home=daily.city + daily.home.astype(str)).set_index("date")
    # average of the 30 days that end on each date
    month = daily.groupby("home").kwh.apply(lambda units: units.asfreq("D").rolling(30, min_periods=25).mean())
    older = {}
    for m in range(2, months + 1):
        end = table.start - pd.Timedelta(days=30 * (m - 1) + 1)
        units = month.reindex(pd.MultiIndex.from_arrays([table.home, end])).to_numpy()
        older[f"month_{m}"] = np.log(units / (table.simple / 30)).clip(-1.5, 1.5)
    return pd.DataFrame(older)


def error_of(model, t, test):
    guess = guess_new_days(t, model)[0] if test == "days" else guess_unseen(t, lambda: model, test)
    return percent_error(guess, t)


def main():
    daily, weather, _ = load()
    table = add_start(build_table(daily, weather), daily)
    print("Average error in %, all check days together. A change with a minus means the older months helped.\n")
    print("months  bills   test                      last month only   + older months   change (95% range)")
    for months in (2, 3, 6):
        older = older_months(table, daily, months)
        t = table[older.notna().all(axis=1) & (table.has_last_bill == 1)]
        # the same SVM, but first the columns of the older months are added to its inputs
        with_older = make_pipeline(FunctionTransformer(lambda X: X.join(older)), svm())
        for test, title in TESTS.items():
            before, after = error_of(svm(), t, test), error_of(with_older, t, test)
            low, high = how_sure(after - before, t.home)
            print(f"{months:6d}  {len(t) // len(CHECK_DAYS):5d}   {title:25s} {before.mean():14.2f}   {after.mean():14.2f}   "
                  f"{(after - before).mean():+.2f} ({low:+.2f} to {high:+.2f})")
    year = older_months(table, daily, 12).notna().all(axis=1) & (table.has_last_bill == 1)
    print(f"\nBills with all 12 past months: {year.sum() // len(CHECK_DAYS)}, from {table.home[year].nunique()} home. "
          "So 12 months can not be tested with this data.")


if __name__ == "__main__":
    main()
