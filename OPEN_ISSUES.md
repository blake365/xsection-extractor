# Open issues

What is known to be wrong or unfinished, on 2027-01-01, when 0.6.3 was built. Start here to pick work; each item says how much there is, where to
begin, and which document has the rest. The numbers were counted from the records on 2026-12-29. The older documents' counts are earlier than the last fixes, so count again
before starting. Take an item off when it is done, and say so in `PLAN.md`'s log. (The counts of 1 to 5 are from later that night; the line below and 2 from 2026-12-26.)

**Where the collection stands** (2026-12-31, with Colorado and its fixes): 4,213 sections on 1,219 maps, 2,287 pass, 1,168 in review, 362 fail, 396 with no line (2027-01-01). 49 sections on 28 maps may still be cut at the lowest tick read on their scale (item 14).
Release 0.6.3 holds 3,329 of them (2,270 pass, 1,059 review).

## Which to take first

Not agreed with Blake beyond the first line.

1. **What the states left** (Blake, 2026-12-28: the smaller ones before Colorado). Virginia, Maryland, West Virginia and DC are done (`states/VA.md`), and Tennessee, the Carolinas, Kentucky, Alabama, Georgia, Florida and Mississippi (`states/TN.md`), each with what was seen and not fixed; not in the counts and lists below. **From the southeast**: PP 311's plate of parallel sections. Texas, Arkansas, Oklahoma, Missouri, Kansas, Louisiana, New Mexico and the rest of New Jersey are done too (2026-12-29, `states/TX.md`). **From them**, after the fixes of 2026-12-29: three of PP 555's twelve sections and the four of its Copper Flat inset have no line; Folio 199's S3 and S5, 98's and 132's S2 still fail; six maps have sections missed whole, three of them printed sideways. Left: Puerto Rico and the Virgin Islands (43), Alaska and Hawaii. **Colorado is done** (2026-12-31, `states/CO.md`: 140 maps, 192 pass, 72 are reviews, 22 fail, 77 have no line), and with it every such map of the lower 48. **From it**, after the fixes of that day: PP 551's six sections, on plates that print Colorado's state-plane coordinates in feet and no others; Bulletin 955-D's 17, on two plates that print section corners as a cross with four numbers, too few for `landgrid.py` (gravel over bedrock, a low gain); PP 1753 F, its drawing read as a second E; PP 265's two sections, which have no height scale; the four folio strips thousands of feet too low (Folios 171 and 153). Its fails and sections with no line are not sorted one by one. California is done (2026-12-27, `states/CA.md`); its 70 fails and 117 with no line were sorted one by one and the four fixes proposed are built (2026-12-28): 49 and 54 are left; they and its 5 maps with missed sections are not in the counts and lists below.
2. **Most to gain**: the 191 sections in the right place that only their geology holds (3), and the 272 whose geology is right and only their placement holds (2; worked through on 2026-12-26, most need a look one by one).
3. **Most to find**: maps that can't be placed (6), and maps whose sections were never read (7).

## Waiting for a decision (Blake's)

- **A page for people to finish what the reading misses** (Blake, 2026-12-30). Being built as a web page of its own on the
  API's data, with its own database: a label each for placement, geology and faults, edits to the released shapes, no run
  of the pipeline on a save, and an approved part locked for later releases. The spec and a version for looking only are
  done, and so are all the edits, accounts, submitting and approving, on Blake's machine only. What is approved gets
  into a release since 2026-12-31 (`approved.py`). **What this repo owes it**: the printed map around each line turned level, the printed legend with
  its place on the plate, and the drawing's place on its sheet, for the API and not the release (the ground, the legends'
  units, wider pictures and printed maps are made: `tools/beside_release.py`, `tools/pictures_around.py`,
  `tools/printed_maps.py`); these three tools going by the released line where a person approved one: they go by the
  record's, and leave such a section out; a section read again inside bounds a person set.
- **Two released sections seen wrong while drawing that page**: 4668 D (Ely), its land surface read with steps the print
  doesn't have and its line 11 mm off the printed one; 9292 D (Old Mystic), passed, with a zigzag fault that isn't
  printed, a tangle of others at its east end and at least one printed fault missed there.
- **A check on names before a pass** (`UNIT_NAMES.md`, last paragraph of "What to do"). A pass says how much is named, not that the names are right: one of 16 passes picked at random after the tracing had a large area wrongly
  named. A body whose printed label says otherwise would hold its section at review. It would take passes away; how many is to be measured first.
