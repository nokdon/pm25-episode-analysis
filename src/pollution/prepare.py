"""Extract city series from CAMS files and check complete UTC days."""

import re
import shutil
import tempfile
import unicodedata
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from .download import storage_format


PM25 = "pm25_ug_m3"


def period_label(config, month):
    return next(
        label for label, (start, end) in config["periods"].items()
        if start <= month.start_time.date() and month.end_time.date() <= end
    )


def _timestamps(coord):
    values = coord.values
    if np.issubdtype(values.dtype, np.datetime64):
        return pd.DatetimeIndex(values, tz="UTC")
    # Some regional CAMS NetCDF files put the origin in the long name.
    units = coord.attrs.get("units", "").lower()
    origin = re.search(r"time from (\d{4}-\d{2}-\d{2}|\d{8})(?!\d)", coord.attrs.get("long_name", ""), re.I)
    if units in {"hour", "hours"} and origin and np.issubdtype(values.dtype, np.number):
        return pd.Timestamp(origin[1], tz="UTC") + pd.to_timedelta(values, unit="h")
    raise ValueError(f"Unrecognized time coordinate {coord.name!r}. Check its units and reference date.")


def _field(dataset, variable, surface_level):
    matches = [name for name in (variable, "pm2p5_conc", "pm2p5") if name in dataset.data_vars]
    if len(matches) != 1:
        raise ValueError(f"Expected a single total PM2.5 variable. Found fields {list(dataset.data_vars)}.")
    field = dataset[matches[0]]
    for short, full in (("lat", "latitude"), ("lon", "longitude")):
        if short in field.dims and full not in field.coords:
            field = field.rename({short: full})
    units = field.attrs.get("units", "")
    normalized = unicodedata.normalize("NFKC", units).lower().replace("μ", "u")
    normalized = re.sub(r"[\s^{}]", "", normalized).replace("−", "-")
    if normalized not in {"ug/m3", "ugm-3", "ug/m**3", "ugm**-3"}:
        raise ValueError(f"Unexpected PM2.5 units {units!r}. Expected micrograms per cubic metre.")
    if "level" in field.coords:
        level = field["level"]
        if level.size != 1 or float(level.values.item()) != float(surface_level):
            raise ValueError("The PM2.5 field must contain only the requested surface level.")
        if "level" in field.dims:
            field = field.isel(level=0, drop=True)
    time = "time" if "time" in field.dims else "valid_time"
    expected = {time, "latitude", "longitude"}
    if set(field.dims) != expected or any(
        name not in field.coords or field[name].dims != (name,) for name in expected
    ):
        raise ValueError(f"Unexpected dimensions or coordinates in {field.name!r}: {field.dims}.")
    return field, time


def _city_series(field, time, center, fixed):
    latitudes = field.latitude.values.astype(float)
    longitudes = field.longitude.values.astype(float)
    if any(len(values) == 0 or not np.isfinite(values).all() for values in (latitudes, longitudes)):
        raise ValueError("Empty or nonfinite spatial coordinates.")
    if any(np.unique(values).size != values.size for values in (latitudes, longitudes)):
        raise ValueError("Duplicate spatial coordinates.")
    latitude, longitude = center
    if not (latitudes.min() - 0.051 <= latitude <= latitudes.max() + 0.051
            and longitudes.min() - 0.051 <= longitude <= longitudes.max() + 0.051):
        raise ValueError(f"The CAMS grid does not cover the configured city centre {center}.")
    delta_lat = np.radians(latitudes - latitude)
    delta_lon = np.radians(longitudes - longitude)
    haversine = (
        np.sin(delta_lat[:, None] / 2) ** 2
        + np.cos(np.radians(latitude)) * np.cos(np.radians(latitudes[:, None]))
        * np.sin(delta_lon / 2) ** 2
    )
    if fixed is not None:
        rows = np.flatnonzero(np.isclose(latitudes, fixed["latitude"], rtol=0, atol=1e-5))
        columns = np.flatnonzero(np.isclose(longitudes, fixed["longitude"], rtol=0, atol=1e-5))
        if len(rows) != 1 or len(columns) != 1:
            raise ValueError("Previously selected CAMS cell is missing from this grid.")
        return field.isel(latitude=rows[0], longitude=columns[0]).transpose(time).values, fixed

    for flat_index in np.argsort(haversine, axis=None, kind="stable"):
        row, column = np.unravel_index(flat_index, haversine.shape)
        values = field.isel(latitude=row, longitude=column).transpose(time).values
        if (np.isfinite(values) & (values >= 0)).any():
            return values, {
                "latitude": float(latitudes[row]),
                "longitude": float(longitudes[column]),
                "distance_km": float(2 * 6371.0088 * np.arcsin(np.sqrt(haversine[row, column]))),
            }
    raise ValueError(f"No grid cell around {center} has a finite, nonnegative PM2.5 value.")


def _netcdf_files(path):
    if storage_format(path) == "netcdf":
        yield path.name, path
        return
    with zipfile.ZipFile(path) as archive, tempfile.TemporaryDirectory(dir=path.parent) as directory:
        members = sorted(
            (member for member in archive.infolist() if Path(member.filename).suffix.lower() in {".nc", ".nc4", ".netcdf"}),
            key=lambda member: member.filename,
        )
        if not members:
            raise ValueError("The ADS ZIP contains no NetCDF files.")
        temporary = Path(directory) / "member.nc"
        for member in members:
            with archive.open(member) as source, temporary.open("wb") as target:
                shutil.copyfileobj(source, target)
            yield member.filename, temporary


