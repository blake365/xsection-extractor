# Wisconsin

USGS maps with a plate on the Publications Warehouse, added five at a time,
newest first (`tools/state.py`), the whole state before anything is fixed
(Blake, 2026-12-09). The first of five northern states Blake asked for on
2026-12-21, run on this machine with the pipeline as it was at 56f123d.
Every batch is a first run.

Wisconsin has 63 maps with sections, 15 from the USGS; 10 of those have a
listed plate, are the newest edition of their quadrangle and were not yet
in the pipeline. The rest are the state survey's, their licences not
checked.

**All 10 were run on 2026-12-21 in two batches. 20 records: 1 passes, 10
are reviews, 6 fail and 3 have no line.** By placement alone 2 of 17
placed pass. Two maps gave no section. Every check ran to its end. Cost:
45 files, 190 MB, 40 minutes, and 1,063 vision readings, about $17 at the
API's price (the readings each map's `caches.json` lists; `state.py`'s own
count, 2,495, took in another job's calls that evening).

Five of the ten are ground-water papers whose sections run 19 to 79 km over
ground with 90 to 330 ft of relief, drawn at 24 to 104 times their height.

## The maps

- **WSP 1878** (1970, Racine and Kenosha Counties, 1:125,000): the best
  placed. C passes (r 0.966, RMSE 22 ft); A places as a pass (r 0.943) with
  nothing named; E (r 0.934) fits best 790 m along; B a review (r 0.58).
  **C's pass is wrong on its geology**: the sheet left blank under the drift
  is one polygon, 83% of the section, named Maquoketa Shale from one of the
  three formations printed in it.
- **WSP 1796** (1965, Portage County, 1:62,500): two reviews, A (r 0.90) and
  B (r 0.81), 98% named, 430 and 570 m along.
- **PP 513** (1966, Menominee iron district, 1:24,000): four sections in
  colour under two maps. B a review (r 0.835, RMSE 15 ft). A on plate 1 and A
  and C on plate 2 fail at r 0.46 to 0.77: the unit symbols printed over the
  ground are taken into it, as blocks up to 500 ft high. 46 to 49% of them
  is named; most of the rest is the blue Michigamme slate (pꞒm), which with
  the Sturgeon quartzite (pꞒs) is missing from the legend read (16 units).
- **WSP 1421** (1957, Outagamie County, 1:86,500): four sections of wells
  joined by lines, no colour. B and D reviews at r 0.5, 730 and 790 m along;
  A and C fail, C on its frame's base.
- **WSP 1779-U** (1965, Dane County, 1:250,000): two sections named by
  places (Blue Mounds to London, Brooklyn to near De Forest), with no
  letters. A a review with an error of 174 ft over ground with 237 ft of
  relief; B no line.
- **WSP 2047** (1978, Door County, 1:125,000): A a review whose top is a
  level line (r 0.22, 770 m along); B no line.
- **SIM-2869** (2006, Port Wing and Solon Springs, 1:100,000): A drawn 65,000
  ft deep at its true scale with its top at sea level, 720 ft under the
  ground all along; fails on its error. All of it named.
- **OF-59-99** (1958, southern Menominee district, 1:20,000): one record, A,
  with no line. It is a ground magnetometer profile, not a section: plate 27
  has about fifteen.
- **PP 633** (1971, Florence area): no section found. Plate 4 has two small
  ones, A and its restoration, beside a page-size map.
- **OF-82-301** (1982, Iron River, surficial): none on its plate.

## Seen and not fixed

- **Symbols printed over the ground taken for part of it** (PP 513 A twice and
  C): the drawings' own tops look close to the ground.
- **A legend read in part** (PP 513: pꞒm, pꞒs and pꞒvt missing), as in the
  western states; the plan's item 10 is for it.
- **Blank sheet below the drift named from one of several formations printed
  in it** (WSP 1878 C, a pass).
- **A section's end letter taken for a unit**: WSP 2047's plates explain
  areas A to D, which became its legend, and the letter A at the section's
  end named a polygon.
- **A magnetometer profile kept as a section with no line** (OF-59-99).
- **A deep section with its top at sea level** (SIM-2869), as other regional
  ones drawn without topography: its line may be right, and its error is
  the ground's height.
- **Reviews on low relief that say little**: a top that is a level line (WSP
  2047 A), well logs joined by straight lines (WSP 1421 B and D).
- **Sections named by places, without letters** (WSP 1779-U).
