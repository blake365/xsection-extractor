# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

It is the maintainer's: their sessions run as git user `blake365`. If
`git config user.name` says anything else, you are working for a
contributor, and [`AGENTS.md`](AGENTS.md) comes first: it says which of the
rules below apply to you. What this file says about the code, the commands
and the data holds for everyone.

## Read these first

`OPEN_ISSUES.md` is the one list of what is wrong or unfinished and where to
begin on each; start there to pick work, and take items off as they are done.
`PLAN.md` and `LESSONS.md` are authoritative; `FAILED_SECTIONS.md` says why
each failing section fails (648 looked at, 2026-12-22; `sources/fails.json`
has them one by one; keep it current when failures change), and
`NO_LINES.md` what stops each section that has no line (616 looked at,
2026-12-22; `sources/no_lines.json` has them one by one). `UNIT_NAMES.md` says why
units go unnamed or get a wrong name (356 well-placed reviews and 60 passes looked at,
2026-12-24; `sources/unit_names.json`): read it before work on polygons, legends or names. `HELD_SECTIONS.md` says what holds
sections with good geology at review (390 looked at, 2026-12-25;
`sources/held.json`): read it before work on surfaces, heights, line ends,
plate shifts or the limits. `MAP_PLACING.md` is the plan for the maps we can't
place (338 sections; `sources/unplaced.json`): the federal survey grid (built:
`landgrid.py`), old topographic maps (built: `topomap.py`) and NGMDB's MapView, in what order. `SPEC.md`
is the output format (GeMS-aligned, open formats); output work follows it,
and changes to the format go there first. `FAULT_DETECTION.md` lists the known
weaknesses of fault detection on scans and folio strips, with measurements; `FAULT_PLAN.md` is
what an audit of all faults found (2026-12-29) and the plan: read both before work on faults. `DATA_QUALITY.md`
lists the known quality issues in the released data, with a row for every
section in `docs/quality/<version>.csv` (`tools/release_quality.py --csv`
writes it; the document up to 0.3.0 is in `docs/history/`). `VECTORIZING.md` is the
plan and the benchmark for unit polygons below the surface: score any change
to `regions.py` with `tools/polygon_benchmark.py` and look at real scans too.
`STRIKE_DIP.md` is the plan for reading strike and dip off the maps, and what became
of each step: read it before work on `dips.py`; drawing new sections from them is to be a
project of its own. `LEARNED_MODELS.md` says which steps a trained model could take over, in
what order to try, and what stays code; nothing in it is built. `CENSUS.md` counts the
maps with cross sections in every state and `census/` holds a worklist per
state (`tools/census.py` writes both; don't edit them by hand). New maps are
added a state at a time, newest first, five at a time (`tools/state.py`), and
the whole state is run before anything is fixed; `states/<ST>.md` says what
each batch found and cost and lists what was seen and not fixed. `README.md`
is the public face: keep its numbers in step with the release.
`CONTRIBUTING.md` is how someone else reviews a map: keep its steps working. `PLAN.md` holds the goal, the
pipeline stages and their status, and a dated running log; `LESSONS.md` holds
gotchas found the hard way. When you finish a milestone, append to the `PLAN.md`
status log in the same dated style rather than editing history.

`docs/history/` holds the older parts of the working documents, moved there
unchanged so the documents stay short. `PLAN.md`'s log keeps the entries
since the last public release; the entries up to each release are in
`docs/history/PLAN_LOG_<version>.md` (v0.1.0: 2026-12-06 to 12-11; v0.2.0:
12-12 and 12-13; v0.3.0: 12-14 to 12-17; v0.4.0: 12-17 to 12-25; v0.5.0: 12-25 to 12-29; v0.6.0: 12-29 to 12-31; v0.6.1: 12-31, afternoon and night; v0.6.2: 12-31, night, to 2027-01-01; v0.6.3: 2027-01-01, to the morning; v0.6.4: 2027-01-01, from the morning to the night), and a reference to "PLAN.md" with an
earlier date is to one of them. When a release goes public, move its entries there the same
way. `FAILED_SECTIONS_EARLIER.md` has the failure counts before 2026-12-13,
the diagnoses made before every fail was looked at (2026-12-22),
and the diagnoses of sections that stopped failing. Search `docs/history/`
too before trying a fix: it may have been tried. `docs/baselines/` has
each held-out set's first run.

## What this is

`bsgx` (Backseat Geologist cross sections) turns the cross sections printed on
published geologic maps into data: each section's line on the ground, its
vertical frame, and its unit polygons in (distance along the line, elevation).
The goal is a US cross-section dataset nobody else has, for Backseat
Geologist's map and route views. It is a local-first batch pipeline, sibling to
`~/Programming/bsg-corpus`; nothing here runs in a live request path.

## Commands

Everything runs through `uv`; the CLI entry point is `bsgx`.

```bash
uv sync
uv run bsgx --help

uv run bsgx inventory --area glenwood        # 1. NGMDB maps in an area, tag cross sections
uv run bsgx maps --area glenwood --xsec-only # list them; * = newest edition of each quad
uv run bsgx fetch --id 87479                 # download a sheet listed in sources/sheets.json
uv run bsgx inspect --id 87479               # 2. find the plate and its sections
uv run bsgx check --id 87479                 # 3–5. frame, georeference, compare with 3DEP
uv run bsgx check --id 87479 --saved         # its polygons, names and grades again, its sections where they were placed
uv run bsgx status --area glenwood           # every section and its QA status
uv run bsgx publish [--pass-only]            # build ~/bsg-cross/publish: products, index, viewer
uv run bsgx release [--include-unverified] [--include-unidentified]
                                             # the open data release (SPEC.md): GeoPackage per map, JSON, images;
                                             # sections with no identified unit are held out by default
uv run bsgx near --lat 39.58 --lon -107.19   # sections near a point, and what's beneath it
uv run bsgx review [--status]                # a local page to accept, reject or correct sections (127.0.0.1:8765)

uv run python tools/games.py recheck         # maps on games-1, when Blake asks: send the code as it is, start it there
uv run python tools/games.py watch|status|changes|take  # follow it; what it changed; keep its records (without `take` nothing changes)
uv run python tools/rejudge.py               # the rules as they are now on every record, in seconds: after a change to limits, allowances or grades
uv run python tools/recheck.py --touched check._bent_search --random 10 [--ids 20846]  # the maps a changed step is used on, and ten others; print what changed
uv run python tools/recheck.py --core         # 72 maps that go through every way a plate is read (~25 min)
uv run python tools/recheck.py --ids 20846 --saved # a change to what is read in the sections, not where they lie
uv run python tools/placed_test.py --core    # that a kept placement lists all it goes by: after a change to placed.py
uv run python tools/recheck.py [--area moab] # every map with a sheet, or an area's (all: hours; not without Blake's yes)
uv run python tools/recheck.py --all         # and those set aside, which have nothing to find (sources/set_aside.json)
uv run python tools/recheck.py --pick-core   # choose the core set again (sources/recheck_core.json): after a state is added
uv run python tools/census.py crawl          # every map NGMDB lists and its sheet listing (hours; cached, resumes)
uv run python tools/census.py files          # what the USGS Publications Warehouse lists for each USGS map (~1.5 h; cached, resumes)
uv run python tools/census.py report         # CENSUS.md and census/<state>.csv from the crawl and the files
uv run python tools/state.py area WA          # a state's maps with sections into the pipeline's database (areas/washington.json)
uv run python tools/state.py next WA [--n 5]  # the state's next maps with a listed plate, newest first, and their files
uv run python tools/state.py add WA [--n 5]   # add them to sources/sheets.json and fetch them; then recheck.py --ids
uv run python tools/state.py run WA --batches 3   # add five, check them, and again; prints what each batch cost
uv run python tools/state.py look 20846 23518 # one picture of those maps' check plots and one of their plates
uv run bsgx release --out DIR --ids 4668 --before RELEASE [--approvals DIR]  # a build of some maps, to try something
uv run python tools/approved_test.py OUT --before RELEASE [--same]  # a build with made-up approved parts against what the review page shows of them: after a change to approved.py
uv run python tools/examples.py              # the README's example sections from a built release, drawn with their symbols
uv run python tools/polygon_benchmark.py     # score the scan path's polygons against vector sections (VECTORIZING.md)
uv run python tools/line_finders.py          # score the ways of finding a straight section line against lines whose place is known
uv run python tools/known_lines.py           # the records' lines against 844 printed ones seen by eye (--save F, --against F): after a change to placing
uv run python tools/line_offsets.py          # where the along-line offsets come from: one shift per map, line length, bias
uv run python tools/landgrid_benchmark.py --seen  # place well-placed plates by their townships alone and say how far off: after a change to landgrid.py
uv run python tools/topomap_benchmark.py      # the same by old topographic maps: after a change to topomap.py
uv run python tools/map_match.py             # what the map says about where each section lies along its line
uv run python tools/name_check.py            # unit names against the legend's colors and the map: names to look at
uv run python tools/fault_score.py [--save F] [--against F]   # faults against the authors' maps and marked scans: before and after a change to faults
uv run python tools/reread_faults.py ID ...  # read scans' faults again into their records, nothing else (--try DIR writes none): after a change to how they are read
uv run python tools/section_symbols.py ID ... | --all     # folios: what the symbols on the sections are (Kdlk: Dakota, Fuson and Lakota), into the records
uv run python tools/fix_names.py --list | --try ID ... | ID ... | --all   # unit names read in part, or with a heading or description joined to them, put right in the records (--try: only says what would change)
uv run python tools/fill_ages.py --list | ID ... | --all --part 1/3   # the ages a legend prints, for units read without one or with a period only, into the records; all of them is ~1.5 h
uv run python tools/reread_sections.py ID ID:LETTER ...  # sections' rock, names, faults and grade again from where they lie, whatever has changed since (--below: those whose drawing goes on under what was read; --fills: born-digital ones, in place of those read from pixels; --workers 6)
uv run python tools/pictures_around.py       # each released section's drawing with more of its sheet around it, for the review page; the API serves them beside the release
uv run python tools/last_drawn.py DIR DIR ... # which release last drew each section anew (LastDrawn, SPEC.md §9.1), for a release whose catalog doesn't say: 0.6.3 and before
uv run python tools/beside_before.py --before DIR   # what was made beside the release before, taken over where it still holds: first, before the four tools around this line
uv run python tools/beside_release.py        # the ground along each released line and each map's whole legend, for the same
uv run python tools/printed_maps.py          # the printed map along each released line, turned level, for moving a line there
uv run python tools/plate_pictures.py        # the whole printed sheets in pieces, and where their legends, drawings and lines are, for the same (~40 min for all, once a sheet; --missing after beside_before.py)
uv run python tools/printed_colors.py [DIR]  # a release's born-digital bodies against the colors printed (seconds): after a change to how a plate's fills are read
uv run python tools/dips.py score            # the strike and dip symbols read off plates against the dips authors published (STRIKE_DIP.md)
uv run python tools/decisions.py [sections]  # each use of the decision model on cases of known answer (sources/decisions/)
uv run python tools/caches.py export         # the public maps' OCR and vision readings, for others to check them the same way
uv run python tools/caches.py import F.zip   # take such a pack in (CONTRIBUTING.md)
```

**Checks are small and chosen; there is no routine recheck of every map**
(Blake, 2026-12-25: "smaller contained checks seems more efficient", after 106
runs and 50 hours in four days, in which 43% of the map checks changed
nothing). By what was changed:

1. **Nothing a record says** (documents, tools, the review page): no check, or
   the maps it touches once by hand.
2. **Rules on what is already measured** (limits, allowances, grades):
   `tools/rejudge.py` puts the rules as they are now to every record in
   seconds and lists what would change. No map is run for it; run the maps
   it lists, if their records are to say so.
3. **How anything is read, placed or named**: `tools/recheck.py --touched
   <function> ... --random 10` checks the maps that use the step: each map's
   kept placement (`cache/placed/`) lists every function that ran for it.
   Where that is nearly every map, `--showing <mark>` takes those whose records
   show that it did something (a word of a line's method, a key like
   `surface_line`), and `--most 30` that many of them. Some 30 maps are enough
   to judge by; the 10 at random are for what nobody expected. `--list` says
   which and how long before anything runs. Several changes go into one run.
   Run it in a copy of the records while it may not be kept
   (`~/bsg-cross/notes/check_in_copy.sh`), and merge when each section that
   dropped has a clear reason.

**No run of over 30 minutes without Blake's yes**, and say beforehand what it
is for and how long it should take. Never run the same maps again only so
that their records match the code: each record says which code checked it
(`software`), and a release may hold records of several versions.

After a merge, a fix is brought to the maps that can gain by it (those with a
section that fails or is held by what it mends) in batches of about 30,
when it suits; each stands by itself. A run of every map is only for what
changes them all and can't be judged from the records (another elevation
source, another vision model), and Blake is asked first. What is given up is
that a rare fault can reach a release: every section is still checked
against the ground by itself.

