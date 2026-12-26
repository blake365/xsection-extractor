# Strike and dip: new sections from a map's own symbols

2026-12-26. An idea of Blake's, looked into that day. The reader (step 1) is built, `src/bsgx/dips.py`; nothing in the pipeline uses it yet. The scripts and what they read are in
`~/bsg-cross/notes/dips-2026-12-26/`, the pictures in `~/bsg-cross/pictures/analysis/dips-2026-12-26/`.

**The question**: can the strike and dip symbols printed on a map be read, and used to draw sections where the author drew none?

**The answer so far**: yes for layered rock, down to some hundreds of meters, on born-digital plates. The symbols read well there. A crude
projection of them already says more about the rock at depth than the map alone, and fails where faults or flat contacts decide. Scans, most of
the collection, are the hard part.

**What we have that others don't**: 1,308 sections that pass, each drawn by a geologist who knew the ground. Hide one, predict it from its map, and
score the prediction. I found no published test of that kind.

## What was tried

### Reading the symbols

On a born-digital plate a bedding symbol is two strokes: a bar, and a tick a third as long, square to it from its middle. The bar is the strike, the
tick points down dip, and the number by the tick is the dip. `sd.py` looks for just that.

- 104 plate pages: **6,849 symbols with a dip**, on 29 pages 25 or more, on 16 pages 100 or more.
- Six pages looked at by eye (`symbols_read.png`): nearly every plain bedding symbol is found, with the right direction and number. No count of misses was made.
- Missed: symbols that are a font's glyph or one filled shape (many plates with none found have them), foliation (a filled triangle), overturned, vertical and flat beds.
- **This script didn't tell bedding from joints, dikes or foliation** (the reader below does). On 119158, Proterozoic gneiss, the few Ts it found
  are not bedding, and that map's sections disagree with them.

### Do the dips agree with the printed sections?

Each dip within 1 km of a section's line was turned into the apparent dip along it, and compared with the slope of the contacts drawn below that
point (25 to 500 m down, within 250 m along the line, 30 m or more from a fault). `back.py`; passing sections only.

| | dips | maps | median difference | with the dips shuffled | if all beds were flat |
|---|---|---|---|---|---|
| within 250 m of the line | 445 | 24 | 14.0° | 33.4° | 25.1° |
| the same, where the drawn beds agree among themselves | 233 | 21 | 11.3° | 33.8° | 27.5° |
| within 1 km | 1,626 | 25 | 15.5° | 31.5° | 22.0° |

Dips 1 km off the line are nearly as good as those on it.

### Can a drawn section be predicted?

For each point below the ground, go up along the bedding (the dips within 1 km, nearer ones counting more) to the surface, and take the unit found there. No
faults, thicknesses, order of units or fitting (`blind.py`). 45 sections on 21 maps; the mean share of points given the unit the author drew:

| Depth | Dips | Unit at the surface, straight down | Dips shuffled | Dips reversed | Sections where dips beat straight down |
|---|---|---|---|---|---|
| 0 to 150 m | 0.73 | 0.77 | 0.63 | 0.57 | 15 of 44 |
| 150 to 300 m | 0.57 | 0.52 | 0.42 | 0.34 | 27 of 43 |
| 300 to 600 m | 0.48 | 0.39 | 0.32 | 0.24 | 28 of 42 |
| 600 to 1,000 m | 0.42 | 0.33 | 0.25 | 0.19 | 28 of 39 |
| 1,000 to 1,500 m | 0.33 | 0.33 | 0.21 | 0.21 | 13 of 30 |

- **Best on tilted layers**: 63730 C (Nelson, Montana) 0.76 at 300 to 600 m against 0.23 straight down; 97960 A (Funeral Mountains) 0.63 against 0.22.
- **Worst under low-angle contacts and thrusts**: 96925 C (Fish Creek Reservoir, Idaho) 0.15 against 0.60. The dips in the upper plate say nothing of the contact under it.
- A unit that doesn't reach the surface along the line can't be predicted at all this way. Several sections score nothing at depth for that reason.

