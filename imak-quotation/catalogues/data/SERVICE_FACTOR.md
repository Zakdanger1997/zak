# Service factor data (decision D-018)

| File | Content | Tool |
|---|---|---|
| `load_classes.csv` | Table 1: 96 machines per catalogue (TR / EN / FR) with load class U, M, H (or S, see below) | `tools/extract_load_classes.py` |
| `service_factor_chart.csv` | Table 2: minimum service factor by driving machine × hours per day × load class | `tools/extract_load_classes.py` |
| `irc_service_factor.csv`, `irc_fem_groups.csv` | IRC hoisting gearboxes: SF by load spectrum L1–L4 × utilisation class T0–T9, and ISO (FEM) group M1–M8 by SF band | `tools/extract_irc_sf.py` |

## Where the tables are

- Table 1 and table 2 are printed on four pages in each catalogue (table 2 is repeated under every page of table 1):
  IRK p18–21, IR p18–21, YP p16–19, IRS p23–26, MA-MK p27–30, A p10–13, IRO p11–14, 4DS p14–17, IRNX p11–14, ADK-ADS p11–14 (PDF pages).
- **All ten catalogues print exactly the same tables** (checked cell by cell), so one copy is used for every family.
- IRC uses its own crane table (IRC PDF p27, printed 23) instead.
- The planetary catalogue (IPR/IPRK) has **no** service factor table.

## Table 2 (as printed)

| Driving machine | Hours/day | U | M | H |
|---|---|---|---|---|
| Electric motor / turbine / hydraulic | 0–3 | 0.8 | 1 | 1.5 |
| | 3–10 | 1 | 1.25 | 1.75 |
| | 10–24 | 1.25 | 1.5 | 2 |
| Piston machine 4–6 cylinders | 0–3 | 1 | 1.25 | 2 |
| | 3–10 | 1.25 | 1.5 | 2 |
| | 10–24 | 1.5 | 1.75 | 2 |
| Piston machine 1–2 cylinders | 0–3 | 1.25 | 1.5 | 2 |
| | 3–10 | 1.5 | 1.75 | 2.25 |
| | 10–24 | 1.75 | 2 | 2.5 |

## Findings (SF-1 to SF-3 decided; SF-4 to SF-6 make the selector ask)

| # | Finding |
|---|---|
| SF-1 | **Decided (D-021): S is treated as H.** Class "S" is printed for three metal-working machines (planing machine, hammer, engraving machine; MA-MK p29 and the same page in every catalogue). S is not a column of table 2, so there is no SF for it. |
| SF-2 | **Decided (D-023): starts are not used.** No starts-per-hour factor. The catalogue text says the number of starts affects the service factor, but no table or factor for starts is printed. D-018 mentions starts; the selector applies only hours/day and load class. |
| SF-3 | **Hours/day bands overlap at 3 and 10** (0…3, 3…10, 10…24). Decided (D-022): exactly 3 or 10 h/day uses the higher band. |
| SF-4 | **Translation mismatches** where the Turkish and English rows mean different machines, e.g. "Soğuk çekme tesisleri" (cold drawing) = "Cooling beds"; "Silindir haddeleme" (roll milling) = "Manipulators"; "Lastik bantlı elevatörler" (rubber belt elevators) = "Ballast elevators"; "Silindirleme makinaları" = "Rolling mills" = FR "Presse"; "Tel çekme tesisleri" (wire drawing) = FR "Enrouleuses". The class is the same in all three languages, but matching a customer's application to a row needs a person when the wording is the only link. |
| SF-5 | Same machine, different class in different sections: "Planing machines" M (wood working) vs "Planing machine" S (metal working); "Mixers" M in both chemical and rubber. The section must be part of the match. |
| SF-6 | IRC FEM bands are printed with open limits on both sides (M1 "0,5>X>0", M2 "0,6>X>0,5" …), so an SF of exactly 0.5, 0.6, … belongs to no group. |
| SF-7 | Three Turkish and two French cells are not in the PDF text layer (bold words drawn as shapes); they were transcribed from the page image and are flagged in `load_classes.csv`. |
