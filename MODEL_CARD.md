# Model card — Bin-Truth image classifier

## Status on 2026-12-18

No trained model is present. The team confirmed zero collected photos/videos on this date. Training, export, calibration and evaluation code is implemented; actual weights and all model-performance measurements are absent. The API continues to return 503 for image prediction until genuine model, ordered labels and calibration files are installed.

## Model details

The training default is an ImageNet-pretrained EfficientNet-B0 from `timm`, with a taxonomy-ordered 12-class head. A MobileNetV3-large option is provided. Validation and serving both import `backend/app/preprocess.py`: EXIF orientation, RGB conversion, bilinear resize to 224×224, ImageNet mean/std and float32 NCHW tensor.

Training uses seed 42, weighted sampling, AdamW and a cosine learning-rate schedule. The default schedule is 12 epochs; the first two train only the classifier head. Backbone batch-normalization statistics remain frozen during that phase. Cross-entropy has no label smoothing. The best validation macro-F1 checkpoint is exported to ONNX opset 17 and checked against PyTorch on a real validation image.

The run records its actual initial checkpoint configuration, software versions, data identity, epoch history, selected weights and export parity. Model version, binary size, CPU latency, number of training images and validation scores must be filled from a real run; none is measured now.

## Intended use

Classify one photographed household item, then pass its class and user-confirmed attributes to a municipality-specific, cited rules engine. Users can retake a photo or choose an item manually. The model is not intended for enforcement, fines, automatic waste sorting or identifying hazardous substances.

## Calibration and evaluation

Temperature scaling minimizes negative log-likelihood on held-out, human-checked calibration photos. The confidence threshold selects the maximum empirical coverage satisfying the declared selective-accuracy target and minimum answered count. Equal-confidence items are included together. A threshold of 1.01 means always abstain. This target is a calibration-set criterion, not a guarantee about future accuracy.

The deployed ONNX model, labels, calibrated temperature/threshold, preprocessing and city-rule files are hashed at freeze. Final test inference requires explicit opening and records a one-shot audit. Accuracy, macro-F1, calibration, selective performance, object-clustered intervals and figures are generated only from the frozen real test predictions. See [evaluation](docs/EVAL.md).

## Data and privacy

Training and benchmark images are separate. Benchmark labels are assigned and independently checked by people. Public source identity and both database/content permissions must be recorded before preparation. See [dataset protocol](docs/DATASET.md). Raw originals stay outside Git; preprocessing tools create EXIF/GPS-free copies without overwriting originals. The current API reads uploads for inference and does not implement image persistence; role C must recheck this after deployment changes.

## Limitations

Small household benchmarks have correlated views and limited class coverage. Public photographs may differ from phone images. Some categories and conditions are ambiguous from appearance, including composite packaging, food residue severity, black plastic and metallic film. Attributes remain user-confirmed. Image confidence is not a detector of every out-of-taxonomy object. Municipal guidance can depend on address and service mode.
