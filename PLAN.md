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

The log since release v0.5.0 was built. Earlier entries are in `docs/history/`, a
file to each release:
[PLAN_LOG_v0.1.0.md](docs/history/PLAN_LOG_v0.1.0.md) (2026-12-06 to
2026-12-11), [PLAN_LOG_v0.2.0.md](docs/history/PLAN_LOG_v0.2.0.md)
(2026-12-12 and 2026-12-13), [PLAN_LOG_v0.3.0.md](docs/history/PLAN_LOG_v0.3.0.md)
(2026-12-14 to 2026-12-17), [PLAN_LOG_v0.4.0.md](docs/history/PLAN_LOG_v0.4.0.md)
(2026-12-17 to 2026-12-25) and [PLAN_LOG_v0.5.0.md](docs/history/PLAN_LOG_v0.5.0.md)
(2026-12-25 to 2026-12-29). A reference elsewhere to "PLAN.md" with a
date up to 2026-12-29 is to an entry there. When a release goes public,
the entries up to it move to `docs/history/PLAN_LOG_<version>.md`.

### 2026-12-29 (afternoon): 0.5.0 is public and the API serves it

Blake: "Go ahead with the push and all three steps".

- **v0.5.0 is a pre-release on GitHub**, at df5fa8a, built at d3f934f: the data, the images in two files and the readings pack, each with the hash its notes give. The data was downloaded back and is the same file.
- **The API serves it**: 3,037 sections and 11,027 files (1.2 GB), every one there with its hash. Its four checks, against the public address on samples (100 points, 200 columns, 17 maps, 21 sections in full), find no problem. For a minute or two after the deploy some answers still came from
  0.4.0, and the first check of positions failed for it: wait before checking.
- 0.4.0's files stay up, on GitHub and in the API's storage. Whether to withdraw them is Blake's to say.
- Colorado is Blake's to start.

### 2026-12-29 (afternoon, later): the disk cleared

Blake: "we need to do some cleanup since i'm getting very low on storage". 39 GB free before, 192 after.

- **Claude Code had kept a transcript of every question put to the vision model**, the picture in it: 204,686 files, 141 GB, in `~/.claude/projects/`. They were not the cache of replies (`~/bsg-cross/cache/vision/`, untouched). Deleted, and none is saved from now on
  (`CLAUDE_CODE_SKIP_PROMPT_HISTORY`, set in `src/bsgx/__init__.py`: a line in `vision.py` would have undone the kept placements of 830 maps).
- Two maps checked after it from the cache alone.

### 2026-12-29 (afternoon, later still): faults audited, and a plan

Blake: "i want to find a way to assess the quality of the geologic fault extraction process. are faults being reliably classified?", then "Write up a fault improvement plan doc. Then we can get started."

- **No.** Born-digital sections show 46% of the faults their authors map across the line; kinds agree on 24 of 122; scans find about 41% of drawn faults by eye, and under 150 dpi at the model 29%.
- `FAULT_PLAN.md` has the causes and the order of work. A warning on fault kinds is in `DATA_QUALITY.md`, 4: release 0.5.0 has 2,210 lines with one.

### 2026-12-29 (evening): fault kinds and shared paths

Blake: "Colorado can wait until this is sorted out."

- **A kind only where the legend names one** (`lines.classify_faults`; SPEC.md §10.4). A legend's kinds of fault are one line with different teeth and arrows, so the line's style says nothing about the kind.
- **A path is read stroke by stroke** (`lines.section_strokes`, `seen_faults`): 78280 and 76910 hold a sheet's faults in one path, which the frame test threw out whole. A stroke from such a path is cut to the rock and must have ink under it in the render.
- **`tools/fault_score.py`** scores faults against the authors' own map data (`sources/fault_truth.json`, 87 sections) and, when they are made, marked scans.
- Checked on 30 maps in a copy (26 minutes): mapped faults that show 46% to 55%, on well-placed sections 55% to 71%; no grade changed. `FAULT_PLAN.md`, "Done so far".
- Seen on the way: 82819 A reads its contacts as faults (419 lines), as before. Next.

### 2026-12-29 (evening, later): contacts that passed as faults, and which of two files is kept

- **A fault by legend style is heavier than a contact itself** (`lines.classify_faults`), not only its legend entry: contacts within 0.15 pt of the lightest fault symbol were all read as faults (30333, 46653, 71619, 82819, 104367, 119158). Ours confirmed by the authors, 63% to 68%.
- **Of two readings of one sheet that get one verdict, the one whose lines were read is kept** (`check._one_record_a_sheet`). The first batch after the merge took 108200 B from the file with no linework, which fit 35 ft better and had none of its 10 faults. Five two-file maps checked: no other change of status.
- Batch 1 (30 maps) is in the records and matched its copy exactly.

