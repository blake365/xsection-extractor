# Montana

USGS maps with a plate on the Publications Warehouse, added five at a time,
newest first (`tools/state.py`), the whole state before anything is fixed
(Blake, 2026-12-09). Run after Idaho, on 2026-12-10, while Blake could
decide but not look at sections; the code is as it was at cd2b976, with
nothing of Washington's or Idaho's lists fixed since Idaho. Every batch is
a first run. Each map gets a line from the log and the numbers; the check
plots of the passes and reviews were looked at, the plates were not, and
printed sections are not counted.

Montana has 340 maps with sections, 142 from the USGS; 62 of those have a
listed plate and are not an older edition: 6 from 2000 on, 12 from 1980 to
1999, 31 from 1950 to 1979 and 13 older.

**All 62 were run on 2026-12-10, in thirteen batches. 206 records: 33
pass, 34 are reviews, 67 fail and 72 have no line.** Eleven maps gave no
section. No check failed and none reached the 45-minute limit.

| Maps of | Maps | Sections found | Pass | Review | Fail | No line |
|---|---|---|---|---|---|---|
| 2000 on | 6 | 22 | 11 | 4 | 6 | 1 |
| 1980 to 1999 | 12 | 11 | 2 | 4 | 2 | 3 |
| 1950 to 1979 | 31 | 127 | 12 | 14 | 39 | 62 |
| Before 1950 | 13 | 46 | 8 | 12 | 20 | 6 |

On maps of 1950 to 1979 Washington passed 9 of 83 and Idaho 19 of 92;
Montana passes 12 of 127, and 28 of the 127 are one paper's damsite
sections with no map to place them on (WSP 1550). The state cost 1.4 GB of
downloads, 190 minutes of checking and 3,525 vision calls.

Five of the 67 passes and reviews are a section recorded twice: SIM-3413's
four, read from two files of one sheet, and PP 292's B, on two plates.

| | Maps | Sections found | Pass | Review | Fail | No line |
|---|---|---|---|---|---|---|
| Batch 1 (2003 to 2025) | 5 | 18 | 11 | 4 | 2 | 1 |
| Batch 2 (1993 to 2002) | 5 | 9 | 0 | 2 | 5 | 2 |
| Batch 3 (1982 to 1992) | 5 | 2 | 0 | 1 | 1 | 0 |
| Batch 4 (1976 to 1982) | 5 | 7 | 2 | 2 | 1 | 2 |
| Batch 5 (1969 to 1972) | 5 | 25 | 3 | 1 | 12 | 9 |
| Batch 6 (1964 to 1966) | 5 | 35 | 0 | 0 | 3 | 32 |
| Batch 7 (1963 to 1964) | 5 | 16 | 2 | 5 | 3 | 6 |
| Batch 8 (1960 to 1962) | 4 | 15 | 4 | 0 | 6 | 5 |
| Batch 9 (1957 to 1963) | 5 | 26 | 3 | 6 | 9 | 8 |
| Batch 10 (1952 to 1956) | 5 | 7 | 0 | 1 | 5 | 1 |
| Batch 11 (1913 to 1948) | 5 | 9 | 0 | 1 | 4 | 4 |
| Batch 12 (1899 to 1909) | 5 | 21 | 5 | 6 | 8 | 2 |
| Batch 13 (1894 to 1897) | 3 | 16 | 3 | 5 | 8 | 0 |
| **All** | 62 | 206 | 33 | 34 | 67 | 72 |

Batch 1's 18 count SIM-3413's four sections twice (below): 14 sections,
8 pass, 3 review, by the better reading of each.

## What a batch costs

