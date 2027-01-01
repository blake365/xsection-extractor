# Release data quality, 0.6.1

What was known to be wrong, or not known to be right, in the data of release 0.6.1 (2026-12-31). The document for 0.6.0
is [`DATA_QUALITY_v0.6.0.md`](DATA_QUALITY_v0.6.0.md).

**Found since** (2026-12-31), besides what issue 1 lists: the edges of bodies on colored scans were jagged and some lay off their contacts. 0.6.2 has them read again.

## What the release holds

3,352 sections from 1,088 USGS maps published from 1894 to 2026, in 45 states and the District of Columbia: 68,051 km of section line, 101,318 unit polygons, 19,243 faults.
**2,240 pass and 1,112 are for review.** They are the sections of 0.6.0, each in the same place (issue 7).

| | Pass | Review | Fail |
|---|---|---|---|
| Placement: the line and the heights against 3DEP (`QAPlacementStatus`) | 2,534 | 818 | held out |
| Geology: legend, names, colors (`QAGeologyStatus`) | 2,909 | 367 | 76 |
| Both (`QAStatus`) | 2,240 | 1,112 | held out |

By state: California 422, Colorado 316, Nevada 259, Wyoming 220, Utah 197, Arizona 192, Washington 187, Montana 161, Idaho 148, Pennsylvania 117, Virginia 112, Oregon 109, Tennessee 101, New Mexico 83, Vermont 57, Texas 57, North Carolina 47, Arkansas 45, South Dakota 42, Michigan 41, New York 39, Missouri 37, New Jersey 37, Massachusetts 34, Georgia 32, Maryland 32, Maine 29, Nebraska 29, Alabama 25, Kentucky 20, West Virginia 19, Connecticut 17, Oklahoma 14, Wisconsin 11, South Carolina 11, Rhode Island 11, Indiana 10, Minnesota 7, Ohio 6, Florida 4, New Hampshire 4, Louisiana 3, North Dakota 3, the District of Columbia 2, Kansas 2, Mississippi 1.
Every USGS map of the lower 48 with an open plate has been run. Alaska, Hawaii and the territories have not.

**A row for every section** is in [`docs/quality/v0.6.1.csv`](../quality/v0.6.1.csv): its status, correlation, RMSE, offset along the line, bias
(section minus 3DEP), polygons, share of its area named and unidentified, faults, and how it was read and placed. It is made from a built release by

    uv run python tools/release_quality.py ~/bsg-cross/release --csv docs/quality/v0.6.1.csv

**Held out**, and listed in `manifest.json`: 27 sections known to be wrong (issue 1), 41 with no unit named on any polygon, and
34 from state survey maps whose terms are not confirmed. Sections that fail, or have no line, are not in a release at all:
[`FAILED_SECTIONS.md`](../../FAILED_SECTIONS.md), [`NO_LINES.md`](../../NO_LINES.md).

## How far to trust a pass

- **Its place**: the ground along its line is the surface it draws. The median RMSE is 17 m. That can be right for a line a few millimeters of map from the
  printed one (issue 1).
- **Its units**: enough of it is named with units of the map's legend, and nothing contradicts the names. **Nobody has checked the names one by one.**
  A person has accepted two sections and corrected some others (`ReviewStatus`); nearly every other one was judged by the pipeline alone. Two sections have parts that a person
  approved on the review page, `ngmdb:10733:B` (placement, geology and faults) and `ngmdb:109163:A` (placement and faults): `Review.Parts` and the table `SectionReviews` say which and by whom.
- 534 sections pass their placement outside a limit by one of four rules: for flat ground, for a printed line that the map itself shows, for a drawing a little high or low, or because they fit where
  they lie. `QAPlacementNotes` says which and by how much ([`SPEC.md`](../../SPEC.md) §10.3). Under a quarter inch of relief on the map, none of them is given to a line the map doesn't bear out.
- 248 sections lie on a line whose ends an AI assistant read off the plate by eye, and 18 on maps it placed by points. `GeoreferenceMethod` says so for each. The ground was asked of them as of any other.

## Issues, most serious first

### 1. Sections in the wrong place

