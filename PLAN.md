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
| 4 | Put the trace on the ground: map-face corners → lon/lat, datum shift | done; traces on busy 1:100k scans still fail |
| 5 | Self-check: section top surface vs 3DEP along the trace | done (`check`, `status`) |
| 5a | Second checks from the page: the map's colours along the line against the section's top; unit names against the legend's colours and the map | recorded in every record as `map_match` and `name_check` (`mapmatch.py`, `namecheck.py`); measurements, no verdict uses them |
| 6 | Vectorize units: polygon → map unit symbol → legend text → Macrostrat/Geolex | vector sections done; scans and line drawings by segmentation (`regions.py`); folio strips by segmentation + vision-read labels and legends |
| 7 | Review by a person; publish | `bsgx review`: a local page over every section, with accept or reject, a line drawn on a map and height corrections, kept in `reviews/decisions.json` and applied by `check` (its own tool, not part of backseat-admin). The polygons are shown over the drawing, with a verdict of their own; editing them is planned in steps (log, 2026-12-10) |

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
- **Licence per sheet** (`sources/sheets.json`), like bsg-corpus and the app's
  creditLines contract.

### QA thresholds (provisional)

In `check.py`, in millimetres on the map so they scale with it. At the best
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

- CGS licence terms for derived data (sources marked `unverified`).
- How sections are attributed to units: label text inside polygons vs legend
  swatch colours. CGS's `aaaGeology` font encodes Pennsylvanian `IP` as `&`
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
- **Usage limits and failed vision calls.** The CLI runs on a subscription:
  about 1,600 reads in a day, each a full `claude -p` session. A failed or
  timed-out call is no longer cached, but it still degrades that run
  without a word: a section can come out untraced or unnamed because a call
  failed. To do: count failed vision calls and print the count in `check`
  and `tools/recheck.py`. Until then, rerun the maps; if the rerun asks the
  model nothing new and changes nothing, no call had failed. A backend that
  calls the API directly would avoid the per-session overhead, with an API
  key.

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

### 2026-12-06 (later): all seven Glenwood maps; the pixel path for scans

Plates in the pilot came in four kinds: vector with coloured fills (MS-35,
MS-36, MS-38), vector line-only (OF-98-03), a scan with a vector or OCR text
layer (OF-97-04; OF-14-14's section plate), and a pure scan with no text
(USGS C-97-A, 1:100k). Built the pixel path so every kind goes through the
same stages; vector geometry is used where it exists.

`bsgx status --area glenwood` (10 sections on 7 maps):

| Map | Section | Plate | Result |
|-----|---------|-------|--------|
| MS-35 (2008) | A | vector | pass, r 0.994, RMSE 89 ft @ +30 m |
| MS-36 (2008) | A | vector, bent trace | pass, r 0.997, RMSE 69 ft @ +20 m |
| MS-38 (2009) | A | vector | pass, r 0.999, RMSE 35 ft @ +10 m |
| MS-38 (2009) | B | vector | pass, r 0.996, RMSE 87 ft @ +30 m |
| OF-98-03 (1998) | A | vector line-only | pass, r 1.000, RMSE 30 ft @ +40 m |
| OF-97-04 (1997) | A | scan + OCR text layer | pass, r 0.986, RMSE 74 ft @ −20 m |
| OF-14-14 (2014) | A | raster section on plate 2, map on plate 1 | review, r 0.996, RMSE 102 ft @ −70 m |
| C-97-A (1984) | A, B, C | pure scan, 1:100k | sections extracted; `needs_trace` |

- OF-14-14 is in review only because its best offset (−70 m) is past the 60 m
  limit; plate 2 appears to be printed at ~94% of map scale.
- C-97-A: all three sections, their axes (m left, ft right) and surfaces are
  read from the scan, but the section lines on the map are hairlines through
  drill holes, some bent, with small bold end letters over colour that
  whole-page OCR misses.

Next options for traces on busy scans: template-match the end-label glyph cut
from the section itself (same font and scale) across the map face, then follow
the dark line, including bends at drill holes; or a vision model for rough
endpoints with pixel refinement; or a person clicks two points in review. Then
step 6 (unit attribution), then a second area (Asheville) to measure how often
each path is needed.

### 2026-12-06 (evening): second area, Asheville — the hard case

`areas/asheville.json`: 57 maps, 38 detailed, 25 with cross sections (23 after
collapsing editions). What is openly downloadable:

- NC DEQ: GMS-14 (2008, Asheville quad), GMS-13 (2008, west half of the
  Asheville 1:100k), and the 1972–1981 "Geologic map and mineral resources
  summary" GQ quads (Skyland, Black Mountain, Oteen, Bat Cave, Fruitland).
- pubs.usgs.gov: the Asheville, Mount Mitchell and Pisgah folios (1904–07; map
  and structure-section sheets as separate PDFs) and PP 274-F.
- Not free: NCGS's 2005–2018 bedrock open-file reports (Black Mountain, Craggy
  Pinnacle, Leicester, Montreat, Mount Mitchell, Oteen) are sold through
  nc-maps.com. The State Library (digital.ncdcr.gov) hosts copies as
  ~200 dpi rasters wrapped in a 100 × 75 in page; its rights note leaves
  reuse to the user. GSA's MCH097 is paid; Knoxville I-654 is NGMDB-only.

Result on the 11 free maps (`bsgx status --area asheville`):

| Map | Plate | Result |
|-----|-------|--------|
| GMS-14 B (2008) | vector | pass, r 0.995, RMSE 49 ft |
| GMS-14 A (2008) | vector | review: 222 ft of relief, RMSE 52 ft; correlation is weak evidence that flat |
| GMS-13 (2008, 1:100k) | vector, garbled text layer | 1 of its strip of sections found; no trace on the 1:100k face |
| 5 GQ quads (1972–81) | scans wrapped at ~0.5 scale | scale recovered on 4 of 5; OCR still misses the end letters and most ticks; 1 section found, none placed |
| 3 folios (1904–07) | scans | structure sections are strips laid along their lines on the map, with no elevation axes: a different format |
| PP 274-F (1955) | scans | nothing found (not investigated) |

Added for these: page-scale estimation and re-laying shrunken scans at real
size, re-OCR at paper resolution, both readings kept when a text layer is
garbled, foot/metre marks on tick labels, native-resolution and paper-relative
dark-line detection, "the map face must contain the trace", QA reasons.

What the two areas say together: born-digital quads (2000s+) and decent 1990s
scans work; what fails is reading small labels on old or shrunken scans
(section letters, ticks, line ends), plus the folio format. Folios are worth
their own reader (≈200 public-domain sheets nationwide, georeferenced by
construction). For small labels, the candidates are a vision model that
returns label boxes for pixel refinement, or template-matching glyphs cut from
the same sheet. The bedrock maps people would most want here are NCGS's sold
OFRs, so licensing with NCGS is part of the Asheville answer.

### 2026-12-06 (night): folio reader; small labels on old scans

**Folio reader (`folio.py`).** A folio's structure-section sheet lays each
section on the map as a strip of paper. The folios' own text: "Their position
with reference to the map is on the line at the upper edge of the blank space.
The vertical and horizontal scales are the same." So the section's line on the
ground is the sky band's straight cut edge, and elevation is height above the
sea-level line x map scale. The reader finds the strips (paper-coloured bands
inside the face), reads each strip's averaged cross-section (sky plateau, ragged
surface, sea level where the body ends), and checks it against 3DEP. A strip can
be read twice (sky band and margin, or pieces split by a crossing strip); readings
of one line are grouped and the longest in the best QA class is kept.
Result on the Asheville, Mount Mitchell and Pisgah folios: 18 strips, 4 pass
(r 0.94–0.98), 4 review, 10 fail. Known faults: some strips are read with the body
on the wrong side (r ≈ −0.94); Pisgah's best fits sit ~800 m along the line (face
corners probably off); 1904 elevations run ~10% high against 3DEP.

**QA tolerances in map millimetres.** Offset ≤ 2.5 mm and RMSE ≤ 1 mm (or 5% of
relief) at the map's scale; r ≥ 0.97, or 0.9 at 1:100k and smaller.

**Small labels (`labels.py`).** OCR on small, binarised, upsampled crops limited
to the expected characters: above a section's ends for its letters; a
digits-only pass over scans for elevation ticks. Traces: straight lines of the
section's paper length (Hough, collinear pieces merged, fainter ink tried in
turn), confirmed by end letters, or accepted as the only such line within 5%
with the direction chosen by 3DEP. A straight line between two OCR'd letters is
now the last resort.
Result on the 1970s NCGS quads: Skyland goes from nothing to review (corner-to-
corner line found by length, r 0.966, RMSE 66 ft, −180 m offset); Black Mountain
and Fruitland fall back to letter positions and fail QA; Oteen and Bat Cave
need a trace. C-97-A's bent drill-hole lines remain out of reach.

Totals, both areas: see `bsgx status`. A full 18-map run takes ~10 min with the
caches warm; a folio's first run is 5–10 min, nearly all 3DEP requests.

### 2026-12-06 (late): publish step, viewer, location query

`bsgx publish` turns pipeline records (qa_pass + qa_review by default) into
products, schema `bsgx.section/1` (`publish.py`): the line as GeoJSON in lon/lat
(every vertex, A→A′, reversed when 3DEP chose the direction), land surface and
3DEP ground as [d_m, z_m], unit polygons in metres simplified at 5 m with one
placeholder unit per fill colour (names wait for step 6), the printed section as
an image with its extent in (d, z) (folio strips straightened between the line
and sea level), source with credit line and licence, and QA. Plus
`index.geojson` (all lines) and `manifest.json`. 18 products: ~10 KB of JSON
each, 5.5 MB of 150 dpi PNGs in all. 10 of 18 come from sheets with unverified
licences and say so.

`publish/index.html` is a static viewer (MapLibre + SVG) over those files only.
Clicking the map runs the "near" query in the browser and marks the point on
the section with the units beneath it. `bsgx near` is the same query in Python.

## API (proposed, not built)

For the app, on ridecast-server, additive and fail-open:

- Storage: D1 `xsec_sections` (id, ngmdb_id, label, status, bbox columns,
  length_m, scale, year, licence_verified, line GeoJSON, R2 key); R2
  `xsec/sections/<id>.json` and `xsec/img/<id>.webp`.
- `GET /xsec/near?lat&lon&radius_m` — bbox prefilter in SQL, exact distance and
  along-line position in the Worker, surface and unit column at that point
  (what `bsgx near` returns).
- `POST /xsec/route` with a route polyline — sections the route crosses or runs
  along, with where; for attaching sections to routes at analysis time.
- `GET /xsec/sections/:id` — the product; `GET /xsec/index.geojson?bbox=` — the
  map layer.
- Only `qa_pass` sections from licence-verified sheets are served to clients;
  review sections stay admin-only.

### 2026-12-06 (late): step 6, unit names

`units.py` reads the plate's legend (swatches with the symbol inside, the
description beside or, NCGS-style, as a paragraph tagged "(SYMBOL)"; ages in
parentheses or as a bracket label beside a group) and names each section
polygon. Order of evidence: an exact swatch colour (born-digital fills are the
legend's colours; labels can sit beside thin units), a label inside the polygon
when colours are shared, the unit of a same-coloured resolved polygon, then the
nearest swatch colour. Geology symbol fonts are decoded first (CGS `aaaGeology`:
`&` = IP, `_` = Ꞓ; plain `C` also tried as Ꞓ).

Results: MS-35 A 43/45 polygons named, MS-38 A and B all named, GMS-14 A and B
all named. Legends read: MS-35 23 units (23 with ages), MS-38 36 (35), GMS-14 5.
Publish adds per unit: Macrostrat interval age range (Lower/Upper → Early/Late,
Late Proterozoic → Neoproterozoic), Macrostrat strat-name ids, and Geolex only on
an exact name match (its name search also returns members and citing units).
`bsgx near` in Glenwood Canyon now reads Belden → Leadville → Chaffee → Manitou →
Dotsero → Sawatch → Biotite granite.

Not yet: units for scanned sections (no polygons there), MS-36's differently
laid-out legend, descriptions that cover a whole suite (GMS-14 gives each Ashe
unit the suite paragraph).

### 2026-12-06 (night): unit polygons for scans and line drawings

`regions.py` segments sections that have no vector fills. Inside the body
(below the land surface, above the base, between the end lines): dark
unsaturated linework is a barrier; text boxes are lifted out (their pixels join
the surrounding region); colours are blurred (sigma 3 px at 200 dpi) to kill
dot and dash patterns, clustered in Lab (k-means, k=10, clusters within ΔE 12
merged); connected regions over 0.012 in² are kept and everything else joins its
nearest region, so the body is fully partitioned. Regions become polygons in the
same (d, z) as vector ones.

Naming: the label inside a region (text-layer words decoded through symbol
fonts; OCR words only if they match the legend); otherwise a label borrowed only
from a labelled region within ΔE 6 with no differently-labelled region nearly as
close (Dakota and Mancos greens had borrowed each other's names through a shared
k-means cluster). The legend is read across all of a map's plates; boxes can be
four-line paths and outline-only; text is taken with the PDF's own spaces (synthesized
spaces split "Form ation" on OF-14-14); scans without vector boxes use a
text-only legend (symbol, then a description with an age in parentheses).

Share of section area with a symbol / a name: OF-98-03 95% / 85%; OF-14-14 most
area has a symbol, named where the plate's legend lists it (its bedrock units
Tw, Kmvu, Km… aren't on the plate); MS-36 ~70% / ~65%; OF-97-04 ~40% / ~20%
(OCR); Skyland 0 (OCR can't read its labels). Folio strips: no polygons yet.

### 2026-12-06 (night, later): folio strip units; a vision model for labels

Folio strips now get unit polygons and names. Labels and legends on the folios
are read by a vision model (`vision.py`), since Tesseract can't read the old
type, the Archean `AR` ligature or the Cambrian Ꞓ.

- `vision.py`: backends `claude-cli` (default; `claude -p` with only Read, model
  `sonnet`), `openrouter` (any vision model; needs `OPENROUTER_API_KEY`, not set
  up or tested yet), `off`. Replies cached by image + prompt + model, with the
  call's cost. Long strips are cut into overlapping pieces and stacked (tall
  legend columns laid side by side) so labels keep their size under the
  model's downscaling; coordinates are mapped back per piece. About 12 s a call;
  Haiku and Sonnet returned the same 17 labels on a test strip.
- Folio legend: the columns beside the areal-geology sheet's map face (right
  side; Asheville continues on the left). Read: Mount Mitchell 11 units,
  Asheville 24, Pisgah 7, each with name, description and age.
- Strip polygons (`folio.strip_units`): the strip straightened at 200 dpi; body
  between the strip's own land surface and the bottom of the drawn section;
  `segment_image` with clusters merged under ΔE 8 (folio tints are close: two
  pink granites and a tan gneiss chained into one region at ΔE 12); paper-
  coloured regions dropped (depths left blank). Labels sit just above the
  surface: each names the first region beneath it, counted only if the rock
  under it matches the region's colour; a region with several symbols takes the
  best colour match (thin dikes are labelled everywhere they reach the surface
  and outvoted the unit around them).
- Strip reader fixes found on the way: labels touching the sky side read as
  land-surface spikes (sky ink islands are now found on the unopened paper
  mask); Pisgah draws its sections ~0.1 in below sea level and marks sea level
  with "Sea level" and a rule at both ends (detected as a ridge, both ends
  required), which removed a ~1,100 ft offset; one strip read twice now keeps
  the reading with the most usable length.

| Folio | Strips pass / review / fail | Published strips: share of area named |
|---|---|---|
| Mount Mitchell (GF-124) | 4 / 0 / 1 | S1 78%, S3 61%, S4 94%, S5 93% |
| Pisgah (GF-147) | 1 / 2 / 3 | S1 95%, S3 91%, S5 98% |
| Asheville (GF-116) | 1 / 0 / 6 | S6 80% |

Folios before this: 4 pass, 4 review, 10 fail. Across both areas now: 13 pass,
5 review, 12 fail, 6 needs_trace; Glenwood unchanged.

Not yet: labels that touch the land surface still leave small spikes in it;
thin units drawn as dark bands aren't regions of their own; the Asheville
legend read Ꞓsb for both Shady limestone and Snowbird formation; legend swatch
colours aren't sampled (published fills are the strip's own colours); vision
isn't used yet for scanned-map labels (Skyland, OF-97-04) or legends.

### 2026-12-06 (evening): folio open issues

- Lettering on the land surface: labels touching the surface line read as
  spikes in it. Bumps narrower than 0.3 in with near-vertical walls on both
  sides are now taken off (true-scale hillsides are never that steep). The old
  filter, documented as removing sky-ward spikes, actually filled narrow dips
  into the rock; it stays, because those dips are mostly the scan falling
  through a gap in the surface line, and the deepest one sets where sea level
  is searched for.
- Legend symbols: a second, full-resolution read of each legend piece gives
  each box's symbol and position (Asheville's Ꞓsh had been read as Ꞓsb), with
  rules for when the two reads disagree. Units take their legend swatch colour
  for display. Swatch colours can't name unlabelled regions (nearest swatch =
  label in 39 of 72).
- Upside-down strips: each strip is read both ways, and a reading whose body is
  mostly paper loses. Mount Mitchell S2 and Asheville S2 now have the right
  shape (Asheville S2 r 0.73, bias +133 ft) but still fail on strip-end junk
  and offsets.
- Sheet depth: Pisgah S5 has no sea-level rules (its ends are cut); the sheet's
  two marked strips agree on 0.105 in below sea level, so it gets that. S5
  passes (r 0.935, RMSE 363 ft).
- `check` on one map clears that map's old sections first (an Asheville S7
  from an earlier run had stayed in the status counts).

Not fixed: thin units drawn as hatched wedges (needs shape detection, not
colour); strip ends where "Sea level" lettering is read as land; Asheville's
bent sections (each leg read alone, ends at bends) and its S3/S4, which don't
match the ground in shape either (r 0.26 / 0.64).

### 2026-12-06 (evening, later): why the failures fail

`FAILED_SECTIONS.md` diagnoses each of the 11 failing sections, with the
evidence, and gives one-line reasons for the review and needs_trace ones. Five
causes: wrong traces on two scanned quads (letter pairs, not the drawn line);
two folio "sections" that are re-readings of passing strips; strip ends read
as land (which also puts sea level on the strip's outer edge on Asheville S3
and S4); one strip drawn below sea level with no rule at its ends; and two
low-relief strips that the 500 ft low-relief rule never covers at 1:125k.

### 2026-12-06 (night): fixes from the failure diagnosis

- Strip ends: each strip is trimmed where its land surface meets end junk in a
  near-vertical step (`folio._section_extent`) before sea level is looked for
  and before QA. That alone fixed most of the folio failures, and the two
  Pisgah fragment readings no longer form (so no grouping change was needed).
- Sea-level rules: one end's rule is enough now, unless it lies within 0.06 in
  of the body's end (there it is the lettering above a rule that sits on the
  body's end: Mount Mitchell's false hits).
- Low relief is judged on paper (0.25 in), not in feet.

Folio strips: 9 pass, 5 review, 1 fail (was 6, 2, 9). Both areas: 16 pass,
8 review, 3 fail, 6 needs_trace, 33 sections. Remaining failures: the two quads
with wrong traces, and Pisgah S2 (low relief, RMSE 25 ft over the limit).
`FAILED_SECTIONS.md` is updated.

### 2026-12-06 (night): output spec

Direction from Blake: an open-source project with outputs as universal as
possible, so Macrostrat, surveys and others can use them. `SPEC.md` is the
draft format (`xsection/1.0-draft`, working name):

- Aligned with GeMS: per-section `CSxMapUnitPolys` / `CSxContactsAndFaults`,
  the DMU, DataSources, Glossary, and the section line as a
  `CartographicLines` "cross section line". Extensions (QA, provenance,
  unit-assignment method, links) are added fields and tables, never
  repurposed GeMS fields.
- Fills the gap GeMS leaves: the section frame is x = metres along the line
  from its A end, y = metres of elevation, true scale; one engineering CRS per
  section in the GeoPackage.
- Encodings: GeoPackage per source map, a JSON record per section with the
  same field names, 3-D layers (EPSG:5498; ellipsoidal heights in GeoJSON per
  RFC 7946), straightened images with world files, a catalog.
- GeMS confidence fields carry the source geologist's confidence; the
  extraction's own confidence lives in extension fields.
- Macrostrat has no map cross-section model that I could find; links go to
  its strat names, intervals and sources, and the open questions include how
  to link to its legend entries.

Next: build the exporters to the spec. (Later, 2026-12-06: no outreach to
Macrostrat planned; the open release is for anyone who wants it.)

### 2026-12-06 (night): naming, licences, faults on vector plates

- Project name xsection-extractor; code MIT (`LICENSE`), released data
  CC-BY 4.0. The spec drops the Backseat Geologist framing. The package and
  CLI are still `bsgx`.
- Every placed section now has its GeMS line layer (`contacts_and_faults` in
  the record and the product; `lines.py`): topographic profile, cross section
  boundary, and the edges between units.
- On fully vector plates faults are read from the linework: the legend's
  fault symbol (weight, colour, dash), else a stroke clearly heavier than the
  plate's contacts; frame, axes, profile and motion arrows excluded. Each fault
  is its drawn stroke, split into solid and dashed runs; a "?" beside it makes
  that run `questionable`; dotted is concealed; names printed beside faults are
  kept. Elsewhere edges are `contact`; on scans and folio strips they stay
  `contact or fault, not distinguished`.
- Found: MS-35 3 (Grizzly Creek Fault named), MS-38 A 7 (4 queried at depth)
  and B 3, MS-36 5 (by line weight, with their motion arrows), OF-98-03 1
  (Basalt Mountain Fault). GMS-14 and the scans: none, correctly. Checked
  against the plates.
- The viewer draws faults (dashed where printed so, with names). SPEC.md
  §5.4 and §10.4 describe the fields and rules.

Next options: faults on scans and folio strips (pixel line thickness, with a
vision check), or the GeoPackage/GeMS exporter.

### 2026-12-06 (night): faults on scans and folio strips; curved faults

- Folio strips draw faults at contact weight, so line weight can't find them.
  A vision model does, in two passes (list faults as points along each; then,
  shown the candidates numbered, class each as fault / band / contact / blank
  edge), only where the map's legend has a fault symbol (Pisgah's has none).
- Each fault is traced along the printed line, not fitted straight: faults
  sweep (listric faults, thrusts). A dynamic-programming path along the
  model's points, extended by following the ink, with hooks onto contacts cut
  off. Lines with a parallel partner (thin band edges) are dropped unless the
  model saw movement arrows. Vector strokes now sample PDF curves too.
- Synthetic check: a listric fault, a sweeping thrust and a straight fault,
  from 3- or 6-point guides 10 px off, traced within ~1 px mean.
- Found: OF-97-04 5 of its 7 faults, OF-14-14 4, Skyland 3, Asheville S1 2;
  the earlier false hits (Roan bands on Asheville S6 and Mount Mitchell S1, a
  contact on Asheville S4) are gone. Vector plates unchanged. 37 faults
  published: 18 by legend style, 5 by line weight, 14 by vision model.
- Outreach: Blake won't approach Macrostrat; the open release is for anyone.

### 2026-12-06 (late night): GeoPackage exporter, `bsgx release`

