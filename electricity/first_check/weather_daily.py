"""
Downloads the daily temperature of the six cities from Open-Meteo (free, no key):
2013-2022 to know the normal weather, June 2023 - December 2024 for the time of the meter data.

Run (under 1 minute, standard Python only):
    python electricity/first_check/weather_daily.py
"""
import csv
import json
import sys
import urllib.request
from pathlib import Path

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "data" / "daily" / "weather_daily.csv"
CITIES = {"Lahore": (31.55, 74.34), "Islamabad": (33.68, 73.05), "Karachi": (24.86, 67.01),
          "Multan": (30.20, 71.47), "Peshawar": (34.01, 71.58), "Skardu": (35.30, 75.63)}
PERIODS = [("2013-01-01", "2022-12-31"), ("2023-06-01", "2024-12-31")]

rows = []
for first, last in PERIODS:
    for city, (lat, lon) in CITIES.items():
        url = ("https://archive-api.open-meteo.com/v1/archive"
               f"?latitude={lat}&longitude={lon}&start_date={first}&end_date={last}"
               "&daily=temperature_2m_mean,temperature_2m_max&timezone=Asia%2FKarachi")
        day = json.load(urllib.request.urlopen(url, timeout=60))["daily"]
        rows += zip([city] * len(day["time"]), day["time"], day["temperature_2m_mean"], day["temperature_2m_max"])

OUT.parent.mkdir(parents=True, exist_ok=True)
with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["city", "date", "tmean", "tmax"])
    w.writerows(rows)
print(f"{len(rows)} days saved, {sum(r[2] is None for r in rows)} without a temperature")
