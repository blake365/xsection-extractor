# Wyoming

USGS maps with a plate on the Publications Warehouse, added five at a time,
newest first (`tools/state.py`), the whole state before anything is fixed
(Blake, 2026-12-09). Run after Oregon, from 2026-12-14, with the pipeline
as it was at 806ecd0 (v0.2.0) and the decision model on through Wrangler,
as Oregon was; the two compare one for one, the first three states do not.
Every batch is a first run. Each map gets a line from the log and the
numbers; the check plots of every section placed were looked at, the
plates only where a result asked, and printed sections are not counted.

Wyoming has 266 maps with sections, 221 from the USGS; 71 of those have a
listed plate and are not an older edition: 2 from 2000 on, 16 from 1980 to
1999, 41 from 1950 to 1979 and 12 older. Two pairs are one quadrangle under
two numbers, a Coal Investigations map and the Open-File report before it
(Point of Rocks, C-120 and OF-81-869; Bitter Creek NW, C-121 and
OF-80-489); both of each are run.

**All 71 were run on 2026-12-14, in fifteen batches. 208 records: 11
pass, 69 are reviews, 41 fail and 87 have no line.** Eleven maps gave no
section: two born-digital maps, six publications of the 1950s to 1970s and
three folios of two quadrangles each (Folios 141, 142 and 173), on whose
structure sheets no map face was found. No check failed or reached the
time limit.

| Maps of | Maps | Sections found | Pass | Review | Fail | No line |
|---|---|---|---|---|---|---|
| 2000 on | 2 | 0 | 0 | 0 | 0 | 0 |
| 1980 to 1999 | 16 | 24 | 2 | 12 | 5 | 5 |
| 1950 to 1979 | 41 | 133 | 8 | 34 | 27 | 64 |
| Before 1950 | 12 | 51 | 1 | 23 | 9 | 18 |

Every record is on a scan. By placement alone 28 pass; the geology makes
reviews of 17 of them, most for a legend not read or a named share under
75%. Oregon placed 29 of 123 and kept 18; Montana's first run, by
placement alone, passed 33 of 206.

The state cost 1,158 MB of downloads, 196 minutes of checking and 3,928
vision calls (Blake: the pace is fine for his limits); the decision model
answered 526 questions. It sorted 241 plates, 125 of them not boxed for
having no section drawn, and classed 94 drawings: 59 coloured, 18
patterned (read by texture), 9 plain and 8 form lines. It dropped no frame
as not a section. No Wrangler refusals.


| | Maps | Sections found | Pass | Review | Fail | No line |
|---|---|---|---|---|---|---|
| Batch 1 (1989 to 2008) | 5 | 5 | 1 | 3 | 1 | 0 |
| Batch 2 (1983 to 1989) | 5 | 8 | 0 | 6 | 1 | 1 |
| Batch 3 (1980 to 1983) | 5 | 8 | 1 | 2 | 1 | 4 |
| Batch 4 (1977 to 1980) | 5 | 4 | 0 | 2 | 2 | 0 |
| Batch 5 (1975 to 1977) | 5 | 11 | 0 | 3 | 0 | 8 |
| Batch 6 (1969 to 1974) | 5 | 46 | 2 | 8 | 15 | 21 |
| Batch 7 (1964 to 1969) | 5 | 15 | 0 | 5 | 1 | 9 |
| Batch 8 (1963 to 1964) | 5 | 27 | 0 | 6 | 4 | 17 |
| Batch 9 (1963) | 5 | 7 | 0 | 4 | 2 | 1 |
| Batch 10 (1961 to 1962) | 5 | 7 | 2 | 1 | 3 | 1 |
| Batch 11 (1957 to 1961) | 5 | 9 | 2 | 4 | 1 | 2 |
| Batch 12 (1929 to 1956) | 5 | 22 | 2 | 2 | 1 | 17 |
| Batch 13 (1907 to 1928) | 5 | 17 | 0 | 7 | 4 | 6 |
| Batch 14 (1904 to 1906) | 5 | 20 | 1 | 15 | 4 | 0 |
| Batch 15 (1903) | 1 | 2 | 0 | 1 | 1 | 0 |
| **All** | 71 | 208 | 11 | 69 | 41 | 87 |

