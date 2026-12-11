# Moab held-out baseline

The first run on maps the pipeline was never tuned on: 13 maps around Moab,
Utah (`areas/moab.json`, sources frozen in commit d1eb698), run once with the
code at f20acfb on 2026-12-06, before any change for them. Later fixes are
scored against this.

## Result

| | Sections |
|---|---|
| Printed on the 13 maps (counted by eye from the plates) | 33 |
| Found as sections | 18 real + 2 false (M-169) + 16 bogus folio strips |
| Pass | 1 (M-181 A: r 0.998, RMSE 30 ft, −10 m) |
| Review | 1 (M-180 A: r 0.743, −790 m; low relief) |
| Fail | 11 real, 16 bogus strips |
| Needs trace | 6 |

Yield on held-out maps: **1 pass and 1 review out of 33 printed sections**,
against 16 pass and 8 review out of 33 placed on the tuned areas. The pipeline
as it stood did not generalise; the failures below are mostly new kinds of
sheet, not bad luck.

## Per map

| Map | Kind | Printed | Found | Outcome |
|---|---|---|---|---|
| USGS I-2088 (1991) | scan, 2 plates; map of an irregular area | 4 (plate 2) | 4 + 2 bogus strips | A fails (+800 m), B fails (r 0.61, +660 m), C, D no trace |
| USGS Bulletin 841 (1933) | scan; map + structure-contour plate | 0 (only columnar sections) | 0 | correct |
| USGS Bulletin 863 (1935) | scan; sections on plate 3 | ~7 | 2 | one skipped (no letter), B fails (low relief) |
| USGS Bulletin 908 (1940) | scan; sections on plate 2 | 3 | 3 | all fail (r 0.15–0.30), traces by line length or labels |
| USGS Bulletin 951 (1946) | scan, 4 half-plates | ~4 | 0 | missed |
| USGS PP 508 (1965) | report only | 0 available | 0 | the plates aren't in the published PDF; not a valid test |
| UGS M-181 Moab (2002) | vector | 3 (A horizontal; B, C rotated 90°) | A + 1 bogus strip | **A passes**; B, C missed |
| UGS M-183 Fisher Towers (2002) | vector | 1 (rotated 90°) | 0 | missed |
| UGS M-171 Big Bend (1997) | scan | 2 (rotated 90°) | 9 bogus strips | missed |
| UGS M-169 Dewey (1996) | scan | 2 (B horizontal, A rotated) | B + 2 false "A" on the map page | B no trace; A missed |
| UGS M-240 Sagers Flat (2009) | mixed | 1 (rotated, on the map plate) | A + 1 bogus strip | A: no map face found around its line |
| UGS M-180 Moab 30′×60′ (2001) | mixed, 1:100k | 5 | 5 + 3 bogus strips | **A review**; B, C, D fail; E no trace |
| UGS Map 74 Arches NP (1985) | scan, 1:50k; irregular park area | 1 | 1 | fails (labels trace, +780 m) |

## Failure modes, by how many sections they cost

1. **Sections drawn rotated 90°.** UGS quads print long sections running up
   the plate (M-181 B and C, M-183 A, M-171 A and B, M-169 A, M-240 A): 7
   sections. The section reader only looks for sections drawn left to right.
2. **False folio detection.** "Structure section" wording on non-folio plates
   triggers the folio strip reader: 16 bogus strips on 5 maps (I-2088, M-181,
   M-171, M-240, M-180), all failing, plus wasted vision calls. Rotated
   sections look like folio strips to it.
3. **Section lines not found on the map.** 6 needs-trace plus most of the
   failures used a fallback trace (line length, letter positions), as on
   Black Mountain and Fruitland in the tuned areas.
4. **Maps of irregular areas.** The four Bulletins, I-2088 and Map 74 map a
   district or a park, not a quadrangle, so the map face isn't the NGMDB
   bounding box's rectangle and the face finder (which expects a quad of known
   size) places it wrong or not at all.
5. **Sections not found on old plates.** Bulletin 951 (all 4) and most of
   Bulletin 863.

## Cost

38 minutes for 13 maps (5–10 minutes each for large scans, which are OCR'd
at 300 dpi; 1–4 minutes for vector maps). 71 new vision-model calls: legend
reads and fault searches, many on the bogus strips.

## After the overnight fixes (2026-12-07)

Same 13 maps, same sources, rerun with the code at the commit that adds this
section. Every change was also scored on the 18 tuned maps.

