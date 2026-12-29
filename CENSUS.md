# Census: published maps with cross sections, by state

What there is to work through. Every map in NGMDB's MapView catalog at 1:250,000 or more detailed
whose sheet listing says it carries a cross section, counted by state, by who owns it and by series.
`tools/census.py` makes this file and the worklists in `census/`; don't edit them by hand.

## How it was counted

- NGMDB's MapView API lists 29,019 maps for the fifty states and Puerto Rico. 28,400 are at
  1:250,000 or more detailed; coarser maps are regional compilations and are left out.
- Each detailed map's sheet listing was read for its content tags and its state. 9,454 list a
  cross section on at least one sheet.
- A map that covers two states counts in both, so the state rows add up to more than the total.
- The tag comes from NGMDB's catalogers and is nearly always right, but it says the map has a
  section, not that a usable file of the plate is openly downloadable. See "What we can get" below.
- Owner is the publisher: USGS; a state's geological survey under whatever name it had (and a few
  other state agencies); another federal agency; or other (universities, societies, foundations).
- State is from the sheet listing, or from the title where the listing has none.
- "Quadrangles" counts editions of one map once (8,996 of the 9,454).

## By owner

| Owner | Maps with sections | Since 2000 | At 1:24,000 or more detailed |
|---|---|---|---|
| USGS | 3,787 | 292 | 2,277 |
| state survey | 5,519 | 3,498 | 4,190 |
| other federal | 1 | 0 | 0 |
| other | 147 | 72 | 111 |
| **All** | 9,454 | 3,862 | 6,578 |

## By state and owner

"In pipeline" is maps with a sheet in `sources/sheets.json`; "by hand" is maps we looked for and
found no usable open file of; "plate listed" is USGS maps outside both for which the Publications
Warehouse lists a plate file (see "What we can get"). The worklist has one row per map.

