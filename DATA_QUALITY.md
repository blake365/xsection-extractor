# Release data quality

Known quality issues in the data `bsgx release` produces, as of 2026-12-07
(first written at commit 44ecb4d; remeasured after the Moab maps, the
review-queue work, units on scans, the Death Valley maps and the New Jersey
folios, at 1703de5).
**The release was rebuilt at d5db2d2, and again at 7455183 with the review
fields (all null so far), and the tables below have not been remeasured.** It now holds 55 public sections from 17 sources (21 pass, 34
review) and 87 from 37 in the local build. New in the public build: 11 more New
Jersey folio strips, 13 in all (their legends had read as 0 units because
the vision model's replies were usage-limit notices; NJNY_BASELINE.md,
"Correction"; Raritan S6 has no unit now and is out),
PP 287 A and B, PP 237 A, PP 454-J C and OF-64-108 C. Changed: sections on
SIM-3151, PP 413, I-2201, GM 193-NE, GM 202-NE and GM 202-NW are deeper,
because scales that count down from sea level without a sign are read now;
unit coverage fell on I-2201 A (95 to 74%) and PP 413 B (77 to 51%), where
the added depth is blank paper or unlabelled.

The tables were measured on the public release at 1703de5 (39 sections from twelve USGS sources: the 14
Asheville-area folio sections, two Raritan folio strips, I-2088, C-97-A, and
seven Death Valley sheets; `~/bsg-cross/release`) and, for other kinds of
sheet, on the local not-for-distribution build with everything in it (82
sections from 34 sources, `bsgx release --include-unverified
--include-unidentified`, `~/bsg-cross/release-local`). Reproduce the per-section numbers with:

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
| Raritan S4 | review | 0.734 | 54 | −110 | 1 | 10 | 0 | 7 (3) | 0 |
| Raritan S6 | pass | 0.956 | 14 | 60 | −5 | 2 | 0 | 0 (0) | 0 |
| I-2088 A | pass | 0.987 | 21 | −20 | 9 | 54 | 99 | 1 (9) | 2 |
| I-2088 B | pass | 0.978 | 23 | −10 | −1 | 70 | 99 | 1 (7) | 1 |
| I-2088 C | review | 0.995 | 19 | −210 | 8 | 54 | 84 | 16 (27) | 2 |
| C-97-A A | review | 0.960 | 107 | 50 | 88 | 8 | 100 | 0 (0) | 0 |
| C-97-A B | pass | 0.987 | 53 | −60 | 21 | 8 | 100 | 0 (0) | 0 |
| C-97-A C | pass | 0.993 | 49 | 20 | 24 | 8 | 90 | 10 (6) | 0 |
| I-2201 A | pass | 0.999 | 12 | 30 | 4 | 85 | 95 | 5 (20) | 6 |
| I-2201 B | pass | 0.992 | 31 | −20 | 9 | 77 | 76 | 24 (26) | 11 |
| OF-90-25 A | review | 0.953 | 74 | −30 | −11 | 58 | 0 | 5 (20) | 3 |
| OF-90-25 B | pass | 0.996 | 22 | −10 | −6 | 59 | 0 | 5 (19) | 10 |
| Bulletin 1181-L A | review | 0.898 | 56 | 130 | 39 | 12 | 74 | 26 (3) | 3 |
| Bulletin 1181-L B | review | 0.984 | 36 | 280 | 64 | 17 | 76 | 24 (5) | 7 |
| Bulletin 1181-L C | review | 0.989 | 22 | 190 | 47 | 11 | 79 | 21 (3) | 4 |
| Bulletin 1181-L D | review | 0.924 | 21 | −10 | 14 | 3 | 100 | 0 (0) | 7 |
| PP 413 A | review | 0.971 | 112 | −230 | 74 | 42 | 72 | 28 (23) | 8 |
| PP 413 B | review | 0.976 | 131 | 290 | 61 | 35 | 77 | 23 (17) | 8 |
| PP 413 C | review | 0.973 | 161 | 160 | 79 | 27 | 75 | 25 (21) | 4 |
| PP 454-J A | review | 0.915 | 101 | 70 | 94 | 33 | 36 | 64 (23) | 7 |
| SIM-3151 A | pass | 0.998 | 27 | −110 | 25 | 49 | 98 | 2 (2) | 3 |
| SIM-3151 B | review | 0.998 | 71 | −240 | 68 | 44 | 98 | 2 (2) | 10 |
| SIM-3151 C | review | 0.990 | 115 | 30 | 94 | 98 | 95 | 5 (3) | 11 |
| SIM-3151 D | review | 0.998 | 60 | 90 | −54 | 79 | 99 | 1 (1) | 9 |
| SIM-3151 E | review | 0.989 | 95 | 90 | 84 | 148 | 88 | 12 (2) | 24 |

