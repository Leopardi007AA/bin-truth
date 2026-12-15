# FACTS (single source of truth for all texts)

Rules: only true, verified facts. Every number has a source (file or study) and a date. Paste this file into any AI prompt that writes text and say: "Use ONLY the facts below. If a fact is missing, write [DATA MISSING]. Do not invent numbers, sources or features."

Owner: role A. B, C and D add their facts by 21:00 every day.

## Product (verified)

- Bin-Truth takes a photo of one waste item and returns the right bin for the selected city.
- Every answer shows the reason and a citation to the official municipal document (original wording and English translation).
- The app asks follow-up questions only when the answer changes the bin in that city.
- If confidence is below threshold tau, the app abstains and asks for another photo or a manual choice.
- The Compare screen shows the same item in three cities.
- Scope: 3 cities, 12 item classes, one item per photo.

## Model (fill from docs/EVAL.md, role B)

- Classes: 12 (see `rules/taxonomy.yaml`).
- Accuracy (95% CI): [DATA MISSING]
- Confident-but-wrong rate at tau: [DATA MISSING]
- ECE before / after temperature scaling: [DATA MISSING]
- Benchmark size: [N] photos of [M] real objects: [DATA MISSING]
- Date of numbers: [DATA MISSING]

## Rules and cities (role D)

- Cities chosen: [DATA MISSING]
- Number of rules with citation per city: [DATA MISSING]
- Hours to add the third city: [DATA MISSING]

## Volunteer study (role D)

- n volunteers / k items: [DATA MISSING]
- Wrong-bin rate without app / with app: [DATA MISSING]
- Notes and limits: [DATA MISSING]

## Official statistic on the problem (role A)

- Statistic, source, page, date: [DATA MISSING] (if no verified source is found, we use no statistic)

## Delivery log

| Date | Fact | Source | Added by |
|------|------|--------|----------|
| 2026-12-15 | Repository created, MIT license | GitHub | A |
