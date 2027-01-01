# Vectorizing a section below the surface

Placing a section on the ground works and is checked against 3DEP. Turning
the drawing below the land surface into unit polygons is the weak part, on
sections that pass as much as on ones that fail (Blake's review,
2026-12-08). This file is the plan for that work, the benchmark it is scored
on, and the results as they come. `PLAN.md` keeps the dated log;
`DATA_QUALITY.md` says what the released polygons are like today.

## The problem

On a born-digital plate the polygons are the publisher's own vector fills
and need no vectorizing. Everything else (scans, line drawings, plates whose
geology is an embedded image, folio strips) goes through `regions.py`:

1. blur the section body to smooth fill patterns away;
2. cluster the colors (k-means in Lab) and take connected areas of one
   color as regions;
3. give lines, text and slivers to the nearest region;
4. name each region from the legend's colors and from labels read by OCR
   or a vision model.

It is region-first: color decides the shapes, and the drawn contacts only
count as gaps between colors. What goes wrong follows from that:

- a patterned fill (stipple, hatching, crosses, bricks, foliation lines)
  breaks one unit into many regions or leaves a ragged edge;
- two units of similar color become one region;
- a thin bed is blurred into its neighbors;
- a fault or a leader line splits a unit, and a label inside it leaves a hole;
- blank paper inside the frame becomes a polygon;
- a folio section is all pattern on tinted paper.

There has been no number for any of this. The 3DEP check says nothing about
what is under the surface.

## What exists elsewhere (looked at 2026-12-08)

- **Macrostrat** (`UW-Macrostrat/macrostrat`) ingests vector GIS files.
  Nothing in the organization vectorizes a raster.
- **Mapboard topology-manager** (`Mapboard/topology-manager`, Apache-2.0, by
  Macrostrat's developers) builds a map from linework: lines are noded into
  a topology, every enclosed face is a polygon, and a face takes its unit by
  an area-weighted vote. `Mapboard-Platform` has a cross-section module on
  the same model. It needs PostGIS and is made for a person editing; the
  idea carries without it (`shapely.node`, `shapely.polygonize`).
- **CriticalMAAS map extractors** take a map and one legend swatch and
  return that unit's pixels. They were trained on map faces. LOAM (USC, MIT)
  has downloadable weights and reports a median F1 of 0.81; UIUC's (0.91)
  and DIGMAPPER's weights are not published. None reports on patterned
  fills, and none on cross sections.
- **USGS's AI4CMA training set** (doi.org/10.5066/P9FXSPT1) is CC0, 28 GB,
  map faces.
- **Line-first vectorizing of historical maps**
  (`soduco/Benchmark_historical_map_vectorization`): a learned edge filter,
  then watershed, then polygons. Shown on city atlases, not geology.
- **Vision-language models**: no published result of one tracing regions on
  a geologic drawing. They read legends and labels, which is how this
  pipeline uses them.
- Nothing open vectorizes printed cross sections. CrossSectionDigitizer
  (BSD-3) is a QGIS plugin for digitizing them by hand.

## What we have that others don't

Sections on born-digital plates, where the polygons and the linework are the
publisher's own: 25 sections on 10 maps, 1,326 polygons, in the local build.
Rendered to an image, each is a drawing whose right answer is known exactly.
That is a benchmark for the scan path today, and training data for a
contact-line model later.

## The plan

Each step is scored on the benchmark before the next begins. A step that
does not move the score is not kept.

1. **Benchmark.** Render the vector sections as images, run the scan path on
   them, and score its regions against the publisher's fills. Below.
2. **Line-first polygons.** Find the contacts, faults, land surface and frame
   as lines; close their gaps; node them; take every face as a polygon. Then
   color, pattern and labels vote on what each face is. Shapes come from the
   drawn lines, so a pattern can confuse a name but not an outline, and a
   thin bed between two drawn lines survives.
3. **Borrowed masks as votes.** Run LOAM on section crops with their legend
   swatches and let its per-unit masks vote on names and merges.
4. **A learned contact-line model**, trained on the vector plates (rendered
   with scan-like damage and overprinted patterns, the vector linework as the
   answer), if step 2 shows that finding the lines is what limits it.
   `LEARNED_MODELS.md` (2026-12-09) has what to start it from, where to
   train it and what it must beat.

Apart from these, and not about shapes: **the map checks the section.** The
map on the same plate shows which unit is at the surface at every point of
the section's line. A polygon that reaches the surface should be that unit.
That names the top polygons without reading small labels, scores the
polygons where they meet the surface, and checks the line on flat ground
where 3DEP says little. It does nothing below the surface.

Built as a measurement on 2026-12-08 (`mapmatch.py`, `map_match` in every
record; PLAN.md has the numbers). It finds where along its line a section's
top colors match the map's. It does not name polygons yet. On folio strips
it gives the first number for polygons that needs no truth: the strip as
printed matches the map in place on 28 of 41 strips, its polygons on 19.

## The benchmark

`tools/polygon_benchmark.py`. For every section the plates' own words find
on a born-digital plate, drawn with vector fills:

- **Truth.** The publisher's fills below the land surface, painted in
  drawing order onto the section's pixel grid (200 dpi, the scan path's
  own). A *unit* is a fill color. A *truth region* is a connected area of
  one unit, so it does not matter how the artwork happened to be cut into
  pieces. Pixels no fill covers (linework, blank paper) are not scored.
- **Prediction.** `regions.segment_image` on a picture of the same section,
  in three conditions:
  - `clean`: the page rendered as it is, the text layer's word boxes masked
    (the best case: a perfect scan and perfect OCR);
  - `scan`: the render blurred, tinted, given noise and JPEG compression,
    the same word boxes masked;
  - `scan, no words`: the same damage and no word boxes (OCR found nothing).
  Real scans lie between the last two.
