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
