# Idaho

USGS maps with a plate on the Publications Warehouse, added five at a time,
newest first (`tools/state.py`), the whole state before anything is fixed
(Blake, 2026-12-09). Run after Washington and its first fixes (PLAN.md,
2026-12-09, late), to get more failures on older maps to go on: 5 of
Idaho's 58 maps are from 2000 on, 16 from the 1980s and 1990s, 24 from 1950
to 1979 and 13 older. Every batch is a first run. Each map gets a line from
the log and the numbers; the check plots of the passes and reviews were
looked at, the plates were not, and printed sections are not counted.

Idaho has 360 maps with sections, 101 from the USGS.

**All 58 were run on 2026-12-09, in twelve batches. 170 sections were
found: 29 pass, 25 are reviews, 52 fail and 64 have no line.** Ten maps
gave no section; three of them are checks that did not finish (PP 478,
Bulletin 944-C, and PP 152, stopped at 45 minutes with thirteen sections
recorded).

| Maps of | Maps | Sections found | Pass | Review | Fail | No line |
|---|---|---|---|---|---|---|
| 2000 on | 5 | 11 | 2 | 5 | 3 | 1 |
| 1980 to 1999 | 16 | 22 | 6 | 3 | 6 | 7 |
| 1950 to 1979 | 23 | 92 | 19 | 11 | 23 | 39 |
| Before 1950 | 14 | 45 | 2 | 6 | 20 | 17 |

Washington passed 9 of 83 on maps of 1950 to 1979; Idaho passes 19 of 92.
The state cost 1.6 GB of downloads, about 4 hours of checking with the two
that never finished, and some 3,300 vision calls in the batches that were
counted (ten of twelve).

| | Maps | Found | Pass | Review | Fail | No line |
|---|---|---|---|---|---|---|
| Batch 1 (2001 to 2012) | 5 | 11 | 2 | 5 | 3 | 1 |
| Batch 2 (1991 to 1996) | 5 | 7 | 2 | 1 | 3 | 1 |
| Batch 3 (1989 to 1990) | 5 | 5 | 0 | 0 | 0 | 5 |
| Batch 4 (1983 to 1989) | 5 | 9 | 4 | 1 | 3 | 1 |
| Batch 5 (1968 to 1983) | 5 | 7 | 3 | 2 | 1 | 1 |
| Batch 6 (1964 to 1967) | 5 | 26 | 9 | 5 | 8 | 4 |
| Batch 7 (1963) | 5 | 8 | 4 | 2 | 2 | 0 |
| Batch 8 (1959 to 1963) | 5 | 17 | 1 | 2 | 7 | 7 |
| Batch 9 (1949 to 1956) | 5 | 38 | 2 | 1 | 5 | 30 |
| Batch 10 (1934 to 1947) | 5 | 9 | 1 | 1 | 5 | 2 |
| Batch 11 (1920 to 1930) | 5 | 27 | 0 | 2 | 13 | 12 |
| Batch 12 (1898 to 1908) | 3 | 6 | 1 | 3 | 2 | 0 |
| **All** | 58 | 170 | 29 | 25 | 52 | 64 |

## What a batch costs

| | Plates | Download | Check, five at once | Vision calls |
|---|---|---|---|---|
| Batch 1 | 10 | 120 MB | 40.1 min, nearly all of it SIR-2007-5046's four sheets of 45 to 58 in | not counted: the cache's images were being cleared while it ran |
| Batch 2 | 5 | 76 MB | 11.6 min | 185 |
| Batch 3 | 5 | 126 MB | 4.3 min | 98 |
| Batch 4 | 8 | 150 MB | 13.4 min | 262 |
| Batch 5 | 9 | 54 MB | 3.6 min | 183 |
| Batch 6 | 23 | 204 MB | 29.0 min, most of it PP 478, whose check then failed | 489 |
| Batch 7 | 9 | 41 MB | 3.7 min | 146 |
| Batch 8 | 69 | 108 MB | 52.0 min, most of it Bulletin 1055-H's 47 plates | 1,088 |
| Batch 9 | 19 | 48 MB | 21.1 min | 381 |
| Batch 10 | 26 | | not finished: four maps in 42 min, then Bulletin 944-C ran 97 min until the run was stopped | not counted |
| Batch 11 | 23 | 114 MB | 45.0 min: PP 152 stopped at the new limit | 442 |
| Batch 12 | 8 | 604 MB, 576 of it PP 62's two plates | 18.0 min | 33 |

