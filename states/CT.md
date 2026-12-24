# Connecticut

USGS maps with a plate on the Publications Warehouse, added five at a time,
newest first (`tools/state.py`), the whole state before anything is fixed
(Blake, 2026-12-09). The third of the four states Blake chose on 2026-12-23,
run on this machine the night of the full recheck, with the pipeline as it was
at 50ba04e. Every batch is a first run.

Connecticut has 123 maps with sections, 84 from the USGS; 18 of those have a
listed plate, are the newest edition of their quadrangle and were not yet in
the pipeline. The rest are nearly all the state survey's, their licenses not
checked.

**All 18 were run on 2026-12-24 in four batches. 29 records: 1 passes, 11 are
reviews, 7 fail and 10 have no line.** By placement alone 1 of 19 placed passes.
Four maps gave no section. Every check ran to its end. Cost: 32 files, 891 MB, 45
minutes, and 1,181 vision readings, about $19 at the API's price (the readings
each map's `caches.json` lists).

**Nine of the 18, and MF-541-B in Massachusetts, are one series, "unconsolidated
materials". Eight of the nine print two sections "across the northern part"
and "across the southern part of map area", with no letters and no line on the
map** (some have W and E at their ends). No reading of the plate can place them. Six of the ten records with no line
are theirs.

## The maps, newest first

- **SIM-3052** (2009, Old Lyme, 1:24,000): one review (r 0.91, RMSE 27 ft).
- **SIM-2784** (2005, Connecticut and Long Island Sound, 1:125,000): A (r 0.77) and B
  (r 0.97, 760 m along) are reviews, C has no line. A crosses the Sound, whose
  floor it draws and 3DEP doesn't have.
- **Bulletin 1573** (1989, Bristol, 1:24,000): B passes (r 1.00, RMSE 23 ft); A and C are
  reviews at r 0.99 and 0.98.
- **I-1524** (1985, Old Mystic and Mystic, 1:24,000): F is a review (r 0.97). A, B, D
  and E, printed sideways, fail: their surfaces are read from what is drawn and
  lettered above the ground, 100 ft high and more.
- **OF-75-172** (1975, Southbury, 1:24,000): A has no line. It bends, and one letter was
  read.
- **MF-560-A** (1974, Branford), **MF-451-B** (Broad Brook), **MF-509-A** (Springfield
  South), **MF-524-A** (Deep River), **MF-542-A** (New Hartford, all 1973) and **I-784-A**
  (1972, Hartford North), all 1:24,000: a record each with no line, under a
  letter that was misread; there is none.
- **MF-510-A** (Moodus) and **MF-512-A** (Tariffville), both 1973, 1:24,000: the same two
  sections each, no record.
- **MF-523-A** (1973, New Britain, 1:24,000): no section, but a block diagram.
- **Bulletin 1133-G** (1965, a reactor site at Middletown, 1:4,800): a plan, too large in
  scale for the ground to check; no record.
- **Bulletin 1161-I** (1964, Fitchville, 1:24,000): A and B fail, their lines wrong (B's is
  1.4 times shorter than the section).
- **WSP 1578** (1964, Bristol-Plainville-Southington, 1:24,000): A and C are reviews
  (r 0.95 and 0.72), B and D have no line.
- **WSP 1661** (1964, Farmington-Granby, 1:31,680): B, C and D are reviews (r 0.85, 0.91
  and 0.93), with no legend read; A fails, its line laid over hills.

## Seen and not fixed

- **Sections with no line printed** get a letter by misreading and are searched for.
  The words under them, "across the southern part of map area", say there is
  no line; such a section should be recorded as that and left. Or found by the
  ground: they run west to east and look as wide as the map, which leaves only the
  latitude to find. Not tried.
- **Land surface read from the lettering above it** (I-1524).
- **Sections of the sea floor** (SIM-2784 A), as in Massachusetts and Rhode Island.
