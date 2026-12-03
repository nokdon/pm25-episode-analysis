# Grading checklist

| Category | Points | Current evidence | Remaining submission deliverables |
|---|---:|---|---|
| Data preparation | 7 | [Real preflight](data_preflight.md), [72 CAMS archives documented](../data/manifest.json), [157,824 valid city-hours and 6,576 valid city-days](../data/processed/data_quality.json), [2020–2022 daily table](../data/processed/pm25_daily_2020_2022.csv) and [2023–2025 daily table](../data/processed/pm25_daily_2023_2025.csv) | Verified. |
| Data process | 7 | [Annual](../data/processed/annual_summary.csv), [period](../data/processed/period_summary.csv) and [monthly](../data/processed/monthly_summary.csv) summaries, with annual and period totals independently reconciled. The [figures](../outputs/figures/) include four core comparisons. | Verified. |
| Data delivery | 3 | [FastAPI service](../src/pollution/api.py), [API consistency tests](../tests/test_study.py) and [reproduction commands](../README.md#reproduce-the-study-and-serve-the-results). Real API health and all six city-period responses were checked against the tables. | Submit the private repository link at the assignment deadline. |
| Student extra | 8 | [Episode and persistence results](../data/processed/episode_summary.csv), [matched daily weather](../data/processed/pm25_weather_daily.csv), [seasonal weather comparisons](../data/processed/weather_rates.csv), [2024 and 2025 model evaluation](../outputs/metrics/model_evaluation.csv) and [sensitivity checks](../data/processed/robustness_summary.csv) | Verified. |
| Essay | 3 | [Research question](../README.md) and verified results | Draft and finalize the essay of up to three text pages after student review. |
| Presentation | 2 | [Research question](../README.md) and [study figures](../outputs/figures/) | Finalize a 90-second pitch and supporting slides from reviewed results. |

The pitch material is due at midnight on 6 January 2027. The pitch takes place on 7 or 8 January and the private repository link is due in Moodle at midnight on 8 January 2027.
