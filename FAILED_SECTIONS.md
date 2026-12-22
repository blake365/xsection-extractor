# Failed sections

Why each section that fails QA fails. The diagnoses are as of 2026-12-07; the
counts, the summary table and the rows marked 2026-12-08 were brought up to
date on 2026-12-08 (drawings laid along their lines at their own length;
three lines drawn by a reviewer). Written after the review-queue
work (lettering off scanned surfaces, constant offsets named, section scales,
units on M-180 and on scans, bodies taken to the deeper axis, renders that
don't depend on history;
the first version of this file, at 3f22d4a, covered 11 failures). It covers
the tuned areas (Glenwood, Asheville) and the Moab held-out maps; how Moab
got from its baseline to here is in docs/baselines/MOAB_BASELINE.md.
Numbers come from `bsgx status` and the records in
`~/bsg-cross/out/<ngmdb_id>/<sha16>/<label>.json`; each record has its QA plot
beside it. A rerun of `bsgx check` can make this stale; update it when the
failures change.

Of 2,245 records on 680 maps, 295 pass, 809 need review, 568 have no
trace and 573 fail (2026-12-21, every map rechecked at ab73ef6, after the
fixes of 2026-12-20 and the state runs of Utah to Minnesota; at
2026-12-17, of 1,161 records, 171 passed, 479 needed review, 216 had no
trace and 295 failed; at 2026-12-13, of 817 records, 108 passed, 282
needed review, 262 had no trace and 165 failed. Since 2026-12-12 a pass
needs its geology to pass too, which moved 100-odd passes to review
without a fail among them: PLAN.md has each change since. The diagnoses
below are of placement fails and stand; the table's found-of-printed
counts are as of 2026-12-13, its other numbers 2026-12-21, its Pass the
placement and the geology both, as `qa.status`: the state rows before
counted placement alone). The counts before that, back to 2026-12-07, are in
[docs/history/FAILED_SECTIONS_EARLIER.md](docs/history/FAILED_SECTIONS_EARLIER.md),
with the diagnoses of sections that have stopped failing since. The state
runs' maps are in `states/<ST>.md` and not below. The counts rose
on 2026-12-07 when a vision model began pointing out
section drawings the plates' own words hadn't given (`section.add_located`):
twelve more were found on Bulletin 863 and GMS-13, none placed correctly yet,
and they are not diagnosed below. Death Valley's are in
docs/baselines/DEATHVALLEY_BASELINE.md, the New Jersey and New York set's in
docs/baselines/NJNY_BASELINE.md, the Great Smoky Mountains set's in
docs/baselines/SMOKIES_BASELINE.md and the Ozarks' and Leadville's in
docs/baselines/OZARKS_LEADVILLE_BASELINE.md, not here.

Sections with no trace are in [NO_LINES.md](NO_LINES.md) (2026-12-22): what stops each of
616. It also lists fails, and a few reviews, whose line is on a map that isn't
theirs, or on a plate placed wrongly: the eight of Bulletin 1010 on plate 15, PP
663-B's four, I-2670's (its page is stored turned; ten of its sixteen pass with it
turned back) and others. Those are not failures of the drawing or its heights.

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

Three of the fails were reviews until a review had to fit within 10 mm of
map along its line and short of the end of the search: GMS-13 D (+800 m),
Bulletin 841 C (−800 m) and PP 413 D (−730 m at 1:62,500). PP 413 D is a
review again on a line a reviewer drew (r 0.968, RMSE 474 ft at +160 m,
limit ±156).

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

