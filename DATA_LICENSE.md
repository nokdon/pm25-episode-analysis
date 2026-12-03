# Data licensing and attribution

This repository's [MIT License](LICENSE) applies to the original project software (including scripts and tests) and accompanying technical documentation. It does not replace the licenses of upstream datasets or third-party material. The scientific essay and presentation are not separately licensed under MIT, except for any incorporated material that has its own applicable license.

## CAMS PM₂.₅

The processed PM₂.₅ tables and resulting figures contain modified Copernicus Atmosphere Monitoring Service information (2020–2025). The source is **CAMS European air quality reanalyses**, made available through the Atmosphere Data Store under CC BY 4.0.

- Dataset DOI: [10.24381/7cc0465a](https://doi.org/10.24381/7cc0465a)
- [Product catalogue, citation and attribution](https://ads.atmosphere.copernicus.eu/datasets/cams-europe-air-quality-reanalyses?tab=overview)
- [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

CAMS ENSEMBLE contributors include Ineris, Aarhus University, MET Norway, IEK, IEP-NRI, KNMI, Météo-France, TNO, SMHI, FMI, ENEA and BSC. The project is responsible for its own processing and use of the data. Transformations include geographic grid-cell extraction, hourly-to-daily aggregation, exceedance and episode calculations, statistical summaries and visualizations.

## ERA5 weather

Weather data are derived from ERA5 reanalysis produced by ECMWF for the Copernicus Climate Change Service and accessed through Open-Meteo's Historical Weather API.

- [ERA5 time-series dataset](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels-timeseries?tab=overview)
- [Weather data by Open-Meteo](https://open-meteo.com/)
- [Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api)
- [Open-Meteo data licensing (CC BY 4.0)](https://open-meteo.com/en/licence)
- [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

The project's transformations include extracting city-level weather values, aggregating to UTC days, joining to CAMS records, forming derived weather groups and fitting statistical models.

## Reuse

When redistributing source-derived CSVs, figures or embedded data, retain the applicable attribution, link to the relevant license, and indicate any further changes. This document does not impose additional restrictions on reuse that the provider licenses already permit. The original data and provider materials remain subject to their own terms.

The project is independent and is not endorsed by Copernicus, ECMWF or Open-Meteo. The source manifest records the requests, selected grid cells and processing provenance.
