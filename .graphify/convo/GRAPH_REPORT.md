# Graph Report - convo  (2026-12-16)

## Corpus Check
- Corpus is ~473 words - fits in a single context window. You may not need a graph.

## Summary
- 33 nodes · 29 edges · 9 communities (6 shown, 3 thin omitted)
- Extraction: 83% EXTRACTED · 10% INFERRED · 7% AMBIGUOUS · INFERRED: 3 edges (avg confidence: 0.82)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Crane & Riyadh Drives
- Mazand Industrial Drives
- Helical Equivalents (SEW/EGE)
- Kaz-Privod Invoicing
- Planetary & Conformity
- Dissan Shaft-Mount
- Kenya Offer & Skill
- WEG Motor Equivalents
- Apollo Campaign

## God Nodes (most connected - your core abstractions)
1. `i.Mak IRAM (helical inline)` - 4 edges
2. `i.Mak MK (industrial bevel)` - 4 edges
3. `Riyadh Cranes` - 3 edges
4. `Mazand Pooshesh Alborz` - 3 edges
5. `i.Mak IRKM (bevel-helical)` - 3 edges
6. `i.Mak IRCM (crane hoist)` - 3 edges
7. `SEW-Eurodrive` - 3 edges
8. `Final Inspection & Test Report` - 3 edges
9. `i.Mak IRFM` - 2 edges
10. `i.Mak IRNX (shaft-mount)` - 2 edges

## Surprising Connections (you probably didn't know these)
- `i.Mak IRSA 52 (worm)` --conceptually_related_to--> `Riyadh Cranes`  [AMBIGUOUS]
  04_shipping_weights.md → 01_offers_proformas.md
- `EGE A5` --semantically_similar_to--> `i.Mak IRAM (helical inline)`  [INFERRED] [semantically similar]
  02_equivalents.md → 01_offers_proformas.md
- `SEW-Eurodrive` --semantically_similar_to--> `i.Mak IRFM`  [INFERRED] [semantically similar]
  02_equivalents.md → 01_offers_proformas.md
- `i.Mak IRNX (shaft-mount)` --references--> `SEW to i.Mak cross-reference`  [INFERRED]
  02_equivalents.md → 05_catalogues_tools.md
- `SEW-Eurodrive` --references--> `SEW to i.Mak cross-reference`  [EXTRACTED]
  02_equivalents.md → 05_catalogues_tools.md

## Hyperedges (group relationships)
- **Competitor to i.Mak equivalents** — x_sew, x_dissan, x_yilmaz, p_iram, p_irnx, p_mk [INFERRED 0.75]

## Communities (9 total, 3 thin omitted)

### Community 0 - "Crane & Riyadh Drives"
Cohesion: 0.29
Nodes (7): Riyadh Cranes, IRC crane catalogue, IRS worm catalogue, i.Mak IRCM (crane hoist), i.Mak IRSA 52 (worm), i.Mak YPFM (parallel shaft), CMAK NXS hoist

### Community 1 - "Mazand Industrial Drives"
Cohesion: 0.47
Nodes (6): Mazand Pooshesh Alborz, Final Inspection & Test Report, IRK catalogue, MA-MK catalogue, i.Mak IRKM (bevel-helical), i.Mak MK (industrial bevel)

### Community 2 - "Helical Equivalents (SEW/EGE)"
Cohesion: 0.40
Nodes (6): Thames Electricals (Kenya), IR catalogue, i.Mak IRAM (helical inline), i.Mak IRFM, EGE A5, SEW-Eurodrive

### Community 3 - "Kaz-Privod Invoicing"
Cohesion: 0.67
Nodes (3): Kaz-Privod, Bank details sheet, Updated Invoice (EUR IBAN)

### Community 4 - "Planetary & Conformity"
Cohesion: 0.67
Nodes (3): EC Declaration of Conformity, i.Mak IPR (planetary), Yilmaz BT1123 / PN4104

### Community 5 - "Dissan Shaft-Mount"
Cohesion: 0.67
Nodes (3): SEW to i.Mak cross-reference, i.Mak IRNX (shaft-mount), Dissan DG2-225 K

## Ambiguous Edges - Review These
- `Riyadh Cranes` → `i.Mak IRSA 52 (worm)`  [AMBIGUOUS]
  04_shipping_weights.md · relation: conceptually_related_to
- `TLAC / Kenya offer` → `graphify skill`  [AMBIGUOUS]
  06_repo_skill.md · relation: conceptually_related_to

## Knowledge Gaps
- **17 isolated node(s):** `Thames Electricals (Kenya)`, `Kaz-Privod`, `TLAC / Kenya offer`, `i.Mak YPFM (parallel shaft)`, `i.Mak electric motors` (+12 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 17 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **3 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `i.Mak MK (industrial bevel)` connect `Mazand Industrial Drives` to `Planetary & Conformity`?**
  _High betweenness centrality (0.038) - this node is a cross-community bridge._
- **What connects `Thames Electricals (Kenya)`, `Kaz-Privod`, `TLAC / Kenya offer` to the rest of the system?**
  _17 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Why does `SEW-Eurodrive` connect `Helical Equivalents (SEW/EGE)` to `Dissan Shaft-Mount`?**
  _High betweenness centrality (0.033) - this node is a cross-community bridge._

### Low-confidence Hints
_AMBIGUOUS edges — the extractor was unsure. Verify before acting on these._

- **What is the exact relationship between `Riyadh Cranes` and `i.Mak IRSA 52 (worm)`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._
- **What is the exact relationship between `TLAC / Kenya offer` and `graphify skill`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._