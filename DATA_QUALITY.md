# Release data quality

What is known to be wrong, or not known to be right, in the data of release 0.6.4 (2027-01-02). The document for 0.6.3
is [`docs/history/DATA_QUALITY_v0.6.3.md`](docs/history/DATA_QUALITY_v0.6.3.md), with what was found wrong in it since.

## What the release holds

3,331 sections from 1,084 USGS maps published from 1894 to 2026, in 45 states and the District of Columbia: 67,308 km of section line, 100,529 unit polygons, 19,265 faults.
**2,299 pass and 1,032 are for review.** They are the sections of 0.6.3 with four more, two fewer, and one under another name (issue 7).

| | Pass | Review | Fail |
|---|---|---|---|
| Placement: the line and the heights against 3DEP (`QAPlacementStatus`) | 2,540 | 790 | 1, approved by a person |
| Geology: legend, names, colors (`QAGeologyStatus`) | 2,943 | 332 | 56 |
| Both (`QAStatus`) | 2,299 | 1,032 | held out |

By state: California 402, Colorado 316, Nevada 259, Wyoming 223, Utah 195, Arizona 192, Washington 187, Montana 161, Idaho 150, Pennsylvania 117, Virginia 112, Oregon 109, Tennessee 101, New Mexico 83, Vermont 57, Texas 57, North Carolina 47, Arkansas 45, South Dakota 42, Michigan 41, Missouri 37, New York 37, New Jersey 37, Massachusetts 34, Georgia 32, Maryland 32, Maine 29, Nebraska 29, Alabama 25, Kentucky 20, West Virginia 19, Connecticut 17, Oklahoma 14, Wisconsin 11, South Carolina 11, Rhode Island 11, Indiana 10, Minnesota 7, Ohio 6, Florida 4, New Hampshire 4, Louisiana 3, North Dakota 3, the District of Columbia 2, Kansas 2, Mississippi 1.
Every USGS map of the lower 48 with an open plate has been run. Alaska, Hawaii and the territories have not.

**A row for every section** is in [`docs/quality/v0.6.4.csv`](docs/quality/v0.6.4.csv): its status, correlation, RMSE, offset along the line, bias
(section minus 3DEP), polygons, share of its area named and unidentified, faults, and how it was read and placed. It is made from a built release by

    uv run python tools/release_quality.py ~/bsg-cross/release --csv docs/quality/v0.6.4.csv

**Held out**, and listed in `manifest.json`: 34 sections known to be wrong (issue 1), 39 with no unit named on any polygon, 4 that show water, or how wells yield, and not rock (17 more like them are no longer read at all), and
34 from state survey maps whose terms are not confirmed. Sections that fail, or have no line, are not in a release at all:
[`FAILED_SECTIONS.md`](FAILED_SECTIONS.md), [`NO_LINES.md`](NO_LINES.md).

## How far to trust a pass

- **Its place**: the ground along its line is the surface it draws. The median RMSE is 17 m. That can be right for a line a few millimeters of map from the
  printed one (issue 1).
- **Its units**: enough of it is named with units of the map's legend, and nothing contradicts the names. **Nobody has checked the names one by one.**
  A person has accepted two sections and corrected some others (`ReviewStatus`); nearly every other one was judged by the pipeline alone. 54 sections have parts that a person
  approved on the review page: 54 placements, 39 geologies and 49 sets of faults. One more geology was found not right (`ngmdb:10072:A`). `Review.Parts` and the table `SectionReviews` say which and by whom. On 20 maps a person also corrected units for the whole map (`Review.Units`, the table `UnitReviews`).
- 526 sections pass their placement outside a limit by one of four rules: for flat ground, for a printed line that the map itself shows, for a drawing a little high or low, or because they fit where
  they lie. `QAPlacementNotes` says which and by how much ([`SPEC.md`](SPEC.md) §10.3). Under a quarter inch of relief on the map, none of them is given to a line the map doesn't bear out.
- 246 sections lie on a line whose ends an AI assistant read off the plate by eye, and 18 on maps it placed by points. `GeoreferenceMethod` says so for each. The ground was asked of them as of any other.

## Issues, most serious first

### 1. Sections in the wrong place

Before 0.6.0 the 374 sections that are new since 0.5.0, or on another line, were searched for: is there another place on its map where the ground fits its surface far better? 38 had one. The 23 strongest of
those, and the new reviews whose line is hardly on ink, were looked at on their maps: four were wrong. In nearly all the others the line runs between its letters, and the other place is chance. The passes of 0.5.0 were searched the same way then. **These 32 and two found since are held
out** ([`sources/known_wrong.json`](sources/known_wrong.json) says why for each):