## What a batch costs

Vision calls are the model's replies added to the cache; the decision
model's are counted apart, for the state as a whole.

| | Files | Download | Check, five at once | Vision calls |
|---|---|---|---|---|
| Batch 1 | 8 | 60 MB | 7.8 min | 205 |
| Batch 2 | 11 | 83 MB | 12.8 min, most of it OF-83-748 | 268 |
| Batch 3 | 16 | 152 MB | 16.7 min, most of it OF-81-869 and OF-80-489 | 244 |
| Batch 4 | 10 | 36 MB | 5.4 min | 139 |
| Batch 5 | 13 | 63 MB | 5.9 min | 153 |
| Batch 6 | 21 | 113 MB | 40.6 min: PP 495-D 40, PP 495-C 27 | 642 |
| Batch 7 | 25 | 133 MB | 21.1 min, most of it Bulletin 1107-H | 580 |
| Batch 8 | 25 | 69 MB | 15.7 min, most of it Bulletin 1147-F | 353 |
| Batch 9 | 13 | 49 MB | 5.3 min | 192 |
| Batch 10 | 25 | 78 MB | 11.2 min | 212 |
| Batch 11 | 30 | 117 MB | 17.2 min, most of it Bulletin 1078's eighteen plates | 281 |
| Batch 12 | 36 | 63 MB | 12.8 min | 346 |
| Batch 13 | 13 | 65 MB | 11.7 min | 192 |
| Batch 14 | 14 | 67 MB | 8.4 min | 114 |
| Batch 15 | 2 | 10 MB | 3.2 min | 7 |
| **All** | 262 | 1,158 MB | 196 min | 3,928 |

## Batches 1 to 4 (2026-12-14): 1977 to 2008

Two born-digital maps, then scans: Coal Investigations maps and the
Open-File reports of the same quadrangles, and three Professional Papers.
2 pass and 13 are reviews of 25 found; the reviews are placed sections
whose geology does not pass, most with no legend read.

