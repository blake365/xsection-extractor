# Failed sections

Why each section that fails QA fails. Looked at one by one on 2026-12-22, when 648
of 2,433 records failed, on 284 maps (states up to New York and part of Vermont;
310 passed, 859 were in review, 616 had no line: [NO_LINES.md](NO_LINES.md)). It is
a dated look, not a live count: the next part says where they stand since, and `bsgx status` has the count now. All 648 fail on their
placement; none on its geology alone, which only holds a pass back to a review.

Every section is in `sources/fails.json`, with its cause, what is wrong with each part
of its reading, the true ends of its line where they were seen, and a sentence or two
of why. The table at the end of this file has a row for each map. Diagnoses made before
this look are in
[docs/history/FAILED_SECTIONS_EARLIER.md](docs/history/FAILED_SECTIONS_EARLIER.md).

**Since 2026-12-26** sections that can't be placed are set aside, out of every count (`sources/set_aside_sections.json`), and 200 that this list lacks are sorted in `sources/sorted_since.json`.

**California's are sorted apart** (2026-12-28): 70 fails, one by one, by the same causes: the map 22, the line 22, heights 9, flat ground 6, surface 4, seven others, in `sources/sorted_california.json`, with the counts in [states/CA.md](states/CA.md).

**So are those of the 23 states run after it** (2026-12-29): 98 fails of the mid-Atlantic, the southeast and the south-central states and New Jersey, in `sources/sorted_south.json`.
Looked at after that morning's fixes, with a search of the whole map for where the ground fits each drawing.

| Cause | Sections | Where |
|---|---|---|
| The line is wrong | 22 | Other ink taken for it 7 (PP 224 A, OF-94-419 A, OF-98-520 A, OF-97-143 A, B 2095 D); the same letters of another map or drawing 5; another plate 5 (B 987, PP 311, B 870); bends missed 4; letters misread 1 (WSP 1763 B) |
| Heights | 21 | A folio strip's base misread 13, or aslant 1; read upright off a drawing printed turned 3 (PP 187's plate 21); feet for meters, doubled heights, the next drawing's axis, two printed scales that disagree, one each |
| The map | 17 | **Bulletin 987's detailed plans, laid at 1:24,000, 10**; WSP 1614's index map 4, its face put round the drawings; SIM-3371 A, on a sketch map; PP 101 A, 26 mm north; Folio 122 S2 |
| Surface | 14 | Folio strips 11, on several the strip's lower edge taken for the land; others 3 |
| Drawn roughly 7, not a section 7, ground dug or filled since 4, frame 4, another scale 2 | 24 | Three of PP 555's cross the Santa Rita pit or its dumps; I-2502 A and B are drawn at half the scale taken; PP 215's plate 7 is restorations of Permian time |

32 of the 98 are folio strips. For nine others (I-2502 A, B and C, PP 224 A, OF-94-419 A, OF-98-520 A, B 2095 D, WSP 1763 B, B 1141-B A) the true line is on file, on a map that lies right,
and the ground fits there at r 0.90 to 0.99, against -0.29 to 0.80 on the line they have. 83 are sorted with high confidence, 15 with medium.

**Fixed the same day** (`PLAN.md`): of these and the 105 with no line, on 48 maps, there are 18 passes and 47 reviews more.

## Where they stand on 2026-12-24

Every map was checked again that night on the fixes of 2026-12-22 and 12-23: 2,570 records on 779 maps, 553 pass, 1,037 in review,
408 fail, 572 with no line. Of the 648 sections below, 335 still fail. `now` in `sources/fails.json` says where each one is.

| Cause, as sorted on 2026-12-22 | Sections | Pass | Review | Fail | No line | Dropped or read under another letter |
|---|---|---|---|---|---|---|
| `plate` | 198 | 27 | 66 | 100 | 3 | 2 |
| `line` | 191 | 13 | 46 | 92 | 40 | |
| `surface` | 126 | 13 | 39 | 58 | 5 | 11 |
| `heights` | 45 | 2 | 16 | 25 | 2 | |
| `frame` | 36 | 3 | | 30 | 2 | 1 |
| `scale` | 3 | | | 1 | 2 | |
| `not_a_section`, `generalized` | 23 | 1 | 1 | 8 | | 13 |
| `rough`, `changed`, `flat` | 26 | | 5 | 21 | | |
| **All** | **648** | **59** | **173** | **335** | **54** | **27** |

The other 73 fails: 25 had no line on 2026-12-22 (`NO_LINES.md`), and 48, on 32 maps, are not sorted by cause yet: 18 failed before on
maps added after the look, 17 are sections found since, and 13 were reviews or a pass.

Later that day three of the 408 stopped failing (the line lettered SURFACE, `check._nearer_surface`), and four states were added (`states/PA.md`, `MA.md`,
`CT.md`, `RI.md`): 460 of 2,796 records fail. The four states' 55, by one look at each and not in `sources/fails.json`:

| What makes them fail | Sections | Where |
|---|---|---|
| Sections up to 150 km long at 1:250,000: surfaces read as steps or off the drawing, lines wrong, L's pieces each taken for the whole | 13 | I-514-A, I-514-B |
| A ruled height line taken for the ground; on C-10 B and C the ground drawn lies on 3DEP's to within a few feet | 5 | C-10 B, C, D; C-12 B, D |
| Surface read from what is lettered or drawn above the ground, a border, or the foot of the drawing | 7 | I-1524 A, B, D, E; OF 67-170 E; OF-74-92 A; OF-75-562 A |
| Surface read as blocks, the steps as high as the relief | 5 | Bulletins 840 B, 1158-D A, B, 1158-E A, B |
| Heights off by hundreds of feet or more; Folio 225 S5 and S10 have the ground's shape (r 0.98 and 0.99) | 5 | Folio 225 S5, S10, S12; Folio 223 S1; C-43 B |
| The line is wrong | 5 | Bulletins 855 G, 1161-I A, B; WSP 1661 A; PP 204 A |
| Not a section: an outcrop, pieces of a map | 4 | Bulletin 1994 A; OF-78-220 A, B; OF-75-562 C |
| Drawn over the sea floor, which 3DEP doesn't have | 3 | Bulletin 1158-C A; MF-1923 A, B |
| Two drawings read as one | 1 | C-43 G |
| Not sorted | 7 | Folio 227 S1, S4, S5, S6; Folio 170 S1, S7; Bulletin 1061-F T |