| Sections | Why |
|---|---|
| PP 292 C, F (`ngmdb:4266`), PP 162 I (`ngmdb:4160`), PP 479 B (`ngmdb:4484`), PP 495-C E (`ngmdb:4507`), PP 1339 F (`ngmdb:74263`), PP 1424-A A (`ngmdb:16507`), I-514-A E (`ngmdb:1256`), I-2174 A (`ngmdb:10167`), I-2607 A (`ngmdb:32196`), GQ-438 C (`ngmdb:905`), GQ-504 B (`ngmdb:975`), WSP 1254 A (`ngmdb:24288`), WSP 1000 B (`ngmdb:24193`), OF-69-328 C of plate 4, and since 0.6.1 its other five of plates 4 and 6 (`ngmdb:53766`), OF-74-92 A (`ngmdb:42921`) | on a wrong line, or with one end wrong |
| OF-95-261 C, D, H (`ngmdb:40301`), PP 726-A A (`ngmdb:5018`), WSP 1774 D (`ngmdb:24951`), OF-76-703 A (`ngmdb:15402`) | on a line that is none: from one small map of the sheet to another, or off the map |
| OF-81-658 A (`ngmdb:12108`), GQ-1801 H (`ngmdb:13137`), WSP 1377 D (`ngmdb:24359`) | the line strays from the printed one |
| I-2607 D (`ngmdb:32196`), and the folio strips `ngmdb:2333:S1`, `ngmdb:2463:S4` and `ngmdb:2477:S2` | the line is right and the heights are misread |

**Six of them were in 0.5.0**, and none in 0.6.0, all reviews: `ngmdb:40301` C, D and H, `ngmdb:5018:A`, `ngmdb:24951:D` and `ngmdb:15402:A`. Don't use them. OF-69-328's five were in 0.6.0 and 0.6.1 (below).

One released section has the name of one held out, from another sheet of the same map: `ngmdb:4266:C`. It is not known to be wrong.

**Two reviews of 0.6.3 are out**, found on 2027-01-02: `ngmdb:905:C` and `ngmdb:32196:A` ran to places with no letter of theirs. Both have been wrong since 0.6.0 at least: don't use them. Lines that differ from the printed ones on file were looked for, and these two were the only ones wrong.

**Eight sections of 0.6.2 were taken out of 0.6.3**, though they lie in the right place: they show how freely wells yield, or fresh and salt water, and not rock. They are OF-66-21 A, C, D and E of plate 5 (`ngmdb:52793`), `ngmdb:4546:A.p5` and `A.p6`, and `ngmdb:24824` B and F. **16 sections of 0.6.1 were taken out before them. Don't use
those:** all 11 of OF-69-328 (`ngmdb:53766`, Fresno), whose sheets are printed at about 1:150,000 and were placed at the catalog's 1:126,720, so they lie miles off; and OF-66-21 A, C, D and E of plate 7 and WSP 1656 C (`ngmdb:24848`), which show types of water.

**No other map was found to lie at a wrong size** (2027-01-01). For all but 184 of the sections on record a printed scale bar, printed latitudes and longitudes or hilly ground bears out the size of their map. The printed scales of the 92 plates of those 184 were looked at one by one: only Fresno's four are off by more than 3%.

**Still in, and off by less:**

- Two placements were approved by a person although the check finds their heights off: `ngmdb:10011:A` lies 421 m under the ground, and `ngmdb:11492:A` has a third of its ground's relief. Their lines are right.
- PP 382-A B (`ngmdb:4381`), a review, lies on a map placed 8 to 12 mm off: 60 m on the ground.
- PP 413 B (`ngmdb:247`), a pass, turns 460 m too far east; its western leg is up to 160 m off its line. WSP 1878 C (`ngmdb:25096`), a pass, is laid straight
  where its line goes from well to well, within 3 mm of it.
- 24 reviews are laid on a line that bends where the map's ink doesn't, or straight where their drawing says it bends, or on one hardly on ink; `QAPlacementNotes` says so. The reviews of 0.5.0 among them have not all been looked at on their maps.
- A fault of the search: it can't tell places apart on flat ground, and a section whose surface was misread fits nowhere.

257 sections would fit the ground best 400 m or more along their line from where they lie. 111 of them pass their placement, nearly all on small-scale maps, because they fit where they lie as well:
the ground varies little over that distance, or `QAPlacementNotes` says what was allowed. 64 sections have a correlation under 0.5: they are on nearly flat ground, where only the heights and the printed line are evidence.

### 2. Unit names can be wrong

Measured by eye on 40 sections with the names worked out: 90% of the area is under its own unit
and 5% under a wrong one ([`VECTORIZING.md`](VECTORIZING.md)). Of 16 passes picked at random one had a large area wrongly named. Neither was measured again for this release.

