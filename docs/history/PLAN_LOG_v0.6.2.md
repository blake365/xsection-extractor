# PLAN.md's log, releases 0.6.1 to 0.6.2

Moved out of [`PLAN.md`](../../PLAN.md) unchanged on 2027-01-01, when release v0.6.2 went public. It covers
the night of 2026-12-31 and the hours after midnight.

### 2026-12-31 (night): 0.6.1 is public and the API serves it

Blake: "Go ahead. Those decisions are fine."

- **v0.6.1 is a pre-release on GitHub**, at 49e8a6d, built at 6e7988f: the data, 260 MB. Downloaded back, it is the same file. The images and the readings pack stay with v0.6.0, and so does its data (Blake): what is wrong in it is strokes too many, not sections in the wrong place.
- **The review page went up first**, since it works with either API, then the database's new column, the rows and 361 files (169 MB), and the API, about a minute after it. All 42,820 files the release points to are in the bucket, 42,459 of them sent for 0.6.0.
- **Checked on the public address**: positions at 100 points, 200 columns, 168 sections in full, 109 maps' downloads, no problem. The review page opens eight sections of it in Chrome; the parts approved of 10733 B and 109163 A show as approved. 0.6.0 stays loaded, and has to: 0.6.1 stands on its files.
- **Next**, as agreed: in Paper, a page to correct a map's units once for all its sections and a home page; then a short page on how to review.

### 2026-12-31 (late night): a unit is named once for its whole map

Blake: "Let's build the unit page now". Built on this machine; nothing of it is live or pushed.

- **Why**: 542 sections on 290 maps of 0.6.1 draw a unit with a symbol and no name, 723 units. Such a name is missing on every section of its map, and was to be given in each section's review.
- **On the review page** (`bsg-cross-review`, SPEC.md §11): a page for a map's units. A unit gets its name, or is said to be another unit whose symbol was misread, or no rock at all; submitted and approved unit by unit, and shown on every section at once. The home page has the list of maps with such units.
- **Into a release** (`mapunits.py`; SPEC.md §5.5, §6, §10.5): what is approved comes in `approved/<ngmdb_id>.json` under `units`, and is laid on every section before its geology is graded. New: the table `UnitReviews` and `Review.Units`, only where a map has any. A section whose geology is approved gets the names and nothing else (Blake).
- **What it would give**: with every one of the 723 named, 79 more sections would pass (2,240 to 2,319), and the geology of 21 that fail would pass.
- **Tried** with made-up corrections on 96 maps, beside made-up approvals: names, rock and lines as the review page shows them, but for one section where rock that was read under a struck unit shows again, as SPEC.md now says. Eight maps without corrections come out to the byte as in 0.6.1.
- **The API** (`bsg-cross-api`): `/v1/lines` says which units of a section have no name (`unnamed_units`, a new column). To go live it needs the column and its values for 0.6.1 (`scripts/unnamed.mjs`), then its deploy, then the review page's new table and deploy.

### 2026-12-31 (late night): the home page and the page of units are live

Blake: "Go for it".

- **The API first** (version 6205eed0): the column `unnamed`, its values for the 542 sections of 0.6.1, then the deploy. The live list of nameless units is the release's, section by section, and the 14 examples of its documentation match what it answers.
- **Then the review page** (version 67478be4, over 7a9be556): the table `unit_corrections`, then the deploy. In Chrome, signed out: the home page, five maps' units, and 10733 B with its three approved parts, no error. For some two minutes after it the old version still answered now and then. The two reviews and five locks there are as they were, and the export from the live database leaves `approved/` as it was.
- **Pushed**: all three repositories.
- **Next**, as agreed: a short page on how to review, then emails when something waits.

### 2026-12-31 (late night): a page that says how to review

Blake: "Start it". In `bsg-cross-review` (`#how-to-review`), on this machine; not live.