| | Baseline | Now |
|---|---|---|
| Pass | 1 | 11 |
| Review | 1 | 7 |
| Fail | 11 real + 16 bogus strips | 4 real + 3 false (Bulletin 841) |
| Needs trace | 6 | 1 |

**18 of the 33 printed sections pass or need review** (baseline 2). On the
tuned maps the same code gives 19 pass, 10 review, 2 fail and 2 untraced
(before tonight: 16, 8, 3, 6).

| Map | Printed | Now |
|---|---|---|
| USGS I-2088 | 4 | A, B, C review (r 0.97–0.99, RMSE 82–152 ft); D no trace |
| USGS Bulletin 841 | 0 | 3 false sections from the rotated copies (columnar sections), all fail |
| USGS Bulletin 863 | ~7 | B fails (r −0.15, low relief); the rest not found |
| USGS Bulletin 908 | 3 | all fail (traces by line length or letter positions) |
| USGS Bulletin 951 | ~4 | none found |
| UGS M-181 | 3 | A, B, C pass |
| UGS M-183 | 1 | A passes |
| UGS M-171 | 2 | A review (r 0.972, −20 m, RMSE 82 ft); B review (r 0.967, +190 m) |
| UGS M-169 | 2 | A passes; B review (r 0.972; drawn ~200 ft above 3DEP) |
| UGS M-240 | 1 | A passes |
| UGS M-180 | 5 | A–E pass |
| UGS Map 74 | 1 | review (r 0.893 at −40 m, RMSE 281 ft): georeferenced from its labelled outline corners |

What fixed the failure modes above:

1. Rotated sections: every non-folio plate is also read turned 90° and 270°.
2. False folio strips: the strip reader runs only on Geologic Atlas folios.
3. Section lines not found: a vision model reads the end letters; the line
   between them is the straight line with the most ink, its ends followed
   with drift. Bent lines are followed as a track; a lone letter gets the
   line of the section's length leaving it.
4. Irregular areas: graticule labels set a face's corners (M-180) and a
   plate's scale and extent (I-2088, whose NGMDB bounds are the
   publication's); paired lon/lat labels at a stepped outline's corners
   georeference it as control points (Map 74, 6.8 km off before). Not yet:
   the Bulletins, gridded by township and range with few lat/lon labels.
5. Old plates: not addressed. Tesseract reads Bulletin 863's ticks as
   "$,000" and "40007"; reading axes with the vision model is the next step.

Also found: the Tesseract TSV parser lost every row after a word that is a
'"' (79 of 137 cached pages); fixed and all pages re-OCR'd.

Still failing on the tuned maps: Pisgah S2 (unchanged) and Bat Cave A (now
read at the right page scale from vision-read corner labels, but 450 ft
high); see FAILED_SECTIONS.md.

## After the review-queue work (2026-12-07, day)

Counts unchanged: 11 pass, 7 review, 7 fail (4 real, 3 false on Bulletin
841), 1 untraced. What moved inside them:

- Lettering joined to the land surface is taken off scanned sections: I-2088
  C RMSE 100 → 63 ft (a "BEND IN SECTION" marker had read as a tower), Map 74
  A r 0.893 → 0.931, M-171 A 82 → 80 ft, I-2088 A 81 → 79 ft and B 83 → 80 ft
  (limit 79: all three still review, by a foot).
- M-169 B is drawn at 1:37,500 ("reduced to 1:37,500" under it), which is now
  read: its vertical exaggeration is 1.01, not 0.65. It still sits 203 ft
  above 3DEP.
- None of the eight Moab sections read from pixels, nor M-180's five vector
  sections, has a unit on any polygon: 13 of Moab's 18 passing or review
  sections are positions without geology, and the release holds them out.

Per-section causes for everything not passing are in FAILED_SECTIONS.md.

Later the same day: M-180's legend is read (boxes from the PDF, type by the
vision model) and its five sections are 100% named, so 8 of Moab's 18
passing or review sections are without units, not 13. Bodies reach the
deeper axis's base on I-2088 A and B, M-169 A and B and M-171 A and B.

Units on scans (same day): every Moab section that passes or needs review now
has units, from a legend read off the scanned plate and labels read by the
vision model. Area named: I-2088 A, B, C 99, 99, 83%; M-171 A, B 76, 80%;
M-169 A, B 39, 71%; Map 74 A 69%. I-2088's three sections are in the public
release. Counts are unchanged (11 pass, 7 review, 7 fail, 1 untraced).

