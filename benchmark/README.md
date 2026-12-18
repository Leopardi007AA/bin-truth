# Photo benchmark — protocol and current status

**Status confirmed on 2026-12-18: 0 real objects / 0 photos / 0 human labels.** The benchmark has not started. No synthetic images or labels fill this gap.

The planned benchmark comprises 36 calibration objects and 84 final-test objects, photographed from three views each. This gives 108 calibration images and 252 test images. Every view of a physical object remains in one split. Labels are assigned by a person and checked by another team member. Final test inference is opened only once after model, rule and threshold freeze.

## Private label sheet

Copy the empty [labels.template.csv](labels.template.csv) header into a private `labels.csv`. Record `photo_id,object_id,split,person,item,soiled,has_cap_or_lid,glass_color,is_black_plastic,has_metallic_layer,background,lighting,notes,checked_by`. `photo_id` is a safe relative JPEG/PNG/WebP path; `split` is `calib` or `test`. Use globally unique collector-prefixed object IDs. The checker must differ from the collector. Empty attributes mean unknown; booleans use true/false or 1/0.

Do not commit real photos, private label sheets, faces, addresses, or other personal data. Remove EXIF/GPS metadata into a new directory before shared processing. The validation command checks safe paths, duplicate photo IDs/bytes, image validity, human review and object consistency without evaluating a model.

## Independent municipality ground truth

For each reviewed municipality, optional fields are `gt_bin_<city>,gt_stream_<city>,gt_checked_by_<city>`, for example `gt_bin_rome,gt_stream_rome,gt_checked_by_rome`. The bin value uses the city's actual bin ID; the stream uses the shared normalized stream. A human checks these against the official source independently of the implementation being evaluated.

Never fill ground truth by calling `decide()` on the same YAML. Missing or unscorable city labels remain unavailable. Two missing decisions never count as correct. Material labels alone are not bin ground truth. The evaluation reports forced and abstention-aware deployed rates separately and compares baselines on matching human-stream denominators. Human attribute answers are assumed correct in that experiment.

## Commands and evidence

Follow [the ML README](../ml/README.md) and [dataset protocol](../docs/DATASET.md). `rules/golden_cases.csv` is a policy-engine test fixture, not image data or model ground truth. Software tests likewise do not count as photographic accuracy evidence.