- What each of the three parts asks, with eight pictures off real sections, right and wrong: a line pushed along the printed one (WSP 1576-F A), heights 1,450 feet off (Folio 12 S1), a line on a parallel of latitude that the even ground accepts (24697 D), label boxes read as diabase (109163 A in 0.6.0), a fault left out (PP 385 B). Then what to do about each kind of mistake, what a label means, and what comes of it.
- **Found while making it**: in the approved geology of 10733 B, and so in 0.6.1, the main body of the Wasatch (Tw, 2.1 km²) is called Twl. The review joined it with the thin bed Twl inside it and kept the bed's name. It is for the approver to unlock and put right.


### 2026-12-31 (late night): plain text on the whole website

Blake: "Do a review of all the website text in general and be sure it is straightforward and direct." On this machine; not live.

- **Reworded**: every page, card, button, tooltip, message and email of the review page, and the docs, the API reference and the map page of `bsg-cross-api`. One thing now has one name everywhere ("needs review", "automatic check", "Restore original"). What anything does is as it was.
- **The notes our checks write** ("profile fits best +540 m along the line (limit ±156)") are put in plain words and in feet by the review page (`src/notes.ts`), not changed here: all notes of 0.6.1 that it shows have a form it knows. A new kind of note in `check.py` or `geology.py` needs a line there; `npm run check:api` tells.
- **Rule** for text from now on: in both repositories' CLAUDE.md.
- **Sections that passed are to be reviewed too** (Blake: "i'm sure some passing sections need edits"): the review page's home page counts all 3,352 as left to review, and by state, with the 1,112 that the checks flagged to begin with. They could be opened and changed before; the page said that only the flagged ones needed it.

### 2026-12-31 (late night): plain text and "How to review" are live

Blake: "make it live". The API (version e367db16, over 6205eed0), then the review page (version 0b0a28a9, over 67478be4); no migration. In Chrome, signed out: the home page, "How to review", a section that passed, one flagged, 10733 B with its approved parts, a map's units, the docs and the map, all with the new text. The two reviews and five locks are as they were. All three repositories are pushed.

### 2026-12-31 (late night): units that reviewers added, and a banner that wouldn't go

Blake, reviewing 109163: "if i add a unit that was previously unlabelled, i can't edit the details of it in the units view", and "I'm also stuck with this banner". In `bsg-cross-review`; live the same night (version 9ef9c012, over 0b0a28a9; "make this live"), no migration.

- **Units added in a section's review** are on the page of the map's units, in a list of their own. In one's own drafts their name, symbol, age and box are changed in every draft that added them. In an approved geology they are corrected by name as the map's others are (SPEC.md §10.5); `mapunits.py` takes that as it is.
- **The banner** said that parts were approved after the draft was begun. They had been approved on 0.6.0 and are in 0.6.1: only what a review begun now would start on counts as news.
- **Found on the way**: a unit taken from the legend lost its printed symbol where its id is another (`CZb` for `ꞒZb`). It keeps it now. No approved review has such a unit.

### 2026-12-31 (late night): a line can be moved on the whole printed sheet

Blake, on the Fresno map (53766 A of plate 16): "I am seeing the line placement is very off, but when adjusting the ends, i only have the strip around the line so i can't accurately place the ends". In `bsg-cross-review`, on this machine; not live.

- **"Whole sheet"** in "Move line or heights" shows all of the printed sheet on the ground, north up, in a taller window, and a menu has the map's other sheets. **"Redraw line"** draws a line by clicking along the printed one. The zoom buttons now work with north up, and the map stays where it is when a line is moved there.
- **No change to the API**: the page lays a sheet by one released line on it and the strip along that line. All 1,242 sheets of 0.6.1 with a line can be laid, to 2.6 mm on the paper at worst along the line they are laid by. A sheet with no released line on it isn't offered.
- **Found on the way**: that map's sheets are all placed at the wrong scale, miles off, with 11 released sections (`OPEN_ISSUES.md`, 20). A line put on the printed one there is still off on the ground, by the sheet.

### 2026-12-31 (late night): the whole sheet is live, and sections of water chemistry are out

Blake: "make the tools live. these water maps in particular might should be held out as they are mostly water chemistry instead of rock type."