| | Files | Download | Check, five at once | Vision calls |
|---|---|---|---|---|
| Batch 1 | 12 | 622 MB | 28.6 min | 177 |
| Batch 2 | 5 | 67 MB | 11.3 min | 132 |
| Batch 3 | 7 | 73 MB | 5.9 min | 130 |
| Batch 4 | 8 | 82 MB | 6.4 min | 271 |
| Batch 5 | 15 | 80 MB | 19.5 min | 488 |
| Batch 6 | 17 | 72 MB | 10.2 min | 395 |
| Batch 7 | 13 | 42 MB | 9.4 min | 303 |
| Batch 8 | 8 | 35 MB | 8.4 min | 196 |
| Batch 9 | 34 | 165 MB | 41.5 min, most of it PP 428's eighteen plates | 779 |
| Batch 10 | 20 | 71 MB | 15.6 min | 330 |
| Batch 11 | 11 | 41 MB | 4.8 min | 132 |
| Batch 12 | 12 | 47 MB | 10.1 min | 128 |
| Batch 13 | 7 | 45 MB | 17.8 min | 64 |

## Batches 1 and 2 (2026-12-10): 1993 to 2025

| Map | Files | What happened |
|---|---|---|
| SIM-3508 (2025), surficial geology of the Madison Valley, 1:50,000 | 2 | Nothing found on either file. Born-digital. |
| SIM-3413 (2018), central Beaverhead Mountains, 1:50,000 | 2 | **A, B, C and D pass** on the sheet (r 0.996 to 0.999, RMSE 49 to 78 ft), lines read as strokes. The same sheet's georeferenced file is read as a second plate and gives the four again, worse: A and C pass, B and D are reviews 440 and 200 m along, with lines followed as pixels. Eight records for four sections. |
| SIM-3379 (2017), Strawberry Butte, 1:24,000 | 3 | **A, B and C pass** (r 0.992 to 0.999, RMSE 28 to 39 ft). |
| SIM-2860 (2005), Canyon Ferry Dam 30 x 60 minute, 1:100,000 | 4 | A fails 730 m along a line from its letters. C fails on a line laid by its length (r −0.01). B has no line: no map face was found round the line on the sheet with the map. *2026-12-22: its sheets are stored turned too; not tried with the turn taken out (`NO_LINES.md`).* *2026-12-22: later the same day: with its line turned by 90° C fits the ground at r 0.999 (`FAILED_SECTIONS.md`).* |
| I-2774 (2003), Nelson quadrangle, 1:24,000 | 1 | **C and D pass** (r 0.999). A and B are reviews on a constant offset: 78 ft above the ground and 122 ft below it. |
| I-2773 (2002), Hogback Mountain, 1:24,000 | 1 | All four fail. B and D have their lines read as strokes and fit 780 and 350 m along (r −0.41 and 0.66); A and C are on lines between letters the vision model read (r 0.61 and 0.55). Born-digital, the sister sheet of I-2774. *2026-12-22: the PDF page is stored turned, which is why. With the turn taken out B, C and D pass and A fails (`NO_LINES.md`; not built).* |
| I-2634 (1999), Sedan quadrangle, 1:48,000 | 1 | C is a review (r 0.980, RMSE 185 ft). Nothing else found. |
| I-2593 (1998), western Cut Bank 1 x 2 degree, 1:250,000 | 1 | A fails 2,170 ft above the ground. B has no line. A scan. |
| MF-2259 (1994), Sliderock Mountain area, 1:50,000 | 1 | A is a review (r 0.970, RMSE 254 ft), laid along the middle of its line. One polygon. 11 minutes for one sheet. |
| GQ-1729 (1993), Ennis Lake, 1:24,000 | 1 | A has no line. A scan. |

## Batches 3 and 4 (2026-12-10): 1976 to 1992

Scans. Three of batch 3's five maps gave nothing.

