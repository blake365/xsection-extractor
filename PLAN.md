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

The log since release v0.6.2 was built. Earlier entries are in `docs/history/`, a
file to each release:
[PLAN_LOG_v0.1.0.md](docs/history/PLAN_LOG_v0.1.0.md) (2026-12-06 to
2026-12-11), [PLAN_LOG_v0.2.0.md](docs/history/PLAN_LOG_v0.2.0.md)
(2026-12-12 and 2026-12-13), [PLAN_LOG_v0.3.0.md](docs/history/PLAN_LOG_v0.3.0.md)
(2026-12-14 to 2026-12-17), [PLAN_LOG_v0.4.0.md](docs/history/PLAN_LOG_v0.4.0.md)
(2026-12-17 to 2026-12-25), [PLAN_LOG_v0.5.0.md](docs/history/PLAN_LOG_v0.5.0.md)
(2026-12-25 to 2026-12-29), [PLAN_LOG_v0.6.0.md](docs/history/PLAN_LOG_v0.6.0.md)
(2026-12-29 to 2026-12-31), [PLAN_LOG_v0.6.1.md](docs/history/PLAN_LOG_v0.6.1.md)
(2026-12-31, afternoon and night) and [PLAN_LOG_v0.6.2.md](docs/history/PLAN_LOG_v0.6.2.md)
(2026-12-31, night, to 2027-01-01, past midnight). A reference elsewhere to "PLAN.md" with a
date up to then is to an entry there. When a release goes public,
the entries up to it move to `docs/history/PLAN_LOG_<version>.md`.

### 2027-01-01 (past midnight): 0.6.2 is public and the live site runs on it

Blake, before going to bed: "finish what you can autonomously. upload the data patch and update the live site when you finish".

- **v0.6.2 is a pre-release on GitHub**, at c6c20b7, built at 772b8c9: the data, 269 MB, with the 12 image files that changed. Downloaded back, it is the same file. The other images and the readings pack stay with v0.6.0.
- **The API serves it** (version 0043e5ce, over e367db16): 3,289 files sent, 734 MB, and all 42,587 it points to are in the bucket. 0.6.0 and 0.6.1 stay loaded, and have to. The review page (a822f02e) needed no change.
- **Checked on the public address**: positions at 100 points, 200 columns, 84 sections in full, 109 maps' downloads, no problem. In Chrome, signed out: the home page, 10011 B, 107166 A, the approved 109163 A and 16507 B, and the units of 109163, no error of the page's.
- **Nine of the ten sections whose line a person moved have no printed map and no ground along their line** on the site: the tools beside a release go by the records' lines (`OPEN_ISSUES.md`, "Waiting for a decision").
- **For Blake**: `OPEN_ISSUES.md` 24 (a check on edges, the 75 colored scans not read), 21 (nine sections about water), 20 (other maps at a wrong scale).

### 2027-01-01: Blake's answers, and the colored scans that were left

Blake on the four questions of the night: ask the vision model again, yes; edges in the grade, no; the other water sections out, yes; push, yes. All three repositories were pushed up to f4aad9a.

- **Eight more sections about water are set aside** (`sources/set_aside_sections.json`): 52793 plate 5 (A, C, D, E) and 4546 A of plates 5 and 6 as `ground_water`, a new reason, and 24824 B and F as `water_chemistry`. 24803 X stays. They are in 0.6.2 and on the site until the next release.
- **The 75 colored scans not read in the night were 73**: two were files of an old check that no record points to. 57 have their edges now. The run asked about 160 pictures, in 11 minutes.
  - 21 readings needed no question: their answers were kept, under the legend as it is when a section is named by itself. The night's run named whole maps, and the legend, which grows from section to section, was another. `tools/reread_sections.py` now looks under both legends before it asks, and asks with that of the section's record.
  - Four maps whose records were a little off their kept placement were checked in the ordinary way (19700, 4388, 69996, 9248): six passes, as before, most nearer the ground.
  - Looked at, before and after: every one with more than 10% of its rock renamed, every one whose grade fell, and 18 others. Put back as worse: 4217 F, 4458 A (b500) and 4524 A (a3e5). 20846 B was tried in a copy and left out. 20117 B now reads down to its base.
  - Rock in another unit's tint, all colored scans: 1.33% to 1.29%; over 5%: 123 to 119 sections. Faults as they were (35.8 m of them on paper, before and after).
