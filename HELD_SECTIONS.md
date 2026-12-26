# Sections held at review

Why sections whose geology passes are still held at review. Looked at one by one on 2026-12-25, when 833 of 2,796 records passed and 870 were in review. 631 of those reviews
have geology that passes and are held by their placement alone; the 390 here, on 235 maps, miss **exactly one** of its three limits: shape (164), shift along the line (120) or height
(106). A dated look, not a live count. `sources/held.json` has each section: its cause, what else is off, whether it stands as it is, and a sentence or two of why.
`FAILED_SECTIONS.md`, `NO_LINES.md` and `UNIT_NAMES.md` are the same for fails, sections with no line, and names.

**Since then** (2026-12-25, the same day): what is proposed below is built, and Blake said yes to the three rules. **Of the 390, 275 pass, 110 are in review and 5 fail**. What follows is how things stood before that.

- **Line** (58 of 73 pass): a line that isn't the printed one is shown to the vision model on a strip of the map and followed from letter to letter, bends and ends too (`course.py`, SPEC.md §10.1.3). Taken where
  the ground is nearer along it, or where ours is known to have strayed from the ink. On 48 passes tried as a control it cost none.
- **Plate** (56 of 71): a map whose sections agree is moved by up to 12 mm to where they fit, each judged by the others alone (SPEC.md §10.1.2).
- **Surface, askew drawings**: bumps, the last hundredth at each end and the second scale's slant are put right where the ground is nearer for it, never otherwise.
- **The three rules** are in SPEC.md §10.3, and a pass by one says so and why (`qa.allowed`; `QAPlacementNotes` in a release). None is given to a line that rests on its length alone on flat ground, lies along a ruled parallel or
  meridian, or is straight where its drawing marks bends.
- **Limits are counted at the plate's own scale**, and never finer than the elevations themselves: 10 m along, 10 ft of height.
- **The 15 on a wrong line**: 10 are on their printed line now and pass. WSP 969 D lies on a ruled parallel still and is held for that; the other four follow their printed lines too and still don't fit well enough: I-1898-D D, WSP 1836 D and WSP 1358 D at review, PP 216 F a fail.
- **The nine passes with bends lettered**, looked at: eight lie on their printed line, the bend too slight to matter. Bulletin 1027-N B does not, and is held at review.
- **Two of the misplaced sections of 0.3.0** (DATA_QUALITY.md) are put right by it: Folio 48 L, with its whole map, and PP 349-B F, which follows its bend now.
- **Passes that were not on their printed line**, looked for in all of them: 1,137 of 1,172 lay mostly on ink; the other 35 were looked at, and then
  every one traced through dark pixels with bends and less than four fifths on ink. Two of the first (Bulletin 803 H, WSP 1878 C) and most of the 14 others had a detour or a wrong end, at r up to 0.997. Such a line
  is followed now though it passes, and held at review if nothing better is found (`qa.line_on_ink`): six of the 14 are on their printed line and pass, eight are at review. **WSP 1878 C still passes on a straight
  line** where the printed one goes from well to well, within some 3 mm of it.
  **PP 413 B passes too with its bend 460 m too far east**, so that the leg west of it lies up to 160 m off the printed line, at r 0.998 and 0.57 on ink (seen in the batch of 2026-12-25): a line that was
  followed is not held for its ink.
- **24 of the new passes, drawn at random, were looked at**: all lie on their printed lines.
- **Not done**: the three maps on another datum than taken (moved only where their sections agree), wide sheets placed as rectangles, C-43's bounds.

## The 305 of 2026-12-26

305 sections on 185 maps had good geology and were held by their placement alone. After that day's fixes (`PLAN.md`) 293 are; most of the gain was among reviews and fails nearby. What holds the 293, by the reasons their records give:

| Reasons | Sections |
| --- | ---: |
| Low relief alone | 52 |
| Low relief and a shift | 52 |
| Shape alone | 39 |
| Shift alone | 27 |
| Heights and shape | 23 |
| Heights, shape and shift | 19 |
| Heights alone | 18 |
| A constant height, alone or with others | 40 |
| Other mixtures | 12 |
| The line itself (a bend, its ink, placed by the ground alone) | 11 |

