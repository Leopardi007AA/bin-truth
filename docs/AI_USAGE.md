# AI use and human-review boundaries

AI assistants were used to help inspect the repository and team guides, draft implementation code/tests, and structure a first pass of the municipality rule YAML from official source material. The online page/PDF text was checked against official city/waste-service sources during preparation on 2026-12-16. This is **not a claim that role A or D has completed the final manual sign-off**: a team member must still verify each live citation and applicability to the relevant address/service before submission. On 2026-12-19 the AMA paper FAQ citation was replaced with AMA's June 2021 household guide, which was read in full; this changed Rome's soiled-cardboard rule from paper to organic. AMA's battery and textile pages could not be retrieved; open them and re-confirm the quotations before public release.

AI was not used to create, infer, or label benchmark photographs; no synthetic benchmark images or model metrics were created. All `rules/golden_cases.csv` rows are deterministic rule-engine fixtures, not image labels. Any future benchmark ground truth must be assigned and independently checked by people on the team.

No image classifier was trained in this recovery because the team reports that real image collection is at zero. The model card and evaluation docs explicitly mark weights, labels, calibration and performance results as absent. No Devpost changes or technical account creation for roles B/C were made.

## Role B implementation on 2026-12-18

Manus read the role B guide and repository, then helped write dataset preparation, frame extraction, training/ONNX export, artifact validation, calibration, final evaluation, volunteer-study bootstrap, operational commands and tests. Work was split across implementation agents and integrated against the existing API and taxonomy. Automated checks validate software behavior; temporary deterministic test images/arrays do not represent collected waste or measured model performance.

The team explicitly confirmed that no real photos/videos have been collected. No benchmark labels were inferred, no public image dataset was downloaded, and no final trained model, calibration or performance figures were fabricated. The original Kaggle and TACO source pages were opened to document class/permission constraints. The team must review the code and methodology, collect and independently label real data, approve source permissions and run the scientific pipeline before claiming ML results. No Devpost submission or account creation was performed.