- **A symbol's two spellings are one unit** (`geology.undivided`). 51842 B fell from pass to review because its legend has Trpu and its drawing's labels were read TRpu, which counted as another unit's labels. 49 sections have such a pair, and in none are the two different units of the legend. `tools/rejudge.py` on all records: four go from review to pass, none the other way: 16764 C and 20117 C, and 20117 B and 51842 B, which are passes in 0.6.2 and had dropped for this alone when read again.
- 2,272 pass and 1,182 are for review, of 4,213 on record.
- **Next**: a release 0.6.3 with these, when there are more approved parts to go with them, or sooner if Blake says.


### 2027-01-01, morning: names from reports with no legend, ages from both sides of a legend, and rejecting

Blake's notes from a review session: the age in parentheses after a name and on the left of the boxes; a map whose plate has no legend (Catasauqua, 114854); rejecting a section or a map outright; names shared between maps; a line in the way while another is drawn. The last
three are mostly the review page's (bsg-cross-review, its `SPEC.md` §11 and §12).

- **Maps with no legend.** Catasauqua's report describes every unit, under "DESCRIPTION OF MAP UNITS 1": the footnote's number hid the heading. Five more maps were the same (20923, 19299, 39559, 19119, 12528); of the 899 texts no other changes. Symbols still without a name are then
  looked for at the start of a line anywhere in the text (`maptext.units_named`), which finds some on about 16 more maps. Of 313 names taken from texts on 12 maps, 307 are in the text word for word and the other six nearly so.
- **Ages.** `legendages.py` looks up the age of a unit that has a name and none, on a picture of the whole list with what stands on both sides of it, and in the words after the name. `check` does it at the end of a map. Names of epochs and stages ("Cisuralian", "Leonardian") count as ages now.
  In 0.6.2, 6,722 of 18,390 units drawn lack one. The records there are wait for `tools/fill_ages.py --all`, about an hour and a half, at Blake's word.
- **Twenty maps checked in a copy and merged** (18 minutes): 11 sections more pass and none dropped. Catasauqua A, B and C, 12528 A and B, 16749 A, B and C, 39564 B, C and E. 16749 C had failed for heights misread by 17,650 ft, in a record from before 0.5.0. What was replaced is in `~/bsg-cross/notes/legend-ages/`.
- **Rejected sections** (SPEC.md §10.5): `approved/<id>.json` can have `rejected`, and `release` leaves those out, lists them in the manifest (`RejectedSections`), and lets the rejection go before whatever is approved there. Tried with made-up ones on four maps; `tools/approved_test.py` on 80 sections as before.
- 2,283 pass and 1,172 are for review, of 4,213 on record.
- **Next**: the ages of the other maps, and release 0.6.3.

### 2027-01-01, later that morning: what folios' section symbols are, the ages of every map, and the lines people moved

- **Folios print symbols of their own for the sections** (Blake, with a picture of the Sundance folio's legend: "what is the deal with these symbols?"). Beds too thin to draw are one there: Kdlk is the Dakota, the Fuson and the Lakota, by a note beside the first two. The program read the other sheet's legend, with the map's symbols alone.
  `sectionsymbols.py` reads the one beside the sections, its notes, and its braces ("Grouped on the sections as Clen"). 167 sheets of 144 folios were read, and looked at: 34 symbols without a name have all their units' names, 16 names of one unit of several are whole (Cp, the Pahasapa with the Englewood), and 20 bodies went from the map's symbol to the sections'.
  130 records changed, no outline or line in any; four sections more pass (239 S6, 2361 S1, 2424 S14, 2492 S2). One symbol can be another on the next folio: Cmo is the Minnekahta and the Opeche on most, and the Opeche and the Minnelusa on 2492.
- **Ages for every map** (at Blake's word; 76 minutes, 817 maps): 11,682 found of 15,125 that were lacking, in legends whole. Drawn units with a name and no age: 1,841 of 17,788, from some 6,700.
- **Lines that people moved have their pictures**: `tools/beside_release.py` reads the ground along the new line, and `tools/printed_maps.py` shows the plate where it lies now. Nine sections had neither on the review page. Seen: each line on the printed one, from letter to letter.
- **No other map is laid at a wrong size** (`OPEN_ISSUES.md`, 20).
- The review page is live with rejecting, names from maps nearby, and a list of corrections that a release took in (bsg-cross-review 483b151).
- 2,287 pass and 1,168 are for review, of 4,213 on record. **Next**: release 0.6.3, at Blake's word of that day; then `OPEN_ISSUES.md` 27, 25 and 28.
