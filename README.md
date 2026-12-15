# Bin-Truth

**Snap a photo, get the right bin for YOUR city's rules.**

Built for Arbiter Hacks V1 · Theme Track: *Rethinking Waste*.

- Live app: _[link coming soon]_
- Demo video: _[link coming soon]_
- Devpost: _[link coming soon]_

> Status: work in progress (sprint 14-20 December 2026). Numbers on this page come only from `docs/EVAL.md`.

## The problem

Recognising the material of a waste item is not enough. Disposal rules change from one municipality to another: beverage cartons, greasy pizza boxes, glass with caps. Generic apps say "recyclable" and stop there, so the item can end up in the wrong bin.

## What Bin-Truth does

1. **Calibrated vision.** An image classifier with 12 classes and calibrated probabilities (temperature scaling).
2. **Rules registry.** One YAML file per municipality. Every rule cites the official document and page.
3. **Adaptive questions.** The app asks only what changes the answer in that city (for example: "is it greasy?").
4. **Abstention.** Below a confidence threshold the app says "I'm not sure" and asks for a second photo or a manual choice.

The **Compare** screen shows the same item with the right bin in three different cities.

## Repository layout

```
README.md  LICENSE  MODEL_CARD.md  Dockerfile
docs/        ARCHITECTURE, EVAL, DATASET, FACTS, AI_USAGE, SOURCES, ASSETS, ROADMAP
rules/       taxonomy.yaml, municipalities/<slug>.yaml, golden_cases.csv
benchmark/   photos/, labels.csv, README.md
ml/          notebooks/, src/, artifacts/ (model.onnx, labels.json, calibration.json)
backend/     app/ (FastAPI + rules engine), tests/
web/         React + TypeScript + Tailwind PWA
```

## Run locally

_To be completed by role C once the backend and web app are merged._

## How we used AI

We use AI assistants to speed up code, tests, rule drafts and text drafts. Labels, numbers, study data and every rule-to-source check are done by humans. Details per area: [`docs/AI_USAGE.md`](docs/AI_USAGE.md).

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Evaluation](docs/EVAL.md)
- [Dataset](docs/DATASET.md)
- [Sources](docs/SOURCES.md)
- [Assets and credits](docs/ASSETS.md)
- [Roadmap](docs/ROADMAP.md)

## License

Code: MIT (see `LICENSE`).
