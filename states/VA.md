# Virginia

USGS maps with a plate on the Publications Warehouse, newest first (`tools/state.py`). Run on 2026-12-28 in one go with Maryland, West Virginia and the District of Columbia
(Blake: "Let's do mid Atlantic"), with the pipeline as it was at 8d58d52, nothing fixed on the way. What holds for the four together is here.

**37 maps, 112 sections: 42 pass, 47 are reviews, 7 fail and 16 have no line.** 3 of the maps gave no section.

**The four together: 62 maps, 170 sections: 65 pass, 72 are reviews, 14 fail and 19 have no line.**

| Published | Maps | Pass | Review | Fail | No line |
|---|---|---|---|---|---|
| 2000 on | 18 | 14 | 17 | 2 | 0 |
| 1975 to 1999 | 21 | 15 | 12 | 5 | 10 |
| 1950 to 1974 | 8 | 15 | 9 | 2 | 9 |
| Folios, 1894 to 1912 | 15 | 21 | 34 | 5 | 0 |

Cost: 3 hours for all 62 maps in one batch, six at a time in 16 GB, and some 7,000 vision readings; 1.35 GB fetched.

## What was looked at

The check plots of every pass, and on their plates the lines of the 22 passes off the folios that rest on an allowance or were found in the less sure ways. **All 22 lines lie on the printed ones.**
One pass has its heights wrong: I-2607 D, on the sheet of the Fredericksburg quadrangle, 115 ft too low, for its axis was taken from section A beside it, whose sea level stands elsewhere on the page.
It passed because it fits where it lies better than anywhere near. It is in `sources/known_wrong.json`.

## The maps, newest first

