"""All limits and rates in one place. If the government changes the rule, change only this file and run build_page.py."""

LIMIT = 200          # units in a month: a protected home that crosses it loses the cheap rate
LATE_DAYS = 2        # the meter reader may come late, so the safe units per day leave room for 2 more days

# Official list for homes up to 5 kW: S.R.O. 279(I)/2026, https://iesco.com.pk/tariff-guide (read again on 26 December 2026)
# Every line: up to this many units, rupees per unit, fixed charge in rupees per kW of sanctioned load.
PROTECTED = [(100, 10.54, 200), (LIMIT, 13.01, 300)]
UNPROTECTED = [(100, 22.44, 275), (200, 28.91, 300), (300, 33.10, 350), (400, 36.46, 400),
               (500, 38.95, 500), (600, 40.22, 675), (700, 41.85, 675), (float("inf"), 47.20, 675)]

# What a printed bill adds to the rates (looked up on 31 December 2026). Rupees per unit, protected homes pay both:
QUARTER = 1.1948     # quarterly adjustment (QTA), S.R.O. 2356(I)/2026
FUEL = 2.86          # fuel adjustment (FFCA, "FPA" on the bill), S.R.O. 2353(I)/2026
ADJUSTED = ("2026-12", "2027-02")   # first and last bill month of these two, then NEPRA sets new ones
SURCHARGE = {"protected": 0.43, "other": 3.23}   # FC surcharge for old debts. Newspapers and a real bill, no order found
GST = 0.18           # sales tax on everything above
# Left out: electricity duty (1.5%, ended in July 2025 but still on some bills), income tax on big bills, meter rent.
