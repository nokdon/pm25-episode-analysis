import asyncio
import json
import shutil
import tomllib
from pathlib import Path

import httpx
import numpy as np
import pandas as pd
import pytest
import xarray as xr

from pollution import cli, meteorology, pipeline
from pollution.analysis import annual_summary, period_summary, robustness_summary
from pollution.api import create_app
from pollution.episodes import episode_analysis
from pollution.meteorology import FEATURES, UNITS, daily_weather, merge_weather, weather_comparison
from pollution.model import evaluate


ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "config/project.toml"
CONFIG = tomllib.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def _named_days(dates, pm25, city="Sarajevo"):
    dates = pd.Series(pd.to_datetime(dates))
    years = dates.dt.year
    means = pd.Series(pm25, dtype=float)
    return pd.DataFrame({
        "city": city, "date": dates, "year": years, "month": dates.dt.month,
        "period": np.where(years <= 2022, "2020-2022", "2023-2025"),
        "reanalysis_type": np.where(years <= 2024, "validated_reanalysis", "interim_reanalysis"),
        "pm25_ug_m3": means, "is_valid": means.notna(),
        "exceedance_25": means.gt(25).astype("boolean").where(means.notna()),
    })


def test_annual_and_period_summary_denominators():
    daily = _named_days(
        ["2020-01-01", "2020-01-02", "2020-01-03", "2021-01-01", "2022-01-01", "2022-01-02", "2025-01-01"],
        [25, 30, None, 50, 60, 70, 27],
    )
    daily = pd.concat([daily, _named_days(["2020-01-01", "2020-01-02"], [3, None], city="Ljubljana")])
    annual = annual_summary(daily, 25).set_index(["city", "year"])
    assert annual.loc[("Sarajevo", 2020), "exceedance_rate"] == 0.5
    assert annual.loc[("Sarajevo", 2020), "missing_days"] == 1
    assert annual.loc[("Sarajevo", 2020), "mean_exceedance_pm25_ug_m3"] == 30
    assert annual.loc[("Ljubljana", 2020), "exceedance_days"] == 0
    assert np.isnan(annual.loc[("Ljubljana", 2020), "mean_exceedance_pm25_ug_m3"])
    period = period_summary(daily, annual.reset_index(), 25).set_index(["city", "period"])
    sarajevo = period.loc[("Sarajevo", "2020-2022")]
    assert sarajevo["mean_annual_exceedance_days"] == pytest.approx((1 + 1 + 2) / 3)
    assert sarajevo["mean_annual_exceedance_pm25_ug_m3"] == pytest.approx((30 + 50 + 65) / 3)
    assert sarajevo["pooled_exceedance_pm25_ug_m3"] == pytest.approx((30 + 50 + 60 + 70) / 4)
    assert sarajevo["years_with_exceedances"] == 3
    assert period.loc[("Ljubljana", "2020-2022"), "years_with_exceedances"] == 0
    robustness = robustness_summary(daily, [15, 25, 35], 2024)
    assert robustness.loc[robustness["window"].eq("validated_only"), "period"].eq("2020-2022").all()
    assert set(robustness["threshold_ug_m3"]) == {15, 25, 35}


def test_episodes_continuous_across_boundary_with_missing_and_gap():
    daily = _named_days(
        ["2022-12-30", "2022-12-31", "2023-01-01", "2023-01-02", "2023-01-03",
         "2023-01-04", "2023-01-06", "2023-01-07", "2023-01-08"],
        [10, 28, 38, None, 45, 50, 55, 25, 60],
    )
    episodes, summary = episode_analysis(daily)
    assert episodes["duration_days"].tolist() == [2, 2, 1, 1]
    assert episodes.iloc[0]["period"] == "2020-2022"
    assert episodes.iloc[0]["mean_pm25_ug_m3"] == 33
    assert episodes.iloc[0]["end_date"] == pd.Timestamp("2023-01-01")
    first, second = summary.to_dict("records")
    assert first["persistence_probability"] == 1
    assert first["episodes_started"] == 1
    assert second["episodes_started"] == 3
    assert second["eligible_transitions"] == 2
    assert second["persistence_probability"] == 0.5
    assert second["multiday_exceedance_fraction"] == pytest.approx(3 / 5)
    empty, no_transitions = episode_analysis(_named_days(["2020-01-01"], [3]))
    assert empty.empty
    assert np.isnan(no_transitions.iloc[0]["persistence_probability"])