- `gpkg.py`: a GeoPackage writer on sqlite3 (no GDAL dependency): feature
  tables in any SRS, 3-D, per-section engineering CRSs via the CRS WKT
  extension, attribute tables. Output passes GDAL's `validate_gpkg.py --extra
  --warning-as-error`.
- `release.py` builds SPEC.md §4–§9: per source map a GeMS-aligned GeoPackage
  (CartographicLines; CSxMapUnitPolys and CSxContactsAndFaults per section in
  its own section frame; MapUnitPolys3D / ContactsAndFaults3D in EPSG:5498;
  CrossSections, DescriptionOfMapUnits in legend order, MapUnitLinks to
  Macrostrat intervals and strat names, Geolex and the ICS chart, DataSources,
  Glossary), a JSON record per section with the same field names, images with
  world files, catalog.geojson and manifest.json.
- Licence-verified sources only by default: 14 sections from the three USGS
  folios (9 pass, 5 review). `--include-unverified` builds a local,
  not-for-distribution copy of all 24 into ~/bsg-cross/release-local.
- Checked by reading back through GDAL: polygons and faults land on the
  printed image placed only by its world file; 3-D vertices sit on the
  section line at the right distance (within 8 m at the ends) and at their
  frame elevation.
- Found on the way: OpenCV k-means wasn't seeded, so a section's regions
  depended on earlier k-means calls in the process (Asheville S1: 22 vs 14
  regions). Seeded; all maps rerun; QA statuses unchanged.

Not built: 3-D GeoJSON (needs GEOID18 for ellipsoidal heights), the JSON
Schema, a README for the open repo, renaming the `bsgx` package.

### 2026-12-07 (overnight): the Moab held-out maps

Worked from the failures in MOAB_BASELINE.md, scoring every change on both
the 13 held-out maps and the 18 tuned ones.

- Rotated sections: every non-folio plate is also read turned 90° and 270°;
  a copy keeps only sections whose text reads left to right, and its letters
  are mapped back to the printed plate (M-181 B, C; M-183 A; M-171 A, B;
  M-169 A; M-240 A).
- Folio strip reader only for Geologic Atlas folios (16 bogus strips gone).
- Section lines read by a vision model (`vtrace.py`): it lists the end
  letters on a plate in tiles; the line between a letter pair is the
  straight line with the most ink, its ends followed outward with drift.
  Bent lines are followed as a track and refitted leg by leg; a lone letter
  gets the straight line of the section's length leaving it.
- Page scale: only scans are re-laid (M-180's drawn section plate had been
  enlarged 1.27×); a plate's own graticule labels set its scale and extent
  when they are legible (I-2088: bounds are the publication's).
- Georeferencing: graticule labels around a face set its corners' lon/lat
  (M-180's irregular west edge had its 110° meridian 1.7 km off).
- Section reading: signed axis values, unit-converted round ticks, end-tick
  trimming, axis validation, stacked-section frames, split vector bodies,
  hatch-pattern OCR words no longer masked, broken surface lines bridged.
- OCR: the Tesseract TSV parser lost rows after any '"' word (79 of 137
  pages, ~99,000 rows); fixed and every page re-OCR'd.
- Result: Moab 11 pass and 6 review of 33 printed sections (baseline 1 and
  1); tuned maps 19 pass, 9 review, 2 fail, 2 untraced, 1 skipped (before:
  16, 8, 3, 6). Details in MOAB_BASELINE.md and FAILED_SECTIONS.md.

- Later the same night: labelled outline corners as control points (Map 74:
  fail → review); graticule labels read by the vision model where Tesseract
  can't, and a face built from them, snapped to a faint, skewed neatline
  (Bat Cave: page scale 0.36 → 0.50, skipped → fail at r 0.84, 450 ft high).
  A straight pixel trace shorter than its section is followed on along its
  ink (GMS-13 D: fail → review). Moab 11 pass and 7 review; tuned maps 19
  pass, 10 review, 2 fail, 2 untraced.

Next: axis ticks read with the vision model where Tesseract can't (Bulletin
863); township-and-range georeferencing for the Bulletins; a length check
for pixel traces that knows about separate plates; why Bat Cave A sits 450
ft high and GMS-13 D fits best 800 m along its line.

### 2026-12-07 (day): the review queue: lettering, offsets, section scales, release gate

Worked from a read of LESSONS.md, FAILED_SECTIONS.md and DATA_QUALITY.md
against the records. Every map rechecked; statuses unchanged at 30 pass, 17
review, 9 fail, 3 untraced (tuned 19, 10, 2, 2; Moab 11, 7, 7, 1).

- Lettering on scanned surfaces (`raster._under_lettering`): unit labels on
  leader lines and arrows touching the land surface were read as ground.
  Where the sky reaches under the top edge, the surface is the sky's floor;
  guarded against gaps in a faint surface line and labels lying on it. All 25
  pixel-read sections equal or better against 3DEP (I-2088 C RMSE 100 → 63
  ft, Map 74 r 0.893 → 0.931); M-171 A, I-2088 A and B end within a foot or
  two of the 79 ft pass limit and stay in review.
- QA reasons name a constant offset when it is over half the squared error
  (eight sections), with the RMSE left without it.
- A section's own scale is read when printed under it (M-169 B: "reduced to
  1:37,500"; VE 0.65 → 1.01) and used for the trace's expected length.
- `bsgx release` holds out sections with no unit on any polygon
  (`--include-unidentified` adds them). The public release is back to 14
  sections from the three folios; five USGS scan sections that had got in
  after the Moab work (I-2088 A–C, C-97-A A and B) are held.
- Found, not fixed: 18 of the 47 passing or review sections have no unit at
  all (every Moab pixel section, M-180's five vector sections, C-97-A, the
  NCGS scanned quads; M-180's legend isn't read on any plate). On 11
  pixel-read sections the body is cut at the left axis's lowest read tick
  though the right axis reads deeper. M-169 B's 203 ft offset is unexplained.
- Docs: FAILED_SECTIONS.md now covers Moab's failures (all seven on the
  three Bulletins, none georeferenced); DATA_QUALITY.md remeasured on the
  rebuilt releases (local build 47 sections); LESSONS.md has the new ones.
  `tools/release_quality.py` no longer stops on a section whose repaired
  polygons leave a stray line.

Next options: units for the 18 held-out sections, starting with M-180's
legend (five passing vector sections); the deeper-axis fix for cut-off
bodies; then the earlier list (vision-read axis ticks and township-and-range
georeferencing for the Bulletins, Bat Cave A's 456 ft, GMS-13 D at +800 m).

### 2026-12-07 (later): units on M-180; bodies to the deeper axis

- M-180's five passing vector sections had no unit on any polygon: the
  plate with its description of map units has no text layer (outlined
  type), so the legend reader found nothing. `units.read_swatch_legend`
  takes the legend boxes and their fill colours from the PDF and has a
  vision model read the symbol, name and age heading at each (81 units).
- Its sections lump formations into groups drawn in a formation's colour,
  so most colours match two or three legend units. Printed labels (OCR
  words, and a vision read of the section for what Tesseract can't read)
  break the tie, labels on the map's other sections vote for a colour, and
  a tie with no label is left unassigned instead of taking the first match.
  A-E are 100% named by area. Type drawn as filled outlines is no longer
  taken as unit fills (515 of that map's 637 polygons were letters).
- The choice between two equally common labels in one polygon depended on
  string hashing and changed between runs (OF-98-03); it is now the label
  nearest the polygon's middle.
- A section's base is the lower of its two axes' lowest ticks when they are
  one scale, allowing for scan skew. Bodies reach their base on I-2088 A and
  B (sea level, were cut at 1,000 ft), M-169 A and B (B to -14,000 ft),
  M-171 A and B, C-97-A A and B, M-180 A and the Bulletins.
- Every map rechecked after each change: 30 pass, 17 review, 9 fail, 3
  untraced, unchanged. Local build: 47 sections, 13 with no unit (was 18);
  public release unchanged at 14.
- SPEC.md 10.2 lists the unit-assignment values that were missing
  (`printed label and legend colour`, `section fill colour`, `map fill
  colour`).

Next options: a legend read and labels for the 13 scanned sections without
units (five of them USGS and releasable: I-2088 A-C, C-97-A A and B), which
also needs segmentation that survives hatching; then the earlier list
(vision-read axis ticks and township-and-range georeferencing for the
Bulletins, Bat Cave A's 456 ft, GMS-13 D at +800 m, M-169 B's 206 ft).

### 2026-12-07 (evening): units on scans; repeatable renders; fast rechecks

- Units on scanned sections. Legend boxes are found in a scan's pixels
  (`raster.swatch_boxes`) and read like M-180's (names beside or under the
  box); section labels are read by the vision model and each names the
  nearby region whose colour is nearest its legend swatch; thin regions
  inside one other region (form lines) are merged into it. All 18 sections
  that had no unit have units: I-2088 99, 99, 83% of area named, C-97-A 100,
  100, 90%, M-171 76, 80%, Map 74 69%, M-169 39, 71%, the NCGS scans 87-100%.
- Renders didn't repeat: MuPDF reuses an image decoded earlier at another
  resolution, so a clip's pixels depended on what had been rendered before.
  A new legend render flipped C-97-A B's trace. Every render now starts from
  an empty store (`raster.pixmap`), tiles are rendered in order, and the
  pipeline gives the same records every run. With the fresh renders C-97-A C
  has a trace and passes, OF-14-14 A passes, C-97-A A fits at +50 m: 32
  pass, 16 review, 9 fail, 2 untraced (was 30, 17, 9, 3).
- `tools/recheck.py` checks every map in parallel (five at a time) and
  prints each section that changed. With the profile-led fixes (axis fit in
  numpy, drawings read once per page, indexes so cached OCR and vision
  answers aren't re-rendered) a full recheck is 3.5 minutes; it was 33.
  Every one of those changes left all 59 records identical.
- Public release: 20 sections from five USGS sources (the folios, I-2088
  A-C, C-97-A A-C); its GeoPackages pass GDAL's validator; JSON polygons
  that crossed themselves after rounding are written finer. Local build: 48.

Next options: the weak scans (M-169's pale units merge in the segmentation;
Map 74's similar colours; labels the legend lacks, like M-171's IPp; ages
for UGS legends from their correlation charts); then the earlier list
(vision-read axis ticks and township-and-range georeferencing for the
Bulletins, Bat Cave A's 456 ft, GMS-13 D at +800 m, M-169 B's 206 ft). The
three state surveys' licences still keep 28 sections out of the release.

### 2026-12-07 (night): Death Valley, a second held-out set

- Moab is tuned on now, so a new held-out area. Seven areas in California
  and New York were surveyed through NGMDB; Death Valley and the Amargosa
  has the most USGS maps with sections (19 distinct of 22). Area and eleven
  sources frozen in a8eeceb before any download.
- Four of the eleven (the GQ maps) are scans of the map's envelope on
  pubs.usgs.gov, not the map. Seven real maps, 28 printed sections.
- Baseline, one run, code as committed: 13 found, 0 pass, 3 review, 5 fail,
  5 needs_trace. The first Moab run was 1 pass and 1 review of 33. None of
  the seven is a 7.5' quadrangle (15' quads, a 1:48,000 quad, irregular
  areas, a 1:50,000 map): 15 sections weren't found on their plates, and
  every one that was found is misplaced or unplaced. DEATHVALLEY_BASELINE.md
  has the table by map and by cause.
- 15.7 minutes and 361 vision calls; a rerun asked nothing new and changed
  nothing, so no call failed.
- PLAN.md has a Follow-ups section: Sonnet against Opus on a hand-checked
  answer set, and counting failed vision calls.

Next: work the Death Valley failures in the order they cost sections
(finding sections on these plates; maps that aren't 7.5' quads: 15' grids,
irregular areas, no re-laying of plates that hold no quadrangle; duplicate
letters), scoring every change on all three sets with tools/recheck.py.

### 2026-12-07 (late night): Death Valley, sections found

- Failure 1 of the baseline, sections not found on the plate. A vision model
  boxes every section on each plate (`vtrace.section_frames`); boxed
  drawings the plate's own words didn't give are read where pointed out
  (`section.add_located`). Also: no re-laying of plates with ordinary type;
  a section's own plate first for its line; two letters the section's length
  apart as a trace; one section to a letter on a plate.
- Death Valley: 24 of 28 found (13), 1 pass and 10 review (0 and 3). Other
  sets: twelve more sections found (Bulletin 863, GMS-13), none placed yet;
  nothing that passed or needed review got worse; I-2088 A passes. All 35
  maps: 34 pass, 25 review, 23 fail, 12 untraced.

Next: maps of irregular areas with no map face (OF-64-108, I-2201,
OF-90-25); the offsets on PP 413 (+800 m) and Bulletin 1181-L (+400 m);
PP 454-J; then the twelve newly found sections on Bulletin 863 and GMS-13.

### 2026-12-07 (after the locator): Death Valley, georeferenced from labels

- Maps of irregular areas. `georef.graticule_fit` fits a similarity to every
  latitude and longitude label on a plate; it georeferences plates with no
  face, and replaces a face over 0.6% off its size when the fit is nearer
  the map's scale. Bounds far from the 7.5′ grid aren't snapped to it.
- Lines: letters the section's length apart are its ends; a traced line that
  stops short of a letter is run on to the section's length.
- Surfaces on folded, stained line drawings (`raster._drawing_ink`), drawings
  in pieces, faint end lines.
- Slanted sections: elevation is read between a section's two scales when
  they disagree (`check._datum_slant_ft`). Five sections on four maps.
- Death Valley: 3 pass, 13 review, 5 fail, 3 untraced (1, 10, 7, 6). I-2201
  B and OF-90-25 B pass; PP 413's four are off the 800 m limit. Other sets:
  Map 74 A passes; Bat Cave A and Bulletin 841 C fail → review. All 35 maps:
  37 pass, 29 review, 19 fail, 9 untraced. No section's status got worse.
  DEATHVALLEY_BASELINE.md has the table.

Next: Bulletin 1181-L A to C (+400 m) and PP 413 (lines from letter
positions); SIM-3151 C and E, where the labels and the neatline face
disagree; PP 454-J; OF-64-108's letters; then the twelve newly found
sections on Bulletin 863 and GMS-13. The public release hasn't been rebuilt
since before Death Valley.

### 2026-12-07 (evening): Death Valley, lines and surfaces

- Traced lines stop at their letters; axis edges ignore joined words; vector
  sections keep deep units; fold creases aren't ink; a section takes the
  scale toward its own drawing; followed lines lose detour corners.
- Death Valley: 4 pass, 14 review, 3 fail, 3 untraced (0, 3, 5, 5 at the
  baseline, of 13 found then and 24 now). All 35 maps: 39 pass, 30 review,
  17 fail, 8 untraced. Oteen E has a line (review); I-2088 B passes. No
  section's status got worse in any step.
- Not done: the public release and DATA_QUALITY.md are still from before
  Death Valley.

Next, in what it would buy: placing a section along part of a longer line
(SIM-3151 C); the 200 ft height offsets on SIM-3151 B and D; PP 413's lines
from letter positions; then a third held-out region, since most of what is
left on Death Valley is single maps (a blurred scan, a faint print) and not
a class of failure.

### 2026-12-07 (evening, later): release rebuilt

- `bsgx release` rebuilt at 0b686b2: 39 sections from 12 USGS sources in the
  public build (20 from 5), 17 pass and 22 review; 69 from 32 in the local
  build. DATA_QUALITY.md remeasured.
- Three review sections in the public build fit at or near the end of the
  800 m search (Bulletin 841 C, SIM-3151 C, PP 413 D): DATA_QUALITY.md,
  issue 8. Nothing holds such sections out yet.

### 2026-12-07 (night): a drawing along part of its line

- `check._part_of_line`: a drawing 3% to 15% shorter than its line is tried
  at its own length from each end, and laid there if that beats the whole
  line. SIM-3151 C: r 0.990 at +30 m (was at the 800 m limit). No other
  section changed. SPEC: `GeoreferenceMethod` `+part of line by elevation`.
- Release rebuilt at a33467e (39 public sections, 17 pass and 22 review);
  DATA_QUALITY.md updated.

Next: the two review sections still at the search limit (Bulletin 841 C,
PP 413 D) should be held out of the release or fixed; SIM-3151 B and D's
200 ft height offsets; then a third held-out region.

### 2026-12-07 (night, later): a review has to be placed

- `check.verdict`: a section whose best fit is at the end of the ±800 m
  search, or over 10 mm of map along its line, fails; it was a review at
  r ≥ 0.85 wherever it fitted. Three sections: Bulletin 841 C, PP 413 D,
  GMS-13 D. All 35 maps: 39 pass, 27 review, 20 fail, 8 untraced.
- Release rebuilt: 37 public sections from 11 sources (17 pass, 20 review).
- SIM-3151 B and D (r 0.998, 200 ft off in height): not the map's corners.
  The neatline's true corners, read off its vector strokes, move A by 10 m
  and nothing else. Left in review.

Next: a third held-out region.

### 2026-12-07 (late): New Jersey and New York, the third held-out set

- Three areas (`njhighlands`, `adirondack`, `catskill`) and ten USGS sources
  frozen in d70c63d, page sizes checked first; one baseline run with the
  code as it stood. NJNY_BASELINE.md has the tables.
- 24 of 34 printed sections found: 1 pass, 5 review, 14 fail, 4 untraced
  (Death Valley's baseline: 13 of 28, 0 and 3). 379 vision calls, 16.7
  minutes; a rerun asked nothing and changed nothing.
- What cost sections: folio strips over low ground (Passaic and Raritan, 11
  fails: a wrong sea level with no relief to place them by); ten sections
  not found (I-2540-A's sheet of sections, PP 287, PP 237); the two 2020s
  born-digital sheets (no line for three sections, two 2,200 ft high); mine
  sections read as sections on PP 287.
- What held: label georeferencing placed OF-90-467 (review, r 0.993) and
  PP 237; no envelope scans in the set.

Next: these four, in that order, scoring every change on all four sets.

### 2026-12-07 (late, later): New Jersey folios, sea level

- Folio strips that reach the coast: the sea-level rule search starts above
  the lowest ground; the sheet's depth is a consensus of its rules; the
  sliver test measures the drawing from its base. Folios 157, 161, 191: 4
  pass, 11 review, 0 fail of 15 strips (1, 4, 11 of 16).
- `verdict`: a fit at the end of the search is "misplaced" only when a tenth
  better there than in place (flat profiles).
- All 43 maps, 120 sections: 43 pass, 39 review, 23 fail, 15 untraced. The
  New Jersey and New York set: 4 pass, 12 review, 3 fail, 4 untraced of 34
  printed (1, 5, 14, 4 at its baseline). Nothing outside the three folios
  changed.

Next: sections not found on this set (I-2540-A's sheet of four, PP 287's
three, three of PP 237's, Passaic's fifth strip); then the two 2020s
born-digital sheets (SIM 3491, SIM 3542); then keeping mine drawings out.
The release hasn't been rebuilt since the review rule; it would gain these
folios' strips.

### 2026-12-07 (end of day): release rebuilt; where to pick up

- Release rebuilt at 1703de5: 39 public sections from 12 sources (18 pass,
  21 review); 82 from 34 in the local build. DATA_QUALITY.md updated.
- Fourteen passing or review sections of the New Jersey and New York set
  are held out of the public build because no unit is identified on them:
  the folios' legends read as 0 units and their strips' labels aren't read.

State: all 43 maps, 120 sections: 43 pass, 39 review, 23 fail, 15 untraced.
`uv run python tools/recheck.py` gives no change at 1703de5 (6.7 min).

Next, on the New Jersey and New York set, in this order:

1. Sections not found (11): I-2540-A's sheet of four 40 in sections (both
   sheets read as scans with 0 sections; start by looking at what
   `vtrace.section_frames` boxes on sheet 2 and what `_end_axis` reads at
   each end), PP 287's three on plate 1, three of PP 237's five on plate 1,
   and Passaic's fifth strip (lost with the sea-level fix).
2. The two 2020s born-digital sheets: SIM 3491 A and C sit 2,200 ft high at
   r 0.05 and B has no line; SIM 3542 A and B have no line.
3. Units on this set: folio legends (0 units on folios 157, 161, 191), strip
   labels, OF-90-467.
4. Mine drawings read as sections on PP 287 (plates 3, 9, 11).

Open from earlier sets: SIM-3151 B and D 200 ft off in height (not the map's
corners); OF-90-25 A where the drawing has no surface line; PP 454-J C;
OF-64-108; the twelve misplaced sections on Bulletin 863 and GMS-13.

### 2026-12-07 (after the pick-up note): the baseline had hit the usage limit

- Step 1 above started with I-2540-A and found the locator had no reply for
  it at all. The New Jersey and New York baseline ran into the vision
  model's 5-hour limit: 263 of its 379 replies were the limit notice, cached
  as answers (NJNY_BASELINE.md, "Correction"). They are deleted.
- `vision`: the notice raises `UsageLimit`, `bsgx check` exits with it and
  `tools/recheck.py` names the maps; nothing is cached or recorded. Failed
  calls are counted and printed. This closes the follow-up "count failed
  vision calls".
- `vision`: calls run with only the Read tool and none of the account's MCP
  servers, skills or commands. About 10,000 tokens a call, from 100,000.
- The baseline run again at its own code with the calls answered: 26 of 34
  found, 1 pass, 7 review, 16 fail, 2 untraced (first reported as 24, 1, 5,
  14, 4).
- `section`: numbers under a SEA LEVEL label are tried as depths; one
  reading per tick. I-2540-A's four sections are found. Six maps of the
  other sets had sections cut off at or above sea level and now reach their
  printed base (SIM-3151, GM 193-NE, GM 202-NE, GM 202-NW, PP 413, I-2201).
- `vtrace.section_frames`: a section's ends are the median of the tiles'
  readings. PP 454-J C fail to review; OF-64-108 C found and passes, E found
  and fails.
- All 44 maps, 129 sections: 44 pass, 43 review, 29 fail, 13 untraced
  (9.3 min). Tuned 21/10/7/0; Moab 14/4/9/5; Death Valley 5/14/4/3 (26 of
  28 found); New Jersey and New York 4/15/9/5 with PP 287's four mine
  drawings (29 of 34 found).
- Release rebuilt at d5db2d2: 55 public sections from 17 sources (21 pass,
  34 review); 87 from 37 in the local build. The gain is the New Jersey
  folios (13 strips with units now), PP 287 A and B, PP 237 A, PP 454-J C
  and OF-64-108 C. DATA_QUALITY.md's per-section table is still the one
  measured at 1703de5; its header says so.

Next, on the New Jersey and New York set:

1. Sections drawn above the ground: I-2540-A A, B, C colour the eroded
   rocks above the land surface. Find the surface line inside the drawing.
   Look at SIM 3491 and SIM 3542 first (2,250 to 3,540 ft high): the same
   thing, or a scale misread.
2. I-2540-A B and C take their lines from sheet 2's index map; D has none.
   The lines are on sheet 1.
3. Not found: three of PP 237's five, PP 287's third, Passaic's fifth strip.
4. Mine drawings read as sections on PP 287 (four now).
5. Blank paper under a drawing, inside its frame, comes out as a polygon
   with no unit (I-2201 A, PP 413 B).
6. Remeasure DATA_QUALITY.md's tables on the rebuilt release.

Not checked: OF-64-108 A's RMSE went from 658 to 1,222 ft while its r rose
from 0.63 to 0.89 (it failed before and fails now).

### 2026-12-07 (night): the review tool

Stage 7 was a review queue inside backseat-admin and had no UI. It is its
own tool now, in this repo: `bsgx review`.

- A local page (127.0.0.1:8765) over every section, 129 now: reviews first,
  then fails, sections with no line, and passes. For each: the drawing as
  printed, its land surface against 3DEP, and its line on a USGS topo map
  with the map plate laid over it by the pipeline's georeference.
- A reviewer can accept or reject with a note; drag the line's points, add
  and remove them, reverse it, or draw one where there is none; add feet to
  the heights or rescale them about sea level. The 3DEP check reruns as
  they go (`check.compare` and `verdict` on the record's own profile), so
  the page shows the status the record will have.
- `reviews/decisions.json` holds the decisions (`review.py`). An entry is
  matched to a drawing by map, sheet, page and place on the page, not by
  letter. Corrections are pipeline inputs: `check` applies a reviewer's
  line (in place of finding one, on both the quadrangle and folio paths)
  and height on every run; saving one from the page runs `bsgx check` on
  the map. A verdict is stored with the numbers it was given on and stops
  counting when the line moves over 1 mm of map or the RMSE over 15%.
- `release` and `publish` leave out rejected sections. The release carries
  `ReviewStatus`, `ReviewDate`, `ReviewNote`, `ReviewerHeightShiftMeters`
  and `ReviewerVerticalScale` (SPEC.md §10.5), and `GeoreferenceMethod`
  `line drawn by a reviewer`.
- Tested through the server: a height fix with an accept on Passaic S1
  (RMSE 264 to 167 ft, verdict holds after the recheck), a drawn line on
  I-2540-A D (untraced to a checked record and back), an accept and a
  reject in a test release. All undone: the decisions file is empty.
  `tools/recheck.py` with no decisions: 0 of 129 sections changed.
- Not tested: dragging on the map by hand. The page was only looked at in
  a headless browser (it renders; the plate overlay and line handles show).

Decided here and open to change: a section that fails the 3DEP check isn't
released even when a reviewer accepts it (SPEC.md §15, question 7), and an
accepted review keeps `QAStatus` `review` with `ReviewStatus` `accepted`
beside it.

The release hasn't been rebuilt with the new fields.

Next: use it. The 43 reviews first; then the 13 with no line, which need
one drawn; then fails. Pipeline work left on the New Jersey and New York
set is as listed in the entry above.

### 2026-12-07 (night, later): release rebuilt with the review fields

- Rebuilt at 7455183: 55 public sections from 17 sources (21 pass, 34
  review); 87 from 37 in the local build. The same sections as at d5db2d2;
  every record and every `CrossSections` row now has the review fields, all
  null, since nothing has been reviewed yet.
- Held out of the public build for having no unit: OF-90-467 A, Passaic S4,
  Raritan S6.

### 2026-12-07 (late night): sections drawn above the ground, on vector plates

- `section._surface_line`: a vector section filled to the top of its box
  takes the one stroke that crosses it as its land surface, and its fills
  are cut off above that. SIM 3491 A, C and SIM 3542 A, B: fail to pass.
- `section.labels`: a prime set as its own word primes the letter before
  it. SIM 3491 B: no line to pass; all three of that sheet's lines are now
  vector strokes.
- All 44 maps, 128 sections: 49 pass, 43 review, 25 fail, 11 untraced.
  New Jersey and New York: 9 pass, 15 review, 5 fail, 4 untraced with PP
  287's mine drawings. Moab has one untraced record fewer (a stray on
  Bulletin 841).
- `tools/release_quality.py --markdown` prints DATA_QUALITY.md's
  per-section table.
- `bsgx inspect` is broken (KeyError: 'trace_method'); found in passing,
  not fixed.

### 2026-12-07 (late night, later): a section's own end letters aren't a line

- `vtrace.vision_trace`: letters just outside a section's frame at its ends
  are the section's own. I-2088 D (Moab): fail to pass, r 0.998, RMSE 47 ft.
  I-2540-A B: line from the map sheet now; C and D: no line, where they had
  a wrong one or none.
- I-2540-A's surface (a faint line through the colour of a scan): a path
  search follows it for half its length. Written up in NJNY_BASELINE.md, not
  in the pipeline.
- All 44 maps, 128 sections: 50 pass, 43 review, 23 fail, 12 untraced.
  Tuned 21/10/7/0; Moab 15/4/8/4; Death Valley 5/14/4/3; New Jersey and New
  York 9/15/4/5 with PP 287's four mine drawings.

### 2026-12-07 (late night, last): release rebuilt, DATA_QUALITY remeasured

- Release at 50f9857: 61 public sections from 19 sources (27 pass, 34
  review); 93 from 39 in the local build. New since the last build: SIM
  3491 A, B, C, SIM 3542 A, B and I-2088 D.
- DATA_QUALITY.md: header and per-section table remeasured (the table is
  now printed by `tools/release_quality.py --markdown`), with notes on the
  rows to distrust. The numbered issues keep the measurements they were
  written with.
- Found while measuring: SIM 3542 A and B have 43 and 79 lines typed as
  faults on 24 and 28 polygons; the drawing has about a dozen. Foliation
  ticks, a mylonite zone's lines and motion arrows match the legend's fault
  style. Not fixed.

### 2026-12-07 (night, the fourth set): Great Smoky Mountains baseline

- Fourth held-out set: `areas/smokies.json` and eight USGS sources (PP
  349-A to D, PP 587, SIM 2997, Folios 16 and 143), frozen in 09a23ec
  before any run, after a survey of seven areas and a check of page sizes.
- Baseline at that commit (SMOKIES_BASELINE.md): 40 of 63 printed sections
  found; 6 pass, 12 review, 15 fail, 16 untraced. 562 vision calls, all
  answered; 22 minutes.
- What it cost, by sections: 20 drawn at 30° to the page on one plate of PP
  349-C (none found); 16 found and not placed (PP 349-D's sections are on
  one plate and their lines on another's map); 10 placed wrongly (PP 349-B,
  349-D); letters misread on PP 587 and PP 349-B; folio strips read in
  pieces.
- All 52 maps, 177 records: 56 pass, 55 review, 38 fail, 28 untraced.

Next, on this set, by sections: PP 349-D's lines and faces (11), PP 349-B's
placement (7 to 9), PP 349-C's turned sections (20, and the hardest), PP
587's letters and bends (4), folio strips in pieces.

### 2026-12-07 (night, last): PP 349-B's extent from its own labels

- `georef.graticule_fit`: minutes-only labels are a fallback when the full
  labels give no fit. `check`: an unconfirmed content-edge face is checked
  against the labels whatever its size error. PP 349-B D and E: fail to
  review; its other five rose from r under 0.5 to 0.56 to 0.83.
- All 52 maps, 177 records: 56 pass, 57 review, 36 fail, 28 untraced
  (9.7 min). Great Smoky Mountains: 6 pass, 14 review, 13 fail, 16
  untraced, 40 of 63 printed found. The other sets are unchanged: tuned
  21/10/7/0; Moab 15/4/8/4; Death Valley 5/14/4/3; New Jersey and New York
  9/15/4/5.
- The release hasn't been rebuilt since the Smokies came in: it would gain
  their passes and reviews (20 records, less any without a unit).

Next, on the Smokies, by sections (SMOKIES_BASELINE.md has the diagnoses):

1. PP 587 (4): one section per scale; three-tick scales with SEA LEVEL in
   them; then its bends.
2. PP 349-B's lines (5 fails, F, and I read as H).
3. PP 349-D (11 at map scale): a plate's own scale, and which plate a
   section's map is on.
4. Folio strips in pieces (Knoxville C, Nantahala D; three false records).
5. PP 349-C's 20 sections at 30° to the page. The hardest; last.

Small things found on the way, not done: `bsgx inspect` fails with
KeyError 'trace_method'; a reply whose first JSON is broken and second is
right parses to nothing (one of 562); SIM 3542's faults are over-counted;
blank paper inside a frame becomes a polygon with no unit.

### 2026-12-08: getting ready to be public; a census of what is out there

Blake wants the repository public, with examples, before any state survey
is asked about its licence, and a count of what there is to work through.

- `README.md`: what this is, three examples (a born-digital map, a colour
  scan, a folio), the held-out yield, the access and licence rules, how to
  run it. `examples/` holds the three sections (printed image, check plot,
  JSON record), all USGS; `tools/examples.py` copies them from a release.
- Picking a folio example showed 31 of 46 strips released as mirror
  images. `folio.find_strips` now runs every strip from its printed left
  end. Full recheck: statuses unchanged (56 pass, 57 review, 36 fail, 28
  untraced), offsets change sign, named area moves on 19 strips with no
  net change (DATA_QUALITY.md).
- Release rebuilt at 608a440 with the Smokies in: 80 public sections from
  24 USGS sources (33 pass, 47 review); local build 113 from 44. Four
  sections held out for no unit. `release.rgb_text` no longer fails on a
  legend swatch with no colour (SIM 2997 A).
- `tools/census.py`: every map in NGMDB's MapView catalogue (29,019), the
  sheet listing of each one at 1:250,000 or more detailed, and from those
  `CENSUS.md` (maps with cross sections by state, owner, series, decade and
  scale) and a worklist per state in `census/`. `sources/unavailable.json`
  lists the maps we looked for and found no usable open file of; the
  census prints them as the list to download by hand.
- NGMDB's list can't be paged through (LESSONS.md). `ngmdb.maps_in_bbox`
  rereads until it has as many maps as NGMDB counts. Areas reinventoried:
  Moab 120 maps (34 with sections, were 114 and 31), New Jersey Highlands
  154 (84, were 139 and 76), Smokies 61 (24, unchanged), Adirondack 61,
  Catskill 59. The held-out sets stay as frozen.

Not done: the repository has no remote and nothing is pushed; that is
Blake's to do. The `file` column of the worklists says `not checked` for
every map outside the areas already worked: nobody has looked for an open
download of those yet.

### 2026-12-08 (later): first reviews; the whole map on the review page

Blake reviewed some sections. His findings: placement is good where it
works; lines that change course are hard for the pipeline to pick up; when
a line is wrong the page showed only the part of the plate round that wrong
line, so the right one could not be found (PP 349-B C); and the unit
polygons are the weak part even on sections that pass.

- `reviewui.overlay` lays the whole map over the base map, in tiles of up
  to 2,048 px at 150 px/in, each placed by its own four corners. A section
  with no line, or one whose line a reviewer drew, has no georeference of
  its own and borrows a sister section's on the same map (the page says
  whose). The map opens on the line; "Whole map" zooms out; a link opens
  the whole map as printed. A running server has to be restarted to serve
  it.
- Macrostrat has no vectorizing to borrow: its API repository reads maps
  that are already vector, and its ingestion takes surveys' GIS files. Its
  maps along a section's line are a coarser map than the section's own
  (Crown Point: the 1:250,000 state map). The lead worth following is
  closer to home: the map on the same plate shows which unit is at the
  surface at every point of the line, in the same colours, so the map can
  check and name a section's top polygons the way 3DEP checks its surface.
  Not started.

### 2026-12-08 (later still): what exists for vectorizing below the surface

Blake: the map-along-the-line check is welcome as another check, but the
real problem is the geology below the surface. Looked at Macrostrat's
GitHub and at what else is published.

- Macrostrat (`UW-Macrostrat/macrostrat`) ingests vector GIS files only;
  nothing in the organisation vectorizes a raster.
- `Mapboard/topology-manager` (Apache-2.0) builds polygons from linework:
  lines are noded into a topology and every face is a polygon, named by an
  area-weighted vote. `Mapboard-Platform` has a cross-section module on
  the same model (one project so far). The idea carries without the
  PostGIS dependency: `shapely.node` and `polygonize`.
- The CriticalMAAS map extractors work on map faces and are prompted by a
  legend swatch. Only LOAM (USC, MIT) has both a licence and downloadable
  weights (median F1 0.81 on maps). UIUC's (0.91) and DIGMAPPER's weights
  are not published. USGS's training set is CC0, 28 GB, map faces.
- Nothing open vectorizes printed cross sections. A QGIS plugin
  (CrossSectionDigitizer, BSD-3) digitizes them by hand.
- What we have that nobody else does: 25 sections on born-digital plates
  whose polygons and linework are the publisher's own (1,326 polygons, 10
  maps). They are ground truth for the scan path, and training data for a
  contact-line model.

Proposed order, not started: (1) a benchmark: render the 25 vector
sections as images, run the scan path on them, score its polygons against
the publisher's; (2) line-first polygons (contacts, faults, surface and
frame as lines, noded, every face a polygon, colour and labels voting per
face) scored on it; (3) LOAM's masks as a vote; (4) a learned contact-line
model trained on the vector plates.

### 2026-12-08 (evening): a benchmark for polygons, and line-first

- `VECTORIZING.md` is the plan and the record for polygons below the
  surface. `tools/polygon_benchmark.py` scores a method against the
  publisher's own fills on 26 sections (920 true regions).
- Baseline, `regions.py`, scan-like pictures: 0.70 of the area recovered,
  52% of regions found, 2.1 pieces per true region, contact F1 0.73.
- Line-first, first version, in the benchmark tool only: 0.93 recovered,
  76% found, 1.1 pieces, contact F1 0.88. On real scans (I-2088 D, Pisgah
  S3) the same gain in kind; thin units are lost by it.

Next: thin units, by seeding basins between close lines or by adding
back the old method's small regions where line-first found nothing
(VECTORIZING.md has both); then into `regions.py` with a full recheck and
a section-by-section look before it replaces the old method.

### 2026-12-08 (night): line-first is the scan path

- Thin units: a thin bed now starts a basin of its own (small regions found
  42% to 48% on the benchmark). Two other ways were scored and dropped: a
  pass over pixels the wrong colour for their basin, and adding back the
  old method's small regions (VECTORIZING.md).
- `regions.segment_image` is line-first; `segment_image_colour` is the old
  method, kept as the benchmark's baseline and still used for folio strips.
  Benchmark through the pipeline's function: 0.93 of the area recovered
  (was 0.70), 77% of regions found (52%), 1.2 pieces per true region (2.1),
  contact F1 0.88 (0.73).
- Full recheck: no status changed. Scans and line drawings: named area
  73.6% to 81.0% on the 65 sections that moved, polygons 3,548 to 2,813.
  Folio strips gained nothing from line-first and broke into more pieces,
  so they stay on the old method; a second recheck confirmed them unchanged.
- All 52 maps, 177 records: 56 pass, 59 review, 35 fail, 27 untraced. The
  two that moved since the morning are Blake's line corrections (PP 413 D,
  PP 349-B B), not this change.

Next: rebuild the release; 300 dpi for thin units; folio hatching.


### 2026-12-08 (late night): the census is in

- `CENSUS.md` and `census/<state>.csv`, from every one of NGMDB's 29,019
  maps and the sheet listing of each of the 28,400 at 1:250,000 or more
  detailed: 9,454 maps carry a cross section (8,996 counting editions of
  one quadrangle once). 3,787 are USGS and 5,519 state surveys'.
- The balance turned over in the 1980s. USGS published 1,130 such maps in
  the 1960s and 31 so far in the 2020s; state surveys 318 and 716. Of the
  3,862 maps since 2000, 3,498 are state surveys'.
- 6,578 are at 1:24,000 or more detailed; 7,462 are bedrock maps.
- Most maps: Utah 660, Kentucky 564 (496 of them USGS quadrangle maps),
  New Mexico 534, California 474, Colorado 467, Nevada 456.
- The pipeline holds 60 sheets. The worklists' `file` column says `not
  checked` for nearly everything else.

So the licence question is most of the question: the modern, born-digital
maps the pipeline does best on are the state surveys'.

### 2026-12-08 (after the census): where the along-line offsets come from

"Fits best N m along the line" is the commonest reason a section is not a
pass: 57 of the 94 reviews and fails name it. Tested whether a map
misplaced by one shift explains its sections' offsets
(`tools/line_offsets.py`; it reads the records and asks 3DEP nothing).

- **One shift per map: no.** Fitted from all but one section and tried on
  the one left out, 29 predictions: 87 m rms as placed, 102 m after. Most
  maps can't be tested at all, because a map's sections run nearly parallel
  (across the strike; folio strips within 20° of each other), so only one
  part of a shift shows. I-2088 has three bearings (10°, 63°, 152°) and
  offsets of -20, -10 and -200 m: C's offset was its own.
- **The offsets belong to each section, and most are the line's length.**
  Of the 10 framed sections over the pass limit, 7 had a line longer or
  shorter than the drawing by at least 0.6 of the offset. A line from two
  letters runs past both ends of the drawing, and the drawing was stretched
  over all of it.
- **Fix: slide the drawing along its line.** `check._part_of_line` tried a
  shorter drawing at the line's two ends, for drawings 85% to 97% of the
  line. It now slides the drawing at its own length in 10 m steps, up to
  99%, and takes the best place by the rule it had (a higher correlation
  and an RMSE a fifth lower than over the whole line). Full recheck, 177
  sections: two moved, none for the worse. I-2088 C is a pass (r 0.995 to
  0.997, RMSE 62 to 50 ft, -210 m to +10 m; the drawing sits 280 m in on a
  line 380 m too long). PP 454-J C is still a review (r 0.932 to 0.936,
  -210 m to -10 m). SIM-3151 C is where it was. With I-2088 C placed,
  the shift test reads 79 m as placed and 70 m after: still nothing to
  gain from a shift.
- **A tie goes to the printed scale** (Blake, the same day). The drawing's
  scale is printed and the line's ends are a reading, so the rule is now
  "no worse", not "better": the drawing is laid at its own length if r is
  at most 0.005 lower and RMSE at most 5% higher than stretched
  (`PART_OF_LINE_TIE`). Full recheck: 12 sections moved, one status. PP
  287 A is a pass (r 0.974 to 0.973, RMSE 43 to 45 ft, +120 m to -10 m);
  its drawn surface is stepped and its hills between 4.5 and 6 km don't
  sit on the ground's, so it is a pass by the numbers that wants a look.
  Bulletin 1181-L B comes in from +270 m to +170 m (limit 156), PP 287 B
  from +140 m to 0, M-169 B from -70 m to -40 m, OF-14-14 A from +40 m to
  +10 m with RMSE 124 to 104 ft. No pass was lost. Five that fit worse at
  their own length stay stretched (PP 349-B D, GM 202-NE A, GM 201-SW E,
  PP 237 A, SIM 2997 A). Three fails with no fit to speak of were also
  "laid along the start" (Bulletin 1181-L E, Bulletin 908 A, PP 349-D B):
  a tie between two bad fits means nothing. The place found must now
  itself reach the review correlation (0.85); a third recheck put those
  three back exactly as they were and moved nothing else. Twelve sections
  are laid along part of their line.
  58 pass, 57 review, 35 fail, 27 untraced.
- **Not done: lines shorter than the drawing** (M-171 B, PP 413 B). They
  need 3DEP past the line's ends.
- **The offset is soft where the section sits high or low.** The search
  takes the least RMSE with the constant height difference left in, so
  height trades for distance on a slope: with it taken out, 37 of 150
  offsets move 50 m or more. Choosing the offset that way changes five
  verdicts, three of them from pass to review, so it is not a fix. On
  folio strips and PP 413 the offset is known to 100 to 300 m either way.

The release has not been rebuilt: `DATA_QUALITY.md` and `README.md` still
give I-2088 C as a review. A running `bsgx review` has to be restarted.

Of the 57 reviews now, 23 name an offset along the line, 25 low relief
and 15 a constant height offset. Next: the map checks the section (VECTORIZING.md),
which is the check that works on flat ground.

### 2026-12-08 (afternoon): the map checks the section, as a measurement

The map on a plate shows which unit is at the surface along a section's
line, in the section's own inks. `mapmatch.py` compares the colours along
the line on the map with the colours along the section's top, and finds
where along the line they match best. It is on the page alone: it needs no
elevation, and says nothing of the georeference or the heights.

- **First look, on the records** (72 framed sections, 45 strips). On a
  born-digital plate the match has a sharp minimum where the section was
  placed (SIM 3491 C: the difference is 7 in place and 45 at the end of
  the search). Scans vary; folio strips match in place more often than
  chance but shallowly.
- **A folio strip covers one side of its line only.** The line is the
  strip's upper cut edge and the map is whole up to it on the other side
  (Asheville S2: the yellow bands and the green dike on the map stand
  over the same units in the strip). The map is sampled there, 0.02 to
  0.09 in out, against the strip as printed just under its surface.
- **Built in.** `check` writes `map_match` in every placed section's
  record: the best offset, how clear the minimum is (`clearness`: how much
  better the best place is than the worst, as a share), how much colour
  the map has along the line (`map_spread`). Framed sections: both sides
  of the line, 0.035 to 0.11 in out, the nearer side at each point,
  against the section's polygons. Strips: the strip as printed, with the
  polygons' answer beside it. No verdict uses it. `tools/map_match.py`
  prints the table; `tools/recheck.py` reports a map offset that moves.
- **Full recheck:** 136 of 177 records gained the measurement and nothing
  else moved. 58 pass, 57 review, 35 fail, 27 untraced.

Pass and review sections, the map's best place against the pass limit
(2.5 mm of map); "clear" is a clearness of 0.25 or more on a map with
colour:

| | Measured | In place | Clear | Clear and in place |
|---|---|---|---|---|
| Born-digital | 21 | 21 | 16 | 16 |
| Scans and mixed | 50 | 30 | 18 | 14 |
| Folio strips, as printed | 41 | 28 | 3 | 3 |
| Folio strips, by polygons | 41 | 19 | | |

- **It tells a real offset from a soft one.** It agrees with 3DEP that
  M-171 B (+220 m against +180) and PP 349-B D (+230 against +160) are
  off. It says SIM-3151 B (-50 m; 3DEP -200) and Knoxville S7 and S8 (+40
  and -20 m; 3DEP +320 and -680) are in place: those are sections sitting
  high, where 3DEP's offset trades height for distance.
- **Reviews:** 54 measured, 14 clear, 11 clear and in place (Bulletin
  1181-L A, B and D; Knoxville S7 and S8; PP 287 B; PP 454-J A and C;
  SIM-3151 B, C and E). Of the 25 held for low relief it is clear on two
  (Bulletin 1181-L A and D): 21 of the 25 are folio strips, whose curves
  are shallow.
- **Two to look at:** C-97-A B passes 3DEP at -60 m and the map says
  -500 m (a coal map with little colour); PP 349-A F is a review at -10 m
  and the map says +790 m.
- **Strip polygons lose what the strip shows:** 19 in place against 28.
  Part of that is the measure (a polygon's colour has its pattern's ink in
  it; the map sample leaves ink out), the rest the polygons. It is a
  number for folio polygons that needs no hand-traced truth.

What it can't see: a map without colour (the NCGS quads, OF-90-25); a
unit the map leaves white and the section colours (I-2088's basement and
all its cover); surficial deposits and water on the map over bedrock in
the section (SIM 3491 A's east half).

Not done: any use of it in a verdict (Blake's to decide, with these
numbers); naming a section's top polygons from the map; the section as
printed, not its polygons, for framed sections; pattern as well as colour
on strips; the measurement in the release (SPEC.md first).

### 2026-12-08 (later afternoon): names checked against colours and the map

Asked whether the map could name a section's top polygons. Measured first,
on the records:

- **Little at the surface is unnamed:** 7% of the surface on born-digital
  plates, 5% on mixed, 12% on scans. Labels stand over the surface and name
  what is there. The map's colour would name about a third of that.
- **The map's colour can't name what the polygon's own can't.** The map
  along the line is the section's own tint (that is what `map_match`
  measures) and both reach a name through the same legend. A new name has
  to come from the map's printed labels, and on a scan that means reading
  the map face. Not built.
- **The same vote checks names.** Where the map speaks it gives the
  polygon's own unit on 90% of the named surface on born-digital plates,
  83% on mixed, 74% on scans. Some of the rest are wrong names, each a
  label taken by a neighbour's region, and in each the polygon's own
  colour already says so: I-2201 B has a polygon named Qyf (alluvial fan)
  in exactly the Roberts Mountains Formation's purple; PP 454-J A has
  polygons named Ꞓcs in Oes's colour; MS-36 A a polygon named Tb in
  exactly IPPm's.

Built as a check, `namecheck.py`, written to every record as `name_check`.
It renames nothing.

- **By the polygon's own colour:** the share of named area whose fill is
  within 6 (CIELAB) of another unit's legend colour and 10 nearer to it
  than to its own.
- **By the map** (framed sections): the map's colour at each point of the
  line, taken to the nearest of the section's own units, votes for the
  polygon at the surface there. Asked about the whole legend the map
  disagreed all along Map 180, whose sections draw groups (Jgc) where the
  map shows formations (Jk).
- `tools/name_check.py` prints the list. Full recheck: no status, fit or
  polygon moved. 58 pass, 57 review, 35 fail, 27 untraced.

| | Sections with legend colours | Named area in another unit's colour | Sections at 5% or more | Map speaks for | Map agrees |
|---|---|---|---|---|---|
| Born-digital | 20 of 21 | 0.2% | 1 | 64% of named surface | 91% |
| Scans and mixed | 42 of 53 | 0.7% | 7 | 41% | 74% |
| Folio strips | 41 of 41 | 9.8% | 14 | | |

- **To look at:** Bulletin 1181-L B, C and D (51%, 48%, 97% of named area
  in another unit's colour: its names or its legend's colours are off),
  I-2201 A and B (7% and 19%; the map agrees on 56% and 28%), MS-36 A
  (14%), Bulletin 1181-L A (14%), I-2088 A (5%).
- **Folio strips' 9.8% is mostly the legend.** A folio legend's swatch
  colours are not its strips' colours (LESSONS.md), so on strips this
  measures the legend more than the names.
- A disagreement with the map is not always a wrong name: the map shows
  surficial deposits where the section shows bedrock (MS-36 A: the map
  says Qa over Tb and QTcd).

Two slips on the way. `namecheck` crashed on a legend with no colours
and stopped seven maps mid-recheck, which dropped their 16 sections from
the database until they were rechecked (all back, statuses as before).
And `tools/recheck.py` called those seven "vision usage limit hit": it
looked for the phrase anywhere in a log, and a traceback quotes the line
of code that prints it. It now looks for the message itself. No limit
was hit.

Not done: renaming a polygon its own colour contradicts (on a
born-digital plate an exact legend colour is the publisher's own word and
could simply win; Blake's to decide); reading the map's labels along the
line; the check in the release (SPEC.md first).

### 2026-12-08 (evening): on a born-digital plate a swatch's colour overrules a stray label

- MS-36 A is a born-digital plate whose section is read from pixels, so
  its regions are named by `regions.label_regions`, where a label inside a
  region won whatever the region's colour. Its Maroon Formation polygon
  held a basalt's label (Tb) and one of its Eagle Valley polygons a
  Quaternary one (Q).
- `label_regions(own_swatches=True)`, for plates of kind `vector`: where a
  region is within 6 (CIELAB) of a legend swatch, a label for a unit whose
  swatch is 10 or more further off is dropped as a neighbour's. The legend
  on such a plate is the publisher's own fills. Scans are as they were:
  their swatch colours are read off the scan, and `name_check` reports a
  contradiction without acting on it.
- Full recheck: one section moved. MS-36 A's two polygons are IPPm and
  IPe; 98% to 99% of its area named, 11 units to 10. No born-digital
  section now has named area in another unit's colour (MS-36 A had 14%),
  and the map agrees with its names on 78% of the surface it speaks for
  (62%); born-digital plates as a whole, 92% (91%).
- The polygon benchmark does not apply: it scores shapes, and
  `label_regions` only names them.

Next: rebuild the release (it predates I-2088 C and PP 287 A passing),
then `DATA_QUALITY.md`, `README.md` and the examples.

### 2026-12-08 (evening, later): release rebuilt

- Release at 2b8ca3e: 82 public sections from 24 USGS sources (35 pass,
  47 review; it was 33 and 49). The same 82 sections: I-2088 C and PP 287
  A are passes. Local build 115 from 44 (58 pass, 57 review). The four
  held out for having no unit are the same four.
- `DATA_QUALITY.md`: header counts and the per-section table remeasured.
  Nine rows moved, all from laying drawings along their lines at their
  own length (Bulletin 1181-L B and D, C-97-A C, I-2088 C, OF-90-25 B,
  PP 287 A and B, PP 454-J A and C). The numbered issues keep the
  measurements they were written with.
- `README.md`: the release's counts; the held-out yield's passes go from
  35 to 37 of 158 printed (23%), pass or review still 80.
  `FAILED_SECTIONS.md`: Moab is 16 pass and 3 review, New Jersey and New
  York 10 and 14. `examples/` refreshed: the three sections are as they
  were, with the new software version in their records.
- `map_match` and `name_check` are in the records under `out/`, not in
  the release: `SPEC.md` has no field for either yet.

Where to pick up. Decisions that are Blake's: whether a clear colour
match should count in a verdict (11 reviews are clear and in place by the
map, most of them held for a height offset the map can't speak to);
whether scans should rename on a contradicted colour as born-digital
plates now do; putting the two measurements in the release. To look at:
PP 287 A's plot (a pass by the numbers on a stepped surface), C-97-A B
and PP 349-A F (the map and 3DEP disagree), Bulletin 1181-L (names or
legend colours off on B, C and D). Still open from this morning's list:
300 dpi for thin units, folio hatching, the vision answer set, lines
shorter than their drawing, and the repository has no remote.

### 2026-12-08 (night): documents brought into step

- `SPEC.md` §10.1: `+part of line by elevation` now says what the code
  does (1% to 15% shorter, laid where it fits, no worse than stretched).
- `PLAN.md`: stage 5a in the pipeline table (the two checks from the
  page) and the own-length rule under the QA thresholds.
- `README.md`: the two checks in "How it works".
- `FAILED_SECTIONS.md`: counts for all 177 sections, the summary table
  (three sections moved on a reviewer's lines, two on the own-length
  rule), rows for Bulletin 908 B, M-169 B, OF-14-14 A and PP 413 D. Its
  diagnoses are still those of 2026-12-07; the fails of the New Jersey
  and New York and Smokies sets are in their baseline documents.
- `DATA_QUALITY.md` issue 8: 47 of 82 released sections are reviews.
- `CLAUDE.md`: recheck reports a map offset that moves and what "gone"
  means; working style is to commit each finished milestone and never
  push (Blake, 2026-12-08).

Known to be stale and left: `README.md`'s held-out "pass or review: 80"
could not be reproduced (the database gives 84 for those areas, three of
them on a reviewer's lines), so only its pass count was changed; the
baseline documents are records of first runs and are not updated.

### 2026-12-08 (night, the fifth and sixth sets): Ozarks and Leadville baseline

Blake asked whether held-out sets feed the pipeline. They do, as fixes in
the code, and a set stops being held out once it is worked on: none was
left untouched, and the day's rules were fitted to the 177 sections in
hand. So two new sets, frozen before any run.

- Four areas surveyed from the census; plates looked up through the
  Publications Warehouse's publication service (`pubs-services/publication/
  <id>` lists a report's plates) and each map's index page. Chosen: the
  Ozark National Scenic Riverways, Missouri (17 born-digital maps, low
  relief) and Leadville, Colorado (11 of 19 maps with a plate, an 1898
  folio to 2020). Frozen in 35d7dee; page sizes checked first; 8 Leadville
  maps to `sources/unavailable.json`.
- Baseline at e138979 (OZARKS_LEADVILLE_BASELINE.md): 44 of 62 printed
  sections found; 22 pass, 12 review, 7 fail, 3 untraced; 8 records that
  are not a printed section. Pass or review 55% of printed, against 6%,
  11%, 24% and 29% on the earlier sets' first runs. The Ozarks are easier
  than any of those.
- What it cost: 12 on a folio whose sections are framed drawings on their
  own sheets (Folio 48); 4 on two plates read as holding no section (PP
  956, SIM 3073); 6 found and not placed; 4 placed wrongly; 1 not found;
  and SIM 3451 did not finish, 74 minutes into a polygon union when the
  two-hour limit stopped the run.
- `map_match` on maps it was never fitted to: all six Ozark reviews have
  a clear colour match, five within 10 m of their place and one at +70 m
  (limit 60). On the one Ozark section 3DEP fails for its place along the
  line (I-2719 A, +320 m) the colours say +350 m.
- All 56 maps now: 229 records, 81 pass, 69 review, 49 fail, 30 untraced.
  `CENSUS.md` regenerated (Colorado 21 maps in the pipeline, Missouri 17).
  `README.md`'s yield table is over six sets: 114 of 220 printed pass or
  need review.

Not done: the release has not been rebuilt, so none of these sections is
in it; no plot but two was looked at (SIM 2979 A, a clean pass; I-2719 A,
a real section off along its line); the two extra Ozark records and PP
235's mine plates were not looked at.

Next, from the baseline: why SIM 3451 does not finish; framed sections on
a folio's own sheets; the two plates read as holding no section.

### 2026-12-08 (late): SIM 3451 finishes; a section of 42,406 polygons

- The first failure from the Ozarks and Leadville baseline. SIM 3451 was
  not hung: `lines.contacts_and_faults` merged every earlier polygon for
  each polygon, to find shared edges. With an index over the polygons it
  looks only at the earlier ones within reach. 74 minutes unfinished to
  2 min 42 s.
- Full recheck, 77 maps: no section moved. The lines of all 229 records
  were compared with a copy taken before the change, by count and length
  per type: all the same.
- SIM 3451 A passes (r 0.996, RMSE 49 ft at +50 m). 230 records: 82 pass,
  69 review, 49 fail, 30 untraced.
- It has 42,406 polygons. Some 41,000 are the marks of its fill patterns,
  drawn as tiny filled shapes; `_vector_fills` drops such shapes only when
  they are black (lettering, Map 180). Next.

### 2026-12-08 (late, later): pattern marks are not polygons

- SIM 3451 draws its fill patterns as tiny filled shapes: 41,000 of its
  one section's 42,406 "polygons", 37,000 of them in one grey and named
  Ygs. `_vector_fills` dropped such shapes only when they were black
  (lettering, Map 180).
- `section._without_pattern_marks`. A colour is a pattern's ink if it has
  fifty small fills (under 0.004 in² of paper) and either that many lie on
  a larger fill of another colour, or it has no larger fill at all (marks
  on a unit left white lie on nothing). Its small fills go.
- What it must not take, measured on the records before it was written:
  SIM 3491 B has 163 tiny fills, slivers the land surface cuts off its
  units, in the colours of units with large fills and lying on nothing;
  SIM 3400 has 21 small fills of one colour lying on their hosts, which
  are dikes. A rule by size and count alone would have taken the first.
- SIM 3451 A: 351 polygons, a 1.9 MB record (54 MB), 400 contacts
  (37,014); fit unchanged. Full recheck: nothing else moved. 230 records,
  82 pass, 69 review, 49 fail, 30 untraced.

Not done: SIM 3451 A's near-black block, 15% of its area, has no unit
(a dark unit, or a dark base under a pattern now gone: look at the plate).
The scan path has its own form of this (hatched bands, VECTORIZING.md).

Next from the baseline: the two plates read as holding no section (PP
956, SIM 3073); framed sections on a folio's own sheets (Folio 48).

### 2026-12-08 (late, last): sideways tick labels; a closer look; recheck covers every map

- **PP 956: elevations set sideways.** Its three sections were boxed by
  the locator and dropped for having no axis: the tick labels read up the
  scale. A located drawing's end strip is read again turned 90° each way
  when upright gives nothing. All three found: one pass, one review, one
  fail.
- **SIM 3073: passed over.** One section, an inch high on a 44 in sheet,
  is 45 px of the locator's tile. When no plate of a map gives a section
  the plates are looked at again at 90 dpi. Found, and a pass.
- **`tools/recheck.py` skipped maps with no section**, which are the maps
  a fix for finding sections is for. It now takes every map with a sheet
  fetched: 88, about 20 minutes.
- Full recheck: Bulletin 951 (Moab) gained two of its four sections, never
  found before, with no line; nothing else moved. 236 records: 84 pass, 70
  review, 50 fail, 32 untraced. The Ozarks and Leadville are at 38 of 62
  pass or review (34 at baseline).
- Seen and left: seven born-digital maps are classed `raster` because a
  raster base lies under their vector artwork (SIM 2979, 2980, 2997, 3073,
  3248, 3280, I-2801). They go through the pixel path and mostly pass, but
  the publisher's own polygons are not used. A change of class for them
  is its own milestone.

Next from the baseline: framed sections on a folio's own sheets (Folio
48, twelve sections); the sections found and not placed.

### 2026-12-08 (night, last): the Tenmile folio's ruled sections

- Folio 48 (1898) prints its twelve sections on two sheets in the map's
  frame with no map under them: each hangs from a ruled, lettered line down
  to a base ruled at 9,000 ft. The strip reader found six false strips.
- `folio.find_ruled_sections`: the frame by the size the map must be, the
  rules, each surface as the top of what stands on its base, across the
  page or up it. `ruled_datum_ft` reads the base's height (the reading most
  sections give); `set_ruled_datum` puts sea level that far under the
  drawing, so the strip code downstream runs unchanged.
- The rules are not where the sections run. `vtrace.margin_letters` has a
  vision model read the single letters in the map's four margins (24 found,
  12 calls); `folio.place_ruled` runs each section between its two.
- All twelve read and placed: 8 review, 4 fail (r 0.73 to 0.98). Records
  are lettered A to M, not S1 to S12. Full recheck, 88 maps: no other
  section moved; no other folio sheet is taken for a ruled one. 242
  records: 84 pass, 78 review, 48 fail, 32 untraced. The Ozarks and
  Leadville: 46 of 62 pass or review (34 at baseline).
- **A map shift the sections agree on.** Its east-west sections sit about
  +330 m along their lines and its north-south ones about +150 m: the map
  lies that far east and north of the ground, as an 1898 graticule on a
  pre-NAD27 datum would. This morning's test said one shift per map could
  not be read from sections because they run parallel; here they run two
  ways and it can. A correction fitted from a map's own sections, where it
  has two bearings and each agrees with itself, is the next thing to
  decide. It matters for every folio before 1927.

Not done: that shift; `SPEC.md` and the release call these sections
"folio strip on map face", which they are not; the surface carries small
spikes where a label touches it; the release is not rebuilt.


### 2026-12-09: could the pipeline be one model? `LEARNED_MODELS.md`

- A discussion, written down; no code changed and nothing was run.
- **Not one model.** There is nothing to train it on (25 sections with
  exact answers, 84 passing), image models are loose with coordinates, and
  the georeference is arithmetic. A learned proposer for the perception
  steps, geometry in code, 3DEP as the judge.
- **Where a model would help:** finding the drawings, finding the line,
  contacts and textures below the surface, lettering. The 3DEP check labels
  the first two for free and the records already keep what a label needs;
  polygon truth comes only from vector plates.
- **Order:** segmenting at 300 dpi on the benchmark (no model); more vector
  sections as truth, the seven born-digital maps classed `raster` first; a
  training set from the benchmark's renders; then a small contact-line
  model, kept if it beats contact F1 0.88 and the small regions found.
- **Training** fits this machine (M5 Pro, 24 GB) with PyTorch on MPS; rent
  for sweeps or a larger model. Start from scratch and from an ImageNet
  encoder and let the benchmark choose; not from a photo-trained edge
  detector.
- A weights file is derived from its plates: USGS or verified licences
  only.

Next: the 300 dpi run, after the items left open on 2026-12-08.

### 2026-12-09 (later): ruled sections named; release rebuilt with the Ozarks and Leadville in

- **Ruled folio sections are no longer called strips on a map face.**
  `SPEC.md` §10.1 has a `GeoreferenceMethod` of their own, `ruled folio
  section between margin letters`; `check` records the trace method
  `folio_ruled`. Full recheck, 88 maps: no section changed.
- **Release at 8b006b9: 125 public sections from 48 USGS sources** (57
  pass, 68 review; it was 82 from 24, 35 and 47). The 82 are as they were,
  row for row. The 43 new ones are the Ozarks and Leadville sets, 22 pass
  and 21 review, 8 of them the Tenmile folio's. Local build 162 from 71
  (84 pass, 78 review). Eight held out for having no unit, four of them
  new (I-2801 B, SIM-2980 A, SIM-3271 A and B). 29 state survey sections
  held back, as before.
- `DATA_QUALITY.md`: header counts, the per-section table, the held-out
  list and what the new rows' numbers say. `README.md`: the release's
  counts. `examples/` refreshed: the three sections are as they were.

Not done, from 2026-12-08: the map shift for folios before 1927 (the
Tenmile eight are released as reviews 90 to 300 m along their lines); the
spikes where a label touches a ruled section's surface. The new rows have
had no row-by-row look.

### 2026-12-09 (later still): what the Publications Warehouse has for the USGS maps

- **`tools/census.py files`.** For each of the 3,787 USGS maps with a
  section it asks the Publications Warehouse's open API for the map's
  record, by the id its series number gives (`gq1532`, `b1181L`,
  `ofr98123A`), and keeps the files the record lists. 3,767 records found,
  all but 2 tied to the map by the record's own link to NGMDB or by title.
  The worklists' `file` column says what was found and a new `open_files`
  column gives the addresses; `CENSUS.md` has the counts by series and a
  "plate listed" column by state.
- **1,614 list a plate file**: 1,444 in the record and 170 on an index
  page. 1,548 of them are outside the pipeline. Bulletins 273 of 290,
  Professional Papers 239 of 261, folios 148 of 148, Open-File Reports 377
  of 492, Scientific Investigations Maps 136 of 139.
- **The quadrangle maps are not there.** 1,181 of 1,308 GQ maps have one
  document under 1 MB, which is the envelope scan: all 21 files that small
  opened by hand were. 857 records list no file at all (I, MF and OM maps
  mostly). Those are NGMDB's download form, a person's work.
- No file was opened. Ten listed plates answered a HEAD request with 3 to
  27 MB (one index-page file with 0.1 MB). Whether a plate is the one with
  the section is for `fetch` and `inspect`.

Next: add listed plates to `sources/sheets.json` a state or a series at a
time and run them. Each is a new sheet to curate (page size looked at,
licence recorded), so how many at once is Blake's to say. The push and the
state surveys are Blake's.

### 2026-12-09 (afternoon): state by state, from Washington

- **Order** (Blake, 2026-12-09): new maps go in systematically, a state at
  a time starting with Washington, about five at once.
- **`tools/state.py`**: `area WA` copies the state's 247 maps with
  sections from census.db into the pipeline's database
  (`areas/washington.json`); `next WA` reads `census/WA.csv` from the top
  for USGS maps with a listed plate, newest edition only; `add WA` writes
  their `sources/sheets.json` entries with every listed PDF, fetches them
  and notes each page size. `states/WA.md` keeps what each batch found and
  cost.
- **Census**: a state read from a title no longer takes "Washington, D.C.",
  "Washington County, Maine" or "the Mount Washington quadrangle" for
  Washington, nor a river or a county for its state. 17 maps left
  Washington's list.
- **Batch 1**, five Bulletins of 1955 to 1964, 22 plates: 12 sections
  found, 1 pass (Bulletin 1131 B), 4 fail, 7 with no line. 86 MB, 11.9 min,
  784 vision calls. `states/WA.md` has a line on each. Four things seen
  and not fixed: two plates lettered alike are crossed (Bulletin 1131); a
  plain framed section is not found (Bulletin 1062); sections that bend
  (Bulletin 1053); a diagram with no line is given one (Bulletin 1119).
- 254 records: 85 pass, 78 review, 52 fail, 39 untraced. The release is
  not rebuilt (Bulletin 1131 B would be its 126th section).

### 2026-12-09 (afternoon, later): Washington newest first, batches 2 to 6

- **Blake, after batch 1:** the pace is fine; newest first within a state;
  the whole state is run before anything is fixed. `tools/state.py` sorts
  by year; `run WA --batches N` adds, checks and prints each batch's cost;
  `look <ids>` makes one picture of a batch's check plots and one of its
  plates. Text PDFs on an index page (pamphlet, readme) are left out, and
  a folio takes its areal and structure sheets.
- **Batch 2** (the last in worklist order; three Bulletins, a coal map, a
  folio): 15 found, 1 pass, 4 review, 9 fail, 1 with no line.
- **Batches 3 to 6** (twenty maps of 2000 to 2017, born-digital): 46
  sections found of 47 printed, **31 pass**, 7 review, 8 fail. 22 minutes
  and 394 vision calls for the twenty.
- Washington so far, 30 maps: 73 sections, 33 pass, 11 review, 21 fail, 8
  with no line. 315 records in all: 117 pass, 89 review, 69 fail, 40
  untraced.
- `states/WA.md` has every map and a "seen and not fixed" list of sixteen
  things, none acted on. The ones that cost most sections so far: lines
  followed as dark pixels on a 1:100,000 map (I-2660, five of nine), a
  height scale that is off (SIM-3181, four of five), and lines 500 to 800 m
  off on the old Bulletins.
- The release is not rebuilt.

### 2026-12-09 (evening): Washington's first run is done

- **All 73 USGS maps with a listed plate, fifteen batches, nothing fixed
  on the way.** 190 sections found: **71 pass, 29 review, 51 fail, 39 with
  no line.** Five maps gave no section. 1.3 GB fetched, about 7,200 vision
  calls, 3.6 hours of checking. `states/WA.md` has every map.
- **By age:** maps of 2000 to 2017, 34 pass of 49 found; 1980 to 1999, 23
  of 51; 1950 to 1979, 9 of 80; three folios, 5 of 10. Born-digital 34 of
  49, scans 37 of 141.
- **What the passes are worth.** The born-digital ones carry the
  publisher's polygons. Fourteen of the 1989 to 1997 Open-File quadrangles
  pass as a line and a surface with one polygon or a scatter of slivers
  under it: black-and-white line drawings, which the scan path has no way
  to divide.
- **What costs sections**, in the order they would repay fixing (from the
  27 entries of "seen and not fixed"):
  1. Same letters on several plates of one publication: Bulletin 1131 and
     1142-F, PP 489, 388-B and 806. A section should look for its line on
     its own plate first. About 25 records wrong or lost.
  2. Scanned 1:100,000 maps and lines followed as dark pixels: I-2660,
     I-1963, I-1661, I-1311. 10 of 14 lost.
  3. Height scales misread on born-digital plates: SIM-3181 (four of
     five), SIM-2901 B.
  4. No time limit on OCR and no retry on a dropped connection: one map
     with no record (I-589), one that needed a second run.
  5. Plain sections not found: Bulletin 1062, OF-91-147, OF-80-1174,
     MF-2161's two with no letters read.
  6. Old Bulletins and Professional Papers at 1:24,000 to 1:62,500: lines
     500 to 800 m off, lettering read as ground, sections that bend, mine
     plans. The long tail; 9 pass of 80.
- **Two checks failed**: I-589 on a hung Tesseract, stopped by hand after
  38 minutes; Folio 139 on a dropped connection, fine on a second run.
- 432 records: 155 pass, 107 review, 99 fail, 71 untraced.

Next, Blake's to choose: fix from that list and run Washington again
(`tools/recheck.py --area washington`, cached, about 20 minutes); or go on
to the next state first. The release is not rebuilt.

### 2026-12-09 (evening, later): release rebuilt with Washington in

- Release at 4190198: **221 public sections from 94 USGS sources, 126
  pass and 95 review** (it was 125 from 48, 57 and 68). The 125 are as
  they were, row for row. Washington adds 96: 69 pass, 27 review. Four of
  its sections are held out for having no unit (I-2660 C, G and I,
  SIM-2924 A); twelve held out in all. Local build 262 from 117.
- `DATA_QUALITY.md`: counts, the per-section table, the held-out list and
  what the Washington rows' numbers say (38 of 96 under 36% named; eight
  with one or two polygons). `README.md`: the release's counts.
  `examples/` refreshed.

### 2026-12-09 (late): first fixes from Washington; a core set for rechecks

- **OCR has a time limit.** A tile gets 180 s, then 60 s at half its size;
  if neither finishes its words are left out and the log says so
  (`raster._ocr_tile`). Ordinary tiles take 1 to 4 s. I-589, which held a
  run for 38 minutes, finishes: three sections read, none passing.
- **A dropped connection is tried again**, up to four times
  (`http.get_json`, `http.post_form_json`). It lost Folio 139's first
  check.
- **Lines on other plates.** A section does not take a line from a plate
  that has a section of the same letter of its own (Bulletin 1131's mine
  plan, PP 489's three plates). A line found on a plate with no map face
  around it, the section's own plate included, sends the section to look
  again without that plate (Bulletin 1142-F C, I-589 A and C).
- **What that bought: no section.** Full recheck of 160 maps, 34.5 min: no
  pass and no review moved; 15 sections went from no line to a fail, on a
  line found elsewhere that does not fit. The crossing was real, and behind
  it are two other things: section lengths misread (Bulletin 1131 A is
  measured at 15 km on a line of 11, so its line is not found on its own
  plate) and second plates that are maps of their own, which NGMDB's bounds
  for the whole publication do not fit (PP 489). The estimate of 25 records
  for this fix (2026-12-09, evening) was wrong.
- **A core set for rechecks** (Blake: the whole set can't be checked over
  and over as maps are added). `tools/recheck.py --core` checks 43 maps
  picked so that every way the pipeline reads a plate (69 of them: kind of
  plate, surface, line, map face, scale, age, series) has its two quickest
  maps with a pass or a review. 46 of the 155 passes are in it. 4.8 min,
  no section changed. `--core --ids …` adds the maps a change is aimed at.
  Every map is rechecked before a release is rebuilt. `CLAUDE.md` says so.
- 435 records: 155 pass, 107 review, 115 fail, 58 untraced. The release is
  as it was: nothing in it moved.

Next from Washington's list: section lengths misread (Bulletin 1131 A, and
whatever else measures long); scanned 1:100,000 maps; height scales on
born-digital plates (SIM-3181, SIM-2901 B); plain sections not found
(Bulletin 1062, OF-91-147, OF-80-1174, MF-2161).

### 2026-12-09 (night): vision calls were counted double

- Every vision-call figure given today was twice the truth. The files in
  `~/bsg-cross/cache/vision/` were counted, and each call leaves two: its
  reply and the image it was shown. Washington took about 3,600 calls, not
  7,200; batch 1 took 392, not 784; a born-digital map takes about 10 and
  an old publication about 65; the 88 maps before Washington had taken
  5,260, about 60 a map, not 120.
- `tools/state.py` counts replies now. `states/WA.md`, `LESSONS.md` and
  `LEARNED_MODELS.md` are corrected in place; the entries above in this
  log are left as written.
- **What the cache is.** 9,338 replies in 3.8 MB of JSON, and 9,338 images
  in 10.7 GB, 1.1 MB each. A reply is looked up by a hash of its image,
  prompt and model; the image is written for `claude -p` to read and is
  never read again. At that rate the 1,614 open USGS maps would leave
  about 100 GB of images.

### 2026-12-09 (night, later): the vision cache keeps replies only

- Blake: stop keeping the images and clear them out. `vision.ask_image`
  removes a call's image once its reply is cached, and keeps it only
  beside a reply that did not parse. 10,025 images deleted, one kept; the
  10,026 replies are untouched. The cache went from 10 GB to 67 MB.
- Not a change to any result, so made between Idaho's batches 4 and 5.
  Idaho's batch 1 has no count of vision calls: the images were being
  cleared while it ran, and the tool then still counted files.

### 2026-12-09 (night, last): the vision effort is pinned

- The pipeline's calls named a model (`sonnet`, which is
  `claude-sonnet-5-5` today) and no effort, so they ran at whatever the
  account's Claude Code settings said: high, with thinking on. Now
  `claude -p --effort high` (`BSGX_VISION_EFFORT`), recorded in each reply.
  Replies at high keep the cache key they had; another effort gets its own.
- Is the model the weak link? Asked again what it returned on plates where
  the pipeline found no section: on Bulletin 1062 it had boxed the section
  and read its A, and on OF-91-147 it returned four lettered boxes; the
  section reader lost both. On MF-2161, I-1947-C and I-1819 it boxed
  drawings and read no letter. By how the line was found, over every
  record: vision-read letters with a traced line, 76 pass and 47 review of
  178 scan sections; OCR letters alone 0 of 16; a line laid by its length
  1 of 24. A head-to-head with Opus on twenty maps is next (Blake).

### 2026-12-09 (night, very late): Sonnet against Opus, and against itself

- **Twenty maps**, in folders of their own (`~/bsg-cross-h2h`,
  `~/bsg-cross-h2h-sonnet`; the main records untouched): 17 that fail or
  have no line on Sonnet and 3 that pass, 53 sections. Same code, prompts
  and effort (high). Sonnet rerun from its cached replies matched its
  records exactly.
- **Opus is not better; it is different.** Pass 14 to 13, review 11 to 14,
  fail 21 to 23, no line 7 to 4. Status better on 7 sections and worse on
  5, over 8 maps. 896 calls, 32 minutes.
- **Sonnet asked afresh is mostly itself.** Status better on 2 and worse
  on 6, but five of the six are one map (WSP 1598), which lost all five
  lines on one answer that came back differently; otherwise three sections
  moved. 42 of 53 moved in some number.
- **Their mistakes are different ones.** Opus passes sections Sonnet fails
  both times (OF-93-391 A, r 0.47 and 0.44 against 0.99; GQ-1682 C;
  Bulletin 1142-F D) and fails ones Sonnet passes both times (PP 444 A and
  B, GQ-1682 B, OF-81-169 B). Taking, section by section, the best of the
  three askings gives 17 passes and 12 reviews against 14 and 11; the best
  of the two Sonnet askings gives 14 and 12. A second model adds; asking
  the same one again does not.
- **Nothing helped** the drawings boxed with no letter read (MF-2161,
  I-1947-C, I-1819) or the scanned 1:100,000 maps.
- Not done: any change. What it suggests, for Blake: where a section does
  not pass on Sonnet, ask Opus for the letters too and keep the line that
  fits the ground better, which 3DEP can tell. On this sample that is
  three more passes and two more reviews of 39 sections not passing, and
  no losses. The sample is small and was picked for its failures.

### 2026-12-09 (end of day): Idaho's first run is done

- **All 58 USGS maps with a listed plate, twelve batches, nothing fixed on
  the way** (the vision cache, the effort pin and the 45-minute limit in
  the recheck tool change no result). 170 sections found: **29 pass, 25
  review, 52 fail, 64 with no line.** Ten maps gave no section.
  `states/ID.md` has every map.
- **Run for failures on older maps** (Blake), and it gave them: 53 of the
  58 maps are from before 2000. By age: 2000 on, 2 pass of 11; 1980 to
  1999, 6 of 22; 1950 to 1979, 19 of 92; before 1950, 2 of 45.
- **What two states agree on**, counting sections:
  1. *No line found* is the largest loss on old publications: 64 in Idaho,
     33 in Washington. Whole publications give thirteen each (PP 238,
     Bulletin 969-F).
  2. *Same letters on several plates*: Bulletin 1153 (seventeen records
     for eight letters), Bulletin 1126, with Washington's five.
  3. *Drawings found and no letter read*, dropped without a record: the
     I-1947 series, Bulletin 955-C, with MF-2161.
  4. *Checks that do not end or cannot render*: Bulletin 944-C (97 min),
     PP 478 ("overly large image"), PP 152 (stopped at 45 min), with
     I-589.
  5. *Publications of many plates*: Bulletin 1055-H (47), OF-62-120 (12),
     PP 152 (12), with OF-75-625 (37).
  6. *Black-and-white line drawings with no body* and *scanned maps at
     1:62,500 and smaller*, as in Washington.
- **What does well**: a Bulletin that is one sheet with its sections under
  a quadrangle map (1141-K, 1217, 1205, 1081-F: 10 pass and 6 review of
  17).
- 605 records: 184 pass, 132 review, 167 fail, 122 untraced. 219 maps run.
  The release is not rebuilt (every map is rechecked first; 29 new passes
  and 25 reviews would come in). The core set is not picked again yet.

Next, Blake's to choose: fixes from the two states' lists; whether a
second model is asked where Sonnet's line does not pass; the next state.

### 2026-12-10: the review page shows the geology

Blake: before the two states' failures are fixed, a detailed review pass
over everything made so far, with a review page that can do more, as far
as editing the unit shapes. Planned in four steps; this is the first.

- **What the page did not do.** It judged a section's line and heights and
  never drew its polygons. A verdict was tied to the fit and the line's
  ends, so an accept said nothing about units. Three decisions so far, all
  lines drawn, no verdict.
- **Now: the polygons and lines over the drawing as printed** (`geology` in
  `reviewui.py`; no change to the pipeline or to any record). `check`'s
  mapping from the page to metres and feet is run backwards from the
  record, so a framed section is shown on its plate (turned as it was
  found) and a folio strip on its own strip straightened at 300 dpi. All
  481 sections with polygons place inside their drawings; 17 vector ones
  reach below their frame by up to half its height, which is the
  publisher's fills and not the mapping.
- On the picture: fill by unit, by legend colour, by the colour read, or
  outlines only; each polygon's unit, how it got it and its share of the
  area on hover; the units listed with their share; polygons whose name
  `name_check` doubts outlined in orange; faults in red. Scroll to zoom
  (sharper pieces of the plate are fetched closer in), hold V to see the
  drawing alone. A section's address is the page's with its key after `#`.
