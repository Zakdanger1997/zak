# Type-code keys (ordering keys) by family

Source: the "Redüktör Sipariş / Gearbox ordering" page of each current catalogue (see `../CURRENT.md`, decision D-008). These pages are drawings, so they were transcribed by hand from the rendered page. Page = PDF page number (printed page in brackets). Lists are copied **exactly as printed**, including gaps and errors; nothing was added.

Option codes (the part after the `/`) are in `option_codes.csv` (extracted by `tools/extract_options.py`) and `option_codes_manual.csv` (MA/MK input orientations G00–G10).

## IRK helical-bevel — PDF p43

Gear motor example: `İRK M 83 - 100 L 4 / FR SR C BR TM`

| Position | Meaning | Printed values |
|---|---|---|
| 1 | Gearbox type | İRK, İRKF, İRKP, İRKFP |
| 2 | Input option | M, P, PM |
| 3 | Housing size | 53, 63, 73, 83, 94, 153 (as printed) |
| 4 | Motor size | (after the dash) |
| 5 | Frame length | S, M, L |
| 6 | Pole number | 2, 4, 6, 8 |
| / | Options | option codes |

Combined example: `İRKM 123 İR 72 - 90 S 4 / U` — types İRK / İRKM / İRKPM; housing 53, 63, 104, 153 (as printed); second gearbox İR, sizes 53, 64, 84, 103, 144, 154 (as printed).

## IR helical inline — PDF p37 (printed 33)

Gear motor example: `İRA M 83 - 132 M 4 / FR SR C BR TM`

| Position | Meaning | Printed values |
|---|---|---|
| 1 | Gearbox type | İRA, İRF, İRAF |
| 2 | Input option | P, PM (the example uses M) |
| 3 | Housing size | "52 - 63 - 72 -" (list is cut off in print) |
| 4 | Motor size | 71, 80, 90, 100, 112 (the example uses 132) |
| 5 | Frame length | S, M, L |
| 6 | Pole number | 2, 4, 6, 8 |
| / | Options | option codes |

Combined example: `İRFM 123 İR 72 - 90 L 4 / BR` — types İRAM, İRAP, İRFM; housing 63, 82, 92, 103 (the example uses 123); second gearbox İR, sizes 52, 63, 82 (the example uses 72); motor 71–112; frame S/M/L; poles 2/4/6/8.

## YP parallel shaft — PDF p39

Gear motor example: `YP M 63 - 80 M 4 / FR SR C BR TM` — types YP, YPF, YPP, YPFP; input M, P, PM; housing 52, 63, 73, 83, 92, 153; motor 71–112; frame S/M/L; poles 2/4/6/8; options.

Combined example: `YPM 102 İR 53 - 71 M 4 / U` — types YPM, YPFM, YPPM; housing 52, 63, 102, 153; second gearbox İRS or İR, sizes 52, 65, 82, 102, 127, 162.

## IRS / IRSD worm — PDF p20

- `S M 63 - 80 M 4 / FR SR C BR TM` — type S; input M, P; housing 50, 63, 75.
- `İRS AM 65 - 80 M 4 / …` — type İRS; input AM, FM, AP, FP; housing 52, 65, 82.
- `İRSD M 63 - 80 M 4 / …` — type İRSD; input M, FM, P, FP, PM, FPM; housing 50, 63, 75.

## MA / MK industrial — PDF p52 (printed 48)

Example: `MA M 703 - 180 L 4 / G03 - FR SR E BR 353`

| Position | Meaning | Printed values |
|---|---|---|
| 1 | Gearbox type | MA, MK |
| 2 | Input option | M, P, PM |
| 3 | Gearbox size | 502, 503, 504, 602, 603, 604, …, 902, 903, 902, 1002, 1003, 1004 (as printed; "902" twice) |
| 4 | Motor size | printed "(S - M - L)" — a print error; the example uses 180 |
| 5 | Motor frame length | S, M, L |
| 6 | Pole number | 2, 4, 6, 8 |
| 7 | Input orientation | G00 … G10 (see `option_codes_manual.csv`) |
| then | Options | option codes |

Not yet captured: the input-orientation × output-option compatibility matrix and the thermal power tables on PDF p17.

## A heavy helical — PDF p25 (printed 21)