Missed sections, which leave no record, are in [NO_LINES.md](NO_LINES.md#sections-that-were-never-read). Everything after this is as it was on 2026-12-22.

## What makes them fail

| Cause (`cause`) | Sections | Maps | Nothing else wrong |
|---|---|---|---|
| The map is in the wrong place (`plate`) | 198 | 78 | 49 |
| The line is not the section's, or not all of it (`line`) | 191 | 111 | 82 |
| The land surface is read off something else (`surface`) | 126 | 80 | 32 |
| The heights are misread (`heights`) | 45 | 34 | 11 |
| The drawing's extent or letter is misread (`frame`) | 36 | 24 | 7 |
| Drawn at a scale of its own (`scale`) | 3 | 2 | 0 |
| **We misread the plate** | **599** | | **181** |
| Not a section to the land (`not_a_section`, 21; `generalized`, 2) | 23 | 14 | 1 |
| Read right: drawn roughly (`rough`, 13), ground changed since (`changed`, 7), too flat to tell (`flat`, 6) | 26 | 23 | 6 |

The cause is the one thing that does most of the harm. Most sections have more than one
thing wrong (460 of 648; `also` in the file): the map is misplaced under 268 of them, the
line is not right on 425, the surface is misread somewhere on 317, the heights on 94. One
fault brings on another. A misplaced map cuts lines short at its false edge, and a wrong
map, line or surface makes the check lay the section on its line end for end.

**A fail almost never says the drawing is wrong.** 26 of the 648 were read right and miss
the limits for reasons of their own.

**The true place is known for many.** The ends of the printed line were seen for 378, and on
129 the elevation data alone picks one place on the map (`fits_at`), at r 0.97 or better on
125.

## How it was done, and how far to trust it

- No code and no record was changed. For each map an elevation grid was taken from 3DEP
  (the open service the check samples), and for each section every place and direction on
  its map was tried for a line of its length, bent as its line is bent. Where one place
  fits far better than any other (some 40% of the next one's misfit or less), it was called
  strong. That was so on 47 of 76 passing sections of the same maps, where the answer is
  known, and on 44 the strong place is the printed line. Two of the others are off by under
  10 mm or 9°, and one is a pass that is itself in the wrong place (below).
- The same grid was used to try a common shift of all the sections on a plate, and every
  pair of section letters read on a plate as the possible line.
- With that beside the plates, each section was looked at: 620 by six helper agents on
  one written guide, 28 (the PDF pages stored turned) by the session. `by` says which.
- Twenty of the helpers' sections were judged again without seeing their answers: 19 had
  the same cause. On the twentieth (PP 726-A A) theirs, a wrong end 15 mm off, was the
  better one.
- 113 sections have a wrong line on a map in its right place and true ends given. Straight
  between those ends, 74 fit the ground at r above 0.9 and 50 above 0.97, against 11 and 3
  as they were. Nearly all the rest have bends, which this test leaves out, or a
  misread surface.
- Confidence is high on 595 and medium on 53.
- The true ends have not been given to `sources/lines_by_eye.json`.

## The causes, and what is behind them

### The map is in the wrong place (198)

| | Sections | Maps |
|---|---|---|
| Face put on a wrong rectangle: the paper's edge, the sheet's border, the legend, the sections under the map (`wrong_rectangle`) | 69 | 28 |
| Map at another scale than thought, mostly a mine plan or a detail map given the whole district's bounds (`other_scale`) | 50 | 17 |
| The catalog's bounds are not the printed map's (`wrong_bounds`) | 30 | 16 |
| PDF page stored turned (`turned_page`; LESSONS.md) | 18 | 5 |
| Map a few millimeters off: parallels that sag, a datum, a corner (`slightly_off`) | 11 | 5 |
| Map printed turned on its sheet, by 1.5° to 45° (`turned_map`) | 10 | 3 |
| A coordinate misread, or an inset's taken (`labels_misread`) | 10 | 5 |

- **The answer is printed on most of them.** 110 plates are misplaced, counting those where
  it is not the main cause: 74 print latitude and longitude, 19 townships and ranges, and
  14 are plans with a local grid at best. On 58 of the 74 the face came from pixels
  (`content_edges`, `edge_fit`) and no label was asked.
- **The labels already read would have caught it.** Take the plates placed from pixels on
  which OCR read two or more coordinates. No label lies within 3 mm of where the face puts
  it on 40 of 48 misplaced plates, and on 7 of 92 right ones. Where one does agree with a
  wrong face it is by the way the face was made (OF-82-834 was fitted to a misread label) or
  by chance.
- Moving a plate as a whole puts its sections right together: Bulletin 863's map is 72 mm
  too far north (seven of nine then fit at r 0.77 to 0.94), PP 322's 37 mm out (its six then at
  0.94 to 1.00), MF-117's 25 mm, C-8's 51 mm, Folio 112's a whole 5′.
- OF-82-834 is upside down: 41°15′ was read as 41.0. All five sections fit at r 0.999
  mirrored about the map's foot. Bulletin 390's minutes of longitude were read as
  latitudes, 60 km out. Bulletin 1082-J is two degrees out in the catalog itself.
- Turned maps: Bulletin 971's true north points 26° right of the sheet's top, MF-136 is
  printed at 45°. Turned pages: all eight sections of I-2680 fit at r 0.996 to 1.000 at one
  shift, and SIM-2860 C and SIR-2007-5046 B, not run in the test of NO_LINES.md, at 0.999.
- Plans of mines and sites with a bar in feet and no coordinates (Bulletins 969-F, 1010,
  1192; PP 1267; OF-75-625) can't be placed at all. They fail because they were stretched over
  the bounds of the district. They should have no line, and say why.
- PP 495-D's parallels sag 6 mm between the corners of its 1:250,000 map, and our straight
  ones put six of its lines 4 to 9 mm off. Folio 48's sections all fit 10 mm west of their
  printed coordinates, which looks like an older datum; so does Folio 38's 14 mm south.

### The line is wrong (191)

| | Sections | Maps |
|---|---|---|
| Follows other ink: a road, a contact, a township line, another section (`other_ink`) | 50 | 43 |
| Its line is on another plate's map (`other_plate`) | 47 | 22 |
| Runs along the map's own edge from the one letter that was read (`neat_line`) | 23 | 16 |
| One end at a wrong letter or at none (`one_end`) | 22 | 17 |
| Printed with bends, ours straight (`bends_missed`) | 16 | 14 |
| Cut short, or run on past its end (`clipped`) | 11 | 10 |
| Same letters on an inset, another map or a drawing (`other_set`) | 10 | 6 |
| Letters misread (`other_letters`) | 8 | 6 |
| Right line, drawing laid on it end for end (`reversed`) | 4 | 4 |

- **One letter read, and the neat line taken for the line.** 21 of the 23 on the map's
  edge had one letter read, in the margin, and the line was run from it along the nearest
  long straight stroke. The other letter is printed on another side, often set sideways
  (GQ-1775, PP 594-M, I-2670).
- **The other plate is most often the drawing's own.** On 24 of the 47 the line is on a
  detail map printed with the section, while ours is on the general map (PP 216, 401, 416,
  465, Bulletins 1010, 1103, 1107-H, 1132). On others the caption names the plate: PP 152
  prints "Section along line U–U′–U″, Plate 6" under the drawing.
- On at least 10 of the 50 that follow other ink, the printed line is one straight line
  between the same letters (Bulletin 1175 E: r 0.92 as it is, 0.998 straight). Our path is
  then longer than the drawing, by up to 27%.
- On at least six of the 16 where ours is straight the drawing marks the bends: I-2767 B,
  SIM-3065 A, SIM-3361 A, PP 388-A A, PP 415 A, OF-82-1030 A.

### The surface is read off something else (126)

| | Sections | Maps |
|---|---|---|
| The top of rock drawn above the ground (`rock_above_ground`) | 31 | 11 |
| The drawing's base line or the foot of its frame (`base_line`) | 17 | 16 |
| A bed or contact below the surface (`horizon`) | 15 | 13 |
| A folio strip read upside down (`strip_upside_down`) | 14 | 10 |
| Labels, their leaders and brackets (`label`) | 13 | 12 |
| A ruled line above: the frame, a neat line, FLIGHT LEVEL (`line_above`) | 12 | 10 |
| A fold, a stain, the edge of pasted paper (`paper`) | 12 | 8 |
| The drawing above (`drawing_above`) | 8 | 7 |
| Other jumps (`other`) | 4 | 4 |

- **Rock in color above the ground.** Ten bedrock maps, nine of Vermont and one of New Jersey
  (I-2540-A), color the folded rock hundreds to thousands of feet into the air. The ground is a
  thin line through the middle, mostly lettered SURFACE, and we take the top of the color. Of the 34 sections with a line on these maps 30 fail, 28 of
  them for this, so new maps in New England will fail the same way. (The other three are PP
  465's, where the surface climbs faults drawn above the ground.)
- The others are mostly jumps over a small part of the length: 4 to 12% of it at a label, a
  fold or a ruled line is enough to fail a section that lies on the ground elsewhere (MF-579 A,
  OF-73-280 A, OF-79-1612 A, SIM-3354 F).
- WSP 1597's three run along the top of the sky where the paper is folded.

### The heights are misread (45)

| | Sections | Maps |
|---|---|---|
| A folio strip's base is lettered "2500 feet above sea level" and taken for sea level, or sea level put on another mark (`strip_base`) | 17 | 9 |
| The scan is tilted and one axis is used for all of it, or a strip is laid askew (`tilt`) | 12 | 11 |
| Another drawing's axis (`other_axis`) | 6 | 5 |
| Meters for feet or feet for meters (`unit`) | 5 | 5 |
| Ticks misread (`ticks_misread`) | 3 | 3 |
| The printed heights are themselves 1,000 ft wrong (`printed_wrong`: OF-98-105 B, PP 297-D B) | 2 | 2 |

- Most strips with their base misread have the right shape 1,700 to 5,800 ft too low. On Folio
  73 sea level is ruled near the land surface and the foot of the body was taken for it: 2,700
  to 2,900 ft too high.
- A tilt of 2 to 8 points across a drawing makes 90 to 600 ft, and on OF-70-128 the far axis
  stands 2,800 to 3,100 ft off. The second axis had been read on five of the twelve. 27 notes on
  23 maps mention a tilt.

### The drawing is misread (36)

A drawing that is another section's (`wrong_letter`, 11: SIM-3349 A is B–B′ again and
fits there at r 1.00), PP 349-C's plate of sections set 30° aslant and read as level
(`aslant`, 8), a drawing cut short and stretched over the whole line (`cut`, 7), more than
the drawing (`too_wide`, 5), and several as one (`several_as_one`, 5).

### Not sections (23)

17 are folio margins, legends, slices of map between two strips and the Pacific Ocean, read
as strips on ten folios. Three are stopes of the Anchor mine (Bulletin 1010) and one a
sketch of a cliff; two are diagrams along no exact line (PP 218 A, SIM-2869 A).

### Read right (26)

- **Ground changed** (7): open pits at Butte (Folio 38), Ely (PP 96), San Manuel (PP 471), Desert
  Mound (MF-14), Atlantic City (Bulletin 1142-C) and the Empire mine (PP 769, two). Outside
  the pit they fit.
- **Too flat, or one even slope** (6): 30 ft in the heights becomes 260 m along the line, so
  the along-line limit fails a section with an RMSE well inside its own (MF-46 A, MF-47 B).
- **Drawn roughly** (13): over old or no topography (PP 344-C and D, PP 237), 90 to 150 ft too
  high all along (PP 471 B and D), or taller than the drawing's own axis says (SIM-2901 B
  1.34 times, OF-2009-1172 A twice).

