# Sections with no line

Why each section with no line on the ground has none. First written 2026-12-22,
when 616 records on 199 maps had status `needs_trace` (states up to New York and
Vermont's first map). It is a dated look, not a live count: the next part says
where they stand since, and `bsgx status` has the count now. `FAILED_SECTIONS.md` is the same for sections whose line does not fit
the ground.

Every section is in `sources/no_lines.json`, with its class, the plate and ends
of its line where they were seen, and a sentence of why. The table at the end
of this file has a row for each map.

**Since 2026-12-26** sections that can't be placed are set aside, out of every count (`sources/set_aside_sections.json`), and 200 that this list lacks are sorted in `sources/sorted_since.json`.

**California's are sorted apart** (2026-12-28): 117 sections, one by one, by the same classes, but that a drawing read under a wrong letter counts as `line_missed`: the line missed 55, another scale 25, the map not placed 14, split between sheets 12, eleven others. 19 run between two different letters, in `sources/sorted_california.json`, with the counts in [states/CA.md](states/CA.md).

**So are those of the 23 states run after it** (2026-12-29): 105 sections of the mid-Atlantic, the southeast and the south-central states and New Jersey, in `sources/sorted_south.json`. Four drawings are in it twice.

| What stops it | Sections | |
|---|---|---|
| The line is there on a placed map and was not found (`line_missed`) | 28 | **Its letters weren't read** 15 (PP 230's sheet 6, Bulletins 808 and 828, PP 139, OF-98-520); it bends 8 (PP 555 C, F and L); too faint 2; other 3 |
| The line was seen, on a plate that isn't placed (`plate_unplaced`) | 26 | PP 187's plate 21 6, PP 519 4, PP 555's second plate 4, PP 312 4, PP 215 3, OF-95-577 3, Bulletin 870 2. 17 of the 26 are on plates that print latitudes and longitudes, or a corner's |
| Only on a small index map (`index_only`) | 20 | Six ground-water papers (WSP 1582, 1606, 1614, 1619-J, 1646, 1764) and Bulletins 990 and 1068: well to well, mostly bent. On WSP 1582, 1606, 1614, 1619-J, 1646 and 1764 a larger map of the report shows the same wells or ground |
| Drawn at another scale than its map (`other_scale`) | 19 | 2 to 8 times it 13, half to two thirds of it 6: WSP 1763 4, WSP 1417 3, and eight others |
| Not a section 7, split between two sheets 3, no line printed 1, a second reading 1 | 12 | PP 519, PP 312, PP 215; OF-95-577 C and D, PP 246 B |

The right line had been found for 53 of the 105 and could not be used. 28 of the lines bend. 91 are sorted with high confidence, 14 with medium.

## Where they stand on 2026-12-24

Every map was checked again that night on the fixes of 2026-12-22 and 12-23. 572 of 2,570 records have no line. Of the 616 sections
below 460 still have none; `now` in `sources/no_lines.json` says where each one is.

| What stopped it on 2026-12-22 | Sections | Pass | Review | Fail | No line |
|---|---|---|---|---|---|
| `plate_unplaced` | 230 | 22 | 54 | 13 | 141 |
| `other_scale` | 105 | 9 | 15 | 4 | 77 |
| `not_a_section` | 93 | | | 1 | 92 |
| `line_missed` | 77 | 4 | 7 | 1 | 65 |
| `frame` | 38 | | 1 | 2 | 35 |
| `turned_page` | 22 | 13 | 6 | 3 | |
| `none_printed`, `index_only`, `sheets` | 51 | | | 1 | 50 |
| **All** | **616** | **48** | **83** | **25** | **460** |

The other 112: 54 were fails on 2026-12-22, whose line the pipeline no longer takes without the ground's word (`FAILED_SECTIONS.md`), and 58, on
18 maps, are not sorted yet.

**The four states added that day** (`states/PA.md`, `MA.md`, `CT.md`, `RI.md`) bring it to 633 of 2,796 records. Their 61, by one look at each map and
not in `sources/no_lines.json`:

| What stops them | Sections | Where |
|---|---|---|
| Small sections, 29 on one plate, their lines on maps at 1:250,000 | 25 | I-514-B |
| Line not found, or not the one tried | 15 | WSP 1669-Y A to D; WSP 1578 B, D; PP 379 A, B; Bulletins 1138 B, 1158-B A, 1163-B C; SIM-2784 C; OF-78-484 A; OF-75-172 A (it bends); I-514-A L (cut over four plates) |
| Drawn over the sea floor, which 3DEP doesn't have | 8 | MF-1923 |
| No line printed: "across the southern part of map area" | 6 | MF-451-B, MF-509-A, MF-524-A, MF-542-A, MF-560-A, I-784-A |
| Line's plate, at 1:62,500, put at 1:190,080 by the coordinates read on it | 5 | PP 204 B to F |
| Drill logs, not a section; the file holds no map | 2 | Bulletin 1061-F A; OF-75-530 A |

The six with no line printed run west to east (I-784-A letters its ends W and E) and look as wide as the map, so only the latitude is unknown: the ground
might find it. Not tried.

## Sections that were never read

A map that gives no section leaves no record, so these are in no count above. 21 of the 76 maps of those four states gave none, and 13 of the 21 have
some that could be placed, about 45 drawings (of the other eight, MF-541-B, MF-510-A and MF-512-A print sections with no line, and PP 757 the sea
floor); Bulletin 1994 gave a record of something else and its four sections were missed too. None of this is fixed.