- **Most of these are held because the ground can't tell, not because something is wrong.** On 28 of the 104 with low relief the line lies on ink (0.9 or more of it) between both its letters, the drawing is little exaggerated, and the heights are within a millimeter. Blake, the same day: pass them.
  21 sections do (SPEC.md §10.3, `on_line`), those whose heights are right where they lie and whose shape doesn't point elsewhere. 272 are held now; the table is from before that.
- **Rightly held**: water-supply sections 15 to 50 times exaggerated, where a foot of error shows (WSP 1410, 1468, 1625); drawings really a little high or low (20481 B and D, 4226 D and I, 5039 I, 21035 H).
- **Read wrongly still**, each a case of its own: 18247 A (numbers printed above their ticks, some 140 ft; and its line lies beside the printed one), 21055 F (11,000 read as 14,000, so 0.68 times exaggerated), 20915 C (its surface climbs a row of labels, over more of
  it than the tidying may change). 87554 A, 15426 A and 24746 E end at the letter and not at the line's end.
- **Tried on the records and not built**: leaving out an end that falls *below* the ground (real, at OF-88-699 E and PP 495-D L), taking off wider bumps, and tilting a drawing freely; the last two would smooth what is roughly drawn. The map's own colors say the same shift as the ground on some six of the sections held by shift.

## What was found

1. **164 of the 390 (42%) are right as they stand**: the printed line, the drawn land surface, heights within a millimeter or two on paper. The limits hold them, not a mistake. 211 are the right section on the right line
   with something of ours to put right. **15 are on a wrong line**, 13 of them because the printed line bends and ours does not.
2. **A good fit does not prove the line.** Seven of those 15 fit the ground at r 0.97 or more, OF-83-725 F at 0.992.
3. **72 of the 120 that miss on shift meet every limit exactly where they lie.** They fit a little better 2.5 to 9 mm along, and that is all that holds them.
4. **54 lie on ground too flat for shape to say anything.** Red follows blue, and r can't reach 0.97 on two millimeters of relief.
5. **Whole maps lie a few millimeters off**: 71 sections on 36 maps, and on 21 of the maps the sections agree on where the map belongs.

| Cause (`cause`) | Shape | Shift | Height | All | Maps | Stand as they are | How (`how`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Our line is not quite the printed one (`line`) | 21 | 39 | 13 | **73** | 57 | 5 | bends missed 25; an end at the letter, not at the printed line's end 42; beside it 5; another line 1 |
| The whole map lies a few mm off (`plate`) | 12 | 54 | 5 | **71** | 36 | 18 | its sections agree 53; our edge is not on the printed one 11; only this section says so 7 |
| The land surface leaves the drawn one (`surface`) | 52 | 5 | 12 | **69** | 54 | 23 | climbs a label 37; the frame's end line 8; a contact below 6; faults or folds above 5; a gap 3; wells 2; other 8 |
| Too little relief (`flat`) | 52 | 2 | | **54** | 40 | 51 | |
| Heights read wrongly (`heights`) | 8 | | 33 | **41** | 36 | 6 | the drawing lies askew 33; ticks 6; sea level 1; misread 1 |
| Drawn roughly, or on old topography (`rough`) | 13 | | 5 | **18** | 16 | 18 | |
| Drawn high or low against its own scale (`drawn_high`, `drawn_low`) | | | 31 | **31** | 26 | 21 | by 1 to 2 mm on paper; the sheet's others alike on 10 |
| Drawn a little along (`drawn_shift`) | | 15 | | **15** | 12 | 14 | |
| The ground has changed (`changed`) | 4 | | 7 | **11** | 10 | 8 | mines, all of them |
| The drawing's ends misread (`ends`) | 2 | 5 | | **7** | 7 | | |

Counting what is not the main cause too: a surface that climbs labels on 144 sections, line ends off on 115, a surface that runs along the end line on 30, bends missed on 34.

## What would mend them

Worked out from the records' own profiles with `check.verdict`; plates on elevation grids. Nothing is built, so these are estimates. "New passes" are sections of the 631 that would pass
in full; the numbers overlap, and the last column adds them up in this order.

| Mend | New passes | Added up |
| --- | ---: | ---: |
| **Surface**: leave out the last hundredth at each end, and narrow bumps (under 6 mm wide, over 0.4 mm high), where the ground is nearer without them | 32 | 32 |
| **Askew drawings**: use the second scale wherever the ground is nearer with it. Now it must take a quarter off the error, and two scales over 2% apart in size are not used | 20 | 49 |
| **Plates**: move a map by up to 12 mm where its sections, each left out in turn, agree on it | 20 | 69 |

- **Taken without asking the ground, the first two would harm**: the bumps' rule alone costs 24 passes, the second scale 16. A plate's move would cost 4 of the 37 passes on the maps it moves.
- **19 of the 33 askew drawings had only one scale read.** The other scale's ticks, or the drawing's base line, would give the slant.
- **Line ends and bends are the largest cause and can't be worked out this way.** With each end free to move 6 mm along the line, 45 of the 73 would pass, and 5 of the 88 where nothing is wrong with the line, so the ends are what is wrong.
  The printed line has to be followed to its own end: often the map's edge, with the letter beyond it.

## Three rules for Blake to decide (decided 2026-12-25: yes to all three)

They change what a pass means, not what is read. Counted on the 390, against what was seen.

| Rule | Would pass | Of them right as they stand | With something to mend | On a wrong line |
| --- | ---: | ---: | ---: | ---: |
| **In place**: a section that meets the shape and height limits where it lies passes, whatever shift would fit better | 72 | 33 | 38 (19 a plate a few mm off, 15 the line) | 1 (WSP 969 D) |
| **Flat ground**: under a quarter inch of relief, r 0.85 and a scatter within half a millimeter on paper take the place of r 0.97 | 77 | 50 | 26 (16 of them the surface) | 1 (Bulletin 1175 X) |
| **Drawn high or low**: a constant of up to 2 mm on paper is written down and does not hold a section whose r and scatter are within limits | 57 | 28 | 29 | 0 |

The first two add some 130 passes to the 69 above and the third 41 more. Built first, the mends take away most of the middle column.

## Also seen, beyond the 390

- **Limits are counted at the wrong scale on 59 sections.** `check.verdict` is given the map's scale in the catalog, also for a line on a plate at another scale (PP 107's plate 4 is 1:9,600, its limits are for 1:62,500). At
  the plate's own scale 6 passes would be reviews (PP 216 E, H; PP 349-D W; PP 397 A, D; PP 459-B A), 13 reviews fails, and 3 reviews passes (Bulletin 1153 E, F, H).
