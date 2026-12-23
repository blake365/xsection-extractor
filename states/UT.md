# Utah

USGS maps with a plate on the Publications Warehouse, added five at a time,
newest first (`tools/state.py`), the whole state before anything is fixed
(Blake, 2026-12-09); and more states after it before failures are assessed
(Blake, 2026-12-19). Run from 2026-12-19 with the pipeline as it was at
c96e7ce (v0.3.0) and the decision model on, through a Workers AI API token
of its own in place of Wrangler's login. Every batch is a first run. Each
map gets a line from the log and the numbers; the check plots of every
section placed were looked at, the plates only where a result asked, and
printed sections are not counted.

Utah has 660 maps with sections, 251 from the USGS; 95 of those have a
listed plate, are the newest edition of their quadrangle and were not yet
in the pipeline: 3 from 2000 on, 36 from 1980 to 1999, 47 from 1950 to
1979 and 9 older. Twelve Utah maps were in the pipeline before.

**All 95 were run on 2026-12-19, in nineteen batches. 209 records: 32
pass, 88 are reviews, 56 fail and 33 have no line.** Three of the passes
are a second reading of one plate from its preview (I-2108). Fourteen maps
gave no section. By placement alone 77 of 176 placed pass; the geology
makes reviews of 45 of them, most for no legend read or a named share
under 75%. Wyoming placed 28 of 121 and kept 11.

Twice the run reached the two hours a background command may take here
(in batches 14 and 19), and the maps still being checked were stopped
partway (Professional Papers 490 and 107, Bulletin 1192); each was checked
again on its own, so every number here is from a check that ran to its end.
Those two batches' costs were not recorded.

| Maps of (year in the database; the census puts two a band apart) | Maps | Sections found | Pass | Review | Fail | No line |
|---|---|---|---|---|---|---|
| 2000 on | 3 | 5 | 5 | 0 | 0 | 0 |
| 1980 to 1999 | 36 | 78 | 16 | 32 | 15 | 15 |
| 1950 to 1979 | 48 | 109 | 11 | 53 | 29 | 16 |
| Before 1950 | 8 | 17 | 0 | 3 | 12 | 2 |

| | Maps | Sections found | Pass | Review | Fail | No line |
|---|---|---|---|---|---|---|
| Batch 1 (1997 to 2011) | 5 | 15 | 5 | 1 | 0 | 9 |
| Batch 2 (1991 to 1994) | 5 | 7 | 4 | 3 | 0 | 0 |
| Batch 3 (1990 to 1991) | 5 | 7 | 0 | 7 | 0 | 0 |
| Batch 4 (1990) | 5 | 11 | 8 | 3 | 0 | 0 |
| Batch 5 (1985 to 1988) | 5 | 12 | 0 | 6 | 2 | 4 |
| Batch 6 (1982 to 1984) | 5 | 18 | 3 | 3 | 11 | 1 |
| Batch 7 (1981 to 1982) | 5 | 5 | 0 | 3 | 2 | 0 |
| Batch 8 (1979 to 1981) | 5 | 9 | 1 | 7 | 0 | 1 |
| Batch 9 (1978 to 1979) | 5 | 13 | 2 | 5 | 6 | 0 |
| Batch 10 (1974 to 1977) | 5 | 5 | 0 | 4 | 1 | 0 |
| Batch 11 (1973) | 5 | 5 | 1 | 4 | 0 | 0 |
| Batch 12 (1973) | 5 | 7 | 3 | 4 | 0 | 0 |
| Batch 13 (1965 to 1967) | 5 | 11 | 2 | 8 | 1 | 0 |
| Batch 14 (1964 to 1965) | 5 | 23 | 0 | 8 | 7 | 8 |
| Batch 15 (1963 to 1964) | 5 | 13 | 2 | 7 | 2 | 2 |
| Batch 16 (1959 to 1963) | 5 | 13 | 1 | 8 | 0 | 4 |
| Batch 17 (1953 to 1959) | 5 | 13 | 0 | 2 | 11 | 0 |
| Batch 18 (1935 to 1951) | 5 | 7 | 0 | 2 | 3 | 2 |
| Batch 19 (1900 to 1928) | 5 | 15 | 0 | 3 | 10 | 2 |
| **All** | 95 | 209 | 32 | 88 | 56 | 33 |