| Map | Year | Area | Scale | Pass | Review | Fail | No line | |
|---|---|---|---|---|---|---|---|---|
| SIM-3533 | 2025 | Buckner 7.5-minute quadrangle, Louisa County, Virginia | 1:24,000 | 2 | 2 |  |  | C and D are in the right place: C unnamed, D with rock read under a tenth of its line |
| OF-2019-1110 | 2020 | Lahore 7.5-minute quadrangle, Orange, Spotsylvania, and … | 1:24,000 |  | 1 |  |  |  |
| SIM-3429 | 2019 | Ferncliff and Louisa quadrangles, Louisa, Fluvanna, and … | 1:24,000 |  | 2 |  |  | Its rocks' symbols (ꞒZb, ꞒZsm) aren't in the legend as read |
| SIM-3407 | 2018 | Hayfield quadrangle, Frederick County, Virginia | 1:24,000 | 2 |  |  |  |  |
| OF-2012-1190 | 2012 | Stanardsville 7.5' quadrangle, Greene and Madison Counties, … | 1:24,000 | 2 |  |  |  |  |
| OF-2009-1153 | 2009 | Shenandoah National Park region, Virginia | 1:100,000 | 1 | 1 | 1 |  | The sections are drawn 300 to 550 ft above the ground on the sheet itself. D is missed |
| SIM-2889 | 2007 | Frederick 30' x 60' quadrangle, Maryland, Virginia, and West … | 1:100,000 | 2 |  |  |  |  |
| I-2553 | 2007 | Loudoun County, Virginia | 1:50,000 |  | 1 |  |  |  |
| OF-2005-1331 | 2006 | National Parks in the National Capital region, Washington, … | 1:66,700 |  | 3 |  |  | On flat ground at 1:66,700 |
| OF-2005-1025 | 2006 | Colonial Beach South 7.5-minute quadrangle, Virginia | 1:24,000 | 1 |  |  |  |  |
| OF-99-423 | 2006 | Green Bay 7.5-minute quadrangle, Prince Edward County, Virginia | 1:24,000 |  |  |  |  | Its two sections, plain on plate 2, are missed: no frame found, their left scale cut off ("A LEVEL") |
| GQ-1800 | 2003 | Buckeystown quadrangle, Frederick and Montgomery Counties, … | 1:24,000 | 1 | 2 |  |  | Low relief; most fit best 130 to 220 m along |
| OF-2002-437 | 2002 | Digital geologic map and database of the Frederick 30 X 60 … | 1:100,000 | 1 |  | 1 |  | The digital edition of what became SIM-2889, whose A is the same section |
| I-2607 | 2000 | Fredericksburg 30' X 60' quadrangle, Virginia and Maryland | 1:100,000 | 1 | 3 |  |  | D's heights were read off A's axis beside it: 115 ft too low, held out (`known_wrong.json`) |
| GQ-1803 | 1999 | Middletown quadrangle, Frederick, Shenandoah, Warren … | 1:24,000 | 2 | 1 |  |  |  |
| OF-95-577 | 1995 | Piedmont geology of the Stafford, Storck, Salem Church, and … | 1:24,000 |  |  |  | 5 | Five sections, no line on any of its four plates |
| OF-95-629 | 1995 | Muddy Creek drainage basin within the Singers Glen … | 1:24,000 | 1 |  |  |  |  |
| MF-2229 | 1994 | Robertson River igneous suite, Blue Ridge province, northern … | 1:100,000 | 1 |  |  | 1 | A is drawn much simplified, on its printed line |
| MF-2173 | 1991 | Loudoun County, Virginia, part of the Harpers Ferry quadrangle | 1:24,000 | 3 | 2 | 1 |  |  |
| MF-2112 | 1990 | Hydrogeologic setting of springs on Short Hill Mountain, … | 1:24,000 |  |  |  |  | Schematic drawings of springs, no heights; set aside |
| PP 1371 | 1987 | Geology and mineral deposits of the Roseland district of … | 1:24,000 | 1 |  |  |  |  |
| GQ-1601 | 1986 | Annandale quadrangle, Fairfax and Arlington Counties, and … | 1:24,000 | 1 |  |  |  |  |
| I-1423 | 1985 | Folio of geologic and hydrologic maps for land-use planning … | 1:48,000 | 1 |  |  | 1 |  |
| OF-79-528 | 1979 | Honaker quadrangle, Virginia [Russell, Tazewell and Buchanan … | 1:24,000 |  |  |  |  | One hand-drawn section across the quadrangle, on a dark scan: missed |
| Open-File Report 75-254 | 1975 | Annandale quadrangle, Virginia | 1:24,000 |  | 1 |  |  | The earlier edition of GQ-1601 |
| Bulletin 1265 | 1969 | Ancient lavas in Shenandoah National Park, near Luray, Virginia | 1:125,000 | 3 |  |  |  |  |
| Bulletin 1142-B | 1963 | Ewing quadrangle, Kentucky and Virginia | 1:24,000 |  | 1 |  |  |  |
| Bulletin 1122-G | 1963 | Geologic setting of the Hamme tungsten district, North … | 1:48,000 |  | 1 |  |  |  |
| Bulletin 990 | 1954 | Geology and oil resources of the Jonesville district, Lee … | 1:24,000 | 6 | 2 |  | 1 | Two maps, laid by old topographic maps where the sheet's edges didn't serve |
| Bulletin 1008 | 1954 | Geology and mineral deposits of the James River - Roanoke … | 1:62,500 |  |  | 1 | 2 | Manganese mines, twelve plates |
| PP 230 | 1950 | Elkton area, Virginia | 1:31,250 | 4 | 5 | 1 | 6 | Fifteen sections; six have no line and fit nothing straight |
| Folio 61 | 1899 | Monterey folio, Virginia-West Virginia | 1:125,000 | 3 | 3 |  |  |  |
| Folio 59 | 1899 | Bristol folio, Virginia-Tennessee | 1:125,000 | 1 | 3 |  |  |  |
| Folio 44 | 1897 | Tazewell folio, Virginia-West Virginia | 1:125,000 |  | 4 |  |  |  |
| Folio 26 | 1896 | Pocahontas folio, Virginia-West Virginia | 1:125,000 |  | 4 | 1 |  | S4 and S5 have a base read 1,100 and 2,400 ft off |
| Folio 14 | 1894 | Staunton folio, Virginia-West Virginia | 1:125,000 | 2 | 1 |  |  |  |
| Folio 10 | 1894 | Harpers Ferry folio, Virginia-Maryland-West Virginia | 1:125,000 |  | 4 | 1 |  | Two of the strips (S1, S3) have no unit named |

## Seen and not fixed

- **A section's axis taken from the drawing beside it** (I-2607 D): two drawings side by side at different heights on the page. The allowance for a section that fits where it lies asks nothing of a constant error as large as half the relief.
- **Plain sections missed**: OF-99-423's two, OF-79-528's one, OF-2009-1153 D.
- **Folio strips' heights**: Folio 26 S4 and S5, Folio 160 S1, Folio 70 S2 have a base read wrongly.
- **Folios of the Appalachians are held by low relief**: many strips fit at r 0.7 to 0.9 with under 2,300 ft of relief, and stay reviews.
- **No line**: OF-95-577 (five sections) and PP 230 (six) are most of the sections with none.
- **No legend read** on I-920-A, OF-90-654 and OF-98-757, each otherwise in the right place.
- **One sheet in two files**: OF-2005-1331 and GQ-1800 came as a full and a reduced file, and had their sections twice. Each has one file now; `tools/state.py` doesn't notice.
- **Two editions of one map** both count: OF-2002-437 and SIM-2889; OF 75-254 and GQ-1601.