- **The 34 sections of state surveys** (Utah, North Carolina, Colorado) are held out of every release until each survey's terms are confirmed. The project is public with examples now, which was the
  condition for asking them.
- **The 41 placed sections with no unit named** are held out too. Their lines and pictures are good; `release --include-unidentified` puts them in.
- **A DOI** (Zenodo), so that a release can be cited for good. Proposed, not decided.

## The data

1. **32 sections are known to be wrong** and are held out by `sources/known_wrong.json` (the last five, of OF-69-328, since 0.6.1: 20 below): I-2607 D, whose line is right and whose heights were read off the section beside it (115 ft too low), and ten in the wrong place, each on a wrong line: PP 479 B, PP 292 C and F, PP 162 I, OF-81-658 A, GQ-1801 H, I-514-A E, and California's WSP 1254 A, WSP 1000 B and OF-69-328 C, reviews since 2026-12-28, when the allowances for flat ground began to ask that the map show the line. Three more since 2026-12-29: PP 1339 F, PP 495-C E and OF-74-92 A, on wrong lines; five since 2026-12-30 (15); seven since 2026-12-31, found before 0.6.0: GQ-504 B, PP 1424-A A, WSP 1377 D and OF-76-703 A on wrong lines, and the folio strips 2333 S1, 2463 S4 and 2477 S2, whose heights are read 560 to 1,660 m too low; and I-2174 A since that day too, whose printed line is on file (`sources/line_ends.json`) and isn't tried, since a line read by eye is only for a section that fails or has none, and this one is a review on a wrong line. It is the one clear case of 188 reviews
   and passes with a line on file. Those that held rock of the section printed below them (OF-70-333 A, WSP 1550 D, I-2626 A, SIM-3156 A) are mended (2026-12-31).
   I-2725 A is the other way about: its four top units have no polygon, and it passes. Take each off the list as it is mended.
   PP 490 and WSP 1358, which 0.4.0 held out too, are placed right now. PP 490 G fails on its new place (one letter misread) and H, C and I have no line; WSP 1358 E fails.
   Still released, and off by less: PP 382-A B, PP 413 B, WSP 1878 C (`DATA_QUALITY.md`, 1).
2. **272 reviews on 176 maps have good geology and are held by their placement.**
   `HELD_SECTIONS.md`, "The 305 of 2026-12-26", has them by reason, the cases still misread, and what was tried.
   - **Lines shorter than their drawings** were sorted on 2026-12-26 (94 with a drawing 1.08 times their line or more). Ten were carried on to their drawing's length (`check._lengthened`). What is left:
     - *Some 30 are cut at an edge that is not the map's*: a box of the size the catalog's bounds call for, laid where no map edge is. Their letters stand the right distance apart; the map is what must be placed (6): Bulletins 969-F (21227, 14 sections), 1027-F (20579), 1010's Argentena map
       (20535), 1087-J (20767) and 982-B (21246), PP 344-D (4339) and PP 1495 (4905). On 20579, 21246, 21227 and 4381 the page was also re-laid at a wrong size to fit the box: at its printed size the sections are exaggerated exactly 1, 1, 5 and 10 times. Undoing that was tried and taken
       out: the drawings are read worse at that size, and nothing placed the maps.
     - *Some 40 have a wrong letter at one end, or lie on a map placed wrong*: no line of the drawing's length along them fits.
     - **I-1898-D B (9989) starts some 9 km short of where its printed line does**: slid 9.3 km along, its drawing fits at r 0.80 (0.44 where it lies). Its printed line bends there, so a straight one doesn't reach it.
   - **PP 495-D U fails** since its map was put right (2026-12-26): its line is read 1.3 km (5%) longer than its drawing, too far at the U′ end. At the drawing's length it fits at r 0.97.
   - Folio 143's strip S5 is read 5 mm too long by the code as it is, and its map keeps its earlier records.
   - Not done: three maps on another datum than taken (SIM-3528, I-2662, I-2608), wide sheets whose parallels bow, C-43's rounded bounds.
   - **1,334 of the 1,794 passes and reviews don't say how much of their line is on ink** (`qa.line_on_ink`): they are from before that rule, so it has not held any of them. The ink under each was measured apart
     from the records before 0.4.0, and the 21 worst maps were checked again. Five passes that do say are under half on ink: OF 67-170 A (0.36) and B (0.47), I-2552 D (0.48), WSP 1878 C (0.47) and 4987 B (0.48). Look at them on their maps.
