# Data acquisition and reproduction

The main [README](../README.md) explains how to reproduce results offline from the committed processed tables. Follow this guide only when regenerating the underlying CAMS and ERA5 data from their sources.

## Set up ADS

1. Register or sign in to [Atmosphere Data Store](https://ads.atmosphere.copernicus.eu/).
2. Open the [CAMS product download form](https://ads.atmosphere.copernicus.eu/datasets/cams-europe-air-quality-reanalyses?tab=download) and accept its terms while signed in.
3. Copy the ADS API configuration from the [API setup page](https://ads.atmosphere.copernicus.eu/how-to-api) into `~/.cdsapirc` in the environment performing retrieval. Never commit or share the token.
4. Set up Python 3.12 using uv from the repository root:

```bash
uv sync --locked --python 3.12
uv run --locked pollution show-requests
uv run --locked pytest -q
uv run --locked pollution preflight
```

The preflight requests January 2020 validated and January 2025 interim. It records both source attempts and QA status in [the manifest](../data/manifest.json), writes a Sarajevo daily preview per successfully inspected asset to `data/raw/preflight/` and caches monthly assets in `data/raw/cams/`. Cached assets are reused when the request and checksum match. Re-run after resolving a failed retrieval; a nonzero exit indicates at least one month has not passed.

Alternatively, download the two corresponding files manually from the official ADS product form (total PM₂.₅, surface level 0, ensemble median; validated January 2020 and interim January 2025) and import them in that order:

```bash
uv run --locked pollution preflight --from-files ~/Downloads/january_2020.nc ~/Downloads/january_2025.nc
```

See the [real preflight record](data_preflight.md) for verified geographic subsetting, grid selection, transfer sizes, source formats and QA results.

## Full acquisition

After both preflight months pass:

```bash
uv run --locked pollution acquire-cams --workers 3
uv run --locked pollution prepare
uv run --locked pollution analyze
uv run --locked pollution acquire-weather
uv run --locked pollution extras
```

`acquire-cams` resumes from verified cached assets; `--workers 3` allows up to three monthly downloads in flight. `prepare` writes the ignored hourly series under `data/raw/`, the daily period files and coverage report under `data/processed/`, and provenance in `data/manifest.json`. `acquire-weather` caches an explicitly selected ERA5 request per city and year. `analyze` produces annual and period comparisons; `extras` produces episode, weather, sensitivity and model evaluation outputs.

The project uses the nearest fixed CAMS grid cells, daily means requiring 24 distinct valid UTC hourly values, and validated 2020–2024 data plus interim 2025. A daily exceedance means a valid mean strictly above 25 µg/m³. See [methods](methods.md) for definitions and statistical details.

Do not commit raw archives or credentials. Verify the regenerated coverage against the expected 6,576 city-days and 157,824 city-hours, review [the quality report](../data/processed/data_quality.json), and use the offline commands in the README to reproduce analysis and API outputs.
