# PLAN.md's log, releases 0.6.2 to 0.6.3

Moved out of [`PLAN.md`](../../PLAN.md) unchanged on 2027-01-01, when release v0.6.3 went public. It covers
that day from midnight to the morning.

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
