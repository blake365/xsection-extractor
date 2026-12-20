# South Dakota

USGS maps with a plate on the Publications Warehouse, added five at a time,
newest first (`tools/state.py`), the whole state before anything is fixed
(Blake, 2026-12-09), and more states before failures are assessed (Blake,
2026-12-19). Run on 2026-12-20, after North Dakota, with the pipeline as it
was at c96e7ce (v0.3.0) and the decision model on its own Workers AI token.
Every batch is a first run.

South Dakota has 84 maps with sections, 32 from the USGS; 25 of those have
a listed plate, are the newest edition of their quadrangle and were not yet
in the pipeline.

**All 25 were run on 2026-12-20 in five batches, in one call of about 40
minutes. 53 records: 2 pass, 31 are reviews, 18 fail and 2 have no
line.** Ten maps gave no section. By placement alone 7 of 51 placed
pass. Every check ran to its end.

| Maps of | Maps | Records | Pass | Review | Fail | No line |
|---|---|---|---|---|---|---|
| 2000 on | 1 | 0 | 0 | 0 | 0 | 0 |
| 1950 to 1979 | 19 | 17 | 2 | 10 | 3 | 2 |
| Before 1950 | 5 | 36 | 0 | 21 | 15 | 0 |

**The Fall River County quadrangles (Bulletin 1063) place well and are held
back by their geology**: D to M, r 0.99 on most, but a third to two thirds
of each drawing named. **The four folios give two thirds of the records
and no pass**: Central Black Hills' strips sit thousands of feet under
the ground, as Utah's and Arizona's folios did. **Ten maps found no
section**, most of them mine and pegmatite maps at 1:240 to 1:960 whose
small framed sections were not boxed.

## Batches

| | Maps | Sections found | Pass | Review | Fail | No line |
|---|---|---|---|---|---|---|
| Batch 1 (1967 to 2021) | 5 | 5 | 0 | 3 | 1 | 1 |
| Batch 2 (1963 to 1967) | 5 | 4 | 0 | 4 | 0 | 0 |
| Batch 3 (1960 to 1963) | 5 | 2 | 1 | 0 | 1 | 0 |
| Batch 4 (1955 to 1959) | 5 | 6 | 1 | 3 | 1 | 1 |
| Batch 5 (1902 to 1941) | 5 | 36 | 0 | 21 | 15 | 0 |
| **All** | 25 | 53 | 2 | 31 | 18 | 2 |

## What a batch costs

Vision calls are the model's replies added to the cache; the decision
model's are counted apart.

| | Files | MB | Minutes | Vision calls |
|---|---|---|---|---|
| Batch 1 | 12 | 62 | 5.0 | 163 |
| Batch 2 | 16 | 40 | 3.9 | 129 |
| Batch 3 | 16 | 46 | 6.6 | 252 |
| Batch 4 | 11 | 26 | 7.5 | 219 |
| Batch 5 | 13 | 78 | 14.0 | 124 |
| **All** | 68 | 252 | 37.0 | 887 |

With North Dakota, 226 decision-model replies. At the API's price the
vision replies of the two states came to about $20 (1,219 replies) (each reply's
`cost_usd`, as `claude -p` reports it).

## Batch 1: 1967 to 2021

- **SIM-3474** (2021, Ellsworth Air Force Base, 1:6,315): no section kept.
  Its sections are electrical resistivity transects named 1C1, 14, 9A and
  so on, not lettered; three frames were found and skipped for having no
  letter. Geophysical sections, not geologic ones.
- **PP 763** (1974, southern Black Hills, 1:48,000 and 1:250,000): no
  section found. Its one section is a restored diagrammatic section under
  plate 1; the rest are isometric block maps and diagrams.
- **WSP 1865** (1973, Mount Rushmore, 1:12,000): A places as a pass (r
  0.996, RMSE 36 ft); a review on geology, no legend read.
- **Bulletin 1063-M** (1971, Flint Hill): A fails (r 0.48; the drawing's
  hills where the ground has valleys, its line wrong or reversed in part),
  B has no line, C a review (r 0.885, 40% named).
- **Bulletin 1063-K** (1967, Hot Springs): A a review, r 0.988, the top
  161 ft above the ground throughout; 38% named.

## Batch 2: 1963 to 1967

- **Bulletin 1063-L** (Cascade Springs): A places as a pass (r 0.990,
  RMSE 37 ft); 74% named, one point short of a pass.
- **PP 476-A** (Cave Hills): no section found; its sections are of a
  prospect pit and of element contents, and a correlation chart of wells.
- **Bulletin 1063-D** (Angostura Reservoir): no section found; the
  decision model put the one plate at 0.03 a section drawn, and none is to
  be seen on it.