`UnitAssignment` says how each polygon got its unit. Of 100,529: a label a vision model read on the drawing 66,053; the legend's color (exact, born-digital plates) 14,790;
the pattern or place in the drawing 4,360; the section's or map's own color 2,237; the unit's name in words 1,508; a person 77; none 10,245. Trust exact colors most, and patterns and places least.

- **10,245 polygons have no unit** (`UNID1`, `UNID2`, …, one to each fill color), most of them small: the median section has 99.6% of its area named. 290 sections are under
  75%, 86 under 36%. Some fell in 0.6.0 because they are read down to their base since then, where a drawing often has rock that the legend doesn't name.
- **Names cut short or run on.** 492 such names were put right for this release. Of 17,984 units 557 still have a symbol and no name, and about 29 a whole description for a name.
- **Beds drawn as one.** On many folios a symbol on the sections stands for several units: `Kdlk` on `ngmdb:2329` is the Dakota sandstone, the Fuson formation and the Lakota sandstone. 46 units on 25 maps have all their names, and a `Description` that lists them. The same symbol can be other units on the next folio (`Cmo` on `ngmdb:2492`).
  A few more such symbols still have no name.
- **Rock that was not read.** 15 sections have one or two polygons: a line and a surface with almost no geology. I-2725 A (`ngmdb:28120`), a pass, lacks its four uppermost units, and its rock begins 57 m under its surface.
- **Drawings that stop short of an end.** Some 25 sections from scans are still cut by 1 to 4% of their length at one end, where a new reading lost their line or their names: `ngmdb:17824:A`, `ngmdb:20481:A`, `ngmdb:63838:A`, `ngmdb:1256:D`, `ngmdb:4470:C` and others ([`OPEN_ISSUES.md`](OPEN_ISSUES.md), 31). Of the folio strip `ngmdb:2330:S6` only the first 37% was read.
- **Drawings cut short at the base.** Fifteen sections stop at the lowest number read on their height scale, up to half an inch of paper above the drawing's base ([`OPEN_ISSUES.md`](OPEN_ISSUES.md) lists them).

### 3. Shapes on scans are traced, not measured

On scans, line drawings and folio strips (2,960 of the 3,331 sections) a vision model outlines the bodies and their edges are moved to where the tint changes. Edges on plain line
drawings and patterned rock can be off by a few millimeters of paper, thin beds are sometimes merged, and corners are cut. The 371 born-digital sections have the publisher's own shapes.
The model's replies are cached, so a build is repeatable; asked again it would draw some bodies differently.

- **Edges on colored scans follow the contacts better than before, and not everywhere** (issue 7). Measured on 0.6.3: on 1,543 colored scans, 1.3% of the rock lies in the tint of another unit near by, where it was 1.9% in 0.6.1. On 82 passes it is more than 5% and on 16 more than 10%, as far as tints can tell:
  some of those are thin beds or two units of nearly one tint. 16 colored scans still have their edges of 0.6.1. Patterned drawings and folio strips don't have this step.
- **Shapes hidden under others on born-digital sections are gone.** Another unit's color is printed on more than 1% of the rock of 14 of the 371 (39 before), and on more than 5% of two, `ngmdb:71619:B` and `ngmdb:96385:A`, which have another cause. `tools/printed_colors.py` measures it.
- **Printed strokes counted as bodies**, mostly mended. On six born-digital sections 30% or more of the polygons are still under 0.6 point wide, where 0.6.0 had 39 such sections: thin beds drawn true on some, strokes in a unit's own color on others. The rock between them is
  right, and they take up almost no area: drop polygons thinner than that before counting any. Sixteen sections still have to be read again for this: the 14 of `ngmdb:19721`, `ngmdb:34288:D` and `ngmdb:97427:A`.
- **Many polygons.** 181 sections have more than 75, where the median is 22. Some are finely drawn (`ngmdb:107166:A`, 321); on others each dash of a coal bed is a body (`ngmdb:15087:A`) or a pattern's marks are (`ngmdb:81090:A`).
- A frame that holds two drawings can bring in the rock of the other. Every section was searched for a wide empty band within its rock and those new to the list were looked at; one whose two drawings nearly touch would be missed. The four held out for it before are mended.

### 4. Contacts and faults are not told apart on scans

98,216 of the lines between units are `contact or fault, not distinguished`, against 30,187 contacts and 19,265 faults. Faults on scans and strips are those a vision model pointed out.
They were all read again for 0.6.0, in pieces where the drawing is large: the 2,684 scanned sections in both releases have 13,329 faults there, where they had 8,620. On 21 sections with 111 faults marked, 89% are found, and 96% of the lines are faults. The marks are an AI assistant's and no person has
checked them, and the reading was improved on them ([`FAULT_PLAN.md`](FAULT_PLAN.md)). A section with none listed can still have some.