| Section | r at best offset | Best offset | RMSE | Bias | Relief | Cause |
|---|---|---|---|---|---|---|
| Pisgah (2349) S2 | 0.787 | +670 m | 435 ft | +400 ft | 1,189 ft | Low relief, high, coarse |
| Bulletin 863 (21035) B | −0.152 | +800 m | 310 ft | +80 ft | 555 ft | Map not georeferenced; low relief |
| Bulletin 908 (21089) A | 0.013 | +780 m | 258 ft | −151 ft | 484 ft | Map not georeferenced; trace by line length |
| Bulletin 908 (21089) B | 0.742 | +460 m | 387 ft | −172 ft | 1,781 ft | Line drawn by a reviewer (2026-12-08; it had no line); still off along it and in shape. Not diagnosed |
| Bulletin 908 (21089) C | 0.335 | +800 m | 798 ft | −566 ft | 2,110 ft | Map not georeferenced; trace by line length |
| Bulletin 908 (21089) E | 0.401 | −610 m | 585 ft | −63 ft | 1,976 ft | Map not georeferenced; trace by letter positions |

## The Moab Bulletins (841, 863, 908): maps the georeferencing can't place

All seven Moab failures are on three USGS Bulletins of the 1930s–40s, each
mapping a district (not a quadrangle) at 1:62,500 on a township-and-range
grid with few latitude and longitude labels. Not re-diagnosed section by
section; what the records show is common to all of them:

- **No map face.** Every one is georeferenced from `content_edges`: the
  rectangle where dense content stops, sized to the NGMDB bounds. For a map
  of an irregular district that rectangle is not the bounds' rectangle. None
  has graticule labels read (`graticule` is empty in all seven records).
  Township-and-range georeferencing is the missing piece (PLAN.md).
- **Weak traces.** Four of the seven are traced by the only straight line of
  the section's length or by two letter positions (841 A; 908 A, C, E), the
  rest by vision-read letters. With the map misplaced, none can be judged.
- **Bulletin 841's three are not sections.** The plate prints columnar
  sections; on the copy turned 270° their number columns fit as elevation
  axes. They should be rejected before QA, not fail it.
- **Axes.** Tesseract misreads these plates' ticks (Bulletin 863: "$,000",
  "40007"); the axes that are read skip ticks (908 C: 6000, 3000, 2000,
  1000).
- Bulletin 908's scan has a darker strip (a fold) that reads as ink joined to
  the section: a tower thousands of feet high on its sections' surfaces,
  lower since lettering came off the surface but still there on A and C.

Most of Bulletin 863's seven sections aren't found at all. Since 2026-12-16
H and F have lines, from their two letters read on the map with the prime
missed (H's is the line found by eye on 2026-12-15): both fail at the end of
the search (−780 and −800 m), as B does, the map's placement again. I has
one too, from its one letter read and the other read close up: on the line
found by eye, failing at −800 m. So do Bulletin 908's A and C (no longer
lines of their length): C on the line found by eye (r 0.18), A on a
township line 0.5 in beside it, its far letter right (r 0.31). Two of Bulletin
951's four (A and E) are read since 2026-12-08, when a located drawing's
sideways tick labels began to be read; neither has a line yet.

## GMS-13 D: a trace that was too short, still misplaced

A regional compilation with five sections stacked tight under the map, and a
text layer in a font with no Unicode map, so everything is OCR. Section A's
own ticks aren't read; it used to be framed on D's axis (now refused: another
section's labelled row sits between). D's dark-pixel trace was the right line
but stopped 22% short of the face's NW corner (r −0.02). A straight pixel
trace shorter than its section is now followed on along its ink: r 0.878,
RMSE 200 ft, but it fits best at the +800 m search limit, so something along
the line is still off. It was a review until a best fit at the end of the
search stopped counting as one; it fails.

## Pisgah S2: low relief, drawn coarse, sitting high

A real strip, read the right way round, with sea level from its own rule. It
has 1,189 ft of relief over 20 km, is drafted coarser than the ground (it has
no peak where 3DEP has one at 5.7 km), and sits about 400 ft high (every
Pisgah strip runs high: S1 +315, S3 +211, S4 +158 ft); without that offset
its RMSE is 170 ft. Low relief would send it
to review, but its RMSE, 435 ft, is 25 ft over the 410 ft limit, and the
best-offset search, with so flat a profile to work on, ends at +670 m.

Nothing in the reading looks wrong; this one may simply be a fail, or a review
case if the RMSE limit for strips drawn at 1:125k is loosened.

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