| State | USGS | State survey | Other | Maps | Quadrangles | In pipeline | By hand | Plate listed |
|---|---|---|---|---|---|---|---|---|
| [Utah](census/UT.csv) | 251 | 408 | 1 | 660 | 576 | 107 |  | 2 |
| [Kentucky](census/KY.csv) | 496 | 68 | 0 | 564 | 560 | 10 | 1 |  |
| [New Mexico](census/NM.csv) | 134 | 400 | 0 | 534 | 524 | 44 |  | 1 |
| [California](census/CA.csv) | 282 | 124 | 68 | 474 | 467 | 143 | 1 | 30 |
| [Colorado](census/CO.csv) | 338 | 127 | 2 | 467 | 452 | 22 | 8 | 149 |
| [Nevada](census/NV.csv) | 253 | 200 | 2 | 455 | 439 | 86 | 5 | 1 |
| [Alaska](census/AK.csv) | 213 | 150 | 1 | 364 | 342 |  |  | 112 |
| [Idaho](census/ID.csv) | 101 | 258 | 1 | 360 | 355 | 58 |  | 1 |
| [Montana](census/MT.csv) | 142 | 197 | 1 | 340 | 330 | 66 |  | 6 |
| [Arizona](census/AZ.csv) | 171 | 154 | 3 | 328 | 323 | 66 |  | 2 |
| [Missouri](census/MO.csv) | 24 | 297 | 0 | 321 | 243 | 23 |  |  |
| [Virginia](census/VA.csv) | 92 | 201 | 7 | 300 | 293 | 39 |  | 6 |
| [Oregon](census/OR.csv) | 98 | 179 | 0 | 277 | 275 | 51 |  | 2 |
| [Wyoming](census/WY.csv) | 221 | 44 | 1 | 266 | 253 | 72 |  | 3 |
| [Washington](census/WA.csv) | 121 | 126 | 0 | 247 | 242 | 73 |  | 4 |
| [Pennsylvania](census/PA.csv) | 101 | 125 | 0 | 226 | 222 | 35 | 2 | 1 |
| [Tennessee](census/TN.csv) | 58 | 160 | 2 | 220 | 218 | 38 | 5 | 2 |
| [Illinois](census/IL.csv) | 3 | 202 | 1 | 206 | 196 | 2 |  |  |
| [New Jersey](census/NJ.csv) | 29 | 173 | 1 | 203 | 180 | 13 | 11 |  |
| [North Carolina](census/NC.csv) | 34 | 131 | 8 | 173 | 167 | 25 | 5 | 1 |
| [Maryland](census/MD.csv) | 28 | 128 | 0 | 156 | 142 | 15 |  | 6 |
| [South Carolina](census/SC.csv) | 17 | 133 | 2 | 152 | 151 | 7 |  |  |
| [Mississippi](census/MS.csv) | 2 | 135 | 0 | 137 | 137 | 2 |  |  |
| [Vermont](census/VT.csv) | 41 | 90 | 1 | 132 | 128 | 25 |  | 1 |
| [Connecticut](census/CT.csv) | 84 | 37 | 2 | 123 | 114 | 19 |  | 1 |
| [Maine](census/ME.csv) | 26 | 91 | 1 | 118 | 115 | 15 |  | 1 |
| [New York](census/NY.csv) | 33 | 75 | 6 | 114 | 113 | 20 |  | 1 |
| [West Virginia](census/WV.csv) | 22 | 89 | 1 | 112 | 107 | 9 |  | 4 |
| [Iowa](census/IA.csv) | 1 | 109 | 0 | 110 | 69 |  |  |  |
| [Texas](census/TX.csv) | 34 | 73 | 0 | 107 | 107 | 25 |  |  |
| [Oklahoma](census/OK.csv) | 15 | 91 | 1 | 107 | 107 | 10 |  |  |
| [Alabama](census/AL.csv) | 13 | 86 | 4 | 103 | 103 | 9 |  |  |
| [Michigan](census/MI.csv) | 43 | 44 | 8 | 95 | 95 | 19 |  |  |
| [Massachusetts](census/MA.csv) | 82 | 2 | 0 | 84 | 79 | 19 |  | 2 |
| [South Dakota](census/SD.csv) | 32 | 52 | 0 | 84 | 80 | 25 |  |  |
| [Minnesota](census/MN.csv) | 7 | 75 | 0 | 82 | 79 | 4 |  |  |
| [Ohio](census/OH.csv) | 4 | 66 | 0 | 70 | 63 | 2 |  |  |
| [New Hampshire](census/NH.csv) | 9 | 57 | 2 | 68 | 66 | 4 |  |  |
| [Indiana](census/IN.csv) | 8 | 56 | 0 | 64 | 47 | 8 |  |  |
| [Wisconsin](census/WI.csv) | 15 | 48 | 0 | 63 | 61 | 10 |  |  |
| [Kansas](census/KS.csv) | 6 | 45 | 0 | 51 | 51 | 3 |  |  |
| [Arkansas](census/AR.csv) | 27 | 22 | 2 | 51 | 51 | 19 |  |  |
| [No state in the listing](census/unplaced.csv) | 13 | 35 | 3 | 51 | 51 |  |  | 8 |
| [Puerto Rico](census/PR.csv) | 50 | 0 | 0 | 50 | 45 |  |  | 45 |
| [Florida](census/FL.csv) | 5 | 44 | 0 | 49 | 49 | 4 |  |  |
| [Georgia](census/GA.csv) | 15 | 22 | 4 | 41 | 41 | 8 |  |  |
| [Delaware](census/DE.csv) | 0 | 41 | 0 | 41 | 41 |  |  |  |
| [Rhode Island](census/RI.csv) | 13 | 23 | 4 | 40 | 39 | 6 |  |  |
| [Nebraska](census/NE.csv) | 12 | 15 | 0 | 27 | 27 | 10 |  |  |
| [North Dakota](census/ND.csv) | 3 | 19 | 0 | 22 | 21 | 3 |  |  |
| [Hawaii](census/HI.csv) | 4 | 0 | 7 | 11 | 11 |  |  | 1 |
| [District of Columbia](census/DC.csv) | 11 | 0 | 0 | 11 | 7 | 4 |  | 4 |
| [Louisiana](census/LA.csv) | 2 | 2 | 1 | 5 | 5 | 2 |  |  |
| [U.S. Virgin Islands](census/VI.csv) | 3 | 0 | 2 | 5 | 4 |  |  | 2 |
| [American Samoa](census/AS.csv) | 0 | 0 | 2 | 2 | 2 |  |  |  |

## State surveys and other publishers

Each is a separate license question. Publishers with ten or more maps with sections.

