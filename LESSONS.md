# Lessons

## NGMDB

- The MapView JSON API (`/connect/apiv1/mv/?llb=[W,S],[E,N]`) is undocumented
  but open, and accepts an honest User-Agent. Coordinates are **lon,lat**;
  lat,lon returns zero results without an error.
- `/connect/apiv1/mv/{id}/` gives per-sheet `maptypes`; "cross section" there
  is how to find maps with sections without downloading anything.
- Sheet downloads (`/ngm-bin/pdp/img_download_form.pl`, GeMS downloads) sit
  behind Cloudflare Turnstile plus a token and 429 rate limits. That is a
  deliberate access control: don't automate past it.
- NGMDB bounds can be off by a minute: MS-35's north is listed as 39.6167
  while the quad (and NGMDB's own record for the 1995 edition) is 39.625.
  Snap 1:24k quads to the 7.5′ grid.

## Born-digital plates (CGS)

- The collar's corner coordinates are part of the raster topo base, not the
  text layer, so corners can't be read as text.
- Neatline edges are not vertex peaks: a polygon clipped at the neatline puts
  only two vertices on it. Weight near-axis-aligned segments by length, and
  require the two edges to sit the map's expected size apart, or scale bars
  and insets below the face get merged into it.
- A plate can have `image_cover` ≈ 1 (the topo base images span the page) and
  still be fully vector. Classify by text and vector counts first.
- CGS sets geologic-age symbols in a custom font, `aaaGeology`, whose text
  layer maps Pennsylvanian `IP` to `&` and Cambrian `Ꞓ` to `_`: `&eu` = IPeu,
  `P&m` = PIPm, `_s` = Ꞓs. The same plate also sets some Cambrian labels in
  Helvetica as `Cs`/`Cd`. Decode unit symbols per font, not per string.

## Scans and the pixel path

- Some "text layers" are the publisher's OCR: invisible text (texttrace type
  3) over a scan. OF-97-04's reads a 2000 tick as 1000. Don't let it outrank
  our own OCR; keep both and let the axis fit choose.
- Tesseract at 300 dpi with `--psm 11` reads section labels and elevation
  ticks well, but drops primes (`A′` → `A`) and misses bold-italic end letters.
  Sections must be findable from a pair of axes alone.
- Collinear numbers aren't always elevation axes: UTM collar ticks (4385,
  4384, …) fit a line perfectly. Require steps ≥ 50; end ticks may be
  irregular (MS-36 runs 8000, 6000, 4000, 2500), interior ones not.
- Unit words mislead when two sections sit side by side ("FEET" from the
  neighbor's axis). Feet and meters axes on one section differ by 3.28; use it.
- Don't mask text before finding the section's connected ink: a label sitting
  on the profile line cuts it, and the widest remaining piece is a buried
  contact. Find the component on raw ink; mask text only when reading the top
  edge, and bridge the gaps.
- Thin neatlines render light gray at 100 dpi; detect dark lines at 150 dpi with
  an unsaturated-and-fairly-dark test, not near-black.
- Some scanned map images have no neatline at all, just content that stops at
  the quad boundary. Find the face where ink density steps, at the expected size.
- Section-line labels often sit in the margin beyond the neatline; clip traces
  to the map face or they come out too long.
- Sections on quads are drawn at map scale, so the section's paper length is a
  strong prior for which A/A′ pair (and which stroke) is the trace. OF-14-14
  joined a 2 km legend-ish pair until this was used.
- Plates in a ZIP can be printed at a different size from the map plate
  (OF-14-14 plate 2 ≈ 94%). Map sections onto the trace's measured length, not
  onto the map scale.

## Elevation and datums

- The ground is read from USGS's own elevation files since 2026-12-23 (`dem.py`): a
  file a degree square, named for its north-west corner (`n40w106` is 39° to 40° N, 105° to
  106° W), running six cells past it all round, so the four cells round a point are always in
  one file. All 319 squares our maps lie on have one. They stop at the coast and the
  borders, where the service is asked. USGS brings them up to date often (204 of the 319
  were from 2026), so a line's heights are kept with the files' dates.
- Opening one of them by reading its first block costs a megabyte nobody wants.
- 3DEP `getSamples` takes a whole multipoint in one POST and returns 1 m
  values in meters, keyed by `locationId` (not in input order). It throws the
  odd 502; retry with backoff and cache replies. Some evenings it stays
  down for longer (504s, 2026-12-21). A batch that never came was once left
  as no data and the section judged on the rest, which nothing in the record
  said; now the check stops and the map is run again. Of points none of which
  it covers (60 km off Cape Cod) it doesn't say "NoData": it answers 200 with an
  error, "Failed cloud operation", each time. Ask again with a point on land
  added: an answer then means the others have no height, another error that the
  service is in trouble.
- pyproj's `Transformer.description` reads "unavailable until proj_trans is
  called" even after a transform; use `get_last_used_operation()`. NAD27 →
  NAD83 in western Colorado is about 52 m west, 2 m south (op "NAD27 to NAD83
  (7)", NADCON).
- A section drawn true with its scale in meters, read in feet, reads 3.28
  times exaggerated and sits thousands of feet under the ground with its
  shape right. The unit is often not where an axis reader looks: set
  sideways along the axis ("Meters"), on one of two scales side by side
  ("3000 m" beside "10,000 ft"), in a note elsewhere, or not printed (ticks
  at 305, 1525 and 2745: round feet in meters). The exaggeration says it
  where the word doesn't. Correlation is the same in either unit; the
  error and the best offset are not.

## QA

- At small scales 1 mm of map is more than flat ground's relief (780 ft
  at 1:237,600), so an RMSE "in limits" there says nothing: a top flat at
  its frame's base 500 ft under the ground was a review. On ground too
  flat for correlation, compare the error with the ground's own relief.
  But r under 0.5 is not enough to fail: sections following flat ground
  within 100 ft read r 0.2 to 0.5, and a fail is not released.
- Correlation says nothing of size. A drawing's base line read as its
  surface matched a hillside at r 0.96, and a scale misread left a third of
  the relief at r 0.94. Compare the spread of the heights read with the
  ground's: of some 1,300 passes and reviews ten had under 0.4 of it, none
  rightly, and every pass has 0.6 or more. Where the drawing would hardly
  show the ground's relief, a level line can be right.
- Raw RMSE punishes canyon walls: a section drafted 1 mm off along its line
  gives hundreds of feet of vertical error where the wall is steep. Judge the
  fit at the best small along-line offset and keep the raw numbers too.
- Turning the datum shift on or off moved MS-35's best offset only 10 m,
  because the line crosses the canyon obliquely: a sideways shift also looks
  like an along-line shift. Don't use the offset alone to diagnose datum errors.

## Asheville (NCGS, folios)

- NC DEQ's free GQ downloads are scans wrapped in a page about half the paper
  size. Page inches ≠ paper inches; estimate the scale from the map face (its
  shape at k × expected size), re-lay the page at real size, then OCR again
  at 300 dpi of paper (upsampled) or the tick labels are too small to read.
- Only search for a scale when the face isn't found at scale 1: correctly sized
  pages (the folios) otherwise get a spurious, better-supported scale.
- Scale estimates can still be wrong (Bat Cave came out 0.29 against ~0.41).
- A text layer can be garbled (custom fonts without a Unicode map: GMS-13's
  unit labels read `;DIH`, `:NNZ`). If the text layer yields no sections, OCR
  and keep both readings.
- Tick labels carry foot marks (`2500′`); accept `'`, `′`, `’`, `ft`, `m`.
- Paper-relative darkness finds faint neatlines, and also legend panel boxes the
  same size as the map face. The face is the one the section line runs across.
- Folio structure-section sheets draw each section as a strip along its line on
  the map, vertical scale = map scale, no axes. The axis-based reader can't see
  them.
- Low relief makes correlation meaningless (GMS-14 A–A′ crosses 222 ft); judge
  those on RMSE and send them to review with the reason.

## Folios and small labels

- Folio structure sections are placed on "the line at the upper edge of the
  blank space" (the folio text), i.e. the sky band's cut edge, not the sea-level
  baseline. Reading the baseline as the line gave r ≈ 0.
- Sample the strips' paper color inside the map face: the page margin can be a
  different white from the cream strips.
- Sea level is where the section body ends (paper resumes), not the darkest
  straight line: that is often the strip's outer cut edge, ~0.12 in further.
- Scan for the land surface from the sky side; scanning from sea level stops in
  pale rock units.
- Thresholds counted in pixels break when the resolution changes; express them
  in inches x dpi.
- Duplicate readings of one strip differ in quality; "keep the longer" and
  "dedupe within 0.6 in" both threw away good strips (parallel strips sit close).
- Italic, slightly rotated end letters defeat Tesseract even on clean crops;
  a unique line of the right length plus the 3DEP check is the fallback.
- A section's own frame lines are straight, the right length and carry its
  letters at their ends: exclude section frames from line-first searches.
- Later folios lay their strips on the map itself, aslant along their lines
  (Globe, Bisbee, Clifton, Ray, Central Black Hills). Their base heights
  ("3000 feet above sea level") run along the strip at its angle, so an
  OCR that reads only level or sideways never sees them; turn the crop to
  the strip. Turn it in gray and smoothly, then binarize: turning the black
  and white crop pixel by pixel broke Ray's lettering.
- On a strip laid on the map, the map's own lines past its end look like a
  sea-level rule beside it. Central Black Hills' strips took one inside the
  body and sat 1,700 to 4,700 ft under the ground, with "Sea level" printed
  at their base.
- A second reading with nothing printed for it (sea level at the base) must
  put the drawing on the ground, not only beat the first: halving a
  3,500 ft error left Philipsburg S1 1,700 ft off, and a review.
- A strip read upside down (sea level above its line on the page) is
  nearly always misread: 27 of 31 failed, none passed. Mount Mitchell's is
  printed so and reads right, so upside down is a reason to try the other
  side, not to drop it. Strips at exactly 90° along the face's edge are
  bands of margin paper, not strips.
- A ruled land line across a flat plain looks like a frame line in the sky:
  straight, thin, paper under it, more drawing below. A rule taking out
  such lines a little aslant fixed one frame top (Bulletin 1175 Z) and
  removed PP 257-A E's land; it was not kept (2026-12-20).

## Legends and unit names

- On a scan, a unit's color in its drawing is a poor guide to its legend
  swatch: for polygons whose label names them, the own swatch is the
  nearest for a third of the area (median ΔE 6.7, a quarter over 14). The
  swatches are sampled right (no shift on average); the units vary. Any
  color rule there names about one polygon in six or seven wrongly.
- A scan whose legend finder finds no boxes usually still has a legend:
  small boxes beside their names, a correlation chart, a description of
  map units in columns. Its OCR reads the heading (EXPLANATION,
  DESCRIPTION, CORRELATION) on every such map tried; read the columns
  under it. A description runs on across columns and wants full-size
  pieces, not a shrunk column.
- A legend read that way may be partial, and a label it lacks should keep
  its symbol. But only a vision model's label: Tesseract reads hatching as
  TT, TTT, SS, and kept, they outvote real labels.
- A legend swatch that is the paper (a unit printed uncolored, or a box
  read white) is no color evidence: every blank polygon is "in its
  color". On colored scans it was half of what the color check flagged.
  Nor is a blank polygon evidence against its name: pale scanned fills
  read as paper (flagging them took 16 passes, tried and undone).
- Paper is not white. On 333 of 1,214 scanned sections the sheet is cream,
  tan, green or gray, and its color is some unit's swatch. Measure it: the
  commonest color above the land surface, not the median, which takes in a
  map or another drawing standing there. A name given to paper by its color
  was wrong every time looked at (20 of 20).
  A label printed by blank sheet is no better evidence on a colored
  section: 22 of 38 passes that were over 40% paper named by a label were
  passes on blank sheet. The unit's swatch tells it (a unit printed in a
  color is not the sheet), except where the swatch is pale itself.
- An undivided line drawing has four causes, not one: a tinted sheet taken for
  color, units leaking together through a speck beside a solid contact,
  contacts that really are dashed or dotted, and labels on leader lines.
  Find which before fixing any (VECTORIZING.md, step 3 continued).
- "Without color once the sheet's own is taken off" is not "the color of
  the sheet": pale tints pass the first and fail the second, and a colored
  section with much blank sheet does the reverse. A line drawing on a tinted
  sheet passes both. The benchmark's colored sections cannot show either
  mistake; real scans did, and the second only when the rule was tried on the
  colored ones too (741 sections), not just on those it was made for (335).
- More of a section named is not better by itself. Six OF-59-90 sections went
  from failing to "passing" with one label on a region of eight units, because
  the labels that would have told on it were of units the legend, read in part,
  lacks. Count those against the region (they name nothing), and look at every
  new pass.
- On born-digital plates a polygon's fill is exactly its legend swatch's color.
  Trust that over a label: labels for thin units sit beside them, and "same
  color as a labeled polygon" then spreads one misplaced label to every
  polygon of that color.
- CGS legend entries hang-indent continuation lines 0.25 in; a bold name and the
  regular text after it are separate text lines on one row.
- The next entry's bold title, back at the anchor x, ends an entry even when its
  swatch isn't a plain rectangle.
- The age is the first parenthesis naming a geologic time, not the first
  parenthesis. It can have parentheses of its own, "(Upper and Middle(?)
  Cambrian)", and a pattern that stops at the first `)` reads no age there.
- A line that names an age left of a swatch is a bracket only where the legend
  has brackets. Where the units have their ages in their own text it is
  another column's, or the table of geologic time: 30333's Miocene basalts
  were Triassic by it (`units._drop_brackets`).
- NCGS (GMS-14) swatches are 0.47 in squares; ages are bracket labels to the
  left; descriptions are paragraphs tagged "(Zags)".
- **A formation's name is not unique, and its place says which it is before its
  age does.** Macrostrat has an Eocene Orwell Member for Vermont's Ordovician
  Orwell Limestone; but where its columns at a map hold a name with another age
  than the map's, it is the same rock since redated (8 of 8: the Kingston
  Peak, the Phosphoria, the Knox). Geolex lists the states of each use, which
  tests a link by something it wasn't made with (`names.py`).
- Macrostrat's `adjacents=true` fails (500) at a point in two overlapping
  columns; `columns?all` once and distances do instead.
- Geolex `?name=` returns related units (Dotsero → Clinetop, Leadville →
  Beulah); accept only an exact unit_name.
- Macrostrat has no "Lower/Upper X" intervals; map to Early/Late. Old maps'
  "Late Proterozoic" is Neoproterozoic.

## Polygons from pixels

- Lift text out of the linework *and* out of the color regions: otherwise each
  label (dark glyphs on a light fill) becomes a little region of its own.
- Don't let a k-means cluster spread a label: two units in one color family
  (Dakota and Mancos greens) share a cluster, and "same cluster as a labeled
  region" names Mancos slices Dakota. Borrow only from a near-identical color,
  with no rival label nearly as close; line drawings never borrow.
- A plate's legend can be partial (OF-14-14's plate lists surficial units; the
  bedrock ones are in the booklet). Keep text-layer labels the legend lacks, by
  symbol; require OCR labels to match the legend.
- Unit symbols start with an age letter; that alone rejects "Rocks", "River",
  "Park" without a stoplist.
- PyMuPDF's synthesized spaces follow glyph widths, which some fonts get wrong;
  `TEXT_INHIBIT_SPACES` gives the PDF's real spaces.

## Folio strip units and vision labels

- A vision model reads folio strip labels and scanned legends that Tesseract
  can't (old serif type, the Archean `AR` ligature, the Cambrian Ꞓ). Haiku and
  Sonnet gave the same 17 labels on one strip; ~12 s a call through `claude -p`.
- Models downscale big images (Claude: long side ~1568 px). A 14 in strip at
  300 dpi is 4,200 x 200 px; cut it into overlapping pieces and stack them, or
  the labels shrink below legibility. Map coordinates back per piece.
- Folio labels sit just above the land surface, over the unit they name; take
  the first region under the label.
