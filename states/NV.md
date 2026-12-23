# Nevada

USGS maps with a plate on the Publications Warehouse, added five at a time,
newest first (`tools/state.py`), the whole state before anything is fixed
(Blake, 2026-12-09), and more states before failures are assessed (Blake,
2026-12-19). Run from 2026-12-19, after Utah, with the pipeline as it was
at c96e7ce (v0.3.0) and the decision model on its own Workers AI token;
the whole state in one `state.py run` call (the background limit raised to
six hours). Every batch is a first run. Each map gets a line from the log
and the numbers; the check plots of every section placed were looked at,
the plates only where a result asked, and printed sections are not counted.

Nevada has 455 maps with sections, 253 from the USGS; 78 of those have a
listed plate, are the newest edition of their quadrangle and were not yet
in the pipeline. Eight Nevada maps were in the pipeline before.

**All 78 were run on 2026-12-19, in sixteen batches. 279 records:
23 pass, 91 are reviews, 88 fail and 77 have no line.** Twenty maps gave
no section. By placement alone 59 of 202 placed pass. **Three maps are
left not finished**, their checks having crashed on a strip at the page's
edge (I-2670, OF-84-684, OF-84-685; below); `release` holds them out.

The whole state was one `state.py run` call, and it reached the six hours
a background command may now take during batch 16: its three maps were
stopped partway. They, and the three maps that reached the recheck's
45-minute limit (PP 465, Bulletin 1010, PP 216), were checked again with
`RECHECK_MINUTES=120` (33 minutes, PP 465 the longest), so every number
here but the three crashed maps' is from a check that ran to its end.

| Maps of | Maps | Sections found | Pass | Review | Fail | No line |
|---|---|---|---|---|---|---|
| 2000 on | 12 | 38 | 4 | 4 | 13 | 17 |
| 1980 to 1999 | 31 | 71 | 6 | 34 | 21 | 10 |
| 1950 to 1979 | 29 | 123 | 10 | 45 | 48 | 20 |
| Before 1950 | 6 | 47 | 3 | 8 | 6 | 30 |

Against Utah (209 records, 32 pass, 77 of 176 placed passing by
placement), Nevada places fewer: its maps of mining districts at 1:6,000 to
1:12,000, its 3-D geothermal maps and its Yucca Mountain and Test Site maps
account for most of what has no line or is not placed. Its born-digital
maps did worse than Utah's: two of the 3-D maps have no map face, one
reads metres as feet, and I-2680's strokes are not its lines.

## Batches

| | Maps | Sections found | Pass | Review | Fail | No line |
|---|---|---|---|---|---|---|
| Batch 1 (2014 to 2023) | 5 | 21 | 2 | 0 | 5 | 14 |
| Batch 2 (2002 to 2007) | 5 | 7 | 1 | 3 | 0 | 3 |
| Batch 3 (1999 to 2000) | 5 | 27 | 2 | 9 | 14 | 2 |
| Batch 4 (1998 to 1999) | 5 | 14 | 1 | 8 | 1 | 4 |
| Batch 5 (1996 to 1998) | 5 | 4 | 1 | 1 | 2 | 0 |
| Batch 6 (1992 to 1995) | 5 | 7 | 1 | 4 | 1 | 1 |
| Batch 7 (1985 to 1992) | 5 | 18 | 2 | 11 | 5 | 0 |
| Batch 8 (1984) | 5 | 6 | 0 | 1 | 5 | 0 |
| Batch 9 (1976 to 1984) | 5 | 10 | 2 | 4 | 1 | 3 |
| Batch 10 (1969 to 1975) | 5 | 8 | 0 | 5 | 2 | 1 |
| Batch 11 (1965 to 1969) | 5 | 20 | 0 | 7 | 4 | 9 |
| Batch 12 (1964 to 1965) | 5 | 27 | 0 | 9 | 18 | 0 |
| Batch 13 (1962 to 1964) | 5 | 21 | 7 | 11 | 2 | 1 |
| Batch 14 (1956 to 1959) | 5 | 25 | 1 | 10 | 13 | 1 |
| Batch 15 (1928 to 1954) | 5 | 52 | 2 | 2 | 13 | 35 |
| Batch 16 (1910 to 1924) | 3 | 12 | 1 | 6 | 2 | 3 |
| **All** | 78 | 279 | 23 | 91 | 88 | 77 |

