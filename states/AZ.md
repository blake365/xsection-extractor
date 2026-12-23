# Arizona

USGS maps with a plate on the Publications Warehouse, added five at a time,
newest first (`tools/state.py`), the whole state before anything is fixed
(Blake, 2026-12-09), and more states before failures are assessed (Blake,
2026-12-19). Run from 2026-12-19 (night), after Nevada, with the pipeline as it
was at c96e7ce (v0.3.0) and the decision model on its own Workers AI
token; in two `state.py run` calls of seven and six batches. Every batch is
a first run. Each map gets a line from the log and the numbers; the check
plots of every section placed were looked at, the plates only where a
result asked, and printed sections are not counted.

Arizona has 328 maps with sections, 171 from the USGS; 63 of those have a
listed plate, are the newest edition of their quadrangle and were not yet
in the pipeline (the census listed 66; three came in with Utah and Nevada).

**All 63 were run on 2026-12-19 and 20, in thirteen batches over two
calls. 214 records: 30 pass, 71 are reviews, 59 fail and 54 have no
line.** Nine maps gave no section. By placement alone 53 of 160 placed
pass. Every check ran to its end: two maps that reached the recheck's 45
minutes (PP 486-H, PP 281) were checked again with `RECHECK_MINUTES=120`
(17 minutes for both).

| Maps of | Maps | Sections found | Pass | Review | Fail | No line |
|---|---|---|---|---|---|---|
| 2000 on | 14 | 37 | 19 | 7 | 6 | 5 |
| 1980 to 1999 | 15 | 29 | 3 | 19 | 3 | 4 |
| 1950 to 1979 | 29 | 115 | 6 | 38 | 26 | 45 |
| Before 1950 | 5 | 33 | 2 | 7 | 24 | 0 |

**Half of Arizona's passes come from its born-digital maps** (19 of 37
records from 2000 on pass; batch 2, 14 of 18). The four folios lose the
most: their strips land on their lines and sit thousands of feet under the
ground (below). The mid-century Professional Papers and Bulletins place
but are reviews, many for coloured drawings whose colours were not matched
to the legend's.

## Batches

| | Maps | Sections found | Pass | Review | Fail | No line |
|---|---|---|---|---|---|---|
| Batch 1 (2014 to 2022) | 5 | 12 | 2 | 5 | 4 | 1 |
| Batch 2 (2004 to 2008) | 5 | 18 | 14 | 2 | 2 | 0 |
| Batch 3 (1999 to 2003) | 5 | 10 | 4 | 2 | 0 | 4 |
| Batch 4 (1993 to 1998) | 5 | 8 | 0 | 6 | 1 | 1 |
| Batch 5 (1988 to 1992) | 5 | 8 | 1 | 3 | 1 | 3 |
| Batch 6 (1976 to 1988) | 5 | 12 | 1 | 8 | 1 | 2 |
| Batch 7 (1971 to 1973) | 5 | 23 | 0 | 4 | 3 | 16 |
| Batch 8 (1964 to 1969) | 5 | 33 | 2 | 20 | 7 | 4 |
| Batch 9 (1963 to 1964) | 5 | 10 | 2 | 5 | 1 | 2 |
| Batch 10 (1961 to 1963) | 5 | 10 | 1 | 1 | 4 | 4 |
| Batch 11 (1956 to 1958) | 5 | 18 | 1 | 8 | 1 | 8 |
| Batch 12 (1905 to 1955) | 5 | 29 | 2 | 6 | 12 | 9 |
| Batch 13 (1904 to 1905) | 3 | 23 | 0 | 1 | 22 | 0 |
| **All** | 63 | 214 | 30 | 71 | 59 | 54 |

## What a batch costs

Vision calls are the model's replies added to the cache; the decision
model's are counted apart.

