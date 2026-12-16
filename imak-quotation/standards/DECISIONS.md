# I-MAK quotation system: decisions log

Every rule the system follows comes from an entry here. Entries are never edited after approval; a change is a new entry that supersedes the old one.

| ID | Date | Decision | Decided by | Status |
|---|---|---|---|---|
| D-001 | 2026-12-15 | The old web selector (`imak-reduktor-secim`) and other earlier tools/data are not used. Selection knowledge is built from scratch. | Zakaria İbrahim | Approved |
| D-002 | 2026-12-15 | A service factor below 1.0 is allowed only when that exact unit/ratio/motor combination is listed in the I-MAK catalogue rating tables. Otherwise it is rejected. | Zakaria İbrahim | Approved |
| D-003 | 2026-12-15 | The Selector works as an engineer and selects the unit itself from the original requirement. A distributor's i.Guide selection is treated as input to check, never copied as the answer. | Zakaria İbrahim | Approved |
| D-004 | 2026-12-15 | Every option requested in the latest customer request (fan, thermistor, brake, quantity, paint...) must appear in the offer or be listed as a deliberate, explained change. The Reviewer flags any difference against the latest request, not against earlier ones. | Zakaria İbrahim (from answer "maybe not the same request") | Approved |
| D-005 | 2026-12-15 | P.I. numbers today come from a manually updated proforma file. The system will need one controlled numbering register so a number is never reused. Exact format to be defined in Phase 4. | Zakaria İbrahim | Closed by D-024 |
| D-006 | 2026-12-15 | Historical learning reads only Zakaria İbrahim's own mailbox. Cases where the original data went to colleagues are kept, marked "original data not available". | Zakaria İbrahim | Approved |
| D-007 | 2026-12-15 | I-MAK option and type codes (G07, G09, 121, 213, 244, 447, OSG, DV...) are taken from the official catalogues on imakreduktor.com, with page references. | Zakaria İbrahim | Approved |
| D-008 | 2026-12-15 | For each product family, the newest catalogue revision on imakreduktor.com is the authoritative source for ratings and codes (list in `catalogues/CURRENT.md`). Older revisions are kept only to check old offers. When the website publishes a newer revision, it replaces the old one after a re-parse. Catalogue rows that fail a physics check are used only after a person has checked the page. | Zakaria İbrahim | Approved |
| D-009 | 2026-12-15 | Thermistor code: **447 = 3× PTC thermistor** is the code to use. Catalogue code 441 ("PTC X 1 thermistor") is old and is not used in new offers, even though the current catalogues still print it. 447 is not printed in any current catalogue; its wording comes from past offers ("447: 3X PTC Thermistor"). | Zakaria İbrahim | Approved |
| D-010 | 2026-12-15 | Brake codes are the same in every family, IRS included: **412 = EMF brake, 413 = Fatih brake**. The IRS catalogue's list (412 = Fatih, 413 = Other, IRS p18) is not used. | Zakaria İbrahim | Approved |
| D-011 | 2026-12-15 | MA/MK thermal power (`catalogues/data/mamk_thermal_power.csv`, catalogue p17) is a **hard limit**, used exactly as printed (the catalogue gives no reference conditions or correction factors). A unit whose power is above the "Gearbox without cooling" value is not offered without cooling. The selector shows which of the three printed cooling methods cover the power and a person chooses one; it never adds cooling, or its price, by itself. A "-" in the table means no value: that size/stage is not offered. | Zakaria İbrahim | Approved |
| D-012 | 2026-12-15 | The MA/MK thermal check (D-011) compares the **motor's rated power** with the thermal power table. Closes F-003. | Zakaria İbrahim | Approved |
| D-013 | 2026-12-15 | Output speed: there is no automatic tolerance. Whenever the selected unit's n2 differs from the requested speed, the selector shows both values and the difference in % and waits for your approval. | Zakaria İbrahim | Approved |
| D-014 | 2026-12-15 | n2 is taken from the catalogue rating table as printed. It is not recalculated from 1400 rpm or from the customer's motor speed. | Zakaria İbrahim | Approved |
| D-015 | 2026-12-15 | Missing data: mounting position, voltage/frequency and paint colour may be filled with a stated assumption, which is written in the offer and approved by you in each case before the offer goes out. Proposed defaults: B3/M1 foot-mounted, 400 V 50 Hz, I-MAK standard paint; the selector shows the value it proposes, it does not apply it silently. Every other missing item (torque, speed, power, shaft/output side, application, quantity, ...) is asked from the customer through a question you send. | Zakaria İbrahim | Approved |
| D-016 | 2026-12-15 | Alternatives in one offer each get their own total. There is no grand total across alternatives. | Zakaria İbrahim | Approved |
| D-017 | 2026-12-15 | If the customer asks for a gearbox only, only a gearbox is offered. No motor is added, not even as an option. | Zakaria İbrahim | Approved |
| D-018 | 2026-12-15 | Minimum service factor comes from the catalogue: the application's load class (U/M/H) in the catalogue's application table, with the catalogue's service-factor chart for hours/day and starts per hour. D-002 (SF below 1.0 only if listed) still applies. | Zakaria İbrahim | Approved |
| D-019 | 2026-12-15 | HEIC photos from customers are converted to JPG inside the git-ignored `private/` folder and read there (nameplates, drawings). Values read from a photo are marked "read from photo" and checked by a person; nothing is guessed where the photo is unclear. | Zakaria İbrahim | Approved |
| D-020 | 2026-12-15 | The D-015 defaults are confirmed: mounting B3/M1 foot-mounted, 400 V 50 Hz, I-MAK standard paint. They are still shown in each offer as a stated assumption and approved per case. | Zakaria İbrahim | Approved |
| D-021 | 2026-12-15 | Load class "S" (printed for planing machine, hammer and engraving machine in the metal-working section of the load-class table) is treated as **H** (heavy) in the service factor chart. | Zakaria İbrahim | Approved |
| D-022 | 2026-12-15 | Hours per day exactly on a band limit use the **higher band**: 3 h/day uses 3…10, 10 h/day uses 10…24. | Zakaria İbrahim | Approved |
| D-023 | 2026-12-15 | Starts per hour are **not** used in the service factor: the selector applies only the catalogue chart (driving machine, hours/day, load class). This replaces the mention of starts in D-018. | Zakaria İbrahim | Approved |
| D-024 | 2026-12-16 | P.I. number = customer country's dialling code + 2-digit year + 3-digit running number, counted per country and shared by the whole team (e.g. 380 26 069). The system keeps one register so a number is never reused. Completes D-005. | Zakaria İbrahim | Approved |
| D-025 | 2026-12-16 | Every proforma carries the full bank block for its invoice currency, IBAN included. A proforma with an empty IBAN line is blocked by the Reviewer. | Zakaria İbrahim | Approved |
| D-026 | 2026-12-16 | The customs tariff number depends on the product: 848340909000 or 848340239000. Which products take 848340239000 is still to be given (F-004); until then the system asks. | Zakaria İbrahim | Approved |
| D-027 | 2026-12-16 | The service factor line in a proforma is written "Service Factor (Sf): <value>". | Zakaria İbrahim | Approved |

## Open follow-ups

| ID | Item | Owner |
|---|---|---|
| F-001 | Case C (Sumitomo Paramax replacement): confirm whether the customer was told about +40 mm shaft height and different foot holes. | Zakaria İbrahim |
| F-002 | Case A (NORD SK 7382): reason for the change from 9 rpm (June offer) to 11 rpm (December offer) is unknown. Not used as a rule. | Unresolved |
| F-003 | Closed by D-012: the thermal check uses the motor's rated power. | Closed |
| F-004 | D-026: which products use customs tariff 848340239000 instead of 848340909000? (Seen on worm and helical geared motors.) | Zakaria İbrahim |
