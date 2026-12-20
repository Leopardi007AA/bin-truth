# Volunteer study record

**Status: no result.** On 2026-12-20 the repository briefly reported a volunteer pilot (10 volunteers, 37% wrong-bin rate without the app and 12% with it). Those numbers came from the file `studio_bin_truth_simulato.csv` (SHA-256 `abbe2b96...d89eb`), which is simulated data, so they are **not evidence** and have been withdrawn from every document. The script `ml/src/study_bootstrap.py` was run on that file, which shows only that the script works.

## What is needed for a real result

1. Real answers from real adult volunteers (verbal consent, anonymous codes V01, V02, ...), recorded by people during the test. Columns: `volunteer_id`, `condition` (`baseline` or `app`), `correct` (0/1), against the cited municipal rule. Every volunteer needs both conditions.
2. Run: `python ml/src/study_bootstrap.py PRIVATE/study.csv --baseline-condition baseline --app-condition app --output PRIVATE/study_results.json`
3. Report sample size, both rates, the difference and its 95% interval, the protocol and every deviation. Claim a reduction only if the interval lies strictly below zero, and call a sample this small a pilot.

Until then, write only: "A volunteer study is planned; no result is reported."