| | Files | Download | Check, five at once | Vision calls |
|---|---|---|---|---|
| Batch 1 | 8 | 265 MB | 6.0 min | 122 |
| Batch 2 | 5 | 82 MB | 5.7 min | 73 |
| Batch 3 | 8 | 175 MB | 4.3 min | 105 |
| Batch 4 | 5 | 74 MB | 10.4 min | 317 |
| Batch 5 | 6 | 63 MB | 14.0 min | 186 |
| Batch 6 | 5 | 29 MB | 8.4 min | 212 |
| Batch 7 | 41 | 143 MB | 46.1 min, PP 486-H to the 45-minute limit | 1,532 |
| Batch 8 | 34 | 209 MB | 42.9 min | 710 |
| Batch 9 | 19 | 93 MB | 18.2 min | 390 |
| Batch 10 | 6 | 42 MB | 9.4 min | 209 |
| Batch 11 | 35 | 142 MB | 46.2 min, PP 281 to the 45-minute limit | 1,095 |
| Batch 12 | 29 | 77 MB | 19.1 min | 558 |
| Batch 13 | 8 | 37 MB | 29.2 min | 63 |
| Checked again (two maps) | | | 17 min | not recorded |
| **All** | 209 | 1,431 MB | about 4¾ hours | over 5,572 |

## Batch 1: 2014 to 2022

Born-digital maps. SIM-3354's six sections are the batch's work: two pass
and three are close reviews.

| Map | Files | What happened |
|---|---|---|
| OF-2022-1016 (2022), early Miocene felsic eruptive centers, 1:15,000 | 1 | **A, B and C fail at the end of the search**, their tops in no relation to the ground; B and C on vector strokes, as Nevada's I-2680. |
| SIM-3372 (2017), northern White Hills, 1:50,000 | 1 | A a review (r 0.942, 90 m along), 133 ft under the ground; all named. |
| SIM-3354 (2016), Rio Rico and Nogales quadrangles, 1:24,000 | 1 | **A and B pass** (r 0.991, 0.982) on low relief. C, D and E reviews, 50 to 240 m along (r 0.822 to 0.957). F fails: a box at its end taken for its top. |
| OF-2015-1023 (2015), Patagonia Mountains, 1:48,000 | 1 | A a review (r 0.865, 100 m along): Tbg, 42% of it, not in the legend read. |
| OF-2014-1124 (2014), west half of a 1:100,000 sheet, 1:50,000 | 3 | A has no line (the one line of its length r 0.76 at 790 m along). |

## Batch 2: 2004 to 2008

**The best batch of any state so far: 14 of 18 pass.** Born-digital maps
of the Grand Canyon country, their lines from vector strokes, their
drawings coloured and named from the legend's text.

| Map | Files | What happened |
|---|---|---|
| SIM-3035 (2008), Fredonia 30′ × 60′, 1:100,000 | 1 | **A passes** (r 0.997, 190 m along). B fails 680 m along, its top flat across a canyon the ground has. *2026-12-22: B's printed line bends at Sunshine Ridge; ours runs along Hack Canyon, 100 pt south of it (`FAILED_SECTIONS.md`).* |
| SIM-2977 (2007), Cameron 30′ × 60′, 1:100,000 | 1 | **A, B and C pass** (r 0.998 to 1.000, RMSE 25 to 46 ft). |
| SIM-2895 (2006), Valle 30′ × 60′, 1:100,000 | 1 | **A passes** (r 0.991). C a review (r 0.774 on low relief); B fails at the end of the search. All named. |
| SIM-2900 (2006), Peach Springs 30′ × 60′, 1:100,000 | 1 | **A and B pass** (r 0.984, 0.982) through the canyons. C a review (r 0.970). |
| SIM-2863 (2004), Pipe Spring National Monument and the western Kaibab-Paiute Reservation, 1:31,680 | 1 | **A to G all pass** (r 0.974 to 0.996, RMSE 18 to 83 ft), 98 to 100% named. |

## Batch 3: 1999 to 2003

| Map | Files | What happened |
|---|---|---|
| I-2766 (2003), Mount Trumbull 30′ × 60′, 1:100,000 | 1 | **A and B pass** (r 0.985, 0.987). |
| I-2628 (2000), Littlefield 30′ × 60′, 1:100,000 | 2 | **A passes** (r 0.987), 72 km. A read again from the second file has no line. |
| I-2662 (2000), Granite Park area, Grand Canyon, Quaternary, 1:2,000 | 1 | Nothing found. |
| I-2688 (2000), Grand Canyon 30′ × 60′, 1:100,000 | 2 | **A, C and D have no line on any plate**: a born-digital map whose strokes and letters were not found. No B recorded. To look at. *2026-12-22: they were found; the PDF page is stored turned. With the turn taken out all three pass (`NO_LINES.md`; not built).* |
| I-2308 (1999), Mohave Mountains area, 1:48,000 | 1 | **C passes** (r 0.986). A (221 ft above the ground) and B (150 m along) reviews, both r 0.997 to 0.998. |

