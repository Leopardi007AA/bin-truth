# Photo benchmark — protocol and current status

**Current status (16 Dec 2026): 0 real objects / 0 photos / 0 human labels.** The benchmark has not started. No synthetic images, labels, or model metrics are used to fill the gap.

The planned benchmark comprises 120 physical items: 36 calibration objects and 84 final-test objects, photographed from three views each (108 calibration images and 252 test images; 360 total). Every view of one object remains in the same split. Labels are assigned by a human and checked by another team member. The test set is opened once only after model/rule/threshold freeze.

Record each photograph in the Drive sheet with `photo_id, object_id, split, person, item, soiled, has_cap_or_lid, glass_color, is_black_plastic, has_metallic_layer, background, lighting, notes, checked_by`. Do not commit real photo files, faces, addresses or other personal data. Remove EXIF/GPS metadata before shared processing.

`rules/golden_cases.csv` is not a photo-label file and cannot be used for ML training/evaluation. Follow [`docs/DATASET.md`](../docs/DATASET.md) for split/calibration rules.
