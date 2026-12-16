# Evaluation plan and current status

## Current status (2026-12-16)

No real photo has been collected (team-confirmed). There is no model, no labelled benchmark, no calibration set, and no prediction result. Consequently all model metrics are **not measured**; no placeholder or synthetic metric is published as a project result.

## Rule-engine verification

`rules/golden_cases.csv` is a deterministic, human-authored rules-engine test fixture. It does not contain images or model labels. CI checks these rule outcomes, each YAML schema, citation identifiers, quote length, and explicit abstention/unknown cases. The count of deterministic cases is reported separately from the 120-object photographic benchmark.

## Planned photographic benchmark

- 36 calibration objects × 3 views = 108 images, used only to fit temperature `T` and confidence threshold `τ`.
- 84 test objects × 3 views = 252 images, reserved for one final evaluation after the classifier, rules and threshold are frozen.
- Total: 120 physical objects / 360 views. Every view of an object stays in one split; each object is checked by a second human labeler.

## Metrics to report when data exist

Report top-1 accuracy and macro-F1 with object-clustered 95% confidence intervals; the confusion matrix by class; calibration NLL and ECE; `T`; `τ`; coverage/answer rate; selective accuracy among answered cases; and confident-wrong rate among all test examples. Record sample/object counts and per-class support next to each metric. Report rule-engine coverage separately: source-verified classes/cases, `need_info` rate and `unknown_rule` rate.

Metrics must be computed only after human labels are checked. Do not repeatedly inspect the test set or tune the model/threshold against it. If the model cannot reach the predeclared target, report the observed outcome honestly and preserve abstention rather than claiming a target was achieved.
