# Cold, Calm and Polluted

PM2.5 episodes in Sarajevo, Skopje and Ljubljana (2020–2025). The study asks how the frequency, intensity and persistence of daily exceedances differed across cities and periods, and how exceedance probabilities were associated with weather.

Both January CAMS files passed the preflight with 31 valid Sarajevo daily means each. The authenticated API honored a geographic subset around the study cities. The complete acquisition produced 72 CAMS archives and 18 ERA5 responses, with valid PM2.5 and complete weather for all 6,576 expected city-days. See the [preflight record](docs/data_preflight.md), [data quality report](data/processed/data_quality.json) and [grading checklist](docs/grading_checklist.md).

## Submission files

- [Scientific essay](submission/essay.pdf)
- [Four-slide presentation](submission/presentation.pdf) and [90-second speaking script](submission/presentation_script.md)
- [Findings and figure index](docs/findings.md)

To rebuild the PDFs after regenerating the figures, run `sh submission/build-essay.sh` with XeLaTeX and the packages and fonts listed in the script. Rebuild the presentation with `uv run --offline --locked python submission/build_presentation.py`.

## Run the preflight

1. Register or sign in to the Atmosphere Data Store. Open the CAMS dataset's Download tab and accept the product terms while signed in. [ADS product form](https://ads.atmosphere.copernicus.eu/datasets/cams-europe-air-quality-reanalyses?tab=download)
2. Copy the ADS API configuration into `~/.cdsapirc` using the signed-in API setup page. Keep the token in that local file outside the repository. [ADS API setup](https://ads.atmosphere.copernicus.eu/how-to-api)
3. Use Python 3.12 and uv from the repository root.

   ```bash
   uv sync --locked --python 3.12
   uv run --locked pollution show-requests
   uv run --locked pytest -q
   uv run --locked pollution preflight
   ```

The preflight requests January 2020 validated and January 2025 interim. It records both attempts and their QA status in [data/manifest.json](data/manifest.json), and writes one Sarajevo daily preview per successfully inspected asset to `data/raw/preflight/`. The raw assets are cached under `data/raw/cams/` and reused when the request and checksum match. Re-run the same command after resolving a failed retrieval. A nonzero exit means at least one month has yet to pass.

You can also use two files you download from the official ADS product form. Select surface level 0, ensemble median and total PM2.5 in both cases. Select validated reanalysis and January 2020 for the first file, then interim reanalysis and January 2025 for the second. Import in this order using your actual filenames.

```bash
uv run --locked pollution preflight --from-files ~/Downloads/january_2020.nc ~/Downloads/january_2025.nc
```

## Reproduce the analysis offline

Set up the locked Python 3.12 environment with `uv sync --locked --python 3.12`. The following commands use the committed daily tables and the installed environment.

```bash
uv run --offline --locked pytest -q
uv run --offline --locked pollution analyze
uv run --offline --locked pollution extras
uv run --offline --locked uvicorn pollution.api:app --host 127.0.0.1 --port 8000
```

The [model evaluation](outputs/metrics/model_evaluation.csv) includes both holdout years. The [city-level scores](outputs/metrics/model_evaluation_by_city.csv) and [paired block bootstrap](outputs/metrics/model_bootstrap.csv) use the held-out predictions, and the [comparison figure](outputs/figures/model_evaluation.pdf) is a vector PDF.

## Reproduce the source acquisition

After both months pass the preflight, run the following commands from the repository root.

```bash
uv run --locked pollution acquire-cams
uv run --locked pollution prepare
uv run --locked pollution analyze
uv run --locked pollution acquire-weather
uv run --locked pollution extras
uv run --locked uvicorn pollution.api:app --host 127.0.0.1 --port 8000
```

`acquire-cams` resumes from verified cached assets. Use `--workers 3` to keep up to three monthly downloads in flight. `prepare` writes the ignored hourly series under `data/raw/`, the daily period files and coverage report under `data/processed/`, and provenance in `data/manifest.json`. `analyze` produces the annual and period comparisons and four core figures. `acquire-weather` caches one explicitly selected ERA5 request per city and year. `extras` writes the episode, weather, sensitivity and model evaluation outputs.

With processed tables available, the local API serves Swagger at `http://127.0.0.1:8000/docs`. It reads the processed CSVs at request time. The primary queries are `/health`, `/stats?city=Sarajevo&period=2020-2022`, `/compare?period=2023-2025` and `/episodes?city=Skopje&period=2023-2025`. It returns HTTP 503 for required tables that are unavailable.

The [annual](data/processed/annual_summary.csv) and [period summaries](data/processed/period_summary.csv) report frequency and concentration. The [findings report](docs/findings.md) gathers the main results, model metrics, sensitivity checks and figures.

## Study definitions

The city names and centre coordinates come from the supplied project specification and are fixed in [config/project.toml](config/project.toml). The CAMS ensemble median uses a 0.1° regional grid, so each selected cell represents local background concentrations at the model's resolution. The preflight chooses the closest cell by great-circle distance with a finite, nonnegative hourly value, then checks the other month against the same cell. The manifest records the retrieved cell and its distance. [ECMWF product documentation](https://confluence.ecmwf.int/spaces/CKB/pages/228864840/CAMS+Regional+European+air+quality+reanalyses+data+documentation)

Daily means use the arithmetic mean of 24 distinct valid hourly concentrations within a UTC date. All expected dates appear in the preview. Duplicated hour slots, missing hours, negative concentrations and nonfinite values reduce valid coverage. Rows with ambiguous or out-of-month times are reported in QA. Invalid days have empty daily mean and exceedance fields. The assignment defines an exceedance as a valid daily mean strictly above 25 µg/m³.

The study compares two equal three-year windows, 2020–2022 and 2023–2025, descriptively. The source plan uses validated reanalysis through 2024 and interim reanalysis in 2025. With complete coverage, each city would contribute 2,192 days and the three cities together would contribute 6,576 city-days and 157,824 city-hours.

See the [methods](docs/methods.md) for the summary denominators, episode attribution, weather processing, and model evaluation.

## Sources and attribution

The PM2.5 tables and figures contain modified Copernicus Atmosphere Monitoring Service information for 2020–2025 under CC BY 4.0. CAMS ENSEMBLE contributors include Ineris, Aarhus University, MET Norway, IEK, IEP-NRI, KNMI, Météo-France, TNO, SMHI, FMI, ENEA and BSC. The project is responsible for its processing and use of the data. [Dataset DOI](https://doi.org/10.24381/7cc0465a) · [ADS citation and attribution](https://ads.atmosphere.copernicus.eu/datasets/cams-europe-air-quality-reanalyses?tab=overview) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

Weather data are derived from ERA5 reanalysis produced by ECMWF for the Copernicus Climate Change Service and accessed through Open-Meteo. The project aggregates the provider's hourly temperature, wind and precipitation to UTC days. [ECMWF ERA5](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels-timeseries?tab=overview) · [Weather data by Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api) · [Open-Meteo data licensing](https://open-meteo.com/en/licence)