## What a batch costs

Vision calls are the model's replies added to the cache; the decision
model's are counted apart (1,255 replies for the state, no refusals:
the first state run on a token of its own).

| | Files | Download | Check, five at once | Vision calls |
|---|---|---|---|---|
| Batch 1 | 6 | 127 MB | 17.5 min, the largest check 6.4 GB | 390 |
| Batch 2 | 5 | 35 MB | 5.0 min | 124 |
| Batch 3 | 9 | 76 MB | 9.1 min | 214 |
| Batch 4 | 7 | 104 MB | 17.1 min | 292 |
| Batch 5 | 12 | 32 MB | 11.6 min | 439 |
| Batch 6 | 18 | 57 MB | 16.6 min | 586 |
| Batch 7 | 8 | 40 MB | 5.6 min | 167 |
| Batch 8 | 9 | 60 MB | 6.8 min | 214 |
| Batch 9 | 8 | 89 MB | 36.0 min, most of it PP 1024 | 319 |
| Batch 10 | 5 | 26 MB | 2.7 min | 99 |
| Batch 11 | 10 | 49 MB | 3.6 min | 127 |
| Batch 12 | 10 | 53 MB | 6.5 min | 218 |
| Batch 13 | 24 | 74 MB | 12.3 min | 333 |
| Batch 14 | 21 | 149 MB | not recorded: stopped, two maps checked again | not recorded |
| Batch 15 | 22 | 62 MB | 20.6 min | 505 |
| Batch 16 | 16 | 66 MB | 18.7 min | 476 |
| Batch 17 | 16 | 1,107 MB, MF-14's one PDF 1,045 MB | 21.2 min | 421 |
| Batch 18 | 33 | 97 MB | 16.1 min | 360 |
| Batch 19 | 22 | 1,366 MB, PP 107's 1,287 MB | not recorded: stopped, PP 107 checked again | not recorded |
| **All** | 261 | 3,669 MB | over 4 hours | over 5,284 |

## Batches 1 to 4 (2026-12-19): 1990 to 2011

Three born-digital maps, then scans: 30′ × 60′ and 1:50,000 maps, and the
Coal Investigations maps of the Kaiparowits Plateau. Born-digital and
coloured scans place well; the reviews are mostly the geology (white
drawings, no legend read, a share named under 75%) and two heights read
too low on I-1937.

