# bsg-cross plan

## Goal

Turn the cross sections printed on published geologic maps into data, and give
Backseat Geologist views of the subsurface that nobody else has: a section
standing on the 3D map along its line, a you-are-here marker on it while
driving, fence diagrams where sections cross. As far as we could find, no one
serves US cross sections as data. The nearest precedent is the British
Geological Survey's hand-built national fence diagram (UK3D/GB3D).

Coverage sample (NGMDB, 2026-12-06), maps at 1:250k or finer that have a cross
section: Atlanta Brevard zone 8 of 13, Glenwood Canyon 12 of 24, Asheville
Blue Ridge Parkway 25 of 38. Most are state-survey 1:24,000 quads; many are
re-editions of the same quad.

## Pipeline

| # | Stage | Status |
|---|-------|--------|
| 1 | Inventory: NGMDB maps per area, tagged by sheet content, editions collapsed | done (`inventory`) |
| 2 | Find the plate(s) and the sections on them | done: vector, line-only vector, scans |
| 3 | Read each section's frame: end labels, elevation axis, extent, VE | done (text layer and/or Tesseract) |
| 4 | Put the trace on the ground: map-face corners → lon/lat, held against the coordinates the plate prints, datum shift | done; traces on busy 1:100k scans still fail |
| 5 | Self-check: section top surface vs 3DEP along the trace | done (`check`, `status`) |
| 5a | Second checks from the page: the map's colors along the line against the section's top; unit names against the legend's colors and the map | recorded in every record as `map_match` and `name_check` (`mapmatch.py`, `namecheck.py`); measurements, no verdict uses them |
| 6 | Vectorize units: polygon → map unit symbol → legend text → Macrostrat/Geolex | vector sections done; scans and line drawings by segmentation (`regions.py`); folio strips by segmentation + vision-read labels and legends |
| 7 | Review by a person; publish | `bsgx review`: a local page over every section, with accept or reject, a line drawn on a map and height corrections, kept in `reviews/<ngmdb_id>.json` (a file a map since 2026-12-11; `reviews/decisions.json` before) and applied by `check` (its own tool, not part of backseat-admin). The polygons are shown over the drawing, with a verdict of their own; a reviewer names or strikes polygons, corrects the map's legend, places a map by hand, and draws, deletes or moves a section's lines (log, 2026-12-10 and 2026-12-11) |

### How each stage copes with each kind of plate

- **Words:** the PDF text layer, plus Tesseract (300 dpi, tiled, psm 11, cached)
  on scans and mixed pages. When the text layer is itself invisible OCR, both
  readings are kept and the axis fit chooses.
- **Axes:** RANSAC per column of numbers; steps ≥ 50; ft/m resolved by the
  3.28 ratio between a section's two axes when it has both.
- **Sections:** label pair + axis, or two axes over the same height range when
  OCR missed the letters. One section per end label.
- **Land surface:** union of vector fills when the section is drawn with them;
  otherwise the top edge of the widest connected ink component (works for
  line-only vector sections and scans alike), labels masked and bridged.
- **Map face:** geology-fill neatline edges → stroked lines → long dark pixel
  runs → where dense content stops (scans cropped at the neatline).
- **Trace:** vector stroke → straightest dark pixel line between the labels →
  label positions; must be within 25% of the section's paper length; clipped
  to the map face. Searches every plate of the map (sections and map can be on
  different plates).

### Design decisions

- **One path for every plate, vector where it exists.** Every stage can work
  from pixels and OCR, so scans, line-only sections and plates whose geology is
  an embedded image all go through it. Born-digital fills and strokes are used
  when present because they are exact.
- **The ground checks the work.** The top edge of a section is the land
  surface. If it matches 3DEP along the georeferenced trace, the trace
  placement and both scales are confirmed without a person. This is what lets
  the pipeline scale; review time goes only to sections that fail.
- **Corners from what the map must be.** NGMDB gives bounds; the scale gives
  the face's size in inches; the neatline is found as edges that far apart.
- **Honest access.** Open APIs with an honest User-Agent; no automation past
  NGMDB's Turnstile. Ask NGMDB for bulk access once there's a pilot to show,
  offering the vectorized sections back.
- **License per sheet** (`sources/sheets.json`), like bsg-corpus and the app's
  creditLines contract.

### QA thresholds (provisional)

In `check.py`, in millimeters on the map so they scale with it. At the best
along-line offset within ±800 m: pass if the offset is within 2.5 mm (60 m at
1:24k, 312 m at 1:125k), r ≥ 0.97 (0.90 at 1:100k and smaller) and RMSE ≤
max(1 mm of map, 5% of relief) (79 ft at 1:24k); review if r ≥ 0.85, or if
relief is under 0.25 in of paper and the RMSE is in limits, and in either
case the offset is within 10 mm of map and short of the end of the search (a
best fit at ±800 m is no fit); otherwise fail.
Still to be tuned by looking at the plots.

Before the verdict, a drawing 1% to 15% shorter than the line found for it
is slid along the line at its own length and laid where it fits best, if it
fits there no worse than stretched over the whole line (r at most 0.005
lower, RMSE at most 5% higher) and r there is 0.85 or more
(`check._part_of_line`, 2026-12-08).

### Pilot

Glenwood Canyon (`areas/glenwood.json`): 7 distinct maps with cross sections
after collapsing editions, mostly Colorado Geological Survey color quads with
open PDFs. Asheville next as the hard case (metamorphic, 25 maps). Measures:
share of sections passing QA unattended; polygon accuracy against a few
hand-traced sections; review minutes per section.

### Open issues

In [`OPEN_ISSUES.md`](OPEN_ISSUES.md). The open questions and follow-ups that stood here, of the project's first week, are at the end of
[PLAN_LOG_v0.4.0.md](docs/history/PLAN_LOG_v0.4.0.md).

## API

Its own repo and Worker since 2026-12-17: `~/Programming/bsg-cross-api`
(Hono, D1, R2), open, serving a release as is, every section whatever its
status, each with its placement and geology statuses apart (Blake). Its
README has the endpoints. Built so far: sections near a point
(`/v1/near`: distance, side, position along the line, the drawn land
surface there and where that is on the image), the lines as GeoJSON, one
section, its image and record; and, since 2026-12-22, what's beneath the
point (`/v1/beneath`: the units and faults the nearest sections draw there,
with depths, names and ages), the same column at any place on a section,
and the units a section draws. Live since 2026-12-25 at
<https://sections.backseatgeologist.com>, with release 0.4.0. A public review
app comes later. Not built: routes (`POST` a polyline: the sections it crosses or
runs along), search by unit, age or fault name, the source maps.

