# Washington

USGS maps with a plate on the Publications Warehouse, added five at a time
(`tools/state.py`). The first two batches went in the order of
`census/WA.csv`, which begins with the Bulletins; from batch 3 the newest
map comes first, and the whole state is run before anything is fixed
(Blake, 2026-12-09). So nothing in the pipeline changes between batches,
and every batch is a first run. Each is written down here with what the
plates show; a failure gets a line saying why, from the log, the check plot
and a look at the plate, not a full diagnosis. "Seen and not fixed" at the
end is the list to work from when the state is done.

Washington has 247 maps with sections: 121 from the USGS and 126 from the
state's survey. 73 of the USGS maps have a listed plate and are the newest
edition of their quadrangle. Older editions are left out for now.

**All 73 were run on 2026-12-09, in fifteen batches. 193 sections were
found: 71 pass, 29 are reviews, 60 fail and 33 have no line.** Four maps
gave no section. These are the numbers after the first fixes of the same
day (below, under "Seen and not fixed"): the first run itself gave 190
sections, 51 fails and 39 with no line, and one map, I-589, whose check did
not finish. The batch tables further down are the first run as it was.

| Maps of | Maps | Sections found | Pass | Review | Fail | No line |
|---|---|---|---|---|---|---|
| 2000 to 2017 | 21 | 49 | 34 | 7 | 8 | 0 |
| 1980 to 1999 | 24 | 51 | 23 | 8 | 13 | 7 |
| 1950 to 1979 | 25 | 83 | 9 | 12 | 36 | 26 |
| 1903 to 1906 (folios) | 3 | 10 | 5 | 2 | 3 | 0 |

By kind of plate: born-digital 34 pass of 49 found, scans 37 of 144. By
scale: 1:24,000 and larger 46 pass of 94, between that and 1:100,000 7 of
55, 1:100,000 and smaller 18 of 44.

The whole state cost 1.3 GB of downloads, about 3,600 vision calls and 3.6
hours of checking, one of them lost to an OCR process that hung.

| | Maps | Printed sections | Found | Pass | Review | Fail | No line |
|---|---|---|---|---|---|---|---|
| Batch 1 | 5 | 6 at map scale, 8 others | 12 | 1 | 0 | 4 | 7 |
| Batch 2 | 5 | 17 at map scale | 15 | 1 | 4 | 9 | 1 |
| Batch 3 (2013 to 2017) | 5 | 11 | 10 | 8 | 0 | 2 | 0 |
| Batch 4 (2009 to 2012) | 5 | 9 | 9 | 4 | 3 | 2 | 0 |
| Batch 5 (2004 to 2006) | 5 | 9 | 9 | 7 | 1 | 1 | 0 |
| Batch 6 (2000 to 2004) | 5 | 18 | 18 | 12 | 3 | 3 | 0 |
| Batch 7 (1994 to 2000) | 5 | not counted | 16 | 10 | 1 | 3 | 2 |
| Batch 8 (1993 to 1994) | 5 | not counted | 13 | 5 | 3 | 3 | 2 |
| Batch 9 (1991 to 1993) | 5 | not counted | 9 | 5 | 1 | 2 | 1 |
| Batch 10 (1982 to 1991) | 5 | not counted | 9 | 3 | 2 | 3 | 1 |
| Batch 11 (1980 to 1981) | 5 | not counted | 7 | 3 | 1 | 1 | 2 |
| Batch 12 (1970 to 1977) | 5 | not counted | 11 | 1 | 1 | 2 | 7 |
| Batch 13 (1963 to 1969) | 5 | not counted | 24 | 3 | 3 | 8 | 10 |
| Batch 14 (1957 to 1963) | 5 | not counted | 16 | 3 | 2 | 5 | 6 |
| Batch 15 (1903 to 1956) | 3 | not counted | 12 | 5 | 4 | 3 | 0 |
| **All** | 73 | | 190 | 71 | 29 | 51 | 39 |

"Printed" is counted by eye on the plates, through batch 6. From batch 7
every check plot was looked at and only some plates, so printed sections
are given map by map where they were counted and not summed. "At map scale" is a section whose
line is drawn on a map with a graticule; the others are mine drawings on
plans at 1:2,400 or less and one diagram with no line.

## What a batch costs

