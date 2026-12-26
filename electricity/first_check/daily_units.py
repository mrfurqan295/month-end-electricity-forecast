"""
Turns the LUMS minute readings (inside the zip) into one row per home per day,
then prints how good the data of each home is.

Run (about 2 minutes, standard Python only):
    python electricity/first_check/daily_units.py
"""
import csv
import io
import re
import zipfile
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
ZIP = DATA / "rewdp" / "rewdp_dataset.zip"
OUT = DATA / "daily" / "daily_units.csv"

ISO_TIME = re.compile(r"(\d{4})-(\d\d)-(\d\d)(?:[ T](\d\d):(\d\d))?")
MISSING = {"", "nan", "na", "null", "none"}

MIN_MINUTES = 6      # an hour counts if it has at least this many good minutes
MIN_HOURS = 22       # a day counts if it has at least this many good hours
METER_OFF = 0.3      # a whole day at or under this many units means the meter was off


def read_home(name):
    """One home file -> list of daily rows, plus the problems found in it."""
    days = defaultdict(lambda: {"rows": 0, "valid": 0, "zero": 0, "neg": 0, "max": 0.0,
                                "hours": [[0.0, 0] for _ in range(24)]})
    problems = defaultdict(int)
    previous = None
    with zipfile.ZipFile(ZIP) as z, z.open(name) as raw:
        reader = csv.reader(io.TextIOWrapper(raw, "utf-8-sig", errors="replace"))
        header = next(reader)
        usage = next(i for i, h in enumerate(header) if h.strip().lower().startswith("usage"))
        for row in reader:
            time = ISO_TIME.match(row[0]) if row else None
            if not time:
                problems["unreadable_time"] += 1
                continue
            year, month, day, hour, minute = time.groups()
            stamp = (year, month, day, hour or "00", minute or "00")
            problems["repeated_time"] += stamp == previous   # kept: the hourly average is still right
            previous = stamp
            d = days[f"{year}-{month}-{day}"]
            d["rows"] += 1
            text = row[usage].strip() if usage < len(row) else ""
            if text.lower() in MISSING:
                problems["missing"] += 1
                continue
            kw = float(text)
            d["valid"] += 1
            d["zero"] += kw == 0
            d["neg"] += kw < 0
            d["max"] = max(d["max"], kw)
            slot = d["hours"][int(hour or 0)]
            slot[0] += kw
            slot[1] += 1

    city, home = name.split("/")[1], int(name.split("House")[-1].split(".")[0])
    rows = []
    for date, d in sorted(days.items()):
        # average kW of every hour that has enough minutes; average of the hours x 24 = units (kWh) of the day
        hours = [total / n for total, n in d["hours"] if n >= MIN_MINUTES]
        units = round(sum(hours) / len(hours) * 24, 4) if hours else ""
        rows.append([city, home, date, d["rows"], d["valid"], len(hours), units, d["zero"], d["neg"], round(d["max"], 3)])
    return rows, {k: v for k, v in problems.items() if v}


def month_units(rows):
    """Units of every calendar month with at least 25 good days, scaled to 30 days."""
    months = defaultdict(list)
    for r in rows:
        if r[5] >= MIN_HOURS and r[6] > METER_OFF:
            months[r[2][:7]].append(r[6])
    return {m: sum(v) / len(v) * 30 for m, v in months.items() if len(v) >= 25}


def main():
    with zipfile.ZipFile(ZIP) as z:
        # Ten Peshawar homes are in the zip twice. The copies are named "House21.csv" ... and must not be used,
        # or the same home would be in both the training part and the test part.
        names = [n for n in z.namelist() if n.endswith(".csv") and not n.split("/")[-1].startswith("House")]
    with Pool(3) as pool:
        homes = sorted(pool.map(read_home, names, chunksize=1), key=lambda h: (h[0][0][0], h[0][0][1]))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow("city home date rows valid hours kwh zero_min neg_min max_kw".split())
        for rows, _ in homes:
            w.writerows(rows)

    print(f"{'home':14s} days good  units per month   <=200 201-300 >300 | problems")
    total = [0, 0, 0]
    both_sides = 0
    for rows, problems in homes:
        good = [r for r in rows if r[5] >= MIN_HOURS]
        off = sum(r[6] <= METER_OFF for r in good)
        units = list(month_units(rows).values())
        count = [sum(u <= 200 for u in units), sum(200 < u <= 300 for u in units), sum(u > 300 for u in units)]
        total = [a + b for a, b in zip(total, count)]
        both_sides += count[0] > 0 and count[1] + count[2] > 0
        if off:
            problems["days_with_meter_off"] = off
        span = f"{min(units):5.0f}..{max(units):5.0f}" if units else "no full month"
        print(f"{rows[0][0]:10s} {rows[0][1]:3d} {len(rows):4d} {len(good) - off:4d}  {span:16s} "
              f"{count[0]:6d} {count[1]:7d} {count[2]:4d} | {', '.join(f'{k}={v}' for k, v in problems.items())}")
    print(f"\n{len(homes)} homes, {sum(total)} full months: {total[0]} at or under 200 units, "
          f"{total[1]} from 201 to 300, {total[2]} over 300. Homes seen on both sides of 200: {both_sides}")


if __name__ == "__main__":
    main()
