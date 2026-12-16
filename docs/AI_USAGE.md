# AI use and human-review boundaries

AI assistants were used to help inspect the repository and team guides, draft implementation code/tests, and structure a first pass of the municipality rule YAML from official source material. The online page/PDF text was checked against official city/waste-service sources during preparation on 2026-12-16. This is **not a claim that role A or D has completed the final manual sign-off**: a team member must still verify each live citation and applicability to the relevant address/service before submission. AMA’s specific paper FAQ could not be retrieved by the text extractor in this session; manually open that source and re-confirm the exact quotation before public release.

AI was not used to create, infer, or label benchmark photographs; no synthetic benchmark images or model metrics were created. All `rules/golden_cases.csv` rows are deterministic rule-engine fixtures, not image labels. Any future benchmark ground truth must be assigned and independently checked by people on the team.

No image classifier was trained in this recovery because the team reports that real image collection is at zero. The model card and evaluation docs explicitly mark weights, labels, calibration and performance results as absent. No Devpost changes or technical account creation for roles B/C were made.