## What a batch costs

Vision calls are the model's replies added to the cache; the decision
model's are counted apart.

| | Files | Download | Check, five at once | Vision calls |
|---|---|---|---|---|
| Batch 1 | 6 | 122 MB | 8.8 min, the largest check 4.2 GB | 289 |
| Batch 2 | 6 | 71 MB | 6.5 min | 100 |
| Batch 3 | 6 | 79 MB | 26.6 min, most of it GQ-1775's fourteen sections | 264 |
| Batch 4 | 8 | 96 MB | 24.4 min | 389 |
| Batch 5 | 7 | 31 MB | 7.6 min | 293 |
| Batch 6 | 5 | 37 MB | 5.7 min | 179 |
| Batch 7 | 13 | 229 MB | 40.7 min, most of it PP 1267 (40 min) | 456 |
| Batch 8 | 11 | 44 MB | 18.9 min | 419 |
| Batch 9 | 17 | 789 MB, PP 931's plates 626 MB | 37.3 min | 444 |
| Batch 10 | 9 | 38 MB | 7.2 min | 346 |
| Batch 11 | 26 | 2,778 MB, PP 459-B's plates 2,456 MB | 35.1 min | 677 |
| Batch 12 | 24 | 308 MB | 46.0 min, PP 465 to the recheck's 45-minute limit | 495 |
| Batch 13 | 27 | 84 MB | 21.3 min | 437 |
| Batch 14 | 11 | 367 MB | 18.4 min | 450 |
| Batch 15 | 56 | 116 MB | 48.5 min, two maps to the 45-minute limit | 1,247 |
| Batch 16 | 7 | 73 MB | stopped by the six-hour limit; not recorded | not recorded |
| Checked again (six maps) | | | 33 min | not recorded |
| **All** | 239 | 5,262 MB | about 6½ hours | over 6,485 |

## Batch 1 (2026-12-19): 2014 to 2023

Three of the five are three-dimensional geologic maps of geothermal areas
(Siler and others): a sheet of sections, oblique views of a block model
and plan views at depth, with no flat map face. On two no line was found
at all; on the third (Brady) the lines were found but the heights read in
the wrong unit.

| Map | Files | What happened |
|---|---|---|
| SIM-3498 (2023), southeastern Gabbs Valley geothermal area, 3-D, 1:125,000 | 1 | U to Z, no line on any plate: the sheet has the block model and plan views at depth, no map face. *2026-12-22: their lines are on a small plan with a UTM grid (`NO_LINES.md`).* |
| SIM-3469 (2021), Brady geothermal area, 3-D, 1:20,600 | 2 | **W, X, Y and Z fail with the shape right and their tops near 1,250 on a ground of 4,600 to 5,000 ft**: an axis in metres read as feet, by the look of it (1,250 m is 4,100 ft; not checked on the plate). U, at 4,200, 604 ft under the ground and 640 m along. 98% named. *2026-12-22: read in metres now, they fail for their lines, which were taken off the oblique view of the 3-D model. Their own are on the small plan headed Surface, with a UTM grid; on it U, W, X and Y fit at r 0.99 (`FAILED_SECTIONS.md`).* |
| SIM-3448 (2020), Spirit Mountain SE quadrangle, surficial, 1:24,000 | 1 | **A and B pass** (r 0.999, 0.994, RMSE 16 and 14 ft) on vector strokes. |
| SIM-3437 (2019), southern Carson Sink, 3-D, 1:75,500 | 1 | A to E, no line: as SIM-3498, a block model and no map face. |
| OF-2013-1267-B (2014), thermal springs of Black Canyon, 1:35,000 | 1 | A to D, no line found on the small map in the plate's corner. *2026-12-22: the lines are plain there, in red; the map is at 1:350,000, not 1:35,000 (`NO_LINES.md`).* |

