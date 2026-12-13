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

Of 817 records, 108 pass, 282 need review, 262 have no trace and 165 fail
(2026-12-13, every map rechecked; since 2026-12-12 a pass needs its geology
to pass too, which moved 100-odd passes to review without a fail among them:
PLAN.md has each change since. The diagnoses below are of placement fails
and stand). Before that, 217 pass, 167 need review, 268 have no trace and
165 fail (2026-12-11, every map rechecked: Bulletin 1042-A C, a fail, passes on the
line a reviewer drew for it. Before that, 216, 167, 268 and 166 on
2026-12-10 at night: 88 of the fails were sections on a line laid by its
length or between two OCR letters, which the ground did not confirm, and
are now sections with no line and say so. Before that, 821 records, 218,
170, 179 and 254, with Montana's 62 maps in, which are in
`states/MT.md` and not below, the three checks that never ended now ending,
and two publications of plans skipped as not to be georeferenced. Before
Montana, 624 records, 185, 133, 131 and 175, every map rechecked: PP 152's check, still stopped at 45
minutes, got as far as nineteen records, and OF-93-715 B, a fail on a line
laid by its length, has no line. It was 605, 184, 132, 122 and 167 on
2026-12-09 at night, with Idaho's 58 maps and 170 records in, which are in
`states/ID.md` and not below. Before Idaho, 435 records: 155 pass, 107
review, 58 with no trace, 115 fail, after sections whose line was on a plate with no map were made
to look again, which moved 15 from no trace to fail, and with I-589's three
in: the seven sets as they were on 2026-12-08, 242 records with
the Ozarks and Leadville at their first run, and Washington's 73 maps, 190
records, which are in `states/WA.md` and not below; it was 120 sections on 43 maps before the New Jersey and New York and
Great Smoky Mountains sets came in). The counts rose
on 2026-12-07 when a vision model began pointing out
section drawings the plates' own words hadn't given (`section.add_located`):
twelve more were found on Bulletin 863 and GMS-13, none placed correctly yet,
and they are not diagnosed below. Death Valley's are in
docs/baselines/DEATHVALLEY_BASELINE.md, the New Jersey and New York set's in
docs/baselines/NJNY_BASELINE.md, the Great Smoky Mountains set's in
docs/baselines/SMOKIES_BASELINE.md and the Ozarks' and Leadville's in
docs/baselines/OZARKS_LEADVILLE_BASELINE.md, not here.

| | Pass | Review | No trace | Fail |
|---|---|---|---|---|
| Tuned areas (38 sections) | 21 | 10 | 0 | 7 |
| Moab held-out (32 found of 33 printed and more on Bulletin 863 and 951) | 16 | 3 | 5 | 9 |
| Death Valley held-out (26 found of 28 printed) | 5 | 15 | 3 | 3 |
| New Jersey and New York held-out (29 found of 34 printed, and 4 mine drawings) | 10 | 14 | 5 | 4 |
| Great Smoky Mountains held-out (40 found of 63 printed; docs/baselines/SMOKIES_BASELINE.md) | 6 | 15 | 16 | 12 |
| Ozarks held-out (22 found of 22 printed, and 2 other drawings; docs/baselines/OZARKS_LEADVILLE_BASELINE.md) | 14 | 6 | 0 | 4 |
| Leadville held-out (39 found of 40 printed) | 12 | 15 | 3 | 9 |
| Washington, a state run, 73 maps (188 found; states/WA.md) | 71 | 29 | 45 | 43 |
| Idaho, a state run, 58 maps (213 found; states/ID.md) | 31 | 29 | 113 | 40 |

Three of these moved on a line a reviewer drew (2026-12-08): PP 413 D (Death
Valley) and PP 349-B B (Smokies) from fail to review, and Bulletin 908 B
(Moab) from no trace to fail. I-2088 C (Moab) and PP 287 A (New Jersey and
New York) went from review to pass when drawings were laid along their lines
at their own length.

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

Most of Bulletin 863's seven sections aren't found at all. Two of Bulletin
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

## Was: Bat Cave A, 450 ft high

Its plate is a scan wrapped at half size; the face-size search put the page
at 0.36 (0.29 before the OCR fix) and the section lost its letter. Its corner
labels are too faint for Tesseract but a vision model reads them, which puts
the page at 0.50; the content rectangle had also taken in the section under
the map, so the face now comes from the labels (moved 6.7 in), snapped to
the skewed, faint neatline where that keeps the face's size. Shapes agreed
(r 0.845) but the section sat 456 ft above 3DEP, more toward the east, the
same with any face tried.

The section is on the sheet at a slant: its right-hand elevation scale reads
776 ft lower than its left one at the same height on the page. Elevation is
now read between the two scales along the section (`check._datum_slant_ft`):
r 0.962, RMSE 146 ft (532), 66 ft high. It is a review: it fits best −120 m
along the line (limit ±60) and r is just under 0.97.

## Was: the trace in the wrong place (Black Mountain A, Fruitland A)

Fixed: both are now traced by the vision-read letters (Black Mountain A
passes, r 0.994; Fruitland A is a review, r 0.994, RMSE 107 ft). Fruitland
also needed hatch-pattern OCR words kept out of the surface masks (see
LESSONS.md). What they were:

