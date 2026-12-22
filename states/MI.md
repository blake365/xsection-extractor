# Michigan

USGS maps with a plate on the Publications Warehouse, added five at a time,
newest first (`tools/state.py`), the whole state before anything is fixed
(Blake, 2026-12-09). The second of the five northern states Blake asked for
on 2026-12-21, run on this machine with the pipeline as it was at 56f123d.
Every batch is a first run.

Michigan has 95 maps with sections, 43 from the USGS; 18 of those have a
listed plate, are the newest edition of their quadrangle and were not yet
in the pipeline. The rest are the state survey's, their licences not
checked.

**All 18 were run on 2026-12-21 and 12-22 in four batches. 60 records: 2
pass, 14 are reviews, 24 fail and 20 have no line.** By placement alone 4 of
40 placed pass. Two maps gave no section. Every check ran to its end. Cost:
71 files, 706 MB, 2.5 hours, and 1,916 vision readings, about $31 at the
API's price (the readings each map's `caches.json` lists).

Seventeen of the eighteen are of the Upper Peninsula's iron and copper
districts: steep Precambrian beds under drift, relief of 100 to 600 ft, and
detail maps and sections at larger scales on plates of their own.

## The maps

- **SIM-3383** (2017, Berrien County and Lake Michigan, 1:50,000): A and B
  pass (r 0.986 and 0.994, RMSE 12 and 11 ft). C is a review: its top came
  out a level line, and 60% of it is one undivided polygon.
- **PP 769** (1975, Palmer, 1:24,000): eleven sections in colour on plate 1.
  A and B cross open iron pits dug since the map: 3DEP is 400 to 900 ft under
  the section over 1 km of each. D, E and H are reviews (RMSE 18 to 31 ft).
  The names of faults over the ground are taken into it as spikes on A, B, C,
  F and J. G's heights are read 1,770 ft too high, I's 194 ft too low. Plate
  3 has a section A of its own at 1:12,000, with no line.
- **PP 788** (1974, Negaunee, 1:24,000): B a review (r 0.968, RMSE 65 ft,
  labels taken for ground); A no line after three tries; the two small
  sections of plate 2 no map face (a strip of map without a neat line).
- **PP 397** (1968, Marquette and Sands, 1:24,000): ten sections on
  three plates. On plate 1 B and C are reviews (RMSE 50 and 38 ft)
  and A fits 390 m along. On plate 2 B is read from a level line at 740 ft
  and A and C have no line; on plate 4 none of the four has.
- **B 1044** (1956, Kiernan, 1:24,000): plate 1's A and B in colour are
  reviews (RMSE 74 and 60 ft, over 150 to 180 ft of relief). **Plate 3's six
  sections, at 1:7,200, all fail: plate 2, the detail map their lines are on,
  was laid on the whole quadrangle's bounds**, so a line of 1.7 km came out
  5.8 km long. Plate 4's four, each under a magnetic profile, were not found.
- **B 1077** (1959, Lake Mary, 1:24,000): A (r 0.61) and B (r 0.83, RMSE 18
  ft) reviews. A's geology is all named and agrees with the map.
- **MF-43, 46, 47 and 48** (1956, the Keweenaw's Chassell, Hancock, Laurium
  and South Range quadrangles, 1:24,000): ten line drawings with the lines'
  letters outside the map's edge. MF-46 B and MF-47 A place as passes (r
  0.987 and 0.980, RMSE 34 and 31 ft) and are reviews for 41 to 42% unnamed.
  Six fail on where they fit best, 260 to 800 m along; four of those have
  errors of 23 to 42 ft there. MF-43's two were laid on lines shorter
  than the drawings (1.19 and 1.60 times). MF-46 C and MF-48 A have no line.
- **PP 570** (1968, Iron River-Crystal Falls, 1:24,000): sections A, B, C and
  E on plate 4, lines on the two halves of plate 1. Their letters were not
  found there and no straight line of their lengths fits.
- **PP 310** (1961, central Dickinson County, 1:24,000): **the three long
  sections in colour under plate 2's two halves were not found**, though the
  decision model put a section on both at 0.99. Plate 3's A, at 1:2,400, has
  no map face.
- **I-2696** (2001, Keweenaw Peninsula, 1:100,000): three sections in
  colour; no map face found on a map with the coast for its outline.
- **OF-73-280** (1973, Marenisco, 1:20,000): A follows the ground but for two
  places' names over it, read as hills 700 ft high; 2% named, its line
  drawing hardly divided.
- **OF-69-135** (1969, Matchwood, 1:62,500): A, 290 ft too high all along.
- **B 1030-F** (1956, Palmer): one section of drill holes and their
  gamma-ray logs, its top taken at the frame's bottom.
- **OF-75-152** (1975, Ironwood): a pencil map with one section turned on its
  side; none found.
- **GF-62** (1900, Menominee special folio): scanned on its side; none of its
  three strips of sections found.

## Seen and not fixed

- **A detail map laid on the whole quadrangle's bounds** (B 1044 plate 2):
  the section's own heights and lengths give its scale, 1:7,200, and the
  plate prints it.
- **Names of faults and places over the ground taken for part of it** (PP
  769, PP 788, OF-73-280), as in Wisconsin (PP 513).
- **Colour sections under a map not found** (PP 310 plate 2).
- **A folio scanned on its side** (GF-62), and a section turned on its side
  beside its map (OF-75-152).
- **Line drawings that fit a few hundred metres along** (the four Keweenaw
  quadrangles): the lines' letters stand outside the map's edge, and where
  the drawing starts from isn't told.
- **Ground that has changed**: open pits (PP 769 A and B) and a reservoir. No
  fault of the reading; a reviewer can accept them.
- **Heights misread** (PP 769 G and I, OF-69-135).
- **Tops that are level lines** (SIM-3383 C, PP 397 plate 2 B).
