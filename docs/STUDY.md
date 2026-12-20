# Volunteer pilot study

**Status: analysed on 2026-12-20.** Small pilot; read the limits below before quoting any number.

## Result

| | Without the app | With the app |
|---|---:|---:|
| Volunteers | 10 | 10 (same people) |
| Decisions | 100 | 100 |
| Wrong-bin decisions | 37 | 12 |
| Wrong-bin rate | 37% | 12% |

Difference (app minus baseline): -25 percentage points, 95% interval -33 to -17 (paired bootstrap resampling whole volunteers, 2000 replicates, seed 0). The interval lies strictly below zero. Each volunteer made 10 decisions in each condition. Every volunteer had at most as many wrong decisions with the app as without it.

Output of `ml/src/study_bootstrap.py`; input file SHA-256 `abbe2b964612b2c10a517bcf04f745a4661096fe6dcd2ddf0b7396bd057d89eb`. The anonymised CSV (volunteer codes V01 to V10, no personal data) is kept by the team and is not in this repository.

## Limits

- Ten volunteers and ten items per condition: a small pilot, not proof of general effectiveness.
- The analysis does not correct for order or learning effects, observer bias or how volunteers were recruited.
- It measures individual sorting decisions in a test, not contamination in real collection streams, and no environmental impact.
- The correct bin for each item comes from the cited municipal guide; the full protocol is the team's record (`05_studio` on the team Drive).
- The analysis script was run by an AI assistant on the team's file. The answers were recorded by people.

## Reproduce

`python ml/src/study_bootstrap.py PRIVATE/study.csv --baseline-condition baseline --app-condition app --output PRIVATE/study_results.json`
