# Release data quality

What is known to be wrong, or not known to be right, in the data of release 0.4.0 (2026-12-25). The document for the releases
before it, with their rows, is [`docs/history/DATA_QUALITY_v0.3.0.md`](DATA_QUALITY_v0.3.0.md).

## What the release holds

1,730 sections from 580 USGS maps published from 1894 to 2026, in 31 states: 33,350 km of section line, 59,638 unit polygons, 8,494 faults.
**1,213 pass and 517 are for review.**

| | Pass | Review | Fail |
|---|---|---|---|
| Placement: the line and the heights against 3DEP (`QAPlacementStatus`) | 1,386 | 344 | held out |
| Geology: legend, names, colors (`QAGeologyStatus`) | 1,503 | 197 | 30 |
| Both (`QAStatus`) | 1,213 | 517 | held out |

By state: Nevada 224, Wyoming 172, Utah 164, Arizona 160, Washington 157, Montana 133, Idaho 117, Oregon 96, Pennsylvania 92, Vermont 49, Colorado 42,
South Dakota 39, Massachusetts 32, Michigan 30, Tennessee 28, New York 25, Maine 24, Missouri 22, North Carolina 20, New Jersey 18, Virginia 16, Nebraska 13,
Connecticut 12, Indiana 10, Wisconsin 8, California 6, Rhode Island 6, Ohio 5, Minnesota 4, New Hampshire 4, North Dakota 2.

**A row for every section** is in [`docs/quality/v0.4.0.csv`](../quality/v0.4.0.csv): its status, correlation, RMSE, offset along the line, bias
(section minus 3DEP), polygons, share of its area named and unidentified, faults, and how it was read and placed. It is made from a built release by

    uv run python tools/release_quality.py ~/bsg-cross/release --csv docs/quality/v0.4.0.csv

**Held out**, and listed in `manifest.json`: 13 sections known to lie in the wrong place (issue 1), 16 with no unit named on any polygon, and
33 from state survey maps whose terms are not confirmed. Sections that fail, or have no line, are not in a release at all:
[`FAILED_SECTIONS.md`](../../FAILED_SECTIONS.md), [`NO_LINES.md`](../../NO_LINES.md).

## How far to trust a pass

- **Its place**: the ground along its line is the surface it draws. The median RMSE is 17 m. That can be right for a line a few millimeters of map from the
  printed one (issue 1).
- **Its units**: enough of it is named with units of the map's legend, and nothing contradicts the names. **Nobody has checked the names one by one.**
  A person has accepted two sections and corrected some others (`ReviewStatus`); every other one was judged by the pipeline alone.
- 263 sections pass their placement outside a limit by one of three rules, for flat ground, for a drawing a little high or low, or because they fit where
  they lie. `QAPlacementNotes` says which and by how much ([`SPEC.md`](../../SPEC.md) §10.3).

## Issues, most serious first

### 1. Sections in the wrong place

Before this release every section in it was searched for: is there another place on its map where the ground fits its surface far better? 71 of 1,753 had one, and
each was looked at on its map. Most lie on their printed line, and the other place is chance, or the drawing is loose. Three were mended (OF-97-481 A, I-830 A and
I-589 C, with seven others found by how little of their line lay on ink), and these 13 are held out ([`sources/known_wrong.json`](../../sources/known_wrong.json)):

| Sections | Why |
|---|---|
| PP 490 E, F, G, H, J, K (`ngmdb:4501`) | their map is placed 0.4 to 0.6 km too far east |
| WSP 1358 A, D (`ngmdb:24334`) | their map is placed about 4.5 km too far north |
| PP 292 C, F (`ngmdb:4266`) | one end of the line is wrong, 1.2 and 1.4 km off at the middle |
| PP 162 I (`ngmdb:4160`) | the line is the map's own edge |
| OF-81-658 A (`ngmdb:12108`), GQ-1801 H (`ngmdb:13137`) | the line strays from the printed one |

