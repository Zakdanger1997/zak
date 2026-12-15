# I-MAK quotation system: decisions log

Every rule the system follows comes from an entry here. Entries are never edited after approval; a change is a new entry that supersedes the old one.

| ID | Date | Decision | Decided by | Status |
|---|---|---|---|---|
| D-001 | 2026-12-15 | The old web selector (`imak-reduktor-secim`) and other earlier tools/data are not used. Selection knowledge is built from scratch. | Zakaria İbrahim | Approved |
| D-002 | 2026-12-15 | A service factor below 1.0 is allowed only when that exact unit/ratio/motor combination is listed in the I-MAK catalogue rating tables. Otherwise it is rejected. | Zakaria İbrahim | Approved |
| D-003 | 2026-12-15 | The Selector works as an engineer and selects the unit itself from the original requirement. A distributor's i.Guide selection is treated as input to check, never copied as the answer. | Zakaria İbrahim | Approved |
| D-004 | 2026-12-15 | Every option requested in the latest customer request (fan, thermistor, brake, quantity, paint...) must appear in the offer or be listed as a deliberate, explained change. The Reviewer flags any difference against the latest request, not against earlier ones. | Zakaria İbrahim (from answer "maybe not the same request") | Approved |
| D-005 | 2026-12-15 | P.I. numbers today come from a manually updated proforma file. The system will need one controlled numbering register so a number is never reused. Exact format to be defined in Phase 4. | Zakaria İbrahim | Open: format pending |
| D-006 | 2026-12-15 | Historical learning reads only Zakaria İbrahim's own mailbox. Cases where the original data went to colleagues are kept, marked "original data not available". | Zakaria İbrahim | Approved |
| D-007 | 2026-12-15 | I-MAK option and type codes (G07, G09, 121, 213, 244, 447, OSG, DV...) are taken from the official catalogues on imakreduktor.com, with page references. | Zakaria İbrahim | Approved |
| D-008 | 2026-12-15 | For each product family, the newest catalogue revision on imakreduktor.com is the authoritative source for ratings and codes (list in `catalogues/CURRENT.md`). Older revisions are kept only to check old offers. When the website publishes a newer revision, it replaces the old one after a re-parse. Catalogue rows that fail a physics check are used only after a person has checked the page. | Zakaria İbrahim | Approved |
| D-009 | 2026-12-15 | Thermistor code: **447 = 3× PTC thermistor** is the code to use. Catalogue code 441 ("PTC X 1 thermistor") is old and is not used in new offers, even though the current catalogues still print it. 447 is not printed in any current catalogue; its wording comes from past offers ("447: 3X PTC Thermistor"). | Zakaria İbrahim | Approved |
| D-010 | 2026-12-15 | Brake codes are the same in every family, IRS included: **412 = EMF brake, 413 = Fatih brake**. The IRS catalogue's list (412 = Fatih, 413 = Other, IRS p18) is not used. | Zakaria İbrahim | Approved |
| D-011 | 2026-12-15 | MA/MK thermal power (`catalogues/data/mamk_thermal_power.csv`, catalogue p17) is a **hard limit**, used exactly as printed (the catalogue gives no reference conditions or correction factors). A unit whose power is above the "Gearbox without cooling" value is not offered without cooling. The selector shows which of the three printed cooling methods cover the power and a person chooses one; it never adds cooling, or its price, by itself. A "-" in the table means no value: that size/stage is not offered. | Zakaria İbrahim | Approved |

## Open follow-ups

| ID | Item | Owner |
|---|---|---|
| F-001 | Case C (Sumitomo Paramax replacement): confirm whether the customer was told about +40 mm shaft height and different foot holes. | Zakaria İbrahim |
| F-002 | Case A (NORD SK 7382): reason for the change from 9 rpm (June offer) to 11 rpm (December offer) is unknown. Not used as a rule. | Unresolved |
| F-003 | D-011: which power is compared with the thermal limit — the motor's rated power or the machine's absorbed power? Until answered, the selector uses the motor's rated power, which is the higher one, and says so in the case file. | Zakaria İbrahim |