## Placed sections that are in the wrong place

The search was also run on 470 placed sections of these 284 maps (76 passes, 394 reviews). 36
fit much better more than 10 mm from where they are. By the pictures 33 of them are real, and 3
are chance (Bulletin 1175 Y, PP 461 E, OF-92-363 A). Eleven of the 33 are in release 0.3.0
(marked *), one of them a pass.

| Map | Sections | What is wrong |
|---|---|---|
| C-23 (19576) | **C, a pass***, A* | map 28 to 33 mm too far south: 44°30′ is printed 100 pt from where the face puts it |
| PP 663-B (4986) | D* | not its map (DATA_QUALITY.md, 8) |
| PP 162 (4160) | I | line on the map's east edge; the true one is 240 mm off, r 0.995 |
| PP 292 (4266) | C*, F* | one end wrong; r 0.995 and 1.00 at 21° and 23° from ours |
| I-589 (9372) | C* | the north end is wrong; r 0.999 with it moved |
| GQ-1775 (22657) | A, C, H | A is on the north neat line; r 0.995 to 0.999 beside it |
| I-1663 (9878) | A, C | 18 and 28 mm |
| I-2608 (13121) | C | 34 mm (68 m), as B: a datum |
| OF-97-697 (18829) | C | 31 mm: the catalog's bounds, as its fails |
| PP 490 (4501) | B, E, F, K | 10 to 14 mm: one coordinate label is an index map's |
| Folio 48 (2454) | C, F, H, J, K, L*, M | 10 to 14 mm, all one way |
| Folio 45 (2451) | S3* | map 16 mm off |
| Folio 196 (2398) | S2* | map 12 mm off |
| PP 382-A (4381) | B | 15 mm, as its fail A |
| OF-69-309 (8426) | A, B | 11 mm |
| PP 349-B (4345), OF-56-38 (7905), I-2660 (67595) | F*, D*, C | 10 to 12 mm |

The passes and reviews on maps with no fail have not been searched.

## What to do, in the order proposed

Steps 1 to 6 and most of 8 were built on 2026-12-23 (PLAN.md has what each changed). The
counts are sections with it as their main cause; most need a second thing put right as well.

1. **Ask the printed coordinates** before keeping a face made from pixels or from the
   catalog's bounds, and place the map by them where they disagree (92 sections by latitude
   and longitude). **Built** (`coords.py`). Not built: townships (33), which need the land grid,
   and no catalog bounds for a plan that prints a far larger scale (27, the mine plans).
2. **A line needs both its letters.** None along the map's own edge from one letter, and the far
   side of the map searched for the second, set sideways too (45: `neat_line`, `one_end`).
   **Built**: a line from one letter, or along the edge, is kept only where the ground takes it.
3. **A section's line only on the map that has it**: its caption's plate, then its own sheet's
   map (47; the same step as 4 in NO_LINES.md). **Built** for the sheet's own map; captions are not read.
4. **The ground is the thin line** where a drawing colors rock above it, and most of all where
   a line is lettered SURFACE (28, and more of New England to come). **Built** for lettered lines
   (`check._lettered_surface`).
5. **The page's turn** taken out (18, and 22 with no line). **Built** (`plate.open_sheet`).
6. **A straight line where the drawing marks no bend**, before a path followed through other
   ink; and its bends where it does (66: `other_ink`, `bends_missed`). **Built**: both are tried and
   the ground picks.
7. **Folio strips**: the height lettered on a strip's base (17), strips upside down (14), margins
   (17).
8. **Jumps in the surface** no ground has: labels, folds, beds, base and frame lines (81). **Built**
   for those that leave the ground and come back within a seventh of the length
   (`check._without_jumps`); not for a surface that starts on the wrong line, or stays on it.
9. **Both height axes**, with the tilt between them (12, and a part in some 19 more).
10. **The ground search itself**, for a section that fails: where one place is strong and has the
    section's letters at its ends, that is the line. It takes about a second a section once the
    map's elevation grid is there.

