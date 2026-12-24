# Massachusetts

USGS maps with a plate on the Publications Warehouse, added five at a time,
newest first (`tools/state.py`), the whole state before anything is fixed
(Blake, 2026-12-09). The second of the four states Blake chose on 2026-12-23,
run on this machine the night of the full recheck, with the pipeline as it was
at 50ba04e. Every batch is a first run.

Massachusetts has 84 maps with sections, 82 from the USGS; 19 of those have a
listed plate, are the newest edition of their quadrangle and were not yet in
the pipeline.

**All 19 were run on 2026-12-24 in four batches. 50 records: 10 pass, 22 are
reviews, 5 fail and 13 have no line.** By placement alone 17 of 37 placed pass.
Four maps gave no section. One check stopped partway (MF-1923). Cost: 54 files,
357 MB, 1.5 hours, and 1,518 vision readings, about $24 at the API's price (the
readings each map's `caches.json` lists).

## The maps, newest first

- **SIM-3345** (2015, Worcester South, 1:24,000): A and B pass (r 1.00, RMSE 9
  and 7 ft).
- **SIM-3200** (2013, Nashua South, 1:24,000): A passes (r 0.99, RMSE 14 ft); B is a
  review (r 0.95).
- **SIM-3171** (2011, Grafton, 1:24,000): A and C pass (r 1.00, RMSE 8 and 23 ft); B
  is a review (r 0.93).
- **MF-1923** (1987, Massachusetts Bay, 1:125,000): seismic profiles of the sea
  floor; no line for five. The check then stopped: of points 60 km out, where it
  covers none, 3DEP's service answers with an error, which wasn't caught. Nearer
  shore its heights are 0, so none of these sections can be checked.
- **OF-78-220** (1978, Southbridge, 1:24,000): a near-black scan; the two records are
  pieces of the map face taken for sections.
- **OF-78-484** (1978, Fall River-New Bedford, 1:125,000): A has no line. Its scale is
  read as 4,300 ft off, and the four lines of its length don't fit the ground.
- **OF-75-530** (1975, East Brookfield, 1:24,000): the file is the section alone, no
  map with it.
- **MF-541-B** (1973, Warren, 1:24,000): no record. Its two sections are "across
  the northern part" and "across the southern part of map area", with no line
  printed (see `states/CT.md`).
- **PP 757** (1973, the western Gulf of Maine, 1:250,000): no record: profiles of the
  sea floor, their letters not read.
- **OF 67-170** (1967, Windsor, 1:24,000): A and B pass (r 0.99), C and D are reviews
  (r 0.94 and 0.88). E fails on its first kilometer, read at the foot of the
  drawing; the rest is on the ground.
- **Bulletin 1163-B** (1966, Norwood, 1:24,000): A and B pass (r 0.97 and 0.99), B by a
  straight line of its length found with no letter read at first; D and E are
  reviews on names, C has no line.
- **Bulletin 1163-A** (1964, Salem, 1:24,000): one review (r 0.68).
- **WSP 1669-Y** (1964, Lowell, 1:31,680): four sections, none with a line.
- **Bulletin 1061-F** (1959, Mystic Lakes-Fresh Pond, 1:31,680): Q, R and S are reviews
  (r 0.97, 0.98 and 0.89), T fails. The two called A are rows of drill logs,
  not sections.
- **OF-74-92** (1958, Becket, 1:24,000): a dark scan; the record fails, and its
  surface is the edge of the black band across the sheet.
- **Bulletin 1038** (1956, Hudson and Maynard, 1:31,680): three reviews (r 0.86, 0.93
  and 0.81).
- **Bulletin 839** (1932, the Boston area, 1:62,500): no section found. Six colored
  ones run under the map, about a quarter of an inch high.
- **Bulletin 704** (1921, Essex County, 1:250,000): no section found. Plates 1 and 2
  have one each, lettered A-B, plate 2's printed sideways.
- **Folio 50** (1898, Holyoke, 1:125,000): ten strips: S1 passes (r 0.97) and nine are
  reviews, seven of them placed as a pass and held on names.

## Seen and not fixed

- **Colored sections a quarter of an inch high under a map** (Bulletin 839), as
  Bulletin 891 in Pennsylvania.
- **A section printed sideways** (Bulletin 704 plate 2), as six maps in
  Pennsylvania.
- **An error from 3DEP's service stops the check** (MF-1923). Fixed later that day.
- **Sections of the sea floor** (MF-1923, PP 757): there is no ground to hold them
  to, and a check by 3DEP should say so and not try line after line.
- **Dark scans, whose map face or border is taken for a section** (OF-78-220,
  OF-74-92).
- **Rows of drill logs taken for sections** (Bulletin 1061-F plate 15).
- **Folio 50's names**: half of each strip or less is named.
