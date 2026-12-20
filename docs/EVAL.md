# Evaluation protocol and current status

## Status on 2026-12-18

## Current status on 2026-12-20

A real pilot was run from the team-approved photo annotations. `pilot_v0` and `pilot_v1` were trained, `pilot_v1` was calibrated, frozen and evaluated once. The outputs are real but **pilot-only**, not the planned final benchmark: 104 provisional object groups were available, with 26 calibration photos/9 objects and 25 test photos/9 objects.

The pilot reports top-1 accuracy **0.240000**, macro-F1 **0.133333**, ECE before/after scaling **0.369661 / 0.183396**, NLL before/after scaling **2.634599 / 2.099393**, temperature **2.550033**, and threshold **1.010000**. The 0.95 selective-accuracy target was not met, so the deployed pilot abstains on every test photo: coverage **0.000000** and selective accuracy is not estimable. These measurements must not be presented as final project accuracy.

The generated source-of-truth report is [the pilot report](EVAL_pilot.md), with aggregate results in `../ml/artifacts/eval/results.json`. City impact remains unmeasured because no independent `gt_bin_<city>` and `gt_stream_<city>` labels were supplied.

## Planned benchmark

Use 36 calibration objects with three views each. Reserve 84 different objects with three views each for one final test after freeze. These are planned targets, not achieved sample counts. Human ground truth must be checked by a second team member. Every object's views stay together.

## Implemented evaluation pipeline

`make_logits.py` runs the actual deployed ONNX model with the same preprocessing used by the API. It saves logits, integer labels, Unicode object groups, human metadata and a hashed provenance record. Calibration logits must match the current weights and label order. Test inference requires `--open-test`, verifies `freeze.json` and writes a one-shot audit before processing.

`calibrate.py` fits temperature by held-out negative log-likelihood. It selects the lowest usable confidence threshold meeting the predeclared empirical target, including complete equal-confidence groups. The default target is 0.95 with at least 30 answered photos. If no threshold qualifies, 1.01 means always abstain. A calibration target is not a guaranteed future accuracy or confidence bound.

`evaluate.py` verifies the freeze and test provenance before producing aggregate `results.json`, `risk_coverage.png`, `confusion.png`, `reliability.png`, and an error list for human review. The generated report is the source of truth for text and video. It reports actual sample/object counts, class support, top-1 accuracy, macro-F1, NLL/ECE before and after scaling, temperature, threshold, coverage, selective accuracy and confident-wrong rate. Confidence intervals resample physical objects, not individual correlated views. Undefined values are JSON `null`, not fabricated zeroes.

## Municipality evaluation

Source-verified right-bin ground truth must be independent of the rule engine being evaluated. If reviewed per-city ground-truth fields are absent, municipal accuracy/impact is not measured. Rule-engine agreement derived from the same YAML is not photographic evidence. Missing/unknown decisions and abstentions are tracked separately; two missing values never count as a correct bin. Attribute answers are assumed correct when evaluating predictions with recorded attributes.

## Volunteer study

`study_bootstrap.py` reads genuine observations with `volunteer_id,condition,correct`. Resample volunteers as clusters and preserve both conditions for each volunteer. Report sample size, baseline and app error rates, and the paired difference with a 95% bootstrap interval. No study has been conducted now.

## Rule-engine tests and limitations

`rules/golden_cases.csv` remains a deterministic policy fixture. Automated test counts measure software checks, not waste recognition accuracy. The photo benchmark is small, views are correlated, city scope is limited, and public-to-phone domain shift may be large. Do not tune against the final test; preserve disappointing results and explain them with real human-reviewed errors.
