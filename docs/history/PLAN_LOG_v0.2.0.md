# PLAN.md log, to v0.2.0

`PLAN.md`'s dated status log from 2026-12-12, the day after v0.1.0 went
public, to release v0.2.0 going public on 2026-12-13. Moved here
unchanged on 2026-12-16 to keep `PLAN.md` short; nothing was cut. Before
it: [PLAN_LOG_v0.1.0.md](PLAN_LOG_v0.1.0.md). After it:
[`PLAN.md`](../../PLAN.md).

A reference to "PLAN.md" with a date of 2026-12-12 or 2026-12-13, in
the code or the other documents, is to an entry here.

## Status log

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
