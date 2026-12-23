# Oregon

USGS maps with a plate on the Publications Warehouse, added five at a time,
newest first (`tools/state.py`), the whole state before anything is fixed
(Blake, 2026-12-09). Run after Montana, on 2026-12-14, with the code as it
was at 806ecd0 (v0.2.0): the first state run with the decision model on
(`CLOUDFLARE_API_TOKEN=wrangler`; plates sorted, frames checked, drawings
classed) and with a pass needing its geology to pass too. Its numbers do
not compare one for one with Washington's, Idaho's or Montana's first
runs. Every batch is a first run. Each map gets a line from the log and the
numbers; the check plots of every section placed were looked at, the plates
only where a result asked (SIM-3528, OF-2009-1172, OF-2009-1186), and
printed sections are not counted.

Oregon has 277 maps with sections, 98 from the USGS; 50 of those have a
listed plate and are not an older edition: 10 from 2000 on, 20 from 1980 to
1999, 13 from 1950 to 1979 and 7 older.

**All 50 were run on 2026-12-14, in eleven batches. 123 records: 18
pass, 35 are reviews, 30 fail and 40 have no line.** Seven maps gave no
section: SIM-2832, whose check stopped at the 45-minute limit, OF-80-865,
skipped as a map of plans, and five on which nothing was found.

| Maps of | Maps | Sections found | Pass | Review | Fail | No line |
|---|---|---|---|---|---|---|
| 2000 on | 10 | 20 | 5 | 3 | 6 | 6 |
| 1980 to 1999 | 20 | 40 | 9 | 17 | 8 | 6 |
| 1950 to 1979 | 13 | 41 | 1 | 8 | 6 | 26 |
| Before 1950 | 7 | 22 | 3 | 7 | 10 | 2 |

By placement alone, as the first three states were counted, 29 of the 123
pass and 24 are reviews; the geology turns 11 of the 29 into reviews (four
of them with a legend of one to three units read). Washington passed 71
of 193 that way (after its first fixes), Idaho 29 of 170 and Montana 33
of 206. By kind
of plate: born-digital (vector or mixed) 6 pass of 21, scans 12 of 102.

The state cost 881 MB of downloads, 188 minutes of checking and 1,913
vision calls; the decision model answered 251 questions. It sorted 87
plates: 25 were not boxed for having no section drawn, and 15 had no line
looked for on them for being no map. It classed 52 drawings: 25 coloured,
21 plain, 4 form lines and 2 patterned (OF-95-18 and OF-95-20, read by
texture). It dropped no frame as not a section. No Wrangler refusals.


| | Maps | Sections found | Pass | Review | Fail | No line |
|---|---|---|---|---|---|---|
| Batch 1 (2008 to 2024) | 5 | 9 | 4 | 0 | 5 | 0 |
| Batch 2 (2000 to 2004) | 5 | 11 | 1 | 3 | 1 | 6 |
| Batch 3 (1999) | 3 | 7 | 3 | 3 | 1 | 0 |
| Batch 4 (1998 to 1999) | 5 | 6 | 0 | 2 | 3 | 1 |
| Batch 5 (1995 to 1997) | 5 | 6 | 1 | 2 | 1 | 2 |
| Batch 6 (1989 to 1992) | 5 | 19 | 3 | 10 | 3 | 3 |
| Batch 7 (1969 to 1989) | 5 | 14 | 3 | 5 | 1 | 5 |
| Batch 8 (1964 to 1966) | 5 | 20 | 0 | 1 | 3 | 16 |
| Batch 9 (1951 to 1964) | 5 | 9 | 0 | 2 | 2 | 5 |
| Batch 10 (1903 to 1938) | 5 | 9 | 1 | 4 | 2 | 2 |
| Batch 11 (1898 to 1901) | 2 | 13 | 2 | 3 | 8 | 0 |
| **All** | 50 | 123 | 18 | 35 | 30 | 40 |

Batch 3 added three maps, not five: OF-98-493 and OF-99-138 were refused
by pubs.usgs.gov (502) and left for the next batch, which took them first.

