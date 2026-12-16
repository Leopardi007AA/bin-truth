# Architecture and implementation status

```text
[Browser]
  `web/` manual lookup + comparison UI
        | JSON rules request / optional image upload
        v
[FastAPI] backend/app/main.py
  |-- rules engine -> rules/municipalities/<slug>.yaml
  |-- optional ONNX adapter -> ml/artifacts/{model.onnx, labels.json, calibration.json}
  '-- shared preprocess -> backend/app/preprocess.py
        |
        v
JSON: ok + cited bin, need_info + question, unknown_rule, or model abstention
```

The local UI and rules API are implemented. The classifier adapter is prepared but unavailable: no model, labels or calibration is committed. The UI therefore uses manual class selection. No public deployment is configured; role C/team must select and set up its own host.

## Four product pillars

1. **Vision (planned):** 12-class image classifier; no model or performance claim exists yet.
2. **Rules registry:** one YAML file per municipality; each supported destination has an official-source citation.
3. **Adaptive questions:** ask for attributes only where candidate rules lead to different destinations.
4. **Abstention:** below calibrated `τ`, do not claim a predicted class; use manual choice or retake the photo. Unsupported municipal cases return `unknown_rule`.

## Taxonomy

The 12 image classes are in `rules/taxonomy.yaml`. In addition to the original fields (`soiled`, `has_cap_or_lid`, `glass_color`), `is_black_plastic` and `has_metallic_layer` were added because Cambridge rules distinguish those cases. These are rule attributes, not verified model outputs; the UI must ask the person and the model card remains clear that attribute inference is not implemented.

## API

| Method and endpoint | Purpose |
|---|---|
| `GET /api/health` | rules loaded and classifier availability |
| `GET /api/municipalities` | city slugs and scope caveats |
| `POST /api/decide` | municipality + taxonomy item + attributes -> `ok`, `need_info`, or `unknown_rule` |
| `POST /api/compare` | same item and attributes against every configured city |
| `POST /api/predict` | optional multipart image inference; 503 until all model artifacts/runtime are valid; abstains below `τ` |

Run with `uvicorn backend.app.main:app --reload`; OpenAPI docs are at `/docs`. The static manual UI is served at `/`.
