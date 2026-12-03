"""Serve local processed tables as JSON."""

import json
import tomllib
from pathlib import Path

import pandas as pd
from fastapi import FastAPI, HTTPException


def create_app(root=None):
    root = Path.cwd() if root is None else Path(root)
    config = tomllib.loads((root / "config/project.toml").read_text(encoding="utf-8"))
    cities = list(config["cities"])
    periods = list(config["periods"])
    processed = root / "data/processed"
    service = FastAPI(title="Daily PM2.5 exceedances", description=config["title"])

    def table(filename):
        try:
            return pd.read_csv(processed / filename, dtype={"period": "string"})
        except (FileNotFoundError, pd.errors.EmptyDataError, pd.errors.ParserError):
            raise HTTPException(503, f"{filename} is unavailable. Generate the processed data first.") from None

    def validate(period, city=None):
        if period not in periods:
            raise HTTPException(422, f"Choose a period from {', '.join(periods)}.")
        if city is not None and city not in cities:
            raise HTTPException(422, f"Choose a city from {', '.join(cities)}.")

    def records(frame):
        return json.loads(frame.to_json(orient="records", double_precision=15))

    @service.get("/health")
    async def health():
        annual = table("annual_summary.csv")
        period = table("period_summary.csv")
        return {
            "status": "ready",
            "cities": cities,
            "periods": periods,
            "expected_city_days": int(annual["expected_days"].sum()),
            "valid_city_days": int(annual["valid_days"].sum()),
            "missing_city_days": int(annual["missing_days"].sum()),
            "reanalysis_types": sorted(annual["reanalysis_type"].unique()),
            "city_periods": len(period),
        }

    @service.get("/stats")
    async def stats(city: str, period: str):
        validate(period, city)
        summary = table("period_summary.csv")
        annual = table("annual_summary.csv")
        matches = records(summary.loc[summary["city"].eq(city) & summary["period"].eq(period)])
        if len(matches) != 1:
            raise HTTPException(503, "The selected city and period summary is unavailable or ambiguous.")
        return {
            **matches[0],
            "annual": records(annual.loc[annual["city"].eq(city) & annual["period"].eq(period)].sort_values("year")),
        }

    @service.get("/compare")
    async def compare(period: str):
        validate(period)
        summary = table("period_summary.csv")
        return {"period": period, "cities": records(summary.loc[summary["period"].eq(period)])}

    @service.get("/episodes")
    async def episodes(city: str, period: str):
        validate(period, city)
        events = table("episodes.csv")
        return {
            "city": city, "period": period, "attribution": "episode_start_date",
            "episodes": records(events.loc[events["city"].eq(city) & events["period"].eq(period)]),
        }

    return service


app = create_app()
