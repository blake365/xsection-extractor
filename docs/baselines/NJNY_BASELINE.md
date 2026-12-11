# New Jersey and New York held-out baseline

The third run on maps the pipeline was never tuned on: USGS maps of the New
Jersey Highlands, the Adirondacks and the Catskill front
(`areas/njhighlands.json`, `areas/adirondack.json`, `areas/catskill.json`;
sources frozen in commit d70c63d before anything was fetched into the
pipeline), run once with the code at that commit on 2026-12-07, before any
change for them. Moab and Death Valley, the first two held-out sets, have
been tuned on since (MOAB_BASELINE.md, DEATHVALLEY_BASELINE.md). Later fixes
are scored against this.

**Correction, found the same evening.** That run hit the vision model's
5-hour usage limit: 263 of its 379 replies were the limit notice, cached as
answers. The result table and "what went wrong" below describe that broken
run. The honest baseline, from the same code with the calls answered, is in
"Correction" at the end; score later fixes against that.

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

## Correction: the baseline run had hit the usage limit

The vision model runs on a subscription through `claude -p`. Five
minutes into the run the 5-hour window was spent, and from 16:53 to
17:05 every call came back with the text "You've hit your 5-hour limit" in
place of an answer. The pipeline cached it like any reply: 263 of the run's
379. It parsed to nothing, so 263 questions (where the sections are on a
plate, what a legend says, what the strips' labels read, where a line's
letters are) were answered "nothing here", for good. The second run, which
"asked nothing new and changed nothing", was reading those from the cache;
it proved nothing.

Found when I-2540-A's four sections, each 38 in long and plain to see,
turned out to have no reply from the locator at all.

Fixed in d5db2d2: the notice stops the run and is never cached, and the
263 were deleted. The same commit cuts each call from about 100,000 tokens
of context to 10,000 (the account's MCP servers and skills rode along on
every one), which is why the window ran out.

### The baseline, run again

