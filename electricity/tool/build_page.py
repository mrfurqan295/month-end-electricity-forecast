"""
Step 5: puts the trained model, the normal temperatures and the rates into one HTML file for the families.

page/template.html is the look, page/engine.js is the calculation, page/index.html is the finished page. It also
writes page/cases.json: 300 made-up families with the answers of Python. check_page.js compares the browser code with
them. Run after every change of settings.py, the model or the page (about 45 seconds):
    electricity/.venv/Scripts/python.exe electricity/tool/build_page.py
    node electricity/page/check_page.js
"""
import json
from pathlib import Path

import numpy as np

from estimate import estimate, tool_table, train                # also makes the model folder importable
from first_test import CHECK_DAYS
from settings import ADJUSTED, FUEL, GST, LATE_DAYS, LIMIT, PROTECTED, QUARTER, SURCHARGE, UNPROTECTED

PAGE = Path(__file__).resolve().parents[1] / "page"


def as_numbers(tool, normal, usual):
    """Everything the browser needs, as plain numbers."""
    models, factors = tool
    days = {}
    for k in CHECK_DAYS:
        scale, svr = models[k]["scale"], models[k]["model"]
        days[k] = {"mean": scale.mean_.round(6).tolist(), "scale": scale.scale_.round(6).tolist(), "gamma": svr.gamma,
                   "start": round(float(svr.intercept_[0]), 6), "bills": svr.support_vectors_.round(5).tolist(),
                   "weights": svr.dual_coef_[0].round(6).tolist(),
                   "low": round(float(factors.loc[k].iloc[0]), 6), "high": round(float(factors.loc[k].iloc[1]), 6)}
    slabs = lambda table: [[None if end == float("inf") else end, rate, fixed] for end, rate, fixed in table]
    return {"checkDays": CHECK_DAYS, "limit": LIMIT, "lateDays": LATE_DAYS, "protected": slabs(PROTECTED),
            "unprotected": slabs(UNPROTECTED), "quarter": QUARTER, "fuel": FUEL, "adjusted": ADJUSTED,
            "surcharge": SURCHARGE, "gst": GST, "days": days, "usual": usual,
            "normal": {city: [round(t[d], 3) for d in range(1, 367)] for city, t in normal.items()}}


def made_up_families(tool, normal, count=300):
    """Random families, only to check that Python and the browser give the same answers."""
    rng, cases = np.random.default_rng(1), []
    for _ in range(count):
        days = int(rng.integers(5, 30))
        used = int(max(1, days * np.exp(rng.normal(2, 0.9))))
        f = {"city": str(rng.choice(list(normal))), "days": days, "used": used,
             "start": f"{rng.integers(2026, 2029)}-{rng.integers(1, 13):02d}-{rng.integers(1, 29):02d}",
             "last_3": int(used * 3 / days * rng.uniform(0, 2)) if rng.random() < 0.7 else None,
             "last_units": int(used * 30 / days * rng.uniform(0.2, 3)) + 1 if rng.random() < 0.7 else None,
             "protected": bool(rng.random() < 0.5), "kw": int(rng.integers(1, 6))}
        cases.append({"family": f, "python": estimate(tool, normal, **f)})
    return cases


def main():
    table, normal = tool_table()
    tool = train(table)
    usual = (table.used / table.day).quantile([0.01, 0.99]).round(1).tolist()      # units per day of almost all homes
    engine = "const MODEL = " + json.dumps(as_numbers(tool, normal, usual), separators=(",", ":")) + ";\n"
    engine += (PAGE / "engine.js").read_text(encoding="utf-8")
    page = (PAGE / "template.html").read_text(encoding="utf-8")
    assert page.count("/* ENGINE */") == 1
    (PAGE / "index.html").write_text(page.replace("/* ENGINE */", engine), encoding="utf-8")
    (PAGE / "cases.json").write_text(json.dumps(made_up_families(tool, normal), indent=0), encoding="utf-8")
    print(f"page/index.html is ready: {(PAGE / 'index.html').stat().st_size / 1024:.0f} KB")
    low_high = {k: tool[1].loc[k].round(2).tolist() for k in CHECK_DAYS}
    print(f"Usual units per day: {usual}")
    print(f"Range of the remaining units, as a part of the guess: {low_high}")


if __name__ == "__main__":
    main()
