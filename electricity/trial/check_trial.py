"""
Step 6: how good was the tool in the trial? Reads readings.xlsx after the month and compares every estimate with the
real units. Only homes with permission count. Run (about 30 seconds):
    electricity/.venv/Scripts/python.exe electricity/trial/check_trial.py
"""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tool"))
from estimate import estimate, tool_table, train


def wrong(row):
    """True if the dates or readings of a home are not in order, or the month is not 25 to 40 days long: a typing mistake."""
    steps = ["Shuru", "Din 7", "Din 10", "Din 17", "Din 20", "Aakhir"]
    dates, readings = ([row[f"{s}: {what}"] for s in steps if pd.notna(row[f"{s}: {what}"])] for what in ("tareekh", "reading"))
    in_order = all(a < b for a, b in zip(dates, dates[1:])) and all(a <= b for a, b in zip(readings, readings[1:]))
    return not (in_order and readings[-1] > readings[0] and 25 <= (dates[-1] - dates[0]).days <= 40)


def estimates(row, tool, normal):
    """The estimates of day 10 and day 20 for one home, next to what really happened."""
    start, end = row["Shuru: tareekh"], row["Aakhir: tareekh"]
    first, total = row["Shuru: reading"], row["Aakhir: reading"] - row["Shuru: reading"]
    month_days = (end - start).days
    for now, before in (("Din 10", "Din 7"), ("Din 20", "Din 17")):
        day, reading = row[f"{now}: tareekh"], row[f"{now}: reading"]
        if pd.isna(day) or pd.isna(reading) or reading <= first:
            continue
        gap = (day - row[f"{before}: tareekh"]).days if pd.notna(row[f"{before}: tareekh"]) else 0
        known = gap > 0 and pd.notna(row[f"{before}: reading"])
        last_3 = (reading - row[f"{before}: reading"]) / gap * 3 if known else None
        last_units = row["Pichle mahine ke units"] if row["Pichle mahine ke units"] > 0 else None
        days = (day - start).days
        r = estimate(tool, normal, row["Sheher"], start, days, reading - first, last_3, last_units, month_days)
        yield {"home": row["Ghar"], "day": now, "real": total, "tool": r["units"], "low": r["low"], "high": r["high"],
               "simple": (reading - first) / days * month_days}


def main(path=HERE / "readings.xlsx"):
    t = pd.read_excel(path, sheet_name="Readings")
    t = t[(t["Ghar"] != "MISAAL") & (t["Ijazat"] == "haan")]
    done = t.dropna(subset=["Sheher", "Shuru: tareekh", "Shuru: reading", "Aakhir: tareekh", "Aakhir: reading"])
    print(f"{len(t)} homes with permission, {len(done)} of them have a first and a last reading.")
    mistakes = [wrong(row) for _, row in done.iterrows()]
    if any(mistakes):
        print("Left out, please correct the dates or readings of:", ", ".join(done[mistakes]["Ghar"]))
        done = done[[not m for m in mistakes]]
    if done.empty:
        return
    table, normal = tool_table()
    tool = train(table)
    r = pd.DataFrame([e for _, row in done.iterrows() for e in estimates(row, tool, normal)])
    print(r.round(0).to_string(index=False))
    for day, g in r.groupby("day"):
        error = lambda guess: ((guess - g.real).abs() / g.real * 100).mean()
        print(f"{day}: average error of the simple rule {error(g.simple):.1f}%, of the tool {error(g.tool):.1f}%. "
              f"Real units inside the range: {g.real.between(g.low, g.high).sum()} of {len(g)} homes.")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
