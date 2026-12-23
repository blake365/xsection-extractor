# Illinois

USGS maps with a plate on the Publications Warehouse, added five at a time,
newest first (`tools/state.py`), the whole state before anything is fixed
(Blake, 2026-12-09). The third of the five northern states Blake asked for
on 2026-12-21, run on this machine with the pipeline as it was at 56f123d.
Every batch is a first run.

Illinois has 206 maps with sections and only 3 from the USGS, 2 of them with
a listed plate and not yet in the pipeline. **202 are the state survey's,
which is where its sections are**: their licenses are not checked.

**Both were run on 2026-12-22 in one batch. 3 records: 1 fails and 2 have no
line.** Cost: 12 files, 17 MB, 15 minutes, and 319 vision readings, about $5
at the API's price (the readings each map's `caches.json` lists).

## The maps

- **PP 218** (1952, Hardin and Brussels, 1:62,500): three generalized
  sections of the country round the quadrangles on plate 10, lettered A to C
  under the drawings, with compass bearings at their ends and no letters on
  the map. **Their own scale bar (about 1:250,000) was not read**, and they
  were taken at the map's 1:62,500, a quarter of their length. A runs about
  62 miles, from Farmer Ridge to south of Grover, Missouri, off the map; a
  line of 24 km was laid on the map for it, and fails (r 0.53, RMSE 145 ft
  over 363 ft of relief). B and C had lines tried and turned down.
  **Plate 11's three structure sections across the Cap au Grès flexure, whose
  lines are on plate 2, were not found**: patterned drawings, true to scale,
  with a "base of exposure" line and no height scale.
- **B 1123** (1960, Dubuque South, Iowa and Illinois, 1:24,000): no section
  found, and none to find. Its plates have a diagram of ore veins and plans
  and sections of three small mines.

## Seen and not fixed

- **A scale bar printed for the sections, not read** (PP 218 plate 10): the
  pipeline reads such a scale from a note or a ratio, not from a bar.
- **A section that runs off the map given a line on it** (PP 218 A): the
  drawing names its two ends, Farmer Ridge and Grover, and the second is not
  on the map.
- **Lettered sections with no height scale** (PP 218 plate 11).
