# Volunteer study record

**Status: the team states the study was carried out on or before 2026-12-20. No participant data and no result are in this repository.** Do not quote any figure from it until the steps below are done.

## To publish the result (about 10 minutes)

1. Put the anonymised file in a private folder (not in git). Required columns: `volunteer_id`, `condition` (`baseline` or `app`), `correct` (0/1). Every volunteer needs observations in both conditions.
2. Run: `python ml/src/study_bootstrap.py PRIVATE/study.csv --baseline-condition baseline --app-condition app --output PRIVATE/study_results.json`
3. Paste into this file: number of volunteers, trials per condition, wrong-bin rate in each condition, the difference and its 95% interval, the protocol actually followed (`05_studio/D_studio_volontari_protocollo.md` on Drive), and any deviation from it.
4. Only claim a reduction if the interval lies strictly below zero (the script says so). With a small sample, say that it is a small pilot.

Wording to use if no analysis is finished by submission: "A small volunteer study was carried out; results are not yet analysed."
