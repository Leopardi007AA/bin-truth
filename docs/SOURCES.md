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
| `ama-glass` | AMA Roma, [Vetro](https://www.amaroma.it/it/dove-si-butta/6485-vetro) | Green bells accept glass packaging; remove plastic, cork and metal caps and sort them separately; do not use bags | Direct page extraction on 2026-12-16. |
| `ama-paper-faq` | AMA Roma, [FAQ: carta e cartone](https://www.amaroma.it/it/contatti-e-segnalazioni/faq-domande-frequenti/1611-cosa-va-nella-carta-e-cartone) | One direct extraction returned pizza boxes, clean or greasy, and beverage cartons in paper | A second extraction returned the FAQ contact shell instead; recheck the live page before relying on item-specific exceptions in public guidance. |
| `ama-batteries` | AMA Roma, [battery collection containers](https://www.amaroma.it/it/servizi/contenitori-pile-e-batterie-esauste) | Dedicated containers and collection centres for household batteries; distinct pathway for vehicle lead batteries | Do not treat vehicle batteries as household cells. |
| `ama-textiles` | AMA Roma, [textile/clothing/accessory collection](https://www.amaroma.it/servizi/contenitori-tessili-abiti-e-accessori-di-abbigliamento-usati) | Closed bags; textiles, used clothing, shoes/accessories must be dry and clean | Dedicated collection points, not a general recycling bin. |

## Cambridge, England

| ID | Official source | Supports | Scope / caveat |
|---|---|---|---|
| `gcw-bins` | Greater Cambridge Shared Waste, [What are your bins for?](https://www.greatercambridgewaste.org/what-are-your-bins-for) | Blue mixed recycling, black residual, silver food caddy; paper, cardboard, cartons, glass, cans and plastics; batteries never inside bins | Page shows “last reviewed 26 November 2026” but also a next-review date earlier in 2026; rely on the page’s current service text, and re-check before release. |
| `gcw-items` | Greater Cambridge Shared Waste, [What goes in which bin?](https://www.greatercambridgewaste.org/residents/what-goes-in-which-bin) | Clean/dry cardboard; non-metallic clean film; dirty packaging and food-residue guidance | The model’s single `soiled` boolean cannot encode severity or cleanability; retain manual confirmation. |
| `cam-recycling-points` | Cambridge City Council, [Find a recycling point](https://www.cambridge.gov.uk/recycling-points) | Clean, dry textiles and shoes at local points; batteries and address/service guidance | Page’s stated review date is 24 April 2026 and next review date 15 October 2026; re-check current details before publication. |
| `gcw-food` | Greater Cambridge Shared Waste, [Weekly food-waste collections](https://www.greatercambridgewaste.org/food-waste/weekly-food-waste-collections) | Weekly household food waste service began in 2026; exceptions for bespoke underground systems; caddies/shared bins | Check collection-calendar/address details. |

## Event

Arbiter Hacks V1 official page: https://arbiter-hacks-v1.devpost.com/. The internal plan records the deadline and submission requirements; re-check the official page just before a submission. Devpost project draft/submission is intentionally left untouched per the team’s instruction.
