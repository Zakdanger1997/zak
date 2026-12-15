# Catalogue revisions in use (Phase 3)

These are the newest revisions on imakreduktor.com as of 2026-12. The newest copy on the website is the authoritative one (decision D-008, confirmed by Zakaria İbrahim on 2026-12-15). Older revisions stay in `pdf/` (git-ignored) for checking old offers.

| Family | File used | Rating rows | Status |
|---|---|---|---|
| IRK helical-bevel | IRK-Katalog-web.pdf (2026/02) | see `data/irk_ratings.csv` | parsed, spot-checked against page images |
| IR helical (inline) | IR_Katalog_2026_Rev.01.pdf | `data/ir_ratings.csv` | parsed |
| YP parallel shaft | YP-Katalog-2026-Rev.02.pdf | `data/yp_ratings.csv` | parsed |
| IRS / IRSD worm, helical-worm | IRS-IRSD-Katalog-2026-Rev.03.pdf | `data/irs_ratings.csv` | parsed, spot-checked |
| MA / MK industrial | MA-MK-Katalog-web-2026.pdf | `data/mamk_ratings.csv` | parsed |
| A heavy helical | A-Katalog-2024-Rev.00.pdf | `data/a_ratings.csv` | parsed, spot-checked |
| IRO | IRO-Katalog-2024-Rev.00.pdf | `data/iro_ratings.csv` | parsed |
| 4DS | 4DS-Katalog-2024-Rev.00.pdf | `data/4ds_ratings.csv` | parsed |
| IPR / IPRK planetary | Planet-Katalog-2024-Rev.00.pdf | – | different table layout (T2 vs n2·h matrix), parser to do |
| IRNX shaft-mounted | IRNX-Katalog-2024-Rev.00.pdf | – | different layout (power by duty hours), parser to do |
| IRC crane | IRC-Katalog-2024-Rev.00.pdf | – | different layout (drum, lifting speed, FEM class), parser to do |
| ADK / ADS | ADK-ADS-Katalog-2024-Rev.00.pdf | – | no rating tables found yet, to check |

## How the data is produced

`tools/parse_ratings.py <pdf> <family> <out.csv>` reads the column names from each page header (so it handles worm tables with efficiency, helical-worm tables with worm and total ratio, A-series tables with an input-speed column), fills merged cells from the ruled segment they span, and records the PDF page for every row.

Every row is checked:

- output speed against n1 / i (n1 from the gear-table header, the A-series n1 column, or the motor's pole count);
- the efficiency implied by P1, n2 and M2, allowing for the rounding of the printed values.

A flagged row is **kept as printed** and marked in the `flags` column. The parser never corrects catalogue values; a flagged row needs a human look before it is used in a selection (see `../private/` for the anomaly list once reviewed).

The PDFs are not committed (`pdf/` is git-ignored); `manifest.csv` holds each file's SHA-256 and source URL, and every CSV row carries the SHA-256 prefix of the file it came from.