- **A second verdict, on the geology**, beside the one on the line
  (`geology` in a `reviews/decisions.json` entry; keys g and x). It is
  kept with the polygon count, the named share and the units, and stops
  counting when the count moves a tenth, the share three points, or any
  unit comes or goes. Not in the release and it holds nothing out: SPEC.md
  is unchanged until Blake says whether it should.
- **The list** sorts on either verdict and filters on the geology. Of the
  481 sections with polygons (316 pass or review): no unit named 50 (17);
  under 60% of area named 139 (76); a name in doubt 201 (140), 165 of them
  by the map along the line and 75 by colour.
- Seen on the first sections looked at, not fixed: PP 413 C has Qg over
  72% of its area, bedrock included; Bulletin 1053 A's largest polygon
  (63% of the named area checked) is named Ts in the colour the legend
  gives T.
- The core set rechecked: 0 of 123 sections changed, 4.9 min.

The steps after this, each its own milestone:

1. **Names.** Click a polygon and give it a legend unit, or mark it as not
   rock. Kept as a point on the drawing in page coordinates, which a new
   segmentation does not move; `check` gives the polygon under the point
   that name. Needs the whole legend in the record (only the units used
   are there now).
2. **Lines.** Retype a line as fault or contact, delete one, draw one, and
   build the polygons again from the lines. From then on that section's
   shapes are the reviewer's and `check` uses the saved set. SPEC.md first
   for how such a section says so.