**Found since (2026-12-26): four reviews of I-514-A (`ngmdb:1256`), A, D, F and G, are 63 to 86 km from where they lie. Don't use them.** Its sheets are printed 32° aslant, and
were laid by the coordinates of the small index map in their corner. The ground there is nearly flat, so the search above could not see it. Mended in the records, not in that release. Found with them, by old topographic maps:
I-1898-D C, D and E (`ngmdb:9989`), SIM-3354 D, E and F (`ngmdb:104156`) and PP 495-D M, N, O, R, T and U (`ngmdb:4508`) are on maps 5 to 8 mm off (up to 2 km on the ground at 1:250,000).

**Still in, and off by less:**

- OF-56-38 (`ngmdb:7905`) and PP 382-A B (`ngmdb:4381`) lie on maps placed 8 to 12 mm off: 0.2 km and 60 m on the ground.
- PP 413 B (`ngmdb:247`), a pass, turns 460 m too far east; its western leg is up to 160 m off its line. WSP 1878 C (`ngmdb:25096`), a pass, is laid straight
  where its line goes from well to well, within 3 mm of it.
- Nine reviews are laid on a line that bends where the map's ink doesn't, or straight where their drawing says it bends; `QAPlacementNotes` says so. Bulletin 877 B is another.
- A fault of the search: it can't tell places apart on flat ground, and a section whose surface was misread fits nowhere.

119 sections would fit the ground best 400 m or more along their line from where they lie. 62 of them pass their placement, nearly all on small-scale maps, because they fit where they lie as well:
the ground varies little over that distance, or `QAPlacementNotes` says what was allowed. 16 reviews have a correlation under 0.5: they are on nearly flat ground, where only the heights are evidence.

**0.3.0's misplaced sections** are listed in its own document. Of the eleven, seven are put right, one fails, two are held out and one (OF-56-38 D) is as it was.
**A fault of 0.3.0 not known until now:** its eight sections of Folio 48 (`ngmdb:2454`) were written up to 2.6 km from where they lie, because the
release took the place where a section is drawn on its sheet for its place on the map. Don't use them; 0.4.0's are right.

### 2. Unit names can be wrong

Measured by eye on 40 sections with the names worked out: 90% of the area is under its own unit
and 5% under a wrong one ([`VECTORIZING.md`](../../VECTORIZING.md)). Of 16 passes picked at random one had a large area wrongly named.

`UnitAssignment` says how each polygon got its unit. Of 59,638: a label a vision model read on the drawing 35,049; the legend's color (exact, born-digital plates) 10,537;
the pattern or place in the drawing 2,549; the section's or map's own color 2,156; none 7,626. Trust exact colors most, and patterns and places least.

- **7,626 polygons have no unit** (`UNID1`, `UNID2`, …, one to each fill color), most of them small: the median section has 99.5% of its area named. 151 sections are under
  75%, 43 under 36%.
- **Names cut short or run on.** Of 9,756 units 302 have a symbol and no name, about 100 a whole description for a name, and some a name with `…` where the legend's scan was cut.
  Four units of I-2660 (`ngmdb:67595`) have no name because the PDF doesn't give the letters; their polygons count as named in `QANamedShare`.
- 13 sections have one or two polygons: a line and a surface with almost no geology.

### 3. Shapes on scans are traced, not measured

On scans, line drawings and folio strips (1,521 of the 1,730 sections) a vision model outlines the bodies and their edges are moved to where the tint changes. Edges on plain line
drawings and patterned rock can be off by a few millimeters of paper, thin beds are sometimes merged, and corners are cut. The 209 born-digital sections have the publisher's own shapes.
The model's replies are cached, so a build is repeatable; asked again it would draw some bodies differently.

### 4. Contacts and faults are not told apart on scans

53,488 of the lines between units are `contact or fault, not distinguished`, against 26,881 contacts and 8,494 faults. Faults on scans and strips are those a vision model pointed out, and it
misses some, dashed ones above all ([`FAULT_DETECTION.md`](../../FAULT_DETECTION.md)). A section with none listed can have some. On a few born-digital plates other strokes are taken for
faults: `ngmdb:30333:A` has 540, `ngmdb:82819` A and B 407 and 350, and SIM 3542 A and B 43 and 79, each far too many.