| Map | Files | What happened |
|---|---|---|
| SIM-3053 (2008), Upper Cretaceous and Tertiary strata and coal stratigraphy, 1:100,000 | 3 | Nothing found on three born-digital sheets, at the normal size or twice it. |
| SIM-2835 (2004), Peach Orchard Flat quadrangle, 1:24,000 | 1 | Nothing found: born-digital, an 11-page PDF of which two pages were looked at as plates. |
| C-141 (1992), Elkol quadrangle, 1:24,000 | 1 | **A passes** (r 0.994, RMSE 37 ft), all named. |
| I-2280 (1992), Precambrian rocks of the Medicine Bow Mountains, 1:50,000 | 1 | B is placed (r 0.995) and C nearly (170 ft above the ground); both reviews at 36% and 30% named, B with Xmg in Wc's colour. A fails 710 m along. |
| C-120 (1989), Point of Rocks quadrangle, 1:24,000 | 2 | A is a review (r 0.963, 70 m along): coloured and divided, but no legend read. |
| C-121 (1989), Bitter Creek NW quadrangle, 1:24,000 | 2 | A is a review (100 m along, r 0.874 on 463 ft of relief): no legend read. |
| PP 1460 (1988), Casper Mountain, 1:20,000 | 1 | A has no line on any map face. |
| C-91 (1985), Maverick Spring quadrangle, 1:24,000 | 1 | A is a review (r 0.964), 64% named, Qal in Kc's colour on a third of it. |
| OF-85-216 (1985), Logan 30 x 60 minute, 1:100,000 | 3 | C is a **review 17,950 ft above the ground** (r 0.967): its heights about 3.3 times the ground's, feet read as metres by the look of it, on the one line of its length. A constant offset does not fail it. Only C found; two of three plates not boxed. *2026-12-22: the kilometre tick 3 runs into 10,000 ft and was read as 30000; its line is wrong too (`FAILED_SECTIONS.md`).* |
| OF-83-748 (1983), Pine Mountain–Oil Mountain area, 1:31,680 | 4 | A, B and C are placed (r 0.962 to 0.992) and reviews: white line drawings, no legend read. D fails 500 m along. 12 minutes. |
| PP 1049-D (1983), thorium and rare-earth deposits, southern Bear Lodge Mountains, 1:24,000 | 2 | A and B are placed (r 0.973 and 0.985): A a review for 116 ft above the ground, B for 26% named. C, found on the plate turned, has no line. |
| OF-81-717 (1981), Seminoe Dam SE quadrangle, 1:24,000 | 3 | A and B have no line on any map face. |
| OF-81-869 (1981), Point of Rocks quadrangle, 1:24,000 | 4 | A has no line. The earlier map of C-120's quadrangle; there, A is placed. 16 minutes. |
| C-85 (1980), Ragan quadrangle, 1:24,000 | 1 | **A passes** (r 0.978), 92% named. |
| OF-80-489 (1980), Bitter Creek NW quadrangle, 1:24,000 | 6 | A fails 380 m along, a flat top with no legend read. The earlier map of C-121's quadrangle. 16 minutes. |
| OF-80-52 (1980), Pats Bottom quadrangle, 1:24,000 | 2 | A fails at the end of the search, its top 1,000 ft above the ground on 307 ft of relief; no legend. *2026-12-22: its top is the lower edge of the map's sheet; the drawing is on a strip pasted below it (`FAILED_SECTIONS.md`).* |
| OF-80-53 (1980), Appel Butte quadrangle, 1:24,000 | 2 | A fails at the end of the search; 94% named. |
| OF-80-648 (1980), Four Bar J Ranch quadrangle, 1:24,000 | 2 | A is placed on low relief (r 0.922, RMSE 29 ft) and a review: 13% named, the drawing not divided between its units. |
| PP 932-B (1978), Eocene rocks of the Teton Range, 1:38,500 | 1 | Nothing found, at the normal size or twice it. |
| C-77 (1977), Scaper Reservoir quadrangle, 1:24,000 | 3 | A is a review on low relief (r 0.958, RMSE 22 ft), 93% named. |

## Batches 5 to 8 (2026-12-14): 1963 to 1977

Coal maps of the 1970s, then Professional Papers and Bulletins with many
plates. 2 pass and 22 are reviews of 99 records; 55 have no line. Batches
6 and 7 cost 642 and 580 vision calls (Blake: the pace is fine for his
limits); PP 495-C and PP 495-D, eleven and three plates with 37 sections
between them, took most of batch 6.

