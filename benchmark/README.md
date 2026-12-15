# Benchmark

Our own photo benchmark. Owner: role D. Protocol and label sheet details are in the team plan.

- 120 real objects: 84 for the final test, 36 for calibration.
- 3 photos per object (360 photos in total), taken by the four team members.
- `labels.csv`: one row per photo with object ID, class, attributes (`soiled`, `has_cap_or_lid`, `glass_color`), split (`test` or `calib`), photographer.
- Labels are made by humans, then checked by a second person on a sample.
- Split by object. The test set is opened once, after MODEL FREEZE.
- EXIF data removed; no faces, plates or addresses in any photo.
