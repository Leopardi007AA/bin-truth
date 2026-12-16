# Model card — Bin-Truth image classifier

## Status on 2026-12-16

**No trained model is present.** `ml/artifacts/model.onnx`, `labels.json` and `calibration.json` are absent. No real images have been collected, no training/validation/calibration/test run has been completed, and no accuracy, macro-F1, ECE, threshold, coverage or error rate is claimed. The API health check reports the classifier unavailable and `/api/predict` fails closed until all verified artifacts exist.

## Intended use

After a model is trained and calibrated, classify a photographed household-waste item into one of the 12 repository taxonomy classes, then pass the class and user-confirmed attributes to the municipality-specific rule engine. It is not a substitute for official local waste-service guidance and does not decide whether an item is recyclable everywhere.

## Planned method (not yet run)

The guide proposes an ImageNet-pretrained image classifier, a 224×224 ImageNet-normalised input, ONNX export, temperature scaling on the held-out calibration objects, and selective prediction at confidence threshold `τ`. The exact architecture/checkpoint and software versions must be recorded by role B when a real run occurs. The ONNX-serving adapter in `backend/app/classifier.py` refuses to load if labels do not match taxonomy order, calibration values are invalid, or model artifacts are missing.

## Data and evaluation

See [`docs/DATASET.md`](docs/DATASET.md) and [`docs/EVAL.md`](docs/EVAL.md). Benchmark labels are human-assigned and independently checked. All views of one physical item stay in one split. The 36-object calibration split is for `T` and `τ`; the 84-object test split is opened once after freeze. No results are published until that process is complete.

## Limitations and risks

Public waste datasets may have domain shift from phone photos and may use labels that do not match the taxonomy. Some class distinctions, packaging rules, soil severity, black plastic and metallic film are not reliably inferable from one image. The app must ask the user or abstain; municipal rules remain separately cited and can vary by address.
