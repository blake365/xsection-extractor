# Open issues

What is known to be wrong or unfinished, on 2026-12-25, the evening 0.4.0 went out. Start here to pick work; each item says how much there is, where to
begin, and which document has the rest. The numbers were counted from the records that evening. The older documents' counts are earlier than the last fixes, so count again
before starting. Take an item off when it is done, and say so in `PLAN.md`'s log.

**Where the collection stands**: 2,831 sections on 760 maps, 1,240 pass, 552 in review, 408 fail, 631 with no line. No check is unfinished and `tools/rejudge.py` lists nothing.
Release 0.4.0 holds 1,730 of them.

## Which to take first

Not agreed with Blake beyond the first line.

1. **California and Colorado** are the next states in the agreed order: 164 and 147 USGS maps with a listed plate still to add (`tools/state.py run CA --batches 3`).
2. **Small and certain**: legend colors that are not numbers (4), the color written for thin dark beds (5), the two maps in the wrong place (1).
3. **Most to gain**: the 191 sections in the right place that only their geology holds (3), and the 301 whose geology is right and only their placement holds (2).
4. **Most to find**: maps that can't be placed (6), and maps whose sections were never read (7).

## Waiting for a decision (Blake's)

- **A check on names before a pass** (`UNIT_NAMES.md`, last paragraph of "What to do"). A pass says how much is named, not that the names are right: one of 16 passes picked at random after the tracing had a large area wrongly
  named. A body whose printed label says otherwise would hold its section at review. It would take passes away; how many is to be measured first.
- **The 33 sections of state surveys** (Utah 15, North Carolina 11, Colorado 7; 24 are passes) are held out of every release until each survey's terms are confirmed. The project is public with examples now, which was the
  condition for asking them.
- **The 16 placed sections with no unit named** are held out too. Their lines and pictures are good; `release --include-unidentified` puts them in.
- **A DOI** (Zenodo), so that a release can be cited for good. Proposed, not decided.

## The data