Before 0.6.0 the 374 sections that are new since 0.5.0, or on another line, were searched for: is there another place on its map where the ground fits its surface far better? 38 had one. The 23 strongest of
those, and the new reviews whose line is hardly on ink, were looked at on their maps: four were wrong. In nearly all the others the line runs between its letters, and the other place is chance. The passes of 0.5.0 were searched the same way then. **These 27 are held
out** ([`sources/known_wrong.json`](../../sources/known_wrong.json) says why for each):

| Sections | Why |
|---|---|
| PP 292 C, F (`ngmdb:4266`), PP 162 I (`ngmdb:4160`), PP 479 B (`ngmdb:4484`), PP 495-C E (`ngmdb:4507`), PP 1339 F (`ngmdb:74263`), PP 1424-A A (`ngmdb:16507`), I-514-A E (`ngmdb:1256`), I-2174 A (`ngmdb:10167`), GQ-504 B (`ngmdb:975`), WSP 1254 A (`ngmdb:24288`), WSP 1000 B (`ngmdb:24193`), OF-69-328 C (`ngmdb:53766`), OF-74-92 A (`ngmdb:42921`) | on a wrong line, or with one end wrong |
| OF-95-261 C, D, H (`ngmdb:40301`), PP 726-A A (`ngmdb:5018`), WSP 1774 D (`ngmdb:24951`), OF-76-703 A (`ngmdb:15402`) | on a line that is none: from one small map of the sheet to another, or off the map |
| OF-81-658 A (`ngmdb:12108`), GQ-1801 H (`ngmdb:13137`), WSP 1377 D (`ngmdb:24359`) | the line strays from the printed one |
| I-2607 D (`ngmdb:32196`), and the folio strips `ngmdb:2333:S1`, `ngmdb:2463:S4` and `ngmdb:2477:S2` | the line is right and the heights are misread |

**Six of them were in 0.5.0**, and none in 0.6.0, all reviews: `ngmdb:40301` C, D and H, `ngmdb:5018:A`, `ngmdb:24951:D` and `ngmdb:15402:A`. Don't use them.

Two released sections have the name of one held out, from another sheet of the same map: `ngmdb:4266:C` and `ngmdb:53766:C`. The first is not known to be wrong. The second is: see below.

**Found since 0.6.1, still in it, and out of the next release: 16 sections.** Don't use them. All 11 of OF-69-328 (`ngmdb:53766`, Fresno): its sheets are printed at about 1:150,000 and were placed at the catalog's 1:126,720, so they lie
miles off, on ground so flat that four of them pass. Six of the 11 are also divided by types of water and not of rock, as are OF-66-21 A, C, D and E of plate 7 (`ngmdb:52793`) and WSP 1656 C (`ngmdb:24848`), which lie in the right place.

**Found since 0.6.1, still in it, and mended for the next release: shapes hidden under others, on born-digital sections.** Publishers' files keep what the drawing covers, and where two shapes overlapped the smaller was taken for the rock, seen or not. On 39 of the 371 born-digital sections more than 1% of the rock has
the unit of something that isn't printed there, on eight more than 5%: `ngmdb:70025` A, C, D, E and F, `ngmdb:115708:F`, and two that have another cause (`ngmdb:71619:B`, `ngmdb:96385:A`). Single bodies can also come in many pieces, worst on `ngmdb:107166:A` (834 bodies, 321 when mended), with a contact drawn between each two.
`tools/printed_colors.py` measures it.

**Still in, and off by less:**

- PP 382-A B (`ngmdb:4381`), a review, lies on a map placed 8 to 12 mm off: 60 m on the ground.
- PP 413 B (`ngmdb:247`), a pass, turns 460 m too far east; its western leg is up to 160 m off its line. WSP 1878 C (`ngmdb:25096`), a pass, is laid straight
  where its line goes from well to well, within 3 mm of it.
- 25 reviews are laid on a line that bends where the map's ink doesn't, or straight where their drawing says it bends, or on one hardly on ink; `QAPlacementNotes` says so. The reviews of 0.5.0 among them have not all been looked at on their maps.
- A fault of the search: it can't tell places apart on flat ground, and a section whose surface was misread fits nowhere.

273 sections would fit the ground best 400 m or more along their line from where they lie. 113 of them pass their placement, nearly all on small-scale maps, because they fit where they lie as well:
the ground varies little over that distance, or `QAPlacementNotes` says what was allowed. 66 sections have a correlation under 0.5: they are on nearly flat ground, where only the heights and the printed line are evidence.

