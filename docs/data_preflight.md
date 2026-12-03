# CAMS preflight record

## 3 December 2026

The official ADS collection, Download form JSON, availability constraints and retrieval process schema were checked. The public request-size endpoint returned HTTP 200 and cost `1.0` against a limit of `10.0` for each of the two selections. The availability constraints include 2020–2024 validated and 2025 interim ensemble surface total PM2.5. The checks confirmed the request selections against the public catalogue. An authenticated retrieval is still pending. [ADS collection metadata](https://ads.atmosphere.copernicus.eu/api/catalogue/v1/collections/cams-europe-air-quality-reanalyses), [Official retrieval schema](https://ads.atmosphere.copernicus.eu/api/retrieve/v1/processes/cams-europe-air-quality-reanalyses), [Product form](https://ads.atmosphere.copernicus.eu/datasets/cams-europe-air-quality-reanalyses?tab=download)

The form selections are `variable=["particulate_matter_2.5um"]`, `model=["ensemble"]`, `level=["0"]`, `month=["01"]` and the year and type shown below. `pollution show-requests` prints both complete payloads. The current public form and retrieval schema expose six fields. Geographic subsetting is unavailable through the published form. NetCDF is the documented product format, so the requests use the product's standard output. The code detects NetCDF and ZIP on disk. Live asset packaging and subsetting behaviour remain unverified. [ECMWF CAMS documentation](https://confluence.ecmwf.int/spaces/CKB/pages/228864840/CAMS+Regional+European+air+quality+reanalyses+data+documentation)

| Request | Product type | Cache filename | Expected UTC coverage | Actual |
|---|---|---|---|---|
| 2020-01 | `validated_reanalysis` | `2020-01_validated_reanalysis.download` | Jan 1 00:00–Jan 31 23:00, 744 hours | Blocked before submission |
| 2025-01 | `interim_reanalysis` | `2025-01_interim_reanalysis.download` | Jan 1 00:00–Jan 31 23:00, 744 hours | Blocked before submission |

Both real preflight attempts exited with `No CDSAPI_KEY and no local ADS credentials file (~/.cdsapirc or CDSAPI_RC).` The command returned exit code 1. No source file, actual grid coordinate, actual hourly row count, or real daily preview was obtained. The machine-readable record is [data/manifest.json](../data/manifest.json).

## Storage estimate

ECMWF documents a 700 × 420 ensemble grid for both streams in scope. At four bytes per grid value, one January field with 744 hours is about 0.875 GB uncompressed and both preflight fields total about 1.75 GB. The 72 months contain about 61.9 GB of uncompressed PM2.5 values at float32. Actual transferred bytes depend on encoding, compression and archive format. Use the two recorded download sizes and the month-by-month extraction footprint before estimating space and network requirements for the complete run. The extractor reads city series from each NetCDF file and opens one ZIP member at a time. [ECMWF grid and format documentation](https://confluence.ecmwf.int/spaces/CKB/pages/228864840/CAMS+Regional+European+air+quality+reanalyses+data+documentation)

## Gate

Set up the account, accept the product terms and configure the local API client as described in the [README](../README.md#run-the-preflight). Run `uv run --locked pollution preflight`. A passing run requires both months to have 31 valid daily rows for the same Sarajevo grid cell, with every expected hourly slot represented by one valid concentration. The manifest captures asset format and checksum, filenames, actual dimensions, coordinates, units, data type, time range, grid cell and QA counts. Units and the NetCDF time convention are still subject to inspection on the real files.

The browser import follows the same checks. In that case the product type is supplied by the user's selection on the ADS form, and the manifest records the asset as user-supplied. Keep the two product selections and dates with the downloaded files.
