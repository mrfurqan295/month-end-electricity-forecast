"""
Step 3: from units to rupees, and the units per day that keep a home under its limit.

Run this file to check it against known bills (1 second):
    electricity/.venv/Scripts/python.exe electricity/tool/bill.py
"""
from settings import FUEL, GST, LATE_DAYS, LIMIT, PROTECTED, QUARTER, SURCHARGE, UNPROTECTED


def bill(units, protected, kw=0):
    """Rupees before taxes. kw is the sanctioned load, printed on the bill; 0 leaves the fixed charge out."""
    units = round(units)
    if protected and units <= LIMIT:
        cheap = min(units, PROTECTED[0][0])                     # the first 100 units keep the lowest rate
        _, rate, fixed = PROTECTED[0] if units <= PROTECTED[0][0] else PROTECTED[1]
        return cheap * PROTECTED[0][1] + (units - cheap) * rate + fixed * kw
    # Not protected: the rate of the slab counts for ALL units, not only for the extra ones.
    _, rate, fixed = next(slab for slab in UNPROTECTED if units <= slab[0])
    return units * rate + fixed * kw


def lines(units, protected, kw, quarter=QUARTER, fuel=FUEL):
    """All lines of the printed bill in rupees. The total is what the family pays."""
    units = round(units)
    surcharge = SURCHARGE["protected" if protected and units <= LIMIT else "other"]
    out = {"energy": bill(units, protected), "fixed": bill(units, protected, kw) - bill(units, protected),
           "surcharge": units * surcharge, "quarter": units * quarter, "fuel": units * fuel}
    out["gst"] = sum(out.values()) * GST
    return out | {"total": sum(out.values())}


def goal(used, expected, protected):
    """The limit this home should aim for. None if it is already above the last one."""
    if protected and used <= LIMIT:
        return LIMIT
    limits = [slab[0] for slab in UNPROTECTED if LIMIT <= slab[0] < float("inf") and slab[0] >= used]
    cheaper = [limit for limit in limits if limit < expected]   # a lower slab that can still be reached
    return cheaper[-1] if cheaper else (limits[0] if limits else None)


def safe_per_day(used, days_left, limit):
    """Units per day that keep the home under the limit, also if the meter reader comes a little late."""
    return max(0, limit - used) / (days_left + LATE_DAYS)


def answer(low, high, limit):
    """What the range says about the limit."""
    return "safe" if high <= limit else "will cross" if low > limit else "may cross"


def check():
    # (units, protected, kW, rupees worked out by hand from the official list)
    known = [(200, True, 0, 2355), (201, True, 0, 6653.1), (201, False, 0, 6653.1), (100, True, 0, 1054),
             (101, True, 0, 1067.01), (100, False, 0, 2244), (200, False, 0, 5782), (300, False, 0, 9930),
             (301, False, 0, 10974.46), (701, False, 0, 33087.2), (200, True, 2, 2955), (201, True, 2, 7353.1)]
    for units, protected, kw, rupees in known:
        assert abs(bill(units, protected, kw) - rupees) < 0.01, (units, protected, kw, bill(units, protected, kw))
    assert all(bill(u + 1, p, 1) > bill(u, p, 1) for u in range(1, 1200) for p in (True, False))     # never gets cheaper
    # With tax: 200 and 201 units worked out by hand, and a real LESCO bill of April 2026 (228 units, 2 kW, the
    # adjustments of that month, shown on qaaf.com.pk/electricity-bill-calculator): Rs 9,222.57 before tax
    assert abs(lines(200, True, 1)["total"] - 4191.31) < 0.01 and abs(lines(201, True, 1)["total"] - 9991.47) < 0.01
    real = lines(228, False, 2, quarter=0.3504, fuel=0.6993)
    assert abs(real["total"] - real["gst"] - 9222.57) < 0.01
    # (used, expected, protected, goal)
    for used, expected, protected, limit in [(90, 260, True, 200), (90, 150, True, 200), (210, 350, True, 300),
                                             (90, 150, False, 200), (90, 460, False, 400), (210, 290, False, 300),
                                             (300, 390, False, 300), (750, 900, False, None)]:
        assert goal(used, expected, protected) == limit, (used, expected, protected)
    assert safe_per_day(80, 18, 200) == 6 and safe_per_day(210, 5, 200) == 0
    print(f"All {len(known)} known bills are right.")
    print(f"One unit more, from {LIMIT} to {LIMIT + 1}: Rs {bill(LIMIT, True):,.0f} becomes Rs {bill(LIMIT + 1, True):,.0f}")
    print(f"  with adjustments and tax, 1 kW: Rs {lines(LIMIT, True, 1)['total']:,.0f} becomes "
          f"Rs {lines(LIMIT + 1, True, 1)['total']:,.0f}")
    print("The same units with and without the protected rate, before taxes and fixed charge:")
    for units in (100, 150, 200):
        print(f"  {units} units: Rs {bill(units, True):,.0f} protected, Rs {bill(units, False):,.0f} not protected")


if __name__ == "__main__":
    check()
