"""Reproduce the study from the source caches or committed daily tables."""

import json
import logging
import os
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from functools import partial

import pandas as pd

from .analysis import EXCEEDANCE, annual_summary, monthly_summary, period_summary, robustness_summary
from .download import DownloadError, ads_client, cached_month, fetch_month, month_entry, preflight_requests, utc_now, write_json
from .episodes import episode_analysis
from .meteorology import daily_weather, merge_weather, retrieve_weather, weather_comparison
from .prepare import aggregate_daily, extract_month, period_label


LOG = logging.getLogger(__name__)


def _read_manifest(root):
    path = root / "data/manifest.json"
    return path, json.loads(path.read_text(encoding="utf-8"))


def _bounds(config):
    periods = config["periods"].values()
    return min(dates[0] for dates in periods), max(dates[1] for dates in periods)


def _months(config):
    return pd.period_range(*_bounds(config), freq="M")


def _preflight_runs(root, config, manifest):
    preflight = manifest.get("preflight", {})
    if preflight.get("status") != "passed":
        raise ValueError("Both real CAMS preflight months must pass before sourcing the full dataset.")
    runs = preflight["runs"]
    browser_requests = preflight_requests(config, browser_import=True)
    for number, request in preflight_requests(config).items():
        run = runs.get(number, {})
        if run.get("origin") == "user_supplied_ads_download":
            request = browser_requests[number]
        if run.get("qa_status") != "passed" or not cached_month(root, request, run):
            raise ValueError(f"{number}: preflight asset or request changed. Re-run the preflight.")
    return runs


