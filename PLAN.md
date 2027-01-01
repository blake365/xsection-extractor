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

The log since release v0.6.1 was built. Earlier entries are in `docs/history/`, a
file to each release:
[PLAN_LOG_v0.1.0.md](docs/history/PLAN_LOG_v0.1.0.md) (2026-12-06 to
2026-12-11), [PLAN_LOG_v0.2.0.md](docs/history/PLAN_LOG_v0.2.0.md)
(2026-12-12 and 2026-12-13), [PLAN_LOG_v0.3.0.md](docs/history/PLAN_LOG_v0.3.0.md)
(2026-12-14 to 2026-12-17), [PLAN_LOG_v0.4.0.md](docs/history/PLAN_LOG_v0.4.0.md)
(2026-12-17 to 2026-12-25), [PLAN_LOG_v0.5.0.md](docs/history/PLAN_LOG_v0.5.0.md)
(2026-12-25 to 2026-12-29), [PLAN_LOG_v0.6.0.md](docs/history/PLAN_LOG_v0.6.0.md)
(2026-12-29 to 2026-12-31) and [PLAN_LOG_v0.6.1.md](docs/history/PLAN_LOG_v0.6.1.md)
(2026-12-31, afternoon and night). A reference elsewhere to "PLAN.md" with a
date up to 2026-12-31 is to an entry there. When a release goes public,
the entries up to it move to `docs/history/PLAN_LOG_<version>.md`.

### 2026-12-31 (night): 0.6.1 is public and the API serves it

Blake: "Go ahead. Those decisions are fine."

- **v0.6.1 is a pre-release on GitHub**, at 49e8a6d, built at 6e7988f: the data, 260 MB. Downloaded back, it is the same file. The images and the readings pack stay with v0.6.0, and so does its data (Blake): what is wrong in it is strokes too many, not sections in the wrong place.
- **The review page went up first**, since it works with either API, then the database's new column, the rows and 361 files (169 MB), and the API, about a minute after it. All 42,820 files the release points to are in the bucket, 42,459 of them sent for 0.6.0.
- **Checked on the public address**: positions at 100 points, 200 columns, 168 sections in full, 109 maps' downloads, no problem. The review page opens eight sections of it in Chrome; the parts approved of 10733 B and 109163 A show as approved. 0.6.0 stays loaded, and has to: 0.6.1 stands on its files.
- **Next**, as agreed: in Paper, a page to correct a map's units once for all its sections and a home page; then a short page on how to review.

### 2026-12-31 (late night): a unit is named once for its whole map

Blake: "Let's build the unit page now". Built on this machine; nothing of it is live or pushed.

- **Why**: 542 sections on 290 maps of 0.6.1 draw a unit with a symbol and no name, 723 units. Such a name is missing on every section of its map, and was to be given in each section's review.
- **On the review page** (`bsg-cross-review`, SPEC.md §11): a page for a map's units. A unit gets its name, or is said to be another unit whose symbol was misread, or no rock at all; submitted and approved unit by unit, and shown on every section at once. The home page has the list of maps with such units.
- **Into a release** (`mapunits.py`; SPEC.md §5.5, §6, §10.5): what is approved comes in `approved/<ngmdb_id>.json` under `units`, and is laid on every section before its geology is graded. New: the table `UnitReviews` and `Review.Units`, only where a map has any. A section whose geology is approved gets the names and nothing else (Blake).
- **What it would give**: with every one of the 723 named, 79 more sections would pass (2,240 to 2,319), and the geology of 21 that fail would pass.
- **Tried** with made-up corrections on 96 maps, beside made-up approvals: names, rock and lines as the review page shows them, but for one section where rock that was read under a struck unit shows again, as SPEC.md now says. Eight maps without corrections come out to the byte as in 0.6.1.
- **The API** (`bsg-cross-api`): `/v1/lines` says which units of a section have no name (`unnamed_units`, a new column). To go live it needs the column and its values for 0.6.1 (`scripts/unnamed.mjs`), then its deploy, then the review page's new table and deploy.

### 2026-12-31 (late night): the home page and the page of units are live

Blake: "Go for it".