3. **191 reviews on 125 maps are in the right place and held by their geology alone.** 65 have 75% or more of their area named, and are held for something else: a body under too
   little of the line (18), polygons with two or more labels of other units (16), colors that are another unit's (11), one blank region (7). 44 are 60 to 75% named, 39 are 36 to 60%, 43 under that. `UNIT_NAMES.md` has the causes, sorted before the vision model traced the bodies: sort these again first.
4. **Six maps' records still hold a NaN**, in the fit of a section that has none (a flat drawing; `qa.corr`, `window_lines`' `fit_r`): 4394, 5490, 8050, 24824, 26883, 85260. All are fails or have no line, and none is released, but it isn't
   valid JSON. (The legend colors that were no number are mended.)
5. **`FillRGB` of dark beds is mended in part.** Where a bed's core is all printed dots, its color is now the core's own; 27 maps and six others have been checked so, the rest get it when they are next checked. Of 336 such beds measured, 168 came
   clearly nearer their legend's color, 78 further from it. Beds with a little quiet in them gain nothing by it and are as they were.
6. **304 sections on 118 maps fail or have no line because their map isn't placed**, or is read at the wrong scale, or were counted so and fail now for another reason. By what the map prints: latitude and longitude 121, a mine's grid 55,
   townships 51, streams and roads 38, a section corner 16, nothing 13, the rest 10. `MAP_PLACING.md` is the plan. Its first two ways, the federal survey grid (`landgrid.py`) and old topographic maps (`topomap.py`), are built, and it says what each left.
   **33 plates with failing sections and no pass were found to lie right**, so those fail by their lines or drawings and not their maps. Folio strips don't ask the topographic maps yet (Folios 164 and 161 are off by them).
7. **Sections that were never read**, which leave no record and are in no count: 45 maps with a sheet have no record and are not set aside. `NO_LINES.md`, "Sections that were never read", names them all, and why for most.
   Sections printed sideways are found since 2026-12-31 (91 on 36 maps: 27 pass, 26 are reviews). Of the drawings boxed there a few still aren't read: OF-97-33 C, OF-82-493's first plate B and C, Bulletin 704 A, WSP 1358's two small ones. **38 of the 91 fail or have no line**, and are the next to look at: PP 819 Q and R, HA-279's four, WSP 1470's four, Bulletin 658's three, OF-82-493's five (its maps look misplaced), PP 651 D and E.
   Eleven folio strips are still missed (Folios 65, 142, 149, 219, 227).