- **Scores**, over the scored pixels:
  - *recovered*: for each truth region the best intersection-over-union with
    any predicted region, averaged by area. 1.0 is every region found
    exactly;
  - *regions found*: the share of truth regions, by count, whose best IoU is
    0.5 or more; given for all regions and for small ones (under 0.05 in² of
    paper), which is where thin beds are;
  - *unit purity*: the share of predicted area that lies in its region's main
    unit. Below 1.0 means units merged. It is also the best any naming could
    do with these shapes;
  - *pieces*: predicted regions per truth region. Above 1.0 means units
    broken up;
  - *boundary F1*: contacts within 0.02 in of paper of a true contact
    (precision), and true contacts with a predicted one that near (recall).

What it does not measure. Modern plates are flat color, so the stipple and
hatching of old scans and folios are under-tested: a method can do well here
and still fail on a 1905 folio. The damage is synthetic. Naming by the
pipeline's own legend and labels is not scored yet, only what naming could
reach (unit purity). A handful of hand-traced old sections would cover the
first gap; the review tool is where they would come from.

## Results

### Baseline: `regions.py` as it stands (2026-12-08)

26 sections on 11 maps; 920 truth regions, 247 of them small; 960 in² of
section scored. Three more sections (GMS-13 C, D and E) are left out: their
frames are rough boxes that take in a neighboring drawing, and the fills
cover under 40% of them.

|  | Recovered | Regions found % | Small found % | Unit purity % | Pieces | Contact P % | Contact R % | Contact F1 |
|---|---|---|---|---|---|---|---|---|
| regions.py, clean | 0.69 | 53 | 26 | 94 | 2.3 | 65 | 87 | 0.75 |
| regions.py, scan | 0.70 | 52 | 26 | 94 | 2.1 | 64 | 86 | 0.73 |
| regions.py, scan, no words | 0.70 | 52 | 22 | 93 | 2.1 | 62 | 87 | 0.72 |

Read it as: seven tenths of the area is in a region of about the right
shape; half the true regions are found at all, and a quarter of the small
ones; units are seldom merged (94% pure) but each true region comes out as
two pieces; and a third of the contacts drawn are not real ones.

Scan-like damage costs almost nothing, and neither does losing the word
boxes. The method's faults are its own, not the scan's, on these plates.

By section, `scan`, with the number of truth regions:

|  | Recovered | Regions found % | Small found % | Unit purity % | Pieces | Contact P % | Contact R % | Contact F1 |
|---|---|---|---|---|---|---|---|---|
| SIM SIM 3491 A (35) | 0.68 | 57 | 50 | 92 | 1.8 | 78 | 93 | 0.85 |
| SIM SIM 3491 B (41) | 0.68 | 56 | 38 | 93 | 2.3 | 79 | 90 | 0.84 |
| SIM SIM 3491 C (27) | 0.77 | 78 | 43 | 95 | 1.7 | 53 | 92 | 0.67 |
| SIM 3542 A (23) | 0.64 | 70 | 67 | 97 | 2.8 | 50 | 92 | 0.65 |
| SIM 3542 B (26) | 0.56 | 81 | 67 | 97 | 2.4 | 53 | 95 | 0.68 |
| Map 180 A (16) | 0.37 | 31 | 33 | 84 | 3.4 | 70 | 76 | 0.73 |
| Map 180 B (18) | 0.30 | 22 | 33 | 90 | 3.8 | 76 | 85 | 0.80 |
| Map 180 C (27) | 0.53 | 37 | 50 | 90 | 3.3 | 69 | 82 | 0.75 |
| Map 180 D (38) | 0.46 | 26 | 14 | 93 | 2.6 | 63 | 85 | 0.72 |
| Map 180 E (22) | 0.65 | 55 | 17 | 88 | 1.5 | 69 | 89 | 0.78 |
| Map 183 A (34) | 0.95 | 41 | 12 | 98 | 1.8 | 57 | 85 | 0.68 |
| Map 181 A (22) | 0.81 | 32 | 0 | 96 | 3.5 | 48 | 90 | 0.62 |
| Map 181 B (21) | 0.92 | 76 | 0 | 97 | 2.0 | 62 | 87 | 0.73 |
| Map 181 C (31) | 0.83 | 52 | 25 | 96 | 3.4 | 62 | 91 | 0.73 |
| Geologic Map Series GMS-13 F (77) | 0.57 | 35 | 16 | 80 | 0.6 | 39 | 47 | 0.43 |
| Geologic Map Series GMS-14 A (11) | 0.28 | 0 | 0 | 85 | 0.1 | 3 | 2 | 0.02 |
| Geologic Map Series GMS-14 B (7) | 0.33 | 14 | 0 | 72 | 0.4 | 13 | 13 | 0.13 |
| Map Series MS-35 A (33) | 0.72 | 30 | 9 | 87 | 1.6 | 76 | 76 | 0.76 |
| Map 240 A (6) | 0.55 | 83 |  | 97 | 4.7 | 85 | 98 | 0.91 |
| Map Series MS-38 A (29) | 0.52 | 34 | 20 | 86 | 2.1 | 46 | 68 | 0.55 |
| Map Series MS-38 B (41) | 0.45 | 39 | 42 | 89 | 2.1 | 43 | 77 | 0.55 |
| SIM SIM-3151 A (43) | 0.76 | 65 | 33 | 94 | 1.9 | 64 | 89 | 0.74 |
| SIM SIM-3151 B (33) | 0.69 | 61 | 71 | 95 | 2.6 | 51 | 87 | 0.64 |
| SIM SIM-3151 C (72) | 0.75 | 65 | 35 | 92 | 1.8 | 66 | 88 | 0.76 |
| SIM SIM-3151 D (75) | 0.65 | 72 | 17 | 94 | 2.3 | 68 | 90 | 0.78 |
| SIM SIM-3151 E (112) | 0.65 | 62 | 29 | 95 | 2.0 | 66 | 93 | 0.77 |

What the pictures show (`--images`; the picture, the truth and the
prediction one above the other):

- **Every line cuts a unit.** Map 180 B is flat-lying beds crossed by four
  drill holes and a graben. Each bed comes out as five pieces, cut at every
  drill hole. Lines are treated as walls, and nothing joins a unit back
  together across one. This is most of "pieces 2.1".
- **A strip along every contact.** Blurring to smooth patterns mixes two
  units' colors where they meet, and the mix is its own color: a thin
  region runs along the contact (Map 180 B, SIM 3491 A). This is much of the
  contact precision of 64%.