Batch 6's 19 count OF-90-312's sections twice (below): 15 sections, 3
pass, 7 review, 3 fail and 2 with no line, by the better reading of each.

## What a batch costs

Vision calls are the model's replies added to the cache; the decision
model's are counted apart, for the state as a whole.

| | Files | Download | Check, five at once | Vision calls |
|---|---|---|---|---|
| Batch 1 | 11 | 286 MB | 45.6 min, nearly all of it SIM-2832 stopped at 45 | 39 |
| Batch 2 | 8 | 69 MB | 21.2 min, most of it I-2683 | 244 |
| Batch 3 | 4 | 36 MB | 5.4 min | 148 |
| Batch 4 | 5 | 29 MB | 4.6 min | 123 |
| Batch 5 | 6 | 105 MB | 21.1 min, most of it I-2455 | 189 |
| Batch 6 | 6 | 68 MB | 18.8 min, most of it OF-90-312 and MF-2171 | 283 |
| Batch 7 | 9 | 81 MB | 11.5 min | 267 |
| Batch 8 | 16 | 98 MB | 11.7 min | 300 |
| Batch 9 | 20 | 28 MB | 5.0 min | 173 |
| Batch 10 | 10 | 43 MB | 31.3 min, most of it Folio 218 | 92 |
| Batch 11 | 8 | 38 MB | 11.6 min | 55 |
| **All** | 123 | 881 MB | 188 min | 1,913 |

## Batches 1 to 3 (2026-12-14): 1999 to 2024

Born-digital from 2000 on, scans before. 8 pass and 6 are reviews of 27
found.

| Map | Files | What happened |
|---|---|---|
| SIM-3528 (2024), Scoggins Dam, Henry Hagg Lake and Scoggins Valley, 1:12,000 | 4 | All four fail, the sections' tops 100 to 700 ft under the ground and 130 to 800 m along. The sections (sheet 4) are of the Option 3 dam site, and their lines are on sheet 3, a detail map of the site; sheet 3 was fitted to the publication's 1:12,000 bounds by its edges and the sections read at 1:12,000. 99% of each named. |
| OF-2009-1172 (2009), Carlton quadrangle, 1:24,000 | 1 | A fails at the end of the search (r 0.50), on a line between letters the vision model read. The section is drawn at true scale (VE 1.0) to 6,000 ft deep, so its surface has 1,000 ft of relief in 16 km. *2026-12-22: the profile is drawn twice as tall as its own axis says (r 0.995 along the printed line) (`FAILED_SECTIONS.md`).* |
| OF-2009-1186 (2009), Buxton quadrangle, 1:24,000 | 1 | **A and B pass** (r 0.994 and 0.996), lines read as strokes, all or nearly all named. |
| SIM-2832 (2008), Mount Mazama and Crater Lake caldera, 1:24,000 | 4 | **Stopped at 45 minutes; nothing recorded.** Four sheets, 208 MB, the largest 57 x 45 in. The log holds only the stop line, so what the check was doing is not known. *2026-12-16: it was in MuPDF's colour management, on its first render; drawn without it (`"colour_management": "off"` in `sources/sheets.json`) the check ends in 4 minutes and finds no section. Rightly: sheet 4, which NGMDB lists as cross sections, is eleven panoramas of the caldera walls drawn from photographs (A to K, located on an index map), not sections along lines.* |
| SIM-3017 (2008), Camas quadrangle, 1:24,000 | 1 | **A and B pass** (r 0.990 and 0.999), 99% named. |
| I-2683 (2004), Bend 30 x 60 minute, 1:100,000 | 2 | Both on lines between letters the vision model read, and both far along: B a review 490 m along (r 0.993, RMSE 267 ft), A a fail at the end of the search, 800 m. Drawn at true scale, so 267 ft is under a millimetre of drawing. Named in full from a legend of 146 units. 21 minutes. |
| SIM-2834 (2004), Saint Helens quadrangle, 1:24,000 | 1 | A and B are reviews: A placed (r 0.997, RMSE 9 ft) with 50% named; B named 78% on low relief (115 ft). |
| OF-2001-226 (2001), Dixonville quadrangle, 1:24,000 | 1 | Nothing found, at the normal size or twice it. |
| OF-2000-351 (2000), Salem East and Turner quadrangles, 1:24,000 | 2 | **Salem East A passes** (r 0.984, all named), its plate placed from seven graticule labels. Salem East B's line between OCR letters did not fit (r 0.18). Turner's B and H have no line: no map face was found on the Turner plate. |
| OF-2000-376 (2000), Roseburg 30 x 60 minute, 1:100,000 | 2 | A, B and C have no line: no map face found on the map sheet. A fourth drawing with no letter was dropped, and a located drawing read as a second A. |
| OF-99-141 (1999), Scotts Mills, Silverton and Stayton NE quadrangles, 1:24,000 | 2 | **A, B and C pass** (r 0.977 to 0.981, RMSE 11 to 32 ft), 94 to 100% named. Scans, lines between letters the vision model read. |
| OF-99-331 (1999), Skull Spring quadrangle, 1:24,000 | 1 | B placed (r 0.999, RMSE 16 ft) and a review for its geology: a black-and-white line drawing, 7% named from a legend of two units read. A fails 150 m along (r 0.70). |
| OF-99-583 (1999), Star Creek Reservoir quadrangle, 1:24,000 | 1 | A and B are reviews: B placed (r 0.991), A just under (r 0.964); 21% and 17% named, legend of three units. Black-and-white line drawings at true scale, as Skull Spring's; A has a blank rectangle in it, as Skull Spring's A does. |

