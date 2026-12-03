# Methods

## Summary denominators

The source stores concentrations in float32. Daily means use float64 arithmetic before applying the strict threshold. For each city-year, the exceedance rate divides the count of valid daily means above 25 µg/m³ by the number of valid days. The annual conditional concentration averages the daily means on those exceedance days. A city-year with no exceedances has an undefined conditional concentration. A city-year with no valid days has an undefined rate.

The period table reports observed counts and the average of each year's observed exceedance count. It gives the number of years contributing to the mean of annual conditional concentrations. A separate pooled conditional concentration weights each exceedance day equally. The robustness table reports the primary and alternative thresholds (15, 25 and 35 µg/m³) over all years and over validated years alone. When the validated-only window is shorter, compare mean annual rates and concentrations.

## Episodes and persistence

An episode is a maximal run of valid, consecutive UTC dates whose daily means exceed 25 µg/m³. An invalid day, a date gap or a daily mean at or below 25 breaks the run. Episode count and duration statistics use the episode start date to assign year and period after detection on the full timeline. A boundary-spanning episode retains its full duration. The share of exceedance days in multi-day episodes assigns each day to its own period.

The persistence estimate divides the number of exceedance days followed by another exceedance by the number of exceedance days followed by any valid consecutive date. A pair belongs to the period of its first day. With zero eligible pairs the estimate is undefined. The marginal exceedance rate uses all valid days in the period.

## Weather

The Open-Meteo archive requests ERA5 (0.25°) explicitly, selects the nearest grid cell at the configured city point and disables elevation downscaling. The manifest stores the requested and returned coordinates, model and units. Temperature at 2 m and wind speed at 10 m are averaged over the 24 hourly UTC timestamps. Hourly precipitation is the preceding-hour total, so a day's sum takes the intervals ending between 01:00 UTC and the following 00:00 UTC. A daily variable is missing when it has fewer than 24 eligible values. The one-to-one merge checks that both tables contain every city and UTC date. [Open-Meteo historical data and units](https://open-meteo.com/en/docs/historical-weather-api), [ECMWF ERA5](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels-timeseries?tab=overview)

| City | CAMS grid centre | Distance to city reference | ERA5 grid centre |
|---|---|---:|---|
| Sarajevo | 43.85° N, 18.45° E | 3.04 km | 43.75° N, 18.50° E |
| Skopje | 41.95° N, 21.45° E | 5.57 km | 42.00° N, 21.50° E |
| Ljubljana | 46.05° N, 14.55° E | 3.50 km | 46.00° N, 14.50° E |

The cold and calm thresholds are each city's 25th percentile of temperature and wind, computed from complete weather days through 2023. Days equal to a cutoff enter the corresponding cold or calm group. The seasonal table uses fixed cutoffs for the training years, 2024 and 2025 and reports sample sizes, counts and rates for the available condition groups.

Cold weather and high PM2.5 both cluster in winter. The weather comparison groups days by season and shows the number of days in each group. Estimates from small groups are descriptive and can change substantially with a few observations. The models include calendar month to account for broad seasonal patterns, with possible residual confounding from seasonality and unmeasured conditions.

## Retrospective classification

Both logistic regressions fit the same complete cases from 2020–2023. The baseline uses one-hot city and calendar month. The extended model adds mean temperature, mean wind speed and total precipitation. It centres and scales the weather variables using training data alone. The fixed L2 penalty uses `C=1`. There is no imputation or tuning. Evaluation uses the same complete dates for both models, with 2024 validated and 2025 interim reported separately.

For a day's predictors, the intercept and weighted feature values give the log odds `η`. The fitted exceedance probability is `1 / (1 + exp(−η))`. The L2 penalty shrinks large weights by adding a cost proportional to their squared magnitudes.

Average precision summarizes precision across recall increments. It is undefined here if there are no positive test observations. The Brier score averages squared probability errors. The test table also reports prevalence and sample counts so the metrics can be interpreted with the class balance and missingness in view. Same-day reanalysis covariates support retrospective classification.

City-level scores use the same fitted models and restrict the held-out predictions to one city at a time. Pooled scores across city-days remain the primary comparison.

## Paired calendar block bootstrap

The bootstrap compares the existing paired holdout predictions separately for 2024 and 2025. Within a year, each block starts on a uniformly sampled calendar date and takes 14 consecutive dates, wrapping from the end of the year to the start as needed. Blocks are drawn with replacement and concatenated, then truncated to the original number of calendar dates. Each sampled date retains the observations and predictions for all three cities and both models. This keeps the city and model comparisons paired and preserves dependence within each block. [Circular block resampling](https://statistics.stanford.edu/technical-reports/circular-block-resampling-procedure-stationary-data)

Each year and block length uses 1,000 replicates, with reproducible random streams derived from seed 2026. Improvement is weather minus baseline for average precision and baseline minus weather for the Brier score. Positive values favour the weather model for both measures. The 95% confidence intervals use the 2.5th and 97.5th percentiles of the replicate improvements. The sensitivity checks repeat the same calculation with 7- and 30-day blocks. These intervals quantify holdout sampling uncertainty conditional on the fitted models.

Grid cells represent background conditions at the two products' distinct resolutions. Model error, missingness, seasonal covariation, source version changes and the six-year window limit interpretation. Weather and PM2.5 come from observationally informed reanalyses, so this study estimates associations.
