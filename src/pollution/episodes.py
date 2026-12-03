"""Continuous exceedance episodes and valid-day transition probabilities."""

import numpy as np
import pandas as pd

from .analysis import EXCEEDANCE
from .prepare import PM25


def episode_analysis(daily):
    timeline = daily.sort_values(["city", "date"]).copy()
    by_city = timeline.groupby("city", sort=False)
    one_day = pd.Timedelta(days=1)
    previous_date = by_city["date"].shift()
    previous_exceedance = by_city[EXCEEDANCE].shift().fillna(False)
    exceedance = timeline[EXCEEDANCE].fillna(False).astype(bool)
    start = exceedance & (~previous_exceedance.astype(bool) | timeline["date"].sub(previous_date).ne(one_day))
    timeline["episode"] = start.cumsum()
    timeline["exceedance_day"] = exceedance
    exceedances = timeline.loc[exceedance].copy()
    episodes = exceedances.groupby(["city", "episode"], sort=False).agg(
        start_date=("date", "first"),
        end_date=("date", "last"),
        start_year=("year", "first"),
        period=("period", "first"),
        duration_days=("date", "size"),
        peak_pm25_ug_m3=(PM25, "max"),
        mean_pm25_ug_m3=(PM25, "mean"),
    ).reset_index()
    lengths = episodes.set_index("episode")["duration_days"]
    timeline["multiday_exceedance"] = exceedance & timeline["episode"].map(lengths).gt(1)

    next_date = by_city["date"].shift(-1)
    next_exceedance = by_city[EXCEEDANCE].shift(-1)
    timeline["eligible_transition"] = exceedance & next_date.sub(timeline["date"]).eq(one_day) & next_exceedance.notna()
    timeline["persisted"] = timeline["eligible_transition"] & next_exceedance.fillna(False).astype(bool)
    timeline["valid_day"] = timeline[EXCEEDANCE].notna()
    summary = timeline.groupby(["city", "period"]).agg(
        valid_days=("valid_day", "sum"),
        exceedance_days=("exceedance_day", "sum"),
        multiday_exceedance_days=("multiday_exceedance", "sum"),
        eligible_transitions=("eligible_transition", "sum"),
        persisted_transitions=("persisted", "sum"),
    )
    starts = episodes.groupby(["city", "period"]).agg(
        episodes_started=("episode", "size"),
        median_duration_days=("duration_days", "median"),
        max_duration_days=("duration_days", "max"),
    )
    summary = summary.join(starts)
    summary["episodes_started"] = summary["episodes_started"].fillna(0).astype(int)
    summary["multiday_exceedance_fraction"] = summary["multiday_exceedance_days"].div(summary["exceedance_days"].replace(0, np.nan))
    summary["persistence_probability"] = summary["persisted_transitions"].div(summary["eligible_transitions"].replace(0, np.nan))
    summary["marginal_exceedance_rate"] = summary["exceedance_days"].div(summary["valid_days"].replace(0, np.nan))
    return episodes, summary.reset_index()
