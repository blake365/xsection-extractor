# New York

USGS maps with a plate on the Publications Warehouse, added five at a time,
newest first (`tools/state.py`), the whole state before anything is fixed
(Blake, 2026-12-09). The first of the four states of "the north edge" Blake
asked for on 2026-12-22, run on this machine with the pipeline as it was at
4900117. Every batch is a first run.

New York has 114 maps with sections, 33 from the USGS; 16 of those have a
listed plate, are the newest edition of their quadrangle and were not yet
in the pipeline. The rest are mostly the state survey's and museum's, their
licences not checked.

**All 16 were run on 2026-12-22 in four batches. 40 records: 3 pass, 10 are
reviews, 10 fail and 17 have no line.** By placement alone 3 of 23 placed
pass. Three maps gave no section. Every check ran to its end. Cost: 79
files, 619 MB, 66 minutes, and 4,100 vision readings, about $66 at the API's
price (the readings each map's `caches.json` lists).

Eleven of the sixteen are ground-water papers: valley fill or Long Island's
coastal plain, mostly 45 to 540 ft of relief, drawn at 10 to 79 times their height
from well to well. Only two are of bedrock (I-1725, PP 376), and one is a folio.

What stops each of the 27 sections that fail or have no line was looked up one
by one the same day (`FAILED_SECTIONS.md`, `NO_LINES.md`); it is short here.

## The maps

- **OF-2002-284** (2003, Waverly-Sayre, 1:24,000): B passes (r 0.995, RMSE 7
  ft), 89% of it one blank polygon, the bedrock. A's printed line sags south
  between its ends; ours is straight.
- **OF-98-275** (1999, Port Jervis, 1:24,000): A and C pass (r 0.97 and 0.99),
  81 and 62% of them one blank polygon named bedrock (br). B, E and F are
  reviews (RMSE 6 to 28 ft): the same drawing, not divided between its units.
  D runs along the valley floor, 45 ft of relief. G is drawn at a scale of
  its own.
- **WSP 1669-D** (1964, Huntington-Smithtown, 1:62,500): A, B, E and F reviews
  (r 0.77 to 0.91, 320 to 590 m along), nothing named. D's line follows a
  shore, C's bends from well to well were not followed.
- **WSP 1613-A** (1963, southern Nassau, 1:96,200): the section lettered X (r
  0.92, RMSE 9 ft) and B (r 0.42) reviews on 93 and 110 ft of relief, almost
  nothing named. A's surface is read off the plate's border; C is drawn at twice the
  map's scale.
- **OF-82-113** (1982, Jamestown), **OF-82-112** (South Fallsburgh) and
  **OF-82-85** (Corning), all 1:24,000: six sections, all failing for one
  reason, **the map laid on the wrong rectangle** (40 mm out on Jamestown,
  175 mm on Corning) though each prints its latitudes and longitudes.
  Jamestown's seventh, lettered E, is A′-A″.
- **OF-82-552** (1982, East Rochester, 1:24,000): E a review (r 0.95, 200 m
  along); D's drawing was read at 273 of its 673 pt.
- **WSP 1825** (1966, northeastern Nassau, 1:48,000), **WSP 1539-X** (1962,
  Plum Island), **I-2692** (2000, the Sound off Roanoke Point): seven sections
  drawn at a scale other than their map's, none with a line. I-2692's two are
  seismic profiles of the sea floor.
- **I-1725** (1989, Beaver Creek, 1:18,000): three sections in colour, their
  lines found, on an irregular map with State Plane and UTM ticks and no face
  found.
- **WSP 1619-GG** (1963, Southold, 1:48,000): B and F; the map is turned some
  35° on its sheet and was not placed.

## Maps that gave no section

- **GF-83** (1902, New York City folio, 1:62,500): **the Harlem sheet carries
  seven strips of sections, across the Hudson, Manhattan and the Bronx**, and
  gave none: no map face was found on the sheet. The other three quadrangles
  have no structure-section sheet.
- **PP 376** (1962, St. Lawrence County magnetite district, 1:62,500): six
  patterned sections, A to F, on plate 2, at 1:125,000. The decision model puts
  a section there at 0.99; none was framed, and no height scale is printed at
  their ends. Their lines are on plate 1, a map of irregular outline.
- **SIR-2022-5069** (2022, Oneonta, 1:27,000): the plate has the lines (A to
  M) and no section; no other file is listed.

## Seen and not fixed

- **A map laid on the wrong rectangle though its coordinates are printed** (OF-82-85,
  -112, -113): six of the ten fails, the first thing on `FAILED_SECTIONS.md`'s list.
- **Sections at a scale of their own beside their map** (ten of the 17 with no
  line), with a bar scale or none.
- **A folio's structure sheet with no map face found** (GF-83).
- **Lines from well to well**, taken as straight (OF-2002-284 A, WSP 1669-D C).
- **Bodies of ground-water sections named in words or by pattern**: reviews
  with nothing named (WSP 1669-D, 1613-A), or one blank polygon.