8. **Fails and sections with no line**: 453. Every one has a cause on file: `sources/fails.json` and `sources/no_lines.json` (2026-12-22) and `sources/sorted_since.json` (200 more, 2026-12-26). California's 187 are in `sources/sorted_california.json`, and not in the 453. The 203 of the 23 states after it (mid-Atlantic, southeast, south-central, New Jersey) are in `sources/sorted_south.json` (2026-12-29).
   Match them by sheet as well as letter: some maps use a letter on several sheets. 333 that can't be placed, show nothing between their boreholes or draw types of water (13, since 2026-12-31) are set aside (`sources/set_aside_sections.json`). Begin with:
   - **Folio 141 (2343)**: checked again today it loses a pass. Sheet 1's S5 is read with a strip beside it as one, on a sea level 4,163 ft off, and kept as a review for its shape (r 0.99). Not from the fixes of
     2026-12-29: the code before them does the same, and that of 2026-12-25 did not. Its record is the earlier one. A strip thousands of feet off should not be a review.
   - **PP 187's plate 21 (4183)**: some twenty strips laid along their lines on a topographic map, each printed turned. L, O, P and S are read upright on the page and fail. Read like a folio's strips they would be placed.
   - **Folio 25 (2436)**: five strips, their heights drawn about doubled over a sea level of 0. Halved they would fit to within some 200 ft, but the shapes are weak (r 0.2 to 0.8).
   - **WSP 1614 (24808)**: B to E are on a small index map at 1:250,000 with townships, taken for the drawings beside it. Points on it would place them.
   - **I-514-B (1257)**: B, E and F are reviews by old topographic maps (2026-12-26). Left: A, on its printed line with its surface misread; C; and the small ones on sheet 6
     (G to Z, AA to FF), at 1:6,000 and 1:24,000 by two bars that are read now. BB is placed so (r 0.96; its record is lettered B); the rest have one letter or none read on the aslant sheets.
   - **The causes on file are older than the drawings' second reading** (`drawing.py`, 2026-12-26): sort again what is left before working on it by them.
   - **Read again and put on a wrong line; their maps keep their earlier records** (2026-12-27): 20949 A (on a chart), 4905 A (on a drawing), 16507 A, 24926 A (to an A in the legend), 45788 E (half its line), 4507 M, 24364 A and 24983 A (chords of lines that bend
     from well to well, on smooth ground drawn 26 to 94 times exaggerated), 20691 T. A pass on a straight line hardly on ink should be held where the drawing is much exaggerated: no rule does it yet.
   - **Seen on 2026-12-28 and left**: PP 116 C (4130) lost its line: the one before was a chance straight one, and plate 2 may print C to C′. Folio 63 (2469) has two turned maps on one sheet, not placed.
     A record is one to a letter a sheet, so PP 420-D's U to W (467) can't stand beside another U. Three maps keep their earlier records, for a pass on each would become a review: 4405 (C would pass), 4507 (M goes on a wrong line) and 20893.
   - **PP 349-C (4346)**: eight sections drawn some 30 degrees off level. The second reading follows their ground; nothing turns the drawing.
   - **PP 281 (4257)** has some thirty sections numbered I to XXX, of which five are placed; most of the others now have their numbers and no line.
   - **Wrong scale and exaggeration on record, in the right place**: 24764 A and C (1.95 times their line), 24376 A (1.84), 24803 X (1.51), 15220 A (1.61), 24334 D (1.93), 4507 L (5.75).
     `check` corrects those by bars and by ends read by eye, not yet lines found from letters alone. PP 486-H G reads 26 times exaggerated where its neighbors are 20.
   - **Folio strips with the base at a wrong height**: 11.
   - **What is left of the lines read by eye** (`sources/line_ends.json`; used since 2026-12-26): most of those not taken are on plates that can't be placed (6), or have bends or a surface that is misread.
   - **PP 238 (4226)**: its lines are right now, but every drawing lies 250 to 450 ft under the ground, one mistake in reading its heights. PP 349-D S (4347) has its surface misread.
   - **WSP 1410 A (24364)** runs down Lodgepole Creek's valley. Its line needs following; the straight one between its letters fits by chance, and is off the list.
9. **Faults are not reliably read** (`FAULT_PLAN.md`: what the audit of 2026-12-29 found, what is done and what is next).
   Done: no kind the legend can't tell, strokes of shared paths, contacts no longer passing as faults, sets to score by
   (`tools/fault_score.py`), scans read in pieces where the model sees them under 150 dpi, the model's answers joined
   rightly, dashed lines traced across their breaks, no band test, and **all of it in the records** (2026-12-30): of 111
   faults marked on 21 scans, 89% are found (42% before) and 96% of our lines lie on a mark. **No person has checked the
   marks.** Left, and mostly judgment or a single line at a time: a fault the model calls a contact or never lists, a trace
   that follows a parallel line (4344 F), zigzags through patterns, the unexplained born-digital misses (62285 B), the
   plates still over-counted (30333 A, SIM 3542) and kinds read from a fault's printed name.
10. **Folio strips' numbers change** when another strip is found on a sheet (`check.py`, where strips are labeled `S1`, `S2`, …; SPEC.md §4), so some 25 of 0.3.0's identifiers are another strip's now. Settle a number that
    stays, by the strip's place, before the next release that finds strips. A change to the format: SPEC.md first.
