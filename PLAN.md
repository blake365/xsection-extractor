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

The log since release v0.6.0 was built. Earlier entries are in `docs/history/`, a
file to each release:
[PLAN_LOG_v0.1.0.md](docs/history/PLAN_LOG_v0.1.0.md) (2026-12-06 to
2026-12-11), [PLAN_LOG_v0.2.0.md](docs/history/PLAN_LOG_v0.2.0.md)
(2026-12-12 and 2026-12-13), [PLAN_LOG_v0.3.0.md](docs/history/PLAN_LOG_v0.3.0.md)
(2026-12-14 to 2026-12-17), [PLAN_LOG_v0.4.0.md](docs/history/PLAN_LOG_v0.4.0.md)
(2026-12-17 to 2026-12-25), [PLAN_LOG_v0.5.0.md](docs/history/PLAN_LOG_v0.5.0.md)
(2026-12-25 to 2026-12-29) and [PLAN_LOG_v0.6.0.md](docs/history/PLAN_LOG_v0.6.0.md)
(2026-12-29 to 2026-12-31). A reference elsewhere to "PLAN.md" with a
date up to 2026-12-31 is to an entry there. When a release goes public,
the entries up to it move to `docs/history/PLAN_LOG_<version>.md`.

### 2026-12-31 (afternoon): 0.6.0 is public, the API serves it, and 0.4.0 and 0.5.0 are withdrawn

Blake: "push both and switch over the live api. then finish the printed map pictures", then "pull the old versions".

- **v0.6.0 is a pre-release on GitHub**, at 176f789, built at 1e6c7f2: the data, the images in two files and the readings pack, each with the hash its notes give. The data was downloaded back and is the same file.
- **The files of v0.4.0 and v0.5.0 are taken down**, seven in all; their pages say so on top and why, and their tags stay. Each file was held against GitHub's hash before, and a copy is kept.
- **The API serves 0.6.0** since 1:05 PM: 3,352 sections and 30,060 files. Its four checks against the public address, on samples (100 points, 200 columns, 109 maps, 168 sections in full), find no problem.
- **The printed maps are all made**: 3,341, and 11 sections have none to show. 0.5.0's pictures can't stand in for a section that hasn't moved: 66 of 1,053 compared differ a little, their sheet being laid otherwise since.
- **The upload stopped three times** on a single 500 from the storage, which it now asks again, and once because parts started together wrote one settings file. Both are mended in the API's repository.
- **0.4.0 and 0.5.0 are out of the API too** (Blake: "remove them both"): 4,767 rows and 33,406 files. Links that name those versions answer 404 now. Their builds are kept on Blake's machine.

### 2026-12-31 (afternoon): strokes, label boxes and slivers are no longer bodies

Blake, on SIM 3429 A in the review page: "how do i delete a contact if something is wrongly circled", then "ok do the fixes".

- **What was wrong.** A plate drawn in Illustrator fills more than its units: strokes turned to outlines, the box behind a label, and slivers where the land surface is cut through a unit. Each came out as a body with a contact round it. On SIM 3429 the dike's label "Jd" stands in a box of the gray of the rock there, so the gray boxes and scraps all over the map were named diabase, 51 on A alone.
- **What is left out now** (`ink.py`): a color near none of the legend's with nothing wider than a pen line, dark or lying on rock; a straight-sided, tiny or lettered shape on a body of its own color twenty times its size; a sliver thinner than 0.6 point beside a real body of its color, which it is joined to. Blocks in a breccia and thin beds in a color of their own stay.
- **A refuted name doesn't stay on the scraps.** Where the vision model takes a name from every large body of a color, the small ones it isn't asked about now take the nearest large one's; before, they kept the old name if the large ones had got different ones. Nine sections had 82 such bodies.
- **Every born-digital section but 16 was read again** from where it lies (`tools/reread_sections.py --fills`; 175 maps, first in a copy): 148 of 373 sections have fewer bodies, and SIM 3429 A has 18 for 66. No grade changed, no section moved, no section lost a unit it shows. 5,250 of 8,500 lines marked "contact or fault, not distinguished" were edges of printed strokes and are gone; the faults score as before (`fault_score.py`). Nine sections are still mostly slivers, for 39 (OPEN_ISSUES.md 16).
- **The first way was wrong**: with the shapes left out before the vision model names the bodies, it saw other pictures and was asked again, and about ten sections in 130 had bodies renamed, right names among them. It is asked as before now and the shapes go afterward: no new question.
- **So was the first rule for ink**: OF 00-376 B's terrace deposits are 0.023 off their swatch, and went. A color is ink only where it is further from every swatch than naming allows.
- The review page has a button for the same thing by hand ("Part of the rock around it", with all that look the same), in its own repository; live that evening.

### 2026-12-31 (evening): the printed sheets for the review page

Blake: "doesn't look like the review interface has the legend or map viewers for new units or alignment." The printed legend had been agreed on 2026-12-30 and not built, and the printed map could only be seen while moving a line.

- **`tools/plate_pictures.py`** makes pictures of the whole sheets, small and in pieces at 150 dpi, kept once a sheet and not once a release, and says where on them the legend is and each section's drawing and line. The legend is found by its units' names in the sheet's text or in the words OCR read when the map was checked: 43 of 50 random maps, and each of the boxes looked at was on the legend. No model is asked.
- The API and the review page have their parts in their own repositories.