| Map | Files | What happened |
|---|---|---|
| C-78 (1977), The Gap SW quadrangle, 1:24,000 | 3 | A is a review on low relief (r 0.921, RMSE 52 ft). |
| C-79 (1977), Saddle Horse Butte quadrangle, 1:24,000 | 3 | A is a review on low relief (r 0.919, RMSE 50 ft), 99% named. |
| OF-76-794 (1976), Tullis quadrangle, 1:24,000 | 3 | A is a review 210 m along (r 0.963): no legend read. |
| OF-75-195 (1975), Oriva quadrangle, 1:24,000 | 2 | A has no line. |
| PP 855 (1975), Sage and Kemmerer quadrangles, 1:62,500 | 2 | **Seven sections, none with a line.** All on plate 2; the one line of its length tried for each did not fit (r 0.32 to 0.45) and none was found between letters. The map plate rightly not boxed. |
| OF-74-36 (1974), Fortin Draw quadrangle, 1:24,000 | 2 | A fails 250 m along, on a line followed as pixels; 99% named. |
| OF-74-98 (1974), Gap quadrangle, 1:24,000 | 3 | A fails at the end of the search, its top 150 ft above the ground. |
| PP 495-C (1970), Granite Mountains area, 1:126,300 | 11 | Sixteen records on three plates, letters B to U with K and M twice; fourteen have no line. E is a review with r 0.45 at the end of the search, S fails. Its map plate placed by twelve graticule labels. 27 minutes. |
| PP 495-D (1970), Wind River Basin, 1:250,000 | 3 | **D and P pass** (r 0.919 and 0.971). Twenty-one white line drawings, 50 to 130 km long and named 80 to 99% from a legend of 53 units; their shapes fit (r 0.89 to 0.98), but eleven fail and six are reviews at or near the end of the search, thirteen of them at −800 m: the map plate, placed by twelve graticule labels (RMS 4 pt, 6 km from where its face was found), is off by more than the search. M is a review 12,100 ft above the ground, its heights read about twice too large. 40 minutes. |
| PP 594-M (1969), Fort Hill quadrangle, 1:62,500 | 2 | B fails at the end of the search; six have no line. The map plate was placed by its labels at 1:125,000, 25 km from where a face found 0.2% off its size put the lines; D and F were then turned down as drawn 2.0 times too long at that scale. The label fit at another scale won over a good face. *2026-12-22: B and F are on the map's east edge, from the one letter read; the printed lines fit at r 0.99 (`FAILED_SECTIONS.md`).* |
| PP 609 (1969), Tepee Creek quadrangle, 1:62,500 | 2 | A to E are reviews, all placed close (r 0.866 to 0.974, 10 to 100 m along): shape tests on high relief and 18 to 93% named. |
| WSP 1576-I (1969), Wind River Indian Reservation, 1:125,000 | 3 | A has no line. |
| PP 594-A (1968), Wind River Formation, south-central Wind River Basin, 1:63,360 | 5 | Nothing found on five plates, three not boxed. |
| Bulletin 1107-H (1964), Pumpkin Buttes area, 1:24,000 | 9 | A fails 760 m along (r 0.04), a drawing of a third of its line; A again, B and E have no line. 20 minutes. |
| Bulletin 1147-D (1964), southern Powder River Basin, 1:62,500 | 6 | A to E have no line: all on plate 4, none found on the map plates. |
| Bulletin 1147-F (1964), Crooks Gap, 1:48,000 | 11 | Eleven records for five letters on eleven plates, A five times. E is a review 430 m along (r 0.982); A, B and D fail, B's top a triangle 3,500 ft high. |
| Bulletin 1164 (1964), Beaver Rim area, 1:62,500 | 9 | Ten records, two plates each lettered from A, none with a line on any map face. |
| Bulletin 1181-J (1964), Upton quadrangle, 1:62,500 | 1 | A fails at the end of the search, the right shape (r 0.864); 71% named. |
| Bulletin 1063-H (1963), Clifton quadrangle, 1:24,000 | 2 | A and B are placed (r 0.996 and 0.999, RMSE 49 and 23 ft) and reviews at 52% and 54% named. |
| Bulletin 1063-I (1963), Fanny Peak quadrangle, 1:24,000 | 2 | A, B and C are placed (r 0.996 to 0.999, RMSE 22 to 32 ft) and reviews at 46 to 68% named. |

## Batches 9 to 12 (2026-12-14): 1929 to 1963

Bulletins of the Black Hills, the Powder River Basin and the Wind River
Basin, all scans. 6 pass and 11 are reviews of 45 records; 21 have no
line, twelve of them Bulletin 804's.

