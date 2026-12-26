# AGENTS.md

For coding agents working in this repository.

## Whose agent you are

If `git config user.name` says `blake365`, you are working for the
maintainer in their own checkout: [`CLAUDE.md`](CLAUDE.md) is your instructions, and
this file is background.

Otherwise you are working for a contributor, most likely on a fork, and this
file is your instructions. `CLAUDE.md` still describes the code, the commands
and where data lives correctly; read it. Its working style is the
maintainer's and not yours: committing to `main` without asking, the
`PLAN.md` log, and the state-by-state order of new maps.

## What to read

- [`README.md`](README.md): what the project does and how well.
- [`CLAUDE.md`](CLAUDE.md): the pipeline stage by stage, the commands, where
  data lives.
- [`LESSONS.md`](LESSONS.md): what went wrong before. Read the part about the
  code you are about to change before you change it.
- [`PLAN.md`](PLAN.md): the dated log of what was tried and measured since
  the last release; the log before it is in
  [`docs/history/`](docs/history/), a file to each release. Search both for
  the step or the map you are working on; a fix you have in mind may have
  been tried.
- [`OPEN_ISSUES.md`](OPEN_ISSUES.md): what is known to be wrong or unfinished, and
  where to begin on each.
- [`SPEC.md`](SPEC.md): the output format. A change to the format goes here
  first.
- [`FAILED_SECTIONS.md`](FAILED_SECTIONS.md),
  [`DATA_QUALITY.md`](DATA_QUALITY.md) and [`states/`](states/): the known
  failures, map by map. Most useful work starts from one of them.

## Rules

These hold for every agent, whoever it works for.

1. **Open endpoints only, honestly.** Requests go to public APIs and public
   downloads with the User-Agent in `src/bsgx/config.py`. NGMDB's sheet
   downloads sit behind a bot check on purpose: never automate past it, and
   never send a browser User-Agent. Sheets come from the addresses in
   `sources/sheets.json`.
2. **Nothing from a sheet with an unverified license leaves the machine.**
   State survey sheets (`"licence": "unverified"` in `sources/sheets.json`)
   may be fetched and checked locally to measure the method, but no crop,
   plot, polygon, record or model reply made from one goes into the
   repository, a pull request, an issue or a comment. Use USGS maps (public
   domain) for anything shown.
3. **Reviews are a person's.** Never write, edit or generate the decisions
   in `reviews/*.json`: no accepting, rejecting, naming polygons or drawing
   lines on your own judgment. A person makes them on the page `bsgx review`
   serves, under their own name (`--reviewer`). You can start the page for
   them and commit what they saved.
4. **The vision model costs the person you work for.** `check` asks it
   through `claude -p` on their Claude account. A first check of a map asks
   tens of questions and sometimes hundreds; the core set on a fresh machine
   likely a few thousand. Say so and ask before a run like that.
   `BSGX_VISION=off` asks nothing; `BSGX_VISION=cache` answers only from
   replies already cached.
5. **Data stays out of the repository.** Sheets, caches, records, plots and
   the database live in `~/bsg-cross/` (or `$BSGX_HOME`). Secrets
   (`OPENROUTER_API_KEY`, `CLOUDFLARE_API_TOKEN`) go in the environment or
   an ignored `.env`. The decision model (`classify.py`) is off without
   Cloudflare credentials; `BSGX_CLASSIFIER=cache` answers from a pack.
6. **Generated files are not edited by hand**: `CENSUS.md` and `census/`
   (`tools/census.py`), `sources/recheck_core.json` (`tools/recheck.py
   --pick-core`), `sources/inventory.json` (`bsgx fetch`).
7. **Work on a branch of your fork and open a pull request.** Never push to
   the maintainer's repository, and never rewrite published history.
8. **Don't edit pipeline code while a recheck is running.** Each map is
   checked in a new process that imports the code as it is then, so the run
   would mix two versions.
9. **`tools/games.py` is the maintainer's**: it sends rechecks to a machine of
   theirs. Run `tools/recheck.py` on yours.

