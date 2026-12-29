# Texas

USGS maps with a plate on the Publications Warehouse, newest first (`tools/state.py`). Run in the night of 2026-12-28 in one go with Arkansas, Oklahoma, Missouri, Kansas, Louisiana, New Mexico and New Jersey's last six maps
(Blake: "Go ahead with the 113 at 18 GB"), with the pipeline as it was at 84dd19a, nothing fixed on the way. What holds for the eight together is here.

**21 maps run, 94 sections: 20 pass, 20 are reviews, 29 fail and 25 have no line.** 4 more maps had nothing to find and are set aside, not run.

**The eight together: 100 maps, 319 sections: 106 pass, 76 are reviews, 68 fail and 69 have no line.**

| Published | Maps | Pass | Review | Fail | No line |
|---|---|---|---|---|---|
| 2000 on | 18 | 26 | 6 | 5 | 1 |
| 1975 to 1999 | 19 | 17 | 12 | 3 | 3 |
| 1926 to 1974 | 48 | 57 | 35 | 38 | 65 |
| Folios, 1894 to 1940 | 15 | 6 | 23 | 22 | 0 |

Cost: 5 hours 28 minutes for these 100 maps and OF-95-261 in one batch, up to eight at a time in 18 GB, and some 15,600 vision readings. No check failed. Two went over the 90 minutes (PP 215 and Bulletin 987), and finished all the same: the limit stopped `uv` and not the check under it.

Every plate was looked at before the run, which took 13 of 113 maps out and seven files that repeat a plate or are none.

## What was looked at