| Map | Files | What happened |
|---|---|---|
| Bulletin 1121-E (1963), Nefsy Divide quadrangle, 1:48,000 | 3 | A and B are placed (r 0.987 and 0.938) and reviews at 36% and 32% named. |
| Bulletin 1121-M (1963), Inyan Kara Mountain quadrangle, 1:48,000 | 2 | A and B are placed (r 0.994 and 0.993, RMSE 55 and 40 ft) and reviews: no legend read. |
| Bulletin 1141-F (1963), Fort Laramie area, 1:31,680 | 3 | A has no line. |
| Bulletin 1141-N (1963), Newcastle area, 1:48,000 | 2 | A fails (r 0.55), part of its top 450 ft above the ground. |
| Bulletin 1142-C (1963), Precambrian iron near Atlantic City, 1:6,000 | 3 | A fails 230 m along (r 0.64), a section of 1 km. |
| Bulletin 1107-G (1962), Hiland–Clarkson Hill area, 1:31,680 | 7 | **B passes** (r 0.987, 81% named). A is a review 150 m along, 50% named. |
| Bulletin 1127 (1962), Strawberry Hill quadrangle, 1:24,000 | 6 | Nothing found on six plates, at the normal size or twice it. |
| Bulletin 1063-B (1961), Dewey quadrangle, 1:24,000 | 2 | **A passes** (r 0.999, RMSE 40 ft). B fails 500 m along with the right shape (r 0.993 there). |
| Bulletin 1082-J (1961), Carlile quadrangle, 1:24,000 | 7 | A and B fail, A twice read (once with no line); B read as a drawing 0.12 km long, 300 ft under the ground. |
| Bulletin 1087-J (1961), Lost Creek schroeckingerite deposits, 1:63,360 | 7 | Nothing found on seven plates. 11 minutes. *2026-12-22: it has 48 records since; 46 are logs of trench walls at 1:240, not sections (`NO_LINES.md`).* |
| I-332 (1961), part of southwestern Wyoming, 1:250,000 | 1 | Nothing found, at the normal size or twice it. |
| WSP 1490 (1960), Platte County, 1:125,000 | 4 | A fails 16,800 ft above the ground: by the plot, one frame holds two drawings, one above the other, and the heights are read across both. A second A, on another plate, has no line. |
| Bulletin 1074-F (1959), Miller Hill area, 1:48,000 | 3 | D has no line. |
| Bulletin 1078 (1959), Buffalo–Lake DeSmet area, 1:48,000 | 18 | **C and F pass**; A, B, D and E are placed (r 0.989 to 0.999) and reviews: A and B at 72% and 73% named, D at 53%, E for Qp in Qls's colour. 17 minutes. |
| WSP 1377 (1957), Goshen County, 1:93,000 | 4 | Nothing found; three of four plates not boxed. |
| Bulletin 1021-I (1956), Devils Tower National Monument, 1:4,800 | 3 | A fails 520 m along at a scale where the limit is 12 m. |
| Bulletin 1030-I (1956), uranium deposits in the Red Desert, 1:63,360 | 13 | B twice and C, each on a plate of its own, have no line. |
| Bulletin 1027-B (1955), Crazy Woman Creek area, 1:48,000 | 6 | **A passes** (r 0.991, 91% named). B and C are placed (r 0.996 and 0.997) and reviews for colours against names on 62% and 42% of them. |
| C-23 (1954), Lake De Smet area, 1:48,000 | 2 | **C passes** (r 0.980, all named). A and B have no line. |
| Bulletin 804 (1929), Hanna and Carbon basins, 1:62,500 | 10 | **Twelve sections, none with a line**, lettered A to P along the map, all on one plate. |

## Batches 13 to 15 (2026-12-14): 1903 to 1928

Three Bulletins and a Professional Paper of the 1910s and 1920s, then eight
folios at 1:125,000. 1 pass and 23 are reviews of 39; 27 of the 39 are
folio strips.