- **Pale units become one.** GMS-14 A is three grays and a pale green with
  clear contact lines between them, and it comes out as a single region:
  the colors are closer than the merge threshold. The lines that separate
  them are ignored.
- **Thin beds go.** A quarter of small regions are found. A bed narrower
  than the blur is not a color any more.

The first three are what line-first polygons are meant to fix; the second
is also fixable where it is.

### Step 2: line-first, first version (2026-12-08)

`line_first` in `tools/polygon_benchmark.py`; not in the pipeline yet.

1. A boundary map from the picture as it is, not blurred: thin dark strokes
   (a black top-hat of lightness) and changes of color (the Lab gradient).
2. Basins: the connected quiet areas between boundaries. Every other pixel
   goes to the nearest basin, so a line is split down its middle.
3. A basin that is thin and darker than what lies either side is a drawn
   line, and is shared out.
4. Touching basins of one color are joined, nearest colors first. A
   basin's color is the mean of its quiet pixels, which is far steadier
   than any pixel's, so the test is tight (7 Lab units, against the 12 the
   blurred pixels needed).
5. A basin under 0.006 in² joins the neighbor most like it, and what that
   brings together is joined again.

It is not a topology of noded lines yet. It is the same idea at pixel
level: the drawn lines and color edges make the shapes, and color only
decides which shapes belong together.

|  | Recovered | Regions found % | Small found % | Unit purity % | Pieces | Contact P % | Contact R % | Contact F1 |
|---|---|---|---|---|---|---|---|---|
| line-first, clean | 0.95 | 82 | 52 | 98 | 1.1 | 90 | 93 | 0.91 |
| line-first, scan | 0.93 | 76 | 42 | 98 | 1.1 | 88 | 88 | 0.88 |
| line-first, scan, no words | 0.94 | 78 | 43 | 98 | 1.1 | 89 | 90 | 0.89 |

Against the baseline, `scan`: recovered 0.70 to 0.93; regions found 52% to
76%, small ones 26% to 42%; unit purity 94% to 98%; pieces per true region
2.1 to 1.1; contact F1 0.73 to 0.88. GMS-14 A, which was one region, is
0.99 recovered. Map 180 B is 0.92, from 0.30.

The one new threshold is not delicate: at 4, 7 and 10 the recovered area is
0.94, 0.93 and 0.92; at 14 units start to merge (0.88).

Where it is worse or no better:

- Small regions on SIM 3491 A and B and Map 181 B: none found, where the
  old method found a third to a half. Thin beds a few pixels wide have no
  quiet pixels to start a basin.
- Map 240 A: four pieces per true region.
- Small regions overall are still found less than half the time.

**On real scans** (no truth; pictures in `~/bsg-cross/benchmark/real/`, the
scan, the old method and line-first one above the other):

- I-2088 D, a color scan with a cross pattern: the old method leaves a
  ragged strip down every fault and cuts the basement into six; line-first
  gives the basement as two clean units and the cover as four. It loses the
  thin dashed band and the orange sliver at the surface.
- Pisgah S3, a folio strip: about the same units as before with cleaner
  edges. Dikes drawn as dark lines are lost by both.

So the scan result agrees with the benchmark in kind, and the loss is the
same in both: thin units.

### Step 2, continued: thin units, and into the pipeline (2026-12-08)

Three ways to thin units were scored on the `scan` pictures:

| | Regions found % | Small found % |
|---|---|---|
| first version | 76 | 42 |
| a thin bed starts a basin of its own | 78 | 48 |
| plus a pass over pixels the wrong color for their basin | 73 | 43 |
| plus the old method's small regions where line-first has none | 78 | 49 |

- **Kept: thin-bed seeding.** A connected patch of quiet pixels that the
  erosion wipes out starts a basin whole, if it has 12 pixels. The least
  region kept went from 0.006 to 0.003 in².
- **Dropped: the wrong-color pass.** On noisy pictures it cut big regions
  up (recovered 0.94 to 0.86, pieces 1.4 to 2.1).
- **Dropped: combining with the old method.** It found no more regions and
  cost contact precision. The old method's blur loses the same thin beds.

Of the small regions still missed, most have almost no quiet pixels at 200
dpi: the bed is narrower than the lines either side of it. The lever left
is resolution (segmenting at 300 dpi), not tried.

Line-first is now `regions.segment_image`; the method it replaced is
`segment_image_colour`, kept as the baseline. Through the pipeline's own
function, scored on the polygons it returns:

|  | Recovered | Regions found % | Small found % | Unit purity % | Pieces | Contact P % | Contact R % | Contact F1 |
|---|---|---|---|---|---|---|---|---|
| line-first, clean | 0.95 | 83 | 55 | 98 | 1.1 | 86 | 94 | 0.90 |
| line-first, scan | 0.93 | 77 | 44 | 97 | 1.2 | 86 | 90 | 0.88 |
| line-first, scan, no words | 0.94 | 79 | 45 | 97 | 1.1 | 87 | 91 | 0.89 |
| color-first (replaced), clean | 0.69 | 53 | 26 | 94 | 2.3 | 65 | 87 | 0.75 |
| color-first (replaced), scan | 0.70 | 52 | 26 | 94 | 2.1 | 64 | 86 | 0.73 |
| color-first (replaced), scan, no words | 0.70 | 52 | 22 | 93 | 2.1 | 62 | 87 | 0.72 |

**Full recheck, every map.** No status changed (polygons don't touch the
3DEP check).

| | Sections changed | Named area, mean | Polygons |
|---|---|---|---|
| Scans and line drawings | 65 | 73.6% to 81.0% (47 up, 18 down) | 3,548 to 2,813 |
| Folio strips | 37 | 76.1% to 75.5% (17 up, 20 down) | 719 to 1,109 |

- Scans: more area named with a fifth fewer polygons. PP 454-J C went from
  22% named to 92%, OF-97-04 A from 43% to 100%.
- Named area that fell is not always worse. Bulletin 863 D fell from 100%
  to 51%: its folded beds are now separate where several used to be one,
  and the newly separate ones have no label.
