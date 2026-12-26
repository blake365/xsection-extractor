# Placing the maps we can't place

A section is only as good as the place of the map its line is drawn on. Where
a plate prints no neatline or coordinates we can use, or is read at the wrong
scale, its sections fail or get no line. This file is the plan for those maps:
what others have already placed, what is open to work from, in what order to
try it, and how to tell that it worked. The first two ways are built: townships and
sections (2026-12-25) and old topographic maps (2026-12-26). MapView is not.
It began with Blake's question whether the national map system had not placed
these maps already.

## How many

338 sections on 126 maps fail or have no line because their map isn't placed,
is placed wrong, or is read at a scale not its own. `sources/unplaced.json`
lists them, from `sources/no_lines.json` and `sources/fails.json`, less those that
have a pass or a review since. The counts are from before the fixes of 2026-12-25
(`HELD_SECTIONS.md`): count again before starting, for some will have gone.

By the best thing the map prints to place it by (`place_by`):

| Clue | Sections | Maps | In MapView | Way to place it |
|---|---|---|---|---|
| latitude and longitude | 137 | 73 | 70 | read them better (`coords.py`); 55 of these are a section drawn at another scale than the map |
| townships and sections | 69 | 25 | 17 | the federal survey grid (1) |
| a mine's own grid | 55 | 17 | 11 | the ground, where its sections agree (`SPEC.md` §10.1.1) |
| streams, roads, contours | 38 | 11 | 5 | old topographic maps (2) |
| a section or quarter corner, tied in words | 16 | 6 | 3 | the federal survey grid (1) |
| nothing | 13 | 6 | 4 | old topographic maps (2) |
| a state or UTM grid | 4 | 2 | 3 | its numbers, as latitude and longitude are read |
| not looked at | 6 | 5 | 3 | |

## What there is to work from