| Publisher | Owner | Maps with sections | Since 2000 | Years | In pipeline |
|---|---|---|---|---|---|
| Utah Geological Survey | state survey | 295 | 206 | 1991 to 2026 | 6 |
| Idaho Geological Survey | state survey | 258 | 209 | 1924 to 2026 |  |
| Missouri Department of Natural Resources, Division of Geology and Land Survey | state survey | 253 | 183 | 1934 to 2021 |  |
| New Mexico Bureau of Geology and Mineral Resources | state survey | 226 | 221 | 1959 to 2026 |  |
| Illinois State Geological Survey | state survey | 203 | 175 | 1925 to 2025 |  |
| Nevada Bureau of Mines and Geology | state survey | 201 | 136 | 1963 to 2025 |  |
| Montana Bureau of Mines and Geology | state survey | 197 | 180 | 1956 to 2026 |  |
| Oregon Department of Geology and Mineral Industries | state survey | 182 | 55 | 1938 to 2026 |  |
| New Mexico Bureau of Mines and Mineral Resources | state survey | 177 | 29 | 1947 to 2005 |  |
| Alaska Division of Geological & Geophysical Surveys | state survey | 150 | 37 | 1970 to 2026 |  |
| Arizona Geological Survey | state survey | 143 | 107 | 1977 to 2026 |  |
| South Carolina Geological Survey | state survey | 133 | 110 | 1961 to 2024 |  |
| North Carolina Geological Survey | state survey | 130 | 100 | 1948 to 2024 | 7 |
| Maryland Geological Survey | state survey | 128 | 54 | 1900 to 2025 |  |
| Colorado Geological Survey | state survey | 127 | 105 | 1922 to 2025 | 6 |
| Mississippi Department of Environmental Quality, Office of Geology | state survey | 127 | 124 | 1944 to 2026 |  |
| Pennsylvania Geological Survey | state survey | 126 | 51 | 1930 to 2026 |  |
| Tennessee Division of Geology | state survey | 114 | 37 | 1925 to 2013 |  |
| Virginia Division of Mineral Resources | state survey | 99 | 5 | 1958 to 2007 |  |
| Utah Geological and Mineral Survey | state survey | 97 | 1 | 1973 to 2006 | 1 |
| Oklahoma Geological Survey | state survey | 96 | 52 | 1910 to 2025 |  |
| Washington Division of Geology and Earth Resources | state survey | 94 | 63 | 1974 to 2016 |  |
| Iowa Geological Survey | state survey | 93 | 92 | 1994 to 2025 |  |
| Virginia Division of Geology and Mineral Resources | state survey | 93 | 93 | 2007 to 2026 |  |
| New Jersey Geological Survey | state survey | 91 | 60 | 1985 to 2025 |  |
| Maine Geological Survey | state survey | 91 | 57 | 1960 to 2025 |  |
| California Division of Mines and Geology | state survey | 89 | 9 | 1955 to 2002 |  |
| Vermont Geological Survey | state survey | 89 | 44 | 1950 to 2025 |  |
| Geological Survey of Alabama | state survey | 82 | 68 | 1962 to 2026 |  |
| New Jersey Geological and Water Survey | state survey | 82 | 82 | 2011 to 2026 |  |
| West Virginia Geological and Economic Survey | state survey | 79 | 69 | 1955 to 2025 |  |
| University of Texas at Austin, Bureau of Economic Geology | state survey | 73 | 58 | 1951 to 2025 |  |
| Minnesota Geological Survey | state survey | 72 | 36 | 1936 to 2026 |  |
| Kentucky Geological Survey | state survey | 68 | 67 | 1915 to 2024 |  |
| Ohio Division of Geological Survey | state survey | 66 | 42 | 1961 to 2026 |  |
| Dibblee Geological Foundation | other | 60 | 21 | 1989 to 2007 |  |
| Indiana Geological Survey | state survey | 56 | 11 | 1955 to 2016 |  |
| South Dakota Geological Survey | state survey | 52 | 33 | 1957 to 2024 |  |
| New York State Geological Survey | state survey | 51 | 42 | 1905 to 2024 |  |
| Wisconsin Geological and Natural History Survey | state survey | 49 | 27 | 1904 to 2026 |  |
| Tennessee Geological Survey | state survey | 46 | 43 | 1964 to 2024 |  |
| Florida Geological Survey | state survey | 44 | 28 | 1978 to 2026 |  |
| Wyoming State Geological Survey | state survey | 44 | 34 | 1970 to 2023 |  |
| Kansas Geological Survey | state survey | 43 | 16 | 1942 to 2025 |  |
| Delaware Geological Survey | state survey | 42 | 24 | 1970 to 2026 |  |
| Michigan Geological Survey | state survey | 42 | 40 | 1970 to 2025 |  |
| Missouri Geological Survey | state survey | 41 | 41 | 2014 to 2025 |  |
| Connecticut Geological and Natural History Survey | state survey | 37 | 7 | 1951 to 2021 |  |
| New Hampshire Geological Survey | state survey | 28 | 26 | 1951 to 2026 |  |
| New York State Museum | state survey | 23 | 1 | 1901 to 2018 |  |
| Washington Geological Survey | state survey | 22 | 21 | 1920 to 2026 |  |
| Environmental Protection Division, Georgia Department of Natural Resources | state survey | 22 | 0 | 1928 to 1997 |  |
| Rhode Island Water Resources Coordinating Board | state survey | 22 | 0 | 1959 to 1964 |  |
| Arkansas Geological Survey | state survey | 22 | 22 | 2020 to 2026 |  |
| California Division of Mines | state survey | 21 | 0 | 1925 to 1961 |  |
| Geological Society of America | other | 18 | 6 | 1944 to 2014 |  |
| Utah Geological and Mineralogical Survey | state survey | 18 | 0 | 1958 to 1985 |  |
| North Dakota Geological Survey | state survey | 18 | 7 | 1965 to 2023 |  |
| New Hampshire State Planning and Development Commission | state survey | 17 | 0 | 1935 to 1956 |  |
| Iowa Geological and Water Survey | state survey | 15 | 15 | 2010 to 2013 |  |
| California Geological Survey | state survey | 12 | 10 | 1954 to 2026 |  |
| Washington Division of Mines and Geology | state survey | 10 | 0 | 1962 to 1972 |  |
| New Hampshire Department of Resources & Economic Development | state survey | 10 | 0 | 1963 to 1981 |  |
| University of Nebraska Conservation and Survey Division | state survey | 10 | 10 | 2007 to 2022 |  |
| Virginia Geological Survey | state survey | 10 | 0 | 1922 to 1957 |  |

