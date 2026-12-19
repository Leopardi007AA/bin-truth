> Status 2026-12-19: placeholders below must be replaced only with verified facts. Rules-first submission: no recognition or impact claims.

# Devpost text draft (English only)

Rules: every `[X]` is replaced only with a number from `docs/EVAL.md` or the volunteer study. If a statistic has no verified source in `docs/SOURCES.md`, delete the sentence. Remove this header before pasting.

**Title:** Bin-Truth
**Elevator pitch (max ~60 chars):** Snap a photo. Get the right bin for YOUR city's rules.

---

**THEME: Rethinking Waste.**
Target problem: recycling streams are contaminated when items go into the wrong bin, and the "right" bin depends on each municipality's own rules (beverage cartons, greasy cardboard, glass with caps). Generic apps recognise the material but ignore local rules. Bin-Truth targets this specific failure: wrong-bin disposal caused by local-rule confusion.

HOW WE MEASURE IT:
1. Offline: on our own held-out benchmark ([N] photos of [M] real objects, never used in training) we report the end-to-end right-bin rate against a location-agnostic baseline, with 95% confidence intervals, plus the rate of confident-but-wrong answers at our abstention threshold.
2. Pilot: [n] adult volunteers sorted [k] real items with and without the app. The wrong-bin rate went from [a]% to [b]% (small pilot, not conclusive).
3. Next, in the field: with a waste operator, compare contamination or rejection rates in pilot streets before and after launch.
4. Feasibility: adding city C took [Z] hours.

## Inspiration
[Personal scene: one item that made us doubt in front of the bins. Then the fact: rules change from city to city. Add an official source only if verified.]

## What it does
Photo -> the right bin for your city, with the line from the official guide. It asks a question only when the answer changes the bin. When it is not sure, it says so. The Compare screen shows one item in three cities.

## How we built it
Fine-tuned image classifier (12 classes) -> temperature scaling -> abstention threshold -> YAML rules engine with citations -> web app. Our own benchmark, split by object; the test set was used once. Stack: Python, PyTorch, ONNX, FastAPI, React, TypeScript, Tailwind, GitHub Actions. [Architecture diagram]

## Results
No accuracy, calibration or volunteer-study numbers: there is no trained model and no human-labelled benchmark yet (see docs/EVAL.md). What can be stated: 40 cited rules in 3 cities, 72 golden test cases, a validator and CI that pass. Example of the three outcomes for a food-soiled cardboard box: Cambridge black residual, Rome organic (AMA 2021 guide), Rieti unknown rule.

## Challenges
Public photos differ from real phone photos (domain shift). Official documents can be ambiguous. Abstention versus user frustration. [How we solved each.]

## Accomplishments that we're proud of
Open benchmark, automated tests, a citation for every rule, app online. [Only verifiable items.]

## What we learned
One technical lesson (calibration) and one product lesson (ask less, but better).

## Limitations
3 cities, 12 classes, one item per photo, small benchmark, rules change over time, small pilot study.

## What's next
Pilot with a waste operator; cities uploading their own rules; on-device inference for privacy; rule updates with human review.

## How we used AI
[3-4 lines. Assistants for code and rule drafts. Labels, numbers and study data are human only. Everything verified. See docs/AI_USAGE.md.]

## Built with
python, pytorch, onnx, fastapi, react, typescript, tailwindcss, github-actions, deployxa

## Try it out
[App URL] · [GitHub repo] · [Video]

## Credits
[Authors and sources of every asset, from docs/ASSETS.md. Translations of municipal quotations by the team.]
