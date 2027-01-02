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

The log since release v0.6.3 was built. Earlier entries are in `docs/history/`, a
file to each release:
[PLAN_LOG_v0.1.0.md](docs/history/PLAN_LOG_v0.1.0.md) (2026-12-06 to
2026-12-11), [PLAN_LOG_v0.2.0.md](docs/history/PLAN_LOG_v0.2.0.md)
(2026-12-12 and 2026-12-13), [PLAN_LOG_v0.3.0.md](docs/history/PLAN_LOG_v0.3.0.md)
(2026-12-14 to 2026-12-17), [PLAN_LOG_v0.4.0.md](docs/history/PLAN_LOG_v0.4.0.md)
(2026-12-17 to 2026-12-25), [PLAN_LOG_v0.5.0.md](docs/history/PLAN_LOG_v0.5.0.md)
(2026-12-25 to 2026-12-29), [PLAN_LOG_v0.6.0.md](docs/history/PLAN_LOG_v0.6.0.md)
(2026-12-29 to 2026-12-31), [PLAN_LOG_v0.6.1.md](docs/history/PLAN_LOG_v0.6.1.md)
(2026-12-31, afternoon and night), [PLAN_LOG_v0.6.2.md](docs/history/PLAN_LOG_v0.6.2.md)
(2026-12-31, night, to 2027-01-01, past midnight) and [PLAN_LOG_v0.6.3.md](docs/history/PLAN_LOG_v0.6.3.md)
(2027-01-01, to the morning). A reference elsewhere to "PLAN.md" with a
date up to then is to an entry there. When a release goes public,
the entries up to it move to `docs/history/PLAN_LOG_<version>.md`.

### 2027-01-01, 10:30: 0.6.3 is public and the live site runs on it

Blake: "go through 1-3", of which the third was this release and pushing everything.

- **v0.6.3 is a pre-release on GitHub**, at c3b389b, built at def250c: the data, 272 MB, with the 18 image files that changed since v0.6.0. Downloaded back, it is the same file. The other images and the readings pack stay with v0.6.0.
- **The API serves it** (version c5545834, over 0043e5ce): all 42,515 files it points to are in the bucket. 0.6.0, 0.6.1 and 0.6.2 stay loaded, and have to. The review page (becfd18e) needed no change.
- **Checked on the public address**: positions at 100 points, 200 columns, 84 sections in full, 109 maps' downloads, no problem. In Chrome, signed out: the home page, 114854 C, 52793 A of plate 2, 16507 D with the line a person moved, and the units of 2329 (Kdlk) and 2424, no error of the page's.
- No review was waiting and none had come since the export, so nothing that was sent in was left behind.
- **Next**: `OPEN_ISSUES.md` 27 (drafts lost at a release that changes only names or ages) before the next release; then 25 (epochs for units with a period only) and 28 (names with stray text).

### 2027-01-01, noon: a draft outlives a release that only changes what the rock is called

Blake: "go ahead with the draft system fixes" (`OPEN_ISSUES.md` 27).

- **`LastDrawn` in the catalog** (SPEC.md §9.1): the release that last changed what a section draws or where it lies, beside `LastChanged`. `unchanged.py` compares the line, the surface, the outlines, the contacts and faults and the picture with the release before. `tools/last_drawn.py` worked it out for
  0.6.3, whose catalog lacks it: 2,013 of 3,329 sections were last drawn in an earlier release than they were last changed in, and 0.6.3 drew 95 anew. Two small builds say the same, one against 0.6.2 and one against 0.6.3.
- **The API** gives it as `last_drawn` (a column more, `migrations/0004`; `scripts/fill-drawn.mjs` for rows loaded before it). **The review page** brings a draft over when its section is opened, with its labels and marks, says which units are called something else, and shows an approver a waiting review as it was made.
- **Tried on all 2,005 sections that 0.6.3 only renamed**: a made-up draft on each one's 0.6.2 record, brought over to 0.6.3's. None lost a change, the shapes after the edits are the same, and all can be submitted.
- **Live the same day** (Blake: "push it live"): API version 7e80fc18, over c5545834, and review page fd18c289, over becfd18e. On the site, drafts of 0.6.0 and 0.6.2 on two sections only renamed since came over, and one on a section drawn anew was told of. The four checks of the public API found no problem.
- **Next**: `OPEN_ISSUES.md` 25 (epochs for units with a period only; a long run, to be asked about) and 28 (names with stray text).

### 2027-01-01, afternoon: unit names cut off, run together or taken from a description, put right

Blake: "lets work on more precise ages and stray text in names" (`OPEN_ISSUES.md` 25 and 28).

- **The names were worse than thought.** 27 on 22 maps were on the list. Looked for by rule, 940 names on 229 maps were wrong: 372 cut off at the edge of a picture ("…tic granite", "[name cut off in image]"), 240 a piece of a description from a plate's own text, where the line that holds the name had gone astray
  ("to glassy dark gray to black flows"), and the rest joined to a heading ("Mowry Shale Member of ANGULAR UNCONFORMITY"), a note or the line above. Sections draw 515 of them.
