# Ozarks and Leadville held-out baseline

The fifth and sixth runs on maps the pipeline was never tuned on: USGS maps
of the Ozark National Scenic Riverways in Missouri (`areas/ozarks.json`) and
of Leadville, the Tenmile Range and Holy Cross in Colorado
(`areas/leadville.json`). Sources were frozen in commit 35d7dee before
anything was run (e138979 marked four of them as ZIPs after `fetch` refused
them; nothing had been checked). Run once with the code at e138979 on
2026-12-08, before any change for them. Later fixes are scored against this.

They are the first sets run after 2026-12-08's changes: drawings laid along
their lines at their own length, the map's colours against the section
(`map_match`), names against colours (`name_check`), a swatch's colour over
a stray label on born-digital plates. None of those had been tried on a map
it was not fitted to.

## How the sets were chosen

Four areas were surveyed from the census (`census.db`): cells of 1° by 0.75°
ranked by the USGS maps with cross sections whose centre lies in them,
weighted toward series that have had a plate on the Publications Warehouse.
Each map's files were then looked up through the Warehouse's publication
service and index page.

| Area | USGS maps with sections | With a plate | |
|---|---|---|---|
| Ozarks, Missouri | 17 | 17 | chosen: flat-lying rocks and low relief, all born-digital |
| Leadville, Colorado | 19 | 11 | chosen: alpine relief, an 1898 folio to 2020 |
| Chiricahua Mountains, Arizona | 19 | 4 | left: its I-maps have no file |
| Southern Vermont | 15 | 10 | left: recent maps by the authors of SIM 3491 and SIM 3542 |

A set is the USGS maps tagged with a cross section whose centre lies in the
area's box. NGMDB's inventory of the two boxes lists 24 and 48 maps with
sections; the others are state survey maps, or maps centred outside the
box, and are not in the sets. The plate counts for the two areas left are
from the Warehouse's listings; their page sizes were not checked.

Page sizes were checked before freezing. Left out of Leadville
(`sources/unavailable.json`): GQ-788, 863, 932, 933 and 967 (envelope
scans, 9 x 12 in), OF-97-738 (a pamphlet), I-563 and I-1909 (no file).
Four Ozark plates are a PDF inside a ZIP.

Printed sections were counted by eye from pictures of the plates, about
1,000 px across. Mine drawings on PP 235's plates 5 to 20 are not counted
(one tunnel section was seen on plate 11; plates 14 to 18 were not looked
at).

## Result

| | Ozarks | Leadville | Both |
|---|---|---|---|
| Maps | 17 | 11 | 28 |
| Printed, at map scale | 22 | 40 | 62 |
| Found as sections | 21 | 23 | 44 |
| Pass | 12 | 10 | 22 |
| Review | 6 | 6 | 12 |
| Fail | 3 | 4 | 7 |
| Needs trace | 0 | 3 | 3 |
| Records that are not a printed section | 2 | 6 | 8 |
| Did not finish | 0 | 1 map | |

Pass or review: 34 of 62 printed, 55%. The earlier sets' first runs gave 2
of 33 (Moab), 3 of 28 (Death Valley), 8 of 34 (New Jersey and New York) and
18 of 63 (Great Smoky Mountains). The Ozarks are easier than any of those:
every plate is born-digital and each carries one or two sections.

## Per map

Ozarks:

| Map | Printed | Result |
|---|---|---|
| I-2618 Greer (1998) | 1 | review: r 0.97, RMSE 63 ft at -40 m; 446 ft of relief |
| I-2653 Eminence (1999) | 2 | A and B pass (r 0.98, 0.99; RMSE 20 and 22 ft) |
| I-2722 Powder Mill Ferry (2000) | 1 | pass: r 0.99, 25 ft |
| I-2749 Winona (2001) | 1 | review: r 0.94, 31 ft; 360 ft of relief |
| I-2719 Low Wassie (2002) | 1 | A, the printed section, fails: r 0.80 at +320 m, and the map's colours say +350 m, so the line is off along itself. A second record, B, passes (r 0.98 over 218 ft of relief): another drawing on the sheet, not looked at |
| I-2767 Stegall Mountain (2002) | 2 | A review (r 0.98 at +90 m; the map says +70 m); B fails, r 0.13 |
| I-2801 Wilderness and Handy (2003) | 2 | B passes; A fails, r 0.47 at +710 m, its line from two letter positions |
| I-2775 Fremont (2003) | 1 | review: r 0.97, 28 ft |
| I-2803 Van Buren South (2004) | 1 | review: r 0.94, 84 ft |
| I-2802 Van Buren North (2005) | 1 | review: r 0.95, 35 ft |
| SIM 2979 Piedmont Hollow (2008) | 2 | A and B pass (r 0.99; RMSE 12 and 9 ft) |
| SIM 2980 Cedargrove (2008) | 1 | pass: r 1.00, 18 ft |
| SIM 3073 Round Spring (2009) | 1 | not found: the plate was read as a scan with no section on it |
| SIM 3161 Alley Spring (2012) | 1 | A passes; a second record, B, fails at r -0.06 (the sheet prints a coloured geophysical profile) |
| SIM 3248 Jam Up Cave and Pine Crest (2013) | 1 | pass: r 0.99, 13 ft |
| SIM 3280 Spring Valley and West Plains (2015), 1:100,000 | 2 | A and B pass (r 0.95, 0.97), 95 and 75 km long, their lines on the other sheet |
| SIM 3320 Montauk (2015) | 1 | pass: r 0.97, 19 ft |