| Map | Files | What happened |
|---|---|---|
| Bulletin 806-D (1928), Rock Creek oil field, 1:63,360 | 2 | E fails at the end of the search, 5,000 ft under the ground, no legend read. A and C have no line. |
| PP 145 (1926), Oregon Basin, Meeteetse and Grass Creek Basin, 1:62,500 | 3 | A and C have no line; A's one line of its length did not fit (r −0.08). |
| Bulletin 543 (1914), part of Lincoln County, 1:125,000 | 2 | C is placed (r 0.925) and a review at 53% named; F and G reviews 530 and 400 m along; E and I fail (r 0.56 and 0.51). D and H have no line. |
| Folio 173 (1910), Laramie–Sherman, 1:125,000 | 4 | **Nothing recorded**: a folio of two quadrangles, each sheet one of them; "folio structure sheet, but no map face found" on both structure sheets. |
| Folio 150 (1907), Devils Tower, 1:125,000 | 2 | S1 to S4 are reviews, S1 in place (r 0.866), S2 to S4 410 to 460 m along; named 24 to 55%. S5 fails, its top read along a slant to 9,700 ft. *2026-12-22: S5 is no strip: the slice of map under S4 (`FAILED_SECTIONS.md`).* |
| Folios 141 and 142 (1906), Bald Mountain–Dayton and Cloud Peak–Fort McKinney, 1:125,000 | 4 each | **Nothing recorded**, as Folio 173: two quadrangles each, no map face found on the structure sheets. |
| Folio 127 (1905), Sundance, 1:125,000 | 2 | **S2 passes** (r 0.945, 93% named). S3 to S7 are reviews 410 to 760 m along, the right shape (r 0.885 to 0.985). S1 fails, its top a flat line at 8,200 ft; S8 fails, its top read along a slant. *2026-12-22: S8 is no strip: a slice of the map between S7 and the map's foot (`FAILED_SECTIONS.md`).* |
| Folio 128 (1905), Aladdin, 1:125,000 | 2 | S1 to S5 are reviews, 550 to 800 m along (r 0.74 to 0.98), S3 and S5 about 500 ft under the ground. |
| Folio 107 (1904), Newcastle, 1:125,000 | 2 | S2, S3, S5, S6 and S7 are reviews 460 to 800 m along, every one to the same side and the right shape (r 0.951 to 0.985). S4 fails at 800 m; S1 fails reversed (r −0.93), 1,800 ft under the ground. Named 23 to 54%. |
| Folio 91 (1903), Hartville, 1:125,000 | 2 | S1 fails 3,000 ft under the ground; S2 is a review **4,630 ft under the ground** (r 0.877 without the offset). |

## Seen and not fixed

Roughly in order of the sections each costs.

- **Lines not found for sections drawn on plates of their own**: 87 have
  no line. Bulletin 804's twelve, lettered along the map (*again*, Idaho's
  Bulletins 713 and 803); PP 495-C's fourteen, Bulletin 1164's ten, PP
  855's seven, PP 594-M's six, Bulletin 1147-D's five, Bulletin 1147-F's
  seven. The decision model rightly left the map plates unboxed; lines
  were looked for on them and not found. Where the one straight line of a
  section's length was tried it was not taken (PP 855's seven, PP 145 A,
  PP 495-D L).
  **Less since 2026-12-14** (PLAN.md): PP 855's lines run edge to edge,
  their plain letters in the left margin unread; a line from the letter
  read to the margin letter passes six and reviews one. PP 594-M's C, E
  and G pass the same way (A and D by its face kept). Bulletin 804 is
  lettered A–B, C–D: read so, its twelve records are its eight drawings,
  A a review, the rest still with no line.
