# Great Smoky Mountains held-out baseline

The fourth run on maps the pipeline was never tuned on: USGS maps of the
Great Smoky Mountains (`areas/smokies.json`; sources frozen in commit
09a23ec before anything was fetched into the pipeline), run once with the
code at that commit on 2026-12-07, before any change for them. Moab, Death
Valley, and New Jersey and New York, the first three held-out sets, have
been tuned on since. Later fixes are scored against this.

## How the set was chosen

Seven areas were surveyed after New Jersey and New York (Shenandoah, Grand
Canyon, Tetons, Black Hills, Great Smokies, Glacier, Mount Rainier). The
Smokies had 24 maps with cross sections, 19 of them USGS, of every age
from an 1895 folio to a 2012 born-digital sheet.

Page sizes were checked before freezing. Left out: GQ-130, 131 and 163
(the only file on the Publications Warehouse is a scan of the envelope,
9 x 12 in); OF-95-264, OF-98-32, OF-99-175, OF-2000-261, OF-2004-1075,
OF-2005-1225 and I-654 (a pamphlet or nothing); PP 274-F (it came into the
pipeline with the Asheville area, so it isn't held out).

That leaves eight sources. Printed sections were counted by eye from the
plates while the run was going:

| Map | Kind | Printed |
|---|---|---|
| PP 349-A Richardson Cove and Jones Cove (1961) | colour scan, 1:24,000 | 6 |
| PP 349-B eastern Great Smoky Mountains (1963) | colour scan, 1:62,500, an irregular area; plate 2 a quadrangle map, plate 3 a structure map | 9 |
| PP 349-C central Great Smoky Mountains (1964) | thirteen plates: six maps, and plate 9 with every section on it, in grey tone, each drawn at about 30° to the page | 20 |
| PP 349-D western Great Smoky Mountains (1965) | six plates: sections on plate 2 with their map, on plate 4 for plate 3's map, and on plate 5 round a 1:2,400 detail map | 12, and 6 on the detail map |
| PP 587 Great Smoky Mountains National Park (1968) | colour scan, 1:125,000; the sections bend ("BEND IN SECTION") | 4 |
| SIM 2997 Great Smoky Mountains region (2012) | 1:100,000, 55 x 31 in | 1 |
| Folio 143 Nantahala (1907) | structure-section sheet, 1:125,000 | 5 |
| Folio 16 Knoxville (1895) | structure-section sheet, 1:125,000; the oldest sheet in any set | 6 |

63 sections at map scale. PP 349-C's roadcut drawings (plates 10 and 11)
and stratigraphic columns (plate 8) aren't counted, nor are PP 349-D's six
on its 1:2,400 detail map.

## Result

| | Sections |
|---|---|
| Printed on the 8 maps | 63 |
| Found as sections | 40, and 5 of the 6 on PP 349-D's detail map |
| Pass | 6 |
| Review | 12 |
| Fail | 15 |
| Needs trace | 16 (5 of them the detail map's) |

49 records in all. Three of the fails and one of the reviews are pieces or
false readings of folio strips, not sections of their own (below).

New Jersey and New York's corrected baseline found 26 of 34 with 1 pass and
7 reviews; Death Valley's, 13 of 28 with no pass and 3 reviews; Moab's, 18
of 33 with 1 pass and 1 review.

## Per map

| Map | Printed | Found | Result |
|---|---|---|---|
| PP 349-A | 6 | 6 | C passes (r 0.990, RMSE 96 ft); A, B, D, F review (r 0.87 to 0.98, RMSE 50 to 161 ft, all within 60 m along); E no line found |
| PP 349-B | 9 | 8 | seven fail at r 0.07 to 0.48, RMSE 1,000 to 2,100 ft; F no line; I not found (read as a second H and dropped) |
| PP 349-C | 20 | 0 | nothing found on any of thirteen plates |
| PP 349-D | 12 | 12 | B and D (plate 2) and W (plate 4) fail at r 0.19 to 0.26; nine have no line or no map face round it. Five of the detail map's six found, none placed |
| PP 587 | 4 | 2 | one drawing read as B and five as A, which leaves two records; both fail (r 0.62 and −0.57) |
| SIM 2997 | 1 | 1 | pass: r 0.968, RMSE 297 ft at −100 m |
| Folio 143 Nantahala | 5 | 5 | S1, S3, S4 pass (r 0.94 to 0.97), S2 and S5 review; S4 is 18 km of a strip about 45 km long; a sixth "strip" is a false reading and fails |
| Folio 16 Knoxville | 6 | 6 | S3 passes (r 0.964 over 68 km); five review; strip C came out as two pieces (S4, S5); B (S1) fails at r −0.01; two more records (S6 review, S9 fail) are fragments |

## What went wrong, by how many sections it cost

Not diagnosed yet beyond what the logs and plates show.

1. **Sections drawn at an angle (20).** PP 349-C puts all its sections on
   one plate, stacked like a fence diagram, each turned about 30° from the
   page's horizontal, with their scales turned with them. The pipeline
   reads plates upright and turned 90° and 270°. None found.
2. **Found but not placed (11 at map scale, 5 on the detail map).** PP
   349-D: sections on one plate, their lines on another plate's map; "no
   map face found around its line" for most. PP 349-A E and PP 349-B F: no
   line.
3. **Placed in the wrong place (10).** PP 349-B's seven, PP 349-D's three:
   r under 0.5, fitting best at the end of the search. PP 349-B's map is an
   irregular area at 1:62,500.
4. **Letters (3).** PP 587: five drawings read as A. PP 349-B: I read as H.
5. **Bends (PP 587's 2 fails).** Its sections say "BEND IN SECTION"; a
   straight line between the end letters isn't the line.
6. **Folio strips in pieces (4 records).** A strip crossed by others is
   read in parts (Knoxville C, Nantahala D), and three records are
   fragments or false readings.

## What held from the earlier sets

- PP 349-A, a 1961 colour scan: all six found, five placed within 60 m
  along their lines at the first run.
- The folios: 11 of 11 strips found on sheets from 1895 and 1907, 4 pass and
  7 review, with units named from legends a vision model read (33 units on
  Knoxville's, 13 on Nantahala's).
- SIM 2997 passed, georeferenced from eight latitude and longitude labels
  where the face found was 1.7% off its size.
- The usage limit wasn't reached and no call went unanswered: 562 vision
  replies, about 10,000 tokens each. One parsed to nothing (the model
  wrote a broken answer, then a corrected one).

## Cost

22.2 minutes for the eight maps, four at a time (PP 349-B took 14, PP 349-D
13). 562 vision calls.

## After the first fix: PP 349-B's map extent (2026-12-07)

Scored on all five sets; nothing outside PP 349-B changed.

| | Baseline | Now |
|---|---|---|
| Found, of 63 printed | 40 | 40 |
| Pass | 6 | 6 |
| Review | 12 | 14 |
| Fail | 15 | 13 |
| Needs trace | 16 | 16 |

What was wrong with PP 349-B (failure 3): NGMDB's bounds for it stop at
35.7739° N and the printed map runs to about 35.82°. The only "face" found
was where the page's content ends, cut to the size those bounds call for:
0.57% off, just inside the 0.6% that counts as a good fit, and 3.5 in short
of the neatline. Every line was 5.7 km out.

The plate's own labels say where the map is, but only its four corners
carry degrees (one misread as 35°52′30″); the nine between them are minutes
only: 45′, 37′30″, 22′30″. Two changes:

- `georef.graticule_fit` falls back to minutes-only labels when the full
  labels give no fit. Each takes its degrees from a full label on the plate
  and is offered as a latitude and as a longitude; the fit keeps the one
  that sits on it. Only from a vision model's or a text layer's words:
  Tesseract drops the seconds. PP 349-B: 19 labels, RMS 3.2 pt, page at
  1.002×.
- `check`: a face that is only the edge of the page's content, with no
  label on its edges confirming it, is checked against the labels whatever
  its size error.

PP 349-B's D and E went from r 0.07 and 0.34 to review (r 0.977 and 0.877);
A, B, C, G rose to r 0.56 to 0.83 and still fail, on their lines now, not
on the map: a straight line between end letters where the section bends or
a letter is misplaced (H is 1.42 times its line's length).

Tried and taken back: minutes-only labels wherever there are any (Map 180
and SIM 2997 lost four passes between them to the extra scatter), and
distrusting every content-edge face (Map 180's has its corners set from
labels on three edges and is better than the fit).

Diagnosed, not fixed:

- **PP 587.** One scale is read where two sections stand back to back, and
  every A-A′ pair of letters on the map face is made a section on it: six
  sections on one axis, five called A. Its scales have three ticks (5000′,
  SEA LEVEL, 3000′ below), which the axis reader rejects for their uneven
  steps, so the located drawings get no axis of their own.
- **PP 349-D.** Plate 4's sections belong to plate 3's map at 1:24,000;
  the pipeline has one scale for the whole publication (1:62,500), and
  takes the little index diagram on plate 4 for their map.
- **PP 349-C.** Sections at 30° to the page: nothing reads a plate at that
  angle.
