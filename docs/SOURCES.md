# Sources register (accessed 2026-12-16)

The registry prefers official municipality or contracted waste-service sources. A citation’s `page` field names the webpage section when the source is online rather than paginated. Rule entries include short original-language quotes (and an English translation for Italian sources). Access date is recorded; several municipal pages do not expose a publication/revision date. Human role A/D review remains required before these rules are presented as final public guidance.

## Rieti, Italy

| ID | Official source | Supports | Scope / caveat |
|---|---|---|---|
| `asm-zona-terminillo` | ASM Rieti, [Porta a Porta Terminillo leaflet](https://www.asmrieti.it/images/pdf/portaporta/Porta%20a%20Porta%20Terminillo%20opuscolo.pdf) | Blue paper/cardboard, beverage cartons, yellow plastic/metal packaging, green glass, brown organics, grey residual, and Casapenta collection-centre list | Undated leaflet; rules apply to the service/zone it describes. The paper/food examples leave some dirty-paper severity cases unresolved. |
| `asm-porta-a-porta-2026` | ASM Rieti, [door-to-door service and 2026 zone calendars](https://www.asmrieti.it/index.php/igiene-urbana/raccolta-porta-a-porta) | Confirms zones, 2026 calendars and that door-to-door covers most residential and non-domestic users | Does not prove every instruction applies to historic-centre or other collection modes. Verify by address. |

## Rome, Italy

| ID | Official source | Supports | Scope / caveat |
|---|---|---|---|
| `ama-territory` | AMA Roma, [Raccolta sul territorio](https://www.amaroma.it/it/servizi/raccolta-sul-territorio) | Blue paper/cardboard, yellow packaging plastics/metals, brown organic, green glass, grey residual; describes street and door-to-door methods | Collection mode and containers vary by neighbourhood. |
| `ama-plastic-metal` | AMA Roma, [Plastica e metalli](https://www.amaroma.it/it/dove-si-butta/6479-plastica-e-metalli) | Yellow bin is for packaging only; examples include bottles, cans, trays and bags, and non-packaging items are excluded | The rule engine’s plastic categories mean packaging only. |
| `ama-guida-famiglie-2021` | AMA Roma, [La raccolta differenziata a casa tua - guida per le famiglie (June 2021)](https://www.amaroma.it/public/files/raccolta-differenziata/2021/guida-famiglie-2021_Nuovi-Colori_web.pdf) | Beverage cartons (e.g. Tetra Pak) in blue paper (p. 4); paper and cardboard soiled with food not in paper, in brown organic (p. 4 and p. 10) | Dated June 2021; read in full on 2026-12-19. Newer AMA web pages may differ; re-check by hand. Replaces the earlier FAQ citation, which could not be verified and contradicted this guide for greasy pizza boxes. |
| `ama-batteries` | AMA Roma, [battery collection containers](https://www.amaroma.it/it/servizi/contenitori-pile-e-batterie-esauste) | Dedicated containers and collection centres for household batteries; distinct pathway for vehicle lead batteries | Do not treat vehicle batteries as household cells. |
| `ama-textiles` | AMA Roma, [textile/clothing/accessory collection](https://www.amaroma.it/servizi/contenitori-tessili-abiti-e-accessori-di-abbigliamento-usati) | Closed bags; textiles, used clothing, shoes/accessories must be dry and clean | Dedicated collection points, not a general recycling bin. |

## Cambridge, England

| ID | Official source | Supports | Scope / caveat |
|---|---|---|---|
| `gcw-bins` | Greater Cambridge Shared Waste, [What are your bins for?](https://www.greatercambridgewaste.org/what-are-your-bins-for) | Blue mixed recycling, black residual, silver food caddy; paper, cardboard, cartons, glass, cans and plastics; batteries never inside bins | Page shows “last reviewed 26 November 2026” but also a next-review date earlier in 2026; rely on the page’s current service text, and re-check before release. |
| `gcw-items` | Greater Cambridge Shared Waste, [What goes in which bin?](https://www.greatercambridgewaste.org/residents/what-goes-in-which-bin) | Clean/dry cardboard; non-metallic clean film; dirty packaging and food-residue guidance | The model’s single `soiled` boolean cannot encode severity or cleanability; retain manual confirmation. |
| `cam-recycling-points` | Cambridge City Council, [Find a recycling point](https://www.cambridge.gov.uk/recycling-points) | Clean, dry textiles and shoes at local points; batteries and address/service guidance | Page’s stated review date is 24 April 2026 and next review date 15 October 2026; re-check current details before publication. |
| `gcw-food` | Greater Cambridge Shared Waste, [Weekly food-waste collections](https://www.greatercambridgewaste.org/food-waste/weekly-food-waste-collections) | Weekly household food waste service began in 2026; exceptions for bespoke underground systems; caddies/shared bins | Check collection-calendar/address details. |

## Verification log (2026-12-19, automated read, not a human sign-off)

Checked by fetching the live page or PDF and searching for each quoted phrase:

- ASM Rieti Terminillo leaflet: all 11 checked phrases found. The leaflet is undated. It excludes heavily food-soiled paper and cardboard from paper, but does not mention pizza boxes, so soiled cardboard stays `unknown_rule` for Rieti.
- Greater Cambridge Shared Waste, "What are your bins for?" (page reviewed 26 Nov 2026) and "What goes in which bin?": quotes found. Food-waste page (reviewed 16 Dec 2026): quote found.
- Cambridge recycling points page: textile quote found, but the page's own review date (24 Apr 2026) and next-review date (15 Oct 2026) are past. It describes batteries in a "clear bag" on top of the bins, while our quote says "small tied plastic bag"; re-check the battery wording by hand.
- AMA Roma 2021 household guide: carton and soiled-cardboard statements found (see table).
- **Not verified:** AMA live pages for batteries and textiles and the old AMA FAQ (the site refused the automated reader); the ASM "porta a porta 2026" page was not retrievable.

A team member must still open each source and confirm it by hand.

## Figures we looked for and did not adopt

No official figure for the share of household items put in the wrong bin was found for Italy or England, so the project uses none. Related numbers exist but do not measure that: the Local Government Association reported 525,000 tonnes of household recycling rejected at sorting in 2019/20 (an association of councils, not a wrong-bin rate); the US EPA's Dec 2024 recycling report found 85% of respondents do not collect inbound contamination data. Do not cite these as project impact.

## Event

Arbiter Hacks V1 official page: https://arbiter-hacks-v1.devpost.com/. The internal plan records the deadline and submission requirements; re-check the official page just before a submission. Devpost project draft/submission is intentionally left untouched per the team’s instruction.