- Folio strips gained nothing and came out in half as many pieces again. A
  strip is hatching and stipple from end to end, with few quiet places for
  a basin to start; Knoxville S2 became a row of dark slabs. **Folio strips
  stay on the color-first method** (`folio.strip_regions`). A second
  recheck confirmed every strip is back exactly where it was.

Next, in this order:

1. **Segmenting at 300 dpi**, for thin units, scored on the benchmark.
2. **Folio strips**: a way to take hatching and stipple as texture, not as
   lines, or leave them on the old method.
3. **Noded lines**, if contacts that stop short turn out to matter.

### Step 3: black-and-white line drawings (2026-12-12)

The black-and-white Open-File quadrangles of 1989 to 1997 came out as one
region a section (OF-92-336 B: one white region under 10 km of line, Ta,
Thd and Tdi printed in it). Step 4 of `region_labels` joins touching basins
of one color, so that a unit cut by a fault is whole again; on a line
drawing every basin is paper, so it joined the whole section across every
contact.

**A line-drawing condition in the benchmark** (`line_drawing`): each case
with paper where its fills were, the true contacts drawn as thin dark lines
(about 0.5 pt), and the drawing's own dark marks kept (strokes, letters,
pattern), clean and made to look scanned. The colored conditions are as
they were.

|  | Recovered | Regions found % | Small found % | Unit purity % | Pieces | Contact P % | Contact R % | Contact F1 |
|---|---|---|---|---|---|---|---|---|
| before, line drawing | 0.14 | 0 | 0 | 33 | 0.0 | 14 | 2 | 0.03 |
| before, line drawing, scan | 0.14 | 0 | 0 | 33 | 0.0 | 14 | 2 | 0.03 |
| line-first, clean | 0.95 | 83 | 55 | 98 | 1.1 | 86 | 94 | 0.90 |
| line-first, scan | 0.93 | 77 | 44 | 97 | 1.2 | 86 | 90 | 0.88 |
| line-first, scan, no words | 0.94 | 79 | 45 | 97 | 1.2 | 87 | 91 | 0.89 |
| line-first, line drawing | 0.74 | 54 | 28 | 93 | 1.5 | 81 | 81 | 0.81 |
| line-first, line drawing, scan | 0.71 | 49 | 22 | 94 | 1.9 | 79 | 81 | 0.80 |

What changed, each scored before it was kept:

- **On a line drawing, colorless basins are not joined across a drawn
  line** (`_join_same` with `drawn`): a pair is kept apart where half or
  more of the edge between them lies on a drawn line, or within two pixels
  of one (beds too thin for a basin of their own leave their neighbors
  meeting in the middle of the bed, on paper: without the two pixels
  recovered was 0.70 and 0.65, purity 89%). Lines are anything 20 darker
  than their surroundings (black-hat, Lab L); at 40, faint scans like
  OF-92-336 B lost their contacts (0.68 on the scanned drawings).
- **Only on a line drawing** (`_line_drawing`: 90% of the body, leaving out
  lines and letters, without color). Applied to every colorless basin,
  it cost the colored conditions 0.03 (MS-38 B 0.95 to 0.69: its gray
  basement came out a piece to each fault block). The colored sections
  are 0.74 colorless or less, the line drawings 0.94 or more.
- **On a line drawing, a region under 0.01 in² joins a neighbor** (0.003
  in² otherwise): a patterned drawing's cells are each enclosed by drawn
  lines, and OF-90-25 B, stipple, brick and bedding from end to end, came
  out in 848 pieces. Now 257, and 1.5 and 1.9 pieces a unit on the
  benchmark (1.8 and 2.8 without), for fewer small regions found (36% to
  28% clean).
- Tried and not kept: leaving `_absorb_thin` off on line drawings, for
  lenses inside one unit (one point more found and a fifth more pieces);
  keeping basins apart only along an edge 0.1 in long or more, against
  pattern cells (0.74 to 0.51, scanned 0.29: a long contact borders many
  basins, each along a short stretch of it, and they joined across it).

Units on line drawings come out in more pieces than in color (1.5 and 1.9
to 1.1 and 1.2): drill holes, section bends, faults and dashed lines cut
units the color used to join back, and each piece needs a label of its
own to be named. That is the cost of not merging units, which named them
wrongly. Patterned line drawings (OF-90-25, Bulletin 1142-F) are still a
mesh of cells: hatching and stipple as texture is step 2 of the plan.

Two things outside the benchmark, found on the scans themselves and kept:

- **Words taller than 0.2 in are not masked as text** (`segment`):
  Tesseract read OF-94-591 A's linework as "Pe", a box 2 by 0.9 in, and
  masked its contacts out; half the section was one region.
- **A label printed in a region names it before labels from outside**
  (`label_regions`): a label above the land surface names a deposit too
  thin to be a region and fell to the region below; OF-92-336 A's Ta under
  Jumbo Peak was named Qls by two of them. On the colored maps whose names
  moved with it, OF-81-581 B's body went from Qo (93%) to Pzg and I-2267
  A and B lost a Qls polygon to the unit printed in it; Bulletin 1141-K D
  (Kgd to Qg) and OF-80-983 A (TMza to TMzpg) are wrong both ways, their
  true units' labels unread.
- **A label the model placed inside a region goes to the region it is
  printed in**: every region whose outline goes round the point was at no
  distance from it, and the tie went to the first.

### Step 3, continued: tinted sheets, and dashed and dotted contacts (2026-12-21)

125 records were over 20% undivided (two or more labels of another unit
printed in one polygon), nearly all line drawings. Dashed and dotted
contacts, which were blamed for it, are one cause of four:

1. **A tinted sheet was not known for a line drawing.** Cream, tan or pink
   paper counted as color, and the section was joined across every contact
   (OF-83-725 C, 97% one region; OF-59-90, OF-64-108).
2. **Units leaked together through small basins.** Whether a drawn line
   parts two basins was judged once, on the basins as first found; a speck
   beside the contact then joined one side and after it the other
   (OF-94-591 A, all of its contacts solid).
