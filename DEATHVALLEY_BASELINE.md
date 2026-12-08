# Death Valley held-out baseline

The second run on maps the pipeline was never tuned on: USGS maps around
Death Valley and the Amargosa (`areas/deathvalley.json`, sources frozen in
commit a8eeceb before anything was downloaded), run once with the code at
that commit on 2026-12-07, before any change for them. Moab, the first
held-out set, has been tuned on since (MOAB_BASELINE.md). Later fixes are
scored against this.

## How the set was chosen

Seven areas in California and New York were surveyed through NGMDB for maps
with cross sections (distinct maps, newest edition of each):

| Area | With sections | USGS | State | Other |
|---|---|---|---|---|
| Death Valley and the Amargosa | 22 | 19 | 3 | 0 |
| Santa Monica Mts to San Gabriel front | 33 | 10 | 9 | 14 |
| East Bay, Diablo Range | 11 | 5 | 6 | 0 |
| Yosemite, Tioga Road | 4 | 2 | 2 | 0 |
| Hudson Highlands, lower Hudson | 15 | 6 | 5 | 4 |
| Hudson Valley, Catskill front | 11 | 4 | 3 | 4 |
| Adirondack High Peaks | 10 | 3 | 6 | 1 |

Death Valley has the most USGS (public domain) maps with sections. Of its 20
USGS sheets, 11 have a file on pubs.usgs.gov and were frozen as sources.
Eight have none (MF-177, MF-239, I-782, I-1361, I-1519, I-1767, I-2046,
I-2305: only behind NGMDB's download form) and I-2755 is published as GIS
files only.

## What the sources turned out to be

Four of the eleven are not maps. The Publications Warehouse "document" of
GQ-157, GQ-439, GQ-883 and GQ-1532 is a 30-70 KB scan of the map's envelope,
one or two pages 9 x 12 in. They yield no sections, correctly, and are not a
test. Check a source's page size before freezing it next time.

That leaves seven maps with real plates, 28 printed sections (counted by eye
from the plates before the run):

| Map | Kind | Printed |
|---|---|---|
| PP 413 Funeral Peak quadrangle (1963) | colour scan, 1:62,500 (15' quad); plate 2 a large-scale map of one area | 5 |
| OF-64-108 Furnace Creek borate area (1964) | faint line print on yellowed paper, 49 x 44 in; the map is a diagonal strip | 5 |
| PP 454-J Bullfrog quadrangle (1964) | colour scan, 1:48,000, ten plates: the quadrangle, a caldera map, columns, mine plans | 4 |
| Bulletin 1181-L Ash Meadows quadrangle (1965) | colour scan, 1:62,500 (15' quad) | 5 |
| OF-90-25 Bare Mountain (1990) | line drawing, 1:24,000, an irregular area | 2 |
| I-2201 Bare Mountain (1992) | colour scan, 1:24,000, the same area | 2 |
| SIM-3151 southern Funeral Mountains (2012) | born-digital, 1:50,000 | 5 |

PP 454-J's plate 9 also has sections of a mine, on no map; they aren't
counted.

## Result

| | Sections |
|---|---|
| Printed on the 7 maps | 28 |
| Found as sections | 13 |
| Pass | 0 |
| Review | 3 |
| Fail | 5 |
| Needs trace | 5 |

**No pass and 3 reviews out of 28 printed sections.** The first Moab run gave
1 pass and 1 review of 33; on the maps tuned since, the same code gives 32
pass and 16 review of 59. Tuning on two areas and one held-out set did not
make the third area work.

## Per map

| Map | Printed | Found | Outcome |
|---|---|---|---|
| PP 413 | 5 | A, C, D | A review (r 0.862 at +580 m; its trace is 18% shorter than the section); C, D no line found; B and plate 2's section not found |
| OF-64-108 | 5 | A | no map face around its line; four not found |
| PP 454-J | 4 | A, B (plate 1), A (plate 4) | both A fail (r 0.24 and 0.67, 700-1,200 ft high, at the -800 m search limit); B no map face. Plate 1's C was read as a second "A" and its record overwritten |
| Bulletin 1181-L | 5 | A | review (r 0.908 at +230 m, limit ±156); four not found |
| OF-90-25 | 2 | A, B | both fail (r 0.55, 0.61; A's surface 1,750 ft high; B's trace a sixth of its section's length) |
| I-2201 | 2 | B | no map face around its line; A not found |
| SIM-3151 | 5 | C, E | C review (r 0.880 at the +800 m limit, 1,400 ft high), E fail (r 0.622 at +800 m); three not found |

The sections that were found did get units (2 to 19 a section), so the
legend and label steps ran; with nothing placed correctly they weren't
looked at.

## What went wrong, by how many sections it cost

Observed in the logs, records and four of the plots. Not yet diagnosed
further; the causes in italics are guesses.

1. **Sections not found on the plate: 15 of 28.** Four of five on OF-64-108
   (a faint diazo print), four of five on Bulletin 1181-L (its A to D are
   under 2 in wide; E is long with two bends), three of five on SIM-3151 (a
   vector plate), two on PP 413, one each on I-2201 and PP 454-J (a letter
   misread: two sections called A on one plate, and the second record
   replaces the first).
2. **Found, but put in the wrong place: 8.** Three review at offsets of 230
   to 800 m and five fail. On every one the section's length disagrees with
   its trace's (0.83 to 1.32; 6.4 on OF-90-25 B) or the fit sits at the
   search limit. *The traces are wrong lines or wrong ends, and on the 15'
   quads the map may be a few hundred metres off: their NGMDB bounds aren't
   snapped to a grid as 7.5' quads' are.*
3. **No line or no map face: 5.** PP 413 C and D (no line), OF-64-108 A,
   PP 454-J B and I-2201 B (no map face).
4. **None of the seven is a 7.5' quadrangle.** Two 15' quads, a 1:48,000
   quad, three maps of irregular areas (a diagonal strip; Bare Mountain,
   whose bounds were "snapped" 2.5' and whose face came out 3% off size) and
   a 1:50,000 map. This is Moab's fourth failure mode again, and here it is
   most of the set.
5. **Pages re-laid that shouldn't be.** The search for the map face at its
   expected size "found" a scale of 0.51 to 0.78 on seven plates that hold no
   quadrangle (four of mine plans and tables, the caldera map, a large-scale
   inset map, the strip map), and re-laid them.
6. **SIM-3151's sections sit far above the ground.** *They may draw geology
   above the land surface (projected structure), which the union of fills
   takes as the surface.* Not checked.
7. **Professional Paper plates that aren't maps** (columns, mine plans,
   tables) are searched for sections: four letterless "sections" were found
   on them and skipped, and PP 454-J took 15 minutes of the run.

## Cost

15.7 minutes for the eleven sources, four maps at a time (PP 454-J 924 s,
OF-64-108 679 s, OF-90-25 553 s: first-time OCR of large plates), and 361
vision-model calls. A rerun took 2.9 minutes, asked the model nothing new and
changed no record, so no call had failed.

## After the section locator (2026-12-07)

The first fix, for failure 1 (sections not found on the plate). Scored on all
three sets.

| | Baseline | Now |
|---|---|---|
| Found, of 28 printed | 13 | 24 |
| Pass | 0 | 1 (SIM-3151 A: r 0.997, RMSE 97 ft, -110 m) |
| Review | 3 | 10 |
| Fail | 5 | 7 |
| Needs trace | 5 | 6 |

| Map | Printed | Found | Now |
|---|---|---|---|
| PP 413 | 5 | 4 | A fail, B, C, D review: all four fit best at the +800 m search limit (r 0.61 to 0.94). Plate 2's section, with two ticks on each axis, isn't read |
| OF-64-108 | 5 | 2 | A, B: no map face |
| PP 454-J | 4 | 4 | plate 1: A and C fail (r 0.22, 0.76), B no map face; plate 4: A no trace |
| Bulletin 1181-L | 5 | 5 | A, B, C review at +360 to +450 m (limit ±156), D review (low relief), E fail |
| OF-90-25 | 2 | 2 | both fail (r 0.55, 0.61) |
| I-2201 | 2 | 2 | both: no map face |
| SIM-3151 | 5 | 5 | A pass; B review (r 0.998 at -250 m), D review (r 0.998, RMSE 195 ft), C review at +800 m, E fail |

What changed:

- A vision model boxes every cross section on each plate from a 45 dpi
  image (`vtrace.section_frames`, about four calls a plate). A boxed drawing
  that the plate's own words didn't give is read where it was pointed out
  (`section.add_located`): its ticks are OCR'd again at each end at 500 dpi,
  one axis is enough, three ticks 0.3 in apart are enough. The plate's own
  readings, with their fallbacks, run first and stand.
- Plates with type of ordinary size are no longer re-laid on the strength of
  where content stops (seven plates here were).
- A section's own plate is searched for its line before the map's other
  plates (PP 413's plate 2 has its own A-A′; the baseline's one PP 413
  "review" was plate 1's section on plate 2's line).
- Two end letters read by the vision model, the section's length apart
  within 5%, are a trace where the line between them can't be followed
  (PP 413: a thin line over dense colour is a quarter covered).
- One section to a letter on a plate.

Still to do, in the order it costs sections: maps of irregular areas get no
map face (OF-64-108, I-2201, OF-90-25: 6); PP 413's four at the +800 m limit
and Bulletin 1181-L's three at +400 m (*on 1181-L the trace runs letter to
letter, a tenth longer than a 2 km section*); PP 454-J; SIM-3151 C and E.

On the other two sets the locator found twelve sections that had been
missed (Bulletin 863 seven, GMS-13 five), all placed wrongly or not at all;
no section that passed or needed review got worse, and I-2088 A went from
review to pass.

## After georeferencing from labels (2026-12-07)

The second fix, for maps that get no map face or one of the wrong size, and
what it uncovered on the Bare Mountain maps. Scored on all three sets.

| | Baseline | After the locator | Now |
|---|---|---|---|
| Found, of 28 printed | 13 | 24 | 24 |
| Pass | 0 | 1 | 3 |
| Review | 3 | 10 | 13 |
| Fail | 5 | 7 | 5 |
| Needs trace | 5 | 6 | 3 |

| Map | Now |
|---|---|
| I-2201 | B passes (r 0.991, RMSE 108 ft, −20 m). A review: r 0.999, RMSE 40 ft, but fits best +80 m along the line (limit ±60) |
| OF-90-25 | B passes (r 0.995, RMSE 81 ft, −10 m). A review: r 0.955, RMSE 238 ft at +20 m; all of the misfit is 1 km where the drawing has no surface line (below) |
| PP 413 | A, B, C, D review: r 0.958 to 0.976, off the +800 m limit (−230, +290, +160, −730 m; limit ±156). Lines are the letters' positions, not traced |
| OF-64-108 | Georeferenced now (10 labels, RMS 2.1 pt). A fails (r 0.63): the drawing read as "A" is D–D′. B: no line found. C, D, E not found |
| PP 454-J, Bulletin 1181-L, SIM-3151 | unchanged |

What changed:

- **A georeference from the plate's latitude and longitude labels**
  (`georef.graticule_fit`): a similarity (shift, scale, rotation) fitted to
  every label on the plate, wherever it is printed, by trying every four
  labels and keeping the fit most labels agree with. I-2201's quadrangle
  with its corner cut off by the state line (9 labels, RMS 2.4 pt),
  OF-64-108's diagonal strip (10, by a vision model, 2.1 pt), OF-90-25 (6),
  PP 413 (5, 0.35 pt; its face was 2.6 km off). It is used where no face is
  found, and in place of a face over 0.6% off its size when the fit is
  nearer the map's scale than the face. Not otherwise: a neatline face of
  the right size is better (in its place the fit cost Map 180 three passes).
- NGMDB bounds over 0.0125° from the 7.5′ grid aren't snapped to it. Both
  Bare Mountain maps end 2.5′ north of a grid line, and the snapped bounds
  sought a face three quarters the height of the one printed.
- **Letters the section's length apart are its ends**, ahead of any other
  pair of letters (I-2201 B: a stray "B" by the neatline had paired with B′
  along the fully inked neatline). A straight traced line that stops short
  of a letter is run on to the section's length (I-2201 A starts over solid
  orange, where a thin black line reads as coloured).
- **OF-90-25's sheet** is a folded line drawing: darker right of the fold,
  a yellow stain along another. Ink there is now what is darker than the
  local paper in its brightest channel (section B's surface had run along
  the top of its frame for 6 km). Section A's drawing has a break in it and
  came out 20% short; pieces beside the widest one are now part of it.
- **Slanted sections.** OF-90-25's sections are pasted up at a slant: A's
  two elevation scales are 1,029 ft apart at the same height on the page,
  B's 301 ft, and the ground agrees with each scale at its own end.
  Elevation is read between the two scales along the section. The same
  correction moved Map 74 A to a pass and Bat Cave A and Bulletin 841 C from
  fail to review.

Still failing or unplaced, and why:

- OF-90-25 A: between 15 and 16 km the drawing has no surface line; the
  ground is the ends of the bedding strokes. The reader follows a contact
  down instead (1,500 ft low for 1 km).
- I-2201 A: 80 m along the line against a limit of 60, at r 0.999. The label
  fit is good to about 20 m; the rest isn't explained.
- OF-64-108: a faint diazo print. Two of five drawings are found, one under
  the wrong letter, and the model reads no primed letters on the map.
- PP 413: the lines are drawn from one letter to the other (a thin line over
  dense colour can't be followed), so each end is off by the letter's
  stand-off; plate 2's section isn't read.
- Bulletin 1181-L A, B, C at +360 to +450 m; PP 454-J; SIM-3151 C and E: not
  worked yet. On SIM-3151 the label fit and the neatline face disagree by
  up to 960 m along the lines (the fit is turned 1.09°), which wants a look.

## After the rest of the day's fixes (2026-12-07)

| | Baseline | After the locator | After labels | Now |
|---|---|---|---|---|
| Found, of 28 printed | 13 | 24 | 24 | 24 |
| Pass | 0 | 1 | 3 | 4 |
| Review | 3 | 10 | 13 | 14 |
| Fail | 5 | 7 | 5 | 3 |
| Needs trace | 5 | 6 | 3 | 3 |

| Map | Now |
|---|---|
| I-2201 | A, B pass (r 0.999 at +30 m; r 0.992 at −20 m) |
| OF-90-25 | B passes; A review (r 0.953) |
| SIM-3151 | A passes; B, D review at r 0.998 (−240 m; 195 ft RMSE); E review (r 0.989 at +90 m, was a fail); C review (r 0.990 at +30 m, was at the +800 m limit) |
| PP 413 | A to D review, r 0.958 to 0.976 |
| Bulletin 1181-L | A to D review; A, B, C now +130, +280, +190 m along (were +450, +360, +400). E fails |
| PP 454-J | Plate 1's A review (r 0.915 at +70 m, was r 0.21); C fails (r 0.50); B and plate 4's A have no trace |
| OF-64-108 | A fails, B no trace; C, D, E not found |

What changed since the table above:

- A traced line is cut back where it runs into its end letters (1181-L's
  three short lines were 17 to 33% too long; I-2201 A went from +80 m to
  +30 m and passes).
- A tick label with something joined to it doesn't set its axis's edge.
- Vector sections keep units drawn deeper than their lowest tick: SIM-3151
  E had lost its last 2.7 in.
- A fold's shadow across a section isn't ink (PP 454-J: all four surfaces
  ran along a crease).
- Of two scales back to back between two sections, each section takes the
  one toward its own drawing (PP 454-J A and C had each other's).

Left, by cause:

- **Lines not found or not followable**: PP 454-J C (a blurred scan; the
  follower leaves the line near C′), B and plate 4's A; OF-64-108 (a faint
  print, letters misread, three drawings not found); 1181-L E.
- **Was: a section shorter than its line.** SIM-3151 C is 28.9 km on a
  30.8 km line. A drawing 3% to 15% shorter than its line is now tried along
  each end of it at its own length, and laid there if that beats the whole
  line on correlation and by a fifth on RMSE (`check._part_of_line`): C went
  from r 0.981 at the +800 m limit to r 0.990 at +30 m. It stays in review
  on RMSE (377 ft against about 250): from 19 km on, the drawing's valley
  floor is 500 ft above 3DEP's. PP 454-J C took the other end of its line
  (r 0.50 to 0.71) and still fails.
- **Small sections**: 1181-L's A, B, C are 1.7 in long with a third of an
  inch of relief; they fit at r 0.90 to 0.99 but 130 to 280 m along.
- **Lines from letter positions**: PP 413.
- **Close**: SIM-3151 B and D (r 0.998) sit 200 ft off in height, one up and
  one down; not explained.

Since then a review has to fit within 10 mm of map along its line and short
of the end of the search. PP 413 D (−730 m) fails under it: Death Valley is
4 pass, 13 review, 4 fail, 3 untraced.

Later the same day (d5db2d2), from work on the New Jersey and New York set:
a located section's ends are the median of what the tiles gave, and scales
that count down from sea level without a sign are read. PP 454-J C went
from fail to review (r 0.75 to 0.93, RMSE 205 ft at −210 m); OF-64-108 C
was found and passes, and E was found and fails. Death Valley is 5 pass, 14
review, 4 fail, 3 untraced, 26 of 28 found. PP 413 B and I-2201 A are drawn
to sea level or below and were cut off above it; they reach their base now.
