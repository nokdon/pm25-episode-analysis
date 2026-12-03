# PM2.5 findings in Sarajevo, Skopje and Ljubljana

From 2020–2022 to 2023–2025, exceedance days became less frequent in Sarajevo and Skopje and held steady in Ljubljana. Exceedance-day concentrations and next-day persistence increased in all three cities. The analysis covers 6,576 complete city-days with daily CAMS PM2.5 and matched ERA5 weather. CAMS uses validated reanalysis through 2024 and interim reanalysis in 2025. [Data quality](../data/processed/data_quality.json) · [Methods](methods.md)

## Frequency, intensity and persistence

An exceedance is a UTC daily mean strictly above 25 µg/m³. Concentrations in the table average each year's mean on exceedance days. Persistence is the proportion of exceedance days followed by another exceedance among days with an eligible next day. [Period summary](../data/processed/period_summary.csv) · [Episode summary](../data/processed/episode_summary.csv)

| City | Mean exceedance days per year | Exceedance-day PM2.5 (µg/m³) | Next-day persistence |
|---|---:|---:|---:|
| Sarajevo | 96.0 → 84.3 | 35.6 → 38.7 | 77.4% → 80.2% |
| Skopje | 107.7 → 82.3 | 40.7 → 42.8 | 78.6% → 81.4% |
| Ljubljana | 65.7 → 65.7 | 32.8 → 38.0 | 70.6% → 76.0% |

December–February exceedance rates rose from 57.9% to 62.0% in Sarajevo, 66.4% to 71.6% in Skopje and 46.5% to 55.4% in Ljubljana. June–August rates ranged from 0% to 2.5%. In the 2020–2023 winters, cold and calm days had higher exceedance rates than days meeting neither condition in Sarajevo (50/55 versus 33/100), Skopje (70/74 versus 63/92) and Ljubljana (67/96 versus 29/93). Cold and calm each use the city's lower quartile through 2023. [Monthly rates](../data/processed/monthly_summary.csv) · [Seasonal weather comparisons](../data/processed/weather_rates.csv)

## Retrospective model evaluation

Both logistic models trained on 4,383 city-days from 2020–2023. The extended model added same-day ERA5 temperature, wind speed and precipitation to the city and month baseline. Weather improved average precision and lowered the Brier score in both held-out years. The results describe predictive associations in the gridded reanalysis data. [Model evaluation](../outputs/metrics/model_evaluation.csv)

| Holdout | City-days with exceedance | Average precision, baseline → weather | Brier score, baseline → weather |
|---|---:|---:|---:|
| 2024 validated | 264 / 1,098 (24.0%) | 0.6122 → 0.8285 | 0.1191 → 0.0866 |
| 2025 interim | 218 / 1,095 (19.9%) | 0.6957 → 0.8721 | 0.0947 → 0.0693 |

## Robustness checks

Mean annual exceedance rates fell in all three cities at 15 µg/m³. At 35 µg/m³ they rose in Sarajevo (10.59% → 11.59%) and Ljubljana (5.38% → 9.30%) and fell in Skopje (16.60% → 14.23%). Using validated years alone to compare 2020–2022 with 2023–2024 at 25 µg/m³, rates still fell in Sarajevo (26.28% → 22.70%) and Skopje (29.47% → 23.25%), and Ljubljana's rate rose from 17.98% to 19.56%. Exceedance-day concentrations still rose in all three cities. [Sensitivity table](../data/processed/robustness_summary.csv)

## Generated figures

- [Annual exceedance days](../outputs/figures/annual_exceedance_days.png) and [mean annual exceedance days by period](../outputs/figures/period_exceedance_days.png)
- [Exceedance-day concentrations by period](../outputs/figures/period_exceedance_concentration.png) and [monthly exceedance heatmap](../outputs/figures/monthly_exceedance_heatmap.png)
- [Next-day persistence](../outputs/figures/episode_persistence.png) and [seasonal cold and calm comparisons](../outputs/figures/cold_calm_by_season.png)
