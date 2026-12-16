# Web prototype

The UI is served by the FastAPI app at `/` and uses the rule engine through `/api/decide` and `/api/compare`. It is intentionally a no-build, accessible manual lookup prototype. The current repository has no trained image model; the interface says so and does not pretend to classify a photo. Once verified model artifacts are present, the backend’s ONNX adapter can expose `/api/predict`.

Run from the repository root: `uvicorn backend.app.main:app --reload`, then open `http://127.0.0.1:8000`. Select a municipality, item category and any relevant attributes. Unknown answers are expected for unsupported rules or missing attributes.