3. **Vertices.** Drag, add and remove points on contacts.

Every scan section corrected by hand is also truth for
`tools/polygon_benchmark.py`, which has only rendered vector plates.

Next: Blake's review pass with the page as it is; what it finds decides
whether steps 2 and 3 are worth more than fixing the pipeline.

### 2026-12-10 (later): a reviewer names polygons

Blake can't review today; the first of the editing steps was built in the
meantime, with the recheck of every map and the release to follow it.

- **A name is a point on the drawing, in page points**, kept among an
  entry's corrections (`names`): which unit the rock there is, or that
  what is there is not rock. `check` gives the polygon under the point
  that name (`symbol_how` `reviewer`) or drops it, on framed sections and
  on folio strips, and writes to the record which points fell in no
  polygon (`reviewer_names`). The smallest polygon that holds the point
  takes it, since a unit that surrounds another is traced round the
  outside and covers it. A name does not pass to other polygons of the
  same colour; that is a choice to revisit once names exist.
- **Every record carries the map's whole legend** (`legend`), to pick a
  unit from; before, only the units a section used. A symbol the legend
  lacks can be typed.
- **In the page**: click a polygon and type its unit (key n), or press
  "name" beside a unit and click each polygon that is one; "strike what is
  not rock" works the same way. The reviewer's points are drawn on the
  section and a name can be taken off. Saving runs the check, as for a
  line. A geology verdict saved with new names is tied to the polygons
  once the check has put the names on, unless one fell in no polygon.