## Setting up

```bash
uv sync
brew install tesseract          # or: apt install tesseract-ocr
uv run bsgx fetch --id 113783   # a map's sheets, from sources/sheets.json
uv run bsgx check --id 113783   # find, place and check its sections
```

`fetch` also takes the map's NGMDB catalog entry from
`sources/inventory.json`, so `inventory` is not needed for a map that has a
sheet. A check writes each section's record and its QA plot to
`~/bsg-cross/out/<ngmdb_id>/<sha16>/<label>.json` and `.png`: the extracted
polygons under the 3DEP ground profile. Look at the plot; the numbers alone
have passed sections that were wrong.

## Changing the pipeline

There is no test suite. A change that can move a result (what is read off
a sheet, how a section or map is placed, measured or checked, how units are
named) is measured against the ground: check the maps it is aimed at and a
set of maps that between them exercise every way the pipeline reads a plate
(the core set, `sources/recheck_core.json`: 51 maps, about 630 MB of
sheets), before and after, and look at what moved. A change that can't move
a result (documents, tools, the review page) needs none of this: check the
one map it touches, if any, by hand.

A change to the rules alone (limits, allowances, grades) needs no map checked:
`uv run python tools/rejudge.py` puts them to every record you have, in
seconds, and says what would change.

1. **Name the maps the change is aimed at**, with the sections and the
   failure, from the documents above.
2. **Fetch them and the core set.**

   ```bash
   for id in $(uv run python -c "import json; print(*[m['ngmdb_id'] for m in json.load(open('sources/recheck_core.json'))])"); do
     uv run bsgx fetch --id $id
   done
   ```

3. **Check them on the code as it is**, to have something to compare with:

   ```bash
   uv run python tools/recheck.py --core --ids <the maps aimed at>
   ```

   Its output this time is only a baseline: on a fresh machine every section
   is new. This first run is also slow (Tesseract reads scans at 300 dpi) and
   is where the model is asked the most (rule 4). Each check
   takes 1 to 5 GB of memory; `--workers 2` on a small machine.
4. **Make the change, and run the same command with the same `BSGX_VISION`.**
   It prints every section whose QA status, fit, polygons, named area, units,
   faults or offset along its line moved, and nothing for a section that
   didn't. `BSGX_VISION=off` gives a fair comparison for code that doesn't
   touch what the model reads, but leaves the model's parts unexercised
   (folio strip labels, section letters and faults on scans, some legends).
5. **Look at the plots** of the maps aimed at and of every section that
   moved. The aim is a change that fixes what it was for and moves nothing
   else; anything else that moved needs a reason, or the change needs
   another look.

Your records will not match the maintainer's everywhere: another Tesseract
reads some scans differently, and the model does not answer the same way
twice. Compare your runs with each other, not with the released data. The
maintainer rechecks the change on their own records before merging.

## The pull request

- **One change a pull request.**
- **What it does and why**: the failure it addresses, by map (NGMDB id and
  series) and section letter.
- **The evidence**: the recheck command, its output before and after, the
  `BSGX_VISION` setting, your OS and `tesseract --version`, and what the
  plots showed.
- **Documents**: when the change alters something `SPEC.md`, `CLAUDE.md`,
  `README.md` or `CONTRIBUTING.md` describes, change them in the same pull
  request. Don't edit `PLAN.md` or `LESSONS.md`: write the dated entry you
  would add, and any lesson, in the description, and the maintainer puts
  them in on merge.
- **New maps**: an entry in `sources/sheets.json` needs its publisher and
  license (USGS: `public domain (USGS)`; anything else `unverified` until
  its terms are confirmed). The maintainer adds maps a state at a time
  (`states/`, with a census only the maintainer's machine has), so open an issue before
  adding maps outside that.

## Writing

The documents and comments say what was done and what it measured, in plain
words and with numbers, and what is known to be wrong. A comment says why
the code is as it is, often with the map that made it so. Match the text
around your change, its spelling included (color, license).