## Batches 1 to 4 (2026-12-09): 1983 to 2012

| Map | Plates | What happened |
|---|---|---|
| SIM-3191 (2012), Fish Creek Reservoir, 1:24,000 | 1 | **B and C pass** (r 0.997 and 0.998). A is a review (RMSE 89 ft). Born-digital. |
| OF-2008-1103 (2008), Almo quadrangle and City of Rocks, 1:24,000 | 1 | A, B and C are reviews (r 0.971, 0.987, 0.875; RMSE 55 to 154 ft). Born-digital, lines read as strokes; the surfaces sit 50 to 150 ft off the ground. |
| SIR-2007-5046 (2007), Hells Canyon study area, 1:48,000 | 4 | A is a review 460 m along (r 0.95). B and C fail with surfaces 2,500 ft off; D has no line. One polygon each. Two plates each cut into a north and a south part. 40 minutes. *2026-12-22: the page is stored turned; with its line turned by 90° B fits the ground at r 0.999 (`FAILED_SECTIONS.md`).* |
| OF-2004-1205 (2004), 1:24,000 | 3 | B fails, 2,000 ft under the ground, no polygons. Nothing else found. |
| OF-2001-438 (2001), raster images of maps of Belt strata, 1:48,000 | 1 | A 38-page report of letter-size pages. Nothing found. |
| OF-96-537 (1996), part of May Mountain, 1:24,000 | 1 | **A passes** (r 0.999, RMSE 40 ft) on a line laid by its length: the one time in two states that was right. |
| I-1819 (1992), Challis 1 x 2 degree, 1:250,000 | 1 | Nothing found, at either size. |
| OF-92-280 (1992), Blizzard Mountain North, 1:24,000 | 1 | **A passes** (r 0.994). |
| I-1882 (1991), Bayhorse area, 1:62,500 | 1 | C is a review (r 0.968). A, B and D fail (r −0.12 to 0.51); E has no line. A 58 x 42 in colour scan. |
| I-1947-A to E (1990 to 1991), north wall of the Snake River canyon, 1:24,000 | 5 | Strip maps with profiles along the canyon wall. Of some fifteen drawings found, eleven had no letter read and were dropped without a record; the four with a letter have no line. Nothing placed on five maps. |
| OF-89-142 (1989), Mackay 4 (Grouse) NW, 1:24,000 | 1 | A has no line. |
| OF-89-431 (1989), Mackay 4 (Grouse) SE, 1:24,000 | 1 | **A passes** (r 0.990). A line drawing: three polygons. |
| OF-88-423 (1988), Mackay 4 (Grouse) NE, 1:24,000 | 1 | A is a review (r 0.986, RMSE 157 ft). Two polygons. |
| I-1509-A (1986), Wallace 1 x 2 degree, 1:250,000 | 2 | **B passes** at this scale's limits (r 0.963, RMSE 406 ft, 410 m along a line of 125 km). A fails. |
| MR-72 (1984), phosphate resources, 1:24,000 | 3 | **A and C pass** (r 0.995 and 0.998), five or six slivers each. D fails 370 m along. |
| I-1450 (1983), Cotterel Mountains and northern Raft River, 1:48,000 | 1 | A fails on a line laid by its length. B has no line. |

## Batches 5 to 8 (2026-12-09): 1959 to 1983

Bulletins and Professional Papers, the kind Washington passed 9 of 83 on.
Here 17 pass and 11 are reviews of 58 found.

