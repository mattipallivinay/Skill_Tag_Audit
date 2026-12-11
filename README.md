# Job skill tag audit

An evaluation of model-generated skill tags for 50 synthetic job descriptions against the supplied 54-skill list.

| Metric | Count | Rate |
| --- | ---: | ---: |
| Tag precision | 150 correct / 200 predicted | 75.0% |
| Missed-skill rate | 27 missed / 177 required | 15.3% |

- [One-page report](skill_tag_audit.pdf) — scoring rules, three failure patterns, and a proposed fix with a validation plan.
- [Per-job labels](labels.csv) — correct, incorrect, and missing tags, with the relevant clauses and counts.
- [Scoring script](audit.py) — reproduces the labels and prints counts using Python 3.10 or newer.

To reproduce the results, use the two original CSVs from the work-sample page.

```sh
python audit.py job-descriptions-tagged.csv skill-list.csv labels_recomputed.csv
```

ChatGPT drafted the rubric and report, wrote the scoring script, and cross-checked the labels against a separate transcription of the required and optional clauses.
