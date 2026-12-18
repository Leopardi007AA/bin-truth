# Dataset protocol and current status

## Status on 2026-12-18

The team confirmed that no real photographs or training videos have been collected. No public image dataset has been downloaded during this implementation. Training, calibration, test and impact counts remain zero. Software fixtures live only inside temporary test directories.

## Private storage and human labels

Keep original photos/videos outside Git. Use distinct physical objects for training, calibration and final test. All views of an object stay in one split. Use globally unique object IDs, including the collector prefix, such as `B_train_obj01` and `D_calib_obj01`.

The planned benchmark is 36 calibration objects and 84 test objects, with three photographs per object. Those targets give 108 calibration photos and 252 test photos. Copy the empty header in `benchmark/labels.template.csv` to a private `labels.csv`. Fill `photo_id,object_id,split,person,item,soiled,has_cap_or_lid,glass_color,is_black_plastic,has_metallic_layer,background,lighting,notes,checked_by`. Use `calib` or `test` for split. A second person must check the labels; `checked_by` must differ from `person`. Unknown attributes stay empty, not guessed.

Class IDs and output order come from `rules/taxonomy.yaml`. Images must contain one relevant object. Do not include faces, addresses, number plates or identifiable private surroundings. `strip_metadata.py` creates orientation-corrected, metadata-free copies in a new directory and preserves originals.

## Training preparation

`extract_frames.py` extracts low-rate frames from human-labelled videos. Filenames use `<class>_<object-id>_<view>.jpg`. `prepare_data.py` maps explicitly permitted public class folders and/or team frames into train/validation trees, with seed 42 and a 15% validation object fraction. `split_objects.py` provides the team-frame-only interface.

Preparation records source, class, object, split and content hash. It rejects conflicting labels for identical content and refuses to overwrite an existing output directory. Training preserves taxonomy output order rather than ImageFolder's alphabetical order. Pass the preparation manifest to the training CLI. Public data without physical-object identifiers use source-scoped file identifiers; different views of the same unknown object may escape this check, which is a dataset limitation. Exact-byte and decoded-content duplicate checks reduce but do not eliminate near-duplicate leakage.

## Public source checks on 2026-12-18

| Source | Verified information | Required decision before use |
|---|---|---|
| [Mostafa Mohamed, Garbage Classification (12 classes)](https://www.kaggle.com/datasets/mostafaabla/garbage-classification) | The page exposes `battery`, `biological`, three glass folders, `cardboard`, `clothes`, `metal`, `paper`, `plastic`, `shoes`, and `trash`. License is “Database: Open Database, Contents: © Original Authors”. The author says many images were web-scraped and retain their owners' rights. | A database license does not grant unrestricted image reuse. Confirm content permissions and hackathon use before downloading/training/publishing weights. The template is not a license sign-off. |
| [TACO toolkit](https://github.com/pedropro/TACO) | Original repository provides COCO annotations, image downloads and hierarchical categories. The toolkit repository has an MIT license. | Inspect the selected release and each relevant image's license/provenance. Toolkit MIT does not establish all photograph permissions. Crops must inherit the source-photo group so one original never crosses train/validation. |
| Team photographs | No images exist yet. | Obtain team consent, human labels and a clear release decision before publishing any image. |

The suggested mapping merges glass colors into `glass`, `clothes`/`shoes` into `textile_shoes`, `biological` into `food_waste`, and `metal` into `metal_can`. Generic public `plastic` is skipped: it cannot supply separate bottle, container and film labels. Composite cartons and those plastic classes need correctly labelled examples.

## Calibration and final test

Run `validate-benchmark` before inference. It checks labels, reviewer identity, object consistency, safe paths, image validity and byte-identical duplicates. Supply `--training-manifest` to `make_logits.py` to check training/benchmark object and hash isolation.

Fit temperature and threshold only on the human-checked calibration split. Freeze actual weights, label order, calibration, preprocessing and rules before opening the test. Keep the one-shot test audit and every experiment directory. No new training or threshold tuning follows a test result. Any accidental inspection or crash recovery must be logged in the experiment record.

## Public outputs

Raw pictures, labels with collector identifiers, logits, metadata and private manifests stay ignored by Git. Publish only reviewed model artifacts and aggregate results/figures. Record actual counts, source version, permissions, collection dates and per-class support from the generated manifests once data exist.
