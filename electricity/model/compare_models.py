"""
Step 1: which model guesses the units of the month best?

Linear regression, KNN, a small neural network and SVM against the simple rule "units so far / days so far x 30".
The table, the check days and the split come from first_test.py: every home is guessed by a model that never saw
that home, then every city by a model that never saw that city. Run (about 2 minutes):
    electricity/.venv/Scripts/python.exe electricity/model/compare_models.py
"""
import sys
from pathlib import Path

import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import GridSearchCV, GroupKFold
from sklearn.neighbors import KNeighborsRegressor
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "first_check"))
from first_test import CHECK_DAYS, build_table, by_day, guess_unseen, load

# Every model, and the settings it may choose from.
MODELS = {
    "linear regression": (LinearRegression(), {}),
    # finds the most similar bills and takes their average; the setting is how many bills
    "KNN": (KNeighborsRegressor(), {"model__n_neighbors": [5, 10, 20, 40]}),
    # one hidden layer with 16 neurons; a larger alpha keeps the weights small, so it learns less by heart
    "neural network": (MLPRegressor(hidden_layer_sizes=(16,), solver="lbfgs", tol=0.001, max_iter=1000,
                                    random_state=0), {"model__alpha": [1, 10, 100]}),
    # C is how much a mistake counts, gamma is how much the curve may bend
    "SVM": (SVR(), {"model__C": [0.3, 1], "model__gamma": [0.01, 0.03, 0.1]}),
}


def scaled(model):
    """First brings all inputs to the same scale, then uses the model."""
    return Pipeline([("scale", StandardScaler()), ("model", model)])


def svm():
    """The chosen model, with the settings that new_days.py chose most often. The next steps can import it."""
    return scaled(SVR(C=0.3, gamma=0.01))


class SplitByHome(GroupKFold):
    """Splits the training homes into 3 parts to choose the settings. All bills of one home stay in one part."""

    def __init__(self, homes):
        super().__init__(n_splits=3)
        self.homes = homes

    def split(self, X, y=None, groups=None):
        return super().split(X, y, self.homes[X.index])


def choose_settings(model, settings, homes, scoring="neg_mean_absolute_error"):
    """Tries every setting inside the training homes and keeps the best one. The test homes are never used for this."""
    return GridSearchCV(scaled(model), settings, cv=SplitByHome(homes), scoring=scoring, n_jobs=4)


def percent_error(guess, t):
    return (guess - t.total).abs() / t.total * 100


def how_sure(difference, home):
    """95% range of an average difference: the homes are drawn again 2000 times, as if we had met other homes."""
    g = difference.groupby(home).agg(["sum", "count"]).to_numpy()
    drawn = g[np.random.default_rng(0).integers(0, len(g), (2000, len(g)))].sum(axis=1)
    return np.percentile(drawn[:, 0] / drawn[:, 1], [2.5, 97.5])


def show(title, results, reference, t):
    """One row per method: every check day, all days together, and the difference from the reference method."""
    print(f"\n{title:26s}day " + "  ".join(f"{k:5d}" for k in CHECK_DAYS)
          + f"    all   difference from {reference} (95% range)")
    for name, r in results.items():
        difference = r - results[reference]
        low, high = how_sure(difference, t.home)
        print(f"  {name:28s}{by_day(r, t)}  {r.mean():5.1f}   {difference.mean():+.2f} ({low:+.2f} to {high:+.2f})")


def main():
    daily, weather, _ = load()
    t = build_table(daily, weather)
    print(f"{t.home.nunique()} homes, {len(t) // len(CHECK_DAYS)} bills of 30 days. Average error in %.")
    for group, title in (("home", "Homes never seen"), ("city", "A whole city never seen")):
        error = {"simple rule": percent_error(t.simple, t)}
        for name, (model, settings) in MODELS.items():
            guess = guess_unseen(t, lambda: choose_settings(model, settings, t.home), group)
            error[name] = percent_error(guess, t)
        show(title, error, "SVM", t)


if __name__ == "__main__":
    main()
