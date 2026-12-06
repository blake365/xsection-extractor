# Failed sections

Why each section that fails QA fails, as of commit 7f78497 (2026-12-06).
Numbers come from `bsgx status` and the records in
`~/bsg-cross/out/<ngmdb_id>/<sha16>/<label>.json`; each record has its QA plot
beside it. A rerun of `bsgx check` can make this stale; update it when the
failures change.

Of 35 sections, 13 pass, 5 need review, 6 have no trace and 11 fail. All 11
failures are in the Asheville area: 9 folio strips and 2 scanned 7.5′ quads.

QA recap (`check.py`): the section's land surface is compared with 3DEP along
its trace. A pass needs shape correlation r ≥ 0.97 (0.90 at 1:100k and
smaller), a best along-line offset within 2.5 mm of map (±60 m at 1:24k,
±312 m at 1:125k), and RMSE within 1 mm of map (410 ft at 1:125k) or 5% of the
relief. Review takes r ≥ 0.85, or relief under 500 ft with RMSE in limits.

## By cause

| Cause | Sections | Bias |
|---|---|---|
| 1. The trace is in the wrong place on the map | Black Mountain A, Fruitland A | – |
| 2. Not a section: a second reading of part of a passing strip | Pisgah S4, S6 | – |
| 3. Strip ends read as land surface; on two of them that also put sea level on the strip's outer edge | Asheville S2, S3, S4; Mount Mitchell S2 | up to +2,523 ft |
| 4. Drawn below sea level, with nothing at its ends to mark sea level | Asheville S1 | +1,091 ft |
| 5. Too little relief for the shape test | Asheville S6, Pisgah S2 | – |

| Section | r raw / at best offset | Best offset | RMSE | Bias | Relief | Cause |
|---|---|---|---|---|---|---|
| Black Mountain (55040) A | 0.42 / 0.70 | +800 m | 366 ft | +144 ft | 1,194 ft | 1 |
| Fruitland (55054) A | −0.41 / −0.19 | +730 m | 803 ft | −369 ft | 1,248 ft | 1 |
| Pisgah (2349) S4 | −0.10 / −0.08 | +90 m | 2,047 ft | −1,815 ft | 2,899 ft | 2 |
| Pisgah (2349) S6 | −0.50 / −0.50 | +10 m | 4,168 ft | −3,948 ft | 1,737 ft | 2 |
| Asheville (2316) S2 | 0.73 / 0.75 | −30 m | 434 ft | +133 ft | 1,775 ft | 3 |
| Asheville (2316) S3 | 0.26 / 0.30 | −300 m | 2,421 ft | +2,336 ft | 2,354 ft | 3 |
| Asheville (2316) S4 | 0.64 / 0.65 | −160 m | 2,578 ft | +2,523 ft | 2,105 ft | 3 |
| Mount Mitchell (2325) S2 | −0.07 / 0.01 | +800 m | 872 ft | +642 ft | 1,289 ft | 3 |
| Asheville (2316) S1 | 0.72 / 0.73 | +130 m | 1,132 ft | +1,091 ft | 1,861 ft | 4 |
| Asheville (2316) S6 | 0.85 / 0.79 | +800 m | 358 ft | +312 ft | 1,172 ft | 5 |
| Pisgah (2349) S2 | 0.59 / 0.61 | +540 m | 433 ft | +357 ft | 1,177 ft | 5 |

## 1. The trace is in the wrong place

Both are 1972–73 NCGS 7.5′ quads, scanned. No drawn line was matched to the
section, so the trace fell back to the positions of two letters (`labels`), and
they were the wrong letters. The sections themselves read fine; the ground
under them is the wrong ground.

- **Black Mountain A** (trace `labels+clipped`). One end of the trace is the
  real A′, just outside the map face's SE corner. The other end has no letter:
  it is where the line was clipped at the face's north edge, so its letter is
  somewhere outside the face. The real A is in the west margin near the NW
  corner. The section on paper is 1.19× the trace (16.3 km against 13.7 km); the
  A–A′ diagonal is about 16.6 km.
- **Fruitland A** (trace `labels`). The trace runs SW–NE, parallel to the
  Brevard fault zone, but the section crosses that zone. The section line is
  drawn on the map: a thin straight line from A at the NW corner to A′ on the
  east edge, about 12.6 km against the section's 12.4 km. Neither end of the
  trace has a letter. The letter pair's spacing happened to match the section's
  length (ratio 0.996), so the length check didn't catch it.

To fix: find out why `line_first_trace` and `length_only_trace` miss a drawn
line of the right length (Fruitland's is thin, grey, and ends on the face's
edges); don't let the `labels` fallback accept a pair whose spacing is off by
19%; a vision model could point at A and A′.

## 2. Not a section

Both lie inside the footprint of a strip that passes. `_duplicate_of` groups
readings only when their lines are within 0.15 in, so neither joined its
strip's group, and each was kept as a section of its own.