Leadville:

| Map | Printed | Result |
|---|---|---|
| Folio 48, Tenmile District special folio (1898), 1:31,680 | 12 | none read. The sections are framed drawings on two sheets of their own, six of them running up the page; the folio reader looks for strips lying on a map and returned six "strips", all failing at RMSE near 10,000 ft |
| PP 235, west slope of the Mosquito Range (1953), 1:12,000, 20 plates | 8 | all eight found on plate 2, their lines on plate 1: D and G pass; A, C, E, H review (r 0.99 to 1.00, 40 to 90 m along); B fails (line by its length only); F no line |
| Bulletin 1162-D, northern Tenmile Range (1963) | 3 | all found; A and C no line, B fails |
| PP 726-C, Leadville 30-minute quadrangle (1972), 1:125,000 | 2 | A and B pass (r 0.98, 0.99) |
| I-830, Holy Cross (1974), sections on their own sheet | 5 | four found: B passes, A review, C and D fail (r 0.54, 0.17) |
| PP 956, Minturn 15-minute quadrangle (1977), 1:48,000 | 3 | none found |
| I-2656, Wolcott (1998) | 2 | B passes, A review (r 1.00 both; A is 132 ft RMSE) |
| SIM 3170, eastern Vail 30 x 60 (2011), 1:100,000 | 1 | pass: r 1.00, 65 ft |
| SIM 3271, Mount Sherman (2013) | 2 | A and B pass (r 1.00, 21 ft) |
| SIM 3400, Leadville North (2018) | 1 | pass: r 1.00, 21 ft |
| SIM 3451, Homestake Reservoir (2020) | 1 | did not finish: 74 minutes into merging the sheet's polygons when the run's two-hour limit stopped it. No record |

## What went wrong, by how many sections it cost

Not diagnosed beyond what the records, logs and plate pictures show.

1. **A folio whose sections are not strips (12).** Folio 48.
2. **Plates read as holding no section (4).** PP 956 and SIM 3073: "raster,
   0 section(s)". SIM 3073's page is vector artwork with no text layer.
3. **Found and not placed, or placed by length alone (6).** Bulletin
   1162-D's three, PP 235 B and F, I-2801 A.
4. **Placed wrongly (4).** I-830 C and D, I-2767 B; I-2719 A, 320 m along
   its own line.
