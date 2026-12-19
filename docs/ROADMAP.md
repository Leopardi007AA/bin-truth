# Roadmap and truthful current limits

## First unblockers

1. Role A/D manually checks each municipal rule against the official source and confirms scope/applicability, particularly AMA's battery and textile pages (not machine-verifiable), Rieti address/service boundaries, Cambridge black-plastic and film wording, and battery exceptions.
2. Team members collect real objects and photos; label each object by a person and check labels independently. Current photo count is zero.
3. Role B confirms dataset source/license and creates their own Colab/Kaggle accounts; runs train/validation, exports ONNX/labels and calibrates only on the calibration split. The pipeline files are prepared; no training has run.
4. Role C/team reviews the local API/UI, chooses its own deployment account/host, runs the app, then wires deployment after real model artifacts are supplied. No hosting account is created here.
5. Role D fills the benchmark sheet with real human labels and only later conducts any volunteer study; do not invent denominators or impact numbers.
6. The team can then prepare the demo video and complete the already-registered Devpost project. Devpost was intentionally left untouched in this recovery.

## Product ideas after the hackathon

- Field pilot with a local waste operator: compare contamination or rejected loads before/after launch.
- Let municipalities submit their own rule files with human review.
- On-device inference so photos need not leave the phone.
- Human-reviewed alerts when official rule documents change.
- Retrieval-grounded free-text questions with a citation and a strict abstention path.

## Known limits

- Three prepared cities and twelve taxonomy classes; Rieti rules are limited to the referenced ASM door-to-door leaflet scope.
- Zero photo benchmark data and no measured ML metrics on 2026-12-16.
- Municipal rules and service modes can differ by address and change over time.
- Deterministic rule fixtures are not evidence of model or volunteer-study performance.
