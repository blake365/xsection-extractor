# Release data quality

Known quality issues in the data `bsgx release` produces, as of 2026-12-07
(first written at commit 44ecb4d; remeasured after the Moab maps, the
review-queue work and units on scans). Measured on the public release (20
sections from five USGS sources: the 14 folio sections, I-2088 A-C and C-97-A
A-C; `~/bsg-cross/release`) and, for other kinds of sheet, on the local
not-for-distribution build with everything in it (48 sections,
`bsgx release --include-unverified --include-unidentified`,
`~/bsg-cross/release-local`). Reproduce the per-section numbers with:

    uv run python tools/release_quality.py ~/bsg-cross/release

Related: `FAILED_SECTIONS.md` (sections that don't reach the release) and
`FAULT_DETECTION.md` (fault detection on scans and strips).

## Public release, per section

| Section | QA | r | RMSE m | Offset m | Bias m | Polygons | Named % | Unidentified % (units) | Faults |
|---|---|---|---|---|---|---|---|---|---|
| Asheville S1 | review | 0.896 | 58 | 20 | 26 | 14 | 96 | 4 (2) | 2 |
| Asheville S2 | review | 0.878 | 82 | 20 | −53 | 16 | 97 | 3 (3) | 0 |
| Asheville S3 | pass | 0.972 | 54 | −100 | 44 | 24 | 87 | 13 (7) | 0 |
| Asheville S4 | pass | 0.921 | 111 | −50 | 97 | 34 | 77 | 23 (12) | 0 |
| Asheville S5 | pass | 0.954 | 86 | 100 | −63 | 28 | 80 | 20 (13) | 0 |
| Asheville S6 | review | 0.886 | 401 | 0 | 399 | 10 | 55 | 45 (6) | 0 |
| Mount Mitchell S1 | pass | 0.977 | 79 | −170 | 43 | 29 | 79 | 21 (16) | 0 |
| Mount Mitchell S2 | review | 0.793 | 70 | −30 | 56 | 7 | 92 | 8 (3) | 0 |
| Mount Mitchell S3 | pass | 0.985 | 78 | 50 | 26 | 33 | 58 | 42 (19) | 0 |
| Mount Mitchell S4 | pass | 0.971 | 84 | 150 | 56 | 12 | 93 | 7 (6) | 0 |
| Mount Mitchell S5 | review | 0.858 | 87 | −50 | 48 | 6 | 98 | 2 (2) | 0 |
| Pisgah S1 | pass | 0.946 | 114 | −80 | 96 | 14 | 95 | 5 (4) | 0 |
| Pisgah S3 | pass | 0.993 | 81 | −200 | 64 | 25 | 80 | 20 (8) | 0 |
| Pisgah S4 | pass | 0.935 | 93 | −230 | 48 | 7 | 100 | 0 (0) | 0 |
| I-2088 A | review | 0.984 | 24 | 10 | 12 | 70 | 99 | 1 (9) | 2 |
| I-2088 B | review | 0.976 | 24 | −10 | 0 | 78 | 99 | 1 (8) | 1 |
| I-2088 C | review | 0.995 | 19 | −230 | 7 | 75 | 83 | 17 (34) | 4 |
| C-97-A A | review | 0.960 | 107 | 50 | 88 | 8 | 100 | 0 (0) | 0 |
| C-97-A B | pass | 0.986 | 56 | 30 | 22 | 8 | 100 | 0 (0) | 0 |
| C-97-A C | pass | 0.993 | 49 | 20 | 24 | 8 | 90 | 10 (6) | 0 |

Named % is the share of polygon area whose unit has a name from the legend.
Bias is the mean of section elevation minus 3DEP. Faults are lines typed as
faults; every other boundary on these strips is "contact or fault, not
distinguished".

## Units on scanned sections

After the Moab work 18 of the sections that pass or need review had no map
unit on any polygon, and `bsgx release` holds such sections out
(`--include-unidentified` adds them; the manifest lists them). None is held
out now: M-180's legend is read (below), and scanned sections are named from
a legend read off the scan and labels read by a vision model. Share of
section area with a named unit, in the local build:

| Section | Kind | Polygons (were) | Named % | How |
|---|---|---|---|---|
| I-2088 A, B, C | colour scan | 70, 78, 75 (172, 130, 91) | 99, 99, 83 | labels 77-88%, same colour as a labelled region 4-16% |
| C-97-A A, B, C | line scan, 1:100k | 8, 8, 8 | 100, 100, 90 | labels |
| M-171 A, B | colour scan | 128, 52 (138, 59) | 76, 80 | labels, colour |
| M-169 A, B | pale colour scan | 29, 31 | 39, 71 | labels, colour |
| Map 74 A | colour scan | 141 (145) | 69 | labels, colour |
| Skyland, Black Mountain, Fruitland A | line scans | 8, 10, 14 | 100, 88, 87 | labels |

How, and how far to trust it:

- The legend's boxes are found in the scan's pixels and a vision model reads
  the symbol and name at each, as on M-180. Ages come from a heading over the
  boxes or from parentheses after the name; UGS legends give neither, so
  M-169, M-171 and Map 74 units have names but no `Age`.
- Labels on a scanned section stand above the land surface or on leader
  lines. A label read by the vision model names a region within 0.35 in of
  it, the one whose colour is nearest the unit's legend swatch. Where the
  legend is on another sheet (I-2088) or is uncoloured (the NCGS quads,
  C-97-A), colour says little and the label goes to the nearest region. A
  label can therefore name a neighbour of its unit; individual labels aren't
  verified.
- Thin regions lying inside one other region (form lines, bedding traces) are
  merged into it. A thin dike or bed drawn inside one unit goes the same way.
- Still weak: M-169 A (39%: its pale colours merge in the segmentation, and
  one region spans several units), Map 74 A (bands of similar greens and
  yellows with few labels in its folded middle), M-171's Paradox salt (the
  legend box for IPp wasn't read, so its labels are dropped).
- The half-size NCGS scans read differently from one vision call to the next
  (a symbol came out `gms`, then `gr`); they are read at 200 dpi, which gave
  the fuller reading.

M-180's legend is boxes with exact fill colours but type that isn't text; a
vision model reads the symbol, name and age heading at each box (81 units),
and printed labels choose between legend units that share a colour. All five
sections are 100% named by area: 67-80% by `printed label and legend colour`
on A, B and C (labels read by Tesseract and a vision model), the rest by fill
colour. The lettering on that plate is drawn as filled outlines, and 515 of
the 637 polygons it had were letters; they are no longer taken as fills. The
other UGS vector quads (M-181, M-183, M-240) are 98-100% named, from their
legend fill colours.

## Issues, most serious first

### 1. Unit polygons depend on the clustering seed

Units on scans and folio strips are found by clustering colours (k-means).
Its seed is now fixed (OpenCV's random generator wasn't seeded before, so
results depended on what ran earlier in the process), which makes builds
repeatable. But the seed is an arbitrary choice, and the result swings with it.
The same three strips under seeds 0–4 (regions, % of area named):

| Strip | Seed 0 (released) | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| Asheville S1 | 14, 96% | 14, 96% | 23, 48% | 22, 45% | 15, 94% |
| Pisgah S3 | 25, 79% | 15, 99% | 15, 99% | 16, 99% | 21, 92% |
| Mount Mitchell S3 | 33, 58% | 31, 59% | 22, 72% | 30, 60% | 25, 66% |

Seed 0 happens to be good for Asheville S1 and poor for Pisgah S3. Named area,
unidentified units, raggedness (issue 3) and the contacts derived from polygon
edges all inherit this. Fix: cluster under several seeds and keep the result
that the strip's own labels agree with best (most area named, fewest
unidentified units), or replace k-means with a method that doesn't depend on
initialisation.

