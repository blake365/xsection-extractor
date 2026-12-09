# Idaho

USGS maps with a plate on the Publications Warehouse, added five at a time,
newest first (`tools/state.py`), the whole state before anything is fixed
(Blake, 2026-12-09). Run after Washington and its first fixes (PLAN.md,
2026-12-09, late), to get more failures on older maps to go on: 5 of
Idaho's 58 maps are from 2000 on, 16 from the 1980s and 1990s, 24 from 1950
to 1979 and 13 older. Every batch is a first run. Each map gets a line from
the log and the numbers; the check plots of the passes and reviews were
looked at, the plates were not, and printed sections are not counted.

Idaho has 360 maps with sections, 102 from the USGS.

| | Maps | Found | Pass | Review | Fail | No line |
|---|---|---|---|---|---|---|
| Batch 1 (2001 to 2012) | 5 | 11 | 2 | 5 | 3 | 1 |
| Batch 2 (1991 to 1996) | 5 | 7 | 2 | 1 | 3 | 1 |
| Batch 3 (1989 to 1990) | 5 | 5 | 0 | 0 | 0 | 5 |
| Batch 4 (1983 to 1989) | 5 | 9 | 4 | 1 | 3 | 1 |

## What a batch costs

| | Plates | Download | Check, five at once | Vision calls |
|---|---|---|---|---|
| Batch 1 | 10 | 120 MB | 40.1 min, nearly all of it SIR-2007-5046's four sheets of 45 to 58 in | not counted: the cache's images were being cleared while it ran |
| Batch 2 | 5 | 76 MB | 11.6 min | 185 |
| Batch 3 | 5 | 126 MB | 4.3 min | 98 |
| Batch 4 | 8 | 150 MB | 13.4 min | 262 |

## Batches 1 to 4 (2026-12-09): 1983 to 2012

| Map | Plates | What happened |
|---|---|---|
| SIM-3191 (2012), Fish Creek Reservoir, 1:24,000 | 1 | **B and C pass** (r 0.997 and 0.998). A is a review (RMSE 89 ft). Born-digital. |
| OF-2008-1103 (2008), Almo quadrangle and City of Rocks, 1:24,000 | 1 | A, B and C are reviews (r 0.971, 0.987, 0.875; RMSE 55 to 154 ft). Born-digital, lines read as strokes; the surfaces sit 50 to 150 ft off the ground. |
| SIR-2007-5046 (2007), Hells Canyon study area, 1:48,000 | 4 | A is a review 460 m along (r 0.95). B and C fail with surfaces 2,500 ft off; D has no line. One polygon each. Two plates each cut into a north and a south part. 40 minutes. |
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
