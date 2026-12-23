# Vermont

USGS maps with a plate on the Publications Warehouse, added five at a time,
newest first (`tools/state.py`), the whole state before anything is fixed
(Blake, 2026-12-09). The second of the four states of "the north edge" Blake
asked for on 2026-12-22, run on this machine with the pipeline as it was at
4900117. Every batch is a first run.

Vermont has 132 maps with sections, 41 from the USGS; 24 of those have a
listed plate, are the newest edition of their quadrangle and were not yet
in the pipeline. The rest are the state survey's, their licences not
checked.

**All 24 were run on 2026-12-22 in five batches. 84 records: 9 pass, 10 are
reviews, 40 fail and 25 have no line.** By placement alone 10 of 59 placed
pass. Three maps gave no section. Every check ran to its end. Cost: 60
files, 1.2 GB, 2.5 hours, and 4,220 vision readings, about $68 at the API's
price (the readings each map's `caches.json` lists).

**One thing fails most of them. Vermont's bedrock maps colour the rock above
the ground as well as below it, the folds carried up into the air, and draw
the ground as a thin line through the colour, often lettered SURFACE. We take
the top of the colour for the ground.** It is the first cause of 24 of the 40
fails, on nine maps, 2,200 to 6,100 ft too high on most. A section coloured only
up to the ground passes: 8 of the 9 passes are on four maps of the same series.

The sections of the first fifteen maps that fail or have no line were looked up one by one the
same day (`FAILED_SECTIONS.md`, `NO_LINES.md`); the last nine maps were
looked at for this page.

## The maps, newest first

- **SIM-3535** (2025, Bellows Falls, 1:24,000): A and C pass (r 1.00, 36 and
  21 ft). B is coloured above the ground.
- **SIM-3440** (2020, Mount Ascutney): A, B and C are coloured above the ground,
  to a level top at 4,000 ft.
- **SIM-3462** (2020, Springfield): A and B pass (r 1.00, RMSE 13 and 15 ft).
- **SIM-3361** (2016, Hartland): B and C pass (r 1.00, 26 and 32 ft). A's
  printed line bends; ours is straight.
- **SIM-3184** (2011, the state, 1:100,000): ten sections. A to G have no line:
  the plate their lines are on was fitted to its index map. H, I and J are
  coloured above the ground, their heights in kilometres read as thousands of
  feet. A to G are drawn the same way and would fail too, once placed.
- **SIM-3111** (2010, Montpelier and Barre West): A and B pass (31 and 48 ft).
  C is right and roughly drawn (370 ft too high at one end). D is coloured
  above the ground.
- **I-2626** (2001, Rochester), **I-2636** (2001, Saxtons River), **I-2598**
  (2000, Chester), **GQ-1773** (2000, Cavendish) and **I-2552** (1999, West
  Dover and Jacksonville): 17 sections, all fail, all coloured above the
  ground. Eight were also laid end for end to fit the false top, I-2636's
  heights are metres read as feet, and Cavendish's E took in two other
  drawings.
- **OF-97-703** (1997, Chittenden): B a review (r 0.96, RMSE 97 ft). A's
  surface leaves the faint ground line for a thrust.
- **OF-97-722** (1997, Weston): B and C reviews (r 0.98), A laid end for end;
  all three are drawn 200 ft low by their own scale.
- **OF-96-32** (1996, Andover): A and B slide from the faint ground line down
  the thrusts.
- **I-1898-D** (1995, Sherbrooke-Lewiston, 1:250,000): six regional sections
  of 54 to 148 km in colour; the lines looked at (C, E, F) are right. A, B and E reviews, C, D and F fail:
  they stand 170 to 860 ft over the ground (B 380 ft under), where 1 mm of the
  drawing is 820 ft, and five fit best 700 to 800 m along. F has r 0.95.
- **OF-94-410** (1994, Lower Waterford): A places as a pass (r 0.99, RMSE 27 ft) and B as a
  review (r 0.99, 113 ft); both are line drawings, 87 and 66% undivided. C
  and D have the right lines; their surface falls to the drawing's base line
  over 7 and 2 km, and they were laid end for end on it.
- **B 1955** (1992, Big Branch and Peru Peak, 1:48,000): A passes (r 0.99, RMSE 95 ft),
  61% of it one white polygon named Yg from its label. B (r 0.99) is 290 ft low.
- **PP 1016** (1978, Belvidere Mountain, 1:12,000): four sections of the Lowell
  quarry on plate 3, at the scale of a detail map with no latitude or
  longitude; A and B have no line and the other two were not lettered.
- **B 1122-B** (1963, upper Missisquoi valley, 1:62,500): A a review (r 0.97,
  RMSE 171 ft, 88% named). B and C belong to the inset map of Tillotson Peak, for
  which no face was found.
- **PP 345** (1962, talc bodies): 14 sections on plates 3, 4 and 6, detail
  maps with no latitude or longitude (plate 3 is at 1:1,200). None has a line.
- **MF-8** (1952, Rousseau talc prospect, 1:1,200): A, B, C and E have the right
  lines on a plan with no coordinates, which was laid on a rectangle that takes in
  the sections beside it. D-D′'s drawing was taken for A's.

## Maps that gave no section

- **OF-96-719** (1996, Mount Ascutney and Springfield): the only file listed is
  the 38-page text, with no plate in it. SIM-3440 and SIM-3462 are the later
  maps of the same ground.
- **I-1898-E** (1999, Sherbrooke-Lewiston): tectonic, gravity and resource maps; its
  one drawing is a schematic section.
- **MF-11** (1953, Sterling Pond talc, 1:2,400): block diagrams, no section.

## Seen and not fixed

- **Rock coloured above the ground** (24 sections; `FAILED_SECTIONS.md`): the
  ground is the thin line, lettered SURFACE on many. It is also what will stop
  SIM-3184's other seven.
- **Sections laid end for end to fit a surface misread.** The end-letters were
  read right on these.
- **Heights in metres or kilometres read as feet** (I-2636, SIM-3184).
- **A surface that falls to the base line** where the ground line is faint
  (OF-94-410 C and D, OF-96-32, OF-97-703 A).
- **Plans with no coordinates** (PP 345, PP 1016, MF-8): 20 records on
  sheets with no latitude or longitude. MF-8 was placed all the same, wrongly.
- **An inset map's sections** (B 1122-B B and C).
- **A drawing taken for another letter's** (MF-8).
