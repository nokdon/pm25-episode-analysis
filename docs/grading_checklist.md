# Grading checklist

| Category | Points | Current evidence | Remaining submission deliverables |
|---|---:|---|---|
| Data preparation | 7 | [Configuration](../config/project.toml), [preflight record](data_preflight.md), [manifest](../data/manifest.json), [ingestion](../src/pollution/prepare.py) and [workflow tests](../tests/test_study.py) | Pass both real preflight runs. Acquire the full source and verify the hourly series, period CSVs and actual coverage. |
| Data process | 7 | [Annual, period and monthly summaries](../src/pollution/analysis.py), [figure code](../src/pollution/figures.py) and [denominator tests](../tests/test_study.py) | Reconcile the actual annual and period totals and inspect the four generated core figures. |
| Data delivery | 3 | [FastAPI service](../src/pollution/api.py), [API consistency tests](../tests/test_study.py) and [reproduction commands](../README.md#reproduce-the-study-and-serve-the-results) | Verify API responses against real processed tables and submit the private repository link. |
| Student extra | 8 | [Episode analysis](../src/pollution/episodes.py), [ERA5 processing](../src/pollution/meteorology.py), [chronological models](../src/pollution/model.py), [sensitivity analysis](../src/pollution/analysis.py) and [methods](methods.md) | Verify actual weather coverage, episode and persistence estimates, model metrics and threshold and interim-product sensitivity. |
| Essay | 3 | Research question specified in the [README](../README.md) | Write and finalize the three-page essay from verified results after student review. |
| Presentation | 2 | Research question specified in the [README](../README.md) | Finalize a 90-second pitch and supporting slides from reviewed results. |

The pitch material is due at midnight on 6 January 2027. The pitch takes place on 7 or 8 January and the private repository link is due in Moodle at midnight on 8 January 2027.