### 2. Unit names can be wrong

Measured by eye on 40 sections with the names worked out: 90% of the area is under its own unit
and 5% under a wrong one ([`VECTORIZING.md`](../../VECTORIZING.md)). Of 16 passes picked at random one had a large area wrongly named. Neither was measured again for this release.

`UnitAssignment` says how each polygon got its unit. Of 101,318: a label a vision model read on the drawing 65,166; the legend's color (exact, born-digital plates) 15,762;
the pattern or place in the drawing 4,337; the section's or map's own color 2,714; the unit's name in words 1,506; none 10,421. Trust exact colors most, and patterns and places least.

- **10,421 polygons have no unit** (`UNID1`, `UNID2`, …, one to each fill color), most of them small: the median section has 99.5% of its area named. 335 sections are under
  75%, 106 under 36%. Some fell in 0.6.0 because they are read down to their base since then, where a drawing often has rock that the legend doesn't name.
- **Names cut short or run on.** Of 18,013 units 723 have a symbol and no name, about 159 a whole description for a name, and some a name with `…` where the legend's scan was cut.
- **Rock that was not read.** 19 sections have one or two polygons: a line and a surface with almost no geology. I-2725 A (`ngmdb:28120`), a pass, lacks its four uppermost units, and its rock begins 57 m under its surface.
- **Drawings still cut short.** Fifteen sections stop at the lowest number read on their height scale, up to half an inch of paper above the drawing's base ([`OPEN_ISSUES.md`](../../OPEN_ISSUES.md) lists them).

### 3. Shapes on scans are traced, not measured

On scans, line drawings and folio strips (2,981 of the 3,352 sections) a vision model outlines the bodies and their edges are moved to where the tint changes. Edges on plain line
drawings and patterned rock can be off by a few millimeters of paper, thin beds are sometimes merged, and corners are cut. The 371 born-digital sections have the publisher's own shapes.
The model's replies are cached, so a build is repeatable; asked again it would draw some bodies differently.

- **Printed strokes counted as bodies**, mostly mended. On 13 born-digital sections 30% or more of the polygons are still under 0.6 point wide, where 0.6.0 had 39 such sections: thin beds drawn true on some, strokes in a unit's own color on others. The rock between them is
  right, and they take up almost no area: drop polygons thinner than that before counting any. Sixteen sections still have to be read again for this: the 14 of `ngmdb:19721`, `ngmdb:34288:D` and `ngmdb:97427:A`.
- **Many polygons.** 180 sections have more than 75, where the median is 22. Some are finely drawn (`ngmdb:107166:A`, 834); on others each dash of a coal bed is a body (`ngmdb:15087:A`) or a pattern's marks are (`ngmdb:81090:A`).
- A frame that holds two drawings can bring in the rock of the other. Every section was searched for a wide empty band within its rock and those new to the list were looked at; one whose two drawings nearly touch would be missed. The four held out for it before are mended.

### 4. Contacts and faults are not told apart on scans

99,522 of the lines between units are `contact or fault, not distinguished`, against 34,293 contacts and 19,243 faults. Faults on scans and strips are those a vision model pointed out.
They were all read again for 0.6.0, in pieces where the drawing is large: the 2,684 scanned sections in both releases have 13,329 faults there, where they had 8,620. On 21 sections with 111 faults marked, 89% are found, and 96% of the lines are faults. The marks are an AI assistant's and no person has
checked them, and the reading was improved on them ([`FAULT_PLAN.md`](../../FAULT_PLAN.md)). A section with none listed can still have some.

Born-digital sections miss faults too: on 87 of them, 57% of the faults their authors map across the line show on the section, 72% where the section is well placed. A few have other strokes among their faults: `ngmdb:30333:A` lists 560, and dip ticks on `ngmdb:100752:A` and drill cores on `ngmdb:108478:A` are listed as faults.

**Fault kinds.** 0.5.0 gave 2,210 lines a kind (`thrust fault` and the like) that was mostly wrong. A kind is given now only where the legend names a single one: 18 lines on three maps. All others are `fault`.

### 5. Heights

