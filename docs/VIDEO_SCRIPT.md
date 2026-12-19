# Video script v2 (honest version, rules-first)

Target: about 1:45, maximum 3:00. 1920x1080. English voice, English subtitles (`docs/VIDEO_SUBTITLES.srt`). No numbers, no accuracy claims, no "recognises photos": the photo classifier is not trained, so the demo uses manual item selection.

Silent screen recordings (made from the real app) cover the four demo scenes; the voice-over is recorded by a team member and laid over them.

| Time | Visuals | Voice-over |
|------|---------|------------|
| 0:00-0:15 HOOK | Compare screen, beverage carton, three cities | This is a drinks carton. In one city it goes in the paper bin. In another it goes in mixed recycling. Most apps just say "recyclable" and stop there. |
| 0:15-0:35 IDEA | Home screen | Bin-Truth answers with the rule of your city, and shows where the rule comes from. If it has no reliable rule, it says so instead of guessing. |
| 0:35-0:55 DEMO 1 | Rieti result with the quoted line and source link | Pick Rieti and the carton. The answer is the blue paper bin, with the exact line from the ASM leaflet and a link to it. |
| 0:55-1:20 DEMO 2 | Compare screen, soiled cardboard | Now a greasy pizza box. Cambridge says black residual bin. Rome says organic. Rieti says: unknown rule. The leaflet excludes heavily soiled paper but never mentions pizza boxes, so Bin-Truth does not invent an answer. |
| 1:20-1:40 DEMO 3 | Follow-up question screen | When the answer depends on something we do not know, it asks one question, only if the answer would change the bin. |
| 1:40-1:55 HOW IT WORKS | `docs/images/06_architecture.png` | One YAML file per city, every rule with a page and a quote. A validator checks them on every push. A photo classifier is built but not trained yet, so it is switched off. |
| 1:55-2:05 CLOSE | Logo, repo URL | Bin-Truth. The right bin, for your city, with the source. |

## Rules for the final cut

- Do not say or show any accuracy, percentage or impact figure.
- Say clearly that the demo is manual item selection.
- Rieti covers only the ASM door-to-door zones in the leaflet; Rome's soiled-cardboard rule comes from AMA's June 2021 household guide.
- Voice recorded by a team member; no AI voice unless it is disclosed.
- Register every image and clip in `docs/ASSETS.md` before use.