def test_precipitation_utc_alignment_and_weather_key_validation():
    start = end = pd.Timestamp("2024-02-29").date()
    hours = pd.date_range(start, periods=48, freq="h")
    payload = {
        "utc_offset_seconds": 0, "hourly_units": UNITS,
        "hourly": {
            "time": hours.strftime("%Y-%m-%dT%H:%M").tolist(),
            "temperature_2m": list(range(48)), "wind_speed_10m": [2] * 48,
            "precipitation": [300] + [1] * 23 + [7] + [0] * 23,
        },
    }
    weather = daily_weather(payload, start, end).assign(city="Sarajevo")
    assert weather.loc[0, FEATURES].tolist() == [11.5, 2, 30]
    pollutant = _named_days(["2024-02-29"], [26])
    assert merge_weather(pollutant, weather).loc[0, "weather_complete"]
    with pytest.raises(pd.errors.MergeError):
        merge_weather(pollutant, pd.concat([weather, weather]))
    with pytest.raises(ValueError, match="city-date keys differ"):
        merge_weather(pollutant, weather.iloc[0:0])


def test_training_only_weather_cutoffs_and_chronological_model():
    dates = pd.date_range("2023-01-01", periods=4).tolist() + [pd.Timestamp("2024-01-01"), pd.Timestamp("2025-01-01")]
    daily = _named_days(dates, [30, 40, 4, 5, 40, 6])
    for column in FEATURES:
        daily[column] = [1, 2, 3, 4, 100, 100]
    daily["weather_complete"] = True
    _, cutoffs = weather_comparison(daily, 2023, 0.25)
    assert cutoffs.loc[0, "cold_cutoff_c"] == 1.75
    scores, predictions = evaluate(daily, 2023, [2024, 2025])
    assert scores["train_days"].eq(4).all()
    assert predictions["year"].tolist() == [2024, 2025, 2024, 2025]
    interim = scores.loc[scores["test_year"].eq(2025)]
    assert interim["reanalysis_type"].eq("interim_reanalysis").all()
    assert interim["average_precision"].isna().all()
    assert interim["brier_score"].notna().all()
    with pytest.raises(ValueError, match="later than the training period"):
        evaluate(daily, 2023, [2023, 2025])


class FixtureADS:
    def retrieve(self, dataset, request, target):
        year, month = request["year"][0], request["month"][0]
        period = pd.Period(f"{year}-{month}")
        hours = pd.date_range(period.start_time, periods=period.days_in_month * 24, freq="h")
        # A known rate and zero-exceedance city make table/API checks independent of the pipeline.
        values = np.full((len(hours), 3, 3), 10, dtype="float32")
        values[:48, 1, 1] = 50
        values[:24, 0, 2] = 35
        if str(period) == "2021-06":
            values[-1, 1, 1] = np.nan
        xr.Dataset(
            {"pm2p5_conc": (("time", "latitude", "longitude"), values, {"units": "µg/m3"})},
            coords={"time": hours, "latitude": [41.95, 43.85, 46.05], "longitude": [14.55, 18.45, 21.45]},
        ).to_netcdf(target, engine="netcdf4")


