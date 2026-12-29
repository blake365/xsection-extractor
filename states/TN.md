# Tennessee

USGS maps with a plate on the Publications Warehouse, newest first (`tools/state.py`). Run on 2026-12-28 in one go with North and South Carolina, Georgia, Alabama, Florida, Mississippi and Kentucky
(Blake: "lets prepare a southeastern states batch to run"), with the pipeline as it was at 27f6b1e, nothing fixed on the way. What holds for the eight together is here.

**29 maps run, 88 sections: 25 pass, 42 are reviews, 12 fail and 9 have no line.** 2 maps of them gave no section. 2 more maps had nothing to find and are set aside, not run.

**The eight together: 74 maps, 228 sections: 71 pass, 103 are reviews, 30 fail and 24 have no line.**

| Published | Maps | Pass | Review | Fail | No line |
|---|---|---|---|---|---|
| 2000 on | 13 | 17 | 5 | 0 | 0 |
| 1975 to 1999 | 11 | 11 | 12 | 4 | 0 |
| 1926 to 1974 | 24 | 10 | 17 | 7 | 24 |
| Folios, 1894 to 1940 | 26 | 33 | 69 | 19 | 0 |

Cost: 3 hours 50 minutes for the 74 maps in one batch, six at a time in 16 GB, and some 10,600 vision readings; 1.8 GB fetched.

Every plate was looked at before the run (contact sheets), which took eight of 82 maps out: seven with nothing to find, and GQ-569 (Adairville, Kentucky), for which the Warehouse has the plates of GQ-596, Mount Tyndall, Colorado.
Two maps' reduced second copies of a plate were left out (I-2502, OF-95-261).

## What was looked at

The check plots of all 71 passes, and on their plates the lines of the 16 passes off the folios that rest on an allowance or were found in the less sure ways. **All 16 lines lie on the printed ones.**
One pass has its heights wrong: I-2175 E, 656 ft too low, for its axis was taken from section D beside it. It is in `sources/known_wrong.json`. It is the second of its kind after I-2607 D; the other 2,592 framed sections on record were
searched for the same, and no other has it.

## The maps, newest first

