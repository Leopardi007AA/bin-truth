# Bin-Truth

**Cited disposal guidance for the bin rules of your municipality.** A manual, rules-based prototype is now in the repository; image classification is not ready because the team has collected zero real photos.

Built for Arbiter Hacks V1 · Theme Track: *Rethinking Waste*.

## Current status (18 Dec 2026)

- Three official-source rule registries are prepared: Rieti (limited to the ASM door-to-door zones described in its leaflet), Rome, and Cambridge, England.
- A deterministic rules engine, API, manual lookup UI, citation validator, rule fixtures and CI test workflow have been added on the recovery branch.
- **Photos collected: 0.** There is no trained model, labels file, calibration, prediction, benchmark score, or impact result. `/api/predict` fails closed until genuine model artifacts are added.
- Role B's data preparation, training/ONNX export, calibration, freeze, one-shot evaluation and volunteer-bootstrap pipeline is implemented and software-tested. See [`ml/README.md`](ml/README.md) for actual run commands.
- Rule sources were re-read on 2026-12-19 (see `docs/SOURCES.md` for what was and was not verified). A team member must still do the final line-by-line check, especially AMA's battery and textile pages.
- Devpost has not been edited or submitted, as directed by the team.

## Why this project

A material label alone does not determine what a person should do: local collection systems and item conditions vary. Bin-Truth keeps visual class recognition separate from cited local rules. It asks for attributes when the answer changes and abstains where a source does not provide a defensible answer.

## What is implemented vs. planned

| Component | Status |
|---|---|
| Municipal rules and normalized streams | Prepared for three cities; final human source review pending |
| `ok` / `need_info` / `unknown_rule` rules engine | Implemented with unit tests |
| API, city comparison and manual lookup UI | Implemented for local use |
| ONNX serving adapter | Prepared; unavailable without verified model, labels and calibration files |
| Data preparation, training/export, calibration, freeze and evaluation | Implemented and software-tested; real runs await photos and human labels |
| Photo benchmark and human labels | Not started (0 photos) |
| Demo video, impact/accuracy claims, Devpost submission | Deferred; no fabricated figures |

## Repository layout

```text
rules/        taxonomy, cited municipality YAML, deterministic golden_cases.csv
backend/      FastAPI, rules engine, shared image preprocessing, optional ONNX adapter, tests
web/          no-build manual lookup and city comparison prototype
ml/           data preparation, training/export, calibration, freeze/evaluation, Colab notebook, tests
benchmark/    protocol and empty label template; no actual photo labels or image data

docs/         sources, dataset, evaluation, AI use, limitations and event facts
```

## Run locally

From the repository root:

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r backend/requirements.txt -r ml/requirements-eval.txt
python scripts/validate_rules.py
python -m pytest -q
uvicorn backend.app.main:app --reload
```

Open `http://127.0.0.1:8000`. Select a category and city; the API returns an evidenced bin, follow-up questions, or `unknown_rule`. `/docs` shows the API schema. The classifier status remains unavailable until `ml/artifacts/model.onnx`, `labels.json`, and verified `calibration.json` are supplied.

## Data and evidence integrity

Read [`docs/DATASET.md`](docs/DATASET.md), [`docs/EVAL.md`](docs/EVAL.md), and [`docs/SOURCES.md`](docs/SOURCES.md). `rules/golden_cases.csv` is a set of deterministic policy-engine fixtures; it is not a photographic benchmark and must not be used as ML training or evaluation data.
