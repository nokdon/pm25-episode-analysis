"""Chronological logistic regression on valid PM2.5 and weather days."""

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .analysis import EXCEEDANCE
from .meteorology import FEATURES


def evaluate(joined, train_through, test_years):
    model_data = joined.dropna(subset=[EXCEEDANCE, *FEATURES])
    train = model_data.loc[model_data["year"].le(train_through)]
    train_labels = train[EXCEEDANCE].astype(int)
    if any(year <= train_through for year in test_years) or len(set(test_years)) != len(test_years):
        raise ValueError("Each test year must be distinct and later than the training period.")

    metrics, predictions = [], []
    for name in ("baseline", "extended"):
        features = [("calendar", OneHotEncoder(handle_unknown="ignore"), ["city", "month"])]
        if name == "extended":
            features.append(("weather", StandardScaler(), FEATURES))
        model = None
        if train_labels.nunique() == 2:
            model = make_pipeline(ColumnTransformer(features), LogisticRegression(C=1.0, max_iter=1000))
            model.fit(train, train_labels)
        for year in test_years:
            test = model_data.loc[model_data["year"].eq(year)]
            labels = test[EXCEEDANCE].astype(int)
            source_types = joined.loc[joined["year"].eq(year), "reanalysis_type"].dropna().unique()
            entry = {
                "model": name, "test_year": year, "reanalysis_type": ", ".join(sorted(source_types)),
                "train_days": len(train), "train_positive_days": int(train_labels.sum()),
                "test_days": len(test), "positive_days": int(labels.sum()),
                "prevalence": labels.mean() if len(labels) else None,
                "average_precision": None, "brier_score": None,
                "status": "training_needs_both_classes" if model is None else "no_test_days",
            }
            if model is not None and not test.empty:
                probability = model.predict_proba(test)[:, 1]
                entry.update(
                    brier_score=brier_score_loss(labels, probability),
                    average_precision=average_precision_score(labels, probability) if labels.any() else None,
                    status="scored" if labels.any() else "no_test_positives",
                )
                predictions.append(test[["city", "date", "year", EXCEEDANCE]].assign(model=name, probability=probability))
            metrics.append(entry)
    columns = ["city", "date", "year", EXCEEDANCE, "model", "probability"]
    scores = pd.concat(predictions, ignore_index=True) if predictions else pd.DataFrame(columns=columns)
    return pd.DataFrame(metrics), scores