69 more publishers have fewer than ten each, 138 maps in all.

## USGS maps by series

| Series | Maps with sections | Years | In pipeline | By hand |
|---|---|---|---|---|
| Geologic Quadrangle Map | 1,308 | 1949 to 2013 | 24 | 22 |
| Open-File Report | 492 | 1949 to 2026 | 265 | 8 |
| Miscellaneous Investigations Series Map | 340 | 1973 to 2003 | 53 | 4 |
| Bulletin | 290 | 1896 to 1996 | 215 |  |
| Professional Paper | 261 | 1904 to 2010 | 186 |  |
| Miscellaneous Geologic Investigations Map | 218 | 1956 to 1998 | 21 | 3 |
| Miscellaneous Field Studies Map | 163 | 1971 to 2001 | 27 |  |
| Geologic Atlas of the United States Folio | 148 | 1894 to 1945 | 132 |  |
| Scientific Investigations Map | 139 | 2004 to 2025 | 112 |  |
| Mineral Investigations Field Studies Map | 116 | 1950 to 1973 | 12 |  |
| Water-Supply Paper | 103 | 1915 to 1989 | 85 |  |
| Oil and Gas Investigations Map | 82 | 1943 to 1966 | 1 |  |
| Coal Investigations Map | 61 | 1951 to 1993 | 53 |  |
| Geologic Investigations Series Map | 44 | 1998 to 2007 | 36 | 1 |

## By decade, scale and kind

| Decade | USGS | State survey | Other | All |
|---|---|---|---|---|
| 1890s | 52 | 0 | 0 | 52 |
| 1900s | 81 | 13 | 0 | 94 |
| 1910s | 36 | 15 | 0 | 51 |
| 1920s | 32 | 25 | 0 | 57 |
| 1930s | 37 | 26 | 1 | 64 |
| 1940s | 68 | 36 | 10 | 114 |
| 1950s | 350 | 137 | 13 | 500 |
| 1960s | 1,130 | 318 | 4 | 1,452 |
| 1970s | 849 | 336 | 3 | 1,188 |
| 1980s | 421 | 458 | 4 | 883 |
| 1990s | 439 | 657 | 41 | 1,137 |
| 2000s | 166 | 1,398 | 34 | 1,598 |
| 2010s | 95 | 1,384 | 23 | 1,502 |
| 2020s | 31 | 716 | 15 | 762 |

