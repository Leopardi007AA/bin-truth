# Pilot training report — Role B

## Status

This report documents the real-data pilot requested by the team lead. It is not the final benchmark described in `docs/EVAL.md`.

## Data and split

The pilot used 339 team-approved photos grouped into 104 provisional physical-object IDs. The deterministic object-disjoint split produced:

| Split | Photos | Objects |
|---|---:|---:|
| Train | 230 | 64 |
| Validation | 58 | 22 |
| Calibration | 26 | 9 |
| Test | 25 | 9 |

The planned final benchmark is larger: 36 calibration objects and 84 test objects, each with three views. The pilot is therefore insufficient for a final population-performance claim.

## Training runs

- `pilot_v0`: five epochs, EfficientNet-B0, real train/validation images, ONNX export completed.
- `pilot_v1`: twelve epochs, EfficientNet-B0, real train/validation images, ONNX export completed and selected for the deployed pilot artifact.

The v1 validation endpoint at epoch 12 recorded top-1 accuracy `0.413793` and macro-F1 `0.377703`. These are validation measurements for this pilot split only.

## Calibration and freeze

The deployed pilot artifact is `pilot_v1`:

- temperature `T = 2.550033`;
- declared selective-accuracy target `0.95`;
- minimum answered calibration photos `30`;
- no threshold met the target;
- frozen `tau = 1.010000`, meaning always abstain;
- calibration photos: 26 across 9 objects.

The model, labels, preprocessing, calibration and municipality rule hashes were frozen before opening the pilot test. The test was opened once and recorded in the audit ledger.

## Pilot test

The frozen pilot test contains 25 photos across 9 objects:

- top-1 accuracy: `0.240000`;
- macro-F1: `0.133333`;
- NLL before/after scaling: `2.634599 / 2.099393`;
- ECE before/after scaling: `0.369661 / 0.183396`;
- calibrated coverage: `0.000000`;
- selective accuracy: not estimable because no photo was answered;
- city/bin impact: not measured because independent city-specific bin and stream ground truth was not supplied.

These results are intentionally preserved, including the always-abstain outcome. They must not be presented as the final project benchmark or as a production-quality claim.

## Published artifacts

Selected aggregate artifacts are in `ml/artifacts/` and the generated source-of-truth report is `docs/EVAL_pilot.md`. Individual logits, benchmark metadata and raw pilot images remain outside the artifact commit.