| Map | Files | What happened |
|---|---|---|
| I-2267 (1992), Kalispell 1 x 2 degree, 1:250,000 | 1 | Nothing found. |
| PP 1495 (1990), southwestern Ruby Range, 1:24,000 | 2 | Nothing found on either plate. |
| I-1508-B (1989), central Glacier National Park, 1:69,500 | 2 | A is a review (r 0.968, RMSE 454 ft), laid along the middle of its line. 37 of 42 polygons named. |
| OF-82-1030 (1983), Glacier Park quadrangles, 1:48,000 | 1 | A fails 3,400 ft under the ground, on a straight line between letters. Its ticks are round feet in metres (305, 1525, 2745) and read as feet; read in metres since 2026-12-20 (PLAN.md) it fails still, its right half on the ground and its left some 800 ft under it, 800 m along. *2026-12-22: the printed line bends twice, as the drawing marks; ours is straight (`FAILED_SECTIONS.md`).* |
| I-1300 (1982), Choteau 1 x 2 degree, 1:250,000 | 1 | Nothing found. |
| I-1362 (1982), north and south Moccasin Mountains, 1:24,000 | 1 | **A and B pass** (r 0.995, RMSE 40 and 49 ft), 63 of 71 and 44 of 49 polygons named. A colour scan. |
| OF-81-870 (1981), Pearl School quadrangle, coal sections, 1:24,000 | 3 | A has no line: no map face was found round it on either plate tried. |
| OF-80-212 (1980), Holmes Ranch quadrangle, coal, 1:24,000 | 2 | A is a review on low relief (r 0.909, RMSE 43 ft). 3 of 40 polygons named. |
| OF-77-350 (1977), Bob Marshall Wilderness, 1:125,000 | 1 | Nothing found. The log has "overly large image" from the renderer; the check went on and ended. |
| OF-76-527 (1976), Cleveland Mountain, 1:48,000 | 1 | A is a review (r 0.944, 213 ft above the ground). C fails 780 m along. B has no line. Five polygons and one. |

## Batches 5 to 7 (2026-12-10): 1963 to 1972

Bulletins, Professional Papers and Water-Supply Papers, all scans. 5 pass
and 6 are reviews of 76 found; 47 have no line, 28 of them one paper's.

| Map | Files | What happened |
|---|---|---|
| PP 663-B (1972), Sun River Canyon, 1:48,000 | 5 | Thirteen records, none placed right: eight fail (five on lines between letters the vision model read) and five have no line. Sections on two plates, both lettered from A; three drawings with no letter were dropped. |
| PP 726-A (1972), Great Falls aeromagnetic and gravity, 1:250,000 | 3 | A fails at the end of the search on a line of 218 km (r 0.90). A drawing with no letter was dropped. |
| PP 665 (1971), east flank of the Elkhorn Mountains, 1:48,000 | 4 | **C, D and E pass** (r 0.995 to 0.999, RMSE 28 to 40 ft). B is a review 230 m along. One fails and one has no line. About half the polygons named. |
| OF-70-333 (1970), north end of the Ruby Range, 1:24,000 | 2 | A fails at the end of the search. C, D and F have no line. |
| Bulletin 1277 (1969), Gardiner area, 1:24,000 | 1 | A fails (r 0.84, 110 m along, 334 ft above the ground). 41 of 61 polygons named. |
| PP 526-A (1966), Livingston coal field, 1:48,000 | 7 | A and B fail, one on a line laid by its length. One polygon and three. |
| WSP 1550 (1965), damsites on the Flathead River, 1:9,600 | 4 | **Twenty-eight sections, none with a line.** Four plates of damsite plans, each lettered from A, with their sections beside them: no plate has a map face, and the log has 41 lines found on a plate with none. |
| WSP 1576-F (1965), Fort Belknap Indian Reservation, 1:62,500 | 1 | A and B have no line. |
| Bulletin 1141-P (1964), Cleveland quadrangle, Bearpaw Mountains, 1:31,680 | 1 | B and D have no line. A and C were not read. |
| Bulletin 1149 (1964), Winnett and Mosby area, 1:63,360 | 3 | A fails at the end of the search. None of 55 polygons named. |
| Bulletin 1181-B (1964), Rattlesnake quadrangle, Bearpaw Mountains, 1:31,680 | 1 | D is a review 160 m along (r 0.951). A fails on a line laid by its length. B and C have no line. |
| PP 414-F (1964), Fort Peck area, 1:48,000 | 3 | A, D and E are reviews on low relief (92 to 303 ft); E's line is laid by its length and fits 370 m along. Two have no line. Drawn at 6.5 times vertical. |
| Bulletin 1121-J (1963), Duck Creek Pass, 1:62,500 | 1 | A and B have no line. |
| Bulletin 1151 (1963), Basin quadrangle, 1:48,000 | 7 | **D and E pass** (r 0.998 and 0.997). A and B fail on lines laid by their length. Few polygons named: 3 of 28 and 4 of 30 on the passes. |
| I-367 (1963), Poplar quadrangle, 1:62,500 | 1 | A is a review 180 m along (r 0.988, RMSE 22 ft). Georeferenced from eight graticule labels the vision model read. |

