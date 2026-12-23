# New Hampshire

USGS maps with a plate on the Publications Warehouse, added five at a time,
newest first (`tools/state.py`), the whole state before anything is fixed
(Blake, 2026-12-09). The third of the four states of "the north edge" Blake
asked for on 2026-12-22, run on this machine with the pipeline as it was at
4900117. A first run.

New Hampshire has 68 maps with sections, 9 from the USGS; 4 of those have a
listed plate, are the newest edition of their quadrangle and were not yet in
the pipeline. The rest are nearly all the state's, their licences not checked.

**All 4 were run on 2026-12-22 in one batch. 21 records: 2 pass, 4 fail and 15
have no line.** By placement alone 2 of 6 placed pass. Every check ran to its end. Cost: 13 files, 228 MB, 31
minutes, and 963 vision readings, about $15 at the API's price (the readings
each map's `caches.json` lists).

## The maps

- **SIM-3522** (2024, Woodstock, 1:24,000): B passes (r 1.00, RMSE 18 ft), all
  of it named. A is coloured above the ground, to a level top at 5,000 ft with
  a fold over it, and the top of the colour was taken for the ground 3,700 ft
  below, which is the thin line lettered SURFACE.
- **OF-2013-1027** (2013, Pinardville, 1:24,000): A passes (r 1.00, RMSE 33 ft 40 m
  along), all of it named.
- **OF-73-148** (1973, Nashua North, 1:24,000): a blueprint of three sections
  cut into strips and pasted on a sheet. B's line is right, but its surface is
  read off the edge of a pasted strip; A and C have no line.
- **WSP 1695** (1964, southeastern New Hampshire, 1:62,500): 15 records from
  sections on plates 3 to 7, each below a detail map of its own (areas A to E)
  at 1:31,680 and **drawn at twice that map's scale, with a bar scale of its
  own**. For eleven the line was found on the right plate and turned down for being
  half the section's length. C was then laid on the county map, 16 km long. Plate
  3's Q-Q′ was read as A, and laid on the county map too.

## Seen and not fixed

- **Sections drawn at a scale of their own, with a bar scale beside them**
  (WSP 1695): the lines, the letters and the plates' coordinates are all read;
  only the drawing's scale is missing. The same as `NO_LINES.md`'s third item.
- **Rock coloured above the ground** (SIM-3522 A), as in Vermont.
- **The edge of a pasted strip taken for the ground** (OF-73-148 B).
- **Letters misread** (WSP 1695 plate 3: Q as A).