11. **Smaller**: three units with an age their symbol rules out (30333, 99278); units with a symbol and no name, 554 in 0.6.3, which people name on the review page since 2026-12-31 (`mapunits.py`; if all were named, 79 more of the 542 sections that draw them would pass), and about 100 with a whole description for one; folio strips sit a median of 26 m high; `GeoMaterial` is
    empty (`DATA_QUALITY.md`, 2, 5 and 6; SPEC.md §15 has the format's own questions).
12. **What each state's run saw and did not fix**: 217 notes, under "Seen and not fixed" in `states/*.md`. Some have been mended since.
13. **Four regressions the rechecks turned up** (2026-12-29 and 12-30; the maps' records were put back, so the next full
    check brings them again). **19721 O loses its line**: its plate is now taken as placed by its labels at 1:500,000, 23 times
    too long, though USGS's topographic map puts it 23 m on paper from there, and M fits worse on that map (19 ft to 52).
    **30333 A would be kept twice**: `i2628_p2.pdf` is the section plate of `i2628.pdf` on a page of another size, so
    `_same_sheet` takes them for two sheets, and both pass since A's printed line was read by eye. **4507 S drops to
    review**: placed again, its line is no longer followed along its course or moved with the map, and its drawing reads at
    1:41,473 in place of the 1:48,000 printed. The same check gave 4507 D and M lines (a fail and a review), undone with it. All of it came again on
    2026-12-30, and the records were kept as they were. New that day: **2985 B, C and E** (mine sections of 150 to 210 m). Laid by the ground they fit it
    within 4 ft, and a check now leaves the plate at its own face, where they miss by 43 to 63 ft.
14. **14 sections still cut at the lowest tick read on their scale** (2026-12-30; about one read section in five was). 11 were read down to their base and read worse there, so they have their old records:
    4290 E, 4507 N, 4217 F, 285 C, 11101 B, 14194 B, 19563 A, 19562 B, 19614 A, 21089 A, 67308 B (20117 B, the twelfth, came out right when asked about again on 2027-01-01; 4217 F worse again). On 11193 B, 17536 E and 24864 D (black and white, 0.4 to 0.5 in cut) `raster.drawn_below`
    doesn't see that the drawing goes on. All of them can be mended by hand on the new review page once it can submit.
15. **Five sections of 0.5.0 have a line that is none** (2026-12-30, seen on the pictures `tools/printed_maps.py` makes; all five at review). On 40301 C, D and H it runs from a letter on one of the sheet's small maps to that letter on the next one:
    `find_trace` has nothing that keeps a line inside one map of a sheet of several. 5018 A's lies along a gravity curve, laid by the ground, and 24951 D's goes from an index map to a drawing's end, both on the sheet of sections itself. They are on
    `sources/known_wrong.json` (Blake, 2026-12-30), and 0.6.0 holds them out. Left: have a line's two letters be on one map face, and none looked for on a sheet of sections with no map. 34 lines hardly on ink were looked at for this, not the rest.
16. **What is left of strokes and label boxes counted as bodies** (2026-12-31; most are gone, `ink.py`): 13 born-digital sections still have 30% or more of their polygons under 0.6 point wide, 106755 A, 100396 B, 93280 A, 67595 C and H and 110667 B among them: thin
    beds drawn true, or strokes in a unit's own color; not looked at one by one. 19721's 14 sections, 34288 D and 97427 A were not read again, their kept placement being other than their record's. Seen on the way: the ticks for the foliation's dip on 100752 A
    ("Apparent dip of dominant foliation" in its key) and the drill cores on 108478 A come out as faults.
17. **More folio strips have heights that may be misread** (2026-12-31): besides the three held out, 2320 S1 lies 444 m too high, 358 S1 421 m, 2388 S1 368 m and 2461 S7 567 m. All are reviews, and released. `QABiasMeters` says it.
18. **Very many bodies is a sign of print read as rock** (Blake, 2026-12-31). 191 sections had more than 75 (the median is 22), 39 of them half specks (under 1/2,000 of the area) or a third unnamed, and 38 of those pass the geology's check, which goes by area. 15 were
    looked at. The logs of drill holes (96385 A to E, 87554 A, 74391 A and B) are mended since (`ink._logs`). Left: each dash of a coal bed as a body of its own (15087 A); a pattern's marks (81090 A); slivers too thin to see (106755 A, 100396 B).
    Right, and only finely drawn: 62285 B, 82819 B, 37331 A, 93280 A (107166 A was listed here and is wrong: 22); right, with many small bodies unnamed: 26881 A (dikes), 9660 E, 86944 A, 110667 B. So the count is no ground for a grade: the review page points such sections out and lists them.

19. **A section can count as changed when only its map's list of units did** (2026-12-31, with 0.6.1: ten of 163). `UNID` numbers and `HierarchyKey` are given across a map, so a unit that comes or goes in one section moves them in the others, and
    the review page then says of a draft there that the section was read again. It matters only for a draft open while a release comes out. To mend: keep a number once given (`release.py`, `unidentified`), or have `unchanged.since` leave the two
    out of what it calls a change, with a list of its own for the files to send. Since 2027-01-01 `LastDrawn` tells such a change from one of the drawing, so drafts are no longer lost by it.
20. **OF-69-328 (53766, Fresno) is placed at the wrong scale, all 11 of its released sections with it** (2026-12-31, seen while Blake reviewed A of plate 16). NGMDB says 1:126,720. The maps' own
    scale bars come to about 1:150,000 on plates 3, 8 and 14 and 1:135,000 on plate 18. Two towns read off plates 3 and 14 (Tranquillity and Selma) lie 3 miles too far north, and up to 5 miles east or
    4 miles west of their places. The valley is flat, so nearly any line fits there, and four of the sections pass. Besides that, four lines are not the printed ones: A of plate 16 is on plate 3 (its own, a-a', is on plate 14),
    E of plate 15 follows a township line on plate 18, which has no section lines, D of plate 4 follows the river, and A of plate 6 leaves the printed line in its first legs. The land surface of A of plate 16 was misread
    in two places. **All 11 are out since 0.6.2** (Blake, 2026-12-31): the six of plates 15 and 16 are set aside, as they are divided by types of water, and the five geologic ones of plates 4 and 6 are on
    `known_wrong.json`. To mend those five: place the plates by their townships (`landgrid.py`) or their scale bars, and find the lines again.
    **No other map is so** (2027-01-01). Of the 3,455 sections that pass or are for review, the map's size is borne out by a scale bar read on its plate, by printed latitudes and longitudes, or by ground with 300 ft of relief and r 0.9 for all but 184, on 92 plates. Those plates' printed
    scales were read by eye or by the vision model: 70 print the ratio they are laid at, the others' bars agree within 2%, but for Fresno's four (1:150,000, laid at 1:127,000) and 20610's (3% small, one review). The scripts are in `~/bsg-cross/notes/printed-scales/`: run `bars3.py`, then `scales.py`, when a state is added.
21. **Sections that draw water and not rock: decided (Blake, 2026-12-31 and 2027-01-01).** The words printed in all 3,352 drawings of 0.6.1 were searched for it, and the legends. Set aside as `water_chemistry`: the geochemical sections of 53766 (6), 52793 plate 7 (4) and 24848
    plate 11 (3, one released), and 24824 B and F (fresh and salt water under one drift); as `ground_water`: 52793 plate 5 (A, C, D, E: how freely wells yield, over the beds that plate 2 draws plainly) and 4546 A of plates 5 and 6 (the land and the top of an aquifer, nothing else).
    The last eight are out since 0.6.3. 24803 X (flow in the aquifer, with the formations) stays, and so do the rest of the 353 sections on maps with water in their titles: ordinary geologic sections, some with a note on chloride.
22. **Shapes hidden under others came out as rock on born-digital plates, and one body in pieces: mended (2026-12-31), in 0.6.2.** Found by Blake on 107166 A (Leadville North), whose 834 bodies go wild at A′. Publishers' files keep the
    beds under an intrusion, and fill one body in many pieces side by side; a release gave an overlap to the smaller shape, not to the one on top. `ink.visible` and `ink.joined` mend both. `tools/printed_colors.py` holds each section against the colors printed: another
    unit's color on more than 5% of the rock in 8 sections of 0.6.1 and now in 2, on more than 1% in 39 and now in 14. The 0.6.1 ones over 4%: 70025 E 16%, F 12%, A 10%, C 7.5%, D 7%, 115708 F 7%, 107166 A, 34069 C and 97960 C 4.5%. All 371 were read again but 16 that hardly have it (19721's 14,
    34288 D, 97427 A: their kept placement isn't their record's). Left: 96385 A is the drill logs printed over its rock, and no fault; the others are 23.
23. **On some born-digital sections the picture and the bodies lie a few pixels apart** (2026-12-31): 71619 B by 10 px at 150 dpi (0.07 in), 84570 B, 23046 B, 63730 A and B, 74151 B, 13175 B and 23269 C by 4 to 10, mostly in height and not alike along the line, by sliding the one over the other. The release's world file takes the
    drawing's frame for level and even, and the bodies go by the heights read at both ends, perhaps. Not looked into. It shows as outlines beside their edges on the review page.
24. **Edges on colored scans: read again (2027-01-01). What is left.** From Blake's look at 10011 B (Nephi): "why are some of these polygons so jagged? this is a pass but its polygons are not great". `bodies._settled` mends it (`VECTORIZING.md`, "As built"). Of 1,543 colored scans, 1,527 have
    it: 1,470 in 0.6.2, and 57 more since, whose question the vision model was asked again or whose kept answer was found another way (Blake, 2027-01-01). Rock in another unit's tint near by went from 1.92% to 1.29% on average, and the sections with more than 5% from 173 to 119. Left:
    - **16 colored scans have their old edges**: 5111 D, 4272 B, 4501 F, 4544 A, 4458 A (plate b500: its Tw came out as Tt), 4524 A (plate a3e5), 20846 B and 4217 F, which read worse again; 4290 E, 4507 N, 19614 A and 21089 A (14); and 4405 E and 4507 O, P and S, whose maps a check makes worse (13 and 8).
    - **Patterned drawings and folio strips don't have the step.** On 19 patterned drawings and 39 strips it lowered the share in another tint as well, and the ones it harmed by eye are now told by their raggedness. To try: on all of them, with a look at thirty.
    - **It doesn't count in the grade** (Blake, 2027-01-01). 82 passes have more than 5% of their rock in another unit's tint and 16 more than 10%, among them 4497 A, 5111 B and C, 20703 A, 1256 F and 4501 B: a list to begin from when reviewing. `~/bsg-cross/notes/smooth-edges/verify.py` measures it; thin
      beds and near tints make it too high on some.
25. **Ages that the legend prints and the records lack** (Blake, 2027-01-01: "check for age in parentheses after name in legend. Also check left side of legend boxes for age"): **filled in on that day** (`legendages.py`, `tools/fill_ages.py --all`, 76 minutes). Of 17,788 drawn units with a name,
    1,841 had no age, where it was some 6,700. **Epochs for units with a period only: looked up on the same day** (`tools/fill_ages.py --all` on 890 maps, 59 minutes). 1,012 drawn units on 237 maps have a closer age ("Upper Jurassic" for "JURASSIC" on 341), and 198 more have their first. The other
    legends print the period alone. An answer that leaves out a period the map names is not taken. Left: some 1,640 drawn units with no age, on legends that print none or whose lists aren't found.
26. **Maps with no legend** (Blake, 2027-01-01, from Catasauqua, 114854). Their report's description of units is read where it has one, also under a heading with a footnote's number, and then any page that prints a section's symbols at the start of a line (`maptext.units_named`).
    Left: some 15 maps, 28 sections, whose reports name the formations and never print a symbol (42921, 68293 and 19434 among them). To try: the formations named in the text held against the symbols' letters, and the same symbols on maps nearby, which the review page shows already on the page of a map's units.
    19119 has `cz` for the rock it prints as ꞒZ, as its report was typed so: to be corrected on that page.
27. **Drafts on the review page were lost at a release that changes only names or ages: mended (2027-01-01).** The catalog says which release last changed a section's drawing or place (`LastDrawn`, SPEC.md §9.1), the API passes it on, and the page brings a draft over as long as that
    isn't later than the draft. Of the 2,099 sections 0.6.3 changed, 2,005 are drawn as before. What is left: where a section was drawn anew, its draft can only be deleted (a draft's edits name places too, so most could be found again on the new drawing); and a part approved on an earlier release's
    reading after the next release came out is locked, but shows the program's reading until the release after that. That takes a second reviewer whose review waits across a release.

