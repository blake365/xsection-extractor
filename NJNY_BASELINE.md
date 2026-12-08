# New Jersey and New York held-out baseline

The third run on maps the pipeline was never tuned on: USGS maps of the New
Jersey Highlands, the Adirondacks and the Catskill front
(`areas/njhighlands.json`, `areas/adirondack.json`, `areas/catskill.json`;
sources frozen in commit d70c63d before anything was fetched into the
pipeline), run once with the code at that commit on 2026-12-07, before any
change for them. Moab and Death Valley, the first two held-out sets, have
been tuned on since (MOAB_BASELINE.md, DEATHVALLEY_BASELINE.md). Later fixes
are scored against this.

## How the set was chosen

New York was surveyed with Death Valley (three areas, 14 USGS maps with
sections among them). Only five of those have a real plate on
pubs.usgs.gov, so the New Jersey Highlands next door were surveyed too: 87
maps with cross sections there (67 distinct), 24 of them USGS.

Page sizes were checked before freezing, as Death Valley taught. Thirteen
USGS maps are left out because the only file on the Publications Warehouse
is a scan of the envelope, 9 x 12 in, or nothing: GQ-595, 908, 1585, 1662,
1671, 1700, 1703, 1707, 1717, 1741, I-552, I-1530. Two surficial maps
(I-2540-C, OF-95-543-B) have only pamphlets. Bulletin 982-G is left out as
the same district as Professional Paper 287, which replaced it.

That leaves ten sources. Printed sections were counted by eye from the
plates after the run:

| Map | Kind | Printed |
|---|---|---|
| PP 237 Clinton County magnetite district (1952) | colour scan, 1:62,500, an irregular area; plates 2 and 3 are mine maps | 5 |
| SIM 3491 Crown Point quadrangle (2022) | born-digital, 1:24,000, 62 x 41 in | 3 |
| SIM 3542 Eagle Lake quadrangle (2026) | born-digital, 1:24,000 | 2 |
| OF-90-467 Ellenville, Kerhonkson, Napanoch (1990) | line scan, 1:24,000, parts of three quadrangles | 1 |
| PP 638 Franklin quadrangle (1970) | colour scan, 1:24,000; plate 2 a mine-district map | 0 |
| PP 287 Dover district (1958) | colour scan, 1:31,680, fourteen plates: the district map and thirteen of mine maps and mine sections | 3 |
| Folio 157 Passaic (1908) | structure-section sheet, 1:125,000 | 5 |
| Folio 161 Franklin Furnace (1908) | structure-section sheet, 1:62,500 | 5 |
| Folio 191 Raritan (1914) | structure-section sheet, 1:125,000 | 6 |
| I-2540-A northern New Jersey (1996) | scan, 1:100,000, two sheets: the map, and four sections 40 in long | 4 |

34 sections at map scale. PP 638's plates carry no section (NGMDB's "cross
section" tag is for figures in its text). PP 287's mine sections, drawn at
mine scale on no map, aren't counted.

## Result

| | Sections |
|---|---|
| Printed on the 10 maps | 34 |
| Found as sections | 24, and 3 mine drawings on PP 287 |
| Pass | 1 |
| Review | 5 |
| Fail | 14 |
| Needs trace | 4, and the 3 mine drawings |

Death Valley's baseline found 13 of 28 with no pass and 3 reviews; Moab's,
18 of 33 with 1 pass and 1 review.

## Per map

| Map | Printed | Found | Result |
|---|---|---|---|
| PP 237 | 5 | 2 | B fails (r 0.75, +420 m); E's line was taken from plate 3, a mine map with no face |
| SIM 3491 | 3 | 3 | A and C fail, both 2,200 ft above the ground at r 0.05; B no line found |
| SIM 3542 | 2 | 2 | no line found for either |
| OF-90-467 | 1 | 1 | review: r 0.993, RMSE 110 ft at −10 m, 96 ft high |
| PP 638 | 0 | 0 | correct |
| PP 287 | 3 | 0 | the district map's three aren't found; three mine drawings on plates 3, 9 and 11 are, and get no line |
| Folio 157 Passaic | 5 | 5 | all fail: each fits at the ±800 m limit and sits 520 to 1,800 ft high |
| Folio 161 Franklin Furnace | 5 | 5 | S2 passes (r 0.978); S3, S4 review (r 0.96, +230 and +420 m); S1, S5 fail at the limit |
| Folio 191 Raritan | 6 | 6 | S4, S6 review; four fail, 990 to 1,680 ft high |
| I-2540-A | 4 | 0 | none found |

