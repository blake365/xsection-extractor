# PLAN.md's log, releases 0.6.3 to 0.6.4

Moved out of [`PLAN.md`](../../PLAN.md) unchanged on 2027-01-02, when release v0.6.4 went public. It covers
2027-01-01 from the morning to the night.

### 2027-01-01, 10:30: 0.6.3 is public and the live site runs on it

Blake: "go through 1-3", of which the third was this release and pushing everything.

- **v0.6.3 is a pre-release on GitHub**, at c3b389b, built at def250c: the data, 272 MB, with the 18 image files that changed since v0.6.0. Downloaded back, it is the same file. The other images and the readings pack stay with v0.6.0.
- **The API serves it** (version c5545834, over 0043e5ce): all 42,515 files it points to are in the bucket. 0.6.0, 0.6.1 and 0.6.2 stay loaded, and have to. The review page (becfd18e) needed no change.
- **Checked on the public address**: positions at 100 points, 200 columns, 84 sections in full, 109 maps' downloads, no problem. In Chrome, signed out: the home page, 114854 C, 52793 A of plate 2, 16507 D with the line a person moved, and the units of 2329 (Kdlk) and 2424, no error of the page's.
- No review was waiting and none had come since the export, so nothing that was sent in was left behind.
- **Next**: `OPEN_ISSUES.md` 27 (drafts lost at a release that changes only names or ages) before the next release; then 25 (epochs for units with a period only) and 28 (names with stray text).

### 2027-01-01, noon: a draft outlives a release that only changes what the rock is called

Blake: "go ahead with the draft system fixes" (`OPEN_ISSUES.md` 27).

- **`LastDrawn` in the catalog** (SPEC.md §9.1): the release that last changed what a section draws or where it lies, beside `LastChanged`. `unchanged.py` compares the line, the surface, the outlines, the contacts and faults and the picture with the release before. `tools/last_drawn.py` worked it out for
  0.6.3, whose catalog lacks it: 2,013 of 3,329 sections were last drawn in an earlier release than they were last changed in, and 0.6.3 drew 95 anew. Two small builds say the same, one against 0.6.2 and one against 0.6.3.
- **The API** gives it as `last_drawn` (a column more, `migrations/0004`; `scripts/fill-drawn.mjs` for rows loaded before it). **The review page** brings a draft over when its section is opened, with its labels and marks, says which units are called something else, and shows an approver a waiting review as it was made.
- **Tried on all 2,005 sections that 0.6.3 only renamed**: a made-up draft on each one's 0.6.2 record, brought over to 0.6.3's. None lost a change, the shapes after the edits are the same, and all can be submitted.
- **Live the same day** (Blake: "push it live"): API version 7e80fc18, over c5545834, and review page fd18c289, over becfd18e. On the site, drafts of 0.6.0 and 0.6.2 on two sections only renamed since came over, and one on a section drawn anew was told of. The four checks of the public API found no problem.
- **Next**: `OPEN_ISSUES.md` 25 (epochs for units with a period only; a long run, to be asked about) and 28 (names with stray text).

### 2027-01-01, afternoon: unit names cut off, run together or taken from a description, put right

Blake: "lets work on more precise ages and stray text in names" (`OPEN_ISSUES.md` 25 and 28).

- **The names were worse than thought.** 27 on 22 maps were on the list. Looked for by rule, 940 names on 229 maps were wrong: 372 cut off at the edge of a picture ("…tic granite", "[name cut off in image]"), 240 a piece of a description from a plate's own text, where the line that holds the name had gone astray
  ("to glassy dark gray to black flows"), and the rest joined to a heading ("Mowry Shale Member of ANGULAR UNCONFORMITY"), a note or the line above. Sections draw 515 of them.
- **`legendnames.py`** cuts headings, notes and descriptions off by rule, and asks the vision model for the names that are missing or in pieces: on a picture of the whole list, then close up where the scrap or the symbol stands, then under and over the list, then in the map's report. An answer has to hold what was read, or be printed
  on the plate. `check` does it at the end of a map, and `tools/fix_names.py` did it for the records.
