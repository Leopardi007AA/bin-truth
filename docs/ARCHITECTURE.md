# Architecture

```
[Phone / browser]
  React PWA (web/)
        | photo
        v
[FastAPI backend] (backend/)
  |-- classifier  -> onnxruntime: ml/artifacts/model.onnx (+ calibration.json, labels.json)
  '-- rules engine -> rules/municipalities/<slug>.yaml
        |
        v
JSON answer: bin, reason, citation, follow-up questions, abstention
```

Deploy: one Docker container. Backup plan: Hugging Face Spaces (Docker).

## Four pillars

1. **Calibrated vision**: 12-class fine-tuned image classifier, temperature scaling.
2. **Rules registry**: one YAML per municipality; every rule cites document and page.
3. **Adaptive questions**: ask only attributes that change the bin in that city.
4. **Abstention**: below threshold tau the app says "not sure".

## Taxonomy v1 (12 classes)

`paper`, `cardboard`, `carton_composite`, `glass`, `metal_can`, `plastic_bottle`, `plastic_container`, `plastic_film_bag`, `food_waste`, `battery`, `textile_shoes`, `other_non_recyclable`.

Attributes: `soiled`, `has_cap_or_lid`, `glass_color` (`clear` / `green` / `brown` / `unknown`).

## API

| Endpoint | Purpose |
|----------|---------|
| `POST /api/classify` | image -> predictions, `abstain`, `tau`, `model_version` |
| `POST /api/decide` | municipality + item + attributes -> `ok` / `need_info` / `unknown_rule`, bin, instruction, citation, questions |
| `GET /api/municipalities` | list of cities |
| `GET /api/compare` | same item across cities |
| `GET /api/health` | health check |

Full examples: see the team plan, section 0.3. Owner of this file: role C (role A created the stub).