- The drafters label every thin band (Roan gneiss dikes in Cranberry granite)
  where it reaches the surface, so a big region's own unit is often outvoted.
  Thin bands drawn dark aren't regions of their own; pick the label whose rock,
  just under the surface, matches the region's color, and skip labels standing
  on linework.
- Paper-colored "regions" inside a strip are depths the geologist left blank,
  not a unit. Drop them.
- Binary opening of the paper mask closes the hairline gap between a label and
  the surface line under it, so the label joins the body and reads as a spike
  in the land surface. Find sky islands on the unopened mask.
- Pisgah draws its sections ~0.1 in below sea level and marks sea level with
  "Sea level" and a short rule at each end of the strip. Reading the body's end
  as sea level put every strip ~1,100 ft high. The rule is a faint ridge on a
  tinted map: detect it relative to the rows beside it, allow a pixel of wander
  and small breaks, and require both ends (a road beside one end looks the same).
- One strip read twice (a crossing strip splits its sky band): keep the reading
  with the most usable length. "Pass beats review" kept a 3 in piece of a 16 in
  strip.
- Pale units with different patterns but similar color (Whiteside granite's
  dashes, Henderson granite's squares, both pink) merge after blurring; color
  alone can't split them.
- The strip reader's old spike filter was named for spikes into the sky but,
  for both strip orientations, removed narrow dips into the rock. That turned
  out to matter: where the surface line has a gap, the scan falls through into
  pale rock, and that false dip became the "deepest point" below which sea level
  is searched for (biases of +2,400 ft when it was taken out). Keep both: fill
  narrow dips, and separately remove bumps with near-vertical walls on both
  sides (lettering standing on the surface). At 2 px, ordinary pixel steps look
  steep too; 0.015 in is the floor.
- Reading a whole legend column in one image misreads small symbols (Ꞓsh as
  Ꞓsb) at the ~140 dpi it gets downscaled to; reading each piece at full
  resolution fixes those but drops ligatures (ARc as Rc), adds diacritics (wg
  as wġ) and loses case (TRb as Trb). Keep the whole-column read for names and
  age brackets; on a disagreement take the longer symbol when one ends the
  other, ignore case-only differences, and otherwise trust the full-resolution
  read.
- Folio legend swatch colors don't name strip regions: the nearest swatch
  color agreed with the region's own label in 39 of 72 labeled regions (the
  areal sheet and the structure sheet were printed apart). Use them for display.
- Thin units drawn as narrow wedges of dense dark hatching (Roan gneiss) can't
  be split out by color: clustering with the lines blurred in merges the
  subtle brown bands, and line density lights up dense gneiss patterns as much
  as the wedges. They would need shape detection (an outlined wedge).
- Some folio strips are printed upside down relative to their neighbors (sky
  band on the other side of the line). Raggedness picked the wrong edge on
  Mount Mitchell's: pale map past the straight cut edge passes for paper and
  makes it look ragged. "Ink just past the edge" fails too (the map tint is
  dark, and Asheville prints its cut edges as lines). What works: read the strip
  both ways; the wrong way round, the "body" between land surface and sea level
  is the blank sky band, 57–85% paper, against 0–44% for real bodies.
- A sheet's sections are drawn to one depth below sea level (Pisgah: 0.105 in
  on both strips with rules). Strips whose ends are cut by a bend or the map
  edge show no rules; give them the sheet's depth when two marked strips agree.
- A strip's ends are not all section: "Sea level" lettering, blank margin and
  the junction at a bend read as land. Besides spoiling the profile, their low
  points become "the lowest land", and sea level is searched for below that,
  which put Asheville S3/S4's sea level on the strip's outer cut edge (2,400 ft
  out). The section stops where its surface meets the junk in a near-vertical
  step (no true-scale hillside has one); trim there before anything else.
  Trimming also stopped two fragment readings (Pisgah S4/S6) from forming.
- Strips on one folio sheet are not all drawn to one depth (Asheville: 0.035,
  0.045, 0.095, 0.100, 0.105 in below sea level), so a sheet-wide depth only
  works where the marked strips agree.
- With strips trimmed, one end's sea-level rule is enough, except within
  ~0.06 in of the body's end: where a section ends at sea level its rule lines
  up with the body's end (outside the search) and the lettering above it reads
  as a rule 0.04 in up.
- Low relief has to be judged on paper: an absolute 500 ft is 0.25 in at
  1:24k but 0.05 in at 1:125k, so it never covered the folios.
- Mountain folios stand their strips on a printed height, not on sea level:
  "2500 feet above sea level" (Philipsburg), "5300' above sea level" (Butte,
  sideways). Read as sea level, the rule put the strips 2,300 to 5,500 ft
  under the ground. And a sheet with one rule can still be drawn below sea
  level throughout (Coos Bay: one rule 2,550 ft deep, eight strips with none,
  each 2,300 to 2,800 ft high). Neither is safe as a correction, since a
  misread number or a sheet of mixed depths is common, so both are second
  readings the ground chooses between, and only where one fits clearly
  better (under half the error): a second reading also gives the along-line
  search a second chance, and Folio 24 S5 passed on that alone (615 ft
  against 625).

## Faults (vector plates)

- The legend gives the fault symbol exactly: the line sample beside
  "Fault—Dashed where approximately located; dotted where concealed" (1.25 pt
  on CGS plates, 1.5 pt on OF-98-03, against 0.25–0.65 pt contacts). Prefer
  "Name—description" entries: plates also carry bare "FAULT" labels in
  diagrams drawn at other weights (MS-38).
- Sections don't always use the legend's weight (MS-36 draws faults at 1.0 pt
  against a 1.25 pt legend), so "clearly heavier than this plate's contacts"
  is needed as a fallback, recorded as `line weight`.
- Heavy is not fault: GMS-14 draws its frame and axes at 1.5 pt and its
  profile at 1.0 pt. Drop strokes that run along the section's outline, and
  tall narrow strokes at its ends (axes are one path with their ticks, and
  fills can run under them, so "vertical" and "on the outline" both miss).
- A scan with a publisher-made vector layer (OF-97-04) has strokes that don't
  match the drawing (a long heavy horizontal with nothing under it). Use
  strokes only on fully vector plates.
- Dashed faults are separate short strokes, and the gap before a queried
  fault's dashes can be 0.16 in: chain collinear pieces across longer gaps.
  The "?" sits between the solid part and the dashes, so it belongs to the
  dashed run, not to an end of the line.
- Half-arrows showing motion can be drawn at the fault's weight (MS-36): a
  short stroke alongside a longer fault is its arrow.
- Take the fault from its drawn stroke, not from the polygon edges near it: a
  band around the fault also catches the stubs of every contact meeting it.
- Polygons traced from pixels sit a pixel apart, so their outlines duplicate
  every shared edge; take each shared edge once, from one side.

## Faults (scans and folio strips)

- Folio strips draw faults at contact weight, not heavy: a fault is a straight
  line cutting across the layering, running past the section's base, often
  with half-arrows above the land surface (Asheville S1). Line weight can't
  find them; their dark linework is mostly thin units (Roan gneiss bands).
- A folio's legend says whether to look: Pisgah's has no fault symbol, and a
  vision model asked about its strips "found" two (a blank notch and a
  granite's intrusive contact). Mount Mitchell's and Asheville's have one.
- A vision model's first listing confirms straight contacts and blank edges
  as faults. Drawing the candidates back on the image, numbered, and asking
  it to judge each against what makes a fault (offset layers, half-arrows,
  running past the section) drops most of those.
- The model's end points can be a tenth of an inch off. Snap each fault to the
  straight printed line in a corridor around it (Hough, scored by length x
  stroke thickness, since scans draw faults heavier), retry once wider, and
  drop what doesn't snap: wrong geometry is worse than a missed fault.
- OpenCV's HoughLinesP returns (N, 4) here, not (N, 1, 4); reshape.
- Faults aren't straight lines (listric faults flatten with depth, thrusts
  sweep). Ask the model for points along each fault, not two end points, and
  trace the printed line along them: a dynamic-programming path across a
  corridor that stays on ink (thicker ink weighs more) and moves a pixel or
  two sideways per step. A straight fit between a listric fault's ends was off
  by 0.7 in on a synthetic test; the trace stays within a pixel.
- A few guide points cut a curving fault's corners; where the curve leaves the
  corridor the path slides along whatever ink is left (a contact). Trim the
  trace's ends back, then follow the ink on from each end a pen-length at a
  time, never far past the guide's ends.
- Where a fault meets a contact, the trace can turn onto it: cut a turn of
  more than ~50° in the last stretch (scaled to short traces).
