# xsection-extractor

> **Alpha.** This is an early version of both the code and the data. Some
> sections are misplaced or misread, and the format can still change.
> [`DATA_QUALITY.md`](DATA_QUALITY.md) lists what is known to be wrong.
> Don't rely on it for decisions about land, water or safety.

Geologic maps are published with cross sections drawn in the margin: a slice
through the ground along a line on the map, showing which rock unit lies where
at depth. More than nine thousand maps of the United States carry them and, as far as
we could find, nobody serves them as data. They exist only as drawings on PDFs.

This project reads those drawings. For each section it tries to figure out:

- where the section's line runs on the ground;
- its vertical scale and where sea level is;
- the rock units as polygons in distance along the line and elevation, each
  with the map's own symbol, name, age and description;
- the faults and contacts between them.

It then checks its own work against the ground surface. A section that has been placed and scaled
correctly must match the USGS 3DEP elevation model along its line. 

The output is open data in open formats (GeoPackage, GeoJSON, JSON, PNG),
aligned with the USGS Geologic Map Schema (GeMS). [`SPEC.md`](SPEC.md) is the
format.

The code is the `bsgx` package. It is being built for
Backseat Geologist, but can have many more applications.

## Get the data

The data is attached to the newest
[release](https://github.com/blake365/xsection-extractor/releases) as a zip. v0.6.4 holds 3,331 sections from 1,084 USGS maps in 45 states:
301 MB of data. The images (two files of 1.2 GB each) are attached to v0.6.0. The few that changed since are in the data's zip, and its README says how
to put them together. The files of the releases before 0.6.0 had known errors and were withdrawn. There is one folder per source map:

```
catalog.geojson               every section's line on the ground, with its QA status
manifest.json                 what the release holds and what was held out, and why
ngmdb-<id>/ngmdb-<id>.gpkg    the map's sections as a GeoPackage (GeMS-aligned)
ngmdb-<id>/sections/*.json    one JSON record per section, the same content
ngmdb-<id>/images/*.png       each section as printed, straightened, with a world file (the images' files)
```

To look at a map's sections, drag its GeoPackage into [QGIS](https://qgis.org): the layers `CSAMapUnitPolys` and
`CSAContactsAndFaults` are section A–A′, and open in the map's own colors with its symbols. Each section has a frame of
its own (meters along its line, meters up), so use *Zoom to Layer* to find it.

Unit polygons are in meters along the section's line and meters of
elevation; the line itself is in longitude and latitude. Every section
carries a `Credit` line for its source map, to be shown wherever the section
is. The format is a draft (`xsection/1.0-draft.2`) and section letters within
a GeoPackage can change between releases, so join on `SectionUID`. Where
two sections of one map share a letter (plates each lettered from A), their
identifiers carry the plate (`ngmdb:20901:B.p2`).
[`DATA_QUALITY.md`](DATA_QUALITY.md) lists what is known to be wrong with
the data.

## Examples

Each pair is the section as printed and the section drawn from its released
record: each polygon in its unit's color in the map's legend and labeled with the
map's own symbol, faults as heavy lines, the 3DEP ground surface (black line)
over the top, at the vertical exaggeration printed on the map, and the units'
names from the map's legend below. Lay the labels beside the print's. The
files are in [`examples/`](examples/), with each section's full JSON record.
All three maps are USGS publications in the public domain.

### A born-digital map (2012)

Section C–C′ of the Fish Creek Reservoir quadrangle, Blaine County, Idaho
(USGS SIM-3191, 1:24,000), from the run over every Idaho map with an open
plate. The plate is vector artwork, so the polygons are the publisher's own
and each is named by matching its fill to the legend's swatch: 15 units, all
of them named, and 13 faults. Fit to 3DEP: RMSE 20 m over 12 km.

![Fish Creek Reservoir C–C′ as printed](examples/fish-creek-C-printed.png)
![Fish Creek Reservoir C–C′ as extracted](examples/fish-creek-C-extracted.png)

### A scanned map (1982)

Section A–A′ of the North and South Moccasin Mountains, Fergus County, Montana
(USGS I-1362, 1:24,000), from the Montana run. The plate is a scan: a vision model
outlined each body of rock and read its symbol, and the outlines were moved to
where the printed tint changes. The syenite porphyry (Ts), the band of intrusive
breccia (Tib) that cuts it, the folded beds to the west and tilted beds to the
east, Devonian to Cretaceous, and the Cambrian beds and older schist under them all come through under their own names. RMSE 11 m over 10 km.

What to look for: the edges of some thin beds are ragged, where the scan's tints are hard
to tell apart. An earlier release named the large khaki body at the right end, the Colorado shale (Kcl), landslide
deposits (Qls) after a label standing over it, and v0.5.0 stopped the whole section 1,100 m above the drawing's base. The 3DEP check can't see such a
mistake, since the surface is right; only a person comparing the two can. That is what
review is for ([`CONTRIBUTING.md`](CONTRIBUTING.md)).

![Moccasin Mountains A–A′ as printed](examples/moccasin-A-printed.png)
![Moccasin Mountains A–A′ as extracted](examples/moccasin-A-extracted.png)

### A folio (1907)

A structure section of the Pisgah folio, North Carolina and South Carolina
(Geologic Atlas of the United States, Folio 147, 1:125,000). Folio sections
are printed as strips lying along their own line on the map, with no frame
and no scale; a vision model outlines the bodies and reads their labels. Carolina gneiss,
Whiteside granite and Henderson granite where the strip has them. Printed
at true scale, 61 km long; correlation with 3DEP 0.994.

![Pisgah folio section as printed](examples/pisgah-S3-printed.png)
![Pisgah folio section as extracted](examples/pisgah-S3-extracted.png)

## How well it works

Measured on six sets of maps the pipeline was not built on (Moab, Death
Valley, New Jersey and New York, the Great Smoky Mountains, the Missouri
Ozarks, Leadville), whose 220 printed sections were counted by eye:

| | v0.2.0 | v0.4.0 | v0.5.0 | v0.6.4 | Share of printed |
|---|---|---|---|---|---|
| Printed on the maps | 220 | 220 | 220 | 220 | |
| Drawing found and read | 188 | 205 | 203 | 203 | 92% |
| Placed on the ground and checked: pass or review | 131 | 167 | 183 | 183 | 83% |
| Placed true to the ground (placement passes) | 63 | 130 | 145 | 146 | 66% |
| Pass: placement and geology | 38 | 120 | 137 | 140 | 64% |

The sets were frozen before their first runs, and those results are kept in
[`docs/baselines/`](docs/baselines/). They have been worked on since, so these numbers say
how far the work has come on them, not what to expect of a map it has never seen. Of the
4,199 sections on record from the 1,370 maps run so far, 2,289 pass (55%) and 1,153 are for review; 341 more that can't be placed or show water are set aside.

A section's placement passes when its surface matches 3DEP closely, and
needs review when it matches well enough to be worth a person's look. A section passes only
if its geology passes too: a legend read, at least three quarters of the section named with
its units, and no colors that contradict the names ([`SPEC.md`](SPEC.md) §10.3). A pass does not say
that every name is right: on 40 sections worked out by eye, 90% of the area was under its own unit and
5% under a wrong one. [`DATA_QUALITY.md`](DATA_QUALITY.md) says what else to know, and
[`FAILED_SECTIONS.md`](FAILED_SECTIONS.md) and [`NO_LINES.md`](NO_LINES.md) why the rest is not here.
We would rather publish these numbers than a demo that hides them.

The current release holds 3,331 sections from 1,084 USGS maps (2,299 pass,
1,032 review; v0.5.0 held 3,037, 1,975 of them passes). Another 34 from state
survey maps are extracted and held back (see below), and 32 are held out because
they are known to be wrong, most of them for lying in the wrong place.

## What is out there

[`CENSUS.md`](CENSUS.md) counts every map in the National Geologic Map Database's MapView
catalog that carries a cross section, by state, publisher and series:
9,454 maps at 1:250,000 or more detailed, 3,787 of them from the USGS and
5,519 from state surveys. [`census/`](census/) has a worklist for each state, one row
per map.

For 1,614 of the USGS maps the USGS Publications Warehouse lists a plate as
an open file, and the worklists give its address. 1,370 maps have been run so
far, among them every such map of 46 states and the District of Columbia: California, Colorado, Washington, Oregon, Idaho, Montana,
Wyoming, Nevada, Utah, Arizona, the Dakotas, Nebraska, Minnesota, Wisconsin, Michigan,
Illinois, Indiana, Ohio, Pennsylvania, Virginia, Maryland, West Virginia, Kentucky, Tennessee, the Carolinas, Georgia, Alabama, Florida,
Mississippi, Texas, Oklahoma, Arkansas, Louisiana, Missouri, Kansas, New Mexico, New Jersey, New York and New England, a state at a time and newest first
([`states/`](states/)). Alaska, Hawaii and the territories are left. Most of the
rest of the USGS maps are quadrangle maps whose full scan is behind a
download form at NGMDB, which this project does not automate.

## Sources, access and licenses

The rules this project keeps:

- **Open endpoints, honestly.** Every request goes to a public API or a
  public download, with a User-Agent that says what we are. NGMDB's own sheet
  downloads sit behind a bot check; we do not automate past it.
- **Every sheet has a recorded publisher and license**
  ([`sources/sheets.json`](sources/sheets.json)). USGS work is in the public domain. State surveys'
  terms vary.
- **Nothing is released from a sheet whose license we have not verified.**
  Maps from three state surveys are in the test sets because they are the
  best modern maps of those areas. Their sections are extracted on our own
  machine to measure the method, and are held out of every release until the
  survey's terms are confirmed.
- **Credit stays attached.** Each released section carries the full citation
  of its source map, the file's hash, and the unit names and descriptions in
  the authors' own words.

If you publish geologic maps and would like your cross sections included,
left out, or credited differently, please
[open an issue](https://github.com/blake365/xsection-extractor/issues).

## How it works

1. **Inventory.** NGMDB lists the maps in an area and what each sheet holds.
2. **Plates.** The plate pages of each PDF are found and classed as vector,
   scan or mixed. Scans are read with Tesseract.
3. **Sections.** A section is a pair of end labels (A, A′) with an elevation
   axis between them. Its land surface comes from the vector fills, or from
   the pixels.
4. **Georeference.** The map's corners are found from its neatline and its
   known size, or the plate is fitted to its latitude and longitude labels.
   The section's line is then traced on the map between its end labels.
5. **Check.** 3DEP elevations along the line are compared with the section's
   top edge. Two more checks come from the sheet itself and are recorded
   with each section: the map's colors along the line against the colors
   along the section's top, and each unit name against the legend's color
   for it.
6. **Units.** Polygons are matched to the map's legend by color and label,
   and the legend's names are linked to Macrostrat, Geolex and the ICS time
   scale.
7. **Review.** `bsgx review` is a local page where a person accepts or
   rejects a section, draws a line the pipeline could not find, or corrects a
   misread height, with the check rerun as they go. It shows the unit
   polygons over the printed drawing, takes a separate verdict on them, and
   lets a person name a polygon or strike one that is not rock. Decisions are
   kept in the repository, a file to each map (`reviews/`), each with who
   made it.

Some small labels (folio legends, end letters on old scans) are read by a
vision model. On scans, line drawings and folio strips it also outlines the
bodies of rock and says which unit each one is; on born-digital plates, whose
shapes are exact, it only names them. Its answers are cached, and anything it reads is still subject
to the 3DEP check.

## Running it

Needs Python 3.11 or later, [uv](https://docs.astral.sh/uv/) and
[Tesseract](https://github.com/tesseract-ocr/tesseract) on the PATH.

The vision model is reached through the Claude Code CLI by default
(`claude -p`, on your own account). Set `BSGX_VISION=openrouter` and
`OPENROUTER_API_KEY` to use a model on OpenRouter instead
(`BSGX_VISION_MODEL` picks it), or `BSGX_VISION=off` to run without one, in
which case what only the model reads (folio strip labels, some legends and
end letters on scans) is missed, and polygons are read by color alone. `BSGX_VISION=cache` uses only the replies
already cached, such as those in a release's readings pack, and asks nothing.

Optionally, a decision model (Cloudflare's Clef) sorts a publication's
plates (maps, sheets of sections, columns and logs, plans), so that the
vision model isn't asked about plates with nothing to find; checks that
each frame found as a section is one, and not a piece of the map face or a
scale bar; and recognizes black-and-white sections whose units are told
apart by fill patterns, which are then read by their patterns: set `CLOUDFLARE_ACCOUNT_ID`
and `CLOUDFLARE_API_TOKEN` (a token with Workers AI permission),
`BSGX_CLASSIFIER_MODEL` to choose the model (default `clef-2`), and
`BSGX_CLASSIFIER_USES` to choose its questions (`plates`, `sections`,
`drawing`, and `lines`, which picks a section's line among the straight
lines of its length and is asked only when named; default the first
three). Without them, or with
`BSGX_CLASSIFIER=off`, every plate is searched, every frame is kept and
patterned sections are read as other black-and-white drawings are.

```bash
uv sync
uv run bsgx --help

uv run bsgx inventory --area glenwood   # maps in an area (areas/*.json)
uv run bsgx fetch --id 113783           # download a sheet listed in sources/sheets.json
uv run bsgx check --id 113783           # find, place and check its sections
uv run bsgx status --area adirondack    # every section and its QA status
uv run bsgx release                     # build the open data release
uv run bsgx review                      # the review page, on 127.0.0.1:8765
```

Data (downloaded sheets, caches, outputs) lives in `~/bsg-cross/` (or
`$BSGX_HOME`), outside the repository. [`CLAUDE.md`](CLAUDE.md) describes the
code's layout; [`AGENTS.md`](AGENTS.md) is for coding agents working on a
fork; [`PLAN.md`](PLAN.md) is the running log of what was tried and
what happened (since the last release; earlier parts are in
[`docs/history/`](docs/history/)); [`LESSONS.md`](LESSONS.md) is what went
wrong along the way.

## Contributing

Reviewing sections is the most useful help: whether each one is in the
right place, and whether its rock units are right. You check a map on your
own machine, decide on its sections on the review page, and send the
decisions (`reviews/`) as a pull request. [`CONTRIBUTING.md`](CONTRIBUTING.md)
has the steps. Each release carries a pack of what OCR and the vision
model read on the public-domain maps, so that a map checks on your machine
as it does here without Tesseract or a Claude account.

## License

Code: MIT ([`LICENSE`](LICENSE)). Released data: CC-BY 4.0, with each
section's credit line. Source maps keep their publishers' terms. To cite the
project, see [`CITATION.cff`](CITATION.cff).
