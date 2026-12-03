# Grading checklist

| Category | Points | Current evidence | Remaining submission deliverables |
|---|---:|---|---|
| Data preparation | 7 | [Real preflight](data_preflight.md), [72 CAMS archives documented](../data/manifest.json), [157,824 valid city-hours and 6,576 valid city-days](../data/processed/data_quality.json), [2020–2022 daily table](../data/processed/pm25_daily_2020_2022.csv) and [2023–2025 daily table](../data/processed/pm25_daily_2023_2025.csv) | Verified. |
| Data process | 7 | [Annual](../data/processed/annual_summary.csv), [period](../data/processed/period_summary.csv) and [monthly](../data/processed/monthly_summary.csv) summaries, with annual and period totals independently reconciled. The [figures](../outputs/figures/) include four core comparisons. | Verified. |
| Data delivery | 3 | [FastAPI service](../src/pollution/api.py), [API consistency tests](../tests/test_study.py) and [offline reproduction](../README.md#reproduce-the-analysis-offline). Real API health and all six city-period responses were checked against the tables. | Submit the private repository link at the assignment deadline. |
| Student extra | 8 | [Episode and persistence results](../data/processed/episode_summary.csv), [matched daily weather](../data/processed/pm25_weather_daily.csv), [seasonal comparisons with sample sizes](../outputs/figures/cold_calm_by_season.png), [holdout model figure](../outputs/figures/model_evaluation.pdf), [city-level scores](../outputs/metrics/model_evaluation_by_city.csv), [paired bootstrap](../outputs/metrics/model_bootstrap.csv) and [threshold and interim-data sensitivity](../data/processed/robustness_summary.csv). | Verified. |
| Essay | 3 | [Submission-ready scientific essay](../submission/essay.pdf), with the research question, methods, results, limitations, and conclusion. | Submit the PDF. |
| Presentation | 2 | [Four-slide presentation](../submission/presentation.pdf) and [timed 90-second script](../submission/presentation_script.md). | Submit the pitch material. |

The pitch material is due at midnight on 6 January 2027. The pitch takes place on 7 or 8 January and the private repository link is due in Moodle at midnight on 8 January 2027.
