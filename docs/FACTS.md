# Project facts and claims ledger

Use this file to separate verified project facts from claims that are still unmeasured. Update it only with traceable sources or completed measurements.

| Claim | Status | Evidence / next action |
|---|---|---|
| Arbiter Hacks V1 theme is Rethinking Waste | Verified from official event page | https://arbiter-hacks-v1.devpost.com/ |
| Deadline is 20 Dec 2026 at 9:00 pm PST | Verified from official event page; equivalent to 21 Dec 2026 at 06:00 in Italy (CET) | Re-check the official event page immediately before submission |
| Bin-Truth has useful city-specific bin advice | Implemented as cited, deterministic rules for Rieti (scoped to ASM leaflet zones), Rome, and Cambridge | `rules/municipalities/*.yaml`; human review of source interpretation remains due |
| Rome soiled cardboard goes to organic | Verified against AMA's June 2021 household guide (p. 4, p. 10) on 2026-12-19; newer web pages not readable | `rules/municipalities/rome.yaml`; re-check by hand |
| Rule count | 40 cited rules in 3 cities, 72 golden cases, validator and tests pass | `scripts/validate_rules.py`, CI |
| Collection is real and human-labelled | Not yet | Team reports 0 photos; do not claim dataset/model results |
| Classifier accuracy/F1/calibration/abstention performance | Not measured | No trained model or labelled benchmark exists |
| Waste-contamination avoided / environmental impact | Not measured | Do not claim tonnes, diversion, or avoided contamination without real deployment/evaluation data |
| City rules are universal for all addresses | False / not claimed | Rieti and Cambridge have address/service exceptions; Rome collection mode varies |

## Official event reference

Arbiter Hacks V1 official page: https://arbiter-hacks-v1.devpost.com/. The internal plan records a public source repository, a 2–3 minute public demo video, project description, problem/measurement paragraph and theme judging weights. Devpost draft/submission work is intentionally deferred per the team’s instruction; do not submit or edit Devpost as part of this recovery.