What the numbers don't say:

- **It is agreement with the author, not with the rock.** The author had these same dips.
- The units at the surface were taken from the top of the drawing, not from the map. A new section must read them from the map, and will do worse.
- Only points where both ways give bedrock are scored: 75% of them near the surface, 38% at the bottom.
- The maps are the ones whose symbols the script could read. They are not a sample of all maps.

## Prior art

**Reading symbols**

- [Uncharted's CriticalMAAS code](https://github.com/DARPA-CRITICALMAAS/uncharted-ta1) (MIT) is the nearest: a YOLO detector for 16 kinds of point symbol, their
  direction by turning a template, the dip by OCR (Google's). Its weights don't seem to be public.
- [DIGMAPPER](https://arxiv.org/abs/2506.16006) (Inferlink, USC, Minnesota) gives F1 0.91 for inclined bedding, 0.41 for overturned and 0.14 to 0.69 for foliation, by a summary of its table 5: check it before
  quoting. Trained on symbols pasted at random and marks made on 100 USGS maps.
- [Saxton and others, 2024](https://www.mdpi.com/2076-3263/14/11/305): median F1 0.73 for points with many examples; finds them, reads no direction or dip.
- [The USGS and DARPA competition](https://pubs.usgs.gov/publication/70271124): median F1 0.35 for points, the worst of the three kinds. [Its training data](https://usgs.gov/data/training-and-validation-data-ai-critical-mineral-assessment-competition) is public.

**From map to model**

- [map2loop](https://gmd.copernicus.org/articles/14/5063/2021/) (MIT) takes a digital map's polygons, faults, dips and heights and prepares a 3D model for
  [LoopStructural](https://github.com/Loop3D/LoopStructural) (MIT; folds and faults) or GemPy. It starts where our work would end: it needs the map as data.
- [Huang and others, 2023](https://doi.org/10.1515/geo-2022-0479) and Ichoku and others, 1994, draw sections from digital maps automatically.
  [GEOMAPLEARN](https://gmd.copernicus.org/preprints/gmd-2024-35/gmd-2024-35.pdf) finds folds on them, and takes contacts' dips from their course over the ground.
- [GMDE](https://rickallmendinger.net/gmde) (Allmendinger) does the same by hand on a scanned map: dips by three points, contacts projected over the topography.
- On error: [Pakyuz-Charrier and others](https://se.copernicus.org/articles/9/385/2018/) vary the measurements and build many models. [Bond and others, 2007](https://rock.geosociety.org/gsatoday/archive/17/11/pdf/i1052-5173-17-11-4.pdf):
  of 412 geoscientists shown one seismic image, 21% named the right tectonic setting. The choice of model is a larger doubt than the measurements.

**Dips already digitized**: Macrostrat has an endpoint for them (`geologic_units/map/points`), but it returned none for three areas tried in Colorado, Utah and Washington.
The authors' own files are the better source: **of 103 maps here with a born-digital plate, 64 have data files on the USGS's pages, and 50 of those gave dips**, some
67,000 records (some are doubles, and many were never printed). For those maps nothing need be read from the plate, and their files hold the units, contacts and faults too.

## What the pipeline gives

| Needed | Here now |
|---|---|
| Where a symbol is on the ground | `georef.py`, `coords.py`, `landgrid.py` |
| The ground along any line | `dem.py` |
| Units along any line | in part: `mapmatch.map_sides` reads the map's color beside a line, and the legend's colors name it |
| Order and age of units | `units.py`, `ages.py`, `unitorder.py`, the legend in every record |
| Thickness | not read; it is in the map's text (`maptext.py`) and can be measured in the sections |
| Faults on the map, and their dip | not read from the map; the sections have their dips |
| Contacts on the map as lines | not read. Where they cross valleys they give dips of their own, with 3DEP |
| Something to score against | the 1,308 sections |

The printed sections are data for a model too, not only its test: they give dips, thicknesses and fault dips at depth. A section between A–A′ and B–B′ on one map is
the easiest new one to draw and the best supported.

## The reader, and its score

`dips.read` finds a bar with a tick square to it from its middle, drawn as strokes, as thin boxes or as one filled outline; gives each the nearest number on the tick's side; and says
whether the mark is a plain tick (bedding), a triangle (foliation) or a box (joints). `tools/dips.py score` holds it against the dips the authors published, 48 plates with ten or more. 31 are read:

| | |
|---|---|
| Symbols read that a published dip lies under | 7,376, 89% of those read with a number |
| Dip the same | 94.5% |
| Direction within 10° | 97.4% |
| Both | 93.3% |
| Published beds read as bedding | 5,882 of 5,896 |
| Published foliations and joints read as bedding | 39 of 1,177 |

On the 18 maps where most matched symbols are beds (5,545 symbols): dip 96.4%, direction 98.9%, both 95.7%. 72% of the beds their files hold are found; how many of the rest were printed is not known.

What to know about the score:

- **The reader was made on these same maps**, by looking at what it missed. There is no held-out set yet; the plates without published dips, looked at by eye, would be one.
- What an azimuth means isn't said by every file. One reading is taken for each map, whichever agrees best; for all the maps that read well it is the same, the right-hand rule.
- A constant shift on paper is taken out for each map. Where a station has several measurements, the symbol is held to the one with its dip.
- Reads without a published dip near them aren't all wrong: 83762's file has each symbol's place at the end of its bar, and only 44% are matched there though a look shows them read right.
- **Not read, 17 plates.** Symbols that are a font's glyph (86238). Numbers drawn as outlines, not text (30333: 431 symbols found where 426 are published, 3 with a number). Plates that are not the sheet
  the dips are on (34069, 100480, 104156). Northeastern plates of foliation alone (104493, 110059, 110835). The rest weren't looked into.

**The shifts check our placing too.** On most maps the symbols lie within 1 mm of the published places. The Washington maps 67708 and 76688 are some 95 m off because their files are on NAD27 and don't say so.
Off by more, and not explained: 71661 (Las Vegas, 263 m at 1:100,000), 76910 (Valle, 172 m), 83734 (Camas, 126 m at 1:24,000), 97960 (Funeral Mountains, 114 m).

## Step 2: hidden sections predicted from their maps alone

2026-12-26, the night. Everything the model is given comes from the map: units, faults and dips from the author's data files, heights from 3DEP, the order of the units from the legend, and their thicknesses from the
map's text (read by Claude, one call a map). The drawing is only the answer. 48 of 88 passing sections could be used (six dips or more within 1.5 km, and bedrock that agrees with the map's on half the line).
The maps were halved by a hash of their number. The model was made on one half (21 sections, 14 maps) and run once on the other (27 sections, 15 maps). Scripts and data: `~/bsg-cross/notes/hidden-sections-2026-12-26/`.

**The model**: where the median dip is 15° or less and the text gives most units a thickness, one field of layers is fitted to the surface, the dips and the thicknesses, and cut at the faults. Elsewhere the dips are projected, as in the first trial.

Share of points given the unit the author drew, on the maps held out, each map counting once:

| Depth | Straight down | **The model** | The model, all dips made flat | Dips projected, shuffled |
|---|---|---|---|---|
| 0 to 150 m | 0.70 | **0.66** | 0.69 | 0.64 |
| 150 to 300 m | 0.50 | **0.55** | 0.54 | 0.48 |
| 300 to 600 m | 0.35 | **0.47** | 0.40 | 0.39 |
| 600 to 1,000 m | 0.27 | **0.38** | 0.34 | 0.30 |
| 1,000 to 1,500 m | 0.18 | **0.21** | 0.22 | 0.18 |

The test set beforehand was to beat straight down at 300 to 600 m: **it does, by 0.12 (90% interval 0.03 to 0.22)**, better on 9 of 15 maps and worse on 4. What it is worth:

- **More than half the rock at that depth is still given the wrong unit.** That is no product.
- **On gentle ground the gain is the thicknesses', not the dips'**: 0.34 against 0.12 straight down, and 0.36 with the dips made flat (5 sections). The build half says the same: 0.46, 0.07, 0.46.
- **On steep ground the dips help a little, and not surely**: 0.50 against 0.41 held out, but 0.33 against 0.36 on the build half. Shuffled among themselves they still give 0.46: which way a whole section tilts matters, each dip hardly.
- **It can't say beforehand where it will fail.** Of the five held-out sections taken for gentle layers, two (30333 A, 62285 A) got 0.17 and 0.15.
- The layer model is bad on steep or faulted ground (0.27 there). Faults are taken as vertical, thrusts are not understood, and thicknesses are missing on 7 of 29 maps.
- Only units that the map itself shows are scored: a quarter to all of the bedrock drawn, by section.

### The same test with LoopStructural

2026-12-26. My solver above is a small one of its own; the ideas are LoopStructural's and GemPy's, none of the code is. So LoopStructural itself (1.6.27) was given what my layer model was given, and scored on the same sections.
Its faults need a displacement, which these maps' data don't give: each fault block was fitted alone, the displacement taken from the step between blocks, and the whole fitted again with real faults (the eight largest).
It was set up on the build half, where three ways with faults and two grids all came within 0.03 of each other, and run once on the maps held out. Scripts: `~/bsg-cross/notes/loop-2026-12-26/`.

| Held out, 300 to 600 m, each map once | Share right |
|---|---|
| The surface unit straight down | 0.35 |
| My layer model, on every section | 0.28 |
| LoopStructural, on every section | 0.26 (0.02 less; 90% interval 0.06 less to 0.01 more) |
| The choice of models above, with mine or with LoopStructural | 0.47 and 0.47 |

- **The tool is not what limits this; what it is given is.** The last row says little by itself: a layer model is used on only 5 of the 27 sections there. The two rows before it are the comparison.
- It was tried on made-up sections first, where it finds tilted and faulted layers to within some 10 m. Fed the contacts alone it did worse on real ones (0.20 to 0.22 on the build half): it has to be told the unit mapped between contacts too.
- **Not tried**: its real strength, a model in three dimensions from the whole map around the line (contacts off the line, faults' courses, folds). It was given only what lies on or near the line.
- 1.13.0, the newest installed, fails on any fault (`_has_uniform_lookup`); 1.6.27 is the version its documentation describes. Both say MIT in their package data or README.

**So the modeling is not ready for a repository of its own.** What would most likely move it, in order: the other printed sections of the same map, for thicknesses and fault dips (a new section between two printed ones is the case that
matters most, and was not tried); faults with their dips; contacts' own dips from their course over the ground. A legend is also read out of order on some maps (86238 has Jurassic below Permian): units are sorted by period first here.

### With the map's other printed sections: the deciding test

2026-12-26. The last idea, and by what was agreed beforehand the one that decides: hide a section, and give the model the others of its map. 38 of the 48 sections have others (19 maps, mostly 1 to 5 km off, some 30).
Set up on the build half (16 sections), run once on the maps held out (22 sections, 10 maps). Scripts: `~/bsg-cross/notes/other-sections-2026-12-26/`. "Earlier" is the model of step 2, which sees no other section.

| Held out | Straight down | **Earlier** | Nearest section copied over | What lies under the same surface unit, in the nearest other section | LoopStructural in 3D, with the others in it |
|---|---|---|---|---|---|
| 150 to 300 m | 0.46 | **0.56** | 0.36 | 0.46 | 0.36 |
| 300 to 600 m | 0.30 | **0.46** | 0.31 | 0.41 | 0.23 |
| 600 to 1,000 m | 0.21 | **0.38** | 0.32 | 0.38 | 0.17 |
| 1,000 to 1,500 m | 0.17 | 0.22 | 0.25 | **0.29** | 0.18 |

- **The other sections don't help.** The best way of using them, chosen on the build half (0.41 there against 0.34), is worse than the earlier model on the maps held out: 0.05 less at 300 to 600 m (90% interval 0.01 to 0.09 less). It was to be clearly better.
- **The measure is not at fault.** Where two printed sections of one map cross (18 places on 11 maps), they show the same unit at the same depth 78% of the time at 300 to 600 m, 88% within 200 m along the line. That is about the most a prediction could get, and the best here gets 46%.
- **Where the two ways agree they are right more often**: 65% held out, against 27 to 34% where they differ (53% against 21 to 38% on the build half). They agree on a third of the rock. The nearest thing found to knowing when a prediction holds, and not enough to publish by.
- Thicknesses measured in the drawings are near those the text prints (200, 74 and 68 m against 198, 75 and 73) but do no better.
- LoopStructural in three dimensions had no faults, and was set up in a day by someone new to it; a geologist who models with it would do better. What was tested is whether sections come out by themselves, for many maps. They don't.

**The modeling is a stretch goal from here** (Blake, 2026-12-26: "i think we can make headway here if we push at it"); it isn't dropped. Better faults in the printed sections come first, and are wanted for themselves.
What the tests say of it as it is (three tests, each on maps held out: 0.47, no gain from a better tool, no gain from other sections). What would reopen it: faults with dips and throws read off the maps, wells, or a person interpreting
section by section. The dips themselves are worth having, and the reader is good: that is what goes on.

## What is hard

1. **Scans.** Vector plates are 109 of some 760 maps with sections; nearly all the rest are scans. On six looked at, one had symbols by the line, crossed by contours.
   The vector plates are labels for a detector: drawn as damaged scans, with every symbol's place, direction and number known (as `LEARNED_MODELS.md` has it for contacts).
2. **Kind of symbol.** Bedding is told from foliation and joints by the mark on the bar (above). Overturned beds are not told from upright ones yet.
3. **Faults, unconformities and intrusions.** Dips are good inside one block of rock. The blocks' edges have to come from the map's lines.
4. **Units that never reach the surface.** They need the legend's order and thicknesses.
5. **It is interpretation.** Everything released so far is what an author drew. A drawn-by-machine section must be a product of its own, labeled as inferred, with
   how sure it is by depth, and never in the same layer as the authors'.

## Where it lives

Agreed with Blake, 2026-12-26. **What a map prints is read here; what is inferred from it is a project of its own.**

- Here: strike and dip symbols, and later units, faults and contacts from the map face. They need the sheets, the placing, the legends, the caches and the review page.
  The dips go into the release as a layer (GeMS has `OrientationPoints`); `SPEC.md` comes first.
- Its own repository: drawing sections and models no author drew. It takes a release of this one as its input, as the API does. It is made when step 2 below has shown the
  dips are worth it, not before; step 2 is a script in `tools/`.
- Only maps already here, for now: a prediction can be scored only where a section is printed.

## Steps, each deciding on the next

1. **Read the symbols on vector plates.** Built 2026-12-26: directions 97% right, dips 94.5%, the goal being 95% of each. Glyphs and outlined numbers are left. The dips are worth releasing by themselves,
   whatever comes after; `SPEC.md` first.
2. **Draw a section on any line** of a placed map. Tried 2026-12-26 from published files (above): better than nothing, not good enough. As planned: units by the map's color (or from its published files, where it has them), dips, the ground. Score again on the hidden sections. This is the honest version of the table above.
3. **Better geometry**, next if this goes on, and first of all with a map's other printed sections: faults as edges, units in order with thicknesses, dips from contacts and 3DEP. Go on if it is well ahead of straight down on layered maps, and if it can say beforehand which sections it will get wrong.
4. **One map in 3D** with LoopStructural, its sections hidden, then given.
5. **Scans**, with a detector trained on step 1's symbols. Only when 2 and 3 have shown that the dips are worth it.

The 95% is a guess, and so is the order of 4 and 5.
