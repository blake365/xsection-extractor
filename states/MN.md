# Minnesota

USGS maps with a plate on the Publications Warehouse, added five at a time,
newest first (`tools/state.py`), the whole state before anything is fixed
(Blake, 2026-12-09), and more states before failures are assessed (Blake,
2026-12-19). Run on 2026-12-20, after Nebraska, with the pipeline as it was at
c96e7ce (v0.3.0) and the decision model on its own Workers AI token.
Every batch is a first run.

Minnesota has 82 maps with sections, 7 from the USGS; 4 of those have a
listed plate, are the newest edition of their quadrangle and were not yet
in the pipeline. The rest are the state survey's, their licences not
checked.

**All 4 were run on 2026-12-20 in one batch. 14 records: none pass, 4
are reviews, 3 fail and 7 have no line.** By placement alone 1 of 7
placed passes. One map gave no section. Every check ran to its end.
Cost: 34 files, 139 MB, 25 minutes, 736 vision calls.

With Nebraska, 304 decision-model replies, and 1,616 vision replies at
about $24 at the API's price (each reply's `cost_usd`).

## The maps

- **I-1157** (1979, tunnelling in the Twin Cities, 1:24,000): six
  records. E places as a pass (r 0.986, RMSE 7 ft) and fails on geology,
  24% named; C and D reviews (r 0.956, 0.891); A twice and B fail, 730 to
  800 m along. The ground rises 44 to 280 ft along these lines.
- **WSP 1669-R** (1964, Redwood Falls): no section found, though plate 3
  has three geologic sections drawn from well logs beside its map.
- **WSP 1749** (1964, Nobles County): A a review whose top is a box, the
  frame taken for the land (r 0.22, 800 m along): a review that should
  fail. D no line.
- **PP 407** (1963, Cuyuna North Range): six sections, A to D, none with a
  line. They are on the detailed plates 3 and 4, of bedrock under the
  drift.

## Seen and not fixed

- **A frame taken for the land, kept as a review** (WSP 1749 A).
  **Fixed 2026-12-20** (PLAN.md): its error, 199 ft, is more than the
  ground's 141 ft of relief, and it fails.
- **Well-log sections beside a map not boxed** (WSP 1669-R plate 3).
- **Ore-district sections with no line** (PP 407).