28. **Names with stray text in them: mended (2027-01-01)** (`legendnames.py`, `tools/fix_names.py`). There were far more than the 27 first counted: 940 names on 229 maps, 515 of them drawn on a section, were cut off at a picture's edge ("…tic granite"), a piece of a description ("to glassy dark gray to black flows"), or joined to a
    heading or a note. 866 are put right, and 13 that said nothing are no names now. Left, some 60: descriptions on 3603 and 12807, whose legends print no names, "Undivided" under a heading (13086, 61989, 13427), and torn ones on 17438, 18271, 9989, 447, 15036 and 4939, which are quickest corrected on the page of a map's units.
29. **Folios' symbols with no name that the sections' legend doesn't explain** (2027-01-01, after `sectionsymbols.py`): on 20 folios, among them 2327 (Ayq, om), 2353 (Ꞓa), 2407 (Om, Omh), 2427 (ꞒO, Ꞓk), 2432 (wxc, wcs), 2451 (Plm, Pum) and 2506 (Ꞓr). Misread labels for the most part, by the look of them; not looked at one by one.

30. **Placements are judged by the wrong measure: queued (Blake, 2027-01-01).** Blake approves most placements at review ("wondering about the thresholds there"). On the 54 reviewed by then 46 lines were right. An offset within 1% of the length tells them apart no better than today's 2.5 mm of map (40 right and 5 wrong, against 40 and 3); the share of the line on
    printed ink does (`qa.line_on_ink`: none of 37 at 0.9 or more was wrong, 8 of 11 under 0.7 were), and it counts for flat ground alone now (`check.PROVEN_ON_INK`). Looked at that evening: 30 picked at random of the 154 placements at review that are on ink, from letter to letter, with the ground roughly theirs. All 30 are on their own printed line; two stop 4 to 5% short of a letter (83762 C, 24400 B), which ink can't show, so a rule has to hold the line's length against the drawing's too. To do, in order, once Blake agrees: the rule (SPEC.md §10.3 first,
    `tools/rejudge.py`); then the 144 passes with under 0.7 on ink; then the line and the surface judged apart, since six of the seven surfaces Blake mended were on right lines. Ink doesn't say which line: 4160 I is on the map's edge and 4484 B on another section's line.
