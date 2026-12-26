"""
A test of the finished tool, the way a family would use it.

Every bill of the data becomes one family that opens the tool on a random day (5 to 27) and reads whole units from
its meter. The tool never saw that home (5 groups of homes). Run (about 2 minutes):
    electricity/.venv/Scripts/python.exe electricity/tool/test_tool.py
"""
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.model_selection import GroupKFold

from estimate import estimate, inputs, tool_table, train        # also makes the model folder importable
from first_test import INPUTS, load
from settings import LIMIT


def families(daily):
    """One family per bill, with the same bills as build_table."""
    rng, rows = np.random.default_rng(0), []
    for (city, home), g in daily.groupby(["city", "home"]):
        units = g.set_index("date").kwh.asfreq("D")
        for s in range(0, len(units) - 29, 10):
            month = units.iloc[s:s + 30]
            if month.notna().sum() < 28:
                continue
            before = units.iloc[s - 30:s] if s >= 30 else units.iloc[:0]
            days = int(rng.integers(5, 28))
            # a meter shows whole units, and the month starts somewhere between two of them
            meter = np.floor(rng.random() + np.concatenate([[0], month.fillna(month.mean()).cumsum()]))
            rows.append({"city": city, "home": f"{city}{home}", "start": month.index[0], "days": days,
                         "used": max(1, meter[days] - meter[0]), "last_3": meter[days] - meter[days - 3],
                         "last_units": round(before.mean() * 30) if before.notna().sum() >= 25 else None,
                         "total": month.fillna(month.mean()).sum()})
    return pd.DataFrame(rows).astype({"last_units": object}).replace({np.nan: None})


def use_tool(table, normal, people, unseen):
    """Trains the tool without the homes in unseen, then lets those families use it, with and without the 3-day reading."""
    tool = train(table[~table.home.isin(unseen)])
    rows = []
    for p in people[people.home.isin(unseen)].itertuples():
        ask = lambda last_3: estimate(tool, normal, p.city, p.start, p.days, p.used, last_3, p.last_units)
        full = ask(p.last_3)
        rows.append({"i": p.Index, **full, "without_3_days": ask(None)["units"]})
    return pd.DataFrame(rows).set_index("i")


def main():
    table, normal = tool_table()
    # 1. The inputs made from readings must be the same as the inputs the model was trained with.
    for r in table.sample(200, random_state=0).itertuples():
        last = r.used / r.day * np.exp(r.last_bill) * 30 if r.has_last_bill else None
        mine = inputs(normal, r.city, r.start, r.day, r.used, 3 * r.used / r.day * np.exp(r.last_3_days), last)
        assert np.allclose(mine.iloc[0], [getattr(r, name) for name in INPUTS], atol=1e-6), r
    print("Inputs from readings are the same as in the training table (200 bills checked).")

    # 2. Families the tool never saw.
    people = families(load()[0])
    parts = [people.home.unique()[i::5] for i in range(5)]
    r = people.join(pd.concat(Parallel(n_jobs=4)(delayed(use_tool)(table, normal, people, part) for part in parts)))
    error = lambda guess: ((guess - r.total).abs() / r.total * 100).mean()
    print(f"\n{len(r)} families, a random day from 5 to 27, whole units from the meter")
    print(f"  average error: simple rule {error(r.used / r.days * 30):.1f}%, tool {error(r.units):.1f}%, "
          f"tool without the reading of 3 days ago {error(r.without_3_days):.1f}%")
    print(f"  real units inside the 80% range: {r.total.between(r.low, r.high).mean() * 100:.0f}%")

    # 3. What the tool says about 200 units, only for families that were still under it.
    under = r[(r.used <= LIMIT)]
    print(f"\n{len(under)} families had not used {LIMIT} units yet. The tool said:")
    for said, g in under.groupby("answer"):
        print(f"  {said:11s}{len(g):5d} times, and {(g.total > LIMIT).mean() * 100:3.0f}% of them crossed {LIMIT}")


if __name__ == "__main__":
    main()
