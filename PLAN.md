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
and the units a section draws. Not deployed. A public review app comes
later. Not built: routes (`POST` a polyline: the sections it crosses or
runs along), search by unit, age or fault name, the source maps.

## Status log

The log since release v0.3.0 was built. Earlier entries are in `docs/history/`, a
file to each release:
[PLAN_LOG_v0.1.0.md](docs/history/PLAN_LOG_v0.1.0.md) (2026-12-06 to
2026-12-11), [PLAN_LOG_v0.2.0.md](docs/history/PLAN_LOG_v0.2.0.md)
(2026-12-12 and 2026-12-13) and [PLAN_LOG_v0.3.0.md](docs/history/PLAN_LOG_v0.3.0.md)
(2026-12-14 to 2026-12-17). A reference elsewhere to "PLAN.md" with a
date before 2026-12-17 is to an entry there. When a release goes public,
the entries up to it move to `docs/history/PLAN_LOG_<version>.md`.

### 2026-12-17 (night, after the push): the API, step 1, built in a repo of its own

Blake: pivot toward serving the data, an API first (a point gives the
nearest section, its image, how far the line is and where along it the
point falls), "what rocks are here and below" next, a public review app
down the road; all on Cloudflare; its own Worker and repo; open; every
section to start with. D1 holds everything that needs (no spatial
extension: a bounding-box prefilter on indexed columns, the geometry in
the Worker); a record can be 2 MB, D1's row limit, so records and images
go to R2.

- **`~/Programming/bsg-cross-api`** (4fa3902, not pushed, nothing
  deployed): a Worker over release 0.3.0, all 589 sections, loaded from
  `~/bsg-cross/release` as is. Images as WebP, 44 MB against the PNGs'
  375 (quality 85; side by side the same), and thumbnails. Endpoints in
  its README.
- **Positions on the ellipsoid.** The first version flattened each
  segment by the cosine of latitude: a sphere's scales, 0.3% off the
  ellipsoid's, which tilts a line enough to move the foot of the
  perpendicular 25–46 m for a point 8 km away. Now the line is laid on
  the plane tangent at the point (through Earth-centred coordinates) and
  lengths are chords made arcs: against an independent reference
  (azimuthal equidistant, pyproj geodesics; `scripts/check_near.py`),
  the worst of 5,351 positions is 6 cm, to 100 km.
- **The image marker** lands on the drawn land surface (looked at, on a
  folio strip and on an image that starts 2.8 km before its line).
- **The 3DEP offset is not applied**: the release's frame is the line's,
  and `qa.offset_m` says how far the drawing fits best shifted.