## Batches 4 to 6 (2026-12-14): 1989 to 1999

Scans. Most are Open-File quadrangles at 1:24,000, those of Malheur County
black-and-white line drawings at true scale with a legend of one to four
units read. 4 pass and 11 are reviews of 27 sections.

| Map | Files | What happened |
|---|---|---|
| OF-98-493 (1999), Little Black Canyon quadrangle, 1:24,000 | 1 | A is a review: placed (r 0.995), 85 ft above the ground; 26% named from four units read. |
| OF-99-138 (1999), Shumway Reservoir quadrangle, 1:24,000 | 1 | E is a review: the one straight line of its length, confirmed by the ground (r 0.982), 6% named. A fails on low relief (r 0.74), a blank rectangle in it. One unit read. *2026-12-22: the scan is tilted, and A's heights were read off one axis only (`FAILED_SECTIONS.md`).* |
| OF-98-105 (1998), Stemler Ridge quadrangle, 1:24,000 | 1 | A and B fail 470 and 790 m along, on lines between letters the vision model read; B's top 1,000 ft under the ground. None named. *2026-12-22: B's printed axis is itself 1,000 ft low: it has Grasshopper Flat near 3,050 ft, where the map prints 4,261 (`FAILED_SECTIONS.md`).* |
| OF-98-208 (1998), Frederick Butte volcanic center, 1:40,000 | 1 | Nothing found, at the normal size or twice it. |
| OF-98-494 (1998), Alder Creek quadrangle, 1:24,000 | 1 | A has no line: the one straight line of its length did not fit the ground (r 0.56). |
| OF-97-481 (1997), Westfall Butte quadrangle, 1:24,000 | 1 | A and B have no line: no map face found. |
| OF-97-527 (1997), Myrtle Creek quadrangle, 1:24,000 | 1 | Nothing found, at the normal size or twice it. |
| OF-95-18 (1996), White Rock quadrangle, 1:24,000 | 1 | A fails 120 m along (r 0.815). Drawn at true scale to 11,000 ft below sea level; 21% named. |
| OF-95-20 (1996), Lane Mountain quadrangle, 1:24,000 | 1 | A is a review: placed (r 0.983, RMSE 91 ft) on a line of its length with its letters read by OCR at the ends, 46% named. |
| I-2455 (1995), Newberry volcano, 1:62,500 | 2 | **B passes** (r 0.999, 88% named). A is a review 490 m along (r 0.989), 246 ft above the ground. A colour scan whose fills come out streaked. 21 minutes. |
| OF-92-695 (1992), Carberry Creek quadrangle, 1:24,000 | 1 | A is placed (r 0.991, RMSE 75 ft) and a review for its geology: no legend read. B fails 220 m along (r 0.59). |
| MF-2171 (1991), May Creek Schist, 1:62,500 | 1 | **B passes** (r 0.979), laid along the middle of a line 0.5 km longer than the drawing; 92% named from the pamphlet's units, with faults from the vision model. A fails 634 ft above the ground (r 0.83). C has no line. 15 minutes. |
| I-1891 (1991), Cascade Range between 43° and 44° N, 1:125,000 | 1 | **B passes** (r 0.996, RMSE 383 ft at this scale). C is a review, 379 ft above the ground, and A fails 440 m along on a line followed as pixels (r 0.76). Colours against names on 19 to 20% of A and C. |
| OF-90-312 (1990), Dooley Mountain quadrangle, 1:24,000 | 2 | **Read twice**, from the plate and from its preview, two files of one 41 x 60 in sheet: eleven records for five letters. A to D are reviews, 240 to 430 ft under the ground (r 0.91 to 0.99); E and the preview's B have no line. None named: a legend of two units read. The renderer says "overly large image"; the check went on. 19 minutes. |
| OF-89-212 (1989), Windy Point quadrangle, 1:24,000 | 1 | **B passes** (r 0.998, 83% named). A is a review (r 0.927), 39% named. |