- **Folio strips placed far along their lines**: 20 of the 27 strips read
  are reviews, most 400 to 800 m along at 1:125,000 (the review limit is
  312 m; the shape at that offset is right). Folio 107's five all lie to
  one side. *Again* (Montana's Folios 24 and 55 at 1:250,000).
  Looked at 2026-12-14: within a folio they mostly lie to one side, on
  faces within 0.3% of their size, so by the look of it the 1890s base
  maps' own error; a review is what they are, and they are left so.
  **2026-12-20** (PLAN.md): Folio 107 S4, read with sea level at its drawn
  base, is a review (r 0.951, 136 ft), S2 within 155 ft.
- **Same letters on several plates**: PP 495-C (K and M twice), Bulletin
  1147-F (A five times), Bulletin 1164, Bulletin 1030-I, Bulletin 1082-J,
  WSP 1490 (batches 6 to 12). *Again.*
- **A label fit off by more than the search**: PP 495-D, thirteen white
  line drawings of 50 to 130 km at −800 m, the end of the search, their
  shapes right (batch 6). Its map plate placed by twelve labels at RMS 4
  pt, 6 km from where its face was found.
- **No legend read**: the coloured coal maps C-120, C-121, OF-80-489 and
  OF-80-52, Bulletin 1121-M, OF-76-794, Bulletin 806-D, and OF-83-748's
  white line drawings, so sections placed well are reviews (batches 1 to
  13).
- **Placed well and short of 75% named**: Bulletins 1063-H and 1063-I's
  five (46 to 68%), Bulletin 1078 A, B and D (72%, 73%, 53%), Bulletin
  1121-E's two (36%, 32%), and most folio strips (23 to 55%) (batches 8 to
  14).
- **Heights read wrong, and a review all the same**: OF-85-216 C 17,950 ft
  above the ground (heights about 3.3 times the ground's, feet read as
  metres by the look of it), PP 495-D M 12,100 ft above, Folio 91 S2
  4,630 ft under (batches 2, 6 and 15). A constant offset alone does not
  fail a section; at this size it should. *Again* (Oregon's folio strips).
  **Fixed 2026-12-14** (PLAN.md): an offset larger than the ground's
  relief, or heights read under 0.6 times exaggerated, fail; all three do.
- **Folios of two quadrangles**: Folios 173, 141 and 142, nothing recorded;
  each sheet is one quadrangle of the folio's bounds and no face was found
  on the structure sheets (batches 13 and 14). Like OF-2000-351's Turner
  plate in Oregon and PP 367.
- **A plate placed by labels at another scale over a good face**: PP
  594-M's map, a face found 0.2% off its size at 1:62,500 replaced by a
  label fit at 1:125,000 that put its lines 25 km away; D and F then
  turned down as drawn 2.0 times too long (batch 6). A regression of
  2026-12-13's plates at their own scale.
  **Fixed 2026-12-14** (PLAN.md): the face is kept; A and D pass, F
  fails.
- **Strip and section tops read along a slant or a frame line**: Folio 127
  S1 and S8, Folio 150 S5, Bulletin 1147-F B (batches 8, 13 and 14).
  **2026-12-20** (PLAN.md): Folio 127 S1 was read upside down, from the
  wrong side of its strip; read from its other side it is a review (r
  0.946). S8 and Folio 150 S5 read no better so and fail still.
- **One frame holding two drawings**: WSP 1490 A, read 16,800 ft above
  the ground (batch 11).
- **Born-digital maps with nothing found**: SIM-3053 and SIM-2835 (batch
  1); SIM-2835 is an 11-page PDF of which two pages were looked at.
- **One quadrangle under two numbers**: C-120 and OF-81-869, C-121 and
  OF-80-489; the later map places its A, the earlier does not (batches 1
  to 3).
- **No legend read on scans whose legend is not boxes** (small boxes
  beside their names, a correlation chart, a description with no boxes).
  **Fixed in part 2026-12-20** (PLAN.md): where a map has no legend from
  anything else, the columns under its EXPLANATION, DESCRIPTION and
  CORRELATION headings are read by a vision model; C-121 A passes.
