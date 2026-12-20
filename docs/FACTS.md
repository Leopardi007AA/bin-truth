# Project facts and claims ledger

Use this file to separate verified project facts from claims that are still unmeasured. Update it only with traceable sources or completed measurements.

| Claim | Status | Evidence / next action |
|---|---|---|
| Arbiter Hacks V1 theme is Rethinking Waste | Verified from official event page | https://arbiter-hacks-v1.devpost.com/ |
| Deadline is 20 Dec 2026 at 9:00 pm PST | Verified from official event page; equivalent to 21 Dec 2026 at 06:00 in Italy (CET) | Re-check the official event page immediately before submission |
| Bin-Truth has city-specific bin advice | Implemented as cited, deterministic rules for Rieti (scoped to ASM leaflet zones), Rome, and Cambridge | `rules/municipalities/*.yaml`; human review of source interpretation and applicability remains due |
| Rome soiled cardboard goes to organic | Current implementation is based on AMA's June 2021 household guide (p. 4, p. 10); newer web pages were not readable during the check | `rules/municipalities/rome.yaml`; a team member must re-check the source and interpretation before public claims |
| Rule count | 40 cited rules in 3 cities, 72 deterministic golden cases; validator and CI checks pass on the PR branch | `scripts/validate_rules.py`, CI; these are policy-engine checks, not image-classification results |
| Team photos and labels | 339 photos (104 provisional object groups); labels recorded as verified with a 20% independent recheck, as confirmed by the team on 2026-12-20 | `docs/LABEL_VERIFICATION.md`; the recorded names are generic roles, so the team keeps the real record |
| Benchmark size | Pilot only: 26 calibration and 25 test photos (9 objects each) | Planned 36 and 84 objects not reached |
| Classifier performance | Pilot measured once on a frozen 25-photo test: top-1 0.24, macro-F1 0.13, coverage 0 (always abstains) | `docs/EVAL_pilot.md`; not a population or production claim |
| Volunteer-study outcome | Not measured / no study run | Protocol and bootstrap code do not establish participant results |
| Waste contamination avoided / environmental impact | Not measured | Do not claim tonnes, diversion, or avoided contamination without real deployment/evaluation data |
| Publicly deployed app | No deployment verified | Local prototype only; do not say “app online” or give a hosted URL unless verified |
| City rules are universal for all addresses | False / not claimed | Rieti and Cambridge have address/service exceptions; Rome collection mode varies |

## Official event reference

Arbiter Hacks V1 official page: https://arbiter-hacks-v1.devpost.com/. The internal plan requires a public source repository, a 2–3 minute public demo video, project description, problem/measurement paragraph and theme judging weights. The working Devpost draft is being prepared in the repository; no submission has been made. Submission remains blocked on team sign-off, final source/asset review, a public video and any required public project URL. Do not represent this draft as submitted.