The check plots of all 106 passes, and on their plates the lines of 46 passes off the folios that rest on an allowance or were found in the less sure ways. **All but one lie on the printed ones.** PP 479 B lies on another B–B′ than its own, and passed for lying on a line between its letters with heights 202 ft off (r 0.05). It is in `sources/known_wrong.json`.
The other passes on record allowed for the same reason with r under 0.4, Bulletin 840 B and PP 495-C N, were looked at too, and lie on their printed lines (N's doubles back a little at its start).

## The maps, newest first

| Map | Year | Area | Scale | Pass | Review | Fail | No line | |
|---|---|---|---|---|---|---|---|---|
| SIM-3142 | 2011 | Big Bend National Park, Texas | 1:75,000 | 2 | 1 |  |  |  |
| OF-2006-1372 | 2006 | Edwards aquifer in northern Medina and northeastern Uvalde … | 1:75,000 | 1 |  | 1 |  |  |
| PP 765 | 1973 | Oxidized uranium ore deposits of the Tordilla … | 1:237,600 |  |  |  |  | Drill holes joined; set aside |
| Bulletin 1298 | 1972 | Northern Franklin Mountains, Texas and New Mexico | 1:24,000 | 4 | 1 |  |  |  |
| OF-66-156 | 1966 | Geologic map and sections, Study Butte mine, Terlingua … | 1:1,200 |  |  |  |  | A mine on its own grid; set aside |
| PP 479 | 1965 | Sierra Blanca area, Hudspeth County, Texas | 1:62,500 | 2 | 2 |  |  | **B lies on the wrong line** and is held out (`known_wrong.json`) |
| WSP 1584 | 1964 | Geology and ground-water resources of Uvalde County, Texas | 1:125,000 |  | 2 | 1 | 1 |  |
| WSP 1646 | 1963 | Ground-water geology of Grayson County, Texas | 1:125,000 |  |  |  | 3 |  |
| WSP 1619-J | 1963 | Ground-water geology of Edwards County, Texas | 1:127,000 |  |  |  | 1 |  |
| WSP 1612 | 1963 | Geology and ground-water resources of Hays County, Texas | 1:125,000 | 1 |  |  |  |  |
| WSP 1588 | 1963 | Ground-water geology of Bexar County, Texas | 1:125,000 |  | 1 |  | 1 |  |
| WSP 1582 | 1962 | Geology and ground-water resources of Winkler County, Texas | 1:62,800 |  |  |  | 2 |  |
| Bulletin 1096-A | 1960 | Grosvenor quadrangle, Brown and Coleman Counties, Texas | 1:31,680 |  |  |  |  | A column and an outcrop; set aside |
| WSP 1422 | 1959 | Geology and ground-water resources of Medina County, Texas | 1:95,500 | 1 | 1 |  |  |  |
| PP 312 | 1959 | Geology and quicksilver deposits of the Terlingua district, … | 1:31,680 | 1 | 1 |  | 6 |  |
| WSP 1416 | 1957 | Geology and ground-water resources of Galveston County, Texas | 1:244,000 |  |  |  |  | Well logs joined; set aside |
| Bulletin 987 | 1953 | Fluorspar deposits of the Eagle Mountains, Trans-Pecos Texas | 1:24,000 |  |  | 13 |  | Sections of mines, on plans at a far larger scale than the map's; their letters are right, their scale is not |
| WSP 1138 | 1952 | Geology and ground-water resources of Comal County, Texas, … | 1:96,000 | 1 |  |  |  |  |
| PP 215 | 1948 | Southern Guadalupe Mountains, Texas | 1:48,000 | 3 | 1 | 3 | 5 | Took over 90 minutes; finished |
| Bulletin 928-B | 1943 | Geology and ore deposits of the Shafter mining district, … | 1:7,200 |  | 1 |  |  |  |
| PP 187 | 1937 | Marathon region, Texas | 1:125,000 | 3 | 1 | 3 | 6 | Plate 21, small parallel sections, is mostly missed; L, O and P are of it, at the wrong scale |
| Folio 194 | 1914 | Van Horn folio, Texas | 1:125,000 |  |  | 6 |  | Six strips, their bases lettered 3,000 feet above sea level, not read so |
| Folio 183 | 1912 | Llano-Burnet folio, Texas | 1:125,000 | 1 | 5 | 2 |  |  |
| Folio 76 | 1902 | Austin folio, Texas | 1:125,000 |  | 2 |  |  |  |
| Folio 64 | 1900 | Uvalde folio, Texas | 1:125,000 |  | 1 |  |  |  |

**Mended on 2026-12-29, after the counts above** (`PLAN.md`): Bulletin 787 has six passes and a review, PP 555 four and two, SIM-3360 A passes, Folio 194 has three passes, Folio 207 one and two more reviews, and Folios 199 and 132 a review more each.

## Seen and not fixed

- **PP 555, Santa Rita** (New Mexico): twelve clean colored sections on one plate and four on another, and no line found for any. The most to gain on one map here.
- **Folio strips whose base isn't sea level** (Folios 194, 199 and 207, 1914 to 1917: twelve of the 22 strips that fail): their bases are lettered "3000 feet above sea level", 2,500 or another. On Folio 194 S1, the one looked into, that is read and not used: sea level is taken from where the drawing ends. The strips are thin, drawn in black patterns, and their surface jumps between pieces as well.
- **Bulletin 987** (Texas), thirteen fails: detailed plans of mines, their lines and letters found, placed at the map's scale where the plans' own is far larger (plate 17's A is some 450 m long by its height scale, and was laid over 8.6 km).
- **A line on the wrong map** (PP 479 B): a section B–B′–B″ of one map found a B–B′ on the other. A drawing with a letter in the middle is not a B–B′, and an r near 0 along 750 ft of relief should hold a section for review.
- **Bulletin 787** (Mogollon, New Mexico): B, D, E and H fit at r 0.96 to 0.98 when slid 150 to 170 m along their lines, all the same way: the map lies that far off, and four fails would be mended by moving it.
- **A frame taken for a line** (SIM-3360 A): the box round a figure, followed round three corners.
- **Sections missed whole**: Folio 79's three strips, HA-279's four (its plate is stored sideways), OF-77-240's, two on Bulletin 658's plate 5, WSP 639's plate 3, and most of PP 187's plate 21.
- **`tools/recheck.py`'s time limit** stopped `uv` and left the check running, outside the memory count. Mended after the run.