`tools/known_lines.py` scores the records against the printed lines whose ends were seen: this
file's 378 and NO_LINES.md's.

## `sources/fails.json`

One object a section: `ngmdb_id`, `label`, `section_sheet` (first 16 of the hash of the sheet the
drawing is on), `series`; `cause` and `how` (above); `also` (the other causes that need putting
right); then the parts, each judged by itself: `drawing` (what it is), `frame`, `heights`,
`surface` (`ok`, `misread`, `partly`: under a tenth of it), `line` (`right`, `wrong`,
`one_end_wrong`, `ends_off`, `bends_wrong`, `reversed`), `plate` (`right`, `misplaced`,
`wrong_map`), `ground` (`good`, `low`, `changed`, `none`); `place_by`, what a misplaced map prints to
place it by (`latlon`, `township`, `state_plane`, `mine_grid`, `features`); `line_plate`, the plate our
line is on; `right_plate` and `right_ends_pt`, the printed line's ends in points of the page as
displayed (the letter's end first; bends are in the note); `fits_at`, where the elevation data picks
one place: ends in NAD83, `r`, `heights_off_ft`, and how far and how much turned it is from our
line; `confidence`, `by`, `note`. A null is not known or not needed. The places are left out for
GMS-13, whose license is not verified. The right ends of sections that still failed on 2026-12-26 are
in `sources/line_ends.json`, and `check` tries them as lines.

## Counts by area

As of 2026-12-21, every map rechecked at ab73ef6 (2,245 records on 680 maps: 295 pass, 809 in
review, 568 with no line, 573 fail), before New York and Vermont. A pass is placement and geology
both. Earlier counts are in the history file.

| | Pass | Review | No trace | Fail |
|---|---|---|---|---|
| Tuned areas (38 sections) | 14 | 18 | 1 | 5 |
| Moab held-out (32 found of 33 printed and more on Bulletin 863 and 951) | 15 | 4 | 2 | 13 |
| Death Valley held-out (26 found of 28 printed) | 4 | 19 | 3 | 3 |
| New Jersey and New York held-out (29 found of 34 printed, and 4 mine drawings) | 9 | 19 | 5 | 5 |
| Great Smoky Mountains held-out (40 found of 63 printed; 61 records; docs/baselines/SMOKIES_BASELINE.md) | 3 | 27 | 13 | 18 |
| Ozarks held-out (22 found of 22 printed, and 2 other drawings; docs/baselines/OZARKS_LEADVILLE_BASELINE.md) | 5 | 16 | 0 | 3 |
| Leadville held-out (39 found of 40 printed) | 9 | 28 | 0 | 8 |
| Washington, a state run, 70 maps (201 records; states/WA.md) | 42 | 72 | 32 | 55 |
| Idaho, a state run, 52 maps (231 records; states/ID.md) | 17 | 83 | 66 | 65 |
| Montana, a state run, 56 maps (204 records; states/MT.md) | 17 | 74 | 53 | 60 |
| Oregon, a state run, 47 maps (136 records; states/OR.md) | 24 | 48 | 32 | 32 |
| Wyoming, a state run, 63 maps (286 records; states/WY.md) | 30 | 84 | 116 | 56 |
| Utah, a state run, 95 maps (275 records, Moab's among them; states/UT.md) | 56 | 101 | 49 | 69 |
| Nevada, a state run, 73 maps (351 records; states/NV.md) | 31 | 109 | 99 | 112 |
| Arizona, a state run, 60 maps (245 records; states/AZ.md) | 34 | 75 | 72 | 64 |
| North Dakota, a state run, 2 maps (4 records; states/ND.md) | 0 | 2 | 2 | 0 |
| South Dakota, a state run, 18 maps (62 records; states/SD.md) | 2 | 38 | 9 | 13 |
| Nebraska, a state run, 10 maps (46 records; states/NE.md) | 5 | 13 | 25 | 3 |
| Minnesota, a state run, 4 maps (18 records; states/MN.md) | 0 | 3 | 9 | 6 |

Rows are by area and overlap where an area lies in a state (Moab is in
Utah's row too); a state row counts its maps with a record and their
records, which can be more than the drawings found (a drawing on two
sheets, or read twice).

## The limits

QA recap (`check.py`): the section's land surface is compared with 3DEP along
its trace. A pass needs shape correlation r ≥ 0.97 (0.90 at 1:100k and
smaller), a best along-line offset within 2.5 mm of map (±60 m at 1:24k,
±312 m at 1:125k), and RMSE within 1 mm of map (79 ft at 1:24k, 410 ft at
1:125k) or 5% of the relief. Review takes r ≥ 0.85, or low relief (under
0.25 in of paper: 500 ft at 1:24k, 2,600 ft at 1:125k) with RMSE in limits;
either way the offset must be within 10 mm of map and short of the ±800 m
search's end (unless the fit there is under a tenth better than in place).
Where over half the squared error is one constant offset, the record's
reasons say so and give the RMSE without it ("bias" below, at the best
offset).

## Not failing, not passing

Tuned areas:

| Section | Status | Why |
|---|---|---|
| Asheville (2316) S1 | review | r 0.896, just under 0.90; RMSE 192 ft; low relief (1,860 ft) |
| Asheville (2316) S2 | review | Printed upside down; r 0.878, RMSE 268 ft, low relief (1,778 ft) |
| Asheville (2316) S6 | review | No sea-level rule at either end, so it sits 1,309 ft high (RMSE 1,315 ft, 123 ft without the offset); r 0.886 keeps it in review. Asheville's strips are drawn to different depths (0.035–0.105 in below sea level), so none can be borrowed |
| Mount Mitchell (2325) S2 | review | Printed upside down; r 0.793, RMSE 230 ft, low relief (1,285 ft) |
| Mount Mitchell (2325) S5 | review | r 0.858, RMSE 286 ft, low relief (1,845 ft) |
| GMS-14 A | review | 222 ft of relief: r 0.865 is weak evidence; RMSE 52 ft |
| Fruitland A | review | Vision-read trace; r 0.994, RMSE 107 ft (limit 79), nearly all an offset: 94 ft low, 51 ft without it |
| Bat Cave A | review | r 0.962, RMSE 146 ft, fits best −120 m along the line (limit ±60). Was a fail, 456 ft high: the section is slanted on its sheet |
| C-97-A A | review | 1:100k scan; bent line followed as a track; r 0.960 at +50 m (was +450 m before renders were made repeatable); 291 ft high (RMSE 352 ft against a limit of 328, 198 without the offset) |
| Oteen E | review | Has a line now (a traced line is cut back at its letters, which brought it within the section's length): r 0.991, RMSE 92 ft (limit 79), +20 m |

Moab held-out:

| Section | Status | Why |
|---|---|---|
| M-169 B | review | Drawn at 1:37,500, true scale ("reduced to 1:37,500" printed under it). Right shape (r 0.971) but 206 ft above 3DEP, unexplained: RMSE 208 ft, 32 without the offset. Trace 3.5% longer than the section; fits best −110 m; 450 ft of relief. Laid at its own length along the end of its line (2026-12-08) it fits at −40 m (limit ±60): r 0.977, RMSE 214 ft, 30 without the offset; the height is what holds it |
| M-171 A | review | r 0.974, RMSE 81 ft (limit 79). Two label pockets are still on the surface, and the east third is drawn about 100 ft below 3DEP |
| M-171 B | review | r 0.967, RMSE 154 ft; fits best +180 m (limit ±60); pixel trace 5% shorter than the section |

## Map by map

"×2" after a letter: two records of that letter, from two sheets or two readings.

| Map | Fails | Why |
|---|---|---|
| GQ-438 (905) | 1 | line: one end wrong 1: D |
| MR-72 (1800) | 1 | line: laid end for end 1: D |
| Folio 106 (2306) | 2 | map: face on the wrong rectangle 1: S1 (by lat/lon) · no section: margin or map read as a strip 1: S2 |
| Folio 107 (2307) | 1 | no section: margin or map read as a strip 1: S1 |
| Folio 111 (2311) | 4 | map: map at another scale 2: S1, S2 (by lat/lon) · surface: strip upside down 1: S4 · heights: strip's base or sea level 1: S1 |
| Folio 112 (2312) | 9 | map: catalog's bounds not the map's 6: S3, S4, S5, S6, S7, S8 (by lat/lon) · surface: strip upside down 3: S1, S2, S9 |
| Folio 127 (2328) | 1 | no section: margin or map read as a strip 1: S8 |
| Folio 129 (2330) | 4 | surface: strip upside down 1: S1 · heights: tilted or laid askew 1: S4 · drawing: more than the drawing 2: S5, S6 |
| Folio 143 (2345) | 1 | surface: strip upside down 1: S6 |
| Folio 147 (2349) | 1 | drawn roughly 1: S2 |
| Folio 150 (2352) | 1 | no section: margin or map read as a strip 1: S5 |
| Folio 16 (2362) | 2 | surface: strip upside down 2: S1, S9 |
| Folio 196 (2398) | 3 | heights: strip's base or sea level 3: S1, S3, S4 |
| Folio 217 (2422) | 2 | surface: strip upside down 1: S2 · heights: strip's base or sea level 1: S3 |
| Folio 218 (2423) | 1 | map: face on the wrong rectangle 1: S1 (by lat/lon) |
| Folio 219 (2424) | 6 | surface: strip upside down 2: S12, S17 · heights: tilted or laid askew 1: S10 · heights: strip's base or sea level 1: S8 · no section: margin or map read as a strip 2: S1, S7 |
| Folio 24 (2435) | 1 | ground too flat 1: S3 |
| Folio 38 (2446) | 6 | map: map a few mm off 1: S2 (by lat/lon) · heights: strip's base or sea level 4: S1, S4, S6, S7 · ground changed since 1: S5 |
| Folio 45 (2451) | 2 | surface: strip upside down 1: S1 · surface: surface jumps 1: S2 |
| Folio 48 (2454) | 4 | map: map a few mm off 2: B, E (by lat/lon) · line: line on other ink 1: A · line: one end wrong 1: D |
| Folio 55 (2460) | 3 | no section: margin or map read as a strip 3: S2, S3, S4 |
| Folio 56 (2461) | 3 | heights: strip's base or sea level 1: S8 · no section: margin or map read as a strip 2: S1, S10 |
| Folio 65 (2471) | 2 | surface: strip upside down 1: S3 · heights: strip's base or sea level 1: S1 |
| Folio 73 (2479) | 9 | map: face on the wrong rectangle 2: S5, S8 (by lat/lon) · heights: strip's base or sea level 3: S1, S2, S7 · no section: margin or map read as a strip 4: S3, S4, S6, S9 |
| Folio 85 (2492) | 2 | surface: strip upside down 1: S5 · no section: margin or map read as a strip 1: S6 |
| Folio 86 (2493) | 1 | no section: margin or map read as a strip 1: S3 |
| Folio 91 (2499) | 2 | heights: strip's base or sea level 2: S1, S2 |
| MF-117 (2528) | 5 | map: face on the wrong rectangle 5: A, B, C, D, E (by lat/lon) |
| MF-136 (2549) | 5 | map: map printed turned 5: A, B, C, D, E (by mine grid) |
| MF-14 (2553) | 4 | surface: a ruled line above 1: A · surface: the drawing above 2: B, C · ground changed since 1: E |
| MF-302 (2724) | 1 | line: line on other ink 1: B |
| MF-43 (2857) | 2 | line: line cut or run short 2: A, B |
| MF-46 (2897) | 1 | ground too flat 1: A |
| MF-47 (2908) | 1 | ground too flat 1: B |
| MF-48 (2919) | 2 | heights: tilted or laid askew 2: B, C |
| MF-579 (3688) | 1 | surface: labels 1: A |
| PP 107 (4121) | 7 | map: map at another scale 2: B, C (by lat/lon) · line: line on another plate's map 3: A, B, C · drawing: another section's drawing 1: A · drawing: drawing cut short 1: D |
| PP 145 (4151) | 2 | line: line on other ink 1: C · heights: another drawing's axis 1: A |
| PP 152 (4154) | 16 | line: line on another plate's map 7: A, C, E ×2, H, J, K · line: line on other ink 3: A, B, U · line: one end wrong 1: C · line: bends missed 1: G · surface: the drawing above 1: N · heights: ticks misread 1: B · drawing: several drawings as one 1: G · drawing's own scale 1: W |
| PP 162 (4160) | 1 | line: line on other ink 1: A |
| PP 202 (4195) | 1 | line: line on other ink 1: C |
| PP 216 (4206) | 4 | line: line on another plate's map 4: A, C ×3 |
| PP 218 (4208) | 1 | diagram, no exact line 1: A |
| PP 220 (4211) | 1 | map: catalog's bounds not the map's 1: B (by lat/lon) |
| PP 226 (4217) | 2 | map: face on the wrong rectangle 2: C, F (by township) |
| PP 237 (4225) | 1 | drawn roughly 1: B |
| PP 238 (4226) | 5 | line: line on other ink 2: A, J · line: letters misread 1: C · line: line on the map's edge 1: N · drawing: drawing cut short 1: M |
| PP 281 (4257) | 1 | line: letters misread 1: X |
| PP 292 (4266) | 2 | surface: drawing's base line 1: A · surface: the drawing above 1: B |
| PP 296 (4272) | 3 | line: line on other ink 1: A · line: one end wrong 1: C · surface: folds and stains 1: B |
| PP 297-D (4273) | 1 | heights: printed heights wrong 1: B |
| PP 297-F (4274) | 1 | map: map at another scale 1: A (by lat/lon) |
| PP 322 (4320) | 6 | map: face on the wrong rectangle 6: A, B, C, D, E, F (by lat/lon) |
| PP 328 (4325) | 1 | line: line on another plate's map 1: A |
| PP 344-B (4337) | 1 | drawing: drawing cut short 1: A |
| PP 344-C (4338) | 1 | drawn roughly 1: A |
| PP 344-D (4339) | 2 | line: line cut or run short 1: A · drawn roughly 1: B |
| PP 349-B (4345) | 3 | line: line on other ink 1: A · line: line on the map's edge 1: C · line: bends missed 1: G |
| PP 349-C (4346) | 8 | drawing: drawings set aslant 8: A, F, G, J, K, Q, R, S |
| PP 349-D (4347) | 3 | line: one end wrong 1: B · line: line on another plate's map 1: D · drawn roughly 1: A |
| PP 382-A (4381) | 2 | map: face on the wrong rectangle 1: A (by mine grid) · line: line on other ink 1: A |
| PP 388-A (4386) | 1 | line: bends missed 1: A |
| PP 397 (4394) | 2 | line: line cut or run short 1: A · surface: a bed below 1: B |
| PP 401 (4397) | 1 | line: line on another plate's map 1: A |
| PP 414-F (4405) | 1 | line: line on other ink 1: F |
| PP 415 (4407) | 1 | line: bends missed 1: A |
| PP 416 (4408) | 2 | line: line on another plate's map 2: A, C |
| PP 428 (4423) | 1 | line: another map's or drawing's letters 1: B |
| PP 461 (4467) | 2 | line: line on other ink 1: F · surface: the drawing above 1: I |
| PP 465 (4470) | 16 | line: letters misread 3: A, B, C · line: line on another plate's map 6: A, B ×2, C, D, E · line: one end wrong 3: G, H, J · surface: folds and stains 1: C · surface: top of rock drawn above ground 3: F, M, N |
| PP 471 (4475) | 3 | drawn roughly 2: B, D · ground changed since 1: C |
| PP 486-H (4493) | 1 | line: line on another plate's map 1: H |
| PP 489 (4499) | 5 | map: face on the wrong rectangle 4: A, B, C, D (by lat/lon) · line: line on the map's edge 1: B |
| PP 490 (4501) | 2 | map: coordinates misread 1: J (by lat/lon) · line: letters misread 1: G |
| PP 495-C (4507) | 2 | line: bends missed 1: R · line: another map's or drawing's letters 1: S |
| PP 495-D (4508) | 8 | map: map a few mm off 6: C, E, F, I, L, R (by lat/lon) · surface: drawing's base line 1: J · heights: feet and meters 1: M |
| PP 511 (4529) | 1 | heights: ticks misread 1: F |
| PP 513 (4531) | 3 | line: line on other ink 1: A · line: laid end for end 1: C · surface: labels 1: A |
| PP 526-A (4563) | 1 | line: line on another plate's map 1: A |
| PP 57 (4618) | 3 | surface: folds and stains 3: B, C, D |
| PP 587 (4629) | 1 | drawing: another section's drawing 1: A |
| PP 594-M (4637) | 2 | line: line on the map's edge 2: B, F |
| PP 96 (4668) | 2 | surface: the drawing above 1: A · ground changed since 1: B |
| PP 1024 (4685) | 2 | line: another map's or drawing's letters 1: A · line: line on the map's edge 1: E |
| PP 1267 (4778) | 4 | map: map at another scale 4: A, B, C, D (by mine grid) |
| PP 1460 (4886) | 1 | map: catalog's bounds not the map's 1: A (by lat/lon) |
| PP 1471 (4893) | 1 | line: one end wrong 1: A |
| PP 1495 (4905) | 1 | line: another map's or drawing's letters 1: A |
| PP 663-B (4986) | 5 | map: map at another scale 3: A, B, C (by lat/lon) · drawing: more than the drawing 2: A, B |
| PP 665 (4987) | 2 | line: line on other ink 2: A, F |
| PP 726-A (5018) | 1 | line: one end wrong 1: A |
| PP 748 (5029) | 1 | line: line on the map's edge 1: C |
| PP 769 (5039) | 7 | surface: labels 1: C · surface: the drawing above 1: F · surface: folds and stains 1: J · heights: another drawing's axis 1: K · drawing: another section's drawing 1: G · ground changed since 2: A, B |
| PP 798-B (5052) | 1 | map: catalog's bounds not the map's 1: A (by state plane) |
| PP 806 (5055) | 1 | line: line on the map's edge 1: A |
| PP 956 (5119) | 1 | heights: tilted or laid askew 1: B |
| MF-2171 (5800) | 1 | drawn roughly 1: A |
| OF-56-38 (7905) | 2 | map: face on the wrong rectangle 2: B, C (by lat/lon) |
| OF-59-90 (7964) | 1 | surface: folds and stains 1: I |
| OF-64-108 (8050) | 3 | line: letters misread 1: D · surface: folds and stains 1: A · surface: drawing's base line 1: E |
| OF-69-135 (8365) | 1 | heights: tilted or laid askew 1: A |
| OF-69-309 (8426) | 1 | surface: a bed below 1: C |
| OF-70-128 (8468) | 2 | heights: tilted or laid askew 1: A · drawing: drawing cut short 1: B |
| OF-70-333 (8519) | 3 | map: face on the wrong rectangle 3: A, C, D (by lat/lon) |
| OF-72-51 (8739) | 1 | drawing: another section's drawing 1: A |
| OF-73-280 (8796) | 1 | surface: labels 1: A |
| I-1157 (8998) | 3 | map: map at another scale 1: A (by lat/lon) · line: line on other ink 1: A · surface: a ruled line above 1: B |
| I-589 (9372) | 1 | line: line on another plate's map 1: A |
| I-680 (9455) | 1 | line: line cut or run short 1: A |
| I-830 (9660) | 3 | line: line on the map's edge 1: C · drawing's own scale 2: D, E |
| I-1661 (9876) | 2 | line: line on other ink 2: A, B |
| I-1663 (9878) | 1 | line: line on other ink 1: B |
| I-1882 (9967) | 1 | line: another map's or drawing's letters 1: A |
| I-1891 (9970) | 1 | line: line on other ink 1: A |
| I-1963 (10042) | 1 | line: line on other ink 1: A |
| I-2280 (10213) | 1 | surface: a ruled line above 1: A |
| OF-79-1283 (11101) | 2 | map: catalog's bounds not the map's 2: A, B (by lat/lon) |
| OF-79-1612 (11193) | 1 | surface: a ruled line above 1: A |
| OF-80-489 (11661) | 1 | surface: folds and stains 1: A |
| OF-80-52 (11677) | 1 | surface: a ruled line above 1: A |
| OF-80-53 (11683) | 1 | surface: surface jumps 1: A |
| OF-80-788 (11765) | 1 | surface: labels 1: B |
| OF-80-802 (11768) | 1 | map: face on the wrong rectangle 1: C (by lat/lon) |
| OF-81-1213 (11919) | 1 | line: line on other ink 1: B |
| OF-81-169 (11954) | 1 | surface: a bed below 1: A |
| OF-81-710 (12120) | 1 | map: map a few mm off 1: C (by lat/lon) |
| OF-93-391 (12743) | 1 | line: line on other ink 1: C |
| OF-93-590-A (12778) | 1 | line: line on other ink 1: A |
| I-2540-A (13025) | 4 | surface: top of rock drawn above ground 4: A, B, C, D |
| I-2593 (13063) | 1 | line: line on the map's edge 1: A |
| I-2608 (13121) | 2 | map: map a few mm off 1: B (by lat/lon) · surface: a ruled line above 1: A |
| GQ-1801 (13137) | 1 | heights: feet and meters 1: I |
| OF-99-34 (13175) | 1 | line: line on other ink 1: B |
| PP 444 (13187) | 1 | line: one end wrong 1: C |
| OF-84-494 (13427) | 2 | line: line cut or run short 1: B · line: line on other ink 1: E |
| OF-84-644 (13501) | 1 | surface: a bed below 1: B |
| OF-84-683 (13521) | 2 | line: line cut or run short 1: D · surface: labels 1: A |
| OF-84-686 (13524) | 1 | map: map at another scale 1: E (by lat/lon) |
| OF-82-1030 (13625) | 1 | line: bends missed 1: A |
| OF-82-834 (13837) | 5 | map: coordinates misread 5: A, B, C, D, E (by lat/lon) |
| OF-83-748 (14208) | 1 | ground too flat 1: D |
| OF-77-350 (14409) | 1 | map: coordinates misread 1: A (by lat/lon) |
| OF-77-592 (14485) | 1 | heights: feet and meters 1: A |
| OF-74-98 (15087) | 1 | map: face on the wrong rectangle 1: A (by township) |
| OF-75-625 (15220) | 4 | map: map at another scale 1: N (by mine grid) · line: line on another plate's map 3: A, D, R |
| OF-76-527 (15366) | 2 | line: one end wrong 1: C · drawn roughly 1: B |
| OF-98-105 (16445) | 1 | heights: printed heights wrong 1: B |
| PP 1424-A (16507) | 4 | line: line on other ink 2: A, E · line: bends missed 2: B, F |
| OF-85-216 (16749) | 1 | heights: ticks misread 1: C |
| OF-85-277 (16764) | 1 | line: line on other ink 1: B |
| OF-88-699 (17536) | 2 | surface: drawing's base line 1: B · drawing: drawing cut short 1: C |
| OF-89-142 (17583) | 1 | map: face on the wrong rectangle 1: A (by lat/lon) |
| OF-95-18 (18376) | 1 | map: map printed turned 1: A (by lat/lon) |
| OF-96-26 (18568) | 3 | line: laid end for end 1: B · surface: a bed below 2: A, C |
| OF-97-697 (18829) | 2 | map: catalog's bounds not the map's 1: A (by lat/lon) · drawing: another section's drawing 1: B |
| OF-97-703 (18830) | 1 | surface: a bed below 1: A |
| OF-97-722 (18836) | 1 | line: laid end for end 1: A |
| OF-99-138 (18903) | 1 | heights: tilted or laid askew 1: A |
| OF-91-147 (19212) | 1 | surface: labels 1: A |
| OF-92-363 (19245) | 1 | drawing: another section's drawing 1: B |
| OF-96-32 (19360) | 2 | surface: a bed below 2: A, B |
| OF-99-331 (19453) | 1 | surface: a bed below 1: A |
| C-8 (19561) | 3 | map: catalog's bounds not the map's 3: A, B, C (by lat/lon) |
| C-16 (19569) | 1 | surface: a bed below 1: A |
| C-23 (19576) | 1 | heights: another drawing's axis 1: B |
| C-83 (19645) | 2 | surface: labels 2: A, B |
| C-90 (19652) | 1 | line: line cut or run short 1: B |
| I-2670 (19721) | 10 | map: page stored turned 5: D, E, F, G, H (by lat/lon) · line: line on the map's edge 3: M, N, O · drawing: another section's drawing 2: B, C |
| Bulletin 390 (19925) | 2 | map: coordinates misread 2: B, D (by lat/lon) |
| Bulletin 543 (20117) | 5 | map: face on the wrong rectangle 2: H, I (by lat/lon) · line: line on other ink 1: A · line: one end wrong 1: D · line: line on the map's edge 1: E |
| Bulletin 804 (20461) | 1 | heights: tilted or laid askew 1: M |
| Bulletin 806-D (20464) | 2 | surface: a bed below 1: E · drawing: more than the drawing 1: C |
| Bulletin 814 (20481) | 1 | line: line on other ink 1: D |
| Bulletin 841 (20507) | 1 | map: face on the wrong rectangle 1: C (by township) |
| Bulletin 1007 (20527) | 2 | map: catalog's bounds not the map's 2: A, B (by lat/lon) |
| Bulletin 1010 (20535) | 13 | map: map at another scale 5: A ×2, B, C, D (by mine grid) · line: line on another plate's map 5: A ×4, C · no section: mine workings 3: B, C, D |
| Bulletin 1021-I (20562) | 1 | map: catalog's bounds not the map's 1: A (by township) |
| Bulletin 1026 (20574) | 2 | surface: drawing's base line 1: A · heights: tilted or laid askew 1: B |
| Bulletin 1027-F (20579) | 5 | map: catalog's bounds not the map's 5: A, B, C, D, E (by features) |
| Bulletin 1027-P (20586) | 1 | line: line on other ink 1: A |
| Bulletin 1030-F (20610) | 1 | line: line on another plate's map 1: A |
| Bulletin 1042-N (20639) | 1 | line: line on the map's edge 1: C |
| Bulletin 1044 (20645) | 6 | map: map at another scale 6: A, B, C, D, E, F (by township) |
| Bulletin 1046-I (20651) | 1 | map: catalog's bounds not the map's 1: A (by township) |
| Bulletin 1053 (20661) | 2 | map: face on the wrong rectangle 2: B, C (by lat/lon) |
| Bulletin 1055-H (20668) | 4 | map: catalog's bounds not the map's 1: A (by lat/lon) · line: bends missed 2: A, B · line: line on another plate's map 1: A |
| Bulletin 1063-B (20694) | 1 | line: line cut or run short 1: B |
| Bulletin 1063-M (20705) | 1 | line: line on other ink 1: A |
| Bulletin 1072-O (20727) | 1 | map: catalog's bounds not the map's 1: A (by lat/lon) |
| Bulletin 1074-F (20734) | 1 | line: bends missed 1: A |
| Bulletin 1081-E (20742) | 1 | heights: tilted or laid askew 1: C |
| Bulletin 1082-J (20751) | 3 | map: catalog's bounds not the map's 2: A, B (by lat/lon) · map: map at another scale 1: A (by mine grid) |
| Bulletin 1087-J (20767) | 1 | map: map at another scale 1: B (by lat/lon) |
| Bulletin 1103 (20788) | 1 | line: line on another plate's map 1: A |
| Bulletin 1107-H (20793) | 2 | line: line on another plate's map 1: A · surface: drawing's base line 1: A |
| Bulletin 1111-F (20801) | 1 | line: line on other ink 1: B |
| Bulletin 1111-G (20802) | 1 | map: map at another scale 1: A (by lat/lon) |
| Bulletin 1132 (20847) | 3 | line: line on other ink 1: B · line: line on another plate's map 1: C · no section: sketch of a cliff 1: C |
| Bulletin 1133-B (20848) | 2 | map: face on the wrong rectangle 2: A, B (by township) |
| Bulletin 1141-N (20872) | 1 | surface: labels 1: A |
| Bulletin 1141-P (20874) | 1 | line: one end wrong 1: A |
| Bulletin 1142-C (20877) | 1 | ground changed since 1: A |
| Bulletin 1142-F (20880) | 3 | map: face on the wrong rectangle 3: A, B, C (by township) |
| Bulletin 1147-F (20893) | 4 | line: line cut or run short 1: A · surface: a bed below 1: A · surface: labels 1: B · surface: drawing's base line 1: D |
| Bulletin 1149 (20899) | 1 | line: line on other ink 1: A |
| Bulletin 1153 (20901) | 5 | line: line on other ink 1: A · line: one end wrong 3: A, B, F · line: line on another plate's map 1: F |
| Bulletin 1161-F (20915) | 2 | line: line on the map's edge 1: A · line: line on other ink 1: B |
| Bulletin 1175 (20941) | 4 | line: line on other ink 1: E · surface: a ruled line above 1: Z · heights: another drawing's axis 2: A, C |
| Bulletin 1177 (20943) | 1 | map: catalog's bounds not the map's 1: A (by lat/lon) |
| Bulletin 1179 (20945) | 2 | surface: drawing's base line 1: B · surface: labels 1: D |
| Bulletin 1181-B (20947) | 1 | line: one end wrong 1: B |
| Bulletin 1181-G (20949) | 1 | line: line on another plate's map 1: A |
| Bulletin 1181-J (20951) | 1 | heights: tilted or laid askew 1: A |
| Bulletin 1190 (20966) | 1 | map: map at another scale 1: A (by lat/lon) |
| Bulletin 1192 (20967) | 5 | map: map at another scale 2: C ×2 (by mine grid) · line: line on another plate's map 3: A ×2, B |
| Bulletin 854 (21026) | 2 | line: line on the map's edge 1: C · drawing: several drawings as one 1: A |
| Bulletin 863 (21035) | 9 | map: face on the wrong rectangle 9: A, B, C, D, E, F, G, H, I (by township) |
| Bulletin 865 (21038) | 2 | map: face on the wrong rectangle 2: A, B (by township) |
| Bulletin 877 (21055) | 1 | surface: drawing's base line 1: D |
| Bulletin 908 (21089) | 3 | map: face on the wrong rectangle 3: A, B, C (by township) |
| Bulletin 922-T (21119) | 1 | drawing: drawing cut short 1: A |
| Bulletin 944-C (21184) | 1 | drawing: another section's drawing 1: A |
| Bulletin 956 (21216) | 2 | line: one end wrong 1: B · line: bends missed 1: D |
| Bulletin 969-F (21227) | 14 | map: map at another scale 14: B, C, D, E, F, G, H, I, J, K, L, M, N, O (by mine grid) |
| Bulletin 971 (21229) | 8 | map: map printed turned 4: A, C, D, G (by features) · line: one end wrong 2: B, E · line: line on the map's edge 1: F · drawing: another section's drawing 1: A |
| Bulletin 982-B (21246) | 1 | map: face on the wrong rectangle 1: B (by lat/lon) |
| OF-98-581 (22507) | 1 | line: line on other ink 1: A |
| GQ-1775 (22657) | 5 | line: line on the map's edge 5: E, G, K, M, N |
| I-2552 (22689) | 5 | surface: top of rock drawn above ground 5: A, B, C, D, E |
| OF-99-533-B (23160) | 2 | surface: a ruled line above 2: A, B |
| WSP 1358 (24334) | 1 | surface: drawing's base line 1: C |
| WSP 1421 (24376) | 2 | map: catalog's bounds not the map's 1: A (by lat/lon) · surface: drawing's base line 1: C |
| WSP 1490 (24431) | 1 | heights: another drawing's axis 1: A |
| WSP 659 (24622) | 1 | surface: labels 1: A |
| WSP 1576-A (24753) | 3 | map: face on the wrong rectangle 2: A, C (by township) · surface: drawing's base line 1: B |
| WSP 1576-I (24761) | 1 | line: line on another plate's map 1: E |
| WSP 1597 (24786) | 3 | surface: folds and stains 3: A, B, C |
| WSP 1598 (24787) | 2 | line: letters misread 1: A · drawn roughly 1: B |
| WSP 1610-B (24798) | 1 | surface: drawing's base line 1: A |
| WSP 1613-A (24803) | 1 | surface: a ruled line above 1: A |
| WSP 1669-D (24864) | 1 | line: line on other ink 1: D |
| WSP 1669-R (24874) | 2 | surface: drawing's base line 2: A, B |
| WSP 1697 (24902) | 1 | line: one end wrong 1: A |
| WSP 1749 (24926) | 1 | surface: drawing's base line 1: A |
| I-2680 (25971) | 8 | map: page stored turned 8: A, B, C, D, E, F, G, H (by lat/lon) |
| OF-98-275 (26595) | 1 | ground too flat 1: D |
| I-2662 (28426) | 3 | map: face on the wrong rectangle 3: A, B, C (by lat/lon) |
| I-2598 (33542) | 2 | surface: top of rock drawn above ground 2: A, B |
| GQ-1773 (33543) | 5 | surface: top of rock drawn above ground 4: A, B, C, D · drawing: several drawings as one 1: E |
| I-2636 (42276) | 2 | surface: top of rock drawn above ground 2: A, B |
| I-2626 (43379) | 3 | surface: top of rock drawn above ground 3: A, B, C |
| OF-82-85 (45786) | 1 | map: coordinates misread 1: X (by lat/lon) |
| OF-82-112 (45787) | 1 | map: face on the wrong rectangle 1: A (by lat/lon) |
| OF-82-113 (45789) | 4 | map: face on the wrong rectangle 4: A, B, C, D (by lat/lon) |
| OF-68-342 (52173) | 1 | surface: a bed below 1: A |
| I-2719 (52730) | 1 | line: line on other ink 1: A |
| OF-2002-284 (54232) | 1 | line: bends missed 1: A |
| I-2767 (54510) | 1 | line: bends missed 1: B |
| OF-2004-1205 (67469) | 1 | surface: drawing's base line 1: B |
| I-2660 (67595) | 3 | line: line on other ink 1: A · surface: a bed below 1: D · drawing: drawing cut short 1: F |
| SIM-2860 (71619) | 1 | map: page stored turned 1: C (by lat/lon) |
| SIM-2814 (71661) | 3 | map: page stored turned 3: A, B, C (by lat/lon) |
| SIM-2901 (76688) | 1 | drawn roughly 1: B |
| SIM-2895 (76910) | 1 | ground too flat 1: B |
| SIR-2007-5046 (81470) | 1 | map: page stored turned 1: B (by lat/lon) |
| SIM-3035 (86238) | 1 | line: line on other ink 1: B |
| GMS-13 (87152) | 4 | line: line on other ink 2: B, F · line: line cut or run short 1: D · surface: the drawing above 1: C |
| OF-2009-1172 (87512) | 1 | drawn roughly 1: A |
| SIM-3065 (87554) | 1 | line: bends missed 1: A |
| PP 257-A (93501) | 5 | surface: surface jumps 1: B · surface: a ruled line above 2: E, F · drawing: several drawings as one 2: A, C |
| SIM-3111 (94305) | 2 | surface: top of rock drawn above ground 1: D · drawn roughly 1: C |
| SIM-3181 (96385) | 1 | heights: feet and meters 1: D |
| SIM-3184 (96860) | 3 | surface: top of rock drawn above ground 3: H, I, J |
| SIM-3161 (97186) | 1 | heights: feet and meters 1: B |
| OF-52-82 (100280) | 2 | map: face on the wrong rectangle 1: B (by lat/lon) · line: line on other ink 1: A |
| SIM-3349 (104040) | 1 | drawing: another section's drawing 1: A |
| SIM-3354 (104156) | 1 | surface: surface jumps 1: F |
| SIM-3361 (104493) | 1 | line: bends missed 1: A |
| SIM-3440 (110059) | 3 | surface: top of rock drawn above ground 3: A, B, C |
| SIM-3469 (111289) | 5 | line: another map's or drawing's letters 5: U, W, X, Y, Z |
| SIM-2869 (112084) | 1 | diagram, no exact line 1: A |
| OF-2022-1016 (112843) | 3 | map: face on the wrong rectangle 3: A, B, C (by lat/lon) |
| SIM-3528 (118270) | 4 | map: map at another scale 4: A, B, C, D (by lat/lon) |
| SIM-3535 (118580) | 1 | surface: top of rock drawn above ground 1: B |