## Status log

The log since release v0.4.0 was built. Earlier entries are in `docs/history/`, a
file to each release:
[PLAN_LOG_v0.1.0.md](docs/history/PLAN_LOG_v0.1.0.md) (2026-12-06 to
2026-12-11), [PLAN_LOG_v0.2.0.md](docs/history/PLAN_LOG_v0.2.0.md)
(2026-12-12 and 2026-12-13), [PLAN_LOG_v0.3.0.md](docs/history/PLAN_LOG_v0.3.0.md)
(2026-12-14 to 2026-12-17) and [PLAN_LOG_v0.4.0.md](docs/history/PLAN_LOG_v0.4.0.md)
(2026-12-17 to 2026-12-25). A reference elsewhere to "PLAN.md" with a
date up to 2026-12-25 is to an entry there. When a release goes public,
the entries up to it move to `docs/history/PLAN_LOG_<version>.md`.

### 2026-12-25 (night, after the build): 0.4.0 is public, the API is live, the older data is withdrawn

Blake: "Go ahead with the push and publish. Two downloads is fine. Then deploy the API and withdraw the previous releases."

- **v0.4.0 is a pre-release on GitHub**, at 74d531f, built at f874ce6: the data, the images and the readings pack, each with the hash its notes give. The data was downloaded back and is the same file.
- **The API answers at <https://sections.backseatgeologist.com>**: 1,730 sections and 6,352 files (737 MB), every one there with its hash. Its four checks, run against that address on samples (60 points, 100 columns, 24 maps, every 100th section), find
  no problem, and its pages were opened in Chrome, wide and at a phone's width.
- **Found by the checks**: Cloudflare turns away Python's built-in `urllib` by the name it gives (403, error 1010), a setting of the whole domain. Other clients tried get through (requests, httpx, curl, R, Node, Go, Java). The docs say so; the setting is
  Blake's to change.
- **v0.1.0, v0.2.0 and v0.3.0 have no files now**, and are pre-releases, so that GitHub calls none of them the latest. Their pages keep their notes, under a line that says the data had known errors. The code stays at their tags.
- The log up to the build is in `docs/history/PLAN_LOG_v0.4.0.md`.

Not looked at: the files in ArcGIS.

### 2026-12-25 (later that night): the small and certain fixes

Blake: "lets do the small and certain fixes firs[t]". Items 1, 4 and 5 of `OPEN_ISSUES.md`. **1,250 pass, 544 review, 406 fail, 631 no line** (1,240, 552, 408, 631 before).

- **PP 490 is placed right.** `georef.graticule_fit` took 109°00′ from the index map under the plate, 46 points west of the one at the map's corner: either fits with four other labels. Of two fits with as many labels, the one with fewer that stand over
  an inch past the end of their line is taken now. Replayed on 476 sections placed so, it changes this map and one other (52173, a fail before and after). D has its line and passes, F, J and K pass, E goes to r 0.999; A is a review by a hair (r 0.967,
  0.97 asked). G and H had passed on wrong lines and don't any more.
- **WSP 1358 is placed right**, by 33 township corners from BLM's survey grid (RMS 152 m, 0.6 mm), entered as points in `reviews/24334.json`: its map prints townships and nothing else. A and D pass. D's line is entered as printed, from well to well.
  Both entries are signed as made by Claude, not by a person; the method in a record and a release still reads "placed by a reviewer".
- **Legend colors are numbers** (`raster.swatch_boxes`): a swatch of one plain color had no pixel lighter than the rest. 24 maps, none with a NaN color left; no section lost its status and Bulletin 1132 B passes.
- **A dark bed whose core is all printed dots takes its color from the core** (`bodies.regions`). On 33 maps 1,157 polygons changed color and 11 their name (eight had none before, three lost theirs).
- 66 maps were checked, in copies of the records, 12 of them at random, and each new pass was looked at. Six passes (PP 308 C and F, PP 495-D E, F and S, Folio 161 S1) came from the placing code of that day, which had not been run on their maps.
- `sources/known_wrong.json` is down to five.

### 2026-12-25 (night): maps placed by the townships and sections they print

Blake: "lets go to placing by townships next. i'm not ready for more states". Step 1 of `MAP_PLACING.md`. **1,260 pass, 556 review, 407 fail, 608 no line** (1,250, 544, 406, 631 before).

- **How** (`landgrid.py`, SPEC.md §10.1.4): a vision model reads the section numbers and the township and range labels; every number says where the plate may lie on BLM's survey grid, and the place most agree on is taken; then the page is fitted to the section lines on
  its ink. Where a map prints no section numbers, its labels' mean place and the lines settle it. It says itself when it doesn't know.
- **Tried on plates placed well already**, their own coordinates unused: 29 of 44 taken, all in the right sections, half within 0.9 mm of map, the furthest 3.0 at the middle of its lines. A second draw, most of it not seen before: 22 of 36, all right, the furthest 2.8.
- **It is asked** of a plate whose words show townships and that has no face, or one that nothing printed bears out; it replaces a face over 5 mm away. 69 maps were checked in a copy, every one it could be asked of but two slow ones (19600, 4778). It placed 17.
- **Eleven new passes**, each looked at on its map: WSP 1410 C, E, F and G, Bulletin 1142-F B and C, OF-74-98 A, OF-84-792 C, WSP 1468 C, WSP 1598 B, and Bulletin 1107-H B by the placing code of before. WSP 1468 B, on flat ground, went from a pass to a review: its map moved 13 mm, and C fits
  there at r 0.97. Thirteen more came to review from a fail or no line.
- Some 50 of the sections meant for this are still without a place or fail; `MAP_PLACING.md` says why, map by map.
- A trial release of three maps names the method and BLM as a source.

### 2026-12-25 (later that night): the rest of the maps with townships

Blake: "You can run all remaining affected maps". **1,261 pass, 556 review, 407 fail, 607 no line.**

