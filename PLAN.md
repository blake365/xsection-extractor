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

### Open questions

- CGS license terms for derived data (sources marked `unverified`).
- How sections are attributed to units: label text inside polygons vs legend
  swatch colors. CGS's `aaaGeology` font encodes Pennsylvanian `IP` as `&`
  and Cambrian `Ꞓ` as `_` in the text layer (LESSONS.md).
- Bent sections (multi-vertex traces), multiple sections per plate, sections
  with vertical exaggeration, sections that extend past the map edge.

### Follow-ups

- **Which vision model, and what checks its answers** (raised 2026-12-07).
  Every vision read is Claude Sonnet 5.5 through `claude -p`
  (`BSGX_VISION_MODEL` unset). Opus hasn't been tried; the only comparison
  on record is Haiku against Sonnet on one folio strip. The 3DEP check
  catches a wrong read where it moves a section (end letters, corner
  labels), but nothing checks what a section holds: unit names, legend
  names and ages, faults found or missed. To do:
  1. A hand-checked answer set of 20-30 images where the plate settles the
     answer (M-171's legend, where the IPp box was missed; section labels on
     I-2088 and M-171; the NCGS symbols; the fault candidates checked by eye
     on OF-97-04), and score Sonnet and Opus on it. Replies are cached per
     model, so nothing already read is disturbed. Expect a gain where the
     task is judgment (fault or contact, which unit a label on a leader
     points at) and little where the model sees a shrunken image (small
     symbols, ligatures).
  2. Try reading twice with Sonnet and sending only disagreements to Opus:
     a stronger model on the uncertain cases, at a fraction of the usage.
     Untried.
  3. The same answer set then stands as the missing check on unit naming
     and faults (DATA_QUALITY.md issues 4 and 6, FAULT_DETECTION.md
     weakness 8).

  Since then (log, 2026-12-09, "Sonnet against Opus, and against
  itself", in `docs/history/PLAN_LOG_v0.1.0.md`): twenty maps were run
  on both. Opus is not better but different, and asking Opus where Sonnet
  does not pass, keeping the line the ground fits better, gave three more
  passes and two more reviews of 39 sections. Not built, and the answer
  set in step 1 is not made.
- Closed: usage limits and failed vision calls (2026-12-07, d5db2d2;
  moved to `docs/history/PLAN_LOG_v0.1.0.md`, "Follow-ups closed").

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
