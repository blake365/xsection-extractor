# California

USGS maps with a plate on the Publications Warehouse, newest first
(`tools/state.py`), the whole state before anything is fixed (Blake,
2026-12-09). Run on 2026-12-27, with the pipeline as it was at 3c6deed. Every
map is a first run, but for the 18 that ran out of time and were run again, and four more checked again at the end (below).

California has 474 maps with sections. 164 of the USGS ones have a listed plate, are the
newest edition of their quadrangle and were not yet in the pipeline.

**25 of the 164 are set aside unfetched** (`sources/set_aside.json`, `sea_floor`): the California State Waters
Map Series, some ten sheets each. Every sheet NGMDB lists with a cross section was looked at (59): seismic-reflection
profiles in travel time, a profile of the sea floor's depth, sediment thickness. None is a section of named units.

**The other 139 were all run. 522 records on 128 maps: 270 pass, 149 are reviews, 49 fail and 54 have no line** (2026-12-28, after the
fixes below; 216, 118, 70 and 117 before them). Six of the 11 maps with no record have nothing usable and are set aside; five have sections that were missed.

| Published | Pass | Review | Fail | No line |
|---|---|---|---|---|
| 2000 on | 52 | 17 | 7 | 5 |
| 1975 to 1999 | 54 | 37 | 12 | 20 |
| 1915 to 1974 | 122 | 81 | 17 | 29 |
| Folios, 1894 to 1914 | 42 | 14 | 13 | 0 |

Cost: about 12 hours for the first run and 2 for those run again, with 24,200 vision readings in the first. Batches of five left the
machine half idle, waiting for each batch's slowest map; batches of 20 kept every slot busy (`--n 20`).

## What was looked at

The check plots of 212 passes (those finished before the last maps), and on the plates the lines of the 29 passes that rest on an allowance (flat ground, near enough
where it lies) or have under 70% of their line on ink. **Three of the 29 are on wrong lines**, all on flat ground: WSP 1254 A, WSP 1000 B
and OF-69-328 C. They are in `sources/known_wrong.json`, so no release takes them, and are reviews since 2026-12-28, when the allowances for flat ground began to ask that the map show the line (SPEC.md §10.3); the counts here are those since.
Two more, WSP 1497 D and OF-69-328 E, run straight between the right letters where the printed line bends a little. The other 24 are on their lines.

## The fails and the sections with no line, one by one (2026-12-28)

The counts here are from before the fixes. All 187 were looked at on their plates, with a search of the whole map for where the ground fits each fail's drawing. Each is in
`sources/sorted_california.json`: its cause, the letters at its drawing's ends, the plate and ends of its printed line where they were seen, and a sentence of why.
The printed ends given were seen a second time, close up; the few worked out and not printed say so. 154 are sorted with high confidence, 32 medium, 1 low.

**What makes the 70 fail** (causes as in `FAILED_SECTIONS.md`)

| Cause | Sections | Where |
|---|---|---|
| The map is in the wrong place | 22 | Nevada City 5, OF-66-21 6 (faces put on the wrong rectangle, some 20 mm off), OF-75-552 4 (an inset's latitudes read with the map's), OF-88-691 3 and Folio 63 (maps printed turned 45 and 35 degrees, laid upright), OF-88-516 A (a latitude misprinted by 30 seconds), PP 194 B, PP 338 A |
| The line is wrong | 22 | Another set of letters 7 (three of them on the drawing itself), bends missed 5, other ink 4, letters misread 3, laid end for end 2, another map 1 |
| Heights | 9 | Drawing or strip aslant on its page 5 (WSP 1109 B, C, X; Folio 163 S4; WSP 1464 B), a strip's base or sea level misread 3, the publisher's own axis 1,000 ft off 1 (OF-2000-359 C) |
| Read right, on ground too flat to tell | 6 | OF-2023-1076 D and E, I-2371 A, WSP 1109 G, WSP 1461 G, Nevada City S3 |
| Surface | 4 | Folio 193 S2 and S3, Folio 5 S2, Nevada City S5 |
| Drawn at another scale than its map | 3 | WSP 1497 A and B, WSP 1461 D |
| Frame 1, drawn roughly 1, no exact line 1, not a section 1 | 4 | WSP 1427 A; SIM-3490 D; PP 470 E; WSP 1109 F |