31. **Drawings cut at their ends: mended (2027-01-01)** (`raster._past_end`). Scanned drawings lost up to 0.4 in at an end, mostly 1 to 6% of their length, where no line is ruled there and the place where the rock stands highest was taken for it. 249 were found over all records; their 160 maps were checked in full, and 219 sections are whole now, 170 of them passes or reviews before.
    Left: some 25 kept short by 1 to 4%, since their new reading lost the line or the names (17824 A, 20481 A, 63838 A, 1256 D, 20461 I, 4470 C, 20391 M, 4618 C, 4217 F); each wants its printed line on file (`sources/line_ends.json`), as 10672 B and 20626 A have, or its names read again. 17536 E stops at a break in its ground line. 24432 A is read 19% past A′, 20814 A is the
    first of two rows, and 24758 A lies 0.35 in too far toward A. 4531 B's ground jumps over a label by B′. 10672 B (r 0.998) and five more with their lines read by eye are held because their bends are on faint ink: with 30. A scale with a single tick at the height of the ground can still pass for ground on a line drawing.
32. **A wrong line graded review is never tried on the printed one on file** (2027-01-02). `check._placements` takes a line from `sources/line_ends.json` (`by_eye`) only for a section that fails or has no line. 905 C and 32196 A are at review on lines between no letters of theirs, and are held out of releases for it (`sources/known_wrong.json`). To do: try the filed line too where a section's line doesn't end at the filed ends, and let the ground pick.
    `~/bsg-cross/notes/cut-ends/filed.py` lists the sections whose line differs from the one on file: 22 of 353. Two more are held out already (16507 A, 10167 A), and the others run on past the sheet's edge, are within 15 mm, or are the same line in another page size. 2330 S6 wasn't looked at: its line is 146 points long and the one on file 391. 905 C's bends aren't on file yet.