- **Nine passes have bends lettered on their drawing and a straight line**: PP 668 B, C-58 A, C-90 A, C-97-A B, I-2670 E, Bulletins 1027-N B, 1147-F A, 877 A, I-2660 D. They may bend too little to matter; not looked at. So do 18 reviews and 14 fails.
- **Three maps are on another datum than we take them to be.** A map that names no datum is taken to be on NAD27, and that is right: of 159 plates of 1950 to 1995 whose ground can tell, NAD27 fits better on 63 and NAD83 on 3. But SIM-3528
  (2024), I-2662 and I-2608 (1:2,000, Grand Canyon) lie 67 to 96 m off, exactly the shift between the two; without it 8 of their 10 sections fit at about r 0.92 to 0.996, 3 of those fails now.
- **Wide sheets are placed as rectangles, and their parallels bow.** On a map 3.5° wide the middle is some 6 mm too far south at 1:250,000. Put right, SIM-3184, SIM-2784 and part of PP 495-C and 495-D fit better, and PP 296 and I-680 worse, so the ground should
  decide it, as with any plate's move.
- **C-43's bounds in the catalog are rounded**: its lower edge is printed 40°41′15″ and was taken as 40.688°, 4.6 mm off at the foot.
- **The heights we read are good.** They are taken from the middle of each printed number, not from the tick beside it. Measured on 1,261 sections the two are 0.04 mm apart (median), 0.25 mm or less on 95%; numbers set sideways (C-74) are the exception. So a section 1
  to 2 mm high or low was mostly drawn so: sections of one sheet sit off alike (correlation 0.45).

## How it was done

Each section had a picture: its line on the map with both ends close up, the drawing with our surface and heights over it, the profiles, and close-ups of the scale; and a text with what could be
measured: the fit in place, the best shift, the form of a height misfit, what one shift of the whole plate does to it and to the others, and where on the map the ground fits it best. Eight helpers sorted
them by one guide. 31 were judged twice, 12 of those blind: the same main cause on 26, and on the other five the second cause of one was the first of the other, or the closer look was the helper's. 256 are of high confidence, 131 medium, 3 low.

Not sorted: the 237 reviews with passing geology that miss two limits or all three, and 4 that miss none of them by these numbers.