## Batch 4: 1993 to 1998

Scans now. Placed as closely as the batch before, but reviews for the
colours against names.

| Map | Files | What happened |
|---|---|---|
| I-2608 (1998), Nankoweap Rapids area, Grand Canyon, Quaternary, 1:2,000 | 1 | Nothing found. |
| I-2541 (1997), Chiricahua National Monument, volcanic geology, 1:24,000 | 1 | A placed (r 0.994) on a bent line and a review: Trcm in Tr's colour on 44%. |
| OF-96-6 (1996), Silver Bell and West Silver Bell Mountains, 1:24,000 | 1 | A a review (r 0.979), 150 ft above; grey. B has no line (r 0.86 at 590 m along). |
| GQ-1718 (1994), Centennial Wash quadrangle, 1:24,000 | 1 | **A, B and C placed (r 0.992 to 0.996, RMSE 34 to 46 ft), 94 to 97% named**, and reviews for colours against names on 17 to 39%. |
| OF-93-590-A (1993), Chiricahua National Monument, 1:24,000 | 1 | B a review (r 0.985), 65% named; A fails 270 m along. White line drawings. *2026-12-22: A's printed line bends three times over Sugarloaf Mountain; on it r is 0.99 (`FAILED_SECTIONS.md`).* |

## Batch 5: 1988 to 1992

| Map | Files | What happened |
|---|---|---|
| OF-92-241 (1992), Rustler Park quadrangle, 1:24,000 | 1 | Nothing found. |
| OF-90-201 (1990), Valentine SE quadrangle, 1:24,000 | 1 | A, B and C have no line on any plate. *2026-12-22: their lines were found; the plate's corner labels are read and the fit refuses them by 1.8 pt (`NO_LINES.md`).* |
| OF-90-258 (1990), Jumpup Canyon and Big Springs quadrangles, 1:62,500 | 1 | A placed (r 0.997, 37 km) and a review: a grey drawing, 47% named. |
| I-1310-E (1988), geochemical maps, Silver City 1° × 2°, 1:250,000 | 2 | No section: every frame found (B, G) the decision model calls a legend. Rightly, by the title. |
| I-1663 (1988), San Francisco Mountain, Elden Mountain and Dry Lake Hills, 1:24,000 | 1 | **D passes** (r 0.998). A and C reviews (r 0.943, 0.968), B fails (r 0.794): sections through the volcano whose peaks stand where the ground's do not, the inner basin drawn higher than the ground. |

## Batch 6: 1976 to 1988

Open-File quadrangles of the Colorado River country, placed closely, most
with no legend read.

| Map | Files | What happened |
|---|---|---|
| OF-88-547 (1988), Planet 2 SW quadrangle, 1:24,000 | 1 | A, C and D placed (r 0.790 to 0.942) and reviews: pale drawings, no legend read. No B recorded. |
| OF-88-597 (1988), Monkeys Head quadrangle, 1:24,000 | 1 | **A passes** (r 0.996), **a white line drawing 93% named**: a pass to doubt, as Nevada's OF-59-90 F. B and C reviews (B 120 m along). |
| OF-85-277 (1985), Artillery Peak NW quadrangle, 1:24,000 | 1 | A, C and D placed (r 0.970 to 0.991) and reviews: grey, no legend read. **B fails at the end of the search with r 0.984**: a long even slope fits anywhere along it. |
| OF-80-788 (1980), Sonsela Butte 4 SE quadrangle, 1:24,000 | 1 | Nothing found. |
| OF-76-703 (1976), Wupatki NE quadrangle, 1:24,000 | 1 | A and B have no line on any plate. |

## Batch 7: 1971 to 1973