### 5. Heights

Drawings are laid at the sea level they print (`VerticalDatum` is "source sea level"). The 275 folio strips sit high: a median of 26 m above 3DEP, 220 of them above it, and ten sections of any kind are off
by more than 250 m (`QABiasMeters`), the most Folio 55 S7 at 567 m and PP 663-B B at 693 m. All ten are reviews but Folio 24 S2, which passes as drawn low, with a note saying so. Use folio strips at their maps' scale: at 1:125,000,
1 mm is 125 m.

### 6. Ages and links

- Of 9,756 units 5,702 have an age as printed and 8,868 a link to an interval; where no age is printed the link is by the symbol's letter (`Method` says so).
- Three units have an age that their symbol rules out (27 rows in 0.3.0): `Tbb Tdb` on `ngmdb:30333`, and `Srr` and `Srb` on `ngmdb:99278`, whose descriptions were taken in with another's.
- Names are linked to Macrostrat (3,270 units) and Geolex (4,316) by place and age. A name shared by several formations can have several links, and all are `close`.
- `GeoMaterial` is empty and the legend has no heading rows.

### 7. Identifiers that changed

Folio strips are numbered as they are found, so some 25 of 0.3.0's identifiers are **another strip's** now: on Folios 16, 45, 54, 55, 107, 127 and 157 (`ngmdb:2362`, `2451`, `2460`, `2461`, `2307`, `2328`, `2359`).
`ngmdb:4266:C` is another plate's C. Eight sections take their plate as a second section of their letter came in, such as `ngmdb:4387:A`, now `ngmdb:4387:A.p1`. Compare `Line` before joining across releases. The letters inside a GeoPackage (`CSA`, `CSB`)
can change too: join on `SectionUID`.

### 8. Records from several versions of the code

A section is checked again only where a change can move it, so a release holds records of several versions: `SoftwareVersion` says which for 1,358 of the 1,730. The other 372 are from the check of every map on 2026-12-24,
before records said so. The rules of the grades are the same for all: they were put to every record before the build and changed none.

### 9. Smaller things

- Overlaps between polygons are resolved smallest first, which is right for units inside others and wrong where two outlines overlap by mistake.
- `AreaFillRGB` is the legend's swatch and `FillRGB` the color on the section. They often differ: don't join on color.
- **`FillRGB` of thin dark beds is often a neighbor's** (found 2026-12-25): on traced drawings the dark dots of a printed tint are left out as ink, and in a narrow bed little else is
  left. By eye it is a different color on 7% of traced polygons, 2% of their area (220 sections measured against their images). `AreaFillRGB` and the QGIS colors are not affected.
- On scans the land surface can sit a line's width above the rock's top.
- **Eleven sections of 0.4.0 give the wrong vertical exaggeration**, being drawn at a scale of their own: PP 478 A.p4, B.p5, C.p4, D.p4, E and F say 4.3 to 4.5 and are drawn true, PP 495-C G and H say 2.6 and N 5.3 and are drawn true, PP 486-H D says 104 and is 20.7, OF-73-148 B says 16.2 and is 9.9. Their places and
  heights are not touched by it. Mended in the records (2026-12-26), not in that release.
- **I-2108's four sections are in 0.4.0 twice** (`ngmdb:10136`, A to D as `.p1` and `.p1-preview`): two files of one sheet. Take either. Mended in the records (2026-12-26).
- Polygons can reach a few meters past the line's ends. Vertical sheets in the 3-D layers show as lines in a flat map view.
- A map printed without color opens without color in QGIS too.

## What would help most

1. **People looking at sections** ([`CONTRIBUTING.md`](../../CONTRIBUTING.md)): whether the line is the printed one, and whether the names are right. No check here can tell what lies below the surface.
2. The maps of PP 490 and WSP 1358 placed right, and a line's own ink asked of every section again.
3. Placing the maps that nothing places yet ([`MAP_PLACING.md`](../../MAP_PLACING.md)).