## Batches 7 to 9 (2026-12-14): 1951 to 1989

Oregon has one listed map of the 1980s after Windy Point; then Water-Supply
Papers, Bulletins and three map series of the 1960s and 1970s, all scans.
3 pass and 8 are reviews of 43 records; 26 have no line, 13 of them on
damsite and waterpower plans.

| Map | Files | What happened |
|---|---|---|
| OF-89-351 (1989), The V quadrangle, 1:24,000 | 1 | **A and B pass** (r 0.995 and 0.998), 96% and 94% named from three units read. A black-and-white line drawing. |
| OF-80-865 (1980), waterpower and reservoir sites, Nestucca River basin, 1:4,800 | 3 | Skipped as a map of plans: A and B are on a plate with no map face. No record. |
| I-680 (1972), Burns 1 x 2 degree, 1:250,000 | 1 | **B passes** 590 m along (r 0.914), within the limit at this scale. A is a review with r −0.26 at the end of the search: at 1:250,000 its 1,761 ft of relief is "low", so the shape test does not fail it. D is placed (r 0.936) and a review for its geology (43% named, Tsts in Tsv's colour). C and E have no line, C's one line of its length not fitting (r 0.53). The drawings leave some units blank, so the top has gaps. |
| WSP 1997 (1972), Molalla–Salem slope, 1:48,000 | 3 | A and B are placed (r 0.998, RMSE 33 and 69 ft) and reviews for their geology: a body is drawn under 42% and 65% of the line, the rest left blank in the drawing. C, D and E, on the plate's south half, have no line: lines of their length did not fit (r 0.45 and 0.50) or none was found. |
| MF-302 (1969), Myrtle Point area, 1:48,000 | 1 | A is a review 150 m along (r 0.948). B fails 780 m along (r 0.18); a spike to 3,000 ft in its top. |
| GQ-438 (1966), Aldrich Mountain quadrangle, 1:62,500 | 1 | A is a review (r 0.979, RMSE 214 ft), 64% named; its plate placed from five graticule labels. D fails at the end of the search, a drawing of upright bands with a top that is not the ground's. B has no map face round its line, C's one line of its length did not fit. |
| WSP 1610-C (1965), waterpower in the Nehalem River basin, 1:4,800 | 4 | **Seven records, none with a line.** Damsite sections on three plates, each lettered from A. The index plate, placed by its labels at 1:125,000, made two lines 16 and 18 times their sections' length, and they were turned down as not drawn true there. |
| WSP 1697 (1965), Tualatin Valley, 1:48,000 | 3 | A to D have no line. The decision model calls both map plates "no section drawn" (right: the sections are on plate 3) and plate 3 "sections", so lines were looked for only on the map plates, and none was found. Another drawing read as a second D was dropped. |
| WSP 1793 (1965), East Portland area, 1:62,500 | 2 | A and E have no line: a line between OCR letters (r 0.27) and the one line of its length (r 0.46) did not fit. |
| WSP 1597 (1964), upper Grande Ronde River basin, 1:62,500 | 6 | B and C fail, their tops thrown up to 15,000 ft by text or logs drawn above them. E has no line. Four of six plates not boxed: no section drawn, by the decision model. |
| WSP 1620 (1964), Umatilla River basin, 1:125,000 | 2 | A is placed over 70 km (r 0.996, RMSE 53 ft) and a review at 74% named, under the 75% a pass needs. |
| Bulletin 1122-D (1963), Anlauf and Drain quadrangles, 1:62,500 | 2 | A is a review (r 0.990), 221 ft above the ground, fills streaked; on 98% of what its colour can check, the colour is another unit's (Qal in Tt's). B fails at the end of the search. |
| WSP 1610-B (1963), waterpower in the Trask River basin, 1:6,000 | 2 | A on plate 1 fails: a top read as a flat line at 600 ft over 0.55 km, none named. A, B and C on plate 2 have no line: no map face. Two drawings read as second As dropped. |
| Bulletin 982-B (1953), Coos Bay coal field, 1:24,000 | 4 | Nothing found, at the normal size or twice it; three of four plates not boxed. |
| Bulletin 955-F (1951), Bonanza–Nonpareil quicksilver district, 1:22,800 | 10 | C and D have no line: no map face found round them on any of the ten small plates. |

