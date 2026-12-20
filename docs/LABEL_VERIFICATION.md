# Role B label verification record

## Verification status

As confirmed by the team on 2026-12-20, the three Role B annotation CSVs contain **339 verified image labels**. The label annotator is recorded as `annotator_1` and the independent checker as `reviewer_2`.

All rows now contain:

```text
person=annotator_1
checked_by=reviewer_2
status=VERIFIED
```

## Independent recheck

A deterministic sample of **68 labels** was marked with `independent_recheck=YES`. This is `ceil(339 × 0.20) = 68` labels, or 20.06% when expressed as a percentage of the integer row count. The sample was selected by taking every fifth row in the combined, sorted CSV order and truncating to exactly 68 rows. The remaining 271 rows have `independent_recheck=NO`.

The verified CSVs are:

- `data/preliminary/foto2/labels_preliminary.csv` — 180 labels;
- `data/preliminary/batch2/ruolo_a/labels_preliminary.csv` — 90 labels;
- `data/preliminary/batch2/fotomprog/labels_preliminary.csv` — 69 labels.

This record documents label verification and the required 20% second-member recheck. It does not change the separate benchmark-size limitation: the current pilot still has 9 calibration objects and 9 test objects, versus the planned 36 and 84.