The core set (`sources/recheck_core.json`, `--core`) is 72 maps that between
them go through every way the pipeline reads a plate, with a pass or a review
on each: for a change to what every map uses (a render, the reading of
words), or where it isn't known which step will show it.

With `--saved` a map starts from where its last check placed its sections: a
check keeps them (`cache/placed/`) with a hash of every function, constant and
setting that placing them went by, noted as they ran. It is for a change to
what is read in the sections and not to where they lie (polygons, names,
faults, grades). A map for which one has changed is checked in full, and the run
says how many and what, so nothing has to be declared. The records are the
same as a full check's (`placed.py`).

Checks are started by memory, not by a fixed number: each map's peak at its
last check is on record (`cache/recheck/usage.json`) and a map starts when
nine tenths of it fits in `--memory` (three fifths of the machine's) and all of
it is free on the machine at that moment, up to `--workers` at
once; a map with no peak on record counts as a fifth of `--memory`. While the next map
is too large for what is left, those after it that don't put it off go
ahead of it.

games-1, Blake's other machine, runs maps only when Blake asks
(`tools/games.py recheck` sends the code and starts it, `take` keeps what it
found, once every changed status has a clear reason). **Read
`~/bsg-cross/notes/games-1/README.md` before starting one, taking one, or a
release**: it says whether a run is unfinished and what to do with it.
`~/bsg-cross/notes/` is not in the repository: notes on Blake's machines and
on work in hand go there, not in the public documents. Everyone else runs
`tools/recheck.py` on their own machine.

A check that fails partway leaves its map with the sections it had got to, and
marked as not finished (`checks` in the database; `bsgx status` lists such
maps): `release` holds all of that map's sections out until a check of it
runs to its end. A map of plans at 1:12,000 or larger whose section lines are
all on plates with no map face is skipped, with why in the same table, and
keeps no sections.

`bsgx review` (`review.py`, `reviewui.py`, `review.html`) is how a person
decides on a section: accept or reject it, draw its line on a map, or shift
and rescale its heights, with the 3DEP check rerun as they go. Decisions are
kept a file to each map, `reviews/<ngmdb_id>.json`, curated like
`sources/sheets.json`; each says who saved it last and when (`by`, `date`:
`BSGX_REVIEWER` or `--reviewer`, else git's user.name; the page won't start
without one), so two reviewers on different maps never touch one file.
Someone else reviews by the steps in `CONTRIBUTING.md` and sends their files
as a pull request. A line
or height correction is an input to the pipeline: `check` applies it on every
run. A verdict is tied to the numbers it was given on and stops counting when
the section's line or fit has moved since. `release` and `publish` leave out
rejected sections.

The page also lays each section's unit polygons and lines over the drawing
they were read from (a folio strip straightened), with each polygon's unit
and how it got it, and takes a second verdict, on the geology (`geology` in
the entry). That one is tied to the polygons it was given on (how many, the
share of their area named, which units). While it holds it takes the place
of the geology's grade (`geology.py`): accepted passes, rejected fails. A
failed geology holds nothing out of the release.

A reviewer names a polygon there, or strikes one that is not rock. A name is
a point on the drawing in page points (`names` among an entry's
corrections), since polygons are made again on every run and the place on
the page is not; `check` gives the polygon under the point that name
(`symbol_how` `reviewer`) or drops it, and says in the record which points
fell in no polygon (`reviewer_names`). Units are picked from the map's whole
legend, which every record carries (`legend`). Reviewers type symbols on a
keyboard: a typed symbol is matched to the legend's by its keyboard form
(`units.keyboard`: Ꞓ as C, Ŧ as TR; `pCpu` is `pꞒpu`) unless kept as typed,
and one the legend lacks is printed as the map prints its ages
(`units.printed_symbol`: `pCb` as `pꞒb`), the page asking whether a P is
Permian or Pennsylvanian (IP).
A name also goes to the section's polygons of the same color that nothing
better named (`reviewer_colour`). The page shows the map's legend beside its
plates, and a reviewer can add a unit the legend lacks, correct one or drop
one that is no unit; that is the map's (`maps` in the file, not an entry's),
`check` lays it over every legend it reads for the map, and saving it checks
the whole map. A unit given a color names the map's polygons of that color
as a printed swatch does. A reviewer can also place a map by hand: pairs of
points on one plate and on the base map (`placement` on the map's entry),
three at least; `check` georeferences that plate by their best affine fit in
place of the search for its face, and the lines found on it say so
(`+map_placed`). The terminal the page runs in says what it is
doing, the checks' output with it. On a framed section (not yet a folio
strip) a reviewer can draw a contact or fault that was missed, delete a
line, move one by its points (kept as a delete and a line drawn), or say a
line is a fault or a contact (`shapes` among the corrections,
in page points like names): `check` divides and joins the polygons by them
before naming them (`review.edit_shapes`) and puts the lines on after
(`review.line_ops`), and the record says which changed nothing
(`reviewer_shapes`).