def extract_month(path, source, cities, grid_cells=None, *, reanalysis_type=None):
    """Load each city's selected cell and preserve it across files and months."""
    cells = dict(grid_cells or {})
    frames, files = [], []
    for name, file in _netcdf_files(path):
        with xr.open_dataset(file, engine="netcdf4", decode_timedelta=False, cache=False) as dataset:
            field, time = _field(dataset, source["variable"], source["level"])
            timestamps = _timestamps(field[time])
            if timestamps.empty:
                raise ValueError(f"Empty time coordinate in {name}.")
            title = dataset.attrs.get("Title", dataset.attrs.get("title", ""))
            product = re.search(r"\b(validated|interim) reanalysis\b", title, re.IGNORECASE)
            if reanalysis_type and product and f"{product[1].lower()}_reanalysis" != reanalysis_type:
                raise ValueError(f"{name} describes {product[0]} but the request selected {reanalysis_type}.")
            files.append({
                "name": name,
                "variables": list(dataset.data_vars),
                "field": field.name,
                "product_title": title,
                "field_description": field.attrs.get("source"),
                "dimensions": dict(dataset.sizes),
                "coordinates": list(dataset.coords),
                "latitude_range": [float(field.latitude.min()), float(field.latitude.max())],
                "longitude_range": [float(field.longitude.min()), float(field.longitude.max())],
                "time_units": field[time].encoding.get("units", field[time].attrs.get("units")),
                "first_hour_utc": timestamps.min().isoformat(),
                "last_hour_utc": timestamps.max().isoformat(),
                "storage_dtype": str(field.encoding.get("dtype", field.dtype)),
                "decoded_dtype": str(field.dtype),
                "units": field.attrs["units"],
            })
            for city, center in cities.items():
                values, cells[city] = _city_series(field, time, center, cells.get(city))
                frames.append(pd.DataFrame({"city": city, "timestamp": timestamps, PM25: values}))
    return pd.concat(frames, ignore_index=True), cells, files


def aggregate_daily(hourly, month, city, period, product, threshold, required_hours=24):
    """Count eligible observations against the full UTC calendar of a requested month."""
    start = month.start_time.tz_localize("UTC")
    end = (month + 1).start_time.tz_localize("UTC")
    dates = pd.date_range(start, end, inclusive="left", freq="D", name="date")
    observed = hourly.loc[hourly["city"].eq(city), ["timestamp", PM25]].copy()
    observed["timestamp"] = pd.to_datetime(observed["timestamp"], utc=True)
    observed[PM25] = observed[PM25].astype("float64")
    timestamps = observed["timestamp"]
    out_of_range = (timestamps < start) | (timestamps >= end) | timestamps.isna()
    off_hour = ~out_of_range & timestamps.ne(timestamps.dt.floor("h"))
    in_range = observed.loc[~out_of_range & ~off_hour].copy()
    duplicates = in_range["timestamp"].duplicated(keep=False)
    finite = np.isfinite(in_range[PM25])
    negative = finite & in_range[PM25].lt(0)
    clean = in_range.loc[~duplicates & finite & ~negative]
    by_day = clean.groupby(clean["timestamp"].dt.normalize())[PM25].agg(["count", "mean"])
    valid_hours = by_day["count"].reindex(dates, fill_value=0)
    valid_days = valid_hours.eq(required_hours)
    means = by_day["mean"].reindex(dates).where(valid_days)
    anomaly_counts = (
        in_range.assign(duplicate=duplicates, nonfinite=~finite, negative=negative)
        .groupby(in_range["timestamp"].dt.normalize())
        .agg(
            distinct_hours=("timestamp", "nunique"),
            duplicate_rows=("duplicate", "sum"),
            nonfinite_rows=("nonfinite", "sum"),
            negative_rows=("negative", "sum"),
        )
        .reindex(dates, fill_value=0)
    )
    daily = pd.DataFrame({
        "city": city,
        "date": dates.date,
        "period": period,
        "year": dates.year,
        "month": dates.month,
        PM25: means.array,
        "valid_hours": valid_hours.array,
        "is_valid": valid_days.array,
        "exceedance_25": means.gt(threshold).astype("boolean").where(valid_days).array,
        "reanalysis_type": product,
    })
    quality = {
        "observed_rows": len(observed),
        "expected_hours": len(dates) * 24,
        "absent_hour_slots": len(dates) * 24 - in_range["timestamp"].nunique(),
        "valid_hours": int(valid_hours.sum()),
        "out_of_range_or_nat_rows": int(out_of_range.sum()),
        "off_hour_rows": int(off_hour.sum()),
        "duplicate_rows": int(duplicates.sum()),
        "duplicated_hour_slots": int(in_range.loc[duplicates, "timestamp"].nunique()),
        "nonfinite_rows": int((~finite).sum()),
        "negative_rows": int(negative.sum()),
        "expected_days": len(dates),
        "valid_days": int(valid_days.sum()),
        "invalid_dates": [day.date().isoformat() for day in dates[~valid_days]],
        "invalid_day_details": [
            {
                "date": day.date().isoformat(),
                "absent_hour_slots": 24 - int(anomaly_counts.at[day, "distinct_hours"]),
                "duplicate_rows": int(anomaly_counts.at[day, "duplicate_rows"]),
                "nonfinite_rows": int(anomaly_counts.at[day, "nonfinite_rows"]),
                "negative_rows": int(anomaly_counts.at[day, "negative_rows"]),
            }
            for day in dates[~valid_days]
        ],
    }
    return daily, quality
