# North Dakota

USGS maps with a plate on the Publications Warehouse, added five at a time,
newest first (`tools/state.py`), the whole state before anything is fixed
(Blake, 2026-12-09), and more states before failures are assessed (Blake,
2026-12-19). Run on 2026-12-20, before South Dakota, with the pipeline as it
was at c96e7ce (v0.3.0) and the decision model on its own Workers AI token.
Every batch is a first run.

North Dakota has 22 maps with sections, 3 from the USGS; all 3 have a
listed plate, are the newest edition of their quadrangle and were not yet
in the pipeline.

**All 3 were run on 2026-12-20 in one batch. 4 records: none pass, 2 are
reviews and 2 have no line.** One map gave no section. Every check ran to
its end. Cost: 8 files, 43 MB, 13 minutes, 332 vision calls.

## The maps

- **C-89** (1981, Cussicks Spring, 1:24,000): A twice (one reading per
  method), r 0.963 and 0.991, RMSE 33 and 16 ft; the second places as a
  pass. Both are reviews on geology: the map's colour along the line is
  Tfu's where the section has Qal and Qgd. The plots match the ground
  closely; the section is all Fort Union with a thin skin of drift.
- **Bulletin 1073** (1959, Smoke Creek–Medicine Lake–Grenora, 1:62,500):
  two sections A, both with no line. The best candidate for one fits at
  r 0.81 but 800 m along, at the end of the search.
- **C-38** (1956, Chalky Buttes, 1:31,680): no section found. The scan is
  very faint (light grey on white), and the section along A–A′ at the foot
  of the sheet was not boxed, even at twice the size.

## Seen and not fixed

- **A faint scan whose section is not boxed** (C-38).
