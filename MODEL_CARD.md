# Model card — Bin-Truth image classifier

## Status on 2026-12-20

A real EfficientNet-B0 pilot model has been trained as `pilot_v1` from the team-approved photo annotations. `ml/artifacts/model.onnx`, ordered `labels.json`, `calibration.json` and `freeze.json` are present. This is **not the final benchmark**: the pilot contains 104 provisional object groups, 26 calibration photos and 25 test photos, below the planned 36-object calibration and 84-object test targets. The pilot is retained to document the requested experiment, not as a production accuracy claim.

## Model details

The training default is an ImageNet-pretrained EfficientNet-B0 from `timm`, with a taxonomy-ordered 12-class head. A MobileNetV3-large option is provided. Validation and serving both import `backend/app/preprocess.py`: EXIF orientation, RGB conversion, bilinear resize to 224×224, ImageNet mean/std and float32 NCHW tensor.

Training uses seed 42, weighted sampling, AdamW and a cosine learning-rate schedule. The default schedule is 12 epochs; the first two train only the classifier head. Backbone batch-normalization statistics remain frozen during that phase. Cross-entropy has no label smoothing. The best validation macro-F1 checkpoint is exported to ONNX opset 17 and checked against PyTorch on a real validation image.

The run records its actual initial checkpoint configuration, software versions, data identity, epoch history, selected weights and export parity. `pilot_v0` and `pilot_v1` were executed on 230 training and 58 validation images with object-disjoint provenance. The selected pilot v1 validation endpoint reached 0.413793 top-1 accuracy and 0.377703 macro-F1 at epoch 12; these are pilot validation measurements, not final project metrics.

## Intended use

Classify one photographed household item, then pass its class and user-confirmed attributes to a municipality-specific, cited rules engine. Users can retake a photo or choose an item manually. The model is not intended for enforcement, fines, automatic waste sorting or identifying hazardous substances.

## Calibration and evaluation

Temperature scaling minimizes negative log-likelihood on held-out, human-checked calibration photos. In the pilot, `T = 2.550033` and the declared 0.95 target with at least 30 answered photos had no qualifying threshold, so `tau = 1.01` means always abstain. This target is a calibration-set criterion, not a guarantee about future accuracy.

The deployed ONNX model, labels, calibrated temperature/threshold, preprocessing and city-rule files are hashed at freeze. The pilot test was explicitly opened once and records a one-shot audit. Its 25-photo/9-object results are in `ml/artifacts/eval/results.json` and `docs/EVAL.md`; top-1 accuracy was 0.240000 and macro-F1 0.133333, while calibrated coverage was 0 because the threshold always abstains. These values are pilot-only and do not establish population performance. See [evaluation](docs/EVAL.md).

## Data and privacy

Training and benchmark images are separate. Benchmark labels are assigned and independently checked by people. Public source identity and both database/content permissions must be recorded before preparation. See [dataset protocol](docs/DATASET.md). Raw originals stay outside Git; preprocessing tools create EXIF/GPS-free copies without overwriting originals. The current API reads uploads for inference and does not implement image persistence; role C must recheck this after deployment changes.

## Limitations

Small household benchmarks have correlated views and limited class coverage. Public photographs may differ from phone images. Some categories and conditions are ambiguous from appearance, including composite packaging, food residue severity, black plastic and metallic film. Attributes remain user-confirmed. Image confidence is not a detector of every out-of-taxonomy object. Municipal guidance can depend on address and service mode.