## Batches 8 to 10 (2026-12-10): 1952 to 1963

More Bulletins and Professional Papers. 7 pass and 7 are reviews of 48
found. Batch 8 added four maps, not five.

| Map | Files | What happened |
|---|---|---|
| Bulletin 1111-G (1962), Otter Creek quadrangle, 1:62,500 | 5 | **B and C pass** on low ground (r 0.978 and 0.974, RMSE 30 and 18 ft); C is one polygon. Three fail, two of them on lines between OCR letters, and one has no line. Sections on three plates, each lettered from A. |
| Bulletin 1081-E (1961), Lloyd quadrangle, Bearpaw Mountains, 1:31,680 | 1 | A fails at the end of the search. B and C have no line. |
| Bulletin 1111-F (1961), Bonner quadrangle, 1:62,500 | 1 | **A and D pass** (r 0.991 and 0.982, RMSE 130 and 170 ft). B fails in place (r 0.82, 342 ft above the ground). C has no line. |
| Bulletin 1081-C (1960), Maddux quadrangle, Bearpaw Mountains, 1:31,680 | 1 | A fails on a line between OCR letters. B has no line. |
| PP 428 (1963), Jefferson City quadrangle, 1:48,000 | 18 | **D passes** (r 0.992). A is a review, 198 ft above the ground. Three fail on lines laid by their length and one has no line. Eighteen plates, sections on the first; the log has twenty lines found on plates with no map face. |
| PP 296 (1959), Glacier National Park and the Flathead region, 1:125,000 | 4 | A and B are reviews (r 0.928 and 0.892; B 450 m along and 970 ft high). Three fail, three have no line. Sections on two plates, both lettered from A. |
| Bulletin 1042-N (1958), part of the Townsend Valley, 1:48,000 | 1 | B is a review 380 m along (r 0.965). A was not read. |
| Bulletin 1021-L (1957), east and southeast of Livingston, 1:24,000 | 4 | Nothing found. |
| PP 292 (1957), southern Elkhorn Mountains, 1:31,250 | 7 | **A and B pass** on plate 3 (r 0.983 and 0.997). C and a second B, on another plate, are reviews. Three fail and four have no line. Sections on five plates, three of them lettered from A; a drawing read as a second A was dropped. |
| Bulletin 1027-J (1956), Stanford and Hobson area, 1:62,500 | 4 | A has no line. |
| Bulletin 1027-M (1956), western Mineral County, 1:62,500 | 4 | A is a review on a line laid by its length (r 0.966), put along the end of it. |
| Bulletin 1026 (1955), Bighorn Canyon and Hardin area, 1:62,500 | 8 | Three fail at the end of the search, two As among them from two plates. |
| Bulletin 988-G (1953), Free Enterprise mine, 1:12,000 | 3 | Nothing found. |
| OF 52-82 (1952), Nashua quadrangle, 1:48,000 | 1 | B and F fail at the end of the search. Three and five polygons. |

