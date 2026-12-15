# Proforma invoice standard (Phase 4, DRAFT)

Learned from 42 proformas sent from January to December 2026 by six I-MAK export engineers (list and per-file results in the git-ignored `private/PHASE4_PROFORMA_CORPUS.md`). Read with `tools/parse_proforma.py`.
Status: **draft**. Items marked **Q** wait for Zakaria İbrahim's decision; nothing here is used until approved in `DECISIONS.md`.

## 1. Template (as used today)

39 of 42 proformas come from one Excel template, exported to PDF. 3 use an older layout and are not used as a model.

**Header** (left): Company Name, Address, Tel, E-mail, Contact. (Right): Date (DD-MM-YYYY), P.I. No., Sales Engineer.

**Item table**: Item No | Qty. | Ratio | Product Description | Unit Price | Total Price.

**Product description block** (one per item), in this order:

1. `<Product name> - <full type code>`, e.g. `Helical Bevel Geared Motor - IRKM 93 / 132 M 4a / TL`
2. Ratio(i), Output Speed(n2), Output Torque(M2), Service Factor, Mounting Position
3. `Options:` one line per code, `<code>: <meaning>` (meaning from `catalogues/data/option_codes.csv`, overrides in `option_codes_overrides.csv`)
4. `Motor Data:` Power, Speed, Voltage, Frequency, Insulation class, Protection class, Efficiency class, Duty cycle (geared motors) **or** `Configured for:` Power(P1), Input Speed(n1) (gearbox only)
5. Colour

**Footer**:

| Field | Seen | Values |
|---|---|---|
| Total in figures and in words | 42 | words in English, in quotes, then currency |
| Custom Tariff Number | 40 | 848340909000 (35), 848340239000 (4) — **Q3** |
| Delivery time | 40 | "N Weeks / EXW" — always from the factory/person, never invented |
| Incoterms | 40 | EXW Istanbul (35); CPT / CFR when freight is quoted |
| Payment term | 40 | Cash in advance (39); one 50 % / 50 % 30 days |
| Country of origin | 39 | Turkey |
| Packaging note | 40 | "Note that the price include packaging adapted for air, road and sea freight." |
| Bank block | 40 | account name, bank, SWIFT, IBAN for the invoice currency (EUR / USD; one RUB) — **Q2** |

## 2. P.I. numbering (D-005) — **Q1**

Main pattern (31 of 42): **customer country's dialling code + 2-digit year + 3-digit running number**, the running number counted **per country across the whole team** (e.g. one country went 011 → 068 → 074 → 109 through the year, issued by two engineers).

| Dialling code | Year | Running no. | P.I. |
|---|---|---|---|
| 380 | 26 | 069 | 38026069 |
| 48 | 26 | 150 | 4826150 |
| 7 | 26 | 011 | 726011 |
| 1 | 26 | 003 | 126003 |

Numbers that do not follow it: two from January 2026 (other format), and several 2026 numbers with an extra or missing digit or another country's code (e.g. a customer in one country with another country's prefix; a 4-digit running number; "2026" written in full). One P.I. number inside the PDF has a typo (year "20" for "26").

## 3. Errors found in sent proformas (the Reviewer must block these)

| Check | Found in |
|---|---|
| Leftover empty template line (qty 1, price 0.00, no description) | 20 of 42 |
| IBAN label printed with no IBAN — **Q2** | 22 of 42 |
| Sum of line totals ≠ printed total (two lines left out of the total: 3 146 € difference) | 1 |
| Total in words empty | 2 |
| Ratio column ≠ Ratio(i) in the description (housing size typed as ratio) | 1 |
| Attachment file name gives a different P.I. number or date than the PDF | 4 |
| Sales engineer on the PDF ≠ person who sent it | 1 |
| Labels not uniform: Safety Factor / Service factor(Sf) / Service factor(sf); Output Torque / Output Moment; Color / Colour; Mounting Pos / Mounting Position — **Q4** | many |

`tools/parse_proforma.py` already checks: qty × unit price = line total, sum of lines = total, total in words = total in figures, ratio column = Ratio(i), empty lines, one currency per proforma, P.I. number present.

## 4. Questions (for D-005 and new decisions)

- **Q1** Is the P.I. number rule "dialling code + YY + 3-digit running number per country, shared by the team"? Where is the running number kept today (the shared proforma Excel file)?
- **Q2** 22 proformas went out with an empty IBAN line, and in one thread bank details were added only after the customer confirmed. Is the rule "offer without IBAN, add bank details on order", or should every proforma carry the IBAN of its currency?
- **Q3** When is customs tariff 848340239000 used instead of 848340909000? (Seen on worm and helical geared motors for two countries.)
- **Q4** Which label set should be the standard (Service Factor or Safety Factor; Output Torque; Colour; Mounting Position)?
