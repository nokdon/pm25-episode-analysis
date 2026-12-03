# Cold, Calm and Polluted

**PM₂.₅ episode analysis in Sarajevo, Skopje and Ljubljana (2020–2025)**

A reproducible study of how the frequency, intensity and persistence of daily air-pollution episodes changed between two three-year periods, and how same-day weather is associated with exceedances. Individual project for Tools of Data Science, University of Vienna (W26).

[Scientific essay](submission/essay.pdf) · [Presentation](submission/presentation.pdf) · [Full findings](docs/findings.md) · [Methods](docs/methods.md)

## Key findings

The study combines **157,824 hourly PM₂.₅ observations** with ERA5 weather to obtain **6,576 complete city-days** across three cities.

| City | Mean exceedance days per year | Mean PM₂.₅ on exceedance days (µg/m³) | Next-day persistence |
| --- | ---: | ---: | ---: |
| Sarajevo | 96.0 → 84.3 | 35.6 → 38.7 | 77.4% → 80.2% |
| Skopje | 107.7 → 82.3 | 40.7 → 42.8 | 78.6% → 81.4% |
| Ljubljana | 65.7 → 65.7 | 32.8 → 38.0 | 70.6% → 76.0% |

*2020–2022 → 2023–2025. An exceedance is a UTC daily mean strictly above 25 µg/m³. Concentrations on exceedance days give each year equal weight.*

Exceedance days became less frequent in Sarajevo and Skopje, yet exceedance-day concentrations and next-day persistence increased in all three cities. The Ljubljana frequency comparison is sensitive to excluding interim 2025 data.

## Weather and held-out classification

Adding same-day temperature, wind speed and precipitation to a city-and-month logistic regression baseline improved both metrics in every city and both held-out years.

![Held-out model evaluation comparing baseline and weather models](outputs/figures/model_evaluation.png)

| Holdout | Average precision ↑ | Brier score ↓ |
| --- | ---: | ---: |
| 2024 validated | 0.6122 → 0.8285 | 0.1191 → 0.0866 |
| 2025 interim | 0.6957 → 0.8721 | 0.0947 → 0.0693 |

The paired 14-day circular block bootstrap gives a 95% interval of **[0.1398, 0.2717]** for the 2024 average-precision improvement. All intervals for both metrics and both years favoured the weather model at 7-, 14- and 30-day block lengths. These intervals describe holdout resampling uncertainty conditional on the fitted models.

[Model evaluation](outputs/metrics/model_evaluation.csv) · [City-level scores](outputs/metrics/model_evaluation_by_city.csv) · [Bootstrap intervals](outputs/metrics/model_bootstrap.csv)

## Seasonal patterns

![Monthly PM2.5 exceedance rates in the two study periods](outputs/figures/monthly_exceedance_heatmap.png)

During December–February in 2020–2023, 50 of 55 cold and calm days in Sarajevo exceeded the threshold, compared with 33 of 100 days that met neither condition. These are associations in observationally informed reanalyses, not causal estimates.

[Weather comparisons](outputs/figures/cold_calm_by_season.png) · [Episode persistence](outputs/figures/episode_persistence.png) · [Weather data by Open-Meteo](https://open-meteo.com/)

## Study design

| Component | Method |
| --- | --- |
| Air quality | CAMS European air quality reanalysis, surface ensemble median at 0.1° |
| Weather | ERA5 via Open-Meteo, explicitly selected ERA5 model at 0.25° |
| Coverage | 2020–2025; validated CAMS through 2024, interim in 2025 |
| Preparation | Nearest fixed grid cell per city; daily means require 24 distinct valid UTC hours |
| Comparison | Two equal three-year windows, annual and period summaries, multi-day episodes |
| Modelling | Logistic regression, trained on 2020–2023 and evaluated separately in 2024 and 2025 |
| Uncertainty | Paired calendar-block bootstrap; threshold and interim-product sensitivity |

The spatial resolution represents gridded background conditions rather than street-level measurements. Same-day reanalysis covariates support retrospective classification, not a real-time forecast. Read the [detailed methods](docs/methods.md) and [limitations and robustness results](docs/findings.md).

## Reproduce the analysis

The processed datasets are committed, so **no ADS credentials or raw downloads are needed** to regenerate the analysis after setting up the dependencies.

```bash
uv sync --locked --python 3.12
uv run --offline --locked pytest -q
uv run --offline --locked pollution analyze
uv run --offline --locked pollution extras
```

Start the local FastAPI query interface:

```bash
uv run --offline --locked uvicorn pollution.api:app --host 127.0.0.1 --port 8000
```

Open [Swagger documentation](http://127.0.0.1:8000/docs) while the service is running. Example queries:

- `/stats?city=Sarajevo&period=2020-2022`
- `/compare?period=2023-2025`
- `/episodes?city=Skopje&period=2023-2025`

To regenerate the source datasets from CAMS and ERA5, follow the [data acquisition guide](docs/data_acquisition.md) and [preflight record](docs/data_preflight.md).

## Project artifacts

| Directory | Contents |
| --- | --- |
| [`src/pollution/`](src/pollution/) | Acquisition, preparation, analysis, modelling, visualization and API |
| [`tests/`](tests/) | Ingestion, study and statistical evaluation tests |
| [`data/processed/`](data/processed/) | Daily datasets, summaries, episode and weather tables |
| [`outputs/figures/`](outputs/figures/) | Reproducible research figures |
| [`outputs/metrics/`](outputs/metrics/) | Held-out predictions, model evaluation and bootstrap |
| [`docs/`](docs/) | Methods, findings, provenance and quality checks |
| [`submission/`](submission/) | Essay, presentation, speaking script and build sources |

The full source provenance is recorded in [the data manifest](data/manifest.json), including 72 CAMS archives and 18 ERA5 responses. The [data quality report](data/processed/data_quality.json) documents complete coverage. Raw archives and credentials are excluded from Git.

To rebuild the essay, run `sh submission/build-essay.sh` (XeLaTeX and required fonts/packages). Rebuild the slides with `uv run --offline --locked python submission/build_presentation.py`.

## License and data attribution

The original software and accompanying technical documentation are licensed under the [MIT License](LICENSE). Third-party data and derived data products retain the applicable source licensing and attribution terms; see [Data licensing and attribution](DATA_LICENSE.md).

- Contains modified Copernicus Atmosphere Monitoring Service information (2020–2025). [CAMS dataset DOI](https://doi.org/10.24381/7cc0465a) · [CAMS citation and attribution](https://ads.atmosphere.copernicus.eu/datasets/cams-europe-air-quality-reanalyses?tab=overview).
- Contains modified ERA5 reanalysis information produced by ECMWF for the Copernicus Climate Change Service, accessed through [Open-Meteo](https://open-meteo.com/). [ERA5 dataset](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels-timeseries?tab=overview) · [Open-Meteo licensing](https://open-meteo.com/en/licence).

The research is independent; the data providers do not endorse the analysis.
