import json
import shutil
import tomllib
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from pollution import cli
from pollution.download import MissingCredentials, ads_client, month_entry
from pollution.prepare import PM25, aggregate_daily, extract_month


ROOT = Path(__file__).resolve().parents[1]
CONFIG = tomllib.loads((ROOT / "config" / "project.toml").read_text())


def test_official_january_requests():
    for year, product in [(2020, "validated_reanalysis"), (2025, "interim_reanalysis")]:
        entry = month_entry(CONFIG["cams"], pd.Period(f"{year}-01"))
        assert entry["dataset"] == "cams-europe-air-quality-reanalyses"
        assert entry["request"] == {
            "variable": ["particulate_matter_2.5um"], "model": ["ensemble"], "level": ["0"],
            "type": [product], "year": [str(year)], "month": ["01"],
            "area": [46.25, 14.30, 41.75, 21.70],
        }
        assert entry["expected_hours"] == 744


def test_missing_credentials_is_local(monkeypatch, tmp_path):
    monkeypatch.delenv("CDSAPI_KEY", raising=False)
    monkeypatch.setenv("CDSAPI_RC", str(tmp_path / "does-not-exist"))
    with pytest.raises(MissingCredentials, match="No CDSAPI_KEY"):
        ads_client(CONFIG["cams"]["url"])
    assert cli.run_preflight(tmp_path, CONFIG) == 1
    status = json.loads((tmp_path / "data/manifest.json").read_text())["preflight"]
    assert status["status"] == "blocked"
    assert {run["status"] for run in status["runs"].values()} == {"blocked"}
    assert list(tmp_path.rglob("*.csv")) == []


def test_daily_mean_strict_threshold_leap_day_and_missing_days():
    time = pd.date_range("2020-02-26", periods=96, freq="h", tz="UTC")
    hourly = pd.DataFrame({
        "city": "Sarajevo", "timestamp": time,
        PM25: np.r_[np.arange(24) + 13.5, np.full(24, 25.01), np.full(24, 30), np.full(24, 20)],
    })
    hourly = hourly.drop(index=50)
    hourly = pd.concat([hourly, hourly.iloc[[-1]]], ignore_index=True)
    daily, quality = aggregate_daily(
        hourly, pd.Period("2020-02"), "Sarajevo", "2020-2022", "validated_reanalysis", 25,
    )
    assert len(daily) == 29
    assert daily["date"].astype(str).iloc[[0, -1]].tolist() == ["2020-02-01", "2020-02-29"]
    assert daily["valid_hours"].iloc[-4:].tolist() == [24, 24, 23, 23]
    assert daily[PM25].iloc[-4:-2].tolist() == [25, 25.01]
    assert daily["exceedance_25"].dropna().tolist() == [False, True]
    assert daily.loc[~daily["is_valid"], [PM25, "exceedance_25"]].isna().all().all()
    assert quality["valid_days"] == 2
    assert quality["absent_hour_slots"] == 25 * 24 + 1
    assert quality["duplicated_hour_slots"] == 1
    assert quality["duplicate_rows"] == 2
    assert "2020-02-29" in quality["invalid_dates"]


def test_hourly_anomalies_are_counted():
    hourly = pd.DataFrame({
        "city": "Skopje",
        "timestamp": pd.to_datetime([
            "2023-01-01 00:00", "2023-01-01 01:00", "2023-01-01 02:00", "2023-01-01 03:15",
            "2023-02-01 00:00", None,
        ], utc=True),
        PM25: [5, -2, np.inf, 5, 5, 5],
    })
    daily, quality = aggregate_daily(
        hourly, pd.Period("2023-01"), "Skopje", "2023-2025", "validated_reanalysis", 25,
    )
    assert quality["negative_rows"] == quality["nonfinite_rows"] == quality["off_hour_rows"] == 1
    assert quality["out_of_range_or_nat_rows"] == 2
    assert daily.loc[0, "valid_hours"] == 1
    assert not daily["is_valid"].any()


def test_float32_source_mean_preserves_strict_threshold():
    time = pd.date_range("2020-01-01", periods=48, freq="h", tz="UTC")
    values = np.full(48, 25, dtype="float32")
    values[-1] = np.nextafter(np.float32(25), np.float32(np.inf))
    hourly = pd.DataFrame({"city": "Sarajevo", "timestamp": time, PM25: values})
    daily, _ = aggregate_daily(
        hourly, pd.Period("2020-01"), "Sarajevo", "2020-2022", "validated_reanalysis", 25,
    )
    assert daily["exceedance_25"].iloc[:2].tolist() == [False, True]