- SPEC.md first: `UnitAssignment` `named by a reviewer` (§10.2, §10.5).
- Tried on PP 413 C (a polygon named, one struck, a point off the drawing
  reported as missed) and Folio GF-86 S1 (a strip, whose points go
  through the strip's own frame), then taken off again. The core set
  rechecked with nothing saved: 0 of 127 sections changed but the two
  tried, back as they were. Records are otherwise the same, with `legend`
  added; those outside the core set get it at the recheck of every map.
- Not done: lines and vertices (steps 2 and 3 of the log above, now the
  next two); the legend itself can't be corrected in the page.

### 2026-12-10 (midday): every map rechecked; release rebuilt with Idaho in

- **All 219 maps rechecked** at 63526cc, 72 minutes five at a time. 20
  sections changed of 624, on two maps:
  - *PP 152*: its check is still stopped at 45 minutes, but with the
    vision replies cached it gets further: nineteen records where the
    Idaho run left thirteen (1 pass, 1 review, 9 fail, 8 with no line).
    The check did not finish, so its other sections are not read.
  - *OF-93-715 B* (Washington): a fail on a line laid by its length, now
    no line. Not from today's changes: the code as it was last night gives
    the same. Its last check was on 2026-12-09 at 15:12, before sections
    whose line is on a plate with no map were made to look again.
  No pass and no review moved. Three checks failed, all known: PP 152 and
  Bulletin 944-C at the limit, PP 478 on "overly large image".
- 624 records on 197 maps: 185 pass, 133 review, 175 fail, 131 untraced.
- **Release at 63526cc: 272 public sections from 119 USGS sources, 153
  pass and 119 review** (it was 221 from 94, 126 and 95). The 221 are as
  they were, row for row. Idaho adds 51: 27 pass, 24 review. Five more are
  held out for having no unit (OF-88-423 A, MR-72 A and C, OF-92-280 A,
  PP 152 D), seventeen in all. Local build 318 from 145.
- Two of Idaho's 51 are PP 152's F and J, from a check that was stopped.
  Each record is written when its own section is done, so they are whole;
  whether sections of a map that was not read to the end belong in a
  release is Blake's to say.
- **Core set picked again**: 48 maps (it was 43), 71 ways of reading a
  plate, about 6 minutes.
- Not brought up to date, on Blake's word that nothing is public yet:
  `README.md`'s counts, `DATA_QUALITY.md` and `examples/`.

Next: Blake's review pass, with names. Then the two states' failures (no
line found is the largest, 64 sections in Idaho and 33 in Washington) and
whether a second model is asked where Sonnet's line does not pass.

### 2026-12-10 (afternoon): Montana started; Blake's word on unfinished checks

- **Montana is running** (Blake: while he can decide but not look at
  sections): 62 USGS maps with a listed plate, 175 files; 6 from 2000 on,
  12 from 1980 to 1999, 31 from 1950 to 1979, 13 older. Two batches at a
  time, nothing fixed on the way; `states/MT.md` when batches are in.
- **Blake: sections of a map that was not read to the end are held out of
  the release.** Not built yet (no pipeline change while a state runs):
  `check` has to say when a map's check is complete, and `release` leave
  out the maps that don't say so. Until then the release folder still has
  PP 152's F and J.
- **Blake: very large documents need a process of their own.** What there
  is to go on: over Washington and Idaho, with every vision reply cached,
  eight maps take 62% of 268 minutes of checking; PP 152 and Bulletin
  944-C never finish and PP 478 fails on one plate too large to render.
- **Blake: whether a rejected geology holds a section out** waits until he
  has seen more results.
- **Washington and Idaho's failures counted**, 382 sections on 117 maps
  with a record (101 pass, 55 review, 120 fail, 106 with no line):
  - *No line, 106.* For 58 a line was found on a plate with no map face
    round it (18 of them on deposit maps at 1:12,000 and larger, 20 at
    1:24,000 to 1:31,680, 17 at 1:48,000 to 1:62,500); for 47 no line was
    found on any plate (27 at 1:48,000 to 1:62,500). 90 of the 106 are on
    publications before 1980.
  - *Fails, 120.* 104 fit only far along their line, and 8 of the 120
    have r 0.9 or better where they fit best: nearly every fail is a line
    in the wrong place, not heights misread. By how the line was found: a
    line laid by its length passes 1 time in 29; lines between letters
    read from OCR alone, 0 of 12; between letters read by the vision
    model, 49 fail of 130.
  - *Maps at 1:12,000 and larger*: 25 sections, 3 pass or review.
  - *Pass or review with two polygons or fewer*: 14 of 156.
- **Blake, later the same afternoon**: the approach to large documents is
  right (save plate by plate with the map marked complete at its end, a
  time limit for a plate and not a map, oversized plates rendered in
  pieces, plates with no map and no section left out before any vision
  call). And **a map that cannot be georeferenced is skipped, with a note
  of why**: that is the deposit and mine maps at 1:12,000 and larger with
  no graticule, and any other plate no face or label fit can place. Both
  wait for Montana to finish.

### 2026-12-10 (afternoon, later): Montana's first run is done

- **All 62 USGS maps with a listed plate, thirteen batches, nothing fixed
  on the way.** 206 records: **33 pass, 34 review, 67 fail, 72 with no
  line.** Eleven maps gave no section. No check failed or reached the
  limit. 1.4 GB, 190 minutes of checking, 3,525 vision calls.
  `states/MT.md` has every map.
- By age: 2000 on, 11 pass of 22; 1980 to 1999, 2 of 11; 1950 to 1979, 12
  of 127; before 1950, 8 of 46 (seven of the eight are folio strips at
  1:250,000).
- **What three states agree on**, counting sections:
  1. *A line found on a plate with no map face* is the largest single
     loss. WSP 1550's damsite plans give 28 of Montana's 72 with no line;
     Idaho had Bulletin 969-F and Washington Bulletin 1027-C. Blake's
     word today covers these: skipped, with a note of why.
  2. *A line laid by its length* is wrong: 12 fail and 2 review of 14 in
     Montana, after 1 pass in 29 in the other two.
  3. *Lines between letters read by OCR alone* fail: 9 of 9, after 12 of
     12.
  4. *Same letters on several plates*: PP 663-B (thirteen records, none
     right), PP 296, PP 292, Bulletin 1111-G, Bulletin 1026.
  5. *Publications of many plates*: PP 428, eighteen plates and most of a
     batch's 41 minutes and 779 vision calls, its sections all on the
     first.
  6. *Drawings found with no letter read*, dropped without a record, on
     six more publications.
- **New in Montana**:
  - *One sheet in two files is read twice*: SIM-3413's four sections give
    eight records, six of them pass or review. With PP 292's B on two
    plates, five sections would go to a release twice under one letter.
    The release has no such pair yet; it will when Montana goes in.
  - *A born-digital quadrangle with every section failing* (I-2773), two
    of them on lines read as strokes. Its sister I-2774 passes.
  - *Folio strips at 1:250,000* pass 400 to 600 m along their lines, and
    others are reviews at the end of the search or thousands of feet
    under the ground.
- 830 records on 248 maps: 218 pass, 167 review, 242 fail, 203 untraced.
  281 maps run. The release is not rebuilt and the core set not picked
  again; both wait for the fixes, which change what a release holds.

Next, in the order Blake agreed to on 2026-12-10: large documents and the
mark of a finished check; maps that cannot be georeferenced skipped with a
note; lines laid by length no longer laid; then whether a second model is
asked where Sonnet's line does not pass.

### 2026-12-10 (evening): large documents: the three checks that never ended, and a mark for a finished check

Blake's two decisions of the afternoon, and what the three stuck checks
turned out to be. Each was run alone with its stack written down every two
minutes before anything was changed.

- **Bulletin 944-C never ended because of one column.** A digit pass over
  plate 14, a patterned mine map, read 6,692 numbers, and 6,634 of them
  linked edge to edge into one "column" across the page; the axis fit is
  cubic in a column's length. A column of over 1,500 numbers is now cut
  into strips twice the column tolerance wide (`section._columns`);
  shorter ones are as they were. The check ends in 12 minutes: four
  sections, one a review (B, r 0.976).
- **PP 478 failed on plates too big to render.** Three of its plates are
  index maps at a fifth to two fifths of the paper's scale, laid out up to
  197 by 161 in so that they measure at that scale; a whole-page picture
  at 150 dpi is over the renderer's limit. The limit has an error of its
  own (`raster.TooLarge`); legend boxes are not looked for on such a plate
  and no map face in its pixels, each with a line in the log. The check
  ends in 21 minutes: fifteen records, two reviews, seven fails, six with
  no line.
- **PP 152 was never stuck.** Alone and with its vision replies cached it
  ends in 27 minutes: 37 records, one pass, two reviews. Its time is its
  size: some 38 sections each looked for on twelve plates by several
  methods, one of the plates laid out at 45 by 97 in. Nothing was changed
  for it.
- **A map's check says when it has finished** (`checks` in the database).
  A check that is stopped leaves the row unfinished and its sections in
  place; `release` holds every section of such a map out and lists them
  (`SkippedUnfinishedSections`; SPEC.md §9), and `bsgx status` lists the
  maps. A map checked before today has no row and is let through until the
  recheck of every map gives it one. 53 maps have one now.
- **A map that cannot be georeferenced is skipped and says why.** Kept to
  publications of plans at 1:12,000 and larger whose section lines were
  all found on plates with no map face: WSP 1550 (28 sections) and
  Bulletin 1027-C (5) are skipped, their reason in `checks.note`, and
  keep no sections. At smaller scales a plate with no face is a failure
  to look into, and those sections stay as no line (my narrowing of
  Blake's word; it can be widened).
- The core set rechecked twice, after each change: 0 of 133 sections
  changed.
- 821 records on 248 maps: 218 pass, 170 review, 254 fail, 179 untraced.
- **Not done** of what was proposed for large documents: a time limit for
  a plate in place of one for a map (the three checks end without it);
  leaving out plates NGMDB does not tag as a map or a section before any
  vision call (PP 428: eighteen plates, 779 calls). NGMDB's per-sheet
  types are in the database, one entry a sheet in order; whether they
  line up with the plate files has not been counted.

Next: lines laid by their length no longer laid (1 pass, 2 reviews and 40
fails of 43 over three states); one sheet in two files read once; then
whether a second model is asked where Sonnet's line does not pass. The
release waits for those and a recheck of every map.

### 2026-12-10 (night): weak lines kept only where the ground agrees; one sheet in two files

- **A line laid by its length, or between two letters OCR read, is kept
  only if the ground confirms it** (`check.WEAK_LINES`): a pass, or a
  review with r 0.9 or better where it fits best. Otherwise the section is
  recorded with no line and says why. Over every map the first had been
  right 4 times in 61 and the second 0 times in 31. Not laying them at
  all, which is what was proposed, would have lost OF-96-537 A (a pass, r
  0.999) and two reviews with r over 0.96; this keeps them. 88 fails and
  one review (PP 414-F E, r 0.59 on 92 ft of relief, 370 m along) are now
  sections with no line.
- **Every section with no line says why** (`reasons` in its record; the
  review page shows it). Of 268 now: no line found on any plate 83, a
  line by length not confirmed 58, a line between OCR letters not
  confirmed 31, and 96 recorded before reasons were kept.
- **A sheet that comes in two files is read from both, and each section
  kept once, the reading the ground likes better** (`_one_record_a_sheet`).
  Two files are one sheet when their pages are one size and their text
  layers share 97% of their words: true copies share 99% or more (four
  pairs so far) and the nearest two different sheets 84%. SIM-3413 has its
  four passes and no second set.
  - Tried first and wrong: reading only the file with more linework. It
    kept SIM-3413's worse copy and lost SIM-3379 its three passes, whose
    lines are found on the other file. The recheck of the maps it was
    aimed at showed both before anything was committed.
- **The column limit of this evening's fix was too low.** At 1,500 numbers
  it left the core set alone and changed Bulletin 877, which is not in
  it: a column of 3,785 gives three axes fitted whole, in six minutes, and
  those three and five more in strips, which made its six sections five
  and its review a fail. The limit is 4,500 now, above every column that
  had been fitted to its end; Bulletin 944-C's 6,634 is still cut and its
  check still ends. Bulletin 877 is as it was this morning.
- Rechecked: the core set and the 52 maps the changes are aimed at, then
  the core set and the nine in question again after the corrections. No
  core section changed in either.
- 817 records on 248 maps: 216 pass, 167 review, 166 fail, 268 untraced.
- **Seen, not fixed**: PP 292 has a B that passes on one plate and a B
  that is a review on another, two sheets each lettered from A. A release
  would give both the id `ngmdb:4266:B`. How a release names two sections
  of one letter on one map is a change to SPEC.md and Blake's to say.
- A slow map outside these runs with a column over 4,500 numbers would
  read differently from before; the recheck of every map will show it.

Next: whether a second model is asked where Sonnet's line does not pass;
the recheck of every map, which also gives each its finished mark; the
release with Montana in.

### 2026-12-10 (late): every map rechecked; release rebuilt with Montana in

- **All 281 maps rechecked** at 3ca8696, in two halves of 40 minutes: 0
  sections changed of 817, no check failed, none reached the limit. Every
  map has its finished mark; two are skipped as not to be georeferenced.
  No slow map turned out to hold a column over the new limit.
- 817 records on 248 maps: 216 pass, 167 review, 166 fail, 268 untraced.
- **Release at f362df2: 334 public sections from 147 USGS sources, 182
  pass and 152 review** (it was 272 from 119, 153 and 119). The 272 are as
  they were, row for row. Montana adds 59, 29 pass and 30 review; Idaho
  three reviews, from the two checks that now end (PP 478's two, Bulletin
  944-C's one). Eighteen held out for having no unit (Folio 56 S9 the new
  one). Local build 381 from 173.
- **Held out, and new to a release: two sections that would share an id**
  (`SkippedLettersGivenTwice`): PP 292's two Bs, one a pass and one a
  review, on two plates each lettered from A. SPEC.md §15 has the open
  question; Blake's to say how such a pair is named.
- PP 152's sections are in: its check runs to its end now, so they are all
  the map has.
- **Core set picked again** with Montana in: 51 maps (it was 48), 73 ways
  of reading a plate, about 8 minutes.
- Still not brought up to date, on Blake's word that nothing is public
  yet: `README.md`'s counts, `DATA_QUALITY.md` and `examples/`.

Next, Blake's to choose: how two sections of one letter are named; whether
a second model is asked where Sonnet's line does not pass (three more
passes and two more reviews of 39 in the test of 2026-12-09); his review
pass, which can now name polygons; the next state.

### 2026-12-11: Blake's review pass, and what it asks of the page

Blake reviewed 13 sections (`reviews/decisions.json`, 6ae919f): 4 rejected,
2 accepted, 7 lines drawn, 58 polygons named on 8 sections, one geology
verdict (Bulletin 1142-F D, rejected). His notes, and what the records say:

- **Typed names don't reach the legend.** 51 of the 58 names match no
  symbol in the map's legend, so their units have no name, age or colour.
  8 of them are spelling: the legend has `pꞒpu`, `Ꞓf` and `PIPwu`, and a
  keyboard gives `pCpu`, `Cf` and `PPwu`. The other 43 are units the
  legend as read lacks: Bulletin 1142-A's legend has 4 units and none of
  the 5 Precambrian ones named; Bulletin 1153's lacks its Permian and
  Pennsylvanian. Across all records, 52 legend entries are map symbols
  (⊼, ▪, ⚒), not units.
- **The map overlay goes once a line is drawn.** A reviewer's line replaces
  the search for a line and the map face with it (`check.py`), so after
  the check the section has no georeference of its own. The page borrows
  a sister section's, and with none the overlay is gone: 7 of the 10
  sections with a drawn line have none now.
- **No georeference, no overlay.** 42 of 248 maps (97 sections) have no
  section with one. Blake wants to place such a map by hand, and later to
  look harder for where it is (a boring's location in the text).
- **The line's ends are always labelled A and A′** on the page's map.
- **Wanted in the page:** the check's progress in the terminal; a "still
  working" while a section loads slowly; the legend, to connect units to
  it and add the missing ones; a name carried to the rest of its unit; the
  lines and vertices of the plan of 2026-12-10 (steps 2 and 3).
- **Wanted of the pipeline:** labels that point to their unit on a leader
  line; sections drawn in black and white with pattern fills (Bulletin
  1142-F D), which the scan path divides by colour and so can't divide.

Proposed order, each its own milestone: the page's small fixes (terminal
log, still working, end letters, the overlay kept, `C` typed for `Ꞓ`); the
legend in the page, with units added and corrected per map, whose colour
then names the same unit's other polygons; a map placed by a reviewer,
applied by `check` as the map face; then lines and vertices. Leader lines
and pattern fills are pipeline work, weighed against the next state.

### 2026-12-11 (later): the review page's small fixes

The first of the order above, from Blake's notes.

- **The terminal says what the page does**: each section opened and how
  long it took, each try against 3DEP, each save, a picture of the plate
  that took over 2 s, errors with their traceback, and a check's own output
  line by line as it runs (it was in a log file only).
- **Slow things say they are still working**: the section loading (with
  why the first look at a map is slow), the ask to 3DEP, the printed map
  coming in piece by piece, the drawing under the polygons, and a check
  with its latest line.
- **The line's ends carry the section's letters** (D and D′), or L and R
  for a folio strip numbered S1, S2.
- **The printed map stays.** The review server keeps each map's
  georeference as it last saw it in the records
  (`~/bsg-cross/cache/review/georef/`, 211 maps), and remembers before it
  starts a check, so a drawn line no longer takes the map away. The five
  maps whose lines Blake drew had lost it already; each was checked once
  with the decisions set aside, remembered, and checked again with them
  (Bulletin 1026, 1027-M, 1027-P, 1042-N, 1142-A). Every reviewed section
  has its printed map again but Bulletin 908's: none of its three lines is
  found without Blake's, so it has never had one (milestone 3).
- **Typed symbols take the legend's spelling** (`units.typed_symbol`):
  `pCpu` is `pꞒpu`, `PPwu` is `PIPwu`, `Trdl` is `TRdl`, by the age glyphs
  as a keyboard gives them, then by case, and only where one legend symbol
  matches. The page shows the match as the symbol is typed and the
  reviewer can keep what they typed (`as_typed` on the name); it has
  buttons for the legend's letters a keyboard lacks (Ꞓ). `check` does the
  same for names saved before. 15 of Blake's 58 names are on a unit with a
  legend name now (7 before); the other 43 are units the legend lacks.
- Core set rechecked with the reviewed maps: 8 of 173 sections changed,
  11.3 min. Seven are the five maps above, against their run without the
  decisions. The eighth is not from this change: Bulletin 1081-F B, pass
  to review.
- **Seen, not fixed**: the page's check is of the one section saved
  (`--label`), and a plate's face is found for whichever section asks
  first, so one section alone can be georeferenced otherwise than in a run
  of the whole map. 1081-F B passed after Blake's save (graticule labels,
  1.8% off its size) and is a review in the whole run (pixel face, 0.6%),
  as in the release. A verdict given on such a reading is given on numbers
  the release doesn't have. Checking the whole map on save costs from
  seconds to 11 minutes (Bulletin 944-C).

Next: the legend in the page (milestone 2).

### 2026-12-11 (afternoon): the map's legend in the review page

The second of the order, from Blake's notes: a legend view to connect units
to, and a unit named once named again where it recurs.

- **The map's legend beside its plates.** A card under the geology lists
  the legend as read and as corrected (swatch, symbol, name, age, who read
  it), the units on the section that the legend lacks, each with "add it",
  and entries with no letter or number flagged as likely map symbols. The
  map's plates are shown beside it, to read the printed legend from (click
  to look closer).
- **A reviewer corrects the legend once for the map** (`maps` in
  `reviews/decisions.json`, `review.legend_corrections`): adds a unit
  (symbol, name, age, colour), corrects one, or drops one. A colour comes
  from the section's polygons of that unit, from a polygon clicked, or from
  the swatch clicked on the plate. A symbol typed in the name box that the
  legend lacks can be named and added in one go. Saving checks the whole
  map.
- **`check` lays the corrections over every legend it reads for the map**
  (`review.legend_with`): each plate's, the map's, a folio's. A corrected
  or added entry's `source` is `reviewer` (SPEC.md §10.2, §10.5:
  `LegendReader` `reviewer`), and keeps what it was read as, so the page
  can show a correction taken back before the next check. A unit given a
  colour names the map's polygons of that colour as a printed swatch does.
- **A reviewer's name goes to the section's polygons of the same colour**
  that had no unit or only one borrowed from another polygon's colour
  (`review.spread_names`; `UnitAssignment` `colour of a polygon named by a
  reviewer`): the publisher's exact colour on vector plates, on scans and
  strips the distance at which a region borrows a label, and only where no
  polygon named otherwise is as near. 18 polygons on six of Blake's eight
  named sections; Bulletin 1027-P A's named area 85% to 89%, Bulletin 1153
  B's 94% to 96%.
- Tried on Bulletin 1142-A through the page's server (pCb added with the
  colour of Blake's pCb polygons; the whole map checked; the unit in the
  record as the reviewer's), then taken off: `decisions.json` as it was.
  Its largest unnamed polygon (15% of the section) is a pale cream nowhere
  near any unit Blake named, and stays unnamed.
- Core set rechecked with the maps that have names: 2 of 167 sections
  changed, the two above, 10.8 min.
- Not done: the legend's position on the plate isn't known, so the page
  can't open the plate at it; Blake's 43 names of units the legend lacks
  wait for him to add those units (symbols such as `pCb` are his to spell).

Next: a map placed by a reviewer (milestone 3).

### 2026-12-11 (afternoon, later): a map placed by a reviewer

The third of the order, from Blake's note that a map with no georeference
still needs its overlay, placed by hand if need be. 42 of 248 maps (97
sections) have none.

- **In the page**, beside the line: "Place the map yourself" (or "by hand"
  where it has a georeference, to correct it). Pairs of points, each a
  place on one of the map's plates and the same place on the base map, three
  at least; a pair's end can be moved, and a quadrangle's corners can be
  given from its bounds (only where the bounds lie on the 7.5′ grid: an
  irregular map's bounds are a box round it, as Bulletin 908's are). From
  three pairs the plate is laid over the base map where their best affine
  fit puts it, with each point's distance from the fit and the RMS.
- **Kept on the map's entry** in `reviews/decisions.json` (`placement`,
  `review.map_placement`), beside its legend corrections. Saving checks the
  whole map.
- **`check` georeferences that plate by the points** (`review.placement_face`:
  the page's corners where the fit puts them, so the bilinear mapping is the
  affine one) in place of the search for its face, in NAD83, and the lines
  found on it carry `+map_placed` (SPEC.md §10.1, §10.5:
  `GeoreferenceMethod` `+map placed by a reviewer`). The page lays the
  printed map where the placement puts it, before and after the check.
  Folio strips are placed by their own sheets and not by this.
- **Tried on OF-98-03** with its own face corners given back as four
  points: the same fit to the foot (RMSE 30.4 ft at +40 m, r 1.000), as
  `stroke+map_placed`; then taken off, `decisions.json` as it was.
- Core set rechecked: 0 of 140 sections changed, 10.4 min.
- Not done: looking harder where nothing on the map places it (a boring's
  location in the text), Blake's follow-up to this.

Next: editing lines (milestone 4).

### 2026-12-11 (afternoon, last): a reviewer edits a section's lines

The fourth of the order: step 2 of the plan of 2026-12-10 ("lines"), and
Blake's "add missed contacts". Not as a saved set of shapes, as planned
then, but as edits applied on every run, as names are: a section whose
lines a reviewer edited still gains from what the pipeline learns.

- **In the page**, on a framed section: draw a contact or a fault (points
  along it, double-click to finish), delete a line, make a line a fault, or
  make a fault a contact. The edits are drawn over the section (dashed until
  saved, orange where they changed nothing at the last check) and listed
  beside it, each with "take off". They are saved with the section, which
  checks it. Not on folio strips yet: their polygons are made in another
  frame.
- **Kept among the section's corrections** (`shapes`, `review.corrections`),
  in page points, and applied by `check`:
  - before the polygons are named (`review.edit_shapes`): a drawn line
    divides every polygon it crosses (its ends carried on 4 pt, so a line
    stopping just short of a contact meets it), and a delete joins the two
    polygons nearest its point. The pieces are named as any polygon is.
  - after (`review.line_ops`): a drawn line is a line of its own type
    (`drawn by a reviewer`), an edge said to be a fault is one (`typed by a
    reviewer`), and a delete or a "contact" takes away the fault there.
    SPEC.md §10.4 and §10.5.
  - The record says which edits changed nothing (`reviewer_shapes`).
- **A name spreads less**: it no longer goes to polygons of its colour when
  a polygon of that colour has a printed label of another unit (two units of
  one colour).
- Tried on I-367 A through the page's server: a contact drawn across the
  section, a line deleted, an edge made a fault; all three made, the two
  lines in the record as the reviewer's, polygons 29 to 33; then taken off,
  29 again and `decisions.json` as it was.
- Core set rechecked with the maps that have names: 0 of 167 sections
  changed, 10.8 min.

Next: moving a line's points (milestone 5, step 3 of the plan).

### 2026-12-11 (evening): a reviewer moves a line's points

The fifth of the order: step 3 of the plan of 2026-12-10 ("vertices").

- **"Move a line"** among the page's line tools: click a line and its points
  become handles; drag one, click the line to add one, double-click one to
  take it off; Enter keeps it, Esc leaves it. A traced contact of hundreds
  of points is shown by at most 16 (Douglas-Peucker; a 400-point line came
  to 11, none more than 0.8 pt off it).
- **Nothing new is kept for it.** A line the reviewer drew is changed in
  place. One the pipeline found is kept as a delete where it was and a line
  drawn where it is (SPEC.md §10.5), which `check` already applies: the two
  units are joined and divided again along the new line.
- **A drawn line no longer shaves slivers**: where it would leave a piece of
  a polygon under a point wide on average, that polygon is left whole.
- Tried on I-367 A through the page's server: a 749 pt contact moved 6 pt at
  its middle, both edits made, the line in the record as the reviewer's;
  29 polygons to 30, because the move crossed the 3 pt unit beside it and
  pinched it in two, as it should. Then taken off, `decisions.json` as it
  was.
- Core set rechecked: 0 of 140 sections changed, 10.6 min.

Blake's review notes done here: 1 to 4 of the order (the page's fixes, the
legend, a map placed by hand, lines and their points). Left, and his to
weigh against the next state: labels that point to their unit on a leader
line; sections in black and white with pattern fills (Bulletin 1142-F D);
looking harder for where a map is when nothing on it places it; checking
the whole map on save, so a section isn't judged on a single-section
reading (1081-F B, 2026-12-11).

### 2026-12-11 (evening, later): nobody types Ꞓ

Blake: he doesn't know how to type the Cambrian C, and wouldn't expect
other reviewers to.

- **A unit's identity is its keyboard form** (`units.keyboard`: Ꞓ as C, Ŧ as
  TR), the ASCII the release's `MapUnit` already has. A typed symbol is
  matched to the legend by it, then with the Pennsylvanian IP as P, then
  with case ignored (`units.typed_symbol`); a legend correction finds its
  entry the same way, so a unit added as `pꞒb` takes the place of one read as
  `pCb`. Two reviewers typing a unit two ways get one unit.
- **A unit the legend lacks is printed as the map prints its ages**
  (`units.printed_symbol`): a Cambrian C as Ꞓ (`pCb` as `pꞒb`, `DC` as
  `DꞒ`; `Cz` is the Cenozoic), unless the map's legend writes Cambrian as a
  plain C and never as Ꞓ; with nothing to go by, Ꞓ, as USGS prints it.
  `check` does this for a reviewer's names, the page for names and for units
  added to the legend. SPEC.md §10.5.
- **P is asked**: Permian is P and Pennsylvanian IP, and a keyboard gives P
  for both. Where a symbol the legend lacks has a P among its age letters,
  the page offers each way to print it with the ages it says (`Pwl`
  Permian, `IPwl` Pennsylvanian; `PPwu` as `PIPwu` or `IPPwu`), in the name
  box, in "Add a unit" and on the units the legend lacks. Every way shown
  says its ages, so a `Trdl` meant as Triassic reads back as Tertiary.
- The glyph buttons are gone; "Add a unit" is a box to type in.
- Blake's 58 names: 15 on a legend unit as before, 23 more now printed as
  their maps print them (`pCrb` as `pꞒrb`, `Cw` as `Ꞓw`, `DC` as `DꞒ`). 20
  are left as typed until he adds their units: `Mb` and `Dj` (6), the P ones
  (12, his to say which age), `Trdl` (2, Triassic `TRdl` to be typed).
