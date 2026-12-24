# Pennsylvania

USGS maps with a plate on the Publications Warehouse, added five at a time,
newest first (`tools/state.py`), the whole state before anything is fixed
(Blake, 2026-12-09). The first of the four states Blake chose on 2026-12-23,
run on this machine the night of the full recheck, with the pipeline as it was
at 50ba04e. Every batch is a first run.

Pennsylvania has 226 maps with sections, 101 from the USGS; 33 of those have a
listed plate, are the newest edition of their quadrangle and were not yet in
the pipeline. Of the rest, 124 are the state survey's, their licenses not
checked.

**All 33 were run on 2026-12-24 in seven batches. 103 records: 9 pass, 52 are
reviews, 33 fail and 9 have no line.** By placement alone 20 of 94 placed pass.
13 maps gave no section, and 11 of those have one. One check stopped partway
(I-514-B). Cost: 110 files, 707 MB, 3.1 hours, and 4,084 vision readings,
about $65 at the API's price (the readings each map's `caches.json` lists).

## The maps, newest first

- **OF-97-33** (1997, Nazareth, 1:24,000): no section found. It has three,
  printed sideways beside the map and lettered by hand.
- **OF 96-547** (1996, Hellertown, 1:24,000): the same, two sections.
- **OF 96-700** (1996, Catasauqua, 1:24,000): the same, three.
- **Bulletin 1994** (1993, New Tripoli, 1:24,000): four sections printed
  sideways, all missed. The one record, A, is a drawing of an outcrop at the
  foot of the plate (r −0.11).
- **OF-82-493** (1982, Kutztown and Hamburg, 1:24,000): no section found; both
  map plates print theirs sideways, on dark scans.
- **OF-78-392** (1978, Kunkletown, 1:24,000): no section found; a plate of four,
  sideways, on a lined blueprint.
- **I-514-A** (1967, the Northeast Corridor, bedrock, 1:250,000): 12 records, no
  pass. Sections up to 150 km long, L cut over four plates. The surfaces are read
  as steps, or run off the drawing; L's four pieces are each taken for the whole.
- **I-514-B** (1967, the same, coastal plain, 1:250,000): five fails, then the
  check stopped: a plate too large to draw at 150 dpi, which one step does not
  catch. A, E and F lie 200 to 500 ft under the ground, so their lines are not
  where the sections are.
- **Bulletin 1213** (1966, Ransom, 1:24,000): A passes (r 0.99, RMSE 31 ft).
- **Bulletin 1143-B** (1964, Lawrence County, 1:62,500): no section: its plates are
  measured columns.
- **Bulletin 1173** (1964, Evitts Creek and Pattersons Creek, 1:24,000): B passes
  (r 1.00, RMSE 64 ft); A is a review on names on both plates.
- **Bulletin 1138** (1963, Lehighton, 1:62,500): A and B are reviews (r 0.96 and
  0.91). B's second drawing has no line.
- **PP 379** (1963, Elmira-Williamsport, 1:250,000): A and B have no line; the
  straight lines of their length don't fit the ground.
- **C-43** (1958, Minersville, 1:12,000): H passes and eight are reviews, all at
  r 0.99 or more. B's heights are read 3,000 ft low; G is two drawings read
  as one.
- **PP 288** (1956, Potter County, 1:62,500): no section but a profile of a hillside.
- **C-12** (1953, Mount Carmel, southeast, 1:6,000): A and C are placed (r 0.99
  and 0.95). B and D fail because a ruled height line is taken for the ground.
  No legend read.
- **C-10** (1951, Mount Carmel, east-central, 1:6,000): the same. A is placed (r 0.99);
  on B and C the land surface drawn is on the ground to within a few feet and
  the ruled 1,500 ft line is read instead.
- **Folio 227** (1945, Hollidaysburg-Huntingdon, 1:62,500): eleven strips on two
  sheets, seven reviews (r 0.85 to 0.96) and four fails.
- **PP 204** (1944, Hanover-York, 1:62,500): six sections; A is laid wrong, and B to
  F have no line. Lines are found for them, but the latitudes and longitudes on
  plate 1 are taken to put it at 1:190,080, which makes them three times too long.
- **Bulletin 891** (1938, Honeybrook and Phoenixville, 1:62,500): no section
  found. Five colored ones run under the map, each a third of an inch high.
- **Bulletin 855** (1936, Bellefonte, 1:62,500): six reviews (A to E at r 0.95 to
  0.98, F 0.76) and G fails, its line wrong.
- **Folio 224** (1934, Somerset-Windber, 1:62,500): one review (r 0.94), its colors
  another unit's.
- **Bulletin 840** (1933, Middletown, 1:62,500): four reviews (r 0.53 to 0.89) and a
  fail. The surfaces are read as steps.
- **Folio 223** (1932, Coatesville-West Chester, 1:62,500): one strip, 380 ft under the
  ground.
- **Folio 225** (1929, Fairfield-Gettysburg, 1:62,500): 14 strips: two pass, nine are
  reviews. S5, S10 and S12 fail on heights alone: S5 and S10 have the
  ground's shape (r 0.98 and 0.99) and lie 300 and 540 ft under it.
- **Folio 162** (1909, Philadelphia, 1:62,500): no strip found; its structure
  sheets have six.
- **Folio 170** (1909, Mercersburg-Chambersburg, 1:62,500): four of nine strips pass
  (r 0.97 to 0.98), three are reviews, S1 and S7 fail.
- **Folio 133** (1905, Ebensburg, 1:62,500): two reviews on names (r 0.98 and 0.99).
- **Folio 110** (1904, Latrobe), **92** (1903, Gaines), **93** (1903, Elkland-Tioga) and
  **94** (1903, Brownsville-Connellsville), all 1:62,500: no strip found on any
  of the six structure sheets. Five have them: one, two, one and two, and one.
- **Folio 82** (1902, Masontown-Uniontown, 1:62,500): one review (r 0.96), 21% named.

## Seen and not fixed

- **Sections printed sideways** beside the map: six maps, more than 20 sections, none found.
  Each plate is read turned both ways, but by its own words alone; the vision
  model is asked where the drawings are only on the plate as printed. These are
  lettered by hand, or on dark scans, and OCR reads no scale.
- **Folio strips not found**: 13 on seven sheets of five folios, in plain sight. Two
  causes, in `NO_LINES.md` ("Sections that were never read").
- **A ruled height line taken for the ground** (C-10 B, C, D; C-12 B, D).
- **A plate placed at the wrong scale by its printed coordinates** (PP 204).
- **Strips with the right shape at the wrong height** (Folio 225 S5, S10, S12).
- **Colored sections a third of an inch high under a map** (Bulletin 891), as in
  Bulletin 839 in Massachusetts.
- **A plate too large to draw stops the check** (I-514-B). Fixed later that day.
- **One section over several plates** (I-514-A L).
- **A drawing of an outcrop taken for a section** (Bulletin 1994).
