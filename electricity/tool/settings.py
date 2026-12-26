"""All limits and rates in one place. If the government changes the rule, change only this file and run build_page.py."""

LIMIT = 200          # units in a month: a protected home that crosses it loses the cheap rate
LATE_DAYS = 2        # the meter reader may come late, so the safe units per day leave room for 2 more days

# Official list for homes up to 5 kW: S.R.O. 279(I)/2026, https://iesco.com.pk/tariff-guide (read again on 26 December 2026)
# Every line: up to this many units, rupees per unit, fixed charge in rupees per kW of sanctioned load.
# Taxes, surcharges and monthly adjustments are not included, so the real bill is higher.
PROTECTED = [(100, 10.54, 200), (LIMIT, 13.01, 300)]
UNPROTECTED = [(100, 22.44, 275), (200, 28.91, 300), (300, 33.10, 350), (400, 36.46, 400),
               (500, 38.95, 500), (600, 40.22, 675), (700, 41.85, 675), (float("inf"), 47.20, 675)]
