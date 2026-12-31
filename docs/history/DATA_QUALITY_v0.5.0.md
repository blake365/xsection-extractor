# Release data quality, 0.5.0

What was known to be wrong, or not known to be right, in the data of release 0.5.0 (2026-12-29). The document for 0.4.0
is [`DATA_QUALITY_v0.4.0.md`](DATA_QUALITY_v0.4.0.md).

**Found since** (2026-12-31), beside the five of issue 1: `ngmdb:15402:A`, a review, lies across its sheet's lower margin. 525 sections stop above the base of their drawing. `QAOffsetMeters` has the wrong sign on 138
sections. The pictures' edges are misstated on `ngmdb:9137:A` and `ngmdb:74855:A`. Faults on scans were missed more often than issue 4 says, and nearly all fault kinds are wrong. All are mended or held out in 0.6.0.

## What the release holds

3,037 sections from 957 USGS maps published from 1894 to 2026, in 45 states and the District of Columbia: 61,812 km of section line, 95,925 unit polygons, 14,393 faults.
**1,975 pass and 1,062 are for review.** 0.4.0 held 1,730 from 580 maps.

| | Pass | Review | Fail |
|---|---|---|---|
| Placement: the line and the heights against 3DEP (`QAPlacementStatus`) | 2,278 | 759 | held out |
| Geology: legend, names, colors (`QAGeologyStatus`) | 2,582 | 387 | 68 |
| Both (`QAStatus`) | 1,975 | 1,062 | held out |

By state: California 418, Nevada 256, Wyoming 215, Arizona 192, Utah 191, Washington 184, Montana 157, Idaho 148, Virginia 112, Pennsylvania 105, Oregon 104, Tennessee 101, New Mexico 79, Texas 57, Vermont 56, Colorado 51, North Carolina 47, Arkansas 45, South Dakota 42, Michigan 41, New York 38, Missouri 37, New Jersey 37, Massachusetts 34, Georgia 32, Maryland 31, Nebraska 29, Maine 27, Alabama 25, Kentucky 20, West Virginia 18, Connecticut 15, Oklahoma 14, Wisconsin 11, South Carolina 11, Rhode Island 11, Indiana 10, Minnesota 7, Florida 7, Ohio 6, New Hampshire 4, Louisiana 4, North Dakota 3, the District of Columbia 2, Kansas 2, Mississippi 1.
Colorado's are from test areas: the state as a whole has not been run, nor have Alaska, Hawaii and the territories.

**A row for every section** is in [`docs/quality/v0.5.0.csv`](../../docs/quality/v0.5.0.csv): its status, correlation, RMSE, offset along the line, bias
(section minus 3DEP), polygons, share of its area named and unidentified, faults, and how it was read and placed. It is made from a built release by

    uv run python tools/release_quality.py ~/bsg-cross/release --csv docs/quality/v0.5.0.csv

**Held out**, and listed in `manifest.json`: 17 sections known to be wrong (issue 1), 38 with no unit named on any polygon, and
34 from state survey maps whose terms are not confirmed. Sections that fail, or have no line, are not in a release at all:
[`FAILED_SECTIONS.md`](../../FAILED_SECTIONS.md), [`NO_LINES.md`](../../NO_LINES.md).

## How far to trust a pass

- **Its place**: the ground along its line is the surface it draws. The median RMSE is 17 m. That can be right for a line a few millimeters of map from the
  printed one (issue 1).
- **Its units**: enough of it is named with units of the map's legend, and nothing contradicts the names. **Nobody has checked the names one by one.**
  A person has accepted two sections and corrected some others (`ReviewStatus`); every other one was judged by the pipeline alone.
- 507 sections pass their placement outside a limit by one of four rules: for flat ground, for a printed line that the map itself shows, for a drawing a little high or low, or because they fit where
  they lie. `QAPlacementNotes` says which and by how much ([`SPEC.md`](../../SPEC.md) §10.3). Under a quarter inch of relief on the map, none of them is given to a line the map doesn't bear out.
- 242 sections lie on a line whose ends an AI assistant read off the plate by eye, and 18 on maps it placed by points. `GeoreferenceMethod` says so for each. The ground was asked of them as of any other.

## Issues, most serious first

### 1. Sections in the wrong place

Before this release the sections that are new or changed since 0.4.0, 2,530 of them, were searched for: is there another place on its map where the ground fits its surface far better? 274 had one. For 140 of those the line runs between
its letters and is on ink, and the other place is chance or a loose drawing. The strongest 48 were looked at on their maps, not all 274. Three were wrong. **These 17 are held out** ([`sources/known_wrong.json`](../../sources/known_wrong.json) says why for each):