| Map | Year | Area | Scale | Pass | Review | Fail | No line | |
|---|---|---|---|---|---|---|---|---|
| SIR-2024-5089 | 2024 | Mapping karst groundwater flow paths and delineating … | 1:42,100 |  |  |  |  | A map of recharge areas; set aside |
| SIM-2839 | 2004 | Northeast Memphis quadrangle, Shelby County, Tennessee | 1:24,000 | 1 |  |  |  |  |
| SIM-2837 | 2004 | Germantown quadrangle, Shelby County, Tennessee | 1:24,000 | 1 |  |  |  |  |
| SIM-2836 | 2004 | Ellendale quadrangle, Shelby County, Tennessee | 1:24,000 | 1 |  |  |  |  |
| SIM-2823 | 2004 | Southwest Memphis quadrangle, Shelby County, Tennessee, and … | 1:24,000 | 1 |  |  |  |  |
| SIM-2822 | 2004 | Southeast Memphis quadrangle, Shelby County, Tennessee | 1:24,000 | 2 |  |  |  | The Warehouse's link is dead; the file is on the map's own page |
| PP 615 | 1970 | Grandfather Mountain window and vicinity, North Carolina and … | 1:62,500 |  |  |  | 1 | Its fence of sections (plate 2) is missed |
| OF-68-128 | 1968 | Ducktown, Isabella, and Persimmon Creek quadrangles, … | 1:48,000 |  |  |  |  | Two sheets of sections of the same quadrangles: missed |
| PP 572 | 1968 | Geology and coal resources of the Elk Valley area, Tennessee … | 1:24,000 | 2 | 1 |  | 1 |  |
| PP 524-C | 1966 | Interpretation of Cumberland escarpment and Highland rim, … | 1:24,000 |  |  |  |  | One map, no section on the plate; set aside |
| OF-64-77 | 1964 | Geologic maps and sections of the Ducktown, Isabella, and … | 1:24,000 |  |  |  |  | Sections under each of its three maps, on dark scans: missed |
| WSP 1764 | 1964 | Ground-water geology of the Dickson, Lawrenceburg, and … | 1:31,680 |  |  |  | 5 | Five sections, their lines turned down by the ground |
| Bulletin 1121-D | 1962 | Linville quadrangle, North Carolina - Tennessee, a … | 1:62,500 |  | 2 |  |  |  |
| PP 311 | 1960 | Northeasternmost Tennessee, with a section on the … | 1:48,000 |  | 1 | 1 |  | Plate 17, dozens of parallel sections numbered and set at a slant, is missed; the two on record are of the river gorges |
| C-40 | 1958 | Geology and coal resources of the Ivydell quadrangle, … | 1:24,000 |  | 1 |  |  |  |
| C-39 | 1957 | Geology and coal resources of the Pioneer quadrangle, Scott … | 1:24,000 | 1 | 1 |  |  |  |
| PP 139 | 1926 | Geology and ore deposits of the Ducktown mining district, … | 1:36,000 |  | 3 |  | 2 |  |
| Folio 151 | 1907 | Roan Mountain folio, Tennessee-North Carolina | 1:125,000 | 4 | 4 |  |  |  |
| Folio 118 | 1905 | Greeneville folio, Tennessee-North Carolina | 1:125,000 | 2 | 1 | 2 |  | S3's heights are 1,460 ft off, S2's 420 |
| Folio 75 | 1901 | Maynardville folio, Tennessee | 1:125,000 |  | 4 |  |  |  |
| Folio 53 | 1899 | Standingstone folio, Tennessee | 1:125,000 |  | 1 | 1 |  | S2's heights are 6,160 ft off |
| Folio 40 | 1897 | Wartburg folio, Tennessee | 1:125,000 |  | 4 |  |  |  |
| Folio 33 | 1896 | Briceville folio, Tennessee | 1:125,000 |  | 6 | 1 |  |  |
| Folio 27 | 1896 | Morristown folio, Tennessee | 1:125,000 | 1 | 5 | 1 |  | S1's heights are 2,570 ft off |
| Folio 25 | 1896 | Loudon folio, Tennessee | 1:125,000 |  |  | 5 |  | Drawn some 1,200 to 1,400 ft too high over the sea level it prints: the folio's own error |
| Folio 22 | 1895 | McMinnville folio, Tennessee | 1:125,000 | 1 |  |  |  |  |
| Folio 21 | 1895 | Pikeville folio, Tennessee | 1:125,000 |  | 2 |  |  |  |
| Folio 20 | 1895 | Cleveland folio, Tennessee | 1:125,000 | 1 | 4 |  |  |  |
| Folio 8 | 1894 | Sewanee folio, Tennessee | 1:125,000 | 1 | 1 |  |  |  |
| Folio 6 | 1894 | Chattanooga folio, Tennessee | 1:125,000 | 2 |  |  |  |  |
| Folio 4 | 1894 | Kingston folio, Tennessee | 1:125,000 | 4 | 1 | 1 |  |  |

## Seen and not fixed

- **More reviews than in other groups**, 45%: the folios have 121 of the 228 sections, and of their 69 reviews 60 are held by placement, 42 for nothing but low relief (half have under 710 ft; the mid-Atlantic's 1,610). The geology of 49 of the 69 passes.
- **Folio strips' sea level**: 12 of the 19 strips that fail sit 750 to 6,160 ft off, and in none of the 12 was sea level read at its printed label: it was taken from where the drawing ends, the depth other strips have, or a mark. **Looked at and partly mended that evening** (`PLAN.md`): three were strips without a label, which now take the depth lettered on their sheet's others. Folio 25's five are the folio's own: "Sea Level" is printed at the base of its drawings, which stand 2,200 to 2,300 ft over it where the ground is at some 900 to 1,100. The rest are strips whose drawing is misread (Folios 27 S1, 47 S1, 53 S2, 90 S1).
- **PP 311's plate 17**: dozens of parallel sections across northeasternmost Tennessee, each numbered at its end, none read. The most to gain on one map here.
- **An axis taken from the drawing beside it** (I-2175 E; mended that evening, now 62 ft low): a height axis that stands outside a section's own frame, with another drawing's frame between, is not its own. The allowance `on_line` let it through at 688 ft RMSE, half the relief.
- **A check that stops** (OF-95-261; mended that evening, but the map takes over 45 minutes): `check._readings`' `fit_r` compares a line with the ground where there is none, and `compare` fails on nothing to compare. The map is not finished.
- **Plain sections missed**: OF-64-77 and OF-68-128 (Ducktown), I-2175 D, four of I-2502's eight.
- **Ground-water reports**: 18 of the 24 sections with no line are on four of them (WSP 1417, 1606, 1763, 1764).