## Batches 10 and 11 (2026-12-14): 1898 to 1938

Bulletins, a Water-Supply Paper and four folios. 3 pass and 7 are reviews
of 22, all but three of them folio strips.

| Map | Files | What happened |
|---|---|---|
| Bulletin 893 (1938), Bohemia mining district, 1:15,840 | 2 | A and B have no line: found on plate 13, no line on the map. The map plate not boxed: no section drawn, by the decision model. |
| Bulletin 879 (1937), Baker quadrangle, 1:125,000 | 2 | Nothing found, at the normal size or twice it. |
| WSP 659 (1932), The Dalles region, 1:62,500 | 2 | A fails 180 m along (r 0.84), its top spiked by labels; no legend read. |
| Folio 218 (1924), Riddle, 1:125,000 | 2 | S1 fails at the end of the search, 1,725 ft above the ground. Three strips found, one recorded. 31 minutes for it, with nothing in the log to say where they went. |
| Folio 89 (1903), Port Orford, 1:125,000 | 2 | **S1 passes** (r 0.942, 94% named). S3 is placed and a review at 29% named; S5 a review 399 ft above the ground. S2 and S4 are reviews 2,730 and 2,750 ft above the ground: the constant offset does not fail a strip. |
| Folio 73 (1901), Coos Bay, 1:125,000 | 4 | **Eight of nine fail.** S1, S2, S7 and S8 are the right size 2,300 to 2,800 ft above the ground; S3, S4, S6 and S9 have tops of text and blank paper, to 16,000 ft. S5 is a review at r −0.27 at the end of the search, on 832 ft of relief, "low". |
| Folio 49 (1898), Roseburg, 1:125,000 | 4 | **S3 and S4 pass** (r 0.927 and 0.926). S2 is placed and a review at 52% named; S1 a review 2,630 ft above the ground. |

## Seen and not fixed

Roughly in order of the sections each costs.