## Batch 2 (2026-12-19): 2002 to 2007

Born-digital 30′ × 60′ and quadrangle maps. The placed sections all fit
their shape; the reviews are for how far along or how high.

| Map | Files | What happened |
|---|---|---|
| SIM-2904 (2007), Pahranagat Range 30′ × 60′, 1:100,000 | 1 | **A passes** (r 0.984, 190 m along), all named. B a review, 688 ft above the ground (r 0.959). |
| SIM-2957 (2007), Oasis Valley spring-discharge area, 1:50,000 | 1 | A and B reviews, 170 and 390 m along (r 0.984, 0.980), 99% named. |
| SIM-2892 (2006), Vigo NE quadrangle, 1:24,000 | 1 | Nothing found. |
| SIM-2814 (2005), Las Vegas 30′ × 60′, geologic and geophysical, 1:100,000 | 1 | B and C have no line: B's plate placed by its labels at 1:31,680 made the line 0.30 of the section's length. |
| I-2668 (2002), Izzenhood Spring quadrangle, 1:24,000 | 1 | A has no line. |

## Batch 3 (2026-12-19): 1999 to 2000

| Map | Files | What happened |
|---|---|---|
| I-2680 (2000), Corcoran Canyon quadrangle, 1:24,000 | 1 | **A to H all fail**, six of them at the end of the search, their tops in no relation to the ground (E's line 0.1 km long): lines taken from vector strokes that are not the section lines, by the look of it. *2026-12-22: they are the section lines. The page is stored turned, and all eight fit at r 0.996 to 1.000 when moved together by 167 mm (`FAILED_SECTIONS.md`).* |
| I-2691 (2000), Alligator Ridge area, 1:24,000 | 1 | **A passes** (r 0.996). B a review (r 0.998): Pe, 19% of it, not in the legend read. |
| I-2670 (1999), Jefferson quadrangle, 1:24,000 | 1 (35 pages) | **The check crashed**: reading the margin letters of a map face at the page's edge, an empty strip was cut and could not be written as a picture (`vtrace.py:317`, MuPDF "Invalid bandwriter header dimensions"). Left marked not finished; the one record written (I, no line) is held out. |
| GQ-1775 (1999), Manhattan quadrangle, 1:24,000 | 1 | Fourteen sections. **I passes** (r 0.990); A to D, H, J and L placed (r 0.962 to 0.999) and reviews, most for 64 to 74% named; E, G, K, M and N fail along the line or with r 0.41 to 0.72; F has no line. *2026-12-22: the five fails' lines lie on the map's edges, taken from the one letter read in the margin; A, a review, is on the north edge too (`FAILED_SECTIONS.md`).* |
| OF-99-34 (1999), Hart Peak quadrangle, California and Nevada, 1:24,000 | 1 | A placed (r 0.998) and a review, 63% named. B fails at the end of the search. |

## Batch 4 (2026-12-19): 1998 to 1999

| Map | Files | What happened |
|---|---|---|
| OF-99-533-B (1999), Oasis Valley basin, 1:62,500 | 1 | Nothing found. |
| GQ-1801 (1998), Belmont West quadrangle, 1:24,000 | 1 | **A passes** (r 0.994) on a line bent from its letters. D to H and J placed (r 0.950 to 0.993) and reviews: colours against names, 46 to 51% named (E, F), 23% (J). **I's heights read at 15,000 to 23,000 ft**, 15,756 ft above the ground, "drawn 0.30 times exaggerated". B has no line: a line of its length fitted (r 0.99), but C and C′ were read at its ends. No C recorded. |
| I-2601 (1998), central block area, Yucca Mountain, 1:6,000 | 2 (plate and preview) | Not georeferenced: no map face or graticule that fits at 1:6,000; three sections found and not kept. |
| I-2627 (1998), Yucca Mountain area, bedrock, 1:24,000 | 1 | A, B and C have no line on any plate. *2026-12-22: the PDF page is stored turned. With the turn taken out A and B pass, C is a review (`NO_LINES.md`; not built).* |
| OF-98-470 (1998), Hart Peak quadrangle, California and Nevada, 1:24,000 | 1 | A and B, grey drawings, placed (r 0.911 and 0.990) and reviews: A 180 m along, two peaks on its line not in the drawing; B 123 ft above. The quadrangle's other number, OF-99-34, is in batch 3; both are run. |

## Batch 5 (2026-12-19): 1996 to 1998

Yucca Mountain and Nevada Test Site maps at 1:6,000 and 1:12,000, two of
which could not be placed.

| Map | Files | What happened |
|---|---|---|
| OF-98-530 (1998), pre-construction section along the cross drift, Yucca Mountain, 1:6,000 | 1 | Nothing found: a section along a tunnel. |
| GQ-1770 (1997), Riverside quadrangle, 1:24,000 | 1 | **A passes** (r 0.995, RMSE 22 ft) on a vector stroke. |
| OF-97-697 (1997), Mine Mountain area, Nevada Test Site, 1:12,000 | 2 | Grey drawings, nothing named. C placed (r 0.924) and a review; A fails 310 m along (a peak of the ground missing from it); B fails, its top flat under two hills. *2026-12-22: the catalogue's bounds are not the map's, so all three are some 30 mm out, and the drawing read as B is the left part of A (`FAILED_SECTIONS.md`).* |
| OF-97-783 (1997), Paintbrush Canyon area, Yucca Mountain, 1:6,000 | 2 | Not georeferenced: no map face or graticule that fits at 1:6,000. |
| OF-96-26 (1996), Paleozoic rocks, Wildcat Wash SE quadrangle, 1:24,000 | 1 | Nothing found. |

## Batch 6 (2026-12-19): 1992 to 1995

| Map | Files | What happened |
|---|---|---|
| OF-95-550 (1995), Coyote Spring quadrangle, 1:24,000 | 1 | Nothing found. |
| GQ-1710 (1994), La Plata Canyon quadrangle, 1:24,000 | 1 | **A passes** (r 0.979), 99% named. |
| OF-93-519 (1993), northern Simpson Park Mountains, 1:24,000 | 1 | A and B placed (r 0.991, 0.992) and reviews: 26 and 24% named, a large blank body in the middle of each. |
| OF-92-177 (1992), Blue Diamond SE quadrangle, bedrock, 1:24,000 | 1 | A a review (r 0.955), 186 ft under the ground; a pale drawing, 41% named. |
| OF-92-363 (1992), Blue Diamond NE quadrangle, bedrock, 1:24,000 | 1 | A a review (r 0.986), 68 ft under. B fails 550 m along. C has no line. |

## Batch 7 (2026-12-19): 1985 to 1992

| Map | Files | What happened |
|---|---|---|
| OF-92-681 (1992), Paleozoic rocks, Arrow Canyon quadrangle, 1:24,000 | 1 | Nothing found. |
| OF-89-561 (1989), Trident Peak SE quadrangle, 1:24,000 | 2 | **A passes** (r 1.000), a grey drawing 85% named. B a review 70 m along (r 0.997), 73% named. |
| PP 1471 (1988), ash-flow megabreccias, Manhattan and Mount Jefferson calderas, 1:24,000 | 5 | Eight sections, all placed but A. B, E, H and I placed by the ground (r 0.989 to 0.999) and reviews for the geology: 14 to 23% named, the megabreccia bodies not named. C, F and G reviews. A fails at the end of the search. No D recorded. |
| OF-86-438 (1986), Black Hills quadrangle, bedrock, 1:24,000 | 1 | Nothing found. |
| PP 1267 (1985), Carlin gold deposit, 1:12,000 | 6 | **Two sets of A to D on two plates.** One set fits its lines: **B passes** (r 0.992), A, C and D reviews (r 0.872 to 0.980), all named. The other set, drawn at another scale or of other lines by the look of it, fails at −800 m on the same lines, 340 to 1,555 ft above the ground. 40 minutes. *2026-12-22: the other set is on plate 6, a plan of the pit at 1:1,800 on a mine grid, which was given the quadrangle's bounds (`FAILED_SECTIONS.md`).* |

## Batch 8 (2026-12-19): 1984

Yucca Mountain again, and the four quarters of the Mountain City
quadrangle, two of whose checks stopped with an error.

| Map | Files | What happened |
|---|---|---|
| OF-84-494 (1984), Yucca Mountain, 1:12,000 | 4 | **A, B, D and E fail with their tops near 1,400 on a ground of 3,500 to 5,000 ft**, the shape right where the ground has relief (B r 0.983): heights in metres read as feet again, by the look of it (1,400 m is 4,600 ft), as on SIM-3469. White line drawings. No C recorded. |
| OF-84-644 (1984), SE quarter of the Mountain City quadrangle, 1:20,000 | 2 | A placed (r 0.955) and a review: a line drawing, 2% named. B fails: its top not followed, cut across the drawing in straight runs. |
| OF-84-684 (1984), NE quarter of the Mountain City quadrangle, 1:24,000 | 2 | **The check stopped with an error**: Tesseract exited with status 1 on the strip read under a section for a printed scale (`check.printed_section_scale`, `labels.py:100`), a strip that runs off the page, by the look of it. No record; not finished. |
| OF-84-685 (1984), NW quarter of the Mountain City quadrangle, 1:24,000 | 2 | **The same error.** No record; not finished. |
| OF-84-686 (1984), SW quarter of the Mountain City quadrangle, 1:24,000 | 1 | Nothing found. |

## Batch 9 (2026-12-19): 1976 to 1984

| Map | Files | What happened |
|---|---|---|
| OF-84-792 (1984), geologic studies of a potential nuclear waste site, 1:48,000 | 5 | A, B and C have no line: their plate placed by its graticule at 1:500,000 makes each line ten times its section's length; not taken. |
| OF-81-710 (1981), southern Monte Cristo Range, 1:24,000 | 3 | A a review on low relief (r 0.607 at 70 m along; a spike at its end); C fails 130 m along. Grey drawings, A 98% named in one unit. No B recorded. |
| OF-81-832 (1981), Vista and Steamboat quadrangles, 1:24,000 | 3 | Nothing found. |
| PP 798-C (1978), west ore body and skarns, 1:2,400 | 2 | Not georeferenced at 1:2,400: no map face or graticule that fits. |
| PP 931 (1976), northern Toquima Range, 1:62,500 | 6 | **B and E pass** (r 0.973, 0.986), 94 to 100% named. A placed (r 0.987) and a review, 28% named; C and D reviews for RMSE 205 and 257 ft. Its plates 626 MB. |

## Batch 10 (2026-12-19): 1969 to 1975

| Map | Files | What happened |
|---|---|---|
| PP 798-B (1975), Copper Canyon porphyry copper deposit, 1:4,800 | 2 | A fails (r 0.254): grey boxes above the drawing taken for its top. |
| PP 651 (1971), northern Nellis Air Force Base range, 1:125,000 | 3 | **C is a review at the end of the search with r 0.59**, as Utah's WSP 1836 D. A has no line. No B recorded. |
| PP 668 (1971), north and northeast of the Nevada Test Site, 1:48,000 | 2 | A and B placed (r 0.995, 0.992) and reviews: 2 and 17% named, the pale body under them not named. |
| OF-70-357 (1970), Oreana tungsten mine, 1:1,200 | 2 | Not georeferenced at 1:1,200. |
| OF-69-309 (1969), gravity of area 12, Nevada Test Site, 1:24,140 | 2 | A and B placed (r 0.992, 0.915) and reviews: grey drawings, A's first 1.4 km a box above the ground. C fails at the end of the search. |

## Batch 11 (2026-12-19): 1965 to 1969

| Map | Files | What happened |
|---|---|---|
| OF-69-315 (1969), Buckhorn mine area, 1:4,800 | 2 | Nothing found. |
| OF-68-342 (1968), Circle Creek Rhyolite, schematic section, 1:48,000 | 1 | Nothing found: the section is schematic. |
| PP 458-C (1968), Steamboat Springs thermal system, 1:9,000 | 8 | A, E and F have no line; **E and F were offered lines that fit (r 0.98) but 180 and 390 m along**, past what a line of its length is let off by. |
| Bulletin 1175 (1965), Cortez quadrangle, 1:62,500 | 6 | Eleven records. B and F placed (r 0.963, 0.991) and reviews. W, X and Y placed (r 0.907 to 0.981) and reviews: line drawings of the gravity sections, nothing named. A and E fail at the end of the search; **C is two drawings stacked in one frame**, its top 1,400 ft under the ground; **Z's top is its frame's**, 3,152 ft above. A on another sheet and D have no line. *2026-12-22: C's three ticks come from three drawings one under the other; A's right axis is B's; Z's top is the line marked FLIGHT LEVEL (`FAILED_SECTIONS.md`).* |
| PP 459-B (1965), ore deposits of the Antler Peak quadrangle, 1:62,500 | 7 (2,456 MB) | A and B placed (r 0.988, 0.945) and reviews: pale drawings, 65 and 81% named. The same letters on other plates, and D and E, have no line. |

## Batch 12 (2026-12-19): 1964 to 1965

| Map | Files | What happened |
|---|---|---|
| PP 465 (1965), northern Shoshone Range, 1:31,680 | 9 | Stopped at the recheck's 45-minute limit; checked again to its end (33 minutes). **Twenty-one records for A to N over its plates.** The long sections A to N, 25 to 30 km, fit their shapes (G r 0.994, H r 0.993, K r 0.996) but most 220 to 530 m along: I, K and L reviews, F, G and H fail for it, the map placed some 400 m off by the look of it. D a review. **Short sections lettered A to E on another plate** fail on the long ones' lines, as PP 1267's second set. *2026-12-22: F, M and N fail where the surface climbs faults drawn above the ground, H and J because their lines start short of the letters at the map's edge, and G's lies on plate 6's fault diagram, 17 mm too far east. A to E of the other plate belong on that plate's own map (`FAILED_SECTIONS.md`).* |
| Bulletin 1141-M (1964), Jarbidge quadrangle, Nevada–Idaho, 1:62,500 | 3 | A and B placed (r 0.982) and reviews: A's line from its margin letters, colours against names on 45%; B 154 ft under the ground, 65% named. |
| Bulletin 1179 (1964), Frenchie Creek quadrangle, 1:62,500 | 6 | A and C placed (r 0.967, 0.987) and reviews; B fails (r 0.748, a spike down into it); D fails at the end of the search, its top stepped along label boxes. QTh read in Qoa's colour on all of B and most of C. |
| PP 401 (1964), Lake Lahontan, southern Carson Desert, 1:48,000 | 3 | Nothing found. 12 minutes. |
| PP 469 (1964), Cambrian rocks of the Pioche district, 1:153,800 | 3 | Nothing found. |

## Batch 13 (2026-12-19): 1962 to 1964

The state's best batch: coloured scans of mining districts and ranges at
1:12,000 to 1:125,000, placed close and named.

| Map | Files | What happened |
|---|---|---|
| WSP 1754 (1964), valley of the Humboldt River, hydrogeology, 1:62,500 | 6 | Nothing found. |
| Bulletin 1141-D (1963), Jackson Mountains, 1:125,000 | 6 | **A, C, E and F pass** (r 0.994 to 0.997), 96 to 100% named. B placed (r 0.998) and a review, 72% named. D has no line. |
| Bulletin 1162-B (1963), Railroad mining district, 1:12,000 | 5 | A, B and D placed (r 0.981 to 0.998) and reviews: 9 to 20% named. No C recorded. |
| PP 382-A (1963), Rainier and USGS tunnel areas, Nevada Test Site, 1:6,000 | 5 | **A on one plate fits (r 0.999, RMSE 17 ft) but 100 m along, and fails** for it at 1:6,000. A on another plate, a white drawing of the tunnel, fails 567 ft under the ground. B a review (r 0.952). |
| PP 406 (1962), Eureka mining district, 1:12,000 | 6 | **B, C and F pass** (r 0.996 to 0.998). A, D, E, G, H and I placed (r 0.986 to 0.998) and reviews: A, G, H and I for how far along or how high at 1:12,000 (20 to 50 m), D and E for the geology. |

## Batch 14 (2026-12-19): 1956 to 1959

| Map | Files | What happened |
|---|---|---|
| OF-59-90 (1959), Eureka mining district, 1:12,000 | 2 | **Eight of nine placed as closely as any in the state** (r 0.988 to 0.999, RMSE 17 to 83 ft), but the drawings are one flat fill: A to E, G and H reviews, 0 to 7% named. **F passes, 99.6% named, the same flat fill** (named by one legend colour, by the look of it): a pass to doubt. I fails at the end of the search. The older map of PP 406's district (batch 13). |
| PP 322 (1959), Union district, Shoshone Mountains, 1:24,000 | 3 | **A to F all fail, five of them 460 to 750 m the same way along**, the shapes right (D r 0.994, F r 0.990): the map placed some 600 m off, by the look of it. No legend read. |
| Bulletin 1046-I (1958), Majuba Hill, 1:12,000 | 3 | A fails 460 m along; A on another plate has no line. No legend read. |
| MF-136 (1958), Pioche Hills, 1:12,000 | 1 | **A to E fail**: grey drawings whose tops run along their frames and boxes (A and D jump to 6,300 and back to 4,000). |
| Bulletin 1042-C (1956), Virginia City quadrangle, 1:62,500 | 2 | A, B and C placed (r 0.965 to 0.996) and reviews: A and B 120 to 130 m along and some 200 ft above the ground, C for the geology. |

## Batch 15 (2026-12-19): 1928 to 1954

Two of its maps, Bulletin 1010 and PP 216, reached the recheck's 45-minute
limit and are checked again below; their lines here are as they stood.

| Map | Files | What happened |
|---|---|---|
| Bulletin 1010 (1954), lead and zinc deposits of Goodsprings (Yellow Pine) district, 1:15,840 | many | Stopped at the 45-minute limit; checked again to its end (10 minutes). **Seventeen records, none placed**: nine fail along the line, eight have no line. The drawings are thin flat slabs 100 to 500 ft thick whose tops sit flat over the ground's relief: not sections to the land surface, by the look of them. *2026-12-22: A and C of plate 5 and A of plates 19, 22 and 23 are laid on the map of another mine, the Argentena; that mine's own plan, 400 m wide, was stretched over the whole district (`FAILED_SECTIONS.md`).* |
| OF-51-89 (1951), tungsten deposits of the Tem Piute district, 1:12,150 | 2 | Nothing found. |
| PP 216 (1949), Hawthorne and Tonopah quadrangles, 1:250,000 | many | Stopped at the 45-minute limit; checked again to its end (21 minutes). **Twenty-nine records for A to H over its plates**: one A a review at the end of the search (r 0.916, 830 ft above), one A and two C fail, twenty-five have no line. |
| PP 162 (1931), Goodsprings quadrangle, 1:62,500 | 3 | **C and E pass** (r 0.998, 0.993), 93% named. I a review 270 m along (r 0.917), 472 ft under the ground; A fails at the end of the search; G has no line. |
| Bulletin 798 (1928), Muddy Mountains, 1:250,000 | 2 | Nothing found. |

## Batch 16 (2026-12-19): 1910 to 1924

The state's last three maps, stopped by the six-hour limit and checked
again to their end.

| Map | Files | What happened |
|---|---|---|
| Bulletin 723 (1924), Manhattan district, 1:24,000 | 2 | **D passes** (r 0.999), 99% named. A, B and C placed (r 0.978 to 0.997) and reviews: 33 to 92% named, A for the geology's other tests. |
| PP 96 (1917), Ely, 1:30,000 | 3 | A fails, its top along the frame at 8,500 ft; B fails (r 0.844). C and D have no line. |
| Bulletin 407 (1910), Bullfrog district, 1:24,000 | 2 | A and B placed (r 0.990, 0.980) and reviews: 15 and 10% named. D a review (r 0.990), 45% named. C has no line. |

## Seen and not fixed

- **Three-dimensional geologic maps** (SIM-3498, SIM-3437, SIM-3469): the
  section lines are on oblique views and plan slices, not a map face.
- **Heights perhaps in metres read as feet**: SIM-3469 (four) and
  OF-84-494 (four), all failing with the shape right.
  **Fixed 2026-12-20** (PLAN.md): read in metres where they read 3.1 to
  3.45 times exaggerated and the ground fits clearly better. OF-84-494 A
  and D are reviews (A passing on placement, r 0.999, RMSE 47 ft), B fails
  230 m along (RMSE 26 ft), E fails on its line. SIM-3469 W to Z are in
  metres and still fail some 700 ft low: they are slices of its 3-D model,
  flat-topped at about 1,250 m, not the land surface.
- **Checks that crash on a strip at the page's edge**: I-2670 (margin
  letters: an empty strip to picture, `vtrace.py:317`), OF-84-684 and
  OF-84-685 (the strip under a section read for a printed scale:
  Tesseract exits 1, uncaught, `labels.py:100`). Three maps not finished.
  **Fixed 2026-12-20** (PLAN.md): a margin strip off the page is not
  asked; Tesseract's error was "Image too large" (a strip 32,817 px long
  under an 80-inch section), and such a crop is read coarser. All three
  run to their end: I-2670 16 records (1 review, 10 fail, 5 no line, its
  fails on lines from vector strokes or far along), OF-84-684 F and G and
  OF-84-685 D with no line. *2026-12-22: I-2670's page is stored turned; with
  the turn taken out ten of its sixteen pass (`NO_LINES.md`; not built).*