- **Live**: the review page with "Whole sheet", the menu of sheets and "Redraw line" (version a822f02e, over 9ef9c012; no migration, the API as it was). Looked at in Chrome, signed out.
- **Out of the next release, 16 sections of 0.6.1**: 11 divided by types of water (`water_chemistry` in `sources/set_aside_sections.json`: 53766 plates 15 and 16, 52793 plate 7, 24848 plate 11) and the five others of 53766, which lie miles off (`known_wrong.json`). `release` now leaves out what is set aside without the map being
  checked again, and the manifest lists it (`SkippedSetAsideSections`, SPEC.md). A trial build of the three maps left out those and nothing else.
- **Most "ground-water" maps are ordinary geology**: of 353 released sections on 105 maps with water or chemistry in their titles, those 11 are the only ones about chemistry. Nine more are about water in another way: `OPEN_ISSUES.md`, 21, for Blake to decide.

### 2026-12-31 (late night): what is hidden under other shapes is no rock

Blake: "Geologic map of the Leadville North 7.5' quadrangle ... has 850 units and might be worth a look on its own becuase it gets kinda crazy with the polygons on the A' side", and then "yes build and reread".

- **Two faults in how born-digital plates were read**: shapes the drawing covers were kept as rock, the smaller of two that overlap always winning, and one body filled in many pieces came out as many bodies. Mended in `ink.py` (`visible`, `joined`); a release no longer stops on a union that leaves a bare line.
- **355 sections read again in 10 minutes**, from kept answers, none of them moved, no grade changed. Built as a release beside 0.6.1: 24,083 bodies are 22,244, 32,543 contacts are 27,369, 4,849 faults are 4,849; 107166 A has 321 bodies. Another unit's color is printed on more than 1% of the rock of 14 sections (39 before) and on more than 5% of 2 (8).
- **New**: `tools/printed_colors.py`, which holds a release's bodies against the colors printed. The approved parts of 109163 A and 10733 B still hold. On the way: a few pictures lie some pixels off their bodies (`OPEN_ISSUES.md`, 23).
- Live with the next release. The records from before are in `~/bsg-cross/notes/joined-pieces/before/`.

### 2027-01-01 (past midnight): edges of colored scans read again, and 0.6.2 built

Blake, on Nephi (10011): "why are some of these polygons so jagged? this is a pass but its polygons are not great", then "build it and do the reread", and "finish what you can autonomously. upload the data patch and update the live site when you finish".

- **Edges go all the way to the change of tint on colored scans** (`bodies._settled`; `VECTORIZING.md`, "As built"). Before, each pixel was asked by itself and stopped partway where two tints are alike. A drawing whose edges come out more ragged keeps those it had. Patterned drawings and folio strips are left as they were.
- **1,470 colored sections were read again from kept answers**, in 41 minutes, and 278 of the 497 maps a second time in 28: the first version gave strips of blank sheet under a drawing to the palest body near by. None was moved and no grade fell. Rock in another unit's tint near by: 1.92% to 1.33% on average; sections with more than 5%: 173 to 123.
  75 were not read: their question to the vision model is no longer the one they were traced with. Eight were put back as they were: four of `OPEN_ISSUES.md` 14's, and 5111 D, 4272 B, 4501 F and 4544 A, which came out worse. Ten others picked at random: nine as good or better, one (24697 C) a little worse.
- **What Blake approved since 0.6.1**: 85 parts of 33 sections in all, and 77 units of 22 maps. All are in the build and none was set aside.
- **0.6.2 built** beside 0.6.1: 3,336 sections on 1,086 maps, 2,257 pass (2,240), 16 sections out (`OPEN_ISSUES.md`, 20 and 21), 1,911 records changed. 24 sections went from review to pass, 21 of them by what Blake approved or corrected; none went the other way.
- **For Blake to decide**: whether rock in another unit's tint should count in the grade (85 passes have more than 5% of it), and whether to ask the vision model again for the 75 (`OPEN_ISSUES.md`, 24).
- Records and database from before: `~/bsg-cross/notes/smooth-edges/before/`.
