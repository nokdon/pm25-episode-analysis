# Cold, Calm and Polluted

PM2.5 episodes in Sarajevo, Skopje and Ljubljana (2020–2025). The study asks how the frequency, intensity and persistence of daily exceedances differed across cities and periods, and how exceedance probabilities were associated with weather.

The current milestone is the CAMS preflight. ADS validated the two request sizes. Both download attempts stopped at the local credential check. See the [preflight record](docs/data_preflight.md) and [grading checklist](docs/grading_checklist.md) for what has been verified and what remains.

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

## Study definitions

The city names and centre coordinates come from the supplied project specification and are fixed in [config/project.toml](config/project.toml). The CAMS ensemble median uses a 0.1° regional grid, so each selected cell represents local background concentrations at the model's resolution. The preflight chooses the closest cell by great-circle distance with a finite, nonnegative hourly value, then checks the other month against the same cell. The manifest records the retrieved cell and its distance. [ECMWF product documentation](https://confluence.ecmwf.int/spaces/CKB/pages/228864840/CAMS+Regional+European+air+quality+reanalyses+data+documentation)

Daily means use the arithmetic mean of 24 distinct valid hourly concentrations within a UTC date. All expected dates appear in the preview. Duplicated hour slots, missing hours, negative concentrations and nonfinite values reduce valid coverage. Rows with ambiguous or out-of-month times are reported in QA. Invalid days have empty daily mean and exceedance fields. The assignment defines an exceedance as a valid daily mean strictly above 25 µg/m³.

The study compares two equal three-year windows, 2020–2022 and 2023–2025, descriptively. The source plan uses validated reanalysis through 2024 and interim reanalysis in 2025. With complete coverage, each city would contribute 2,192 days and the three cities together would contribute 6,576 city-days and 157,824 city-hours.

## Source

Copernicus Atmosphere Monitoring Service (2021), *CAMS European air quality reanalyses*, ADS catalogue accessed 3 December 2026. The ADS catalogue provides CC BY 4.0 licensing and specific attribution for the Copernicus programme and ENSEMBLE product. Include both attributions when distributing derived results. [Dataset DOI](https://doi.org/10.24381/7cc0465a), [ADS citation and attribution](https://ads.atmosphere.copernicus.eu/datasets/cams-europe-air-quality-reanalyses?tab=overview), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