- **866 names are put right**, and 13 that said nothing are no names now. 34069 had 65 descriptions for names, and 13825 its symbols, as its correlation chart had been taken for the legend: 28 of its 31 are from the report. In 48 pictures of names beside their legends none was wrong. On 67595 four of five names that Blake
  had typed on the review page came out the same by themselves. 214 of the cut-off names are in the public 0.6.3.
- Nothing else in the records changed (675 compared). 67595 E is a review now, for a unit that has no name; what Blake named there gives it back in a release. 2,286 pass and 1,169 are for review, of 4,213.
- **Epochs**: `legendages.py` looks up units with a period only as well. Tried on 30 maps: one in five gets a closer age, and of 126 units with a known epoch none came back wrong.
- **Next**: that run, an hour or so, at Blake's word. Then a release, 0.6.4, when Blake wants one.

### 2027-01-01, later that afternoon: epochs for units with a period only

Blake: "Start the ages run."

- **890 maps, 59 minutes.** 1,012 drawn units on 237 maps have a closer age and 198 have their first. Of 37 drawn beside their legends, one was wrong: "Cambrian" for what the map prints as "Cambrian and possibly also Ordovician and Silurian". An answer has to have every period that was read now, which took back 53 on 39 maps.
- **Folios' section symbols** have the ages of their units again ("Dakota to Lakota" is Upper and Lower Cretaceous). Doing that a second time had doubled six names, where a symbol stands for its own unit and others; `sectionsymbols.py` takes the unit by itself now.
- Nothing but ages changed in 1,322 records, and no grade. 2,286 pass and 1,169 are for review.
- **The review page** (its own repository, 82b4a38, not live yet): points of a contact, a fault or the section line can be picked and deleted, one or a run, and a pinch zooms the panel it is on and never the page.
- **Blake's placement reviews** were held against what the check had measured: `OPEN_ISSUES.md` 30.
- **Next**: 30 of those placements looked at on their maps.

### 2027-01-01, evening: placements looked at on their maps, and drawings that were cut at their ends

- **30 placements at review that the line's share on ink would pass** were looked at on their maps: all lie on their own printed line. Two stop 4 to 5% short of a letter, so a rule needs the length too. Blake is not sure of it yet (`OPEN_ISSUES.md` 30).
- Two others were laid on a part of their line because the drawing had been read short. Blake: "go ahead with the short drawings review", and then "go ahead" with the mending.
- **The cause**: a scanned drawing's end was the tallest run of ink within 0.4 in of it. Where no line is ruled there, that is where colored rock stands highest. `raster._past_end` holds what is past such an end against what is before it: a height scale, rock that goes on, or ground that goes on as a line.
- **Tried** on the ink of 290 drawings, and in full on 13 maps in a copy of the records: the numbers are in `OPEN_ISSUES.md` 31. 51 sections: four more pass, two go from pass to review.
- **The review page** is live with points that can be picked and deleted and with pinching that zooms the panel (its version 503e5e95); both repositories are pushed.
- **Next**, at Blake's word: the sections whose ends move found over all records, and their maps checked; then a release.

### 2027-01-01, night: the drawings cut at their ends read whole

Blake: "Let's start it", and the large maps the same night.

- **Found**: the ink of all 2,491 scanned sections was held against the new rule: 249 end farther out, on 155 maps.
- **Checked in full**: 160 maps in 2.5 hours, 32 minutes (PP 152 by itself, past the usual 45) and 64 minutes. Nearly every strip added was looked at on its sheet; some 17 were a height scale or paper, and the rule knows more of those now.
- **219 sections are whole.** 16 went from review to pass, one each from no line to pass and from fail to review, and four from pass to review, which the whole drawing shows to lie off along their lines (21212 G, 21060 C, 1256 J) or are held for faint ink (10672 B).
- **A full check reads the other sections of a map again too**, and some came back worse by chance: where the drawing was as before, its old record was put back (some 660 stand as they were), so that nothing changes that had no reason to. 290's second A is H.
- 2,289 pass and 1,153 are for review, of 4,199. Six drawings of water types on 53766, and eleven on 52793 and 24848, are gone, set aside on 2026-12-31 and 2027-01-01.
- **Next**: release 0.6.4, when Blake wants: this, the names and the ages, and the reviews made since the last export.