## Batches 11 to 13 (2026-12-10): 1894 to 1948

Old Bulletins and five folios. The folios give 37 of the 46 records: 8
pass and 12 are reviews, at the limits 1:250,000 allows (RMSE 270 to 560
ft on the passes).

| Map | Files | What happened |
|---|---|---|
| Bulletin 956 (1948), Libby quadrangle, 1:125,000 | 2 | Four with no line, three drawings with no letter dropped. |
| Bulletin 856 (1935), Big Horn County and the Crow Indian Reservation, 1:190,000 | 4 | A fails on a line between OCR letters. |
| Bulletin 786-B (1927), Cat Creek and Devils Basin oil fields, 1:125,000 | 1 | Nothing found. |
| Folio 196 (1915), Philipsburg, 1:125,000 | 2 | Four strips. S1 is a review; all four sit 2,300 to 5,500 ft under the ground, three of them at the end of the search. |
| PP 78 (1913), Philipsburg quadrangle, 1:125,000 | 2 | Nothing found. |
| Bulletin 356 (1909), Great Falls coal field, 1:125,000 | 1 | Nothing found. |
| Bulletin 390 (1909), Lewistown coal field, 1:125,000 | 1 | Nothing found. |
| PP 57 (1907), Marysville mining district, 1:31,250 | 2 | D fails 480 m along. A and B have no line; a drawing with no letter dropped. |
| Folio 55 (1899), Fort Benton, 1:250,000 | 4 | Eleven strips found, eight read. **S1, S5 and S8 pass** (r 0.927 to 0.986). S7 is a review at the end of the search. Four fail. |
| Folio 56 (1899), Little Belt Mountains, 1:250,000 | 4 | Thirteen strips found, ten read. **S7 and S9 pass** (r 0.944 and 0.981), with one polygon named of 22 and none of 19. Five reviews, two of them at the end of the search and S8 5,300 ft under the ground. Three fail. |
| Folio 38 (1897), Butte special, 1:15,000 | 3 | Seven strips, all fail. A mining district at 1:15,000. |
| Folio 24 (1896), Three Forks, 1:250,000 | 2 | Eight strips found, six read. **S4 passes** 610 m along (r 0.923). Four reviews, three of them 780 to 800 m along. One fails. |
| Folio 1 (1894), Livingston, 1:250,000 | 2 | Six strips found, three read. **S1 and S3 pass** (r 0.982 and 0.948). S2 is a review. |

## Seen and not fixed

To work from when the state is done, with Washington's and Idaho's lists.
Marked *again* where they showed the same.

- **One sheet in two files is read twice**: SIM-3413's sheet and its
  georeferenced copy give eight records for four sections, and the second
  reading is the worse one (batch 1). SIM-3508 and SIM-2860 also come as
  two files of one sheet. New. Both readings of a section would go to a
  release under one letter.
- **A born-digital quadrangle with every section failing**: I-2773, two of
  them on lines read as strokes (batch 2). Its sister I-2774 passes two and
  has two reviews. Not looked into.
- **No map face round a line on a born-digital 1:100,000 sheet**: SIM-2860
  B (batch 1).
- **A line laid by its length** is wrong (SIM-2860 C). *Again*: one right
  in 29 over Washington and Idaho.
- **Scanned maps at 1:62,500 and smaller**: I-2593 (batch 2). *Again.*
- **Nothing found at all**: SIM-3508 (batch 1). *Again.*
- **Nothing found on 1:250,000 sheets**: I-2267, I-1300, and OF-77-350 at
  1:125,000 (batches 3 and 4). *Again.*
- **A plate too large to render**: OF-77-350 (batch 4). *Again* (PP 478),
  though here the check ended and the map only gave nothing.
- **Coal-section sheets**: OF-81-870 and OF-80-212 come with plates of
  coal sections, which are columns and not cross sections (batch 4). One
  review between them.
