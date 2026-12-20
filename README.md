# Bin-Truth

**Cited disposal guidance for the bin rules of your municipality.** The app includes photo capture/selection UI, but the public Pages build is static and does not run image inference. The tracked pilot ONNX model is not reliable photo recognition and must not be presented as such.

Built for Arbiter Hacks V1 · Theme Track: *Rethinking Waste*.

## Current status (20 Dec 2026)

- Three municipality rule registries with citations: Rieti (limited to the ASM door-to-door zones in its leaflet), Rome and Cambridge, England. 40 cited rules and 72 deterministic golden cases; the validator and CI pass.
- Deterministic rules engine, API, responsive Scan/Question/Result/Abstain/Compare/Info UI, manual lookup and a six-scenario `?demo=1` rule-flow mode. On static Pages, scanning honestly abstains and offers the 12 manual item categories.
- 339 team-collected photos with labels recorded as verified, including an independent 20% recheck (see `docs/LABEL_VERIFICATION.md`).
- The tracked EfficientNet-B0 pilot (`pilot_v1`) loads in FastAPI. On its frozen 25-photo, 9-object test it reached 24% top-1 accuracy and answered 0/25 at threshold τ=1.01 (zero coverage). The API therefore abstains; the static Pages app has no API endpoint and does not upload photos. See `docs/EVAL_pilot.md`.
- Static GitHub Pages demo: <https://leopardi007aa.github.io/bin-truth/> (manual rule decisions; uploaded photos stay in the browser and do not trigger inference). Demo video: <https://youtu.be/NySAaNkSeOE>. Devpost entry: <https://devpost.com/software/bin-truth>. Volunteer pilot (10 volunteers, 100 decisions per condition): wrong-bin rate 37% without the app, 12% with it; see `docs/STUDY.md`. Small pilot, no impact measurement on real collection streams.
- Rule sources were re-read on 2026-12-19 (`docs/SOURCES.md`); final human review is still due, especially AMA's battery and textile pages.
- Evidence summary: `docs/evidence.md`.

## Why this project

A material label alone does not determine what a person should do: local collection systems and item conditions vary. Bin-Truth keeps visual class recognition separate from cited local rules. The current demo uses manual item selection, asks for attributes when the answer changes, and abstains where a source does not provide a defensible answer.

## What is implemented vs. planned

| Component | Status |
|---|---|
| Municipal rules and normalized streams | Prepared for three cities; final human source review pending |
| `ok` / `need_info` / `unknown_rule` rules engine | Implemented with unit tests |
| API, city comparison and judge-facing UI | API-backed locally; Pages demo uses exported rules, supports manual decisions, and honestly abstains on photo scans |
| ONNX serving adapter | Real pilot model/calibration are tracked and load in FastAPI; the frozen threshold forces abstention, with zero test coverage |
| Data preparation, training/export, calibration, freeze and evaluation | Pilot run completed on a small split; final benchmark not run |
| Team photos | 339 photos, labels recorded as verified (20% recheck); pilot split only |
| Full benchmark (84 test / 36 calibration objects) | Not reached; pilot has 9 and 9 |
| Demo video | Published on YouTube (link above) |
| Volunteer pilot | Done: 10 volunteers, 37% to 12% wrong-bin rate (`docs/STUDY.md`) |
| Impact claims | None; the only accuracy figure is the pilot result in `docs/EVAL_pilot.md` |

## Repository layout

```text
rules/        taxonomy, cited municipality YAML, deterministic golden_cases.csv
backend/      FastAPI, rules engine, shared image preprocessing, optional ONNX adapter, tests
web/          no-build Scan, manual lookup, city comparison, Info and demo-mode UI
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

Open `http://127.0.0.1:8000`. The API loads the tracked `pilot_v1` artifacts and exposes `/api/classify`; with the current frozen threshold (τ=1.01) the classifier abstains rather than making a low-confidence prediction. `/docs` shows the API schema. The GitHub Pages demo is static, uses `web/rules.json`, and does not host FastAPI or upload photos; regenerate the JSON after editing the YAML registries and run the parity check before publishing. The Docker image includes only the runtime ONNX/calibration artifacts; CI is configured to build it and smoke-test the UI, health endpoint, and real model abstention. This repository does not yet configure a stable hosted API or deploy the container. To build and run locally, use `docker build -t bin-truth:local .` and `docker run --rm -p 8000:8000 -e PORT=8000 bin-truth:local`.

## Data and evidence integrity

Read [`docs/DATASET.md`](docs/DATASET.md), [`docs/EVAL.md`](docs/EVAL.md), [`docs/FACTS.md`](docs/FACTS.md), and [`docs/SOURCES.md`](docs/SOURCES.md). `rules/golden_cases.csv` is a set of deterministic policy-engine fixtures; it is not a photographic benchmark and must not be used as ML training or evaluation data. The photo set is a small pilot (9 test objects); it is not the final benchmark.
