# Failed sections: earlier counts, and sections since fixed

Moved out of [`FAILED_SECTIONS.md`](../../FAILED_SECTIONS.md) on
2026-12-16, unchanged: the counts before 2026-12-13, and the diagnoses of
sections that have since stopped failing or begun to pass.
`FAILED_SECTIONS.md` keeps what still fails or sits in review.

## Counts before 2026-12-13

These followed "Of 817 records, 108 pass, 282 need review, 262 have no
trace and 165 fail (2026-12-13, ...)" in `FAILED_SECTIONS.md`:

Before that, 217 pass, 167 need review, 268 have no trace and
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
Great Smoky Mountains sets came in).

Under the table of counts by area there:

Three of these moved on a line a reviewer drew (2026-12-08): PP 413 D (Death
Valley) and PP 349-B B (Smokies) from fail to review, and Bulletin 908 B
(Moab) from no trace to fail. I-2088 C (Moab) and PP 287 A (New Jersey and
New York) went from review to pass when drawings were laid along their lines
at their own length.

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

## Fixed since 3f22d4a

| Was | Fix | Now |
|---|---|---|
| Strip ends ("Sea level" lettering, margins, the junction at a bend) read as land; on Asheville S3/S4 their low points also put sea level on the strip's outer edge, 2,400 ft out | Trim each strip at the near-vertical step where its surface meets the junk (`folio._section_extent`), before sea level and QA | Asheville S3, S4 pass; Asheville S2 review; Mount Mitchell S2 review |
| Two fragment readings inside passing strips (Pisgah S4, S6) | Trimming: they no longer form | Gone |
| Drawn below sea level, no rule at both ends (Asheville S1, S3: legs of bent sections) | One end's rule is enough, if it is at least 0.06 in clear of the body's end | Asheville S1 bias +1,091 → +86 ft; S3 pass |
| Low relief judged in feet (500 ft never applied at 1:125k) | Judged on paper, 0.25 in | Mount Mitchell S2, Asheville S6 review |

Pisgah S1 also went from review to pass on the trimming (r 0.896 → 0.946).

## Passes among the reviews

From "Not failing, not passing", Moab held-out:

| Section | Status | Why |
|---|---|---|
| I-2088 C | pass | Was a review (r 0.995, RMSE 63 ft, fitting best −230 m along the line, limit ±60): its line, from two letters, is 380 m longer than the drawing, which was stretched over it. Slid along the line at its own length (2026-12-08) it sits 280 m in: r 0.997, RMSE 50 ft at +10 m |
| I-2088 D | pass | Was a fail (r 0.73, 1,330 ft high): its "line" was its own end letters on plate 2, the section's length apart. Letters over a section's ends are no longer taken for a line (`vtrace.vision_trace`); the line found on the map gives r 0.998, RMSE 47 ft at −10 m |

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