The end of the first call. Professional Papers on ground water along the
lower Colorado and Gila, with many plates; one reached the recheck's
45-minute limit and was checked again.

| Map | Files | What happened |
|---|---|---|
| PP 486-G (1973), geohydrology of the Parker–Blythe–Cibola area, 1:125,000 | many | C has no line. |
| PP 486-H (1973), geohydrology of the Yuma area, 1:125,000 | many | Stopped at the 45-minute limit; checked again to its end (6 minutes). A to E, G and I have no line; H fails 720 m along. |
| OF-72-51 (1972), an Apollo 9 photo near Point of Rocks, 1:24,000 | 2 | A fails at the end of the search: a white drawing whose top is not followed. *2026-12-22: the drawing read as A is B–B′, cut at both ends (`FAILED_SECTIONS.md`).* |
| PP 748 (1972), Santa Rita Mountains, 1:12,000 | many | A, B, D and E placed (r 0.950 to 0.989) and reviews: **coloured drawings 0 to 46% named**, the legend not matched to them. C fails 680 m along. The same letters on a plate placed by its graticule at 1:96,000 (an index map, by the look of it) have no line, eight times too long there; G, H and I have no line. *2026-12-22: it is no index map. Plates 2 and 4 are at 1:12,000, with their latitudes and longitudes in very pale grey, not read (`NO_LINES.md`).* |
| PP 655-D (1971), Gila River Phreatophyte Project, 1:24,000 | many | Nothing found. |

## Batch 8: 1964 to 1969

The second call's first batch. Coloured Professional Papers and a
Bulletin of the copper country, placed but mostly reviews: 20 of 33.

| Map | Files | What happened |
|---|---|---|
| PP 521-A (1969), regional hydrogeology of the Navajo and Hopi reservations, 1:125,000 | many | Nothing found. |
| PP 471 (1965), San Manuel area, 1:24,000 | many | A a review (r 0.985, 170 m along). **B, C and D fail 660 to 800 m along with their shapes right** (r 0.952 to 0.988): the map placed off, by the look of it, as Nevada's PP 322. |
| Bulletin 1161-E (1964), Christmas quadrangle, 1:62,500 | 2 | A to D placed (r 0.957 to 0.986) and reviews: RMSE 193 to 277 ft, D 250 m along, 20 to 76% named. |
| PP 416 (1964), Dragoon quadrangle, 1:31,680 | many | **A and O pass** (r 0.976, 0.983). D, E, G, J, K, M, N and P placed (r 0.941 to 0.998) and reviews, most for the geology. A and C on another plate, white drawings, fail along their frames' tops; B and F have no line. |
| PP 461 (1964), Klondyke quadrangle, 1:62,500 | many | A to E, G and H placed (r 0.874 to 0.983) and reviews: RMSE 231 to 320 ft, C and E 220 to 310 m along. F fails at the end of the search; **I's top is a set of boxes 11,000 ft high**. |

## Batch 9: 1963 to 1964

| Map | Files | What happened |
|---|---|---|
| WSP 1771 (1964), central Apache County, 1:125,000 | many | **A passes** (r 0.975), 100 km, 92% named. |
| Bulletin 1103 (1963), Monument Valley area, 1:62,500 | many | A fails: its drawing a flat strip at 5,300 ft under a mesa to 8,000 (heights not read, or not a section to the land). A on another plate and B have no line. *2026-12-22: A is a section of Pipe 2, a few hundred feet long, whose line is on the plane-table map of its own plate (`FAILED_SECTIONS.md`).* |
| Bulletin 1137 (1963), Lees Ferry area, 1:24,000 | many | **A to E placed as closely as any in the state** (r 0.993 to 1.000, RMSE 45 to 62 ft) and all reviews: **coloured drawings 8 to 27% named**, the legend's colours not matched to theirs. |
| Bulletin 1141-E (1963), Cenozoic geology of the Mammoth area, 1:63,360 | many | Nothing found. |
| Bulletin 1141-H (1963), Pinal Ranch quadrangle, 1:24,000 | many | **A passes** (r 0.997), all named. |

## Batch 10: 1961 to 1963