### 2026-12-29 (night): the rest of the maps brought up, the scans marked, and pieces tried

- **A second batch of 44 maps** carries the fault fixes to the records. Born-digital mapped faults that show: 46% before all of it, 57% now; well placed, 55% to 72%. Kinded lines 2,458 to 421, 402 of them on 71619.
- **Most of that batch was checked in full** (code since 0.4.0 had changed what placed those maps), and two maps came out worse for reasons that have nothing to do with faults, so their earlier records were put back: 19721 and 30333 (`OPEN_ISSUES.md`, 13).
- **The scans have a set to score by**: `sources/fault_marks.json`, 111 faults on 21 sections and strips, marked by Claude and checked by no person. As the records have them, 42% are found, 24% where the model saw the drawing under 150 dpi.
- **Pieces at 200 dpi, tried on the set**: 76% found where only the drawings seen under 150 dpi are cut up, and 95% of lines right. 300 dpi is no better. `FAULT_PLAN.md` has the figures and what a run over all 1,279 such sections would take.

### 2026-12-29 (night, later): scans read in pieces

- **A drawing the model would see under 150 dpi is asked about in pieces** of its drawn rock at 200 (`vision.find_faults`). On the marked set 43% of faults found becomes 77%, and 79% of lines right 92%; drawings seen at 150 dpi or more are asked as before.
- Five maps checked in a copy: 97702 A 7 fault lines to 24, 42276 A 2 to 22 and B 0 to 13, no grade changed.
- **Asking again for a missing verdict** was tried and left out: it found no marked fault that wasn't found already.
- **No record has it yet.** 1,281 sections on 568 maps would gain by it; the run is 6 to 10 hours of asking and about a day of checking, and waits for Blake (`FAULT_PLAN.md`).
- **71619 brought up** once the memory limit was raised to 16 GB (Blake): 402 fault lines, nearly every contact, to 96 on the heavy lines; nothing else changed. Born-digital, ours with a mapped one 65% to 70%.
- **The run, timed since**: asking is 3 to 5 hours, not 6 to 10, and checking 6 to 16 hours in 14 GB, the longer of the two. Skipping the pieces where the whole picture listed no fault was tried on 37 sections and isn't worth having (`FAULT_PLAN.md`).

### 2026-12-29 (night, later still): faults that meet are kept apart