- Core set rechecked with the maps that have names: 0 of 167 sections
  changed, 10.5 min (the recheck counts units, not their spelling).

### 2026-12-11 (night): ready for a public repository; release v0.1.0

Blake: get the repository ready for a GitHub release. The answers: the
repository is `xsection-extractor`; the data goes up as a v0.1.0 release
asset; the baseline records move out of the root; Blake's name stays in the
documents.

- **Every map rechecked** at f72fc51: 1 of 817 sections changed, 84.6 min,
  no check failed or reached the limit. Bulletin 1081-F A went from 1 unit
  to 2 on a reviewer's name (`Mb`) added on the review page during the run,
  committed on its own (2880428). 817 records: 217 pass, 167 review, 165
  fail, 268 untraced; Bulletin 1042-A C moved from fail to pass on the line
  a reviewer drew for it.
- **Release at 2880428, built with nothing uncommitted: 334 public sections
  from 147 USGS sources, 183 pass and 151 review** (it was 334 from 147,
  182 and 152). Out: Bulletin 1142-F D, rejected by a reviewer. In:
  Bulletin 1042-A C, accepted. 1042-A B and C are the first sections with
  a `ReviewStatus` (`accepted`). Held out: 29 unverified, 18 with no unit,
  PP 292's two Bs. Local build 381 from 173 (216 pass, 165 review).
- **Brought up to date for the public**: `README.md` (release counts; the
  held-out table at 63 pass and 131 pass or review of 220 printed, which
  had said 62 and 126 since 2026-12-08; Montana among the states run; a
  "Get the data" section; how to set up the vision model; links to the
  documents), `DATA_QUALITY.md` (the per-section table and header
  remeasured, the held-out list, notes on the Idaho and Montana rows),
  `FAILED_SECTIONS.md` (counts; the Washington and Idaho rows, which
  predated the lines the ground did not confirm becoming no line) and
  `examples/` (only the commit in their records changed). Blake's own
  edits to the README's opening are kept.
- **The five baseline records are in `docs/baselines/`.** README and
  `FAILED_SECTIONS.md` point there; their mentions in this log are left as
  they were written.
- `CITATION.cff` (authors as in `LICENSE`), `pyproject.toml` with its
  README and the repository's URLs (github.com/blake365/xsection-extractor),
  `.env` ignored.
- **The release asset**: `~/bsg-cross/dist/xsection-extractor-data-v0.1.0.zip`
  (229 MB, 1,151 files and a short README with the licence and links;
  SHA-256 in the `.sha256` beside it) and the release notes,
  `~/bsg-cross/dist/RELEASE_NOTES-v0.1.0.md`.

Not done, and Blake's: creating the repository on GitHub, pushing, and
creating the v0.1.0 release with the zip. Still stale in the public
documents: the numbered issues of `DATA_QUALITY.md` and the diagnoses of
`FAILED_SECTIONS.md`, each dated where it was measured.

### 2026-12-11 (night, later): others can review; readings recorded; agents have their own guide

Blake asked whether someone else could join the review: they could only
work alone, with nothing kept of who decided what. Steps agreed: a reviewer
on every decision, a file a map, the readings shared, CONTRIBUTING.md.

- **Who decided** (`by`, beside `date`) on every decision, on the geology
  verdict and on a map's legend and placement: `BSGX_REVIEWER`, `bsgx review
  --reviewer`, else git's user.name; the page won't start without one and
  shows it. The 17 decisions there were are Blake's (`blake365`).
- **A file a map**: `reviews/decisions.json` is now `reviews/<ngmdb_id>.json`,
  13 files, the 17 decisions unchanged but for `by`. Two reviewers on two
  maps never touch one file. A save that changes nothing writes nothing; a
  map left with no decision loses its file. Tried through the page's
  server: a verdict saved as a test reviewer wrote `reviews/2349.json` with
  its name, and taking it off removed the file.
- **The readings a check used are listed.** What Tesseract and the model
  read is cached by what was read (`cache/ocr/`, `ocr_region/`, `vision/`),
  and another machine reads some sheets differently, which would leave a
  reviewer's verdicts stale here. A whole-map check now lists every cached
  reading it touched in `out/<ngmdb_id>/caches.json` (`caches.py`);
  `tools/caches.py export` packs those of the public-domain maps with their
  inventory rows, and `import` takes a pack in without replacing anything.
  `BSGX_VISION=cache` answers from cached replies only and asks nothing;
  records name the model whose reply they read (`vision.READER`), so a
  cached reply is recorded as `claude-cli:sonnet` as before. In a fresh
  `BSGX_HOME` with a two-map pack, the sheets fetched and Tesseract and
  `claude` off the PATH, Folio 147 and Bulletin 1081-F checked to records
  identical to these, field for field (macOS only).
- **No pack in v0.1.0** (Blake): the lists only exist for maps checked since,
  and a full recheck to make them all was started and stopped at five maps.
  The pack follows the next full recheck.
- **`sources/inventory.json`**: NGMDB's catalogue row of all 281 maps with a
  sheet. The state areas were filled from census.db, which nobody else has,
  so a clone could not check a state map; `fetch` now fills a missing row
  from the file, and on this machine adds new maps' rows to it. Tried in an
  empty `BSGX_HOME`: `fetch` then `check` on Folio 147 ran.
- **CONTRIBUTING.md**: reviewing a map from a fork, to a pull request with
  `reviews/` in it; what a reviewer needs without a pack (Tesseract, the
  Claude CLI on their own account) and with one.
- **AGENTS.md** is now a guide for coding agents working for a contributor:
  which rules hold for them, how to measure a change (fetch the core set,
  recheck before and after with the same vision setting, look at the
  plots), what a pull request carries. CLAUDE.md opens by sending any agent
  whose git user isn't `blake365` there first.
- **Rechecks only when a result can move** (Blake: they were being run too
  often): CLAUDE.md now asks for the core set only after a change to what
  is read, placed, measured or named, and a full recheck before a release
  only if such a change went in since the last. This change can't move a
  record, so it had none: the two maps above were checked under it, and of
  the five slowest maps, checked in full under it when the stopped recheck
  had begun them, the ones with sections in the local build of 2880428
  match it.

A hosted review page was talked through and left until a reviewer who won't
run the pipeline turns up: judging needs only records, images and a shared
store; the pipeline would stay here.

### 2026-12-11 (night, last): new README examples, drawn to show the geology

Blake: with 334 sections there are better examples to show, and they should
show the geology matching, not only the surface.

- **Picked from the release on the numbers, then by eye.** Ranked by fit,
  share named, units, faults and relief, and by how the units were named
  (a printed label or an exact swatch match over a colour guess); the best
  of each kind laid beside its print. Two strong ones on the numbers fell
  there: SIM-3151 A names the Ꞓb band at the Furnace Creek fault Oe (Ꞓb is
  not in its legend as read), and PP 726-C B fills the Arkansas Valley graben
  to the base of the section where the print has a thin band of fill.
- **The examples are now SIM-3191 C** (Fish Creek Reservoir, Idaho, 2012,
  vector: 15 units, all named by swatch, 13 faults, RMSE 20 m), **I-1362 A**
  (Moccasin Mountains, Montana, 1982, scan: 95% named from printed symbols,
  RMSE 12 m) and **Pisgah S3** as before. Crown Point A and I-2088 D are out.
- **I-1362 A has one misnamed block** (Kcl named Qls, a label on a thin
  strip not split from the shale under it). Blake chose to show it with the
  caption saying so and that this is what review is for; it is in
  DATA_QUALITY.md too.
- **`tools/examples.py` draws the extracted image from the released record**
  instead of copying the check plot: each polygon in the colour read off the
  drawing and labelled with its symbol where it fits, faults heavy, the
  3DEP surface over it, at the printed vertical exaggeration, and the units'
  names from the legend below (ages left out: legends read off scans often
  give a group's name in them). DejaVu lacks the Cambrian Ꞓ; STIX Two Text
  supplies it.

### 2026-12-11 (night): public

Blake pushed the repository to https://github.com/blake365/xsection-extractor
(public) and published release v0.1.0 with the data zip
(`xsection-extractor-data-v0.1.0.zip`, 229 MB, SHA-256 68c48841…, built at
2880428: 334 sections from 147 USGS maps). No readings pack in it. The
order Blake set on 2026-12-08, public with examples before any state survey
is asked about its terms, is now met.

### 2026-12-12: a pass needs its geology to pass

Blake: the definition of pass should take in the geologic units and the
legend, as part of the accuracy work, before the issues from Washington,
Idaho and Montana. A pass had said only that a section lies where its map
puts it and that its top is the ground; 33 of the 217 passes had no unit
named at all.

- **Two checks, one status** (`geology.py`; SPEC.md §10.3). The 3DEP
  verdict is kept as `qa.placement`; the geology is graded beside it
  (`qa.geology`) and `qa.status` is the two together: a pass is both, a
  placement pass with a geology that isn't is a review, otherwise the
  placement's.
- **The geology's grade**, from what can be measured without the answer:
  - *fail*: the legend read with fewer than 2 named units, or under 25% of
    the drawn area in a unit the legend names;
  - *review*: under 75% named (Blake chose 75 over 90: 9660 B is 46% paper
    white); over 10% in symbols the legend lacks; over 10% of the area the
    legend's colours can check in another unit's colour and far from its
    own; a body under less than 90% of the line;
  - a reviewer's geology verdict, while it holds, takes the grade's place.
  - Shares are by points on a grid given to the smallest polygon they fall
    in, as the release cuts them. The map's colour along the line is not
    used: it disagrees where the map shows surficial cover over the
    section's bedrock (99068 A).
- **Looked at before the colour test was used**: two passes it flags were
  wrong. 20802 C is one polygon labelled Till in the Flaxville's orange,
  under 1.5 km of a 6.4 km line; 4969 B's brown body is named granite and
  the legend's brown is pꞒm.
- **A geology that fails holds nothing out** (Blake): such a section is
  released as a review, its reasons in `QAGeologyNotes`. A section with no
  unit at all is still held out.
- **In the release**: `QAPlacementStatus`, `QAGeologyStatus`, `QANamedShare`,
  `QAGeologyNotes` on every section, `QAGeologyStatus` in the catalog and
  counts by it in the manifest. `release` grades again with each reviewer's
  word as it stands then. The review page lists each section's grade and
  says why it is not a pass; the fit table's "Status" is "Placement".
- **Rechecked**: the core set and the seven maps aimed at, 10.7 min. 36
  sections changed of 179, every one a pass to a review, and nothing else
  moved (fit, polygons, faults, offsets). The other 382 records were graded
  in place by the same function (`geology.regrade`), which gives the 167
  records `check` had just graded the same answer. Their full recheck comes
  before the next release.
- 817 records: **114 pass** (217), 270 review, 165 fail, 268 untraced.
- **A test build of the release**: the same 334 sections from 147 maps,
  **95 pass** and 239 review (183 and 151 in v0.1.0); geology 154 pass, 119
  review, 61 fail. v0.1.0 and README's numbers are by the surface alone;
  README says so.

By state, of the sections that pass or review:

| | Sections | Placement pass | Pass now | Geology fails | No legend | Under 25% named | Colour against name |
|---|---|---|---|---|---|---|---|
| Washington | 100 | 71 | 34 | 41 | 27 | 13 | 7 |
| Idaho | 60 | 31 | 8 | 14 | 2 | 12 | 9 |
| Montana | 62 | 31 | 16 | 4 | 0 | 5 | 11 |
| Earlier sets | 162 | 84 | 56 | 23 | 9 | 14 | 19 |

Next: the issues from Washington, Idaho and Montana, the geology's among
them. Washington's 27 with no legend read are the first look.

### 2026-12-12 (later): legends from the map's text; drawings read whole no longer pass

Washington's first issue under the new pass: 27 of its sections that pass
or review had no legend read (38 over all maps). All are scans, and on the
1989 to 1997 Open-File quadrangles the legend is not on the plates at all:
they carry the map and the sections, and the units are described in the
pamphlet the Publications Warehouse lists as the publication's document
(`report.pdf`). Looking at them showed a second thing: the drawings are not
divided. OF-92-336 B is one white region with a few lenses and Ta, Thd and
Tdi printed in it, so with a legend read the new grade would have passed it
whole.

- **A map's text** (`text` in `sources/sheets.json`): fetched to
  `sheets/<id>/text/` and the `texts` table, never among the sheets, which
  are searched for sections (a report's pages were taken for plates,
  OF-2001-438). 16 maps have one: every map with a section placed and
  checked, no legend, and a document listed. `tools/state.py add` now
  fetches a new map's document as its text, up to 40 MB, and an index
  page's pamphlet, which it used to delete.
- **Its description of map units** (`maptext.py`), read when no plate has a
  legend: found by its heading on a line of its own, to the heading that
  ends it, each page read by a vision model (`vision.DMU`). OF-94-591's
  gave 31 units; read as plates' text is (`units.read_text_legend`) it
  gave 14 and four words that begin a line. Ten of the 16 texts have one
  (15 to 74 units); the six older reports (WSP 1598, PP 349-A, PP 526-A,
  Bulletin 1181-G, OF-77-592, OF-83-599's is "of rock units" and is read)
  have prose and give nothing. `LegendReader` says `from the map's text`.
- **Drawings read whole are seen by the grade** (`geology.py`):
  - a polygon with two or more printed labels of another unit inside it
    doesn't count as named (`other_labels`, from `regions.label_regions`; a
    label counts only for the smallest region it lies in, as a lens's label
    is not printed in the unit around the lens);
  - one polygon of paper white over 90% of the drawing or more is for
    review, for drawings with no other label inside: OF-96-537 A is one
    white polygon named Qls under a 14 km line, and I-2719 B one named Or
    where the print divides Or, Og, Qa, QTg and Qt (looked at).
- **Rechecked**: the core set and the 16 maps with a text, 10.6 min. Apart
  from the two maps checked by hand before it, 3 sections changed of 170:
  OF-81-169 B and OF-97-04 A a pass to a review (one white region each,
  looked at), OF-91-314 A one unit more. Every text was read, and every
  black-and-white drawing among them is graded as not divided. The blank
  region test reads only the record, so every record was graded again in
  place: five more passes to reviews (I-2719 B, OF-89-431 A, OF-96-537 A,
  GM 193-NE A, GM 201-SE A). The labels inside polygons are only in the
  records of the maps rechecked; the full recheck before the next release
  gives them to the rest.
- 817 records: **107 pass**, 277 review, 165 fail, 268 untraced.

No section is named yet for any of this: the black-and-white drawings need
the scan path to divide a drawing along its drawn contacts, not by colour.
That is next (VECTORIZING.md is the plan and the benchmark for it); with
the legends now read, each such section should go from shapes to geology.

### 2026-12-12 (afternoon): line drawings divided along their contacts

The black-and-white drawings with their legends now read were still one
polygon each. Step 4 of `regions.region_labels` joins touching basins of
one colour, so that a unit cut by a fault is whole; on a line drawing every
basin is paper, and it joined each section across all its contacts.
VECTORIZING.md (step 3) has the scores and what was tried.

- **A line-drawing condition in the polygon benchmark** (`line_drawing`):
  each case with paper for its fills, the true contacts drawn in, its own
  dark marks kept, clean and scanned. Before: 0.14 recovered, 0 regions
  found, purity 33%.
- **On a line drawing (90% of the body without colour), colourless basins
  are not joined across a drawn line** (half the edge on, or within two
  pixels of, a line 20 darker than its surroundings), and regions under
  0.01 in² (a pattern's cells) join a neighbour. 0.74 recovered, 0.71
  scanned, purity 93 to 94%, 1.5 and 1.9 pieces a unit; the coloured
  conditions are as they were (0.95, 0.93, 0.94). Applied to every
  colourless basin it cost colour 0.03 (MS-38 B's grey basement split at
  each fault), so it is kept to line drawings.
- **Found on the scans, outside the benchmark**:
  - words taller than 0.2 in are not masked as text: Tesseract read
    OF-94-591 A's linework as a box 2 by 0.9 in and hid half its contacts;
  - a label printed in a region names it before labels from outside it
    (OF-92-336 A's Ta under Jumbo Peak was Qls, from two labels over a
    landslide too thin to be a region);
  - a label the model placed goes to the region it is printed in, not the
    first of the regions whose outlines enclose it.
- **Rechecked**: the core set and 35 maps aimed at, three times as the
  changes went in; the last run changed only line drawings' polygon
  counts. Over the three: the black-and-white sections from 1 to 5
  polygons to tens (OF-90-25 B, patterned end to end, 257); four of them
  now pass, with their units named: OF-93-297 D, OF-97-157 A and
  OF-92-336 A, each looked at against its print, and OF-89-309 B. On
  coloured maps only names moved, from the label rule: OF-81-581 B's body
  from Qo to Pzg and I-2267 A and B a Qls each to the unit printed there,
  better; Bulletin 1141-K D and OF-80-983 A wrong before and after (their
  true units' labels are not read). Map 169 B, white below its coloured
  top, has its deep blocks divided as printed and 65% named, from 96%
  named wrongly.
- 817 records: **111 pass**, 273 review, 165 fail, 268 untraced. Maps
  outside the core set and these 35 keep their old polygons until the full
  recheck before the next release.

Still to do on line drawings: patterned drawings (OF-90-25, Bulletin
1142-F) are a mesh of cells, hatching and stipple to be read as texture
(VECTORIZING.md, step 2 of the plan); units cut by drill holes and dashed
lines come out in pieces, each needing a label of its own.

### 2026-12-12 (evening): symbol fonts read; the map's own text not taken for a legend; every map rechecked

Looked for the next fix in the three states' lists. The same letters on
several plates is 118 records on 18 old publications, and turns out to be
several things (sections looked for on the wrong plate's map, detail maps
the publication's bounds don't fit, lines far along), each publication its
own; the 179 sections with no line on any plate are 75 maps of old scans,
a long tail. Born-digital maps were taken first instead, where a legend
read right names units by the publisher's own fills: 16 of their sections
that pass or review had a geology short of a pass.

- **Symbol fonts' stand-ins for age glyphs** (`units.decode`, `glyphs`).
  Only CGS aaaGeology's `&` and `_` were undone, so any legend entry with
  another stand-in failed the symbol test and was dropped without a word.
  Surveyed over every plate and checked against the ages the legends print
  beside them: Stravetica sets Ꞓ as `|` (I-2618 had lost all six of its
  Cambrian units, and with it I-2722, I-2749, I-2775, I-2802, I-2803 and
  SIM-3161); GeoAge sets Ŧ, IP, Mz and Pz as `^`, `*`, `}` and `|`;
  aaaGeology Ŧ as `^`. FGDCGeoAge's control characters differ from one
  PDF's subset to another's (`\x02` is Ꞓ on SIM-3151 and Ŧ on SIM-3170), so
  each page's are read from the ages its own legend gives (SIM-3170: Ŧ, T,
  IP, Ꞓ, Pz). Ŧ is now a symbol character. 45 maps use one of these fonts.
- **The map's own text is not taken for a legend entry's name**
  (`units._junk_name`): labelled boxes on a map face look like swatches,
  and the text beside them is strike and dip and other units' symbols
  (I-2660: Qgu "10 35 35 20 15 bc Ql 40 5"; a long one beat Qt's
  "Terrace deposits"). A name mostly of numbers, of the legend's symbols or
  "?", or nothing but an age, is not taken; of two real ones, one not led
  by other units' symbols. Tried first and not kept: keeping only swatches
  set in columns, which lost correlation charts' units (I-2592 nine,
  SIM-2860 twenty). Every plate's legend compared before and after: units
  gained on 30 plates, and the ones lost were junk (I-2592's seven were
  strike and dip; SIM-2860's names had run in from the next swatch, Du
  "Lodgepole Limestone").
- **Every map rechecked** (82 min, 281 maps, all finished): 123 sections
  changed of 817. Named area up on 42, down on 21; the six largest drops
  are sections that fail on placement, line drawings now in pieces. The
  Missouri maps' sections went from 26 to 35% named to 97 to 100%.
  - New passes: I-2722 A and SIM-3161 A (their Cambrian units), I-1509-A
    B, Bulletin 1205 D, PP 646-D A.
  - Passes to reviews: five by the undivided-polygon test, which now runs
    on every map (SIM-3170 A, 57% a white region named Jme with Kb and Kd
    printed in it; Bulletin 1111-G B, its orange body named Qt with two Qo
    in it; SIM-3413 C, Mr printed twice in Ms; Bulletin 1205 B; PP 235 G,
    10.2%, Cw with its member Cwl printed in it, the one a sub-unit), and
    MS-36 A, whose IPPm had been named "Lower Permian? PERMIAN?", now a
    symbol the legend lacks (its Maroon Formation is PIPm).
- 817 records: **110 pass**, 274 review, 165 fail, 268 untraced. Every
  record now has its labels inside polygons and the line-drawing
  segmentation, and every map its list of readings for the reviewers'
  pack (`tools/caches.py export`). The release is not rebuilt: v0.1.0 is
  still the public one, by the surface alone.

Next, Blake's to choose: rebuild the release with the new pass (v0.2.0,
README and DATA_QUALITY.md with it, and the readings pack); or more of the
states' list before it.

### 2026-12-12 (night): patterned drawings, a first pass

From Blake's open notes: black-and-white sections whose units are told by
pattern fail (Bulletin 1142-F). VECTORIZING.md (step 4) has the scores and
everything tried.

- **What is wrong with them.** Two things: every cell of a ruling or a
  brick was a region of its own (OF-90-25 B, 848 and then 257), and where
  a pattern's marks enclose nothing (stipple, crosses) the unit was one
  region with whatever paper lay beside it, the paper under a drawing that
  stops short of its base among it (1142-F D: one blank region over 92%).
- **A patterned condition in the polygon benchmark**: each true unit in
  one of ten patterns, clean and scanned. Before: 0.26 and 0.15 recovered.
