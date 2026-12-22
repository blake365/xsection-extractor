# Nebraska

USGS maps with a plate on the Publications Warehouse, added five at a time,
newest first (`tools/state.py`), the whole state before anything is fixed
(Blake, 2026-12-09), and more states before failures are assessed (Blake,
2026-12-19). Run on 2026-12-20, before Minnesota, with the pipeline as it was at
c96e7ce (v0.3.0) and the decision model on its own Workers AI token.
Every batch is a first run.

Nebraska has 27 maps with sections, 12 from the USGS; 10 of those have a
listed plate, are the newest edition of their quadrangle and were not yet
in the pipeline. The rest are the state survey's, their licences not
checked.

**All 10 were run on 2026-12-20 in two batches. 36 records: 5 pass, 11
are reviews, 2 fail and 18 have no line.** By placement alone 5 of 18
placed pass. Two maps gave no section, and one check did not run to its
end: I-2725 crashes (below) and is held out of a release until it does.

| Maps of | Maps | Records | Pass | Review | Fail | No line |
|---|---|---|---|---|---|---|
| 2000 on | 2 | 0 | 0 | 0 | 0 | 0 |
| 1950 to 1979 | 6 | 26 | 0 | 10 | 2 | 14 |
| Before 1950 | 2 | 10 | 5 | 1 | 0 | 4 |

**The two 1946 Water-Supply Papers pass** (Scotts Bluff and Box Butte: 5
of the 6 sections placed, r 0.92 to 0.99). The later ones are mostly
reviews on low relief: the ground along their lines rises 80 to 480 ft,
and the check says so on each.

## Batches

| | Maps | Sections found | Pass | Review | Fail | No line |
|---|---|---|---|---|---|---|
| Batch 1 (1962 to 2005) | 5 | 9 | 0 | 3 | 2 | 4 |
| Batch 2 (1946 to 1959) | 5 | 27 | 5 | 8 | 0 | 14 |
| **All** | 10 | 36 | 5 | 11 | 2 | 18 |

| | Files | MB | Minutes | Vision calls |
|---|---|---|---|---|
| Batch 1 | 12 | 50 | 7.5 | 253 |
| Batch 2 | 29 | 62 | 20.5 | 627 |
| **All** | 41 | 112 | 28.0 | 880 |

## Batch 1: 1962 to 2005

- **PP 1706** (2005, Platte River, 1:24,000): no section found. Its
  plates have topographic profiles with no geology under them, and well
  columns; nothing to find.
- **I-2725** (2000, Broken Bow 1° × 2°, 1:250,000): the check crashed
  while reading a vector section: `section._vector_fills` takes the
  largest of the fills in a frame, and there were none
  (`max() iterable argument is empty`, `section.py:587`). It has three
  sections under its map that are not read. *2026-12-22: read since, with no
  line: the PDF page is stored turned. With the turn taken out all three are
  reviews (`NO_LINES.md`; not built).*
- **WSP 1839-L** (1968, Fillmore County): A to D found on plate 2; none
  has a line ("no line found on any plate").
- **WSP 1779-W** (1964, Richardson County): A, B, C reviews on low relief,
  450 to 800 m along; C named 87%.
- **Bulletin 1133-B** (1962, Hallam power plant site): A and B fail, 800 m
  along at the end of the search, no legend read; grey drawings.

## Batch 2: 1946 to 1959

- **WSP 1468** (1959, Clay County): A, B, C reviews on low relief, no
  legend read. A sits about 120 ft under the ground.
- **WSP 1410** (1957, lower Lodgepole Creek): eleven sections, B a review
  (its line by `line_window`, the drawing sloping 300 ft under the
  ground: a review that should fail), the other ten with no line.
  *2026-12-22: B's line is on the wrong map. All their lines and letters are
  read on plate 1; the drawings are at some three times its scale
  (`NO_LINES.md`).*
- **WSP 1358** (1956, Buffalo County): A and D reviews; C a review though
  its top is flat at 1,800 ft, 500 ft under the ground (the frame's base
  taken for it).
- **WSP 943** (1946, Scotts Bluff County): A, B, C pass (r 0.93 to 0.99,
  RMSE 36 to 88 ft); D, E, F no line. The drawings are one grey, and
  named 91 to 94%: to look at whether those names are earned.
- **WSP 969** (1946, Box Butte County): A and C pass (r 0.98, 0.92); D a
  review 500 m along; B no line (a bent line from its marks, r 0.86 at
  750 m along).

## Seen and not fixed

- **A crash on a vector section with no fills** (I-2725, `section.py:587`).
  **Fixed 2026-12-20** (PLAN.md): every fill in the frame was a pattern's
  marks; the section is now read from its pixels. A, B and C are read and
  have no line.
- **Reviews that should fail**: a top flat at the frame's base (WSP 1358
  C, 500 ft under the ground); a drawing 300 ft under it (WSP 1410 B).
  **2026-12-20** (PLAN.md): an error larger than the ground's relief, on
  ground too flat for correlation, fails; WSP 1358 C does. WSP 1410 B
  is a review on its shape (r 0.92) and stays one.
- **Grey one-colour drawings that pass as named** (WSP 943 A to C, 91 to
  94%), as Nevada's OF-59-90 F: to look at.
- **Sections found with no line on county groundwater maps** (WSP 1410,
  ten of eleven; WSP 1839-L, all four).