| Map | Files | What happened |
|---|---|---|
| Bulletin 1177 (1963), Verde Valley and the Mogollon Rim, 1:62,500 | 2 | A fails at the end of the search, 1,147 ft above the ground: its frame holds more than the drawing (a pale block at its end). No legend read. |
| I-352 (1962), Leupp quadrangle, 1:62,500 | 1 | **A passes** (r 0.977, RMSE 37 ft), 92% named. |
| WSP 1576-A (1962), Hualapai Plateau, 1:125,000 | 1 | **A, B and C fail at the end of the search.** A's and C's frames hold more than one drawing, their tops jumping between them; **B's polygons are the scan itself, unsegmented**, its frame reaching down to a second drawing at −4,000 ft (8,298 ft under the ground). *2026-12-22: the map face is laid 290 pt below the map's top, over the drawings, so the ground is some 40 mm out for all three (`FAILED_SECTIONS.md`).* |
| WSP 1576-B (1962), Red Lake area, Navajo Reservation, 1:31,680 | 1 | A placed (r 0.948, RMSE 49 ft) on a bent line and a review: a white line drawing, 46% named. |
| WSP 1589 (1961), lower Bonita Creek area, 1:48,000 | 1 | A to D have no line on any plate. |

## Batch 11: 1956 to 1958

| Map | Files | What happened |
|---|---|---|
| Bulletin 1021-N (1958), Clarkdale quadrangle, 1:48,000 | many | **D passes** (r 0.999). A, B, C, E and F placed (r 0.935 to 0.995) and reviews: **all 80 to 150 m along the same way** but B, the map a little off by the look of it, and 36 to 79% named. |
| PP 308 (1958), Jerome area, 1:24,000 | many | A, C, D, E and F have no line on any plate. No B recorded. *2026-12-22: the lines of C to F were found on plate 1, which was not placed; placed by hand from its corner labels they fit (r 0.92 to 0.99). A is two drawings read as one (`NO_LINES.md`).* |
| Bulletin 1027-H (1956), Christmas copper mine, 1:3,600 | many | Not georeferenced at 1:3,600. |
| Bulletin 1027-N (1956), San Carlos Indian Reservation, 1:250,000 | many | A and B placed by the ground (r 0.958, 0.914; 88 and 68 km) but 320 and 620 m along: reviews, white drawings. A on another plate has no line. |
| PP 281 (1956), central Cochise County, 1:62,500 | many | Stopped at the 45-minute limit; checked again to its end (17 minutes). I a review 420 m along, its top flat over two ranges; X fails (r 0.416); A and E have no line. |

## Batch 12: 1905 to 1955

Mining districts at 1:4,800 to 1:12,200, and the first two folios.

| Map | Files | What happened |
|---|---|---|
| Bulletin 1027-F (1955), Helvetia mining district, 1:12,200 | many | **A to E fail with their tops 554 to 1,620 ft above a flat ground**: white drawings whose heights are read too high (a mine datum, perhaps). A and B on another plate have no line. *2026-12-22: their heights are right. The map was given the whole district's bounds, three times its width, and falls on the valley floor (`FAILED_SECTIONS.md`).* |
| PP 256 (1953), San Manuel copper deposit, 1:4,800 | many | A to G have no line: lines of their length tried on each, none fitting (B r 0.92 at 50 m along, past what 1:4,800 lets off). |
| Bulletin 971 (1951), Castle Dome area, 1:6,000 | many | **A to E fail**, 160 to 800 m along: drawings of bodies under a ground line the check does not follow. *2026-12-22: true north is 26° right of the sheet's top and the map was laid upright; turned, D fits at r 0.87 and the others with it. B, E and F are on wrong lines too (`FAILED_SECTIONS.md`).* |
| Folio 217 (1923), Ray | many | **S1, S3 and S4 have their shapes right (r 0.878 to 0.964) and sit 1,280 to 1,723 ft under the ground**: heights read low, as Utah's Folio 65; S1 and S4 reviews for it, S3 fails 800 m along. S2 fails, 4,406 ft under. |
| Folio 126 (1905), Bradshaw Mountains | many | **S5 and S6 pass** (r 0.983, 0.970). S1 to S4 placed (r 0.877 to 0.984) and reviews: 32 to 70% named, or 280 to 700 m along. |