- **`legendnames.py`** cuts headings, notes and descriptions off by rule, and asks the vision model for the names that are missing or in pieces: on a picture of the whole list, then close up where the scrap or the symbol stands, then under and over the list, then in the map's report. An answer has to hold what was read, or be printed
  on the plate. `check` does it at the end of a map, and `tools/fix_names.py` did it for the records.
- **866 names are put right**, and 13 that said nothing are no names now. 34069 had 65 descriptions for names, and 13825 its symbols, as its correlation chart had been taken for the legend: 28 of its 31 are from the report. In 48 pictures of names beside their legends none was wrong. On 67595 four of five names that Blake
  had typed on the review page came out the same by themselves. 214 of the cut-off names are in the public 0.6.3.
- Nothing else in the records changed (675 compared). 67595 E is a review now, for a unit that has no name; what Blake named there gives it back in a release. 2,286 pass and 1,169 are for review, of 4,213.
- **Epochs**: `legendages.py` looks up units with a period only as well. Tried on 30 maps: one in five gets a closer age, and of 126 units with a known epoch none came back wrong.
- **Next**: that run, an hour or so, at Blake's word. Then a release, 0.6.4, when Blake wants one.

### 2027-01-01, later that afternoon: epochs for units with a period only

Blake: "Start the ages run."

- **890 maps, 59 minutes.** 1,012 drawn units on 237 maps have a closer age and 198 have their first. Of 37 drawn beside their legends, one was wrong: "Cambrian" for what the map prints as "Cambrian and possibly also Ordovician and Silurian". An answer has to have every period that was read now, which took back 53 on 39 maps.
- **Folios' section symbols** have the ages of their units again ("Dakota to Lakota" is Upper and Lower Cretaceous). Doing that a second time had doubled six names, where a symbol stands for its own unit and others; `sectionsymbols.py` takes the unit by itself now.
- Nothing but ages changed in 1,322 records, and no grade. 2,286 pass and 1,169 are for review.
- **The review page** (its own repository, 82b4a38, not live yet): points of a contact, a fault or the section line can be picked and deleted, one or a run, and a pinch zooms the panel it is on and never the page.
- **Blake's placement reviews** were held against what the check had measured: `OPEN_ISSUES.md` 30.
- **Next**: 30 of those placements looked at on their maps.

### 2027-01-01, evening: placements looked at on their maps, and drawings that were cut at their ends

- **30 placements at review that the line's share on ink would pass** were looked at on their maps: all lie on their own printed line. Two stop 4 to 5% short of a letter, so a rule needs the length too. Blake is not sure of it yet (`OPEN_ISSUES.md` 30).
- Two others were laid on a part of their line because the drawing had been read short. Blake: "go ahead with the short drawings review", and then "go ahead" with the mending.
- **The cause**: a scanned drawing's end was the tallest run of ink within 0.4 in of it. Where no line is ruled there, that is where colored rock stands highest. `raster._past_end` holds what is past such an end against what is before it: a height scale, rock that goes on, or ground that goes on as a line.
- **Tried** on the ink of 290 drawings, and in full on 13 maps in a copy of the records: the numbers are in `OPEN_ISSUES.md` 31. 51 sections: four more pass, two go from pass to review.
- **The review page** is live with points that can be picked and deleted and with pinching that zooms the panel (its version 503e5e95); both repositories are pushed.
- **Next**, at Blake's word: the sections whose ends move found over all records, and their maps checked; then a release.

### 2027-01-01, night: the drawings cut at their ends read whole

Blake: "Let's start it", and the large maps the same night.

- **Found**: the ink of all 2,491 scanned sections was held against the new rule: 249 end farther out, on 155 maps.
- **Checked in full**: 160 maps in 2.5 hours, 32 minutes (PP 152 by itself, past the usual 45) and 64 minutes. Nearly every strip added was looked at on its sheet; some 17 were a height scale or paper, and the rule knows more of those now.
- **219 sections are whole.** 16 went from review to pass, one each from no line to pass and from fail to review, and four from pass to review, which the whole drawing shows to lie off along their lines (21212 G, 21060 C, 1256 J) or are held for faint ink (10672 B).
- **A full check reads the other sections of a map again too**, and some came back worse by chance: where the drawing was as before, its old record was put back (some 660 stand as they were), so that nothing changes that had no reason to. 290's second A is H.
- 2,289 pass and 1,153 are for review, of 4,199. Six drawings of water types on 53766, and eleven on 52793 and 24848, are gone, set aside on 2026-12-31 and 2027-01-01.
- **Next**: release 0.6.4, when Blake wants: this, the names and the ages, and the reviews made since the last export.
