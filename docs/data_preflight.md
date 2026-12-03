# CAMS preflight record

## Result on 3 December 2026

Both real ADS downloads passed. The two archives contained monthly NetCDF files with the requested surface ensemble median. The archive checksums, file metadata, exact requests and daily coverage are recorded in [data/manifest.json](../data/manifest.json).

| Month | Product title in NetCDF | ZIP bytes | UTC coverage | Valid daily means | Days above 25 µg/m³ |
|---|---|---:|---|---:|---:|
| 2020-01 | CAMS European air quality validated reanalysis | 10,204,865 | Jan 1 00:00–Jan 31 23:00 | 31 of 31 | 26 |
| 2025-01 | CAMS European air quality interim reanalysis | 10,202,670 | Jan 1 00:00–Jan 31 23:00 | 31 of 31 | 18 |

Both NetCDF members store `pm2p5` as float32 in µg/m³ with dimensions `time=744`, `lat=46` and `lon=74`. The time coordinates use the CF convention for hours since the start of the respective month. Both requests selected the same grid cell at 43.85° N, 18.45° E, 3.04 km from the Sarajevo reference point. Each cell series has 744 distinct hourly values with zero missing, nonfinite or negative values. A separate NetCDF check verified the product titles, hourly dates, all 31 daily means and the strict exceedance indicators against the CSV previews in `data/raw/preflight/`. The two January counts are preflight observations from different reanalysis streams.

## Geographic subset and storage

The public ADS form and retrieval schema list `variable`, `model`, `level`, `type`, `year` and `month`. The public request-size check returned HTTP 200 with a cost of `1.0` against a limit of `10.0` for both January selections. The requests specify `particulate_matter_2.5um`, `ensemble` and surface level `0`. [ADS product form](https://ads.atmosphere.copernicus.eu/datasets/cams-europe-air-quality-reanalyses?tab=download), [Official retrieval schema](https://ads.atmosphere.copernicus.eu/api/retrieve/v1/processes/cams-europe-air-quality-reanalyses)

The authenticated ADS API also honored `area=[46.25, 14.30, 41.75, 21.70]` in north, west, south, east order. The first subset probe returned a 10,204,865-byte archive whose grid covers Sarajevo, Skopje and Ljubljana. The original request without a bounding box offered an archive of about 852 MiB. That transfer was cancelled after the smaller geographic subset was confirmed. Both finished January files use the proven bounding box, which also applies to the full acquisition.

At 46 × 74 grid points and four bytes per hourly value, all 72 months contain about 716 MB of uncompressed PM2.5 values. The completed transfer used 721.61 MB across 72 archives. The workflow caches each monthly ZIP and extracts each member separately. [ECMWF grid and format documentation](https://confluence.ecmwf.int/spaces/CKB/pages/228864840/CAMS+Regional+European+air+quality+reanalyses+data+documentation)

## Reproduce the check

Use the [README setup](../README.md#run-the-preflight) and run `uv run --locked pollution preflight`. Successful runs write both daily previews and store the QA checks in the manifest. Earlier attempts, before the ADS account setup, stopped at the local credentials check.

The browser import follows the same checks. In that case the product type is supplied by the user's selection on the ADS form, and the manifest records the asset as user-supplied. Keep the two product selections and dates with the downloaded files.