`bsgx release` (`release.py`, `gpkg.py`) links the units in one process, one
request at a time, and builds the maps in several (`--workers`). It writes a
QGIS style for each section into the GeoPackage (`qgis.py`, SPEC.md §5.6):
QGIS is on this Mac, and its own Python opens a release without a window
(`/Applications/QGIS*.app/Contents/MacOS/python`), so look at a change there.

`release` lays what people approved on the review page (its own repository,
`bsg-cross-review`) over what was read: `approved/<ngmdb_id>.json`, written there by `npm run
export` and committed here, never edited by hand (`approved.py`, SPEC.md §10.5). An approved
placement, geology or faults takes the place of the program's from then on, and counts
as good whatever the check says (Blake, 2026-12-30). A section is known again by its
picture's width and its land surface; one that isn't is kept whole from the release
before, for which `release` needs that release's folder (`--before`): without it, it stops and says which
sections would drop out. It builds beside the folder it is to fill and replaces that only
when done; move the release before out of `~/bsg-cross/release/` first. With `--before` a file that says what that
release's says is that release's file, to the byte, and the manifest says what changed (`unchanged.py`, SPEC.md §9.1), so
that only that is sent to the API and the images' downloads can stay with the release they last changed in. The catalog also says
which release last drew each section anew (`LastDrawn`): drafts on the review page go on for as long as that stays the same.