## Batch 13: 1904 to 1905

Three folios, every strip placed on its line and **every strip but one
failing for its heights**.

| Map | Files | What happened |
|---|---|---|
| Folio 129 (1905), Clifton | few | S1 to S7 fail. **Five strips sit 2,275 to 4,462 ft under the ground** with their shapes near the ground's (S7 r 0.943, 111 ft without the offset). S4 and S6, nearer the ground, fail along the line or for their shape. |
| Folio 111 (1904), Globe | few | Seven records for S1 to S5 over two sheets. **S5 a review, 2,700 ft under the ground with its shape right (r 0.970)**; the rest fail 2,578 to 3,742 ft under, or along the line. |
| Folio 112 (1904), Bisbee | few | S1 to S9 fail: **six 1,432 to 5,966 ft under the ground**, their tops starting near 0 to 2,000 ft where the ground is at 4,000 to 6,500; S3, S5 and S6 nearer it but along the line or out of shape. |

## Seen and not fixed
- **A born-digital 30′ × 60′ map with no line found** (I-2688, Grand
  Canyon): to look at, its neighbours of the same series all placing.
- **A map placed off by one shift**: PP 471 (B to D, 660 to 800 m), as
  Nevada's PP 322 and PP 465.
- **A white drawing that passes as named** (OF-88-597 A), as Nevada's
  OF-59-90 F.
- **A section on an even slope that fits all along it** fails at the end
  of the search (OF-85-277 B, r 0.984).
- **Coloured drawings placed closely and barely named** (PP 748, Bulletin
  1137): the legend read but its colours not matched to the drawing's.
- **A frame that holds more than one drawing** (WSP 1576-A, Bulletin
  1177), the tops jumping between them; WSP 1576-A B's polygons the scan
  itself, not divided.
- **Folio strips' heights read thousands of feet low, the shapes right**:
  Folios 217, 129, 111 and 112, twenty-odd strips, their tops near 0 to
  2,000 ft on ground of 4,000 to 6,500 (as Utah's Folio 65): the strip's
  base taken for sea level, by the look of it. The most failures of any one
  cause in the state. Also heights read high: Bulletin 1027-F
  (554 to 1,620 ft above a flat ground). **A constant offset of 1,300 ft
  still makes a review** (Folio 217 S1 and S4), as Utah's I-1937.
  **Fixed in part 2026-12-20** (PLAN.md): the strips' bases are printed
  "2500 feet above sea level" (Globe), "3000" (Bisbee, Clifton) and "1000"
  (Ray) along the strips, aslant on the map, and are read so now. Globe
  S2, S3 and S5 and Clifton S3 and S7 are reviews, **Clifton S2 passes**
  (r 0.979), Ray S1 sits 297 ft low, Bisbee S4, S7 and S8 within 500 ft
  and fail on their shape. Bisbee S1, S2 and S9, Clifton S1 and S5, Globe S4 and
  Ray S2 fail still: their strips' edges are misread (lines off the strip,
  or the strip read from the wrong side), another fault.
- **No legend read on scans whose legend is not boxes** (small boxes
  beside their names, a correlation chart, a description with no boxes).
  **Fixed in part 2026-12-20** (PLAN.md): where a map has no legend from
  anything else, the columns under its EXPLANATION, DESCRIPTION and
  CORRELATION headings are read by a vision model; OF-85-277 A and D pass (its description runs over three columns).
- **Maps with no section, sorted by eye (2026-12-20, PLAN.md)**: of 10,
  5 have sections drawn and missed (PP 655-D's inset, OF-80-788 faint,
  I-2608 and I-2662 born-digital at 1:2,000, Bulletin 1141-E's schematic
  section along its line on the map); 3 have none to find (PP 521-A,
  I-1310-E, OF-92-241); Bulletin 1027-H is a plan that cannot be
  georeferenced.
  **2026-12-20** (PLAN.md): with scales read by a vision model, OF-80-788
  A and I-2608 C are reviews; I-2608 A and B, I-2662's three (1:2,000) and
  OF-80-788 B fail; Bulletin 1141-E has no line; PP 655-D gives nothing.