- PDF curve items were being read as their chords. Sample the Bézier (the
  fill reader already did; the stroke reader didn't).
- Thin rock bands are pairs of parallel lines and the model calls their edges
  faults. Ask it to class each candidate (fault, band, contact, blank edge),
  and drop traced lines with a second line beside them at a steady gap, unless
  the model saw movement arrows: dragged beds run beside faults too.

## Release / GeoPackage

- OpenCV's k-means (k-means++ init) draws from a global RNG that numpy seeding
  doesn't touch. Unseeded, a section's regions depended on how many k-means
  calls ran earlier in the process: Asheville S1 gave 22 regions in one run
  and 14 in another. `cv2.setRNGSeed(0)` before each call.
- Writing GeoPackage directly with sqlite3 is enough, and gives full control
  of custom engineering CRSs. GDAL's `validate_gpkg.py --extra
  --warning-as-error` (Homebrew GDAL ships it) is the check: the CRS WKT
  extension column takes no default, and every row, including the built-in
  WGS 84 one, needs a real WKT2 definition there.
- Pixel regions are traced by their outer boundary, so a unit surrounding
  another covers it. Resolving overlaps in record order can delete the inner
  unit; smallest first cuts it back out as a hole.
- Interpolating lon/lat linearly along a 60 km section line bows ~55 m off
  its geodesic. Place points along the geodesic and densify the map line
  (every 250 m) so GIS straight segments follow the same path.
- ICS chart concept URIs use Lower/Upper for epochs (LowerCretaceous);
  Macrostrat uses Early/Late. A made-up name still redirects (302), so check
  the target page, not the status.
- Section letters are assigned among the sections in a release: Pisgah S3 is
  `CSB` because S2 doesn't pass QA. They can change between releases; the
  stable key is SectionUID.

## Held-out maps (Moab)

- The first run on untuned maps gave 1 pass of 33 printed sections. Most of the
  failures were kinds of sheet the tuned areas never showed, not bad luck.
- UGS quads draw long sections running up plate 2 (rotated 90°). Read every
  plate turned both ways too. A copy turned the wrong way holds the other
  copy's sections upside down, and their number columns can still fit an
  axis: keep only sections whose text-layer lines read left to right.
- `show_pdf_page(rotate=90)` puts printed (x, y) at (y, W − x); 270 at
  (H − y, x). Measure it; don't assume.
- A rotated section's own end letters sit on the printed plate; map them back
  and exclude them from trace searches there, or the letter-position fallback
  pairs them (or the legend's "A—A′ line of cross section" sample) as a line.
- The OCR cache was keyed on sheet + page number + dpi; a rotated or re-laid
  copy is page 0 of a new document. Records also stored that page number:
  M-180's sections on page 3 would have published page 1's image.
- "Structure section" appears on non-folio plates (UGS, USGS I-maps): only
  Geologic Atlas folios get the folio strip reader (16 bogus strips before).
- The axis reader dropped the minus sign: "-1,000" read as 1,000, so axes ended
  at sea level and sections drawn deeper were cut off (M-183 kept 9 of 23 in).
- A section body can be split by a fault drawn as a gap; keep every
  substantial block, not just the largest.
- A digits-only OCR pass over a map face finds "axes" in unrelated numbers
  (2000, 299, 4): even three-tick runs must fall, be round, and step evenly.
- Section letters read from the axes or by targeted OCR don't fix the
  direction (a prime is easily missed); let 3DEP choose (M-169 A: r −0.39 →
  0.96).
- Closely stacked sections: ink entering the frame across its top edge is the
  section above (M-171 B read A's bottom unit as its land surface).
- Section lines on scanned quads are thin gray lines: an absolute darkness cut
  misses them; local contrast (30 below the neighborhood median, unsaturated)
  finds them.
- A vision model reads section end letters on map plates reliably (tiles at
  110 dpi, ~10 s a plate). Between a letter pair, search straight lines (ends
  within 0.2 in of the labels) scored by ink coverage: thin lines crossing dark
  units break an ink-following trace but still cover 97–100% of a straight
  line.
- Re-lay only scans. A drawn page (vector paths, no image) is at its authored
  size, and the face-size search finds a face-sized box among section frames:
  M-180's section plate was enlarged 1.27× that way. Its vertical exaggeration
  read 1.27 instead of 1.00 and every section sat ~800 m off. A non-round VE
  is a sign the page scale is wrong.
- Maps of irregular areas end at a river or a county line, so the rectangle
  around the content is not the face. The printed graticule labels are: on
  M-180 a "110°00′ W" at the top and bottom edges put the 110° meridian 1.7 km
  from where the content rectangle and the bounds put it. Fitting longitude
  along each edge from its labeled ticks moved the corners 1.6′, and all five
  sections went from review (±800 m) to pass.
- Corner labels sit beside the corner (a right-aligned "109°00′ W" ending at
  it); interior labels are centered on their tick. Snap a label near a corner
  to the corner.
- OCR reads hatch patterns as words ("SSS", "SRS", "Sees"), often at
  confidence 100. Their boxes are too tall or too wide for their letters.
  Masked as labels, they erased GM 202-NW's land surface for 1.5 km (r 0.78 →
  0.994 once only text-shaped words are masked).
- Tick values are round, but a meter axis beside a feet one reads 3048, 2438,
  1829 (C-97-A): count a converted round value as round. Drop a non-round end
  tick ("20004" for 4000) rather than the whole axis.
- Sections stacked in a column share an axis column: an axis belongs to the
  nearest letter above it. With another section's letter in between it is
  that section's (GMS-13: A was framed on D's axis).
- Scans aren't flat. A ruled section line drifts 2–3 px off its best straight
  fit over an inch, which the fit reads as no ink (GM 202-NW lost 1.9 in).
  Follow the ink out from each end, allowing the drift, as far as the label.
- Tesseract TSV through `csv.DictReader` with default quoting: a word that is
  a '"' (seconds marks, ditto marks) opens a quoted field and swallows every
  row to the next one. 79 of 137 cached pages had lost rows (~99,000 rows).
  Use `quoting=csv.QUOTE_NONE`.
- NGMDB bounds can be the publication's, not the plate's: I-2088's are
  0.25° × 0.375° (after snapping to the 7.5′ grid, which a non-quad map isn't
  on), its map 0.21° × 0.17°. A face sought at the bounds' size re-laid the
  plate at 0.75× when it is at real size. The plate's own lat/lon labels give
  both the scale and the extent.
- Section lines bend (C-97-A runs through drill holes) and long scanned lines
  bow, so no straight ray stays on them: a ray a fraction of a degree off ends
  beside the line and the next leg starts from nowhere. Follow the ink in
  0.05 in steps, refitting the heading to the last inch; at a dead end, try
  headings by short trial tracks; then simplify to legs and fit each leg.
- Section frames are padded above the letters, so a map's own letter just
  above a section drawing falls inside one (Map 74's A). With only one end
  letter left, search the straight line of the section's length leaving it.
- "Another section's letter sits between this letter and the axis" must
  mean a labeled row (letter and primed partner): a stray "E" took M-181's
  C axis and the section was renamed E.
- A park or district map with a stepped outline labels each step's corner
  with a longitude and a latitude printed together. Paired, snapped to the
  nearest crossing of long straight runs, and fitted affine with a
  three-point consensus (one label was misread "109°00′"), four of Map 74's
  six pairs agree within 2 pt and imply its 1:50,000 scale within 0.4%. The
  content rectangle had put them up to 6.8 km off.
- Corner labels on 1970s NCGS quads are too small and faint for Tesseract
  at any resolution, but a vision model reads them (Bat Cave: page scale
  0.50, where the face-size search said 0.36). Overlapping tiles report a
  label twice a few points apart: merge same-value labels before fitting.
- A scanned neatline is skewed (Bat Cave: about 1°, 29 pt over the face's
  height), so no pixel column holds it: fit a tilted line. A snap can land on
  a road or scale bar inside the margin; keep the set of snapped edges whose
  face has the size the bounds give.
- A dark-pixel trace between OCR letters can be the right line but stop
  short where the line crosses dark units (GMS-13 D: 0.78 of the section).
  Follow a short straight trace on along its ink before trusting its length.

## Lettering on scanned surfaces, section scales, bias

- Unit labels joined to the land surface by leader lines, and arrows pointing
  at it, are part of the section's connected ink, so the top edge climbs over
  them (M-171 A: eight bumps of 100–300 ft; I-2088 C: a "BEND IN SECTION"
  marker read as a 1,250 ft tower). Masking the words OCR read doesn't cure
  it: the leader stays, and half the labels aren't read. What sets lettering
  apart from a hill is sky under it: paper that connects round it to the sky
  above. The surface is that sky's floor.
- Following the sky needs guards. An uncolored drawing is paper inside, and
  a faint surface line has gaps (GM 202-NW dropped 300 columns onto hatch
  marks in a trial): follow the sky only down to just below the lowest ground
  within 0.3 in, and lower a stretch only when it is narrow and its new floor
  is ink. Under lettering the sky stands on the surface line; inside a section
  it runs down to the limit.
- A masked label lying on the surface line opens a way through it (a trial
  that masked every read label cost OF-97-04, MS-36 and OF-98-03 their fit).
  Put such a label back as ink, unless there is paper under its box: that is a
  label held above the ground by two leaders, and left in it closes the pocket
  beneath them.
- Pale units pass for paper. "Any paper under the edge is sky" would drop the
  surface through a thin pale surficial unit; the paper has to connect to the
  sky. So a pocket closed by an unread label and its two leaders stays (M-171
  A's "Jms").
- A correct reading can score worse. M-171 A's east third is drawn about
  100 ft below 3DEP, and the label bumps there stood nearer the ground than
  the surface does: one version of the fix scored 76 ft, the more complete one
  80. Judge a change to the surface reader on the images and across every
  section, not on one section's RMSE.
- A section can be drawn at another scale than its map. M-169 B says "This
  cross-section reduced to 1:37,500. Vertical and horizontal scales are
  equal." on a 1:24,000 quad; measured against the map's scale its vertical
  exaggeration read 0.65 and its length 0.62 of its trace. A non-round VE
  means a wrong scale somewhere, not only a wrong page scale: look for a note
  under the section. The note is set too small for the page OCR at 300 dpi
  (it read "to", "scales equal."); the strip under the section at 400 dpi
  reads it.
- In eight non-passing sections more than half the squared error is one
  constant offset (M-169 B: 204 of 206 ft; Bat Cave 453 of 533; Pisgah S2 415
  of 435). A profile that is the right shape at the wrong height is a
  different fault from a wrong shape (sea level, a tick misread, a trace
  beside the ridge instead of over it), so the QA reasons say which.
- The left axis often reads fewer ticks than the right, and a section's body
  was cut at the left axis's lowest read tick: I-2088 A stopped at 1,000 ft
  where the right axis runs to sea level, M-169 B at 1,000 ft where the
  drawing runs to −14,000 (11 pixel-read sections). The base is the lower of
  the two axes' lowest ticks, when they are one scale.
- "One scale" can't mean "the same elevation at the same height on the page":
  a scan is skewed, and a section's two axes sit 6 pt apart on M-171 A.
  Compare feet per point (within 2%) and allow 0.2 in of offset.
- A QA pass says where a section is, not what is in it. After the Moab work
  18 of the 47 passing or review sections had no unit on any polygon: every
  Moab section read from pixels, M-180's five vector sections, C-97-A's two
  and the NCGS scanned quads. Unit naming was built on the Glenwood CGS
  plates and the folios. The release holds such sections out; 13 remain.

## Legends that aren't text; units that share a color

- A plate can be vector and still have no text: UGS M-180's description of
  map units is 33,900 paths and zero characters (its type is outlines). The
  legend reader, which reads symbols from text spans inside swatch boxes,
  found no legend, and the map's five passing sections had no units.
- The boxes are still exact: rectangles with the units' fill colors. Take
  boxes and colors from the PDF and only the reading from a vision model.
  Number the boxes on the image so each answer is tied to a box; read a
  column at a time (two chunks at 150 dpi keep 8 pt type legible) and ask for
  the age headings in reading order, carrying the last one into the next
  column. Tesseract read about half the symbols in the colored boxes.
- Legend boxes are told from a correlation chart's boxes by the description
  beside them (OCR words), and by their size: one stray 15 pt box started a
  "column" that cut the Triassic and Permian entries off from their names.
- Sections lump units. M-180 draws formations on the map and groups on its
  1:100,000 sections ("P", "TR", "Jgc", "Km": "shown on cross sections
  only"), in the same colors as one of their formations: 7 of a section's 8
  colors are shared by two or three legend units. Taking the first legend
  entry of a color (what the nearest-color fallback did) names them wrong
  without a sign. A printed label in the polygon decides; labels on the map's
  other sections vote for the color; with no label anywhere, no unit.
- Tesseract can't read the Triassic ligature, so "TR" polygons got no label
  from OCR words (up to 22% of a section's area); a vision read of the
  section's labels does. Its positions are approximate, which a label that
  must also match the polygon's color forgives.
- Type set as outlines comes through as fills: 515 of M-180's 637 section
  "polygons" were letters. Small near-black fills are lettering and
  arrowheads, not units.
- `max(set(hits), key=hits.count)` breaks ties by set order, which for
  strings changes with every Python process (hash randomization): OF-98-03's
  region holding a "Jm" and a "Je" label changed name from run to run, three
  results in three runs. Break ties by something on the page (the label
  nearest the polygon's middle).
- Values that reach the release through a `dict.get(how, how)` leak whatever
  the pipeline calls them: `label+colour` and `section_colour` were in the
  local build's `UnitAssignment` without being in SPEC.md.

## Rendering

- MuPDF keeps decoded images in a store, and a render at one resolution
  reuses an image decoded for a finer one, scaled down, where a fresh render
  decodes it coarser. The same page, clip and dpi come out a level or two
  different in a few pixels depending on what was rendered before, and on
  thread timing if tiles are rendered in threads. (This is the "±1 in 5,713
  pixels" of FAULT_DETECTION.md §4.)
- It moves results. A legend render added before a trace search turned
  C-97-A B's bent section line into a straight one (pass to review). And
  vision replies are cached by image bytes, so a shifted image is asked
  about again and answered differently.
- A PDF page can be stored turned (`/Rotate 270`; NO_LINES.md has the test). Its picture and `page.rect`
  come turned upright; its words and drawings do not, so a line found right by
  its letters lies on no map face found from the picture. 13 maps have such a
  plate, and none of their sections passed (2026-12-22). `plate.open_sheet` opens
  every sheet and takes the turn out. `page.remove_rotation()` also drops the page's
  crop box without a word, which must be put back. Points read off such a page
  before then are in the turned frame.
- Empty the store before every render (`raster.pixmap`) and render tiles one
  after another. Then the whole pipeline is repeatable: `tools/recheck.py`
  on 28 maps gives the same 59 records run after run, in parallel or not.
- The fresh renders were also better: C-97-A C got a trace and passes, A
  fits at +50 m instead of +450, OF-14-14 A passes at +40 m instead of
  reviewing at -110. Nothing got worse. Borderline traces had been sitting
  on whichever pixels the history gave them.
- A clip rendered directly is not the same pixels as that clip cut from a
  whole-page render, except at the scan's own resolution (differences up to
  140 levels at 100 and 200 dpi on a 141 dpi scan): the scaler's phase
  follows the clip. So "render the page once and crop" is not a free
  speed-up; it would change results.
- A clip cut to the page (`r & page.rect`) can be empty, and an empty
  clip renders as a picture 0 px high that MuPDF won't write as a PNG
  ("Invalid bandwriter header dimensions"). A face placed from its
  graticule can have a corner off the page, so its margins can lie wholly
  off it (I-2670). Skip such clips before rendering.
- Tesseract reads no picture over 32,767 px a side and says only "Image
  too large" on stderr, exiting 1. A strip under an 80-inch section at
  400 dpi is 32,817 px (OF-84-684). `ocr_region` reads such a crop at the
  dpi that fits.

## Units on scans

- Legend boxes on a scan: look for patches of anything that isn't paper whose
  filled-in shape is a swatch-sized rectangle. "A dark outline round a light
  inside" missed half of M-171's legend: olive and gray fills are as dark as
  linework. Boxes that touch each other (a correlation chart, a table) are
  one patch of another shape, which leaves them out for free.
- Legends differ in where the name is: beside the box (most), or centered
  under it (NCGS quads), and one plate can have both (a chart of units with
  names under the boxes, and their descriptions with names beside). Read
  each layout as its own set of columns.
- **A heading dates its own units and no others.** One that is an age holds
  until the next; a formation's ("TWIN CREEK LIMESTONE (UPPER AND MIDDLE
  JURASSIC)") holds for its members, and the next formation has a box of its
  own and no heading. Carried on "until the next", it made the Triassic
  Thaynes Jurassic, and a heading the model missed did the same for the ages
  after it. The unit's own age comes first, and a heading's has to agree
  with the letters of the symbol (`ages.Under`).
- **A symbol's letters check an age, and give the period where none is
  printed**: of 5,500 units with both, all but 9 agree once the headings are
  right. But read them by the map: P is the Pleistocene on folios, the
  Pennsylvanian in Utah and the Proterozoic in Colorado, A the Algonkian, C
  the Carboniferous or the Cambrian, Tr a Tertiary rhyolite or the Triassic
  (`ages.meanings`). And try such a rule on the units it is for, against
  something outside the map: only Macrostrat's ages showed that a unit named
  in words was read by its name's first letter ("Morrison formation", M,
  Mississippian).
- Errors that look right are not in a count of odd ones. The API's count of age
  texts that are headings found 328; 104 more read "MISSISSIPPIAN" or
  "Triassic" and were as wrong.
- Where a legend has no age headings, the age is often in parentheses after
  the name (I-2088), and a heading that isn't an age is the formation a
  member belongs to ("Chinle Formation" over "Upper member"). UGS legends
  give ages only in the correlation chart.
- Labels on scanned sections aren't in their units: they stand above the
  land surface over them, or beside them on leader lines. Asked to say where
  each label points, the model mostly gave the letters' own positions. What
  works: the label names the region within 0.35 in whose color is nearest
  the unit's legend swatch, nearer regions preferred. With labels inside
  regions only, 4-10 of 46 labels landed (I-2088 A).
- The vision model reads the Triassic ligature as Tr, T, Ƭr and as the
  Cambrian glyph, on one section. Match a label to the legend by its tail
  when exactly one ligature symbol has that tail.
- Form lines drawn in a darker shade of their unit (foliation in gneiss)
  each become a region. Thin regions lying inside one other region can be
  merged into it (I-2088 A: 172 polygons to 70); a thin unit between two
  different units stays.
- Legend colors name regions only on a colored legend printed on the same
  sheet (M-171: the nearest swatch is within ΔE 6 of the region). Across
  sheets it agrees with the labels about half the time (I-2088), and a line
  drawing's swatches are all paper: with one read, every blank region
  "matched" it (Bat Cave), so the fallback needs three swatches that differ.
- Small symbols on half-size scans read differently from call to call
  (Skyland's `gms`, `lgn`, `Ꞓhg` came back `gr`, `lg`, `Ꞓh` from a different
  crop). Read them at 200 dpi.
- A vision call that fails or times out must not be cached as an empty
  answer.
- **A bed with a wrong name often has the right label in it, of a unit the
  legend lacks.** Labels the legend didn't know were dropped before naming, so
  the bed took the nearest known one: Bulletin 1137 B's Navajo sandstone,
  labeled Jn three times, was Qs from a dune's label. On 1,076 scanned
  sections 2,562 labels of 633 kinds went so. Let an unknown label hold its
  region and leave it nameless; then ask what the unit is.
- **A legend read in part looks like a whole one.** Boxes that hold two or
  three units, columns either side of the heading, legends 40 in long and
  units on another plate all leave a list that seems complete. What shows it
  is the section: labels on it that the list can't account for.
- **Headings are set letter by letter and misread.** E X P L A N A T I O N
  comes out of OCR as single letters or not at all, and EXPLANATION as
  KPLANATION or EXPLANATIO. Spacing and a loose match found 65 more on 805
  plate pages.
- **A Quaternary label at the land surface is the cover's.** Of the 60 largest
  thick regions named for a Quaternary unit about 40 were bedrock under a
  veneer too thin to be a region; where the label was printed well down in
  the bed, all ten were right. How deep a label stands in its region says
  more than how many there are.
- **Blank sheet comes up to the land surface.** Between thin covers, and where a
  drawing leaves a stretch out, the sheet below a drawing runs up to the
  ground, so "it touches the surface" doesn't make it rock. Nor does a label in it
  at the surface, which is the thin cover's: only one printed well down in it,
  or a name in words.
- **Alluvium under rock is a wrong name, not odd geology.** In the records of
  2026-12-22 27 of 316 passes had a Quaternary deposit under older rock. All
  were looked at: 23 plainly wrong, one right (QTa, older alluvium, under
  the Bouse Formation), three not settled. A veneer's label had gone to the
  bedrock, or a yellowed sheet below the drawing had matched the palest
  swatch, which is a Quaternary one. Take the name away and don't
  give the next label over: that was wrong as often. Younger rock under older
  in general says much less: most of it is thrusts and overturned folds.
- **Measure on records made by the code as it is.** That count was four times
  what the code of the day gave: two days of naming fixes had not reached the
  records yet.
- **Judge a naming rule on regions drawn at random, not on the sections that
  come to pass.** Passes gained are nearly all right whatever the rule: they
  have to agree with the rest of the section. The regions renamed show the
  mistakes (item 10: of 70 at random some 52 better, 15 no better or worse,
  3 worse).

## Speed

- A full recheck was 33 minutes one map after another, on one core of
  fifteen. Five `bsgx check` processes at once: 6.3 minutes, the same
  records. Then, from profiles, 3.5 minutes. Don't skip maps that pass:
  three regressions in one day were on passing maps.
- Memory per check is 1-5 GB (I-2088's scans: 4.9 GB), not the 2 GB one
  folio suggested; five at once peaked at 12.9 GB.
- Profile before guessing. The four slowest maps were slow for four
  different reasons: a triple Python loop fitting axes over columns of
  numbers (90% of GMS-14: a plate with tables), a page's drawings read 19
  times (M-180), crops rendered only to compute the key of an OCR reading
  already cached (a third of a large scan's time), and tiles rendered only
  to look up a vision reply.
- Caches keyed by pixels need an index keyed by place (page fingerprint,
  region, settings), or every warm run pays for the render it was meant to
  save.
- Check a rewrite for speed against the old code on real inputs, and then
  on everything: every optimization here left all 59 records identical.
- Profile the slow maps apart from the quick ones. The core set is quick
  maps by construction, and its time went to reading plates (rendering,
  text, axes, legends); the five slowest maps spent theirs looking for
  lines, each section's on every plate (`polyline_between`, the Hough
  transform, whole pages drawn again). A recorded duration is no guide to
  either: most of the 25 longest in `durations.json` were first runs
  waiting on the vision model (I-2455, 1,246 s recorded, is 164 s of work).
- cProfile under Python 3.13 charged 77% of the core set to matplotlib's
  `get_text_width_height_descent`, 440 calls: once a figure has been drawn
  everything after it is counted there as well as where it happens. Leave
  that line out and the rest add up to the clock.
- numpy over an axis three long is a slow loop. `img.mean(axis=2)`,
  `.max(axis=2)` and `.min(axis=2)` of a plate at 300 dpi were 1.4 s each
  and over half of `dark_segments`; the channels added, or compared, as
  three whole arrays give the same numbers in a tenth of the time
  (`raster.brightness`, `channel_max`, `near_grey`, `off_colour`).
- PyMuPDF's `get_text("dict")` hands back every image on the page, each
  encoded as a PNG, on every call, clip or no clip: 5 s a call on a scan
  laid down as 1,700 tiles, for text that takes 0.1 s. Asking for the text
  without the images is not the same reading (an image between two words
  ends a line), so the two are compared and the quick one used where they
  agree (`pdfgeom.text_blocks`).
- A count over every pair can often be bounded first. The axis fit counted
  the numbers on the line through every pair in a column, cubic in its
  length; an upper bound for each line from sorted intervals, and the count
  itself only where the bound beats the best so far, gives the same axes
  from all 10,222 of the core set's columns in 58 s for 261. A bound may be
  loose; it may not be low, so its tolerance is wider than the count's by
  far more than the arithmetic can err.
- Something made and thrown away is the cheapest time there is. Twelve of
  fourteen callers of `linework` and `thin_linework` dropped the stroke
  thickness, a distance transform that was 180 s of four maps' checks.
- A cache that is emptied when it is full forgets what the next call wants.
  Whole-page renders were kept seven at a time and all dropped at the
  eighth: on a map of a dozen plates, with each section's line looked for
  on every plate, every plate was drawn again for every section. Kept by
  bytes, least recently used out first, they are drawn once.
- Vectorized is not always quicker. All the dark runs of a mask found at
  once with `nonzero` were slower than the loop over its rows on real
  scans (0.64 s for 0.27): few rows have a run, and the loop's `where` on
  one row is cheap. The rewrite was measured on real plates and taken out.
- What limits how many checks run at once is memory, and a check's peak is
  a few lines: a plate's brightness as 64-bit numbers with a second copy
  for the percentile's sort (2 GB at 300 dpi), `img.astype(int)` three
  channels wide (72 bytes a pixel). The percentile of brightness read off a
  count of the 766 channel sums there can be, and the rest a channel at a
  time in 8 bits, took the median peak from 2.9 GB to 1.9 and the largest
  of the core set from 5.9 to 4.1. What is left is MuPDF's own, inside a
  render.
- Read for use, not in case. Each plate is also looked at turned a quarter
  turn either way, and each turned copy had its drawings read when it was
  made; they are wanted only once a column of numbers on the copy fits an
  axis, and on most copies none does. Read when first asked for
  (`pdfgeom.DrawingsWhenAsked`), SIM-2860's check went from 629 s to 349
  and I-2683's from 157 to 78.
- Some time cannot be had back without moving results. The Hough transform
  is a sixth of the slow maps' time, run again for each section on each
  plate, and the runs cannot share work: OpenCV's probabilistic transform
  takes a line's votes out of the accumulator only if the line is as long
  as the least length asked for, so what it finds after its first line
  depends on that length, and each section asks its own. One transform a
  plate with the segments sorted afterward would be quick and would not
  be the same segments.
- The same pixels can be had sooner only where MuPDF is doing something
  other than drawing. A clip of a scan is 0.3 s and all of it is decoding
  the scan again, which is the point (`raster.pixmap`): with the decoded
  scan kept it is nothing, and not the same pixels. Nor is a clip the same
  pixels as that part of a whole-page render (most of 126 clips differed,
  by up to 200 levels). A clip of a plate of half a million paths is 1.9 s
  and 1.6 of it is listing the paths again, and that list can be kept: 572
  renders on 56 maps, scans and turned copies among them, the same pixels
  and the same PNG bytes. It buys little (SIM-2860 349 s to 339): few
  maps are drawn in that many paths. Another renderer, or MuPDF built on
  a faster JPEG decoder, is other pixels, and every reply cached by its
  picture would be asked for again.
- A cache by what was read turns a step that cannot be made faster into
  one that is not run. The Hough transform's segments, kept on disk by a
  hash of the mask searched, its settings and OpenCV's version
  (`cache/hough/`, `labels._hough`): PP 478 591 s to 293 on its second
  check, PP 152 639 to 332, 15 MB for 56 maps.
- Score a replacement on what the ground has confirmed before building it.
  OpenCV's line segment detector runs once a plate where the Hough search
  runs for every section, and looked like the way to cut that. On the 389
  straight section lines of passing and reviewed sections (186 maps,
  each plate loaded as a check loads it, each finder asked for lines of
  the section's length), the Hough search has the true line among its
  first twelve for 129; the detector for 61 with its scraps merged across
  the page as the Hough segments are, among 283 candidates, and for 11
  when they are joined only across gaps up to half an inch. Thin section
  lines across map detail come out of it as scraps. Not built. The same
  count says what the Hough search is worth as it is used: it has the
  line for a third of these sections and gives it to three of 1,152 (two
  reviews and a fail), since it is taken only with both letters read by
  OCR at its ends or when it is the one line of its length, and 61 times
  the one line of the length is another line.
- The probabilistic Hough transform is slow for how it goes about its
  votes, not for how many there are. The standard transform casts the same
  votes in a quarter of the time (0.11 s for 0.42 on a plate of 1.6 M dark
  pixels), an angle at a time where the other goes a point at a time
  across every angle's row, and its peaks are the same for every section.
  A finder built on it found as many of the 389 confirmed lines (130 for
  129) and not the same ones (PLAN.md, 2026-12-17). Same count, other
  results: a swap to weigh, not an optimization.
- When a search finds little, measure the ink before the search. The
  lines found by eye for sections with none were 96% on the tracer's ink
  (median) and in the search's first twelve candidates for 6 of 48: the
  loss was all in how segments are made into lines (a least length of a
  fifth of the line for each piece; angle bins a long line walks out of).
  A window of the wanted length slid along the transform's strongest
  lines, scored for being thin and for stopping at its ends, had 20 of the
  48 in its first three (PLAN.md, 2026-12-17).
- A resident-size peak is not a check's memory on macOS. Under pressure
  the system compresses pages, and compressed pages are not resident: I-589
  read 6 GB with five checks running and 10.5 GB alone, and its physical
  footprint, what macOS goes by, was 14.3 GB (`/usr/bin/time -l`, "peak
  memory footprint"). Measure footprint, alone, before saying what a map
  needs. (Before this session's speed work the same check was 24.8 GB of
  footprint and 1,426 s; after, 14.3 GB and 386 s.)
- The same library versions on another chip are not the same pixels.
  games-1 (Intel, Linux under WSL) and this Mac (Apple silicon) drew 14 of
  the core set's 96 plates differently somewhere (a pixel a level apart
  here and there: 2 of 70 pages of JPEG scans, 10 of 23 with PNG images
  and vector paths, both JPEG 2000 pages), and every reply the vision
  model and the classifier gave is cached by the bytes of what it was
  shown: 44 of the 51 core maps missed a cached reply there, and Folio
  2435's legend read 26 units here and none there. Records made on two
  kinds of machine are not comparable field by field, and a recheck that
  mixes them shows the machine, not the code (PLAN.md, 2026-12-17).
- Two machines draw alike if their arithmetic is made alike. The pixels
  games-1 drew differently (above) were MuPDF's sums rounded once on Apple
  silicon and twice on Intel: built with clang, `-mfma -ffp-contract=on` and
  OpenJPEG's SSE code off, it draws every picture of 326 plate pages as the
  Mac does (`tools/build_as_mac.sh`). OpenCV differs too, and built the same
  way (AVX2 and FMA3 as its baseline, no dispatch, IPP off) mostly stops:
  10 of 1,030 area shrinks differ, by one pixel each, against 801, and no
  straight line, distance or turned picture. Linear and cubic resizes and an
  exact halving still differ; PNG and JPEG encoding do not (PLAN.md,
  2026-12-21).
- Look a reading up by the picture before the step that differs, not after.
  Vision readings of shrunk pictures are found by what the picture was before
  (`vision._shrink`): 280 missed on games-1 became 8. What is left between the
  machines is numpy's last digit (`lstsq`, `polyfit`, `@`, `exp`, `sin`), which
  no cache hides: compare rounded figures, and keep a map to one machine.
- The same for any reply cached by its request: 3DEP's, by the points asked
  for, whose last digit differs. games-1 asked again for ground the Mac had,
  96% of 1,934 requests, and at 3DEP's 4 to 12 s a request (whatever its
  size, and with no sign of a limit on us) was idle nine tenths of twelve
  hours. A cached reply is found by its points now (`dem._known`). When a
  machine is slow, see first whether it is working or waiting.
- The service was slow because it is a service. The same elevations in USGS's files
  (Cloud Optimized GeoTIFFs, of which a line needs a few blocks) take 1 to 2 s a
  line, where it took 18 to 26 s a request on the night of 2026-12-23. On
  1,580 section lines the two differ by 2.8 ft rms at the median and 7.6 at the 90th percentile, and seven grades of
  the 1,580 move, each at its limit.
- The same Tesseract, not only the same language file. 5.3.4 and 5.5.3 with
  one `eng.traineddata` read plates' small type so differently that 2,216
  words of 3,016 were not the same word in the same place, and a cached
  reading does not say which version made it (PLAN.md, 2026-12-21).
- Cached readings brought from another machine are in with one's own at once.
  Bring them only from a machine whose tools are known to read alike.
- A line the ground accepts can still be the wrong line. On flat ground a
  straight line has the shape of every other straight line: in the window
  lines' first trial a township line in Wyoming passed as PP 495-C's G (r
  0.93 on 400 m of relief over 60 km), and a straight line from a bent
  section's first letter passed as I-2683's B. A line found by its length
  needs a word of its own: its letter read at an end.
- A trial on cached readings is not the run. With the vision model live,
  sections the window lines had gained in a cached-only trial (PP 292's D
  and E) got their lines from their letters first: questions not in the
  cache had gone unanswered, and those maps' records predate the plate
  re-read. Measure a late step with what comes before it running as it
  will.
- A line turned down at a good r was turned down for something else. Five
  true window lines fit at r 0.87 to 0.95 and were taken for near misses
  of the weak lines' r 0.9; four of them fit best 500 to 800 m along the
  line, past the 10 mm a review allows at any r, and the fifth was lost to
  the letter read. A looser r would have gained none (PLAN.md, 2026-12-17,
  night). Read why each was turned down before saying what would let it in.
- Measure an idea before building it. Eight vision questions draw their
  picture to find a reply already cached, which looked worth an index by
  place like the tiles' and the classifier's. Their pictures come to about
  30 s over 58 maps, under one part in a hundred: the legend's render is
  wanted for its boxes anyway. Not built.
- A check's peak memory moves with what else the machine is doing:
  SIM-2860 read 6.7 GB with eight other checks running and 11.5 GB with
  one. Compare peaks only between runs made the same way, and leave room
  when they decide how many checks run at once (`tools/recheck.py`, a
  third again).
- A map drawn in half a million paths is memory in PyMuPDF's own objects:
  7.5 GB for SIM-2860's four plates as `get_drawings` gives them (a Python
  object a point), then 3 GB more inside MuPDF for a render. Nothing short
  of holding the paths another way would lower it.
- **What a result goes by can be recorded as it is made, and needn't be
  declared.** Starting a recheck from saved placements needs to know which
  code placed them; a list kept by hand of "naming" modules would have been
  wrong the first day (naming finds a folio's legend by the map face,
  placing asks `lines.py` for its strokes). `sys.monitoring` names each
  function the first time it runs, at no cost after, and the syntax trees
  say which constants each names. The test of such a list is to make
  everything that is not on it fail and run again (`tools/placed_test.py`).
- **A scratch `BSGX_HOME` made by copying the database deletes the real
  records.** A check begins by deleting the files its map's `sections`
  rows name, and the rows hold whole paths. Runs in a scratch home with a
  copy of `bsgx.db` and its own `out/` removed 220 records and their plots
  from the real `out/`, map by map, as each was first checked there
  (2026-12-16). They were put back from the same code's output where it
  matched the database's rows to the last digit (56 maps), and for two maps
  last checked two days before, from the code of that day. Empty the copy's
  `sections` table first (`DELETE FROM sections`), or start from a fresh
  database and `sources/inventory.json`.
- **Memory, not processors, says how many scans to work on at once.** A
  process that divides scanned sections reaches 2 to 4.7 GB. Four trials of
  ten processes each filled the Mac's 24 GB, and the kernel restarted it
  (2026-12-21, 20:40); it had emptied `/private/tmp` when it came back, with
  a worktree whose changes were not committed. One trial at a time, five or
  six processes, largest sections first so that the last ones are quick; and
  commit work kept in a temporary folder as it is done.

## Finding sections (Death Valley)

- A section the vision model boxes is dropped where no elevation scale is
  read at its ends, and OCR's scale reader wants ticks that are multiples
  of 50 at steps of 50 or more: ticks every 20 ft, labels in kilometers or
  thousands (4 to −4), two labels and METERS, or faint print all fail it.
  Reading the scale with a vision model found 32 sections on 15 maps. Its
  unit is what it is least sure of (OF-99-533-B's thousands of feet read
  as kilometers): try the other where the heights come out misread.
- The section finder needs the page's OCR to read a section's end letters
  and three of its ticks. On plates it wasn't tuned on it mostly doesn't:
  15 of 28 sections weren't found (ticks 4 pt high on sections an inch and a
  half wide, letters in bold italic, a faint diazo print).
- A vision model shown the whole plate at 45 dpi boxes every section on it,
  with its letter, in about four calls: a section is a large thing. It can't
  read the axes, so the boxes only say where to look; the ticks are OCR'd
  again there, digits only, at 500 dpi.
- The boxes are rough (a third of an inch): search a strip 0.7 to 0.9 in
  either side of each end for tick labels, not a narrow one.
- Let what already works run first. With the located drawings read before
  the old fallbacks (second OCR, digits pass), the NCGS quads' sections were
  framed differently and one pass became a review. Add located drawings
  after, only where nothing covers them.
- Records are named by letter: two sections with one letter on a plate
  overwrite each other, silently (GMS-13 D, OF-97-04 A in trials). A located
  drawing may not take a letter the plate already has.
- A paper's second plate can hold another map with a section of the same
  letter. Search a section's own plate for its line first.
- The size of a plate's type says whether the page is shrunk: 0.54 on the
  half-size NCGS scans, 1.0 to 1.3 on full-size plates. An estimate from
  where content stops, on a plate with ordinary type, is a map of an
  irregular area, not a shrunken quad.
- Check a source's page size before freezing a held-out set: four of eleven
  "documents" on pubs.usgs.gov were scans of the map's envelope.

## Georeferencing from labels; slanted sections; stained sheets

- A map of an irregular area has no face to find, but it has latitude and
  longitude labels. Fit a similarity to all of them at once, wherever they
  are printed (`georef.graticule_fit`); don't ask for a row and a column of
  them along a neatline. Five labels fix it to 2-3 pt.
- Labels beat no face and a face of the wrong size. They don't beat a
  neatline face of the right size: label centers are 2-3 pt from their
  ticks, and a fit on five labels can be turned a third of a degree. Used
  everywhere, the fit cost Map 180 three passes and made SIM-3151 and GM
  202-NW worse.
- What a plate's coordinates say of its face, measured over 713 plates (`coords.py`,
  2026-12-22): fit the labels with the page's size, turn, stretch and skew held near what a
  sheet's are, and two to four labels are enough; let them run free, and three labels fit
  anything. Fit them on a local conic: parallels sag (6 mm between the corners of PP 495-D's
  1:250,000 map).
- **Labels can be another map's.** An index map prints its own, at its own scale, and they
  agree with each other (Bulletin 1030-I; SIM-3184). A label cut short agrees with its like: 37°52′30″ read as
  37° at both corners is a hundred kilometers off and consistent. So a label outside the
  catalog's bounds counts for less, a bare whole degree outside them least, and a fit at a scale
  nobody prints needs more of them.
- **One meridian and one parallel fix a map only if its scale is known.** Such a cross
  is trusted at the publication's scale or one the plate prints, and gives way to any
  fit that takes in two labels more.
- **Labels move a face only when they outweigh what sides with it** (1.7 times), and only when the two
  are more than 5 mm apart along a section's line. Closer than that the face, taken
  from a sharp line, is the better of the two: moving every face to its labels cost passes before (above).
- A label's place on a ruled edge can turn a whole map over: 41°15′ read as 41.0 gave a map
  whose latitudes ran down the page (OF-82-834). A fit that turns the map over is a misreading.
- Every face of a passing section is within 0.54% of the size its corners
  give; every map with all sections failing was 0.8% out or more. Measure
  the face's edges against its own corners' lon/lat (after graticule labels
  have moved them), not against the bounds.
- Don't snap bounds to the quadrangle grid on the strength of the scale. A
  1:24,000 map of a mountain range ends where the range does.
- A box of latitude and longitude isn't the map's edge: don't clip a section
  line to it (PP 413's lines lost 12%).
- When two letters are the section's length apart, they are its ends. A
  fully inked line between a wrong pair of letters (a neatline) scores
  better on coverage than the real line over dense color.
- A thin black line over a saturated color is colored in a scan, and a
  thin-linework mask that drops saturated pixels loses it. The section's
  own length says how far the line runs.
- Two elevation scales on one section are two measurements. When they
  disagree at one height on the page by more than their ticks can be misread
  (0.1 in), the section is slanted on the sheet, and reading from one scale
  tilts it: "sits N ft high, more toward one end" was this on three maps
  (Bat Cave A had been put down to the trace missing the ridges).
- Paper isn't one color on a folded sheet. Darker across a fold is a shade;
  yellow along a fold is a hue. On a line drawing, ink is what is dark in
  the paper's brightest channel; a stain keeps its red.
- Line drawings come in pieces: a section can stop for a tenth of an inch at
  a fault, and its axis line can scan as a row of dashes. The widest
  connected component is not the section, and the longest unbroken run is
  not the axis.
- The follower runs 0.3 in past each end letter in case the line drifts, and
  a letter set in line with the line is ink. Cut a traced line back at its
  letters. On a 1.7 in section that was a third of its length.
- Don't require a vector fill to lie inside the section's frame. The frame
  ends under the lowest tick that was read; the drawing can go deeper, and a
  fill that does was dropped whole, with whatever part of the surface it
  carried.
- A fold crease across a section is a band of paper a shade darker, from end
  to end, with clean paper under it. It is the widest connected thing in the
  frame, so it must go before the section's component is picked.
- Sections drawn end to end put two scales back to back in the gap. "The
  scale with the most ticks read" picks the neighbor's half the time; the
  section's own is the one toward its drawing.
- A vision model's box round a section can start an inch before the
  section does. Search for its scale well inside the box as well as outside.
- A drawing can be shorter than the line printed for it. Stretched over the
  whole line, its features drift further out the further along they are,
  which looks like a bad scale and pins the offset search at its limit. Try
  it at its own length from each end of the line, and take an end only when
  it clearly beats the stretch: most short drawings (seven of nine here) are
  short because the line was found a little long, and fit best stretched.
- Choosing a placement by the ground is fair when the choices are few and
  fixed (which way round, which end). A free slide along the line would make
  the along-line offset test pass by construction.

## Folios beyond Asheville (New Jersey)

- Sea level on a folio strip is not always inside the drawing. A strip that
  reaches the coast has its lowest ground at sea level, and the "Sea level"
  rule past its end lines up with the land surface there. Search for the
  rule from just above the lowest ground, not from below it.
- "Sits N ft high everywhere, shape right" on a folio strip is a sea level
  taken at the drawing's base. Three folios, 11 strips, 500 to 1,800 ft.
- Don't judge whether a strip is a section by its height above sea level. A
  lowland section is all below it. Measure the drawing from its base.
- One misread rule shouldn't veto a sheet's consensus. Take the median of
  the rules that agree and give the odd one the sheet's depth.
- On flat ground the along-line offset is noise: RMSE barely changes over
  800 m, and its minimum lands at the end of the search. Only call a section
  misplaced when the end of the search is clearly better than in place.
- A tuned set of mountain folios (1,200 ft of relief and up) said nothing
  about lowland ones. Held-out maps of the same kind as tuned ones are still
  worth running.

## Vision calls and the usage limit

- An error message is a reply. `claude -p` returns "You've hit your 5-hour
  limit" as its result text with exit code 0. It was cached like an answer,
  parsed to nothing, and read ever after as "nothing found": 263 of the 379
  replies in the New Jersey and New York baseline. Check that a reply is an
  answer before caching it, and stop the run when it is the limit notice.
- "A rerun asks nothing new" proves no call failed only if failures aren't
  cached. It was the check used to clear that baseline, and it passed.
  Count the cached replies that parse to nothing instead; before this there
  was 1 in 2,688.
- Every `claude -p` call carried the account's MCP servers, skills and
  commands: about 100,000 tokens of context to ask one question of one
  image. `--tools Read --strict-mcp-config --disable-slash-commands` makes
  it 10,000. That, not the number of calls, spent the window.
- A baseline is one only if its questions were answered. A sign that they
  weren't: every legend on a set reading as 0 units, and a locator finding
  nothing on a sheet that is nothing but sections.
- A model that corrects itself writes its first answer, then "Wait", then
  the right one. Take the last complete JSON value in a reply, not the
  first.
- Don't edit pipeline code while `tools/recheck.py` runs. Each map's check
  imports the code when it starts, so the run mixes two versions and its
  diff can't be attributed. It cost two extra partial rechecks to separate.

## Scales that count down from sea level

- Many USGS sections label depth below sea level without a sign: 1000,
  SEA LEVEL, 1000, 2000. Read as printed the values rise down the page, so
  the axis stopped at sea level or above and the section was cut off there.
  Six maps already in the tuned and held-out sets had this and nobody had
  noticed, because the land surface fits either way: SIM-3151 (drawn to
  −3,000 m, read to 0), GM 193-NE (to −1,500 ft), PP 413, I-2201, GM 202-NE
  and GM 202-NW.
- A deeper frame takes in whatever is under the drawing. On I-2201 A the
  rocks stop at 1,700 ft and the scale runs to sea level; the blank paper
  between is now a polygon with no unit, a quarter of the section's area.
  Unit coverage fell on three sections for this reason and not because
  anything is read worse.
- Two readings of one tick label that differ (text layer and OCR, or two
  OCR passes) can both sit on the fitted line. Keep one per tick, the round
  one, or the misread throws the axis out.
- A vision model's box for a long section comes back from several tiles,
  each with its own idea of where the section ends, up to an inch and a
  half out. Their union keeps the worst. The median of the ends that a tile
  didn't cut is closer: PP 454-J C went from fail to review, r 0.75 to 0.93.
- Some sections color the rocks restored above the ground (I-2540-A). The
  top of the color isn't the land surface there; the surface is a line
  through the drawing.

## The review tool

- A decision belongs to a drawing, not a letter. Letters change between
  runs ("?" one day, "C" the next), so a decision in `reviews/` matches an
  entry by map, sheet, page and where the drawing is on the page (its frame,
  or a folio strip's ends).
- A correction and a verdict age differently. A reviewer's line or height
  is an input: `check` applies it every run, so it survives changes to the
  code that finds lines. A verdict is about what the reviewer saw: it is
  stored with the section's numbers and stops counting when the line has
  moved over a millimeter of map or the RMSE by over 15%.
- Don't fork from a process that has used pyproj. The review server started
  `bsgx check` with `subprocess.Popen`, and the child died with a segfault
  and no output: PROJ registers an at-fork handler that closes its SQLite
  handles, and it crashes in the child. It only happened after a request
  that had used PROJ, so the first test passed. `close_fds=False` lets
  Python use `posix_spawn`, which doesn't fork.
- A child's output to a file is buffered, so a child that is killed leaves
  an empty log. Set `PYTHONUNBUFFERED` and report the exit code; "-11 and
  printed nothing" pointed straight at the crash report.
- The page asks the pipeline's own functions for a recheck (`compare`,
  `verdict`), on the record's own profile. Its numbers match `check`'s to
  the foot, so what the reviewer sees is what the record will say.
- Show the reviewer the whole map, not the part round the pipeline's
  line. The crop is fine while the line is nearly right, which is when the
  reviewer needs it least. A section with no line and one whose line the
  reviewer has just drawn had no plate at all, because the georeference
  was kept with the line; a sister section's on the same map does.
- A sister's is not enough. On a map of one section, or once every
  section with a georeference has a drawn line, no record places the map
  any more (Blake's pass of 2026-12-11 lost the printed map on five maps
  that way). The review server keeps each map's georeference as it last
  saw it (`~/bsg-cross/cache/review/georef/`), and remembers before it
  starts a check. A georeference belongs to the map, not to the line.
- A keyboard has no Ꞓ. A reviewer types `pCpu` and `PPwu` for the
  legend's `pꞒpu` and `PIPwu`, and a name that matches no legend symbol has
  no unit name, age or color in the release. Match typed symbols with the
  age glyphs folded (`units.typed_symbol`), show the match before it is
  used, and let the reviewer keep what they typed.
- Don't make anyone type it at all (Blake: "I wouldn't expect others to").
  A unit's identity is its keyboard form, the release's ASCII `MapUnit`;
  the glyph is how the map prints it, and the map's own legend says which
  (253 entries the pipeline read write Cambrian as a plain C, 1,088 as Ꞓ).
  The one thing a rule can't settle is P: Permian is P and Pennsylvanian
  IP, and both are typed P. Ask.
- Most of the names that matched nothing were not spellings: 43 of 51 were
  units the legend as read lacks. A legend has to be correctable in the page,
  once for the map, and a unit added there with a color does what a printed
  swatch does.
- A record's legend is the corrected one. To show a correction taken back
  before the map is checked again, each corrected entry keeps what it was
  read as (`read_as`, `read`); laying the corrections over a legend that has
  them changes nothing, so the page and `check` can apply them alike.
- Test a georeference by hand with the pipeline's own: OF-98-03's face
  corners given back as a reviewer's four points gave the same fit to the
  foot (RMSE 30.4 ft, +40 m). The bounds of a map that isn't a quadrangle
  are a box round it, not its corners: offer them as points to click only
  where they lie on the 7.5′ grid (Bulletin 908's don't).

## Sections drawn above the ground

- A section can show the rocks that have been eroded off: the fills run to
  the top of the scale and the land surface is a line through them. USGS
  SIM 3491 and SIM 3542 (2022, 2026) label it SURFACE and say the upper
  units are "projected in the air"; I-2540-A (1996) does the same in a scan.
  The top of the drawing is then thousands of feet above the ground and the
  fit is r 0.05.
- The sign on a vector plate: the top of the fills is one level line for a
  long stretch (the top of the box), and one stroke crosses the whole
  section under it. Both are needed. A flat valley floor gives the first
  and a sea-level line the second; a level stroke is never the surface.
- Sections drawn from a DEM fit it: r 1.000, RMSE 7 ft. A born-digital
  section that doesn't pass is being read wrong.
- A prime can be a word of its own. SIM 3491 sets A′ as "A" and "'" 0.09 in
  apart, so every letter read unprimed, no pair was a line, and the
  sections were found by their axes with their direction left to 3DEP.
- Where a text layer and OCR both read a label, they differ by a point or
  two. Preferring the other one moved a frame's top 1.8 pt, which changed
  the image a vision model is asked about, and it found 1 fault where it
  had found 6 (OF-97-04). Keep the reading that was used before unless
  there is a reason; a fault count is one sample per image.
- A section's end letters are a pair of the right letter exactly the
  section's length apart, which is what a line on a map looks like. They
  stand over the scales, outside the frame that runs from scale to scale.
  Two sections on two sets had taken their own letters for their line
  (I-2088 D for months, I-2540-A B and C).
- A surface line through a color scan can be told from a contact by the
  color being the same on both sides of it. That finds half of one; the
  other half needs something that knows which of several level lines is
  the ground.

- **The word SURFACE says which level line is the ground** where rock is colored above it.
  Follow the thin line it is set along (`raster.lettered_line`): a contact has another
  color on each side of it, the surface the same one, so the cost of a step is ink missing
  plus color changing. On twenty such drawings with their map lines known, 15 came out at
  r 0.93 or better; most of the rest had a wrong line on the map.
  The word is also set over a contact: taken before the ground was asked, it took SIM-3491 B
  from r 1.000 to -0.361. Keep both surfaces and let the ground pick (`check._nearer_surface`).
- A scale that counts up again below sea level is read down to sea level at most, and its drawing cut
  there: GQ-1773's A lost all but its hills. Follow the color down from the land surface
  (`raster.colour_ends_below`), not from the lowest tick, which can lie in the drawing below (I-2626 A).
- **A surface that leaves the ground and comes back**, each way steeper than 0.8 and to about
  the height it left, has caught a label, a fold or a bed below. Bridge it, and keep the
  bridge only where 3DEP is nearer for it: canyon walls do the same.

## Bounds that are wrong, and labels that are minutes only (Smokies)

- NGMDB's bounds can be short of the printed map. A face found by fitting
  the page's content to the size those bounds call for then "fits" well and
  is in the wrong place: its size error says how well it matches the
  bounds, not whether the bounds are right. Only the plate's own labels
  can say.
- Most graticule labels are minutes only. Between the corners a map prints
  45′, 37′30″, 30′; on PP 349-B that is nine labels of thirteen. Their
  degrees come from a corner label, and latitude or longitude from which
  reading sits on the fit.
- More labels aren't better where a few good ones fit. Minutes-only labels
  added to plates whose full labels already fitted cost four passes on two
  maps. Use them when there is no fit without them.
- Tesseract reads 37′30″ as 37′, or as two words. Two labels both read half
  a minute short agree with each other and make a fit 900 m out. Minutes
  from OCR aren't used.
- One scale, one section. Every pair of same-letter labels above an axis
  became a section on it: PP 587 got six on one scale, five called A.
- `pgrep -f pattern` in a wait loop matches every other shell still
  waiting on the same pattern. Three stale waits kept each other alive
  after the job had finished. Write the pattern as `[t]ools/recheck.py`.

## NGMDB's list, and strips read backwards

- NGMDB's MapView list can't be paged through. It is sorted by scale, and
  maps of one scale come back in a different order on every request, so
  page 2 of one request overlaps page 1 of the last and skips others. A
  listing of the country returned 29,019 rows and 19,132 different maps.
  `count` is right, so read again until that many different maps have
  turned up; for a long list, cut it by `year=` and by box until each
  answer fits a page. Moab had 120 maps, not the 114 the inventory found.
- `page_size` above 50 is ignored without a word. So are parameters the
  list doesn't know (`ordering`, `state`); `year`, `scale` and `publisher`
  filter.
- A folio strip lies along its own line, in whatever direction that runs.
  Read from the wrong end and straightened, it is a mirror image: the
  geometry is right and every label is backwards. 31 of 46 strips were
  released that way, and nobody saw it until one was picked as an example.
  Look at the released image, not only the check plot.
- The unit polygons of a strip are not the same on its mirror image: the
  same strip read the other way named 23 points more of its area, or 29
  fewer. Whatever in the segmentation depends on the direction of reading
  is worth finding.

## Polygons below the surface

- Measure it first. The scan path had no number for what it gets right
  below the surface. Sections on born-digital plates give one for free:
  render the publisher's fills as a picture, run the scan method on it,
  compare. The first run said half the true regions were found.
- Blurring to smooth patterns is what hurt most. It mixes two units'
  colors along their contact, and the mix becomes a thin region of its
  own; it removes thin beds; and it forces a loose color threshold.
  A region's mean color is steady without any blurring.
- A line is not a wall. Treating every dark line as a boundary and never
  joining across one cut each bed at every drill hole and fault. Find the
  shapes from lines, then join the ones of one color.
- scipy's `watershed_ift` and OpenCV's `watershed` price a step by the
  difference between neighboring pixels, not by the value of a cost image.
  Fed a boundary map, a basin creeps up the soft end of a stroke and runs
  its whole length. For flooding by boundary strength use scikit-image's,
  or give every boundary pixel to the nearest basin.
- A benchmark of modern plates says nothing about stipple and hatching.
  Look at real scans beside it every time.
- Line-first needs quiet paper between its lines. A folio strip is hatching
  and stipple from end to end, and came out in more pieces, not fewer. One
  method for framed sections and another for strips is the honest state.
- Named area can fall when the polygons get better: beds that were one
  region are now several, and the new ones have no label yet. Look at the
  picture before calling a drop a loss.
- Score the idea you like against the benchmark before keeping it. Two of
  three ways to recover thin units made things worse or changed nothing.
- **A name printed over a contact hides it.** Blanking the ink under words, so
  that letters don't make regions, opens every contact a name is printed on,
  and beds run together there: C-58 A's "Smoky Hollow and Tibbet Canyon
  Members" sits on the top of the Tropic Shale for two inches. Ink that runs on
  0.12 in in one direction is a line under a word too, since no letter has such
  a stroke; a dashed contact is carried across, dash to dash, where most of the
  gap is under words. And OCR reads the dashes of a contact as words ("—").
- **The unnamed sheet round a drawing is one region with the rock in it.**
  Bulletin 1147-F E's "Tertiary rocks" stand on its basement and go round the
  end of it into the blank sheet below: named whole, 65% of the section was
  Tertiary and it passed. A region with something drawn between two parts of it
  can't take one name. Nor is a name in blank sheet between drill holes a
  bed: PP 495-C L names what the holes met.
- **Show a vision model the whole printed line.** A name cut off by the
  picture's edge goes unread, rightly: PP 461 A's "Paleozoic and/or Cretaceous
  rocks" is 3 in long, and an inch and a half round "rocks" began at
  "leozoic".
- **A share also rises when what it is a share of shrinks.** Dividing C-90 B's
  uncolored beds took its named share from 0.70 to 0.87, a good part of that
  because the beds drawn there without a name had been dropped as blank sheet.
  Look at the pictures of the sections whose numbers got better, not only of
  those that got worse.

## Along-line offsets

- An offset along the line is usually the line's length, not the map's
  place. A line between two letters is longer than the drawing, and a
  drawing stretched over it fits best some way along. Lay the drawing at
  its own length and slide it (`check._part_of_line`).
- One shift per map can't be read from a map's sections. They run nearly
  parallel, across the strike, so their offsets show one part of a shift
  and say nothing of the other (`tools/line_offsets.py`).
- The best offset is found on RMSE with the height difference in it. A
  section sitting high on a slope fits better moved downhill. Before
  reading anything into an offset, look at how far it moves with the
  constant difference taken out.

- Before mending a shift, look whether the section already meets every limit
  where it lies: 72 of 120 held on shift alone did (`HELD_SECTIONS.md`,
  2026-12-25).
- Move a whole map only where its sections agree, each left out in turn.
  SIM-3528's four want the same 8 mm, which is NAD27 to NAD83; a shift that one
  section wants is as often its line's end or its drawing's cut edge.

## What a good fit does not say

- A line can be wrong and fit the ground at r 0.99. OF-83-725 F is straight
  where the printed line turns a corner, and runs over the same slopes. Of
  15 wrong lines among 390 reviews, 7 fit at 0.97 or more, and 13 were bends missed.
- A height that is off by a constant is usually in the drawing. The ticks
  were blamed first; measured on 1,261 sections they are where we read them
  (0.25 mm on 95%). Measure the thing blamed before writing its fix.

## The map against the section

- A folio strip hides the map on one side of its line only. The line is
  the strip's upper cut edge; the map runs up to it on the other side.
- The color match is on the page. It checks where the drawing lies along
  its drawn line, not where the line is on the ground: a map misplaced by
  a kilometer matches perfectly.
- A ratio of small differences looks like a signal. On a map with no
  color every difference is small and the best place is "63% better"
  than the worst. Ask how much color there is before reading a minimum.
- A mismatch is not an error. Maps show surficial deposits and water;
  sections show the bedrock under them. Some maps leave their commonest
  unit white.
- Drop the darkest third of each patch before taking its color: lines,
  lettering, contours and pattern are ink, and the tint under them is
  what the map and the section share.
- The map's color can't name a polygon. It is the polygon's own color,
  read off another part of the sheet, and reaches a name through the same
  legend. It can check a name; to give one, read the map's labels.
- Ask the map which of the section's own units is at the surface, not
  which legend unit. Sections lump formations into groups; against the
  whole legend the map "disagrees" with every lumped polygon.
- A label wins over a color it flatly contradicts (a polygon named for
  alluvium in a Silurian formation's purple). A polygon's color against
  the legend is a check on every label-given name.
- A check that fails partway leaves a map with no sections in the
  database until it is run again. `tools/recheck.py` says "gone"; rerun
  those maps.

## Sheets that don't finish

- A check that runs for an hour at full CPU is not hung. Dump the Python
  stack after a few minutes (`faulthandler.dump_traceback_later`) and
  `sample <pid>` for the library under it: SIM 3451 was in one line,
  merging `polys[:i]` inside a loop over `i`.
- Before speeding a geometry step up, copy what it writes for every record
  (counts and lengths are enough) and compare after. Statuses don't show a
  contact that moved.
- A recheck's own time limit kills the run, not the map: give one heavy
  sheet a limit of its own or it takes the whole run's report with it.
- A section that passes can hold 42,000 polygons. A pattern drawn as tiny
  filled shapes is fills to the PDF. Count polygons per section when a new
  born-digital map comes in; hundreds of fills in one color, each a few
  points across and lying on another fill, are ink.
- Tiny is not the test for a pattern mark. A land surface cuts slivers off
  real units, and dikes are small fills lying on their hosts. Marks come in
  hundreds per color; slivers lie on nothing and share a color with large
  fills.
- "Never ends" was a cubic fit on one column. Numbers within 0.08 in of
  each other's edge make a column, link by link, and a digit pass over a
  patterned mine map read 6,692 numbers that linked into one column of
  6,634 across the page (Bulletin 944-C, plate 14). The stack dump showed
  one line for twelve minutes. Count what goes into a step before timing
  it.
- A fix for a step that never ends is still a change to that step. Cutting
  long columns into strips at 1,500 numbers ended Bulletin 944-C and left
  the core set as it was, and it changed Bulletin 877, which is not in the
  core set: a column of 3,785 that took six minutes whole gives three axes,
  and in strips those three and five more. The limit went to 4,500, above
  every column that had ever been fitted. When a fix has a threshold, look
  for the maps just under what it was built for before trusting a clean
  core set.
- A check that never ends with almost no memory in use is inside one call
  to a library. SIM-2832 (Crater Lake) has been stopped at 45 minutes every
  time, its log empty: `sample <pid>` shows MuPDF's color management
  (lcms2) building tone curves, from the first whole-page render (the one
  the plate question is asked on), at 20 MB of memory. With color
  management off (`pymupdf.TOOLS.set_icc(False)`) each of its four sheets
  draws in 2 s. Off for every map is not the answer: 12 of the core set's
  51 maps then draw differently. Python's alarm does not interrupt it
  either; only the recheck's limit on the whole process does. It is off
  for that map alone, by its entry in `sources/sheets.json`
  (`"colour_management": "off"`, `sources.colour_managed`).
- A check that was stopped twice can still be a check that finishes. PP 152
  was stopped at 45 minutes on its first run and at the recheck of every
  map; alone, with its vision replies cached, it ends in 27. Time a slow
  map by itself before building anything for it.
- A plate re-laid to the paper's scale can be too big to render. An index
  map at a fifth of the scale is laid out 197 by 161 in, and a whole-page
  picture of it at 150 dpi is over the renderer's limit (PP 478). Every
  step that renders a whole plate can fail there, not one: the limit has
  an error of its own (`raster.TooLarge`) and each caller says what it
  does without the picture.
- A map says when its check has finished (`checks` in the database). A
  stopped check leaves sections that are whole in themselves and not all
  the map has; nothing told them from a finished map's until this.

## Why a section has no line (NO_LINES.md, 2026-12-22)

- **"No line found on any plate" is what the search ended with, not what
  happened.** For 131 of 213 records the right line had been found, on a plate
  that was not placed. Read `unplaced_lines` before looking for a line.
- **A drawing's width decides which lines are tried.** One read at 273 pt for 673
  loses a line whose two letters were read right. When a pair of letters is off
  by a plain factor, look at the width, the page's re-laying and the scale
  before calling the pair wrong.
- **A section takes another map's line when its own plate is not placed.** The
  letters repeat from plate to plate, and on one plate from set to set (PP 663-B's
  location map has two A to D). Low ground lets it through as a review.
- **The catalog's scale can be wrong**, once by ten (OF-2013-1267-B), and so can
  a sheet's re-laying: a sheet of sections has no graticule to check it by.
- **A drawing's letters at its ends name it, not the letter nearest it**; where a
  report numbers its sections in Roman numerals, I, V and X are not letters.
- **A sheet's sections are at one scale, and their letters say which.** Where three or more
  drawings of a sheet have their letters on the map the same share of their widths apart,
  that share is the scale, whatever the catalog has. One drawing alone says so only when
  at that share its heights come out unexaggerated.
- **Looking settles what the numbers only suggest.** Several causes written down
  from the evidence alone were wrong when their plates were looked at.

## Why a placed section fails (FAILED_SECTIONS.md, 2026-12-22)

- **A fail is nearly always ours, not the map's.** Of 648, 26 were read right and 23 are no
  sections; the rest have a map, a line, a surface, a height or a frame misread, and
  seven in ten have more than one of them.
- **The elevation data can say where a section belongs.** Try every place and direction on
  the map for a line of its length (three FFT correlations a direction, about a second a
  section). Where one place fits far better than any other it is the printed line: so on 44
  of the 47 passing sections that have such a place. r alone does not do: with every place
  tried, r 0.95 turns up by chance on a smooth profile. What tells is the gap to the
  second best.
- **3DEP's `exportImage` widens the box asked for** until its pixels are square in degrees,
  and does not say so in the picture. Asked for a grid square in meters, it gives one
  stretched north to south. Test a grid against known profiles before using it (the
  first try here had a passing section 4 km off).
- **A map face can fit its size to 0.3% and be on the wrong rectangle.** The size check
  passes the paper's edge, the legend and the drawings under the map. The coordinates printed on
  the map are the check: no label within 3 mm of its place on 40 of 48 misplaced plates, on 7
  of 92 right ones.
- **Sections of one plate that all miss by the same shift** mean the plate, whatever each one's
  own reasons say. "Fits best at the end of the search" on every section of a map is that.
- **Heights thousands of feet off can be right**, on the wrong ground: Bulletin 1027-F's had
  been put down to a mine datum, and its map lay on the valley floor.
- **One letter read is no line.** From it, the longest straight stroke is the map's own edge.
  Over all records, 71 of 153 lines run from one letter were wrong, and about 49 of 800 between
  two. So a line from one letter is kept only where the ground confirms it.
- **Letters the section's length apart, and a longer path between them, is another line's ink**
  about three times in ten (27 of 89 such paths with no bend marked). Ink cannot say which; the ground can, tried
  both ways.
- **Tried, and no better** (2026-12-22): setting a face's corners again on the printed neatline at
  300 dpi (121 lines, no change in the fits), and taking NAD83 for maps that don't
  state a datum (NAD27 fits better in every period up to 2010).

- **The land surface is a line someone drew, not the top of the color.** On New England's
  bedrock maps the rock is colored far above it.
- **A line along the map's own edge is the neat line** four times in five (27 of 34 failed), but not
  always: PP 594-M's A and PP 855's A and G run there and pass. Let the ground say so outright.
- **A fit at the end of the along-line search confirms nothing.** A surface that is one step gave
  r 0.92 at +800 m (WSP 1421 C).
- **A profile that is wrong in one place turns the whole section round**: 52 were laid end for
  end, nearly all because of a misread surface or a misplaced map. Mend those first.
- **A sheet with several sections on it can be placed by them** (`ground.py`, 2026-12-23). With its lines and its scale
  known, only a shift and a degree of turn are not, and every shift can be tried at once. MF-117's five sections put it
  11 km from where its labels, misread, had it, and the two coordinates it prints then lie where the ground has them.
  One section alone is weaker: on wrong ground it finds a place now and then, always where another section on the sheet disagrees.
- **Try such a finder where nothing right is to be found**, not only where it should succeed. On the ground beside the maps
  it took 5 places in 116 with the first limits, and none in 461 with those kept.
- **A map can be printed at an angle, with nothing on it to say so but an arrow** (MF-136, 45°; mine plans along their ore
  body). Every turn can be tried cheaply: the places one section's line fits are few, and the rest are laid at each. Start from
  several sections, not from the one with most relief: a misread surface has the most.
- **A mine's sections and the plan their lines are on can be at two scales** (Bulletin 1010's Argentena: 1:1,210 and 1:847). The
  drawing's own scale is the one it is true at, where that makes it as long as its line. And no section is drawn squashed: a scale
  that would have it so is not its.
- **The land surface is one of a few lines that run right across a drawing.** Found by their ink alone, seven a drawing, the
  ground can pick among them: it took one for 28 of 89 sections whose surface was misread, and for none it
  shouldn't of 122 whose line or map was wrong. Letting the ground guide the tracing would fit any line to it.
- **A tenth of an inch is not level.** Two height scales 1.5 to 7 pt apart were taken for one; sloped by that, 128 of 456
  sections come a quarter or more nearer the ground.
- **Ranking a map's straight lines by the ground doesn't find a missed line**, because the line finder hasn't got it: 3 of 23.
  Asking the ground first and then for ink near its answer does: 27 of 59. But 83 wrong lines fitted as well; the letters at the ends tell them apart.

## Finding sections on new maps (Ozarks, Leadville)

- Tick labels can be set sideways beside an upright section (PP 956).
  Turning the whole plate finds sections drawn up the page; it does not
  read a scale whose numbers alone are turned. Read the strip turned.
- The locator sees a plate at 45 dpi. A section an inch high is 45 px and
  can be passed over; one miss was the whole of a map's sections (SIM
  3073). Look again closer when a map gives nothing.
- A recheck over "maps with sections" never reruns the maps with none.
- A born-digital sheet over a raster base is classed a scan (`plate.
  profile`: images cover the page, text set as outlines). It still works,
  through pixels.
- A folio's "structure-section sheet" is not always a map with strips on
  it. Special folios (Tenmile, 1898) rule the sections on sheets of their
  own, in the map's frame, from lettered lines down to a base at a stated
  height. The rule a section hangs from is where it fits the sheet, not
  where it runs: the letters in the map's margins say that.
- A base that is not sea level needs no new code path: put sea level where
  it would be, below the drawing, and what reads strips reads on.
- Single letters in a margin are not for Tesseract (two or three of six,
  among mine names). A vision model on three pieces a side read all 24.
- Before 1927 a map's graticule is on an older datum, and can lie hundreds
  of meters off. Sections on two bearings measure it; sections on one
  cannot.

## Running a whole state (Washington)

- **Tesseract can run without end on one tile.** It spent 38 minutes on a
  tile of I-589 and held the whole batch behind it. The call has a time
  limit now, then a try at half size. Ordinary tiles take 1 to 4 seconds.
- **A check of several maps at once hides which one is stuck.** Its log is
  empty until the plates are read. `ps` for a `tesseract` with a long CPU
  time is how it was found.
- **`check` buffers its output when piped**: a timestamp put on each line
  by the shell gives every line the time the check ended.
- **zsh does not split an unquoted variable into words.** A list of ids in
  `$ids` reaches `--ids` as one argument; use `xargs`.
- **The USGS Publications Warehouse has an open API**
  (`pubs.usgs.gov/pubs-services/publication/<id>`) and its ids follow the
  series number: `gq1532`, `b1181L`, `pp413`, `ofr98123A`, `sim3451`,
  `coal97A`, `gf147`, `ar21_4`. Most records link back to NGMDB's page,
  which ties a record to a map for certain. A "Document" under 1 MB is the
  scan of the envelope; a "Plate" or "Sheet" is a plate. Maps since about
  2000 list only an index page, and the PDFs are linked from that.
- **An index page links the pamphlet and the readme beside the sheet.**
  Pages of text at most 17 in long are left out. A folio lists four
  sheets; the areal-geology and structure-section sheets are the two
  wanted.
- **A state read from a title is often wrong.** "Washington, D.C.",
  "Washington County, Maine", "the Mount Washington quadrangle" and "the
  Colorado River" are not the state.
- **A publication is not a map.** A Bulletin or Professional Paper brings
  mine plans, columnar sections and well logs, plates lettered from A
  again, and second maps of other ground under one set of NGMDB bounds.
  One hydrology report had 37 plates and cost 750 vision calls for
  nothing.
- **Newest first.** Born-digital maps passed 34 of 49 sections found at 10
  vision calls a map; publications of the 1950s to 1970s passed 9 of 83 at
  65. The worklist's order, by series, starts with the hardest.
- **A pass can be a line and a surface and nothing else.** A black-and-
  white line drawing has no colors to divide, and its body comes out as
  one polygon. The 3DEP check does not see below the surface.
- **A fix aimed at a symptom can buy nothing.** Sections crossed between
  two plates lettered alike looked like 25 records; keeping each to its own
  plate recovered none, because their lengths were misread or their plates
  were not the map the bounds describe. Look at one section's own numbers
  before counting what a fix is worth.
- **Checking every map after every change does not scale.** 160 maps took
  35 minutes. A core set that covers each way of reading a plate takes 5.
  (Every map was checked before a release until 2026-12-25; see "How much to run".)
- **Count replies, not files.** Each vision call leaves two files in the
  cache, its reply and the image it was shown, and counting files doubled
  every vision-call figure for a day. The images are 99.96% of the cache
  (10.7 GB of 9,338 calls, 1.1 MB each) and nothing reads them again.

## Geology that passes (2026-12-12)

- **A grade that counts named area can be fooled by one big region.** A
  line drawing read as one white polygon, named by the one label printed
  in it, is 100% named. The grade has to look for what a wrong name leaves
  behind: other units' labels printed inside the polygon, or one blank
  region over the whole drawing.
- **The legend is not always on the plates.** The black-and-white
  Open-File quadrangles describe their units in the pamphlet beside them,
  which the Publications Warehouse lists as the publication's document.
  Keep such a text apart from the sheets: anything among the sheets is
  searched for sections.
- **A footnote's number after a heading hides it** (2027-01-01). "DESCRIPTION OF MAP UNITS 1" was not the heading looked for, and
  Catasauqua's three sections had no name on any unit while its report describes every one. Five other maps were the same. Before
  saying that a text has no description, search it for the symbols the sections print: at the start of a line they are an entry.
- **A legend is wider than its boxes.** Many older ones have a brace on each side, the epoch's on the left of the boxes and the
  period's on the right, set on their sides. A picture cut at the boxes loses the one that says more (Blake, 2027-01-01).
- **A model told that a name is cut off says so in the name** (2027-01-01): "…ed quartz m…", "[name cut off in image]", "Hornblend…". 372
  such names had gone into the records, and 214 of them into release 0.6.3, as names. Look for the marks a model leaves ("…", "[", "cut off")
  in anything it reads. Shown the whole list, with the symbol and the scrap to find the place by, it read nearly all of them.
- **A closer answer can leave something out** (2027-01-01). "Cambrian" lies within "Cambrian and possibly also Ordovician and
  Silurian" and says less. Before one reading takes the place of another, ask that all of what was read is still in it.
- **Names are part of the questions asked about bodies.** A change to them as a legend is read asks every body of the map
  again. Put them right after the sections are read.
- **A legend can have a symbol for the map and another for the sections** (2027-01-01). USGS folios print two boxes for each unit beside the
  sections, SHEET SYMBOL and SECTION SYMBOL, and beds too thin to draw are one there: Kdlk is the Dakota, the Fuson and the Lakota. The program read
  the legend of the other sheet, which has the map's alone, and 100 sections had symbols with no name. A person looking at the one box
  beside it names it for a third of what it is. Read the legend that stands beside the sections.
- **Joining touching regions of one color is only safe where there is
  color.** On a line drawing every region is paper; the drawn contact is
  the only thing between two units.
- **Tesseract reads linework as words**, with boxes up to 2 by 0.9 in. A
  text mask built from them hides the contacts it covers.
- **A region traced by its outer boundary contains every region inside
  it.** Anything that asks "which region is this point in" (a label, a
  name) must take the smallest; "the nearest" is a tie at zero for all of
  them, and the first one wins.
- **Geology symbol fonts each have their own stand-ins for age glyphs**,
  and one of them changes from document to document. Stravetica sets the
  Cambrian Ꞓ as `|`, GeoAge sets Mz and Pz as `}` and `|`, aaaGeology the
  Triassic Ŧ as `^`; FGDCGeoAge uses control characters that each PDF's
  subset numbers anew (`\x02` is Ꞓ on SIM-3151 and Ŧ on SIM-3170). A
  symbol left with a stand-in in it fails the symbol test and its legend
  entry is dropped without a word: I-2618 lost every Cambrian unit. Read
  what a stand-in means from the ages the legend prints beside it.
- **A labeled box on the map face looks like a legend swatch.** The text
  beside it is the map's (strike and dip, other units' symbols), and a
  long string of it beat a real description for the same symbol.
- **Form lines are patterns too.** Asked whether a section was colored,
  patterned or plain, a decision model called foliation dashes patterned;
  read by texture, a unit came apart at every fold. Ask for form lines as
  an answer of their own.
- **Wrangler's login lapses during a run.** It is an OAuth token, good
  for an hour and renewed only when Wrangler runs: 38 of 189 calls were
  refused one run and every new call the next. Checks renewing it side by
  side was blamed and a lock added; the cause was the variable below. Fine
  for trying things; a pipeline wants an API token.
- **A frame found on a turned plate is in the turned page's coordinates.**
  Drawn on the plate as printed it is some other piece of the sheet: a scan
  of every section's frame read Map 181's and Map 240's sections as a
  stratigraphic column and a map face, and four passes looked like false
  frames. Draw it on `rotated_plate(pl, record["plate"]["rotation"])`.
- **A decision model's answers move with the wording of its options.**
  Asked whether frames were sections, Clef put sections with drill holes
  through them at 0.17 and 0.20 (well logs, it said) and a scale bar with a
  note at 0.78 (a section). With wells and drill holes named among what a
  section shows, logs "on their own" and a blank-paper answer of its own,
  they were 0.69, 0.75 and 0.08. Try the wording on known cases before a
  threshold is set (`tools/decisions.py`).
- **Wrangler takes CLOUDFLARE_API_TOKEN for itself.** The classifier ran
  `wrangler whoami` to renew Wrangler's login with
  CLOUDFLARE_API_TOKEN=wrangler in the environment; Wrangler took that for
  an API token and renewed nothing, and every call was refused from the
  token's expiry until a `wrangler` run from a plain shell renewed it (nine
  minutes once). Run it without the variable.
- **A recheck of maps last rechecked before other changes shows those
  changes too.** Plate sorting's recheck moved 19 sections on its aimed
  maps, a pass among them, and none was its doing. To see what one change
  does, recheck the maps with it off, then on: the second run's lines are
  its own. `tools/recheck.py` keeps each map's log under
  `cache/recheck/<time>/`.
- **Count what blocks a result before building what should unblock it.**
  A decision model that told section lines from other lines with no false
  answer on 61 gained no section: the sections with no line lacked a map
  face to place a found line by (45 of 129), or the ground rejected the
  line (43), as often as they lacked a line (41).
- **NumPy 2 has no `np.cross` of 2-D vectors**; it raises. Write the
  determinant.
- **A plate's face is found once and kept for every section on it.** A
  plate of two maps, or one whose face was looked for around one line and
  not found, then gave or denied the next section a face that was never
  tried for it. A label fit made to hold one line must be checked for the
  next.
- **A plate at another scale changes the line's length, not its look.** A
  line found at the section's page length on a plate fitted at another
  scale is the section's only if the section is drawn at that scale too;
  check it by what the section would be at that scale (its line its length,
  its exaggeration near 1), not by the length at the map's scale, which
  turns down every right one.
- **A shape that fits is not heights that fit.** The placement test let any
  section with r ≥ 0.85 be a review, so a strip read off the wrong tick
  (Folio 91 S2, 4,632 ft under 1,133 ft of relief) and a section read with
  its feet taken for meters (OF-85-216 C, 17,950 ft above) were reviews,
  and reviews go in the release. Sort each status by its worst numbers
  now and then, not only the failures.
- **A scale's yardstick must be the map's.** A label fit at another scale
  reports how near the page is to *that* scale; compared with a face's
  error at the map's scale, a fit at 1:125,000 and 0.996× beat a face 0.2%
  off at 1:62,500 (PP 594-M). Put both on the map's scale before comparing.
- **A prompt's exclusions cost what they exclude.** The letter prompt rules
  out "grid or township letters"; PP 855's plain section letters stand in
  the left margin beside "T. 22 N." and were not read, its primes on the
  right were, and seven sections had no line. The margin reader the folios
  use read them, and six pass. Count which end of a pair was read before
  asking for more of the same.
- **Not every map pairs A with A′.** Bulletins 803, 804 and 806-D and PP 145
  letter their sections A–B, C–D ("Sections along lines A-B to O-P"); the
  vision model boxed each drawing once under each letter, in part, and the
  map's line was looked for between A and an A′ that is not printed. Joined
  and paired, 804's twelve records are its eight drawings; finding their
  lines on the map is still the letters' reading.
- **A sheet can print its map turned across it** (OF-2000-376: a 30 x 60
  minute map along a 31 x 49 in sheet, the title up the side); the face
  search looked only upright. On a turned copy, the face is found by its
  strokes 0.45% off its size. But a turned plan or detail map gives a
  rectangle of dark pixels of about the right size too (2.8 to 3.9% off on
  three Bulletins), and lines on it fail: take a turned face only where it
  is as near its size as a map face is.
- **A letter read twice the same is a pair with its prime missed.** On
  the eye pass's hairlines, all ten sections whose two end letters the
  vision model read on the map came back B and B, never B and B′ (110 dpi
  tiles; a faint prime, or none printed), and an X/X′ pairing gave them no
  line. Paired by their distance alone, all nine within it are the lines
  the eye pass found. Which end is which then has to come from the ground.
- **Close up, the vision model reads the letters it missed on the plate's
  tiles.** At 110 dpi a section letter on an old scan is a dozen pixels and
  goes unread; a square an inch or three across round where a letter must
  be, at 200 dpi and asked openly what single letters stand there, read
  the right one at 12 of 14 true line ends and a wrong one at 1 of 83 other
  places. Ask where the answer must be, not everywhere.
- **A line finder made for dark lines doesn't see hairlines.** The Hough
  search for straight lines of a section's length (`straight_lines`, a
  darkness cut) held the true line for 3 of 57 hairline sections; the ink
  measure the vision tracer uses (`thin_linework`, local contrast) found
  most of them on ink. Check what a candidate generator returns against
  known lines before building on it.
- **A drawing printed under its line lines up with the line's letters.**
  PP 454-J prints each section at the map's scale right under the map, so
  the map's A and A′ stand over drawing A's two ends, 2.7 in above it. A
  guard against a drawing's own letters (`vtrace._over_a_drawing`) has to
  stop close to the drawing (1 in), or it throws such lines away.
- **On a dense old scan, ink can't single out a hairline even knowing its
  length.** Every straight stretch of the section's length scored by ink
  along it, less ink running on past its ends (the plate's thin ink turned
  through every angle): the true line was among the best 60 for 3 of 34
  sections. Contours, land lines and contacts are as straight and as long.
  The letters are what mark it.
- **Name what you want read, and say what it looks like.** The same 200
  dpi tiles read a section letter at 11 of 20 true ends with the plate's
  general prompt and 16 of 20 with one that names the letters and says they
  may be small, italic, turned or in the margin.

## The vision model draws the shapes (2026-12-25)

- **Tell it what the marks mean.** Told that wavy lines are the grain of a schist, dashes an intrusive rock, bricks a limestone, and that a contact is where
  the pattern differs on its two sides, it outlines the bodies, where our own code follows the folds of a schist (Folio 126 S2). It was not tried untold.
- **Rule the picture's own pixels.** A ruler that starts at the drawing's corner gets answers in two scales, whole tiles moved by the margin.
- **A pale tint on an old sheet is dots with the sheet between them.** Take the "ink" away to see the color and the tint goes with it: rock then
  passes for bare paper. Blur the picture instead, and ask whether anything is printed there at all.
- **Look at the largest changes a rule makes, not only at the cases it was written for.** The cut of blank sheet looked right on the sections it was
  made on and was wrong on several of its 18 largest cuts, all line drawings on dirty scans or tints hardly off the sheet's color.
- **A lost pass is not a loss until it is looked at.** Of 18, two had passed with one name over nearly the whole strip.
- **Run a big change in a copy with the caches shared.** The answers and placements are kept wherever they were asked from, so the records could be taken
  in without running anything again, and a fix found late cost half an hour, not a night.

## Following a printed line (2026-12-25)

- **Turn the strip level and enlarge it, and the model follows a hairline.** Shown the map square around both letters it said "little" of a line on a
  large sheet; shown the strip along it, level, with half of each shrunk pixel its darkest, it was sure of most, bends too. Two sizes of picture find
  different lines, so both are asked.
- **It is right about bends and wrong about ends**, by up to a third of an inch. Ends come from where the ink stops, the map's edge, the letters and the
  drawing's length together; the ground picks only among those.
- **A good fit is no proof of a line.** On level ground a straight line that is not the printed one can fit better than the one that is (Bulletin 1175 X).
  Where the model is sure and the whole line lies on ink, the ink decides.
- **Ask of every pass whether its line is on ink; the fit won't tell.** 1,137 of 1,172 passes were (1.5 minutes to measure, 2026-12-25). Of the rest one was on a zigzag of its own at r 0.98.
  Then of the passes on a line traced through dark pixels with bends, less than four fifths of it on ink, most had a detour or a wrong end, at r up to 0.997. Sections of a few miles
  change little within a few millimeters of map. `qa.line_on_ink` keeps the number now.
- **A page's size is not its map's.** A plate can be laid out larger than its file (`page_scale`), and a map's corners can lie off a plate that shows a part of it. Measure on the page
  `check` had, or be wrong about both.
- **Where ours is known to have strayed, don't ask the ground which line is right.** The model read the printed line surely and rightly, and it was turned down eleven times because the
  ground fitted a line with a detour as well or a hair better. The ground decides between far places; ink decides within a few millimeters.
- **What is put right along one line belongs to that line.** A surface cleaned of labels because the ground along a line said so stayed clean when that
  line was turned down, and cost PP 416 two passes. Keep what was read, and go back to it.
- **On a slope, height and place are one error.** A drawing pasted up 1.4 mm low fitted best 540 m along its line (Folio 225 S5), and 40 m with its
  constant off. Take the constant off before asking how far along.
- **Sections of one sheet judge their sheet.** If each, by a shift found from the others alone, is nearer the ground, the sheet is off. One section never is
  evidence of its own map.

## Folio strips that weren't there (2026-12-25)

- **What gives nothing is in no count.** Seven folio sheets full of strips had no record, so no list of failures named them. To find such things, run the finder over everything it is for and look at each zero.
- **Keep a step's input, and the step can be tried on all of them in a minute.** With each sheet's map face saved once (47 s), four changes to the strip finder were each tried on all 77 sheets; the maps were checked only at the end.
- **A width measured from end to end is the tabs' width.** Measure the middle nine tenths.
- **Match by place, not by label.** Strips are numbered in the order they are found, so one more makes every later one look changed.

## How much to run (2026-12-25)

- **Most reruns told nothing.** 106 runs and some 50 hours in four days checked each of 856 maps six times over; 43% of the checks moved no section. The
  last was to have been 382 maps for hours, of which 35 needed it.
- **Ask what the change goes by.** A rule on what is already measured can be put to the records in seconds (`tools/rejudge.py`). A step in placing: the maps
  whose kept placement ran it, or whose records show it did something (`tools/recheck.py --touched`, `--showing`). Some thirty, and ten at random.
- **A run of every map did catch faults**: three causes on 12-17 (eight sections lost), the rule for SURFACE lines on 12-24 (three). The records show that rule
  at work on 77 maps: picked by it, they would have told. A rare fault elsewhere can now get through; each section is still held to the ground by itself.
- **Look at what limits a run before making it faster.** Two maps ran at a time on 15 cores, for each was counted at its peak and a third, and is there
  for moments.
- **A profiler can be wrong for a reason already written down here.** cProfile put half of every check on a plot's text again. Sampling
  `sys._current_frames()` from a thread told the truth in a minute.

## Releases (2026-12-25)

- **Check that a release writes what was checked.** A record can keep a place twice (the line on the page, the line on the ground), and what builds a product can read the other one. Folio 48 was written up to 3.2 km from the
  line its grade is about, and no check of the release looked. Sampling the ground along the *released* line and comparing it with the record's own profile finds it in seconds.
- **A failure that reads like an answer is kept like one.** "I couldn't read the image, the file doesn't exist" parsed to nothing, and nothing was cached as "nothing found". Search a cache of replies for what a failure sounds like.
- **Two processes with one cache need more than one cache.** The key was shared rightly, the scratch file named after the key was not.
- **A dark tint printed as a halftone is dark dots.** Anything that leaves out "ink" by how dark and how narrow it is takes the tint's own dots, and a narrow bed's whole width.
- **QGIS 3 and 4 count a font's weight on different scales** (0 to 99, and 100 to 900). Name a font the machine has and its "Regular", or labels are hair-thin in one of them.
- **Look for private paths in anything a model wrote** before it is shipped: replies repeat the path they were given.

## Placing and colors (2026-12-25, night)

- **Replay the function that did the work, and see that it gives what is on record.** A rule was put in `coords.py`, and a replay there showed PP 490 mended; the check changed nothing, for `georef.graticule_fit` had placed it. The replay's own
  "same as kept" column said so: not for those sections.
- **A map that prints only townships can be placed by hand in minutes.** 33 corners from BLM's township layer fit WSP 1358's page to 0.6 mm, and two sections at r 0.80 and 0.76 went to 0.93 and 0.94. Take corners from the township south of a
  standard parallel: the ranges jump there.
- **A sheet's index map repeats its map's labels.** A meridian's label that stands an inch past the map's end is the index's.
- **A line that passes on a map in the wrong place is a wrong line.** PP 490 G and H had passed so, by windows slid to where the ground fits.
- **Many weak readings that must agree beat a few good ones.** OCR read 2 to 10 of a map's section numbers among hundreds of dips and could not say which mile the map was at; a vision model read 40 to 700, nine in ten of them right, and it was settled.
- **A grid that repeats needs something that doesn't.** Section lines fit a mile off as well as in place. What says which mile is the numbers, or where the townships' labels stand on average.
- **Test a way of placing on maps that are placed already, their own evidence struck out.** It showed three faults in an hour that no candidate map would have: names of townships in the explanation, rock samples called R 13, a grid fetched too small.

## Held sections (2026-12-26)

- **A slant has a pivot.** Heights read from the right-hand scale are right at the right end; a tilt counted from the left puts them wrong at both. It hid because each case was judged against no tilt, and simply was not taken.
- **Leaving out what is misread can flatter a fit.** What is left out can no longer be wrong. The first version of the rule for ends passed all the numbers and had cut away a real hill: look at what was cut, not only at the fit.
- **One number printed at the other end is a measurement**, if the ground's error falls by much with it and it was not chosen for that.
- **Two numbers off by the same factor are one mistake.** A drawing 4.4 times its line and 4.4 times exaggerated is a drawing at another scale. Compare what is wrong before looking for two causes.
- **`sample_ft` is not safe across threads** (rasterio): a script with a thread pool died with no message at all. Use processes.

## Old topographic maps (2026-12-26)

- **On flat ground a pass is only as good as its map's place.** A rule that lets the printed line stand as proof passed two sections 60 to 80 km from where they lie: the sheets are printed 32° aslant, and the coordinates read were those of
  the small index map in the corner. The ground could not say so. Whatever stops asking the ground has to ask something else.
- **What puts one section of a sheet right puts them all right.** The first version moved the section that asked and left its neighbor on the same sheet where it was.
- **A match says something only of what its marks surround.** Two maps of one quadrangle side by side on a sheet, the same streams on both: the match is with one of them, and the other's sections would have been moved onto it.
- **A match of letters is not a match of maps.** The credits in the margin are set in the same type on both. Ask that what agrees covers more than a strip.
- **Matching whole maps takes gigabytes.** Several at once filled Blake's Mac. Work in tiles, keep the features and not the scans, one plate to a process with a limit on it, and measure one before starting two.
- **Two files of one sheet count twice** if nothing compares them. Two scans have no words to compare: as pictures at 20 dpi the same sheet correlates at 0.96, and different sheets of a map at 0.65 or less.
- **"Can't be placed" is a claim to check like any other.** 26 sections were called too small to place from the look of their drawings and the map's scale. Nobody had looked at a line or at the sheet's scale bar; one example undid it. Look at the thing itself before it goes on a list of what is left out.

## Line ends read by eye (2026-12-26)

- **A list kept only to score with can be the best input there is.** The printed ends of 470 lines had been on file for four days, used to say how good the line finders were. Given to the check as lines, they made more passes than any finder built since.
- **A letter can have several readings, and the last one tried need not be the best.** A drawing is read again when it fails, and the failed reading was the one kept at hand. PP 152 U was r 0.67 on it and 0.99 on another. Try them all once the line is known.
- **The ground can take a straight line for a bent one.** PP 414-F C came out a review on the chord of a line that bends twice. What is known of the printed line (that it bends) has to count against a line that lacks it.
- **A smooth section can fit a wrong line.** WSP 1410 A runs down a creek's valley; the straight chord between its letters, 84 km over the plains, passed placement at r 0.92 because both slope one way. "Straight" on file was a guess about a line nobody had followed. The share of the line on ink (0.36) pointed at it, and one look at the map settled it.

## Scale bars (2026-12-26)

- **Look at the sheet before naming a cause.** WSP 1695's sections were on file as "twice the map's scale, by the scale bar". The bar says 1:12,000 under maps at 1:31,680. "Twice" came from our own search, which had used the paper's 1:62,500.
- **OCR drops the lone 0 of a scale bar** nearly always. The other numbers say where zero stands.
- **A fit that normalizes length can't see a wrong scale.** Sections placed by their printed ends were in the right place with 210 for a vertical exaggeration of 20. After a change to placing, look at `section_length_vs_trace` too: past 0.8 to 1.25 something is wrong.
- **On smooth ground a chord fits as well as the bent line.** WSP 1695 C was r 0.95 on a line hundreds of meters from the printed one.
- **Check the picture's own coordinates.** I-514-B's lines looked wrong on every sheet because the drawing tool scaled the page the wrong way.
- **An estimate from the last check's times is no limit.** 16 maps "in 15 to 20 minutes" ran 50: each retry of a section searches every plate again. Set the timeout at what was promised.

## Drawings read again (2026-12-26)

- **Causes sorted one by one can be one cause.** 175 sections were on file under some forty descriptions: base line, frame rule, label, fold, the next drawing's heights, a neighbor's letter. A person sees all of them at once by looking at the drawing, and so does the vision model when asked for just that.
- **Rulers on a picture must count the picture's own pixels.** With rulers that began at the drawing the answers were right in shape and moved by the margin, 46 px right and 24 down. `bodies.py` had said so in its first paragraph.
- **A long drawing shown in pieces is answered piece by piece.** Beside rock colored above the ground one piece followed the thin ground line and the next the top of the color. Where two pieces part company the one that reads higher is asked again, told where the line comes in.
- **A new reading must not take the old one's place in a list of readings.** Two of nearly one width had one key, and the step that knew the line then tried only the new one: three reviews fell.
- **A slant limit guards against two different scales, not against a leaning sheet.** With each scale read at its own end of one drawing 6% can be believed (OF-64-108 E, 2.7%, had failed at 2.5%).
- **`cat > file` in a script waits for input for good.** Look for it when a command that should take a minute doesn't end.

## Turned maps and bent lines (2026-12-28)

- **A bilinear fit from an upright box fails on a map printed at an angle.** OF-88-691 and PP 116 are printed at 45 degrees. Corners of a box around such a map are not its corners, and its sections came out 15 to 25% too long. Use the page's own corners, laid by the fit.
- **Labels that agree at a guessed scale prove little.** Labels of minutes alone can be of any degree; at a scale nobody printed they laid PP 116 wrong. They count only where the scale is known and one degree fits.
- **One label can decide a near tie the wrong way.** WSP 1497's map broke on a new reading of one longitude, and the minutes along its edges settled it. Try a change to the reading of labels on maps that lie right before.
- **Sort by cause, then fix by cause.** California's 187 took a day to look at; the four fixes that came out of it mended 84 sections in one more. The bends had to be read by eye: most run from well to well, with nothing in the drawing to say so.
- **A sheet's sections vote on where it lies, and a folio's sheets can vote together.** Nevada City's ten strips are on three sheets, few enough on each that one misread height spoils the vote.

## Votes, copies and strips (2026-12-29)

- **A fit that was allowed to slide has used up the evidence.** Two of Bulletin 787's sections were laid along part of their lines where they fit best, which hid that the map is 183 m off; then they voted against moving it. Count only what had no freedom.
- **Try a rule on every record before running it.** The second vote looked right on one map; worked out for 167 plates it would have moved eight more on the word of two sections.
- **A drawing in black patterns is mostly paper.** Ask where its line is, not where its ink begins.
- **Not every folio's strips are drawn true.** With the base known, heights twice the ground's all along are a doubled scale.
- **A database copied by hand still names the real files, and a check deletes what it finds there.** Use `check_in_copy.sh`, for the smallest test too.
- **zsh doesn't split `$IDS`.** Use an array, and check that the backup holds what it should before the run.

## Where a drawing ends (2026-12-30)

- **The lowest height read on a scale is not the drawing's base.** SEA LEVEL is in words, the numbers under it count up again, and the last tick has none. 634 of 2,139 sections were read only so far down, half of them less than three quarters of the way.
- **Look at the extremes, not only at a sample.** 30 finds picked at random had 2 wrong. Of the 18 deepest, 7 were: paper, or the next drawing down.
- **Paper is not one color on a sheet.** Folds, stains, a strip pasted on and the light of the scanner all shift it. A color under a drawing is rock only if it is not the paper beside it at that height either.
- **A tint is told from paper some way into its blurred edge.** Bases found by color were 3 to 5 points too low. Take the row where the color is nearer the one below than the one above.
- **To read sections again, start from where they lie.** `--saved` places a map again as soon as any code that placed it has changed. Holding the kept placement against the record instead took 35 seconds for four maps in place of four minutes, with the same records (`tools/reread_sections.py`).

## What a filter throws away (2026-12-31)

- **Look at what is dropped before asking for more.** Sections printed sideways were taken for ones the model wasn't shown right. It had boxed every one, and a line of code dropped them for being taller than wide. The kept replies of all 1,368 maps said so in two minutes and no calls.
- **A sheet's text doesn't say which way up its sections are.** The title and the legend can read one way and the section the other. Try both; heights that rise down the page are refused by themselves.
- **A gap in a scale is mostly a tick not read.** 66 of 69 scales whose lowest tick stood far off were right. What tells the others is what lies in the gap: bare paper right across, or another section's top tick at that height.
- **A plan with no coordinates in the corners can still have some.** Section corners stand inside the map as a small cross with four numbers (Bulletin 955-D), and a location map in a corner of the plate can hold the lines (PP 1753). Look at the plate at full size before saying nothing places it.
- **`ProcessPoolExecutor` with `max_tasks_per_child` can hang when it replaces its workers.** `multiprocessing.Pool(maxtasksperchild=...)` with a timeout on each result did not.
- **A cleaner question to a model is another question.** Leaving 40 stray shapes out of the picture had it name ten sections' real bodies otherwise, some of them wrong. Where kept answers are good, ask as before and clean what comes back.
- **A label can stand in a box of its neighbor's color.** One such box gave a whole map's color the wrong unit's name. Votes by color are to be taken after what is no rock is left out.
- **What is drawn over the rock is drawn alike.** Drill logs and label boxes differ from beds not by color or shape but in being all of one width on a sheet. One stack looks like faulted beds; twenty of 7.2 points don't.
- **A born-digital plate holds more than it shows** (2026-12-31). The file keeps the beds under an intrusion and the whole of a unit another is painted over, and can fill one body in dozens of pieces. Every shape in it was taken for rock, and no check saw it: the geology's grade goes by how much is named, and a hidden bed
  has a name. What found it was holding the bodies against the picture itself (`tools/printed_colors.py`). Where two shapes overlap the printed color says which one is the rock; the order of painting alone would be fooled by a tint laid over several.
- **Many bodies on a busy drawing were put down as "only finely drawn" after a look at the picture without the outlines** (107166 A, 2026-12-31). Look at the outlines on the drawing.
- **Listing some of a map's sections to read again is not the same as reading the map** (2027-01-01). The legend that goes into the tracing question grows by what the sections before it name, so a section read by itself is asked something else and misses its kept answer. The other way round too: 21 readings that missed when their maps were named had their answers when asked for by letter. `tools/reread_sections.py` looks both ways since.
- **A rereading puts every record it touches on today's code, and that undoes decisions to keep an old one.** Four of the twelve sections put back on purpose on 2026-12-30 (`OPEN_ISSUES.md`, 14) came back worse in a run about something else. Look such a list up before a run, or put them back after it.
- **Measure what you mean.** Blank sheet under a drawing counted as rock in the wrong color, and a drawing with two height scales that don't agree was compared askew: the share of misplaced rock looked half again as large as it was, before and after. Draw a few of the worst before believing the number.
- **The tallest thing near an edge is not the edge** (2027-01-01). A drawing's end was the tallest run of ink within 0.4 in of it, meant for the line ruled there. In colored rock every column is a run, so where no line was ruled it was the highest ground, and the rest of the rock was left off: some 180 sections, for a year of releases. The ground's fit didn't show it, as such a section was
  laid along a part of its line, where it fits. What showed it was the printed line being longer than the drawing. What lies past an end has to be looked at before it is thrown away (`raster._past_end`).
- **Before a rerun over many maps, decide what of it is to be kept** (2027-01-01). 160 maps were checked for 249 sections, and 650 others came back with them, read again and no better. Put back where their drawing was the same, they cost nothing; left in, they would have been 30 changed grades to explain and hundreds of sections drawn anew, whose drafts on the review page would have been lost.
- **A map's last check says how long the next one takes only if its readings are kept**: 34 maps put down for 5.5 hours took one, and 13 small ones had said three hours for what was eight by the same measure.
- **Grades don't show a line that moved** (2027-01-02). After the run over 160 maps the sections were sorted by grade and by how much drawing they had gained. Two had gone to another place on the map (93501 F at 1:1,203 in place of 1:63,360, 32196 A to a line of no letter) at the grade they had before, "review". The comparison of the built release with the one before found them. After a run, compare where each line lies and how many meters an inch of drawing is, not only the grades.
- **Hold the lines against the printed ones on file** (`sources/line_ends.json`) after a run: it is done in seconds, and it found 905 C, wrong in four releases.