| | Plates | Download | Check, five at once | Vision calls |
|---|---|---|---|---|
| Batch 1 | 22 | 86 MB, 30 s | 11.9 min (2 to 12 min a map) | 392 |
| Batch 2 | 11 | 72 MB | 36.1 min (4 to 7 min a map, and 36 for C-8's two 54 x 39 in sheets) | 247 |
| Batch 3 | 7 | 225 MB | 4.4 min | 55 |
| Batch 4 | 5 | 119 MB | 5.3 min | 48 |
| Batch 5 | 5 | 91 MB | 1.2 min | 20 |
| Batch 6 | 7 | 88 MB | 9.1 min | 74 |
| Batch 7 | 15 | 51 MB | 15.5 min | 241 |
| Batch 8 | 8 | 31 MB | 5.4 min | 171 |
| Batch 9 | 10 | 108 MB | 6.6 min | 196 |
| Batch 10 | 8 | 31 MB | 6.7 min | 192 |
| Batch 11 | 15 | 23 MB | 3.9 min | 150 |
| Batch 12 | 50 | 185 MB | 59.5 min, all but 24 of it waiting on one hung OCR process | 910 |
| Batch 13 | 15 | 99 MB | 13.7 min | 581 |
| Batch 14 | 14 | 69 MB | 9.3 min | 210 |
| Batch 15 | 7 | 47 MB | 19.5 min, and 2.4 for a map run again | 108 |

Born-digital maps cost a fifth of what the old Bulletins do: about 10
vision calls a map against 65, since their words and linework are read
from the PDF.

Vision calls are replies added to `~/bsg-cross/cache/vision/`, about 18 a
plate in batch 1. A rerun asks nothing again. The subscription's usage limit
was not reached. (Until 2026-12-09, evening, this table and the text had
every count doubled: the files in the cache were counted, and each call
leaves two, its reply and the image it was shown. The numbers here are
corrected.)

## Batch 1 (2026-12-09)

| Map | Plates | Printed | What happened |
|---|---|---|---|
| Bulletin 1027-C (1955), dolomite near Marble, 1:2,400 | 2 | 5 quarry sections, A to E | All five read; none placed. The map is a quarry plan with no graticule, so there is no map face. Right as it stands: a person could draw the lines, and they are 250 m long. |
| Bulletin 1053 (1958), Centralia-Chehalis coal district, 1:48,000 | 7 | 3 (A, B, C), each 40 km with bends | A and B found and fail (r 0.35 and 0.66): the sections bend ("bend in section") and were laid on straight lines between their letters, 22% and 6% short of the drawings; the bodies are cut up at the faults. C not found. |
| Bulletin 1062 (1958), Toledo-Castle Rock coal district, 1:62,500 | 6 | 1 (A) under the map | Not found, at either size the plate was looked at. A plain framed section with both letters and a scale each end. The first thing to look into. |
| Bulletin 1119 (1963), Portland, 1:62,500 | 1 | 1 diagram, no line | A "diagrammatic section" of the stratigraphy, drawn "generally east-west", with no line on the map. It was read as A and given a line from labels; it fails (r 0.45), as it should. It should not have been given a line at all. |
| Bulletin 1131 (1963), Turtle Lake quadrangle, 1:62,500 | 6 | 2 (A, B) on plate 1; 2 mine sections (A, B) on plate 4 | **B passes** (r 0.981, RMSE 72 ft at −120 m). The two plates' sections share their letters and were crossed: plate 4's mine section A was laid on plate 1's line A (flat at 2,200 ft under ground at 2,400 to 3,600; VE 26) and plate 1's A looked for its line on the mine plan and found no map face. Plate 1's A is lost to that. |

## Batch 2 (2026-12-09)

The last batch in worklist order.

| Map | Plates | Printed | What happened |
|---|---|---|---|
| Bulletin 1142-F (1962), magnesite belt of Stevens County, 1:36,000 | 2 | 5 (A to E) | A black-and-white map of a belt that runs corner to corner across its sheet. D and E are reviews (r 0.93 and 0.91; E's surface has a block of lettering on it). B fits at r 0.97 but 500 m along its line, a fail. A fails (r 0.29). C looked for its line on plate 2, a sheet of columnar sections with no map, and has none. |
| Bulletin 1161-F (1964), Bald Knob quadrangle, 1:62,500 | 1 | 3 (A, B, C) | C is a review (r 0.91, RMSE 285 ft). A and B fail: A's surface stands 1,000 to 2,500 ft over the ground along its whole length, B fits 550 m along. Lettering stands on all three surfaces as steps. *2026-12-22: A's line is the map's east edge, not A–A′, which fits at r 0.98; B's is straight where printed, at r 0.95 (`FAILED_SECTIONS.md`).* |
| Bulletin 1169 (1964), Curlew quadrangle, 1:62,500 | 4 | 2 (A, B) on plate 1 | **B passes** (r 0.994, RMSE 113 ft). A is a review at r 0.995 with RMSE 226 ft, a height offset. The other three plates are a structure map and two mine maps, read and rightly empty. |
| C-8 (1951), eastern Centralia-Chehalis coal district, 1:31,680 | 2 | 3 (A, B, C) | All three found, all fail (r 0.40, 0.89, 0.52). Line drawings on low ground, 250 to 1,500 ft; B and C fit only at the end of the search, so their lines are in the wrong place. One polygon each. The check took 36 minutes on two sheets of 54 x 39 in. *2026-12-22: A's and C's lines are right (B's has a bend ours lacks). The catalogue's bounds are not the map's: 46°45′ is printed 146 pt from where the face puts it, and all three want to move 51 mm (`FAILED_SECTIONS.md`).* |
| Folio 106 (1904), Mount Stuart, 1:125,000 | 2 | about 4 strips | Two strips found, both fail. S1 fits at the end of the search (r 0.91); S2's surface is a straight ramp, not a reading of the drawing. The areal-geology and structure sheets only: the folio's economic and topography sheets were left out, as for the other folios. *2026-12-22: S1's map face is on the paper's edge (with the printed corners r 0.98), and S2 is a piece of the map, not a strip (`FAILED_SECTIONS.md`).* |

## Batch 3 (2026-12-09): 2013 to 2017

The first batch newest first. All born-digital.

| Map | Plates | Printed | What happened |
|---|---|---|---|
| SIM-3367 (2017), Beacon Rock, 1:24,000 | 2 | 3 | **A, B and C pass** (r 0.997 to 0.999, RMSE 38 to 42 ft). |
| SIM-3349 (2016), Sauvie Island, 1:24,000 | 1 | 2 | **B passes** (r 0.999, RMSE 11 ft). A fails: its line was not found as a stroke, was placed from letters read by the vision model, and fits only at the end of the search. *2026-12-22: A's line is right; the drawing read as A is B–B′ again, and fits B's line at r 1.00 (`FAILED_SECTIONS.md`).* |
| SIM-3328 (2015), Vashon, 1:24,000 | 1 | 1 | **A passes** (r 0.991, RMSE 10 ft). |
| OF-2014-1063 (2014), eastern Willapa Hills, 1:50,000 | 2 | 2 on sheet 2 | Both drawings were read as A and one was dropped. The one kept fails (r 0.84, RMSE 437 ft): its surface is not the ground along its line. One section lost, and likely the letters of the two mixed. |
| SIM-3257 (2013), Washougal, 1:24,000 | 1 | 3 | **A, B and C pass** (r 0.998, RMSE 18 to 40 ft). |

## Batch 4 (2026-12-09): 2009 to 2012

| Map | Plates | Printed | What happened |
|---|---|---|---|
| SIM-3211 (2012), Bellevue South, east half, 1:24,000 | 1 | 1 | **A passes** (r 0.996, RMSE 40 ft at −40 m). |
| SIM-3160 (2011), Uncas, 1:24,000 | 1 | 1 | **A passes** (r 0.999, RMSE 16 ft); its drawing covers the first 4 km of a 5.5 km line. The pamphlet was left out. |
| SIM-3181 (2011), Suquamish, 1:24,000 | 1 | 5 | **B passes** (RMSE 6 ft). A, C and E are reviews and D fails, all four in the same way: the shape is right (r 0.96 to 0.999 in place) and the surface stands at about a third of the ground's height, 60 to 100 ft where the ground is 250 to 300. Looks like a scale in metres read as feet on four of the five; not looked into. Borehole logs are drawn on the sections and come out as polygons. |
| SIM-3187 (2011), Wildcat Lake, 1:24,000 | 1 | 1 | **A passes** (r 0.999, RMSE 26 ft). The pamphlet was left out. |
| SIM-3065 (2009), northeastern Seattle, 1:12,000 | 1 | 1 | Fails (r 0.94, RMSE 36 ft at −130 m; the limit at 1:12,000 is ±30 m). Its line was placed straight between letters read by the vision model. Borehole logs come out as polygons. *2026-12-22: the printed line has two bends, which the drawing marks (`FAILED_SECTIONS.md`).* |

## Batch 5 (2026-12-09): 2004 to 2006

Five maps of one family (Clark County quadrangles and northwestern
Seattle), checked in 1.2 minutes.

| Map | Plates | Printed | What happened |
|---|---|---|---|
| SIM-2901 (2006), Yacolt, 1:24,000 | 1 | 2 | **A passes** (r 0.998, RMSE 37 ft). B fails: r 1.000 in place, with the surface 150 to 400 ft over the ground at its high end, so a height scale that is off, not a line. *2026-12-22: B's profile is drawn 1.34 times too tall for its own axis: Spotted Deer Mountain stands at 2,400 ft on it and at 1,991 on the map (`FAILED_SECTIONS.md`).* |
| SIM-2924 (2006), Lacamas Creek, 1:24,000 | 1 | 2 | **A passes** (r 1.000, RMSE 32 ft). B is a review at −80 m (r 1.000, RMSE 32 ft). |
| SIM-2885 (2005), Amboy, 1:24,000 | 1 | 1 | **A passes** (r 0.995, RMSE 52 ft). |
| SIM-2903 (2005), northwestern Seattle, 1:12,000 | 1 | 2 | **A and B pass** (RMSE 7 and 10 ft). |
| SIM-2826 (2004), Ariel, 1:24,000 | 1 | 2 | **A and B pass** (RMSE 35 and 31 ft). |

Passes with most of the drawing missing below the surface: SIM-2826 B has
polygons along its first 2 km of 14 only, SIM-2924 A along its last 3 km of
10, and SIM-2901 B is 6 polygons. The 3DEP check does not see that.

## Batch 6 (2026-12-09): 2000 to 2004

| Map | Plates | Printed | What happened |
|---|---|---|---|
| SIM-2827 (2004), Woodland, 1:24,000 | 1 | 2 | **A and B pass** (RMSE 36 and 22 ft). |
| SIM-2844 (2004), Ridgefield, 1:24,000 | 1 | 2 | **A and B pass** (RMSE 35 and 31 ft). Lettering stands on both surfaces as small blocks. |
| I-2660 (2003), Mount Baker 30 x 60 minute, 1:100,000 | 2 | 9 (A to I) on sheet 2 | **B, E, G and H pass.** C and I are reviews, A, D and F fail. Seven of the nine lines were followed as dark pixels across a busy map; the three fails and C fit 370 to 800 m along, and I's surface misses Mount Baker by 4,000 ft, so those lines are off. |
| I-2592 (2002), Sauk River 30 x 60 minute, 1:100,000 | 2 | 4 (A to D) on sheet 2 | **All four pass** (r 0.987 to 0.999). A's polygons are cut off flat at 1,500 ft. |
| I-2463 (2000), Sasquatch Steps, Mount St. Helens, 1:4,000 | 1 | 1 | A review at r 0.999, RMSE 35 ft: it fits 20 m along, and at 1:4,000 a pass allows 10. The section is printed up the side of the sheet and was read turned. |

## Batch 7 (2026-12-09): 1994 to 2000

Scans from here on, apart from I-2538.

| Map | Plates | What happened |
|---|---|---|
| I-2538 (2000), Snoqualmie Pass 30 x 60 minute, 1:100,000 | 1 | **A, B and C pass** (r 0.996 to 0.997, RMSE 64 to 79 ft). Born-digital, its lines read as strokes. |
| PP 1424-A (1998), Willamette lowland aquifer system, 1:250,000 | 8 | Seven hydrogeologic sections (A to G) on plate 3, their lines on the maps of other plates. Six found, C not. **D and F pass** (RMSE 26 and 23 ft on ground of 200 to 600 ft). A and E fail: E's surface lies flat at 400 ft under ground that rises to 4,000, so its line is not E's. B and G have no line. |
| OF-97-157 (1997), Packwood, 1:24,000 | 2 | **A and B pass** (r 0.997). A line drawing: the body is one polygon and a few slivers. |
| OF-96-704 (1996), Packwood Lake, 1:24,000 | 2 | **A and C pass** (r 0.999). B is a review: its surface drops 1,000 ft under the ground over its last 2 km. One polygon each. |
| OF-93-391 (1994), Tonasket, 1:48,000 | 2 | Three sections on plate 2; two found. **B passes** (r 0.997, RMSE 88 ft), one polygon. A fails: its surface is the drawing's hatching, not its top. |

## Batch 8 (2026-12-09): 1993 to 1994

| Map | Plates | What happened |
|---|---|---|
| GQ-1682 (1993), Cowlitz Falls, 1:24,000 | 1 | **A and B pass** (r 0.998 and 0.999), with 89 and 35 polygons that look like the drawing. C has no line. A colour scan. |
| GQ-1681 (1993), Spirit Lake West, 1:24,000 | 1 | **B passes** (r 0.999). A and C are reviews (RMSE 93 and 95 ft). |
| OF-94-591 (1994), East Canyon Ridge, 1:24,000 | 2 | **A and C pass** (r 0.998 and 0.997), one or two polygons each. B fails: no line was found for it and one was laid by its length, 2,500 ft off the ground. |
| OF-93-709 (1994), Aeneas Valley, 1:48,000 | 2 | B is a review (r 0.993, 170 m along). A fails: its line is from labels and is not A's. |
| OF-93-715 (1994), Twin Lakes 15 minute, 1:62,500 | 2 | A has no line. B fails on a line laid by its length. |

## Batch 9 (2026-12-09): 1991 to 1993

| Map | Plates | What happened |
|---|---|---|
| I-1963 (1993), Skykomish River 30 x 60 minute, 1:100,000 | 1 | A and B fail (r 0.67 and 0.57): the lines are in the wrong place on a 78 x 34 in colour scan. The pamphlet was left out. |
| OF-93-297 (1993), Blue Lake, 1:24,000 | 2 | **A, B and D pass** (r 0.996 to 0.998). C has no line. Line drawings: 7 to 15 slivers each and no body. |
| OF-92-336 (1992), McCoy Peak, 1:24,000 | 2 | **A and B pass** (r 0.998). C is a review (RMSE 150 ft). |
| MF-2161 (1991), Vashon and Maury Islands, 1:24,000 | 1 | Two drawings found with no letters read and no line; no record kept. |
| OF-91-147 (1991), Seattle 30 x 60 minute, 1:100,000 | 4 | Nothing found on any of the four plates, at either size. NGMDB lists a cross section on one sheet. Not looked at. |

## Batch 10 (2026-12-09): 1982 to 1991

| Map | Plates | What happened |
|---|---|---|
| OF-91-314 (1991), Tower Rock, 1:24,000 | 2 | A and B are reviews (r 0.992 and 0.957, RMSE 189 and 220 ft). Over a hundred slivers each. |
| OF-89-309 (1989), French Butte and Greenhorn Buttes, 1:24,000 | 3 | **A, B and C pass** (r 0.993 to 0.997). |
| I-1661 (1987), Chelan 30 x 60 minute, 1:100,000 | 1 | A and B fail (r −0.20 and 0.38). |
| OF-84-693 (1984), Snoqualmie Pass, 1:100,000 | 1 | A has no line. An older edition of I-2538 by title, not caught as one. |
| I-1311 (1982), Wenatchee, 1:100,000 | 1 | A fails: its surface lies at 0 to 1,500 ft under ground of 2,000 to 5,000, so the heights are misread as well as the line. Three pages; the DMU and pamphlet files were left out. |

The 1:100,000 scans are 0 for 5 in these two batches (I-1963, I-1661,
I-1311), on top of I-2660's five of nine in batch 6.

The Open-File quadrangles of 1989 to 1997 are black-and-white line
drawings. Their surfaces fit well, 14 passes of 22 found, and they carry
almost nothing below the surface: one polygon for the whole body, or a
scatter of slivers where patterns were drawn. Those passes are a line and a
surface with no geology.

## Batches 11 to 15 (2026-12-09): 1903 to 1981

The last 23 maps. For these only the check plots of the passes and reviews
were looked at, and no plates; the lines below are from the logs and the
numbers.

| Map | Plates | What happened |
|---|---|---|
| OF-81-169 (1981), Churchill Mtn., 1:24,000 | 3 | **B passes** (r 0.995). A fails (r 0.71). |
| OF-81-581 (1981), Bangs Mountain, 1:24,000 | 2 | **B passes** (r 0.997). A is a review, 160 m along. |
| OF-80-1174 (1980), Port Townsend area, 1:100,000 | 1 | Nothing found. |
| OF-80-802 (1980), Wilkeson-Carbonado coal field, 1:24,000 | 7 | A and B read, no line. |
| OF-80-983 (1980), Boyds, 1:24,000 | 2 | **A passes** (r 0.993). |
| OF-77-592 (1977), Midnite uranium mine area, 1:12,000 | 2 | A fails (r 0.34). |
| OF-75-625 (1975), Hanford burial grounds, 1:125,000 | 37 | Five drawings read on five plates, none placed. A hydrology report with 37 plates of wells and profiles: about 750 vision calls for nothing usable. |
| PP 806 (1975), Chewelah-Loon Lake, 1:62,500 | 2 | **B passes** (r 0.999, RMSE 76 ft). Two sections lettered A on two plates: one a review (r 0.968), one a fail. C has no line. |
| I-589 (1971), parts of Grant, Adams and Franklin Counties, 1:62,500 | 6 | **The check did not finish.** Tesseract ran 38 minutes on one tile and was stopped by hand; nothing is recorded for the map. |
| OF-70-128 (1970), Oroville, 1:62,500 | 3 | A read, no line. |
| PP 624 (1969), Cumberland, Hobart and Maple Valley coal, 1:24,000 | 4 | B fails on a line laid by its length. A has no line. |
| PP 388-B (1968), Lake Tapps bedrock, 1:24,000 | 2 | **A passes** (r 0.993, RMSE 31 ft). B and C are reviews. A, B and C are read again on the second plate with no line. |
| PP 489 (1965), Metaline zinc-lead district, 1:24,000 | 6 | Nine records on three plates lettered alike: seven fail, two have no line. None right. |
| PP 388-A (1963), Lake Tapps surficial, 1:24,000 | 2 | A fails (r 0.35). |
| PP 444 (1963), Mount Rainier National Park, 1:62,500 | 1 | **A and B pass** (r 0.991 and 0.983). D is a review: it crosses the summit and fits 380 m along with RMSE 546 ft. C, E, F and G have no line. |
| WSP 1595 (1963), Yakima River basin, 1:250,000 | 3 | A read, no line. |
| WSP 1598 (1962), Ahtanum Valley, 1:62,500 | 3 | **D passes** (r 0.982, 130 m along). C and E are reviews, A and B fail. |
| I-330 (1961), Moses Lake North, 1:24,000 | 1 | **A and B pass** (RMSE 4 and 3 ft on 150 ft of relief). |
| PP 367 (1961), landslides along the Columbia, 1:31,680 | 6 | A, B and C read, no line. |
| MF-117 (1957), magnesite belt, preliminary, 1:36,000 | 1 | B, C and D fail, A and E have no line. An earlier edition of Bulletin 1142-F's map (batch 2), not caught as one. |
| OF-56-38 (1956), Metaline mining district, 1:20,000 | 3 | A and D are reviews (r 0.997 and 0.969), B and C fail. |
| Folio 139 (1906), Snoqualmie, 1:125,000 | 2 | **S1, S3 and S4 pass** (r 0.92 to 0.97, RMSE 261 to 387 ft, inside the limit at this scale). S2 is a review. Its first check died on a dropped connection; this is the second. |
| Folio 86 (1903), Ellensburg, 1:125,000 | 2 | **S1 and S2 pass** (r 0.984). S4 is a review, 640 m along. S3 fails. |

## Seen and not fixed

To work from when the state is done. The batch that showed it is in
brackets. **Fixed 2026-12-09** (PLAN.md): the OCR time limit, the retry on
a dropped connection, and the two rules for lines on other plates. Those
rules moved 15 sections of the whole set from no line to a fail and
recovered none: behind the crossing are section lengths that are misread
(Bulletin 1131 A is measured at 15 km on a line of 11) and second plates
that are maps of their own, which NGMDB's bounds for the publication do not
fit (PP 489).

- **A section should look for its line on its own plate first.** Two plates
  of one publication each lettered from A are crossed (Bulletin 1131, batch
  1), and a section looks for its line on a plate that has no map (Bulletin
  1142-F C, batch 2).
- **A clear framed section not found** (Bulletin 1062, batch 1).
- **Sections that bend** need a line through their bends (Bulletin 1053,
  batch 1).
- **A diagram with no line on the map** should stay unplaced (Bulletin
  1119, batch 1).
- **Lettering on the surface** is read as ground: steps and blocks on
  Bulletin 1161-F A to C and Bulletin 1142-F E (batch 2).
- **Lines in the wrong place on low ground**: C-8 B and C, Folio 106 S1,
  Bulletin 1142-F B and Bulletin 1161-F B all fit 500 to 800 m along
  (batch 2). Not looked into one by one.
- **Folio strips**: two of about four found on Folio 106, one of them a
  ramp (batch 2).
- **Very large sheets are slow**: 36 minutes for C-8 (batch 2).
- Mine and quarry plans come with these publications. Their sections are
  read and not placed, which is right, and they cost vision calls.
- **Two drawings read as the same letter**, one dropped (OF-2014-1063,
  batch 3).
- **A born-digital line not found as a stroke** and placed from letters
  instead: SIM-3349 A (batch 3), SIM-3065 A (batch 4).
- **A height scale that is off**: SIM-3181 A, C, D and E at about a third
  of the ground's height (batch 4); SIM-2901 B high at its high end (batch
  5).
- **Borehole logs drawn on a section** become polygons (SIM-3181,
  SIM-3065, SIM-2903; batches 4 and 5).
- **Passes with most of the body missing** (SIM-2826 B, SIM-2924 A,
  SIM-2901 B, batch 5; I-2592 A, batch 6).
- **Lines followed as dark pixels on a 1:100,000 map** land in the wrong
  place: I-2660 A, C, D, F and I (batch 6).
- **Black-and-white line drawings have no body**: the Open-File
  quadrangles of 1989 to 1997 pass on their surfaces with one polygon or a
  scatter of slivers (batches 7 to 10). The largest group of passes that
  are not yet worth much. *2026-12-12*: no longer passes (the geology's
  grade sees one blank region, or other units' labels inside it), and the
  legend is read from the pamphlet (`maptext.py`); and the drawing is
  divided along its drawn contacts (VECTORIZING.md, step 3): OF-93-297 D,
  OF-89-309 B and OF-97-157 A pass with their units named.
- **Scanned 1:100,000 maps**: 0 of 5 (I-1963, I-1661, I-1311; batches 9
  and 10). Lines in the wrong place, and on I-1311 the heights too.
- **A line laid by its length where none was found** is wrong both times
  it was done (OF-94-591 B, OF-93-715 B, batch 8).
- **Sections found with no letters** are dropped without a record
  (MF-2161, batch 9), and **nothing found** on OF-91-147's four plates
  (batch 9).
- **Sections whose lines are on another plate's map** (PP 1424-A, batch
  7): two placed, two not, two on the wrong line.
- **An older edition not caught as one**: OF-84-693 and I-2538 are both
  the Snoqualmie Pass 1:100,000 quadrangle (batch 10).
- **The OCR call has no time limit**: one tile held I-589's check for 38
  minutes and the map has no record (batch 12).
- **A dropped connection fails a whole map's check** (Folio 139, batch
  15); a second run was fine.
- **A publication of many plates costs a great deal for nothing**:
  OF-75-625's 37 plates took about 750 vision calls (batch 12). Plates
  NGMDB does not tag as carrying a section could be left out. **Less since 2026-12-12** (PLAN.md): plates sorted by the decision model; OF-75-625 uses 1,152 vision readings of 1,568, Bulletin 1055-H 860 of 1,409, PP 428 324 of 482.
- **Same letters on several plates**, again: PP 489 (nine records, none
  right), PP 388-B, PP 806 (batches 12 and 13). With Bulletin 1131 and
  1142-F this is the most common single cause among the old publications.
- **An earlier edition under another title**: MF-117 and Bulletin 1142-F
  (batch 14).
- **A pass allows 2.5 mm of map**, which is 10 m at 1:4,000 (I-2463) and
  30 m at 1:12,000 (SIM-3065): tighter than a line can be drawn or 3DEP
  placed. Whether very large scales want a floor is Blake's to say.
- **No legend read on scans whose legend is not boxes** (small boxes
  beside their names, a correlation chart, a description with no boxes).
  **Fixed in part 2026-12-20** (PLAN.md): where a map has no legend from
  anything else, the columns under its EXPLANATION, DESCRIPTION and
  CORRELATION headings are read by a vision model; I-330 A and B and WSP 1598 D pass.