- **Plans with no map face**: WSP 1550's 28 sections on four damsite plans
  at 1:9,600 (batch 6). *Again* (Bulletin 969-F, Bulletin 1027-C): Blake's
  word of 2026-12-10 is that a map that cannot be georeferenced is skipped
  and says why. That one paper is 28 of Montana's 49 sections with no line
  so far.
- **Same letters on several plates**: PP 663-B, thirteen records and none
  right (batch 5); WSP 1550. *Again.*
- **Drawings found with no letter read are dropped**: PP 663-B (three),
  PP 726-A, PP 414-F (two) (batches 5 and 7). *Again.*
- **A line laid by its length**: five more, four fails and a review that
  fits 370 m along (PP 526-A B, Bulletin 1181-B A, Bulletin 1151 A and B,
  PP 414-F E). *Again.*
- **No line on single-sheet quadrangle Bulletins of the 1960s**: Bulletin
  1141-P, Bulletin 1121-J, WSP 1576-F, two each, and two of Bulletin
  1181-B's four (batches 6 and 7). The letters on the map are not found.
- **Passes with few polygons named**: Bulletin 1151 D and E (batch 7).
- **A line laid by its length**, six more: five fails and a review (PP
  428's three, PP 296, PP 292, OF 52-82 F; Bulletin 1027-M A the review).
  Eleven in Montana so far: nine fails and two reviews.
- **Lines between letters read by OCR alone** fail every time: Bulletin
  1111-G (two), Bulletin 1081-C, PP 296, PP 292, Bulletin 1026 (batches 8
  to 10). *Again*: 0 of 12 over Washington and Idaho.
- **Same letters on several plates**: Bulletin 1111-G, PP 296, PP 292,
  Bulletin 1026 (batches 8 to 10). *Again.*
- **A publication of many plates**: PP 428, eighteen plates and most of
  batch 9's 41 minutes and 779 vision calls, for sections that are all on
  the first. *Again.* **Less since 2026-12-12** (PLAN.md): plates sorted by the decision model; OF-75-625 uses 1,152 vision readings of 1,568, Bulletin 1055-H 860 of 1,409, PP 428 324 of 482.
- **Folio strips at 1:250,000 pass and review far along their lines**:
  Folio 24's S4 passes 610 m along and three of its reviews are at 780 to
  800 m; Folio 55 S1 passes 410 m along (batches 12 and 13). The limits at
  this scale let them through. Whether they are in place was not looked
  at.
- **Folio strips far under the ground**: Folio 196's four (2,300 to 5,500
  ft) and Folio 56 S8 (5,300 ft), reviews among them (batches 11 and 12).
  A sea level read in the wrong place. **Less since 2026-12-14** (PLAN.md):
  an offset larger than the ground's relief fails; Folio 196 S1 and Folio
  56 S8, the reviews, do now. Philipsburg's strips stand on "2500 feet
  above sea level": read so, S2 is a review 130 m along.
  **2026-12-20** (PLAN.md): read with sea level at their drawn base, Folio
  55 S6 passes (r 0.953) and Folio 56 S3 is a review; Folio 196 S1 and S4
  and Folio 56 S8 come within half their error so, but stay 1,700 to 2,100
  ft off and are left as they were.
- **Folio strips found and not read**: 45 strips on five folios, 37
  records (batches 11 to 13).
- **A folio with no sheet called "area"** takes every sheet: Folios 55, 56
  and 38 (batches 12 and 13). *Again* (Folio 45).
- **Nothing found on old 1:125,000 sheets**: Bulletin 786-B, PP 78,
  Bulletin 356, Bulletin 390 (batches 11 and 12). *Again.*
- **Drawings with no letter dropped**: Bulletin 956 (three), PP 57 (batch
  11 and 12). *Again.*
- **A section recorded twice passes twice**: PP 292 B on two plates
  (batch 9), with SIM-3413's four (batch 1).