| Scale | Maps with sections |
|---|---|
| 1:24,000 or more detailed | 6,578 |
| to 1:62,500 | 1,544 |
| to 1:100,000 | 746 |
| to 1:250,000 | 586 |

| Bedrock or surficial (NGMDB's word) | Maps with sections |
|---|---|
| Bedrock | 7,462 |
| not said | 1,011 |
| Surficial | 912 |
| Bedrock and Surficial | 69 |

## What we can get

1250 of the 9,454 maps are in the pipeline.

- **USGS.** Public domain. NGMDB has a full scan of nearly every map behind a download form that
  this project does not automate; a person can fetch them. What can be fetched without a person is
  what the Publications Warehouse (pubs.usgs.gov) holds, counted below.
- **State surveys.** Most offer free downloads from their own sites. Their licenses differ and are
  not verified, so nothing from them is released yet. Their `file` column says `not checked`:
  nobody has looked for an open download of those.

### What the Publications Warehouse lists for the USGS maps

`tools/census.py files` asked the Warehouse's open API for the record of 3,787 of the
3,787 USGS maps with sections (last on 2026-12-09). The `file` column of the worklists has the
answer for each map and `open_files` the files' addresses.

- **Plate file listed**: the record lists one or more plates or sheets as PDFs.
- **Files on its index page**: the record points at a page on pubs.usgs.gov that links PDFs or ZIPs
  (maps since about 2000).
- **A document only**: one PDF, and its size was asked for. Under 1 MB it is a scan of the map's
  envelope or pamphlet, not the map: all 21 such files opened by hand were (`sources/unavailable.json`).
  A larger one can hold the plates as pages, as Bulletins and Professional Papers often do, or be
  a pamphlet without its plates, as the 4 opened by hand were. None was opened here.
- **A record with no file**, or **no record found** under the map's series number.

A listed file has not been opened. It may be a plate without the section, or a small scan.
`bsgx fetch` and `bsgx inspect` are what tell, and a map counts as in the pipeline only after them.

| Series | Maps | Plate file listed | Files on its index page | A document, 1 MB or more | A document under 1 MB | Record, no file | No record |
|---|---|---|---|---|---|---|---|
| Geologic Quadrangle Map | 1,308 | 34 | 3 | 10 | 1,181 | 80 |  |
| Open-File Report | 492 | 333 | 44 | 14 | 12 | 81 | 8 |
| Miscellaneous Investigations Series Map | 340 | 65 | 10 | 5 | 4 | 256 |  |
| Bulletin | 290 | 273 |  | 15 |  |  | 2 |
| Professional Paper | 261 | 232 | 7 | 18 |  | 1 | 3 |
| Miscellaneous Geologic Investigations Map | 218 | 47 |  | 2 | 19 | 150 |  |
| Miscellaneous Field Studies Map | 163 | 54 | 2 | 3 | 1 | 103 |  |
| Geologic Atlas of the United States Folio | 148 | 148 |  |  |  |  |  |
| Scientific Investigations Map | 139 | 65 | 71 | 1 | 1 |  | 1 |
| Mineral Investigations Field Studies Map | 116 | 12 |  |  |  | 104 |  |
| Water-Supply Paper | 103 | 99 |  | 3 | 1 |  |  |
| Oil and Gas Investigations Map | 82 | 4 |  | 1 |  | 77 |  |
| Coal Investigations Map | 61 | 60 |  |  |  | 1 |  |
| Geologic Investigations Series Map | 44 | 10 | 31 | 1 |  | 2 |  |
| other series | 22 | 8 | 2 | 4 |  | 2 | 6 |
| **All** | 3,787 | 1,444 | 170 | 77 | 1,219 | 857 | 20 |

385 USGS maps outside the pipeline have a plate file or an index
page with files. 2 records were matched by series number alone, with a title that differs
from NGMDB's and no link back to it; the worklists say which.

### Maps to download by hand

Maps with cross sections that we looked for and found no usable open file of. Each has a full scan
on its NGMDB page. Put the file in `~/bsg-cross/sheets/<ngmdb_id>/` and add it to `sources/sheets.json`.
The list is `sources/unavailable.json`; it grows as states are worked through.

| State | Map | Year | Title | What the open file is | NGMDB |
|---|---|---|---|---|---|
|  | OF-99-175 | 1,999 | Digital geologic map of parts of the Cades Cove and Calderwood quadran | pamphlet or no file | [62512](https://ngmdb.usgs.gov/Prodesc/proddesc_62512.htm) |
| CA | GQ-1532 | 1,981 | Geologic map of the Telescope Peak quadrangle, California | envelope scan | [3](https://ngmdb.usgs.gov/Prodesc/proddesc_3.htm) |
| CO | GQ-788 | 1,969 | Geologic map of the Maroon Bells quadrangle, Pitkin and Gunnison Count | envelope scan | [2090](https://ngmdb.usgs.gov/Prodesc/proddesc_2090.htm) |
| CO | GQ-863 | 1,970 | Geologic map of the Hayden Peak quadrangle, Pitkin and Gunnison Counti | envelope scan | [2165](https://ngmdb.usgs.gov/Prodesc/proddesc_2165.htm) |
| CO | GQ-932 | 1,972 | Geologic map of the Highland Peak quadrangle, Pitkin County, Colorado | envelope scan | [2232](https://ngmdb.usgs.gov/Prodesc/proddesc_2232.htm) |
| CO | GQ-933 | 1,971 | Geologic map of the Aspen quadrangle, Pitkin County, Colorado | envelope scan | [2233](https://ngmdb.usgs.gov/Prodesc/proddesc_2233.htm) |
| CO | GQ-967 | 1,972 | Geologic map of the Woody Creek quadrangle, Pitkin and Eagle Counties, | envelope scan | [2266](https://ngmdb.usgs.gov/Prodesc/proddesc_2266.htm) |
| CO | I-1909 | 1,989 | Geologic map of the Mount Jackson quadrangle and the eastern part of C | pamphlet or no file | [9998](https://ngmdb.usgs.gov/Prodesc/proddesc_9998.htm) |
| CO | I-563 | 1,969 | Geologic map and sections of the southwest quarter of the Dillon quadr | pamphlet or no file | [9350](https://ngmdb.usgs.gov/Prodesc/proddesc_9350.htm) |
| CO | OF-97-738 | 1,997 | Geologic map of the Dillon quadrangle, Summit and Grand Counties, Colo | pamphlet only | [18844](https://ngmdb.usgs.gov/Prodesc/proddesc_18844.htm) |
| KY | GQ-569 | 1,966 | Geologic map of the Adairville quadrangle, Kentucky-Tennessee | another map's plates | [1882](https://ngmdb.usgs.gov/Prodesc/proddesc_1882.htm) |
| NC | OF-2000-261 | 2,000 | Geology of the Mount Le Conte 7.5-minute quadrangle, Great Smoky Mount | pamphlet or no file | [34292](https://ngmdb.usgs.gov/Prodesc/proddesc_34292.htm) |
| NC | OF-2004-1075 | 2,004 | Bedrock geology and mineral resources of the Knoxville 1 degree X 2 de | pamphlet or no file | [63783](https://ngmdb.usgs.gov/Prodesc/proddesc_63783.htm) |
| NC | OF-95-264 | 1,995 | Preliminary geologic map of the Great Smoky Mountains National Park wi | pamphlet or no file | [19335](https://ngmdb.usgs.gov/Prodesc/proddesc_19335.htm) |
| NC | OF-98-32 | 1,998 | Geologic map of the Mount Le Conte 7.5-minute quadrangle, Great Smoky  | pamphlet or no file | [19422](https://ngmdb.usgs.gov/Prodesc/proddesc_19422.htm) |
| NC | OF-99-175 | 2,000 | Geologic map of parts of the Cades Cove and Calderwood quadrangles, Te | pamphlet or no file | [34514](https://ngmdb.usgs.gov/Prodesc/proddesc_34514.htm) |
| NJ | GQ-1585 | 1,985 | Geologic map of the Blairstown quadrangle, Warren County, New Jersey [ | envelope scan | [1113](https://ngmdb.usgs.gov/Prodesc/proddesc_1113.htm) |
| NJ | GQ-1671 | 1,989 | Bedrock geologic map of the Stanhope quadrangle, Sussex and Morris Cou | envelope scan | [1185](https://ngmdb.usgs.gov/Prodesc/proddesc_1185.htm) |
| NJ | GQ-1700 | 1,992 | Bedrock geologic map of the Branchville quadrangle, Sussex County, New | envelope scan | [1208](https://ngmdb.usgs.gov/Prodesc/proddesc_1208.htm) |
| NJ | GQ-1703 | 1,992 | Bedrock geologic map of the Newton West quadrangle, Sussex and Warren  | envelope scan | [1210](https://ngmdb.usgs.gov/Prodesc/proddesc_1210.htm) |
| NJ | GQ-1707 | 1,993 | Bedrock geologic map of the Newton East quadrangle, Sussex County, New | envelope scan | [245](https://ngmdb.usgs.gov/Prodesc/proddesc_245.htm) |
| NJ | GQ-1717 | 1,993 | Bedrock geologic map of the Tranquility quadrangle, Warren, Sussex, an | envelope scan | [1221](https://ngmdb.usgs.gov/Prodesc/proddesc_1221.htm) |
| NJ | GQ-1741 | 1,994 | Bedrock geologic map of the Washington quadrangle, Warren, Hunterdon,  | envelope scan | [246](https://ngmdb.usgs.gov/Prodesc/proddesc_246.htm) |
| NJ | GQ-595 | 1,967 | Geologic map of the Bloomsbury quadrangle, New Jersey | envelope scan | [1908](https://ngmdb.usgs.gov/Prodesc/proddesc_1908.htm) |
| NJ | I-1530 | 1,985 | Geologic map of the eastern parts of the Belvidere and Portland quadra | envelope scan or no file | [9297](https://ngmdb.usgs.gov/Prodesc/proddesc_9297.htm) |
| NJ | I-2540-C | 2,002 | Surficial geologic map of northern New Jersey | pamphlet only | [52731](https://ngmdb.usgs.gov/Prodesc/proddesc_52731.htm) |
| NJ | OF-95-543-B | 1,995 | Surficial geologic map of the northern sheet, New Jersey | pamphlet only | [18507](https://ngmdb.usgs.gov/Prodesc/proddesc_18507.htm) |
| NV | GQ-157 | 1,961 | Geology of the Bare Mountain quadrangle, Nevada | envelope scan | [606](https://ngmdb.usgs.gov/Prodesc/proddesc_606.htm) |
| NV | GQ-439 | 1,965 | Geologic map of the Topopah Spring SW quadrangle, Nye County, Nevada | envelope scan | [906](https://ngmdb.usgs.gov/Prodesc/proddesc_906.htm) |
| NV | GQ-883 | 1,970 | Geologic map of the Lathrop Wells quadrangle, Nye County, Nevada | envelope scan | [2185](https://ngmdb.usgs.gov/Prodesc/proddesc_2185.htm) |
| NV | I-2305 | 1,993 | Geologic map of the central and northern Funeral Mountains and adjacen | NGMDB form only | [10232](https://ngmdb.usgs.gov/Prodesc/proddesc_10232.htm) |
| NV | I-2755 | 2,002 | Geologic map of the Yucca Mountain region, Nye County, Nevada | GIS files only | [52803](https://ngmdb.usgs.gov/Prodesc/proddesc_52803.htm) |
| PA | GQ-908 | 1,971 | Geologic map of the Bushkill quadrangle, Pennsylvania-New Jersey | envelope scan | [2209](https://ngmdb.usgs.gov/Prodesc/proddesc_2209.htm) |
| PA | I-552 | 1,969 | Geologic map and sections of parts of the Portland and Belvidere quadr | envelope scan or no file | [9340](https://ngmdb.usgs.gov/Prodesc/proddesc_9340.htm) |
| TN | GQ-130 | 1,960 | Geology of the Wildwood quadrangle, Tennessee | envelope scan | [577](https://ngmdb.usgs.gov/Prodesc/proddesc_577.htm) |
| TN | GQ-131 | 1,960 | Geology of the Blockhouse quadrangle, Tennessee | envelope scan | [578](https://ngmdb.usgs.gov/Prodesc/proddesc_578.htm) |
| TN | GQ-163 | 1,962 | Geology of the Maryville quadrangle, Tennessee | envelope scan | [612](https://ngmdb.usgs.gov/Prodesc/proddesc_612.htm) |
| TN | I-654 | 1,971 | Geologic map of the Knoxville quadrangle, North Carolina, Tennessee, a | pamphlet or no file | [9432](https://ngmdb.usgs.gov/Prodesc/proddesc_9432.htm) |
| TN | OF-2005-1225 | 2,005 | Geologic map of the Great Smoky Mountains National Park region, Tennes | pamphlet or no file | [73809](https://ngmdb.usgs.gov/Prodesc/proddesc_73809.htm) |