**Nevada City (GF-29)**: eight of its nine fails ask for the same move, 6 to 11 mm east and 13 to 20 mm north (some 250 m in all), on all three plates, though the faces agree
with the coordinates printed. The base of the 1890s seems to be on an older datum. Five fail by that, three have their heights or surface wrong too, and S3 is drawn nearly level.
PP 194, of the same district and age, asks for some 12 mm the same way.

**What stops the 117 with no line** (107 different drawings: some are on record two or three times)

| What stops it | Sections | |
|---|---|---|
| The line is there on a placed map and was not found (`line_missed`) | 55 | **It runs between two different letters** (E to L, R to S) 19; **it bends**, and only a straight line was tried 17; other ink or another drawing taken for it 5; letters unread 4, wrong letter 4, too faint 4; other 2 |
| Drawn at another scale than its map (`other_scale`) | 25 | 19 in four Water-Supply Papers: WSP 1000 (2.6 times its map), 1464 (1.17 mostly), 1461 (half), 1108 (twice) |
| The line was seen, on a plate that isn't placed (`plate_unplaced`) | 14 | Mine maps with no coordinates 9 (PP 338, PP 385, Bulletin 945-A); two maps that do print them 5 (OF-78-389, whose sections are numbered; PP 1550-E) |
| Split between sheets, or off the map (`sheets`) | 12 | Bulletins 1141-Q, 1161-H and 1255, PP 470, I-2362, OF-78-389, OF-2008-1009, MF-866 |
| Not a section | 5 | A stope, a bar chart, a past basin floor, a profile of glaciers, a section down a creek |
| Only on a small index map | 4 | PP 912 |
| No line printed | 2 | OF-2000-412 |

**What stands out**: a section named by two different letters (36 of the 187, on ten maps; PP 420-D has 13), and lines that bend, most from well to well (77 of the 117; 121 of 616 on 2026-12-22). Most of the 55 lines not found are on maps that lie right, where
on 2026-12-22 a map that couldn't be placed was the largest reason. The causes of the fails are the old ones.

**What would mend most, in order** (all four built the same day; what came of them is below)

1. **Use the 55 printed lines of `line_missed`, and 16 of the fails** (those failing by their line, on a map that is or could be placed): the whole line's ends are on file. `check` already tries ends read by eye (`sources/line_ends.json`). 38 of the 55 bend, and need their
   bends read too: PP 420-B's sections bend at nearly every well.
2. **Look for a section between any two letters**, not A and A′ alone: the pair read over the drawing's own ends is the one to find.
3. **Take a map's scale of drawing from one of its sections and try it on all**: 19 of the 25 are on four reports, each with a scale of its own for most of its sections.
4. **OF-66-21, Nevada City, OF-75-552 and OF-88-691**: four maps, 23 fails.

## What the fixes gave (2026-12-28)

54 more passes and 31 more reviews; 21 fewer fails and 63 fewer sections with no line. The new lines were looked at on their maps.

1. **Printed lines on file**: 96 more sections, and 38 whose bends are now on file too, are in `sources/line_ends.json`; `check` tries the whole bent line.
   PP 420-B went from no pass to six, PP 420-C from three to six, WSP 1000 from one to six.
2. **Two different letters**: the pair level with each other over a drawing's two ends names it. PP 420-D, with 13 such sections, has five passes and four reviews.
3. **A scale of its own**: a line whose ends were read by eye is taken as between its letters, so the drawing's scale is found from its length.
4. **The four maps**: OF-88-691 is printed at 45 degrees and is laid so by its latitudes and longitudes (four passes of four). OF-66-21 is laid by the labels on
   either side of its township lines (two passes to seven). OF-75-552's own latitudes are told from its inset's (none to three). Nevada City's sheets move together,
   by up to 25 mm where three sections agree (none to three).

