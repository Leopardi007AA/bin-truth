# Bin-Truth

**Cited disposal guidance for the bin rules of your municipality.** The repository contains a manual, rules-based prototype; photo classification is not available and must not be represented as a working feature.

Built for Arbiter Hacks V1 · Theme Track: *Rethinking Waste*.

## Current status (20 Dec 2026; PR #26 branch, not yet merged)

- Three municipality rule registries are prepared: Rieti (limited to the ASM door-to-door zones described in its leaflet), Rome, and Cambridge, England.
- A deterministic rules engine, API, manual lookup UI, citation validator, rule fixtures and CI workflow are implemented in this branch.
- The repository contains a **preliminary pack of 180 images in 57 object groups** under `data/preliminary/foto2/`. Its provenance, image-use permissions and annotations have not been cleared by the team. It is not the team's photo benchmark, has no verified human labels or split, and is not training-ready.
- **Verified team-collected benchmark photos: 0.** There is no trained model, verified labels file, calibration, image prediction, benchmark score, volunteer-study result, or measured impact result. `/api/predict` fails closed until genuine model artifacts are reviewed and added.
- Role B's data preparation, training/ONNX export, calibration, freeze, one-shot evaluation and volunteer-bootstrap pipeline is implemented and software-tested. This is code readiness, not evidence of a completed data or ML run. See [`ml/README.md`](ml/README.md).
- Rule sources were re-read on 2026-12-19 (see [`docs/SOURCES.md`](docs/SOURCES.md) for what was and was not verified). Final line-by-line human review is still due, especially AMA's battery and textile pages and the applicability of each rule.
- The Devpost draft is being corrected in this branch. It has not been submitted; there is no verified public deployment or completed public demo video.

## Why this project

A material label alone does not determine what a person should do: local collection systems and item conditions vary. Bin-Truth keeps visual class recognition separate from cited local rules. The current demo uses manual item selection, asks for attributes when the answer changes, and abstains where a source does not provide a defensible answer.

## What is implemented vs. planned

| Component | Status |
|---|---|
| Municipal rules and normalized streams | Prepared for three cities; final human source review pending |
| `ok` / `need_info` / `unknown_rule` rules engine | Implemented with unit tests |
| API, city comparison and manual lookup UI | Implemented for local use; no public deployment claimed |
| ONNX serving adapter | Prepared; unavailable without verified model, labels and calibration files |
| Data preparation, training/export, calibration, freeze and evaluation | Implemented and software-tested; real runs await rights-cleared data and human labels |
| Preliminary image pack | 180 images / 57 object groups; provenance, rights and labels unverified; not a benchmark |
| Team photo benchmark and human-checked labels | Not started (0 verified team-collected benchmark photos) |
| Demo video, impact/accuracy claims, Devpost submission | Not complete; no fabricated figures |

## Repository layout

```text
rules/        taxonomy, cited municipality YAML, deterministic golden_cases.csv
backend/      FastAPI, rules engine, shared image preprocessing, optional ONNX adapter, tests
web/          no-build manual lookup and city comparison prototype
ml/           data preparation, training/export, calibration, freeze/evaluation, Colab notebook, tests
benchmark/    protocol and empty label template; no actual photo benchmark labels

docs/         sources, dataset, evaluation, AI use, limitations and event facts
data/preliminary/foto2/  unverified preliminary image pack; not approved for model claims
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

Open `http://127.0.0.1:8000`. Select a category and city; the API returns an evidenced bin, follow-up questions, or `unknown_rule`. `/docs` shows the API schema. This is a local prototype, not a hosted app. The classifier remains unavailable until `ml/artifacts/model.onnx`, `labels.json`, and verified `calibration.json` are supplied.

## Data and evidence integrity

Read [`docs/DATASET.md`](docs/DATASET.md), [`docs/EVAL.md`](docs/EVAL.md), [`docs/FACTS.md`](docs/FACTS.md), and [`docs/SOURCES.md`](docs/SOURCES.md). `rules/golden_cases.csv` is a set of deterministic policy-engine fixtures; it is not a photographic benchmark and must not be used as ML training or evaluation data. The preliminary image pack is also not a benchmark until provenance, permissions, labels and object-level splits are verified by people.