**33 maps of the states before them have sections that were missed as well** (every plate of the 79 that gave no record looked at, 2026-12-24; how many
sections has not been counted): I-332, I-1819, I-2601; Folios 62, 83; PP 62, 78, 80, 376, 633, 655-D, 971, 1691; MF-2161; OF-75-152, OF-80-1174, OF-81-247, OF-88-646, OF-97-527,
OF-97-783, OF-98-530, OF-2001-226; C-38; Bulletins 356, 732, 786-B, 798, 879, 988-G, 1021-E, 1021-L, 1142-E; WSP 1377. Most are the same kinds as below. Three are not
settled: PP 177 and PP 508, whole reports in one file, and SIM-3053, whose sections may be stratigraphic diagrams (SIM-2835's are; set aside 2026-12-31).

The other maps with no record have nothing to find, and with 26 whose records are all of that kind are set aside: `sources/set_aside.json` lists the 76, each with why.
A recheck of every map leaves them out.

| How they are printed | Sections | Maps | Why they are missed |
|---|---|---|---|
| Sideways, beside the map | 23 | OF-97-33, OF 96-547, OF 96-700, OF-82-493, OF-78-392, Bulletin 1994, Bulletin 704 plate 2 | **Found since 2026-12-31** but for Bulletin 704's, with 69 more on 30 other maps. Each plate was read turned both ways, but by OCR alone, which finds no scale on lettering by hand or a dark scan. The vision model had boxed them on the plate as printed, and `vtrace.section_frames` dropped every box taller than wide. Now such a plate's turned copies are shown to it too. |
| Folio strips laid over the map | 13 | Folios 92, 93, 94, 110, 162 | **Found since 2026-12-25**, with 51 more; below |
| Colored, a quarter to a third of an inch high, under the map | 11 | Bulletins 839, 891 | Not boxed, even at twice the size. Not looked into. |
| Lettered A-B under the map | 1 | Bulletin 704 plate 1 | Read as a pair, but no section made of it. Not looked into. |

**The folio strips are found** since 2026-12-25. Both causes below were so, and there were more sheets than these: the finder was run over all 77 structure sheets of the 60 folios,
and seven more had strips printed on them and nothing in the records (the second sheets of Folios 141, 142, 170, 223, 224 and 225, and Folio 83). What it was:

- *The strips were looked for over the whole folio's bounds* (12 sheets of 10 folios with several quadrangles): over the sheet's margin and legend. Now on the sheet's own quadrangle
  (`folio.own_quadrangle`).
- *The paper's color was taken from the map* (Folios 82, 92, 94, 110, and 223's first sheet), pale, with one strip or two. Two papers are tried now, and the ground picks between the readings.
- *Wide strips were taken for none* (Folios 141, 142, 173, 225): the paper at a strip's ends stands as high as its drawing, over the inch allowed.
- Nothing is read off the map's margin or legend any more, and a strip read twice, from its two edges, is kept once.

Still missed: Folio 149's four strips, which have hardly any paper over their drawing; one of Folio 65's; two short ones on Folio 142, one on Folio 227 and three on Folio 219. Folio 62's drawings
are generalized sections beside the map, and Folio 112's second sheet and Folio 65's third have lettered sections on a sheet of their own, for special maps: not strips.

Everything after this is as it was on 2026-12-22.

## What stops them

| What stops it (`stops`) | Sections | Right line already found |
|---|---|---|
| Line's plate not placed; it prints latitude and longitude or a grid (`plate_unplaced`) | 102 (40 plates) | 81 |
| Line's plate not placed; townships or a section corner only (`plate_unplaced`) | 50 (22 plates) | 42 |
| Drawn at another scale than the map its line is on (`other_scale`) | 92 | 62 |
| Plate placed, line not found (`line_missed`) | 77 | 6 |
| Drawing read wrong: cut, several as one, another's letter (`frame`) | 38 | 8 |
| PDF page stored turned (`turned_page`) | 22 | 14 |
| **Could have a line** | **381** | **213** |
| Plan of a mine, damsite or property with no coordinates to use (`plate_unplaced`, `other_scale`) | 91 | 65 |
| Line only on an index map (`index_only`, 18), over several sheets or off the map (`sheets`, 12), none seen (`none_printed`, 21) | 51 | 14 |
| Not a section to the land (`not_a_section`) | 93 | 11 |

"Could have a line" says that the line is printed on a map that can be put on the
ground, not that the section would pass: at least 54 of the 381 are on
ground too low for 3DEP to say much (not judged for the 77 of 2026-12-15).

**The record's own reason is mostly wrong.** "No line found on any plate of the
map" is what 213 records say. For 131 of them the right line, or both its
letters, had been found, on a plate that was then not placed
(`unplaced_lines` in the record).

## How it was done, and how far to trust it

- On the plates, by eye, from the cached readings; no code and no record was
  changed. 250 were sorted by the session, 289 by six helper agents on one
  written guide, and 77 come from the look of 2026-12-15 (PLAN.md), put into the
  same classes. `by` in the file says which.
- Twelve of the helpers' answers, two of each, were sorted again without seeing
  theirs: ten had the same class. The other two turned on whether a drawing that
  was read cut short counts as `frame` or `line_missed`; it is `frame`
  throughout now.
- Both ends of 24 of the helpers' lines were looked at: 22 were where they said.
- "Right line already found" was compared with the lines and letters in the
  records: 16 of 273 differed, most with the right ends and another path
  between them. Five of the 16 were then changed to found.
- Confidence is high on 513, medium on 92 and low on 11. Ten of the 21 with
  none seen are OF-98-581's, whose map is a poor scan.
- The line's ends (470 sections) have not been given to `sources/lines_by_eye.json`,
  which `tools/line_finders.py` scores finders on. 338 were read by eye; 132 are the
  record's own (`ends_from`). Those of sections still without a line are in
  `sources/line_ends.json` since 2026-12-26, and `check` tries them as lines.

