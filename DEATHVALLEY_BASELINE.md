# Death Valley held-out baseline

The second run on maps the pipeline was never tuned on: USGS maps around
Death Valley and the Amargosa (`areas/deathvalley.json`, sources frozen in
commit a8eeceb before anything was downloaded), run once with the code at
that commit on 2026-12-07, before any change for them. Moab, the first
held-out set, has been tuned on since (MOAB_BASELINE.md). Later fixes are
scored against this.

## How the set was chosen

Seven areas in California and New York were surveyed through NGMDB for maps
with cross sections (distinct maps, newest edition of each):

| Area | With sections | USGS | State | Other |
|---|---|---|---|---|
| Death Valley and the Amargosa | 22 | 19 | 3 | 0 |
| Santa Monica Mts to San Gabriel front | 33 | 10 | 9 | 14 |
| East Bay, Diablo Range | 11 | 5 | 6 | 0 |
| Yosemite, Tioga Road | 4 | 2 | 2 | 0 |
| Hudson Highlands, lower Hudson | 15 | 6 | 5 | 4 |
| Hudson Valley, Catskill front | 11 | 4 | 3 | 4 |
| Adirondack High Peaks | 10 | 3 | 6 | 1 |

Death Valley has the most USGS (public domain) maps with sections. Of its 20
USGS sheets, 11 have a file on pubs.usgs.gov and were frozen as sources.
Eight have none (MF-177, MF-239, I-782, I-1361, I-1519, I-1767, I-2046,
I-2305: only behind NGMDB's download form) and I-2755 is published as GIS
files only.

## What the sources turned out to be

Four of the eleven are not maps. The Publications Warehouse "document" of
GQ-157, GQ-439, GQ-883 and GQ-1532 is a 30-70 KB scan of the map's envelope,
one or two pages 9 x 12 in. They yield no sections, correctly, and are not a
test. Check a source's page size before freezing it next time.

That leaves seven maps with real plates, 28 printed sections (counted by eye
from the plates before the run):

| Map | Kind | Printed |
|---|---|---|
| PP 413 Funeral Peak quadrangle (1963) | colour scan, 1:62,500 (15' quad); plate 2 a large-scale map of one area | 5 |
| OF-64-108 Furnace Creek borate area (1964) | faint line print on yellowed paper, 49 x 44 in; the map is a diagonal strip | 5 |
| PP 454-J Bullfrog quadrangle (1964) | colour scan, 1:48,000, ten plates: the quadrangle, a caldera map, columns, mine plans | 4 |
| Bulletin 1181-L Ash Meadows quadrangle (1965) | colour scan, 1:62,500 (15' quad) | 5 |
| OF-90-25 Bare Mountain (1990) | line drawing, 1:24,000, an irregular area | 2 |
| I-2201 Bare Mountain (1992) | colour scan, 1:24,000, the same area | 2 |
| SIM-3151 southern Funeral Mountains (2012) | born-digital, 1:50,000 | 5 |

PP 454-J's plate 9 also has sections of a mine, on no map; they aren't
counted.

## Result

| | Sections |
|---|---|
| Printed on the 7 maps | 28 |
| Found as sections | 13 |
| Pass | 0 |
| Review | 3 |
| Fail | 5 |
| Needs trace | 5 |

**No pass and 3 reviews out of 28 printed sections.** The first Moab run gave
1 pass and 1 review of 33; on the maps tuned since, the same code gives 32
pass and 16 review of 59. Tuning on two areas and one held-out set did not
make the third area work.

## Per map

| Map | Printed | Found | Outcome |
|---|---|---|---|
| PP 413 | 5 | A, C, D | A review (r 0.862 at +580 m; its trace is 18% shorter than the section); C, D no line found; B and plate 2's section not found |
| OF-64-108 | 5 | A | no map face around its line; four not found |
| PP 454-J | 4 | A, B (plate 1), A (plate 4) | both A fail (r 0.24 and 0.67, 700-1,200 ft high, at the -800 m search limit); B no map face. Plate 1's C was read as a second "A" and its record overwritten |
| Bulletin 1181-L | 5 | A | review (r 0.908 at +230 m, limit ±156); four not found |
| OF-90-25 | 2 | A, B | both fail (r 0.55, 0.61; A's surface 1,750 ft high; B's trace a sixth of its section's length) |
| I-2201 | 2 | B | no map face around its line; A not found |
| SIM-3151 | 5 | C, E | C review (r 0.880 at the +800 m limit, 1,400 ft high), E fail (r 0.622 at +800 m); three not found |

The sections that were found did get units (2 to 19 a section), so the
legend and label steps ran; with nothing placed correctly they weren't
looked at.

## What went wrong, by how many sections it cost

Observed in the logs, records and four of the plots. Not yet diagnosed
further; the causes in italics are guesses.

1. **Sections not found on the plate: 15 of 28.** Four of five on OF-64-108
   (a faint diazo print), four of five on Bulletin 1181-L (its A to D are
   under 2 in wide; E is long with two bends), three of five on SIM-3151 (a
   vector plate), two on PP 413, one each on I-2201 and PP 454-J (a letter
   misread: two sections called A on one plate, and the second record
   replaces the first).
2. **Found, but put in the wrong place: 8.** Three review at offsets of 230
   to 800 m and five fail. On every one the section's length disagrees with
   its trace's (0.83 to 1.32; 6.4 on OF-90-25 B) or the fit sits at the
   search limit. *The traces are wrong lines or wrong ends, and on the 15'
   quads the map may be a few hundred metres off: their NGMDB bounds aren't
   snapped to a grid as 7.5' quads' are.*
3. **No line or no map face: 5.** PP 413 C and D (no line), OF-64-108 A,
   PP 454-J B and I-2201 B (no map face).
4. **None of the seven is a 7.5' quadrangle.** Two 15' quads, a 1:48,000
   quad, three maps of irregular areas (a diagonal strip; Bare Mountain,
   whose bounds were "snapped" 2.5' and whose face came out 3% off size) and
   a 1:50,000 map. This is Moab's fourth failure mode again, and here it is
   most of the set.
5. **Pages re-laid that shouldn't be.** The search for the map face at its
   expected size "found" a scale of 0.51 to 0.78 on seven plates that hold no
   quadrangle (four of mine plans and tables, the caldera map, a large-scale
   inset map, the strip map), and re-laid them.
6. **SIM-3151's sections sit far above the ground.** *They may draw geology
   above the land surface (projected structure), which the union of fills
   takes as the surface.* Not checked.
7. **Professional Paper plates that aren't maps** (columns, mine plans,
   tables) are searched for sections: four letterless "sections" were found
   on them and skipped, and PP 454-J took 15 minutes of the run.

## Cost

15.7 minutes for the eleven sources, four maps at a time (PP 454-J 924 s,
OF-64-108 679 s, OF-90-25 553 s: first-time OCR of large plates), and 361
vision-model calls. A rerun took 2.9 minutes, asked the model nothing new and
changed no record, so no call had failed.