- **The entry above is wrong that all but two maps had been checked**: they were picked by the plate a section's line is on, and a section whose plate has no place has no line on record. Eight more maps have such a plate that prints townships. Those and the two slow ones were
  checked: 4293, 4400, 4408, 4778, 9372, 19600, 20847, 21212, 24746, 24799.
- **One more map is placed, Bulletin 955-C**, and its section G passes. A, B and F had been placed there by the heights of the ground alone; the townships put them 20 to 150 m from that, so the two ways bear each other out. Nothing else changed its status.
- The other plates are plans of a few sections, and the land grid says it does not place them.


### 2026-12-26: the 305 with good geology and bad placement

Blake: "Ok let's work on the 305 with good geology and bad placement". **1,280 pass, 542 review, 401 fail, 608 no line** (1,261, 556, 407, 607 before). 293 sections on 179 maps are in that state now, some of them new to it from the fails.

- **The placing code of 2026-12-25, run on 86 more maps that had not had it**, gave little: six of their sections pass that did not. What it could do had been done on the likelier maps first. Eight slow maps with 16 such sections are left.
- **Askew drawings were tilted about the wrong end** where only the right-hand scale was read (`check._slants`): the slant of a line ruled across the drawing was counted from the left. The record keeps the left end's heights now. On the 19 sections where it
  changes something, the old way was further from the ground than no slant at all, every time, and the new way nearer.
- **A slant from the numbers at both ends** (`check._end_numbers`): where one scale was read, the numbers of the other that were read too few or too ill to make a scale. Two that agree are taken as any slant is, where the ground is nearer; one alone only
  where 60% of the error or less is left. PP 465 A, D and C (its error 1,149 ft, and 98 with it and the next), OF-99-138 A.
- **A climb at an end is not read** (`check._tidied`): where the surface steps up onto a label or the scale's line within a tenth of an end and stays up, that stretch is left out of the profile (`section_ft` is null there) and drawn level. The first version cut
  too much, a good hill with the label before it (PP 349-A D) and half a real one (OF-73-28 E); it cuts only what stands above the ground now.
- The review page draws a slanted section with the slant it was checked with.
- 138 maps were checked in copies, 10 at random, and each new pass from the new code was looked at. **Drops**: PP 769 K (its numbers put it nearer the ground, and its shape is worse there), SIM-3528 B (its limits are counted at its plate's 1:2,000 now), PP 651 C (r 0.59, a review by old limits), and
  PP 465 C of plate 2-1, a wrong line that was plate 1's C. Two checks were not kept: Folio 143, whose strip S5 is read 5 mm too long now and falls from pass to review, and Folio 212.
- Known lines (`tools/known_lines.py`): as many right at both ends as before, 212 of 844.
- The first batch took 37 minutes, over the 30 agreed; its estimate was short.

### 2026-12-26 (later): the printed line as proof on flat ground, a label for what an AI assistant placed, the last slow maps

Blake, on the three questions: "lets pass these", "give it a new label", "run these now". **1,301 pass, 521 review, 401 fail, 608 no line.**

- **A fourth allowance, `on_line`** (`check.allowed`, SPEC.md §10.3): with under a quarter inch of relief on the map, a line found between both its letters and 0.9 on ink needs only its heights to be the ground's where it lies (RMSE within 1 mm of map). **21 pass by it, not the 28 put to
  Blake.** Those had been counted by the fit at the best place along the line. Three or four miss the heights where they lie, one rests on one letter only, and five are left out by a guard added after looking at each on its map: a shape that reaches its limit elsewhere along the
  line, or fits best at the end of the search, does say something. That guard found I-1898-D B, whose line starts some 9 km short of the printed one (`OPEN_ISSUES.md`, 2).
- **What an AI assistant placed says so**: `made_by` and `line_made_by` in `reviews/`; a release writes `line placed by an AI assistant` and `+map placed by an AI assistant`, and lists BLM's survey where the points are from it. WSP 1358 is the only such map. A person who saves their own placement or
  line in the review page takes the label off with it; a verdict alone does not.
- **The eight slow maps** (10 minutes): no section changed its status. With their ink measured, I-514-A A and G pass by the new rule.
- Tried in a release of two maps: labels, notes and the source are as they should be.

### 2026-12-26 (later still): lines shorter than their drawings

Blake: "go for it on short lines". **1,308 pass, 523 review, 392 fail, 608 no line** (1,301, 521, 401, 608 before).

- **94 sections that don't pass have a drawing 1.08 times as long as their line or more.** They are of four kinds: some 30 cut at a box taken for the map's edge that is not it (the letters are the right distance apart, the map is wrong); some ten whose printed line goes on past where ours stopped; a dozen drawn at a scale of their own; and
  some 40 with a wrong letter at one end or a map in the wrong place.
- **A line is carried on to its drawing's length** (`check._lengthened`, SPEC.md §10.1) where the ground bears it out: two ways, on past either end, and no others; or, where it was cut and its letters are the drawing's length apart, uncut. A line on a map laid by the land grid is no longer cut at that grid's box.
  Nine fails are mended: PP 1471 A, 19652 B, MF-2857 A (error 68 ft, now 11) and 20880 A pass; 112843 A, 13521 D (r 0.40, now 0.99), 20893 A, 22689 C and 2857 B are in review. Each was looked at on its map. Several run on past the edge, where the next quadrangle has the rest.
- **A section drawn at its own scale is recorded so.** Where a drawing is as many times too long as it reads too much exaggerated, and by its own length is so a round number of times, its scale is that one: PP 478's six at 1:5,460 or so are drawn true, not exaggerated 4.4 times; PP 495-C G, H and N true, not 2.6 and 5.3; 4493 D 20.7 times, not 104 (its sheet's
  others: 20.5 to 20.8); 42918 B 9.9, not 16. Only the number was wrong, not the place. Some of these are in 0.4.0 (`DATA_QUALITY.md`). PP 478 B and D pass now, and PP 495-C N by the rule for flat ground.
- **Tried and taken out**: undoing a page's re-laying where the box it was fitted to is not the map (four maps). The page size is wrong, but the drawings are read worse at the right one and nothing placed the maps.
- 40 maps checked in a copy, 10 at random; nothing went down. The first run took 30 minutes and the last 15.