- **Lines not found where there is a map** (no line): Water-Supply Papers'
  map plates (WSP 1697's four, WSP 1793's two, the south half of WSP
  1997's), Bulletin 893, Bulletin 955-F, GQ-438 and I-680's others; and
  no map face found on OF-2000-376's 30 x 60 minute sheet, on OF-97-481,
  or on the Turner plate of OF-2000-351, one quadrangle of a publication
  of two (*again*, PP 367). Where the one straight line of a section's
  length was tried, the ground confirmed it once in seven (OF-99-138 E);
  the other six were not taken.
  **Less since 2026-12-14** (PLAN.md): I-680 E passes on a line from
  its one letter read to a margin letter.
  OF-2000-376's sheet prints its map turned across it; found so, A
  passes, C is a review and B fails.
- **Damsite and waterpower plans**: WSP 1610-C's seven and WSP 1610-B's
  four, none placed right; OF-80-865 skipped as plans (batches 7 to 9).
  *Again* (WSP 1550 in Montana). The rule that a section must be drawn
  true at its plate's scale turned down two lines 16 and 18 times too long.
- **Black-and-white line drawings, legend barely read**: seven
  quadrangles in Malheur and Baker counties and on the California line
  (OF-99-331, OF-99-583, OF-98-493, OF-99-138, OF-98-105, OF-90-312,
  OF-92-695), none to four units read and seldom a quarter named, so
  placed sections are reviews (batches 3, 4 and 6). *Again.* Whether their units are described on the
  plate or nowhere has not been looked at.
- **Folio strips 1,700 to 2,800 ft above the ground, the right shape**:
  Folio 73's four, Folio 89 S2 and S4, Folio 49 S1, Folio 218 S1 (batches
  10 and 11). A sea level read in the wrong place, as Montana's were under
  it (Folios 196 and 56). Folio 89's two are reviews: a constant offset
  alone does not fail a strip. Folio 73 S3, S4, S6 and S9 have tops of
  text and blank paper, and Folio 218 has two strips found and not read
  (*again*).
  **Fixed 2026-12-14** (PLAN.md): a strip read to its drawing's end is
  read again at its sheet's ruled depth, kept where it fits clearly
  better; Folio 89 S4 and Folio 49 S1 pass, Folio 89 S2's placement
  passes. Coos Bay's heights are right where it helped, its strips still
  fail on their shape.
- **Sections whose lines are on a detail map**: SIM-3528's four, on the
  dam-site sheet fitted to the publication's bounds at its 1:12,000
  (batch 1). *Again* (PP 349-D, PP 388-B's damsite map).
- **Sections a constant 240 to 430 ft under the ground, the right shape**:
  OF-90-312's four (batch 6). Not looked into.
- **A plate and its preview read as two plates**: OF-90-312's eleven
  records for five letters (batch 6). *Again* (SIM-3413 in Montana); a
  sheet in two files should be kept once.
- **Text, logs, labels or a spike taken for the section's top**: WSP 1597
  B and C to 15,000 ft, MF-302 B, WSP 659 A (batches 7, 8 and 10).
- **Nothing found**: scanned 1:24,000 quadrangles OF-2001-226, OF-98-208
  and OF-97-527, and Bulletins 982-B and 879 (batches 2 to 10).
- **Lines between letters read by the vision model on 1:100,000 sheets**
  fit 490 and 800 m along (I-2683, batch 2).
- **Low relief lets a wrong line through as a review**: I-680 A at
  1:250,000 (r −0.26) and Folio 73 S5 at 1:125,000 (r −0.27), both at the
  end of the search (batches 7 and 11). 1,761 and 832 ft count as "low"
  at those scales, so the shape test does not fail them.
  **Fixed 2026-12-20** (PLAN.md): on ground that flat, r below 0 fails;
  both do.
- **Drawings that leave units blank count as no body**: WSP 1997 A and B
  (a body under 42% and 65% of the line), I-680's gaps (batch 7).
- **Colour scans whose fills come out streaked**: I-2455's two, Bulletin
  1122-D A (batches 5 and 9). They pass and review anyway.
- **Drawings with no letter dropped**: OF-2000-376, WSP 1610-B (batches 2
  and 9). *Again.*
- **Checks whose time is not accounted for**: SIM-2832 stopped at 45
  minutes, and `tools/recheck.py` keeps only the stop line in its log
  (*found 2026-12-16: one render that does not end; see its row above*);
  Folio 218 took 31 minutes for one strip with an eleven-line log
  (batches 1 and 10).
- **pubs.usgs.gov 502s** stop a map being added; `add` leaves it for the
  next batch, which takes it (batch 3).