| Map | Plates | What happened |
|---|---|---|
| OF-83-599 (1983), 1:24,000 | 1 | A is a review (r 0.970, RMSE 214 ft). One polygon. |
| PP 1049-A (1979), Lemhi Pass thorium district, 1:31,680 | 2 | A fails on a line from OCR letters, at the end of the search. |
| OF-79-1283 (1979), Hawley Creek phosphate, 1:20,000 | 2 | B has no line. |
| PP 646-D (1970), aeromagnetic data, 1:125,000 | 2 | **A and B pass** at this scale's limits (r 0.956 and 0.932, RMSE 285 and 229 ft). |
| PP 344-E (1968), Belt Series around Snow Peak, 1:48,000 | 2 | **B passes** (r 0.979). A is a review. |
| Bulletin 1217 (1967), Stewart Flat quadrangle, 1:24,000 | 1 | **A, D and E pass** (r 0.988 to 0.996). B and C are reviews. |
| Bulletin 1205 (1966), Garns Mountain quadrangle, 1:31,680 | 1 | **B and D pass** (r 0.997 and 0.995). A and C are reviews (RMSE 188 and 171 ft). Over a hundred polygons each. |
| PP 478 (1965), Coeur d'Alene district, 1:24,000 | 10 | **The check failed** after 29 minutes: "overly large image" on rendering one plate. Nothing recorded. |
| Bulletin 1153 (1964), Georgetown Canyon-Snowdrift Mountain, 1:24,000 | 4 | Seventeen records on plates lettered alike: A to F each two or three times, G and H once. **A, C, D and E pass once each**, B is a review once; the other readings of those letters fail or have no line. |
| Bulletin 1181-G (1964), petrographic cross section of the Idaho batholith, 1:250,000 | 1 | A fails. |
| Bulletin 1121-G (1963), American Falls quadrangle, 1:62,500 | 1 | A is a review at r 0.976, 260 m along. |
| Bulletin 1141-K (1963), Clark Fork quadrangle, 1:62,500 | 1 | **A, B, C and D all pass** (r 0.991 to 0.998, RMSE 76 to 97 ft). |
| Bulletin 1142-A (1963), Twin Crags quadrangle, 1:24,000 | 1 | A is a review (r 0.994, RMSE 184 ft). |
| PP 344-B, C and D (1963), Belt Series and Idaho batholith, 1:48,000 | 7 | Four sections fail and one has no line. Lines from letters, 270 to 800 m along. |
| OF-62-120 (1962), Quaternary geology of the Bellevue area, 1:48,000 | 12 | Nothing found on twelve plates. |
| Bulletin 1126 (1962), Lemhi Pass thorium deposits, 1:24,000 | 6 | Five records, A three times, none with a line. |
| Bulletin 1081-F (1961), southern Lemhi Range, 1:62,500 | 1 | **A passes** (r 0.995). B and D are reviews, G has no line. |
| Bulletin 1055-H (1959), Goose Creek district, 1:63,900 | 47 | Five records on 47 plates, all fail. 50 minutes and about 900 vision calls. |

## Batches 9 and 10 (2026-12-09): 1934 to 1956

| Map | Plates | What happened |
|---|---|---|
| Bulletin 1027-P (1956), Murray area, 1:60,000 | 5 | A fails. A second drawing had no letter read. |
| Bulletin 1042-A (1956), Johnson Creek quadrangle, 1:24,000 | 2 | **Two pass**, one fails, one has no line. |
| PP 238 (1952), Ammon and Paradise Valley quadrangles, 1:62,500 | 2 | Fifteen records: one review, one fail, thirteen with no line. |
| Bulletin 969-F (1951), tungsten, antimony and gold deposits, 1:6,000 | 7 | Fifteen records on a mine district's plans: two fail, thirteen with no line. |
| Bulletin 955-C (1949), Deer Creek-Wells Canyon phosphate, 1:31,680 | 3 | Three records, none with a line: each line found was on a plate with no map face, twice over. Two more drawings had no letter. |
| Bulletin 944-B (1947), Clark Fork lead-silver, 1:31,680 | 8 | No section recorded. |
| Bulletin 944-C (1947), Boise Basin, 1:24,000 | 10 | **The check did not finish**: 97 minutes with nothing in its log, until the two-hour limit on the run stopped it. Not Tesseract this time. Nothing recorded. |
| PP 202 (1943), Metaline quadrangle, Washington, 1:96,000 | 6 | No section recorded. |
| Bulletin 877 (1937), Bayhorse region, 1:125,000 | 1 | One review, three fail, two with no line. |
| Bulletin 854 (1934), Casto quadrangle, 1:125,000 | 1 | **One passes**, two fail. |

Before about 1957 almost nothing is placed: 3 passes and 2 reviews of 47
found, and 32 with no line.

