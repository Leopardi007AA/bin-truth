# Bin-Truth

**Cited disposal guidance for the bin rules of your municipality.** The repository contains a manual, rules-based prototype; photo classification is not available and must not be represented as a working feature.

Built for Arbiter Hacks V1 · Theme Track: *Rethinking Waste*.

## Current status (20 Dec 2026)

- Three municipality rule registries with citations: Rieti (limited to the ASM door-to-door zones in its leaflet), Rome and Cambridge, England. 40 cited rules and 72 deterministic golden cases; the validator and CI pass.
- Deterministic rules engine, API, manual lookup and city-comparison UI. The photo upload screen is not built.
- 339 team-collected photos with labels recorded as verified, including an independent 20% recheck (see `docs/LABEL_VERIFICATION.md`).
- A **pilot** image classifier (EfficientNet-B0, `pilot_v1`) is in `ml/artifacts/`. On its frozen 25-photo, 9-object test it reached 24% top-1 accuracy, and its calibrated threshold makes it always abstain. It is not a working photo-recognition feature and must not be presented as one. See `docs/EVAL_pilot.md`.
- Static GitHub Pages demo: <https://leopardi007aa.github.io/bin-truth/> (manual rules only; no photo recognition). No volunteer-study result, impact measurement, or submitted Devpost entry.
- Rule sources were re-read on 2026-12-19 (`docs/SOURCES.md`); final human review is still due, especially AMA's battery and textile pages.
- Evidence summary: `docs/evidence.md`.

## Why this project

A material label alone does not determine what a person should do: local collection systems and item conditions vary. Bin-Truth keeps visual class recognition separate from cited local rules. The current demo uses manual item selection, asks for attributes when the answer changes, and abstains where a source does not provide a defensible answer.

## What is implemented vs. planned

| Component | Status |
|---|---|
| Municipal rules and normalized streams | Prepared for three cities; final human source review pending |
| `ok` / `need_info` / `unknown_rule` rules engine | Implemented with unit tests |
| API, city comparison and manual lookup UI | API-backed locally; Pages demo uses exported rules and needs no backend |
| ONNX serving adapter | Pilot model present; always abstains at the frozen threshold |
| Data preparation, training/export, calibration, freeze and evaluation | Pilot run completed on a small split; final benchmark not run |
| Team photos | 339 photos, labels recorded as verified (20% recheck); pilot split only |
| Full benchmark (84 test / 36 calibration objects) | Not reached; pilot has 9 and 9 |
| Demo video, impact/accuracy claims, Devpost submission | Not complete; no fabricated figures |

## Repository layout

```text
rules/        taxonomy, cited municipality YAML, deterministic golden_cases.csv
backend/      FastAPI, rules engine, shared image preprocessing, optional ONNX adapter, tests
web/          no-build manual lookup and city comparison prototype
ml/           data preparation, training/export, calibration, freeze/evaluation, Colab notebook, tests
benchmark/    protocol and empty label template; no actual photo benchmark labels

docs/         sources, dataset, evaluation, AI use, limitations and event facts
data/preliminary/  team photos with verified labels (pilot data; see docs/LABEL_VERIFICATION.md)
```

## Run locally

From the repository root:

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r backend/requirements.txt -r ml/requirements-eval.txt
python scripts/validate_rules.py
python -m pytest -q
python scripts/export_static_rules.py
python scripts/test_static_rules_parity.py
uvicorn backend.app.main:app --reload
```

Open `http://127.0.0.1:8000`. Select a category and city; the API returns an evidenced bin, follow-up questions, or `unknown_rule`. `/docs` shows the API schema. The GitHub Pages demo is static and uses the checked-in `web/rules.json`; regenerate it after editing the YAML registries and run the parity check before publishing. The classifier remains unavailable until `ml/artifacts/model.onnx`, `labels.json`, and verified `calibration.json` are supplied.

## Data and evidence integrity

Read [`docs/DATASET.md`](docs/DATASET.md), [`docs/EVAL.md`](docs/EVAL.md), [`docs/FACTS.md`](docs/FACTS.md), and [`docs/SOURCES.md`](docs/SOURCES.md). `rules/golden_cases.csv` is a set of deterministic policy-engine fixtures; it is not a photographic benchmark and must not be used as ML training or evaluation data. The photo set is a small pilot (9 test objects); it is not the final benchmark.