**Still failing**: Nevada City S2, S4 and S5 on some sheets have heights or a surface misread; OF-75-552 F runs over the map and its inset; Folio 63's sheet of two turned maps is not placed;
PP 420-D's U to W can't be recorded, for another drawing on its sheet has U; WSP 1000 E on one sheet is a profile of water levels.

## The maps, newest first

| Map | Year | Area | Scale | Pass | Review | Fail | No line | |
|---|---|---|---|---|---|---|---|---|
| SIM 3514 | 2024 | Geospatial database and geologic map and structure sections along … | 1:24,000 | 3 |  | 1 | 1 | C laid on a small figure map (no line of it found on the geologic map); S is an earthquake figure |
| OF-2023-1076 | 2023 | Southern Santa Rosa Mountains and Borrego Badlands, San Diego … | 1:12,000 | 4 | 2 | 2 |  | D and E are on badlands of 90 to 140 ft of relief, within 29 and 21 ft |
| SIM-3490 | 2023 | Geologic map and hydrogeologic investigations of the upper Santa … | 1:50,000 |  | 6 | 1 |  | In Arizona, though NGMDB files it here too. The reviews are in the right place and 24 to 41% named: the sheet of sections has a legend of its own, three units, not read. D lies 170 ft too low all along |
| SIM-3395 | 2018 | Framework geologic map and structure sections along the Bartlett … | 1:100,000 | 5 |  |  |  |  |
| SIM-3376 | 2017 | Providence Mountains in parts of the Fountain Peak and adjacent … | 1:24,000 | 4 |  |  |  |  |
| SIM-3298 | 2014 | Geologic map and Upper Paleozoic stratigraphy of the Marble Canyon … | 1:24,000 | 1 |  |  |  |  |
| GQ-1766 | 2013 | Lead Mountain 15' quadrangle, San Bernardino County | 1:62,500 | 2 |  |  |  |  |
| GQ-1767 | 2013 | Valley Mountain 15' quadrangle, San Bernardino and Riverside Counties | 1:62,500 | 2 |  |  |  |  |
| SIM-3236 | 2013 | Topock 7.5' quadrangle, Arizona and | 1:24,000 | 2 |  |  |  |  |
| OF-2010-1301 | 2011 | Bartlett Springs fault zone in the vicinity of Lake Pillsbury and … | 1:30,000 | 1 |  |  |  |  |
| SIM-3094 | 2009 | Southern Inyo Mountains and vicinity, Inyo County | 1:24,000 | 1 | 1 |  |  |  |
| SIM-3095 | 2009 | Weaverville 15' quadrangle, Trinity County | 1:50,000 | 1 |  |  |  |  |
| SIM-3002 | 2008 | Eastern three-quarters of the Cuyama 30' x 60' quadrangle | 1:100,000 |  |  |  |  | No section on the plates; set aside |
| OF-2008-1009 | 2008 | Geologic and geophysical framework of the Santa Rosa 7.5' … | 1:24,000 |  |  | 1 | 2 |  |
| SIM-2974 | 2007 | Warm Spring Canyon area, Death Valley National Park, Inyo County | 1:24,000 | 2 | 2 |  |  |  |
| SIM-2956 | 2007 | Eastern Sonoma and western Napa Counties | 1:100,000 |  | 2 |  |  |  |
| OF-2006-1347 | 2006 | Black Mountain area northeast of Victorville, San Bernardino County | 1:12,000 | 2 |  |  |  |  |
| OF-2004-1420 | 2004 | Reyes Peak quadrangle, Ventura County | 1:24,000 | 3 |  |  |  |  |
| SIM-2858 | 2004 | Geology, tephrochronology, radiometric ages, and cross sections of … | 1:24,000 | 3 |  |  |  |  |
| PP 1550-E | 2004 | Loma Prieta region | 1:50,000 | 2 |  |  |  |  |
| SIM-2851 | 2004 | Cerro Gordo Peak 7.5' quadrangle, Inyo County | 1:24,000 | 2 |  |  |  |  |
| OF-2003-153 | 2003 | Cuddy Valley quadrangle, Kern and Ventura Counties | 1:24,000 | 1 |  |  |  |  |
| OF-2003-96 | 2002 | Valjean Hills 7.5' quadrangle, San Bernardino County | 1:24,000 | 2 |  |  |  |  |
| OF-2002-406 | 2002 | Sawmill Mountain quadrangle, Kern and Ventura Counties | 1:24,000 | 1 | 1 |  |  |  |
| MF-2373 | 2001 | Geologic maps and structure sections of the southwestern Santa … | 1:24,000 | 2 | 3 | 1 |  |  |
| OF-2001-290 | 2001 | San Rafael Mtn. 7.5-minute quadrangle, Santa Barbara County | 1:24,000 | 1 |  |  |  |  |
| OF-2001-293 | 2001 | Telegraph Peak 7.5' quadrangle, San Bernardino County | 1:24,000 |  |  |  |  | No section on the plate; set aside |
| OF-99-130 | 2001 | Lockwood Valley quadrangle, Ventura County | 1:24,000 | 2 |  |  |  |  |
| I-2617 | 2000 | Lone Pine 15' quadrangle, Inyo County | 1:62,500 | 1 |  |  |  |  |
| OF-2000-412 | 2000 | Kingston Range, southern Death Valley | 1:31,680 |  |  |  | 2 |  |
| OF-2000-359 | 2000 | Apache Canyon 7.5' quadrangle, Ventura and Kern Counties | 1:24,000 | 2 |  | 1 |  |  |
| OF-99-32 | 1999 | San Guillermo Mountain quadrangle, Ventura County | 1:24,000 | 2 |  |  |  |  |
| OF-97-693 | 1997 | Little Piute Mountains | 1:8,000 |  | 4 |  |  |  |
| I-2362 | 1995 | Clear Lake volcanics, northern | 1:24,000 | 1 |  |  | 2 | Listed with 400-dpi copies of its sheets, left out |
| I-2341 | 1995 | Duncan Peak and southern part of the Cisco Grove 7.5' quadrangles, … | 1:24,000 | 2 | 1 |  |  |  |
| I-2390 | 1994 | Montara Mountain and San Mateo 7.5' quadrangles, San Mateo County | 1:24,000 | 2 | 4 |  |  |  |
| OF-94-132 | 1994 | Niles 7.5-minute quadrangle, Alameda County | 1:24,000 | 3 |  |  |  |  |
| OF-93-703 | 1993 | Squaw Lakes quadrangle, Oregon and | 1:24,000 | 3 | 1 |  |  |  |
| I-2371 | 1993 | Palo Alto and part of the Redwood Point 7.5-minute quadrangles, … | 1:24,000 | 1 |  | 2 |  |  |
| OF-91-593 | 1991 | Los Gatos 7 1/2' quadrangle, Santa Clara and Santa Cruz Counties | 1:24,000 |  | 2 |  |  |  |
| OF-89-676 | 1989 | Geologic maps and structure sections of the Laurel 7 1/2' … | 1:24,000 | 1 | 1 |  |  |  |
| OF-88-752 | 1988 | Loma Prieta 71/2' quadrangle, Santa Clara and Santa Cruz Counties | 1:24,000 |  | 2 |  |  |  |
| OF-88-691 | 1988 | Northwestern Caliente Range, San Luis Obispo County | 1:36,000 | 4 |  |  |  |  |
| OF-88-516 | 1988 | Livermore gravels, Alameda County | 1:24,000 |  |  | 2 |  |  |
| PP 1339 | 1987 | Geology and Quaternary deformation of the Ventura area | 1:24,000 | 1 | 3 |  |  | Had all 11 plates of PP 1339; now its own one |
| PP 1339 | 1987 | Quaternary geology and seismic hazards of the Sierra Madre and … | 1:24,000 | 3 | 3 |  | 2 | Had all 11 plates of PP 1339; now its own six |
| OF-83-781 | 1983 | El Cajon Mountain quadrangle, San Diego County | 1:24,000 |  | 1 |  |  |  |
| OF-82-221 | 1982 | Tule Springs quadrangle, San Diego County | 1:24,000 | 1 |  |  |  |  |
| OF-82-194 | 1982 | Pacific Palisades area, City of Los Angeles | 1:4,800 | 1 | 3 |  |  |  |
| PP 420-D | 1981 | Geology of the northern Santa Ana Mountains | 1:24,000 | 5 | 4 | 2 | 6 | Six still have no line |
| OF-81-297 | 1981 | Geology of the Tejon Hills area - Arvin and Tejon Hills … | 1:24,000 |  |  |  |  | Its sections are on a sheet 3 the Warehouse lacks; set aside |
| OF-80-82 | 1980 | Alpine quadrangle, San Diego County | 1:24,000 | 1 |  |  |  |  |
| OF-79-862 | 1979 | Mount Laguna 7 1/2' quadrangle, San Diego County | 1:24,000 |  | 1 |  |  |  |
| OF-79-754 | 1979 | Sweeney Pass quadrangle, San Diego County | 1:24,000 | 2 |  |  |  |  |
| PP 1082 | 1979 | Thermal effects of large bodies of intrusive serpentinite on … | 1:125,000 |  |  | 2 |  |  |
| I-1097 | 1979 | San Luis Obispo-San Simeon region | 1:48,000 | 3 | 3 |  | 1 |  |
| OF-78-697 | 1978 | Monument Peak quadrangle, San Diego County | 1:24,000 |  | 1 |  |  |  |
| OF-78-389 | 1978 | Preliminary geologic map and structural sections of the central … | 1:24,000 |  | 1 |  | 4 | |
| OF-78-113 | 1978 | Viejas Mountain quadrangle, San Diego County | 1:24,000 | 2 |  |  |  |  |
| OF-77-406 | 1977 | Descanso quadrangle, San Diego County | 1:24,000 | 3 | 1 |  |  |  |
| OF-77-405 | 1977 | Cuyamaca Peak 7.5' quadrangle, San Diego County | 1:24,000 | 4 |  |  |  |  |
| MF-866 | 1977 | Geologic aspects of tunneling in the Los Angeles area | 1:12,000 |  |  | 3 | 1 |  |
| MF-784 | 1976 | San Simeon-Piedras Blancas region, San Luis Obispo County | 1:24,000 | 2 |  |  |  |  |
| OF-75-552 | 1975 | Revised geologic map of the San Joaquin Hills - San Juan … | 1:24,000 | 3 | 1 | 1 |  | Line drawings of 15 to 27 km; F runs over the map and its inset |
| OF-75-198 | 1975 | Preliminary field compilation of in-progress geologic mapping in … | 1:24,000 |  |  |  |  | Five sections lettered by hand on taped strips: found, no letter read |
| PP 912 | 1975 | Petroleum geology of Naval Petroleum Reserve No. 1, Elk Hills, … | 1:48,000 |  |  |  | 4 | 25 plates, four sections, no line |
| MF-686 | 1975 | Cayucos-San Luis Obispo region, San Luis Obispo County | 1:24,000 | 4 |  |  |  |  |
| OF-74-1007 | 1974 | Preliminary geologic map and cross-sections of the Casa Diablo … | 1:20,000 | 2 |  |  |  |  |
| OF-74-238 | 1974 | Geysers steam field and vicinity, Sonoma County | 1:24,000 |  | 2 |  | 1 |  |
| MF-599 | 1974 | Cambria region, San Luis Obispo County | 1:24,000 | 3 |  |  |  |  |
| PP 819 | 1974 | Geology of the southern Salinas Valley area | 1:125,000 | 10 | 3 |  |  | Its check stopped on a polygon that crosses itself; mended |
| PP 783 | 1973 | Oligocene stratigraphy, tectonics, and paleogeography southwest of … | 1:125,000 | 3 |  |  |  |  |
| MF-511 | 1973 | Morro Bay South and Port San Luis quadrangles, San Luis Obispo County | 1:24,000 |  |  |  |  | Two long sections printed sideways beside the map: missed |
| PP 731 | 1973 | Geology of the Pulga and Bucks Lake quadrangles, Butte and Plumas … | 1:48,000 | 2 |  |  |  |  |
| PP 420-C | 1972 | Geology and oil resources of the western Puente Hills area, Southern | 1:24,000 | 6 | 1 |  |  |  |
| Bulletin 1285 | 1970 | Geology of the Sycamore Flat and Paraiso Springs quadrangles, … | 1:24,000 | 3 |  |  | 1 |  |
| OF-69-328 | 1969 | Geology, hydrology, and water quality in the Fresno area | 1:126,720 | 3 | 9 |  | 1 | C's line is wrong: held out (`known_wrong.json`). E's is straight where the printed one bends |
| Bulletin 1255 | 1968 | Geology of the Tierra Redonda Mountain and Bradley quadrangles, … | 1:24,000 | 1 |  | 1 | 1 |  |
| I-516 | 1967 | Joshua Tree quadrangle, San Bernardino and Riverside Counties | 1:62,500 | 5 |  |  |  |  |
| OF-66-21 | 1966 | Ground-water geology and hydrology of the Kern River alluvial-fan area | 1:125,000 | 7 | 5 |  |  | Sections joining wells on flat ground |
| WSP 1819-A | 1966 | Utilization of ground water in the Santa Maria Valley area | 1:96,700 |  |  |  | 1 |  |
| Bulletin 1221-B | 1966 | Geology of the Hames Valley, Wunpost, and Valleton quadrangles, … | 1:24,000 | 2 | 1 |  |  |  |
| I-467 | 1966 | Cady Mountains quadrangle, San Bernardino County | 1:62,500 | 3 | 1 |  |  |  |
| Bulletin 1181-O | 1965 | Geology of the Independence quadrangle, Inyo County | 1:62,500 | 3 |  |  |  |  |
| PP 504-A | 1965 | Glacial reconnaissance of Sequoia National Park | 1:125,000 |  |  |  | 1 |  |
| PP 470 | 1965 | Geology and tungsten mineralization of the Bishop district | 1:62,500 | 5 | 2 | 1 | 1 |  |
| Bulletin 1181-Q | 1965 | Geology of the Jolon and Williams Hill quadrangles, Monterey County | 1:24,000 | 3 |  |  |  |  |
| OF-64-59 | 1964 | A reconnaissance of the geology and water resources of the Mission … | 1:24,000 |  | 2 |  |  |  |
| WSP 1664 | 1964 | Geology and ground water of San Antonio Creek Valley, Santa … | 1:48,000 |  | 1 | 1 |  |  |
| WSP 1656 | 1964 | Geology and ground-water features of the Edison - Maricopa area, … | 1:125,000 | 1 | 2 |  |  |  |
| Bulletin 1141-J | 1964 | Geology of the French Gulch quadrangle, Shasta and Trinity Counties | 1:62,500 | 1 |  |  |  |  |
| OF-64-166 | 1964 | Preliminary geologic map and sections of southwest part of the … | 1:12,000 | 1 |  |  |  |  |
| PP 385 | 1964 | Geology and mineral deposits of the Mount Morrison quadrangle, … | 1:62,500 | 4 |  |  | 3 |  |
| PP 420-B | 1964 | Geology and oil resources of the eastern Puente Hills area, southern | 1:24,000 | 6 | 2 |  |  | Bends at nearly every well, all read by eye |
| Bulletin 1161-H | 1964 | Geology of Cosio Knob and Espinosa Canyon quadrangles, Monterey County | 1:24,000 | 1 |  |  | 1 |  |
| Bulletin 1130 | 1963 | Geology of the Mount Pinchot quadrangle, southern Sierra Nevada | 1:62,500 | 5 |  |  |  |  |
| Bulletin 1141-Q | 1963 | Geology of the Reliz Canyon, Thompson Canyon and San Lucas … | 1:24,000 | 1 |  |  | 2 |  |
| PP 368 | 1962 | Geology and ore deposits of the Darwin quadrangle, Inyo County | 1:48,000 | 2 | 2 |  | 1 |  |
| PP 334-H | 1962 | Geology of southeastern Ventura Basin, Los Angeles County | 1:24,000 | 3 | 2 |  | 1 |  |
| WSP 1497 | 1961 | Geologic features and ground-water storage capacity of the … | 1:250,000 | 4 | 2 |  |  | D's line is straight where the printed one bends from well to well |
| PP 338 | 1961 | Geology and ore deposits of East Shasta copper-zinc district, … | 1:24,000 |  | 1 | 1 | 5 |  |
| WSP 1491 | 1960 | Geology and ground-water features of the Butte Valley region, … | 1:62,500 |  | 3 |  |  |  |
| WSP 1464 | 1960 | Geology, water resources and usable ground-water storage capacity … | 1:62,500 | 1 | 6 | 2 | 2 |  |
| Bulletin 1087-F | 1960 | Geology and ore deposits of the Kern River uranium area | 1:24,000 |  |  |  |  | Uranium mines at a few feet to the inch; set aside |
| WSP 1470 | 1959 | Geology and ground-water features of the Eureka area, Humboldt County | 1:62,500 |  |  |  |  | Three sections printed sideways: missed |
| WSP 1461 | 1959 | Geology, hydrology, and chemical character of ground waters in the … | 1:31,680 | 2 |  | 2 | 3 |  |
| WSP 1462 | 1958 | Geology and ground-water features of Scott Valley, Siskiyou County | 1:62,500 | 1 | 3 |  |  |  |
| WSP 1427 | 1958 | Geology and ground water in the Santa Rosa and Petaluma Valley … | 1:63,360 | 1 |  | 1 |  |  |
| WSP 1254 | 1957 | Geology and ground-water features of the Smith River plain, Del … | 1:62,500 | 1 | 1 |  |  | A's line is wrong: held out (`known_wrong.json`) |
| WSP 1109 | 1956 | Ground-water geology of the coastal zone, Long Beach - Santa Ana area | 1:31,680 | 2 | 6 | 6 |  |  |
| GQ-99 | 1956 | Geology of the Casa Diablo Mountain quadrangle | 1:62,500 | 3 |  |  |  |  |
| WSP 1108 | 1951 | Geology and ground-water resources of the south-coast basins of … | 1:31,680 | 1 | 4 | 1 |  |  |
| WSP 1107 | 1951 | Geology and water resources of the Santa Ynez River Basin, Santa … | 1:48,000 | 5 | 2 |  |  |  |
| WSP 1000 | 1951 | Geology and ground-water resources of the Santa Maria Valley area | 1:63,360 | 6 | 3 | 1 |  | B's line is wrong: held out (`known_wrong.json`) |
| OF-49-38 | 1949 | Geology of the Lippincott lead area, Inyo County | 1:2,400 |  |  |  |  | One colored section printed sideways beside a map with no coordinates: missed |
| Bulletin 945-A | 1944 | Geology of the Grey Eagle and some nearby chromite deposits in … | 1:9,600 |  |  |  | 2 | Had all 57 plates of Bulletin 945, New Mexico's, Oregon's and Montana's too; now its own three |
| PP 194 | 1940 | The gold quartz veins of Grass Valley | 1:14,400 | 4 |  |  | 1 |  |
| WSP 780 | 1939 | Geology and ground-water hydrology of the Mokelumne area | 1:63,360 |  |  |  |  | Maps and hydrographs; set aside |
| Bulletin 835 | 1932 | Geology and oil resources of the Elk Hills | 1:31,680 |  |  |  |  | Oil wells joined by the tops of two sands, deep under the sea; set aside |
| Bulletin 768 | 1926 | Geology and oil resources of the Puente Hills region, southern | 1:62,500 |  | 5 |  |  |  |
| Bulletin 753 | 1924 | Geology and oil resources of a part of Los Angeles and Ventura … | 1:62,500 | 3 | 7 |  |  |  |
| PP 116 | 1920 | The Sunset-Midway oil field, part 1. Geology and oil resources | 1:125,000 | 2 | 3 |  | 1 |  |
| Bulletin 603 | 1915 | Geology and oil resources of the west border of the San Joaquin … | 1:125,000 |  |  |  |  | Seven small colored sections in a corner of the map: missed |
| Folio 193 | 1914 | San Francisco folio | 1:62,500 | 11 | 4 | 3 |  |  |
| Folio 163 | 1909 | Santa Cruz folio | 1:125,000 | 1 | 1 | 1 |  |  |
| Folio 138 | 1906 | Redding folio | 1:125,000 | 3 | 3 |  |  |  |
| Folio 101 | 1904 | San Luis folio | 1:125,000 | 6 |  |  |  |  |
| Folio 63 | 1900 | Mother Lode District folio | 1:63,360 |  |  | 1 |  | Its two maps are printed turned some 35 degrees and were laid upright |
| Folio 66 | 1900 | Colfax folio | 1:125,000 | 4 |  |  |  |  |
| Folio 41 | 1897 | Sonora folio | 1:125,000 | 2 |  |  |  |  |
| Folio 37 | 1897 | Downieville folio | 1:125,000 | 2 |  |  |  |  |
| Folio 39 | 1897 | Truckee folio | 1:125,000 | 1 | 2 |  |  |  |
| Folio 31 | 1896 | Pyramid Peak folio | 1:125,000 | 3 | 1 |  |  |  |
| Folio 29 | 1896 | Nevada City special folio | 1:14,400 | 3 | 1 | 6 |  | At 1:14,400; its sheets lie some 250 m off and are moved |
| Folio 18 | 1895 | Smartsville folio | 1:125,000 | 2 |  |  |  |  |
| Folio 17 | 1895 | Marysville folio | 1:125,000 |  | 1 |  |  |  |
| Folio 11 | 1894 | Jackson Peak folio | 1:125,000 | 2 |  | 1 |  |  |
| Folio 3 | 1894 | Placerville folio | 1:125,000 | 2 |  |  |  |  |
| Folio 5 | 1894 | Sacramento folio | 1:125,000 |  | 1 | 1 |  | S2 is read off the map around it |

