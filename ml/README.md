# Role B — ML pipeline preparation

The team currently has **0 real photos** and no trained model. These scripts are preparation only; no account is created and no training or metric is run.

## Before training

1. The team member creates/signs in to Colab and Kaggle themselves, following the role guide. Confirm the exact public dataset version, license, class names and redistribution terms before downloading.
2. Collect and human-label real training-extra items and the distinct benchmark objects. Keep all raw photos/videos outside Git and remove EXIF/GPS metadata.
3. For team train-extra frames, use filenames `<taxonomy-class>_<object-id>_<view-number>.jpg`. Run `python ml/src/split_objects.py --input-dir /private/train_extra --output-dir /private/imagefolder --seed 42`. It fails rather than silently training on an empty or malformed dataset.
4. In Colab, use the ImageFolder layout `train/<class>/` and `val/<class>/`; keep views from one physical item in the same split. Record exact dataset source, license, object/image counts, random seed, architecture, pretrained checkpoint, epochs, software versions, and validation metrics in `docs/DATASET.md` and `MODEL_CARD.md`.
5. Export ONNX and a taxonomy-ordered `labels.json`. Do not commit photo data. Artifact policy/size should be reviewed before adding any trained binary.

## Calibration/evaluation code

`ml/src/calibration.py` implements temperature scaling, ECE, threshold selection, selective statistics, risk-coverage and object-clustered bootstrap helpers. It requires NumPy/SciPy. Run it only on genuine, human-labelled calibration logits from the 36-object calibration split (108 views). Use the 84-object test split only once after model/rules/threshold freeze. Any synthetic arrays used in unit tests validate code behavior only and are never reported as model performance.

No `model.onnx`, labels, calibration values, sample logits or prediction CSV is committed in the current branch. Do not create `calibration.json` with placeholder values and present it as a result.