**NGMDB's MapView** lays more than 19,000 published geologic maps on a base
map, so somebody has placed them. NGMDB's catalog row says of a publication how
many of its sheets are there (`mv`). 469 of the 755 maps we have checked have some,
and so do 116 of the 338 sections: 62 (29 maps) with every map sheet of their
publication, 54 (23 maps) with only some, and which ones isn't said. Most mine
plans are not there (44 of 55 sections). On 2026-12-25 MapView was down ("we must
rebuild and stabilize our servers") and its map service refused, so how one map
can be got from it, how exactly it is placed and what may be reused are not known.
No download of the placed files was found.

**USGS's historical topographic maps**: every edition of every USGS quadrangle,
scanned and placed, public domain. The National Map lists those over an area
(`tnmaccess.nationalmap.gov/api/v1/products`, dataset `Historical Topographic
Maps`, a `bbox`): 136 over Bulletin 863's bounds. The files are GeoTIFFs with
overviews, read in place by `rasterio` like the elevation files, each with its
datum (the one opened: NAD27). A geologic map of any age was usually
drawn on the topographic map in print, so the two share streams, roads and
contours line for line.

**BLM's survey grid** (PLSS, CadNSDI): the township and section corners of the
states surveyed so, public.
`gis.blm.gov/arcgis/rest/services/Cadastral/BLM_Natl_PLSS_CadNSDI/MapServer`,
layer 1 the townships and 2 the sections, each a polygon in any datum asked for.
A section is found by name: `UT260230S0210E0` is Utah, meridian 26 (Salt Lake),
T. 23 S., R. 21 E. The thirteen colonies, Kentucky, Tennessee, Texas and a few
other states were not surveyed so.

## What to do, in order

1. **Townships and sections: BUILT** (`landgrid.py`, `check._by_land_grid`, SPEC.md §10.1.4; score a
   change with `tools/landgrid_benchmark.py --seen`). It has placed 18 maps, whose sections stand at 18 passes, 28
   reviews and 23 fails. What it does differs from the plan below in one thing: it
   does not look for crossings of ruled lines, but for each mile of BLM's lines beside where it should be.
   Not placed yet, of the maps this was for:
   - **PP 216's detail maps** (plates 11 and 12; eight labels each and no section numbers: too few to say which mile), and its plate 1 (1:250,000).
   - **PP 407** (1:7,200, sections cut into lots), **PP 1166** and **PP 526-A** (plans of a few sections), **WSP 1610-C** (damsites, their section
     only in the title), **Bulletin 1021-I** (Devils Tower, 1:4,800). They need the few sections they show read as a drawing, or by hand.
   - **Bulletin 1133-B**: all 76 section numbers agree, and its lines are not where BLM's are. Not looked into.
   - **WSP 1298** and **OF-75-625**: labels of several maps on one plate, or misread.
   - Fails on maps placed right are drawings misread, most: WSP 1410's L to R read some 1,000 ft off in height.

   As planned: 85 sections with those tied to a corner, and the
   surest of the new ways, for the grid is numbers: it says where it is.
   - Read the townships and ranges in the map's margins, and the section numbers,
     as latitudes are read (OCR, then the vision model). The meridian is the one the catalog's bounds
     lie in.
   - Find the ruled section lines on the plate, and take their crossings as points
     whose place BLM's corners give.
   - Fit the page to them as `coords.fit` does to a graticule, scale left free (it
     settles a section drawn at another scale too), with the points that don't agree thrown out.
   - Expect the printed grid to be some meters off the survey's: base maps drew
     it from what surveys they had, and sections are not square. The corners are to
     be used as BLM has them, not as a regular grid.
   - Start with WSP 1410 (14 sections), PP 407 (6), OF-84-792 (4) and WSP 1589 (4).
     Bulletin 1044's (6) is a magnetic map at 1:7,200 taken for the quadrangle.
2. **Old topographic maps: BUILT** (`topomap.py`, `check._by_topo`, SPEC.md §10.1.5; score a change with
   `tools/topomap_benchmark.py`). The catalog is one file of all 186,058 scans, with the bounds, scale, date and address of each. It
   differs from the plan below in that nothing coarse comes first: small marks (SIFT) are matched outright, and scale and turn come out of
   that. What was learned from asking it of many plates (2026-12-26):
   - **Most failing plates it can speak for are in the right place.** Of 131 plates with failing sections and no pass, it could judge 50: 33 lie right, 12 were 2.5 to 7 mm
     off, and 5 far off. What fails on the 33 is the line or the drawing, not the map.
   - **67 it could not tell**: geology printed too heavily over the base, plans with a base of their own, or no edition at a scale near theirs. 14 were too large for the memory allowed (3 GB a plate).
   - **The passes on flat ground hold up**: 104 sections on 78 plates lie a median of 0.8 mm from where it puts them.
   - Folio strips are laid by a way of their own (`check._folio_strips`) and don't ask it yet. Three are off by it: Folio 164 S2 and S3 (14 mm) and Folio 161 S5 (6 mm), all reviews.
   - Not tried: asking it of the passes and reviews that rest on nothing doubtful, to place them more exactly.

   As planned: for the 51 with streams and contours alone or
   nothing, and a check on everything else.
   - Take the editions in print when the map was made, nearest its scale, over the
     catalog's bounds.
   - Match dark and blue linework, not color: the geology covers the base's tints.
     Coarse place first (correlation at the two known scales), then points
     matched near it and one affine fit.
   - Large plans (1:12,000 and up) were seldom drawn on a published map: expect
     little of those.
   - Start with Bulletin 1126 (4), Bulletin 1192 (3) and PP 297-D (4), at 1:24,000.
3. **MapView**, once it is up again. Look by hand at a few of the 29 maps it has
   in full (`mapview` 1 or more in `sources/unplaced.json` and no fewer than
   `map_sheets`). If its picture of one map can be had by an open service, our
   plate is the same drawing and matches it exactly. If not, ask NGMDB for the
   placing of those maps; a list of them is a small thing to ask for.
4. **Latitude and longitude** are printed on 137, the most of all, and are a
   matter of reading the sheet: `NO_LINES.md` and `FAILED_SECTIONS.md` say what stops each. The topographic
   maps and BLM's grid can say which reading is right.

## How to tell that it works

- Try each way first on maps we already place well (a pass on a neatline or
  graticule) and that print a township grid or lie on a USGS base: place them
  without their coordinates and measure how far off the corners are, in mm of
  map. A way is ready when nearly all are within the 2.5 mm a pass allows, and
  when it says so itself where one is not.
- 3DEP stays the judge. A map placed a new way is taken only where its sections
  fit the ground, by the limits of any other, and one placed by a grid or a base
  map owes the ground nothing: its passes are not circular as those of
  §10.1.1 are.
- Two ways that agree on a map are worth more than either's own fit.

## When it is built

- `SPEC.md` first: a `GeoreferenceMethod` for each way (§10.1), and the
  topographic map or BLM's grid, with its date, in `DataSources`.
- Keep `mv` for every map. `tools/state.py` and the census drop it; only the
  first maps have it in the database (`in_mosaic`). `sources/unplaced.json` has
  it for these, from NGMDB's cached rows.
- Keep what is fetched under `cache/`, asked once, with the honest user agent. Nothing
  past Turnstile (`CLAUDE.md`, Access).