def _grid(year, units="µg/m3", mark_nearest_missing=False):
    values = np.full((744, 1, 2, 2), 26, dtype="float32")
    values[:, :, 0, 0] = np.nan if mark_nearest_missing else 29
    return xr.Dataset(
        {"pm2p5_conc": (("time", "level", "latitude", "longitude"), values, {"units": units})},
        coords={
            "time": pd.date_range(f"{year}-01-01", periods=744, freq="h"),
            "level": [0], "latitude": [43.85, 43.95], "longitude": [18.45, 18.35],
        },
    )


def test_extraction_rejects_unexpected_units(tmp_path):
    source = tmp_path / "input.nc"
    _grid(2020, units="ppb").to_netcdf(source, engine="netcdf4")
    with pytest.raises(ValueError, match="Unexpected PM2.5 units"):
        extract_month(source, CONFIG["cams"], CONFIG["cities"])


def test_extraction_reads_ads_subset_netcdf_and_checks_product(tmp_path):
    source = tmp_path / "input.nc"
    subset = _grid(2020).isel(level=0, drop=True).rename({
        "pm2p5_conc": "pm2p5", "latitude": "lat", "longitude": "lon",
    })
    subset.attrs["Title"] = "CAMS European air quality validated reanalysis"
    subset.to_netcdf(source, engine="netcdf4")
    cities = {"Sarajevo": CONFIG["cities"]["Sarajevo"]}
    frame, _, files = extract_month(source, CONFIG["cams"], cities, reanalysis_type="validated_reanalysis")
    assert len(frame) == 744
    assert files[0]["field"] == "pm2p5"
    assert "validated reanalysis" in files[0]["product_title"]
    with pytest.raises(ValueError, match="request selected interim_reanalysis"):
        extract_month(source, CONFIG["cams"], cities, reanalysis_type="interim_reanalysis")


def test_legacy_time_uses_explicit_origin(tmp_path):
    source = tmp_path / "legacy.nc"
    dataset = _grid(2020).assign_coords(time=np.arange(744))
    dataset.time.attrs = {"units": "hours", "long_name": "ANALYSIS time from 20200101"}
    dataset.to_netcdf(source, engine="netcdf4")
    hourly, _, _ = extract_month(source, CONFIG["cams"], {"Sarajevo": CONFIG["cities"]["Sarajevo"]})
    assert hourly["timestamp"].iloc[-1].isoformat() == "2020-01-31T23:00:00+00:00"


def test_preflight_resumes_from_cache_and_uses_same_cell(monkeypatch, tmp_path):
    first = tmp_path / "first.nc"
    second = tmp_path / "second.nc"
    archive_path = tmp_path / "second.zip"
    _grid(2020, mark_nearest_missing=True).to_netcdf(first, engine="netcdf4")
    _grid(2025).to_netcdf(second, engine="netcdf4")
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.write(second, "nested/ensemble.nc")

    calls = []

    class ExampleClient:
        def retrieve(self, dataset, request, target):
            year = request["year"][0]
            calls.append(year)
            if year == "2025" and calls.count("2025") == 1:
                Path(target).write_text("partial")
                raise ConnectionError
            shutil.copyfile(first if year == "2020" else archive_path, target)

    monkeypatch.setattr(cli, "ads_client", lambda url: ExampleClient())
    assert cli.run_preflight(tmp_path, CONFIG) == 1
    assert list(tmp_path.rglob("*.part")) == []
    assert cli.run_preflight(tmp_path, CONFIG) == 0
    assert calls == ["2020", "2025", "2025"]

    manifest = json.loads((tmp_path / "data/manifest.json").read_text())["preflight"]
    assert manifest["status"] == "passed"
    validated, interim = (manifest["runs"][key] for key in ["2020-01", "2025-01"])
    assert validated["grid_cells"] == interim["grid_cells"]
    assert validated["grid_cells"]["Sarajevo"]["longitude"] == 18.35
    assert interim["files"][0]["name"] == "nested/ensemble.nc"
    assert interim["quality"]["valid_days"] == 31
    preview = pd.read_csv(tmp_path / interim["daily_preview_path"])
    assert preview[PM25].tolist() == [26] * 31
    assert preview["exceedance_25"].all()