## Mended during the run

- **A check stopped on a polygon that crosses itself** (PP 819): `lines.contacts_and_faults` mends such a polygon before merging it with
  its neighbors. Five other maps checked with it came out the same.
- **Three maps had the plates of a whole volume.** The Warehouse lists every plate of PP 1339 under two of its chapters, and all of Bulletin 945's
  under 945-A, so PP 1339's sections were on record twice. Each has its own plates now.
- `tools/state.py` passes over maps that are set aside.

## Seen and not fixed

- **Mended 2026-12-28**: flat ground let a wrong line pass (WSP 1254 A, WSP 1000 B, OF-69-328 C): the allowances for a section that fits where it lies, or lies on flat ground, don't
  ask that its line be on ink. Two of the three have under half of it on ink; WSP 1000 B follows a road, so ink alone would not show it.
- **Mended in part 2026-12-28**: Nevada City special folio (GF-29, 1:14,400): nine of ten strips failed, six do now. Most fit best 170 to 270 m along, which would be little on a folio at
  1:125,000. The survey datum of the 1890s may be why; not worked out.
- **Sections with a legend of their own** (SIM-3490): six reviews held by it alone.
- **Sections printed sideways, small, or lettered by hand** are missed still: MF-511, OF-49-38, WSP 1470, Bulletin 603, OF-75-198.
- **Oil and ground-water reports have most of the sections with no line** (PP 420-B, C and D, WSP 1000, WSP 1464, PP 912): many letters on one map, lines that bend from well to well.
- **A section laid on a small index or figure map** (SIM 3514 C) when its line isn't found on the geologic map.
- **A section at a constant 170 ft too low** (SIM-3490 D), where the six beside it are right.
- **Mended 2026-12-28**: OF-75-552's five sections all failed because the map was laid some 7 km too far south: an inset with latitudes of its own is on the sheet.