- **Pisgah S4** is S3 read upside down: its line lies on S3's drawn base (0.81
  in across S3's 0.82 in) and it runs back toward S3's land surface, over 13.7–
  18.7 in of S3's 19.2 in.
- **Pisgah S6** lies in S5's lower body and runs past S5's base (0.34–0.86 in
  across S5's 0.68 in), over the last 2.2 in of S5. Its whole "land surface" is
  below sea level.

To fix: a reading whose footprint lies inside a better strip's footprint is
the same strip; group it there. These two shouldn't count as sections at all.

## 3. Strip ends read as land surface

A strip's ends aren't all section: "Sea level" lettering, a blank margin, the
junction where a bent section changes direction. The reader takes ink there as
land surface, with two effects.

- **Shape.** A kilometre or two of nonsense at each end. With 2 km trimmed from
  each end: Asheville S2 r 0.75 → 0.87 (would be review), Asheville S4 0.65 →
  0.83, Asheville S3 0.30 → 0.72, Mount Mitchell S2 0.01 → 0.79 (its best
  offset goes from +800 m to +20 m).
- **Sea level.** The lowest point of the land surface sets where sea level is
  searched for, and the lowest point is at an end. On Asheville S3 and S4 the
  ends dip to 156 and 260 ft while the middles never go below 3,906 and
  4,375 ft. Sea level was searched for below those end points and landed on the
  strip's outer cut edge. On S3 the "Sea level" lettering and its rule, at the
  strip's end, sit 0.22 in above where we put sea level, which is the +2,336 ft
  bias. The drawing's own base line is about 0.1 in below that rule, then comes
  a blank margin to the cut edge. The rule wasn't used: the search for it runs
  between the lowest land point and the body's end, and the junk end left no
  room. Mount Mitchell S2 is the same: printed upside down (now read the right
  way round), "Sea level" lettered at both ends, its first 1.2 km read at 150–
  1,200 ft, and the result is +640 ft high.

To fix: find the section's real ends (where the body stops) and drop stations
beyond them before looking for sea level and before QA.

## 4. Drawn below sea level, nothing marking it

**Asheville S1** is one leg of a bent section: one end is at the bend, the
other at the map edge, so neither has a "Sea level" rule. Its body is drawn
below sea level and we read sea level at the body's end. The bias, +1,091 ft,
is 0.105 in on paper: the same depth Asheville S6's rules show (0.100 in) and
Pisgah's (0.105 in). Without its ends, r 0.91 (shape fine).

The sheet-depth rule doesn't apply: Asheville's two marked strips disagree (S5
0.045 in, S6 0.100 in), and S5 passes with its own 0.045 in, so the sheet
doesn't have one depth. S1 needs its own evidence of where sea level is (the
rule at the far end of the section's other leg, for instance).

## 5. Too little relief

Both track 3DEP closely: Asheville S6 at RMSE 358 ft (inside the 410 ft limit
at 1:125k), Pisgah S2 at 433 ft. But each has about 1,200 ft of relief over
15–20 km, which is 0.11 in on paper: as little as GMS-14 A (222 ft at 1:24k),
which goes to review under the low-relief rule. That rule's threshold is an
absolute 500 ft, which at 1:125k is 0.05 in of paper, so it never fires for the
folios. With so little relief the correlation is weak evidence, and the
best-offset search wanders to its ±800 m limit (S6 +800 m, S2 +540 m).

Pisgah S2 also has junk at its east end and the offset every Pisgah strip has
(S1 +308, S3 +211, S5 +262, S2 +357 ft).

To fix: put the low-relief threshold on paper (relief under some fraction of
an inch) so 1:125k strips are judged like 1:24k quads. Asheville S6 would go to
review; Pisgah S2 would still fail on RMSE (433 > 410 ft) unless its east end
is trimmed.

## Not failing, not passing

| Section | Status | Why |
|---|---|---|
| Cattle Creek OF-14-14 A | review | r 0.997, RMSE 95 ft, but fits best 100 m along the line (limit ±60). Plate 2 is printed at ~94% |
| GMS-14 A | review | 222 ft of relief: r 0.865 is weak evidence; RMSE 52 ft |
| Skyland A | review | Trace by line length, oriented by 3DEP; r 0.966 at −180 m (limit ±60) |
| Mount Mitchell S5 | review | r 0.858, RMSE 286 ft over 1,845 ft of relief |
| Pisgah S1 | review | r 0.896 (just under 0.9), RMSE 428 ft, −310 m |
| C-97-A A, B, C | needs trace | 1:100k scan; the sections follow bent lines through drill holes, not straight A–A′ lines; C has no map face around its line |
| Bat Cave A | needs trace | No map face found: the page scale came out 0.29 against ~0.41 |
| Oteen E | needs trace | No E–E′ line found on the face |
| GMS-13 A | needs trace | No A–A′ line found on the 1:100k face (garbled text layer) |
