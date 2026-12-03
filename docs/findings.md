# PM2.5 findings in Sarajevo, Skopje and Ljubljana

From 2020–2022 to 2023–2025, exceedance days became less frequent in Sarajevo and Skopje and held steady in Ljubljana. Exceedance-day concentrations and next-day persistence increased in all three cities. The analysis covers 6,576 complete city-days with daily CAMS PM2.5 and matched ERA5 weather. CAMS uses validated reanalysis through 2024 and interim reanalysis in 2025. [Data quality](../data/processed/data_quality.json) · [Methods](methods.md)

## Frequency, intensity and persistence

An exceedance is a UTC daily mean strictly above 25 µg/m³. Concentrations in the table average each year's mean on exceedance days. Persistence is the proportion of exceedance days followed by another exceedance among days with an eligible next day. [Period summary](../data/processed/period_summary.csv) · [Episode summary](../data/processed/episode_summary.csv)

| City | Mean exceedance days per year | Exceedance-day PM2.5 (µg/m³) | Next-day persistence |
|---|---:|---:|---:|
| Sarajevo | 96.0 → 84.3 | 35.6 → 38.7 | 77.4% → 80.2% |
| Skopje | 107.7 → 82.3 | 40.7 → 42.8 | 78.6% → 81.4% |
| Ljubljana | 65.7 → 65.7 | 32.8 → 38.0 | 70.6% → 76.0% |

Persistence rose in all three cities. Median episode duration increased from 3 to 4 days in Sarajevo and from 3.5 to 4 days in Skopje, and stayed at 3 days in Ljubljana. Episode duration summarises complete runs, while persistence describes transitions from one eligible day to the next. [Episode summary](../data/processed/episode_summary.csv)

December–February exceedance rates rose from 57.9% to 62.0% in Sarajevo, 66.4% to 71.6% in Skopje and 46.5% to 55.4% in Ljubljana. June–August rates ranged from 0% to 2.5%. In the 2020–2023 winters, cold and calm days had higher exceedance rates than days meeting neither condition in Sarajevo (50/55 versus 33/100), Skopje (70/74 versus 63/92) and Ljubljana (67/96 versus 29/93). The cold and calm cutoffs are each city's lower quartiles of temperature and wind through 2023. Autumn rates of 100% in Sarajevo and Skopje came from just 10 and 12 cold, calm days, respectively. Weather and exceedances both follow seasonal patterns, so shared seasonality can contribute to the association even within these comparisons. [Monthly rates](../data/processed/monthly_summary.csv) · [Seasonal weather comparisons](../data/processed/weather_rates.csv)

## Retrospective model evaluation

Both logistic models trained on 4,383 city-days from 2020–2023. The extended model added same-day ERA5 temperature, wind speed and precipitation to the city and month baseline. Weather improved average precision and lowered the Brier score in both held-out years. The results describe predictive associations in the gridded reanalysis data. [Model evaluation](../outputs/metrics/model_evaluation.csv)

| Holdout | City-days with exceedance | Average precision, baseline → weather | Brier score, baseline → weather |
|---|---:|---:|---:|
| 2024 validated | 264 / 1,098 (24.0%) | 0.6122 → 0.8285 | 0.1191 → 0.0866 |
| 2025 interim | 218 / 1,095 (19.9%) | 0.6957 → 0.8721 | 0.0947 → 0.0693 |

Both metrics improved in all six city-year comparisons using the same fitted models. [City-level evaluation](../outputs/metrics/model_evaluation_by_city.csv)

| Holdout | City | City-days with exceedance | Average precision, baseline → weather | Brier score, baseline → weather |
|---|---|---:|---:|---:|
| 2024 | Sarajevo | 101 / 366 | 0.5666 → 0.8058 | 0.1425 → 0.0996 |
| 2024 | Skopje | 88 / 366 | 0.6522 → 0.8709 | 0.1118 → 0.0832 |
| 2024 | Ljubljana | 75 / 366 | 0.6168 → 0.8278 | 0.1030 → 0.0769 |
| 2025 | Sarajevo | 87 / 365 | 0.6706 → 0.8915 | 0.0989 → 0.0684 |
| 2025 | Skopje | 77 / 365 | 0.8273 → 0.9286 | 0.0908 → 0.0712 |
| 2025 | Ljubljana | 54 / 365 | 0.4113 → 0.7420 | 0.0943 → 0.0682 |

The primary paired circular block bootstrap used 14-day calendar blocks, 1,000 replicates per year and seed 2026. A positive Brier improvement means a reduction in squared probability error. [Bootstrap results](../outputs/metrics/model_bootstrap.csv)

| Holdout | Average precision gain (95% CI) | Brier score reduction (95% CI) |
|---|---:|---:|
| 2024 validated | +0.2163 [0.1398, 0.2717] | +0.0325 [0.0140, 0.0508] |
| 2025 interim | +0.1764 [0.1060, 0.2461] | +0.0254 [0.0098, 0.0433] |

These intervals quantify holdout sampling uncertainty conditional on the fitted models. With 7- and 30-day blocks, the 95% intervals also lie above zero for both metrics in both years. [Bootstrap methods](methods.md#paired-calendar-block-bootstrap)

## Robustness checks

Mean annual exceedance rates fell in all three cities at 15 µg/m³. At 35 µg/m³ they rose in Sarajevo (10.59% → 11.59%) and Ljubljana (5.38% → 9.30%) and fell in Skopje (16.60% → 14.23%). Using validated years alone to compare 2020–2022 with 2023–2024 at 25 µg/m³, rates still fell in Sarajevo (26.28% → 22.70%) and Skopje (29.47% → 23.25%), and Ljubljana's rate rose from 17.98% to 19.56%. Exceedance-day concentrations still rose in all three cities. [Sensitivity table](../data/processed/robustness_summary.csv)

## Generated figures

- [Annual exceedance days](../outputs/figures/annual_exceedance_days.png) and [mean annual exceedance days by period](../outputs/figures/period_exceedance_days.png)
- [Exceedance-day concentrations by period](../outputs/figures/period_exceedance_concentration.png) and [monthly exceedance heatmap](../outputs/figures/monthly_exceedance_heatmap.png)
- [Next-day persistence](../outputs/figures/episode_persistence.png) and [seasonal cold and calm comparisons](../outputs/figures/cold_calm_by_season.png)
- [Held-out Average Precision and Brier score](../outputs/figures/model_evaluation.pdf)