| Map | Files | What happened |
|---|---|---|
| OF-2010-1334 (2011), Cottonwood Mountain quadrangle, 1:24,000 | 1 | **A and B pass** (r 0.978 and 0.996), 94 and 97% named. |
| I-2655 (2004), Kanab 30′ × 60′, 1:100,000 | 1 | **A and B pass** (r 0.990 and 0.978, 200 m either way along), 95% named. |
| I-2645-A (2002), central Marysvale volcanic field, 1:100,000 | 1 | **A passes** (r 0.990, on a vector stroke), 89% named. |
| OF-98-581 (1998), Oquirrh Mountains, 1:50,000 | 2 | **Nine sections, B to J, none with a line.** The map plate is a faded grey mosaic of quadrangles; lines between OCR'd letters (C r 0.86, E r 0.48) and window lines did not fit. A not found. |
| I-2547 (1997), central Escalante Desert, 1:50,000 | 1 | A is placed (r 0.987, 90 m along) and a review: 76% of what colour can check is another unit's (Tsr in Tt's, Tt in Qep's). |
| GQ-1722 (1994), Hatch Rock quadrangle, 1:62,500 | 1 | **A passes** (r 0.992), 78% named. |
| MF-2250 (1994), Nutters Hole quadrangle, 1:24,000 | 1 | A is placed (r 0.997, RMSE 20 ft) and a review: a white line drawing, nothing named. |
| C-144 (1993), Horse Flat quadrangle, 1:24,000 | 1 | **A and B pass** (r 0.972 and 0.999), 88 and 91% named. |
| C-137 (1991), Horse Mountain quadrangle, 1:24,000 | 1 | **A passes** (r 0.996), all named. B a review on low relief (r 0.933), 51% named. |
| C-140 (1991), Fourmile Bench quadrangle, 1:24,000 | 1 | A a review on low relief (r 0.959), 76 ft under the ground; Qal in Kw's colour. |
| I-1937 (1991), Nephi 30′ × 60′, 1:100,000 | 1 | Three reviews. B is placed (r 0.982) with colours against names. **A, 95 km, fits its first 20 km and lies 2,000 to 3,000 ft under the ground from 30 km on** (r 0.894); D is 724 ft under the ground along its whole length (r 0.991). No C recorded. |
| OF-91-124 (1991), Panaca Summit and Prohibition Flat quadrangles, 1:24,000 | 2 | A and B placed (r 0.995 and 0.990) and reviews: white line drawings, A 29% named. A's line found as a bent line from its letters. |
| OF-91-433 (1991), Oak City area, surficial, 1:31,680 | 4 | Nothing found. Its sections are a generalized one along the Sevier River valley, lettered by place names, and one along Big Gully with only B′. |
| C-129 (1990), Needle Eye Point quadrangle, 1:24,000 | 1 | A placed (r 0.994) and a review: coloured, but nothing named. |
| C-130 (1990), East of the Navajo quadrangle, 1:24,000 | 1 | A placed (r 0.994) and a review: no legend read (one unit named). |
| C-131 (1990), Ship Mountain Point quadrangle, 1:24,000 | 1 | A placed (r 0.994) and a review: 62% named, a third of it not divided between its units. |
| C-132 (1990), Petes Cove quadrangle, 1:24,000 | 1 | A a review (r 0.987), 109 ft above the ground; all named. |
| I-1981 (1990), Price 30′ × 60′, 1:100,000 | 2 (plate and preview) | Nothing found. The one long drawing on the plate, under the text, looks like a stratigraphic diagram, not a section: to check by eye. |
| I-1999 (1990), Nevershine Hollow area, 1:50,000 | 1 | **A and B pass** (r 0.991 and 0.999), 97 and 99% named. |
| I-2108 (1990), Bryce Canyon National Park, 1:24,000 | 2 (plate and preview) | **A to D pass**; one C a review for 80 m along. **Read twice**, from the plate and from its preview: seven records for four letters. |

## Batches 5 to 9 (2026-12-19): 1978 to 1988

Open-File reports of the 1980s, Coal Investigations maps and the first
Professional Papers. 6 pass and 24 are reviews of 57 records; 21 fail.
Most fails are one of two things: heights 4,600 to 5,300 ft under the
ground with the shape right (OF-82-778, OF-79-1656 B), or every section of
a map at the end of the search (OF-82-834, C-83).