Drawings are laid at the sea level they print (`VerticalDatum` is "source sea level"). The 589 folio strips sit high: a median of 22 m above 3DEP, 439 of them above it. 21 sections of any kind are off
by more than 250 m (`QABiasMeters`), the most PP 663-B B at 693 m and Folio 55 S7 at 567 m. All are reviews but `ngmdb:2435:S2`, which passes as drawn low, with a note saying so. Use folio strips at their maps' scale: at 1:125,000,
1 mm is 125 m.

### 6. Ages and links

- Of 18,013 units 10,758 have an age as printed and 16,109 a link to an interval; where no age is printed the link is by the symbol's letter (`Method` says so).
- Three units have an age that their symbol rules out: `Tbb Tdb` on `ngmdb:30333`, `Tel` on `ngmdb:68889` and `Sp` (serpentinite) on `ngmdb:14706`, the first two with descriptions taken in with another's.
- Names are linked to Macrostrat (6,076 units) and Geolex (8,015) by place and age. A name shared by several formations can have several links, and all are `close`.
- `GeoMaterial` is empty and the legend has no heading rows.

### 7. What changed since 0.6.0

The same 3,352 sections under the same identifiers. No line, land surface, height or picture changed. `Since` in `manifest.json` lists the 163 sections whose record changed and the 97 maps whose GeoPackage did, and `LastChanged` in
`catalog.geojson` says of every section which release last changed it.

- **Print that was read as rock is gone** from born-digital sections: strokes, the boxes behind labels, slivers along a cut, and the logs of drill holes. The changed sections had 19,166 polygons and have 13,044. The worst were
  `ngmdb:109016` A, B and C (785, 546 and 317, now 26, 49 and 23) and `ngmdb:84570` B (436, now 8).
- **Faults were read again on the same sections.** Five have another number of them, 32 more in all: 20 on `ngmdb:30333:A`, where most are other strokes (issue 4), and on `ngmdb:94805:A`, `ngmdb:34288:A` and `ngmdb:106755:A` mostly faults that had been missed in whole or in part. `ngmdb:107702:C` has the same number, and one that was missing in place of pieces.
- **Two sections carry approved parts** (above). `ngmdb:10733:B` went from review to pass by them, and `ngmdb:109163:A` has one fault where six were read.
- `ngmdb:96385:A` no longer draws Landslide deposits: its only bodies of them were pieces of a drill log.
- On ten of the 163 only the numbers of the unidentified units (`UNID7` for `UNID8`) or the order keys of the units moved, since another section of their map lost or gained a unit.

What 0.6.0 changed is in [its document](DATA_QUALITY_v0.6.0.md). Compare `Line` before joining across older releases. The letters inside a GeoPackage (`CSA`, `CSB`) can change too: join on `SectionUID`.

### 8. Records from several versions of the code

A section is checked again only where a change can move it, so a release holds records of several versions: `SoftwareVersion` says which for 3,198 of the 3,352. The other 154 are from the check of every map on 2026-12-24,
before records said so. The rules of the grades are the same for all: they were put to every record before the build and changed none. A map checked again by today's code can come out differently.

### 9. Smaller things

- Overlaps between polygons are resolved smallest first, which is right for units inside others and wrong where two outlines overlap by mistake.
- `AreaFillRGB` is the legend's swatch and `FillRGB` the color on the section. They often differ: don't join on color.
- **`FillRGB` of thin dark beds is often a neighbor's**: on traced drawings the dark dots of a printed tint are left out as ink, and in a narrow bed little else is
  left. It is mended where the bed's core is all dots, on maps checked since 2026-12-26. `AreaFillRGB` and the QGIS colors are not affected.
- On scans the land surface can sit a line's width above the rock's top.
- Polygons can reach a few meters past the line's ends. Vertical sheets in the 3-D layers show as lines in a flat map view.
- A map printed without color opens without color in QGIS too.

## What would help most

1. **People looking at sections** ([`CONTRIBUTING.md`](../../CONTRIBUTING.md)): whether the line is the printed one, and whether the names are right. No check here can tell what lies below the surface.
2. A check on names before a pass ([`UNIT_NAMES.md`](../../UNIT_NAMES.md)).
3. Placing the maps that nothing places yet ([`MAP_PLACING.md`](../../MAP_PLACING.md)).