## What went wrong, by how many sections it cost

Not diagnosed yet beyond what the logs and plots show.

1. **Folio strips over low ground (11 fails, and S6 of Raritan in review
   1,620 ft high).** The Passaic and Raritan folios cross the Piedmont and
   the Newark basin: 200 to 980 ft of relief on strips up to 52 km long, at
   1:125,000. That is 0.02 to 0.1 in of relief on paper. The strips sit 500
   to 1,800 ft above the ground, which is a wrong sea level, not a wrong
   place; with no shape to match, the along-line fit runs to the end of the
   search. The Asheville folios, where this was tuned, have 1,200 ft and up. Franklin Furnace (1:62,500, 550 to 1,020 ft) does better: 1 pass, 2
   review.
2. **Sections not found (10).** I-2540-A's four, on a sheet of their own,
   each 40 in long; PP 287's three on the district map; three of PP 237's
   five.
3. **Born-digital sheets from the 2020s (5).** No line found for three of
   the five sections on SIM 3491 and SIM 3542, and SIM 3491's other two sit
   2,200 ft high. These are the newest sheets the pipeline has seen.
4. **Mine plates (3 drawings that aren't map sections).** PP 287's mine
   sections are read as sections on three plates. They get no line and stay
   out of the release, but they are noise in the counts.

## What held from the earlier sets

- OF-90-467 and PP 237 plate 1 were georeferenced from their latitude and
  longitude labels (`georef.graticule_fit`, written for Death Valley the
  same day): the faces found were 2.5% and 3.6% off their size, and the
  labels moved OF-90-467's line 4.9 km. It is the set's best result on a
  quadrangle map.
- Bounds off the quadrangle grid were left unsnapped on three maps.
- The page-size check kept envelope scans out: none of the ten sources is
  one.

## Cost

16.7 minutes for the ten maps, four at a time (PP 287, with fourteen plates,
took 12.5). 379 vision calls. A second run asked nothing new and changed
nothing, so no call failed.

## After the folio sea-level fix (2026-12-07)

The first fix, for failure 1. Scored on all four sets; nothing outside these
three folios changed.

| | Baseline | Now |
|---|---|---|
| Found, of 34 printed | 24 | 23 |
| Pass | 1 | 4 |
| Review | 5 | 12 |
| Fail | 14 | 3 |
| Needs trace | 4 | 4 |

(and PP 287's three mine drawings, untraced, in both columns)

| Folio | Baseline | Now |
|---|---|---|
| 157 Passaic | 5 fail | 4 review; the fifth strip is no longer read |
| 161 Franklin Furnace | 1 pass, 2 review, 2 fail | 2 pass, 3 review |
| 191 Raritan | 2 review, 4 fail | 2 pass, 4 review |

What was wrong: these folios draw their sections to about 1,600 ft below sea
level and mark sea level with a short rule past each end of the strip. The
rule was searched for only below the land surface's lowest point. Where a
strip reaches the coast (every Passaic strip does, at New York Bay or the
Hackensack meadows) the lowest ground is sea level, the rule lines up with
it, and it was never found: sea level went to the drawing's base. The search
now starts just above the lowest ground; the sheet's depth is the median of
the rules that agree, and a strip with no rule, or one read elsewhere, takes
it.

Most of the reviews are honest ones: on 200 to 900 ft of relief at
1:125,000 the shape test says little (r 0.16 to 0.89), and they are in on
RMSE alone (60 to 290 ft against a limit of 410). A fit at the end of the
along-line search no longer fails a section unless it is a tenth better
there than in place; a flat profile fits anywhere.

Still to do: sections not found (I-2540-A's four, PP 287's three, three of
PP 237's, and now Passaic's fifth strip); the two born-digital sheets; mine
drawings read as sections.

Also found when the release was rebuilt: no unit is named on these maps. The
three folios' legends give 0 units each (the Asheville folios' are read by a
vision model), 13 of their 15 strips have no label read at all, and
OF-90-467 A has no unit on any polygon. Fourteen sections that pass or need
review are held out of the public release for it; only Raritan S4 and S6 are
in, with symbols and no names.