### 2. Unidentified units

Polygons with no unit get `MapUnit` `UNID1`, `UNID2`, … per fill colour.
In the public release they cover 0–45% of a section's area (Asheville S6 45%,
Mount Mitchell S3 42%; median 10%). Each unlabelled fill colour becomes its own
unit, and a strip's colours vary slightly, so one real unit can appear as
several: the folio GeoPackages hold 43 (Asheville), 46 (Mount Mitchell) and 12
(Pisgah) unidentified units. In the local build: GMS-13 D 74%, M-169 A 61%,
OF-97-04 57%, Map 74 31% (63 "units"), M-169 B 29%, M-171 A 24% (48 "units");
MS-36 fell from 24% to 3% when regions began taking a legend colour that one
swatch matches and no other does. Causes: no label was read inside the region (labels sit
above the surface over the unit they name, and thin units carry the label);
the region is a fragment from issue 1 or 3; thin units drawn as hatched bands
aren't regions of their own (`LESSONS.md`).

### 3. Ragged boundaries in patterned units

Patterns (dashes, squares, dots) are blurred before clustering, but in units
drawn with coarse patterns region edges follow the pattern, not the contact:
Pisgah S3 between 20 and 32 km is broken into irregular blobs inside the
Henderson granite. Raggedness (perimeter per square-root area, on paper) is
highest among folio strips for Pisgah S3 (38) and Mount Mitchell S3 (36),
against 16–30 for the rest; on scans in the local build it reaches 71
(OF-14-14) and 55 (MS-36), and 97 (M-171 A) and 184 (Map 74) on colour
scans; I-2088 A and B fell from 127 and 97 to 57 and 55 when their form lines
stopped being regions. The measure also grows with the number of units
(vector plates, whose edges are exact, range 13–45), so compare like with
like. Contacts on these sections are polygon edges, so they
are ragged too.

### 4. How units were named, and how far to trust it

`UnitAssignment` on each polygon says how its unit was decided. In the public
release, 55–100% of each strip's area was named from a label read by a vision
model; individual labels aren't verified. `adjacent colour` (a name borrowed
from a labelled polygon of nearly the same colour) covers up to 15% (Pisgah
S3), and 30% on OF-14-14 in the local build. The folio legends themselves
were read by a vision model (`LegendReader`); a second, full-resolution read
corrected the misreads found so far (Ꞓsh read as Ꞓsb), but a legend misread
would carry into every unit name on that map.