They also hold what people rejected outright, sections and whole maps, under `rejected`: `release` leaves that out
(`approved.rejection_of`). And units that people corrected once for a whole map, under `units`: named, said to be another unit, or
no rock (`mapunits.py`, SPEC.md §10.5). `release` lays them on every section of the map before its geology is graded. A
section whose geology is approved gets the names alone.

`publish/index.html` is a static viewer over the published files (open it from
disk). Product schema: `bsgx.section/1`, documented in `publish.py`.

Tesseract (Homebrew) must be on PATH; scans and mixed plates are OCR'd at
300 dpi on first use and cached under `~/bsg-cross/cache/ocr/`.

Some labels and legends are read by a vision model (`vision.py`): folio strip
labels and folio legends, legends and section labels on vector plates whose
type isn't a text layer, where the section drawings are on a plate, section
end letters and graticule labels on scans, the section letters in the margins
of a folio map whose sections are ruled on sheets of their own, the
description of map units in a map's text, the rock a scanned section names
in words instead of by a symbol (`wordnames.py`, which divides an uncolored
region between several such names by the lines in it), faults on scans and
strips (a drawing it would see under 150 dpi in pieces), and the bodies of rock themselves (`bodies.py`): on scans, line
drawings and strips it outlines each body and says which unit it is, and on
vector plates it names the plate's own shapes (`BSGX_BODIES=off` reads both
as before, by color and label). The pictures and the wording there are part
of the cache's keys: changing the ruler, a margin, a size or a word asks
every section again, thousands of calls. `BSGX_VISION` picks the backend: `claude-cli`
(default, runs `claude -p` with only the Read tool), `openrouter` (needs
`OPENROUTER_API_KEY`), `cache` (the replies cached for `claude-cli` and no
calls: a question not in the cache goes unanswered, and `check` says how
many), or `off`. Records name the model whose reply they read
(`vision.READER`), whichever of those gave it. `BSGX_VISION_MODEL` picks the model (default
`sonnet`, or an OpenRouter id) and `BSGX_VISION_EFFORT` the effort it is
asked at (default `high`, pinned so that the account's own settings don't
decide it). Bodies are traced at medium (`bodies.TRACE_EFFORT`; Blake,
2026-12-25), but for the 1,511 sections traced at high before that, whose
kept replies are looked for first. Replies are cached under `~/bsg-cross/cache/vision/` by image +
prompt + model + effort, so reruns are free; changing the model or the
effort re-asks. Only the replies are kept, not the images. Tesseract's words
are cached too (`cache/ocr/`, `cache/ocr_region/`). A whole-map check lists
every such reading it used in `out/<ngmdb_id>/caches.json` (`caches.py`);
`tools/caches.py export` packs those of the public-domain maps, with their
inventory rows, as a release asset (v0.6.0's has 1,350 maps; those before it
were withdrawn), and with it taken in and
`BSGX_VISION=cache` a fresh `BSGX_HOME` checks a map to the same record,
field for field (two maps tried, 2026-12-11). Where a section still has no
line after every other method, a map's scanned map plates are read again at
200 dpi, naming its section letters (`vtrace.section_labels_closer`; lines
so found say `+reread`; `BSGX_VISION_REREAD=off` skips it): about 140 calls
a map, once, and a large map's first such check can pass the recheck's 45
minutes (PP 152 did; cached, it took 21): give it longer with
`RECHECK_MINUTES`. Vision calls are not to be avoided for their cost
(Blake, 2026-12-16). If the subscription's usage limit is hit, `check`
stops with "vision usage limit" and records nothing for that map; run it
again after the reset. Don't edit pipeline code while a recheck is running
on this machine.

