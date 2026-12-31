"""
Step 4: writes the notebook and the zip file for Google Colab.

    electricity/.venv/Scripts/python.exe electricity/notebook/make_notebook.py          only write both files
    electricity/.venv/Scripts/python.exe electricity/notebook/make_notebook.py run      also run every cell (4 minutes)

On the laptop: open month_end_forecast.ipynb. In Colab: upload the notebook, run the first cell and choose
colab_files.zip when it asks for a file.
"""
import sys
import zipfile
from pathlib import Path

import nbformat
from nbclient import NotebookClient
from nbformat.v4 import new_code_cell as code, new_markdown_cell as text, new_notebook

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
ZIPPED = ["data/daily/*.csv", "first_check/first_test.py", "model/*.py", "model/results*.txt", "model/range_guesses.csv",
          "tool/*.py", "tool/results.txt", "charts/charts.py"]

CELLS = [
    text("""# Month-end electricity forecast for homes in Pakistan

**Question.** It is day 10 of the month. How many units will this home use by the end of the month, and what will the bill be?

It matters because of the price: a protected home pays about Rs 2,355 for 200 units, but Rs 6,653 for 201 units (before taxes).
A family that is warned early can still save.

**Plan.** Look at the data, start with a simple rule, compare four models with it, add a range, and turn units into rupees."""),
    code("""# In Google Colab, choose colab_files.zip when it asks for a file. On the laptop nothing has to be uploaded.
import io, sys, zipfile
from pathlib import Path

try:
    from google.colab import files
    if not Path("electricity").exists():
        chosen = files.upload()
        zipfile.ZipFile(io.BytesIO(next(iter(chosen.values())))).extractall(".")
except ImportError:
    pass

BASE = next(p for p in (Path("electricity"), Path("..")) if (p / "first_check").exists())
for folder in ("first_check", "model", "tool", "charts"):
    sys.path.insert(0, str((BASE / folder).resolve()))
%matplotlib inline"""),
    text("""## 1. The data

LUMS REWD-P: 59 homes in six cities, one meter reading per minute for about a year. We added the readings of every day.
Four homes are left out, because their meter was off on more than a quarter of the days."""),
    code("""from first_test import CHECK_DAYS, INPUTS, build_table, guess_unseen, load

daily, weather, left_out = load()
print("Homes left out:", left_out)
print(daily.groupby("city").agg(homes=("home", "nunique"), days=("date", "size"), units_per_day=("kwh", "mean")).round(1))
daily[["city", "home", "date", "kwh"]].head()"""),
    code("""import charts
charts.weather();"""),
    text("""## 2. From days to bills

Every 30 days are one bill. On day 5, 10, 15, 20 and 25 we pretend that we do not know the rest of the month.
The model gets eight inputs, all from things a family knows: its meter readings, the units of last month and the city.

| Input | Meaning |
|---|---|
| `last_bill`, `has_last_bill` | Units per day last month, compared with this month so far |
| `last_3_days` | Units per day in the last 3 days, compared with this month so far |
| `heat_change`, `cold_change` | Will the coming days be hotter or colder? Only the **normal** temperature of the date is used, never the real future weather |
| `heat_since_last_bill`, `cold_since_last_bill` | Is this month hotter or colder than last month? |
| `home_size` | Units per day so far |

**What the model learns (target):** will the coming days use more or less per day than the days so far?"""),
    code("""t = build_table(daily, weather)
print(len(t) // len(CHECK_DAYS), "bills from", t.home.nunique(), "homes")
t[["city", "home", "day", "used", "simple", "total", *INPUTS]].iloc[[1, 2, 3]].round(2).T"""),
    text("""## 3. The simple rule

Units so far ÷ days so far × 30. A model is only useful if it beats this."""),
    code("""from compare_models import MODELS, choose_settings, percent_error, show

error = {"simple rule": percent_error(t.simple, t)}
error["simple rule"].groupby(t.day).mean().round(1)"""),
    text("""## 4. Compare the models

Every home is guessed by a model that never saw that home (10 groups of homes). The settings of each model are chosen
inside the training homes only. This cell takes 1 to 3 minutes."""),
    code("""for name, (model, settings) in MODELS.items():
    guess = guess_unseen(t, lambda: choose_settings(model, settings, t.home), "home")
    error[name] = percent_error(guess, t)
show("Homes never seen", error, "SVM", t)"""),
    text("""We ran two more tests with the scripts in `model/`: a whole city the model never saw, and new homes on **new days**.
The last one is closest to real use, because no training bill comes from the same days as the test bill."""),
    code("""charts.compare_models();"""),
    code("""charts.error_by_day();"""),
    text("""**We choose SVM.** It has the smallest average error in all three tests. The lead over the neural network is small."""),
    text("""## 5. A range instead of one number

We look at homes the model did not see, and measure how far the real units were from the guess. The middle 80% of these
gives the range. Then we test it on other homes: about 80 of 100 bills should fall inside. This cell takes 1 to 4 minutes."""),
    code("""import ranges
ranges.main()"""),
    code("""charts.ranges();"""),
    text("""## 6. From units to rupees

Above 200 units a home loses the protected rate, and the higher rate counts for **all** units."""),
    code("""from bill import bill, check
check()
charts.bill_steps();"""),
    text("""## 7. The finished tool

A made-up family in Lahore on 22 April: 78 units in 12 days, 24 of them in the last 3 days, 150 units last month."""),
    code("""from estimate import estimate, tool_table, train

table, normal = tool_table()
tool = train(table)
answer = estimate(tool, normal, "Lahore", "2026-04-10", days=12, used=78, last_3=24, last_units=150, kw=1)
for name, value in answer.items():
    print(f"{name:13s}", value if isinstance(value, str) else round(value, 1))"""),
    text("""We also tested the finished tool as a family would use it: a random day, whole units from the meter, a home it never saw."""),
    code("""print((BASE / "tool" / "results.txt").read_text(encoding="utf-8"))
charts.tool_answers();"""),
    text("""## 8. What we learned

- The SVM is better than the simple rule on homes, cities and days it never saw. The gain is real but not huge.
- The 80% range holds for about 80% of the bills on average. For single homes it can be much less.
- For the plain question "will it cross 200 units, yes or no?" special yes or no models were **not** better than the simple rule.
- Only 55 homes, and very few that always stay under 200 units. The results for small homes need a trial with real families.
- `bill()` is before taxes, `pay` has the FC surcharge, the fuel and quarterly adjustments of December 2026 to February 2027 and 18% GST. Duty, income tax and meter rent are left out."""),
]


def write_zip():
    with zipfile.ZipFile(HERE / "colab_files.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for pattern in ZIPPED:
            for file in sorted(BASE.glob(pattern)):
                z.write(file, "electricity/" + file.relative_to(BASE).as_posix())


def main():
    write_zip()
    book = new_notebook(cells=CELLS, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}})
    for i, cell in enumerate(book.cells):
        cell["id"] = f"cell-{i}"
    if "run" in sys.argv:
        NotebookClient(book, timeout=900, resources={"metadata": {"path": str(HERE)}}).execute()
    nbformat.write(book, HERE / "month_end_forecast.ipynb")
    print(f"month_end_forecast.ipynb and colab_files.zip ({(HERE / 'colab_files.zip').stat().st_size / 1e6:.1f} MB) are ready")


if __name__ == "__main__":
    main()
