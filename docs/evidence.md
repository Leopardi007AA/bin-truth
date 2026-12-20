# Evidence pack

This file collects what the repository can actually show today. Section 4 holds a small volunteer pilot; nothing here is an impact result.

## 1. Same item, different answers by city (computed from the rule files)

Generated on 2026-12-20 by running `rules/golden_cases.csv` scenarios through the rules engine for Cambridge, Rieti and Rome. "Stream" is the normalised stream in each city's YAML; the city's own bin colours and names differ, so a difference in stream is not always a difference in the physical bin. Only scenarios where at least two cities give an `ok` answer are listed.

| Item (condition) | Cambridge | Rieti | Rome |
|---|---|---|---|
| Cardboard, clean | mixed recycling | paper | paper |
| Cardboard, food-soiled | residual | unknown rule | organic |
| Beverage carton | mixed recycling | paper | paper |
| Glass bottle (any colour, with or without cap) | mixed recycling | glass | glass |
| Paper, no detail given | mixed recycling | needs more information | paper |
| Black plastic bottle or container | residual | mixed (plastic and metal) | mixed (plastic and metal) |
| Soiled plastic film bag, no metallic layer | residual | mixed (plastic and metal) | mixed (plastic and metal) |

Scope: Rieti covers only the ASM door-to-door zones described in the linked leaflet. Rome's soiled-cardboard rule rests on AMA's June 2021 household guide. Final human review of each rule is still due (`docs/SOURCES.md`).

## 2. Software checks

- 40 cited rules in 3 cities; every rule has a source, page and short quote (`scripts/validate_rules.py`).
- 72 deterministic golden cases test the rule logic. They are not accuracy results.

## 3. Photo pilot (small, preserved as measured)

- 339 team-collected photos in 104 provisional object groups, labelled by one team member and rechecked by another on a 20% sample (`docs/LABEL_VERIFICATION.md`; the team confirmed this on 2026-12-20).
- Pilot split: 230 train, 58 validation, 26 calibration, 25 test photos (9 test objects).
- Frozen pilot test: top-1 accuracy 0.24 (object-clustered 95% interval 0.06 to 0.37), macro-F1 0.13. The calibrated threshold never reached the 0.95 target, so the model always abstains (coverage 0 of 25).
- Source: `docs/EVAL_pilot.md`, `ml/artifacts/eval/results.json`.
- Limits: 9 test objects is too few for a population claim; the planned benchmark is 84 test and 36 calibration objects.

## 4. Volunteer pilot (small)

10 volunteers, 100 decisions per condition. Wrong-bin rate 37% without the app, 12% with it; difference -25 points (95% interval -33 to -17). Source and limits: `docs/STUDY.md`.

## 5. Not measured

Per-city right-bin rate of the full pipeline, contamination reduction, environmental impact, time to add a city, latency of a hosted app.
