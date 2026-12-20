# AI use and human-review boundaries

Last updated 2026-12-20. This file lists where AI assistants were used and what people on the team still own.

## What AI assistants did

- **Rules and sources (roles A/D).** Claude (Anthropic) and Manus helped draft the repository structure, the municipality YAML files, the citation validator and the tests. On 2026-12-19 an assistant re-read the official ASM Rieti leaflet, the Greater Cambridge pages and AMA Roma's June 2021 household guide with an automated page reader and compared each quoted phrase. It replaced an unverifiable AMA FAQ citation with the 2021 guide, which changed Rome's soiled-cardboard rule from paper to organic. This was an automated read. AMA's battery and textile pages, and the ASM "porta a porta 2026" page, could not be retrieved.
- **ML pipeline (role B).** Manus helped write data preparation, frame extraction, training and ONNX export, calibration, evaluation and the volunteer-study bootstrap code, with tests. The pilot model (`pilot_v1`) was trained by running that code on the team's photos.
- **Web app and docs (role C and A).** Assistants helped write parts of the web interface, API tests, the Dockerfile and CI, the Devpost draft, the video script and subtitles, the evidence pack and the screenshots/diagram in `docs/images/`. Screen recordings for the video were produced by running the real app.
- **A separate Manus project** (a React/TypeScript app with fictional cities and a demo classifier, found in the team Drive on 2026-12-20) is **not** part of this repository or submission.

## What AI did not do

- AI did not label, verify or generate any benchmark photo. Labels were made by one team member and rechecked by a second member on a 20% sample (`docs/LABEL_VERIFICATION.md`). The class and description text that first appeared in the label files was suggested by an assistant from visual inspection; the team states that all 339 labels were then verified by people.
- AI did not choose the abstention target or lower it to get more answers. The test split was opened once (`docs/EVAL_pilot.md`).
- AI did not create, simulate or complete any participant data. The volunteer answers were recorded by people. An assistant only ran the team's bootstrap script on the recorded file (2026-12-20); the numbers in `docs/STUDY.md` come from that script's output.
- AI did not submit the Devpost entry, record the voice-over, or approve any source.

## Human review still due

A team member must open each cited source and confirm the quotation and its applicability to the address or service area, especially AMA's battery and textile pages. Municipal interpretations are not legal or official advice. The recorded reviewer names in the label files are generic roles; the team keeps the real record.