Example: `3A 431 / - OTS - 111` — type 2A, 3A, 4A; housing 180, 200, 225, 275, 351, 430, 501, 750 (the example uses 431); options.

## IRO — PDF p26 (printed 22)

Example: `İRO 52 / -H -CCW -111` — type İRO; housing 41-A, 41, 42, 51, 52, 61, 62, 71, 72, 81, 82; options.

## 4DS — PDF p23 (printed 19)

Example: `4DS 615 / OTS - 111 - 363` — type 4DS; housing 480, 615, 750; options.

## IRNX shaft-mounted — PDF p25 (printed 21)

Example: `İRNX 01 / -BSL - CCW -111` — type İRNX (no list printed); housing 01–12; options.

## IRC hoisting — PDF p36 (printed 32)

Example: `İRC M 93 - 132 M 4 / TBF BR CF`

| Position | Meaning | Printed values |
|---|---|---|
| 1 | Gearbox type | İRC |
| 2 | Input option | printed "(IRCM - IRCP - IRCPM)" |
| 3 | Housing size | 73, 83, 93, 103, 123, 143 |
| 4 | Motor size | 112, 132, 160, 180 |
| 5 | Frame length | S, M, L |
| 6 | Pole number | 2, 4, 6, 8 |
| / | Options | option codes |

## IPR / IPRK / IPRW planetary — Planet catalogue PDF p30–31

Gear unit: `I P R 1 0 1 S1 F V S` (boxes)

- Type: IPR (inline planetary), IPRK (bevel stages + planetary), IPRW (worm stage + planetary).
- Frame size: 101, 103, 105, … 149 (odd numbers).
- Reduction stages: S1, S2, S3, S4, S5, …
- Output version: FS, FC, FVS, FVC, HS, HC, SF, S, MS, MC, SDF, SD (shown as drawings only; no text meaning printed).

Fittings: `G M _ V 1 M _ P B` (boxes)

- Input: EM, GM, HM, FNA, FN, HM (drawings only).
- Mounting position: box is empty in the catalogue.
- Output fittings: PA/PB, SP, FL, FK, FB, FM — "see the data pages".

The planetary catalogue has **no option-code table** (no Kod/Code list); IPR options must be confirmed with the factory.

---

# Option-code conflicts and gaps (need a person's decision)

| # | Finding | Where |
|---|---|---|
| C-1 | **Decided (D-009): use 447 = 3× PTC; 441 is old.** 447 does not exist in any current catalogue. Past offers write "447: 3X PTC Thermistor"; other past offers write "441: PTC 3x Thermistor". The catalogues list 441 = "PTC X 1 thermistor" and 446 = PT100. | all catalogues, e.g. IRK p16, IR p15, YP p14, MAMK p25 |
| C-2 | **Decided (D-010): IRS uses the same codes as the others, 412 = EMF, 413 = Fatih.** IRS brake codes differ: IRS lists 412 = Fatih brake, 413 = Other. All other catalogues list 412 = EMF brake, 413 = Fatih brake. | IRS p18 vs IRK p15, IR p14, YP p13, MAMK p24, 4DS p11, IRC p17 |
| C-3 | 355 = "İ.Mak Motor" in IRS, "İ.Mak/G Motor" in MAMK; 354 = "İ.Mak/W Motor" in most, "Wat Motor" in IRS, "Watt Motor" in MAMK (wording). | IRS p17, MAMK p23 |
| C-4 | MAMK prints BSR as "Backstop light" — almost certainly "Backstop right" (IRK p11). | MAMK p19 |
| C-5 | IRS 212 text is garbled in the PDF; all others read "Food compatible oil VG 220 (CIBUS 220)". | IRS p16 |
| C-6 | Left/right options: IRK and MAMK use FL/FR/FD, SL/SR/SD, TL/TR, BSL/BSR, EL/ER, SDL/SDR; YP uses its own list (FL, SL, TL …). Use each family's own list. | `option_codes.csv` |
| C-7 | Ordering-page print errors: MA-MK motor size printed "(S - M - L)" and "902" twice; IR housing list cut off at "72 -". | MA-MK p52, IR p37 |

C-1 is decided (D-009, `option_codes_overrides.csv`): 3× PTC is written as 447, and 441 is not used. C-2 is decided (D-010): 412 = EMF brake and 413 = Fatih brake in every family, IRS included.