1. **13 sections are known to lie in the wrong place** and are held out by `sources/known_wrong.json`. Eight are two maps: PP 490 (4501; six sections, 8 to 12 mm too far east, one coordinate label
   is an index map's) and WSP 1358 (24334; some 19 mm too far north). Placing those two right frees eight. The others are lines: PP 292 C and F, PP 162 I, OF-81-658 A, GQ-1801 H. Take each off the list as it is mended.
   Still released, and off by less: OF-56-38, PP 382-A B, PP 413 B, WSP 1878 C (`DATA_QUALITY.md`, 1).
2. **301 reviews on 181 maps have good geology and are held by their placement**, 147 of them for one reason. Reasons, often two together: low relief (116), shape (104), a shift along the line (131), height (117).
   `HELD_SECTIONS.md` sorted 390 of these before the fixes of that day.
   - 126 maps outside the folios have not been checked with the new placing yet and could gain; the likelier ones are done (50 maps gave 13 passes).
   - Not done: three maps on another datum than taken (SIM-3528, I-2662, I-2608), wide sheets whose parallels bow, C-43's rounded bounds.
   - **1,501 of the 1,792 placed records don't say how much of their line is on ink** (`qa.line_on_ink`): they are from before that rule, so it has not held any of them. The ink under each was measured apart
     from the records before 0.4.0, and the 21 worst maps were checked again. Three passes that do say are under half on ink: OF 67-170 A (0.36) and B (0.47) and I-2552 D (0.48), at r 0.99 all three. Look at them on their maps.
3. **191 reviews on 125 maps are in the right place and held by their geology alone.** 64 have 75% or more of their area named, and are held for something else: a body under too
   little of the line (18), polygons with two or more labels of other units (16), colors that are another unit's (11), one blank region (7). 45 are 60 to 75% named, 39 are 36 to 60%, 43 under that. `UNIT_NAMES.md` has the causes, sorted before the vision model traced the bodies: sort these again first.
4. **23 maps have a legend color that is not a number** (NaN), some for every unit (SIM-3248's 13, one legend of 58). A comparison with it is never true, so color can't name anything there. The cause is
   `raster.swatch_boxes`: it takes the median of the pixels lighter than the swatch's 35th percentile, and in a swatch of one plain color none is lighter. (Tried on a plain swatch: NaN.) Take all the pixels
   where that leaves none, so that no other swatch's color changes, then check the 23 maps: 4685, 10136, 11664, 12123, 13025, 13262, 20579, 20584, 20626, 20668, 20699, 20847, 20900, 20967, 20995, 20996, 24376,
   24764, 24970, 83318, 87495, 97702, 98628. A color that is no number should also be kept out of the records: it isn't valid JSON.
5. **`FillRGB` of thin dark beds is often a neighbor's**: 7% of traced polygons, 2% of their area. `bodies.regions` takes a body's color from its quiet pixels, and leaves out a printed tint's dark dots as ink. The color feeds
   the names too, so a fix needs a check of the maps it changes. The QGIS colors are not affected.
6. **325 sections on 119 maps fail or have no line because their map isn't placed**, or is read at the wrong scale. By what the map prints: latitude and longitude 124, townships and section corners 85, a mine's grid 55,
   streams and roads 38, nothing 13, the rest 10. `MAP_PLACING.md` is the plan (the federal survey grid first); nothing in it is built.
7. **Sections that were never read**, which leave no record and are in no count: 45 maps with a sheet have no record and are not set aside. `NO_LINES.md`, "Sections that were never read", names them all, and why for most.
   Sections printed sideways beside the map (23 on seven maps) are the largest kind understood. Eleven folio strips are still missed (Folios 65, 142, 149, 219, 227).
8. **Fails and sections with no line that are not in the sorted lists** (`sources/fails.json`, `sources/no_lines.json`): some 88 fails on 50 maps and 117 without a line on 37, from after 2026-12-22. Those of
   Pennsylvania, Massachusetts, Connecticut and Rhode Island had one look each (the tables near the top of `FAILED_SECTIONS.md` and `NO_LINES.md`). Most without a line are on six maps: I-514-B (25), PP 345 and
   WSP 1695 (14 each), WSP 1550 (10), MF-1923 (8, drawn over the sea floor) and PP 204 (5). Of the 408 fails 88 were sorted as a map in the wrong place, 76 a wrong line, 57 a wrong surface, 29 a misread drawing, 19 heights.
   At least 131 of the 631 have nothing to find: no section to the land, or no line printed.
9. **Contacts and faults are not told apart on scans**, and some faults are missed, dashed ones most (`FAULT_DETECTION.md`, "Ranked fixes"). Too many are found on 30333 A (540), 82819 A and B, and SIM 3542 A and B. There is
   no hand-marked set of faults to score a change by; that comes first.
10. **Folio strips' numbers change** when another strip is found on a sheet (`check.py`, where strips are labeled `S1`, `S2`, …; SPEC.md §4), so some 25 of 0.3.0's identifiers are another strip's now. Settle a number that
    stays, by the strip's place, before the next release that finds strips. A change to the format: SPEC.md first.
11. **Smaller**: three units with an age their symbol rules out (30333, 99278); 302 units with a symbol and no name, and about 100 with a whole description for one; folio strips sit a median of 26 m high; `GeoMaterial` is
    empty (`DATA_QUALITY.md`, 2, 5 and 6; SPEC.md §15 has the format's own questions).
12. **What each state's run saw and did not fix**: 217 notes, under "Seen and not fixed" in `states/*.md`. Some have been mended since.

## Never tried or looked at

- **The files in ArcGIS**, GeoPackages and geodatabases both. QGIS 4.0 opens them.
- **A reviewer's check on Linux or Windows** with the readings pack (`CONTRIBUTING.md`); tried on macOS only.
- **Wells as anchors**: wells on a section whose own number or the text says where they are. Two would give a line with no map face. A count of such sections comes first (`docs/history/PLAN_LOG_v0.3.0.md`, 2026-12-14).
- **The search for misplaced sections is blind on flat ground**, and to a section whose surface was misread (`DATA_QUALITY.md`, 1).
- **Nobody has checked the names one by one.** Only people can; `CONTRIBUTING.md` is how.

## The API

Live at <https://sections.backseatgeologist.com>, in a repository of its own, whose README lists what is open there. What touches this one: a rebuilt release needs a new version number, for its images and records
are cached for good under the old one.