### 5. Vertical position: the folio strips sit high

Every released section passed or nearly passed the shape test against 3DEP,
but the folio strips sit above the ground: bias median +48 m, positive on 11
of 13 strips (Asheville S6 excluded), from −63 to +97 m. Asheville S6 is
+399 m: it has no sea-level rule at either end and Asheville's strips are drawn
to different depths, so its sea level is the body's end (it is in review).
`VerticalDatum` is "source sea level". Along the line, the best fits are up to
230 m from where the strip was placed (Pisgah S4; the pass limit at 1:125,000
is 312 m), and RMSE is 54–114 m (401 m for S6). `ExtractionErrorMeters` on
every line is the section's RMSE. Use the folio sections at their map scale:
1 mm on the map is 125 m.

### 6. Contacts and faults are not distinguished on folio strips

Every boundary on the folio strips is `contact or fault, not distinguished`
except the 2 faults on Asheville S1. The strips draw faults at contact weight;
a vision model finds faults where the legend has a fault symbol, with the
weaknesses in `FAULT_DETECTION.md`. It found none on the other 10 Asheville
and Mount Mitchell strips (recall there unmeasured); Pisgah's legend has no
fault symbol, so its strips aren't searched. Vector plates (local build) do distinguish them.

### 7. Polygons in the JSON records can be invalid

The JSON records round coordinates to 0.1 m, which can make a thin ring cross
itself: it did for 20 polygons of 1,642 in the local build and one in the
public release (I-2088 A). Fixed: such a polygon is now written to 0.01 m, or
0.001 m, whichever first leaves it valid; one polygon (M-181 C, local build)
is still invalid in JSON. The GeoPackages store full precision and all
section polygons there are valid (506 in the public release, 1,642 in the
local build); the five public GeoPackages pass GDAL's `validate_gpkg.py
--extra --warning-as-error`. Fix: validate after rounding (or
round less) in `release.py`.

### 8. Review sections are in the release

9 of the 20 released sections are `review`, not `pass` (Asheville S1, S2, S6;
Mount Mitchell S2, S5; I-2088 A, B, C; C-97-A A). Filter on `QAStatus` where
reliability matters.

### 9. Section letters can change between releases

GeMS letters (`CSA`, `CSB`, …) are given to the sections in a release, in
order: Pisgah S3 is `CSB` because S2 doesn't pass QA. If S2 passes later, S3
becomes `CSC`. Join on `SectionUID`.

### 10. Vision-model results are one cached sample

Strip labels, legends, section labels, section end letters and faults on
scans come from a vision model, whose replies are cached by image, prompt and
model. A build reuses them, so it is repeatable; a build without the cache,
or with a different model or prompt, asks again and can name units and find
faults differently (`FAULT_DETECTION.md` §4 shows fault counts changing
between two samples).

Until 2026-12-07 the images themselves weren't stable: a render's pixels
depended on what had been rendered before it (LESSONS.md, "Rendering"), so
adding a step could re-ask the model about an image it had already answered.
Renders are now the same every time, and `tools/recheck.py` on all 28 maps
gives the same records run after run.

### 11. Smaller issues

- **Overlaps and gaps.** Overlaps between polygons are resolved smallest
  first, which is right for units nested in a surrounding unit; where two
  outlines overlap by error, the smaller wins. Interior gaps (mostly depths
  the source left blank) are under 1% of section area.
- **Legend colours aren't strip colours.** `AreaFillRGB` in the DMU is the
  legend swatch; polygons' `FillRGB` is the colour on the strip. They often
  differ (the nearest swatch matched the polygon's own label in 39 of 72
  labelled regions): don't join on colour.
- **Unit links.** Macrostrat strat-name links come from a name search and are
  `close`; a name can return several units, all listed. Ages like "Age
  undetermined" get no age link.
- **DMU completeness.** No heading rows; `GeoMaterial` is empty; symbols read
  on a section but missing from the legend have no name (60% of OF-14-14's
  area in the local build: its bedrock units are described in the booklet,
  not on the plate).
- **3-D layers.** Polygons can extend a few metres past the section line's
  ends; their 3-D vertices land up to 8 m beyond the line's end there.
  Vertical sheets show as lines in a 2-D map view.

## Ranked fixes

1. Units on scans, the remainder: segmentation that separates pale units
   (M-169) and similar colours (Map 74); labels the legend lacks; ages for
   UGS legends, which print them only in the correlation chart.
2. Choose the clustering among several seeds by agreement with the labels
   (issue 1). Largest effect on named area, unidentified units and contacts.
3. Done: JSON polygons that cross themselves after rounding (issue 7).
4. Find the source of the folio strips' +48 m bias (issue 5): sea-level
   placement and the strips' line widths are the first suspects.
5. Fault detection fixes in `FAULT_DETECTION.md` (issue 6).
6. A hand-checked answer set for vision reads (legends, labels, faults), to
   score Sonnet against Opus and to check unit naming at all: PLAN.md,
   "Follow-ups".
7. A hand-checked set of unit names for a few strips, to measure how often the
   vision-read labels and legends are wrong (issue 4).