Four things can be asked of a decision model (`classify.py`), optionally.
What each plate is (`plates`: a map, a plan, sections, columns and logs, a
diagram, text) and whether a section is drawn on it: no section is boxed
by the vision model on a plate it puts under 0.1 drawn, and no other
plate's section has its line looked for on one it puts under 0.2 a map.
Whether a frame found as a section is one at all (`sections`): a frame it
puts under 0.25 a section (a piece of the map face, a scale bar, a column)
is dropped before its line is looked for, and the log says so. Which of
the straight lines of a section's length on a map is its line (`lines`,
asked only when named in `BSGX_CLASSIFIER_USES`: it gained no section
where tried), where no other method found one: each is shown with guides
along it and its ends close up, and one it puts at 0.9 or more, with no
other within 0.3 of it, is taken, kept only where the ground confirms it
like a line found by its length (`clef_line`). And what kind of drawing a scanned section is (`drawing`: colored, patterned, form
lines or a plain line drawing): a section it calls patterned (0.8 or more)
is read by its patterns' textures (`regions.texture_regions`), every other
one as without it; one whose bodies the vision model traced is not read
so. `BSGX_CLASSIFIER` picks `clef` (Cloudflare Workers AI),
`cache` (cached replies only) or `off`; it is `clef` when
`CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` are set and `off`
otherwise. `BSGX_CLASSIFIER_USES` picks the uses asked (default all but `lines`),
`BSGX_CLASSIFIER_MODEL` the model (default `clef-2`);
`CLOUDFLARE_API_TOKEN=wrangler` takes Wrangler's login. Each use is tried on
cases of known answer (`sources/decisions/<use>.json`, `tools/decisions.py`)
before it is switched on and whenever its question, its threshold or the
model changes. Replies are cached under `cache/classify/` and packed for
reviewers with the vision model's. Records say what it answered
(`plate.sorted`, `section.figure`, `section.drawing`), and a section read by its patterns
is `pattern segmentation` in a release (SPEC.md §10.1).

There is no test suite. Correctness is checked against the ground: `check`
writes a QA plot (`~/bsg-cross/out/<ngmdb_id>/<sha16>/<label>.png`) of the
extracted section under the 3DEP surface profile, and a JSON record with the
numbers. Look at the plot.

## Where data lives

- `~/bsg-cross/` (override with `BSGX_HOME`): `bsgx.db` (SQLite), `sheets/`
  (downloaded PDFs, one directory per NGMDB id; untrusted input, never
  executed), `cache/` (NGMDB's JSON replies; under `cache/ground/` the
  heights of each line sampled, with the dates of the files they are from, and
  under `cache/3dep/` the replies of 3DEP's service; under `cache/hough/`
  the segments of each straight-line search, by its pixels; under `cache/placed/`
  each map's sections as last placed, for `--saved`; under `cache/review/`
  the review page's check logs and each map's georeference as it last saw
  it), `out/` (records + plots).
