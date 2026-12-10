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

**Not finished: batches 1 to 4 of about 13 are in.**

| | Maps | Sections found | Pass | Review | Fail | No line |
|---|---|---|---|---|---|---|
| Batch 1 (2003 to 2025) | 5 | 18 | 11 | 4 | 2 | 1 |
| Batch 2 (1993 to 2002) | 5 | 9 | 0 | 2 | 5 | 2 |
| Batch 3 (1982 to 1992) | 5 | 2 | 0 | 1 | 1 | 0 |
| Batch 4 (1976 to 1982) | 5 | 7 | 2 | 2 | 1 | 2 |

Batch 1's 18 count SIM-3413's four sections twice (below): 14 sections,
8 pass, 3 review, by the better reading of each.

## What a batch costs

| | Files | Download | Check, five at once | Vision calls |
|---|---|---|---|---|
| Batch 1 | 12 | 622 MB | 28.6 min | 177 |
| Batch 2 | 5 | 67 MB | 11.3 min | 132 |
| Batch 3 | 7 | 73 MB | 5.9 min | 130 |
| Batch 4 | 8 | 82 MB | 6.4 min | 271 |

## Batches 1 and 2 (2026-12-10): 1993 to 2025

| Map | Files | What happened |
|---|---|---|
| SIM-3508 (2025), surficial geology of the Madison Valley, 1:50,000 | 2 | Nothing found on either file. Born-digital. |
| SIM-3413 (2018), central Beaverhead Mountains, 1:50,000 | 2 | **A, B, C and D pass** on the sheet (r 0.996 to 0.999, RMSE 49 to 78 ft), lines read as strokes. The same sheet's georeferenced file is read as a second plate and gives the four again, worse: A and C pass, B and D are reviews 440 and 200 m along, with lines followed as pixels. Eight records for four sections. |
| SIM-3379 (2017), Strawberry Butte, 1:24,000 | 3 | **A, B and C pass** (r 0.992 to 0.999, RMSE 28 to 39 ft). |
| SIM-2860 (2005), Canyon Ferry Dam 30 x 60 minute, 1:100,000 | 4 | A fails 730 m along a line from its letters. C fails on a line laid by its length (r −0.01). B has no line: no map face was found round the line on the sheet with the map. |
| I-2774 (2003), Nelson quadrangle, 1:24,000 | 1 | **C and D pass** (r 0.999). A and B are reviews on a constant offset: 78 ft above the ground and 122 ft below it. |
| I-2773 (2002), Hogback Mountain, 1:24,000 | 1 | All four fail. B and D have their lines read as strokes and fit 780 and 350 m along (r −0.41 and 0.66); A and C are on lines between letters the vision model read (r 0.61 and 0.55). Born-digital, the sister sheet of I-2774. |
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
| OF-82-1030 (1983), Glacier Park quadrangles, 1:48,000 | 1 | A fails 3,400 ft under the ground, on a straight line between letters. |
| I-1300 (1982), Choteau 1 x 2 degree, 1:250,000 | 1 | Nothing found. |
| I-1362 (1982), north and south Moccasin Mountains, 1:24,000 | 1 | **A and B pass** (r 0.995, RMSE 40 and 49 ft), 63 of 71 and 44 of 49 polygons named. A colour scan. |
| OF-81-870 (1981), Pearl School quadrangle, coal sections, 1:24,000 | 3 | A has no line: no map face was found round it on either plate tried. |
| OF-80-212 (1980), Holmes Ranch quadrangle, coal, 1:24,000 | 2 | A is a review on low relief (r 0.909, RMSE 43 ft). 3 of 40 polygons named. |
| OF-77-350 (1977), Bob Marshall Wilderness, 1:125,000 | 1 | Nothing found. The log has "overly large image" from the renderer; the check went on and ended. |
| OF-76-527 (1976), Cleveland Mountain, 1:48,000 | 1 | A is a review (r 0.944, 213 ft above the ground). C fails 780 m along. B has no line. Five polygons and one. |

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

