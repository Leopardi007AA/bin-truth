# Video script v3 — rules-first, evidence-led

**Target runtime:** 2:45 (must stay within 2:30–2:50). 1920×1080. English voice-over and English subtitles in `docs/VIDEO_SUBTITLES.srt`. The screen demo uses manual item selection; photo classification is not active. The timing below includes short visual holds so the finished edit remains within the target. Record only after the team has rechecked the on-screen municipal citations.

| Time | Visuals | Voice-over |
|---|---|---|
| 0:00–0:15 — Hook | Three-city compare screen; show a beverage carton and city labels. | A drink carton looks simple, but its correct destination can change by municipality. The label on the package alone does not tell you which local collection stream to use. |
| 0:15–0:35 — Idea | Home screen, then select city and item manually. | Bin-Truth is a rules-first prototype for that decision. Choose a city and an item manually; the interface returns a cited local instruction, asks a follow-up when a missing detail matters, or says unknown rather than inventing an answer. |
| 0:35–0:55 — Demo 1 | Rieti result; show the source quotation and open the ASM leaflet link. | In the Rieti example, select a beverage carton and read the rule attached to the ASM leaflet. This coverage is limited to the door-to-door zones described by that leaflet, not every address in the province. |
| 0:55–1:20 — Demo 2 | Compare a food-soiled cardboard box across Cambridge, Rome and Rieti; keep source citations visible. | Now compare a food-soiled cardboard box. Cambridge's cited guidance routes it to residual waste; Rome's 2021 AMA household guide supports the current organic-waste rule; for Rieti, the available leaflet does not provide a defensible rule, so the app abstains. Follow each source on screen; these examples are not universal rules. |
| 1:20–1:55 — How the decision works | Manual item fields; show `need_info`, then `unknown_rule`; no photo upload or classifier UI. | Bin-Truth does not currently recognise objects from photos. This demonstration uses manual item selection. The prototype separates item attributes from municipality rules and only shows an answer when the rule and evidence support it. If a missing detail changes the outcome, it can ask for that detail; if the sources do not settle the question, it returns unknown. |
| 1:55–2:15 — What is implemented | Show rule registry, citations, validator output and test summary. | On this branch, the policy engine contains 40 cited rules across three municipalities and 72 deterministic golden cases. Those test the rule logic and software; they are not photo-classification results, sorting-accuracy measurements or environmental-impact evidence. |
| 2:15–2:35 — Limits and data | Show dataset status card with 180 preliminary images / 57 groups; prominently show “not verified benchmark”. | A preliminary pack of 180 images in 57 object groups is in the repository. Its provenance, permissions and annotations still need review. It is not our verified benchmark. We have not trained a classifier or run a volunteer study. |
| 2:35–2:45 — Close | Logo and GitHub URL; end card, no unsupported hosted-app URL. | Next, review sources, verify data and evaluate with people before making performance claims. Bin-Truth: local guidance, with evidence. |

## Final-cut checklist

- Keep the finished runtime between **2:30 and 2:50**; target 2:45. Include the complete on-screen source citations and readable English subtitles.
- Say clearly that the demo uses manual item selection and that the photo classifier is not active. Do not imply that the app is publicly hosted.
- Recheck municipal source interpretations with a team member before recording, especially the AMA rule and the applicability of the cited service areas. Rieti coverage is limited to the ASM leaflet zones.
- Describe the 180-image package only as preliminary and unverified. Do not show identifiable people, private locations, or images before the team clears their provenance and permissions.
- Do not show or say accuracy, F1, calibration, user-study, contamination or impact results; none are measured.
- Record voice-over with a team member unless the use of an AI voice is explicitly approved and disclosed. Register each image, font, audio track and clip in `docs/ASSETS.md` before use.
- Publish/upload only after the team confirms contributors, assets, source review and final destination URL.