5. **One section of five not found (1).** I-830.
6. **A sheet too heavy to finish (1).** SIM 3451, in GEOS's polygon union.
7. **Other drawings taken for sections (2 records, and Folio 48's 6).**

## What held from the day's changes

- **The map's colours speak where 3DEP is weakest.** All six Ozark reviews
  have a clear colour match (clearness 0.41 to 0.70). It puts five within
  10 m of where they were placed, and I-2767 A at +70 m (the pass limit is
  60 m; 3DEP says +90 m). Of the 17 Ozark records with a clearness of 0.25
  or more, 15 are within 100 m of their place. The two that are not are
  both fails: I-2719 A at +350 m, where 3DEP says +320 m, and I-2767 B,
  which fits the ground nowhere (r 0.13).
- **It agrees with 3DEP on the sharp fits.** I-2656 A and B: 0.93 and 0.98
  clear, +10 m and 0. SIM 3271 A and B: 0.91 and 0.75, both 0.
- **Where it is not clear it should not be read.** SIM 3248 A passes 3DEP
  at +10 m and the colours match best at -740 m with a clearness of 0.20;
  I-2719 B at -510 m with 0.13.
- The usage limit was not reached: 932 vision replies. The 27 maps that
  finished took 121 minutes of checking between them, five at a time; PP
  235 took 31 minutes, I-830 14 and SIM 3280 13.

## Cost

Two hours of wall time, all of the last 74 minutes on SIM 3451. 932 vision
calls.

## After the first fix: SIM 3451 finishes (2026-12-08)

`lines.contacts_and_faults` merged every earlier polygon for each polygon
of a section, to find the edges it shares with them: work that grows with
the square of their number. It now finds the earlier polygons within reach
through an index. On all 229 records the lines came out the same (15,813
of them, by count and length per type), and no section moved.

| | Baseline | Now |
|---|---|---|
| Found, of 62 printed | 44 | 45 |
| Pass | 22 | 23 |
| Review | 12 | 12 |
| Did not finish | 1 map | 0 |

SIM 3451 A passes in 2 min 42 s: r 0.996, RMSE 49 ft at +50 m. But it has
42,406 polygons, a 54 MB record. About 200 of them are the section (91% of
its area); the rest are the marks of its fill patterns, each drawn as a
tiny filled shape, 37,733 of them in one grey and named Ygs. A pass on its
surface, not yet on what it holds.

## After the second fix: pattern marks are not polygons (2026-12-08)

`section._without_pattern_marks`: a colour is a pattern's ink if it has
fifty fills under 0.004 in² and either that many lie on a larger fill of
another colour or it has no larger fill of its own; its small fills are
dropped. SIM 3451 A goes from 42,406 polygons to 351 and its record from
54 MB to 1.9 MB; its fit is unchanged. Tried on the records of the other
46 sections drawn with vector fills first: it drops nothing on any, and a
full recheck moved no other section. A near-black block from 11.3 to 14.7
km, 15% of the section's area, has no unit; not looked at on the plate.

## After the third fixes: the two plates read as holding no section (2026-12-08)

- **PP 956.** The locator had boxed all three sections; no tick label was
  read in them, because the plate sets its elevations sideways, reading up
  the scale. `section._end_axis` reads a located drawing's end strip again
  turned each way when the upright read gives no axis
  (`labels.ocr_region(turn=)`). A passes (r 0.993, RMSE 126 ft), C is a
  review (r 0.88, 432 ft low), B fails (-530 m along its line).
- **SIM 3073.** The locator, at 45 dpi, passed over its one section, an
  inch high on a sheet 44 in wide. A map on which no plate gives a section
  is now looked at again at 90 dpi (`vtrace.FRAMES_CLOSER_DPI`). A passes:
  r 0.994, RMSE 14 ft.

| | Baseline | Now |
|---|---|---|
| Found, of 62 printed | 44 | 49 |
| Pass | 22 | 25 |
| Review | 12 | 13 |
| Fail | 7 | 8 |
| Needs trace | 3 | 3 |

Pass or review: 38 of 62, 61%. Still to do from the list above: Folio 48's
twelve framed sections, the six found and not placed, the four placed
wrongly, I-830's fifth.

Full recheck, now over every map with a sheet fetched (88): nothing else
moved but Bulletin 951 in the Moab set, where two of four sections never
found before are now read (no line yet). Eight other maps with no section
got the closer look and still have none (PP 349-C, PP 274-F, PP 508, PP
638 and four envelope scans); it cost 174 vision calls.

## After the fourth fix: Folio 48's ruled sections (2026-12-08)

The Tenmile folio's two section sheets repeat the map's neatline and carry
no map. Each section hangs from a ruled line down to a base ruled at "9000'
above Sea level", at the map's scale; one sheet's run across the page, the
other's up it. `folio.find_ruled_sections` finds the frame (the widest pair
of rules that is the map's size), the rules, and each section's surface as
the top of what stands on its base. The base height is read by OCR beside
the rules' ends, by the reading most sections give (three of twelve read
3,000). The rules are spaced to fit the sheet: where a section runs is the
pair of letters in the map's margins, A to F down its sides and G to M
along its top and bottom, read by a vision model (`vtrace.margin_letters`;
Tesseract read two or three of six). The lines are a little oblique.

| | Baseline | Now |
|---|---|---|
| Folio 48: read, of 12 printed | 0, and 6 false strips | 12 |
| Review | 0 | 8 (C, F, G, H, J, K, L, M) |
| Fail | 6 | 4 (A, B, D, E) |

r at the best offset is 0.73 to 0.98 and the bias -70 to +270 ft, so the
9,000 ft base and the scale hold. Both sets and all: 61 of 62 found, 25
pass, 21 review, 12 fail, 3 untraced; pass or review 46 of 62, 74%.

**The sheet's sections agree on a shift of the map.** The east-west
sections that fit (B, C, E, F: r 0.93 to 0.98) all sit +250 to +390 m along
their lines, and the north-south ones (G to M) +90 to +300 m. Two sets of
lines at right angles, each agreeing with itself: the map as georeferenced
lies some 330 m east and 150 m north of the ground, as a graticule of 1898
on a datum older than NAD27 would. B and E fail only for that offset (the
review limit at this scale is 317 m). Not corrected.

