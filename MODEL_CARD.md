# Model card: Bin-Truth classifier

_Owner: role B. Short version is acceptable at submission (about 10 lines). Numbers only from `docs/EVAL.md`._

- **Task:** single-object image classification into 12 waste classes (see `rules/taxonomy.yaml`).
- **Base model / training:** [DATA MISSING]
- **Calibration:** temperature scaling on a separate calibration set; abstention threshold tau chosen on that set.
- **Evaluation:** own held-out benchmark, split by object, test set used once. Results: `docs/EVAL.md`.
- **Intended use:** helping a person choose a bin; never an automatic decision without the rules engine.
- **Limits:** one item per photo; domain shift from public photos to phone photos; 12 classes only; small benchmark.
- **Privacy:** uploaded photos are not stored. [Confirm with role C]
