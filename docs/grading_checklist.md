# Grading checklist

| Category | Points | Current evidence | Remaining submission deliverables |
|---|---:|---|---|
| Data preparation | 7 | [Configuration](../config/project.toml), [preflight record](data_preflight.md), [request manifest](../data/manifest.json), [ingestion](../src/pollution/prepare.py), [synthetic tests](../tests/test_preflight.py) | Pass both real preflight runs. Acquire the full source and verify the hourly series, both period CSVs, annual counts and actual coverage. |
| Data process | 7 | Primary threshold and periods documented in the [README](../README.md#study-definitions) | Produce annual and period summaries, check denominators and reconciliation, and generate the four core figures. |
| Data delivery | 3 | Locked environment and verified setup commands in the [README](../README.md#run-the-preflight) | Deliver and test the FastAPI endpoints against real processed tables. Prepare the private repository for submission. |
| Student extra | 8 | Same UTC dates specified for the study | Verify ERA5 weather, episodes and persistence. Compare chronological classification models and run threshold and interim-product sensitivity checks. |
| Essay | 3 | Research question specified in the [README](../README.md) | Write and finalize the three-page essay from verified results after student review. |
| Presentation | 2 | Research question specified in the [README](../README.md) | Finalize a 90-second pitch and supporting slides from reviewed results. |

The pitch material is due at midnight on 6 January 2027. The pitch takes place on 7 or 8 January and the private repository link is due in Moodle at midnight on 8 January 2027.