Both are 1972–73 NCGS 7.5′ quads, scanned. No drawn line was matched to the
section, so the trace fell back to the positions of two letters (`labels`), and
they were the wrong letters. The sections themselves read fine; the ground
under them is the wrong ground.

- **Black Mountain A** (trace `labels+clipped`). One end of the trace is the
  real A′, just outside the map face's SE corner. The other end has no letter:
  it is where the line was clipped at the face's north edge, so its letter is
  somewhere outside the face. The real A is in the west margin near the NW
  corner. The section on paper is 1.19× the trace (16.3 km against 13.7 km); the
  A–A′ diagonal is about 16.6 km.
- **Fruitland A** (trace `labels`). The trace runs SW–NE, parallel to the
  Brevard fault zone, but the section crosses that zone. The section line is
  drawn on the map: a thin straight line from A at the NW corner to A′ on the
  east edge, about 12.6 km against the section's 12.4 km. Neither end of the
  trace has a letter. The letter pair's spacing happened to match the section's
  length (ratio 0.996), so the length check didn't catch it.

The vision-read letters were the fix; the `labels` fallback still accepts a
pair whose spacing is off, but now only after every other trace finder.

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

## Fixed since 3f22d4a

| Was | Fix | Now |
|---|---|---|
| Strip ends ("Sea level" lettering, margins, the junction at a bend) read as land; on Asheville S3/S4 their low points also put sea level on the strip's outer edge, 2,400 ft out | Trim each strip at the near-vertical step where its surface meets the junk (`folio._section_extent`), before sea level and QA | Asheville S3, S4 pass; Asheville S2 review; Mount Mitchell S2 review |
| Two fragment readings inside passing strips (Pisgah S4, S6) | Trimming: they no longer form | Gone |
| Drawn below sea level, no rule at both ends (Asheville S1, S3: legs of bent sections) | One end's rule is enough, if it is at least 0.06 in clear of the body's end | Asheville S1 bias +1,091 → +86 ft; S3 pass |
| Low relief judged in feet (500 ft never applied at 1:125k) | Judged on paper, 0.25 in | Mount Mitchell S2, Asheville S6 review |

Pisgah S1 also went from review to pass on the trimming (r 0.896 → 0.946).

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
| I-2088 C | pass | Was a review (r 0.995, RMSE 63 ft, fitting best −230 m along the line, limit ±60): its line, from two letters, is 380 m longer than the drawing, which was stretched over it. Slid along the line at its own length (2026-12-08) it sits 280 m in: r 0.997, RMSE 50 ft at +10 m |
| I-2088 D | pass | Was a fail (r 0.73, 1,330 ft high): its "line" was its own end letters on plate 2, the section's length apart. Letters over a section's ends are no longer taken for a line (`vtrace.vision_trace`); the line found on the map gives r 0.998, RMSE 47 ft at −10 m |
| M-169 B | review | Drawn at 1:37,500, true scale ("reduced to 1:37,500" printed under it). Right shape (r 0.971) but 206 ft above 3DEP, unexplained: RMSE 208 ft, 32 without the offset. Trace 3.5% longer than the section; fits best −110 m; 450 ft of relief. Laid at its own length along the end of its line (2026-12-08) it fits at −40 m (limit ±60): r 0.977, RMSE 214 ft, 30 without the offset; the height is what holds it |
| M-171 A | review | r 0.974, RMSE 81 ft (limit 79). Two label pockets are still on the surface, and the east third is drawn about 100 ft below 3DEP |
| M-171 B | review | r 0.967, RMSE 154 ft; fits best +180 m (limit ±60); pixel trace 5% shorter than the section |

I-2088 A and B pass (r 0.987 and 0.978, RMSE 69 and 76 ft; each had been a foot over the limit).
Map 74 A passes (r 0.988, RMSE 73 ft, −30 m): it was 230 ft high because the
section is slanted on its sheet (its scales are 350 ft apart), and elevation
is now read between the two. Bulletin 841 C is a review on the same
correction (547 ft; r 0.89), though it still fits best at the −800 m limit
and the plate's "sections" may be columnar sections; with the offset rule it
fails again.

Fixed since the first version: Skyland A passes (vision trace, r 0.972);
Black Mountain A passes; C-97-A B passes (r 0.986, +30 m). With renders that
no longer depend on what was rendered before (LESSONS.md, "Rendering"), the
bent-line tracer reaches C′ on C-97-A C, which passes (r 0.993, +20 m, RMSE
160 ft), and OF-14-14 A passes (r 0.995, +40 m; it had fitted best at
−110 m). Laid at its own length, 470 m in on a line 870 m too long
(2026-12-08), OF-14-14 A fits at +10 m with r 0.997 and RMSE 104 ft (124).

## Wider than any one section

- **Was: no units on scans.** 18 passing or review sections had no map unit
  on any polygon: M-180's five vector sections, the eight Moab sections read
  from pixels, C-97-A's, and the three NCGS scanned quads. All have units
  now (legends read from the plate, labels by a vision model); how well is
  in DATA_QUALITY.md. M-169 A (39% of its area named) and Map 74 A (69%) are
  the weak ones.
- **Was: bodies cut short.** On 11 pixel-read sections the right axis reads
  deeper than the left, and the body was cut at the left axis's lowest read
  tick. The base now comes from the deeper axis: I-2088 A and B run to sea
  level (were cut at 1,000 ft), M-169 B to −14,000 ft.
