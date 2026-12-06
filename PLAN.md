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
| 2 | Find the plate and the sections on it | done for born-digital plates (`inspect`) |
| 3 | Read each section's frame: end labels, elevation axis, extent, VE | done for vector plates |
| 4 | Put the trace on the ground: map-face corners → lon/lat, datum shift | done for 7.5′ quads |
| 5 | Self-check: section top surface vs 3DEP along the trace | done (`check`) |
| 6 | Vectorize units: polygon → map unit symbol → legend text → Macrostrat/Geolex | geometry done; unit attribution next |
| 7 | Review queue in backseat-admin; publish | not started |
| — | Raster path for scanned sheets (layout model or vision model + OCR) | not started |

### Design decisions

- **Vector first.** Born-digital plates carry a text layer and vector polygons,
  so extraction is reading PDF geometry, not computer vision. Exact, cheap, and
  most post-2000 state-survey quads are like this. Scans get a separate path.
- **The ground checks the work.** The top edge of a section is the land
  surface. If it matches 3DEP along the georeferenced trace, the trace
  placement and both scales are confirmed without a person. This is what lets
  the pipeline scale; review time goes only to sections that fail.
- **Corners from what the map must be.** NGMDB gives bounds; the scale gives
  the face's size in inches; the neatline is found as edges that far apart.
- **Honest access.** Open APIs with an honest User-Agent; no automation past
  NGMDB's Turnstile. Ask NGMDB for bulk access once there's a pilot to show,
  offering the vectorized sections back.
- **Licence per sheet** (`sources/sheets.json`), like bsg-corpus and the app's
  creditLines contract.

### QA thresholds (provisional)

At the best along-line offset within ±800 m: pass if offset ≤ 60 m (2.5 mm at
1:24k), r ≥ 0.97 and RMSE ≤ max(80 ft, 5% of relief); review if r ≥ 0.85;
otherwise fail. Tune these on the Glenwood pilot by looking at the plots.

### Pilot

Glenwood Canyon (`areas/glenwood.json`): 7 distinct maps with cross sections
after collapsing editions, mostly Colorado Geological Survey color quads with
open PDFs. Asheville next as the hard case (metamorphic, 25 maps). Measures:
share of sections passing QA unattended; polygon accuracy against a few
hand-traced sections; review minutes per section.

### Open questions

- CGS licence terms for derived data (sources marked `unverified`).
- How sections are attributed to units: label text inside polygons vs legend
  swatch colours. CGS's `aaaGeology` font encodes Pennsylvanian `IP` as `&`
  and Cambrian `Ꞓ` as `_` in the text layer (LESSONS.md).
- Bent sections (multi-vertex traces), multiple sections per plate, sections
  with vertical exaggeration, sections that extend past the map edge.

## Status log

### 2026-12-06: repo created; steps 1–5 working on CGS MS-35

- `bsgx inventory --area glenwood`: 48 maps, 24 detailed, 12 with cross
  sections; 7 after collapsing editions.
- MS-35 (Shoshone quad, 2008) plate is page 30, 35.5 × 36 in, vector with a
  14.6k-character text layer. Section A–A′: 45 filled polygons, 18 colours,
  elevation axis 4,000–10,000 ft, no vertical exaggeration (27.8 ft/pt each way).
  Trace found as a stroked line; section and trace lengths agree to 0.1%.
- Map face corners by neatline edge fit: face size within 0.02% of expected.
  NGMDB's north bound for MS-35 was 39.6167; snapped to 39.625.
- NAD27 → NAD83 by NADCON (PROJ op "NAD27 to NAD83 (7)"), about 52 m west.
- QA vs 3DEP over 12.64 km and 3,660 ft of relief: raw r = 0.932, RMSE 299 ft;
  at +30 m along-line offset r = 0.994, RMSE 89 ft → `qa_pass`. The plot shows
  the extracted section under the 3DEP surface lining up through the Colorado
  River canyon and across the Grizzly Creek fault.

Next: add the other six Glenwood sheets to `sources/sheets.json` and run them;
then step 6 (unit attribution) on MS-35.