### 2026-12-26 (evening): strike and dip off the maps

Blake's idea: read the strike and dip symbols, to draw sections where no author did. `STRIKE_DIP.md` has the trial, the prior art and the plan. **No record or status is changed.**

- **Tried first on 45 printed sections, hidden and predicted** from the units at the surface and the dips alone: 48% of points 300 to 600 m down get the unit the author drew, against 39% taking the surface's unit straight down
  and 32% with the dips shuffled. Good on tilted layers, bad over thrusts.
- **Agreed**: what a map prints is read here; sections inferred from it are to be a project of their own, begun when step 2 shows it is worth it.
- **The reader is built** (`dips.py`, scored by `tools/dips.py`): 31 of 48 plates, 7,376 symbols matched with published ones, directions 97.4% right, dips 94.5%, and bedding told from foliation nearly always.
- **50 of our maps have their dips published as data**, most with units, contacts and faults. That was not known, and is an easier start for step 2 than the plates. They are in `~/bsg-cross/gis/` (3.7 GB).

### 2026-12-26 (night): hidden sections predicted from their maps

Step 2 of `STRIKE_DIP.md`. 48 printed sections were predicted from their maps' published data alone, the model made on one half of the maps and run once on the other. **At 300 to 600 m down it gives 47% of the rock the unit the author drew,
against 35% for the surface's unit straight down.** That is a real gain (90% interval 3 to 22 points) and not a usable section. On gentle ground it comes from the thicknesses printed in the text, not from the dips. No repository
is made for it yet; if it goes on, a map's other printed sections come first. No record is changed.

### 2026-12-26 (after): the same test with LoopStructural

Blake asked what prior art the model rests on (ideas, no code), and to compare with Loop. Given the same data, LoopStructural gives 26% of the rock 300 to 600 m down the right unit on the maps held out, my layer model 28%, the surface's unit
straight down 35%. The better tool doesn't help: what is missing is in the data (`STRIKE_DIP.md`). Next, if it goes on: a map's other printed sections, and the whole map around the line in three dimensions.

### 2026-12-26 (noon): the modeling of new sections stops; the dips go on

The deciding test of `STRIKE_DIP.md`: a hidden section predicted with the help of its map's other printed sections. On the maps held out the best way of using them gives 41% of the rock 300 to 600 m down the right unit, the earlier model without
them 46%. It was to be clearly better, so the modeling stops, and no repository is made for it. Printed sections that cross agree with each other on 78%, so there was room. What goes on is the dips as data: `SPEC.md` first.

### 2026-12-26 (afternoon): modeling kept as a stretch goal; faults missed on passing sections

Blake keeps the modeling of new sections as a stretch goal, and wants the extractor's faults taken up again at some point, having seen misses on passes. Counted against the authors' map data: our sections show 46% of the mapped faults that cross their
lines, on born-digital plates, the easy ones. Three passes looked at have a dozen or so plain faults each, all recorded as contacts (`OPEN_ISSUES.md`, 9). Nothing is changed yet.

### 2026-12-26 (evening): maps placed by old topographic maps

Blake: "yep lets go on to misplaced maps using old topo maps". **1,310 pass, 522 review, 384 fail, 606 no line** (1,308, 523, 392, 608 before). Nine records fewer: sheets that had been read twice.

- **Step 2 of `MAP_PLACING.md` is built** (`topomap.py`, SPEC.md §10.1.5, `tools/topomap_benchmark.py`): a plate is matched with the old USGS topographic maps of its place, all 186,058 of which are listed in one file. On plates placed well by other means it is right to
  about half a millimeter of map. It is asked where a plate has no place, where none of its sections fits, and where a pass would rest on flat ground.
- **It gained less than hoped: most failing plates turn out to lie right.** Of the 131 with failing sections and no pass it could judge 50, and 33 of those lie within 2.5 mm. Their lines or drawings are what is wrong. From fail to pass: I-514-A J, 45786 X, 4886 A, I-1157 A.
  From fail to review: 11768 C. From review to pass: I-514-A F, PP 152 E, I-1898-D E.
- **A mistake of the same morning is mended.** I-514-A A and G had been passed by the new rule for flat ground, 82 and 63 km from where they lie. The sheets are printed 32° aslant and had been laid by their small index maps. A, D, F and G are in 0.4.0 as reviews there (`DATA_QUALITY.md`, 1).
  A pass that rests on flat ground now has its map held against the topographic maps, and every section of a plate goes where its plate goes. Of the others passed so, 104 sections could be judged: a median of 0.8 mm off.