- **Vector strokes taken for section lines** that are not: I-2680, eight
  sections, all failing.
- **A plate and its preview read as two plates** again (I-2601), as in
  Oregon and Utah.
- **Reviews with a weak fit at the end of the search**: PP 651 C (r 0.59,
  +800 m), as Utah's WSP 1836 D and F.
- **Maps at 1:6,000 and larger not placed** (I-2601, OF-97-783, PP 798-C at
  1:2,400, OF-70-357 at 1:1,200): sections found on
  plates with no map face or graticule that fits at that scale.
- **Two drawings of one letter on two plates, read on one line**: PP 1267's
  second A to D (a mine-scale set, by the look of it) and PP 465's short A
  to E fail on the long set's lines.
- **Two drawings stacked in one frame** (Bulletin 1175 C), and **a frame's
  top taken for the land** (Bulletin 1175 Z, PP 798-B A, OF-69-309 A), as in
  Utah.
- **A map placed off by one shift**: PP 322 (five sections 460 to 750 m
  along the same way) and PP 465 (220 to 530 m), the shapes right.
- **Maps longer than the recheck's 45 minutes** (PP 465, Bulletin 1010,
  PP 216) and **a state longer than six hours** in one call: run a state in
  two or three calls.
- **A flat one-colour drawing that passes** for being named by that colour:
  OF-59-90 F (its eight siblings, the same fill, are 0 to 7% named).
- **Maps with no section, sorted by eye (2026-12-20, PLAN.md)**: of 23,
  10 have sections drawn and missed (PP 401 plate 8, SIM-2892, OF-99-533-B,
  OF-92-681, OF-96-26, OF-84-686, OF-51-89, Bulletin 798, WSP 1754,
  OF-68-342); 2 have a frame whose letters were not read (OF-86-438) or are
  not printed (OF-98-530); 4 have none to find; 4 are plans that cannot be
  georeferenced. The vision model boxes the missed drawings; their
  vertical scales are not read (ticks every 20 ft, labels in kilometres,
  two labels and METERS, faint print), and with no scale read a boxed
  drawing is dropped.
  **2026-12-20** (PLAN.md): those scales are read by a vision model now.
  OF-92-681 A and OF-96-26 D and WSP 1754 A pass; SIM-2892 A is a review;
  OF-99-533-B's scale (thousands of feet, read as kilometres, the ground
  says) and OF-96-26 A to C, OF-84-686 E, OF-68-342 and PP 401 (drawn at
  its own scale) fail on other things; OF-51-89's mine sections and
  OF-86-438's have no line; Bulletin 798 prints no scale.