## Batches 11 and 12 (2026-12-09): 1898 to 1930

| Map | Plates | What happened |
|---|---|---|
| Bulletin 814 (1930), Wood River region, 1:125,000 | 5 | B is a review; C and D fail. |
| Bulletin 803 (1929), 1:62,500 | 3 | A fails; C, F and H have no line. |
| PP 152 (1927), 1:62,500 | 12 | Thirteen records, one a review, ten fails, two with no line, when the check was stopped at 45 minutes. |
| Bulletin 732 (1923), Shoshone County, 1:62,500 | 2 | No section recorded. |
| Bulletin 713 (1920), 1:125,000 | 1 | Seven sections read (A, D, G, I, M, O, R), none with a line. |
| PP 62 (1908), Coeur d'Alene district, 1:62,500 | 2 | No section recorded. Two plates of 576 MB. |
| Folio 104 (1904), Silver City, 1:125,000 | 2 | S1 is a review. One strip found. |
| Folio 45 (1898), Boise, 1:125,000 | 4 | **S4 passes**; S3 and S5 are reviews, S1 and S2 fail. It has no areal-geology sheet by that name, so all four sheets were taken. |

Where a Bulletin is one sheet with its sections under a quadrangle map, it
does well: 1141-K, 1217, 1205 and 1081-F give 10 passes and 6 reviews of 17.
Where it is many plates, it does not.

## Seen and not fixed

To work from when the state is done, with Washington's list
(`states/WA.md`). Marked *again* where Washington showed the same.

- **Drawings found with no letter read are dropped without a record**:
  eleven on the five I-1947 maps (batches 2 and 3). *Again* (MF-2161).
  With the four that had a letter and no line, a whole series gives
  nothing.
- **Nothing found at all**: I-1819 and OF-2001-438 (batches 1 and 2).
  *Again.*
- **A report of letter-size pages** is taken as plates (OF-2001-438, 38
  pages, batch 1).
- **Very large sheets are slow**: 40 minutes for SIR-2007-5046 (batch 1).
  *Again* (C-8).
- **Born-digital surfaces off by 50 to 150 ft**: OF-2008-1103's three are
  reviews for it (batch 1). Not looked into; compare SIM-3181 in
  Washington.
- **Black-and-white line drawings have no body**: OF-89-431, OF-88-423,
  OF-96-537, MR-72 (batches 2 and 4). *Again.*
- **Scanned maps at 1:62,500 and smaller**: I-1882 one review of five,
  I-1509-A one pass of two, I-1819 nothing (batches 2 and 4). *Again.*
- **A line laid by its length** was right once (OF-96-537 A) and wrong
  once (I-1450 A). In Washington it was wrong three times of three.
- **A plate too large to render fails the whole map**: PP 478, "overly
  large image", after 29 minutes (batch 6). New.
- **Same letters on several plates**: Bulletin 1153 gives seventeen
  records for eight letters, Bulletin 1126 three As with no line (batches
  6 and 8). *Again*, and the commonest thing in old publications. Keeping
  each to its own plate (fixed after Washington) is not enough: which
  plate is the map with those lines still has to be told.
- **A check that never ends**: Bulletin 944-C, 97 minutes, not in OCR
  (batch 10). New. `tools/recheck.py` now stops a map after 45 minutes
  (a tool, not the pipeline); what the check was doing is not known.
- **No line at all on publications before 1957**: 32 of 47 (batches 9 and
  10). PP 238 and Bulletin 969-F give thirteen each.
- **Sections read and no line on publications of the 1920s**: Bulletin
  713's seven, Bulletin 803's three (batch 11). The letters run A, D, G,
  I, M, O, R: sections lettered along a map, most unread.
- **A folio with no sheet called "area"** takes every sheet (Folio 45,
  batch 12).
- **A publication of many plates**: Bulletin 1055-H, 47 plates, 50 minutes
  and about 900 vision calls for five fails; OF-62-120, twelve plates and
  nothing (batch 8). *Again* (OF-75-625). **Less since 2026-12-12** (PLAN.md): plates sorted by the decision model; OF-75-625 uses 1,152 vision readings of 1,568, Bulletin 1055-H 860 of 1,409, PP 428 324 of 482.
