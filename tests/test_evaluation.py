import numpy as np
import pandas as pd
import pytest

from pollution.analysis import EXCEEDANCE
from pollution.evaluation import _circular_days, heldout_evaluation


def test_circular_day_draws_wrap_and_trim_to_holdout_length():
    class FixedStarts:
        def integers(self, high, size):
            assert high == 5
            assert size == (2, 2)
            return np.array([[4, 2], [3, 0]])

    actual = _circular_days(5, 3, 2, FixedStarts())
    np.testing.assert_array_equal(actual, [[4, 0, 1, 2, 3], [3, 4, 0, 0, 1]])


def _predictions(year, cities, improving):
    dates = pd.date_range(f"{year}-01-01", f"{year}-12-31")
    rows = pd.MultiIndex.from_product([dates, cities], names=["date", "city"]).to_frame(index=False)
    rows[EXCEEDANCE] = (rows.index + rows["date"].dt.day) % 4 == 0
    weather = rows[EXCEEDANCE].astype(float) if improving else 0.25
    return pd.concat([
        rows.assign(year=year, model="baseline", probability=0.25),
        rows.assign(year=year, model="extended", probability=weather),
    ], ignore_index=True)


def test_holdout_bootstrap_pairs_models_keeps_city_scores_and_separates_years():
    cities = ["Sarajevo", "Skopje", "Ljubljana"]
    predictions = pd.concat([_predictions(2024, cities, True), _predictions(2025, cities, False)])
    city, intervals = heldout_evaluation(predictions, cities, replicates=32)
    shuffled = predictions.sample(frac=1, random_state=27)
    city_again, intervals_again = heldout_evaluation(shuffled, cities, replicates=32)
    pd.testing.assert_frame_equal(city, city_again)
    pd.testing.assert_frame_equal(intervals, intervals_again)
    assert city["test_days"].tolist() == [366] * 3 + [365] * 3
    assert city.loc[city["test_year"].eq(2024), "weather_average_precision"].tolist() == [1, 1, 1]
    assert city.loc[city["test_year"].eq(2024), "weather_brier_score"].tolist() == [0, 0, 0]
    assert intervals["valid_replicates"].eq(32).all()
    assert intervals.loc[intervals["test_year"].eq(2024), "ci_95_lower"].gt(0).all()
    assert intervals.loc[intervals["test_year"].eq(2025), ["improvement", "ci_95_lower", "ci_95_upper"]].eq(0).all().all()


def test_bootstrap_refuses_unpaired_city_date_outcomes():
    cities = ["Sarajevo", "Skopje", "Ljubljana"]
    predictions = _predictions(2024, cities, True)
    predictions.loc[predictions.index[-1], EXCEEDANCE] = not predictions.iloc[-1][EXCEEDANCE]
    with pytest.raises(ValueError, match="Both models must score each held-out city-date"):
        heldout_evaluation(predictions, cities, replicates=1)


def test_each_bootstrap_draw_keeps_all_three_cities_for_each_date():
    cities = ["Sarajevo", "Skopje", "Ljubljana"]
    dates = pd.date_range("2024-01-01", "2024-12-31")
    rows = pd.MultiIndex.from_product([dates, cities], names=["date", "city"]).to_frame(index=False)
    rows[EXCEEDANCE] = rows["date"].dt.day.mod(3).eq(0)
    shift = np.where(rows["date"].dt.day.mod(2).eq(0), 0.1, -0.1)
    baseline = rows["city"].map(dict(zip(cities, [0.2, 0.7, 0.5]))).to_numpy() + shift
    weather = rows["city"].map(dict(zip(cities, [0.7, 0.5, 0.2]))).to_numpy() + shift
    predictions = pd.concat([
        rows.assign(year=2024, model="baseline", probability=baseline),
        rows.assign(year=2024, model="extended", probability=weather),
    ])
    city, intervals = heldout_evaluation(predictions, cities, replicates=32)
    # Rotating scores among same-outcome cities leaves pooled scores identical
    # on every draw only when each sampled date retains all of its city rows.
    assert city["brier_score_improvement"].abs().gt(0).all()
    np.testing.assert_allclose(intervals[["improvement", "ci_95_lower", "ci_95_upper"]], 0, atol=1e-14)