- **Bulletin 1063-E** (Edgemont NE) and **1063-F** (Burdock): A, and A and
  B, place as passes (r 0.990 to 0.996); reviews, 56 to 71% named.

## Batch 3: 1960 to 1963

- **Bulletin 1063-G** (Jewel Cave SW): A passes (r 0.991, RMSE 29 ft,
  all named).
- **Bulletin 1142-E** (Calamity Peak, 1:12,000): two sections found and not
  kept; the map cannot be georeferenced (no face or graticule that fits).
- **Bulletin 1063-C** (Gould mine, 1:960): no section found, though plate 7
  has three framed sections with height scales (A to D) and plate 8 one
  along A–A′.
- **OF-60-107** (Hugo pegmatite, 1:10,000): no section found; hand-drawn
  sections on plate 2.
- **PP 328** (Yankton, 1:48,000): A fails, 800 m along at the end of the
  search, the drawing an outline with no units drawn in it, its top under
  the ground.

## Batch 4: 1955 to 1959

- **Bulletin 1072-I** (Beecher No. 3–Black Diamond pegmatite, 1:480) and
  **Bulletin 1015-C** (High Climb pegmatite, 1:240): no section found,
  though plate 17 of the first has about fourteen small framed sections and
  the second five under its map, all with height scales.
- **PP 297-D** (Fourmile): A a review, r 0.962, 100 m along.
- **PP 297-F** (Berne): five records. D passes (r 0.976); B a review (r
  0.978, RMSE 119 ft); A twice, one a review (r 0.966, 121 ft low), the
  other a fail: one blank region covering 97% of the drawing, 800 m along;
  C no line.
- **WSP 1298** (lower Grand River valley): no section found. Its one
  section, at the Shadehill dam site, is marked NW and SE and has no
  letters.

## Batch 5: 1902 to 1941

- **Bulletin 922-T** (Tinton district): A fails, 630 m along, no legend
  read.
- **Folio 219** (Central Black Hills): 18 strips, 9 reviews and 9 fails.
  Six fail with their heights 1,900 to 5,300 ft under the ground, their
  shapes right where they have one (S2, S8, S11, S15). S12, S17 and S18
  are wedges: the top a straight slope, a frame or a strip's edge taken
  for the land. The reviews sit 450 to 800 m along, past the limit of 312.
- **Folio 164** (Belle Fourche): S1 to S4 reviews on low relief, S5 a fail
  (1,256 ft low, a body under only 46% of its line).
- **Folio 108** (Edgemont): S1 to S5 reviews, r 0.92 to 0.98, the tops 250
  to 400 ft under the ground and 360 to 800 m along; S6 a fail.
- **Folio 85** (Oelrichs): S1 to S3 reviews; S4 to S6 fail with straight
  sloping or level tops, well off the ground (S4 3,173 ft above it).

## Seen and not fixed

- **Folio strips' heights read thousands of feet low with the shape
  right** (Folio 219 S2, S8, S11, S15; less so Folio 108's strips, 250 to
  400 ft low), as Utah's Folio 65 and Arizona's four folios.
  **Fixed in part 2026-12-20** (PLAN.md): Folio 219 prints "Sea level" at
  each strip's base, and the rule taken for it was the map's linework past
  a strip's end, inside the body. Read from the base, S2, S11 and S15 are
  reviews and S9 and S13 within 250 ft; S8 stays a fail. Folio 108 S6 and
  Folio 164 S5 (r 0.05, low relief: item 4) are reviews. Folio 108's 250
  to 400 ft is not this: its sea level is read where it is printed.
- **Folio strips whose top is a straight slope** (Folio 219 S12, S17, S18;
  Folio 85 S4 to S6): a frame or the strip's edge taken for the land.
  **2026-12-20** (PLAN.md): all six were read upside down. Folio 85 S4,
  read from its other side, is a review (r 0.807, 136 ft). Folio 85 S5
  and S6 and Folio 219 S1 and S7 (at 90°) are bands of paper along the map
  face's edge, not strips; Folio 219 S12, S17, S18 read no better from
  their other side. Not fixed.
- **Small framed sections with height scales not boxed on large-scale
  scans** (Bulletins 1063-C, 1072-I, 1015-C): ten maps of 25 gave no
  section. At 1:240 to 1:960 they may not place on 3DEP anyway, as the
  maps at 1:6,000 or larger in earlier states.
- **A section with no letters, marked by its ends' bearings** (WSP 1298,
  NW and SE).
- **Fall River quadrangles placed well and short of named** (Bulletin
  1063-E, F, K, L, M): 38 to 74% named.
- **A drawing read as one blank region** (PP 297-F A, 97%).