| Map | Files | What happened |
|---|---|---|
| OF-88-646 (1988), Promontory Mountains, bedrock, 1:100,000 | 2 | Nothing found. |
| OF-88-699 (1988), cross-sections and pamphlet, 1:24,000 | 4 | A, E and F placed (r 0.97 to 0.98) and reviews for RMSE 227 to 600 ft. **B's heights not read**: its top flat at 4,000 ft, 3,634 ft under the ground. C fails 230 m along, a white drawing. |
| OF-87-152 (1987), 1:24,000 | 3 | B and C placed (r 0.977, 0.976) and reviews: no legend read. A has no line (the line between its OCR'd letters r 0.93, but 740 m along). |
| OF-85-119 (1985), Shivwits and West Mountain Peak quadrangles, 1:24,000 | 2 | A a review 150 m along (r 0.981). B has no line. |
| OF-85-120 (1985), Castle Cliff and Jarvis Peak quadrangles, 1:24,000 | 2 | A and B have no line (lines of their length tried, r 0.79 to 0.92). |
| OF-84-683 (1984), Cricket Mountains, 1:24,000 | 3 | **B and F pass** (r 0.989, 0.998). C a review; A fails (r 0.647, one blank region over 95% of it); D fails at the end of the search; E has no line. |
| C-95 (1983), Butler Valley quadrangle, 1:24,000 | 3 | A and B placed (r 0.988, 0.998) and reviews: no legend read. |
| OF-82-1093 (1982), Old Woman Plateau quadrangle, 1:24,000 | 2 | **A passes** (r 0.999) on a line bent from its letters. |
| OF-82-778 (1982), The Tetons quadrangle, 1:24,000 | 5 | **A to D fail with their heights 4,584 to 5,046 ft under the ground**, the shape right (r 0.90 to 0.98, 134 to 229 ft without the offset): the axis read some 5,000 ft low. No legend read. |
| OF-82-834 (1982), Patterson Pass and Crater Island NW quadrangles, 1:24,000 | 5 | **A to E fail, all at the end of the search** (four at ±800 m), the tops in no relation to the ground: the map placed wrong by the look of it. 75 to 97% named. *2026-12-22: it is upside down: 41°15′ at the top was read as 41.0. Mirrored about the map's foot all five fit at r 0.999 (`FAILED_SECTIONS.md`).* |
| OF-83-725 (1982), Tecoma and Lucin quadrangles, 1:24,000 | 2 | Nothing found. |
| C-90 (1981), Canaan Peak quadrangle, 1:24,000 | 1 | A placed (r 0.998) and a review: no legend read. B fails at the end of the search. |
| OF-81-1213 (1981), Steamboat Mountain and Bible Spring quadrangles, 1:24,000 | 2 | A placed (r 0.997) and a review; B fails 250 m along. Both 1% named, the drawing not divided between its units. |
| OF-81-247 (1981), southeastern Stansbury Mountains, 1:48,000 | 2 | Nothing found. |
| OF-81-319 (1981), Ferron Canyon quadrangle, 1:24,000 | 1 | A a review 120 m along (r 0.994): no legend read. |
| OF-81-658 (1981), Pilot Peak and adjacent quadrangles, 1:24,000 | 3 | **D passes** (r 0.999). C and E reviews for RMSE 252 and 158 ft. No A or B recorded. |
| PP 1166 (1981), Sunnyside coal-mining district, 1:62,500 | 3 | A placed on one sheet (r 0.986) and a review, nothing named; A on another sheet has no line. |
| C-84 (1980), Big Hollow Wash quadrangle, 1:24,000 | 1 | A placed (r 1.000) and a review: no legend read. |
| OF-80-491 (1980), Johns Peak quadrangle, 1:24,000 | 2 | A and B placed on bent lines (r 0.991, 0.981) and reviews. |
| C-82 (1979), Emery West quadrangle, 1:24,000 | 2 | A a review 90 m along (r 1.000), 57% named. |
| C-83 (1979), Flagstaff Peak quadrangle, 1:24,000 | 2 | A and B fail at −800 and −600 m. |
| OF-79-1612 (1979), Miners Cabin Wash and Buckhorn Springs quadrangles, 1:24,000 | 2 | B placed (r 0.999) and a review; A fails at the end of the search. Both nothing named. |
| OF-79-1656 (1979), Pinto Spring quadrangle, 1:24,000 | 2 | A placed (r 0.998) and a review, 51% named. **B 5,303 ft under the ground**, the shape near (365 ft without the offset), as OF-82-778's. |
| PP 1024 (1979), East Tintic mining district, 1:9,600 | 4 | **D passes** (r 0.999); A, B and C placed (r 0.998 to 0.999) and reviews for the geology. A second A, on another sheet, 559 ft under the ground; **E's top taken above the drawing**, 828 ft over the ground. 36 minutes. |
| C-80 (1978), Collet Top quadrangle, 1:24,000 | 2 | **A passes** (r 0.995), all named. |

## Batches 10 to 14 (2026-12-19): 1964 to 1977

The Kaiparowits coal maps of 1973, then Professional Papers, Bulletins and
a Water-Supply Paper. 6 pass and 28 are reviews of 51 records; 9 fail.

| Map | Files | What happened |
|---|---|---|
| MF-874 (1977), Cooper Canyon quadrangle, 1:24,000 | 1 | A and B placed (r 0.995) and reviews: white drawings, nothing named. |
| MF-875 (1977), Burnt Timber Canyon quadrangle, 1:24,000 | 1 | A placed (r 0.994) and a review: nothing named. |
| PP 971 (1977), Confusion Range, 1:125,000 | 1 | Nothing found. |
| C-74 (1975), Henrieville quadrangle, 1:24,000 | 1 | A placed (r 0.994) and a review: no legend read. |
| MF-579 (1974), Southam Canyon quadrangle, 1:24,000 | 1 | A fails (r 0.775 on the line, nothing named). |
| C-55 to C-66 (1973), ten quadrangles of the Kaiparowits Plateau, 1:24,000 | 2 each | **C-57 A, C-60 A, C-63 A and C-66 A pass** (r 0.997 to 1.000). The other eight sections are placed (r 0.973 to 1.000) and reviews: a named share of 40 to 71%, colours against names, or (C-59 A, C-64 A) 91 ft above the ground and RMSE 213 ft. C-61 A's line is a window line. |
| PP 516-D (1967), Tintic Valley, gravity and aeromagnetic, 1:125,000 | 3 | A a review 180 m along (r 0.933). |
| WSP 1836 (1967), upper Sevier River basins, 1:250,000 | 13 | **A and C pass** (r 0.985, 0.989, 250 to 270 m along). B a review 600 m along. **D and F are reviews that are wrong**: D's top flat at 6,400 ft under a ridge to 9,000 (r 0.258, let through as "low relief" on 3,178 ft of it), F's flat under the ground's rise. |
| PP 518 (1966), Weber Delta district, 1:62,500 | 4 | A placed on two sheets (r 0.998, 0.999, RMSE 11 and 15 ft) and reviews: nothing named. |
| Bulletin 1186 (1965), Cedar Mesa–Boundary Butte area, 1:62,500 | 2 | A a review (r 0.947), 68% named. |
| Bulletin 1190 (1965), Montezuma Canyon area, 1:62,500 | 2 | A placed on one sheet (r 0.999) and a review; on the other it fails 380 m along. |
| PP 490 (1965), Flaming Gorge area, 1:48,000 | 4 | Eleven sections. A, B, E, F and K reviews (r 0.857 to 0.993, E 380 m and K 340 m along); G and J fail along the line; C, D, H and I have no line. Stopped by the time limit, checked again. |
| Bulletin 1125 (1964), White Canyon area, 1:48,000 | 5 | Nothing found. |
| Bulletin 1142-K (1964), Eureka quadrangle, 1:24,000 | 2 | A placed (r 0.998) and a review: colours against names on 46%. |
| Bulletin 1142-L (1964), Tintic Junction quadrangle, 1:24,000 | 2 | A a review (r 0.976): no legend read. |
| Bulletin 1192 (1965), Temple Mountain district, 1:24,000 | 8 | Eleven records for three letters over its sheets. **B passes by placement** (r 0.989) and is a review, 70% named. **Two As and a B have heights near 0 ft, 5,766 to 6,138 ft under the ground** (not read); a C 760 ft above it; the rest fail along the line or have no line. Stopped by the time limit, checked again. *2026-12-22: the two at 0 ft are plate 6's sections of the Camp Bird 12 workings, 290 ft long, with heights from an assumed datum, laid on another mine's lines (`FAILED_SECTIONS.md`).* |

## Batches 15 to 19 (2026-12-19): 1900 to 1964

Professional Papers, Bulletins, a Lake Bonneville series and a folio. 3
pass and 22 are reviews of 61 records; 26 fail. Batch 17 failed 11 of 13.

| Map | Files | What happened |
|---|---|---|
| Bulletin 1181-S (1964), Paradise quadrangle, 1:24,000 | 3 | A and B placed (r 0.999) and reviews, 4 and 29% named. |
| GQ-241 (1964), Orem quadrangle, 1:24,000 | 2 | **B passes** (r 0.997); A placed (r 0.999) and a review, 45% named. |
| PP 415 (1964), Thomas and Dugway Ranges, 1:31,680 | 4 | **E passes** (r 0.989) on a bent line. B, C and D placed and reviews; A fails (r 0.453). |
| PP 454-D (1964), Little Cottonwood and Bells Canyons, glaciation, 1:24,000 | 4 | Nothing found. |
| Bulletin 1132 (1963), Deer Flat area, 1:24,000 | 5 | A placed (r 0.998) and a review; B fails (r 0.792). A and B on another sheet have no line. |
| PP 363 (1963), Capitol Reef area, 1:62,500 | 4 | A to D placed (r 0.994 to 0.998) and reviews: 51 to 71% named, colours against names. |
| PP 257-C (1962), southern Cache Valley, 1:55,000 | 3 | Nothing found. |
| PP 389 (1962), Cedar Mountain quadrangle, 1:24,000 | 2 | A placed (r 1.000) and a review, 72% named. |
| Bulletin 1087-H (1960), Clay Hills area, 1:62,500 | 2 | A placed (r 0.991) and a review: colours against names on 55%. |
| Bulletin 1069 (1959), Thomas Range fluorspar district, 1:12,000 | 4 | **B passes** (r 0.996). A and C reviews (C on a window line). Five other readings of A and B on other sheets have no line. |
| Bulletin 1072-O (1959), Naval Oil-Shale Reserve No. 2, 1:48,000 | 3 | A fails at the end of the search. |
| Bulletin 1021-E (1956), Comb Ridge, 1:63,360 | 1 | Nothing found. |
| Bulletin 1007 (1955), Uinta River–Brush Creek area, 1:63,360 | 6 | A fails: its top flat along the frame, 1,292 ft above the ground. *2026-12-22: the map is 380 mm out: the catalogue's north edge, 40.417, is not the map's, which goes past 40°30′ (`FAILED_SECTIONS.md`).* |
| MF-14 (1954), Granite Mountain area, 1:12,000 | 1 PDF of 1,045 MB | D and F placed (r 0.946, 0.980) and reviews. **A, B and C take the frame's pale fill for the land, 1,250 to 1,380 ft above the ground**; E fails 230 m along. |
| PP 257-A (1953), northern Utah Valley, 1:62,500 | 5 | **A, B, C, E and F fail**: white drawings of lake deposits on 100 to 800 ft of relief, their tops along boxes and labels, not the ground. No legend read. |
| PP 226 (1951), Paunsaugunt region, 1:63,360 | 6 | B a review 230 m along (r 0.923). |
| PP 220 (1950), Zion Park region, 1:125,000 | 6 | C a review at the end of the search (r 0.899, 739 ft above); B fails; **B and C look like two drawings read as one**, a step at 43 km. A and D have no line. |
| WSP 993 (1946), Cedar City and Parowan Valleys, 1:63,360 | 6 | Nothing found. |
| Bulletin 865 (1936), Monument Valley–Navajo Mountain region, 1:96,000 | 5 | A and B fail (r 0.17, 0.53), 37 and 85 km long. |
| PP 177 (1935), Gold Hill mining district, 1:62,500 | 6 | Nothing found. |
| Bulletin 793 (1928), Castlegate, Wellington and Sunnyside quadrangles, 1:62,500 | 3 | A, C and F placed (r 0.959 to 0.997) and reviews: no legend read. C on a window line. |
| PP 80 (1913), San Francisco and adjacent districts, 1:62,500 | 1 | Nothing found. |
| PP 77 (1912), Park City district, 1:25,000 | 2 | Nothing found. |
| PP 107 (1919), Tintic mining district, 1:62,500 | 7 (1,287 MB) | **Seven records for A to D, all fail**, 290 to 800 m along, four 830 to 1,500 ft above the ground; E has no line on two sheets. Stopped by the time limit after 30 minutes; checked again on its own, 7 minutes with its renders cached. |
| Folio 65 (1900), Tintic special | 9 | **S1 to S3 fail with their heights 3,514 to 5,320 ft under the ground**, S1's shape right (r 0.983, 166 ft without the offset). 23 minutes. *2026-12-22: S1's base is lettered 4,000 feet above sea level; S3 is S2's strip read upside down (`FAILED_SECTIONS.md`).* |

## Seen and not fixed

- **A plate and its preview read as two plates**, as Oregon's OF-90-312:
  I-2108 (B, C and D twice) and I-1981. `state.py add` takes every PDF the
  Warehouse lists, `plate-1-preview.pdf` with `plate-1.pdf`.
- **Heights read too low on I-1937**: D 724 ft under the ground along its
  length, A from 30 km of 95 on. A constant offset does not fail them.
- **OF-98-581**: nine sections on a sheet of their own, no line on a faded
  grey map plate.
- **Heights some 5,000 ft low, the shape right**: OF-82-778 A to D,
  OF-79-1656 B, Folio 65's three strips; and near 0 ft on Bulletin 1192.
  Utah's ground is high (5,000 to 7,000 ft), and an axis read low by its
  base or a label stands out. Ten fails.
  **Fixed 2026-12-20** (PLAN.md) for OF-82-778 and OF-79-1656 B: their
  scales are in metres, read in feet (3.28 times exaggerated as read). A
  to D and B are reviews, OF-82-778 A, C and D passing on placement (r
  0.977 to 0.982, RMSE 68 to 73 ft) with no legend read. Folio 65 is the
  folio strips' item; Bulletin 1192 stays. **Folio 65 2026-12-20**
  (PLAN.md): its strips print "4000 feet above sea level"; read so, S2 is
  a review (r 0.90, 163 ft); S1 and S3 are not read and fail still.
- **A top taken from the frame or a box, not the land**: MF-14 A to C
  (the frame's pale fill), Bulletin 1007 A, PP 1024 E, OF-88-699 B, the
  white drawings of PP 257-A.
- **Reviews that should fail**: WSP 1836 D (r 0.258) and F, flat tops
  under a ridge, let through as reviews on "low relief" of 3,178 ft.
  **2026-12-20** (PLAN.md): left reviews (r 0.26, error under the
  relief); Blake chose the narrow rule, which fails only an error above
  the ground's relief or r below 0.
- **Every section of a map at the end of the search**: OF-82-834 (five),
  C-83 (two), as Wyoming's PP 495-D: the map placed wrong.
- **Two drawings read as one**: PP 220 B and C, a step at 43 km.
- **Two hours is the most a background command may run here**, and
  `state.py run` with several batches passes it on old maps; the check
  stopped partway is marked not finished, as it should be. Run old maps
  in fewer batches a call.
- **No legend read on scans whose legend is not boxes** (small boxes
  beside their names, a correlation chart, a description with no boxes).
  **Fixed in part 2026-12-20** (PLAN.md): where a map has no legend from
  anything else, the columns under its EXPLANATION, DESCRIPTION and
  CORRELATION headings are read by a vision model; C-90 A, C-95 A and B, OF-82-778 D and Bulletin 793 C and F pass.
- **Maps with no section, sorted by eye (2026-12-20, PLAN.md)**: of 15,
  7 have sections that were drawn and missed (PP 80 and PP 971, coloured
  sections beside their maps; OF-83-725, six lettered line sections on
  sheet 2; OF-81-247, OF-88-646 turned 90°, OF-91-433, Bulletin 1021-E);
  6 have none to find (maps, hydrology, mine plans, well and water
  profiles); PP 177 is one PDF of the whole report, its plates not looked
  at.
  **2026-12-20** (PLAN.md): a boxed drawing's scale is read by a vision
  model where OCR reads none. OF-83-725's six sections are reviews (r 0.99
  and up, 80 to 180 ft high); OF-91-433's two have no line; PP 80, PP 971,
  OF-81-247, OF-88-646 and Bulletin 1021-E give nothing still (no scale
  printed, or none read).