Born-digital sections miss faults too: on 87 of them, 57% of the faults their authors map across the line show on the section, 72% where the section is well placed. A few have other strokes among their faults: `ngmdb:30333:A` lists 560, and dip ticks on `ngmdb:100752:A` are listed as faults.

**Fault kinds.** 0.5.0 gave 2,210 lines a kind (`thrust fault` and the like) that was mostly wrong. A kind is given now only where the legend names a single one: 18 lines on three maps. All others are `fault`.

### 5. Heights

Drawings are laid at the sea level they print (`VerticalDatum` is "source sea level"). The 589 folio strips sit high: a median of 22 m above 3DEP, 439 of them above it. 22 sections of any kind are off
by more than 250 m (`QABiasMeters`), the most PP 663-B B at 693 m and Folio 55 S7 at 567 m. All are reviews but `ngmdb:2435:S2`, which passes as drawn low, with a note saying so, and `ngmdb:10011:A`, which a person approved. Use folio strips at their maps' scale: at 1:125,000,
1 mm is 125 m.

### 6. Ages and links

- Of 17,984 units 15,849 have an age as printed (15,674 in 0.6.3) and 16,884 a link to an interval; where no age is printed the link is by the symbol's letter (`Method` says so).
- **3,651 units have a period alone as their age** (4,368 in 0.6.3), such as "Jurassic", and on some of their maps the legend prints more, such as "Upper Jurassic" at the other side of its boxes.
- Thirteen units have an age that their symbol's letters rule out, such as `Tel` on `ngmdb:68889`, `Sp` (serpentinite) on `ngmdb:14706` and `Cz` on `ngmdb:10183`: some have a description taken in with another's, some a symbol misread or one that goes by the rock and not its age.
- Names are linked to Macrostrat (6,257 units) and Geolex (8,198) by place and age. A name shared by several formations can have several links, and all are `close`.
- `GeoMaterial` is empty and the legend has no heading rows.

### 7. What changed since 0.6.3

Four sections are new: `ngmdb:4154:G` and `W`, `ngmdb:4507:M` and `ngmdb:24761:H`. Two are out, `ngmdb:905:C` and `ngmdb:32196:A` (issue 1). One has its right letter now: `ngmdb:290:A.p3` is `ngmdb:290:H`. The others keep their identifiers. `Since` in `manifest.json` lists the 1,294 sections whose record changed and the 445 maps whose GeoPackage did, and `LastChanged` in
`catalog.geojson` says of every section which release last changed it. On most of them only names and ages are new.

- **Whole drawings.** 166 sections from scans stopped short of their drawing's end, where the rock stands highest or a height scale has no ruled line. They go to the end now, and their lines on the ground are longer with them. Most gained 1 to 6% of their length. `ngmdb:51842:A` more than doubled: it runs on through its bend to A″.
- **Names.** 492 unit names on 156 maps that were cut off, run together or taken from a description are as the legend prints them.
- **Ages.** 1,161 units on 269 maps have another age: 190 had none, and most of the others had a period alone and have the epoch their legend prints.
- **Reviews.** 21 more sections have parts that a person approved, with their corrections.
- 34 sections went from review to pass and five from pass to review: `ngmdb:10072:A`, whose geology a person found not right, and `ngmdb:10672:B`, `ngmdb:1256:J`, `ngmdb:21060:C` and `ngmdb:21212:G`, whose whole drawing fits a little less well.

What earlier releases changed is in [0.6.3's document](docs/history/DATA_QUALITY_v0.6.3.md), [0.6.2's](docs/history/DATA_QUALITY_v0.6.2.md), [0.6.1's](docs/history/DATA_QUALITY_v0.6.1.md) and [0.6.0's](docs/history/DATA_QUALITY_v0.6.0.md). Compare `Line` before joining across older releases. The letters inside a GeoPackage (`CSA`, `CSB`) can change too: join on `SectionUID`.

### 8. Records from several versions of the code

A section is checked again only where a change can move it, so a release holds records of several versions: `SoftwareVersion` says which for 3,198 of the 3,331. The other 133 are from the check of every map on 2026-12-24,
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

1. **People looking at sections** ([`CONTRIBUTING.md`](CONTRIBUTING.md)): whether the line is the printed one, and whether the names are right. No check here can tell what lies below the surface.
2. A check on names before a pass ([`UNIT_NAMES.md`](UNIT_NAMES.md)).
3. Placing the maps that nothing places yet ([`MAP_PLACING.md`](MAP_PLACING.md)).
