> Working draft only — not submitted. Before pasting into Devpost, confirm the event is still open, complete the source and asset review, and add the public video and project URLs. Do not add performance or impact claims without documented results.

# Devpost text draft (English)

**Title:** Bin-Truth

**Elevator pitch:** City-specific bin guidance, with sources.

## Theme: Rethinking Waste

Disposal instructions depend on local collection systems and sometimes on an item's condition. Bin-Truth explores how to make municipal guidance easier to use by connecting a manually selected item and city to a cited local rule. The prototype is rules-first; it does not currently recognise items from photographs.

## Problem and how we will measure it

The project targets confusion about which local collection stream accepts an item. We have not yet measured whether Bin-Truth reduces sorting errors. The planned evaluation is to compare people making disposal decisions with and without the prototype on a human-labelled set of real items, using independently checked labels and a pre-defined scoring protocol. We will report the sample size, baseline, correct-bin rate and uncertainty only after the study is run and its records are reviewed. A future field study with a waste operator would be needed to measure actual contamination or rejected loads. No outcome or impact is claimed at this stage.

## Inspiration

The same kind of item can receive different disposal instructions in different municipalities. Bin-Truth focuses on that local decision: show the applicable source, ask for a missing detail only when it changes the answer, and abstain when the available rule does not support a reliable answer.

## What it does

The current local prototype lets a user select a city and item manually. It returns an evidenced disposal stream, a follow-up question where a relevant attribute is missing, or `unknown_rule` when the available sources do not support a defensible answer. A comparison view illustrates how guidance differs across Rieti, Rome and Cambridge. The image classifier is unavailable; this is not a photo-recognition demo.

## How we built it

The project uses municipality-specific YAML rule registries with citations, a deterministic Python rules engine, a FastAPI backend, and a no-build HTML/CSS/JavaScript interface. The repository also contains data-preparation and model-serving code, but no image model has been trained or enabled. The rules validator and CI tests check software and policy fixtures; they are not a photographic benchmark.

## Results

There are no image-classification, calibration, user-study or environmental-impact results. On the current PR branch, the rules package has 40 cited rules across three municipalities and 72 deterministic golden cases. These cases test rule logic, not model accuracy or real-world recycling behaviour.

A preliminary pack of 180 images in 57 object groups exists in the repository. Its provenance, reuse permissions and annotations still need team review. It is not a verified benchmark or a basis for training or performance claims.

## Challenges

Municipal sources differ in scope and detail, and a citation does not automatically justify applying a rule to every address or item. We address this in the prototype by keeping city rules separate, attaching source evidence, and returning `unknown_rule` rather than guessing. The source interpretations still require final human review.

## What we are proud of

The project separates local policy from visual recognition, exposes source evidence in the interface, and includes explicit “need information” and “unknown” outcomes. The implementation is tested, but no user or environmental outcome has yet been established.

## What we learned

A reliable disposal answer needs more than an item category: locality, item condition and the limits of the source matter. Clear abstention is preferable to presenting an unsupported answer as certain.

## Limitations

The interface is a local prototype, not a verified public deployment. It uses manual item selection; no trained image classifier, rights-cleared benchmark, human-checked image labels, calibration, volunteer study or impact measurement is available. Rules cover only the cited sources and may have address or service-area limits. Final source and asset review is pending.

## What's next

Complete a human review of municipal sources; resolve the preliminary image package's provenance and permissions; collect and independently label suitable data; run the pre-registered calibration/test and volunteer protocol; then record a public demo and evaluate before making performance claims.

## How we used AI

AI assistants helped inspect project materials and draft implementation code, tests and an initial structure for municipality rules. No classifier was trained and no benchmark labels or metrics were generated in this recovery. Municipal interpretations, image permissions and any future labels require human review. See [`docs/AI_USAGE.md`](AI_USAGE.md).

## Built with

Python, FastAPI, YAML, HTML, CSS, JavaScript, pytest, GitHub Actions.

## Try it out

- **Source code:** https://github.com/Leopardi007AA/bin-truth
- **Hosted app:** none verified; run locally using the repository README.
- **Public demo video:** pending recording and upload.

## Credits

Add the final team-member names and credits for every image, font, audio track and clip used in the submitted page/video after completing `docs/ASSETS.md`. Do not publish assets whose source or permission is unclear.
