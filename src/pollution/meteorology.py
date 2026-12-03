"""Weather retrieval and same-date UTC aggregation."""

import json

import numpy as np
import pandas as pd
import requests

from .analysis import EXCEEDANCE
from .download import utc_now, write_json


UNITS = {"temperature_2m": "°C", "wind_speed_10m": "m/s", "precipitation": "mm"}
WEATHER_NAMES = {
    "temperature_2m": "temperature_2m_c",
    "wind_speed_10m": "wind_speed_10m_m_s",
    "precipitation": "precipitation_mm",
}
FEATURES = list(WEATHER_NAMES.values())


def _request(source, center, start, end):
    return {
        "latitude": center[0], "longitude": center[1],
        "start_date": start.isoformat(),
        # The following midnight supplies the last day's final precipitation hour.
        "end_date": (end + pd.Timedelta(days=1)).isoformat(),
        "models": source["model"], "timezone": "GMT", "hourly": ",".join(UNITS),
        "temperature_unit": "celsius", "wind_speed_unit": "ms", "precipitation_unit": "mm",
        "cell_selection": "nearest", "elevation": "nan",
    }


def retrieve_weather(root, cities, source, start, end):
    for city, center in cities.items():
        params = _request(source, center, start, end)
        path = root / "data/raw/weather" / f"{city}_{start.year}.json"
        cached = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        if cached.get("request") == params and cached.get("url") == source["url"]:
            yield city, cached
            continue
        try:
            response = requests.get(source["url"], params=params, timeout=60)
            response.raise_for_status()
            payload = response.json()
        except requests.RequestException as error:
            raise ValueError(f"{city} {start.year}: Open-Meteo request failed: {error}") from error
        daily_weather(payload, start, end)
        record = {"request": params, "url": source["url"], "retrieved_at_utc": utc_now(), "payload": payload}
        write_json(path, record)
        yield city, record


def daily_weather(payload, start, end):
    if payload.get("utc_offset_seconds") != 0:
        raise ValueError("Weather timestamps must be UTC.")
    if any(payload.get("hourly_units", {}).get(key) != unit for key, unit in UNITS.items()):
        raise ValueError("Unexpected or missing ERA5 weather units.")
    hourly = pd.DataFrame(payload["hourly"])
    time = pd.DatetimeIndex(pd.to_datetime(hourly.pop("time"), utc=True))
    start = pd.Timestamp(start, tz="UTC")
    stop = pd.Timestamp(end, tz="UTC") + pd.Timedelta(days=1)
    if (time.isna().any() or time.has_duplicates or (time != time.floor("h")).any()
            or (time < start).any() or (time >= stop + pd.Timedelta(days=1)).any()):
        raise ValueError("Weather response includes duplicate, off-hour or out-of-range timestamps.")
    dates = pd.date_range(start, stop, inclusive="left", freq="D")
    hourly.index = time
    data = {}
    for variable, column in WEATHER_NAMES.items():
        values = pd.to_numeric(hourly[variable], errors="raise")
        values = values.where(np.isfinite(values))
        if variable != "temperature_2m":
            values = values.where(values.ge(0))
        if variable == "precipitation":
            values.index = values.index - pd.Timedelta(hours=1)
        by_day = values.groupby(values.index.normalize())
        summary = by_day.sum(min_count=24) if variable == "precipitation" else by_day.mean()
        data[column] = summary.where(by_day.count().eq(24)).reindex(dates).array
    return pd.DataFrame({"date": dates.tz_localize(None), **data})


def merge_weather(daily, weather):
    joined = daily.merge(weather, on=["city", "date"], how="outer", validate="one_to_one", indicator=True)
    if not joined["_merge"].eq("both").all():
        mismatches = joined["_merge"].value_counts().to_dict()
        raise ValueError(f"Weather and PM2.5 city-date keys differ: {mismatches}.")
    joined = joined.drop(columns="_merge")
    joined["weather_complete"] = joined[FEATURES].notna().all(axis=1)
    return joined.sort_values(["city", "date"]).reset_index(drop=True)


def weather_comparison(joined, train_through, quantile):
    temperature, wind = FEATURES[:2]
    training = joined.loc[joined["year"].le(train_through) & joined["weather_complete"]]
    cutoffs = training.groupby("city")[[temperature, wind]].quantile(quantile)
    cutoffs = cutoffs.rename(columns={temperature: "cold_cutoff_c", wind: "calm_cutoff_m_s"})
    eligible = joined.loc[joined[EXCEEDANCE].notna() & joined["weather_complete"]].join(cutoffs, on="city")
    eligible = eligible.dropna(subset=list(cutoffs.columns))
    eligible["cold"] = eligible[temperature].le(eligible["cold_cutoff_c"])
    eligible["calm"] = eligible[wind].le(eligible["calm_cutoff_m_s"])
    eligible["season"] = eligible["month"].map({
        12: "DJF", 1: "DJF", 2: "DJF", 3: "MAM", 4: "MAM", 5: "MAM",
        6: "JJA", 7: "JJA", 8: "JJA", 9: "SON", 10: "SON", 11: "SON",
    })
    eligible["window"] = np.where(eligible["year"].le(train_through), "training", eligible["year"].astype(str))
    keys = ["city", "window", "season", "cold", "calm"]
    comparison = eligible.groupby(keys).agg(
        days=(EXCEEDANCE, "size"), exceedance_days=(EXCEEDANCE, "sum"),
    ).reset_index()
    comparison["exceedance_rate"] = comparison["exceedance_days"].div(comparison["days"])
    return comparison, cutoffs.reset_index()