OF-90-25's units have symbols read from the section (95% of its area) but no
names: its legend is an uncoloured correlation chart that isn't read.

The two Raritan strips are the same: symbols from labels on the strip (93%
and 100% of their area), no names, because the New Jersey folios' legends
aren't read (0 units from each of the three). Fourteen sections that pass or
need review are held out of the public build for having no unit on any
polygon, all from the New Jersey and New York set: the other thirteen
strips of folios 157, 161 and 191, and OF-90-467 A. The manifest lists them.

Named % is the share of polygon area whose unit has a name from the legend.
Bias is the mean of section elevation minus 3DEP. Faults are lines typed as
faults; every other boundary on these strips is "contact or fault, not
distinguished".

## Units on scanned sections

After the Moab work 18 of the sections that pass or need review had no map
unit on any polygon, and `bsgx release` holds such sections out
(`--include-unidentified` adds them; the manifest lists them). None of
those is held out now: M-180's legend is read (below), and scanned sections
are named from a legend read off the scan and labels read by a vision model.
(Fourteen from the New Jersey and New York set are held out, above: their
legends haven't been worked on.) Share of
section area with a named unit, in the local build:

| Section | Kind | Polygons (were) | Named % | How |
|---|---|---|---|---|
| I-2088 A, B, C | colour scan | 54, 70, 54 (172, 130, 91) | 99, 99, 84 | labels 81-92%, same colour as a labelled region 0-13% |
| C-97-A A, B, C | line scan, 1:100k | 8, 8, 8 | 100, 100, 90 | labels |
| M-171 A, B | colour scan | 128, 52 (138, 59) | 76, 80 | labels, colour |
| M-169 A, B | pale colour scan | 29, 31 | 39, 71 | labels, colour |
| Map 74 A | colour scan | 141 (145) | 69 | labels, colour |
| Black Mountain, Skyland, Fruitland A | line scans | 8, 10, 20 | 100, 88, 91 | labels |
| I-2201 A, B | colour scan | 85, 77 | 95, 76 | labels |
| PP 413 A, B, C | colour scan, 1:62,500 | 42, 35, 27 | 72, 77, 75 | labels, colour |
| Bulletin 1181-L A, B, C, D | colour scan, sections 1.7 to 3 in long | 12, 17, 11, 3 | 74, 76, 79, 100 | labels |
| PP 454-J A | colour scan, blurred | 33 | 36 | labels |
| OF-90-25 A, B | line scan | 58, 59 | 0 (95% with a symbol) | labels; legend not read |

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
In the public release they cover 0–64% of a section's area (PP 454-J A 64%,
Asheville S6 45%, Mount Mitchell S3 42%; median 8%). Each unlabelled fill colour becomes its own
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

The folio strips pass or nearly pass the shape test against 3DEP,
but they sit above the ground: bias median +48 m, positive on 11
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
itself: it did for 20 polygons of 1,642 in an earlier local build. Such a
polygon is now written to 0.01 m, or 0.001 m, whichever first leaves it
valid. Three polygons are still invalid in JSON: one each on SIM-3151 B and
D (public release) and M-181 C (local build). The GeoPackages store full
precision (1,375 section polygons in the public release, 2,541 in the local
build). GDAL's `validate_gpkg.py` was last run on the five GeoPackages of the
earlier public release, which passed; the seven new ones haven't been
checked.

### 8. Review sections are in the release

21 of the 39 released sections are `review`, not `pass`. Filter on
`QAStatus` where reliability matters.

A review section fits within 10 mm of map along its line and short of the
end of the ±800 m search (a flat profile, which fits as well anywhere,
excepted). Before that rule, three sections that fit only at
or near the end of the search were `review` (Bulletin 841 C, PP 413 D and,
in the local build, GMS-13 D); they fail now and are not released.
SIM-3151 C would have been a fourth, but its drawing, 1.9 km shorter than
its line, is now laid along the part of the line it covers
(`GeoreferenceMethod` ends `+part of line by elevation`) and fits at +30 m.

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
Renders are now the same every time, and `tools/recheck.py` on all 35 maps
gives the same records run after run.

A reply could also be no answer at all. Until d5db2d2 a usage-limit notice
from the model's service was cached like an answer and read as "nothing
found"; 263 such replies sat in the cache for two hours on 2026-12-07, all
for the New Jersey and New York maps. None of the other sets' replies were
affected (LESSONS.md, "Vision calls and the usage limit").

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
