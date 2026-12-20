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
| 2:15–2:35 — Limits and data | Show `docs/EVAL_pilot.md` results card: 339 photos, pilot test 24% top-1, always abstains; label it "pilot, not a benchmark". | We also trained a small pilot classifier on 339 photos we collected. On a frozen test of 25 photos it was right 24 percent of the time, and it never reached our confidence target, so it always says it is unsure. We report that as it is, and we do not use it in this demo. In a small pilot, ten volunteers made the wrong bin choice 12 percent of the time with the app, against 37 percent without it. |
| 2:35–2:45 — Close | Logo and GitHub URL; end card, no unsupported hosted-app URL. | Next, review sources, verify data and evaluate with people before making performance claims. Bin-Truth: local guidance, with evidence. |

## Final-cut checklist

- Keep the finished runtime between **2:30 and 2:50**; target 2:45. Include the complete on-screen source citations and readable English subtitles.
- Say clearly that the demo uses manual item selection and that the photo classifier is not active. Do not imply that the app is publicly hosted.
- Recheck municipal source interpretations with a team member before recording, especially the AMA rule and the applicability of the cited service areas. Rieti coverage is limited to the ASM leaflet zones.
- Describe the photos only as team-collected and the model only as a weak pilot. Do not show identifiable people or private locations in any photo.
- Only quote the pilot numbers in `docs/EVAL_pilot.md`, with their limits. Quote the volunteer pilot only as in `docs/STUDY.md` (small pilot, 10 volunteers). Do not say or show contamination or impact results; none are measured.
- Record voice-over with a team member unless the use of an AI voice is explicitly approved and disclosed. Register each image, font, audio track and clip in `docs/ASSETS.md` before use.
- Publish/upload only after the team confirms contributors, assets, source review and final destination URL.
