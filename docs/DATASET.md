# Dataset protocol and current status

## Current status (checked 2026-12-16)

The team reports **zero real photos collected**. This repository contains no benchmark image files, no human-assigned benchmark labels, no train/validation photos, no calibration logits, and no test predictions. All image counts are therefore **0** and no accuracy, F1, calibration, coverage, or impact metric is available. Do not treat `rules/golden_cases.csv` as image data: it contains only human-authored deterministic rule-engine fixtures.

## Required private data layout

Keep raw images and video outside Git. Use the Drive project folders already created for the team. The benchmark target is 120 distinct physical objects, photographed from three views each: 36 calibration objects (108 images) and 84 test objects (252 images), for 360 benchmark photos total. Keep every view of an object in the same split. Do not inspect the test split until the model, rules and threshold are frozen.

The optional training-extra plan is separate from the benchmark: short videos or photos of real objects from team members, especially rare classes. Extract frames at a low rate and label the physical object first. Public datasets may be used only after checking their exact dataset version, license and class mapping; do not assume a Kaggle slug or use one generic “plastic” class for bottles, containers and films.

## Labels and quality control

Use the shared taxonomy: `paper`, `cardboard`, `carton_composite`, `glass`, `metal_can`, `plastic_bottle`, `plastic_container`, `plastic_film_bag`, `food_waste`, `battery`, `textile_shoes`, and `other_non_recyclable`. Record attributes (`soiled`, `has_cap_or_lid`, `glass_color`, `is_black_plastic`, `has_metallic_layer`), background, lighting, and notes. One team member labels; another checks every benchmark object and its three views. Human review is required. Never use an AI-generated guess as a benchmark ground-truth label.

Remove EXIF/GPS metadata before images leave the team’s private storage. Raw photos/videos and personal faces, addresses, or identifiable background details must not be committed.

## Reproducible split

`ml/src/split_objects.py` partitions named `<taxonomy-class>_<object-id>_<view>.jpg` files by physical object into ImageFolder `train/<class>/` and `val/<class>/` directories. It uses a fixed seed, prints object and image counts, and fails on empty/unparseable input. Generated split images are local/private and excluded from Git. For public datasets without object IDs, record their official source, license, exact version and any limitations in this file before training; split by source object when IDs permit.

## Calibration and final test

Use training data only for fit/early stopping and validation for checkpoint selection. Fit temperature `T` and abstention threshold `τ` only on the 36-object calibration split. Freeze the model, `T`, `τ` and rules before evaluating the 84-object test split once. Report object-clustered confidence intervals because the three photos of one object are correlated. Log any accidental test inspection and do not tune against test results.

The empty initial state is intentional and honest: no benchmark-derived numbers should be added until human labels and predictions exist.
