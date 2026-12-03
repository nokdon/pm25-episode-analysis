"""Build requests from the ADS form and cache completed monthly assets."""

import hashlib
import json
import logging
import os
import shutil
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import cdsapi
import pandas as pd


LOG = logging.getLogger(__name__)


class DownloadError(RuntimeError):
    """A download failure whose message is safe to record."""


class MissingCredentials(DownloadError):
    pass


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def month_entry(source, month):
    product = source["validated_type" if month.year <= source["validated_through"] else "interim_type"]
    request = {
        "variable": [source["variable"]],
        "model": [source["model"]],
        "level": [source["level"]],
        "type": [product],
        "year": [str(month.year)],
        "month": [f"{month.month:02d}"],
    }
    if "area" in source:
        request["area"] = list(source["area"])
    return {
        "dataset": source["dataset"],
        "request": request,
        "reanalysis_type": product,
        "expected_first_hour_utc": month.start_time.tz_localize("UTC").isoformat(),
        "expected_last_hour_utc": month.end_time.floor("h").tz_localize("UTC").isoformat(),
        "expected_hours": month.days_in_month * 24,
        "path": f"data/raw/cams/{month}_{product}.download",
    }


def preflight_requests(config, *, browser_import=False):
    source = dict(config["cams"])
    if browser_import:
        source.pop("area", None)
    entries = {
        number: month_entry(source, pd.Period(number, freq="M"))
        for number in config["preflight"]["months"]
    }
    if browser_import:
        for entry in entries.values():
            entry["path"] = entry["path"].removesuffix(".download") + "_browser.download"
    return entries


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, filename = tempfile.mkstemp(suffix=".part", dir=path.parent)
    temporary = Path(filename)
    try:
        with os.fdopen(descriptor, mode="w", encoding="utf-8") as handle:
            json.dump(value, handle, indent=2, allow_nan=False)
            handle.write("\n")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def storage_format(path):
    with path.open("rb") as handle:
        signature = handle.read(8)
    if signature == b"\x89HDF\r\n\x1a\n" or signature[:4] in (b"CDF\x01", b"CDF\x02", b"CDF\x05"):
        return "netcdf"
    if zipfile.is_zipfile(path):
        return "zip"
    raise DownloadError("ADS asset did not have a NetCDF or ZIP signature.")


def ads_client(url):
    # Resolve the standard local client configuration before initiating any connection.
    config = Path(os.environ.get("CDSAPI_RC", Path.home() / ".cdsapirc"))
    if not os.environ.get("CDSAPI_KEY") and not config.is_file():
        raise MissingCredentials("No CDSAPI_KEY and no local ADS credentials file (~/.cdsapirc or CDSAPI_RC).")
    try:
        return cdsapi.Client(url=url, quiet=True, progress=False, retry_max=3, timeout=60)
    except Exception as error:
        raise DownloadError(
            f"ADS client setup failed ({type(error).__name__}). Check the local ADS token and configuration."
        ) from None


def cached_month(root, entry, previous):
    path = root / entry["path"]
    same_request = all(previous.get(field) == entry[field] for field in ("dataset", "request", "path"))
    if same_request and previous.get("status") == "downloaded" and path.is_file():
        if path.stat().st_size == previous["bytes"]:
            with path.open("rb") as handle:
                checksum = hashlib.file_digest(handle, "sha256").hexdigest()
            if checksum == previous["sha256"]:
                LOG.info("Using cached %s", path.name)
                fields = ("status", "downloaded_at_utc", "format", "bytes", "sha256", "origin", "original_filename")
                return {**entry, **{key: previous[key] for key in fields if key in previous}}
    return None


def fetch_month(root, entry, previous, make_client, local_file=None):
    if local_file is None:
        cached = cached_month(root, entry, previous)
        if cached is not None:
            return cached
    path = root / entry["path"]
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(suffix=".part", dir=path.parent)
    os.close(descriptor)
    temporary = Path(temporary_name)
    try:
        if local_file is None:
            client = make_client()
            LOG.info("Requesting %s", path.name)
            try:
                client.retrieve(entry["dataset"], entry["request"], str(temporary))
            except Exception as error:
                # HTTP errors can carry signed download URLs. Record only the type and status.
                status = getattr(getattr(error, "response", None), "status_code", None)
                detail = f"HTTP {status}" if isinstance(status, int) else type(error).__name__
                raise DownloadError(f"ADS retrieval failed ({detail}).") from None
            provenance = {"origin": "ads_api"}
        else:
            shutil.copyfile(local_file, temporary)
            provenance = {"origin": "user_supplied_ads_download", "original_filename": local_file.name}
        asset_format = storage_format(temporary)
        with temporary.open("rb") as handle:
            checksum = hashlib.file_digest(handle, "sha256").hexdigest()
        temporary.replace(path)
        return {
            **entry,
            **provenance,
            "status": "downloaded",
            "downloaded_at_utc": utc_now(),
            "format": asset_format,
            "bytes": path.stat().st_size,
            "sha256": checksum,
        }
    finally:
        temporary.unlink(missing_ok=True)
