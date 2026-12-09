# Washington

USGS maps with a plate on the Publications Warehouse, added five at a time
(`tools/state.py`). The first two batches went in the order of
`census/WA.csv`, which begins with the Bulletins; from batch 3 the newest
map comes first, and the whole state is run before anything is fixed
(Blake, 2026-12-09). So nothing in the pipeline changes between batches,
and every batch is a first run. Each is written down here with what the
plates show; a failure gets a line saying why, from the log, the check plot
and a look at the plate, not a full diagnosis. "Seen and not fixed" at the
end is the list to work from when the state is done.

Washington has 247 maps with sections: 121 from the USGS and 126 from the
state's survey. 73 of the USGS maps have a listed plate and are the newest
edition of their quadrangle. Older editions are left out for now.

| | Maps | Printed sections | Found | Pass | Review | Fail | No line |
|---|---|---|---|---|---|---|---|
| Batch 1 | 5 | 6 at map scale, 8 others | 12 | 1 | 0 | 4 | 7 |
| Batch 2 | 5 | 17 at map scale | 15 | 1 | 4 | 9 | 1 |

"Printed" is counted by eye on the plates. "At map scale" is a section whose
line is drawn on a map with a graticule; the others are mine drawings on
plans at 1:2,400 or less and one diagram with no line.

## What a batch costs

| | Plates | Download | Check, five at once | Vision calls |
|---|---|---|---|---|
| Batch 1 | 22 | 86 MB, 30 s | 11.9 min (2 to 12 min a map) | 784 |
| Batch 2 | 11 | 72 MB | 36.1 min (4 to 7 min a map, and 36 for C-8's two 54 x 39 in sheets) | 494 |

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

## Batch 2 (2026-12-09)

The last batch in worklist order.

| Map | Plates | Printed | What happened |
|---|---|---|---|
| Bulletin 1142-F (1962), magnesite belt of Stevens County, 1:36,000 | 2 | 5 (A to E) | A black-and-white map of a belt that runs corner to corner across its sheet. D and E are reviews (r 0.93 and 0.91; E's surface has a block of lettering on it). B fits at r 0.97 but 500 m along its line, a fail. A fails (r 0.29). C looked for its line on plate 2, a sheet of columnar sections with no map, and has none. |
| Bulletin 1161-F (1964), Bald Knob quadrangle, 1:62,500 | 1 | 3 (A, B, C) | C is a review (r 0.91, RMSE 285 ft). A and B fail: A's surface stands 1,000 to 2,500 ft over the ground along its whole length, B fits 550 m along. Lettering stands on all three surfaces as steps. |
| Bulletin 1169 (1964), Curlew quadrangle, 1:62,500 | 4 | 2 (A, B) on plate 1 | **B passes** (r 0.994, RMSE 113 ft). A is a review at r 0.995 with RMSE 226 ft, a height offset. The other three plates are a structure map and two mine maps, read and rightly empty. |
| C-8 (1951), eastern Centralia-Chehalis coal district, 1:31,680 | 2 | 3 (A, B, C) | All three found, all fail (r 0.40, 0.89, 0.52). Line drawings on low ground, 250 to 1,500 ft; B and C fit only at the end of the search, so their lines are in the wrong place. One polygon each. The check took 36 minutes on two sheets of 54 x 39 in. |
| Folio 106 (1904), Mount Stuart, 1:125,000 | 2 | about 4 strips | Two strips found, both fail. S1 fits at the end of the search (r 0.91); S2's surface is a straight ramp, not a reading of the drawing. The areal-geology and structure sheets only: the folio's economic and topography sheets were left out, as for the other folios. |

## Seen and not fixed

To work from when the state is done. The batch that showed it is in
brackets.

- **A section should look for its line on its own plate first.** Two plates
  of one publication each lettered from A are crossed (Bulletin 1131, batch
  1), and a section looks for its line on a plate that has no map (Bulletin
  1142-F C, batch 2).
- **A clear framed section not found** (Bulletin 1062, batch 1).
- **Sections that bend** need a line through their bends (Bulletin 1053,
  batch 1).
- **A diagram with no line on the map** should stay unplaced (Bulletin
  1119, batch 1).
- **Lettering on the surface** is read as ground: steps and blocks on
  Bulletin 1161-F A to C and Bulletin 1142-F E (batch 2).
- **Lines in the wrong place on low ground**: C-8 B and C, Folio 106 S1,
  Bulletin 1142-F B and Bulletin 1161-F B all fit 500 to 800 m along
  (batch 2). Not looked into one by one.
- **Folio strips**: two of about four found on Folio 106, one of them a
  ramp (batch 2).
- **Very large sheets are slow**: 36 minutes for C-8 (batch 2).
- Mine and quarry plans come with these publications. Their sections are
  read and not placed, which is right, and they cost vision calls.
