# How we used AI

Method: **AI proposes, humans verify.** Every file in this repository can be explained by at least one team member. One line per area, not every prompt.

| Area | Tool used | Purpose | What humans verified |
|------|-----------|---------|----------------------|
| Web interface code | [tool name] | Draft React/Tailwind screens from the screen spec | Ran it, read every file, reviewed in a pull request |
| Backend, tests, CI, utility scripts | [tool name] | Draft code and tests | Tests run green; code reviewed by a second person |
| Rule drafts (YAML) | [tool name] | Draft rules from official documents | Every rule checked page by page against the official document |
| Golden test cases | [tool name] | Generate from finished YAML | Spot check against the source |
| Text drafts (README, Devpost, model card, dataset) | [tool name] | Draft from `docs/FACTS.md` | Facts and numbers checked against `docs/EVAL.md` and the study |
| English check and subtitles | [tool name] | Language corrections, SRT draft | Timing and meaning checked by a person |

## Not done with AI

- Benchmark labels (so the evaluation is not circular)
- All numbers and results (taken only from `results.json`, `docs/EVAL.md` and the volunteer study)
- Verification of rules against official documents
- Volunteer study data
- Method decisions: data split, when the test set is opened, choice of the threshold tau
- Sources, citations and statistics about the problem
- No personal data, keys or secrets are pasted into chatbots

_Update the tool names and add areas as the work evolves._
