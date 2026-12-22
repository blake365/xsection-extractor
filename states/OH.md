# Ohio

USGS maps with a plate on the Publications Warehouse, added five at a time,
newest first (`tools/state.py`), the whole state before anything is fixed
(Blake, 2026-12-09). The last of the five northern states Blake asked for on
2026-12-21, run on this machine with the pipeline as it was at 56f123d.
Every batch is a first run.

Ohio has 70 maps with sections and only 4 from the USGS, 2 of them with a
listed plate and not yet in the pipeline. The other 66 are the state
survey's, their licences not checked.

**Both were run on 2026-12-22 in one batch. 6 records: 5 are reviews and 1
fails.** By placement alone 1 of 6 passes. Cost: 6 files, 46 MB, 11 minutes,
and 182 vision readings, about $3 at the API's price (the readings each map's
`caches.json` lists).

## The maps

- **PP 511** (1966, Portage County, 1:62,500): six sections in colour, 33 to
  40 km long, drawn at 26 times their height, and all six found with the
  right line. B places as a pass (r 0.974, RMSE 25 ft over 331 ft of relief);
  A, D and E are reviews (r 0.938, 0.967 and 0.885, RMSE 34, 19 and 28 ft).
  A, B and C are 39, 43 and 75% named, D, E and F 78 to 99%.
  - **F fails only on its heights, read 1,000 ft low** (r 0.986, RMSE 996
    ft): it is printed to the edge of the scan, which cuts the first digit
    off its left scale's numbers (1400 reads 400). Its right scale reads
    1,400 to 600 ft and was not used.
  - C (RMSE 81 ft) takes the words over the place where F crosses it for a
    hill 300 ft high and 2 km wide. The same words put a spike on B, D and E.
- **PP 1691** (2008, the Chesapeake and Ohio Canal, 1:110,000): Maryland and
  its neighbours, not Ohio, for all its name. No section found. It has one,
  a long strip in colour along the river under the map, whose ends are places
  and not letters.

## Seen and not fixed

- **Two height scales that disagree, and the wrong one used** (PP 511 F):
  left and right differ by 1,000 ft, and the left one's numbers touch the
  edge of the page.
- **The words over a crossing section taken for ground** (PP 511 B, C, D and
  E).
- **A section along a river, named by places** (PP 1691).