### 2026-12-31 (evening): the button and the flag are live

Blake: "yes" to putting both on the live page, and "add this to the queue" on the drill logs.

- **The API** says how many bodies each section has in `/v1/lines` (bsg-cross-api dc87a8e), and **the review page** has the button "Part of the rock around it" and points out and lists the 204 sections of more than 75 bodies (bsg-cross-review 9b48f41). Tried on the live page: 120 bodies on SIM 3429 B are 73 with one press, and the draft is kept over a reload.
- The printed-sheet viewer, committed after those two, is not up: its pictures aren't made and Blake hasn't said yet.
- **In the queue**: the drill logs read as rock (OPEN_ISSUES.md 18), then a release with them and the cleaned sections.

### 2026-12-31 (evening): drill logs, and all the printed sheets

Blake: "add this to the queue" on the drill logs, and "Ok let's do both" on the comparison and the sheets. Asked first whether the page could load the sheets from USGS: its server lets no other site show or fetch them (`X-Frame-Options: SAMEORIGIN`, no CORS header), and a sheet is 5 MB at the median and 124 for SIM 3429; the link to the file stays.

- **Drill logs drawn over a section are no rock** (`ink._logs`): boxes of one width, stacked upright, mostly in colors the legend lacks. A section's logs are all equally wide, which beds cut by upright faults are not. Of 380 born-digital sections it takes them on eight, on three maps about Seattle, and the boxes behind labels on two in the Mojave (OF 99-34); SIM 3181 A has 34 bodies for 266, and the beds run on under the logs. 13 sections read again, 1,635 bodies are 421, no grade changed, no body renamed.
- **"Compare with the printed map" is live** on the review page, also where the placement is approved.
- **The printed sheets are made**: 1,088 maps, 1,588 sheets, 11,671 pictures, 3.4 GB in 33 minutes, none failed. The legend is found on 1,008 maps. They are on the API, and the review page has its "Printed sheet" panel since that evening.
- Twelve sections' lines run off their sheet, by up to 12 inches. All were lengthened on purpose, their drawings going on past the map's edge, and fit the ground at 0.97 to 1.0.

### 2026-12-31 (night): the review page against its design

Blake: "i wanted to check that you've built all the features shown in Paper". Eight things in the four screens weren't there; "build these first", before the next release.

- **Built in the review page's repository** (bsg-cross-review 3d967ef): pieces of a fault joined into one, a fault drawn again, faults marked Right or To fix as a reviewer goes through them, the next stretch of a long drawing from the bar below, submitting and opening the next section in one press, keys for the tools, and a box around a new unit's entry on the printed sheet. The eighth, the printed map in the small map, is left out: "Compare with the printed map" shows it larger.
- **`bsgx release` takes what they make as it is**: 30 sections with made-up approvals of joined and redrawn faults come out of a build as the page shows them (`tools/approved_test.py`). The box on the legend stays with the review and isn't read here.
- **Talked over, not built: smaller releases.** Between 0.5.0 and 0.6.0 some 90% of the pictures were the same and all were sent again, and no data file was the same, as each holds the build's version and time. The next release changes 95 of 1,088 maps. A release would copy the maps nothing changed for from the one before, and the API would point to files an earlier one sent.

### 2026-12-31 (night): 0.6.1 is built, and waits for Blake's word

Blake: "can we make these releases leaner by patching instead of replacing or something along those lines?", and "ok that order is fine" to making it.

- **A release keeps the files of the one before where they say the same** (`unchanged.py`, SPEC.md §9.1), and says what it changed: `Since` in the manifest, `LastChanged` in the catalog. Every map is still built, so that no change is missed. Compared byte for byte with 0.6.0 without going by its own list:
  163 records and 97 GeoPackages differ, as it says, and no other file but the catalog and the manifest.
- **0.6.1 has the same 3,352 sections, each in its place**: 2,240 pass, 1,112 review. 152 were read again for strokes, label boxes and drill logs (19,166 bodies in the changed sections are 13,044), two have the parts Blake approved, and on ten only the numbers of units moved, since another section of their map changed (OPEN_ISSUES.md 19).
  The faults score as before (89% of those marked on scans; 57% of the authors' on born-digital sections, 72% where well placed); five sections have 32 more. Four of them were looked at, and 107702 C: faults that were missing are there now, on 34288 A two level pieces are none, as before. 20 of the 32 are on 30333 A, where most are other strokes (OPEN_ISSUES.md).
- **What is sent is small**: 361 files, 169 MB, to the API, where 0.6.0 took several GB; one file of 260 MB to GitHub. No picture changed, so the images' files stay with 0.6.0, and the readings pack too (34288 has 12 readings it lacks).
- **What goes beside a release is taken over** (`tools/beside_before.py`), and `tools/plate_pictures.py --missing` makes the rest: 97 maps in three minutes.
- **The API's checks on it, on this machine**: every section, record, column, legend, sheet and download asked for, 0 problems but the known spot on 7964 F. The review page opens 46 sections of it with no error. Approved parts stay locked, and a new review starts from the record that has them.