- In the repo, curated: `areas/<slug>.json` (area bboxes), `sources/sheets.json`
  (sheet download URLs with publisher and license, verified in code on fetch;
  `"colour_management": "off"` has a map's sheets drawn without MuPDF's
  color management, for one whose render never ends with it: SIM-2832;
  `text` is the pamphlet published with the plates, fetched to
  `sheets/<id>/text/` and the `texts` table, never searched for sections,
  and read for its description of map units when no plate has a legend:
  `maptext.py`),
  `reviews/<ngmdb_id>.json` (reviewers' verdicts and corrections, a file a map),
  `approved/<ngmdb_id>.json` (parts of released sections as people approved them on the review
  page, exported from its database; none yet; `approved.py`),
  `sources/inventory.json` (NGMDB's catalog row of every map with a sheet,
  so a clone can check one without `inventory`; `fetch` adds new maps' rows
  to it and fills a database that lacks a row from it),
  `sources/lines_by_eye.json` (section lines found by eye on the plates for
  sections that had none, 2026-12-15: plate, page and ends; what
  `tools/line_finders.py` scores finders on),
  `sources/no_lines.json` (every section with no line on 2026-12-22: what
  stops it, its line's plate and ends, and why; `NO_LINES.md`),
  `sources/fails.json` (every fail on 2026-12-22: its cause, what is wrong
  with each part of its reading, its printed line's ends, and where the
  ground picks one place for it; `FAILED_SECTIONS.md`),
  `sources/unit_names.json` (356 sections in the right place and held by
  their geology, and 60 passes, on 2026-12-24: what stops the names, and how
  much is wrongly named; `UNIT_NAMES.md`),
  `sources/held.json` (390 sections with good geology that miss one limit of
  placement, on 2026-12-25: the cause, what else is off, and whether each
  stands as it is; `HELD_SECTIONS.md`),
  `sources/set_aside.json` (maps with nothing to find, each looked at and with
  why: no plate in the file, no section drawn, none to the land, no line printed;
  `tools/recheck.py` leaves them out of a run of every map or of an area, but not
  with `--ids` or `--all`; take one off the list when something could be found
  on it again),
  `sources/set_aside_sections.json` (sections that can't be placed, are none or draw kinds of water, each
  with why: `check` doesn't look for their lines and keeps no record of them; Blake,
  2026-12-26; take one off the list to have it checked again; `setaside.py`),
  `sources/line_ends.json` (669 printed lines and folio strips' edges, read by eye off the plates from 2026-12-22 to 2027-01-02
  for sections that failed or had no line; `course_pt` has every bend, where it bends, and `letters` the letters at its two ends,
  where they differ: `check` uses them; `lineends.py`),
  `sources/sorted_since.json` (200 fails and sections with no line that the two lists of
  2026-12-22 lack, each with its cause; 2026-12-26),
  `sources/sorted_california.json` (California's 70 fails and 117 with no line, each with its cause, the letters at its
  drawing's ends and its printed line's ends where seen; 2026-12-28; `states/CA.md`),
  `sources/sorted_south.json` (the same for the 98 fails and 105 with no line of the 23 states run after California; 2026-12-29; counts in
  `FAILED_SECTIONS.md` and `NO_LINES.md`),
  `sources/known_wrong.json` (sections known to lie in the wrong place, each
  with why and its line's ends: `release` holds one out while its line is
  still that one; take it off the list when it is mended),
  `sources/unavailable.json` (maps we looked for and found no usable open
  file of: the list to download by hand), `sources/recheck_core.json` (the
  core set for rechecks; `tools/recheck.py --pick-core` writes it),
  `states/<ST>.md` (a state's run, batch by batch).
- `~/bsg-cross/census.db` is the census: every map NGMDB lists and what the
  USGS Publications Warehouse holds for the USGS ones (`tools/census.py`).

## Pipeline (src/bsgx)

1. `inventory.py` + `ngmdb.py`: NGMDB MapView JSON API → `maps` table, with
   per-sheet `maptypes` ("cross section", "DMU", …) and an `edition_key` so
   re-issues of one quad collapse to the newest.
2. `plate.py`: the plate page(s) of each PDF a map has (ZIPs can hold several),
   classified `vector`, `raster` (scan) or `mixed`, and whether the text layer
   is native or the publisher's invisible OCR. Every PDF is opened by
   `open_sheet`, which turns a page stored sideways (`/Rotate`) upright.
3. `section.py`: words come from the text layer and/or `raster.ocr_words`.
   A section is an `A`…`A′` label pair with an elevation axis (`find_axes`,
   RANSAC), or two axes over the same height range. Each plate is read turned both ways too, for
   drawings that run up the page; where the vision model boxes such drawings on the plate as printed
   (`section_frames(sideways=True)`), it is shown the turned copies as well, the one whose text reads first (`check._way_up`). Land surface from the
   union of vector fills, else `raster.surface_from_pixels`; where the rock
   is colored above the ground and the ground is a line lettered SURFACE,
   from that line (`check._lettered_surface`), unless what was read without it
   is nearer the ground along the section's line (`_nearer_surface`); a spike or pit no ground has is
   bridged where 3DEP is nearer for it (`check._without_jumps`). The letters a
   vision model reads over each drawing (`check._own_letters`) then give a
   section whose letter didn't come from its own end labels the drawing's
   letter, a pair-lettered drawing its second letter, and a frame that holds
   more than the drawing the part between its letters (where that part
   doesn't place as a pass or a review, the whole is checked too); a scale printed for
   the sections (a note by them, "TWICE SCALE OF MAP", the one scale a sheet
   of sections prints) sets the line's length on each map plate at the scale
   that plate prints. `find_trace`: vector stroke → dark-pixel line → labels,
   length-checked against the section. A line needs both its letters: with one
   read the other is asked for close up, and a line of the section's length
   from that one letter is kept only where the ground confirms it
   (`one_letter`). Where both letters stand on the map of the drawing's own
   sheet, no other plate's map is searched, placed or not. Two different letters level
   with each other over a drawing's two ends name it, E to L (`vtrace._over_ends`). Where the sections
   of a sheet all have their letters at one share of their drawings' widths,
   that share is their scale (`_letter_scales`). A line followed through bends
   the drawing doesn't mark is tried straight too, and the ground picks. Where
   a drawing marks its bends
   (BEND IN SECTION, set sideways and read by OCR turned: `check.bend_marks`),
   its line is looked for as legs of the lengths the marks give, from its
   letters on the map (`vtrace.bent_line`), in place of a straight line or of
   a bent one less on ink; where the ground fails one bent from both its
   letters, the line found before is checked too. A section that fails along
   its line on another plate than its own is looked for on the rest too
   (`try_elsewhere` in `check._placements`), and what is found there taken
   where the ground confirms it. Unless `BSGX_WINDOW_LINES=off`, a
   section still with no line, or whose line the ground turned down, is
   offered the best three straight lines of its length that stop at both
   ends (`linefind.window_lines`: the plate's thin ink, the standard Hough
   transform once a plate, a window of the length slid along its strongest
   lines), one after another; one is taken only where the ground takes it
   as it takes a line known by its length and the vision model, reading its
   ends close up (as printed and turned so that the line runs level), finds
   the section's letter at one of them (`check._window_lettered`; method
   `line_window`). When every section of a map has been checked, those that
   still fail or have no line are looked for once more on the plates another
   section shows to lie right (`check._line_by_the_ground`): where on the map
   the ground is the section's surface (`ground.lines_like`), a straight line
   drawn along there (`linefind.line_near`), with the section's letter at
   both its ends. Where the ground is not the surface read and is another of
   the lines drawn right across the drawing, that line is the surface
   (`check._drawn_surface`, `raster.lines_across`).
   Last, a section that is no pass by its numbers alone, or whose line is
   hardly on ink, or straight where its drawing marks bends, has its printed
   line followed (`course.py`): the vision model is shown the strip of the map
   along it and says where the line begins, bends and ends, the points are
   moved onto the ink, and the line is taken where the ground is nearer it
   (`check._course`). `line_on_ink` in a record's `qa` is the share of its
   line on ink.
   A section still not placed has its drawing read again (`drawing.py`, `seen_again` in
   `check._placements`; `BSGX_SEE_AGAIN=off` skips it): the vision model is shown the page about
   the frame and says which drawings are there, where they begin and end and what letters
   they have, then the drawing by itself, in pieces, and gives its land surface, which is moved
   onto the ink, and the ticks at each end. That reading is tried on the line the section had and
   with its line looked for afresh, and the ground picks; one whose drawing has another's letter
   goes under its own. The rulers count the whole picture's pixels: their wording and the
   pictures are part of the replies' keys. A record says so in `section.seen_again`.
   A section still not placed that has a graphic scale by its drawing which is
   not its map's ("1000 0 1000 2000 FEET") is looked for again as drawn at it
   (`scalebar.py`, `by_bar` in `check._placements`), kept only on a line between
   both its letters. A line between two letters says what scale the drawing is
   at better than the bar does, and the record takes it from there.
   When none of this has placed it, a section is tried on the line
   between its printed ends where those were read by eye (`sources/line_ends.json`,
   `lineends.py`, `by_eye` in `check._placements`; method `by_eye`), through its bends where they are on file (`course_pt`): every reading
   of the letter is tried on it, and it is kept where the ground takes it. One
   whose printed line bends is not held at review on a straight one
   (`check.STRAIGHT_FOR_BENT`). A release calls it a line read by an AI assistant.
4. `georef.py`: NGMDB bounds snapped to the 7.5′ grid for quads; map-face
   corners by a cascade (geology fills → strokes → dark pixel runs →
   `raster.content_face`), all constrained by the size the map *should* be;
   bilinear page→lon/lat; NAD27→NAD83 with NADCON via pyproj. Then
   `coords.py` holds the face against the latitudes and longitudes the plate
   prints (OCR's, and the vision model's where those don't already agree with
   it), and where they outweigh what sides with it the plate is placed from
   them instead; so is one with no face (a map of an irregular area): at the
   map's scale or at another the plate prints or a standard one (a
   publication's plates are not all at its scale), and with a fit of its own
   for each section's line on a plate of two maps (method `graticule_fit`); a map printed at an angle is laid turned (`coords._turned_fit`), and labels
   of minutes alone count where one degree fits them. A plate
   with no face after that, or one that nothing printed bears out, is laid by the
   townships and sections it prints on BLM's survey grid (`landgrid.py`, kept in
   `cache/plss/`; a vision model reads the section numbers; method `land_grid`,
   lines `+map_by_land_grid`). Failing that, and for a plate none of whose sections fits, it is
   laid on the old USGS topographic map it was drawn on (`topomap.py`: SIFT features of both,
   matched; the maps' features kept in `cache/topo/`; method `topo_map`, lines `+map_by_topo`),
   and a pass that rests on flat ground alone has its map held against those first. It takes 1 to 3 GB. A section
   on a plate placed at another scale is taken only where its line there runs
   between its two letters or, read at that scale, it is drawn true (its line
   its length, its heights unexaggerated), and then takes the plate's scale.
   A plate on which fewer than half the sections fit is laid, once all have
   been checked, where the ground is the land surface of its sections
   together (`check._by_the_ground`, `ground.py`; method `ground_fit`, lines
   `+map_by_dem`): three that agree, or two clear of any other place, or one
   alone, which is then held at review (SPEC.md §10.1.1); and three that
   agree place one printed at an angle (`ground.turned_sheet`).
   A plate that did have a place is moved by up to 12 mm (25 where three sections of different letters agree and none is against it) where the ground
   says so for its sections, a folio's sheets together (`check._folio_together`), each judged by the others' shift
   (`check._moved_sheet`, `ground.shared_shift`; lines `+map_moved_by_dem`).
5. `check.py` + `dem.py`: 3DEP's elevations along the trace vs the section's
   top surface. They are read from USGS's 1/3 arc-second files, a degree square
   each, by `rasterio`; its service (`getSamples`) is asked only for points no
   file has (the sea, over the border) and while the files can't be reached.
   The record says which files, with their dates (`ground`). Verdict at the best along-line offset (≤ 60 m), by limits at the scale
   of the plate its line is on (`limits_scale`); `check.allowed` then passes what fits where it lies, lies on flat ground or is drawn a little high or low,
   and the record says which (`qa.allowed`; Blake, 2026-12-25; SPEC.md §10.3). Sections with
   no placeable trace are kept as `needs_trace`, with why in the record. A
   line with nothing for it but its length, or two letters OCR read, is kept
   only where the ground confirms it. A sheet that comes in two files is
   read from both and each section kept once, the better reading; so are
   two readings of one letter on one sheet (a record is one to a letter a
   sheet). A line on a map placed as a pass or a review is that section's:
   another of its letter, from another sheet, that finds it looks on the
   other plates. Steps 2 to 5 are `check._placements`, which gives each
   section as it is placed; steps 6 to 9 and the polygons and names are
   done after, from what it gave (`check._named_section`, `_named_strip`).
   `--saved` rests on it (`placed.py`): placing may use nothing that naming
   found, and naming takes what placing found from those steps alone.
   Labels no legend names are looked for at the start of a line anywhere in the map's text (`maptext.units_named`).
   Once a map's sections are read, names that were read in part, or with a heading, a note or a description joined to them, are
   put right by rule or read again on the printed legend (`legendnames.py`; `name_read` keeps what was read before). It is done
   then and not as the legend is read, since the names are part of what is asked about the bodies, whose kept answers go by the
   wording. Then units with a name and no age, or a period only, have the age looked up there, with what stands on both sides
   of its boxes (`legendages.py`; the record's `age_from` says where it was, `age_read` what was read before).
   A folio's sections have symbols of their own, in a second column of the legend beside them, and beds drawn as one
   (`sectionsymbols.py`; done after the ages; `combines` in a record's units says which they are of).
   What a legend says of a unit's age (its own words, the heading over it,
   its symbol's letters) is read by `ages.py`, which `release.py` and
   `publish.py` also ask for the intervals they link. Which formation in
   Macrostrat and Geolex a unit's name is, `names.py` says when a release is
   built: a change to it needs no recheck.
6. `mapmatch.py`: the map's colors along the line against the colors along
   the section's top, and where along the line they match best. Written to
   the record as `map_match`; a measurement, not a verdict.
   Before steps 6 to 9, a scan's or strip's polygons are the bodies the vision model
   traced (`bodies.of_section`, `folio.traced_strip`), their edges moved to
   where the tint changes (`_snapped`; on colored scans all the way, `_settled`) and blank sheet under the drawing left
   out (`_drawn`), and named by what it said each is where it is sure
   (`check._traced_names`); `regions.py` reads them where there is no model.
   A section whose placement fails isn't asked about. On a born-digital plate `ink.py` leaves out what the plate fills
   that is no rock: strokes, the boxes behind labels, slivers along a cut; and what another shape is painted over (`visible`), and makes one body of pieces with no line printed between them (`joined`). The vision model is still asked about every
   shape as filled, so its kept answers hold.
7. `namecheck.py`: each named polygon's color against the legend's, and the
   map's color along the line as a vote for the polygon at the surface.
   Written to the record as `name_check`; it renames nothing. Before it, as
   the polygons are named, `unitorder.py` takes away names that put a loose
   deposit of the Quaternary under older rock.
8. `classify.py` (optional): decisions asked of Cloudflare's Clef. What
   each plate is, before steps 3 and 4 look at it (no vision boxing where no
   section is drawn, no line search on what is no map); whether a frame
   found in step 3 is a section at all (dropped where it is sure it is not);
   which straight line on a map is a section's line, where step 3 found
   none (only when asked); and what kind of drawing a scanned section is; a patterned one is read by
   texture, not by its drawn lines (`regions.texture_regions`).
9. `geology.py`: the geology's grade (pass, review, fail) from the legend,
   the share of the section named with a legend unit, symbols the legend
   lacks, colors against names and how much of the line has a body. A
   section passes only if its placement (step 5) and its geology both do
   (Blake, 2026-12-12); the record keeps `qa.placement`, `qa.geology` and
   the two together as `qa.status` (SPEC.md §10.3).

## Rules

- **Access:** use only open endpoints with the honest `USER_AGENT` in
  `config.py`. NGMDB sheet downloads sit behind Cloudflare Turnstile on
  purpose; never automate past it or send a browser User-Agent. Sheets come
  from openly downloadable sources (pubs.usgs.gov, state surveys) listed in
  `sources/sheets.json`, or by hand.
- **Licenses:** record publisher and license for every sheet. USGS work is
  public domain; state surveys vary. Nothing derived from a sheet whose license
  is `unverified` gets published.
- **Spelling:** American everywhere: documents, comments, messages, what a
  release writes (Blake, 2026-12-23). Not to be changed: the prompts in
  `vision.py`, `vtrace.py`, `wordnames.py` and `classify.py`, which are part of
  their caches' keys (a letter changed asks every reading again); text compared
  with what maps print; WKT's `"metre"`; names in the code, the records and
  `sources/` (`legend_colour`, `licence`); `docs/history/` and `PLAN.md`'s
  entries up to that day.
- **Working style:** Blake drives milestone by milestone. Commit each
  finished milestone on `main` without asking (recheck clean, `PLAN.md`
  logged; a reviewer's `reviews/` files in their own commit); never
  push. Propose the next step; don't run ahead past the current milestone.