- **Seen, not fixed (the pipeline's):** two released lines end in a hook
  that doubles back, ngmdb:67706:B (a metre) and ngmdb:108200:D (43 m,
  turning 174°), both traced from vector strokes. Nothing else in the
  release turns by more than 120°.

Not done, and Blake's: creating the D1 database and R2 bucket, loading
them and deploying (and at what address: workers.dev or a domain of his).
The rate limit can only be tried deployed; `wrangler dev` doesn't enforce
it. Next, step 2: what's beneath the point.

### 2026-12-19: Utah run, all 95 maps; the decision model on a token of its own

Blake: "lets go for Utah", and more states after it before failures and
fixes are assessed. The pipeline as at c96e7ce (v0.3.0), nothing changed.

- **The decision model off Wrangler.** An account API token with Workers
  AI Read and Edit, in `~/.config/bsgx/cloudflare.env` (mode 600, with
  the account id) and sourced from `~/.zshenv`, so every shell has it.
  1,255 replies over the state and no refusal.
- **Utah, 95 USGS maps in nineteen batches** (`states/UT.md`): 209
  records, **32 pass, 88 reviews, 56 fail, 33 with no line**; fourteen
  maps gave no section. By placement alone 77 of 176 placed pass
  (Wyoming 28 of 121). All five maps from 2000 on pass; nothing before
  1950 does.
- **Seen and not fixed** (listed in `states/UT.md`): heights about
  5,000 ft low with the shape right (ten fails, Utah's ground being high);
  tops taken from a frame or box (MF-14, Bulletin 1007, PP 257-A); two
  reviews that should fail (WSP 1836 D and F, "low relief" on 3,178 ft);
  every section of a map at the end of the search (OF-82-834, C-83); two
  drawings read as one (PP 220); a plate and its preview read twice
  (I-2108, I-1981, as Oregon's OF-90-312).
- **Two hours is the most a background command runs here**: two
  `state.py run` calls passed it on old maps, and the maps then being
  checked were left marked not finished (as they should be) and checked
  again on their own (PP 490, PP 107, Bulletin 1192). Old maps want
  fewer batches a call.
- Cost: 3.7 GB fetched (MF-14's one PDF 1,045 MB, PP 107's plates 1,287
  MB), over four hours of checking, over 5,284 vision calls (two cut-off
  batches not counted).

### 2026-12-19 (night): Nevada run, all 78 maps

Blake: "Ok let's start Nevada", more states to come before fixes. The
pipeline as at c96e7ce, nothing changed. The background limit raised to
six hours (`BASH_MAX_TIMEOUT_MS` in Claude Code's settings, at Blake's
request) and the state run as one call, each batch written up as it ended.

- **Nevada, 78 USGS maps in sixteen batches** (`states/NV.md`): 279
  records, **23 pass, 91 reviews, 88 fail, 77 with no line**; twenty maps
  gave no section. By placement alone 59 of 202 placed pass (Utah 77 of
  176). Mining districts at 1:6,000 to 1:12,000 (four not georeferenced),
  3-D geothermal maps with no map face, Yucca Mountain and the Test Site.
- **Three checks crash** on a strip at the page's edge, and those maps are
  left not finished, held out by `release`: I-2670 (margin letters, an
  empty strip to picture, `vtrace.py:317`), OF-84-684 and OF-84-685
  (Tesseract exits 1 on the strip read for a printed scale, uncaught,
  `labels.py:100` from `check.printed_section_scale`). The first fixes
  when fixing starts.
- **Seen and not fixed** (in `states/NV.md`): heights in metres read as
  feet, by the look of it (SIM-3469, OF-84-494; eight fails, the shapes
  right); vector strokes taken for lines (I-2680); a map placed off by one
  shift (PP 322, PP 465); a second set of letters on another plate read on
  the first set's lines (PP 1267, PP 465); reviews at the end of the search
  with a weak fit (PP 651 C); a flat one-colour drawing that passes (OF-59-90
  F); frames and boxes taken for the land; a plate and its preview read
  twice (I-2601).
- **Six hours was not enough** for the state in one call: batch 16's three
  maps were stopped, and three maps reached the recheck's 45 minutes; all
  six checked again with `RECHECK_MINUTES=120` (33 minutes). A state wants
  two or three calls.
- Cost: 5.3 GB fetched (PP 459-B's plates 2.5 GB, PP 931's 0.6 GB), about
  6½ hours of checking, over 6,485 vision calls (batch 16 and the recheck
  not counted), 1,450 decision-model replies.

### 2026-12-20: Arizona run, all 63 maps

Blake: "Let's do a smaller state. Arizona." The pipeline as at c96e7ce,
nothing changed; two `state.py run` calls (seven and six batches), each
under the six-hour limit, each batch written up as it ended.

- **Arizona, 63 USGS maps in thirteen batches** (`states/AZ.md`): 214
  records, **30 pass, 71 reviews, 59 fail, 54 with no line**; nine maps
  gave no section. By placement alone 53 of 160 placed pass. Every check
  ran to its end (PP 486-H and PP 281 checked again with
  `RECHECK_MINUTES=120`).
- **Born-digital maps carry it**: 19 of the 37 records from 2000 on pass;
  batch 2 (the Grand Canyon 30′ × 60′ maps and SIM-2863) passed 14 of 18,
  the best batch of any state.
- **Seen and not fixed** (in `states/AZ.md`): **folio strips' heights read
  thousands of feet low with their shapes right** (Folios 217, 129, 111,
  112, as Utah's Folio 65: the strip's base taken for sea level, by the
  look of it), the state's largest single cause of failure; coloured
  drawings placed closely and barely named (Bulletin 1137, PP 748: the
  legend's colours not matched); maps placed off by one shift (PP 471,
  Bulletin 1021-N); frames holding more than one drawing (WSP 1576-A); a
  white drawing that passes as named (OF-88-597 A); I-2688 (Grand Canyon
  30′ × 60′, born-digital) with no line found, to look at.
- Earlier entries' dates: Nevada's was 2026-12-20 by UTC and is now
  2026-12-19 (night), the local day, as `states/NV.md`.
- Cost: 1.4 GB fetched, about 4¾ hours of checking, over 5,572 vision
  calls, about 1,100 decision-model replies. Disk: 32 GB free.

### 2026-12-20: North and South Dakota runs, all 28 maps

Blake: "I want to do the dakotas next." The pipeline as at c96e7ce,
nothing changed; one `state.py run` call (North Dakota's one batch, then
South Dakota's five), about 50 minutes in all.

- **North Dakota, 3 USGS maps** (`states/ND.md`): 4 records, **2 reviews,
  2 with no line**. C-89 places closely (r 0.991) and is held back by its
  colours; C-38's faint scan gave no section.
- **South Dakota, 25 USGS maps** (`states/SD.md`): 53 records, **2 pass, 31
  reviews, 18 fail, 2 with no line**; ten maps gave no section. By
  placement alone 7 of 51 placed pass. The Fall River quadrangles
  (Bulletin 1063) place at r 0.99 and are reviews for being a third to
  two thirds named; the four folios give 36 records and no pass.
- **Seen and not fixed**: folio strips' heights thousands of feet low with
  their shapes right (Folio 219, as Utah's and Arizona's folios); folio
  strips whose top is a straight slope (Folios 219, 85); small framed
  sections with height scales not boxed on large-scale mine and pegmatite
  scans (Bulletins 1063-C, 1072-I, 1015-C); a faint scan not boxed (C-38);
  a section marked NW and SE with no letters (WSP 1298).
- Cost: 76 files, 295 MB, 50 minutes of checking, 1,219 vision calls
  (about $20 at the API's price), 226 decision-model replies. The vision
  calls of the 24 hours to this morning came to about $323 at the API's
  price (20,077 replies, Utah to Arizona).

### 2026-12-20: Nebraska and Minnesota runs, all 14 maps

Blake: "Check out Nebraska and Minnesota as the next options", then "Run
them". The pipeline as at c96e7ce, nothing changed; one call (Nebraska's
two batches, then Minnesota's one), about 55 minutes. Only USGS maps: the
two states' survey maps (15 and 75) have licences not checked.

- **Nebraska, 10 USGS maps** (`states/NE.md`): 36 records, **5 pass, 11
  reviews, 2 fail, 18 with no line**. The two 1946 Water-Supply Papers
  (Scotts Bluff, Box Butte) give all five passes; the later ones are
  reviews on low relief. **I-2725 crashes** (`section.py:587`, `max()` of
  no fills in a vector frame) and is held out until a check of it ends.
- **Minnesota, 4 USGS maps** (`states/MN.md`): 14 records, **4 reviews, 3
  fail, 7 with no line**. I-1157 (Twin Cities tunnelling) places E closely
  (r 0.986) and names a quarter of it.
- **Seen and not fixed**: the crash above; reviews that should fail where
  a top is the frame's base or a box (WSP 1358 C, WSP 1749 A) or sits 300
  ft under the ground (WSP 1410 B); grey one-colour drawings that pass as
  named (WSP 943); well-log sections beside a map not boxed (WSP 1669-R).
- Cost: 75 files, 251 MB, 53 minutes of checking, 1,616 vision calls
  (about $24 at the API's price), 304 decision-model replies.

### 2026-12-20 (later): a plan for the fixes from seven states

Blake: "Ok let's make a plan for fixes for this latest set of states", then
"Let's document this plan". Utah, Nevada, Arizona, the Dakotas, Nebraska
and Minnesota: 278 maps (those `sources/sheets.json` gained since
c96e7ce), 809 records: **92 pass, 298 reviews, 226 fail, 193 with no
line**. Of the 616 placed, 203 are within the pass limits: 92 pass and
111 are held by their geology alone. Measured from the records; nothing
changed in the pipeline.

**In order** (each fix rechecked with `recheck.py --core --ids` and the
maps it aims at; every map before the next release):

1. **Four checks that crash**, their maps held out whole: I-2670 (an empty
   margin strip given to MuPDF, `vtrace.py:317` from
   `check._margin_trace`); OF-84-684 and OF-84-685 (Tesseract on a crop
   off the page, `labels.py:100` from `check.printed_section_scale`, the
   error not caught); I-2725 (`max()` of no fills in a vector frame,
   `section.py:587`; three sections under its map unread).
2. **Heights in metres read as feet** (14 records, all fails). A drawing
   at true scale with its axis in metres, read in feet, reads 3.28 times
   exaggerated: OF-82-778 A–D, OF-84-494 A, B, D, E, SIM-3469 W–Z,
   OF-79-1656 B and OF-82-1030 A read 3.19 to 3.35 times and sit 2,500 to
   5,300 ft under the ground. Fix: where a section reads 3.1 to 3.45 times
   exaggerated and its heights are misread, a second reading in metres,
   kept only where the ground fits it clearly better (as
   `folio._other_readings`). Three sections drawn about 3.3 times with
   their heights right must not move: PP 388-A A, I-2803 A, WSP 1576-B A.
   OF-82-778 A, C, D have r 0.98.
3. **Folio strips' sea level** (71 strips in ten folios: 31 fail on their
   heights, most with their shapes right). The fails are mostly strips
   drawn on the map along their own lines, at an angle (Folios 65, 111,
   112, 129, 217, 219). Two causes seen:
   - A height printed along a tilted strip's base is not read:
     `ruled_datum_ft` reads level and turned 90° and 270° only
     (`folio.py:845`). Folio 129 S2 prints "3000 feet above sea level"
     along its rule and reads 2,709 ft low.
   - A sea-level rule found by its pixels that is not the one printed
     "Sea level": Folio 219 S8 prints it at its base and reads 4,519 ft
     low, 229 ft off without that constant.
   First a table of every strip that is off, with its ends cropped (as on
   2026-12-14); then reading along the strip's angle, and a rule with "Sea
   level" printed by it taken over a mark found by pixels, under the same
   keep-only-if-clearly-better rule.
4. **Reviews that should fail** (about 10 records; Blake's rule to set).
   At small scales the RMSE floor is 1 mm of map (780 ft at 1:237,600), so
   on low relief a drawing with no shape is a review: WSP 1358 C (flat at
   its frame's base, r 0.10), WSP 1749 A (a box, r 0.22), Folio 164 S2 (r
   0.08), WSP 1779-W A (r 0.15); and weak fits near the end of the search
   (WSP 1836 D and F, PP 651 C). One rule to offer: a low-relief review
   also needs r of 0.5 or more, or a top that is not flat.
5. **Frames and boxes taken for the land** (about 20 records): tops that
   are a straight line or slope where the ground has relief. MF-14,
   Bulletin 1007, PP 257-A, PP 1024 E, Bulletin 1175 Z, PP 798-B,
   OF-69-309, MF-136, Folio 219 S12, S17, S18, Folio 85 S4–S6, WSP 1358
   C, WSP 1749 A. A top straight across most of the drawing is its frame,
   and the land is looked for below it. Measured before it is built.
6. **Naming on scans** (the 111 placed within the pass limits and held by
   their geology). Of their area, summed over the records, 64% is named by
   a printed label, 42% matches nothing and 1% is named by the legend's
   colours. Three parts, each measured before anything is built:
   - The lines between units not followed (47 records): one polygon holds
     labels of several units (OF-59-90). `regions.py`, scored with
     `tools/polygon_benchmark.py`.
   - Coloured scans named little by colour (Bulletins 1137, 1063-E to M,
     407, PP 748, PP 1471): the scan's colours against the legend's
     swatches, and the tolerance.
   - No legend read (9 records: C-84, C-90, C-95, Bulletin 793,
     OF-85-277).
7. **Maps with no section** (59 of 278). Seven cannot be georeferenced
   (1:1,200 to 1:12,000); 52 found no frame. The Dakotas', Nebraska's and
   Minnesota's were looked at: some have none to find (resistivity
   transects, sections of pits and of element contents), others were
   missed (a faint scan, C-38; small framed sections at 1:240 to 1:960;
   sections from well logs beside a map, WSP 1669-R). Utah's, Nevada's
   and Arizona's 45 are to be sorted the same way first.

**Later:** a plate and its preview read twice (I-2108, I-1981, I-2601); a
second set of letters read on the first set's lines (PP 1267, PP 465);
vector strokes taken for section lines (I-2680, OF-2022-1016); the 193
with no line, whose sections go into `sources/lines_by_eye.json` before
any finder is tried on them (the finders were worked on 2026-12-14 to
17).

**To decide (Blake):** the order (1 to 3 first, proposed); the rule in 4;
and whether to take up one shift per map for folios before 1927 now.
Folios 108 and 219 have 12 reviews 360 to 800 m along their lines. One
shift per map was turned down on 2026-12-08 (a map's sections run nearly
parallel), with folios whose lines run two ways left to decide
(`docs/history/PLAN_LOG_v0.1.0.md`).

### 2026-12-20 (later still): the four checks that crashed run to their end

Blake: "I agree with your proposals. Let's start with the crashes." The
order and the rule for reviews that should fail are as proposed above
(a low-relief review also needs r of 0.5 or more, or a top that is not
flat); one shift per map for old folios is left for later. Item 1.

- **I-2670** (`vtrace.margin_letters`): its face is placed from its
  graticule and has a corner off the page, so a margin strip cut to the
  page was empty, a picture 0 px high that MuPDF would not write. Strips
  wholly off the page are not asked.
- **OF-84-684, OF-84-685** (`labels.ocr_region`): Tesseract's error, read
  by running the check again from the cache, was "Image too large:
  (32817, 301)": the strip under an 80-inch section at 400 dpi, over its
  limit of 32,767 px. A crop that large is read at the dpi that fits; no
  smaller crop reads differently. Tesseract's errors are still not caught,
  so another one leaves its map not finished, where `bsgx status` shows it.
- **I-2725** (`section._vector_fills`): every fill in a frame was a
  pattern's marks, and the body was looked for among none. Now no fills,
  and the section is read from its pixels.
- **Rechecked** (core set and the four, 11 minutes): nothing in the core
  set moved. I-2670 16 records (P a review at r 0.984; 10 fail, on lines
  from vector strokes or 560 to 800 m along: the later item "vector
  strokes taken for section lines"; 5 with no line); OF-84-684 F and G,
  OF-84-685 D and I-2725 A to C read, with no line. No check in the
  database is left not finished.
- The seven states: 830 records, 92 pass, 299 reviews, 236 fail, 203 with
  no line. LESSONS.md (two, under Rendering); `states/NV.md` and
  `states/NE.md` marked.

Next: item 2, heights in metres read as feet.

### 2026-12-20 (later still): scales in metres read as feet

Blake: "Continue". Item 2 of the plan.

- **Why the unit was missed.** The axis reader takes a unit word above
  the top tick, or pairs a feet scale with a metres one 3.28 apart. These
  maps print it otherwise: "Meters" sideways along the axis (OF-84-494);
  "3000 m" on one of two scales side by side at one end, the metres one
  taken at both (OF-79-1656); ticks at 305, 1525 and 2745, round feet in
  metres, no unit (OF-82-1030); no unit by the axis (OF-82-778, SIM-3469).
- **The fix** (`check.py`, `METRES_AS_FEET_VE`): a section that reads 3.1
  to 3.45 times exaggerated and whose heights are misread is read again
  with its scale in metres, and that is kept where the ground fits it
  clearly better, under half the error (as `folio._other_readings`). Its
  polygons' heights go with it; its record has the axes in metres (the
  right one where it is the same scale), so the review page draws it as
  checked, and `scales.metres_by_ground` the two errors. A reviewer's
  factor on the heights stands instead. The three sections drawn 3.2 to
  3.3 times in feet (PP 388-A A, I-2803 A, WSP 1576-B A) have their heights
  right and are not tried.
- **Rechecked** (core set and eight maps, 11 minutes): nothing in the core
  set moved, nor the three. 14 sections read in metres, their RMSE from
  2,500 to 5,300 ft to 26 to 785: **OF-82-778 A to D fail to review** (A,
  C, D passing on placement, r 0.98, RMSE 68 to 73 ft; no legend read),
  **OF-84-494 A and D fail to review** (A passing on placement, r 0.999),
  **OF-79-1656 B fail to review** (130 m along). OF-84-494 B (RMSE 26 ft,
  230 m along) and E, OF-82-1030 A (its left half under the ground) and
  SIM-3469 W to Z still fail: SIM-3469's drawings are slices of a 3-D
  model, flat-topped at about 1,250 m, not the land surface. The review
  page's check of the records agrees with the pipeline's.
- LESSONS.md (one, under Elevation and datums); `states/UT.md`, `NV.md`,
  `MT.md` marked.

Next: item 3, folio strips' sea level.

### 2026-12-20 (later still): folio strips' sea level

Blake: "Go ahead". Item 3 of the plan.

- **The table first.** Each of the 55 strips in the seven states 250 ft or
  more off the ground, with its ends cropped and the reader's lines drawn
  on them. Four kinds: (a) a base height printed along a strip that lies
  aslant on the map, not read: Globe "2500 feet above sea level", Bisbee
  and Clifton "3000", Ray "1000", Tintic "4000", about 17 strips; (b) a
  sea-level "mark" that is the map's linework past a strip's end, inside
  the body, with "Sea level" printed at the base: Central Black Hills,
  about 7; (c) strips whose edges are misread (lines off the strip, across
  another, the strip read from the wrong side), about 17, not a sea-level
  fault and not touched here; (d) Edgemont's and Oelrichs' 250 to 400 ft,
  their sea level read where it is printed, not touched.
- **The fix** (`folio.strip_datum_ft`, `labels.ocr_turned`): where
  `ruled_datum_ft` (level and sideways only, `folio.py:845`) reads no base
  height, the strip's base is read turned to its own angle, both ways, for
  a round number followed by "feet". And a strip whose sea level was a
  mark gets a second reading with it at the drawn base (`base_tried`).
  Both are among `folio._other_readings`, kept only where they fit under
  half the error of the strip as read; and the base reading, with nothing
  printed for it, only where its constant offset is within 1 mm of map
  (the first recheck took it for Philipsburg S1 and S4 and the Little Belt
  Mountains' S8, halving their error and leaving them 1,700 to 2,100 ft
  off; two had become reviews).
- **Rechecked** (core set and the 38 folios with strips, twice): nothing
  outside the folios moved. 28 strips read better, none worse: **Clifton
  S2 and Fort Benton S6 fail to pass**; Globe S2 and S3, Clifton S3 and S7,
  Tintic S2, Central Black Hills S2, S11 and S15, Edgemont S6, Belle
  Fourche S5, Newcastle S4 and the Little Belt Mountains' S3 fail to
  review; Globe S5, Ray S1, Central Black Hills S9 and S13, Newcastle S2
  and others within 100 to 400 ft. Belle Fourche S5 is a review at r 0.05
  on low relief: item 4's rule. The seven states: 830 records, 93 pass,
  316 reviews, 218 fail, 203 with no line.
- LESSONS.md (three, under Folios and small labels); the states' lists
  marked (UT, AZ, SD, WY, MT).

Next: item 4, reviews that should fail (a low-relief review needs r of
0.5 or more, or a top that is not flat).

### 2026-12-20 (later still): reviews on flat ground that are no evidence

Blake: "Go on". Item 4 of the plan. The rule proposed, "a low-relief
review also needs r of 0.5 or more, or a top that is not flat", was
measured before it was built: 49 placement reviews are reviews only on
low relief (r under 0.85, RMSE within 1 mm of map). Of the 16 under r
0.5, the plots show 9 wrong (a flat frame, a box, comb-like and noisy
tops, wrong drawings, a top missing a mountain) and 7 that follow flat
ground within 100 to 300 ft and look right (PP 495-C L at 88 ft, Folio 16
S2 and S4, Folio 157 S3 and S4, PP 495-C E, Folio 56 S6). A fail is not
released, accepted or not (SPEC.md §10). Read as "or", the rule failed
only WSP 1358 C. Blake chose the narrow rule.

- **The rule** (`check._no_evidence_on_flat_ground`): a section that would
  be a review on low relief alone fails where its RMSE is more than the
  ground's relief along the line, or its r is below 0. At small scales 1
  mm of map (780 ft at 1:237,600) is more than such ground's relief, and
  an RMSE "in limits" said nothing. The record's reasons say so. SPEC.md
  §10 (review) updated.
- **Rechecked** (core set and the four maps, 9 minutes): **WSP 1358 C**
  (flat at its frame's base, RMSE 517 ft on 213 of relief), **WSP 1749 A**
  (a box, 199 on 141), **Folio 73 S5** and **I-680 A** (r −0.27, −0.26)
  review to fail. Nothing else moved. The other five wrong ones (Folio 164
  S2 and S5, WSP 1779-W A, WSP 1836 D, Bulletin 713 R) stay reviews, for
  a person to reject.
- LESSONS.md (one, under QA); `states/OR.md`, `NE.md`, `MN.md`, `UT.md`
  marked.

Items 1 to 4 done. Next on the plan: item 5, frames and boxes taken for
the land (measured before built); the strips with misread edges (about 17,
item 3's table) to be added to it.

### 2026-12-20 (later still): frames taken for the land, and strips read from the wrong side

Blake: "Fold that in and start on item 5". Item 5 with item 3's strips
whose edges were misread.

- **Framed sections, measured.** The 28 named in the states' lists are
  four kinds: a straight line in the sky read as the top (a frame's top, a
  FLIGHT LEVEL line: MF-14 A to C, Bulletin 1175 Z, OF-88-699 B, PP 257-A
  A, E, F and others); label boxes standing on the drawing read as steps
  (PP 798-B A, PP 461 I, SIM-3354 F, MF-136 A, B, D); the whole frame read
  as drawing on beige paper, coloured sections getting no allowance for it
  (PP 96 A); and frames holding more than one drawing (Bulletin 1175 C,
  Bulletin 1007 A, PP 1024 E). What marks them is a top with almost no
  relief of its own against the ground's (WSP 1358 C 8 ft on 213, OF-75-625
  R 2 on 2,422); a top merely straight also takes passes on steady slopes
  (PP 495-D N).
- **Tried and not kept**: the scan's rule against a line in the sky
  (`raster.surface_from_pixels`, one row of pixels across 70% of the span
  with paper under it) widened to a line up to 1° aslant, as a turned scan
  spreads a frame over several rows. On the 15 flat-topped maps it made
  Bulletin 1175 Z a review (3,270 ft to 202), put MF-14 A on the land with
  frame remnants standing on it (a fail still), and took PP 257-A E's
  ruled land line across a flat lake plain (162 ft to 229). Nothing tells
  the two apart (the gap under them is about 0.3 in on paper for both);
  reverted, and the 15 rechecked back to as they were.
- **Strips read upside down** (sea level above the line on the page): 31
  in the database, 27 fail, 4 reviews, no pass; mostly read from the wrong
  side of the strip. `_read_strip` reads both sides and kept one; now a
  strip read upside down also gives its other side as a reading
  (`side_tried`), which the check takes only where it fits under half the
  error of the strip as read (Mount Mitchell's strip is printed upside down
  and reads right).
- **Rechecked** (core set and the 38 folios): **Folio 127 S1** (Sundance,
  r −0.30 to 0.946) and **Folio 85 S4** (Oelrichs, 3,178 ft to 136) fail to
  review; nothing else moved. The other upside-down strips read no better
  from their other side: Bisbee S1, S2, S9, Clifton S1, Globe S4, Ray S2
  and Central Black Hills S12, S17, S18 are misread otherwise, and those at
  90° along the face's edge (Central Black Hills S1, S7, Butte's three,
  Oelrichs S5, S6) are margin paper, not strips. Not fixed.
- Left for later, each a fix of its own for one to eight records: label
  boxes on the drawing, beige paper under coloured sections, frames of two
  drawings, margin bands taken for strips.
- LESSONS.md (two); `states/WY.md`, `SD.md` marked.

Next on the plan: item 6, naming on scans (111 records placed within the
pass limits and held by their geology), measured first.

### 2026-12-20 (later still): legends read under their headings; colour naming measured

Blake: "Go on". Item 6 of the plan, measured first.

- **What holds back a section that places as a pass** (292 in the
  database): for 137 a named share under 75% alone, 39 colours that
  disagree with the names, **27 no legend read**, 6 undivided drawings.
- **Colour naming on scans, measured, not changed.** For polygons named by
  a label (9,919 on 794 coloured scanned records), their unit's own swatch
  is the nearest colour for a third of the area (ΔE to it: median 6.7, a
  quarter over 14). The swatches are sampled right (no shift between
  swatch and drawing on average); the units vary. The rule as it is (ΔE
  under 6, the next swatch 6 further) is right on 86% of what it names;
  ΔE 12 with a margin of 4 is right on 84% and names 13% of the unnamed
  area, not 0.6%, and would make 10 placement passes pass; requiring the
  legend's swatch and the drawing's labelled colours to agree is right on
  91% and names 1 to 3%. **For Blake**: a looser rule buys about ten
  passes at about one name in six wrong on what it adds.
- **Legends under their headings** (`check._headed_legend`,
  `_dmu_columns`): where a map has no legend from boxes, its text layer or
  OCR, or its pamphlet, the column under each EXPLANATION, DESCRIPTION or
  CORRELATION heading its scanned plates' OCR reads in capitals is read by
  a vision model (`vision.legend_entries`, as a folio's columns); under a
  DESCRIPTION, that column and each to its right, in full-size pieces 10
  in tall, as a pamphlet's pages are read (`vision.dmu_entries`). A label
  a vision model reads that such a legend lacks keeps its symbol, as a
  symbol the legend lacks (OF-56-38's legend read gave 2 of its units);
  OCR words still must match (kept, Tesseract's hatching read as TT, TTT,
  SS cost I-330 A and OF-85-277 A their passes, tried and undone).
- **Rechecked** (core set and the 42 maps with no legend, five times as
  the parts went in): nothing in the core set moved. **14 reviews pass**:
  I-330 A and B, WSP 1598 D, C-90 A, C-95 A and B, C-121 A, OF-82-778 D,
  OF-85-277 A and D, Bulletin 793 C and F, PP 349-A C, OF-64-108 B.
  None worse; PP 322, Bulletin 1121-M and OF-56-38 name 76 to 99% of their
  sections now (their placement holds them). The seven states: 830
  records, **101 pass**, 307 reviews, 219 fail, 203 with no line.
- Not done: undivided drawings (54 records with the reason, 6 held by it
  alone; `regions.py` and its benchmark); colours that disagree with names
  (39 alone), not looked into.
- LESSONS.md (three); `states/UT.md`, `AZ.md`, `WY.md`, `WA.md` marked.

Items 1 to 6 done. The plan's next: item 7, maps with no section (Utah's,
Nevada's and Arizona's 45 to sort by eye first).

### 2026-12-20 (evening): colours that disagree with names, and undivided drawings, looked into

Blake: "The left for later items seem worth exploring deeper." The two
left from item 6.

- **Colours that disagree with names** (`namecheck.by_colour`: a named
  polygon within ΔE 6 of another unit's swatch and 10 nearer it than its
  own). On coloured scans it flags 10% of the labelled area: half of it
  against a swatch that is the paper (a unit printed uncoloured, Bulletin
  1042-C's quartz veins; a box read white, Bulletin 1131's greenstone),
  where every blank polygon is "in its colour"; 4.5% with both swatches
  coloured, much of it real (a Quaternary label printed on a thin cover
  naming the bedrock body under it: C-89's drift labels on the Fort Union,
  I-1882, PP 292, PP 415; a dike's label naming the body it cuts, PP 416
  G's Tl on the Pinal schist; PP 238's Ppp 71 from its own colour and 3
  from Ꞓm's).
- **Fixed**: a paper-coloured swatch speaks for no polygon (its own
  polygons are still checked). Replayed on every record first: 33 maps,
  65 records less contradicted, none more. Rechecked (core set and the
  33): **I-2541 A, I-2547 A, Bulletin 1131 B, Bulletin 1181-L E, PP 495-D
  A and I-1882 D review to pass**; nothing else moved.
- **Tried and not kept**: counting a blank polygon named for a coloured
  unit as contradicted (I-1882 D's Qc is such a one). Replayed, it took 28
  geology grades from pass to review: pale scanned fills read as paper.
- **Not done, for Blake**: the real disagreements could be acted on by the
  test vector plates already use (`regions.label_regions`, own_swatches:
  a label whose swatch is 10 further from a region than another's within
  6 does not name it), on scans against coloured swatches only. It would
  unname or rename the misnamed bedrock; on scans the colours are noisy
  (item 6), so it wants a trial recheck and a look before it is kept.
- **Undivided drawings**: 119 records are over 20% undivided, nearly all
  scanned line drawings (plain 43, form lines 22) or pale coloured ones
  (45), in few regions each. Looked at (OF-59-90 A, OF-79-1612 B): their
  contacts are dashed or dotted (approximate; hypothetical below the
  surface), and regions are cut along unbroken lines, so they leak through
  the gaps and one region holds several units' labels. Closing those gaps
  is VECTORIZING.md's step 2 (line-first polygons), not built; a milestone
  of its own, scored on `tools/polygon_benchmark.py`.
- The seven states: 830 records, **103 pass**, 305 review, 219 fail, 203
  with no line. The database: 1,991 records, 285 pass.
- LESSONS.md (two).

### 2026-12-20 (evening, later): the plan, brought up to date

Blake: "add these to the current plan". The plan of 2026-12-20 ("a plan
for the fixes from seven states") had items 1 to 7; 1 to 6 are done (the
entries since). What is left, in order:

7. **Maps with no section** (59 of 278; unchanged from the plan): sort
   Utah's, Nevada's and Arizona's 45 by eye first, as the Dakotas',
   Nebraska's and Minnesota's were; then fix the kinds that recur (faint
   scans, small framed sections at 1:240 to 1:960, sections from well logs
   beside a map).
8. **Labels against colour on scans** (from the name check, above): the
   test vector plates already use in `regions.label_regions` (a label whose
   unit's swatch is 10 further from a region than another unit's swatch
   within 6 does not name it), on scans, against coloured swatches only. It
   is for the real disagreements: Quaternary labels on a thin cover naming
   the bedrock under it (C-89, I-1882, PP 292, PP 415), a dike's label
   naming the body it cuts (PP 416 G), PP 238's Ppp. Scan colours are noisy
   (item 6: a unit's own swatch is its nearest for a third of the area), so
   a trial recheck and a look at what it renames before it is kept.
9. **Line-first polygons for line drawings** (VECTORIZING.md, step 2):
   close the gaps in dashed and dotted contacts, node the lines, take the
   faces as polygons. 119 records are over 20% undivided, nearly all
   scanned line drawings whose contacts are dashed or dotted (OF-59-90,
   OF-79-1612). A milestone of its own, scored on
   `tools/polygon_benchmark.py` before anything is kept, and looked at on
   the scans themselves.

**Later**, each a fix for one to eight records (item 5): label boxes
standing on a drawing read as its top (PP 798-B A, PP 461 I, SIM-3354 F,
MF-136); coloured sections on beige paper read whole (PP 96 A); frames of
two drawings (Bulletin 1175 C, Bulletin 1007 A, PP 1024 E); bands of
margin paper along the map face taken for folio strips (Central Black
Hills S1 and S7, Butte's three, Oelrichs S5 and S6); the folio strips read
upside down and wrong from both sides (Bisbee S1, S2, S9 and others). From
the earlier plan: a plate and its preview read twice; a second set of
letters read on the first set's lines; vector strokes taken for section
lines (I-2670, I-2680, OF-2022-1016); the 193 with no line, into
`sources/lines_by_eye.json` first. One shift per map for folios before
1927 (Blake: later).

**Open for Blake**: loosening colour naming on scans (item 6: about ten
more passes at about one name in six wrong on what it adds); proposed: no.

### 2026-12-20 (night): item 7, the maps with no section, sorted by eye

Blake: "ok lets go for 7." Step one of the item: Utah's, Nevada's and
Arizona's 43 maps that gave no section, each map's plates looked at.

- **22 have sections drawn and missed**: UT 7 (PP 80, PP 971, OF-83-725,
  OF-81-247, OF-88-646, OF-91-433, Bulletin 1021-E), NV 10 (PP 401 plate 8,
  SIM-2892, OF-99-533-B, OF-92-681, OF-96-26, OF-84-686, OF-51-89,
  Bulletin 798, WSP 1754, OF-68-342), AZ 5 (PP 655-D, OF-80-788, I-2608,
  I-2662, Bulletin 1141-E). Born-digital ones among them (SIM-2892,
  I-2608, I-2662, OF-99-533-B). **2 have a frame and no letters read**
  (OF-86-438, A and A′ printed plainly) or none printed (OF-98-530). **13
  have none to find** (maps, hydrology, geochemistry, mine plans, trench
  logs, water profiles). **5 are plans at 1:1,200 to 1:6,000** that
  cannot be georeferenced. PP 177 is one PDF of the whole report, not
  looked into.
- **Why they are missed.** The decision model is right about these plates
  ("a section drawn" 0.96 to 1.00), and the vision model boxes the
  drawings (`vtrace.section_frames`: SIM-2892 A, PP 401 A, OF-99-533-B A
  and B, OF-92-681 A). A boxed drawing becomes a section only where an
  elevation axis is read at an end (`section._end_axis`, OCR at 500 dpi,
  then `find_axes`), and none is: ticks every 20 ft (PP 401: 4060′ to
  3940′ read cleanly, and `_round_tick` takes multiples of 50 only);
  labels in kilometres or thousands (OF-99-533-B: 4 to −4); two labels and
  METERS (SIM-2892: 1000 and SEA LEVEL); print too faint for OCR
  (OF-92-681). Older coloured sections print no scale at all (PP 80,
  Bulletin 798), a case of its own.
- **Proposed next**: read a boxed drawing's vertical scale with a vision
  model where OCR gives none (tick values, their places, the unit), as
  letters and graticule labels are read; kept only where the ground fits,
  as every reading is. The sections with no scale printed, later.
- `states/UT.md`, `NV.md`, `AZ.md` have the lists.

### 2026-12-20 (night, later): a boxed section's scale read by a vision model

Blake: "Build it". Item 7's fix.

- **The reader** (`vision.section_scale`, `section._vision_end_axes`): where
  a drawing the vision model boxed has no elevation scale OCR reads at
  either end (`_end_axis`), a strip round each end, at full size, is shown
  to the vision model for its scale: the line's x, the unit (feet, metres,
  kilometres, thousands of feet) and each tick's value and height. An axis
  is made only from two ticks or more, falling down the page, on one
  straight line within 0.04 in. The record says so (`scale_read`).
- **Its unit by the ground** (`check.py`, generalising item 2): a scale a
  vision model read whose heights come out misread is read in its other
  unit too, kept where it fits under half the error
  (`scales.unit_by_ground`, which replaces `metres_by_ground`).
  OF-99-533-B's 4 to −4 is thousands of feet, read as kilometres: 9,008 ft
  of error to 450.
- **Rechecked** (core set and 36 maps: the 22 with sections missed, the
  two with letters unread, the earlier states' misses, item 2's five):
  nothing in the core set that was there moved; it gained PP 237 C, D and
  E (reviews). 32 sections on 15 maps placed with a scale read so: **3
  pass** (OF-92-681 A, OF-96-26 D, WSP 1754 A), **13 reviews** (OF-83-725
  A to F at r 0.99 and up, SIM-2892 A, I-2608 C, OF-80-788 A, OF-60-107 A,
  PP 237 C to E), 16 fail on other things (tops along a frame, OF-99-533-B
  and WSP 1669-R; PP 401 drawn at its own scale; schematic OF-68-342;
  I-2662's sections at 1:2,000). Their plots looked at.
- Still none: sections that print no scale (PP 80, PP 971, Bulletin 798,
  Bulletin 1021-E), and a few with none read (OF-81-247, OF-88-646, PP
  655-D). Later: a section drawn at its own bar scale (PP 401).
- The seven states: 872 records, **106 pass**, 315 review, 235 fail, 216
  with no line. The database: 2,036 records, 288 pass.
- LESSONS.md (one); `states/UT.md`, `NV.md`, `AZ.md` marked.

### 2026-12-21: the full recheck

Blake asked for it to start at 22:28 on 2026-12-20 (scheduled). Every map,
`tools/recheck.py` at ab73ef6 (`RECHECK_MINUTES=120`, the vision and
decision models live): 680 maps in 337 minutes, the largest check 11.6 GB;
none failed, hit a limit or was left not finished. The first since
2026-12-17; it carries the fixes of 2026-12-20 to every map. Logs and
`before.json` in `~/bsg-cross/cache/recheck/20261220-222816/`. **It ran
5.6 hours of the 6 a command may: the next full recheck goes in two
calls.**

- **220 sections changed of 2,245.** 209 are new, nearly all from the
  scale read by a vision model (2026-12-20, night) on maps no recheck
  had aimed at: 7 pass (I-2108 A, OF-81-658 B, GQ-1770 B, OF-84-644 C,
  PP 202 A, B and E), 20 reviews (PP 202 D, PP 226 A, D and E, Bulletins
  543, 1042-N, 1062 and 1127, OF-85-216 A and B, OF-76-527 D and more), 46
  fail, 136 with no line (Bulletin 1087-J alone 48, drill-hole sections of
  a deposit on plates 40 and 41). The plots of the passes and reviews
  looked at: real sections, but for PP 1706's two A's, topographic
  profiles with no geology that the scale reader made sections of (RMSE 2
  and 7 ft; reviews whose geology fails, held out of a release as having
  no identified unit). Later: a profile with no geology is no section.
- Six statuses moved: OF-75-625 A, Bulletin 814 C and Bulletin 956 A fail
  to no line (lines kept on their shape alone, which the flat-ground rule
  of 2026-12-20 now turns down; fails are not released, so nothing is
  lost); OF-90-312 B no line to review; SIM-71661 B and C no line to fail.
- **2,245 records, 295 pass, 809 review, 568 no line, 573 fail.** The seven
  states (Utah to Minnesota): 940 records, 110 pass. FAILED_SECTIONS.md's
  counts and table brought up to date (a row for each state now).

### 2026-12-21 (later): item 8, labels against colour on scans: tried, paused, not committed

Blake: "ok lets go ahead with 8"; paused the same day, a second recheck
being long. The rule is in the working tree (`regions.label_regions`).
**The database's records of 197 maps are from the trial, with its two
faults (below): no release or publish from them until the recheck.**

- **Measured first.** The test vector plates use would touch 326 of 869
  coloured scanned sections. 40 of the polygons it flags, on 25 maps,
  looked at on their sheets: the label wrong on about 36 (a thin cover's
  Qal on the bedrock, a dike's label on its host, a label on blank paper),
  the unit whose swatch matches right on about 15.
- **So the rule on scans**: such a label is dropped, and the swatch does
  not name the region; it takes another label, or the name of a labelled
  region of its colour, or none.
- **Trial recheck** (core set and the maps touched, 197 maps, 65 min): 23
  sections review to pass, no status worse; 20 others' geology goes to
  fail, their names dropped. Of 28 renamed polygons in the new passes, 24
  are right.
- **Two faults.** Blank paper under a drawing loses one wrong label and
  takes another (Bulletins 723 B, 1147-F E and 1087-H A pass falsely):
  `undrawn` knows only white paper, and these sheets are cream, tan or
  green. And a constant of the trial's shadowed `PAPER_L`, so grey regions
  were left out of 15 sections; renamed since, not rechecked.
- **Next**: measure a section's paper from the blank strip above its land
  surface (`paper.py`, `paper2.py`: 2 workers, about 25 min); a region of
  that colour takes no name from colour nor a second label, and `undrawn`
  knows it as paper; recheck the same maps (`ids.txt` and the core set:
  about 65 min at 14 GB, 95 at `--memory 8`); look at the new passes again
  (`compare.py`, `draw2.py`). The scripts, the pictures and the records as
  they were before (PP 416's excepted) are in
  `~/bsg-cross/cache/recheck/20261221-150238/item8/`.

### 2026-12-21 (evening): games-1 draws as the Mac does; whole checks still differ

Blake: get games-1 to take some of the rechecks. Step 1 of four, the drawing.

- **The cause was fused arithmetic.** PyMuPDF's Mac library holds 3,694
  fused multiply-add instructions, its Linux library none. The stock Linux
  library drew 20 of the core set's 154 plate pages differently (167 of
  4,466 pictures; 19 of 72 maps). The same source built with clang and
  fusing on: 2 pages, both JPEG 2000; with OpenJPEG's SSE code off too:
  **none**. A control built the same way without fusing drew as the stock
  one does. On 172 pages of 106 maps outside the core set: 17 differ with
  the stock library, none with this one. `tools/build_mupdf_linux.sh`
  builds it (44 s) and puts it in a checkout's `.venv`.
- **The core set checked on games-1**, cached readings only, at a6bebb2 in a
  checkout and home of its own (`~/bsgx-recheck`), against the Mac's
  records of the last full recheck: the same 207 sections; 72 differ by
  less than one part in a million, 135 by more, 14 change status (13 a
  pass to a review). 280 vision questions went unanswered on 50 maps, no
  classifier question.
- **What still misses is the shrinking.** On nine of those maps the Mac
  missed none and games-1 64; 43 of the 64 were of a picture the same as
  the Mac's until `cv2.resize` made it smaller. The other 21 are not
  traced. Most of the 135 are a legend or labels not read; a few traces
  move by centimetres (OF 119158's) and are not explained.
- **It took 33 min**, 1.7 checks at a time: checks were started by the Mac's
  peaks (to 8.7 GB), and games-1's are at most 3.2 GB. Its own are on
  record there now. A check costs it about twice the processor time (54
  min for the set, 28 on the Mac). Not run again since.
- **Next, Blake's to choose**: step 2, readings of a shrunk picture found by
  the picture before it was shrunk (`vision.ask_image` has such an index,
  `at`; the Mac fills it as it checks, asking nothing again); then the core
  set on both again. Then step 3, `tools/recheck.py` sending maps there.

### 2026-12-21 (night): readings of a shrunk picture found on either machine; games-1 within 9 sections of the Mac

Blake: go ahead with step 2.

- **`vision._shrink`** makes a picture small enough to show and says what it
  was before; a reply whose picture isn't in the cache is looked up by that
  (`at`, the index vtrace's tiles had). The 21 misses not traced before were
  nearly all what is asked next when a legend's reading is missed.
- **On the Mac**, the core set with cached readings only: 207 records, every
  field as it was, no question unanswered; 375 entries added to the index.
  Only maps checked on the Mac since have entries: the rest are filled by
  the next full recheck.
- **On games-1**: 8 questions unanswered on 3 maps (280 on 50 before); 161
  of 207 records within one part in a million, 46 not, one changes status
  (OF 2364's S1, a pass to a review). By what `tools/recheck.py` compares, 9
  sections on 6 maps differ. Six of the nine (2299, 2364, 2435) are folio
  strips whose labels went unanswered: a strip is straightened from its
  corners, and numpy's last digit there is not the Mac's. The other three
  (12743 A, 2304 S1, 2454 F) are a polygon or more read differently, not
  looked into.
- **11.3 min** for the core set there (33 before, started by the Mac's
  peaks), 8.1 on the Mac the same evening; never less than 6 GB free, so
  more could run at once.
- **Next, Blake's to choose**: step 3, `tools/recheck.py` sending maps to
  games-1. A map keeps to one machine, so a change shown is the code's; one
  with a question unanswered there is checked on the Mac instead; the few
  too large for it stay here. Item 8 first: 197 maps' records are its
  trial's.

### 2026-12-21 (night, later): rechecks go to games-1: `tools/games.py`; not yet its first full run

Blake: develop on the Mac, send every recheck to games-1, which may make
vision calls; no recheck split between the two. In place of step 3 above.

- **`tools/games.py`**: `recheck` sends the code as it is here, uncommitted
  changes too, and starts `tools/recheck.py` there; `watch`, `status` and
  `changes` follow it; `take` brings its records into this machine's database
  and `out/`. A run checks into a copy of the records last taken, so a trial
  not taken changes nothing on either machine. Tried with five maps and the
  core set, taken into a copy of this machine's records, not the real ones.
  The first copy took 13 min (12 GB of sheets), the next 45 s.
- **WSL shuts down** some 15 s after the last connection ends, and what was
  left running with it: Windows itself starts the run, which then goes on
  with nothing connected (tried for a minute).
- **OpenCV built as MuPDF was**: 10 of 1,030 shrunk pictures of real plates
  differ from the Mac's, by one pixel each (801 with the stock library);
  straight lines, distances and turned pictures none (11, 86 and 86 of 86).
  So games-1 uses the readings the Mac has, with no full run here first.
  The core set's records there are what they were before it: 9 of 207
  sections still differ from the Mac's, six of them for the 8 questions
  unanswered.
- **Tesseract was another version there** (5.3.4; 5.5.3 here): on 35
  clippings of plates 2,216 differences over 3,016 words, 9 with 5.5.3.
  445 of its readings had come into the caches here with a trial and were
  taken out again. `tools/build_as_mac.sh` (`build_mupdf_linux.sh` before)
  puts all three in a checkout, and `recheck` stops if the versions differ.
- **Next**: `claude` logged in on games-1, and the classifier's token there or
  its cached answers only, both Blake's; then a full recheck there at this
  commit, overnight, taken as its own records and the Mac's; then item 8
  against those.

### 2026-12-21 (night, last): the first full run on games-1 started, not yet taken

- `claude` is logged in there and the decision model's token is in place
  (Blake's OK). The 8 vision questions without an answer were asked, and six
  sections gained their units: of the core set's 207 sections 6 now differ
  from the Mac's, none in status.
- `games.py recheck` asks `claude` something before it starts: `claude auth
  status` says "logged in" of an expired login too. It copies five things at
  once, not ten, which Windows' SSH server had refused.
- **Every map at 2171d92 started at 18:57**, about 8.5 hours by the last
  run's times: memory, not processors, holds it back. The Mac's records are
  still the item 8 trial's for 197 maps until it is taken.
- What a session needs to finish it, and notes on the machine, are in
  `~/bsg-cross/notes/games-1/README.md`, outside the repository.

### 2026-12-21 (night, after that): a check stops where 3DEP doesn't answer

- On games-1's full run 3DEP answered some batches with 504. 13565 crashed:
  all the ground under one of its lines was missing (`compare` in
  `check.py`). 4154 (PP 152) went on with part of it and counted as done.
- A batch is now asked seven times over about two minutes, not four over 14
  seconds; then the check stops with "3DEP did not answer", as it does at
  the vision usage limit, and the map is left marked as not finished, so a
  release holds it out and a recheck lists it. The review page asks three
  times and says so.
- Tried against a stand-in that always answers 504, and on 13565 and 76688
  by hand: the records as they were but for one number. A line tried for
  13565 B and turned down fits at r 0.12, not the 0.57 on record: the check
  of 12-20 had lost a batch there too. Its status is the same.
- Eight checks here since 12-17 had lost a batch, five of them while a line
  was tried and turned down, which the record does not show. 13565's is the
  only one that was its map's latest check, and none of the 1,677 records
  with a profile has ground missing.
- games-1's run has the code from before this: the maps whose logs say "3DEP
  batch failed" are to be run again once it is taken.

### 2026-12-22 (overnight): five northern states run, all 40 maps

Blake, 2026-12-21: "I'd like to add some more states across the north. So
Michigan, Illinois, Ohio, etc.", then "Run unattended overnight". Wisconsin,
Michigan, Illinois, Indiana and Ohio, on the Mac while games-1 had its full
run, the pipeline as at 56f123d, nothing changed. Only USGS maps with a
listed plate; the state surveys' licences are not checked.

| | Maps | Records | Pass | Review | Fail | No line |
|---|---|---|---|---|---|---|
| Wisconsin (`states/WI.md`) | 10 | 20 | 1 | 10 | 6 | 3 |
| Michigan (`states/MI.md`) | 18 | 60 | 2 | 14 | 24 | 20 |
| Illinois (`states/IL.md`) | 2 | 3 | 0 | 0 | 1 | 2 |
| Indiana (`states/IN.md`) | 8 | 11 | 1 | 9 | 1 | 0 |
| Ohio (`states/OH.md`) | 2 | 6 | 0 | 5 | 1 | 0 |
| **All five** | **40** | **100** | **4** | **38** | **33** | **25** |

- **There is little more of the USGS's here**: 73 of the five states' 498
  maps with sections are its, 40 had a plate to add and none is left. The
  other 416 are the state surveys', 202 of them Illinois's.
- **Indiana's lines are right and its geology is not**: ten of eleven coal
  sections fit within 50 m along at 4 to 23 ft, and are line drawings on
  white or yellow sheets, one name over all of them or none.
- **Two of the four passes are wrong on their geology**: C-17 A (Indiana), all
  of it named for a till whose legend box is white, and WSP 1878 C
  (Wisconsin), 83% of it named for one of three formations.
- **Seen and not fixed**: words over the ground taken
  for ground (PP 511, 513, 769, 788, OF-73-280); legends read in part; the
  wrong one of two disagreeing height scales used (PP 511 F, 1,000 ft low,
  otherwise r 0.986); a detail map laid on the quadrangle's bounds (B 1044, six
  sections); a scale bar for the sections not read (PP 218); sections named
  by places (PP 1691, WSP 1779-U).
- Cost: 142 files, 1.1 GB, 4.3 hours, 4,312 vision readings (about $69 at the
  API's price). `state.py` counts every call made on the machine while it
  ran, another job's too; the figure here is from each map's `caches.json`.

### 2026-12-22 (morning): games-1's first full run stopped at 122 maps: it was waiting for ground the Mac already had

Blake: "This rate is not really workable." Twelve hours in, 114 of 680.

- **Not the machine**: the check running had computed for 10% of 45 s and
  waited for 3DEP the rest. 3DEP took 4 to 12 s a request from both machines,
  for 2 points as for 200, with 502s; its plain page took 0.25 s. No 429 and
  no limit in its headers, and three requests at once took no longer than
  one: slow for everyone, as far as can be told, not holding us back.
- **1,859 of the 1,934 requests it had made were for points the Mac had asked
  for**, the same to 1e-9 degrees, and the heights the same to the last digit:
  the cache goes by the request's exact digits.
- **Now a reply is found by its points** (`dem._known`): by their number and
  ends to 1e-6 degrees, then taken only if every point is within 1e-8 (a
  millimetre). On 1,500 replies with the points moved in the last digit and
  the network shut: 1,496 found, every height the same, 4 not found (two lines
  between the same ends); moved a metre, none. `games.py` writes the index for
  what is cached before each run. On the Mac nothing changes: its own
  requests are still found first, by their digits.
- **The run is started again from this commit**, with the five new states'
  maps, and with the memory 121 of the maps took there in place of the Mac's.

### 2026-12-21 (night): item 8 taken up again: the sheet's own colour; tried on 57 maps, not rechecked, on a branch (`item-8-paper`)

Blake: pick item 8 up again. Both faults of the trial are dealt with, and a
third found on the way (`regions._paper`, `segment_image`, `label_regions`). The
recheck waits for games-1's full run to be taken.

- **The sheet's colour is measured**: the commonest colour of the picture
  above a section's land surface, on 1,214 of 1,216 scanned sections. The
  median of all of it, and of a strip just above the land, were tried too:
  they differ by over 3 on 22 sections, where another drawing or the map
  stands above the land (PP 349-C R, PP 292 A). Bulletin 854 A's is still
  wrong. On 333 of the sections the sheet is not the white `undrawn` knew.
- **A region within 5 (CIELAB) of it is paper**, and takes no name from
  colour, nor a second label once its own is dropped. Of the 20 largest
  such names on 20 maps all 20 were wrong, most of them the blank sheet
  under a drawing.
- **On a coloured section no label names paper whose unit the legend prints
  in colour** (10 or more from the sheet's colour): the label belongs to the
  drawing, which stops above. Found by sorting by eye the 38 passes on
  coloured sheets that were over 40% paper named by a label: **22 are blank
  sheet and no pass** (PP 931 B and E, Bulletins 1131 B, 1181-L E, 1111-F D),
  14 are units printed uncoloured or pale, 2 (I-330 A and B) can be read
  either way. The largest such name on each of 40 maps: 3 right (WSP 1598
  A's Te, I-2540-A D's fnd, Bulletin 1147-F E's Ts), 4 half right, 33 wrong.
  Not on line drawings, where the names are mostly right.
- **`undrawn` knows it**, with ink up to 0.06 on a coloured section (0.04
  before, still so on line drawings). The ink of blank sheet runs on from
  0.001 to 0.059 with no clear gap above it.
- **57 maps checked by hand** in a home of their own (317 sections; cached
  readings; placement moved on none). Before item 8 to now: 15 review to
  pass, 14 pass to review, 10 of those 14 by the rule for labels. One of the
  15 is false (PP 516-D A, below).
  Against the trial, 5 passes are reviews again: 723 B's kind of fault in
  Bulletins 1087-H A and 1147-F E, PP 292 D, and PP 202 B and WSP 1598 D,
  which passed before item 8 too, on blank sheet named Qg and Qcg. Bulletin
  723 C is a new pass; 723 B passes again, now without its paper.
- **What it removes was looked at**: 41 sections lose a polygon, 40 of them
  blank sheet only. PP 415 C also loses a piece of 3% that may be valley fill.
- **Of the 22 false passes**, 10 are reviews now, 4 pass on without their
  blank sheet (I-2547 A, I-2201 A and B, I-2541 A), **6 still pass on it**
  (PP 202 A and E, PP 516-D A, I-680 B, Bulletins 877 C and 944-C D), and PP
  152 Q and R were not tried (20 minutes for the map). In the 6 the unit's
  own swatch is within 9 of the sheet's colour, so nothing in the colours
  tells it from blank sheet. None of the 16 others lost its pass.
- **What the rule costs**: right names on units left uncoloured (the three
  above), and regions that are part unit and part sheet (Bulletin 1111-F A's
  pꞒn, a brick pattern over blank sheet, 35%: pass to review).
- **Next**: when the full run is taken, `tools/games.py recheck --core --ids`
  with `item8/paper_ids.txt` (276 maps with the core set, two fifths of a full
  run by time); `item8/compare.py` and a look at the new passes; then commit
  on `main`. The ink limit can also move sections on some 190 more maps with
  white sheets, which only a full recheck covers.
- While trying it, 29 records of ten maps were deleted from `out/` by checks
  run in a copy of the database (LESSONS.md, "Speed", has the warning). They
  were made again with the code that made them: the same status and fit in
  all 29, the same 570 polygons and names on the eight maps of the trial.

### 2026-12-21 (night, later still): item 9, undivided line drawings: tinted sheets, leaks and dashed contacts; tried on 1,076 scanned sections, not rechecked, on a branch (`item-9-line-drawings`)

Blake: no other recheck until games-1's full run has finished; go on with
what follows item 8. On top of `item-8-paper`. VECTORIZING.md, "Step 3,
continued", has the method, the scores and what was tried and not kept.

- **Four causes, not one.** Dashed and dotted contacts are the third; before
  them come tinted sheets not known for line drawings, and units leaking
  together round solid contacts. The fourth, labels on leader lines counted
  in the unit beside them (OF-89-309, OF-93-297), is naming and is left.
- **Benchmark**: line drawings 0.74 to 0.76 and, scanned, 0.71 to 0.72; on a
  tinted sheet 0.14 to 0.72; with dashed and dotted contacts 0.42 to 0.66 and,
  scanned, 0.45 to 0.63, their lines closed. Coloured and patterned as they
  were. The tool has the three new conditions, takes the sheet's colour, and
  runs four sections at a time.
- **On 335 scanned line drawings**, divided and named again from their records
  and cached readings (no check): over 10% undivided 117 to 72; of the 100
  placed as a pass, geology failing 37 to 31 and passing 34 to 38, by one
  measure throughout. Against what they are graded now, 39 pass and 38 would:
  five new ones, looked at and right in the main, and six gone, four of them
  false (OF-81-658 B and D, OF-89-212 B, OF-89-351 A), one at the line
  (OF-89-309 C), one a loss (Bulletin 793 C).
- **A check of four maps** in a home of its own (OF-81-658, OF-82-778,
  OF-83-725, OF-94-591; 18 sections): placement moved on none; OF-82-778 A and
  C and OF-94-591 A review to pass, OF-81-658 B and D pass to review.
- **The other 741 scanned sections**, the same way: 16 change; of the 290
  placed as a pass, 146 pass on their geology and 55 fail, before and after.
  The first rule for a tinted sheet had taken 127 of them, coloured, for line
  drawings and cost eight more passes; it takes two tests now. (The four maps
  checked are the same by either rule.)
- **Found on the way: legends read in part.** On 201 of the 335 the vision
  model reads unit labels the legend as read lacks, 3,558 of them. They now
  count against a region they are printed in and still name nothing. With the
  shapes right, this is what keeps most of these sections from passing
  (OF-81-658, OF-89-212, OF-89-351, OF-59-90).
- **Next**: item 8's recheck first, on its own; then this one's, with
  `cache/recheck/20261221-150238/item9/ids.txt` (129 maps, those the trials
  changed); then a look at every new pass.
  Proposed after that, as item 10: the units the legends lack, from the
  sheet's own explanation or the text's description of map units.

### 2026-12-22 (morning): item 10, units the legends lack: legends completed, unknown labels heard, thin cover kept off thick rock; checked on 316 maps in a copy, not rechecked, on a branch (`item-10-legends`)

Blake: build item 10 while games-1's full run goes on, and check on the Mac,
in a copy, meanwhile. On top of `item-9-line-drawings`. The copies' checks
read cached 3DEP and OCR; nothing of the real records was touched.

- **What was wrong.** On 1,076 scanned sections the vision model read 2,562
  labels of 633 kinds that the legends lacked, and they were dropped before
  naming: the bed each stood in was a neighbour's to name (Bulletin 1137 B's
  Navajo sandstone, labelled Jn three times, was Qs from a dune's label).
- **Legends completed** (`check._completed_legend`): where a section's label
  names a unit the legend lacks, the map's text and what its scanned plates
  list under a legend heading are read, and the unit is added if one of them
  has it. Headings set letter by letter or misread are found
  (`_legend_headings`), and the columns beside and below them are read too. 214
  maps' legends gain 1,754 units.
- **Unknown labels are heard** (`units.unit_shaped`): a label the legend still
  lacks holds its region, which is left without a name. Symbols written
  another way (the barred C as a euro, IP as P, small l as I, the Triassic
  ligature as Tk) are matched where one unit alone fits.
- **Thin cover**: a Quaternary unit's labels that all stand at the land surface
  name no region 0.2 in thick or more, unless it is in the unit's own colour;
  a unit whose legend box is the sheet's white has no such colour (WSP 1771 A).
- **Undivided** also where labels of four or more other units, more of them than
  its own, are printed in a region (`geology.OTHER_UNITS`): thin beds are
  labelled once. OF-59-90 D had come to pass as one region named Ꞓwb over 85%
  of it, eleven other units' labels in it.

**The check**: the core set and the 275 maps the trials changed (316 maps,
1,173 sections, 2.5 h), then the 28 maps with a region the last rule can touch
again. Against item 9's records, over all 2,245:

|  | item 9 | item 10 |
|---|---|---|
| pass | 304 | 369 |
| review | 800 | 735 |
| fail | 573 | 573 |
| no line | 568 | 568 |
| geology passing | 674 | 799 |
| geology failing | 406 | 318 |
| geology failing, of the 571 placed as a pass | 98 | 55 |

- No line, fit or placement moved, and no record came or went. 805 sections
  have other names or shapes.
- 81 gained a pass, 16 lost one. **Lost**, all looked at: twelve or so rightly,
  a false name over blank paper, over other rock or over several units
  (PP 495-D P, Bulletin 1027-B A, C-23 C, C-63 A). PP 594-M D and WSP 943 C
  are at the 75% line. Two are losses: PP 297-F D (`am`, a word OCR read, over
  four labels bs; eight of its legend's boxes read light grey) and OF-82-778 A
  (Oj named Tel, and 15% of it undivided).
- **Gained**: of regions renamed, 70 drawn at random, some 52 were better, 15
  neither and 3 worse. The eight passes the trials had not foreseen were
  looked at: seven right (Bulletin 1111-G B's Fort Union formation, Tfu, had
  been Till), and OF-59-90 D, which the last rule takes back.
- **On forty maps none of this had seen** (the five northern states', the same
  night): geology passing 26 to 34 and failing 17 to 23 of 75; passes 4 to 3,
  the one lost a false one (C-17 A). Six of the new failures are one plate
  rid of a name on blank paper; Bulletin 1044 A and B are worse, for the reason
  below.

**Tried and not kept:**

- Holding no colour against a label where a map's beds are mostly far from
  their boxes, for legends whose boxes are in two tones, outcrop and covered
  (Bulletin 1044 A and B, 1077 A): 28 sections change, about 7 better and 5
  worse, a false pass among them. Reading both tones is the remedy.
- Blank regions named by the nearest label alone: 140 sections change, as
  many worse as better.
- Undivided from three other units' labels: takes 24 passes of 556, many a
  label set beside its bed. Four takes 10, looked at and right.

**Left, and proposed:**

- **Blank sheet under a coloured drawing is counted as rock without a name.** A
  drawing that stops short of its frame's base leaves paper in the body, and
  its share named falls. Blake took the strict rule the same day: next entry.
- Both tones of a two-tone legend box.
- A drawing filled with ruling or halftone comes out in slivers (item 9;
  Bulletin 793 C): its pattern has to be known first.
- **Next**: games-1's full run compared and taken, then items 8, 9 and 10
  rechecked there together (next entry).

### 2026-12-22 (midday): blank sheet under a coloured drawing left out (Blake's strict rule); one recheck for items 8 to 10 (`item-10-legends`)

Blake: "add the strict rule", and rechecks in series are too slow. `main` is
merged into the branch, so it has the 3DEP fixes.

- **The rule** (`regions.below_drawing`): on a coloured section a region in the
  sheet's colour that reaches the base, touches the land surface along less
  than a twentieth of its width and has under 10% ink in it is not rock, where
  nothing names it. The limit was 6% (item 8), and still is where a label from
  outside names it.
- **Two guards, found by looking at the 23 geologies it would have changed.**
  Some of that "blank" sheet is rock left uncoloured. It says so in words
  (PP 461 A, "Paleozoic and/or Cretaceous rocks") or by units' labels printed
  over 0.15 in clear of anything drawn (Bulletin 1205 B and C, 16 and 6 of
  them); labels nearer than that are pulled down from the drawing.
- **An error of item 8's put right**: a label of a unit the legend lacks didn't
  keep its region from being left out, as a listed one's does. OF-92-280 A had
  lost three blocks labelled DOs and passed.
- **Checked** on the 79 maps with such a region, in a copy (354 sections in the
  last 74, 34 min; five maps again after the last change): no line or
  placement moved. Over all 2,245 records passes 369 to 374, geology passing
  799 to 814. From the rule itself: Bulletin 1078 A, C and D and Bulletin
  1142-K A, looked at and right. C-58 A and C-131 A pass by items 8 to 10,
  which had not been run on them. OF-92-280 A is a review again.
- **Open, for Blake**: under some of these drawings is rock named only in words,
  which no legend lists ("Jurassic rocks, undivided", "Pre-Mississippian
  rocks"). Item 8 leaves it out as blank. Counted as unnamed rock it would take
  eight passes: Bulletin 1063-B A, 1063-I C and 1181-S A, C-57 A, C-58 A,
  C-80 A, C-95 B and I-2108 C. Better than either: a polygon named in the
  words printed there.
- **One recheck, not three**: the Mac's checks have told what each item does, so
  games-1 is to run the branch once, on the core set and every map items 8 to
  10 and this rule can touch, with the five northern states' (442 maps, 6.8 h of
  processor time against 11.9 for the three in turn). The list is
  `cache/recheck/20261221-150238/combined/ids.txt`.

### 2026-12-22 (afternoon): rock named only in words takes its name from the drawing; checked in a copy, not rechecked on games-1 (`item-10-legends`)

Blake, on sections whose rock is named only in words (the last entry's open
question): let them pass for now, "then have the pipeline name those areas from
the printed words". Built (`wordnames.py`).

- **What it does**: where OCR reads a word such as "rocks" or "Formation" in a
  region of a scanned section that has no name, the vision model reads the
  names there (`vision.rock_names`). A region with one name takes it; one with
  several is divided between them by the lines drawn in it. A name the legend
  has gives its unit, a symbol printed beside it is the unit's, and else the
  unit's symbol is the name itself. Records say `printed_name` (SPEC.md §8.1,
  §10.2; the rules and what they come from are in `name_in_words`).
- **60 sections have such names** (165 polygons), on the 45 maps where OCR
  reads such a word in unnamed rock. Over all 2,245 records passes 374 to 377,
  geology passing 814 to 829 and failing 317 to 310. No line or placement moved
  and no section lost a status. The new passes: C-61 B, Bulletin 1063-I B and
  GQ-438 B, all three right against their scans.
- **Two errors that only the pictures showed**, both put right. Beds drawn in
  such a region without a name were dropped as blank sheet, which raised the
  share named (C-90 B .87, now .79): a part with a line drawn under it is rock,
  and counts as unnamed. And GQ-438 A's "Pre-Tertiary rocks" took in the
  patterned lava beside them: a name stays on the colour it is printed on.
- **Checked**: the 45 maps (20 min); after the two corrections, their effect on
  the regions of all 65 readings of such sections, which changed five; those five
  maps again with the core set (213 sections, 11 min). One core section moved,
  I-330 B, a pass before and after: a quarter of it is Qg now, as it is
  labelled, and was Qal. That is item 10's doing, not this.
- **Open**: names at the end of a leader line in blank sheet give the wedge
  between two such lines a name (PP 495-C R, three small ones, 0.3% of it).
  Names in 24400's halftoned drawing reach only slivers, as its symbols do.

### 2026-12-22 (afternoon, later): items 8 to 10, the blank-sheet rule and names from words are on `main`; what games-1 is for

Blake: games-1 was stopping work from catching up, not speeding it up. Yes: a
run of every map takes as long there as here (about 5.5 h), and since
2026-12-21 every merge waited for one. From now on the Mac's checks decide a
merge (the core set and the maps a change touches, in a copy of the records),
and games-1 runs every map overnight and before a release. What a merge breaks
outside the maps checked shows the next morning, before anything is released.

- **Merged** on the Mac's checks (this log, 2026-12-21 night to 2026-12-22):
  over 2,245 records in the copy 377 pass. The records in use are still the old
  code's until games-1 has run every map on this code: no `release` or
  `publish` before that is taken.
- **Leaving maps that pass out of a recheck was measured, not done**: the 70
  maps on which every section passes take 6% of the time, and passes are where
  three regressions in a day were (LESSONS.md).
- **For Blake, not built**: (1) a recheck that starts from saved placements,
  for changes to naming only. Naming, with polygons, faults and the plot, was
  23% of the checks of 14 maps (5 to 72% a map), and no placement moved in any
  check of items 8 to 10. Opening the plates is in the other 77% and has to be
  done again, so it is less than four times as fast; how much less is not
  measured. (2) `tools/recheck.py` starting small maps while a large one waits
  for memory: 4.5 h to 4.0 for every map on games-1 in simulation.

### 2026-12-22 (afternoon, later still): `tools/recheck.py` starts small maps while a large one waits for memory

Item (2) of the last entry, asked for by Blake. Maps start slowest first, and
one that did not fit in the memory left held back all those after it. Now a
map after it starts if it fits and does not put it off: it will have ended,
by its last time, when the large one can start, or fits beside it
(`next_to_start`).

- **Chosen by simulation** on both machines' recorded times and peaks. Every
  map on games-1 269 min in order, 239 starting whatever fits, 230 by this
  rule; on the Mac 501, 418 and 417; the core set 9.8, 8.4 and 7.9. With each
  time off by 25% it still comes first. Starting whatever fits also leaves the
  largest maps to run alone at the end.
- **Checked** on the core set and five maps, in a copy: no section changed of
  213, 8.4 min against 10.7 the same morning, with some other checks running
  beside it.

### 2026-12-22 (12:36): games-1's first full run ended and was taken

Run `20261222-072236`: all 720 maps at `51ead2f` (before items 8 to 10), 5.2 h,
no failure and no map left unfinished. It is the baseline that tonight's run of
the merged code is compared with, and it puts back the records of the 197 maps
the stopped trial of item 8 had left on the Mac.

- **Against the Mac's records** 67 sections of 2,345 differ. 23 are on those 197
  maps: PP 416 N, pass to review, and the names on PP 416 E, G and M are item 8's
  absence (the Mac gives games-1's values, section for section, with that code).
  The other 44 (2%) are readings: a picture drawn a little differently on the
  other machine is asked about anew, and answered a little differently.
- **Five statuses**: beside PP 416 N, 20893 E (review to pass), GF-55 S6 (pass to
  review: 10 of its 15 regions named, not 12), I-2801 A (review to no line, its
  geology a fail before) and OF-75-625 D (no line to a fail). 13523 lost a
  section that had no line.
- **A pass that turns on one reading** is what S6 is: at 77% named, two labels
  read otherwise put it under the 75% a pass needs.

### 2026-12-22 (evening): the API, step 2: what's beneath the point

Blake: "lets expand on the api and what data it can return". The next step
the plan had, in `~/Programming/bsg-cross-api` (not pushed, nothing
deployed), over release 0.3.0 as it is loaded.

- **Three endpoints**: `/v1/beneath` (the column of units at the nearest
  place on each of the nearest sections, 5 km by default),
  `/v1/sections/{id}/column?x=` (the same anywhere on one section) and
  `/v1/sections/{id}/units`. Cut from the full records in R2 when asked
  for: a record parses in 0.2 ms, 6 at worst, so there is no new table.
- **Printed lines are not gaps.** The polygons stop at the lines between
  them, 0.13 mm of paper at the median on scans. A gap up to 1 mm of map
  is closed at its middle; a wider one is a blank layer. Depths are from
  the drawn land surface, so a height error in the drawing cancels.
- **Checked** (`scripts/check_column.py`): 2,945 columns on all 589
  sections, 72,224 depths looked up in the polygons with shapely, no
  disagreement; three errors made on purpose were each caught. Four
  columns drawn over their printed sections line up.
- **Seen, not fixed (the pipeline's):** 328 of the 2,423 age texts of
  units drawn in 0.3.0 are a heading or another unit's line, not an age
  ("TWIN CREEK LIMESTONE (UPPER AND MIDDLE JURASSIC)" on the Thaynes), on
  14 maps and 29 sections, 19 of which pass their geology: the grade
  doesn't look at ages. Nine of them have a numeric age. 2,708 of 4,402
  drawn units have no numeric age at all, though most symbols begin with
  their period's letter. And about 1 column in 100 starts with the ink of
  the ground line, read as an unidentified unit (NGMDB 110069 A).

### 2026-12-22 (13:15): a recheck that starts from saved placements (`--saved`)

Item (1) of the afternoon's entry, asked for by Blake. A change to how polygons
are drawn, named or graded no longer has every section found and placed again:
`bsgx check --id N --saved`, `tools/recheck.py --core --saved`.

- **How**: `check_map` is in two parts now. `_placements` finds a map's sections
  and places them, and gives each as it is placed; polygons, names, faults and
  grades are done from that. Every full check keeps what the first part gave
  (`cache/placed/<ngmdb_id>.pkl`, 0.8 MB a map), and `--saved` starts from there
  if nothing the placement went by has changed since. If something has, the map
  is checked in full and the run says what it was.
- **Nobody says which kind a change is.** The functions that ran while a map was
  placed are noted as they run, and a hash of each is kept, with the constants
  and classes it names, the settings, the package versions, the sheets and a
  reviewer's lines and heights (`placed.py`).
- **Same records**: on the core set and five maps, 289 files (records and plots)
  are the same byte for byte or field for field from saved placements, in full,
  and by the code before this. 3.0 min against 8.9.
- **Tested the other way too**: with every function and constant a map's
  placement does not list made to fail, all 72 core maps are placed the same
  (`tools/placed_test.py`, 5 min). Of 16 deliberate changes, a comment, a
  docstring, naming code, the geology's grade and a reviewer's name left all 76
  placements standing; a change to `vtrace.bent_line` ended 13, to
  `raster.render` 66, to a verdict's threshold all 76, and a reviewer's height
  only that map's. One got through at first, an import made to bring in another
  function under the same name, and is caught now.
- **Limits**: placements exist for maps checked in full since this was merged.
  Tonight's run on games-1 makes them for every map, and `games.py take` brings
  them (not tried yet). A release is still made from full checks.
- **For Blake, not built**: the same record says which maps a change to placing
  touches (13 of 76 for `bent_line`), so a recheck could pick its maps by it; and
  the review page could use `--saved` when a name is saved.

### 2026-12-22 (13:40): the plan, two items added: unit ages, and names against Macrostrat

Items 1 to 10 of the plan are done (7, maps with no section, on 2026-12-20:
the 43 sorted by eye and their scales read; what it left are sections with no
scale printed, PP 80 and Bulletin 798, and at a scale of their own, PP 401).
Added by Blake:

11. **Unit ages** (from the API's log entry of today): wrong and missing ages
    in the legends and their links. In work on the branch `unit-ages`.
12. **Unit names against Macrostrat and Geolex**, after 11. Measured on release
    0.3.0, 2,447 units drawn, a unit counted once a map:
    - 443 have a Macrostrat name link (18%) and 517 a Geolex one (21%). About
      1,176 have a formation's name to look for; the others are "Alluvium",
      "Andesite" and the like.
    - `units.base_name` knows a rank only as "Limestone": "Mowry shale" and
      "MADISON LIMESTONE" are no names to it. With any capitals some 783 units
      would link to a name whose age fits, 358 of them new.
    - A link goes by the name alone, up to five of them. Against the units'
      ages, 387 of 430 are all right, 33 partly and 10 not at all (Vermont's
      Ordovician Orwell Limestone as an Eocene Orwell Member). Of 60 at random,
      33 are in a Macrostrat column within 150 km of the map, 11 within 500, 3
      further, 13 in no column.
    - To do: ranks in any capitals; no link to a name of another age; the
      nearest first, by Macrostrat's columns. Whatever is changed is made when
      a release is built, so no map is checked again for it. SPEC.md (§5.5,
      `MapUnitLinks`) first.
    - 2 of the 233 released maps were found among Macrostrat's 876 sources, by
      title and year, so links to its maps would give little.

### 2026-12-22 (15:30): item 11, unit ages: read where they belong, checked by the symbol's letters, and a number for nearly every unit

Blake: "lets look into this issue next", of the API's log entry above (328 age
texts that are headings, 2,708 of 4,402 drawn units with no numeric age).

- **Worse than counted.** Of release 0.3.0's 2,423 ages of drawn units 291 are
  of a period the unit's own symbol rules out, on 25 maps and 76 sections.
  104 of them look like any age ("MISSISSIPPIAN" on Cretaceous shale), and 62
  have a number, so `age_ma` was no safer. 67 more numbers cover one of the
  ages named only: "Upper and Middle Jurassic" as the Middle, "Pliocene or
  Miocene" as the Miocene.
- **Why**: a formation's heading was carried on to the formations after it; a
  heading was taken before the age beside the unit itself; a line left of a
  swatch was a bracket whatever it was (another column's text, a table of
  geologic time); "(Upper and Middle(?) Cambrian)" was no age, for the
  brackets in it; PALEOZOIC in capitals had no number.
- **Now** (`ages.py`): the unit's own words first; a heading for its own units
  only, by its kind, the unit's name and the formation's initial in the symbol
  (Tdbl, of the Deschutes; 25 of 25 right where tried, and the 14 without it
  rightly refused); no heading's or bracket's age against the symbol's
  letters. `Age` is the age alone, and the formation goes to its member's name
  ("Upper part of FRONTIER FORMATION", no more "of DESCRIPTION OF MAP UNITS").
- **A number by the symbol's letters** where no age is printed, said to be so
  in the link's `Method` (SPEC.md §5.5, §8.4). What a letter means is taken
  from the map's own dated units. Tried on units with a printed age, each left
  out in turn: 5,334 of 5,497 within the letter's period, 154 partly, 9 wrong
  (without the 292 headings' ages that had been turned down for their letters).
  That says nothing of the units with no age, which are the ones it is for:
  against Macrostrat's ages for formations of the same name 1,381 of 1,440
  agree (96%), as many as of the printed ages (95%); most of the others are
  namesakes.
- **Checked** in a copy on 222 maps (the core set and the 146 smaller of the
  maps it was thought to touch): no section's polygons, units or grade changed.
  A trial release of 13 of them was built. On the released sections, some 95% of
  drawn units would have a number, from 38%.
- **Open**: letters give a period, not an epoch. The finer age is on the plates
  (in the correlation chart, or beside names read without it), and would have to
  be asked for again. A P read for the Pennsylvanian glyph is still taken for
  the Permian where no age is beside it (20737's Tensleep).
- The records get it from the run of every map on games-1 tonight; the release
  when it is built again.

### 2026-12-22 (evening): item 12, units' names in Macrostrat and Geolex: by place, then age, whatever their capitals

Blake: "how well are we connecting units with macrostrat?", then "add the fix to
the queue". Links are made when a release is built, so nothing is checked
again.

- **2,447 units of release 0.3.0**, a unit counted once a map, by the legends as
  read now:

|  | 0.3.0 | now |
|---|---|---|
| with a formation's name to look for | 570 | 1,238 |
| linked in Macrostrat | 443 | 855 |
| of them in its columns within 200 km of the map | not asked | 594 |
| linked in Geolex | 517 | 1,073 |
| linked in either | 532 | 1,089 |

- **How** (`names.py`): a rank or a rock in any capitals; each formation of
  "Woodside and Dinwoody Formations"; not "Biotite gneiss". Macrostrat's whole
  list and its columns are asked for once, and a name goes to the one in the
  columns at the map, else to those that have time in common with the unit.
- **Changed from the plan**, which was never to link a name of another age: 8
  units have theirs at the map with another age, and all 8 are the same rock,
  since redated (the Kingston Peak Formation). They are linked, and `Method`
  says so. The 34 whose name is only elsewhere are not: namesakes, but for a few
  whose own age isn't known.
- **Tested by what it doesn't use**: of 1,084 Geolex links on maps whose title
  names a state, 1,067 are to a name used in that state (98%). It is a
  preference in choosing between entries, not a condition; the 17 others are
  the Eminence Dolomite in Missouri, the Cody Shale in Montana and the like,
  right but listed for the next state.
- A trial release of 13 maps was built with it. SPEC.md §5.5 says how names are
  linked now; the API reads the links as before.
- **Open**: 149 units with a name that neither has, about half of them
  descriptions ("Fan gravel"), the others old names (Carolina gneiss,
  Brazer limestone) or misread ones.

### 2026-12-22 (17:46): the 616 sections with no line, each sorted by what stops it

Blake: take some sections with no line and say whether they are impossible,
missed or not sections; then all of them, in more detail. Looked at on the
plates, changing no code and no record: 250 by the session, 289 by six helpers
on the same guide, 77 from the look of 2026-12-15 put into the same classes.
States up to New York and those maps of Vermont checked by then.

| What stops it | Sections | Right line already found |
|---|---|---|
| Line's plate not placed; it prints latitude and longitude or a grid | 102 (40 plates) | 81 |
| Line's plate not placed; it has only townships or a section corner | 50 (22 plates) | 42 |
| Drawn at another scale than the map its line is on | 92 | 62 |
| Plate placed, line not found (24 of them bent) | 77 | 6 |
| Drawing read wrong: cut, several as one, another's letter | 38 | 8 |
| PDF page stored turned | 22 | 14 |
| **Could have a line** | **381** | **213** |
| Plan of a mine, damsite or property with no coordinates to use | 91 | 65 |
| Line only on an index map (18), over several sheets or off the map (12), none seen (21) | 51 | 14 |
| Not a section to the land: trench walls (55), profiles, stopes, panoramas, 3-D cuts | 93 | 11 |

- **"No line found on any plate of the map" is mostly untrue**: of the 213 so
  recorded, 131 had their right line, on a plate that was not placed.
- **Turned pages** (`/Rotate`, LESSONS.md): tried by taking the turn out as the
  file is opened. Of the 18 sections with no line on the five such maps run, 11
  pass, 4 are reviews and 3 fail; I-2670 also has seven fails become passes. A
  control with the turn left in gave no lines. SIR-2007-5046 did not finish and
  SIM-2860 was not run. Not built.
- **Plates with labels and no fit**: OF-90-201's labels are refused at 9.8 pt
  for 8; PP 308's are 18 off, yet placed by its corner labels four of its five
  lines fit (r 0.92 to 0.99); SIM-3184 is fitted to its index map; PP 748's are
  in pale grey.
- **Lines missed on placed plates** are mostly hairlines with small letters set
  along them, inside the map over colour.
- **Seen, outside this list: lines that cannot be theirs.** A section of a
  detail map is put on another map of the publication where its own is not
  placed. Four are reviews (PP 663-B D, on a sheet of drawings; WSP 1410 B;
  PP 216 A of plate 12; OF-75-625 A of plate 4), and the eight placed sections
  of Bulletin 1010's plates 5, 14, 19, 22 and 23 are on plate 15, another mine's
  map. Not counted over all maps.
- **How far to trust it**: of twelve of the helpers' answers sorted again
  without seeing theirs, ten had the same class and two differed over one rule,
  since settled; of 24 lines' ends looked at, 22 were where they said. Confidence
  is high on 513, medium on 92, low on 11. Ten of the 21 with none seen are
  OF-98-581's, a poor scan.
- **Written up** (later the same day) in `NO_LINES.md`: the classes and what is
  behind each, the turned-page test map by map, the lines that cannot be theirs, and
  a row for every map; every section with its line's ends and why is in
  `sources/no_lines.json`. Causes given in `states/` that this showed wrong are
  marked there. PP 663-B D, a review on such a line, is in release 0.3.0
  (`DATA_QUALITY.md`, 8).

Proposed order, Blake's to choose: (1) turned pages; (2) the label fit, by
plate; (3) a drawing's scale from its letters on the map; (4) lines for a
section only on its own plate's map where that has its letters, which also ends
the wrong ones above; (5) frames and letters; (6) trench walls and the like
marked as no section.

### 2026-12-22 (19:40): the 648 fails, each sorted by what makes it fail

Blake: now classify the fails, as the sections with no line. All 648 that failed at 17:57, on
284 maps (states up to New York and part of Vermont), looked at beside an elevation grid of each
map, on which every place for the section's line was tried. No code and no record changed.

| Cause | Sections | Maps |
|---|---|---|
| The map is in the wrong place | 198 | 78 |
| The line is not the section's, or not all of it | 191 | 111 |
| The land surface is read off something else | 126 | 80 |
| The heights are misread | 45 | 34 |
| The drawing's extent, letter or scale is misread | 39 | 25 |
| Not a section to the land | 23 | 14 |
| Read right: drawn roughly (13), ground changed since (7), too flat (6) | 26 | 23 |

- **599 of 648 are our misreadings**, and 460 have more than one. The ends of the printed
  line were seen for 378; on 129 the elevation data alone picks one place.
- **Of 110 misplaced plates 74 print latitude and longitude**, and on 58 of those the face came
  from pixels without asking them. Where OCR had read two or more, no label is
  within 3 mm of its place on 40 of 48 misplaced plates, and on 7 of 92 right ones.
- **Lines**: 47 are on another plate's map (24 of them belong on the
  drawing's own plate), 23 run along the map's own edge from the one letter read, 50 follow
  other ink.
- **Rock coloured above the ground** fails 28 of the 34 placed sections of ten bedrock maps, nine
  of them Vermont's.
- **By the way: 33 placed sections are in the wrong place**, one a pass (C-23 C). Eleven are
  in release 0.3.0, PP 663-B D among them (DATA_QUALITY.md, 8). Only maps with a fail were searched.
- **How far to trust it**: 620 by six helpers on one guide, 28 by the session; of 20 judged
  again blind, 19 had the same cause. Confidence high on 595, medium on 53.
- **Written up** in `FAILED_SECTIONS.md` (causes, what is behind them, the placed ones in the
  wrong place, a row for each map) and `sources/fails.json` (every section). The older
  diagnoses are in `docs/history/FAILED_SECTIONS_EARLIER.md`. 36 lines of `states/` whose causes this
  showed wrong, or could add to, are marked there.

Proposed order, Blake's to choose: (1) the printed coordinates asked before a face is kept;
(2) no line without both its letters; (3) a section's line only on the map its caption or its
own plate has it on; (4) the thin line SURFACE as the ground; then as in FAILED_SECTIONS.md. (1)
and (3) also serve the sections with no line. Not built.

### 2026-12-22 (evening): the north edge run, all 59 maps of New York, Vermont, New Hampshire and Maine

Blake: "lets keep moving across the north edge", and later "Let's not start
Pennsylvania in this group". On the Mac, the pipeline as at 4900117, nothing
changed. Only USGS maps with a listed plate; the state surveys' licences are
not checked.

| | Maps | Records | Pass | Review | Fail | No line |
|---|---|---|---|---|---|---|
| New York (`states/NY.md`) | 16 | 40 | 3 | 10 | 10 | 17 |
| Vermont (`states/VT.md`) | 24 | 84 | 9 | 10 | 40 | 25 |
| New Hampshire (`states/NH.md`) | 4 | 21 | 2 | 0 | 4 | 15 |
| Maine (`states/ME.md`) | 15 | 49 | 3 | 16 | 27 | 3 |
| **All four** | **59** | **194** | **17** | **36** | **81** | **60** |

- **Rock coloured above the ground** is the first cause of 25 of the 81 fails, 24 in Vermont
  and one in New Hampshire: the ground is a thin line through the colour,
  lettered SURFACE on many. The new maps coloured only up to the ground pass.
- **Sections at a scale of their own**: ten of New York's 17 with no line and
  eleven of New Hampshire's 15, all with the line known.
- **Detail plans with no latitude or longitude**: 20 of Vermont's records.
- **Maps on the wrong rectangle**: six of New York's ten fails, their
  coordinates printed.
- **Maine's folios**: six of eleven strips read are pieces of map or margin, and
  four drawn ones were missed whole. New York City's Harlem sheet has seven strips
  and gave none: no map face found.
- **Six maps gave no section**: three have none on the files listed
  (SIR-2022-5069, OF-96-719, I-1898-E), one has block diagrams (MF-11), two have
  sections that were missed (GF-83, PP 376).
- **Seen in passing**: where a section was laid end for end (252 placed ones),
  the check plot draws its units the way the drawing runs and its surface the
  way the line runs, so the two are mirrored. What is published turns line and
  surface together and is right.
- The causes of the fails and missing lines of New York and of Vermont's first
  fifteen maps are in `FAILED_SECTIONS.md` and `NO_LINES.md`; those of the 28
  maps after them are only in the state pages, from one look at each.
- Every USGS map there with a listed plate is in, but for three older editions.
- Cost: 191 files, 2.2 GB, 5.0 hours, 11,772 vision readings (about $188 at the
  API's price). The database now has 2,538 records on 779 maps.

Not fixed, by the rule that a state is run whole first. Pennsylvania (35 maps)
is next in line and waits for Blake.

### 2026-12-23 (night): maps placed by the coordinates they print, lines that need both their letters, the land surface lettered SURFACE (`coords.py`); checked in a copy, not rechecked

Blake: "Ok let's get started", on the fixes proposed after the two looks at the sections with no line and
the fails (2026-12-22); then "Work independently tonight on the additional fixes".

**What it gave.** 201 maps checked in a copy on the USGS service: the core set, every map the coordinate check
moves, and the turned and SURFACE maps. (Corrected later that day: this said every map a new rule moves. The rules for
lines, scales and surfaces could reach 148 more of the sorted sections, on 91 maps that were not run, and what they do
to sections already placed on the 492 maps not run is not known until every map is rechecked.) Placement alone, over
all 2,538 records:

| | Pass | Review | Fail | No line |
|---|---|---|---|---|
| Before | 604 | 594 | 688 | 652 |
| After | 724 | 665 | 549 | 605 |

- 214 sections rose to a pass or a review, on 80 maps. On the core set nothing fell.
- **Eleven placed sections fell**, each looked at: PP 663-B D was on a line that is not its own (DATA_QUALITY.md, 8).
  I-2670 P and GQ-1775 A ran along their maps' edges. PP 216 A, WSP 1410 B, WSP 1421 B and WSP 1779-U A fitted only
  730 to 800 m along, on the wrong line or map. WSP 1468 C is along an edge on flat ground. PP 495-C L (r 0.41) and Folio
  157 S4 (r 0.16) fitted nothing. Folio 45 S4, the one pass, was on a map 18 mm out of place; in its right place the
  height of its strip's base is seen to be misread, and it is a review.
- **Against printed lines**: `tools/known_lines.py` holds the ends seen by eye of 844 lines whose sections had
  failed or had no line. 138 are now placed as a pass or a review, 111 of them with both ends within 6 mm of the printed ones
  (81 within 3 mm). The other 27 were gone through one by one: most are the same
  line laid in part or on another plate, or a record that now holds another drawing of the sheet; PP 216 F, PP 465 D
  and PP 806 A, all reviews, have a wrong end.
- With the geology's grade, passes go from 316 to 408. Part of that is the rules for names already on `main`
  (items 8 to 12), which these records had not been through: they also take the pass from nine sections
  whose placement still passes (PP 202 B, PP 297-F D, PP 594-M D, PP 1024 D, C-23 C, Bulletins 1147-F E and 1181-L E,
  GQ-1775 I, WSP 1598 D).

**What was built**

1. **Turned pages opened upright** (`plate.open_sheet`): 13 maps, 51 sections, of which none had passed; now
   34 pass, 4 are reviews, 8 fail and 5 have no line.
2. **A map face is held against the latitudes and longitudes printed on it** (`coords.py`, `check._by_coordinates`),
   and gives way where they outweigh it. In this check that moved a plate 71 times and placed one with no face
   129 times. The rules (which labels count, when one meridian and one parallel are enough, index maps) are in LESSONS.md
   and were set on 713 plates of 670 maps.
3. **A section whose line stands between both its letters on its own sheet's map is looked for nowhere else**; if
   that map has no coordinates it has no line, and the record says so. **Sections at a scale of their own** by the
   share of their widths their letters stand apart (PP 486-H's at a fifth).
4. **A line needs both its letters.** With one read, the other is asked for close up; without it, or along the map's own
   edge, the line is kept only where the ground confirms it. A line followed through bends that
   the drawing doesn't mark is tried straight too.
5. **The land surface along the line lettered SURFACE** on drawings coloured above the ground: nine maps of Vermont, whose
   37 sections had 4 placed and now have 22; such a drawing read to its true foot; and **spikes and pits** in a
   surface bridged where 3DEP is nearer for it.

**Found on the way**: sections read from a SURFACE line were cut at the lowest height read, since a scale that counts
up again below sea level is read to sea level; and `remove_rotation` forgets a page's crop.

**Tried and dropped**: corners set again on the printed neatline (121 lines, no better); NAD83 where no datum is
stated (NAD27 is better in every period to 2010).

**Elevations.** The USGS service answered in 18 to 26 s a request, and three maps had to be run again (HTTP 504).
The USGS's own 1/3 arc-second tiles, read directly, gave the same grades but for one section at its limit, and take
1.4 s a line (LESSONS.md, "Speed"). Blake's to choose; nothing in the pipeline has changed.

**Not built**, in the order proposed: folio strips (their base's height, upside down, margins: 48 fails); plans that
print townships only (83 sections); walls of trenches and the like marked as no section (93); both height axes with the tilt
between them; the ground search for a section's place, for maps that still fail.

### 2026-12-23 (morning): the ground is read from USGS's elevation files, not asked of its service (`dem.py`)

Blake: "I want to switch elevation sources", after a night in which the service took 18 to 26 s a request.

- **What is read now**: 3DEP at 1/3 arc-second (some 10 m), from the files USGS publishes, a degree square each; only
  the blocks a line crosses are fetched (`rasterio`, a new dependency). A line takes 1 to 2 s, and nothing the next time.
  All 319 squares our maps lie on have a file.
- **The service is the backup**: asked for points no file has (the sea, over the border), and for five minutes at a time
  while the files can't be reached. What it gave for that reason is not kept, so the files are asked again. Tried
  with the files gone, cut off half way, and with neither, when the check stops as before.
- **Each record says what it was checked against**: `ground`, with the files and their dates, and a release's `DataSources`
  says it too. USGS renews these files often (204 of the 319 are from 2026), so a line's heights are kept (`cache/ground/`).
- **What it changes**: the 1,580 sections on straight lines, measured again on the files, differ from the service by
  2.8 ft rms at the median, 7.6 at the 90th percentile and 67 at most (I-2660, 6,000 ft of relief). Seven grades
  move, all at a limit: PP 107 B, OF-73-280 A, OF-87-152 B, C-144 A and GQ-1775 C from pass to review, PP 235 B and PP 1024 C the other way.
- **Checked** in a copy against the night's records on the service: the core set, 210 records, with one grade moved
  (OF-2008-1 B, review to pass, RMSE 109 ft to 108) and one line laid along another part of itself; seven more maps, four of them
  on the coast, with none. Saved placements hold (`tools/placed_test.py`, four maps).
- `tools/games.py recheck` brings games-1's packages up to date with the code it sends, which nothing did before.
- Records made before this keep the service's heights until they are checked again, so the change wants a
  recheck of every map before a release: every section then stands on one source.

### 2026-12-23 (day): the ground used to place maps, find lines and pick surfaces; folio strips read as they lie on their sheets

Blake: "I'd like to try a few more attempts at fixing some of these and then do the full recheck on the Mac." Six
changes, each tried where nothing right was to be found as well as where something was:

- **Sheets placed by the ground** (`ground.py`, `check._by_the_ground`): where fewer than half of a plate's sections fit
  as it lies, or it lies nowhere, every shift of it over the ground its map may be of is tried at once, all its sections
  together. Of 140 sheets that pass where they are it finds 112, a median 1.9 mm from there; on the ground beside
  such sheets it places none in 461 tries. Checked against what the sheets print and nobody had read: MF-117's 48°00′ and
  118°00′ fall where the ground has them, 11 km from where its labels, misread, had put it, and PP 388-B's one marked
  point lies 19 m from its coordinates. PP 748, PP 216, PP 489, PP 388-B, MF-8, Bulletin 955-C and MF-117 are placed by
  it. A sheet laid by one section alone holds that section at review.
- **The land surface picked from the lines drawn across a drawing** (`raster.lines_across`, `check._drawn_surface`): the
  frame's rule, a horizon, the base line, a fold or a label's leader had been read for it. Taken for 28 of 89 known cases,
  and for none it shouldn't of 122 whose line or map was wrong.
- **Lines pointed out by the ground** on maps that lie right (`check._line_by_the_ground`), kept with the section's letter
  at both ends: of 118 lines on ink that fitted the ground 83 were wrong, and none of those had both.
- **Small slants**: two height scales 1.5 to 7 pt apart were taken as level; where the ground is a quarter nearer with the
  slope between them it is used (128 of 456 sections, a median 0.61 of the error left).
- **Folio strips** (`folio.strip_on_sheet`): a vision model reads each as it lies on its sheet: whether it is one, which
  way up, and the heights lettered along it, which Tesseract mostly missed. Of 61 fails on 39 folios 32 were pieces of the
  map or margin or a strip read upside down, and are dropped; five are placed now, and five more pass.
- **Feet and metres**: the other unit is tried too where only in it a section's exaggeration is a usual number (SIM-3181,
  16.4 times in feet, 5.0 in metres).
- The check plot of a section laid from right to left showed its surface back to front against its polygons; the plot only.
- **Tried, and no use**: ranking a map's straight lines by the ground instead of by their ink. The line finder doesn't have
  the missed lines among them (3 of 23).
- **Checked** in copies of the records, against those before: 165 maps, the core set among them. 84 sections rise to a pass or
  a review and 27 from review to pass. Three fall: a strip of GF-164 read upside down, now dropped; PP 107 B, r 0.972 to 0.970, at the
  pass's limit, by the new elevations; and PP 495-D D, a pass on plate 1 whose line is now taken from plate 3, where it fails. That map
  was last checked before the night's rules, and nothing of this day chooses between plates. On the core set's 72 maps 13 rise and none falls. Some of
  the 165 were checked before the last rules went in (a sheet isn't moved off a section that fits; the other unit; a slant never lowers a grade).
  Saved placements hold (`tools/placed_test.py`, four maps).
- **Left to do**: a section that fails on one plate, with its letters on another too, is not tried there (PP 495-D D).
- **One mistake found on the way**: SIM-3440 was moved off where it lies right, for two sections whose drawings are shifted
  along their lines. A section that fits where its sheet lies now must fit nearly as well where the others would put it.
- **Not done**: the records themselves are as they were; every map is to be checked again on this code, on the Mac, overnight. The counts in
  `FAILED_SECTIONS.md` and `NO_LINES.md` are from before it.

### 2026-12-23 (midday): maps printed at an angle, and a section that fails on one plate looked for on the others

Blake picked these two of what was left. The records are still as they were: both go in before the recheck of every map.

- **Sheets at any angle** (`ground.turned_sheet`): where a sheet placed upright fits nowhere, three sections or more that agree place it
  turned. Tried on 29 sheets turned on purpose it finds 26, all within 3.5 mm; on the ground beside such sheets it places none in 116
  tries. Two reports are placed by it, both with nothing right before: MF-136, printed at 45°, 2 pass and 3 reviews of its 5; and Bulletin
  1010, whose mine plans lie along their ore bodies at 44° and 45°. With a third of its sheets, upright and at 1:847, Bulletin 1010
  has 10 passes and 1 review.
- **A mine's section at a scale of its own**: Bulletin 1010's Argentena sections are drawn at 1:1,210 and their plan at 1:847. A
  drawing takes the scale it is true at where that makes it as long as its line; no scale that would have it squashed is tried.
- **The other plates** (`try_elsewhere` in `check._placements`): a section that fails along its line on another plate than its own is
  looked for on the rest, after the ground has placed what it can. What is found is taken only where it passes, or is a review with r 0.9 or
  more; else the section stays as it was. This gives PP 495-D D its line back. On the six reports it was aimed at, the day's and the
  night's changes with it, passes go from 20 to 28 and reviews from 26 to 34. My guess that it might help 40 sections was too high: 14 at
  most.
- **Two sections place a sheet only if they are half of those on it**: PP 216's plate 14 had been laid by two of its five, probably wrongly.
  The known sheets still found are the same 112 of 140, and none of 461 on the wrong ground.
- **A near-level line is not a surface** (`relief_share` in the record): the spread of the heights read over the ground's. A drawing's
  base line had been laid on a sheet the ground placed and reached a review at r 0.964, since r says nothing of size. Under 0.4 is
  turned down on such sheets and on second tries. Of the 1,391 passes and reviews on record 7 are under 0.4, all wrong; every pass is at
  0.6 or more. It also tells metres from feet where the exaggeration doesn't (I-1311 A).
- **Checked** in copies against the records of the start of the day: the core set and nine maps, 81 in all, with the final
  code: 34 sections rise to a pass, 9 to a review, and none falls. Six more reports were checked before the last two rules went in: 19 sections rise there,
  and two fails now have no line (PP 328 A, and an F of Bulletin 1153). Saved placements hold (`tools/placed_test.py`, five maps).
- **What it costs**: a report of many plates takes longer to check, PP 495-D 281 s for 169 and Bulletin 1010 541 for 285.
- **Not gained**: Bulletin 971 and OF-95-18 are still not placed.
- **Open, Blake's to decide**: whether a section with under 0.4 of the ground's relief should fail wherever it lies. Two of the seven would
  still be reviews after these changes (WSP 2047 A, I-2725 A). What may fail a section on flat ground was narrowed on
  2026-12-20, so the general rule is left as it was.

### 2026-12-23 (midday, later): a surface with under 0.4 of the ground's relief fails

Blake: "Ok I'll say yes", to the question the entry above leaves open.

- **The rule** (`check._too_level`, SPEC.md §10.3): a land surface whose heights spread under 0.4 as far as the ground's
  along its line fails, whatever its r. It asks for 50 ft of relief on the ground, and for that relief to be at least 1 mm high as
  drawn: ground flatter than that may rightly be drawn level. No record tests that limit; it is there for the flat-ground sections
  the rule of 2026-12-20 spared.
- **Measured on every record** and the day's copies: ten of some 1,300 passes and reviews are under 0.4, all wrong (seven by the
  count in the entry above). The lowest kept is at 0.41. Six of the ten the day's other fixes had put right or dropped.
- **Four reviews now fail**: WSP 2047 A (0.03, nearly flat), I-2725 A (0.30), OF-82-552 E (0.39, its surface not the ground), and I-2803 A
  (0.30 at r 0.94: its left height scale read 800, 400, 300, 200).
- **One strip gained**: Folio 164 S2 had its upside-down reading kept, r 0.08; that now fails, and the upright one is kept,
  r 0.89, a review.
- **Checked** in a copy: the core set and 13 maps, 85 in all. Besides these four, and GF-164 S5, dropped before
  this, nothing falls; no pass does. Saved placements hold
  (`tools/placed_test.py`, four maps).
- **Seen and not fixed**: I-2803 A's right height scale reads well (800 to −1,600, drawn true). Where the two scales disagree and the
  left makes the section fail, the right could be tried.
- **Next**: every map checked again on this code, on the Mac, overnight.

### 2026-12-23 (afternoon): American spelling, in the release's format too

Blake, on the API's docs page: "i'm noticing UK spellings, should all be american", and of the next release: "that release should use
american spellings".

- **The format is `xsection/1.0-draft.2`** (SPEC.md §12): `Licence` is `License`, `LicenceVerified` is `LicenseVerified`, the manifest's
  three like them, `UnitAssignment` says `color`, `SectionFrame` says `meters`. Releases 0.1.0 to 0.3.0 keep the old names. The viewer's
  products (`publish`) say `license` too.
- **Everything else people read**: the documents, comments, the review page, messages. Left as they were: the vision and decision
  models' prompts (their caches go by the text), what is compared with a map's print, WKT's `"metre"`, names in the code and the records
  (`legend_colour`, `sheets.licence`), and this log up to here.
- **Checked**: without comments and docstrings the code is the same as before but for 61 strings, none in a prompt. Seven maps that
  between them have every way a unit is named, released by the old code and the new: 48 files, 6,814 GeoPackage rows, and no
  difference but the spelling. Three maps checked by both: the same records but for a phrase in `map_match`. So no recheck is needed.
- **Next**: `bsg-cross-api` reads the old names (`scripts/build-release.mjs`, `src/openapi.ts`); it changes when it moves to the next release.

### 2026-12-23 (evening): alluvium under rock is a wrong name, and is taken away (`unitorder.py`)

Blake: "i'm thinking we can add some more sanity checks to the pipeline for geologic units. for example, alluvium will never be under
rock", and then to have it in the evening's recheck.

- **The rule**: no polygon is named for a loose deposit of the Quaternary (a symbol of Q alone, or fill; no lava) where a quarter or more
  of it lies under rock the legend has as older. It takes another name only from a label printed well inside it or one that has its color,
  else none, so the section's named share says what isn't known. `QTa` and the like may lie under rock; a publisher's own fill in
  exactly the legend's color is left. Fill whose symbol has no Q (`f`) now follows the rule for thin covers too.
- **Measured first**: 102 passes and reviews in the records had it over 2% of their line or more. All 27 passes were looked at: 23 plainly
  wrong names, one right, three not settled. But those records are older than the naming fixes of 12-22, and on the maps they are on, all but
  one, today's code leaves 11 of them; with the other maps it has read, 25 sections.
- **Checked** in a copy: the core set, those 61 maps, and the others where today's code still left one: 143 maps, 505 sections, the same
  code with the rule and without. (Bulletin 1087-J, 52 minutes at its last check, was left to the full recheck.) 35 sections change. Three go from pass to review: Bulletin 944-C D, two thirds of whose area was called terrace
  gravel; OF-81-169 B, 14% of it glacial drift; and PP 296 B, from 76.7% named to 74.7, a pass needing 75. No other grade moves. Of the 14 drawn and looked
  at last, 12 had lost a wrong name, one can't be told, and one a right one: Bulletin 1175 C, whose frame holds two drawings, one over the other.
- **Tried and dropped**: giving the region its next label. It was the next neighbor's (Bulletin 944-C D's paper went from terrace gravel to Tgp).
- **Blank paper below a drawing** needed nothing more: it was left out already since 12-22 unless a label named it, and such labels are
  what the rule takes away (Bulletin 803 H, PP 461 D).
- **Not done**: any younger unit under an older one, over a tenth of the line in 43 passes and reviews. Many are thrusts and
  overturned folds; some are not (I-2628 A has the Temple Butte over the Redwall). To be flagged, not failed, if at all.

### 2026-12-23 (evening, later): blank sheet that comes up to the land surface is left out too (`regions.below_drawing`)

Blake: "for sections where they draw a unit partway down the page and then it goes blank, are we handling that better now than in 0.3?",
and then "go ahead" to widen the rule in time for the evening's recheck.

- **Measured**: on 162 colored scanned sections that release 0.3.0 and today's records both have, the sheet's own color covers over a tenth of the
  drawing at its base in 94 in the release and 58 now, with a unit's name on it in 82 and 32. Of 16 of those 58, 6 are rock the map leaves
  uncolored and 10 are blank sheet. It had stayed because it touches the land surface along more than a twentieth of its width, between thin covers.
- **The rule**: such sheet is left out as well, wherever it touches, unless a unit's label is printed in it 0.15 in clear of anything
  drawn and as far below its top, or rock is named in it in words. Where a label at the surface names it, it is kept if more than half
  of it lies under nothing drawn, or if it crops out along 0.15 of the section in one stretch.
- **Checked** in a copy: the core set and every map it had been seen on, 147 maps, all from their saved placements. 41 sections
  change. Geology: 8 go from review to pass, 12 from fail to review, one from pass to review (I-680 B, a false pass known since 12-22, 78% of
  it blank sheet named QTmv) and one from review to fail (Bulletin 1147-F C, a quarter named without its sheet). With their placement, PP 931 D and
  I-680 D pass now and I-680 B doesn't. The same count is then 98 in the release and 50 now, of 166.
- **Two mistakes found by looking at what went**, 26 sections drawn, and put right: I-1999 B's Tda, a mountain of an uncolored
  unit with its label over it; and Bulletin 1063-L A's "older formations", since only the singular counted as a name in words.
- **Left**: sheet with labels well down in it that belong to thin beds beside it (Bulletin 1111-F D), sheet run together with a pale unit
  (Bulletin 944-C D), and Bulletin 877 D, a fail, whose Tg is mostly sheet.

### 2026-12-24 (1 AM): every map checked again, on the fixes of 12-22 and 12-23: 316 passes to 553

On the Mac, 779 maps in 4.5 hours, none unfinished, no question to a model left without an answer. The code is 6a97536. All records now stand
on USGS's elevation files.

| | Pass | Review | Fail | No line | Records |
|---|---|---|---|---|---|
| Before | 316 | 882 | 688 | 652 | 2,538 |
| Now | 553 | 1,037 | 408 | 572 | 2,570 |

- **Up**: 275 sections became passes (163 reviews, 60 fails, 49 with no line, 3 new). 297 maps have a pass, 199 before.
- **Down from a pass**: 38, each looked at. 37 are reviews. 35 of those still pass on their placement, and their geology's grade fell:
  mostly blank sheet or an undivided drawing that had been named whole. Right names were lost on three: PP 297-F D ("am" for "bs"), a sheet of PP 388-B (Tc)
  and Bulletin 793 C (Mancos Shale cut in slivers); four are not settled (PP 594-M D, PP 1024 D, Bulletin 1205 D, WSP 943 C). C-144 A is at the limit of r, and
  Folio GF-45 S4 fits better than it did, but 380 m along.
- **One pass became a fail, by a fault of ours**: SIM-3491 B, r 1.000 to -0.361. The rule for a line lettered SURFACE is used before the
  ground is asked, and followed a contact 2 in below a surface that had been read right. C-27 A and C-41 A fell by it too (r 0.972 and 0.922). It raised 24 of the
  39 sections it was used on, on 15 maps. **To fix**: keep whichever of the two lies nearer the ground.
- **Other placements lost**: PP 663-B D (its sheet laid at 1:250,000 from four labels), Bulletin 1122-B A (labels read 28 km off), I-2670 P (no line found now),
  GQ-1775 A (r 0.98, along the map's own edge, turned down), and the second scan of OF-90-312 (at 1:10,000; the first still gives its four sections).
- **Against the 844 printed lines** (`tools/known_lines.py`): 140 sections are on their line that weren't, 6 are off it that were on. Six passes lie on another:
  Folio GF-218 S1, PP 748 F, Bulletin 1010 I, and I-2670 A, B and C, whose letters are read otherwise now than in the list.
- `FAILED_SECTIONS.md` and `NO_LINES.md` say where each cause stands now, and `now` in their lists where each section does. 48 fails and 58 sections with no
  line are not sorted yet.
- **Next**: Pennsylvania, Massachusetts, Connecticut and Rhode Island (77 USGS maps; Blake, 12-23), run whole before anything is fixed; then the
  SURFACE rule, the maps it touches checked again, and the release.

### 2026-12-24 (6:40 AM): Pennsylvania, Massachusetts, Connecticut and Rhode Island run, all 76 maps

Blake: "This set of states is good. Start on these if the recheck goes well." On the Mac straight after the full recheck, the pipeline as
at 50ba04e, nothing changed. Only USGS maps with a listed plate; the state surveys' licenses are not checked.

| | Maps | Records | Pass | Review | Fail | No line |
|---|---|---|---|---|---|---|
| Pennsylvania (`states/PA.md`) | 33 | 103 | 9 | 52 | 33 | 9 |
| Massachusetts (`states/MA.md`) | 19 | 50 | 10 | 22 | 5 | 13 |
| Connecticut (`states/CT.md`) | 18 | 29 | 1 | 11 | 7 | 10 |
| Rhode Island (`states/RI.md`) | 6 | 13 | 2 | 3 | 7 | 1 |
| **All four** | **76** | **195** | **22** | **88** | **52** | **33** |

- **21 maps gave no section, and 13 of them have some that were missed**, about 45 drawings. This, not the fails, is the largest loss:
  - *printed sideways* beside the map: 22 on six Pennsylvania maps (four are Bulletin 1994's, which gave a record of something else), and one in Massachusetts. Every plate is read turned both ways, but only by
    its own words; the vision model is asked where the drawings are on the upright plate alone. I-1524's four, whose scales are typeset, were found.
  - *folio strips*: 13 on seven structure sheets (Folios 92, 93, 94, 110 and 162), "0 strip(s)" on each. In the full recheck six maps say the same.
  - *colored sections a quarter to a third of an inch high* under a map: 11 (Bulletins 839 and 891).
- **Sections with no line printed**: nine maps of one series, "unconsolidated materials", have two each "across the northern part" and "across the
  southern part of map area". Six of the 33 with no line are theirs, under letters misread.
- **A ruled height line taken for the ground** (C-10, C-12: five fails, the drawn ground on 3DEP's in three of them), **strips of the right shape at
  the wrong height** (Folio 225: three), **surfaces read as blocks** (Bulletins 840, 1158-D and 1158-E, I-514-A), **a plate at 1:62,500 put at 1:190,080 by its printed
  coordinates** (PP 204: five with no line).
- **Two checks stopped partway**, both by errors not caught: I-514-B (a plate too large to draw at 150 dpi) and MF-1923 (3DEP's service answers with an error
  where it covers none of the points asked for, 60 km out at sea). Their records are held out of a release until a check ends.
- Cost: 204 files, 2.0 GB, 5.5 hours, 7,092 vision readings (about $112 at the API's price). The database now has 2,765 records on 755 of 855 maps: 575 pass, 1,125
  are reviews, 460 fail, 605 have no line.
- **Next**: the SURFACE rule and the two errors, then what was missed: sections printed sideways, folio strips.

### 2026-12-24 (morning): the ground picks between the line lettered SURFACE and what was read; two errors that stopped a check

- **SURFACE.** The line lettered so was taken as the land surface before the ground was asked. Now both surfaces are kept, and along the section's line the
  one that leaves under 0.8 of the other's error is used (`check._nearer_surface`), whichever was first. SIM-3491 B is a pass again (r -0.361 to 1.000, RMSE 15 ft);
  C-27 A and C-41 A go from fails to reviews (r 0.974 and 0.923). PP 152 K takes the other surface too and still fails (r 0.72).
- **A plate too large to draw** (I-514-B's plate 8, laid at 13 ft wide) gives no line instead of stopping the check. The map now runs to its end: 26 more records,
  25 with no line and a fail, nearly all from one plate of 29 small sections.
- **3DEP's service answers with an error**, not "no data", where it covers none of the points asked for: MF-1923's E, 60 km off Cape Cod. Asked again with a
  point on land added it gives that point alone, so the others have no height; a second error still stops the check, as the service's own trouble.
- Checked in a copy: the core set and the 15 maps the SURFACE rule was used on, 85 maps with those two, no section of the core set changed. Then those
  maps, the two new ones with a line so lettered (SIM-3052, SIM-3171) and the two that had stopped, 19 in all, were checked for real. The same sections
  changed, none for the worse. The database has 2,796 records on 755 maps: 576 pass, 1,127 are reviews, 460 fail, 633 have no line. No check is unfinished.
- **Found, not built**: why folio strips are missed, on all seven sheets. On Folios 92 and 110 (and 112) `folio.find_strips` takes the paper's color from the map: the
  brightest 8% of the face, where 3% finds them. On 93, 94 and 162, folios of several quadrangles, it looks over the whole map's bounds, off the side of the
  sheet; held to the sheet's own quadrangle they are found.
- **Written down**: the four states' 55 fails and 61 missing lines by cause, in `FAILED_SECTIONS.md` and `NO_LINES.md`, and there a new part for sections
  that were never read, which no count shows.
- **Next**: what the four states showed as missed, before the release: folio strips, then sections printed sideways.

### 2026-12-24 (later): what is left, what comes next, and 76 maps with nothing to find set aside

Blake, on the whole picture: "yes 0.4.0 is the next goal but its not really a rush. naming units can be our next goal", and "can we cull "nothing to fix" maps so we
don't continue to run them?"

- **Where the 2,796 records stand**: 576 pass. 1,127 are reviews: 356 in the right place and held by their geology (215 of them only by how much of the
  section is named), 362 with their geology right and their place not settled, 409 with neither. 1,093 fail or have no line, by main cause: the map placed wrong or not at all 346, the
  line 243, the drawing misread 185, not sorted or mixed 123, nothing to fix 196.
- **Order**: folio strips (two known causes); **the names**, first by sorting the 356 as the fails were sorted; a search of all passes and reviews for a place that
  fits better (33 of 470 were in the wrong one on 12-22); then a full recheck and 0.4.0. Placing maps and the sections printed sideways after it.
- **Set aside**: 76 maps, in `sources/set_aside.json` with why. 50 gave no record and have nothing for us (no plate in the file, no section drawn, diagrams, plans with no
  coordinates); 26 have 55 records, all of that kind. `tools/recheck.py` leaves them out of a run of every map or of an area; `--ids` and `--all` check them, and a map with a
  pass or a review is never left out. Their records stay. It saves 6% of a full run's work: the other 141 sections with nothing to fix are on maps that have others.
- **The other 50 maps with no record stay in**: 46 have sections that were missed, 33 of them on maps of earlier states (`NO_LINES.md`), and four are not settled.

### 2026-12-24 (later still): why units go unnamed, 356 sections sorted by eye; and names on passes are wrong more than we knew

Blake: "start with the sorting and classifying". No code and no record changed. `UNIT_NAMES.md` has the whole, `sources/unit_names.json` each section.

- **The 356 in the right place and held by their geology**, each looked at against its drawing: 177 are stopped by their polygons (two units read as one 66, a unit cut up by its own
  pattern 45, blank paper 34, part not read 23, cut up otherwise 9), 158 by their names (the symbol missing from our legend 45, printed and not used 42, a bad legend 19, nothing printed 16, given
  to a neighbor 15, named in words 14, misread 7), 21 by nothing much. For 285 the one cause put right would be enough.
- **Wrong names**: 168 of them have one on over 5% of their area. So 60 passes were looked at too: **24 have, and 6 on over a quarter**. The grade measures how much is named and not whether it is right.
- **Found on the way**: 23 maps have a legend color that is NaN, which can stop color from naming anything.
- **Proposed order**: NaN colors; the legend asked for what the drawing prints; labels printed and not used; leaders; reading to the drawing's foot; joining patches; then blank paper and contacts. And a check on names before a
  pass, its cost in passes measured first. For Blake to decide.

### 2026-12-24 (evening): the vision model asked to name the polygons, 40 sections against names worked out by eye: right on 92% of the area, ours on 59%

Blake: "lets run that test". No code and no record changed. `UNIT_NAMES.md`, "Asking the model", has the numbers and what they rest on.

- **The question**: the drawing as printed, the same with our polygons outlined and numbered, the legend as we read it: which unit is each number? The model and settings are the pipeline's own.
- **The answer**: right on 92% of the area against our 59%, wrong on 8% against 18%. Kept only where it is sure or agrees with us: right on 87%, wrong on 2%. No section worse. Asked twice, the same names.
- **Not mended by it**: polygons that hold two units (10% of the area), blank paper, a legend that lacks a unit's name.
- **Proposed**: make it the naming step, and hold a section where it contradicts a name. For Blake to decide.

### 2026-12-24 (night): the vision model traces the bodies of rock itself, and does better than our code on scans, line drawings and patterns

Blake, with their own lines over Folio 126 S2, asked for more thought about patterns: a swirl is a metamorphic rock, not contacts. No code and no record changed. `VECTORIZING.md`, "The vision model traces the bodies", has the whole.

- **Told what the marks mean, the pipeline's model outlines the bodies**: on the benchmark, whose shapes are the publishers' own, patterned drawings go from 0.60 to 0.88 recovered and black-and-white ones from 0.69 to 0.90; colored ones stay about
  where they were (0.93, 0.90), with more of the thin beds found.
- **On the 40 sections of the naming test**: 90% of the area under its own unit, 58% now.
- **The strip Blake drew**: 14 bodies where we have 39 pieces, a median 1.6 pixels from Blake's lines. The band they were unsure of is Ayh, by the pattern the folio's legend prints for it.
- **Proposed**: trace scans, mixed plates and strips; keep a vector plate's own shapes and ask only for names. For Blake to decide.

### 2026-12-25: the vision model traces the bodies of rock, built and merged: 576 passes to 833

Blake: "i want to stay with sonnet so this is fine", then, with the whole collection's numbers before them, "Merge this". `src/bsgx/bodies.py`; `VECTORIZING.md`, "The vision model traces the bodies".

- **What changed**: on a scan, a line drawing or a folio strip the vision model outlines each body of rock and says which unit it is, and those are the polygons; on a vector plate, whose shapes are exact, it is asked only for the names.
  `BSGX_BODIES=off` reads a section as before. A section whose placement fails isn't asked about.
- **The whole collection** (2,796 records, 634 maps checked in a copy overnight, then taken in): pass 576 to **833**, review 1,127 to 870, fail 460 and no line 633 as they were. 275 gained, 18 lost. Sections in the right place and held only by their geology: 356 to 99.
- **How right it is**: on the 40 sections with names worked out by eye, 90% of the area under its own unit (58% before), 5% under a wrong one. Of 16 new passes drawn at random from maps no test had used, 15 hold up; OF-81-1213 A does not (Trs
  named over a large area under a thin Ti).
- **The 18 lost, all looked at**: nearly all are nearer the drawing than before, and held for a reason that is so: several units' labels in one shape 7, too little named 4, a name against its color 4, symbols missing from the legend 2, one shape over most of
  the drawing 1. Folio 170's S6 and S9 had passed with one name over nearly the whole strip.
- **Two grading rules loosened**, with Blake's yes: a color that disagrees no longer counts against a name read from a printed symbol (it is still listed), and a label printed beside its own thin bed no longer makes the bed it stands in undivided. On 107 maps the old
  rules gave 146 passes and the new about 195; either way 92% of the passes' area is right on the forty, and the old rules held back 11 sections that were 90% right or more.
- **Found by eye before the merge, and fixed**: traced bodies ran on over the blank sheet under a drawing that stops short of its base. `bodies._drawn` leaves that out, from 201 sections more than 1% of what was traced. Its first form cut into line drawings on dirty scans; seen on
  its largest cuts, and tightened. Given the publishers' true shapes, 26 sections, it cuts under 0.1% of them.
- **Left as they are**: 29 fails keep bodies traced before fails were left out; the next full check reads them the old way. No status hangs on it.
- **Next**: folio strips missed for two known causes, NaN legend colors, a search of passes and reviews for a place that fits better, then a full recheck and 0.4.0.

### 2026-12-25 (later): eight models and efforts tried at tracing; Sonnet at medium matches high for a third less

Blake asked which is most efficient, with the current tracing as the measure. No code and no record changed. `VECTORIZING.md`, "Which model and effort trace best for the money", has the table.

- **Sonnet 5.6 at medium** gives the same names and the same 29 passes of 33 as high, at $45 a thousand pictures against $67. **Opus 5.6 at low** costs what Sonnet at high does and draws better contacts (F1 0.93 against 0.89). **Haiku 5.5** is a tenth of the
  price and wrong too often, and its wrong names pass the grade.
- **Proposed**: new sections traced at Sonnet medium, those already traced kept as they are. For Blake to decide.
- **Switched**, at Blake's word: new drawings are traced at medium (`bodies.TRACE_EFFORT`), kept replies at high used first. Eight maps already traced, 33 sections, checked again from the cache alone: the same records. The names of vector plates' shapes are still asked at high; that was not tried.

### 2026-12-25 (later still): what holds sections with good geology at review, 390 sorted by eye

Blake: "lets sort the 390": the reviews whose geology passes and that miss one limit of placement. No code and no record changed. `HELD_SECTIONS.md` has the whole, `sources/held.json` each section.

- **What it is**: the line not quite the printed one 73, the whole map a few mm off 71, the land surface read off a label or a frame 69, ground too flat for shape 54, heights 41 (33 of them a drawing that lies askew), drawn high or low 31, roughly 18, a little along
  15, mined since 11, ends misread 7.
- **164 of them are right as they stand**, 211 need something of ours put right, 15 are on a wrong line. Seven of the 15 fit at r 0.97 or more, and 13 are bends missed.
- **What could be tried on the records**: surfaces, askew drawings and plates moved by the ground come to about 69 new passes, each only where the ground is nearer for it. Line ends and bends are the largest cause and have to be built to be measured.
- **Three rules for Blake to decide**: a section that meets the limits where it lies, flat ground judged by its heights, a constant of up to 2 mm written down. Together some 170 more.
- **Tried and dropped**: heights read from the numbers' middles and not the ticks were thought to be why sections sit 1 to 2 mm high. They are not: the two are within 0.25 mm on 95% of 1,261 sections.
- **Found on the way**: limits counted at the catalog's scale for 59 sections on plates at another (6 passes among them would be reviews); nine passes with bends lettered and a straight line; three maps not on NAD27; wide sheets placed as rectangles.
- **Proposed order**: the limits' scale and the nine passes first, since they touch passes; then surfaces, askew drawings, plates; then line ends and bends; the rules when Blake has decided.

### 2026-12-25 (later still): has somebody placed the maps we can't place? A plan

Blake asked whether the maps we have trouble placing are not already placed by the national map system, and to write down how to go about it later. `MAP_PLACING.md` is the plan, `sources/unplaced.json` the 338 sections (126 maps) it is about. No code and no record changed.

- **MapView has placed many**: 469 of the 755 maps checked have a sheet there, and 116 of the 338 sections are on such maps (62 on ones it has in full). Most mine plans are not there. It was down that day, and no way to get its placing was found.
- **Two open sources work today**: USGS's historical topographic maps, scanned and placed, and BLM's grid of townships and sections, each tried with one request.
- **Order**: the survey grid first (85 sections print townships or a tied corner), the topographic maps next (51 with only streams and contours, or nothing), MapView when it is up. 137 print latitude and longitude and need reading better.

### 2026-12-25 (evening): the held sections put right, 833 passes to 1,185; checks made small

Blake: "ok lets do the fixes and i agree with the yes on all three fixes", of the 390 reviews that missed one limit. Later that day, of the runs this took: "I want to be more efficient with how we do this",
and to dropping routine rechecks of every map: "i agree, go ahead".

- **Built** (HELD_SECTIONS.md, "Since then"; SPEC.md §10.1.2, 10.1.3, 10.3): a section's printed line followed on its map by the vision model (`course.py`); maps moved to where their sections agree; surfaces rid of bumps and of the
  drawing's end lines; drawings laid askew put level; limits at the plate's own scale; and the three rules, each pass by one saying so.
- **Checked on 335 maps**: pass 460 to 804, review 670 to 362, fail 221 to 186, no line 190 to 188. The whole collection, the three rules put to the rest: **1,185 pass, 554 review, 425 fail, 631 no line** (833, 870, 460 and 633 before).
  995 passes are within the limits, 190 by one of the three rules (flat ground 91, drawn high or low 58, in place 41).
  Of the 390, 275 pass.
- **What dropped, each looked at**: 16 of 2,796. Nine passes are reviews: five lie on a line that bends where the map's ink doesn't, Bulletin 1027-N B on a straight one where the printed line bends, two (PP 216 D,
  PP 349-D W) are held to their plate's own, larger scale, and Bulletin 1010 B had its bodies traced again with less named. Six reviews are fails: three by the plate's scale (PP 216 B and F, PP 349-D R), PP 367 A by its heights on 56 ft of relief,
  and two that were on a wrong line or place before (PP 471 C, WSP 1358 E). Folio 219's S18 was a piece of margin.
- **Found by the way: a dozen or more passes that were not on their printed line**, at r up to 0.997. The fit can't tell two lines a few millimeters apart. How much of each line is on ink can: 1,137 of 1,172 passes were mostly on it, and the rest and the doubtful kinds
  were looked at (HELD_SECTIONS.md). A line that strayed from the ink now gives way to the printed one, or the section is held; `qa.line_on_ink` keeps the number. Nine sections of 0.3.0 are named in DATA_QUALITY.md.
- **A mistake of the first run**: a surface smoothed for a line that was then turned down stayed smoothed for the next one, on 30 maps. They were run again; PP 416 F and O came back.
- **Checks are small now** (CLAUDE.md): `tools/rejudge.py` puts the rules to every saved record in half a minute; `tools/recheck.py` takes the maps that used a function (`--touched`), whose records show a mark (`--showing`), and a few at
  random, and runs more at once by the memory they really use. Each record says which code checked it (`software`), so a release may be made of records of several.
- **Maps not run with this code: 420 of 755**, of which 186 have a section that could gain by it. In batches of about 30, when it suits.
- **Not built**: keeping the results of line searches between runs. It would only speed up running the same map twice, which is what we now avoid.

### 2026-12-25 (night): folio strips that were missed, 64 of them

Blake: "Let's do the folio strips". `NO_LINES.md` counted 13 on seven sheets. The finder was run over all 77 structure sheets of the 60 folios (1.5 minutes): seven more had strips printed on them and
nothing in the records, for a sheet that gives nothing leaves no trace.

- **Causes, mended** in `folio.py`: strips looked for over a whole folio's bounds and not the sheet's own quadrangle; the paper's color taken from a pale map; wide strips refused for the paper at their ends; and strips read
  off the margin and legend, or twice from their two edges. `NO_LINES.md` has each, and the eleven still missed.
- **Checked on the 43 folios it touches**: pass 85 to 117, review 84 to 96, fail 32 to 24. 64 strips are new (34 pass, 21 review, 9 fail); eight fails and four scraps are gone. Seven passes are none now: a 1.7 in scrap of the
  next strip, five short pieces that are one full strip each now, nearer the ground and with less of it named, and one strip traced again with less named. Six new passes drawn at random were looked at: all follow the ground.
- **A sheet's shift by its sections is weighed by their lengths too** (`ground.shared_shift`, SPEC.md §10.1.2): a 3 in scrap had outvoted Folio 219's. Asked of all 513 plates with two sections or more, it moves one more: Folio 196's
  map, 11 mm south, which was known to lie 12 mm too far north.
- **The collection**: **1,217 pass, 566 review, 417 fail, 631 no line** (1,185, 554, 425 and 631 before).
- **Two faults of my own on the way, found by the check**: a strip's reading from its other edge was given a say in the sheet's depth below sea level, and all of Folio 16 lay 1,100 ft high; and a longer reading, upside down, was taken over the
  right one and then dropped for being upside down. Both are mended, and the other side of a strip seen to be upside down is now read in full.

### 2026-12-25 (night): the new placing brought to 50 more maps, 1,217 passes to 1,230

Blake: "then we can do the placement work", and later "Placement can finish but let's target a stopping point for sometime this evening". The first batch of maps not yet run with the code of the held sections: 45 of the 171
outside the folios that could gain by it, those with most to gain first, and five at random. 16 minutes; every map finished.

- **On the 50 maps**: pass 28 to 41, review 44 to 34, fail 81 to 78, no line 20 to 20. 14 sections are better and none is worse; the five random maps changed no status.
- **The 13 new passes**, each looked at on its map: 12 lie on their printed lines (PP 413 A; PP 956 C; I-1663 A, B and C; OF-97-697 A; Bulletins 1063-B B, 1161-F B, 1217 B and C; WSP 1468 B; WSP 1779-W C). **PP 413 B does not
  quite**: its bend is put 460 m too far east, and the leg west of it lies up to 160 m off (HELD_SECTIONS.md). Not mended. SIM-3065 A went from a fail to a review.
- **The collection**: **1,230 pass, 556 review, 414 fail, 631 no line** (1,217, 566, 417 and 631 before). `tools/rejudge.py` lists nothing.
- **Left**: 126 maps outside the folios that could gain, the likelier ones done. No batch is needed before 0.4.0.

### 2026-12-25 (night, last): release 0.4.0 built and ready; not yet pushed, tagged or published

Blake: "Go ahead with the QGIS colors and let's prepare for 0.4.0 release".

- **1,730 sections from 580 USGS maps, 1,213 pass and 517 review** (0.3.0: 589 from 233, 156 and 433), built at f874ce6 in some three minutes: a release's maps are built side by side now.
- **QGIS styles** (`qgis.py`, SPEC.md §5.6): each GeoPackage opens in the map's own colors with its symbols. Looked at in QGIS 4.0 itself, without a window; every layer of every map opens with its style, and all 580 files pass GDAL's validator.
- **Before the build, every placed section was searched for a better place on its map** (`ground.places`, 1,753 sections in under four minutes) and the ink under every line was measured. Of 71 that the ground would
  put elsewhere, most lie on their printed lines. 21 maps still on older code whose lines were hardly on ink were checked again: ten more passes, nothing worse, three of them lines that had been wrong (OF-97-481 A, I-830 A, I-589 C).
  **13 sections known to be in the wrong place are held out** by a list (`sources/known_wrong.json`): PP 490's map is 0.4 to 0.6 km too far east, WSP 1358's 4.5 km too far north, and five more.
- **Found by the way and mended:**
  - *A release wrote another line than the one checked* for Folio 48's sections, up to 3.2 km off: a ruled section's page line is where it is drawn on its sheet. 0.3.0 has it too.
  - *95 replies of the vision model were no answer* ("the file doesn't exist") and were read as "nothing found": two checks asking about one picture shared a file, and the first to finish removed it. Each question has a
    file of its own now, such a reply is no answer, and the 27 maps that had used one were checked again (22 minutes): two fails are reviews, nothing worse.
  - Names whose letters the PDF doesn't give (I-2660), and shapes that cross themselves when rounded for the JSON.
  - The readings packs of 0.2.0 and 0.3.0 name this machine's home folder in 13 replies. `tools/caches.py` leaves it out now.
- **Seen and not mended:** `FillRGB` of thin dark beds is often a neighbor's color (`bodies.regions` leaves out a halftone's dark dots as ink). It feeds the names too, so it wants a check of the maps it changes.
- **Folio strips' numbers are not stable** across releases, as SPEC.md §4 had said they were: some 25 of 0.3.0's are another strip's now.
- **The six held-out sets, measured again**: 120 of 220 printed sections pass (38 in 0.2.0), 130 are placed true (63), 205 are found and read (188).
- **Documents**: README, a new and shorter `DATA_QUALITY.md` with its table as a file (`docs/quality/v0.4.0.csv`; the old one is in `docs/history/`), examples, census, and 0.3.0's log moved to `docs/history/`.
- **The collection**: 1,240 pass, 552 review, 408 fail, 631 no line.
- **The assets**, in `~/bsg-cross/dist/`: the data (146 MB, SHA-256 ff231a04…), the images as a download of their own (1.3 GB, 01d7cb5f…), the readings pack (835 maps, 437,317 readings,
  395 MB, 3a8c4e66…) and `RELEASE_NOTES-v0.4.0.md`. A fresh `BSGX_HOME` with a pack checks I-2653 to the same record as here.
- **The API** has it loaded on this Mac, and its checks report no problem but one place 3 cm from an upright contact.

Not done, and Blake's: pushing, the tag v0.4.0, publishing it as a pre-release, the API's deployment, and withdrawing the data of the older releases.
