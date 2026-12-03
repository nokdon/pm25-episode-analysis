"""Paired city scores and circular block intervals for held-out predictions."""

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

from .analysis import EXCEEDANCE


BOOTSTRAP_SEED = 2026
BOOTSTRAP_REPLICATES = 1000
BLOCK_DAYS = (14, 7, 30)
MODELS = ("baseline", "extended")
METRICS = ("average_precision", "brier_score")
CITY_COLUMNS = (
    "test_year", "city", "test_days", "positive_days", "prevalence",
    "baseline_average_precision", "weather_average_precision", "average_precision_improvement",
    "baseline_brier_score", "weather_brier_score", "brier_score_improvement",
)
BOOTSTRAP_COLUMNS = (
    "test_year", "block_days", "metric", "improvement", "ci_95_lower", "ci_95_upper",
    "replicates", "valid_replicates", "seed",
)


def _paired_predictions(predictions):
    rows = predictions.assign(date=pd.to_datetime(predictions["date"]))
    index = ["year", "date", "city", EXCEEDANCE]
    paired = rows.pivot(index=index, columns="model", values="probability").reindex(columns=MODELS)
    if paired.isna().any().any():
        raise ValueError("Both models must score each held-out city-date with the same outcome.")
    records = paired.reset_index()
    if records.duplicated(["year", "date", "city"]).any() or not records["date"].dt.year.eq(records["year"]).all():
        raise ValueError("Held-out predictions must identify one calendar year and outcome per city-date.")
    if not records[EXCEEDANCE].isin([0, 1]).all() or not records[list(MODELS)].apply(
        lambda values: values.between(0, 1).all()
    ).all():
        raise ValueError("Held-out outcomes must be binary and probabilities must be in [0, 1].")
    return records


def _scores(rows):
    rows = rows[np.isfinite(rows[:, 0])]
    if not len(rows):
        return np.full((2, 2), np.nan)
    labels = rows[:, 0]
    probabilities = rows[:, 1:]
    average_precision = (
        [average_precision_score(labels, model) for model in probabilities.T]
        if labels.any() else [np.nan, np.nan]
    )
    brier_score = ((probabilities - labels[:, None]) ** 2).mean(axis=0)
    return np.column_stack((average_precision, brier_score))


def _improvements(scores):
    """Positive differences favor the weather model for both metrics."""
    return (scores[1] - scores[0]) * np.array([1, -1])


def _circular_days(day_count, block_days, replicates, rng):
    blocks = (day_count + block_days - 1) // block_days
    starts = rng.integers(day_count, size=(replicates, blocks))
    days = (starts[:, :, None] + np.arange(block_days)) % day_count
    return days.reshape(replicates, -1)[:, :day_count]


def _bootstrap_year(records, year, cities, replicates, seed, block_lengths):
    dates = pd.date_range(f"{year}-01-01", f"{year}-12-31")
    grid = pd.MultiIndex.from_product([dates, cities], names=["date", "city"])
    columns = [EXCEEDANCE, *MODELS]
    if not records.set_index(["date", "city"]).index.isin(grid).all():
        raise ValueError("Held-out predictions must use the configured cities and UTC dates.")
    rows = records.set_index(["date", "city"])[columns].reindex(grid)
    # One row of the calendar array contains every city and both models together.
    calendar = rows.to_numpy(dtype=float).reshape(len(dates), len(cities), len(columns))
    point = _improvements(_scores(records[columns].to_numpy(dtype=float)))
    for block_days in block_lengths:
        rng = np.random.default_rng(np.random.SeedSequence([seed, int(year), block_days]))
        draws = _circular_days(len(dates), block_days, replicates, rng)
        improvement = np.array([
            _improvements(_scores(calendar[days].reshape(-1, len(columns))))
            for days in draws
        ])
        for index, metric in enumerate(METRICS):
            valid = improvement[np.isfinite(improvement[:, index]), index]
            lower, upper = np.quantile(valid, [0.025, 0.975]) if len(valid) else (np.nan, np.nan)
            yield {
                "test_year": year, "block_days": block_days, "metric": metric,
                "improvement": point[index], "ci_95_lower": lower, "ci_95_upper": upper,
                "replicates": replicates, "valid_replicates": len(valid), "seed": seed,
            }


def heldout_evaluation(predictions, cities, *, replicates=BOOTSTRAP_REPLICATES, seed=BOOTSTRAP_SEED,
                       block_lengths=BLOCK_DAYS):
    """Evaluate the same saved outcomes and probabilities without refitting."""
    paired = _paired_predictions(predictions)
    city_scores, intervals = [], []
    for year, holdout in paired.groupby("year"):
        for city, city_rows in holdout.groupby("city"):
            labels = city_rows[EXCEEDANCE]
            scores = _scores(city_rows[[EXCEEDANCE, *MODELS]].to_numpy(dtype=float))
            gains = _improvements(scores)
            city_scores.append({
                "test_year": year, "city": city, "test_days": len(labels),
                "positive_days": int(labels.sum()), "prevalence": labels.mean(),
                "baseline_average_precision": scores[0, 0], "weather_average_precision": scores[1, 0],
                "average_precision_improvement": gains[0],
                "baseline_brier_score": scores[0, 1], "weather_brier_score": scores[1, 1],
                "brier_score_improvement": gains[1],
            })
        intervals.extend(_bootstrap_year(holdout, year, cities, replicates, seed, block_lengths))
    return pd.DataFrame(city_scores, columns=CITY_COLUMNS), pd.DataFrame(intervals, columns=BOOTSTRAP_COLUMNS)