def _csv(frame, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, filename = tempfile.mkstemp(suffix=".part", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="") as handle:
            frame.to_csv(handle, index=False)
        os.replace(filename, path)
    finally:
        if os.path.exists(filename):
            os.unlink(filename)


def _daily_csv(period):
    return f"pm25_daily_{period.replace('-', '_')}.csv"


def read_daily(root, config):
    frames = [
        pd.read_csv(
            root / "data/processed" / _daily_csv(period), parse_dates=["date"],
            dtype={"is_valid": "boolean", EXCEEDANCE: "boolean"},
        )
        for period in config["periods"]
    ]
    daily = pd.concat(frames, ignore_index=True)
    expected = pd.MultiIndex.from_product(
        [list(config["cities"]), pd.date_range(*_bounds(config))], names=["city", "date"],
    )
    observed = pd.MultiIndex.from_frame(daily[["city", "date"]])
    if observed.has_duplicates or len(observed) != len(expected) or not observed.isin(expected).all():
        raise ValueError("Processed daily data must have one row for every expected city-date.")
    return daily.sort_values(["city", "date"]).reset_index(drop=True)


def acquire_cams(root, config, workers=1):
    path, manifest = _read_manifest(root)
    preflight = _preflight_runs(root, config, manifest)
    source = config["cams"]
    runs = manifest.setdefault("monthly", {})
    make_client = partial(ads_client, source["url"])
    entries = {str(month): month_entry(source, month) for month in _months(config)}
    failed = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        jobs = {
            pool.submit(fetch_month, root, entry, runs.get(number, preflight.get(number, {})), make_client): number
            for number, entry in entries.items()
        }
        for done, job in enumerate(as_completed(jobs), start=1):
            number = jobs[job]
            try:
                runs[number] = job.result()
            except (DownloadError, OSError) as error:
                runs[number] = {**entries[number], "status": "failed", "error": str(error), "attempted_at_utc": utc_now()}
                failed.append(number)
                LOG.error("%s: %s", number, error)
            else:
                LOG.info("%s: asset verified (%d of %d months checked)", number, done, len(entries))
            write_json(path, {**manifest, "monthly": dict(sorted(runs.items()))})
    if failed:
        raise DownloadError(f"{len(failed)} monthly assets failed: {', '.join(sorted(failed))}.")


def prepare(root, config):
    manifest_path, manifest = _read_manifest(root)
    preflight = _preflight_runs(root, config, manifest)
    source = config["cams"]
    runs = manifest.get("monthly", {})
    needed = [str(month) for month in _months(config) if runs.get(str(month), {}).get("status") != "downloaded"]
    if needed:
        raise ValueError(f"Run acquire-cams first. {len(needed)} monthly assets are missing, starting with {needed[0]}.")

    anchor = preflight[config["preflight"]["months"][0]]["grid_cells"]
    cells = anchor.copy()
    hourly_tables, daily_tables, quality = [], [], []
    for month in _months(config):
        entry = runs[str(month)]
        if not cached_month(root, month_entry(source, month), entry):
            raise ValueError(f"{month}: cached asset or request changed. Re-run acquire-cams.")
        hourly, cells, files = extract_month(
            root / entry["path"], source, config["cities"], cells, reanalysis_type=entry["reanalysis_type"],
        )
        entry.update(files=files, grid_cells=cells)
        product = entry["reanalysis_type"]
        period = period_label(config, month)
        hourly_tables.append(hourly.assign(period=period, reanalysis_type=product))
        for city in config["cities"]:
            daily, stats = aggregate_daily(
                hourly, month, city, period, product, config["threshold_ug_m3"], config["required_daily_hours"],
            )
            daily_tables.append(daily)
            quality.append({"city": city, "period": period, "month": str(month), **stats})

    daily = pd.concat(daily_tables, ignore_index=True).sort_values(["city", "date"])
    processed = root / "data/processed"
    for period in config["periods"]:
        _csv(daily.loc[daily["period"].eq(period)], processed / _daily_csv(period))
    _csv(pd.concat(hourly_tables, ignore_index=True), root / "data/raw/pm25_hourly.csv")
    threshold = config["threshold_ug_m3"]
    _csv(annual_summary(daily, threshold), processed / "annual_summary.csv")
    write_json(processed / "data_quality.json", {
        "expected_city_days": len(daily),
        "valid_city_days": int(daily["is_valid"].sum()),
        "missing_city_days": int((~daily["is_valid"]).sum()),
        "expected_city_hours": len(daily) * 24,
        "valid_city_hours": int(daily["valid_hours"].sum()),
        "city_months": quality,
    })
    manifest["grid_cells"] = cells
    manifest["prepared_at_utc"] = utc_now()
    write_json(manifest_path, manifest)


def analyze(root, config):
    from .figures import core_figures

    daily = read_daily(root, config)
    threshold = config["threshold_ug_m3"]
    annual = annual_summary(daily, threshold)
    period = period_summary(daily, annual, threshold)
    monthly = monthly_summary(daily, threshold)
    for name, table in {"annual": annual, "period": period, "monthly": monthly}.items():
        _csv(table, root / "data/processed" / f"{name}_summary.csv")
    core_figures(root / "outputs/figures", config, annual, period, monthly)


def acquire_weather(root, config):
    manifest_path, manifest = _read_manifest(root)
    _preflight_runs(root, config, manifest)
    start, end = _bounds(config)
    metadata, tables = [], []
    for year in range(start.year, end.year + 1):
        first = max(start, pd.Timestamp(year, 1, 1).date())
        last = min(end, pd.Timestamp(year, 12, 31).date())
        for city, record in retrieve_weather(root, config["cities"], config["weather"], first, last):
            daily = daily_weather(record["payload"], first, last)
            tables.append(daily.assign(city=city))
            payload = record["payload"]
            metadata.append({
                "city": city,
                "grid_coordinates": {key: payload[key] for key in ("latitude", "longitude")},
                "hourly_units": payload["hourly_units"],
                "complete_days": int(daily.drop(columns="date").notna().all(axis=1).sum()),
                "expected_days": len(daily),
                "path": f"data/raw/weather/{city}_{year}.json",
                **{key: record[key] for key in ("request", "url", "retrieved_at_utc")},
            })
    _csv(pd.concat(tables, ignore_index=True), root / "data/processed/weather_daily.csv")
    manifest["weather"] = {"source": config["weather"], "requests": metadata}
    write_json(manifest_path, manifest)


def extras(root, config):
    from .evaluation import heldout_evaluation
    from .evaluation_figure import model_evaluation_figure
    from .figures import extra_figures
    from .model import evaluate

    daily = read_daily(root, config)
    processed = root / "data/processed"
    episodes, episode_summary = episode_analysis(daily)
    sensitivity = robustness_summary(
        daily, config["robustness_thresholds_ug_m3"], config["cams"]["validated_through"],
    )
    for name, table in {
        "episodes": episodes, "episode_summary": episode_summary, "robustness_summary": sensitivity,
    }.items():
        _csv(table, processed / f"{name}.csv")

    weather = pd.read_csv(processed / "weather_daily.csv", parse_dates=["date"])
    joined = merge_weather(daily, weather)
    model_config = config["model"]
    rates, cutoffs = weather_comparison(joined, model_config["train_through"], config["weather"]["cold_calm_quantile"])
    scores, predictions = evaluate(joined, **model_config)
    city_scores, bootstrap = heldout_evaluation(predictions, list(config["cities"]))
    for name, table in {"pm25_weather_daily": joined, "weather_rates": rates, "weather_cutoffs": cutoffs}.items():
        _csv(table, processed / f"{name}.csv")
    for name, table in {
        "model_evaluation": scores, "model_predictions": predictions,
        "model_evaluation_by_city": city_scores, "model_bootstrap": bootstrap,
    }.items():
        _csv(table, root / "outputs/metrics" / f"{name}.csv")
    extra_figures(root / "outputs/figures", config, episode_summary, rates)
    model_evaluation_figure(root / "outputs/figures", scores)


COMMANDS = {
    "acquire-cams": acquire_cams, "prepare": prepare, "analyze": analyze,
    "acquire-weather": acquire_weather, "extras": extras,
}