## The classes, and what is behind them

### Plates not placed (230)

- **The label fit refuses good labels.** OF-90-201 has all four corners read and
  is refused with one label 9.8 pt off, where 8 is allowed
  (`georef._graticule_fit`). PP 308's are up to 18 pt off, on an old scan. Placed by
  its corner labels by hand, four of its five lines fit the ground: C r 0.994, D
  0.967, F 0.964, E 0.920; A is two drawings read as one. OF-90-201 B fits at r
  0.939; A and C do not, not looked into.
- **The fit goes to the wrong map on the sheet.** SIM-3184 (Vermont) prints labels
  each 15 minutes round its map and is fitted to the 1:500,000 or 1:700,000 index map
  beside it. Its sections are drawn on above the ground, so with the right place
  they would still not fit until the land is read (biases of 7,000 to 10,500 ft).
- **Placed at the wrong scale**: PP 478's plates 4 and 5 hold irregular maps at
  1:24,000 and were fitted at 1:62,500 and 1:250,000, so lines that were right (eight
  of the ten sections on them) came out 2.5 to 10 times too long.
- **Labels printed and not read**: PP 748's plates 2 and 4 (14 sections) in very pale
  gray, taken for 1:96,000 and really 1:12,000; OF-84-693 and Bulletin 1107-H in
  pale ink; WSP 1619-GG's at a slant, its map turned some 35°.
- **A right scale refused**: Bulletin 1111-G A's plate 3 was fitted at 1:48,000 and
  the section turned down as 3.33 times exaggerated; the drawing prints
  "vertical exaggeration × 3.3".
- **Too large to draw**: PP 308's plate 1 and SIM-3184's sheets are over the
  renderer's limit, so no face is looked for in their pixels.
- **One plate, many sections**: PP 748 plate 4 (9) and 2 (5), PP 216 plate 2 (8),
  SIM-3184 sheet 2 (7), PP 478 plates 4 (6) and 5 (4), PP 308 plate 1 (4), PP 397
  plate 4 (4), Bulletin 1147-D plate 1 (4).
- **Placed only by townships or a corner** (50): PP 216's detail maps, WSP 1610-B and
  C's damsites (section and township in the title), PP 407, WSP 1589, OF-84-792
  plate 6 (4 sections).
- **No coordinates to use** (`place_by` `features`, `mine_grid`, `none`): detail
  plans with contours, named canyons or a mine's own grid. Some are outlined on
  another plate that has coordinates: Bulletin 1103's plate 4 on its plate 3.

### Drawn at another scale (105)

- The letters are on the map and the line is as long as the section says once
  the scale is right: PP 486-H five times its 1:125,000 map, WSP 1576-I about five
  (ten sections, eight of them on under 100 ft of relief), PP 495-C three to five,
  WSP 1410 about three (14), Bulletin 1164 1.3, WSP 1613-A two.
- Bulletin 1164's plate 2 is also lettered in pairs, A–B, C–D and E–F, not A–A′. Others:
  PP 349-C H, drawn on a slant at about 1:48,000 for maps at 1:24,000; PP 769 A and Bulletin
  1103 A twice their map's scale; WSP 1298 A some 90 times, its line a bar 19 pt long.
- 40 are also bent, most from well to well, with the bends not always marked.
- **The catalog's scale is wrong**: OF-2013-1267-B is 1:350,000, not 1:35,000;
  OF-93-715 1:48,000, not 1:62,500; OF-84-684, 685 and 686 1:20,000, not 1:24,000.

### Line not found on a placed plate (77)

- Mostly hairlines whose letters are small, set along the line and inside the
  map over color: PP 490 C, D, H and I, PP 238 E, F, G and P, Bulletins 390, 854,
  1007 and 1175, PP 162 G.
- 24 are bent, and only straight lines were tried, or one bend of several was
  read: OF-91-433 A (four bends, all marked), Bulletin 1053 A, WSP 969 B, GQ-438 C,
  PP 651 A.
- Letters outside the map's edge: Bulletin 814 A. Letters set sideways over color:
  Bulletin 1151 A.
- Lines checked on the ground by hand: PP 297-F C fits at r 0.927 (RMSE 142 ft).
  Bulletin 971 H is 1,870 pt for a drawing of 1,866, edge to edge of its map, and
  fits at 0.26: all eight sections placed on that plate fail, so its placement is
  in doubt.

### Drawing read wrong (38)

The width of a drawing decides which lines are tried, so a drawing cut short
loses a line whose letters were read. OF 82-552 D was read as 273 pt wide and
is 673; OF-93-715 A as 456 for 1,105; OF-84-494 C as 706 for 1,582. PP 788's and PP
748's are 4 to 30% short, I-2670 I as 462 for 1,058 and L as 435 for 1,666. PP 1049-A B's scan
ends partway down the sheet, so most of its drawing is lost. PP 281's placed I and X
may be on the wrong lines, for the Roman numerals below.

Records that are another drawing than their letter says:

| Record | Is |
|---|---|
| PP 281 A, E | X–X′ and VII–VII′: its sections are numbered in Roman numerals, read as I, V or X |
| PP 397 A, C (plate 2) | C′–C″ and D–D′ |
| PP 624 A; GQ-1801 B | C–C′ in both; the line GQ-1801's was refused (r 0.99, letters C and C′) is right |
| OF-92-363 C, B | B–B′; and a second A–A′ that took B–B′'s line and fails |
| OF-84-693 A | B–B′ |
| Bulletin 951 E; OF 82-113 E; Bulletin 1107-H E | A′–A″ |
| PP 526-A E | A–A′, read a second time |
| OF-84-792 A, E | the two halves of A–A′, broken at its bend |
| PP 57 A; OF-90-312 E (twice); I-2670 A; I-2725 C | a part of B–B; of C–C′ and A–A′; of J–J′; of A–A′ |
| OF-75-625 A (plate 6) | A′–D, the plate's D again |

