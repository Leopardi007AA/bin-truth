# Municipal rule registry

One YAML file per city. `rules` are backed by current official municipal/waste-service sources, include short citations, and map local bin names to normalized streams. `unknown_rules` records source-backed gaps or attribute combinations with no defensible answer; an omitted/unknown destination is never silently converted to residual. The API also returns `unknown_rule` when no covered rule matches.

Rieti’s linked ASM leaflet is explicitly limited to its described door-to-door zones and is undated. Rome has both street and door-to-door methods; check the address. Cambridge uses a shared local service, with food-waste collection started in 2026 and address-specific exceptions. Read each YAML `scope` and `limitations` before relying on a result.

`golden_cases.csv` contains deterministic, human-authored rule-engine fixtures only. It is not the 120-object photo benchmark, contains no model predictions, and must not be used as training/validation/test image data.