## Never tried or looked at

- **Crossing sections as a check on names and depths**: at 18 places on 11 maps two of our passing sections cross, and should show the same rock. At 300 to 600 m they do on 78%. One crossing on 53912 agrees on none of it, and one on 110835 and
  one on 34288 on half or a little more: look at those first (`~/bsg-cross/notes/other-sections-2026-12-26/cross.py`).
- **Legends read out of order**: on 86238 the Jurassic Navajo stands below Permian units in the record's `legend`. How many maps have this isn't known; the order of units (`unitorder.py`) and ages may lean on it.
- **The authors' own data files as a check on placing.** 64 of 103 maps with a born-digital plate have them. Their dips lie 114 to 263 m from ours on 71661, 76910, 83734 and 97960, all with passing sections, and
  nobody has looked at why (`STRIKE_DIP.md`).
- **The files in ArcGIS**, GeoPackages and geodatabases both. QGIS 4.0 opens them.
- **A reviewer's check on Linux or Windows** with the readings pack (`CONTRIBUTING.md`); tried on macOS only.
- **Wells as anchors**: wells on a section whose own number or the text says where they are. Two would give a line with no map face. A count of such sections comes first (`docs/history/PLAN_LOG_v0.3.0.md`, 2026-12-14).
- **The search for misplaced sections is blind on flat ground**, and to a section whose surface was misread (`DATA_QUALITY.md`, 1).
- **Nobody has checked the names one by one.** Only people can; `CONTRIBUTING.md` is how.

## The API

Live at <https://sections.backseatgeologist.com>, in a repository of its own, whose README lists what is open there. What touches this one: a rebuilt release needs a new version number, for its images and records
are cached for good under the old one.
