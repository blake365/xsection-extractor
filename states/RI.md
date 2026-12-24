# Rhode Island

USGS maps with a plate on the Publications Warehouse, added five at a time,
newest first (`tools/state.py`), the whole state before anything is fixed
(Blake, 2026-12-09). The last of the four states Blake chose on 2026-12-23, run
on this machine the night of the full recheck, with the pipeline as it was at
50ba04e. Every batch is a first run.

Rhode Island has 40 maps with sections, 13 from the USGS; 6 of those have a
listed plate, are the newest edition of their quadrangle and were not yet in
the pipeline.

**All 6 were run on 2026-12-24 in two batches. 13 records: 2 pass, 3 are reviews,
7 fail and 1 has no line.** By placement alone 2 of 12 placed pass. Every map gave
a section and every check ran to its end. Cost: 8 files, 41 MB, 10 minutes, and 309
vision readings, about $5 at the API's price (the readings each map's
`caches.json` lists).

## The maps, newest first

- **SIM-3295** (2014, Uxbridge, 1:24,000): A and B pass (r 1.00, RMSE 10 and 6 ft).
- **OF-75-562** (1975, Newport and Prudence, 1:24,000): two fails. A's surface runs down
  the side of the drawing at its end; C is a piece of a map with no section
  on it.
- **Bulletin 1158-C** (1964, Wickford, 1:24,000): B is a review (r 0.96). A fails (r
  0.80, RMSE 31 ft): it runs out under Narragansett Bay, where it draws the
  floor and 3DEP gives the water.
- **Bulletin 1158-D** (1964, Tiverton, 1:24,000): A and B fail (r 0.67 and 0.55). B has the
  ground's shape where its line lies (r 0.91), and heights 60 ft off.
- **Bulletin 1158-E** (1964, Kingston, 1:24,000): A and B fail and C is a review (r 0.40).
  Their surfaces are read as blocks, with steps as high as the land's relief.
- **Bulletin 1158-B** (1963, Crompton, 1:24,000): B is a review (r 0.92, 190 m along); A
  has no line: a line along the map's edge was turned down (r 0.85).

## Seen and not fixed

- **Surfaces read as blocks** from the tops of colored units on small scans (Bulletins
  1158-D and 1158-E), as in Bulletin 840 and I-514-A in Pennsylvania. In low
  country the steps are as high as the relief.
- **Sections that cross the sea** (Bulletin 1158-C A): the part over water could be
  left out of the fit.
