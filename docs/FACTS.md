# Project facts and claims ledger

Use this file to separate verified project facts from claims that are still unmeasured. Update it only with traceable sources or completed measurements.

| Claim | Status | Evidence / next action |
|---|---|---|
| Arbiter Hacks V1 theme is Rethinking Waste | Verified from official event page | https://arbiter-hacks-v1.devpost.com/ |
| Deadline is 20 Dec 2026 at 9:00 pm PST | Verified from official event page; equivalent to 21 Dec 2026 at 06:00 in Italy (CET) | Re-check the official event page immediately before submission |
| Bin-Truth has city-specific bin advice | Implemented as cited, deterministic rules for Rieti (scoped to ASM leaflet zones), Rome, and Cambridge | `rules/municipalities/*.yaml`; human review of source interpretation and applicability remains due |
| Rome soiled cardboard goes to organic | Current implementation is based on AMA's June 2021 household guide (p. 4, p. 10); newer web pages were not readable during the check | `rules/municipalities/rome.yaml`; a team member must re-check the source and interpretation before public claims |
| Rule count | 40 cited rules in 3 cities, 72 deterministic golden cases; validator and CI checks pass on the PR branch | `scripts/validate_rules.py`, CI; these are policy-engine checks, not image-classification results |
| Team photos and labels | 339 team-collected photos (104 provisional object groups) under `data/preliminary/`; labels recorded as `VERIFIED` with a 20% independent recheck (68 labels), as confirmed by the team on 2026-12-20 | `docs/LABEL_VERIFICATION.md`; the recorded names are generic roles (`annotator_1`, `reviewer_2`), so the team keeps the real record. Photos are not packaged into the public app |
| Benchmark size | Pilot only: 26 calibration photos / 9 objects and 25 test photos / 9 objects; the planned 36 and 84 objects were not reached | `docs/PILOT_TRAINING.md` |
| Classifier performance | Pilot measured once on a frozen 25-photo test: top-1 0.24, macro-F1 0.13, calibrated coverage 0 (always abstains) | `docs/EVAL_pilot.md`, `docs/ABSTENTION_DIAGNOSIS.md`; a pilot, not a population or production claim. The deployed app does not use it to answer |
| Volunteer study | The team states on 2026-12-20 that the study was carried out. **No participant data or result is in the repository**, so no number from it may be quoted | Run `ml/src/study_bootstrap.py` on the real anonymised CSV and publish the output in `docs/STUDY.md`; until then write only "a small study was carried out; results not yet analysed" |
| Waste contamination avoided / environmental impact | Not measured | Do not claim tonnes, diversion, or avoided contamination without real deployment/evaluation data |
| Public demo | Static GitHub Pages build at https://leopardi007aa.github.io/bin-truth/ (manual rule decisions; photo scan falls back to manual choice; no model runs) | The Pages deploy workflow succeeded on `main` (2026-12-20 12:09 UTC). The team states the app was tested; CI runs the rules, API smoke and Docker checks. No hosted API; no stable URL beyond Pages |
| Demo video | A 3:00 cut exists privately on Drive (`07_video_montato`); contents not reviewed by the assistant | Upload to YouTube/Vimeo (not private), confirm length is at most 3:00 and that it matches the claims in this file |
| City rules are universal for all addresses | False / not claimed | Rieti and Cambridge have address/service exceptions; Rome collection mode varies |

## Official event reference

Arbiter Hacks V1 official page: https://arbiter-hacks-v1.devpost.com/. The internal plan requires a public source repository, a 2–3 minute public demo video, project description, problem/measurement paragraph and theme judging weights. The working Devpost draft is being prepared in the repository; no submission has been made. Submission remains blocked on team sign-off, final source/asset review, a public video and any required public project URL. Do not represent this draft as submitted.