- **The run of step 4 is going** (Blake: "we might as well do the full run to have lower chance of misses").
- **4620 B went from 9 fault lines to 2** in it, though the model named all three large faults. Our joining step (`lines._merge_guides`, from the first tracing of faults on scans) joined any two answers that touched and sorted their points along one axis. Two answers are now one only where they come from two pieces and one runs alongside the other or past its end; what two traced lines share is left to the longer. What one piece lists as two stays two (21027 F's pair of parallel faults).
- Marked set, from the same answers: 86 of 111 faults found to 96, lines right 92% to 89% (the new misses are short or beside a marked fault). 4620 B has its faults as drawn.
- The run was stopped, given this code and started again; the answers already asked are cached.

### 2026-12-30: the records brought up, faults only

- **The run of step 4 was stopped after 183 maps** and carried on reading faults only (Blake: "Switch to faults only"). As first started it checked each map in full, placement and all, and would have taken about a day more; it had not been said plainly that it did.
- **`tools/reread_faults.py`** renders a section's drawing from its record, reads its faults as `check` does and swaps the fault and contact lines. On maps checked in full that night it gave the same lines. 564 maps in 1 h 46 min, none failed.
- **All 747 maps with a vision model's faults are read so.** By `tools/fault_score.py`, against 111 faults marked on 21 scans (marks checked by no person): 42% found before, 86% now; 84% of our lines on a mark before, 98% now.
- **13 sections that lost lines were looked at.** On 11 the old lines had been wrong: coal beds, dikes, contacts, bedding, the edges of intrusions or a tangle. 42274 A loses the middle of a long fault, 695 B most of a low thrust. Keeping the whole picture's answers beside the pieces' was tried and left out: 1 mark more of 111, lines right 89% to 83%.
- **Of the full run's maps**, 4507 S went from pass to review by being placed again, which has nothing to do with faults: its records were put back and its faults read (`OPEN_ISSUES.md`, 13). No other grade fell.
- **An old crash mended** (`coords.fit`, met on 4483): two fits of different sets of labels were compared as if of one set.

### 2026-12-30 (morning): the lost fault lines

- **31.5 m of fault line on paper was gone after the rereading** (14%). Most was rightly gone; of 66 pieces judged by eye 23 were real, and our own code had lost many of those.
- **Three causes mended**: the tracer kept only the longest unbroken stretch of ink; a band-edge test threw out real faults (34 of 36 looked at); a candidate the checking pass left out of its answer was dropped. `FAULT_PLAN.md`, "The lines the rereading lost".
- **The first fix took lines away too** (a few solid faults on 13427, two thrusts on 4470), found by holding the records against the morning's. Each guide is now traced both ways, and an unanswered line is joined to no other.
- **All 747 maps read again from cached answers**, 14 minutes. Marked scans: 89% found (86%), 96% of lines right (98%). 48.2 m of line new, 2.3 m gone.
- **Blake, on where this goes next**: a review and digitizing page for people to add and correct what is left (`OPEN_ISSUES.md`, "Waiting for a decision").

### 2026-12-30 (midday): the review page mended, and its successor begun

- **`bsgx review` opened to an error**: a function in `reviewui.py` had the name of the `geology` module and hid it. Its list also graded every section again each time it loaded (165 s, and after every save); a section with no reviewer's word on it now keeps the grade on its record, which was the same for all 3,456. The list takes 4 s, then 0.1 s.
- **Blake: the page is too heavy.** One save set off a check of 738 s. Reviewing moves to a web page on the API's data, with a label each for placement, geology and faults, edits kept apart until approved, and approved parts locked (`OPEN_ISSUES.md`, "Waiting for a decision").
- **Section ids from 0.4.0 to 0.5.0**: 1,702 of 1,730 kept, 27 of the other 28 still with sections on their sheet page; 118 of the kept have another number of polygons. So a locked part is to be kept whole and not as edits.

### 2026-12-30 (afternoon): drawings read to their base, on every record

- **Sections stopped short of their drawing's base** (Blake, on Nephi's in the review page): a drawing was cut at the lowest tick read on its height scale. `raster.drawn_below` finds where it ends, by its rock's color or its frame, and `check._to_its_base` reads it down to there. `LESSONS.md`, "Where a drawing ends".
- **`tools/reread_sections.py --below` read them again on the real records**: 723 maps in 3 h 7 min, 651 sections. 39 went from review to pass and 11 from pass to review. 2 could not be read again as they lie (9171 A, 14123 A), and 49 were not tried, their kept placement being older than their record: they need an ordinary check.
- **Every section whose grade or named share fell was looked at** beside its old reading, 37 in all. On 25 the new one is as good or better: what is named fell because the rock now reached has no name in the legend. The 12 others have their old records back (4290 E, 4507 N, 4217 F, 285 C, 11101 B, 14194 B, 19563 A, 19562 B, 19614 A, 20117 B, 21089 A, 67308 B). Passes: 2,003 to 2,037.
- **Two mistakes in release 0.5.0, mended in the code**: `QAOffsetMeters` had the wrong sign where a drawing runs against its line (`publish.offset_m`; every one of the 72 that could be told), and the picture's stated edges went past the page where its frame does (9137 A by 4% of its height, 74855 A by 3%). 0.5.0 itself is as it was.
- **For the review page**, beside a release and not in it: `tools/pictures_around.py` (the drawing with more of its sheet around it) and `tools/beside_release.py` (the ground along each line, and each map's whole legend).
- **Blake: "Human approval wins"**: a part a person approved as good counts as a pass whatever the program's check says. `release` doesn't read approvals yet.

### 2026-12-30 (evening): the last maps with drawings cut short

- **The 30 maps that `reread_sections.py` couldn't do were checked in full** (Blake: yes), in a copy: 26 min, 162 sections. 145 of the new records were taken and 17 old ones kept, after every section that changed was looked at beside its old reading.
- **Five up**: 2528 B (4 bodies to 23), 70449 A and 24691 D from review to pass, 4405 C from fail to pass, 16507 A from fail to review. **One down, rightly**: 20893 C had named everything under the Frontier Formation's top as the Frontier. Passes: 2,037 to 2,040.
- **Kept as they were**: 2985 whole and the 4507 plate, which a check now places worse (`OPEN_ISSUES.md`, 13), 4507 N (blank paper outlined) and 4405 E. 15 sections are still cut short (`OPEN_ISSUES.md`, 14).
- **The API serves what is beside the release** since that evening: wider pictures, the printed map along each line, the ground there, each map's whole legend.
- **The new review page** (its own repository) can now draw, move and delete faults and contacts, and outline rock where none was found.
- **And move a section's line, put its heights right and draw its land surface again** (Blake: "Go ahead with the last editing tool"). For the line it needs to see the printed map, so `tools/printed_maps.py` cuts the plate along each released line,
  level and with its corners on the ground. The page measures the fit as `check.compare` does and reads the ground from the same USGS files: on 3,012 sections half its shape matches are within 0.0006 of the pipeline's. `release` can't read any of these edits yet.
- **And take a review from a draft to an approved, locked part**: accounts by emailed link, submitting, an approver's answers part by part, unlocking. It runs on Blake's machine only: nothing is deployed and no email has been sent. `release` can't read approvals yet; an approved part is kept
  whole, as that repository's `SPEC.md` §6 says, for when it can.

### 2026-12-31: Colorado, the last of the lower 48

- **140 maps in one night** (Blake: "Ok let's kick off Colorado"), 6 h 20 min at 14 GB: 363 sections, 192 pass, 72 are reviews, 22 fail, 77 have no line. Passes: 2,040 to 2,232. `states/CO.md` says what each map gave and what was seen and not fixed.
- **One check stopped**: OM-94, on a scale bar two of whose numbers were read at one place, which divided by nothing (`scalebar.scale_bars`). Mended, and the map run again. It changes no other record: the pair passed over is one that stopped the check before.
- **All 192 passes' plots were looked at, and 37 of the less sure lines on their plates**: all on the printed lines. One has rock that isn't its own (`OPEN_ISSUES.md`, 16), and so have two from earlier runs.
- Left with a listed plate: Alaska (105), Puerto Rico and the Virgin Islands (43), Hawaii (1).

### 2026-12-31 (later): Colorado's fixes, and sections printed up the side of the sheet

- **Sections printed sideways are read** (`OPEN_ISSUES.md`, 7; missed since the first states). The vision model had boxed them on the plates as printed all along, and `vtrace.section_frames` dropped every box taller than wide: 183 that no section covered, on 88 maps, in replies already
  kept. A plate with such boxes now has its turned copies shown to the model too, the one whose text there reads first (`check._way_up`), and the other where drawings are still missing: on OF-2001-226 and OF-49-38 the rest of the sheet reads the other way.
- **91 new sections on 36 maps**: 27 pass, 26 are reviews, 16 fail, 22 have no line. The 142 drawings boxed on the 73 maps left after the first test were looked at: 33 maps have true ones, and the others are mine workings and pieces of upright sections. Bulletin 1994 has six in place of one, PP 54 five, WSP 639 five, HA-279 four. I-1524 A and Bulletin 1994 A went from fail to pass.
- **The letters at a drawing's ends are asked for on a turned copy only of drawings boxed there.** Asked of all, I-1524 D's D″ was read as a second D′, the drawing cut at it, and a pass lost.
- **A drawing's scale no longer takes in the one below it** (`check._without_stray_tick`): SIM-3156 A, I-2626 A, OF-70-333 A and WSP 1550 D read the lower drawing's top tick, or a number under it, as their own lowest. Such a tick stands 2.5 steps or more under the next, as many true ones do whose neighbors weren't read, so it takes either
  a section found with that very tick at its top, or 0.25 in of bare paper across the drawing and its side lines: 0.47 in or more on three, 0.09 or less on 66 others. All four are off `known_wrong.json`; OF-70-333 A passes.
- **PP 1753's six sections of the Ouray district have their lines on a small location map** with its corners' coordinates, on the sections' own plate. Taken off the plate's strokes into `sources/line_ends.json`: five are placed, three of them passes. The sixth is read as a second E.
- **Set aside**: ten sections (nine on mine plans, one generalized figure) and four maps: PP 868, MF-1989 and PP 1505-A, whose drawings are diagrams by their own titles, and SIM-2835, logs of drill holes joined by their coal beds. **What I had said of Bulletin 955-D was wrong**: its plans do print section corners (`states/CO.md`).
- **Checked in a copy**: 60 maps in all, 82 min for the 33 (Blake: "go ahead") and under 30 for each of the rest, and the plot of every new pass looked at. No section lost its grade. 11 ordinary maps run with them kept theirs, and their records stay as they were. 48 maps merged (`~/bsg-cross/notes/sideways-2026-12-31/`, with a backup).
  Passes: 2,232 to 2,266.
- **One new review is on a wrong line** and held out: I-2174 A. Its printed line is on file, but one read by eye is tried only for a section that fails or has none.

### 2026-12-31 (evening): what people approve gets into a release

- **`release` reads `approved/<ngmdb_id>.json`** (Blake: "Approvals export next"; `approved.py`, `SPEC.md` §10.5), which the review page's repository writes from its database with `npm run export`. An approved placement, geology or faults takes the place of the program's, and the other parts are the newest reading. Nothing is approved yet: the page runs on Blake's machine only, and there are no such files.
- **A person's word goes before the check** (Blake, 2026-12-30: "Human approval wins"): a part approved as good counts as passed. The program's verdict on the placement and its numbers stay beside it, measured again where the placement is another. A placement confirmed as not right holds its section out until it is placed otherwise; a geology confirmed as not right is no pass.
- **A reading is known again by its picture's width and its land surface**, not by its margins as first planned: many drawings' edges were measured anew since 0.5.0. Of 0.5.0's 3,037 sections 3,022 are known in today's records, 14 were read with another frame, and one is on another file. Of 13,522 pairs of different sections on one map seven are taken for each other: five are one drawing on two plates, and two are 20468 I and J. A section under another name must therefore also have the very same heights.
- **What isn't known again is kept whole from the release before** (`--before`) and listed; without that folder `release` stops and says what would drop out. It also no longer empties the folder it fills before the new one is built.
- **Tried with made-up reviews**, since there are no real ones: `npm run sample:approvals` there makes 21 kinds of them (a unit named, a contact drawn, a fault moved, the line moved, bounds in and out, the surface raised), and `tools/approved_test.py` holds the build against what the page shows. Of 170 on today's readings 164 agree within its limits, a point of paper or so; of 170 made on 0.5.0 and laid on today's records, 167; of 40 reviewed a second time, 39. The ten that don't were looked at: seven have a surface drawn lower than their rock goes or higher over a gap, one lost a body at the surface, one was cut where it has no rock, and 108200 B's drawing lies 74 m along from where it lay. Five more, known to be in the wrong place, were held out as they should be.
- **Three mistakes found that way and mended**: a contact cut in two lost one half once the other was made a fault, and a line drawn in one review and made a fault in the next was there twice (both the page's); an outline that pinches to a point was dropped (here).
- With nothing approved a build is what it was but for the new empty fields (31 sections, compared file by file).

### 2026-12-31 (night): release 0.6.0 built

- **3,352 sections from 1,088 maps** in 45 states and the District of Columbia (Blake: "make the new release"): 2,239 pass, 1,113 are reviews. 0.5.0 had 3,037 and 1,975. 321 sections are new, 3,028 are 0.5.0's own in the same place, three have their plate in their name now and six are held out. Built at 1e6c7f2 with 0.5.0 as the release before; nothing in it is approved by a person yet, and nothing had to be kept from 0.5.0.
- **Compared with 0.5.0 section by section on a trial build first.** 43 went from review to pass and 7 from pass to review; those seven, and the 28 with less of their area named, were looked at: they are read down to their base now, and the rock there isn't in the legend. 524 go 5% or more deeper. Faults on the 2,684 scanned sections in both: 8,620 before, 13,329 now.
- **The 374 sections new or on another line were searched for a better place on their maps**: 38 had one, and the 23 strongest and 27 new reviews hardly on ink were looked at. Four are on wrong lines (GQ-504 B, PP 1424-A A, WSP 1377 D, OF-76-703 A), and three folio strips have their heights misread by 560 to 1,660 m (2333 S1, 2463 S4, 2477 S2). All seven are on `sources/known_wrong.json`, 27 now.
- **`known_wrong` let one through** on the trial: I-2174 A's ends were listed in the other order than its record has them. `release` compares them either way now.
- **Printed strokes counted as bodies** on 39 born-digital sections (`OPEN_ISSUES.md`, 16), the worst 109016 A with 785 outlines. Released as they are, and said in `DATA_QUALITY.md`, 3. 108200 B was checked again and is clean.
- **The checks**: `rejudge.py` changes no record; every GeoPackage opens in QGIS with its style; each JSON is valid; the maps the work was never built on: 183 of 220 printed sections placed, 139 pass (137 in 0.5.0).
- **`tools/caches.py export` stopped** on 26 maps set aside with nothing to find, which have never been checked and so have no list of readings. It leaves such maps out now and says how many; any other map without a list still stops it.
- **`tools/pictures_around.py` misstated its edges on three sections** (9137 A, 74855 A, 20564 A, by 1 to 4% of their height): the release states a picture's edges as far as the page goes now, and the tool still took the whole frame. The API's documentation check found it. It takes what the release takes.
- **Beside the release**: the ground, the legends and the wider pictures are made for every section, the printed maps for 2,796 of 3,352 (11 have no map to show; 545 are left, some six minutes). The API's repository is ready for 0.6.0 on this machine, its four checks clean but for one depth of 413,534.
- Nothing is pushed, published or deployed: that waits for Blake.
