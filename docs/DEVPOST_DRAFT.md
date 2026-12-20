> Final Devpost text for Arbiter Hacks V1, aligned with `docs/FACTS.md`, `docs/EVAL_pilot.md` and `docs/evidence.md`. Update this file if any of those change.

# Devpost text (English)

**Title:** Bin-Truth

**Elevator pitch:** City-specific bin guidance, with sources.

## Theme: Rethinking Waste

Recycling streams get contaminated when items go into the wrong bin, and the right bin depends on each municipality's own rules: beverage cartons, greasy cardboard, glass with caps. Generic guides name the material and ignore local rules. Bin-Truth targets one specific failure: wrong-bin disposal caused by confusion about local rules.

**How we measure it.** We have not measured real-world impact and we claim none. We measure in three steps. (1) A held-out photo benchmark of real household items, never used for training. Only a pilot exists so far (9 test objects, results below). (2) A small volunteer pilot comparing wrong-bin rates with and without the app: 10 volunteers chose the wrong bin for 37% of items without the app and 12% with it, a difference of 25 percentage points (95% interval 17 to 33). It is a small pilot, not proof that the app works in general. (3) A field pilot with a waste operator, comparing contamination or rejection rates in pilot streets before and after launch. This step is planned, not done.

## Inspiration

A beverage carton goes into the paper bin in Rieti. In Cambridge it goes into the mixed recycling bin, with plastic, metal and glass. Both answers come from official municipal sources. The same item can have different answers in different places, and the package does not tell you which one applies to you.

## What it does

Bin-Truth tells you which bin an item goes in for your municipality, and why. You choose a city and an item category. The app returns the bin, the reason, the quoted line from the official guide and a link to the source. It asks a follow-up question only when the answer changes the bin, for example whether cardboard is soiled. When the sources do not give a defensible answer, it says "unknown rule" instead of guessing. The Compare screen shows the same item in all three cities.

The interface has a photo scan screen, but the demo does not recognise photos. Our pilot classifier is too weak to use, so scanning abstains and the app offers the 12 manual item categories. The public demo is a static page: nothing is uploaded and no model runs.

## How we built it

Each municipality is one YAML file. Every rule carries a citation with a short quote, and a validator checks this. A deterministic rules engine returns one of three outcomes: a cited bin, a follow-up question, or an explicit "unknown rule". A FastAPI backend and a plain HTML, CSS and JavaScript interface sit on top. The registry has 40 cited rules for Rieti (limited to the ASM door-to-door zones), Rome and Cambridge. 72 deterministic test cases run in GitHub Actions on every push.

We also built the vision side as a pilot: a team-collected photo set (339 photos, labels checked by a second person on a 20% sample), an EfficientNet-B0 classifier trained on it, temperature scaling, an abstention threshold and a one-shot frozen evaluation, exported to ONNX. The numbers are in the Results section.

## Results

**Rules.** 40 cited rules in 3 municipalities, 72 passing deterministic test cases. These test the rule logic, not recycling behaviour. For soiled cardboard, Cambridge returns residual waste, Rome returns organic waste (AMA 2021 household guide), and Rieti returns "unknown rule", because the ASM leaflet does not say how dirty is too dirty.

**Photo pilot.** On a frozen test of 25 photos of 9 objects, opened once, the classifier reached 24% top-1 accuracy (object-clustered 95% interval 6% to 37%) and macro-F1 of 0.13. Temperature scaling lowered the expected calibration error from 0.37 to 0.18, which is still high. The calibrated threshold never reached our 95% target, so the model answered 0 of 25 photos. That is the correct behaviour for a model this weak, and we did not lower the target to make it answer. The classifier is therefore not used in the demo.

**Volunteer pilot.** 10 volunteers each decided the bin for 10 items without the app and for 10 items with it, 100 decisions per condition. The wrong-bin rate was 37% without the app (37 of 100) and 12% with it (12 of 100). The difference is 25 percentage points, with a 95% interval of 17 to 33 from a paired bootstrap that resamples whole volunteers. Every volunteer made fewer or equally many mistakes with the app. This is a small pilot: it does not control for learning effects, observer bias or sampling, and it says nothing about contamination in real collection streams.

**Not measured.** Per-city right-bin rate of the full pipeline, contamination reduction, environmental impact, time to add a city.

## Challenges

Official documents are ambiguous or limited to a zone or collection mode. Rieti's leaflet covers specific door-to-door zones, and Rome's collection varies by neighbourhood. We encoded these limits as "unknown rule" or follow-up questions rather than guessing. The second challenge was data: in one week we collected 339 photos, but only 9 test objects and 9 calibration objects, far below the 84 and 36 we planned. With a calibration set that small, the abstention rule cannot return a real threshold, so we kept the model switched off and documented why (docs/ABSTENTION_DIAGNOSIS.md).

## Accomplishments that we're proud of

Every supported rule has a citation, and a validator and CI check the registry. The app says what it does not know. We reported a weak pilot result as it was instead of tuning until it looked good.

## What we learned

The material is not the answer: the same item has different answers in different cities. A tool that can say "I don't know" is more useful than one that always answers. Asking a question only when it changes the bin is better than asking everything. And a calibration set needs enough photos before a confidence threshold means anything.

## Limitations

Three cities only, and Rieti covers only the ASM door-to-door zones. Rules can differ by address and change over time. Manual item selection, no photo recognition in the demo. The pilot classifier is weak (24% top-1, 9 test objects) and the benchmark is small. The volunteer pilot has only 10 people and 10 items per condition, and it does not control for learning effects or observer bias. No impact measurement on real collection streams. The final human review of the source interpretations is still pending, in particular AMA's battery and textile pages.

## What's next

Collect the full photo benchmark (84 test and 36 calibration objects), then retrain and recalibrate on a new, unopened test set. Repeat the volunteer pilot with more people and more cities. Run a field pilot with a waste operator. Let municipalities submit their own rule files, with human review.

## How we used AI

AI assistants (Claude and Manus) helped draft code, tests, the first pass of the rule YAML from official sources, and documentation. People label and check the photos, and every number comes from the evaluation scripts. No benchmark label, result or study data was generated by AI: the volunteer answers were recorded by people, and an assistant only ran our bootstrap script on the recorded file. Details: docs/AI_USAGE.md in the repository.

## Credits

Rule sources: ASM Rieti, AMA Roma, Greater Cambridge Shared Waste and Cambridge City Council (see docs/SOURCES.md). Screenshots and diagrams are our own. Image, audio and font credits: see docs/ASSETS.md.
