# Indiana

USGS maps with a plate on the Publications Warehouse, added five at a time,
newest first (`tools/state.py`), the whole state before anything is fixed
(Blake, 2026-12-09). The fourth of the five northern states Blake asked for
on 2026-12-21, run on this machine with the pipeline as it was at 56f123d.
Every batch is a first run.

Indiana has 64 maps with sections, 8 from the USGS, all 8 with a listed
plate and not yet in the pipeline. The other 56 are the state survey's,
their licences not checked.

**All 8 were run on 2026-12-22 in two batches. 11 records: 1 passes, 9 are
reviews, 1 fails and none is without a line.** By placement alone 3 of 11
placed pass, but the lines are right on nearly all: ten of the eleven fit best
within 50 m along, with errors of 4 to 23 ft. Every check ran
to its end. Cost: 8 files, 177 MB, 44 minutes, and 832 vision readings, about
$13 at the API's price (the readings each map's `caches.json` lists).

All eight are Coal Investigations maps of the 1950s and 1961 at 1:24,000, one
series to one design: a geologic map and a coal map side by side, and under
them one or two line drawings 11 to 14 km long of coal beds and drift.
**What fails is the geology.** The coals are lines with a number on each (V,
VI, VII), the rock between them has no label, and only the drift does.

## The maps

- **C-17** (1954, Shelburn): A passes (r 0.990, RMSE 4 ft) and B is a review
  (r 0.965, RMSE 5 ft, over 69 ft of relief). **A's pass is wrong on its
  geology**: all of both sections, coal measures and all, is named Qt, a till
  whose legend box is the white of the sheet.
- **C-44** (1961, Terre Haute and Dennison): A places as a pass (r 0.983, RMSE
  6 ft); B a review (RMSE 12 ft). Each is one undivided polygon.
- **C-27** (1958, Seelyville): A places as a pass (r 0.972, RMSE 5 ft), 16%
  named.
- **C-28** (1959, Coal City), **C-41** (1960, Switz City), **C-11** (1954,
  Dugger): A a review on each (RMSE 13, 12 and 14 ft). C-41 is one undivided
  polygon; C-11 is Qt from top to bottom, like C-17.
- **C-9** (1951, Linton): A and B reviews (RMSE 18 and 23 ft), nothing named.
- **C-16** (1954, Hymera): A fails (r 0.63, RMSE 18 ft, 370 m along). It
  crosses strip mines and a mine dump, and 3DEP is up to 100 ft over the
  section there.

## Seen and not fixed

- **A unit whose legend box is the sheet's own white or yellow names all the
  blank paper** (C-11, C-16, C-17; a pass on C-17 A).
- **Line drawings on yellow sheets left undivided** (C-41, C-44, C-9).
- **Rock named by nothing but the coals drawn in it**: the unit between two
  numbered coals could be told from the legend's formations, which are
  bounded by those coals; no label prints it.
- **Strip mines** (C-9, C-11, C-16, C-28, C-41): the ground has been dug or
  filled since, or the drawing shows the pit's floor as its top (C-9 B, 75 ft
  deep), which counts against sections whose lines are right.
