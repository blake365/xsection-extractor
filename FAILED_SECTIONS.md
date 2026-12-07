# Failed sections

Why each section that fails QA fails, as of 2026-12-07 (after the overnight
work on the Moab held-out maps; the first version of this file, at 3f22d4a,
covered 11 failures). Moab's failures are in MOAB_BASELINE.md.
Numbers come from `bsgx status` and the records in
`~/bsg-cross/out/<ngmdb_id>/<sha16>/<label>.json`; each record has its QA plot
beside it. A rerun of `bsgx check` can make this stale; update it when the
failures change.

Of 33 sections, 19 pass, 9 need review, 2 have no trace and 3 fail. All
three failures are in the Asheville area.

QA recap (`check.py`): the section's land surface is compared with 3DEP along
its trace. A pass needs shape correlation r ≥ 0.97 (0.90 at 1:100k and
smaller), a best along-line offset within 2.5 mm of map (±60 m at 1:24k,
±312 m at 1:125k), and RMSE within 1 mm of map (410 ft at 1:125k) or 5% of the
relief. Review takes r ≥ 0.85, or low relief (under 0.25 in of paper: 500 ft
at 1:24k, 2,600 ft at 1:125k) with RMSE in limits.

| Section | r raw / at best offset | Best offset | RMSE | Bias | Relief | Cause |
|---|---|---|---|---|---|---|
| GMS-13 (87152) D | 0.00 / −0.02 | +780 m | 493 ft | −15 ft | 1,840 ft | Wrong trace |
| Bat Cave (55053) A | 0.82 / 0.84 | −90 m | 533 ft | +453 ft | 1,661 ft | Sits high; trace off the ridges? |
| Pisgah (2349) S2 | 0.78 / 0.79 | +670 m | 435 ft | +415 ft | 1,189 ft | Low relief, high, coarse |

## GMS-13 D: a wrong trace

A regional compilation with five sections stacked tight under the map, and a
text layer in a font with no Unicode map, so everything is OCR. Section A's
own ticks aren't read; it used to be framed on D's axis (now refused: another
section's labelled row sits between). D is found, but its trace is a dark-pixel
line between two OCR letters that is 1.28× shorter than the section. A
length check would catch it, but sections on a separate shrunken plate
legitimately differ in length from their line (M-169 B: 0.64), so one isn't
applied to these traces yet.

## Bat Cave A: read now, but 450 ft high

Its plate is a scan wrapped at half size; the face-size search put the page
at 0.36 (0.29 before the OCR fix) and the section lost its letter. Its corner
labels are too faint for Tesseract but a vision model reads them, which puts
the page at 0.50; the content rectangle had also taken in the section under
the map, so the face now comes from the labels (moved 6.7 in), snapped to
the skewed, faint neatline where that keeps the face's size. Shapes agree
(r 0.84) but the section sits 450 ft above 3DEP, more toward the east, the
same with any face tried. The drawing's ridges (3,650 ft at Marshall Ridge)
stand higher than any ground along the trace, so the trace may run beside
the ridges rather than over them.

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
Pisgah strip runs high: S1 +315, S3 +211, S4 +158 ft). Low relief would send it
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

| Section | Status | Why |
|---|---|---|
| Asheville (2316) S1 | review | r 0.896, just under 0.90; RMSE 192 ft; low relief (1,860 ft) |
| Asheville (2316) S2 | review | Printed upside down; r 0.878, RMSE 268 ft, low relief (1,778 ft) |
| Asheville (2316) S6 | review | No sea-level rule at either end, so it sits 1,309 ft high (RMSE 1,315 ft); r 0.886 keeps it in review. Asheville's strips are drawn to different depths (0.035–0.105 in below sea level), so none can be borrowed |
| Mount Mitchell (2325) S2 | review | Printed upside down; r 0.793, RMSE 230 ft, low relief (1,285 ft) |
| Mount Mitchell (2325) S5 | review | r 0.858, RMSE 286 ft, low relief (1,845 ft) |
| Cattle Creek OF-14-14 A | review | r 0.995, RMSE 126 ft, but fits best 70 m along the line (limit ±60). Plate 2 is printed at ~94% |
| GMS-14 A | review | 222 ft of relief: r 0.865 is weak evidence; RMSE 52 ft |
| Fruitland A | review | Vision-read trace; r 0.994, RMSE 107 ft (limit 5% of 1,342 ft relief), 96 ft low |
| C-97-A A | review | 1:100k scan; bent line followed as a track; r 0.963 at +450 m (limit ±250), 299 ft high |
| C-97-A C | needs trace | The polyline tracer doesn't reach C′ from C |
| Oteen E | needs trace | No E–E′ line found on the face |

Fixed since the first version: Skyland A passes (vision trace, r 0.971);
Black Mountain A passes; C-97-A B passes (r 0.986, −30 m).