Drawings with no record of their own: A–A of PP 57, A–A′ of PP 624 and of I-2670, B–B′ of
GQ-1801, C–C′ of I-2725.

**Page sizes**: a sheet of sections "re-laid at real size" by a factor that is not
right has every section the wrong length: WSP 943 plate 5 (0.383; D and E, whose
lines are plain on a placed plate) and OF-86-438 plate 2 (0.267). Both are at the
map's scale as they are.

### PDF pages stored turned (22)

A page can be stored turned (`/Rotate`): its picture comes upright, its words and
strokes do not (LESSONS.md). 19 sheets of 13 maps are. Tried on 2026-12-22 by calling
`page.remove_rotation()` as each file is opened, in a copy, with cached
readings only, so a question not asked before went unanswered:

| Map | As it is | Turn taken out |
|---|---|---|
| I-2773 | A to D no line | **B, C, D pass** (r 0.942, 0.992, 0.982), A fails |
| I-2627 | A to C no line | **A, B pass** (r 1.000), C a review (0.910) |
| I-2688 | A, C, D no line | **all pass** (r 0.978, 0.973, 0.959) |
| I-2725 | A to C no line | reviews (r 0.256, 0.443, 0.983) |
| I-2670 | 5 no line, 10 fail, 1 review | **A to I and K pass** (r 0.977 to 1.000), J, L, M, N, O fail, P no line |
| SIM-2814 | A to C fail | B, C reviews (r 0.907, 0.991), A gone |
| OF-2001-226 | nothing found | A fails (r 0.468) |
| I-2680 | 8 fail | 7 no line, 1 gone |
| PP 257-A | 5 fail | 4 fail, 1 gone |
| SIM-2835, SIM-3053 | nothing found | the same |
| SIR-2007-5046 | A review, B fail, C and D no line | did not finish |
| SIM-2860 | A, B no line, C fails | not run (11 GB) |

Of the 18 with no line on the first five, 11 pass, 4 are reviews and 3 fail. A
control on I-2773 and I-2627, the same but with the turn left in, gave no line
for any of the seven. Why I-2680 loses its lines was not looked into then: `remove_rotation`
drops the page's crop, which moves everything on the sheet. **Built on 2026-12-23** with the crop kept
(`plate.open_sheet`): all eight of I-2680 pass.
Later the same day, by the ground alone (`FAILED_SECTIONS.md`): I-2680's eight fit at r 0.996
to 1.000 with the whole map moved, and SIM-2860 C and SIR-2007-5046 B at r 0.999 with their
lines turned by 90°, so the turn is what is wrong with those ten.

### Not a section to the land (93)

