# Maine

USGS maps with a plate on the Publications Warehouse, added five at a time,
newest first (`tools/state.py`), the whole state before anything is fixed
(Blake, 2026-12-09). The last of the four states of "the north edge" Blake
asked for on 2026-12-22, run on this machine with the pipeline as it was at
4900117. Every batch is a first run.

Maine has 118 maps with sections, 26 from the USGS; 15 of those have a listed
plate, are the newest edition of their quadrangle and were not yet in the
pipeline. The rest are the state survey's, their licences not checked.

**All 15 were run on 2026-12-22 in three batches. 49 records: 3 pass, 16 are
reviews, 27 fail and 3 have no line.** By placement alone 8 of 46 placed pass.
Every map gave a section and every check ran to its end. Cost: 39 files, 174
MB, 52 minutes, and 2,489 vision readings, about $40 at the API's price (the
readings each map's `caches.json` lists).

Nine are at 1:62,500, where 1 mm of the map is 62 m. Most of the lines are
right; what fails is the surface, the heights or a bend. All 15
are from before 1992, and three are folios.

## The maps, newest first

- **I-2058** (1991, Kennebago Lake, 1:62,500): D passes (r 0.99, RMSE 71 ft,
  98% named); B a review (r 0.94), all named. A's surface drops into a notch
  at a fault, 10 km along. C's line was laid along the map's top edge after its
  bent one was turned down (r 0.74, 440 m along). F's drawing marks three
  bends; ours is straight.
- **OF-73-28** (1973, Kennebago Lake, 1:48,000): much the same sections, as line drawings. D
  passes (r 0.99, RMSE 102 ft, 82% named). G places as a pass (r 0.98) with 40%
  named; A and E are reviews. C's surface falls down the contacts to the
  section's base; F has the same line and the same misfit as on I-2058.
- **I-1692** (1988, western interior Maine, 1:250,000): three sections of 81 to
  108 km. A places as a pass (r 0.93) and C as a review (r 0.90), 7 and 16% named. B's top is read
  5,000 ft down and 6,000 ft up where the rock is left white.
- **OF-83-4** (1983, the Great Heath, 1:24,000): four sections of a peat bog
  drawn at 200 times their height, 22 to 47 ft of relief, 3 to 7 ft from
  the ground. D, E and F reviews; A fits 250 m along. Nothing named: the
  units are patterns.
- **OF-68-184** (1968, Rangeley and Phillips, 1:62,500): two pencil sections of 30
  and 35 km. Both fail (r 0.40 and 0.48): the names over the ground are taken
  for part of it, and A's line ends with 4 km along the map's edge.
- **PP 524-I** (1967, Shin Pond and Stacyville, 1:62,500): C a review (r 0.96). B's
  heights are read 400 ft low and stretched 1.2 times, "SEA LEVEL" being set in two
  lines beside the ticks. A (r 0.35) was laid end for end.
- **PP 527** (1967, Island Falls, 1:62,500): A a review (r 0.96, RMSE 98 ft,
  88% named), the symbols over the ground read as spikes.
- **B 1201-E** (1965, Grand Lake, 1:250,000): A stands 240 ft over ground with
  241 ft of relief; the unit symbols are taken into it.
- **B 1206** (1965, Bridgewater, 1:62,500): B and C have the right lines and
  stand 240 and 249 ft over the ground, all along, with their ticks read right.
  A has the wrong line, one ruled north and south.
- **MF-282** (1964, Wabassus Lake, 1:62,500): B's drawing was used for A too,
  1.6 times the length of A's line. B itself has 151 ft of relief and
  spikes at its contacts.
- **MF-259** (1963, Phillips, 1:62,500): **B, C and D place as passes (r 0.99,
  RMSE 65 to 91 ft)** and are reviews for having next to nothing named: line
  drawings whose symbols start with Pz, hand-lettered. A's surface falls to
  the base line for 7 km.
- **PP 362** (1962, Maple and Hovey Mountains, 1:48,000): four sections on
  plate 2, beside a detail map. A, B and E have no line; D's was found on the
  structure contour map of plate 5, which was laid on the quadrangle's bounds.
- **GF-192** (1914, Eastport, 1:62,500): three strips. A-A′ is S1, a review (r
  0.65, 73 ft high, 68% named), and its west end is read again as S3. B-B′ (S2) has its
  sea level read off the wrong edge, 1,800 ft too high. C-C′ (S4) is a review
  (r 0.41). S5 is no strip.
- **GF-158** (1908, Rockland, 1:62,500): two strips, the north one bent. **S3,
  the north one's west leg, passes** (r 0.98), 155 ft too high all along. Its east
  leg and the whole of the south one were not found; S1, S2, S4 and S5
  are pieces of the map's edge and margin.
- **GF-149** (1907, Penobscot Bay, 1:125,000): three strips, none found; S1 is
  a slice of the map beside the first.

## Seen and not fixed

- **Map and margin read as folio strips** (GF-158 S1, S2, S4, S5; GF-192 S5;
  GF-149 S1), while four drawn strips and a leg were missed. All were on sheets of pale
  colour with patterned strips laid at a slant.
- **Names and symbols over the ground taken for part of it** (OF-68-184, PP 527,
  B 1201-E), as in Michigan and Wisconsin.
- **A surface that falls to the base line or down a contact** (MF-259 A,
  OF-73-28 C, I-2058 A, I-1692 B), as in Vermont.
- **A line with bends taken as straight** (I-2058 F, though its three bends were
  read off the drawing).
- **Another section's drawing used** (MF-282 A).
- **"SEA LEVEL" in two lines shifts the heights** (PP 524-I B).
- **A detail map laid on the quadrangle's bounds** (PP 362 plate 5), as in
  Michigan (B 1044).
- **Placed right and unnamed**: MF-259's three and OF-73-28 G would pass on their
  geology.
