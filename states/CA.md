# California

USGS maps with a plate on the Publications Warehouse, added newest first
(`tools/state.py`), the whole state before anything is fixed (Blake,
2026-12-09). Begun 2026-12-27, with the pipeline as it was at 3c6deed. Every
batch is a first run.

California has 474 maps with sections. 164 of the USGS ones have a listed plate, are the
newest edition of their quadrangle and were not yet in the pipeline.

**25 of the 164 are set aside unfetched** (`sources/set_aside.json`, `sea_floor`): the California State Waters
Map Series, some ten sheets each. Every sheet NGMDB lists with a cross section was looked at (59): seismic-reflection
profiles in travel time, a profile of the sea floor's depth, sediment thickness. None is a section of named units.

**3 maps run so far, 136 left.** 20 records: 7 pass, 8 are reviews, 4 fail and 1 has no line.
By placement alone 14 of 19 placed pass. Cost: 7 files, 191 MB, 14 minutes, 320 vision readings.

## The maps, newest first

- **SIM 3514** (2024, southern Bartlett Springs Fault Zone, 1:24,000): A, B and D pass (r 0.99 to 1.00, RMSE 22 to
  45 ft), 100% named. C fails: no C line was found on the geologic map, and it was laid on a small map on the sheet
  of sections, 1:40,000, with none of its line on ink. S, with no line, is one of the small
  earthquake figures beside the sections.
- **OF-2023-1076** (2023, southern Santa Rosa Mountains, 1:12,000): A, B, C and F pass. H is in the right place
  (r 1.00) and 55% named; G is a review on placement (r 0.88). D and E fit within 29 and 21 ft but fail, on
  badlands with 90 to 140 ft of relief, and are hardly named (24% and 0%).
- **SIM-3490** (2023, upper Santa Cruz River basin, 1:50,000; in Arizona, though NGMDB files it here too): six
  reviews, all in the right place (r 0.99 to 1.00, RMSE 11 to 49 ft) and 24 to 41% named. D fails: right shape,
  170 ft under the ground all along.

## Seen and not fixed

- **Sections with a legend of their own** (SIM-3490): the sheet of sections has three units in its own
  explanation, by color. Names are looked for in the map's legend of 48, so most of the area has none. All six reviews are
  held by this alone.
- **A section at a constant 170 ft too low** (SIM-3490 D), where the six beside it are right.
- **A section laid on a small index or figure map** (SIM 3514 C) when its line isn't found on the geologic map.
- **Earthquake figures read as a section** (SIM 3514 S).