- **The API first** (version 6205eed0): the column `unnamed`, its values for the 542 sections of 0.6.1, then the deploy. The live list of nameless units is the release's, section by section, and the 14 examples of its documentation match what it answers.
- **Then the review page** (version 67478be4, over 7a9be556): the table `unit_corrections`, then the deploy. In Chrome, signed out: the home page, five maps' units, and 10733 B with its three approved parts, no error. For some two minutes after it the old version still answered now and then. The two reviews and five locks there are as they were, and the export from the live database leaves `approved/` as it was.
- **Pushed**: all three repositories.
- **Next**, as agreed: a short page on how to review, then emails when something waits.

### 2026-12-31 (late night): a page that says how to review

Blake: "Start it". In `bsg-cross-review` (`#how-to-review`), on this machine; not live.

- What each of the three parts asks, with eight pictures off real sections, right and wrong: a line pushed along the printed one (WSP 1576-F A), heights 1,450 feet off (Folio 12 S1), a line on a parallel of latitude that the even ground accepts (24697 D), label boxes read as diabase (109163 A in 0.6.0), a fault left out (PP 385 B). Then what to do about each kind of mistake, what a label means, and what comes of it.
- **Found while making it**: in the approved geology of 10733 B, and so in 0.6.1, the main body of the Wasatch (Tw, 2.1 km²) is called Twl. The review joined it with the thin bed Twl inside it and kept the bed's name. It is for the approver to unlock and put right.


### 2026-12-31 (late night): plain text on the whole website

Blake: "Do a review of all the website text in general and be sure it is straightforward and direct." On this machine; not live.

- **Reworded**: every page, card, button, tooltip, message and email of the review page, and the docs, the API reference and the map page of `bsg-cross-api`. One thing now has one name everywhere ("needs review", "automatic check", "Restore original"). What anything does is as it was.
- **The notes our checks write** ("profile fits best +540 m along the line (limit ±156)") are put in plain words and in feet by the review page (`src/notes.ts`), not changed here: all notes of 0.6.1 that it shows have a form it knows. A new kind of note in `check.py` or `geology.py` needs a line there; `npm run check:api` tells.
- **Rule** for text from now on: in both repositories' CLAUDE.md.
- **Sections that passed are to be reviewed too** (Blake: "i'm sure some passing sections need edits"): the review page's home page counts all 3,352 as left to review, and by state, with the 1,112 that the checks flagged to begin with. They could be opened and changed before; the page said that only the flagged ones needed it.

### 2026-12-31 (late night): plain text and "How to review" are live

Blake: "make it live". The API (version e367db16, over 6205eed0), then the review page (version 0b0a28a9, over 67478be4); no migration. In Chrome, signed out: the home page, "How to review", a section that passed, one flagged, 10733 B with its approved parts, a map's units, the docs and the map, all with the new text. The two reviews and five locks are as they were. All three repositories are pushed.

### 2026-12-31 (late night): units that reviewers added, and a banner that wouldn't go

Blake, reviewing 109163: "if i add a unit that was previously unlabelled, i can't edit the details of it in the units view", and "I'm also stuck with this banner". In `bsg-cross-review`; live the same night (version 9ef9c012, over 0b0a28a9; "make this live"), no migration.

- **Units added in a section's review** are on the page of the map's units, in a list of their own. In one's own drafts their name, symbol, age and box are changed in every draft that added them. In an approved geology they are corrected by name as the map's others are (SPEC.md §10.5); `mapunits.py` takes that as it is.
- **The banner** said that parts were approved after the draft was begun. They had been approved on 0.6.0 and are in 0.6.1: only what a review begun now would start on counts as news.
- **Found on the way**: a unit taken from the legend lost its printed symbol where its id is another (`CZb` for `ꞒZb`). It keeps it now. No approved review has such a unit.

### 2026-12-31 (late night): a line can be moved on the whole printed sheet

Blake, on the Fresno map (53766 A of plate 16): "I am seeing the line placement is very off, but when adjusting the ends, i only have the strip around the line so i can't accurately place the ends". In `bsg-cross-review`, on this machine; not live.

- **"Whole sheet"** in "Move line or heights" shows all of the printed sheet on the ground, north up, in a taller window, and a menu has the map's other sheets. **"Redraw line"** draws a line by clicking along the printed one. The zoom buttons now work with north up, and the map stays where it is when a line is moved there.
- **No change to the API**: the page lays a sheet by one released line on it and the strip along that line. All 1,242 sheets of 0.6.1 with a line can be laid, to 2.6 mm on the paper at worst along the line they are laid by. A sheet with no released line on it isn't offered.
- **Found on the way**: that map's sheets are all placed at the wrong scale, miles off, with 11 released sections (`OPEN_ISSUES.md`, 20). A line put on the printed one there is still off on the ground, by the sheet.

