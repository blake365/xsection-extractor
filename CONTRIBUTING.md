# Contributing

The most useful help is a person's look at the sections: whether each one is
where it should be on the ground, and whether its rock units are right. The
pipeline checks every section's surface against the USGS 3DEP elevation model,
but nothing checks what is below the surface except a person. This page is
how to review sections on your own machine and send your decisions back.

If you publish geologic maps and want your sections included, left out or
credited differently, or you have found something wrong in the data,
[open an issue](https://github.com/blake365/xsection-extractor/issues)
instead.

## What you need

- git, a GitHub account, and [uv](https://docs.astral.sh/uv/) (it installs
  the right Python).
- [Tesseract](https://github.com/tesseract-ocr/tesseract) on the PATH
  (`brew install tesseract`, or `apt install tesseract-ocr`).
- The Claude Code CLI, signed in to your own Claude account: a vision model
  reads the labels OCR can't (folio strips, some legends, end letters on
  scans), and `check` asks it through `claude -p`, tens of questions a map
  and sometimes hundreds. Answers are cached, so a map costs that once.
  `BSGX_VISION=off` runs without it, and those labels go unread.

Your machine reads some sheets differently from the maintainer's (another
Tesseract, and the model doesn't answer the same way twice), so a section can
come out with a slightly different line or fit. Your corrections apply
wherever they are run; a verdict you give such a section may not count on
the maintainer's run until it is looked at again (see below).

From a release that carries a **readings pack**
(`xsection-extractor-cache-<version>.zip`; v0.1.0 does not), you can do
without Tesseract and Claude and get the maintainer's results: the pack holds
what Tesseract and the model read on every public-domain map, as the
maintainer's machine read them. (Tried field for field on two maps in a fresh
data folder on macOS; not yet on Linux or Windows, where a sheet could render
a pixel differently. Step 4 says how to tell.)

## Reviewing a map

1. **Fork the repository on GitHub and clone your fork.**

   ```bash
   git clone https://github.com/<you>/xsection-extractor
   cd xsection-extractor
   uv sync
   ```

2. **If the release has a readings pack, take it in**, and run every
   command below with `BSGX_VISION=cache` in front, which takes the model's
   answers from the pack only and asks it nothing (and `BSGX_CLASSIFIER=cache`
   too where the pack has the decision model's answers, so plates, frames
   and patterned sections are taken as they were; without it every plate is
   searched, every frame kept, and patterned sections are read as other
   black-and-white drawings):

   ```bash
   uv run python tools/caches.py import ~/Downloads/xsection-extractor-cache-<version>.zip
   ```

   The pack's `manifest.json` lists the maps in it by NGMDB id.

3. **Pick a map.** A released section's `SectionUID` is
   `ngmdb:<id>:<letter>`, so the id is the number in the middle; the
   release's `catalog.geojson` has every section, and
   [`DATA_QUALITY.md`](DATA_QUALITY.md) says which ones look weakest. Every
   map with a sheet is in [`sources/sheets.json`](sources/sheets.json).
   Sections that need review are the ones with QA status `review`; a `fail`
   or a section with no line can often be rescued by drawing its line.

4. **Download its sheet and check it.**

   ```bash
   uv run bsgx fetch --id 2349
   uv run bsgx check --id 2349
   ```

   `fetch` downloads the map's sheets from the publisher and takes its NGMDB
   catalogue entry from `sources/inventory.json`. Sheets, caches and results
   go to `~/bsg-cross/` (set `BSGX_HOME` to put them elsewhere), outside the
   repository. With a pack and
   `BSGX_VISION=cache`, a `check` that ends by saying some questions were not
   in the cache has read the map differently from the maintainer's run in
   those places: the map is not in the pack, or the pack is older than your
   code.

5. **Review.**

   ```bash
   uv run bsgx review --reviewer <your GitHub handle>
   ```

   A page opens on `127.0.0.1:8765` with every section you have checked.
   For each one you can:

   - **accept** it (the line is in the right place and the heights are
     right), **reject** it (it can't be fixed, or it is not a section), or
     leave the verdict open, with a note saying why;
   - **draw its line** on the map where it is printed, and **shift or
     rescale its heights** where the sea level or the vertical scale was
     read wrong; the 3DEP check reruns as you go;
   - give a **separate verdict on its geology**, the unit polygons laid over
     the printed drawing (a section passes only if its geology does, and
     your verdict takes the place of the machine's grade); **name a polygon** with its map symbol, or strike
     one that is not rock; on a framed section (not yet a folio strip),
     **draw a missed contact or fault**, delete or move a line, or say
     whether a line is a fault;
   - **correct the map's legend**, or **place a map by hand** that the
     pipeline could not place.

   Saving a correction reruns the check for that section, in the terminal
   the page runs in. With `BSGX_VISION=cache`, a correction that leads to a
   question the pack has no answer for leaves that answer missing, and the
   terminal says so; run without it to let the model be asked.

6. **Send your decisions.** They are in `reviews/<ngmdb_id>.json`, a file to
   each map, each decision with your handle (`by`) and the date. Nothing
   else in the repository changes when you review.

   ```bash
   git switch -c review-2349
   git add reviews/
   git commit -m "Review: Pisgah folio (2349)"
   git push -u origin review-2349
   ```

   Then open a pull request. A pull request a map, or a few maps, is easiest
   to merge.

## What happens to your decisions

Your corrections (lines, heights, names, drawn lines, legend fixes, map
placements) are inputs to the pipeline: every later run applies them. A
verdict is tied to the numbers it was given on, and stops counting if a
later run moves the section's line more than a millimetre of map or changes
its fit by more than 15%; the page then asks for another look. An accepted
section shows as `ReviewStatus` `accepted` in the data release, and a
rejected one is left out of it.

## Changing the code

[`CLAUDE.md`](CLAUDE.md) describes the code; [`PLAN.md`](PLAN.md) is the
log of what was tried, and [`docs/history/`](docs/history/) its earlier
parts. There is no test suite: a change is checked by
rechecking maps before and after it and looking at what moved.
[`AGENTS.md`](AGENTS.md) has the steps, the rules every change keeps, and
what a pull request should carry; it is written for coding agents and reads
as well for people. Open an issue before a large change.