Walls of trenches, pits and cliffs (55: 46 are Bulletin 1087-J's, at 1:240), topographic,
geophysical and canyon-wall profiles (15: the Snake River maps I-1947-A to E, Bulletin
956, PP 152's plate 10 and six others), mine
stopes and levels (8), panoramas (5, SIM-2832's caldera wall), cuts of a 3-D model
(5, SIM-3437), and one each or two of a log correlation, a restored section, a
river's profile and pieces of a map. SIM-3498's five are cuts of a model too,
but their lines are on a small plan with a UTM grid: they are `other_scale`.

### No line to use (51)

- **Index map only** (18): PP 663-B (7; the map has its corners' latitude and
  longitude and a scale of miles, so it could be placed at its own scale), PP 570 (4; a quarter-section grid at a township
  corner, which might place them to some 20 m), WSP 1839-L (4), WSP 1779-U, WSP 2047, Bulletin 1026.
- **Over several sheets or off the map** (12): the drawing marks the join (OF-85-119 B
  at 0.32 of its width, OF-85-120 A and B at 0.19 and 0.16) and the parts add up to its
  width. MF-46 C and MF-48 A run on to the next quadrangle; WSP 1749 D's and
  OF-62-120 A's are on a map in the text that we do not have.
- **None seen** (21): OF-98-581 (10), sections named by a drill hole or a bearing (PP
  458-C, PP 218), diagrammatic ones (WSP 1793, Bulletin 1119), projections through
  mines (PP 287 E, PP 428 W).

### Heights that are not above sea level

Some detail maps assume a datum, so only the shape of their land could be compared
with 3DEP, not its height: Bulletin 1126 plates 2, 3 and 5, Bulletin 1027-F plates 30 and 32, Bulletin 1192 plate 6, Bulletin 1132
plate 3, Bulletin 1131's mine map and Bulletin 1069 plate 4. Others show land that has
gone: PP 367's under Lake Roosevelt, open pits and damsites (`relief` `changed`).

## Lines that cannot be theirs

Seen along the way, among sections that **have** a line. Where a detail map cannot be
placed, its section takes a line on another map of the publication, or its plate's
map face is laid over something else. Counted among the fails since: 47 have their line on
another plate's map (`FAILED_SECTIONS.md`), and 33 passes and reviews that
are in the wrong place, for this or another reason, are listed there.

Looked at by the session:

| Section | Status | Its line is on | It belongs on |
|---|---|---|---|
| PP 663-B D (and A, B, C of plate 4, fails) | review, **in release 0.3.0** | the small location map of plate 4 (some 1:250,000), from a letter of one of its two sets of sections to a letter of the other, measured as if at 1:48,000 from a map face laid over the legend and the drawings | the location map's own short lines; it prints latitude and longitude at its corners and names the quadrangle maps the sections are from (GQ-453, 454, 597) |
| WSP 1410 B | review | plate 4, a water-table map, by a straight line of its length | plate 1, where its letters are |
| PP 216 A (plate 12); A (7), C (5, 11, 14), fails | review | plate 1, the regional map | each its own detail map |
| OF-75-625 A (plate 4); A (3), fails | review | plate 33, a map with S–S′ and T–T′ only | plate 2's figures |
| Bulletin 1010: plates 5 (A, C), 14 (B, C, D), 19, 22 and 23 (A) | fail | plate 15, the Argentena mine | the maps of their own mines. Plate 18's four belong there |

Reported by the helpers, not looked at again; the records do have them on these
plates: PP 152 C and E, PP 349-D D (plate 5's), PP 349-C G, PP 465 A to E (plate 5's),
PP 526-A A, Bulletin 1107-H A (plate 16's), Bulletin 1153 F (plate 4's), Bulletin 1181-G A, Bulletin
1192 A and B, WSP 1576-I E and OF-75-625 D and R, all fails; WSP 1779-U A (0.69) and WSP 2047 A
(0.27), reviews on low ground with no section line to be seen on the plate.

Placements the helpers doubt, the map face found not being the map: OF-80-802 (235 pt
too far west), OF-84-686 (1:20,000 fitted at 1:24,000), WSP 1669-R plate 3, Bulletin 1027-F plate 28,
Bulletin 1192 plates 4, 5 and 7, OF 82-113, PP 489 plate 4, and GMS-13, whose labeled corners are
not read.

## What to do, in the order proposed

Steps 1, 3 and 4 and most of 2 were built on 2026-12-23 (PLAN.md has what each changed).

1. Take the turn out of turned pages (22 sections, and seven of I-2670's fails). **Built.**
2. The label fit: which labels it takes, and how far off it lets them be (102 sections
   on 40 plates; the detail maps with townships after). **Built** for latitude and longitude
   (`coords.py`); townships are not. `MAP_PLACING.md` is the plan for them.
3. A drawing's scale from its letters on the map where the two differ (92). **Built** where three
   or more drawings of a sheet agree, or one comes out unexaggerated (`check._letter_scales`).
4. A section's line only on the map that has its letters, or that its caption or its
   plate names, which also ends the wrong lines above. **Built** for the letters; captions are not read. PP 152's captions say it
   outright ("Section along line D–D′, Plate 2"), as do the titles of mine sections
   and notes such as PP 416's "Lines of sections shown on plates 8 and 9".
5. Widths, letters and page sizes (38, and what they hide among the others).
6. Bent lines without marks (24 of the 77), then the hairlines.
7. Trench walls, profiles and the like marked as no section (93).

## `sources/no_lines.json`

One object a section: `ngmdb_id`, `label`, `section_sheet` (first 16 of the sheet's
hash), `series`; `stops` (above); `drawing` (what it is); `read` (`ok`, `cut`,
`several_as_one`, `wrong_letter`, `second_reading`); `line` (`printed_lettered`,
`printed_unlettered`, `index_map_only`, `3d_view_only`, `other_sheet`, `across_sheets`,
`not_printed`, `not_seen`); `line_sheet` and `line_plate`; `ends_pt`, in points of the
PDF page as it is displayed, and `ends_from`; `bends`; `had_right_line`; `place_by`
(`latlon`, `grid`, `township`, `corner`, `mine_grid`, `features`, `none`); `relief`
along it (`good`, `low`, `changed`, `none`); `confidence`; `by`; `note`. A null is not known.
Where several things stop a section, `stops` is the first of: not a section, none
printed, turned page, another scale, line or plate, drawing, sheets, index. A drawing
read wrong on a placed plate is always `frame`.

## Map by map

"(3+)" after a count: three of them had the right line found already.

| Map | Sections | What stops them |
|---|---|---|
| PP 413 (247) | 1 | plate not placed 1 (1+): A; by features |
| GQ-438 (905) | 1 | line not found 1: C |
| MF-46 (2897) | 1 | over sheets 1: C |
| MF-48 (2919) | 1 | over sheets 1 (1+): A |
| PP 107 (4121) | 2 | drawing read wrong 1: E · no section 1: E |
| PP 152 (4154) | 11 | another scale 3: X, Y, Z; by latlon · line not found 2: D, L · drawing read wrong 4: K, O, S, T · no section 2: F, I |
| PP 162 (4160) | 1 | line not found 1: G |
| PP 216 (4206) | 26 | plate not placed 26 (22+): A ×6, B ×8, C ×2, D ×4, E ×2, F, G ×2, H; by none, township, mine grid, features, latlon |
| PP 218 (4208) | 2 | none seen 2: B, C |
| PP 220 (4211) | 2 | line not found 2: A, D |
| PP 238 (4226) | 6 | line not found 5: E, F, G, L, P · drawing read wrong 1: O |
| PP 256 (4237) | 7 | plate not placed 7: A, B, C, D, E, F, G; by mine grid |
| PP 281 (4257) | 2 | drawing read wrong 2: A, E |
| PP 287 (4261) | 5 | plate not placed 2 (1+): A ×2; by mine grid, features · none seen 1: E · no section 2 (2+): B, C |
| PP 292 (4266) | 2 | line not found 1: C · no section 1: A |
| PP 297-D (4273) | 4 | plate not placed 4 (4+): A ×2, B ×2; by none |
| PP 297-F (4274) | 1 | line not found 1: C |
| PP 308 (4290) | 5 | plate not placed 4 (4+): C, D, E, F; by latlon · drawing read wrong 1 (1+): A |
| PP 310 (4293) | 1 | plate not placed 1 (1+): A; by corner |
| PP 344-D (4339) | 1 | drawing read wrong 1: D |
| PP 349-A (4344) | 1 | drawing read wrong 1 (1+): E |
| PP 349-C (4346) | 1 | another scale 1: H; by latlon |
| PP 349-D (4347) | 8 | plate not placed 4 (4+): A, B, C, E; by features · another scale 3: Q, S, U; by latlon · line not found 1: C |
| PP 367 (4362) | 4 | plate not placed 4 (4+): A ×2, B, C; by latlon |
| PP 388-B (4387) | 3 | plate not placed 3 (2+): A, B, C; by latlon |
| PP 397 (4394) | 6 | plate not placed 4 (4+): A, B, C, D; by latlon · drawing read wrong 2: A, C |
| PP 407 (4400) | 7 | plate not placed 6 (5+): A ×2, B ×2, C, D; by township · no section 1: A |
| PP 414-F (4405) | 2 | line not found 1: E · drawing read wrong 1: C |
| PP 416 (4408) | 5 | plate not placed 4 (1+): A, B ×2, C; by mine grid · line not found 1: F |
| PP 428 (4423) | 2 | line not found 1: B · none seen 1: W |
| PP 454-J (4458) | 2 | plate not placed 2 (2+): A ×2; by mine grid, latlon |
| PP 458-C (4463) | 3 | none seen 3: A, E, F |
| PP 459-B (4465) | 4 | plate not placed 2 (2+): A, B; by mine grid · no section 2: D, E |
| PP 465 (4470) | 1 | line not found 1: E |
| PP 476-A (4481) | 2 | no section 2: A, B |
| PP 478 (4483) | 11 | plate not placed 10 (8+): A ×2, B ×2, C ×2, D ×2, E, F; by latlon · line not found 1: B |
| PP 486-G (4492) | 1 | another scale 1: C; by latlon |
| PP 486-H (4493) | 8 | another scale 8 (7+): A, B, C, D, E, F, G, I; by latlon |
| PP 489 (4499) | 4 | plate not placed 4 (3+): A ×2, B, C; by features, mine grid |
| PP 490 (4501) | 4 | line not found 4: C, D, H, I |
| PP 495-C (4507) | 13 | another scale 12 (9+): B, D, F, G, H, K, L, M ×2, N, O, W; by latlon · drawing read wrong 1: J |
| PP 526-A (4563) | 2 | plate not placed 2 (1+): B, E; by township |
| PP 57 (4618) | 1 | drawing read wrong 1: A |
| PP 570 (4619) | 4 | index map only 4 (4+): A, B, C, E |
| PP 587 (4629) | 3 | line not found 2: C, D · drawing read wrong 1: B |
| PP 96 (4668) | 2 | line not found 2 (1+): C, D |
| PP 1049-A (4701) | 1 | drawing read wrong 1: B |
| PP 1166 (4745) | 1 | plate not placed 1 (1+): A; by township |
| PP 624 (4949) | 1 | drawing read wrong 1: A |
| PP 651 (4971) | 1 | line not found 1: A |
| PP 663-B (4986) | 7 | index map only 7 (7+): E, F, G, I, J, K, L |
| PP 748 (5029) | 14 | plate not placed 14 (12+): A ×2, B ×2, C ×2, D ×2, E ×2, F, G, H, I; by latlon |
| PP 769 (5039) | 1 | another scale 1 (1+): A; by township |
| PP 788 (5047) | 3 | plate not placed 2 (2+): A, B; by latlon · line not found 1: A |
| PP 806 (5055) | 1 | line not found 1: C |
| OF-51-89 (7852) | 3 | another scale 3: B, C, D; by mine grid |
| OF-59-99 (7965) | 1 | no section 1: A |
| OF-62-120 (8017) | 1 | over sheets 1: A |
| OF-70-333 (8519) | 2 | line not found 2: E, F |
| I-1450 (9248) | 1 | line not found 1: B |
| I-589 (9372) | 1 | plate not placed 1: B; by latlon |
| I-680 (9455) | 1 | line not found 1: C |
| I-1725 (9894) | 3 | plate not placed 3 (3+): A, B, C; by grid |
| I-1882 (9967) | 1 | line not found 1: E |
| I-1947-A (10021) | 1 | no section 1: F |
| I-1947-B (10022) | 1 | no section 1: A |
| I-1947-D (10024) | 1 | no section 1: C |
| I-1947-E (10025) | 1 | no section 1: D |
| OF-80-802 (11768) | 2 | plate not placed 1: A; by latlon · line not found 1: B |
| OF-81-869 (12190) | 1 | plate not placed 1 (1+): A; by latlon |
| OF-81-870 (12192) | 1 | plate not placed 1: A; by latlon |
| OF-93-297 (12719) | 1 | line not found 1: C |
| OF-93-715 (12807) | 2 | drawing read wrong 2 (2+): A, B |
| I-2593 (13063) | 1 | line not found 1: B |
| I-2627 (13086) | 3 | turned page 3 (3+): A, B, C |
| GQ-1801 (13137) | 1 | drawing read wrong 1: B |
| PP 444 (13187) | 2 | line not found 2: E, F |
| OF-84-494 (13427) | 1 | drawing read wrong 1 (1+): C |
| OF-84-683 (13521) | 1 | over sheets 1: E |
| OF-84-684 (13522) | 3 | plate not placed 3: F, G, H; by latlon |
| OF-84-685 (13523) | 1 | plate not placed 1: E; by latlon |
| OF-84-686 (13524) | 1 | plate not placed 1: D; by latlon |
| OF-84-693 (13527) | 1 | plate not placed 1: A; by latlon |
| OF-84-792 (13565) | 4 | plate not placed 4 (2+): A, B, C, E; by township |
| OF-75-195 (15115) | 1 | plate not placed 1: A |
| OF-75-625 (15220) | 4 | plate not placed 2 (1+): G, H; by mine grid · another scale 2: A ×2; by township |
| OF-76-703 (15402) | 2 | plate not placed 2 (2+): A, B; by latlon |
| OF-98-494 (16265) | 1 | plate not placed 1: A |
| OF-98-208 (16446) | 1 | none seen 1: A |
| OF-85-119 (16721) | 1 | over sheets 1: B |
| OF-85-120 (16722) | 2 | over sheets 2: A, B |
| OF-86-438 (17045) | 2 | plate not placed 2 (1+): A, E; by latlon |
| OF-87-152 (17147) | 1 | over sheets 1 (1+): A |
| OF-90-201 (17876) | 3 | plate not placed 3 (3+): A, B, C; by latlon |
| OF-90-312 (17906) | 2 | drawing read wrong 2: E ×2 |
| OF-91-433 (18136) | 2 | another scale 1 (1+): B; by latlon · line not found 1: A |
| OF-96-26 (18568) | 1 | drawing read wrong 1 (1+): D |
| OF-96-6 (18576) | 1 | line not found 1: B |
| OF-92-363 (19245) | 1 | drawing read wrong 1: C |
| I-2670 (19721) | 5 | turned page 5 (1+): A, I, J, K, L |
| Bulletin 390 (19925) | 2 | line not found 1: A · drawing read wrong 1: C |
| Bulletin 407 (19930) | 1 | line not found 1: C |
| Bulletin 713 (20318) | 4 | plate not placed 1: G · another scale 3: A, M, O; by latlon |
| Bulletin 803 (20460) | 2 | line not found 2: A, C |
| Bulletin 804 (20461) | 4 | line not found 4: C, G, I, O |
| Bulletin 806-D (20464) | 1 | line not found 1: A |
| Bulletin 814 (20481) | 2 | line not found 2 (1+): A, C |
| Bulletin 1007 (20527) | 1 | line not found 1: C |
| Bulletin 1010 (20535) | 11 | plate not placed 2 (2+): B, E; by mine grid · another scale 7 (7+): B, D, E, F, G, H, I; by mine grid · no section 2 (2+): E, F |
| Bulletin 1026 (20574) | 1 | index map only 1: A |
| Bulletin 1027-F (20579) | 4 | plate not placed 4 (4+): A ×3, B; by features |
| Bulletin 1027-J (20582) | 1 | plate not placed 1: A; by latlon |
| Bulletin 1027-N (20584) | 1 | plate not placed 1 (1+): A; by features |
| Bulletin 1027-P (20586) | 1 | line not found 1 (1+): B |
| Bulletin 1030-I (20613) | 5 | plate not placed 5 (5+): A ×2, B ×2, C; by features |
| Bulletin 1046-I (20651) | 1 | plate not placed 1 (1+): A; by mine grid |
| Bulletin 1053 (20661) | 1 | line not found 1: A |
| Bulletin 1055-H (20668) | 1 | no section 1: E |
| Bulletin 1063-M (20705) | 1 | line not found 1: B |
| Bulletin 1069 (20707) | 6 | plate not placed 6 (6+): A ×3, B ×3; by features, none |
| Bulletin 1073 (20729) | 2 | another scale 1 (1+): A; by latlon · no section 1: A |
| Bulletin 1081-C (20740) | 1 | line not found 1: A |
| Bulletin 1081-E (20742) | 1 | line not found 1: B |
| Bulletin 1087-J (20767) | 47 | drawing read wrong 1: A · no section 46: A to W |
| Bulletin 1103 (20788) | 2 | plate not placed 1 (1+): B; by none · another scale 1 (1+): A; by latlon |
| Bulletin 1107-H (20793) | 7 | plate not placed 6 (5+): A, B ×3, C, E; by latlon, corner · another scale 1 (1+): A; by latlon |
| Bulletin 1111-F (20801) | 1 | line not found 1: C |
| Bulletin 1111-G (20802) | 3 | plate not placed 1 (1+): A; by latlon · another scale 1 (1+): B; by latlon · line not found 1 (1+): A |
| Bulletin 1121-J (20818) | 1 | drawing read wrong 1: B |
| Bulletin 1126 (20841) | 6 | plate not placed 5 (4+): A ×3, B, C; by features, latlon · no section 1 (1+): B |
| Bulletin 1131 (20846) | 2 | another scale 2 (2+): A, B; by corner |
| Bulletin 1132 (20847) | 8 | plate not placed 4 (4+): A ×2, B ×2; by mine grid, corner · over sheets 1: A · no section 3 (3+): A, B, D |
| Bulletin 1141-D (20863) | 1 | line not found 1 (1+): D |
| Bulletin 1141-E (20864) | 1 | plate not placed 1 (1+): A; by township |
| Bulletin 1147-D (20892) | 7 | plate not placed 6 (5+): A, B ×2, C, D, E; by latlon, corner · drawing read wrong 1: A |
| Bulletin 1147-F (20893) | 7 | plate not placed 4 (3+): A, B, C, D; by latlon · line not found 1: C · drawing read wrong 1: A · no section 1 (1+): A |
| Bulletin 1151 (20900) | 1 | line not found 1: A |
| Bulletin 1153 (20901) | 3 | plate not placed 3 (3+): E, G, H; by latlon |
| Bulletin 1164 (20927) | 10 | another scale 6: A, C, D, E, F, G; by latlon · no section 4: A, C, D, E |
| Bulletin 1175 (20941) | 2 | line not found 1: D · no section 1: A |
| Bulletin 1181-B (20947) | 1 | line not found 1: A |
| Bulletin 1181-G (20949) | 1 | another scale 1 (1+): B; by latlon |
| Bulletin 1190 (20966) | 2 | plate not placed 2 (2+): A, B; by none |
| Bulletin 1192 (20967) | 4 | plate not placed 2 (1+): C ×2; by features, latlon · another scale 2: A, B; by features |
| Bulletin 854 (21026) | 1 | line not found 1: D |
| Bulletin 893 (21063) | 2 | plate not placed 2 (2+): A, B; by township |
| Bulletin 951 (21210) | 2 | plate not placed 1 (1+): A; by township · drawing read wrong 1 (1+): E |
| Bulletin 955-C (21212) | 5 | plate not placed 3 (3+): A, B, F; by township · drawing read wrong 1: G · no section 1: E |
| Bulletin 955-F (21215) | 2 | plate not placed 1: D; by none · no section 1 (1+): C |
| Bulletin 956 (21216) | 5 | line not found 2: A, E · no section 3 (1+): A, B, C |
| Bulletin 969-F (21227) | 1 | drawing read wrong 1: A |
| Bulletin 971 (21229) | 1 | line not found 1: H |
| OF-98-581 (22507) | 10 | none seen 10: B, C, D, E, F, G, H, I, J, K |
| GQ-1775 (22657) | 1 | line not found 1: F |
| Bulletin 1119 (23518) | 1 | none seen 1: A |
| WSP 1298 (24302) | 1 | another scale 1: A; by township |
| WSP 1410 (24364) | 14 | another scale 14 (14+): A to R; by township |
| WSP 1490 (24431) | 1 | plate not placed 1 (1+): A; by township |
| WSP 943 (24691) | 3 | line not found 2: D, E · no section 1: F |
| WSP 969 (24697) | 1 | line not found 1: B |
| WSP 1539-X (24744) | 2 | another scale 2 (2+): A, B; by latlon |
| WSP 1576-F (24758) | 2 | plate not placed 2 (2+): A, B; by latlon |
| WSP 1576-I (24761) | 11 | plate not placed 1: A; by latlon · another scale 10 (10+): A, B, C, D, F, G, H, I, J, K; by latlon |
| WSP 1589 (24775) | 4 | plate not placed 4 (3+): A, B, C, D; by township |
| WSP 1595 (24784) | 1 | no section 1: A |
| WSP 1610-B (24798) | 3 | plate not placed 3 (3+): A, B, C; by township |
| WSP 1610-C (24799) | 7 | plate not placed 7 (7+): A ×3, B ×2, C, D; by corner |
| WSP 1613-A (24803) | 1 | another scale 1 (1+): C; by latlon |
| WSP 1619-GG (24824) | 2 | plate not placed 1 (1+): B; by latlon · another scale 1 (1+): F; by latlon |
| WSP 1669-D (24864) | 1 | line not found 1 (1+): C |
| WSP 1669-R (24874) | 1 | plate not placed 1: C; by township |
| WSP 1749 (24926) | 1 | over sheets 1: D |
| WSP 1779-U (24968) | 1 | index map only 1 (1+): B |
| WSP 1793 (24980) | 2 | none seen 2: A, E |
| WSP 1825 (25031) | 3 | another scale 3 (3+): A, B, C; by latlon |
| WSP 1839-L (25053) | 4 | index map only 4: A, B, C, D |
| WSP 2047 (25499) | 1 | index map only 1: B |
| WSP 1997 (25500) | 1 | line not found 1: E |
| OF-98-275 (26595) | 1 | another scale 1: G; by latlon |
| I-2692 (26883) | 2 | another scale 2: A, B; by latlon |
| I-2725 (28120) | 3 | turned page 3 (2+): A, B, C |
| I-2628 (30333) | 1 | plate not placed 1 (1+): A; by latlon |
| OF-2000-351 (34045) | 2 | over sheets 2: B ×2 |
| I-2688 (34288) | 3 | turned page 3 (3+): A, C, D |
| I-2696 (42274) | 3 | plate not placed 3 (3+): A, B, C; by latlon |
| 82-552 (45788) | 1 | drawing read wrong 1 (1+): D |
| 82-113 (45789) | 1 | drawing read wrong 1: E |
| I-2668 (53901) | 1 | plate not placed 1 (1+): A; by latlon |
| I-2773 (53912) | 4 | turned page 4 (4+): A, B, C, D |
| I-2801 (68547) | 1 | line not found 1: A |
| SIM-2860 (71619) | 2 | turned page 2: A, B |
| SIR-2007-5046 (81470) | 2 | turned page 2 (1+): C, D |
| SIM-2832 (85260) | 5 | no section 5: B, C, D, E, F |
| GMS-13 (87152) | 1 | drawing read wrong 1: E |
| SIM-3184 (96860) | 7 | plate not placed 7 (7+): A, B, C, D, E, F, G; by latlon |
| OF-2014-1124 (100395) | 1 | another scale 1 (1+): A; by latlon |
| OF-2013-1267-B (100545) | 4 | another scale 4: A, B, C, D; by latlon |
| SIM-3437 (109248) | 5 | no section 5: A, B, C, D, E |
| SIM-3498 (114474) | 5 | another scale 5 (5+): U, W, X, Y, Z; by grid |
