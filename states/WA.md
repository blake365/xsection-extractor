# Washington

USGS maps with a plate on the Publications Warehouse, added in the order of
`census/WA.csv` (`tools/state.py`), five at a time. Not a held-out set: the
code is worked on as maps come. Each batch is run once and written down
here with what the plates show; a failure gets a line saying why, from the
log, the check plot and a look at the plate, not a full diagnosis.

Washington has 247 maps with sections: 121 from the USGS and 126 from the
state's survey. 73 of the USGS maps have a listed plate and are the newest
edition of their quadrangle. Older editions are left out for now.

| | Maps | Printed sections | Found | Pass | Review | Fail | No line |
|---|---|---|---|---|---|---|---|
| Batch 1 | 5 | 6 at map scale, 8 others | 12 | 1 | 0 | 4 | 7 |

"Printed" is counted by eye on the plates. "At map scale" is a section whose
line is drawn on a map with a graticule; the others are mine drawings on
plans at 1:2,400 or less and one diagram with no line.

## What a batch costs

| | Plates | Download | Check, five at once | Vision calls |
|---|---|---|---|---|
| Batch 1 | 22 | 86 MB, 30 s | 11.9 min (2 to 12 min a map) | 784 |

Vision calls are replies added to `~/bsg-cross/cache/vision/`, about 36 a
plate. A rerun asks nothing again. The subscription's usage limit was not
reached.

## Batch 1 (2026-12-09)

| Map | Plates | Printed | What happened |
|---|---|---|---|
| Bulletin 1027-C (1955), dolomite near Marble, 1:2,400 | 2 | 5 quarry sections, A to E | All five read; none placed. The map is a quarry plan with no graticule, so there is no map face. Right as it stands: a person could draw the lines, and they are 250 m long. |
| Bulletin 1053 (1958), Centralia-Chehalis coal district, 1:48,000 | 7 | 3 (A, B, C), each 40 km with bends | A and B found and fail (r 0.35 and 0.66): the sections bend ("bend in section") and were laid on straight lines between their letters, 22% and 6% short of the drawings; the bodies are cut up at the faults. C not found. |
| Bulletin 1062 (1958), Toledo-Castle Rock coal district, 1:62,500 | 6 | 1 (A) under the map | Not found, at either size the plate was looked at. A plain framed section with both letters and a scale each end. The first thing to look into. |
| Bulletin 1119 (1963), Portland, 1:62,500 | 1 | 1 diagram, no line | A "diagrammatic section" of the stratigraphy, drawn "generally east-west", with no line on the map. It was read as A and given a line from labels; it fails (r 0.45), as it should. It should not have been given a line at all. |
| Bulletin 1131 (1963), Turtle Lake quadrangle, 1:62,500 | 6 | 2 (A, B) on plate 1; 2 mine sections (A, B) on plate 4 | **B passes** (r 0.981, RMSE 72 ft at −120 m). The two plates' sections share their letters and were crossed: plate 4's mine section A was laid on plate 1's line A (flat at 2,200 ft under ground at 2,400 to 3,600; VE 26) and plate 1's A looked for its line on the mine plan and found no map face. Plate 1's A is lost to that. |

Seen in this batch and not fixed:

- **A section should look for its line on its own plate first** (Bulletin
  1131). Two plates of one publication each lettered from A is common in
  Bulletins and Professional Papers.
- **A clear framed section not found** (Bulletin 1062).
- **Sections that bend** (Bulletin 1053) need a line through their bends.
- **A diagram with no line on the map** (Bulletin 1119) should stay
  unplaced.
- Mine and quarry plans come with these publications. Their sections are
  read and not placed, which is right, and they cost vision calls.
