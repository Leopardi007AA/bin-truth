# Why the pilot classifier always abstains

Written 2026-12-20 from the committed artifacts. No model was retrained and no threshold was changed.

## What the artifacts show

- `ml/artifacts/calibration.json`: calibration set of **26 photos from 9 objects**; target selective accuracy 0.95; `min_answered = 30`; `tau = 1.01` (always abstain); `threshold_target_met = false`.
- `ml/src/calibration.py::choose_tau` only accepts a cutoff that answers **at least `min_answered` photos** with accuracy at or above the target. A calibration set of 26 photos can never answer 30 photos, so with this set the rule cannot return a real threshold **whatever the model does**.
- The model itself is also weak: 0.41 top-1 on the 58-photo validation split and 0.24 on the frozen 25-photo test (`docs/PILOT_TRAINING.md`). A 95% selective-accuracy target is not plausible at this accuracy.

## What was not done, and why

- The target and `min_answered` were **not** lowered, and `tau` was not set by hand. Lowering them after seeing the results would make the app answer while being wrong about three times in four, and the frozen test (opened once) could not check it.
- The test split was **not** reused for tuning.
- No retraining was run here: PyTorch and timm are not installed in the assistant's environment and packages cannot be installed.

## What would fix it honestly

1. Collect and label enough objects so that the calibration split alone holds at least 100 photos (the plan is 36 objects, three views each).
2. Retrain (`ml/notebooks/` Colab) on a larger training split, with an object-disjoint split that has a **new, unopened test set**.
3. Recalibrate, freeze, open the new test once, and update `docs/EVAL.md`.

Until then, always abstaining is the correct behaviour: the interface offers the 12 manual categories, and the cited rules still answer.