- **Down**: PP 495-D U, a pass, fails. Its map was 5 mm off, which hid that the line read is 1.3 km longer than its drawing. I-514-A E is a review on a piece of section L's line, and is held out by `sources/known_wrong.json`.
- **Two scans of one sheet were counted twice**: I-2108 (four passes, twice in 0.4.0 as well) and OF-90-312. Scans are compared as pictures now (`check._same_sheet`), and nine records are gone. That is why there are 2,822 sections and not 2,831.
- Known lines: 214 of 844 right at both ends (212). Checked in copies, 24 minutes the longest run, within 10 GB of memory (Blake's limit). A trial release of six maps names the topographic maps it used.

### 2026-12-26 (night): sections that can't be placed set aside; the unsorted fails and no-lines sorted

Blake: "i want to stick on the no lines and fails. i'd like to start removing unplaceable maps/sections from the dataset", then "remove the 154 then sort the 325". 0.4.0 is not to be revised. **1,311 pass, 522 review, 339 fail, 496 no line**
(1,310, 522, 384, 606 before): 2,668 sections on 734 maps.

- **154 sections are set aside** (`sources/set_aside_sections.json`, `setaside.py`), each with why: no section to the land 62, ground dug or flooded since 41, a plan with nothing to place it by 38, no line printed 11, generalized 2. A check doesn't look for their lines and keeps no record of them; taken off the list, one is
  checked again. 26 maps have nothing left and are on `sources/set_aside.json`. Six of the 41 lie right and are good sections across what is an open pit now (`placed_right`).
- **The unsorted were 200, not 325**: 125 had a cause on file, under a letter that two sheets of one map both use. The 200, on 76 maps, were each looked at: `sources/sorted_since.json`. **142 can still be placed**: drawn at another scale than their map 42, surface misread 30, line not found 15, map misplaced 12, line wrong 12, a folio strip's
  heights 11, cut over several sheets 8, no line but "across the southern part" 6, the rest 6. 58 can't.
  (Corrected the same night: I-514-B's 26 small sections were first counted as too small to place. Blake asked for an example, and it showed half of them 2.7 to 14.8 km long, their lines plainly printed: the sheet's two scale bars had not been read.)
- **Two finds**: WSP 1695's 15 sections are drawn at just twice their map's scale and refused for it, their maps being placed right. I-514-B's A, B, C, E and F are on sheets printed aslant like I-514-A's, which old topographic maps placed.
- **Not built yet, and the best thing untried**: the ends of the printed lines read by eye on 2026-12-22 were only ever used to score with. Laid straight on plates that another section shows to lie right, 66 of 211 fit the ground and are as long as their drawings (29 pass, 37 review).
- Seven maps were checked in a copy: what is set aside stays out and nothing else fell. PP 471 D passes by the code as it is now.

### 2026-12-26 (night, after): 114 more set aside

Blake: "ok we can remove the 114". **1,311 pass, 522 review, 320 fail, 401 no line**: 2,554 sections on 727 maps; 268 sections are set aside in all. The 114: plans of mines, quarries and damsites with no coordinates to use 57, no cross section down from the ground 40 (trench walls,
mine workings, outcrops, river profiles, logs), under the sea 11, ground changed since 5, its map not in the file 1. No pass or review was touched. Next: the printed line ends read by eye, WSP 1695's double scale, I-514-B's aslant sheets and its sheet 6.

### 2026-12-26 (late): the printed line ends read by eye are used

Blake: "ok go for it. see what we can get from those". **1,364 pass, 565 review, 331 fail, 294 no line** (1,311, 522, 320, 401 before): 53 more passes, 43 more reviews, 107 fewer with no line. No pass or review was lost.

- **The ends of 426 printed lines on 194 maps are an input now** (`sources/line_ends.json`, `lineends.py`): read by eye off the plates on 2026-12-22 and only used to score with until today. A section that nothing else placed is tried on the line between
  them, on its plate's own place, and kept where the ground takes it (`by_eye` in `check._placements`; SPEC.md §10.1). A release calls it "line between ends read by an AI assistant"; a trial release of two maps shows it so.
- **Every reading of a drawing is tried on it**, not only the last: PP 152 U was r 0.67 on one and 0.99 on another. The 13 maps of the last batch with new fails were checked again so; none gained.
- **A line known to bend isn't held at review on a straight one**: PP 414-F C had been, and is a fail again.
- **Checked in copies, 104 maps in five batches**. The new passes and reviews were looked at on their maps, and those with little ink under them (`qa.line_on_ink` under 0.6) once more. One was wrong: WSP 1410 A follows a creek's valley, and the 84 km chord across
  the plains passed placement because both slope one way. It is off the list and its map's records are as they were.
- Known lines: 319 of 844 right at both ends (213). Some of the gain is the list itself, since many of the 844 are its own lines.
- Next, to be put to Blake: WSP 1695's 15 sections at twice their map's scale, then I-514-B's 31.

### 2026-12-26 (night, last): scale bars read; three maps of borehole columns set aside

Blake: "go ahead with WSP 1695", then, of its drawings, "the geology is not filled in between boreholes", and "set those aside". **1,364 pass, 581 review, 331 fail, 257 no line** (1,364, 565, 331, 294 before): 2,533 sections on 724 maps.

- **WSP 1695, WSP 1669-Y and WSP 1539-X are set aside** (21 sections, `wells_only`): borehole columns with nothing drawn between them. 289 sections are set aside in all.
- **What was on file of WSP 1695 was wrong**: its sections are drawn at 1:12,000 by the bar beside them, under maps at 1:31,680, not at twice the map's scale.
- **Graphic scales are read** (`scalebar.py`). On scans where one is found, 566 of 712 passing sections have a bar within 5% of the scale their lines show. A section nothing has placed that has a bar by it at another scale than its map's is looked for again at that (`by_bar`), and kept only on a line
  between both its letters. New: Bulletin 1111-G A and PP 486-H I pass; reviews on WSP 1576-I (seven), PP 788 (two), PP 486-H F and I-514-B BB, all looked at on their maps.
- **I-514-B's B, E and F are reviews**, by the old topographic maps of this evening's first milestone.
- **Mended: wrong scales from the line ends merged earlier the same day.** Seven sections in the right place had the map's scale for the drawing's own and an exaggeration up to ten times too large (PP 486-H H, 210 for 20). The scale is now taken from a line whose ends are its letters. Seven older ones have the same fault still
  (`OPEN_ISSUES.md`, 8).
- **Down**: PP 486-H G and H, pass to review: read at their own scale, 71 and 72% of their area is named, and a pass needs 75%.
- One run of 16 maps took 50 minutes and was cut off, where 15 to 20 had been said; two of its maps are not checked yet.

### 2026-12-27 (overnight): misread drawings read again

Blake, on the 175 fails and sections with no line whose drawings were misread: "ok so looking like an overnight project. we don't need 30 minute batches overnight, just work the most efficient way". **1,454 pass, 642 review, 239 fail, 214 no line** (1,364, 581, 331, 257 before):
2,549 sections on 724 maps.

- **Most of the 175 were one trouble**: the ground line taken from the base line, a frame rule, a label or rock drawn above the ground (some 80), the drawing cut short or two read as one (45), heights from the next drawing (17). The rest: folio strips (21) and one map's slanted drawings (8).
- **A drawing that nothing has placed is read again by the vision model** (`drawing.py`, `seen_again` in `check._placements`): which drawings are there, their ends and letters, the land surface, a piece at a time and moved onto the ink, and the ticks at each end. The ground picks between the readings.
  Tried alone first: of 124 with a line to test on, all failing, 63 fitted at r 0.85 or more and 36 at 0.95 or more.
- **Run on every map with a section unplaced** and not only the 175's: 250 maps, some six hours in copies. Looked at on their maps: nearly all the new passes and reviews. Left out for wrong lines: nine maps (`OPEN_ISSUES.md`, 8).
- **Drawings go under their own letters now**: some had been read with a neighbor's. Numbers and Roman numerals count as letters (PP 281's V to XV, PP 465's 10).
- **Mended on the way**: the slant limit where each scale is read at its own end; a second drawing under the first taken in with its colors; a scale printed on the sheet stands before the one a line's length gives.
- **Down**: 4467 G, pass to review, its place unchanged: its units' colors now speak against their names.
- Known lines: right at both ends 378 of 844 before the last map (330 the evening before).
- Next, as Blake said: new states.

### 2026-12-27 (day and night): California

Blake: "Let's start on California", and in the evening "Run independently into the night to finish up California's run". `states/CA.md` has every map. **1,674 pass, 756 review, 309 fail, 331 no line** (1,454, 642, 239, 214 before):
3,070 sections on 852 maps.

- **139 maps run, 521 sections on 128 of them: 220 pass, 114 are reviews, 70 fail, 117 have no line.** 42% pass; the folios and the maps since 2000 did best,
  oil and ground-water reports worst. 25 State Waters maps are set aside unfetched (seismic profiles of the sea floor), and six with no usable section on their plates.
- **Cost**: 12 hours and 24,200 vision readings for the first run, 2 hours more for 18 maps that passed the 45-minute limit. Batches of five left the slots half idle; batches of 20 kept them full. All but two of the 18 finished on the second try, at a limit of 90 minutes.
- **Mended**: a check that stopped on a polygon crossing itself (PP 819; `lines.py`); PP 1339's plates, listed under two maps, and Bulletin 945's under one chapter, so that sections were on record twice.
- **Three passes are on wrong lines**, found by looking at the 29 that rest on an allowance or have little ink under them: `known_wrong.json`. All three are on flat ground.
- Known: the Nevada City folio at 1:14,400 fails by some 200 m; sections printed sideways are still missed.
- Next in the agreed order: Colorado, when Blake says so.

### 2026-12-28: the allowances for flat ground ask what the map shows

Blake: "Tighten the flat ground rule then go through and classify the fails and no lines in detail".

- **On relief under a quarter inch of map no allowance is given to a line the map doesn't bear out** (`check._line_unseen`, SPEC.md §10.3): one under 0.7 on ink, or traced through bends its drawing doesn't mark. It is a review.
- **From the evidence**: all 159 passes by an allowance on such ground had their line's ink measured, and 42 were looked at on their maps. Of 12 under 0.7, two were on wrong lines and four a little off; the others are right or printed too faintly to tell. Of those above, one was wrong, traced along a road.
  The 216 passes on such ground that need no allowance were measured too: the 18 with little ink were looked at and none is plainly wrong, so the rule leaves them.
- **13 passes are reviews now** (WSP 1254 A, WSP 1000 B and OF-69-328 C, the three known wrong, among them), and no other status moved. Some of the 13 are right, on faint lines.

### 2026-12-28: California's fails and sections with no line, sorted one by one

The second half of the same request. All 187 were looked at on their plates (`sources/sorted_california.json`, counts in `states/CA.md`), by the classes of 2026-12-22, with the ground searched for each fail.

- **70 fails**: the map 22, the line 22, heights 9, flat ground 6, surface 4, scale 3, four others.
- **117 with no line**, 107 drawings: the line is there and was missed 55, drawn at another scale 25, the map not placed 14, split between sheets 12, not a section 5, on an index map 4, none printed 2.
- **What stands out**: sections named by two different letters (36 of the 187), and lines that bend (77 of the 117). Of the 55 missed, 19 are missed for the first and 17 for the second.
- **Checked**: every printed end given was looked at again close up. On 11 of the 15 fails whose line is wrong and whose own map is placed, the ground fits a straight line between the new ends at r 0.85 or more, where 13 were under that before.
- Nothing in the pipeline changed, and the ends are not used by it yet.

### 2026-12-28 (evening): California's four fixes

Blake: "We can do the fixes first", then "Run it all the way through". **1,720 pass, 811 review, 271 fail, 269 no line** (1,661, 769, 309, 331 before): 3,071 sections on 852 maps.
California's own: 270, 149, 49, 54 (216, 118, 70, 117 before).

- **Printed lines with their bends** (`sources/line_ends.json`, 528 in all, 96 of them new; `course_pt`): the whole bent line was read by eye and looked at on its map, and `check` tries it as it is. 210 passes and reviews now stand on lines read by eye.
- **Sections named by any two letters** (`vtrace._over_ends`): the two level with each other right over a drawing's ends.
- **Drawings at their own scale**: a line read by eye counts as one between its letters, and gives the scale.
- **Maps in the wrong place**: maps printed at an angle (`coords._turned_fit`; OF-88-691, and PP 116's plates 1 and 3); labels of minutes alone; the township labels in pairs astride their lines (`landgrid.by_pairs`; OF-66-21); a shift of up to 25 mm where three sections agree (`ground.shared_shift`),
  a folio's sheets together (Nevada City).
- **Checked in a copy on 108 maps**: those with new lines, those the changed steps touch, and 35 at random, on none of which a status changed. 105 were merged; three keep their earlier records, since a pass on each would have become a review (4405, 4507, 20893; `OPEN_ISSUES.md`, 8). `tools/rejudge.py` lists nothing.
- **Down**: PP 116 C, review to no line: it had stood on a chance straight line.
- One recheck was cut off by a time limit of mine twice, and run again.
- Next in the agreed order: Colorado, when Blake says so.

### 2026-12-28 (afternoon): Virginia, Maryland, West Virginia and the District of Columbia

Blake: "i want to do some smaller states first before colorado", then "Let's do mid Atlantic. Let's do 16 gb of memory". **1,785 pass, 883 review, 285 fail, 288 no line** (1,720, 811, 271, 269 before): 3,241 sections on 909 maps.
`states/VA.md` has what holds for the four, and each has its own table.

- **62 maps, 170 sections: 65 pass, 72 are reviews, 14 fail, 19 have no line.** Five maps gave no section; three of those have nothing to find and are set aside.
- **Cost**: 3 hours in one batch of all 62, some 7,000 vision readings. No check failed or ran out of time (the limit was 90 minutes; the longest took 77).
- **The scheduler** (`tools/recheck.py`): `--unknown GB` says what a map never checked counts as, and a rounding no longer keeps the fifth of five maps waiting. Six ran at once where four did.
- **Looked at**: every pass's check plot, and 22 passes' lines on their maps, all on the printed ones. I-2607 D has its heights from the axis beside it and is held out (`known_wrong.json`).
- **Two maps came as one sheet in two files** (OF-2005-1331, GQ-1800), so their sections were on record twice; each has one file now.
- Missed: OF-99-423's two sections, one each on OF-79-528 and OF-2009-1153.

### 2026-12-28 (evening): Tennessee, the Carolinas, Georgia, Alabama, Florida, Mississippi and Kentucky

Blake: "lets prepare a southeastern states batch to run", then "ok lets get started with 16 gb". **1,856 pass, 986 review, 315 fail, 312 no line** (1,785, 883, 285, 288 before): 3,469 sections on 979 maps.
`states/TN.md` has what holds for the eight, and each has its own table.

- **74 maps, 228 sections: 71 pass, 103 are reviews, 30 fail, 24 have no line.** Of the 22 sections on maps since 2000, 17 pass and none fails.
- **More reviews than other groups** (45%), as Blake noticed during the run: 121 of the sections are folio strips, on lower ground than the mid-Atlantic's; 42 are held for nothing but low relief.
- **Plates looked at before the run**, for the first time: eight of 82 maps taken out, one of them (GQ-569) because the Warehouse has another map's plates under its number.
- **Cost**: 3 hours 50 minutes, some 10,600 vision readings.
- **Looked at**: every pass's check plot, and 16 passes' lines on their maps, all on the printed ones. I-2175 E has its heights from the axis beside it, as I-2607 D did, and is held out (`known_wrong.json`); no other section on record has the same fault.
- **Not finished**: OF-95-261, whose check stops on a line with no ground under it. Left for the next fixes, for it is in the code that places every map.
- Next, not agreed: the folio strips' sea level (12 of 19 strip fails), PP 311's plate 17.

### 2026-12-28 (night): folio strips' sea level, and two small fixes

Blake: "Let's do a round of fixes now". **1,863 pass, 984 review, 310 fail, 312 no line** (1,856, 986, 315, 312 before).

- **A strip with no "Sea level" of its own takes the depth lettered on its sheet's others** (`folio._lettered_depths`, `sheet_level_tried`), where that puts it on the ground: Folio 118 S3, 1,462 ft low, is a pass; so are Folio 226 S6 (r 0.60 to 0.99) and Folio 26 S5.
- **A second reading is held against readings of its own length** (`check.AS_LONG`): a sea level rightly lettered was thrown out where a 1.7 in piece of the strip fitted by chance. Folio 219 S6 was 4,580 ft off and is 61; Folio 39 S2 and S3 pass.
- **Every strip of all 115 folios was placed with both codes** (566 strips, placement alone, 20 minutes): ten better, none worse. In full checks two passes became reviews, for how much of them is named: Folio 219 S3, now read over 30 km of its line and not 21, and a strip of NGMDB 2372. NGMDB 2308's S2 is read over 27 km and not 36.
- **Tried and dropped**: reading strips from their other edge. None of them fits.
- **Folio 25 is not misread**: its drawings stand 1,200 to 1,400 ft too high over the sea level it prints.
- **A height scale far beside its drawing** isn't its own where the one at the other end is (`check._off_drawing`): I-2175 E, 656 ft low, is 62, and is off `known_wrong.json`. I-2607 D is another case and stays on it.
- **A line with no ground under it** is turned down and no longer stops the check (OF-95-261).
- Checked in a copy on eight of the folios and eight other maps, none of which changed status; then on the 20 maps it mends.

### 2026-12-29: Texas, Arkansas, Oklahoma, Missouri, Kansas, Louisiana, New Mexico and the rest of New Jersey

Blake: "Go ahead with the 113 at 18 GB". **1,969 pass, 1,064 review, 381 fail, 383 no line** (1,863, 984, 310, 312 before): 3,797 sections on 1,069 maps.
`states/TX.md` has what holds for the eight, and each has its own table.

- **100 maps, 319 sections: 106 pass, 76 are reviews, 68 fail, 69 have no line.** Of the 38 on maps since 2000, 26 pass. 48 of the maps are of 1926 to 1974, and give 103 of the 137 that fail or have no line.
- **OF-95-261** is checked to its end: 9 sections, 4 reviews, 3 fails, 2 with no line. Its lines run partly over the sea.
- **Cost**: 5 hours 28 minutes in 18 GB, some 15,600 vision readings. Thirteen of 113 maps were taken out before the run, and four that gave nothing are set aside after it.
- **Looked at**: every pass's check plot, and 46 passes' lines on their maps, all on the printed ones but PP 479 B, which lies on the other map's B–B′ and is held out (`known_wrong.json`).
- **The time limit** (`tools/recheck.py`) stopped `uv` and not the check: PP 215 and Bulletin 987 ran on past 90 minutes and finished. It starts the check itself now, so that the limit stops it.
- Next, not agreed: PP 555's lines, the folio strips lettered in feet above sea level, Bulletin 787's map. In the agreed order: Colorado.

### 2026-12-29 (morning): fixes from the south-central states

Blake: "Ok let's do the fixes on this set". **1,986 pass, 1,075 review, 361 fail, 374 no line** (1,969, 1,064, 381, 383 before): 3,796 sections on 1,069 maps. 17 more pass and none fell.

- **Folio strips drawn in black patterns** (`folio.read_again`): the scan for the land surface wants solid ink and fell through them. A strip that fails has its surface read by the vision model on a straightened picture, its heights counted from each level lettered along it, and is taken where the ground says so. Of 81 failing strips on 43 folios, 16 are mended (7 pass, 9 are reviews), and Folio 129 S5 went from review to pass.
- **Folio 194's heights are drawn doubled** (`height_scale`): its three long strips fit at r 0.99 to 1.00 with that, 85 to 124 ft off over 46 km, where they were 2,500 and more. Taken only where two strips of a sheet say so at r 0.9 or more.
- **A map its own lines say is off** (`check.OWN_LINES_LEAST`): Bulletin 787 lies 183 m off, and two of its sections had been slid along longer lines to where they fit, and spoke against moving it. Those are left out of a second vote, which needs three that agree and none against. Worked out from the records for the 167 plates it could touch, it moves only this one; with two it would have moved eight more.
- **A ratio that OCR reads twice, once cut short** (`check._whole_ratios`): "1:2" beside "1:24" made PP 555's sections 1:2,000. Nine of the twelve on its plate 2 have their lines now, each between its letters: 4 pass, 2 are reviews. G crosses the Chino pit, dug some 700 ft since.
- **A line that doubles back is none** (`section.DOUBLES_BACK`): SIM-3360 A had the frame round a figure; it passes at r 0.999.
- **PP 479 B stays held out**: its line begins on the southern map and ends on the northern one.
- **Checked** in a copy on the maps mended, two other folios and ten maps at random, none of which changed status, then on the 15 maps.
- **A mistake, mended**: a test of the time limit ran a check in a hand-made copy whose database still named the real records' files, and deleted PP 215's twelve. They were made again from its kept placement, the same. Copies are made by `check_in_copy.sh` only.
- Next, not agreed: sections printed sideways beside their map (HA-279, WSP 639, Bulletin 658, and the 23 on file). In the agreed order: Colorado.

### 2026-12-29 (later): the fails and missing lines of the last three runs, sorted

Blake: "if we haven't sorted and classified the fails and no lines from the last couple of runs lets do that". No record changed.

- **All 203**, 98 fails and 105 with no line, are in `sources/sorted_south.json`, each with its cause, its letters, its printed line's ends where seen (170) and why. Every pair of ends was looked at close up, and the fails' were tried against the ground. Counts: `FAILED_SECTIONS.md`, `NO_LINES.md`.
- **The fails**: the line 22, heights 21, the map 17, the surface 14, 24 others. 32 are folio strips.
- **No line**: missed on a placed map 28 (15 for letters unread), a plate not placed 26, only on an index map 20, drawn at another scale 19, 12 others.
- Next, not agreed: use the ends (`sources/line_ends.json`), nine fails of which the ground already bears out; set aside the 14 that are no sections; give Bulletin 987's plans their own scale; place the plates that print their coordinates (PP 187, PP 519, PP 555, OF-95-577).

### 2026-12-29 (day): fixes from the sorted fails

Blake: "lets focus on fixes during the day". **2,004 pass, 1,122 review, 333 fail, 317 no line** (1,986, 1,075, 361, 374 before): 3,776 sections on 1,069 maps, 20 fewer for drawings set aside, repeat readings and pieces of strips.

- **131 more lines read by eye** are in `sources/line_ends.json`, 26 of them folio strips' edges; every bent one was looked at on its map. PP 230 gains four passes, Bulletins 828, 1141-B and 2095 one each.
- **Bulletin 987's detailed plans** print a scale and north but no coordinates. Plate 10's five sections, slid together over the ground at 1:1,200, fit at one place (9 ft; the next best 22 to 29), where the district map draws the plate's outline;
  plate 17's two at another (r 0.98 and 1.00), some 190 m from its outline as measured off that small map. One pass and six reviews, all fails before: plate 10's sections stand 41 ft low all along, on the mine's own datum.
- **Placed from what they print**, by an AI assistant: PP 187's plate 16 (one crossing of latitude and longitude), PP 519's plate 8 and PP 555's plate 3 (a section corner of BLM's survey each), OF-95-577's two maps (corners). Five passes and seven reviews more.
- **A map can have several plates placed by points** (`others` in a placement), and placing one no longer switches off the later steps on the map's other plates (`by_points`). A plate placed so gives its scale to its sections and their limits
  (`own_scale`), and a line read by eye on it is on NAD83, as its points are.
- **A scale a sheet prints** gives way to a line between a section's own letters: OF-95-577's 1:250,000 is a small map's beside its sections.
- **Folio strips that fail are read once more** (`folio.between_ends`): from their cut edge down, their levels read there, between the whole strip's ends where those are on file. Eight are reviews, Folios 194 and 199 have a pass more each, and pieces of strips
  read better elsewhere are dropped, the others keeping their numbers.
- **Set aside**: 20 drawings, 15 that are no sections or have no line printed, and Bulletin 987's five of ore bodies 30 to 60 m long.
- **Checked** in a copy on 91 maps, ten of them at random, whose statuses all stayed. One map got worse, Folio 141, and does so with the code before these fixes too: it was not taken (`OPEN_ISSUES.md`, 8). The 18 new passes were looked at on their maps, all on the printed lines.
- Next, not agreed: PP 187's plate 21, Folio 141, Folio 25. Colorado, 140 maps ready.

### 2026-12-29 (noon): 0.5.0 is built

Blake: "Cancel Colorado I'll do it myself. Let's get ready for a push and release". Built and checked; not pushed, tagged or published.

- **3,037 sections from 957 USGS maps in 45 states and DC** (1,975 pass, 1,062 reviews; 0.4.0 held 1,730 from 580). `DATA_QUALITY.md` is new for it; the one for 0.4.0 is in `docs/history/`.
- **On the six held-out sets** 137 of 220 printed sections pass (120 in 0.4.0) and 183 are placed (167).
- **Searched for a better place**: the 2,530 passes and reviews that are new or changed since 0.4.0. 274 had one; the 48 strongest were looked at on their maps, and three are on wrong lines: PP 1339 F, PP 495-C E, OF-74-92 A.
- **Rock of another drawing.** OF-70-333 A passed with a right line and surface and mostly the rock of the section printed below it: the surface check can't see it. Every section was then searched for a wide empty band in its rock: WSP 1550 D and I-2626 A, both in 0.4.0 too, have the same fault.
  All six are held out, 17 in all (`sources/known_wrong.json`). The tracing should ask whether what it takes in is one drawing: not built.
- **The readings pack** has 1,210 maps. Its importer would have refused it whole, for the survey grid's files that landgrid.py's maps list: mended. Tried in an empty home, Bulletin 1147-F's twelve sections: eleven are the same field for field, and C fails where it passes on record, because
  today's code asks five questions that of 2026-12-26 did not.
- **The images are two files** now, by map number: 2.2 GB together, and GitHub takes under 2 GiB each.
