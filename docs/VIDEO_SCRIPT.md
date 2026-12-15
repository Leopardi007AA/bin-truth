# Video script v1 (with placeholders)

Target: 2:30-2:50, maximum 3:00. 1920x1080, 30 fps. English voice, English subtitles. Placeholders are replaced only with numbers from `docs/EVAL.md`. About 130 words per minute.

| Time | Visuals | Voice-over |
|------|---------|------------|
| 0:00-0:15 HOOK | Close-up of a milk carton in a hand, then two phone screens side by side (City A and City B) showing different bins | This is a milk carton. In one city it goes in the paper bin. In another, it goes with plastic and metal. Most recycling apps just say "recyclable", and stop there. |
| 0:15-0:35 PROBLEM | On-screen text with ONE verified statistic and its source (or none). Photos of different bins | Wrong-bin mistakes are a major reason recycling gets contaminated. Not because people don't care, but because the rules change from city to city, and nobody has time to read a forty-page guide. *(Keep this sentence only if a verified source is in docs/SOURCES.md.)* |
| 0:35-1:25 DEMO 1 | Live phone screen: pick city, take photo, follow-up question, result with citation, then Compare screen with 3 cities | Meet Bin-Truth. Pick your city, take a photo. Bin-Truth recognizes the item, asks only the question that matters here, is it greasy, and shows the right bin, with the exact line from your city's official guide. Switch cities and the answer changes. Same carton, three cities, three answers. |
| 1:25-1:55 DEMO 2 | Blurry photo -> "I'm not sure" -> second photo. Then risk-coverage chart | And when it isn't sure, it says so. This photo is blurry, so Bin-Truth refuses to guess and asks for another shot. We tuned that threshold on separate calibration photos. When it does answer, it is right [X] percent of the time on our held-out benchmark. |
| 1:55-2:25 EVIDENCE | Clean slide with 3 big numbers and benchmark photos | We built our own benchmark: [N] photos of [M] real objects, labeled by hand and never used for training. Overall accuracy is [X] percent, with confidence intervals in the repo. In a small pilot, [n] volunteers made [Y] percent fewer wrong-bin mistakes with the app. |
| 2:25-2:50 FEASIBILITY + CLOSE | Architecture diagram (10 s), then logo, tagline, app and repo URLs, 3 s credits | Adding a city takes one document and one file. It took us [Z] hours for our third. It runs on a phone, it is open source, and it costs almost nothing to host. Next: a pilot with a local waste operator. Bin-Truth. The right bin, for your city. |

## Shooting checklist (Friday 18 December, 16:00-21:00)

- App online on a public URL, tested on a phone with mobile data; demo mode ready as plan B.
- Three real items: milk carton, greasy pizza box, dirty tub. A blurry photo ready for the abstention scene.
- Phone: Do Not Disturb on, battery above 80%, brightness high.
- Quiet room, voice recorded sentence by sentence, noise reduction and normalise to -1 dB.
- No recognisable faces, brands in the foreground, or plates.
- Hand over to D by 21:30: `06_video_raw` with voice WAV, phone recordings, computer recordings, real shots, final script, numbers, images.