3. **Contacts really are dashed or dotted** (OF-59-90, OF-82-778,
   OF-79-1656, OF-76-794).
4. Labels beside a lens on a leader line, counted as printed in the unit
   round it (OF-89-309, OF-93-297). That is naming, not shapes; not done.

**Three conditions in the benchmark**: the line drawing on a cream or tan
sheet, scanned; and the line drawing with each contact solid, dashed or
dotted by the pair of regions it parts, clean and scanned. What the plate
printed within 5 px of a contact is taken away first: some of the
publisher's own contacts are strokes, and showed through as unbroken lines.

|  | Recovered | Regions found % | Small found % | Unit purity % | Pieces | Contact F1 |
|---|---|---|---|---|---|---|
| before, line drawing | 0.74 | 56 | 33 | 94 | 1.5 | 0.82 |
| before, line drawing, scan | 0.71 | 51 | 26 | 94 | 1.9 | 0.81 |
| before, line drawing, tinted sheet | 0.14 | 0 | 0 | 33 | 0.0 | 0.03 |
| before, dashed | 0.42 | 25 | 22 | 60 | 0.7 | 0.58 |
| before, dashed, scan | 0.45 | 27 | 21 | 63 | 1.0 | 0.61 |
| line-first, line drawing | 0.76 | 62 | 36 | 96 | 1.6 | 0.85 |
| line-first, line drawing, scan | 0.72 | 55 | 26 | 96 | 2.0 | 0.83 |
| line-first, line drawing, tinted sheet | 0.72 | 54 | 24 | 96 | 2.0 | 0.83 |
| line-first, dashed | 0.44 | 28 | 22 | 62 | 0.8 | 0.63 |
| line-first, dashed, scan | 0.46 | 31 | 24 | 65 | 1.1 | 0.64 |
| broken lines closed, dashed | 0.66 | 45 | 25 | 84 | 1.4 | 0.80 |
| broken lines closed, dashed, scan | 0.63 | 42 | 21 | 85 | 1.8 | 0.79 |
| broken lines closed, line drawing | 0.75 | 61 | 31 | 96 | 1.7 | 0.84 |

The colored and patterned conditions are as they were (0.95 and 0.93; 0.36
and, by texture, 0.54).

- **A line drawing on a tinted sheet is known by two tests, and takes both**
  (`_line_drawing`): with the sheet's own color taken off, 90% of the body
  is without color; and 70% of what has no line on it is within 8 (CIELAB)
  of the sheet. The first alone let pale colored sections in (PP 465 J,
  Bulletin 863 C), and their ruling cut them into up to 1,543 pieces. The
  second alone let in colored sections with much blank sheet: 127 of the 741
  scans tried below, and passes with them (I-330 A and B, I-2201 A). The
  benchmark could show neither: its colored sections are strongly colored
  and have no blank sheet in them.
- **The edge between two regions is all the edges between what they have
  grown from** (`_join_drawn`), the pair with the least line between them
  joined first.
- **Dashes and dots are joined into rows** and carried on to what they stop
  at (`brokenlines.py`). Rows straight up the page (a crossing section, a
  bend, a drill hole) and rows among rows (foliation, shale) are left.
  On a drawing with solid contacts it costs a little, and on real ones it
  takes bedding ticks for contacts, so `check` closes lines **only where the
  labels show a drawing undivided** (over 10%), and keeps it only where 5%
  more of the area is named and divided by it.
- **Labels of units the legend lacks count as another unit's** on a line
  drawing (`label_regions`, `unlisted`). They name nothing. Without them the
  measure is blind where a legend was read in part, which is most of the time:
  on 201 of 335 line drawings the model reads labels the legend lacks, 3,558
  of them. OF-59-90 C, D, F and G would have passed on one region with some
  eight units in it, and OF-81-658 B and D did pass, as one region with 36
  and 39 such labels.

**On the scans themselves** (335 scanned line drawings, divided and named
again from their records and the cached readings, no check run; before is the
code of item 8):

|  | before | before, by the new measure of undivided | after |
|---|---|---|---|
| over 10% undivided | 92 | 117 | 72 |
| largest region, mean share of the section | 54% | 54% | 41% |
| geology failing, of 100 placed as a pass | 34 | 37 | 31 |
| geology passing, of the same | 39 | 34 | 38 |

OF-83-725 D goes from 1% to 94% named, OF-82-778 A from 34% to 97%, OF-79-1656
B from 26% to 94%, OF-94-591 A from 56% to 94%. The five new passes were
looked at and are right in the main (OF-94-591 A, OF-82-778 A and C, PP 152 H
and V). Six passes go: OF-81-658 B and D, OF-89-212 B and OF-89-351 A were
one unit's name over several units, their legends read in part; OF-89-309 C
is at the line (76% to 75%); **Bulletin 793 C is a loss**, its colored ruling
on cream paper cut into 200 cells.

