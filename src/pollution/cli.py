"""Acquire, prepare and analyze the CAMS PM2.5 study."""

import argparse
import json
import logging
import tomllib
import zipfile
from functools import partial
from pathlib import Path

import pandas as pd

from .download import DownloadError, MissingCredentials, ads_client, fetch_month, preflight_requests, utc_now, write_json
from .prepare import aggregate_daily, extract_month, period_label


LOG = logging.getLogger(__name__)


def run_preflight(root, config, local_files=None):
    path = root / "data" / "manifest.json"
    previous = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    source = config["cams"]
    city = config["preflight"]["city"]
    cities = {city: config["cities"][city]}
    make_client = partial(ads_client, source["url"])
    manifest = {
        **previous,
        "source": dict(source),
        "processing": {
            "timezone": config["timezone"],
            "threshold_ug_m3": config["threshold_ug_m3"],
            "required_daily_hours": config["required_daily_hours"],
        },
        "preflight": {
            "status": "in_progress",
            "city": city,
            "city_center": {"latitude": cities[city][0], "longitude": cities[city][1]},
            "runs": dict(previous.get("preflight", {}).get("runs", {})),
        },
    }
    preflight = manifest["preflight"]
    write_json(path, manifest)
    cells = None
    for number, request in preflight_requests(config, browser_import=local_files is not None).items():
        month = pd.Period(number, freq="M")
        daily_path = root / "data" / "raw" / "preflight" / f"{number}_daily.csv"
        attempted_at = utc_now()
        try:
            entry = fetch_month(
                root, request, preflight["runs"].get(number, {}), make_client,
                (local_files or {}).get(number),
            )
        except (DownloadError, OSError) as error:
            message = str(error) if isinstance(error, DownloadError) else f"Cache I/O failed ({type(error).__name__})."
            entry = {
                **request,
                "status": "blocked" if isinstance(error, MissingCredentials) else "failed",
                "error": message,
            }
            LOG.error("%s: %s", number, message)
            daily_path.unlink(missing_ok=True)
        else:
            try:
                hourly, cells, files = extract_month(
                    root / entry["path"], source, cities, cells, reanalysis_type=entry["reanalysis_type"],
                )
                daily, quality = aggregate_daily(
                    hourly, month, city, period_label(config, month), entry["reanalysis_type"],
                    config["threshold_ug_m3"], config["required_daily_hours"],
                )
                passed = (
                    quality["valid_days"] == quality["expected_days"]
                    and not quality["out_of_range_or_nat_rows"]
                    and not quality["off_hour_rows"]
                )
                daily_path.parent.mkdir(parents=True, exist_ok=True)
                daily.to_csv(daily_path, index=False)
                entry.update({
                    "qa_status": "passed" if passed else "failed",
                    "files": files,
                    "grid_cells": cells,
                    "quality": quality,
                    "daily_preview_path": str(daily_path.relative_to(root)),
                })
                LOG.info("%s: %s of %s daily rows valid", number, quality["valid_days"], len(daily))
            except (ValueError, DownloadError, OSError, zipfile.BadZipFile) as error:
                entry.update(qa_status="failed", error=str(error))
                daily_path.unlink(missing_ok=True)
                LOG.error("%s: data inspection failed: %s", number, error)
        entry["attempted_at_utc"] = attempted_at
        preflight["runs"][number] = entry
        write_json(path, manifest)

    statuses = [preflight["runs"][month] for month in config["preflight"]["months"]]
    passed = all(entry.get("qa_status") == "passed" for entry in statuses)
    if passed:
        preflight["status"] = "passed"
    elif any(entry["status"] == "blocked" for entry in statuses):
        preflight["status"] = "blocked"
    else:
        preflight["status"] = "failed"
    write_json(path, manifest)
    LOG.info("Preflight %s. See %s", preflight["status"], path)
    return 0 if passed else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Project root with config/project.toml")
    commands = parser.add_subparsers(dest="command", required=True)
    preflight = commands.add_parser("preflight", help="Check both January CAMS assets")
    preflight.add_argument(
        "--from-files", type=Path, nargs=2, metavar=("JAN_2020", "JAN_2025"),
        help="Inspect two browser downloads instead of requesting them through the ADS API",
    )
    commands.add_parser("show-requests", help="Show the two official ADS selections")
    acquire = commands.add_parser("acquire-cams", help="Download and cache the CAMS months")
    acquire.add_argument("--workers", type=int, choices=range(1, 5), default=1,
                         help="Maximum number of monthly downloads in flight")
    for name in ("prepare", "analyze", "acquire-weather", "extras"):
        commands.add_parser(name)
    args = parser.parse_args(argv)
    config = tomllib.loads((args.root / "config" / "project.toml").read_text(encoding="utf-8"))
    if args.command == "show-requests":
        print(json.dumps(preflight_requests(config), indent=2))
        return 0
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if args.command == "preflight":
        local_files = dict(zip(config["preflight"]["months"], args.from_files)) if args.from_files else None
        if local_files and any(not path.is_file() for path in local_files.values()):
            parser.error("Both paths supplied to --from-files must be existing files.")
        return run_preflight(args.root, config, local_files)
    from .pipeline import COMMANDS

    try:
        options = {"workers": args.workers} if args.command == "acquire-cams" else {}
        COMMANDS[args.command](args.root, config, **options)
    except (ValueError, DownloadError, OSError) as error:
        LOG.error("%s", error)
        return 1
    return 0
