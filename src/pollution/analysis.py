"""Observed exceedance frequency, intensity and sensitivity summaries."""

import numpy as np
import pandas as pd

from .prepare import PM25


EXCEEDANCE = "exceedance_25"


def _counts(daily, keys, threshold):
    pm25 = daily[PM25].where(daily["is_valid"])
    data = daily.assign(
        valid=pm25.notna(),
        pm25=pm25,
        exceeded=pm25.gt(threshold),
        exceedance_pm25=pm25.where(pm25.gt(threshold)),
    )
    grouped = data.groupby(keys, sort=True, observed=True)
    stats = grouped.agg(
        expected_days=("valid", "size"),
        valid_days=("valid", "sum"),
        exceedance_days=("exceeded", "sum"),
        mean_exceedance_pm25_ug_m3=("exceedance_pm25", "mean"),
        mean_pm25_ug_m3=("pm25", "mean"),
    ).reset_index()
    stats["missing_days"] = stats["expected_days"] - stats["valid_days"]
    stats["exceedance_rate"] = stats["exceedance_days"].div(stats["valid_days"].replace(0, np.nan))
    return stats


def annual_summary(daily, threshold):
    return _counts(daily, ["city", "period", "year", "reanalysis_type"], threshold)


def period_summary(daily, annual, threshold):
    by_year = annual.groupby(["city", "period"], observed=True).agg(
        years=("year", "size"),
        years_with_exceedances=("mean_exceedance_pm25_ug_m3", "count"),
        mean_annual_exceedance_days=("exceedance_days", "mean"),
        mean_annual_exceedance_rate=("exceedance_rate", "mean"),
        mean_annual_exceedance_pm25_ug_m3=("mean_exceedance_pm25_ug_m3", "mean"),
        mean_annual_pm25_ug_m3=("mean_pm25_ug_m3", "mean"),
    ).reset_index()
    pooled = _counts(daily, ["city", "period"], threshold).rename(
        columns={"mean_exceedance_pm25_ug_m3": "pooled_exceedance_pm25_ug_m3"}
    )
    return pooled.merge(by_year, on=["city", "period"], validate="one_to_one")


def monthly_summary(daily, threshold):
    return _counts(daily, ["city", "period", "month"], threshold)


def robustness_summary(daily, thresholds, validated_through):
    tables = []
    for window, subset in (
        ("all_years", daily),
        ("validated_only", daily.loc[daily["year"].le(validated_through)]),
    ):
        for threshold in thresholds:
            annual = annual_summary(subset, threshold)
            period = period_summary(subset, annual, threshold)
            tables.append(period.assign(window=window, threshold_ug_m3=threshold))
    return pd.concat(tables, ignore_index=True)