| Sections | Why |
|---|---|
| PP 292 C, F (`ngmdb:4266`), PP 162 I (`ngmdb:4160`), PP 479 B (`ngmdb:4484`), PP 495-C E (`ngmdb:4507`), PP 1339 F (`ngmdb:74263`), I-514-A E (`ngmdb:1256`), WSP 1254 A (`ngmdb:24288`), WSP 1000 B (`ngmdb:24193`), OF-69-328 C (`ngmdb:53766`), OF-74-92 A (`ngmdb:42921`) | on a wrong line, or with one end wrong |
| OF-81-658 A (`ngmdb:12108`), GQ-1801 H (`ngmdb:13137`) | the line strays from the printed one |
| I-2607 D (`ngmdb:32196`) | its heights were read off the section beside it |
| OF-70-333 A (`ngmdb:8519`), WSP 1550 D, plate 4 (`ngmdb:24746`), I-2626 A (`ngmdb:43379`) | the section printed below it is among its rock |

**Five that are in 0.5.0 were found wrong since** (2026-12-30) and will be held out of the next release: OF-95-261 C, D and H (`ngmdb:40301`), PP 726-A A (`ngmdb:5018`) and WSP 1774 D (`ngmdb:24951`). Their lines lie on no map, or run from one small map of the sheet to another.

**Still in, and off by less:**

- PP 382-A B (`ngmdb:4381`), a review, lies on a map placed 8 to 12 mm off: 60 m on the ground.
- PP 413 B (`ngmdb:247`), a pass, turns 460 m too far east; its western leg is up to 160 m off its line. WSP 1878 C (`ngmdb:25096`), a pass, is laid straight
  where its line goes from well to well, within 3 mm of it.
- 22 reviews are laid on a line that bends where the map's ink doesn't, or straight where their drawing says it bends, or on one hardly on ink; `QAPlacementNotes` says so.
- A fault of the search: it can't tell places apart on flat ground, and a section whose surface was misread fits nowhere.

254 sections would fit the ground best 400 m or more along their line from where they lie. 105 of them pass their placement, nearly all on small-scale maps, because they fit where they lie as well:
the ground varies little over that distance, or `QAPlacementNotes` says what was allowed. 67 sections have a correlation under 0.5: they are on nearly flat ground, where only the heights and the printed line are evidence.

**0.4.0's misplaced sections are put right**: four of I-514-A (`ngmdb:1256`, 63 to 86 km off), I-1898-D C, D and E (`ngmdb:9989`), SIM-3354 D, E and F (`ngmdb:104156`), PP 495-D (`ngmdb:4508`) and OF-56-38 (`ngmdb:7905`, 0.2 km off).
So are the maps of PP 490 and WSP 1358, held out of 0.4.0.

### 2. Unit names can be wrong

Measured by eye on 40 sections with the names worked out: 90% of the area is under its own unit
and 5% under a wrong one ([`VECTORIZING.md`](../../VECTORIZING.md)). Of 16 passes picked at random one had a large area wrongly named. Neither was measured again for this release.

`UnitAssignment` says how each polygon got its unit. Of 95,925: a label a vision model read on the drawing 58,045; the legend's color (exact, born-digital plates) 16,114;
the pattern or place in the drawing 3,919; the section's or map's own color 3,093; the unit's name in words 1,320; none 11,950. Trust exact colors most, and patterns and places least.

- **11,950 polygons have no unit** (`UNID1`, `UNID2`, …, one to each fill color), most of them small: the median section has 99.4% of its area named. 315 sections are under
  75%, 96 under 36%.
- **Names cut short or run on.** Of 16,035 units 629 have a symbol and no name, about 155 a whole description for a name, and some a name with `…` where the legend's scan was cut.
- **Rock that was not read.** 21 sections have one or two polygons: a line and a surface with almost no geology. I-2725 A (`ngmdb:28120`), a pass, lacks its four uppermost units, and its rock begins 57 m under its surface.
  Along nine tenths of GQ-1803 B (`ngmdb:19293:B`), I-1725 C (`ngmdb:9894:C`) and SIM-3533 D (`ngmdb:118426:D`), all reviews, no rock was read.

### 3. Shapes on scans are traced, not measured