### 2026-12-31 (late night): the whole sheet is live, and sections of water chemistry are out

Blake: "make the tools live. these water maps in particular might should be held out as they are mostly water chemistry instead of rock type."

- **Live**: the review page with "Whole sheet", the menu of sheets and "Redraw line" (version a822f02e, over 9ef9c012; no migration, the API as it was). Looked at in Chrome, signed out.
- **Out of the next release, 16 sections of 0.6.1**: 11 divided by types of water (`water_chemistry` in `sources/set_aside_sections.json`: 53766 plates 15 and 16, 52793 plate 7, 24848 plate 11) and the five others of 53766, which lie miles off (`known_wrong.json`). `release` now leaves out what is set aside without the map being
  checked again, and the manifest lists it (`SkippedSetAsideSections`, SPEC.md). A trial build of the three maps left out those and nothing else.
- **Most "ground-water" maps are ordinary geology**: of 353 released sections on 105 maps with water or chemistry in their titles, those 11 are the only ones about chemistry. Nine more are about water in another way: `OPEN_ISSUES.md`, 21, for Blake to decide.

### 2026-12-31 (late night): what is hidden under other shapes is no rock

Blake: "Geologic map of the Leadville North 7.5' quadrangle ... has 850 units and might be worth a look on its own becuase it gets kinda crazy with the polygons on the A' side", and then "yes build and reread".

- **Two faults in how born-digital plates were read**: shapes the drawing covers were kept as rock, the smaller of two that overlap always winning, and one body filled in many pieces came out as many bodies. Mended in `ink.py` (`visible`, `joined`); a release no longer stops on a union that leaves a bare line.
- **355 sections read again in 10 minutes**, from kept answers, none of them moved, no grade changed. Built as a release beside 0.6.1: 24,083 bodies are 22,244, 32,543 contacts are 27,369, 4,849 faults are 4,849; 107166 A has 321 bodies. Another unit's color is printed on more than 1% of the rock of 14 sections (39 before) and on more than 5% of 2 (8).
- **New**: `tools/printed_colors.py`, which holds a release's bodies against the colors printed. The approved parts of 109163 A and 10733 B still hold. On the way: a few pictures lie some pixels off their bodies (`OPEN_ISSUES.md`, 23).
- Live with the next release. The records from before are in `~/bsg-cross/notes/joined-pieces/before/`.

### 2027-01-01 (past midnight): edges of colored scans read again, and 0.6.2 built

Blake, on Nephi (10011): "why are some of these polygons so jagged? this is a pass but its polygons are not great", then "build it and do the reread", and "finish what you can autonomously. upload the data patch and update the live site when you finish".

- **Edges go all the way to the change of tint on colored scans** (`bodies._settled`; `VECTORIZING.md`, "As built"). Before, each pixel was asked by itself and stopped partway where two tints are alike. A drawing whose edges come out more ragged keeps those it had. Patterned drawings and folio strips are left as they were.
- **1,470 colored sections were read again from kept answers**, in 41 minutes, and 278 of the 497 maps a second time in 28: the first version gave strips of blank sheet under a drawing to the palest body near by. None was moved and no grade fell. Rock in another unit's tint near by: 1.92% to 1.33% on average; sections with more than 5%: 173 to 123.
  75 were not read: their question to the vision model is no longer the one they were traced with. Eight were put back as they were: four of `OPEN_ISSUES.md` 14's, and 5111 D, 4272 B, 4501 F and 4544 A, which came out worse. Ten others picked at random: nine as good or better, one (24697 C) a little worse.
- **What Blake approved since 0.6.1**: 85 parts of 33 sections in all, and 77 units of 22 maps. All are in the build and none was set aside.
- **0.6.2 built** beside 0.6.1: 3,336 sections on 1,086 maps, 2,257 pass (2,240), 16 sections out (`OPEN_ISSUES.md`, 20 and 21), 1,911 records changed. 24 sections went from review to pass, 21 of them by what Blake approved or corrected; none went the other way.
- **For Blake to decide**: whether rock in another unit's tint should count in the grade (85 passes have more than 5% of it), and whether to ask the vision model again for the 75 (`OPEN_ISSUES.md`, 24).
- Records and database from before: `~/bsg-cross/notes/smooth-edges/before/`.