**The other 741 scanned sections**, mostly colored, are nearly all as they
were: 16 change, 5 of them newly taken for line drawings, none with its lines
closed. Of the 290 placed as a pass, 146 pass on their geology and 55 fail,
before and after; Bulletin 1042-A trades one at the line for another: A in
(69% to 77%, some of it Qal's name on a blank gap in the section, as before),
C out (75% to 71%).

- **Tried and not kept**: counting only black ink as a line, for Bulletin
  793 (OF-83-725 and OF-80-489 lose what they gained: ink on a stained sheet
  is not black either); asking for less color in a blank region (PP 152 loses
  its divisions); a small region joining across the least line in place of
  the nearest color (nothing gained).
- **Left**: drawings that stop short of the base with their contacts open
  below (OF-59-90: everything joins under them); OF-83-725 E, still 66%
  undivided; colored ruling and halftone on a pale sheet (Bulletin 793 C;
  Bulletin 969-F H, which fails on its placement; PP 152 E, whose ruled
  colors are cut into 99 pieces when its lines are closed, 48% named); a
  label at the end of a leader; and the legends read in part, which now cost more names than
  the shapes do.

### Step 3, continued: uncolored beds named in words (2026-12-22)

Beds a section is not about are often left uncolored under it, with their
names in words, and come out as one region (Coal Investigations Maps C-58,
C-61, C-66, C-82 and C-90, five of the 45 maps with such names). `wordnames.py`
divides a region that has several names in it, which `region_labels` did for
few of them, for it has to work on any drawing. What differs, with several
names saying that there are beds to part:

- the lines are found first and the parts are what they enclose; no basin is
  joined to another by its color;
- ink under words is kept where it runs on in one direction, and dashes are
  joined end to end, across words too, and carried on to the next line;
- two parts either side of an upright line (a drill hole) whose edges on it are
  the same are one bed;
- a part with a line still running through it, or with two names, has none;
- a part without a name that has a line drawn under it is rock, and counts as
  unnamed; blank sheet below the last line is left out;
- a name given to a whole region stays on the color it is printed on
  (`_unlike`): rock in a pattern can be one region with the sheet beside it.

It is for these regions only. It needs the names, and has not been scored on
the benchmark, whose sections have none.

### Step 4: patterned drawings, a first pass (2026-12-12)

Old black-and-white sections tell their units apart by pattern: stipple,
ruling, brick for limestone, crosses for granite (Bulletin 1142-F,
OF-90-25). On a line drawing every pattern cell was a region of its own
(OF-90-25 B: 848, then 257), and where a pattern's marks don't enclose
anything (stipple, crosses) the unit was one region with whatever paper
lay next to it, the paper under a drawing that stops short of its base
among it (1142-F D: one blank region over 92%).

**A patterned condition in the benchmark** (`patterned_drawing`): each
true unit filled with one of ten patterns (blank, stipple, ruling at 45°
and 135°, staggered dashes, brick, crosses, vertical and horizontal
ruling, circles), the contacts drawn, the drawing's own marks kept; clean
and scanned.

|  | Recovered | Regions found % | Small found % | Unit purity % | Pieces | Contact P % | Contact R % | Contact F1 |
|---|---|---|---|---|---|---|---|---|
| before, patterned | 0.26 | 7 | 2 | 75 | 10.4 | 14 | 44 | 0.21 |
| before, patterned, scan | 0.15 | 1 | 1 | 47 | 4.7 | 15 | 17 | 0.16 |
| line-first, line drawing | 0.74 | 56 | 33 | 94 | 1.5 | 81 | 82 | 0.82 |
| line-first, line drawing, scan | 0.71 | 51 | 26 | 94 | 1.9 | 79 | 83 | 0.81 |
| line-first, patterned | 0.36 | 13 | 3 | 81 | 9.4 | 15 | 46 | 0.23 |
| line-first, patterned, scan | 0.30 | 11 | 2 | 82 | 10.9 | 15 | 46 | 0.23 |

The colored conditions are as they were (0.95, 0.93, 0.94).

Kept:

- **A line drawing is told by color alone** (`_line_drawing`, `_blank`):
  a scanned patterned drawing's ink blurs its body gray, so only 0.76 to
  0.94 of it was light enough and it went the color path (0.15). By
  color alone it is 1.00 colorless; the colored sections stay at 0.79
  or less.
- **Pattern cells of one texture are joined** (`_join_texture`): each
  region takes the texture class most of its pixels have (`_textures`: the
  ink in a 0.12 in window and its share in horizontal, vertical and
  diagonal strokes; `_texture_classes`: ten classes, seeded), and touching
  regions under 0.02 in² of one textured class are joined, before small
  regions are absorbed (which on paper joins them to any neighbor). A
  thin bed between contacts is larger than a cell and stays; plain line
  drawings find more small units with it (28% to 33%).
- **No name borrowed by color on a line drawing** (`label_regions`): a
  pattern's color is its ink and paper mixed, patterns come out grays
  alike, and 1142-F D's pꞒ units borrowed Klg.
- **Paper below the drawing is left out where no label is printed in it**
  (`undrawn`, applied in `check`): colorless, under 4% ink, reaching the
  section's base and touching the land surface along no more than a
  twentieth of its width.

Tried and not kept, with what each did:

- **Joining regions by their mean texture**: patterned 0.41 and 0.24, and
  plain line drawings 0.74 to 0.71 (thin blank beds carry their contacts'
  ink and looked patterned).
- **Pixel texture classes alone** (k-means over each pixel's texture,
  connected areas of a class, pieces under 0.04 in² absorbed): the best on
  patterned drawings, 0.57 and 0.62, purity 89%, 2.2 and 2.0 pieces, small
  units lost. It would ruin a plain drawing, so it needs a patterned
  drawing to be told from a plain one, and none of the signals tried does
  that on real sheets: the share of the body with ink about it (1142-F D
  0.45 and OF-90-25 0.33 to 0.37, against OF-94-591 A 0.48; undrawn paper
  dilutes the one, contacts fill the other), the share of the body in
  small enclosed cells (OF-90-25 0.11 to 0.13 against plain ones 0.02 or
  less, but 1142-F, whose stipple and crosses enclose nothing, 0.02 to
  0.05). Snapping its regions to the line-drawn ones made it worse (purity
  72% and 79%): on a patterned drawing those cross units too.
- **Dividing a region where the ink in it, away from its edges, starts or
  stops**, and dividing that by texture class: it parted 1142-F D's paper
  from its patterns and dropped the paper, but cost plain line drawings
  contact precision (81% to 70%) and pieces (1.5 to 1.8), and the names on
  the patterned sections swung with each change of it.

Patterned drawings stay weak (10 pieces a unit). The next try is the
detector: telling a patterned drawing, or a patterned part of one, from a
plain one; with it, pixel texture classes there and line-first elsewhere.
A learned segmenter (LEARNED_MODELS.md) is the other road.

### Step 4, continued: a decision model says which drawings are patterned (2026-12-12)

The pixel texture classes (0.57 and 0.62) wanted a patterned drawing told
from a plain one, and nothing in the pixels did it. Blake: ask a model.
Cloudflare's Clef models answer a fixed choice with a probability for each
option. On 24 sections of known kind (five patterned from Bulletin 1142-F
and OF-90-25, nine plain from the Washington Open-File quadrangles and
I-2719, ten colored scans and vector sections, Map 169 B colored over
white among them), each sent as up to four pieces of about a megapixel,
twice:

| Model | Right (of 48) | Repeat | True kind's probability | Wrong |
|---|---|---|---|---|
| clef-2 | 48 | identical | 0.80 to 0.99 | none |
| clef | 48 | identical | 0.71 to 0.98 | none |
| clef-flash | 46 | identical | 0.55 to 0.97 | PP 349-B E, colored, as patterned |
| clef-omni | 30 | identical | | 18 colored as patterned or plain |

With clef-2, patterned sections 0.95 to 0.97 patterned, plain ones 0.97 to
0.99 plain (0.03 patterned at most). About 1,400 input tokens a section.

**Form lines are patterns too.** In the core set's recheck with it on, clef-2
also called eight form-line drawings patterned (0.84 to 0.96): the North
Carolina 7.5′ quadrangles' foliation, and three Washington Open-File
sections whose dashes follow the folds. They are; but there the dashes show
structure, the same in every unit, and read by texture a unit came apart at
every turn of them (GM 202-NE A: 93% of it with a symbol to 10%). Asked four
ways, with "form lines" beside "patterned" (each unit a pattern of its own),
on the 24 and those eight: the unit-patterned sections 0.82 to 0.97
patterned, the form-line ones 0.13 to 0.69 but for OF-93-391 A (0.93, form
lines with a brick-patterned band), plain and colored ones 0.01 at most.
Plain and form lines are mistaken for each other (OF-94-591's sections have
dashed form lines in them), which changes nothing: only "patterned" at 0.8
or more is read by texture.

**In the pipeline** (`classify.py`, optional, off without Cloudflare
credentials): a section clef-2 calls patterned at 0.8 or more is read by
`texture_regions`, the rest as before. `texture_regions` also cuts the body
where the patterns stop: a patterned drawing is drawn where its patterns
are, and under the lowest pattern in a column is paper (OF-90-25 B had a
region of it over 42% of the section, named by a label printed in the band
above; the lowest tenth of an inch of each column is left out of the search,
as the base line was every column's lowest "pattern" on 1142-F D).

|  | Recovered | Regions found % | Small found % | Unit purity % | Pieces | Contact P % | Contact R % | Contact F1 |
|---|---|---|---|---|---|---|---|---|
| texture (patterned sections), patterned | 0.54 | 25 | 0 | 82 | 2.2 | 19 | 37 | 0.25 |
| texture (patterned sections), patterned, scan | 0.61 | 29 | 0 | 89 | 2.1 | 26 | 48 | 0.34 |

(0.58 and 0.62 without the cut: the benchmark's synthetic blank units lying
lowest in a column go with it; a real patterned drawing seldom has one.) On
any other kind of drawing it is worse than line-first (0.28 to 0.42), which
is why it waits for the model's word.

### The vision model traces the bodies (tried 2026-12-24, merged 2026-12-25)

Blake, with their own lines drawn over Folio 126 S2: "one thing i'm seeing is the struggles with patterns and artistic designs. it might be helpful to think about the images and rock type patterns more deeply." We cut
that strip into 39 pieces along the folds of a schist; they drew seven bodies.

The vision model the pipeline uses (Sonnet, high effort) was shown each drawing as printed, a ruler in the picture's own pixels along two sides, and the legend, and asked for an outline of each body of rock. The question says what
the marks are: wavy lines the grain of a schist, scattered dashes an intrusive rock, dots a sandstone, bricks a limestone or a lava; and that a contact is where the pattern or tint differs on its two sides. It never sees our regions.

**On the benchmark** (true shapes from the publishers' fills; 12 of its 29 cases at random, two left out for their frames), scan-like damage throughout, against the method the pipeline uses for each:

|  | Recovered | Regions found % | Small found % | Unit purity % | Pieces | Contact P % | Contact R % | Contact F1 |
|---|---|---|---|---|---|---|---|---|
| colored: line-first | 0.93 | 80 | 45 | 97 | 1.1 | 87 | 90 | 0.88 |
| colored: traced | 0.90 | 91 | 77 | 97 | 1.3 | 78 | 86 | 0.82 |
| line drawing: line-first | 0.69 | 61 | 24 | 95 | 1.8 | 79 | 88 | 0.83 |
| line drawing: traced | 0.90 | 92 | 78 | 98 | 1.5 | 85 | 94 | 0.89 |
| patterned: texture | 0.60 | 36 | 0 | 88 | 1.8 | 28 | 50 | 0.36 |
| patterned: traced | 0.88 | 87 | 66 | 97 | 1.5 | 80 | 86 | 0.83 |

**On 40 printed sections** (`UNIT_NAMES.md`, "Asking the model"; right names by eye), the share of the area under its own unit:

| | sections | ours now | the model names our polygons | the model traces |
|---|---:|---:|---:|---:|
| scans | 25 | 59% | 82% | 88% |
| folio strips | 6 | 51% | 90% | 92% |
| vector plates | 7 | 76% | 99% | 92% |
| mixed | 2 | 17% | 98% | 97% |
| all | 40 | 58% | 87% | 90% |

- On the strip Blake drew, its contacts are a median 1.6 pixels (0.008 in) from theirs, 7 at most.
- **Shapes from a vector plate's own fills stay**: they are exact, and there only the names are wanted.
- **The ruler must read the picture's own pixels.** With a ruler that began at the drawing's corner, some answers were in its scale and some in the picture's, and whole tiles came out moved by the margin (86% instead of 90%).
- It leaves a drawing's blank foot blank (OF-59-90 E, where one of our polygons covers 77% of the section).
- Seen wrong: a large unlettered body left out where its label is in the next picture (OF-98-03 A); edges of a tint with no line drawn along it (PP 587 D), off by up to 0.15 in.
- **Folio legends print a "section symbol"** beside many units: the pattern each is drawn with in the sections. It says what an unlettered body is (the band under the basalt of Folio 126 S2 is Ayh). The model saw it once, by hand.
- **Tried beside it**: each pixel given to the unit whose tint and pattern it has, learned from the pieces the model had named surely. As good on Folio 126 S2, and worse than naming alone on layered strips (55 to 83%), where thin beds give it no sample.
- About 3 pictures a section, 13 minutes for the forty; all 2,163 sections with a line would take about 12 hours. The question is new, so a legend or a tile that changes asks again.

Scripts and pictures: `~/bsg-cross/notes/bodies-2026-12-24/` (Blake's machine). 

**As built** (`bodies.py`, 2026-12-25): scans, mixed plates and strips are traced, vector plates' own shapes named. Three things were added to the trial's outlines:

- **Edges go to the change of tint** (`_snapped`), up to 0.2 in, where the two sides clearly differ. The same ten benchmark cases as above, traced by the built code (recovered, contact F1): colored 0.95 and 0.93, line drawing 0.92 and 0.90, patterned 0.89 and 0.83.
- **And then all the way to it, on colored scans** (`_settled`, 2026-12-31). `_snapped` asks each pixel by itself and stops partway where two tints are alike: stairs, a tenth of an inch off the contact on I-1937's greens. Now the bodies near a place compete for it by its tint told over a few pixels together, three rounds, each body's tint
  read again after each; then the stairs of the pixels are smoothed. Thin beds stay as they were, and so does a shallow strip of blank sheet under a drawing, which the palest neighbor otherwise took for a sliver along the base. A drawing whose edges come out more ragged keeps those it had: that told apart every one it harmed (a stained sheet, stippled strips). On the ten
  benchmark cases: recovered 0.92 to 0.93, small bodies found 82% to 84%, contact F1 0.93 as it was. **Tried and worse**: giving each area between drawn lines whole to the body that holds it (small bodies found 48%); undoing each patch of change that lengthens its edge (it undid real repairs); asking two tints to differ by more than each body strays from its own
  (half the gain, and the stain still spread).
- **Names**: taken where the model is sure (0.5 for a printed symbol, 0.8 for a look or a place), or where the tint bears a less sure one out; else our own label well inside the body, else none. A symbol is matched however it is written (Ꞓ, €, C; IP, ℙ, PlP; TR, Ŧ).
  Units the legend lacks are looked for in the lists the plates print.
- **Blank sheet under a drawing is left out** (`_drawn`): where nothing is printed, no tint and no pattern, from the base up to the first rock. Told by the picture blurred, not by the tint between the marks, since a pale tint on an old sheet is dots with the sheet between them. Only
  on a drawing whose bodies are mostly printed over, and only from a body that clearly is: on a dirty scan of a line drawing the sheet's own shading passes for print and the cut runs into rock (OF-89-309 A).

In the collection 1,511 records are traced and 227 vector sections named; 87% of the traced area takes its name from a printed symbol, 4% from words, 2% from its look or place, and 6% has none. The questions' wording and the pictures are part of the cache's keys: a change to either asks every section again.
Still seen wrong: a large area under a thin bed named for the unit over it (OF-81-1213 A), a mass named for the wrong one of two units with one pattern (Bulletin 723 A, held by its color), the paper under a strip where less than 0.1 in of it shows (Folio 111 S5).

### Which model and effort trace best for the money (2026-12-25)

Blake: "benchmark the tracing step with different models and thinking levels to see what is most efficient". The pipeline's own questions, 235 pictures, asked once of eight settings through `claude -p`: 100 pictures of the 33 traced sections of the naming
test, their answers then put through the real check, and 135 of the ten benchmark cases above. The current tracing (Sonnet 5.6, high) is the baseline; it was asked again too, and comes back 96% the same.

| | right unit | wrong unit | passes of 33 | recovered | contact F1 | tokens written | seconds | $ per 1,000 pictures |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| current tracing | 88.5% | 6.0% | 29 | | | | | |
| Haiku 5.5 low | 70.3% | 17.1% | 27 | 0.67 | 0.52 | 5,006 | 24 | 3 |
| Haiku 5.5 medium | 75.7% | 15.3% | 26 | 0.69 | 0.53 | 8,490 | 40 | 5 |
| Haiku 5.5 high | 75.8% | 12.3% | 25 | 0.76 | 0.60 | 19,791 | 89 | 11 |
| Sonnet 5.6 low | 88.1% | 5.9% | 27 | 0.92 | 0.89 | 2,738 | 19 | 38 |
| Sonnet 5.6 medium | 88.7% | 6.1% | 29 | 0.92 | 0.89 | 3,452 | 24 | 45 |
| Sonnet 5.6 high, again | 88.6% | 5.6% | 29 | 0.93 | 0.89 | 5,647 | 39 | 67 |
| Opus 5.6 low | 89.2% | 5.0% | 29 | 0.93 | 0.93 | 2,353 | 20 | 68 |
| Opus 5.6 medium | 89.5% | 4.3% | 28 | 0.93 | 0.93 | 2,494 | 21 | 71 |

Shape scores are the mean of the three kinds of drawing. Dollars are at the API's list prices of that day ($ a million tokens in and out: Haiku 0.10 and 0.50, Sonnet 2 and 10, Opus 4 and 20), with about 14,000 tokens of input a call, nearly all of it Claude Code's own and read from its cache.

- **Sonnet at medium does what high does for a third less**: names +0.1 points (95% interval -0.5 to +0.8), the same passes, contacts 0.01 lower at most.
- **Opus at low costs what Sonnet at high does, in half the time, and draws better contacts**: F1 +0.04 (+0.02 to +0.07), better on 9 of 10 sections. Its names are not measurably better (+0.6, -0.7 to +1.7).
- **Haiku is a tenth of the price and not usable here**: 13 to 18 points fewer right, and the grade does not catch it. 12 of the 25 sections it passes at high have a wrong name on over a tenth of their area (4 of Sonnet's 29).
- More thinking buys Haiku shapes, Sonnet little, Opus nothing that shows.

One answer a picture, on sections that lean to the difficult, with names judged by eye. Changing the effort changes the key of every kept answer, so a switch should keep the 1,511 sections already traced and ask only new ones at the new setting.

**Switched the same day**, at Blake's word: `bodies.TRACE_EFFORT` is medium. A reply kept at high is used where there is one, so no section already traced is asked again; naming a vector plate's shapes stays at high, which is all that was tried for it.