On scans, line drawings and folio strips (2,693 of the 3,037 sections) a vision model outlines the bodies and their edges are moved to where the tint changes. Edges on plain line
drawings and patterned rock can be off by a few millimeters of paper, thin beds are sometimes merged, and corners are cut. The 344 born-digital sections have the publisher's own shapes.
The model's replies are cached, so a build is repeatable; asked again it would draw some bodies differently.

A frame that holds two drawings can bring in the rock of the other. Every section was searched for a wide empty band within its rock, and the three held out for it above were found; one whose two drawings nearly touch would be missed.

### 4. Contacts and faults are not told apart on scans

86,946 of the lines between units are `contact or fault, not distinguished`, against 37,565 contacts and 14,393 faults. Faults on scans and strips are those a vision model pointed out, and it
misses some, dashed ones above all ([`FAULT_DETECTION.md`](../../FAULT_DETECTION.md)). A section with none listed can have some. On a few born-digital plates other strokes are taken for
faults, far too many of them: `ngmdb:30333:A` has 540, `ngmdb:82819` A and B 407 and 350, `ngmdb:46653:A` 321, and `ngmdb:71619:A` 197.

**Read every fault kind as `fault`.** 2,210 lines on 37 born-digital maps carry a kind (`thrust fault`, `strike-slip fault` and the like), taken from a legend that draws several kinds in one line style. Against
the authors' own map data 24 of 122 agree. Born-digital sections miss faults too: on 88 passing ones, 46% of the faults their authors map across the line show on the section ([`FAULT_PLAN.md`](../../FAULT_PLAN.md)).

### 5. Heights

Drawings are laid at the sea level they print (`VerticalDatum` is "source sea level"). The 544 folio strips sit high: a median of 23 m above 3DEP, 407 of them above it. 14 sections of any kind are off
by more than 250 m (`QABiasMeters`), the most Folio 55 S7 at 567 m and PP 663-B B at 693 m. All are reviews but `ngmdb:2435:S2`, which passes as drawn low, with a note saying so. Use folio strips at their maps' scale: at 1:125,000,
1 mm is 125 m.

### 6. Ages and links

- Of 16,035 units 9,637 have an age as printed and 14,392 a link to an interval; where no age is printed the link is by the symbol's letter (`Method` says so).
- Two units have an age that their symbol rules out: `Tbb Tdb` on `ngmdb:30333`, and `Tel` on `ngmdb:68889`, whose descriptions were taken in with another's.
- Names are linked to Macrostrat (5,279 units) and Geolex (7,000) by place and age. A name shared by several formations can have several links, and all are `close`.
- `GeoMaterial` is empty and the legend has no heading rows.

### 7. Identifiers that changed

1,687 of 0.4.0's 1,730 identifiers name the same section in the same place. Of the rest:

- **Another folio strip's now**: `ngmdb:2308:S2`, `2365:S1.quad-2_structure`, `2424:S3` and `2429:S1`. `ngmdb:2330:S5` is the same strip, moved 0.9 km. `ngmdb:2431:S9` is gone.
- **With their plate**, a second section of their letter having come in: 16, such as `ngmdb:4394:C`, now `ngmdb:4394:C.p1`; maps 4206, 4272, 4121, 4470, 5047, 18568, 20893, 20901 and folio 2311.
- I-2108's four, in 0.4.0 twice, are once `ngmdb:10136:A` to `D`.
- **Moved to where they belong**, under their own names: `ngmdb:1256` A, D, F and G, `ngmdb:4217` A, D and E, `ngmdb:20880:B`, `ngmdb:21035:E`, `ngmdb:4470:D.p2-1`.
- Gone: `ngmdb:4507:E`, `ngmdb:24746:D.p4` and `ngmdb:43379:A`, held out, and `ngmdb:4971:C`. `24746:D.p4` and `43379:A` were in 0.4.0 with rock of the section below them: don't use them.

Compare `Line` before joining across releases. The letters inside a GeoPackage (`CSA`, `CSB`) can change too: join on `SectionUID`.

### 8. Records from several versions of the code

A section is checked again only where a change can move it, so a release holds records of several versions: `SoftwareVersion` says which for 2,832 of the 3,037. The other 205 are from the check of every map on 2026-12-24,
before records said so. The rules of the grades are the same for all: they were put to every record before the build and changed none. A map checked again by today's code can come out differently:
of the twelve sections of Bulletin 1147-F, tried for this release from the readings pack alone, eleven were the same field for field, and one that passes failed, because the code now asks the vision model questions the pack has no answer to.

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