def test_full_workflow_and_api(monkeypatch, tmp_path):
    root = tmp_path
    (root / "config").mkdir()
    shutil.copyfile(CONFIG_PATH, root / "config/project.toml")
    (root / "data").mkdir()
    (root / "data/manifest.json").write_text("{}", encoding="utf-8")
    app = create_app(root)

    def get(path, params=None):
        async def request():
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
                return await asyncio.wait_for(client.get(path, params=params), timeout=5)
        return asyncio.run(request())

    assert get("/health").status_code == 503
    assert get("/stats", params={"city": "Graz", "period": "2020-2022"}).status_code == 422
    assert get("/compare", params={"period": "2022-2025"}).status_code == 422
    assert cli.main(["--root", str(root), "acquire-cams"]) == 1
    assert not (root / "data/raw").exists()

    fixture = FixtureADS()
    sample_files = [root / "january_2020.nc", root / "january_2025.nc"]
    for year, path in zip(("2020", "2025"), sample_files):
        fixture.retrieve(None, {"year": [year], "month": ["01"]}, path)
    # Browser imports must work without creating any ADS client.
    def fail_if_called(url):
        pytest.fail("Browser-supplied files must not initiate an ADS connection.")

    monkeypatch.setattr(cli, "ads_client", fail_if_called)
    assert cli.main(["--root", str(root), "preflight", "--from-files", *map(str, sample_files)]) == 0
    manifest = json.loads((root / "data/manifest.json").read_text())
    imported = manifest["preflight"]["runs"]["2020-01"]
    assert imported["origin"] == "user_supplied_ads_download"
    assert "area" not in imported["request"]
    monkeypatch.setattr(pipeline, "ads_client", lambda url: fixture)
    for command in ("acquire-cams", "prepare", "analyze"):
        assert cli.main(["--root", str(root), command]) == 0
    monthly = json.loads((root / "data/manifest.json").read_text())["monthly"]
    assert monthly["2020-01"]["path"] != imported["path"]

    health = get("/health").json()
    assert health["valid_city_days"] == 6575
    assert health["missing_city_days"] == 1
    assert health["city_periods"] == 6
    sarajevo = get("/stats", params={"city": "Sarajevo", "period": "2020-2022"}).json()
    assert sarajevo["exceedance_days"] == 72
    assert sarajevo["exceedance_rate"] == pytest.approx(72 / 1095)
    assert sarajevo["mean_annual_exceedance_pm25_ug_m3"] == 50
    assert [year["exceedance_days"] for year in sarajevo["annual"]] == [24, 24, 24]
    assert sum(year["missing_days"] for year in sarajevo["annual"]) == 1
    results = get("/compare", params={"period": "2023-2025"}).json()["cities"]
    assert len(results) == 3
    assert results[0]["city"] == "Ljubljana"
    assert results[0]["mean_annual_exceedance_pm25_ug_m3"] is None

    class ExampleResponse:
        def __init__(self, params):
            self.params = params

        def raise_for_status(self):
            pass

        def json(self):
            hours = pd.date_range(
                self.params["start_date"], pd.Timestamp(self.params["end_date"]) + pd.Timedelta(days=1),
                freq="h", inclusive="left",
            )
            return {
                "utc_offset_seconds": 0, "hourly_units": UNITS,
                "latitude": self.params["latitude"], "longitude": self.params["longitude"],
                "hourly": {
                    "time": hours.strftime("%Y-%m-%dT%H:%M").tolist(),
                    "temperature_2m": (hours.month + hours.day / 31).tolist(),
                    "wind_speed_10m": (hours.day / 31).tolist(),
                    "precipitation": [1] * len(hours),
                },
            }

    calls = []

    def weather_get(url, *, params, timeout):
        assert params["models"] == "era5" and params["timezone"] == "GMT"
        calls.append((params["latitude"], params["start_date"]))
        return ExampleResponse(params)

    monkeypatch.setattr(meteorology.requests, "get", weather_get)
    assert cli.main(["--root", str(root), "acquire-weather"]) == 0
    assert cli.main(["--root", str(root), "acquire-weather"]) == 0
    assert len(calls) == 18
    assert cli.main(["--root", str(root), "extras"]) == 0
    assert len(list((root / "outputs/figures").glob("*.png"))) == 7
    assert (root / "outputs/figures/model_evaluation.pdf").is_file()
    assert len(pd.read_csv(root / "outputs/metrics/model_evaluation_by_city.csv")) == 6
    bootstrap = pd.read_csv(root / "outputs/metrics/model_bootstrap.csv")
    assert len(bootstrap) == 12
    assert set(bootstrap["block_days"]) == {7, 14, 30}
    skopje = get("/episodes", params={"city": "Skopje", "period": "2020-2022"}).json()["episodes"]
    assert len(skopje) == 36
    assert all(episode["duration_days"] == 1 for episode in skopje)
    assert get("/docs").status_code == 200
