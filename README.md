# xsection-extractor

Geologic maps are published with cross sections drawn in the margin: a slice
through the ground along a line on the map, showing which rock unit lies where
at depth. More than nine thousand maps of the United States carry them and, as far as
we could find, nobody serves them as data. They exist only as drawings on PDFs.

This project reads those drawings. For each section it works out:

- where the section's line runs on the ground;
- its vertical scale and where sea level is;
- the rock units as polygons in distance along the line and elevation, each
  with the map's own symbol, name, age and description;
- the faults and contacts between them.

It then checks its own work against the ground. The top edge of a cross
section is the land surface, so a section that has been placed and scaled
correctly must match the USGS 3DEP elevation model along its line. A section
that does not match is not released.

The output is open data in open formats (GeoPackage, GeoJSON, JSON, PNG),
aligned with the USGS Geologic Map Schema (GeMS). `SPEC.md` is the format.

The code is the `bsgx` package. It was built for
Backseat Geologist, an app that tells travellers about the geology they
are passing, which wants to show what is under the road.

## Examples

Each pair is the section as printed and the section as extracted, drawn under
the 3DEP ground profile (black line). The files are in `examples/`, with each
section's full JSON record. All three maps are USGS publications in the public
domain.

### A born-digital map (2022)

Section A–A′ of the Crown Point quadrangle, New York and Vermont
(USGS SIM 3491, 1:24,000). The plate is vector artwork, so the polygons are
the publisher's own. The drawing shows rock "projected in the air" above the
land surface; the extraction keeps what is below it. Fit to 3DEP: RMSE 2 m
over 10 km.

![Crown Point A–A′ as printed](examples/crown-point-A-printed.png)
![Crown Point A–A′ as extracted](examples/crown-point-A-extracted.png)

### A scanned colour map (1991)

Section D–D′ of the northwestern Uncompahgre uplift, Colorado
(USGS I-2088, 1:24,000). The plate is a scan, so the shapes are taken
from the drawn lines and joined by colour; the faults that cut the basement
are kept as lines, not as polygon edges. RMSE 14 m.

![Uncompahgre D–D′ as printed](examples/uncompahgre-D-printed.png)
![Uncompahgre D–D′ as extracted](examples/uncompahgre-D-extracted.png)

### A folio (1907)

A structure section of the Pisgah folio, North Carolina and South Carolina
(Geologic Atlas of the United States, Folio 147, 1:125,000). Folio sections
are printed as strips lying along their own line on the map, with no frame
and no scale; the unit labels are read by a vision model. 61 km long,
correlation with 3DEP 0.993.

![Pisgah folio section as printed](examples/pisgah-S3-printed.png)
![Pisgah folio section as extracted](examples/pisgah-S3-extracted.png)

## How well it works

Measured on six sets of maps the pipeline was not built on (Moab, Death
Valley, New Jersey and New York, the Great Smoky Mountains, the Missouri
Ozarks, Leadville), each frozen before its first run. The first four have
been worked on since; the last two have had their first fixes
(`OZARKS_LEADVILLE_BASELINE.md` keeps the first-run numbers):

| | Sections | Share of printed |
|---|---|---|
| Printed on the maps, counted by eye | 220 | |
| Drawing found and read | 188 | 85% |
| Placed on the ground and checked: pass or review | 126 | 57% |
| Pass | 62 | 28% |

"Pass" means the section's surface matches 3DEP closely. "Review" means it
matches well enough to be worth a person's look. Born-digital maps do much
better than these averages and old scans worse. The baseline documents
(`MOAB_BASELINE.md` and the others) list every section and why each failure
failed; `FAILED_SECTIONS.md` and `DATA_QUALITY.md` keep the current account.
We would rather publish these numbers than a demo that hides them.

The current release holds 221 sections from 94 USGS maps (126 pass, 95
review). Another 29 from state survey maps are extracted and held back (see
below).

## What is out there

`CENSUS.md` counts every map in the National Geologic Map Database's MapView
catalogue that carries a cross section, by state, publisher and series:
9,454 maps at 1:250,000 or more detailed, 3,787 of them from the USGS and
5,519 from state surveys. `census/` has a worklist for each state, one row
per map.

For 1,614 of the USGS maps the USGS Publications Warehouse lists a plate as
an open file, and the worklists give its address. 219 maps have been run so
far, Washington's 73 and Idaho's 58 among them (`states/WA.md`, `states/ID.md`). Most of the rest of the USGS maps are quadrangle maps whose full scan
is behind a download form at NGMDB, which this project does not automate.

## Sources, access and licences

The rules this project keeps:

- **Open endpoints, honestly.** Every request goes to a public API or a
  public download, with a User-Agent that says what we are. NGMDB's own sheet
  downloads sit behind a bot check; we do not automate past it.
- **Every sheet has a recorded publisher and licence**
  (`sources/sheets.json`). USGS work is in the public domain. State surveys'
  terms vary.
- **Nothing is released from a sheet whose licence we have not verified.**
  Maps from three state surveys are in the test sets because they are the
  best modern maps of those areas. Their sections are extracted on our own
  machine to measure the method, and are held out of every release until the
  survey's terms are confirmed.
- **Credit stays attached.** Each released section carries the full citation
  of its source map, the file's hash, and the unit names and descriptions in
  the authors' own words.

If you publish geologic maps and would like your cross sections included,
left out, or credited differently, please open an issue.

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
   with each section: the map's colours along the line against the colours
   along the section's top, and each unit name against the legend's colour
   for it.
6. **Units.** Polygons are matched to the map's legend by colour and label,
   and the legend's names are linked to Macrostrat, Geolex and the ICS time
   scale.
7. **Review.** `bsgx review` is a local page where a person accepts or
   rejects a section, draws a line the pipeline could not find, or corrects a
   misread height, with the check rerun as they go. It shows the unit
   polygons over the printed drawing, takes a separate verdict on them, and
   lets a person name a polygon or strike one that is not rock.

Some small labels (folio legends, end letters on old scans) are read by a
vision model. Its answers are cached, and anything it reads is still subject
to the 3DEP check.

## Running it

Needs Python 3.11 or later, [uv](https://docs.astral.sh/uv/) and Tesseract.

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

Data (downloaded sheets, caches, outputs) lives in `~/bsg-cross/`, outside the
repository. `CLAUDE.md` describes the code's layout; `PLAN.md` is the running
log of what was tried and what happened; `LESSONS.md` is what went wrong along
the way.

## Licence

Code: MIT (`LICENSE`). Released data: CC-BY 4.0, with each section's credit
line. Source maps keep their publishers' terms.