- **Kept** (each scored first): a line drawing told by colour alone, so a
  scanned patterned one (blurred grey) goes the line-drawing path; pattern
  cells of one texture class joined (`_join_texture`); no name borrowed by
  colour on a line drawing (1142-F D's pꞒ units had borrowed Klg); paper
  below the drawing left out where no label is printed in it (`undrawn`).
  Patterned 0.36 and 0.30; plain line drawings find more small units (28%
  to 33%); colour as it was.
- **Not kept**: pixel texture classes, the best on patterned drawings
  (0.57 and 0.62, purity 89%), because nothing tried tells a patterned
  drawing from a plain one on real sheets (undrawn paper dilutes the one,
  contacts fill the other); a division of regions where their own ink
  starts or stops, which parted 1142-F D's paper from its patterns but
  cost plain drawings contact precision (81% to 70%) and made the patterned
  sections' names swing.
- **Rechecked**: the core set and 28 line-drawing and patterned maps, 12.2
  min. Against the full recheck of the afternoon, 33 sections' geology
  grades moved and no status: OF-90-25 A from 0% named to 52%, OF-89-309 C
  6% to 45%; on coloured maps only where paper lies below the drawing
  (PP 349-B 4 to 17% of a section left out, the print's frame running past
  the drawing). Map 169 A's 61% left out is a section frame on the
  stratigraphic column, an old misreading. 817 records: 110 pass, 274
  review, 165 fail, 268 untraced. Maps outside these get the changes at the
  next full recheck.

Next, Blake's suggestion: ask a model to say at the start whether a
section is coloured, patterned or a plain line drawing, and send patterned
ones to pixel texture classes. Candidates: Jev (TypeSafe AI, a
classification model with calibrated confidences, images up to 1568 px a
side, an API key needed) and the vision model already used; both tried on
about 20 sections of known kind before either is used.

### 2026-12-12 (night, later): a decision model says which sections are patterned (optional)

Blake: could a model say early whether a section is coloured, patterned or
black and white, Jev or the like? Jev (TypeSafe AI) and Cloudflare's Clef
return a choice with a probability for each option; Clef takes images of 16
megapixels, has open weights, and is in the account's Workers AI.

- **Tested first, on sections of known kind**, each sent as up to four
  pieces of about a megapixel, twice. Three ways (coloured, patterned,
  plain), 24 sections: clef-2 and clef 48 of 48 right and identical on the
  repeat (the true kind 0.80 to 0.99 and 0.71 to 0.98), clef-flash 46,
  clef-omni 30. About 1,400 input tokens a section ($0.0003).
- **In the pipeline, optional** (`classify.py`; `BSGX_CLASSIFIER`,
  `BSGX_CLASSIFIER_MODEL`, `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN`,
  which `wrangler` makes Wrangler's login; off without credentials): a
  scanned section clef-2 calls patterned at 0.8 or more is read by texture
  (`regions.texture_regions`, 0.54 and 0.61 on the benchmark's patterned
  drawings against 0.36 and 0.30), the rest as before. Answers cached under
  `cache/classify/`, packed for reviewers, in the record as
  `section.drawing`; such a section is `pattern segmentation` in a release
  (SPEC.md §10.1).
- **Patterned drawings are cut where their patterns stop** (in
  `texture_regions`): OF-90-25 B had a region of the paper below its
  drawing over 42% of it, named by a label printed in the band above, and
  passed on it. Under the lowest pattern in a column is paper; the lowest
  tenth of an inch is not searched (the base line was 1142-F D's lowest
  "pattern"), and a column patterned to its base keeps its depth.
- **Form lines asked apart.** In the core set three ways, clef-2 called
  eight form-line drawings patterned (the North Carolina quadrangles'
  foliation, three Washington Open-File sections), where by texture a unit
  came apart at every fold (GM 202-NE A, 93% of it with a symbol to 10%).
  Four ways on 32 sections: unit-patterned 0.82 to 0.97, form lines 0.13 to
  0.69 but OF-93-391 A (0.93, form lines with a brick band), plain and
  coloured 0.01 at most.
- **Rechecked with it on**: the core set and 29 drawing maps; read by
  texture now only Bulletin 1142-F A, B, D and E, OF-90-25 A and B and
  OF-93-391 A. Against the run without it, those sections' polygons and
  nothing else: no status moved. Bulletin 1142-F's names stay few, its
  legend read with six units; OF-90-25 A and B are reviews at 70% and 74%
  named. 817 records: 110 pass, 274 review, 165 fail, 268 untraced.
- Wrangler's login lapsed during the runs (38 calls refused, then every new
  call one run); it is renewed under a lock now and a refused call is tried
  once more, and the rest were asked again. The records here were made with
  the classifier on; a run without it reads those seven sections by their
  drawn lines again.

Next, Blake's to choose: a Cloudflare API token if the classifier is to be
on for every run and release; the other decisions it could take (plates
sorted, sections checked, review order, faults, labels on leaders, a
section's line among candidates), through one decision client and a test
file of known answers for each.

### 2026-12-12 (late night): the decision model checks that a frame is a section; one client for its uses

- **One decision client** (`classify.py`): a use is a question, a
  threshold and a file of cases with known answers
  (`sources/decisions/<use>.json`), tried by `tools/decisions.py` before it
  is switched on. `BSGX_CLASSIFIER_USES` picks the uses asked (`drawing`,
  `sections`; default both). Answers cached by images, question and model.
- **`sections`: is a frame found as a section one at all?** Asked of all
  706 framed sections (folio strips aside). Two are not: PP 344-D B, a
  piece of the map face its township grid made a scale for, and PP 1424-A
  B, a scale bar and a note under the explanation, between two sections'
  sea-level marks. Clef-2 put them at 0.003 and 0.08 a section; every other
  frame at 0.62 or more (the least sure PP 152 K, Bulletin 969-F's mine
  section D, OF-75-625 R with its wells). Under 0.25 a frame is dropped
  before its line is looked for, the log saying so; each kept section has
  the answer in its record (`section.figure`).
- **The wording decided it, not the threshold.** First asked without a
  blank-paper answer and without wells and drill holes among what a section
  shows, Clef called the scale bar a section (0.78) and two sections drawn
  with drill holes logs (OF-75-625 R 0.17, PP 526-A B 0.20): no threshold
  separated them. On the 23 cases now, false frames 0.00 to 0.08, sections
  0.64 to 0.99.
- **Two false frames, and two sections found behind them.** The frames
  the plan named for it (Map 169 A on its column, borehole logs) are now
  the section on the turned plate and sections with wells; only these two
  were false. Each had taken its letter from the real drawing: with them
  dropped, PP 1424-A B is its hydrogeologic section, from untraced to a
  review (r 0.86, 144 ft; 3% named), and PP 344-D B its coloured drawing in
  place of the map face (r 0.00 to 0.74, 3,404 ft to 384 ft, 7 units), still
  a placement fail: its top sits some 400 ft over the ground in the west.
- A first scan drew frames found on turned plates on the plates as
  printed, and four passes (Maps 181, 183, 240) looked like a column and a
  map face; drawn turned, all 16 are sections at 0.98 or more (LESSONS).
- Wrangler's token was refused at its expiry while Wrangler still had it
  current: a refused call now waits 90 s and asks once more, and if still
  refused the classifier asks nothing more that run.
- **Rechecked** (core set and 4339, 16507, Clef on): those two sections
  moved and nothing else (149 sections). 817 records: 110 pass, 275
  review, 165 fail, 267 untraced.

Next, Blake's to choose: plate sorting (what each plate of a publication
is, before any vision call: fewer calls on PP 428 and OF-75-625, plans with
no map recognised), then review order, faults, labels on leaders and a
section's line among candidates.

### 2026-12-12 (last): plates sorted by the decision model before anything is looked for on them

- **`plates`** (`classify.plate_kind`): two questions in one call (Clef is
  paid by the images, the second question cost 64 tokens): what a plate is
  (map, plan, sections, columns and logs, diagram, text) and whether a
  section is drawn on it. Not asked of folios. In the record as
  `plate.sorted`.
- **What `check` does with it:** a plate under 0.1 drawn is not given to
  the vision model to box sections on (the text layer and OCR are still
  read for them); a plate under 0.2 a map is not searched for any other
  plate's section's line (its own sections still look on it first; a plate
  a reviewer placed is always searched).
- **Cases** (`sources/decisions/plates.json`): 51 plates looked at, from
  OF-75-625, Bulletin 1055-H, PP 428, OF-62-120, PP 1424-A, Bulletins
  1027-C, 1131 and 1169 and WSP 1550. True maps 0.82 to 0.98 a map;
  sheets of sections, columns and diagrams 0.24 or less. Plans are the
  weak answer: called maps at 0.57 to 0.92 most of the time, so they are
  searched as before. Every plate with a section drawn 0.33 or more drawn.
- **All 771 plates:** 490 maps, 91 of sections, 85 columns, 82 plans, 16
  text, 7 diagrams. Outside the folios every plate a section was read from
  is 0.39 or more drawn, and every plate a passing or reviewed section's
  line lies on 0.53 or more a map (SeattleNW); the lines found on plates
  under 0.2 all fail. The 33 maps where nothing is found have plates under
  0.1 drawn only where nothing is printed: GQ booklet covers, a symbols
  page and text pages fetched in place of the plate, and maps with no
  section on them. 292 plates are not boxed now and 257 not searched for
  lines.
- **Wrangler's refusals explained:** the classifier ran `wrangler whoami`
  with CLOUDFLARE_API_TOKEN=wrangler in its environment, which Wrangler
  took for an API token, so it never renewed its login; calls failed from
  the token's expiry until a `wrangler` run from a plain shell renewed it.
  It runs without the variable now (LESSONS corrected).
- The section cases for the two false frames now carry their frames: the
  records they pointed at are the real sections since. PP 344-D's was the
  unlettered drawing between B and D, lettered B by the targeted read (not
  a piece of the map face, as the last entry says).
- **Rechecked** (core set and OF-75-625, Bulletin 1055-H, PP 428,
  OF-62-120, WSP 1550, Bulletins 1153, 1131 and 1181-G, PP 489 and 663-B, Clef
  on): no core section moved. The aimed maps, against the same maps with
  plates not sorted (`BSGX_CLASSIFIER_USES=drawing,sections`): one record,
  PP 428's mine section B on its sheet of mine maps, which with the plans
  left out of its search takes a line on the quadrangle map and fails
  (r 0.55) where it had none; held out either way.
- **Vision readings** (the readings each check used, `caches.json`):
  4,843 to 3,592 on those ten maps ($36 to $28 by the cache's prices),
  OF-75-625 1,568 to 1,152, Bulletin 1055-H 1,409 to 860, PP 428 482 to
  324; the core set 2,832 to 2,716 (one sheet with a map and its sections,
  mostly: nothing to skip).
- **Seen and not fixed** (the recheck's other 18 lines, on maps last
  rechecked before the patterned work and the drawing question): PP 428 D
  was a pass at 93% named and is a review at 18%. A grey-tone print, Clef
  calls it patterned at 0.80, as it does OF-90-25 A, truly patterned: no
  threshold tells them apart, and read by texture its lower part is cut as
  paper. The drawing question needs an answer for grey tones. The other
  lines (Bulletin 1055-H, 1153, PP 489, 663-B, 1181-G) are polygons and
  named shares moving both ways; the next full recheck brings them all in.
  817 records: 109 pass, 276 review, 166 fail, 266 untraced.

Next, Blake's to choose: grey tones in the drawing question (PP 428 D);
then review order, faults, labels on leaders and a section's line among
candidates; or a full recheck and the release.

### 2026-12-12 (later still): PP 428 D, a correction

The last entry has PP 428 D read by texture and its lower part cut as
paper. Neither is so: Clef puts it at 0.799 patterned, under the 0.8 it is
routed at, and the log says "drawing patterned" without "read by its
patterns". What cut 64% of it is the rule for undrawn paper (2026-12-12,
night), and it is right: D is drawn in stipple of several densities only
down to a shallow depth, and below that the frame is blank paper to its
base. Its pass at 93% named was mostly that paper named; 18% is what is
named of the drawing. A grey-tone answer in the drawing question would
change nothing, and is not made.

Read by texture (tried, with the threshold under 0.8 for one run), D is
seven blocks, 100% named, a third of it contradicted by colour, columns
running to the base; read as now, 58 slivers, 18% named. Neither reads its
stipple densities as units. That is a polygon problem (VECTORIZING.md),
seen on one section so far; how many others are drawn so is not known.

### 2026-12-12 (night, last): a section's line chosen by the decision model, tried; off unless asked for

- **`lines`** (`classify.is_line`, `check.clef_line`): where no method finds
  a section's line, the straight lines of its length on each map plate
  (within 15%, eight a plate) are shown to Clef one by one, marked by
  magenta guides along both sides, with close-ups of its two ends, and it
  is asked whether this is section A–A′'s line, lettered A and A′ at its
  ends. One at 0.9 or more, with no other line within 0.3 of it (the same
  line found twice counts once), is taken (`clef_line`, "line of section
  length chosen by a decision model" in a release), turned end for end by
  the ground and kept only where the ground confirms it, as a line found by
  its length is.
- **It knows a section's line when it sees one.** On 61 lines of known
  answer from 14 passing sections (`sources/decisions/lines.json`): true
  lines 0.68 to 0.99, eleven of fourteen at 0.9 or more; other straight
  lines of the same length 0.77 at most. The straight-line finder is the
  weaker half: it missed the true line on 7 of 12 maps tried.
- **It gained nothing.** Of 40 sections with no line, 9 had a candidate at
  0.9 or more. Rechecked (the core set and those 28 maps): it took five
  lines; the ground rejected three (PP 235 F r 0.96 but 450 m along,
  OF-76-527 B r 0.83, Bulletin 1181-B B r 0.52), OF-75-625 H's lay on a site
  plan with no map face, and OF-96-537 A's was the one line of its length,
  which the length rule takes anyway. Against the same maps with it off, no
  record moved; PP 152 took 32 minutes with it (the calls side by side)
  against 24 without, and past the recheck's 45 minutes one at a time.
- **What does keep those sections from a line**, in those maps' logs: of
  129 sections with none, 45 had a line found (by the vision model's
  letters or by Clef) on a plate with no map face to place it by, 43 a
  line the ground rejected, and 41 none at all. Choosing among lines can
  only reach the last, and only where the true line is among those found.
- So `lines` is built, tested and off: `BSGX_CLASSIFIER_USES` must name it
  (default `drawing,sections,plates`).
- `tools/recheck.py` keeps its list of what moved, and the records as they
  were, with the run's logs (`changes.txt`, `before.json`): a list cut
  short in the printout could not be had again.
- 817 records: 109 pass, 276 review, 166 fail, 266 untraced.

Next, Blake's to choose: placing the plates where lines are found and no
map face is (45 of the 129: mine and site plans, maps of irregular areas,
faces at an unexpected size), or why the ground rejects lines that look
right (PP 235 F, 450 m along at r 0.96); or the full recheck and the
release.

### 2026-12-13: why found lines go unplaced, measured

- **Reports fetched** for the 37 maps with sections whose line was found
  on plates with no map face: the 34 the Publications Warehouse lists
  (528 MB, public domain), as `text` in `sources/sheets.json`, the three
  over the 40 MB pamphlet limit too, since a report is read here for its
  wells and locations, not only its legend. Rechecked (the core set and
  the 37): three sections moved, Bulletin 863 D 51% to 65% named, PP 454-J
  C 92% to 83%, PP 287 A 55 to 81 polygons.
- **`check` keeps the lines it could not place**: a section with no line
  lists each line found on a plate with no map face round it, with the
  plate, its points and what found it (`unplaced_lines` in its record),
  for a reviewer and for placing it some other way.
- **`tools/faces.py`** says, for each such line, what its plate is, the
  face its map's bounds and scale call for, the scales printed on it, its
  graticule and township labels, the named features near it, and what the
  section's drawing and the report hold that could locate it; and asks the
  decision model whether the line is the section's at all.
- **102 sections on 33 maps.** For 42 the lines found are not theirs: a
  plate's edge, a legend column, a title, a scale bar, a drawn section's
  frame (PP 349-D S to U, OF-81-870 A, PP 1424-A G, OF-75-625 E and G);
  they need a line found, not a map face. The other 60, by the first plate
  with a line the decision model takes for theirs:
  - **17 on a plate at another scale than the map's**: PP 349-D's plate 5
    prints 1:2,400 and PP 388-B's 1:4,800 (detail and damsite maps under a
    1:62,500 and a 1:24,000 publication), Bulletin 1153's plate 3 1:48,000
    (1:24,000), PP 478's plate 4 re-laid at 0.23× to fit the publication's
    1:24,000 and grown to 197 x 161 in, too large to render.
  - **17 on a plate with graticule labels (4 to 11) and no face**: PP 478
    plates 2 and 5 (they print 1:62,500 as well as 1:24,000), PP 367 plate
    2 (its face called for at 139 x 157 in: NGMDB's bounds are the
    publication's, the plate a 12 x 20 in part of it), PP 489, OF-70-128,
    Bulletin 863.
  - **17 on plans** (WSP 1550 and Bulletin 969-F among the 37 have their
    own records), **9 on maps with no geographic labels read** (Bulletin
    1126, Bulletin 951, OF-84-693).
  - No plate had township and range labels and no graticule.
- **Anchors** (sections with): a report giving locations by township and
  section 56, by latitude and longitude 32; places named on the section's
  drawing 34; named features printed near its line 29; the section's
  letter in the report 11; wells or holes on the drawing 8.
- 817 records: 109 pass, 276 review, 166 fail, 266 untraced.

Next, Blake's to choose: each plate at its own scale and extent (the
scale it prints, and its own graticule labels rather than the
publication's bounds), for the 34 on plates at another scale or with
graticule labels; then anchors (named features, wells, the reports'
locations) for the 26 on plans and unlabelled maps; the 42 with no true
line are a matter of finding lines.

### 2026-12-13 (later): each plate at its own scale and extent

- **The label fit tries other scales** (`georef.graticule_fit`): besides
  the map's, the scales the plate prints and the standard ones
  (`STANDARD_SCALES`), each with the 4% test; minutes-only labels only at
  the map's scale and printed ones (at an unprinted 1:48,000 they made a
  fit across PP 478's two maps). A fit at another scale says so.
- **And holds the line** (`holds`): of the fits, one within whose labelled
  longitudes and latitudes the section's line lies is preferred. PP 478's
  plate 5 is two maps of one area side by side, labelled alike; the one
  with more labels was taken and none of the four lines on the other held.
- **A fit to each line where the plate's will not do** (`check`): a plate's
  face is kept for the next section on it; where it is a label fit that
  does not hold this line, or no face was found for another's, this line
  gets a fit of its own (PP 478's plates 2 and 3, Bulletin 1153's plate 3).
- **A plate at another scale must show the section drawn true there**: a
  line found at the section's length on the page is its line on the ground
  only if the section is drawn at the plate's scale too; it is taken where,
  read at that scale, the line is the section's length (15%) and the
  heights unexaggerated (10%), and the section takes that scale. Fits that
  would make sections 0.4 or 2.6 times exaggerated, or a line ten times
  its length, are turned down (PP 349-D V, PP 478 B on plate 5).
- **Label fits turned at most 1.5°** (was 3°): every fit placing a section
  was within 1.25°; SIM-2860's three wrong ones, chosen for holding their
  lines, were 2.71°.
- **Rechecked** (the core set and the 37 maps, four times as the rules
  above were found): against the start, PP 478 A and C on plate 3 from
  fails to reviews (A r 0.14 to 0.993, 1,381 ft to 63), PP 478 A on plate 2
  and Bulletin 1153 B and D from no line to reviews (r 0.91, 0.96, 0.97;
  1153 drawn at its plate's 1:48,000), SIM-2860 C and OF-70-128 A from no
  line to fails (OF-70-128 A drawn true at 1:48,000, its heights 1,000 to
  2,000 ft under the ground); no core section moved but SIM-2880's RMSE
  (37 to 35 ft).
- Of the 34 sections this was for, 5 have a line now; the rest are on
  plates whose labels make no fit (PP 367, PP 454-J, Bulletin 863), whose
  fit is another map's or at a scale the section is not drawn at true
  (PP 349-D V, PP 478 B), or that print no graticule (PP 349-D's 1:2,400
  plate, PP 388-B's damsite map): anchors' work.
- 817 records: 109 pass, 281 review, 166 fail, 261 untraced.

Next, Blake's to choose: anchors (named features, wells, the reports'
locations) for plans, unlabelled plates and the detail maps above; or the
full recheck and the release.

### 2026-12-13 (evening): every map rechecked

All 281 maps, every check to its end, 74 minutes, the decision model on
(plates, sections, drawing); the first full recheck since 2026-12-12's,
with the patterned drawings, the drawing question, section checking, plate
sorting, the reports fetched and the plates at their own scale in since.
44 of 817 sections moved (`cache/recheck/20261213-102236/changes.txt`):

- **Statuses**: Bulletin 1169 B and I-2660 E pass to review, the paper
  under their drawings left out (each is coloured in a band below its
  surface, blank to the frame's base; the old named share counted the
  blank, as PP 428 D's did); PP 344-E B review to pass (41% to 80% named);
  Bulletin 1111-G A, a fail on a wrong line (r -0.63), to no line, its
  plate now placed by its labels at 1:250,000, where its section is not
  drawn true.
- **Paper under shallow drawings left out**, the named share with it: the
  two above, Bulletin 1169 A, Bulletin 1151 D and E (58% to 4%, 68% to
  17%), I-2660 B. Right where looked at.
- **Patterned sections read by texture**, never rechecked since: C-8 A to
  C (one polygon each to 47-110, still no legend), MF-2528 B to D (named
  79%, 72%, 95% to 37%, 30%, 22%; C a placement fail either way), PP 726-A
  A (61 polygons to 138, 64% named to 16%: a 220 km section cut into cells
  with columns to its base; worse, still a review), OF-77-592 A.
- **Named shares up**: I-830 D 55% to 85%, I-1661 A 31% to 65%,
  SIM-2826 A 17% to 63%, PP 344-E A 51% to 83%, Map 74 A, I-2540-A A;
  down elsewhere (Bulletin 1042-A D 99% to 60%, I-1963 B 75% to 8%,
  OF-77-592 A 93% to 56%).
- 817 records: 108 pass, 282 review, 165 fail, 262 untraced.

Seen and not fixed: texture on regional, many-patterned sections (PP 726-A).

Next, Blake's to choose: the readings packed and the release rebuilt
(v0.2.0); or anchors.

### 2026-12-13 (night): release v0.2.0 built

Blake: build the release. Built at e36f4dc with nothing uncommitted, after
every map was rechecked (b96a37c).

- **343 sections from 147 USGS sources, 93 pass and 250 review**; by the
  geology alone 157 pass, 133 review, 53 fail. Held out: 29 unverified, 17
  with no unit (I-2660 I is out of that list, now in). Local build: 389
  from 173 (108 pass, 281 review).
- **Against v0.1.0**: 89 of its 183 passes are reviews (the geology rule;
  placement unchanged), none moved up; 9 new sections (PP 478 A on two more
  plates and C, Bulletin 1153 B and D on a second plate, PP 292's two Bs,
  PP 1424-A B, I-2660 I); 3 identifiers changed (`ngmdb:4483:A`,
  `ngmdb:20901:B`, `ngmdb:20901:D` now carry their plates).
- **Sections sharing a letter on one map** (Blake: the plate suffix): each
  `SectionUID` of a repeated letter carries its plate (`ngmdb:20901:B.p2`),
  the plate as the source names its file; every other identifier stays.
  The first plate's section keeps the printed GeMS letter, the others take
  free ones (SPEC.md §4, §5.1; §15 item 8 settled). Before, all such
  sections were held out: the first build of 0.2.0 dropped PP 478 A and
  Bulletin 1153 B and D, released in 0.1.0, because step 1 had placed
  siblings of theirs.
- **Version 0.2.0** in `pyproject.toml`, `CITATION.cff` and the release's
  software version.
- **Brought up to date**: `README.md` (release counts; the held-out table
  with placement passes, 63, beside passes by both, 38 of 220 printed),
  `DATA_QUALITY.md` (header, per-section table remeasured at e36f4dc, the
  held-out list, identifiers that take a plate), `FAILED_SECTIONS.md`
  (counts, b96a37c), `examples/` (QA fields and provenance), CLAUDE.md (the
  pack).
- **The assets** in `~/bsg-cross/dist/`: `xsection-extractor-data-v0.2.0.zip`
  (241 MB, 1,179 files, SHA-256 c3294881…), the first readings pack,
  `xsection-extractor-cache-v0.2.0.zip` (261 public maps, 81,293 readings:
  Tesseract 56,293, vision 23,174, decision model 1,826; 106 MB, SHA-256
  33ecb2f9…), and `RELEASE_NOTES-v0.2.0.md`.

Not done, and Blake's: pushing, tagging v0.2.0 and publishing the release
with the two zips.

### 2026-12-13 (night, later): public v0.2.0

Blake: push and create the release. `main` pushed to
https://github.com/blake365/xsection-extractor (bb70b6f..efa8984, 17
commits; no credential in them), tag v0.2.0 on efa8984 (lightweight, as
v0.1.0), and release v0.2.0 published with the notes and both assets:
`xsection-extractor-data-v0.2.0.zip` (241 MB, SHA-256 c3294881…) and the
first readings pack, `xsection-extractor-cache-v0.2.0.zip` (106 MB,
SHA-256 33ecb2f9…); GitHub's digests match. Latest is v0.2.0.

### 2026-12-14: Oregon's first run is done

Blake: Oregon next, the decision model on through Wrangler. Run at
806ecd0, nothing changed on the way; `states/OR.md` has every map.

- **All 50 USGS maps with a listed plate, eleven batches.** 123 records:
  **18 pass, 35 review, 30 fail, 40 with no line.** Seven maps gave no
  section: SIM-2832 (Crater Lake) stopped at the 45-minute limit,
  OF-80-865 skipped as plans, five with nothing found. 881 MB, 188
  minutes of checking, 1,913 vision calls, 251 to the decision model, no
  Wrangler refusals.
- By age: 2000 on, 5 pass of 20; 1980 to 1999, 9 of 40; 1950 to 1979, 1
  of 41; before 1950, 3 of 22 (all folio strips).
- **The first state under both new rules.** By placement alone 29 pass,
  against 71 of 193 in Washington, 29 of 170 in Idaho, 33 of 206 in
  Montana; the geology makes reviews of 11 of the 29, four of them with
  one to three legend units read. The decision model left 25 of 87 plates
  unboxed and 15 unsearched for lines, and classed two drawings patterned
  (OF-95-18, OF-95-20, read by texture); it dropped no frame. Vision calls
  came to 38 a map (Montana 57), on a state with fewer large publications.
- **Again, from the other states' lists**: damsite and waterpower plans (WSP
  1610-B and 1610-C, eleven records, none placed right; OF-80-865 skipped
  under the rule of 2026-12-10); lines not found on map plates of old
  Water-Supply Papers and Bulletins; one sheet in two files read twice
  (OF-90-312's plate and its preview, eleven records for five letters);
  drawings with no letter dropped; folio strips with a sea level read in
  the wrong place (here 1,700 to 2,800 ft above the ground: Folio 73's
  four, Folio 89 S2 and S4, Folio 49 S1, Folio 218 S1). A line laid by its
  length is now taken only where the ground confirms it: once in seven.
- **New in Oregon**:
  - *Black-and-white line drawings placed well and failed on their
    geology*: seven Open-File quadrangles of the 1990s in Malheur and Baker
    counties, none to four units read.
  - *Low relief lets a wrong line through as a review*: I-680 A at
    1:250,000 and Folio 73 S5 at 1:125,000, r −0.26 and −0.27 at the end
    of the search.
  - *Sections on a detail map fitted to the publication's bounds*:
    SIM-3528's four, on its dam-site sheet read at 1:12,000.
  - *Checks whose time is not accounted for*: SIM-2832's log keeps only
    the stop line; Folio 218 took 31 minutes for one strip.
- 940 records on 291 maps: 126 pass, 317 review, 195 fail, 302 untraced.
  331 maps run. The release is not rebuilt and the core set not picked
  again; as after Montana, both wait for the fixes.

Next, Blake's to choose: fixes from the four states' lists (plans and
damsites, the folio strips' sea level, a sheet in two files, the
low-relief waiver, the black-and-white legends), or Wyoming (71 maps,
mostly 1950 to 1979) first.

### 2026-12-14 (later): Wyoming's first run is done

Blake: Wyoming now, and the pace of vision calls is fine for his limits
(there is no cap in code; 400 a batch was never a rule). Run at 806ecd0's
pipeline with the decision model on through Wrangler, as Oregon was;
`states/WY.md` has every map.

- **All 71 USGS maps with a listed plate, fifteen batches.** 208 records:
  **11 pass, 69 review, 41 fail, 87 with no line.** Eleven maps gave no
  section; no check failed or reached the limit. 1,158 MB, 196 minutes of
  checking, 3,928 vision calls, 526 to the decision model, no Wrangler
  refusals.
- By age: 2000 on, nothing found on either map; 1980 to 1999, 2 pass of
  24; 1950 to 1979, 8 of 133; before 1950, 1 of 51. Every record is on a
  scan. By placement alone 28 pass; the geology makes reviews of 17.
- **Again, from the other states' lists**: lines not found for sections
  on plates of their own (most of the 87: Bulletin 804's twelve lettered
  along the map, PP 495-C, Bulletin 1164, PP 855); folio strips placed
  400 to 800 m along at 1:125,000 (20 of 27 strips are reviews); same
  letters on several plates (Bulletin 1147-F's A five times); a constant
  offset that leaves a review 4,600 to 18,000 ft off the ground (OF-85-216
  C, PP 495-D M, Folio 91 S2); a plate of one quadrangle in a publication
  of two (Folios 141, 142 and 173: nothing recorded).
- **New in Wyoming**:
  - *A label fit at another scale over a good face*: PP 594-M's map, its
    face found 0.2% off its size at 1:62,500, placed instead by labels
    at 1:125,000 with its lines 25 km away. A regression of 2026-12-13.
  - *A label fit off by more than the search*: PP 495-D, thirteen of
    twenty-one sections at −800 m with their shapes right.
  - *Coloured coal maps with no legend read*, so their placed sections
    are reviews (C-120, C-121, OF-80-489, OF-80-52).
  - *One frame holding two drawings* (WSP 1490 A).
- 1,148 records on 351 maps: 137 pass, 386 review, 236 fail, 389
  untraced. 402 maps run. The release is not rebuilt and the core set not
  picked again; they wait for the fixes.

Next, Blake's to choose: fixes from five states' lists, or another state.
For fixes, by what they cost: the constant-offset rule that lets sections
thousands of feet off the ground through as reviews (Oregon and Wyoming),
the label fit that overrides a good face (PP 594-M), folio strips' sea
level and their offsets along the line, and lines on map plates for
sections drawn on plates of their own.

### 2026-12-14 (evening): heights misread fail; a label fit at another scale no longer beats a good face

Blake: work on the fixes. The first two from the list above, each
rechecked alone (the core set and the maps it aims at).

- **Heights misread fail, whatever the shape** (`check._heights_wrong`,
  Blake's choice of threshold): a constant offset from the ground larger
  than the ground's relief along the line (and than 1 mm of map), or
  heights that read as drawn under 0.6 times exaggerated. Before, any
  section with r ≥ 0.85 could be a review, and reviews reached 17,950 ft
  off (OF-85-216 C, feet read as metres by the look of it). Placement
  passes have offsets under 0.15 of their relief; of 759 placed records,
  9 read under 0.6 exaggerated, 7 of them fails already. A reviewer's
  height correction is applied before the test, on the review page too.
  A weak line (one laid by its length, between OCR letters) is still
  confirmed by its shape, so OF-85-216 C keeps its line as a fail a
  reviewer can mend.
  - Rechecked: 8 reviews to fails, nothing else among 189 sections:
    OF-85-216 C, PP 495-D M, Folio 91 S2, Folio 196 S1, Folio 49 S1
    (another of its readings now kept), Folio 89 S4, Folio 56 S8,
    Folio 116 S6. Folio 89 S2, 0.97 of its relief off, stays a review.
- **A label fit at another scale is measured against the map's scale**
  before it can replace a face: PP 594-M's labels, at 1:125,000 and
  0.996×, put its 1:62,500 page at 0.5× yet beat a face 0.2% off, and its
  lines were 25 km away (a regression of 2026-12-13).
  - Rechecked: PP 594-M A and D from no line to **pass** (r 0.994 and
    0.990), F from no line to a fail; Bulletin 1111-G A back on its face,
    a fail (r −0.63), as before 2026-12-13. Nothing in the core set moved.
- SPEC.md §10.3 (the fail rule), LESSONS.md (two), and the states' lists
  marked.
- 1,148 records: 139 pass, 378 review, 246 fail, 385 untraced.

Next on the list: folio strips' sea level and their offsets along the
line, and lines on map plates for sections drawn on plates of their own.

### 2026-12-14 (evening, later): folio strips read again with sea level elsewhere

Blake: continue. The folio strips' heights, from the five states' lists.
A table of every strip's offset against how its sea level was read showed
two faults, both in the sea level:

- **High strips** (Port Orford S2 and S4, Roseburg S1, Coos Bay's eight):
  read to their drawing's end on sheets whose ruled strips go 2,500 ft
  below sea level. `_apply_sheet_depth` needs two rules agreeing within
  0.015 in; Coos Bay has one, Port Orford's three are 0.03 in apart.
- **Low strips** (Philipsburg, Butte, by the look of it Hartville and the
  Little Belt Mountains): the strip stands on a printed height, "2500 feet
  above sea level", "5300' above sea level" (sideways), and its rule was
  read as sea level: 2,300 to 5,500 ft under the ground.
- **The fix** (`folio._other_readings`): each strip read to its end gets
  a second reading at its sheet's ruled depth, and each strip whose base
  has a round height printed beside it (`ruled_datum_ft`, now to the
  hundred) one standing on that height. Neither is safe as a correction
  (Sundance draws strips to different depths; a number can be misread), so
  the check keeps, of a strip's readings, the one that fits the ground, and
  takes one of these only where it fits clearly better, under half the
  error of the strip as read: a second reading alone made Folio 24 S5 a
  pass at 615 ft against 625, and that is turned down.
- **Rechecked** (core set and all 28 folios with strips, twice): Port
  Orford S4 and Roseburg S1 fail to **pass** (2,756 and 2,661 ft to 400
  and 248); Philipsburg S2, Butte S3 and Asheville S6 fail to review;
  Port Orford S2's placement passes (a review for its geology); Butte S2
  and S5 have their heights (27 and 190 ft off) and still fail along the
  line at 1:15,000; Coos Bay's heights are right where the depth helped,
  its strips still fail on their shape. Nothing else moved.
- **Along-line offsets of strips** (Wyoming's 20 reviews 400 to 800 m
  along): within a folio they mostly lie to one side, on faces within 0.3%
  of their size, so by the look of it the 1890s base maps' own error. They
  are reviews, which is what they are; left so.
- 1,148 records: 141 pass, 381 review, 241 fail, 385 untraced.

Next on the list: lines on map plates for sections drawn on plates of their
own (most of Wyoming's 87 with no line), then the two-quadrangle folios
(Folios 141, 142, 173: no face on their structure sheets).

### 2026-12-14 (night): why 385 sections have no line, counted

Blake: go on, with lines for sections drawn on plates of their own. Before
building anything, what blocks each (cached readings only, no change made):

| Why it has no line | Both end letters read | One | Neither |
|---|---|---|---|
| No line found on any plate | 29 | 52 | 47 |
| The one line of its length did not fit the ground | 46 | 24 | 27 |
| A line between OCR letters did not fit | 14 | 14 | 7 |
| A line found, on a plate with no map face | 80 | 16 | 16 |
| Its plate placed at a scale it is not drawn true at | 12 | 1 | 0 |

Letters are the vision model's (`vtrace.section_labels`), away from the
section's own drawing. What the cases looked at show:

- **Plates with no map face** (112) are the largest group: plans (Bulletin
  969-F's lines are on plates the decision model calls plans, never
  searched), detail maps and plates at other scales. Anchors' work
  (2026-12-13).
- **Sections lettered by pairs, A–B, C–D** ("Sections along lines A-B to
  O-P", Bulletin 804): the search pairs A with A′, which is not printed,
  and the drawings' right-hand letters are taken for sections of their
  own (804's B, H, L, N, P). Bulletins 803, 804, 806-D and PP 145 print
  such pairs; about 25 sections, and Idaho's Bulletin 713 by the look of
  its letters.
- **Lines run edge to edge, lettered in the margins** (PP 855): the
  letter prompt rules out "grid or township letters", and the unprimed
  ones beside "T. 22 N." were not read; the primes were. `margin_letters`
  (the folio reader) reads B to F on the left; with the primes, D runs
  edge to edge at its section's length. About 7.
- **One end read, or none, on dense old scans**: a second ask naming the
  letters wanted found 5 of Bulletin 804's 24 ends. Not worth its calls
  as it stands.
- `straight_lines` finds a neatline of a long section's length but not the
  thin section lines across a coloured map (PP 855's), so "a line of its
  length from its one letter" does not work with it.

Next, Blake's to choose: pairs (about 25), margin letters for edge-to-edge
lines (about 7), or anchors for the 112.

### 2026-12-14 (night, later): sections lettered A–B; lines from one end letter to a margin letter

Blake: pairs, then margins. Each rechecked with the core set.

- **Sections lettered by pairs** (`vtrace.pair_lettered`, `pair_boxes`,
  `pair_ends`): a map whose plates print "A-B" or "C—D" (two letters in
  order) has each drawing named by its first letter and its line run to
  the second, not to an A′; two boxes of one drawing on a row, lettered
  one after the other, are joined. Bulletin 804's twelve records are its
  eight drawings, A–B to O–P, at their full length; Bulletin 803's are
  paired. No line came of it on 803, 806-D or PP 145: their map letters
  are read at one end or neither, or 10% further apart than the drawing
  (PP 145 A).
- **A line from its one letter to a margin letter** (`_margin_trace`,
  `GeoreferenceMethod` "line from an end letter to a margin letter"):
  where the vision model read one end of a section's letter on a plate and
  not the other, the plate's margins are read (`vtrace.margin_letters`, the
  folio reader) and the line runs from the letter read, on the face's edge,
  to a margin letter of its name the section's length away (within 10%);
  the ground must confirm it (`WEAK_LINES`). It comes before the line of
  its length alone.
- **Rechecked** (core set and the 62 maps with a section with one end
  read): PP 855's seven from no line to **six passes** and a review (r 0.95
  to 0.999, 78 to 93% named); PP 594-M C, E and G and I-680 E to **pass**;
  Bulletin 804 A to a review; OF-96-537 A's line, its length's alone
  before, is now from its letter to a margin letter 30 m off it (r 0.996
  against 0.999, a review either way). Nothing else moved.
- 1,144 records (804's four duplicates gone): 151 pass, 383 review, 242
  fail, 368 untraced.

Next on the list: anchors for the 112 with a line on a plate with no map
face, or the next state.

### 2026-12-14 (night, last): anchors, looked at before building

Blake: anchors next. `tools/faces.py` over every map (its output in
`cache/states/faces-20261214.txt`): 147 sections have a line found on a
plate with no map face; for 59 the line found is not theirs (a line to
find, not a plate to place). The other 88, by their plate: plans 33 (+6),
graticule labels and no fit 17 (+7), no geographic labels 16 (+5), another
scale 13, township and range only 1.

What would anchor them, looked at:

- **Named features near the line** (for a gazetteer, GNIS): few and mostly
  OCR fragments ("Dobbin Ranch range", "Seep Spring Je", "Tray Creek
  Bull"); creeks and rivers, the commonest, are one point at the mouth in
  GNIS, not where a line crosses. A label stands 0.2 to 0.5 in off its
  point, 120 to 800 m at these scales. Ten to twenty sections at best, at
  review precision.
- **Plans** (Bulletin 969-F's mine levels at 1:6,000, WSP 1610-B and C's
  damsites, PP 349-D's 1:2,400 detail): nothing geographic on them. Only a
  mine's or damsite's location in its report, one point, would do, with
  the plan's orientation unknown.
- **Plates that are maps the face search missed** are the cases that can
  be fixed, each its own: OF-2000-376's map sheet is printed turned 90°
  (its three sections); SIR 2007-5046's 72 graticule labels lie partly
  outside NGMDB's bounds (two); OF-81-869 is a faint blue-line print; PP
  367 and Bulletin 1147-D read four and five labels.

So anchors in the sense of 2026-12-13 have a small, uncertain return on
what is left, and no change is made. Plans and detail maps are for a
reviewer's point pairs on the review page (`placement`).

Next, Blake's to choose: the turned sheet (OF-2000-376), then the full
recheck, the core set picked again and a release with Oregon and Wyoming
in; or the next state.

### 2026-12-14 (night, last, later): sheets that print their map turned

Blake: turned plates should be handled; no hurry for a release. And by
anchors he meant wells and boreholes whose locations the text gives, which
had been counted (2026-12-13) and never tried.

- **A face found on the sheet turned** (`_turned_face`): where no face is
  found and the one the map's bounds call for lies across the sheet, the
  plate's turned copy (made for the section search) is searched, the
  turning whose words read, and the face is put back on the plate as
  printed with its corners' compass points. Only a face as near its size
  as a map face is (`POOR_FACE_SIZE_ERROR`): on Bulletins 1126, 1147-F and
  955-F a turned rectangle of dark pixels 2.8 to 3.9% off was found, and
  the six lines on it failed; they are turned down.
- **Rechecked** (core set and the ten maps where it could fire):
  OF-2000-376's three from no line to a **pass** (A, r 0.984), a review (C,
  785 ft low) and a fail (B, 600 m along). Nothing else moved.
- 1,144 records: 152 pass, 384 review, 243 fail, 365 untraced.

### 2026-12-14 (end of day): where things stand, to pick up from

**Done today** (all on `main`, not pushed; v0.2.0 is the last release):

| Commit | What |
|---|---|
| 64b16f3 | Oregon's first run: 50 maps, 123 records (`states/OR.md`) |
| 0c8140c | Wyoming's first run: 71 maps, 208 records (`states/WY.md`) |
| 8d4ddcc | Heights misread fail whatever the shape (offset beyond the ground's relief, or read under 0.6 times exaggerated); a label fit at another scale weighed at the map's scale (PP 594-M) |
| b969828 | Folio strips read again at their sheet's ruled depth or on a height printed at their base, kept where clearly better |
| b392bb1 | Why 385 sections had no line, counted |
| c8c3349 | Sections lettered A–B; a line from its one letter read to a margin letter (PP 855) |
| 1fc2b06 | Anchors by gazetteer looked at: a long tail, not built |
| 9d357e6 | Sheets that print their map turned across it (OF-2000-376) |

Both states were run, and every fix rechecked, with the decision model on
through Wrangler: `CLOUDFLARE_API_TOKEN=wrangler CLOUDFLARE_ACCOUNT_ID=…`
(the account's ID: `wrangler whoami`). No refusals all day.

**Numbers:** 1,144 records on 351 maps, 402 maps run: **152 pass, 384
review, 243 fail, 365 with no line** (after Wyoming: 137, 386, 236, 389).
States run: Washington, Idaho, Montana, Oregon, Wyoming.

**Outstanding, not urgent** (Blake: no hurry for a release):

- A full recheck (`tools/recheck.py`, about 1.5 hours at 402 maps): six
  changes that can move a result went in since the last one (b96a37c),
  checked only on the core set and the maps each aimed at.
- The core set picked again with Oregon and Wyoming in
  (`tools/recheck.py --pick-core`), then a release with them (v0.3.0),
  README and DATA_QUALITY brought up to date.

**Next, agreed in principle: wells and boreholes as anchors** (Blake's
meaning of "anchors": a well or hole on a section whose location the text
or its own number gives). Never tried before today. What is known:

- *Well labels are locations.* WSP 1697's section B is drawn through
  "1N/3W-1K2": Oregon's and Washington's USGS numbering, township 1 N,
  range 3 W, section 1, 40-acre tract K, well 2 (tracts A to R, I and O
  left out; as remembered, D C B A across the top row from the east, then
  E F G H, M L K J, N P Q R; check it against a report's own explanation).
  Idaho, Montana and Wyoming number "21-89-15ccb": township, range,
  section, then quarters (a NE, b NW, c SW, d SE), largest first. Wells
  named otherwise ("Smith 1") need the report's well table: a later step.
- *They can be read.* The labels stand sideways over the drawing, and the
  page OCR (upright) misses them; `labels.ocr_region(..., turn=90)` over
  the band above section B read 1N/3W-1K2, 1N/3W-36R3 and four partly
  ("W-19A1", "W-24R1", "W-25R1", "N-1A1"): the band must take in the
  labels' full height. Some are marked "projected" (off the line).
- *They can be placed.* BLM's PLSS service, public, no key:
  `https://gis.blm.gov/arcgis/rest/services/Cadastral/BLM_Natl_PLSS_CadNSDI/MapServer/2/query`
  with `where=PLSSID='OR330010N0030W0'` (state, meridian code, township 3
  digits + fraction + N/S, range 3 digits + fraction + E/W, duplicate
  flag), `outFields=FRSTDIVNO`, `returnGeometry=true`, `outSR=4326`,
  `f=pjson` gives the 36 sections; section 01 of T1N R3W (Willamette, 33)
  is −123.012 to −122.991, 45.5925 to 45.607, at North Plains, where the
  drawing puts that well. Layer 1 is townships. Other states' meridian
  codes to look up (Idaho's Boise, Montana's Principal, Wyoming's Sixth
  and Wind River). Cache the replies like 3DEP's; the honest User-Agent.
- *Then:* two located wells or more on a section give its line (the
  drawing's distances between them check the scale); the 3DEP check
  judges it as any line.
- *First step:* count, changing nothing: OCR sideways the band over every
  section with no line or a failing line, parse well numbers, and say how
  many sections have two or more that can be located. The Water-Supply
  Papers whose lines were not found (Oregon's WSP 1697, 1793, 1597, 1997;
  Wyoming's and Montana's) and coal and oil reports with drill holes are
  where it should tell.

**Seen and not fixed, still open** (details in `states/*.md`):

- Low relief lets a wrong line through as a review (I-680 A, Folio 73 S5,
  PP 495-C E: r −0.27 to 0.45 at the end of the search).
- A plate and its preview read as two plates (OF-90-312; SIM-3413 in
  Montana).
- A check stopped at the 45-minute limit keeps no log (SIM-2832, Crater
  Lake, still unrecorded); Folio 218 took 31 minutes for one strip.
- Folios of two quadrangles find no face on their structure sheets
  (Folios 141, 142, 173).
- Legends barely or not read: black-and-white Open-File quadrangles of
  eastern Oregon, coloured coal maps of Wyoming.
- Born-digital maps with nothing found (SIM-3053, SIM-2835).
- PP 495-D's label fit off by more than the search (thirteen sections at
  −800 m); Wyoming's folio strips 400 to 800 m along (left as reviews:
  the old base maps' own error, by the look of it).
- One quadrangle under two numbers (C-120 and OF-81-869, C-121 and
  OF-80-489), both run.

### 2026-12-15: sections with no line, looked at by eye

Blake: is "no line" sections with no line printed (schematic), or lines
missed? Looked at by eye, changing nothing: all 121 sections where no line
was found on any plate (and none on a plate with no face), and 55 of the 85
whose one straight line of its length did not fit (all on the same 64 maps,
and one or two on 14 others). Each map's plates and each drawing were
rendered and the line looked for on the map plates; the plate, ends and
bends of each line found are in `cache/states/lines-by-eye-20261215.json`.
Eight of the lines given were checked again at both ends; all eight right.

**The line is printed on a map for 156 of the 176.** One is not printed
(WSP 1793's "diagrammatic sections", lettered SW and NE; its E read from
NE). Three are on plans (a Hanford site grid, a mine grid, a prospect
plan). Fourteen are not sections: PP 152's plate 10 (six topographic
profiles of erosion surfaces), Bulletin 956's two profiles, the four I-1947
canyon-wall profiles, a block diagram's face (Bulletin 1055-H) and a frame
between two drawings. One duplicate (OF-90-312's preview), one not settled
(Bulletin 713 G, very likely printed).

Of the 156, by the first thing that stops the search as it is:

| Why it was not found | Nothing found | Length rejected | All |
|---|---|---|---|
| Straight, right letter and length: only hard to find | 49 | 20 | 69 |
| Drawn at another scale than the plate its line is on, or on an index map | 17 | 10 | 27 |
| Bent (and nothing above) | 14 | 11 | 25 |
| Drawing framed too long or short, or its line goes on to another sheet | 12 | 3 | 15 |
| The record's letter is not the drawing's | 11 | 2 | 13 |
| Lettered in pairs or chains not read so | 6 | 1 | 7 |

- **Bent lines, 46 in all**: the drawings mostly print "BEND IN SECTION"
  where the line turns, often at a well; the legs add to the drawing's
  width within 1 to 2%. No straight line of the drawing's length exists,
  which is why the one tried was wrong (PP 444's, Bulletin 1181-B's, WSP
  1997's, PP 414-F's).
- **Another scale**: PP 349-D's sections at 1:48,000 have their lines on
  plate 3 at 1:24,000 (twice the drawing), Bulletin 713's are "twice scale
  of map", PP 152's plate 9 is 1:125,000 in a 1:62,500 publication, PP
  663-B's lines are only on a small index map on the sections plate (about
  1:250,000, with graticule ticks), Bulletin 1164's at about 1:48,000 on a
  1:62,500 map.
- **The wrong letter**: a label taken from the axes or a neighbour (PP
  292's A is B–B′, its two E's A–A′ and F–F′; PP 414-F's F is G–G′;
  Bulletins 1042-A, 1141-P and 1074-F and OF 52-82 carry E, D, D and F on
  drawings captioned A–A′). The drawing's own end letters would have
  given the right one.
- **Frames**: two drawings side by side framed as one (PP 414-F C, WSP 1697
  D), one cut short (Bulletin 1164 E, PP 238 M); drawings that run on past
  this map (I-2540-A C and D, Bulletin 803 H, a line split over two half
  sheets).
- **Hard to find**, on scans of the 1920s to 1960s with no text layer: a
  hairline of the weight of the township grid, contacts and faults, often
  within a few points of a grid line and parallel to it; small italic
  letters, rotated along the line or upside down, in the margins or on the
  neatline, set among place names in the same type (NATIONAL FOREST), or
  among U/D fault marks and vein letters. Bulletin 804's pairs (read as
  pairs since 2026-12-14) are here. 20 of these were "length rejected": five
  look like the very line tried (PP 349-D D, OF-98-494 A, PP 235 B, PP 428
  C, WSP 1997 E), as does PP 292's F among the wrong letters: a fit to
  check rather than a line to find.

So almost every section with no line has one printed; what is missing is
the reading. Not looked at: the 108 with a line on a plate with no face
(`tools/faces.py`, 2026-12-14), 31 between OCR letters, 7 to a margin
letter, 13 turned down for their scale.

Next, Blake's to choose, cheapest first: the drawing's own end letters,
bend marks and printed scale read before the search (the wrong letter, the
frames, the pairs, and the scale to search at: about 60); lines bent at
their marks (46); then the hairlines between letters on old scans (69).

### 2026-12-15 (later): each drawing's own letters and printed scale, read before its line is looked for

Blake: the first of the three (the drawing's letters, frames, pairs and
scale). Nothing new is asked of the vision model for the letters: the
section letters it reads on each plate (`vtrace.section_labels`) were
already cached for nearly every section's plate.

- **The letters over each drawing** (`vtrace.own_letters`,
  `check._own_letters`): for a section whose letter did not come from its
  own two end labels (`label_source` other than "labels"), the letters
  read within 0.8 in of its ends. The pair (X, X′) nearest its ends, and
  standing over its own scale rather than a drawing's below it, is its
  letter: PP 292's plate-2 "A" is B–B′ and its "E" A–A′, Bulletin 1141-P's
  "D" A–A′, OF-2000-351's "H" C–C′, Oteen's "E" A–A′ (the E was NE's, from
  "Skyland 193-NE" beside it). A letter another section on the plate is
  keeps it as it was; a frame over that one's is a second reading and goes.
  With no primed partner, a letter at the left end and the next letter half
  the drawing on or more is a pair (Bulletin 803's H to I). Letters 7% of
  the surface's width inside its ends cut the section to the part between
  them (`section.trim_section`): WSP 1697's D (C, C′, D, D′ along one
  frame), I-2540-A's C and D (C′ and D′ partway, C″ and D″ at the end, on
  another sheet). Letters 7% beyond them (PP 238's M′ an inch past its
  end) are the length its line is looked for at (`line_span_pt`), and the
  drawing may lie along part of that line.
- **Printed scales**: "TWICE SCALE OF MAP" on a plate (Bulletin 713's
  sections, at 1:62,500 on a 1:125,000 map), and the one scale a sheet of
  sections prints (`sheet_section_scale`: PP 349-D's plate 4, "SCALE
  1:48 000"); with a section's scale printed, its line is looked for on
  each plate at the one scale that plate prints after the word SCALE
  (`plate_scale`: PP 349-D's plate 3 at 1:24,000, its lines twice their
  drawings).
- **Rechecked** (the core set and the 27 maps aimed at; PP 292 first with
  cached readings): 31 sections moved, three of them on the core set; the
  relabels on Oteen, OF-64-108 and PP 292 looked at on the plates.
  **OF-2000-351 C passes** (it was "H", no line), **PP
  349-B H passes** (a fail before: the drawing read as H was I–I′, now a
  section of its own with no line). New reviews: Bulletin 1042-A A,
  Bulletin 1081-F C, PP 152's plate-11 H (an "A" that failed), PP 292's
  plate-2 A and plate-1 D and F (drawings with no letter, given E or
  dropped before). Oteen's A is its E as it was, a review. Placed and
  failing: I-2540-A C and D, on the lines found by eye but 1,750 and
  2,870 ft above the ground, as its A and B are; Bulletin 1074-F A and
  OF 52-82 A on straight lines where theirs bend; PP 414-F F and G, PP
  292's plate-2 B (2,600 ft high) and OF-64-108 D (630 m along).
- **What it did not do**: the letters were the only thing wrong for few
  of the 35. Most of them, now named right or cut right, still have no
  line: the lines are hairlines whose letters the vision model did not
  read on the map (PP 238's, Bulletin 803's, WSP 1697's), or they bend.
  PP 349-D's sections are read at 1:48,000, but only V and W are read on
  plate 3, where its lines run from neatline to neatline. Bulletin 713's
  read at 1:62,500 have none found either.
- 1,151 records: **154 pass, 390 review, 248 fail, 359 with no line**
  (1,144, 152, 384, 243 and 365 before).

Next, Blake's to choose: lines bent at their marks (46 in the eye pass,
and Bulletin 1074-F's and OF 52-82's fails here); or letters on a map's
neatlines and margins read for the hairlines (PP 349-D's plate 3, PP
238), the third of the three.

### 2026-12-15 (evening): lines bent where their drawings say

Blake: bent lines next. Measured first, on the 44 bent lines of the eye
pass with their ends: both end letters read on the map for 14 (the
pipeline's ink-follower, `polyline_between`, kept to the line for about
five and wandered off within an inch or two on eight), one for 21,
neither for 9. 35 of the 46 drawings mark their bends, BEND IN SECTION,
set sideways over the ground at each bend; the page's OCR, upright, read
one of them on six maps.

- **The marks read** (`check.bend_marks`): the band over each drawing OCR'd
  turned both ways, 8 in at a time (cached; 1 to 5 s a drawing), BEND read
  where it is, and SECTION where IN or what is left of BEND stands in its
  column ("nd in section", "BENQ SECTION IN"), not where another line's
  letters do ("SECTION E-E′", a crossing). Bulletin 1181-B's A, B and C read
  four, six and two, as counted by eye; OF-81-717 B three; Bulletin 1141-P
  A and B at 26% and 30%, as by eye.
- **The line with those bends** (`vtrace.bent_line`, `bent_trace`): legs of
  the lengths the marks give (each bend free 3% either way), from a letter
  the vision model reads on the map, a beam search over the legs'
  directions on the map's ink at 100 dpi, the best three fitted leg by leg
  at full resolution (`straight_between`) and the one most on ink kept,
  0.75 at least. With both letters the last leg ends at the second, and
  letters up to a quarter further apart than the drawing is wide stretch
  the legs to them (OF-94-591's B, its surface read 13% short); from one
  letter the line is also tried a tenth and a fifth longer and a tenth
  shorter. A line from one letter is weak evidence (`bent_letter`, kept
  only where the ground confirms it: PP 444's G from one letter was 12 in
  off at 0.94 on ink).
- **When**: after the other methods, where they found nothing, or a
  straight line on a section whose drawing bends, or a bent one less on
  ink (`vtrace.line_coverage`, each leg scored alike). First tried ahead of
  them: C-97-A's C, which `polyline_between` follows round its bends, fell
  from a pass to a review (0.79 on ink against its own 0.95); after them
  only for straight lines, PP 414-F's G pass went back to a fail (its own
  bent line 0.54 on ink against 0.87). Set by coverage, both hold. A bent
  line from one letter the ground turns down goes back to the line found
  before it (PP 152's W, PP 806's A, fails as they were).
- **SPEC §10.1**: two `GeoreferenceMethod` values, `line bent at the
  drawing's bend marks between end letters read by a vision model` and
  `… from an end letter read by a vision model`.
- **Two fixes on the way**: a polyline off the page is dropped and
  `straight_between` gives nothing on an empty clip (WSP 1576-I's check
  failed on one); and step 1's cut at a first X′ of a chain is not made
  where the drawing's own letter also reads primed (I-589's B: B′ on its B,
  and a B′ two-thirds along that is no end; cut there, it took a wrong
  line on plate 1 and failed).
- **Rechecked** (the core set and the 28 maps with bent lines, three
  times): 16 sections now on bent lines. **PP 414-F G passes** (a fail at
  −530 m), **C-97-A A passes** (a review), C-97-A B passes as before on its
  bent line. New reviews: OF-94-591 B, GQ-1729 A (r 0.998, the V into
  Ennis Lake), OF-81-717 B (three bends), I-1450 A (bends at B and C),
  Bulletin 1181-B C, Bulletin 1081-E A (a fail before), Bulletin 1181-L E
  (a fail before, core set). Better fits: PP 444 D (−380 to −10 m),
  Bulletin 1147-F E (430 to 20 m). Bulletin 1147-F's A and D fail on bent
  lines as they did before. Eight bent lines from one letter were turned
  down by the ground.
- **Not reached**: nine of the eye pass's bent lines have neither letter
  read on the map, and PP 152's chains run across plates (K–K′–K″–K‴ over
  three quadrangle sheets).
- 1,151 records: **156 pass, 396 review, 245 fail, 354 with no line**
  (154, 390, 248 and 359 after the drawings' own letters).

Next, Blake's to choose: letters on a map's neatlines and margins and on
old scans read for the hairlines (the third of the three: PP 349-D's
plate 3, PP 238, the nine bent lines with no letter read); or the full
recheck (six changes that can move a result went in before today since the
last one, b96a37c, and today's two) and a release.
