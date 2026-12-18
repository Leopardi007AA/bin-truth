# Role B — Machine learning and evaluation

## Status

The team confirmed **zero collected real photos/videos on 2026-12-18**. The code below is implemented and tested as software. No trained waste classifier, calibrated threshold, photographic accuracy or impact result exists yet. Missing data blocks scientific runs instead of generating placeholder artifacts.

## Install and check

Run commands from the repository root. Python 3.11 or 3.12 is supported.

```bash
python -m pip install -r backend/requirements.txt -r ml/requirements-eval.txt
python scripts/validate_rules.py
python -m pytest -q
python -m ml.src.pipeline status
```

For training, install `ml/requirements-train.txt` in Colab or a compatible local torch/torchvision environment. [The Colab notebook](notebooks/BinTruth_train.ipynb) contains unexecuted setup and training cells. Select a GPU in Colab and keep data/runs on your own Drive. Credentials never go in Git.

## 1. Collect and prepare private data

Use separate objects for training, calibration and test. Benchmark labels are human-assigned and independently checked. Keep every physical object's views in one split and use globally unique collector-prefixed IDs. Read [dataset permissions and protocol](../docs/DATASET.md) before public-data use.

```bash
python -m ml.src.extract_frames --input-dir /private/train_extra_videos --output-dir /private/train_extra_frames --fps 0.4 --dry-run
```

Review the plan, then rerun without `--dry-run`. Video names are `<taxonomy-class>_<object-id>.mp4`; frame labels come from these human-labelled names. Outputs are new, metadata-free copies; input files are preserved.

For public folders plus team frames, edit the mapping and source-manifest templates into private, human-reviewed configuration files. The source template defaults to unverified and will not authorize use.

```bash
python -m ml.src.prepare_data --public-dir /private/public_class_folders --extra-dir /private/train_extra_frames --mapping /private/class_mapping.yaml --source-manifest /private/source_manifest.json --output-dir /private/prepared_v1 --dry-run
```

Review counts, class mapping and permissions, then rerun without `--dry-run`. Generic public plastic is skipped, never automatically divided into the three plastic classes. Final training requires all 12 classes and at least two independent objects per class for train/validation allocation. `--allow-missing` permits incomplete preparation only; it does not authorize final training.

For team frames only, across all 12 classes:

```bash
python -m ml.src.split_objects --input-dir /private/train_extra_frames --output-dir /private/prepared_v1 --seed 42 --val-fraction 0.15 --dry-run
```

This route needs human review of team consent/labels separately. Output is `train/<class>/*.png`, `val/<class>/*.png`, taxonomy-ordered `labels.json` and **`manifest.json`**. Preparation uses seed 42, 15% validation object allocation, normalized-content deduplication and object-group isolation. Every output directory must be new and disjoint from inputs.

## 2. Train and export a real model

```bash
python -m pip install -r ml/requirements-train.txt
python -m ml.src.train --data-dir /private/prepared_v1 --manifest /private/prepared_v1/manifest.json --check-data
python -m ml.src.train --data-dir /private/prepared_v1 --manifest /private/prepared_v1/manifest.json --output-dir ml/runs --run-name v1 --batch-size 32 --workers 2 --device auto
```

Default: EfficientNet-B0, 12 epochs, ImageNet initial weights, weighted sampling, AdamW, no label smoothing. `--v0` selects five epochs; use a different run name. `--arch mobilenetv3_large_100` is an alternative. CUDA autocast requires `--amp`. Validation uses the API's exact shared preprocessing and taxonomy order.

`ml/runs/v1` records `best.pt`, full-state `last.pt`, labels, run/source provenance, epoch history, validation-only outputs and exported `model.onnx`. PyTorch/ONNX parity is checked on real validation pixels at batch sizes one and two. CPU latency is actually timed. Each run directory is preserved; record real experiments in `ml/experiments.md`.

```bash
python -m ml.src.pipeline install-model --run-dir ml/runs/v1
```

This copies model/ordered labels into `ml/artifacts` without inventing calibration. The API remains unavailable until genuine calibration is added. Existing/frozen artifacts are not overwritten.

## 3. Validate and calibrate

Copy the empty `benchmark/labels.template.csv` header into private `benchmark/labels.csv` and fill it using independently checked human labels. `photo_id` refers to a relative JPEG/PNG/WebP path in `benchmark/photos`. `split` is `calib` or `test`. Empty attribute values mean unknown.

```bash
python -m ml.src.strip_metadata --input-dir /private/benchmark_originals --output-dir /private/benchmark_clean
python -m ml.src.pipeline validate-benchmark --photos-dir /private/benchmark_clean
python -m ml.src.make_logits calib --photos-dir /private/benchmark_clean --training-manifest /private/prepared_v1/manifest.json
python -m ml.src.calibrate --photos-dir /private/benchmark_clean --model-version v1-2026-12-18
```

Use globally unique object IDs consistently in original training and benchmark records. The manifest check compares namespaced and preserved local IDs plus source/output hashes. Near-duplicate photographs and inconsistent human IDs still need human review.

Calibration writes real `calibration.json` with model hash, fitted temperature, predeclared threshold criterion and held-out provenance. Default target is 95% empirical selective accuracy with at least 30 answered photos. Equal-confidence ties stay together. Tau 1.01 means no qualifying threshold and always abstain. Any different target must be declared before final test inspection and recorded, never silently chosen from test outcomes.

To check C's integration on up to 20 calibration images:

```bash
python -m ml.src.verify_inference --photos-dir /private/benchmark_clean --api-url http://127.0.0.1:8000 --limit 20
```

Start/restart the API after installing artifacts. Its existing image endpoint is `/api/predict`; the role guide's `/api/classify` name is not currently implemented by role C. The classifier adds top-three `predictions`, `abstain` and `tau` while preserving existing fields.

## 4. Freeze and open the final test once

```bash
python -m ml.src.pipeline freeze
python -m ml.src.pipeline verify-freeze
python -m ml.src.make_logits test --photos-dir /private/benchmark_clean --training-manifest /private/prepared_v1/manifest.json --open-test
python -m ml.src.evaluate --photos-dir /private/benchmark_clean --report docs/EVAL.md
```

The freeze covers actual weights, labels, calibration, preprocessing and municipality rules. Test inference and evaluation have one-shot audit ledgers. Do not remove ledgers or modify the frozen model to improve test results. A crash requires documented recovery of the same experiment; the CLI does not silently erase the record.

Evaluation produces aggregate `ml/artifacts/eval/results.json`, risk-coverage, confusion and reliability figures, and an error list. Human-reviewed per-city ground truth uses optional `gt_bin_<city>,gt_stream_<city>,gt_checked_by_<city>` columns. Missing independent city labels mean municipal performance is not measured. Use the generated evaluation report, not remembered numbers, for A's text/video. No such outputs exist now.

## 5. Volunteer bootstrap for D

```bash
python -m ml.src.study_bootstrap /private/study.csv --baseline-condition baseline --app-condition app --output /private/study_results.json
```

The input contains actual `volunteer_id,condition,correct` observations. Volunteers must have both conditions. Resampling preserves each volunteer cluster and paired conditions. No volunteers or results are manufactured.

## Publish only reviewed outputs

Raw photographs, benchmark labels, manifests, logits and individual metadata stay outside public Git. The `.gitignore` intentionally excludes generated artifacts. After a real approved run, explicitly add only selected model files and aggregate reports/figures; never force-add the entire artifact tree. The rest of the project still needs role A/D source review and role C deployment checks. See [model card](../MODEL_CARD.md) and [evaluation protocol](../docs/EVAL.md).
