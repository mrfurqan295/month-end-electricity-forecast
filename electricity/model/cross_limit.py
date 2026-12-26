"""
Step 1, second question: will the bill cross the limit, yes or no?

Logistic regression and SVM learn yes or no directly. They are compared with the simple rule, and with the units
model of compare_models.py. To be fair, every method may make only as many false alarms as the simple rule.
Run (under 1 minute):
    electricity/.venv/Scripts/python.exe electricity/model/cross_limit.py
"""
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold, LeaveOneGroupOut
from sklearn.svm import SVC

from compare_models import choose_settings, show, svm           # also makes first_test.py importable
from first_test import CHECK_DAYS, INPUTS, LIMIT, build_table, by_day, guess_unseen, load

MODELS = {
    "logistic regression": (LogisticRegression(max_iter=1000), {"model__C": [0.1, 1, 10]}),
    "SVM, yes or no": (SVC(), {"model__C": [1, 10], "model__gamma": [0.01, 0.03]}),
}


def score_unseen(table, model, settings, group):
    """Same split as guess_unseen, but the answer is a score: the higher, the more likely the bill crosses."""
    split = GroupKFold(10) if group == "home" else LeaveOneGroupOut()
    score = pd.Series(index=table.index, dtype=float)
    for k in CHECK_DAYS:
        t = table[table.day == k]
        for train, test in split.split(t, groups=t[group]):
            near = t.iloc[train]
            near = near[near.simple.between(100, 400)]           # learn from homes near the limit, the rest is easy
            fitted = choose_settings(model, settings, table.home, "roc_auc").fit(near[INPUTS], near.total > LIMIT)
            score[t.index[test]] = fitted.decision_function(t.iloc[test][INPUTS])
    return score


def caught(score, bills):
    """100 for every crossing that was found and 0 for every one that was missed."""
    found = []
    for k in CHECK_DAYS:
        e = bills[bills.day == k]
        crossed = e.total > LIMIT
        false_alarms = (e.simple[~crossed] > LIMIT).sum()
        # the alarm line: exactly this many bills that did not cross are above it
        line = score[e.index][~crossed].nlargest(false_alarms + 1).min()
        found.append((score[e.index][crossed] > line) * 100)
    return pd.concat(found)


def main():
    daily, weather, _ = load()
    t = build_table(daily, weather)
    bills = t[t.total.between(100, 400)]                         # other bills are too easy for every method
    quiet = bills[bills.total <= LIMIT]
    print(f"Will the bill cross {LIMIT} units? {len(bills) // len(CHECK_DAYS)} bills of 100-400 units, "
          f"{len(quiet) // len(CHECK_DAYS)} of them did not cross.\n"
          f"Crossings caught in %, when every method makes the same number of false alarms\n"
          f"{'  (in % of the quiet bills):':30s}{by_day((quiet.simple > LIMIT) * 100, t)}")
    for group, title in (("home", "Homes never seen"), ("city", "A whole city never seen")):
        score = {"simple rule": t.simple}
        for name, (model, settings) in MODELS.items():
            score[name] = score_unseen(t, model, settings, group)
        score["SVM, units"] = guess_unseen(t, svm, group)
        show(title, {name: caught(s, bills) for name, s in score.items()}, "simple rule", t)


if __name__ == "__main__":
    main()