Code at 9611e3a (the baseline's) with only the vision fix, on the ten maps:

| | As first reported | With the calls answered |
|---|---|---|
| Found, of 34 printed | 24 | 26 |
| Pass | 1 | 1 |
| Review | 5 | 7 |
| Fail | 14 | 16 |
| Needs trace | 4 | 2 |
| Mine drawings on PP 287, not map sections | 3, untraced | 4: 1 fails, 3 untraced |

What the limit had hidden:

- PP 287's district map: A and B found and in review. The first run found
  neither.
- SIM 3542: a line for both sections (both fail, far above the ground).
- Units: every folio legend had read as 0 units. With answers most folio
  strips have named units (13 of the 15 read now), and PP 237 B has five.
- I-2540-A: still nothing found, but for a real reason (below).

What it had not: the folios' sea level (failure 1 above) and the two
born-digital sheets sitting 2,200 ft high are as reported.

### State at d5db2d2

With the folio fix and the changes below:

| | Baseline, corrected | Now |
|---|---|---|
| Found, of 34 printed | 26 | 29 |
| Pass | 1 | 4 |
| Review | 7 | 15 |
| Fail | 16 | 8 |
| Needs trace | 2 | 2 |

(and PP 287's four mine drawings: 1 fails, 3 untraced)

| Map | Printed | Found | Result |
|---|---|---|---|
| PP 237 | 5 | 2 | A review (r 0.982, RMSE 223 ft at −120 m); B fails (r 0.75, +420 m) |
| SIM 3491 | 3 | 3 | A and C fail, 2,250 and 2,300 ft above the ground; B no line |
| SIM 3542 | 2 | 2 | both fail, 2,660 and 3,540 ft above the ground |
| OF-90-467 | 1 | 1 | review (r 0.993); no unit read on it |
| PP 638 | 0 | 0 | correct |
| PP 287 | 3 | 2 | A review (r 0.974, RMSE 43 ft), B review (r 0.900); four mine drawings |
| Folio 157 Passaic | 5 | 4 | 4 review; the fifth strip isn't read |
| Folio 161 Franklin Furnace | 5 | 5 | 2 pass, 3 review |
| Folio 191 Raritan | 6 | 6 | 2 pass, 4 review |
| I-2540-A | 4 | 4 | A, B, C fail, 1,700 to 2,100 ft above the ground; D no line |

I-2540-A's sections are found now. Two things had stopped them:

- Their scales count down from sea level without a sign: 5000, SEA LEVEL,
  5,000, 10,000 to 25,000 ft at the left end, metres at the right. Read as
  printed the values rise down the page and no axis fits. Numbers under a
  SEA LEVEL label are now tried as depths (`section._depths_below_sea_level`).
- A misread of one label ("20,060" beside "20,000") put a value that isn't
  a tick on the fitted line and the axis was thrown out. One reading is kept
  per tick.

They fail on what the drawing is: at 1:100,000 with no vertical
exaggeration, the rocks eroded off the Highlands are drawn in above the
ground, in colour, up to 8,000 ft. The top of the colour is not the land
surface. B and C also took their lines from sheet 2, where the only "map"
is the index of sources; the lines are on sheet 1.

Left on this set, by how many sections:

1. **Drawn above the ground (3, perhaps 7).** I-2540-A A, B, C. SIM 3491
   and SIM 3542 sit 2,250 to 3,540 ft high at r 0.04 to 0.61, which looks
   like the same thing or a scale misread; not looked at yet.
2. **Not found (5).** Three of PP 237's five, PP 287's third, Passaic's
   fifth strip.
3. **No line (2).** SIM 3491 B, I-2540-A D.
4. **Lines from the wrong sheet (2).** I-2540-A B and C.
5. **Mine drawings read as sections (4).** PP 287 plates 3, 7, 10, 12.

## The two born-digital sheets (2026-12-07, later)

SIM 3491 and SIM 3542 are the first of "left on this set", and were the
same thing as I-2540-A after all: the drawing is a box filled to the top of
its scale, with the rocks eroded off shown above the ground ("projected in
the air", the sheet says), and the land surface is a line drawn through it,
labelled SURFACE. The top of the fills is the top of the box.

On a vector plate the line is one stroke from end to end. Where the fills'
top is one level line for a quarter of the section and exactly one solid
open stroke crosses the whole section under it, that stroke is the land
surface and the fills are cut off above it (`section._surface_line`).

SIM 3491 B had no line because the sheet sets A′ as two words, "A" and "'".
Every letter read unprimed and no pair was found. A prime-only word right
after a letter now primes it (`section.labels`); all three lines are then
found as vector strokes.

| | Before | Now |
|---|---|---|
| SIM 3491 A, B, C | fail, no line, fail (2,250 and 2,300 ft high) | pass: r 1.000, RMSE 7, 15, 15 ft |
| SIM 3542 A, B | fail (2,660 and 3,540 ft high) | pass: r 1.000, RMSE 7 and 7 ft |

The set: 29 of 34 found, 9 pass, 15 review, 3 fail, 2 untraced (and PP
287's four mine drawings). Nothing else moved on any set, bar one stray
untraced record on Bulletin 841 that is no longer made.

I-2540-A is the same drawing as a scan: a faint line one pixel wide at 150
dpi through full colour. Not done.

## I-2540-A: lines, and the surface that wasn't found (2026-12-07, night)

**Lines.** B and C had taken their "lines" from sheet 2, which has no map:
the vision model's B and B′ there are the section's own end letters, 34 in
apart, the section's length. A section's own letters stand over its scales,
just outside its frame, and weren't excluded. They are now (0.4 in to each
side of a frame, 0.7 in above each end). B's line is found on the map sheet
at 0.993 of the drawing's length; C and D have no line, which is honest:
their letters on the map are 30.5 and 16.6 in apart for drawings 35.2 and
29.7 in long, so the lines bend or a letter is misread. They need drawing
in `bsgx review`.

The same fix passed I-2088 D on the Moab set (r 0.73 to 0.998, RMSE 47 ft),
which had failed since its baseline for the same reason, undiagnosed.

**Surface.** A and B fail 2,100 and 2,300 ft high: the top of the colour is
the rocks in the air. The land surface is a line one pixel wide in a 150
dpi scan, 45 grey levels darker than the fill under it. A path search for a
thin line with the same colour on both sides (a contact has different
colours) follows it for about half of A's length, within 300 ft of 3DEP,
and leaves it for a bedding line in the Green Pond syncline, for the top of
the drawing where nothing is drawn above the ground, and at both ends.
Rewarding the drawing's top as well makes it ride the top throughout. Not
put in the pipeline. The scan is also turned: sea level is 0.34 in lower on
the page at the right scale than at the left, which the pipeline already
corrects for (3,040 ft across the section).

The set: 9 pass, 15 review, 3 fail (I-2540-A A and B, PP 237 B), 2
untraced (I-2540-A C and D), and PP 287's four mine drawings.
