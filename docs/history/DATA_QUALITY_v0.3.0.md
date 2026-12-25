# Release data quality, to v0.3.0

`DATA_QUALITY.md` as it was up to release v0.3.0, with its table of every section and the notes on them. Moved here
unchanged on 2026-12-25; links in it are to where the files then were. The current one is
[`DATA_QUALITY.md`](../../DATA_QUALITY.md).

Known quality issues in the data `bsgx release` produces. First written at
commit 44ecb4d; the per-section table and the counts in this header were
remeasured at 3ba3958 (2026-12-18, release 0.3.0; every map rechecked on
2026-12-17, and the maps the fixes after it touch rechecked again;
PLAN.md). Since 0.1.0 a section passes only if its geology passes too (its
units named and its legend read, SPEC §10.3), so most of 0.1.0's passes are
reviews here, with their placement unchanged: the QA column is the two
together, and `QAPlacementStatus` in the records is the placement alone.
The numbered issues further down were each measured when written, on the
release as it then was, and say which sections they looked at; they have
not all been redone on the sections added since.

The public release holds 589 sections from 233 USGS sources (156 pass, 433
review): 107 from 51 maps of Washington's run (`states/WA.md`), 90 from 31
of Idaho's (`states/ID.md`), 82 from 35 of Montana's (`states/MT.md`), 62
from 29 of Oregon's (`states/OR.md`), 106 from 37 of Wyoming's
(`states/WY.md`), and 142 from 50 sources of the sets there were before
the states: Death Valley 23 (7 maps), Asheville 14 (3), the Great Smoky
Mountains 29 (6), New Jersey and New York 21 (7), the Ozarks 18 (15),
Leadville 33 (11) and Moab 4 (1) (`~/bsg-cross/release`). For other kinds
of sheet, numbers come from the local not-for-distribution build with
everything in it (649 sections from 262 sources, 171 pass, 478 review; `bsgx
release --include-unverified --include-unidentified`,
`~/bsg-cross/release-local`). Reproduce the per-section numbers with:

    uv run python tools/release_quality.py ~/bsg-cross/release
    uv run python tools/release_quality.py ~/bsg-cross/release --markdown   # the table below

Related: `FAILED_SECTIONS.md` (sections that don't reach the release) and
`FAULT_DETECTION.md` (fault detection on scans and strips).

## Public release, per section

| Section | QA | r | RMSE m | Offset m | Bias m | Polygons | Named % | Unidentified % (units) | Faults |
|---|---|---|---|---|---|---|---|---|---|
| Aladdin S1 | review | 0.885 | 74 | 550 | 60 | 55 | 39 | 61 (40) | 1 |
| Aladdin S2 | review | 0.740 | 59 | 600 | 51 | 18 | 21 | 79 (8) | 0 |
| Aladdin S3 | review | 0.944 | 168 | −740 | −164 | 48 | 54 | 46 (29) | 0 |
| Aladdin S4 | review | 0.977 | 72 | 790 | 65 | 35 | 30 | 70 (21) | 0 |
| Aladdin S5 | review | 0.960 | 159 | −800 | −159 | 30 | 55 | 45 (14) | 0 |
| Asheville S1 | review | 0.896 | 58 | 20 | 26 | 14 | 96 | 4 (2) | 2 |
| Asheville S2 | review | 0.878 | 82 | −20 | −53 | 18 | 95 | 5 (5) | 0 |
| Asheville S3 | review | 0.972 | 54 | 100 | 44 | 32 | 64 | 36 (14) | 0 |
| Asheville S4 | pass | 0.921 | 111 | 50 | 97 | 21 | 98 | 2 (1) | 0 |
| Asheville S5 | pass | 0.954 | 86 | −100 | −63 | 31 | 76 | 24 (14) | 0 |
| Asheville S6 | review | 0.885 | 104 | −10 | 97 | 9 | 57 | 43 (5) | 0 |
| Boise S3 | review | 0.857 | 666 | 800 | −666 | 23 | 72 | 26 (7) | 0 |
| Boise S4 | pass | 0.971 | 112 | −160 | 51 | 14 | 89 | 10 (9) | 0 |
| Boise S5 | review | 0.896 | 457 | 780 | −455 | 13 | 64 | 26 (8) | 0 |
| Bulletin 1027-B A | pass | 0.991 | 28 | 40 | −12 | 50 | 91 | 9 (27) | 0 |
| Bulletin 1027-B B | review | 0.996 | 46 | −30 | −20 | 108 | 91 | 9 (54) | 1 |
| Bulletin 1027-B C | review | 0.997 | 28 | −10 | 13 | 95 | 89 | 11 (42) | 1 |
| Bulletin 1027-M A | review | 0.952 | 107 | 500 | 66 | 9 | 67 | 0 (2) | 16 |
| Bulletin 1042-A A | review | 0.995 | 12 | −10 | 7 | 42 | 69 | 31 (22) | 2 |
| Bulletin 1042-A B | pass | 0.986 | 16 | −10 | 6 | 55 | 84 | 13 (18) | 11 |
| Bulletin 1042-A C | review | 0.994 | 16 | 0 | 14 | 27 | 75 | 6 (8) | 6 |
| Bulletin 1042-A D | review | 0.991 | 20 | 40 | 19 | 28 | 60 | 40 (16) | 10 |
| Bulletin 1042-N B | review | 0.985 | 18 | 210 | −20 | 27 | 83 | 0 (1) | 3 |
| Bulletin 1063-B A | pass | 0.999 | 12 | −10 | 11 | 67 | 84 | 16 (37) | 0 |
| Bulletin 1063-H A | review | 0.996 | 15 | 10 | 10 | 92 | 52 | 48 (68) | 1 |
| Bulletin 1063-H B | review | 0.999 | 7 | 10 | 5 | 140 | 54 | 46 (107) | 0 |
| Bulletin 1063-I A | review | 0.996 | 9 | 30 | −5 | 79 | 46 | 54 (66) | 0 |
| Bulletin 1063-I B | review | 0.999 | 10 | −20 | 6 | 67 | 57 | 43 (51) | 0 |
| Bulletin 1063-I C | review | 0.999 | 7 | 20 | −2 | 37 | 68 | 32 (29) | 0 |
| Bulletin 1078 A | review | 0.996 | 30 | 0 | 18 | 27 | 72 | 28 (3) | 0 |
| Bulletin 1078 B | review | 0.995 | 42 | −230 | −33 | 9 | 73 | 27 (4) | 1 |
| Bulletin 1078 C | pass | 0.997 | 26 | 0 | −19 | 11 | 86 | 14 (4) | 3 |
| Bulletin 1078 D | review | 0.997 | 28 | 20 | 4 | 29 | 53 | 47 (7) | 1 |
| Bulletin 1078 E | review | 0.998 | 19 | 30 | 16 | 19 | 81 | 19 (4) | 2 |
| Bulletin 1078 F | pass | 0.996 | 20 | −10 | 7 | 29 | 80 | 20 (6) | 0 |
| Bulletin 1081-C B | review | 0.939 | 54 | 170 | 46 | 44 | 76 | 24 (30) | 3 |
| Bulletin 1081-E A | review | 0.961 | 63 | −130 | 51 | 56 | 21 | 79 (50) | 0 |
| Bulletin 1081-F A | review | 0.995 | 47 | 40 | −24 | 31 | 3 | 9 (29) | 1 |
| Bulletin 1081-F B | review | 0.997 | 41 | 190 | −0 | 49 | 6 | 17 (44) | 3 |
| Bulletin 1081-F C | review | 0.996 | 66 | 20 | 49 | 49 | 74 | 26 (44) | 4 |
| Bulletin 1081-F D | review | 0.991 | 69 | 20 | 47 | 65 | 81 | 19 (56) | 1 |
| Bulletin 1107-G A | review | 0.975 | 21 | −150 | −8 | 37 | 50 | 50 (19) | 1 |
| Bulletin 1107-G B | pass | 0.987 | 10 | 10 | 1 | 16 | 81 | 19 (5) | 1 |
| Bulletin 1111-F A | pass | 0.991 | 40 | 20 | −7 | 26 | 85 | 15 (12) | 4 |
| Bulletin 1111-F D | pass | 0.982 | 52 | 10 | 7 | 54 | 91 | 9 (33) | 3 |
| Bulletin 1111-G B | review | 0.978 | 9 | 20 | 4 | 9 | 95 | 5 (5) | 0 |
| Bulletin 1111-G C | review | 0.974 | 6 | −70 | −3 | 1 | 100 | 0 (0) | 0 |
| Bulletin 1121-E A | review | 0.987 | 49 | −80 | 45 | 85 | 95 | 5 (51) | 0 |
| Bulletin 1121-E B | review | 0.938 | 35 | 20 | −15 | 137 | 91 | 9 (98) | 0 |
| Bulletin 1121-G A | review | 0.976 | 27 | −260 | 25 | 69 | 90 | 10 (33) | 16 |
| Bulletin 1121-J A | review | 0.928 | 28 | −60 | −17 | 21 | 76 | 24 (10) | 3 |
| Bulletin 1121-M A | review | 0.994 | 16 | 10 | 9 | 61 | 0 | 7 (39) | 2 |
| Bulletin 1121-M B | review | 0.993 | 12 | −40 | 3 | 49 | 0 | 25 (32) | 0 |
| Bulletin 1122-D A | review | 0.990 | 73 | −100 | 69 | 99 | 45 | 55 (76) | 0 |
| Bulletin 1122-D B | review | 0.992 | 39 | 70 | 26 | 33 | 71 | 29 (14) | 1 |
| Bulletin 1131 A | review | 0.985 | 24 | 50 | 8 | 27 | 62 | 38 (12) | 4 |
| Bulletin 1131 B | review | 0.981 | 22 | −120 | −2 | 32 | 88 | 12 (25) | 0 |
| Bulletin 1141-F A | review | 0.986 | 19 | −20 | 13 | 5 | 100 | 0 (0) | 2 |
| Bulletin 1141-K A | review | 0.995 | 29 | 20 | −0 | 15 | 71 | 29 (9) | 5 |
| Bulletin 1141-K B | review | 0.998 | 23 | 20 | 2 | 38 | 18 | 82 (32) | 7 |
| Bulletin 1141-K C | review | 0.991 | 30 | 20 | 15 | 33 | 36 | 64 (24) | 5 |
| Bulletin 1141-K D | review | 0.998 | 24 | 60 | −6 | 25 | 48 | 52 (17) | 4 |
| Bulletin 1141-P B | review | 0.979 | 40 | 80 | 39 | 40 | 89 | 11 (10) | 1 |
| Bulletin 1142-A A | review | 0.997 | 53 | 0 | 49 | 29 | 0 | 16 (15) | 8 |
| Bulletin 1142-F E | review | 0.914 | 52 | −10 | 21 | 9 | 37 | 63 (6) | 0 |
| Bulletin 1147-F E | review | 0.992 | 24 | 20 | 13 | 25 | 82 | 18 (17) | 3 |
| Bulletin 1151 B | review | 0.980 | 26 | 80 | 18 | 13 | 61 | 39 (11) | 1 |
| Bulletin 1151 C | review | 0.992 | 43 | 30 | 39 | 18 | 53 | 47 (16) | 0 |
| Bulletin 1151 D | review | 0.998 | 20 | 10 | 15 | 27 | 4 | 96 (25) | 0 |
| Bulletin 1151 E | review | 0.997 | 27 | 10 | 23 | 29 | 17 | 83 (26) | 1 |
| Bulletin 1153 A | review | 0.995 | 16 | 0 | 7 | 19 | 10 | 90 (14) | 3 |
| Bulletin 1153 B.p2 | review | 0.996 | 38 | 30 | 33 | 38 | 38 | 4 (7) | 5 |
| Bulletin 1153 B.p4 | review | 0.961 | 32 | −60 | −2 | 56 | 28 | 72 (28) | 7 |
| Bulletin 1153 C.p2 | review | 0.993 | 23 | 40 | 12 | 45 | 66 | 34 (26) | 4 |
| Bulletin 1153 C.p4 | pass | 0.980 | 35 | 10 | 8 | 124 | 89 | 11 (82) | 5 |
| Bulletin 1153 D.p2 | review | 0.994 | 39 | 30 | 31 | 43 | 54 | 46 (30) | 3 |
| Bulletin 1153 D.p4 | review | 0.971 | 38 | −90 | −11 | 34 | 95 | 5 (13) | 6 |
| Bulletin 1153 E | review | 0.993 | 30 | 60 | 19 | 49 | 60 | 40 (29) | 3 |
| Bulletin 1161-F C | review | 0.908 | 87 | −40 | 72 | 29 | 91 | 9 (7) | 3 |
| Bulletin 1162-D A | review | 0.997 | 18 | 0 | 7 | 4 | 100 | 0 (0) | 0 |
| Bulletin 1162-D B | review | 0.993 | 32 | 20 | 28 | 19 | 99 | 1 (8) | 0 |
| Bulletin 1162-D C | review | 0.947 | 64 | 0 | −46 | 6 | 97 | 3 (2) | 0 |
| Bulletin 1169 A | review | 0.995 | 69 | −30 | 64 | 19 | 76 | 24 (3) | 4 |
| Bulletin 1169 B | review | 0.994 | 34 | −20 | 27 | 20 | 68 | 32 (5) | 7 |
| Bulletin 1181-B C | review | 0.921 | 28 | −10 | 25 | 82 | 96 | 4 (18) | 10 |
| Bulletin 1181-B D | review | 0.951 | 27 | 160 | 19 | 65 | 98 | 2 (14) | 13 |
| Bulletin 1181-L A | review | 0.898 | 56 | 130 | 39 | 24 | 79 | 21 (9) | 3 |
| Bulletin 1181-L B | review | 0.990 | 30 | 170 | 48 | 14 | 96 | 4 (2) | 7 |
| Bulletin 1181-L C | review | 0.989 | 21 | 190 | 46 | 7 | 100 | 0 (0) | 4 |
| Bulletin 1181-L D | review | 0.927 | 21 | −10 | 14 | 8 | 100 | 0 (0) | 7 |
| Bulletin 1181-L E | review | 0.992 | 52 | 20 | 44 | 11 | 99 | 1 (1) | 3 |
| Bulletin 1205 A | review | 0.995 | 57 | −30 | 55 | 121 | 84 | 16 (58) | 11 |
| Bulletin 1205 B | review | 0.997 | 56 | 10 | 52 | 125 | 90 | 10 (52) | 4 |
| Bulletin 1205 C | review | 0.997 | 52 | 10 | 48 | 130 | 87 | 13 (53) | 7 |
| Bulletin 1205 D | pass | 0.995 | 29 | −10 | 26 | 83 | 87 | 13 (39) | 4 |
| Bulletin 1217 A | review | 0.993 | 13 | 0 | −6 | 46 | 9 | 91 (39) | 1 |
| Bulletin 1217 B | review | 0.950 | 60 | −200 | 10 | 49 | 39 | 61 (30) | 1 |
| Bulletin 1217 C | review | 0.916 | 76 | −40 | −46 | 42 | 38 | 62 (32) | 1 |
| Bulletin 1217 D | review | 0.988 | 30 | 40 | 18 | 50 | 24 | 76 (45) | 1 |
| Bulletin 1217 E | review | 0.996 | 14 | 10 | 9 | 50 | 49 | 51 (39) | 1 |
| Bulletin 1277 A | pass | 0.999 | 26 | −40 | 23 | 60 | 81 | 19 (20) | 3 |
| Bulletin 543 C | review | 0.925 | 82 | −70 | 55 | 22 | 53 | 47 (8) | 1 |
| Bulletin 543 F | review | 0.960 | 100 | 530 | 87 | 37 | 56 | 44 (18) | 2 |
| Bulletin 543 G | review | 0.889 | 177 | 400 | 102 | 33 | 82 | 18 (8) | 1 |
| Bulletin 713 D | review | 0.843 | 35 | 240 | 22 | 9 | 39 | 61 (5) | 1 |
| Bulletin 713 I | review | 0.893 | 62 | −80 | 59 | 13 | 41 | 59 (9) | 1 |
| Bulletin 713 R | review | 0.372 | 93 | 770 | −61 | 10 | 70 | 30 (7) | 1 |
| Bulletin 803 F | review | 0.982 | 23 | −230 | 15 | 10 | 55 | 45 (5) | 2 |
| Bulletin 803 H | review | 0.979 | 32 | 0 | 20 | 10 | 93 | 7 (3) | 2 |
| Bulletin 804 A | review | 0.911 | 150 | 10 | 139 | 8 | 98 | 2 (1) | 3 |
| Bulletin 804 E | review | 0.905 | 54 | −10 | 51 | 4 | 91 | 9 (1) | 1 |
| Bulletin 804 K | review | 0.918 | 48 | 220 | 45 | 11 | 99 | 1 (4) | 0 |
| Bulletin 814 B | review | 0.962 | 383 | −60 | 346 | 18 | 98 | 2 (4) | 7 |
| Bulletin 854 B | pass | 0.955 | 103 | 220 | 29 | 23 | 91 | 9 (8) | 7 |
| Bulletin 856 A | review | 0.870 | 343 | −800 | 235 | 20 | 33 | 67 (10) | 0 |
| Bulletin 877 A | review | 0.988 | 77 | 30 | −27 | 24 | 97 | 3 (12) | 0 |
| Bulletin 877 B | review | 0.955 | 142 | 40 | −93 | 33 | 98 | 2 (16) | 2 |
| Bulletin 877 C | pass | 0.930 | 92 | 0 | 47 | 28 | 89 | 11 (10) | 1 |
| Bulletin 877 E | review | 0.895 | 89 | 20 | 49 | 18 | 97 | 3 (7) | 1 |
| Bulletin 877 F | review | 0.917 | 361 | 80 | 282 | 15 | 99 | 1 (2) | 0 |
| Bulletin 944-C B | review | 0.976 | 32 | −20 | 26 | 19 | 90 | 10 (10) | 0 |
| Bulletin 944-C C | review | 0.997 | 28 | 10 | 23 | 6 | 95 | 5 (1) | 0 |
| Bulletin 944-C D | pass | 0.999 | 33 | −40 | 26 | 30 | 99 | 1 (7) | 0 |
| Butte special S3 | review | 0.997 | 10 | 100 | 2 | 31 | 96 | 4 (2) | 29 |
| C-120 A | review | 0.963 | 16 | 70 | 6 | 14 | 0 | 0 (4) | 0 |
| C-121 A | review | 0.977 | 10 | 10 | 7 | 9 | 0 | 0 (0) | 0 |
| C-141 A | pass | 0.994 | 11 | −10 | 8 | 20 | 100 | 0 (0) | 2 |
| C-23 A | review | 0.983 | 51 | 410 | −44 | 1 | 100 | 0 (0) | 0 |
| C-23 C | pass | 0.980 | 46 | −110 | −4 | 1 | 100 | 0 (0) | 0 |
| C-77 A | pass | 0.971 | 6 | 10 | −5 | 29 | 93 | 7 (20) | 0 |
| C-78 A | review | 0.921 | 16 | 0 | 2 | 12 | 93 | 7 (9) | 0 |
| C-79 A | review | 0.919 | 15 | −60 | −10 | 11 | 99 | 1 (1) | 0 |
| C-85 A | pass | 0.978 | 15 | 10 | 1 | 15 | 92 | 8 (2) | 1 |
| C-91 A | review | 0.964 | 18 | −10 | 15 | 16 | 64 | 36 (3) | 0 |
| C-97-A A | pass | 0.973 | 99 | −110 | 85 | 9 | 99 | 1 (1) | 0 |
| C-97-A B | pass | 0.989 | 52 | 10 | 27 | 5 | 100 | 0 (1) | 0 |
| C-97-A C | pass | 0.993 | 44 | 20 | 21 | 5 | 92 | 8 (2) | 0 |
| Coos Bay S5 | review | -0.273 | 118 | −800 | 63 | 29 | 13 | 87 (24) | 0 |
| Devils Tower S1 | review | 0.866 | 59 | 190 | 51 | 46 | 39 | 61 (31) | 0 |
| Devils Tower S2 | review | 0.897 | 42 | −410 | 34 | 14 | 55 | 45 (9) | 0 |
| Devils Tower S3 | review | 0.923 | 44 | 460 | 16 | 43 | 24 | 76 (33) | 0 |
| Devils Tower S4 | review | 0.928 | 60 | −450 | 34 | 44 | 36 | 64 (32) | 0 |
| Ellensburg S1 | pass | 0.984 | 65 | −50 | 44 | 4 | 100 | 0 (0) | 0 |
| Ellensburg S2 | review | 0.984 | 74 | −80 | 48 | 11 | 8 | 92 (9) | 0 |
| Ellensburg S4 | review | 0.991 | 43 | 640 | 20 | 6 | 24 | 76 (2) | 0 |
| Franklin Furnace S1 | pass | 0.972 | 26 | −100 | 18 | 1 | 100 | 0 (0) | 0 |
| Franklin Furnace S2 | pass | 0.978 | 17 | −90 | 13 | 7 | 79 | 21 (1) | 0 |
| Franklin Furnace S3 | review | 0.963 | 40 | −230 | 44 | 6 | 85 | 15 (2) | 0 |
| Franklin Furnace S4 | review | 0.964 | 32 | −420 | 32 | 15 | 96 | 4 (2) | 0 |
| Franklin Furnace S5 | review | 0.911 | 21 | −240 | 5 | 11 | 67 | 33 (4) | 0 |
| Geologic Atlas of the United States Folio GF-55 S1 | review | 0.986 | 81 | 410 | 55 | 36 | 45 | 55 (19) | 0 |
| Geologic Atlas of the United States Folio GF-55 S5 | review | 0.979 | 107 | 70 | 77 | 18 | 57 | 43 (9) | 0 |
| Geologic Atlas of the United States Folio GF-55 S7 | review | 0.910 | 126 | 800 | 121 | 9 | 67 | 33 (4) | 0 |
| Geologic Atlas of the United States Folio GF-55 S8 | pass | 0.927 | 165 | 280 | 94 | 22 | 81 | 19 (4) | 0 |
| Geologic Investigations Series Map I-2463 A | review | 0.999 | 11 | 20 | 5 | 39 | 99 | 1 (2) | 21 |
| Geologic Investigations Series Map I-2538 A | pass | 0.997 | 20 | −30 | 8 | 38 | 94 | 6 (2) | 0 |
| Geologic Investigations Series Map I-2538 B | pass | 0.996 | 24 | −10 | −0 | 31 | 100 | 0 (1) | 0 |
| Geologic Investigations Series Map I-2538 C | pass | 0.996 | 24 | −10 | 1 | 30 | 90 | 10 (4) | 0 |
| Geologic Investigations Series Map I-2592 A | review | 0.987 | 60 | −120 | 46 | 17 | 92 | 8 (1) | 0 |
| Geologic Investigations Series Map I-2592 B | pass | 0.997 | 25 | 50 | 10 | 31 | 97 | 3 (2) | 0 |
| Geologic Investigations Series Map I-2592 C | pass | 0.998 | 39 | 60 | −19 | 59 | 93 | 7 (7) | 10 |
| Geologic Investigations Series Map I-2592 D | pass | 0.999 | 25 | 30 | 8 | 58 | 89 | 11 (6) | 7 |
| Geologic Investigations Series Map I-2618 A | review | 0.968 | 19 | −40 | −17 | 33 | 100 | 0 (0) | 2 |
| Geologic Investigations Series Map I-2634 C | review | 0.980 | 56 | 50 | −10 | 41 | 86 | 14 (3) | 14 |
| Geologic Investigations Series Map I-2653 A | review | 0.983 | 6 | −10 | −0 | 20 | 1 | 3 (1) | 7 |
| Geologic Investigations Series Map I-2653 B | review | 0.986 | 7 | −20 | 1 | 27 | 29 | 0 (0) | 3 |
| Geologic Investigations Series Map I-2656 A | review | 0.999 | 40 | 0 | −40 | 34 | 100 | 0 (3) | 3 |
| Geologic Investigations Series Map I-2656 B | pass | 0.998 | 30 | 40 | −29 | 38 | 99 | 1 (4) | 1 |
| Geologic Investigations Series Map I-2683 A | review | 0.984 | 36 | −620 | 14 | 5 | 100 | 0 (0) | 3 |
| Geologic Investigations Series Map I-2683 B | review | 0.993 | 81 | −490 | −57 | 20 | 100 | 0 (1) | 0 |
| Geologic Investigations Series Map I-2722 A | pass | 0.991 | 8 | 30 | 2 | 40 | 99 | 1 (1) | 4 |
| Geologic Investigations Series Map I-2749 A | review | 0.940 | 9 | 40 | −2 | 53 | 97 | 3 (1) | 3 |
| Geologic Investigations Series Map I-2767 A | review | 0.977 | 10 | 90 | 5 | 35 | 96 | 4 (1) | 2 |
| Geologic Investigations Series Map I-2774 A | review | 0.992 | 31 | −30 | 23 | 48 | 91 | 9 (3) | 7 |
| Geologic Investigations Series Map I-2774 B | review | 0.977 | 43 | 30 | −40 | 31 | 99 | 1 (2) | 6 |
| Geologic Investigations Series Map I-2774 C | pass | 0.999 | 10 | −20 | 8 | 24 | 100 | 0 (1) | 7 |
| Geologic Investigations Series Map I-2774 D | pass | 0.999 | 15 | 10 | −7 | 24 | 100 | 0 (0) | 12 |
| Geologic Investigations Series Map I-2775 A | review | 0.968 | 8 | −40 | 2 | 56 | 100 | 0 (0) | 3 |
| Geologic Investigations Series Map I-2802 A | review | 0.949 | 11 | 40 | 2 | 21 | 100 | 0 (0) | 2 |
| Geologic Investigations Series Map I-2803 A | review | 0.943 | 26 | −10 | 6 | 43 | 100 | 0 (0) | 9 |
| Geologic Quadrangle Map GQ-1681 A | review | 0.989 | 28 | 10 | −23 | 25 | 14 | 86 (18) | 0 |
| Geologic Quadrangle Map GQ-1681 B | review | 0.999 | 11 | 10 | −0 | 86 | 73 | 27 (72) | 1 |
| Geologic Quadrangle Map GQ-1681 C | review | 0.962 | 29 | −30 | 9 | 76 | 87 | 13 (50) | 9 |
| Geologic Quadrangle Map GQ-1682 A | review | 0.998 | 20 | 10 | 5 | 90 | 98 | 2 (31) | 2 |
| Geologic Quadrangle Map GQ-1682 B | pass | 0.999 | 15 | 0 | 8 | 33 | 99 | 1 (8) | 0 |
| Geologic Quadrangle Map GQ-1682 C | review | 0.999 | 26 | −40 | 23 | 68 | 99 | 1 (17) | 0 |
| Geologic Quadrangle Map GQ-1729 A | review | 0.998 | 26 | 10 | 25 | 34 | 100 | 0 (6) | 4 |
| Geologic Quadrangle Map GQ-438 A | review | 0.979 | 67 | 30 | −14 | 31 | 64 | 36 (16) | 6 |
| Geologic Quadrangle Map GQ-438 B | review | 0.996 | 48 | −20 | −30 | 46 | 36 | 64 (26) | 8 |
| I-1311 A | review | 0.873 | 665 | −800 | −647 | 103 | 94 | 6 (39) | 21 |
| I-1362 A | pass | 0.995 | 12 | −10 | −0 | 71 | 100 | 0 (3) | 1 |
| I-1362 B | pass | 0.995 | 15 | −20 | −4 | 49 | 100 | 0 (5) | 0 |
| I-1450 A | review | 0.969 | 78 | 10 | 69 | 100 | 79 | 21 (42) | 10 |
| I-1508-B A | review | 0.968 | 138 | −10 | −85 | 41 | 100 | 0 (5) | 8 |
| I-1509-A A | pass | 0.922 | 179 | −60 | 136 | 165 | 76 | 24 (44) | 15 |
| I-1509-A B | pass | 0.963 | 124 | −410 | 81 | 138 | 95 | 5 (60) | 25 |
| I-1882 B | review | 0.983 | 71 | −130 | 38 | 71 | 99 | 1 (16) | 11 |
| I-1882 C | review | 0.990 | 66 | −10 | 48 | 32 | 98 | 2 (7) | 19 |
| I-1882 D | review | 0.988 | 53 | 20 | 41 | 82 | 86 | 14 (27) | 15 |
| I-1891 B | pass | 0.996 | 117 | −40 | 108 | 24 | 94 | 6 (8) | 0 |
| I-1891 C | review | 0.982 | 135 | −130 | 116 | 26 | 100 | 0 (1) | 0 |
| I-1963 B | pass | 0.987 | 73 | −40 | −15 | 87 | 89 | 11 (37) | 6 |
| I-2088 A | pass | 0.987 | 21 | −20 | 9 | 61 | 100 | 0 (5) | 2 |
| I-2088 B | pass | 0.978 | 23 | −10 | −1 | 64 | 100 | 0 (10) | 1 |
| I-2088 C | pass | 0.997 | 16 | −10 | 6 | 78 | 85 | 15 (32) | 2 |
| I-2088 D | pass | 0.998 | 14 | −10 | −0 | 19 | 100 | 0 (2) | 7 |
| I-2201 A | pass | 0.999 | 12 | 40 | 4 | 117 | 99 | 1 (25) | 3 |
| I-2201 B | review | 0.992 | 31 | −20 | 9 | 65 | 97 | 3 (11) | 11 |
| I-2280 B | review | 0.995 | 39 | −30 | 33 | 102 | 36 | 64 (71) | 12 |
| I-2280 C | review | 0.983 | 55 | −30 | 52 | 46 | 30 | 70 (30) | 5 |
| I-2455 A | review | 0.998 | 33 | 40 | 28 | 137 | 98 | 2 (52) | 3 |
| I-2455 B | pass | 0.999 | 43 | 40 | 41 | 233 | 88 | 12 (131) | 5 |
| I-2660 B | review | 0.997 | 32 | 10 | 1 | 33 | 38 | 62 (12) | 6 |
| I-2660 E | review | 0.998 | 30 | −20 | −3 | 38 | 67 | 33 (6) | 6 |
| I-2660 H | review | 0.998 | 25 | 40 | −10 | 76 | 4 | 96 (21) | 1 |
| I-2660 I | review | 0.874 | 328 | 70 | −75 | 70 | 7 | 93 (14) | 5 |
| I-2719 B | review | 0.977 | 5 | 0 | 4 | 4 | 99 | 1 (1) | 0 |
| I-330 A | review | 0.998 | 1 | 30 | −1 | 68 | 0 | 22 (59) | 0 |
| I-330 B | review | 0.999 | 1 | 0 | 0 | 40 | 0 | 8 (21) | 0 |
| I-367 A | review | 0.988 | 7 | 180 | 5 | 29 | 96 | 4 (8) | 0 |
| I-589 C | review | 0.966 | 31 | −310 | −7 | 55 | 0 | 2 (11) | 1 |
| I-680 A | review | -0.261 | 224 | 800 | −19 | 17 | 88 | 12 (13) | 2 |
| I-680 B | pass | 0.914 | 81 | 590 | −68 | 16 | 89 | 11 (5) | 8 |
| I-680 D | review | 0.936 | 44 | −100 | −15 | 22 | 43 | 57 (10) | 18 |
| I-680 E | pass | 0.928 | 87 | 450 | −76 | 12 | 91 | 9 (2) | 14 |
| I-830 A | review | 0.950 | 84 | −140 | 55 | 99 | 79 | 21 (29) | 7 |
| I-830 B | review | 0.997 | 26 | −60 | −21 | 47 | 33 | 67 (8) | 10 |
| Knoxville S2 | review | 0.461 | 36 | 380 | −0 | 4 | 63 | 37 (2) | 3 |
| Knoxville S3 | review | 0.964 | 120 | −270 | 16 | 46 | 56 | 44 (28) | 7 |
| Knoxville S4 | review | 0.186 | 53 | −340 | 42 | 9 | 55 | 45 (5) | 0 |
| Knoxville S5 | review | 0.903 | 75 | −630 | 57 | 9 | 64 | 36 (5) | 0 |
| Knoxville S7 | review | 0.918 | 150 | 320 | −9 | 38 | 64 | 36 (19) | 2 |
| Knoxville S8 | review | 0.860 | 163 | −680 | −40 | 37 | 49 | 51 (21) | 3 |
| Little Belt Mountains S2 | review | 0.898 | 270 | −110 | −253 | 4 | 92 | 8 (3) | 0 |
| Little Belt Mountains S4 | review | 0.789 | 120 | 800 | −111 | 12 | 81 | 19 (6) | 0 |
| Little Belt Mountains S5 | review | 0.866 | 118 | 410 | 108 | 2 | 100 | 0 (0) | 1 |
| Little Belt Mountains S6 | review | 0.325 | 132 | −800 | 122 | 5 | 73 | 27 (3) | 0 |
| Little Belt Mountains S7 | review | 0.944 | 147 | −50 | 113 | 22 | 8 | 92 (21) | 4 |
| Livingston S1 | review | 0.982 | 94 | 410 | −33 | 34 | 33 | 67 (18) | 0 |
| Livingston S2 | review | 0.651 | 147 | 410 | 19 | 27 | 33 | 67 (17) | 0 |
| Livingston S3 | review | 0.948 | 170 | 60 | −110 | 22 | 19 | 81 (16) | 0 |
| Mineral Investigations Field Studies Map MF-302 A | review | 0.948 | 30 | 150 | −24 | 15 | 63 | 37 (5) | 4 |
| Miscellaneous Field Studies Map MF-2171 B | pass | 0.979 | 60 | 10 | −41 | 12 | 91 | 9 (1) | 3 |
| Miscellaneous Field Studies Map MF-2171 C | review | 0.969 | 47 | 10 | −15 | 19 | 96 | 4 (1) | 2 |
| Miscellaneous Field Studies Map MF-2259 A | review | 0.970 | 78 | 10 | −59 | 23 | 33 | 67 (1) | 2 |
| Mount Mitchell S1 | pass | 0.977 | 79 | 170 | 43 | 30 | 77 | 23 (17) | 0 |
| Mount Mitchell S2 | review | 0.793 | 70 | 30 | 56 | 6 | 93 | 7 (2) | 0 |
| Mount Mitchell S3 | review | 0.985 | 78 | −50 | 26 | 33 | 58 | 42 (18) | 0 |
| Mount Mitchell S4 | pass | 0.971 | 84 | −150 | 56 | 9 | 97 | 3 (3) | 0 |
| Mount Mitchell S5 | review | 0.858 | 87 | 50 | 48 | 5 | 99 | 1 (1) | 0 |
| Nantahala S1 | review | 0.936 | 104 | −70 | 52 | 5 | 100 | 0 (0) | 0 |
| Nantahala S2 | review | 0.825 | 66 | −110 | 10 | 20 | 84 | 16 (11) | 0 |
| Nantahala S3 | review | 0.972 | 119 | 50 | 71 | 50 | 69 | 31 (34) | 0 |
| Nantahala S4 | pass | 0.952 | 75 | −60 | −1 | 5 | 95 | 5 (3) | 0 |
| Nantahala S5 | review | 0.888 | 31 | −70 | 5 | 11 | 86 | 14 (7) | 2 |
| Newcastle S2 | review | 0.981 | 113 | 760 | −116 | 49 | 33 | 67 (40) | 0 |
| Newcastle S3 | review | 0.985 | 88 | 800 | −92 | 27 | 23 | 77 (22) | 0 |
| Newcastle S5 | review | 0.965 | 88 | 800 | −88 | 41 | 36 | 64 (28) | 0 |
| Newcastle S6 | review | 0.980 | 102 | 460 | −99 | 44 | 33 | 67 (32) | 0 |
| Newcastle S7 | review | 0.953 | 102 | 680 | −101 | 30 | 51 | 49 (17) | 0 |
| OF-2000-351 A | pass | 0.984 | 15 | 60 | 14 | 25 | 100 | 0 (0) | 0 |
| OF-2000-351 C | pass | 0.997 | 5 | 20 | −2 | 25 | 100 | 0 (0) | 0 |
| OF-2000-376 A | pass | 0.984 | 33 | 190 | −8 | 309 | 95 | 5 (8) | 28 |
| OF-2000-376 B | pass | 0.983 | 45 | 160 | 11 | 179 | 99 | 1 (4) | 33 |
| OF-2000-376 C | review | 0.996 | 204 | −90 | −216 | 164 | 97 | 3 (2) | 18 |
| OF-2008-1103 A | review | 0.971 | 47 | 30 | 25 | 59 | 91 | 9 (6) | 3 |
| OF-2008-1103 B | review | 0.987 | 33 | −30 | 10 | 38 | 98 | 2 (5) | 6 |
| OF-2008-1103 C | review | 0.875 | 17 | 20 | −7 | 28 | 95 | 5 (6) | 0 |
| OF-2009-1186 A | pass | 0.994 | 16 | 30 | −16 | 51 | 100 | 0 (0) | 3 |
| OF-2009-1186 B | pass | 0.996 | 18 | −40 | −18 | 38 | 96 | 4 (3) | 3 |
| OF-2014-1063 A | pass | 0.999 | 14 | 70 | −11 | 64 | 99 | 1 (2) | 8 |
| OF-56-38 A | review | 0.997 | 23 | 170 | −0 | 146 | 0 | 5 (88) | 9 |
| OF-56-38 D | review | 0.969 | 21 | 10 | 5 | 41 | 0 | 4 (12) | 6 |
| OF-64-108 B | review | 0.981 | 24 | 0 | −11 | 1 | 0 | 0 (0) | 3 |
| OF-64-108 C | review | 0.992 | 18 | −50 | 14 | 1 | 0 | 0 (0) | 3 |
| OF-74-36 A | pass | 0.988 | 4 | 10 | 0 | 16 | 99 | 1 (10) | 0 |
| OF-76-527 A | review | 0.944 | 86 | −30 | 66 | 27 | 97 | 3 (3) | 8 |
| OF-76-794 A | review | 0.963 | 53 | 210 | −42 | 11 | 0 | 1 (4) | 0 |
| OF-80-212 A | review | 0.909 | 13 | −10 | 4 | 42 | 93 | 7 (37) | 0 |
| OF-80-648 A | review | 0.922 | 9 | 40 | 6 | 21 | 97 | 3 (13) | 0 |
| OF-80-983 A | pass | 0.993 | 39 | 60 | 30 | 57 | 93 | 7 (40) | 0 |
| OF-81-169 B | review | 0.995 | 18 | 30 | −4 | 72 | 59 | 41 (45) | 1 |
| OF-81-581 A | review | 0.994 | 39 | −160 | −44 | 21 | 97 | 3 (15) | 0 |
| OF-81-581 B | pass | 0.997 | 32 | 40 | −25 | 15 | 95 | 5 (11) | 2 |
| OF-81-717 A | review | 0.949 | 24 | 20 | 7 | 57 | 77 | 23 (3) | 2 |
| OF-81-717 B | review | 0.937 | 15 | 10 | 11 | 87 | 81 | 19 (10) | 0 |
| OF-83-599 A | review | 0.970 | 65 | −40 | 5 | 35 | 71 | 29 (6) | 0 |
| OF-83-748 A | review | 0.992 | 16 | −30 | 12 | 20 | 0 | 4 (2) | 3 |
| OF-83-748 B | review | 0.988 | 21 | −100 | 21 | 27 | 0 | 21 (2) | 1 |
| OF-83-748 C | review | 0.962 | 11 | 70 | 9 | 16 | 0 | 2 (1) | 6 |
| OF-89-212 A | review | 0.927 | 78 | 0 | 40 | 38 | 39 | 61 (22) | 18 |
| OF-89-212 B | pass | 0.998 | 24 | −10 | 19 | 56 | 83 | 17 (21) | 14 |
| OF-89-309 A | review | 0.997 | 22 | 10 | −14 | 42 | 89 | 11 (24) | 0 |
| OF-89-309 B | pass | 0.995 | 19 | −10 | −3 | 44 | 95 | 5 (17) | 0 |
| OF-89-309 C | review | 0.993 | 23 | −10 | −1 | 66 | 82 | 18 (30) | 0 |
| OF-89-351 A | pass | 0.995 | 26 | 0 | 23 | 22 | 96 | 4 (14) | 8 |
| OF-89-351 B | pass | 0.998 | 19 | −30 | 9 | 42 | 93 | 7 (22) | 9 |
| OF-89-431 A | review | 0.990 | 17 | 20 | 8 | 93 | 8 | 92 (12) | 10 |
| OF-90-25 A | review | 0.953 | 74 | −30 | −11 | 126 | 71 | 29 (67) | 3 |
| OF-90-25 B | review | 0.997 | 23 | −10 | −10 | 91 | 74 | 26 (37) | 10 |
| OF-91-314 A | review | 0.992 | 58 | 40 | 44 | 208 | 69 | 31 (90) | 0 |
| OF-91-314 B | review | 0.957 | 67 | −100 | 46 | 239 | 64 | 36 (102) | 0 |
| OF-92-336 A | pass | 0.998 | 30 | −30 | 27 | 74 | 86 | 14 (25) | 0 |
| OF-92-336 B | review | 0.998 | 35 | −40 | 32 | 51 | 88 | 12 (27) | 0 |
| OF-92-336 C | review | 0.991 | 46 | −20 | 35 | 114 | 79 | 21 (53) | 0 |
| OF-92-695 A | review | 0.991 | 23 | −10 | 2 | 30 | 59 | 41 (26) | 3 |
| OF-93-297 A | review | 0.996 | 28 | −20 | 24 | 45 | 97 | 3 (17) | 0 |
| OF-93-297 B | review | 0.998 | 35 | −10 | 32 | 51 | 94 | 6 (20) | 0 |
| OF-93-297 D | pass | 0.998 | 25 | −10 | 22 | 50 | 97 | 3 (14) | 0 |
| OF-93-391 A | review | 0.992 | 32 | −100 | 21 | 71 | 30 | 70 (33) | 0 |
| OF-93-391 B | review | 0.997 | 27 | −50 | 26 | 2 | 65 | 35 (1) | 0 |
| OF-93-709 A | review | 0.997 | 29 | 10 | −20 | 46 | 95 | 5 (19) | 0 |
| OF-93-709 B | review | 0.993 | 45 | 170 | −37 | 32 | 98 | 2 (20) | 0 |
| OF-94-591 A | review | 0.998 | 25 | −30 | 23 | 33 | 94 | 6 (1) | 0 |
| OF-94-591 B | review | 0.983 | 30 | −70 | 19 | 44 | 92 | 8 (1) | 0 |
| OF-94-591 C | review | 0.997 | 25 | −10 | 20 | 33 | 93 | 7 (1) | 0 |
| OF-95-20 A | review | 0.983 | 28 | −50 | 18 | 264 | 46 | 54 (91) | 6 |
| OF-96-537 A | review | 0.999 | 12 | 0 | 6 | 5 | 0 | 100 (4) | 3 |
| OF-96-704 A | review | 0.999 | 22 | −30 | 14 | 69 | 93 | 7 (16) | 0 |
| OF-96-704 B | review | 0.935 | 88 | 160 | −42 | 44 | 96 | 4 (7) | 0 |
| OF-96-704 C | review | 0.999 | 18 | −20 | 10 | 69 | 96 | 4 (14) | 0 |
| OF-97-157 A | pass | 0.997 | 22 | 10 | 5 | 26 | 96 | 4 (12) | 0 |
| OF-97-157 B | review | 0.997 | 14 | 10 | 6 | 53 | 92 | 8 (28) | 0 |
| OF-97-481 A | review | 0.951 | 70 | 20 | 36 | 69 | 14 | 86 (47) | 11 |
| OF-97-481 B | review | 0.998 | 11 | 10 | 4 | 50 | 4 | 96 (34) | 14 |
| OF-98-493 A | review | 0.995 | 27 | −30 | 26 | 77 | 26 | 74 (55) | 11 |
| OF-99-138 B | review | 0.981 | 21 | 80 | 17 | 33 | 6 | 94 (22) | 6 |
| OF-99-141 A | pass | 0.981 | 3 | 0 | 2 | 14 | 94 | 6 (1) | 3 |
| OF-99-141 B | pass | 0.977 | 10 | 10 | −7 | 20 | 100 | 0 (0) | 8 |
| OF-99-141 C | pass | 0.977 | 6 | 30 | −0 | 84 | 100 | 0 (1) | 0 |
| OF-99-331 B | review | 0.999 | 5 | −10 | −1 | 16 | 7 | 93 (9) | 4 |
| OF-99-583 A | review | 0.964 | 15 | 60 | 9 | 31 | 20 | 80 (25) | 7 |
| OF-99-583 B | review | 0.991 | 16 | 10 | 6 | 40 | 18 | 82 (23) | 10 |
| PP 1049-A A | review | 0.989 | 65 | 70 | 59 | 32 | 70 | 30 (19) | 8 |
| PP 1049-D A | review | 0.973 | 37 | 10 | 35 | 45 | 96 | 4 (17) | 3 |
| PP 1049-D B | review | 0.985 | 22 | −60 | −15 | 40 | 26 | 74 (24) | 0 |
| PP 1049-D C | review | 0.992 | 13 | 30 | 3 | 83 | 71 | 29 (43) | 0 |
| PP 1424-A C | review | 0.894 | 35 | −790 | 9 | 16 | 22 | 78 (12) | 0 |
| PP 1424-A D | review | 0.981 | 8 | −10 | −6 | 7 | 15 | 85 (6) | 0 |
| PP 152 F | review | 0.902 | 31 | 30 | −3 | 3 | 100 | 0 (0) | 2 |
| PP 152 H | review | 0.976 | 57 | 20 | −49 | 20 | 99 | 1 (8) | 8 |
| PP 152 I | review | 0.938 | 70 | 30 | −62 | 17 | 100 | 0 (5) | 4 |
| PP 152 J | review | 0.975 | 39 | −30 | −29 | 6 | 67 | 33 (3) | 3 |
| PP 152 M | review | 0.848 | 62 | 180 | −27 | 29 | 98 | 2 (18) | 6 |
| PP 152 P | review | 0.966 | 45 | 80 | 29 | 5 | 100 | 0 (1) | 1 |
| PP 152 Q | review | 0.994 | 17 | −20 | 7 | 8 | 100 | 0 (2) | 7 |
| PP 152 R | review | 0.993 | 24 | 10 | 8 | 7 | 100 | 0 (1) | 3 |
| PP 152 V | review | 0.994 | 28 | 80 | −14 | 6 | 100 | 0 (0) | 26 |
| PP 235 A | review | 0.997 | 19 | 90 | −15 | 268 | 95 | 5 (101) | 8 |
| PP 235 B | review | 0.997 | 23 | −50 | 17 | 242 | 93 | 7 (81) | 8 |
| PP 235 C | review | 0.999 | 14 | 40 | −6 | 149 | 96 | 4 (52) | 6 |
| PP 235 D | pass | 0.994 | 32 | −10 | 0 | 146 | 91 | 9 (66) | 6 |
| PP 235 E | review | 0.994 | 10 | −90 | −12 | 55 | 91 | 9 (19) | 3 |
| PP 235 F | review | 0.992 | 15 | 60 | 5 | 96 | 99 | 1 (25) | 11 |
| PP 235 G | review | 0.994 | 16 | 10 | 8 | 180 | 94 | 6 (110) | 4 |
| PP 235 H | review | 0.991 | 28 | 40 | 18 | 353 | 92 | 8 (134) | 5 |
| PP 237 A | review | 0.982 | 68 | −120 | −50 | 2 | 100 | 0 (0) | 0 |
| PP 238 B | review | 0.972 | 76 | −50 | −71 | 28 | 53 | 47 (10) | 7 |
| PP 238 D | review | 0.944 | 70 | 190 | −60 | 43 | 93 | 7 (23) | 4 |
| PP 238 H | review | 0.941 | 103 | 110 | −98 | 24 | 97 | 3 (9) | 3 |
| PP 238 I | review | 0.950 | 88 | 380 | −83 | 15 | 100 | 0 (2) | 2 |
| PP 238 K | review | 0.941 | 102 | 0 | −99 | 15 | 99 | 1 (4) | 3 |
| PP 287 A | pass | 0.973 | 14 | −10 | 4 | 21 | 99 | 1 (1) | 1 |
| PP 287 B | review | 0.932 | 34 | 0 | 28 | 32 | 99 | 1 (2) | 2 |
| PP 292 A.p2 | review | 0.990 | 12 | 50 | 2 | 6 | 94 | 6 (2) | 3 |
| PP 292 A.p3 | review | 0.983 | 14 | −10 | 10 | 23 | 78 | 22 (13) | 1 |
| PP 292 B.p1 | review | 0.998 | 28 | −90 | 26 | 17 | 59 | 41 (4) | 2 |
| PP 292 B.p3 | review | 0.997 | 19 | −20 | 16 | 52 | 89 | 11 (37) | 1 |
| PP 292 C | review | 0.924 | 46 | 140 | −40 | 15 | 86 | 14 (6) | 2 |
| PP 292 D.p1 | review | 0.989 | 19 | 0 | −15 | 11 | 82 | 18 (4) | 1 |
| PP 292 D.p2 | review | 0.966 | 11 | 10 | −7 | 25 | 80 | 20 (10) | 0 |
| PP 292 E | review | 0.993 | 15 | −120 | −1 | 6 | 99 | 1 (2) | 2 |
| PP 292 F | review | 0.987 | 46 | −170 | 2 | 10 | 98 | 2 (3) | 0 |
| PP 296 A | review | 0.928 | 136 | 40 | 57 | 54 | 86 | 14 (23) | 5 |
| PP 296 B | review | 0.892 | 354 | 450 | 291 | 123 | 68 | 32 (83) | 2 |
| PP 296 C | review | 0.929 | 233 | 220 | 202 | 58 | 74 | 26 (33) | 3 |
| PP 296 D | review | 0.952 | 147 | 60 | 103 | 132 | 46 | 54 (77) | 11 |
| PP 296 E | review | 0.987 | 124 | 170 | 113 | 58 | 69 | 31 (25) | 12 |
| PP 344-E A | review | 0.984 | 90 | −10 | −18 | 20 | 83 | 17 (9) | 5 |
| PP 344-E B | pass | 0.979 | 43 | 10 | −18 | 26 | 80 | 20 (10) | 7 |
| PP 349-A A | review | 0.977 | 49 | −10 | 43 | 41 | 0 | 4 (25) | 7 |
| PP 349-A B | review | 0.951 | 15 | 60 | 4 | 41 | 0 | 9 (24) | 7 |
| PP 349-A C | review | 0.990 | 29 | 10 | 22 | 34 | 0 | 20 (15) | 8 |
| PP 349-A D | review | 0.956 | 34 | −10 | 8 | 21 | 0 | 2 (7) | 7 |
| PP 349-A F | review | 0.870 | 17 | −10 | −8 | 31 | 0 | 4 (12) | 2 |
| PP 349-B B | review | 0.981 | 104 | 40 | 84 | 19 | 53 | 47 (11) | 10 |
| PP 349-B D | review | 0.977 | 92 | 160 | 60 | 29 | 53 | 47 (16) | 6 |
| PP 349-B E | review | 0.877 | 163 | 30 | 74 | 35 | 71 | 29 (26) | 7 |
| PP 349-B F | review | 0.948 | 116 | 0 | −8 | 15 | 45 | 55 (11) | 4 |
| PP 349-B H | pass | 0.993 | 30 | −70 | 6 | 5 | 83 | 17 (2) | 1 |
| PP 349-B I | review | 0.944 | 119 | −590 | 82 | 18 | 91 | 9 (2) | 5 |
| PP 349-D D | review | 0.979 | 81 | 20 | −65 | 17 | 98 | 2 (3) | 6 |
| PP 349-D E | review | 0.888 | 73 | 10 | −55 | 46 | 49 | 51 (30) | 4 |
| PP 349-D R | review | 0.804 | 56 | 40 | −1 | 51 | 84 | 16 (25) | 5 |
| PP 349-D T | review | 0.923 | 72 | −60 | 41 | 48 | 78 | 22 (21) | 6 |
| PP 349-D V | review | 0.934 | 51 | −50 | −18 | 51 | 71 | 29 (35) | 2 |
| PP 349-D W | review | 0.971 | 26 | −10 | −2 | 36 | 65 | 35 (20) | 3 |
| PP 388-B A | pass | 0.993 | 9 | 0 | 4 | 10 | 99 | 1 (2) | 1 |
| PP 388-B B | review | 0.893 | 22 | 10 | 14 | 11 | 99 | 1 (5) | 5 |
| PP 388-B C | review | 0.972 | 51 | −20 | 45 | 16 | 99 | 1 (10) | 4 |
| PP 413 A | review | 0.971 | 112 | −230 | 74 | 41 | 80 | 20 (23) | 8 |
| PP 413 B | review | 0.976 | 133 | 280 | 64 | 57 | 79 | 21 (35) | 11 |
| PP 413 C | review | 0.973 | 161 | 160 | 79 | 39 | 72 | 28 (27) | 5 |
| PP 413 D | review | 0.968 | 145 | 160 | 25 | 42 | 56 | 44 (24) | 3 |
| PP 414-F A | review | 0.939 | 9 | 70 | −2 | 11 | 99 | 1 (2) | 0 |
| PP 414-F D | review | 0.863 | 13 | −30 | 7 | 8 | 97 | 3 (5) | 0 |
| PP 414-F G | pass | 0.980 | 4 | 10 | 4 | 4 | 100 | 0 (0) | 0 |
| PP 428 A | review | 0.997 | 68 | 60 | 62 | 97 | 35 | 65 (50) | 1 |
| PP 428 C | review | 0.997 | 57 | −10 | 54 | 47 | 80 | 20 (28) | 0 |
| PP 428 D | review | 0.992 | 48 | 40 | 43 | 58 | 18 | 82 (32) | 0 |
| PP 444 A | review | 0.991 | 39 | 10 | 9 | 22 | 95 | 5 (13) | 0 |
| PP 444 B | review | 0.983 | 65 | 10 | −23 | 48 | 96 | 4 (14) | 0 |
| PP 444 D | review | 0.996 | 84 | −10 | 20 | 32 | 99 | 1 (8) | 0 |
| PP 444 G | review | 0.858 | 202 | −130 | −47 | 42 | 93 | 7 (30) | 0 |
| PP 454-J A | review | 0.946 | 89 | 10 | 83 | 65 | 59 | 41 (36) | 15 |
| PP 454-J B | review | 0.967 | 44 | 20 | 31 | 84 | 48 | 52 (50) | 7 |
| PP 454-J C | review | 0.936 | 62 | −10 | 31 | 89 | 83 | 17 (20) | 13 |
| PP 478 A.p1 | review | 0.914 | 92 | −20 | 22 | 18 | 69 | 31 (6) | 5 |
| PP 478 A.p2 | review | 0.912 | 297 | −20 | 79 | 34 | 98 | 2 (7) | 10 |
| PP 478 A.p3 | review | 0.993 | 19 | 0 | 5 | 11 | 66 | 34 (6) | 3 |
| PP 478 B | review | 0.946 | 94 | 60 | 36 | 52 | 60 | 40 (25) | 18 |
| PP 478 C | review | 0.981 | 68 | 10 | −26 | 53 | 82 | 18 (26) | 7 |
| PP 495-C K | review | 0.925 | 7 | −630 | 4 | 7 | 33 | 67 (5) | 0 |
| PP 495-C P | review | 0.994 | 17 | −270 | 18 | 15 | 0 | 100 (14) | 1 |
| PP 495-C Q | review | 0.519 | 87 | 0 | −72 | 12 | 23 | 77 (7) | 0 |
| PP 495-C U | review | 0.519 | 21 | −750 | 9 | 13 | 24 | 76 (12) | 2 |
| PP 495-D A | review | 0.962 | 67 | 180 | −34 | 8 | 79 | 21 (3) | 1 |
| PP 495-D B | pass | 0.951 | 82 | −350 | 33 | 21 | 97 | 3 (3) | 4 |
| PP 495-D D | pass | 0.919 | 106 | −320 | −28 | 16 | 96 | 4 (4) | 6 |
| PP 495-D G | review | 0.972 | 138 | −800 | 108 | 36 | 90 | 10 (11) | 4 |
| PP 495-D H | pass | 0.979 | 90 | −610 | −54 | 30 | 92 | 8 (10) | 2 |
| PP 495-D K | review | 0.954 | 75 | −780 | 5 | 34 | 90 | 10 (9) | 4 |
| PP 495-D N | pass | 0.959 | 121 | −510 | −90 | 61 | 90 | 10 (16) | 8 |
| PP 495-D O | review | 0.926 | 114 | −800 | −95 | 29 | 91 | 9 (11) | 7 |
| PP 495-D P | pass | 0.971 | 61 | −390 | −21 | 24 | 94 | 6 (6) | 9 |
| PP 495-D Q | review | 0.954 | 100 | 800 | −86 | 26 | 94 | 6 (6) | 3 |
| PP 495-D S | review | 0.975 | 39 | −270 | 3 | 10 | 58 | 42 (4) | 0 |
| PP 495-D T | review | 0.964 | 46 | −750 | −29 | 21 | 65 | 35 (6) | 2 |
| PP 495-D U | review | 0.942 | 84 | 770 | 81 | 21 | 87 | 13 (6) | 2 |
| PP 594-M A | pass | 0.994 | 29 | −20 | −18 | 193 | 83 | 17 (63) | 7 |
| PP 594-M C | pass | 0.987 | 38 | 30 | −12 | 209 | 84 | 16 (96) | 6 |
| PP 594-M D | pass | 0.990 | 26 | −90 | −21 | 97 | 90 | 10 (31) | 10 |
| PP 594-M E | pass | 0.989 | 35 | 20 | −22 | 240 | 84 | 16 (80) | 5 |
| PP 594-M G | pass | 0.991 | 19 | −30 | −10 | 209 | 80 | 20 (75) | 6 |
| PP 609 A | review | 0.974 | 63 | −20 | 53 | 68 | 33 | 67 (28) | 0 |
| PP 609 B | review | 0.955 | 56 | 70 | 41 | 105 | 63 | 37 (72) | 3 |
| PP 609 C | review | 0.866 | 111 | 10 | 8 | 116 | 80 | 20 (61) | 4 |
| PP 609 D | review | 0.964 | 51 | 70 | −13 | 56 | 93 | 7 (24) | 4 |
| PP 609 E | review | 0.892 | 80 | 100 | 44 | 75 | 17 | 83 (55) | 10 |
| PP 624 B | pass | 0.999 | 15 | 0 | −9 | 8 | 100 | 0 (0) | 0 |
| PP 646-D A | pass | 0.956 | 87 | −30 | 7 | 20 | 99 | 1 (3) | 13 |
| PP 646-D B | review | 0.932 | 70 | 0 | 26 | 15 | 99 | 1 (5) | 16 |
| PP 663-B D | review | 0.902 | 73 | 260 | 17 | 30 | 97 | 3 (1) | 3 |
| PP 665 B | review | 0.947 | 130 | −230 | −126 | 36 | 70 | 30 (20) | 4 |
| PP 665 C | review | 0.995 | 12 | 10 | 6 | 31 | 78 | 22 (14) | 5 |
| PP 665 D | review | 0.997 | 12 | −30 | −2 | 28 | 68 | 32 (9) | 4 |
| PP 665 E | review | 0.999 | 8 | 10 | 3 | 26 | 41 | 59 (12) | 0 |
| PP 726-C A | pass | 0.983 | 87 | −30 | 63 | 28 | 100 | 0 (1) | 2 |
| PP 726-C B | pass | 0.992 | 55 | 60 | 25 | 26 | 99 | 1 (3) | 11 |
| PP 806 A | review | 0.968 | 36 | 20 | −23 | 155 | 33 | 67 (121) | 5 |
| PP 806 B | review | 0.999 | 23 | 10 | 17 | 57 | 24 | 76 (48) | 6 |
| PP 855 A | pass | 0.995 | 21 | 20 | 4 | 137 | 90 | 10 (26) | 7 |
| PP 855 B | pass | 0.998 | 16 | −70 | −10 | 124 | 93 | 7 (15) | 10 |
| PP 855 C | pass | 0.997 | 23 | −40 | −18 | 141 | 78 | 22 (47) | 13 |
| PP 855 D | pass | 0.996 | 12 | −60 | −2 | 146 | 80 | 20 (53) | 10 |
| PP 855 E | pass | 0.981 | 24 | −140 | 16 | 118 | 84 | 16 (48) | 10 |
| PP 855 F | pass | 0.972 | 23 | −40 | −11 | 141 | 86 | 14 (47) | 12 |
| PP 855 G | pass | 0.978 | 26 | −60 | 23 | 106 | 83 | 17 (38) | 5 |
| PP 956 A | review | 0.993 | 38 | −10 | −8 | 28 | 75 | 25 (18) | 9 |
| PP 956 C | review | 0.884 | 164 | 10 | −132 | 20 | 99 | 1 (13) | 9 |
| Passaic S1 | review | 0.780 | 80 | 800 | 67 | 25 | 21 | 79 (19) | 0 |
| Passaic S2 | review | 0.867 | 89 | 800 | 63 | 44 | 47 | 53 (25) | 1 |
| Passaic S3 | review | 0.458 | 54 | 740 | 41 | 39 | 6 | 94 (37) | 2 |
| Philipsburg S2 | review | 0.894 | 137 | −130 | 62 | 39 | 64 | 36 (24) | 2 |
| Pisgah S1 | pass | 0.946 | 114 | 80 | 96 | 9 | 85 | 15 (2) | 0 |
| Pisgah S3 | pass | 0.993 | 81 | 200 | 64 | 16 | 91 | 9 (4) | 0 |
| Pisgah S4 | pass | 0.935 | 93 | 230 | 48 | 7 | 99 | 1 (1) | 0 |
| Port Orford S1 | pass | 0.942 | 62 | −120 | 41 | 11 | 94 | 6 (5) | 0 |
| Port Orford S2 | review | 0.954 | 115 | 30 | 100 | 24 | 64 | 36 (10) | 0 |
| Port Orford S3 | review | 0.954 | 78 | −40 | 23 | 64 | 29 | 71 (43) | 0 |
| Port Orford S4 | pass | 0.944 | 122 | −110 | 99 | 10 | 94 | 6 (2) | 0 |
| Port Orford S5 | review | 0.946 | 149 | 90 | 119 | 23 | 77 | 23 (7) | 0 |
| Raritan S1 | pass | 0.921 | 36 | 60 | 21 | 23 | 79 | 21 (13) | 6 |
| Raritan S2 | review | 0.784 | 28 | −210 | 19 | 4 | 98 | 2 (1) | 1 |
| Raritan S3 | review | 0.834 | 18 | 180 | 6 | 1 | 100 | 0 (0) | 0 |
| Raritan S4 | review | 0.734 | 54 | 110 | 1 | 18 | 51 | 49 (11) | 3 |
| Raritan S5 | review | 0.886 | 33 | −150 | 25 | 7 | 92 | 8 (2) | 0 |
| Roseburg S1 | pass | 0.914 | 76 | −170 | −52 | 46 | 79 | 21 (13) | 0 |
| Roseburg S2 | review | 0.967 | 86 | −120 | 70 | 39 | 52 | 48 (20) | 0 |
| Roseburg S3 | pass | 0.927 | 69 | −160 | 20 | 39 | 77 | 23 (14) | 1 |
| Roseburg S4 | pass | 0.926 | 79 | −30 | 55 | 31 | 95 | 5 (6) | 6 |
| SIM 3491 A | pass | 1.000 | 2 | −10 | 1 | 110 | 100 | 0 (0) | 3 |
| SIM 3491 B | pass | 1.000 | 4 | 10 | 4 | 183 | 100 | 0 (0) | 5 |
| SIM 3491 C | pass | 1.000 | 4 | 0 | 4 | 48 | 100 | 0 (0) | 0 |
| SIM 3542 A | pass | 1.000 | 2 | 0 | 2 | 24 | 100 | 0 (0) | 43 |
| SIM 3542 B | pass | 1.000 | 2 | 0 | 1 | 28 | 100 | 0 (0) | 79 |
| SIM-2826 A | review | 0.999 | 11 | 20 | 4 | 39 | 63 | 37 (4) | 2 |
| SIM-2826 B | review | 0.994 | 9 | 10 | 4 | 5 | 100 | 0 (0) | 1 |
| SIM-2827 A | pass | 0.999 | 11 | 10 | 7 | 39 | 95 | 5 (6) | 5 |
| SIM-2827 B | pass | 0.999 | 7 | −10 | 1 | 42 | 94 | 6 (4) | 4 |
| SIM-2834 A | review | 0.997 | 3 | −30 | −1 | 18 | 50 | 42 (2) | 0 |
| SIM-2834 B | review | 0.967 | 5 | 40 | −5 | 21 | 78 | 22 (3) | 0 |
| SIM-2844 A | pass | 0.987 | 11 | −20 | 8 | 18 | 80 | 20 (3) | 2 |
| SIM-2844 B | pass | 0.997 | 10 | −10 | 9 | 11 | 89 | 11 (1) | 1 |
| SIM-2885 A | pass | 0.995 | 16 | −40 | −8 | 127 | 97 | 3 (6) | 2 |
| SIM-2901 A | pass | 0.998 | 11 | −30 | −10 | 54 | 97 | 3 (8) | 0 |
| SIM-2903 A | pass | 0.996 | 2 | 10 | −0 | 117 | 96 | 4 (7) | 0 |
| SIM-2903 B | pass | 0.995 | 3 | 20 | −0 | 118 | 94 | 6 (8) | 0 |
| SIM-2924 B | review | 1.000 | 10 | −80 | −6 | 16 | 6 | 94 (3) | 0 |
| SIM-2979 A | pass | 0.993 | 4 | 0 | 2 | 22 | 75 | 25 (3) | 3 |
| SIM-2979 B | review | 0.988 | 3 | 0 | −0 | 13 | 74 | 26 (2) | 1 |
| SIM-2997 A | review | 0.968 | 91 | −100 | −23 | 114 | 66 | 34 (29) | 7 |
| SIM-3017 A | pass | 0.990 | 13 | 50 | −8 | 25 | 100 | 0 (1) | 0 |
| SIM-3017 B | pass | 0.999 | 5 | 0 | −4 | 33 | 99 | 1 (3) | 0 |
| SIM-3073 A | review | 0.994 | 4 | 0 | 0 | 22 | 46 | 54 (3) | 1 |
| SIM-3151 A | pass | 0.998 | 23 | −100 | 18 | 57 | 100 | 0 (0) | 12 |
| SIM-3151 B | review | 0.998 | 68 | −200 | 62 | 56 | 100 | 0 (1) | 24 |
| SIM-3151 C | review | 0.990 | 115 | 30 | 94 | 111 | 100 | 0 (1) | 21 |
| SIM-3151 D | review | 0.998 | 64 | 90 | −58 | 116 | 100 | 0 (0) | 20 |
| SIM-3151 E | review | 0.989 | 95 | 90 | 84 | 176 | 100 | 0 (0) | 37 |
| SIM-3160 A | pass | 1.000 | 2 | 0 | −1 | 14 | 99 | 1 (6) | 0 |
| SIM-3161 A | pass | 0.979 | 6 | −50 | 1 | 38 | 100 | 0 (0) | 6 |
| SIM-3170 A | review | 0.998 | 20 | −30 | 2 | 58 | 78 | 1 (3) | 31 |
| SIM-3181 A | review | 0.998 | 26 | 0 | −20 | 315 | 85 | 15 (9) | 0 |
| SIM-3181 B | pass | 0.998 | 2 | 0 | −1 | 123 | 92 | 8 (7) | 0 |
| SIM-3181 C | review | 0.956 | 29 | 0 | −24 | 363 | 80 | 20 (9) | 0 |
| SIM-3181 E | review | 0.999 | 38 | 0 | −33 | 228 | 82 | 18 (8) | 0 |
| SIM-3187 A | review | 0.999 | 8 | 20 | 6 | 47 | 46 | 54 (8) | 0 |
| SIM-3191 A | review | 0.994 | 27 | 10 | 24 | 53 | 100 | 0 (1) | 19 |
| SIM-3191 B | pass | 0.997 | 16 | −30 | 9 | 50 | 100 | 0 (2) | 18 |
| SIM-3191 C | pass | 0.998 | 20 | 30 | −21 | 43 | 100 | 0 (2) | 13 |
| SIM-3211 A | pass | 0.996 | 12 | −40 | −8 | 82 | 98 | 2 (11) | 0 |
| SIM-3248 A | pass | 0.993 | 4 | 10 | 2 | 17 | 77 | 23 (3) | 5 |
| SIM-3257 A | pass | 0.998 | 7 | 20 | −6 | 21 | 100 | 0 (1) | 0 |
| SIM-3257 B | pass | 0.998 | 5 | −10 | −4 | 44 | 100 | 0 (2) | 0 |
| SIM-3257 C | pass | 0.998 | 12 | −10 | −8 | 34 | 99 | 1 (5) | 0 |
| SIM-3280 A | review | 0.954 | 13 | −80 | −4 | 204 | 65 | 35 (4) | 0 |
| SIM-3280 B | review | 0.970 | 11 | 0 | 3 | 139 | 66 | 34 (4) | 0 |
| SIM-3320 A | pass | 0.975 | 6 | −10 | 0 | 30 | 100 | 0 (0) | 3 |
| SIM-3328 A | pass | 0.991 | 3 | 10 | 1 | 43 | 99 | 1 (4) | 0 |
| SIM-3349 B | pass | 0.999 | 3 | −30 | −3 | 40 | 97 | 3 (2) | 1 |
| SIM-3367 A | pass | 0.999 | 12 | −10 | 0 | 63 | 100 | 0 (1) | 1 |
| SIM-3367 B | pass | 0.999 | 13 | 40 | −4 | 87 | 99 | 1 (2) | 8 |
| SIM-3367 C | pass | 0.997 | 11 | 30 | −4 | 35 | 98 | 2 (2) | 0 |
| SIM-3379 A | pass | 0.998 | 10 | 10 | −6 | 19 | 96 | 4 (1) | 8 |
| SIM-3379 B | pass | 0.992 | 8 | 10 | 2 | 27 | 90 | 10 (4) | 7 |
| SIM-3379 C | pass | 0.999 | 12 | −10 | −6 | 24 | 97 | 3 (3) | 6 |
| SIM-3400 A | pass | 1.000 | 6 | 10 | 2 | 904 | 98 | 2 (14) | 31 |
| SIM-3413 A | review | 0.996 | 23 | 0 | −13 | 12 | 60 | 40 (1) | 17 |
| SIM-3413 B | pass | 0.999 | 22 | 40 | −21 | 60 | 98 | 2 (1) | 10 |
| SIM-3413 C | review | 0.997 | 15 | 80 | −11 | 32 | 100 | 0 (1) | 12 |
| SIM-3413 D | pass | 0.998 | 24 | 40 | −12 | 49 | 100 | 0 (1) | 23 |
| SIM-3451 A | pass | 0.996 | 15 | 50 | 8 | 295 | 99 | 1 (13) | 22 |
| Scientific Investigations Report SIR-2007-5046 A | review | 0.950 | 66 | 460 | −30 | 21 | 0 | 36 (1) | 3 |
| Silver City S1 | review | 0.873 | 170 | −780 | −42 | 29 | 53 | 47 (15) | 0 |
| Snoqualmie S1 | review | 0.955 | 115 | 10 | 61 | 34 | 51 | 49 (22) | 0 |
| Snoqualmie S2 | review | 0.893 | 144 | 170 | 71 | 7 | 96 | 4 (2) | 0 |
| Snoqualmie S3 | pass | 0.924 | 118 | 50 | 59 | 57 | 75 | 25 (22) | 0 |
| Snoqualmie S4 | review | 0.969 | 80 | −20 | 21 | 58 | 28 | 72 (39) | 0 |
| Sundance S2 | pass | 0.945 | 65 | 200 | −47 | 18 | 93 | 7 (5) | 0 |
| Sundance S3 | review | 0.885 | 61 | 420 | 48 | 16 | 87 | 13 (8) | 0 |
| Sundance S4 | review | 0.952 | 65 | 410 | 45 | 13 | 88 | 12 (5) | 0 |
| Sundance S5 | review | 0.967 | 58 | −560 | 43 | 27 | 84 | 16 (17) | 0 |
| Sundance S6 | review | 0.973 | 49 | −760 | 35 | 23 | 97 | 3 (5) | 0 |
| Sundance S7 | review | 0.985 | 64 | 460 | 19 | 10 | 88 | 12 (8) | 0 |
| Tenmile District special C | review | 0.933 | 62 | 270 | 13 | 83 | 33 | 67 (62) | 1 |
| Tenmile District special F | review | 0.967 | 55 | 250 | 30 | 63 | 22 | 78 (52) | 1 |
| Tenmile District special G | review | 0.909 | 86 | 90 | −21 | 53 | 53 | 47 (41) | 0 |
| Tenmile District special H | review | 0.919 | 71 | 220 | 12 | 102 | 17 | 83 (80) | 0 |
| Tenmile District special J | review | 0.930 | 60 | 150 | 19 | 103 | 36 | 64 (64) | 1 |
| Tenmile District special K | review | 0.945 | 64 | 300 | −8 | 107 | 25 | 75 (79) | 1 |
| Tenmile District special L | review | 0.966 | 49 | 120 | 14 | 84 | 56 | 44 (52) | 0 |
| Tenmile District special M | review | 0.959 | 74 | 190 | 46 | 90 | 68 | 32 (23) | 2 |
| Three Forks S1 | review | 0.803 | 149 | 790 | −22 | 16 | 57 | 43 (7) | 0 |
| Three Forks S2 | review | 0.933 | 336 | −290 | −306 | 11 | 82 | 18 (4) | 2 |
| Three Forks S4 | pass | 0.923 | 159 | 610 | 134 | 8 | 90 | 10 (2) | 1 |
| Three Forks S5 | review | 0.928 | 190 | −780 | 186 | 3 | 100 | 0 (0) | 0 |
| Three Forks S6 | review | 0.941 | 206 | 800 | 201 | 20 | 65 | 35 (8) | 0 |
| Water-Supply Paper 1598 C | review | 0.943 | 39 | −20 | 29 | 61 | 0 | 65 (43) | 0 |
| Water-Supply Paper 1598 D | review | 0.982 | 16 | −130 | 1 | 31 | 0 | 20 (20) | 0 |
| Water-Supply Paper 1598 E | review | 0.990 | 10 | −250 | −6 | 27 | 0 | 32 (13) | 0 |
| Water-Supply Paper 1620 A | review | 0.996 | 16 | 30 | −2 | 19 | 73 | 27 (5) | 0 |
| Water-Supply Paper 1697 B | review | 0.993 | 14 | 130 | 9 | 9 | 100 | 0 (0) | 0 |
| Water-Supply Paper 1697 C | review | 0.997 | 6 | 10 | 3 | 9 | 60 | 40 (5) | 0 |
| Water-Supply Paper 1697 D | review | 0.980 | 23 | −30 | −14 | 5 | 73 | 27 (3) | 0 |
| Water-Supply Paper 1997 A | review | 0.998 | 10 | 80 | −9 | 7 | 99 | 1 (2) | 0 |
| Water-Supply Paper 1997 B | review | 0.998 | 21 | −20 | 18 | 13 | 89 | 11 (3) | 0 |
| Water-Supply Paper 1997 C | review | 0.927 | 53 | 440 | −27 | 11 | 66 | 34 (3) | 0 |
| Water-Supply Paper 1997 D | review | 0.738 | 44 | 80 | −35 | 10 | 78 | 22 (1) | 0 |

Thirty sections that pass or need review are held out of the public
build for having no unit on any polygon: OF-90-467 A, Passaic S4, Raritan
S6, Knoxville S6; from the Ozarks and Leadville sets, I-2801 A and B,
SIM-2980 A and SIM-3271 A and B; from Washington, I-2660 C and G and
SIM-2924 A; from Idaho, OF-88-423 A, OF-92-280 A, MR-72 A and C and PP 152
D; from Montana, Little Belt Mountains S9; from Oregon, OF-98-105 A and C,
OF-92-695 B and OF-90-312's eight (A to D, on two plates); and from
Wyoming, PP 495-C E and L. The manifest lists them. Sections that share a
letter on one map are released, each identifier with its plate
(`ngmdb:4266:B.p1`, SPEC.md §4). Where a second section of a letter comes
into the release, the first takes its plate too: in 0.2.0 PP 478 A and
Bulletin 1153 B and D (`ngmdb:4483:A`, `ngmdb:20901:B`, `ngmdb:20901:D`),
and in 0.3.0 Bulletin 1153 C and PP 292 A (`ngmdb:20901:C` is now
`ngmdb:20901:C.p2`, `ngmdb:4266:A` is `ngmdb:4266:A.p3`). Two sections carry a reviewer's acceptance
(`ReviewStatus` `accepted`: Bulletin 1042-A B and C); Bulletin 1142-F D,
in the release before, was rejected by a reviewer and is out. Every other
`ReviewStatus` is null.

Named % is the share of polygon area whose unit has a name from the legend.
Bias is the mean of section elevation minus 3DEP. Faults are lines typed as
faults; every other boundary on the folio strips is "contact or fault, not
distinguished".

What to know about particular rows:

- **OF-90-25 and OF-64-108** have symbols read from the section (95% and
  98% of their area) but no names: their legends aren't read.
- **Passaic S1 to S3** are 24%, 38% and 4% named, and fit only at or near
  the end of the along-line search (−740 to −800 m). They are in on RMSE
  alone, on low relief at 1:125,000 (472 ft on S1). The weakest rows here.
- **PP 413 B and I-2201 A** dropped in Named % (77 to 25, 95 to 74) when
  scales that count down from sea level were read: their frames now reach
  the printed base, and the added depth is unlabeled or blank paper, which
  comes out as an unidentified polygon.
- **SIM 3491 and SIM 3542** are drawn from a DEM (r 1.000, RMSE 2 to 4 m).
  Their sections show rocks above the ground; only what is under the
  surface line is released. SIM 3542 A and B carry 43 and 79 lines typed as
  faults on 24 and 28 polygons, which is too many to be right and hasn't
  been looked at.
- **PP 454-J C** is 22% named on a blurred scan.
- **Bulletin 1181-L D, Franklin Furnace S1, Raritan S3, PP 237 A** are one
  or two polygons each: a correct line and surface with almost no geology.
- **Folio strips** (2026-12-08): 31 of 46 used to be released as a mirror
  image, labels backwards, because the strip was read from its right end.
  All now run from their printed left end. Reading them the other way moved
  the named area of 19 strips, by 29 points down (Raritan S4) to 23 up
  (Franklin Furnace S2) and by nothing on average: the segmentation of a
  strip is not the same on its mirror image, which says how unsteady the
  unit polygons of a strip are.
- **SIM 2997 A** has four legend units whose swatch color was not read
  (Mg, Obl, Ocr, Os); their polygons carry no `AreaFillRGB`.
- **The Smokies rows** were added without the row-by-row look the others
  had.
- **The Ozarks and Leadville rows** (43, added 2026-12-09) have had no
  row-by-row look either. What the numbers alone say:
  - **The Tenmile folio's eight** (C, F to H, J to M) are all reviews,
    17% to 68% named, with 23 to 80 unidentified units each. They fit
    90 to 300 m along their lines, the map shift PLAN.md describes
    (2026-12-08), not yet corrected.
  - **Eight other sections are under 36% named**: I-2618 A, I-2653 B,
    I-2749 A, I-2775 A, I-2802 A, I-2803 A, I-830 B and SIM-3161 A.
  - **PP 235** is 91% to 96% named by area with 19 to 136 unidentified
    units a section: many small polygons with no unit.
  - **SIM-3400 A** has 904 polygons and **I-2719 B** has one.
  - Their row names carry the whole series name where the others have a
    short one (`Geologic Investigations Series Map I-2653 A`).
- **The Washington rows** (95, added 2026-12-09: 69 pass, 26 review) are a
  first run with nothing fixed and no row-by-row look. `states/WA.md` has a
  line on every map and what was seen. What the numbers say:
  - **38 of the 95 are under 36% named.** Legends and labels on these
    plates have had no work.
  - **Eight have one or two polygons.** The Open-File quadrangles of 1989
    to 1997 are black-and-white line drawings: the line and the surface
    are right and the body is one polygon or a scatter of slivers. They
    are in the release as passes and hold almost no geology.
  - Borehole logs drawn on SIM-3181, SIM-3065 and SIM-2903 are polygons.
- **The Idaho rows** (55, added 2026-12-10: 28 pass, 27 review) and **the
  Montana rows** (59, added 2026-12-10: 29 pass, 30 review) are first runs
  too, with nothing fixed and no row-by-row look (`states/ID.md`,
  `states/MT.md`). What the numbers say:
  - **Idaho: 9 of 55 are under 36% named**: OF-83-599 A, Bulletin 1081-F A
    and B, Bulletin 1141-K B, Bulletin 1142-A A, Bulletin 1153 A, Bulletin
    1217 A and D, and SIR-2007-5046 A. On 1081-F, 1142-A and 1153 the
    legend as read lacks units a reviewer has named (PLAN.md, 2026-12-11);
    their names are symbols until the units are added to the legend.
  - **Montana: 5 of 59 are under 36% named**, all folio strips: Livingston
    S1 to S3 and Little Belt Mountains S7 and S8.
  - **I-1362 A** (a README example) names a large block of Colorado shale
    (Kcl) at its east end Qls: the printed "Qls" sits on a thin strip of
    landslide deposits that was not split from the shale under it. Found by
    laying the released polygons and their symbols beside the print
    (2026-12-11); the numbers don't show it.
  - **Six have one or two polygons**: OF-83-599 A, OF-96-537 A and
    SIR-2007-5046 A in Idaho; Bulletin 1111-G C, MF-2259 A and Little Belt
    Mountains S5 in Montana.
- **The Oregon rows** (62: 24 pass, 38 review) and **the Wyoming rows**
  (106: 28 pass, 78 review), added 2026-12-14 and in a release for the
  first time, are first runs with no row-by-row look (`states/OR.md`,
  `states/WY.md`); the lines added on 2026-12-15 to 12-17 (bends, letters
  read again closer, close-up letters, lines that stop at both ends) had
  their check plots looked at. What the numbers say:
  - **Oregon: 10 of 62 are under 36% named**: Port Orford S3, Coos Bay S5,
    GQ-438 B, OF-99-138 B, OF-97-481 A and B, OF-99-583 A and B, OF-98-493 A
    and OF-99-331 B.
  - **Wyoming: 29 of 106 are under 36% named**, among them PP 495-C K, P, Q
    and U, four of Newcastle's strips and two each of Aladdin's and Devils
    Tower's, OF-83-748 A to C and PP 609 A and E. Coal Investigations Map
    C-23 A and C have one or two polygons.
- **Reviews to doubt** (2026-12-17, the full recheck): the review rules as
  they stand let in some sections whose fit is weak. Bulletin 713 R (r
  0.37) and PP 495-C Q (r 0.52) are in on RMSE over low relief; Bulletin
  856 A (r 0.87) and PP 1424-A C (r 0.89) fit only at or near the end of
  the along-line search; and I-1311 A fits in shape (r 0.87) with its
  heights about 650 m below the ground.

## Units on scanned sections

After the Moab work 18 of the sections that pass or need review had no map
unit on any polygon, and `bsgx release` holds such sections out
(`--include-unidentified` adds them; the manifest lists them). None of
those is held out now: M-180's legend is read (below), and scanned sections
are named from a legend read off the scan and labels read by a vision model.
(Three are held out now, above.) Share of
section area with a named unit, in the local build:

| Section | Kind | Polygons (were) | Named % | How |
|---|---|---|---|---|
| I-2088 A, B, C | color scan | 54, 70, 54 (172, 130, 91) | 99, 99, 84 | labels 81-92%, same color as a labeled region 0-13% |
| C-97-A A, B, C | line scan, 1:100k | 8, 8, 8 | 100, 100, 90 | labels |
| M-171 A, B | color scan | 128, 52 (138, 59) | 76, 80 | labels, color |
| M-169 A, B | pale color scan | 29, 31 | 39, 71 | labels, color |
| Map 74 A | color scan | 141 (145) | 69 | labels, color |
| Black Mountain, Skyland, Fruitland A | line scans | 8, 10, 20 | 100, 88, 91 | labels |
| I-2201 A, B | color scan | 85, 77 | 95, 76 | labels |
| PP 413 A, B, C | color scan, 1:62,500 | 42, 35, 27 | 72, 77, 75 | labels, color |
| Bulletin 1181-L A, B, C, D | color scan, sections 1.7 to 3 in long | 12, 17, 11, 3 | 74, 76, 79, 100 | labels |
| PP 454-J A | color scan, blurred | 33 | 36 | labels |
| OF-90-25 A, B | line scan | 58, 59 | 0 (95% with a symbol) | labels; legend not read |

How, and how far to trust it:

- The legend's boxes are found in the scan's pixels and a vision model reads
  the symbol and name at each, as on M-180. Ages come from a heading over the
  boxes or from parentheses after the name; UGS legends give neither, so
  M-169, M-171 and Map 74 units have names but no `Age`.
- Labels on a scanned section stand above the land surface or on leader
  lines. A label read by the vision model names a region within 0.35 in of
  it, the one whose color is nearest the unit's legend swatch. Where the
  legend is on another sheet (I-2088) or is uncolored (the NCGS quads,
  C-97-A), color says little and the label goes to the nearest region. A
  label can therefore name a neighbor of its unit; individual labels aren't
  verified.
- Thin regions lying inside one other region (form lines, bedding traces) are
  merged into it. A thin dike or bed drawn inside one unit goes the same way.
- Still weak: M-169 A (39%: its pale colors merge in the segmentation, and
  one region spans several units), Map 74 A (bands of similar greens and
  yellows with few labels in its folded middle), M-171's Paradox salt (the
  legend box for IPp wasn't read, so its labels are dropped).
- The half-size NCGS scans read differently from one vision call to the next
  (a symbol came out `gms`, then `gr`); they are read at 200 dpi, which gave
  the fuller reading.

M-180's legend is boxes with exact fill colors but type that isn't text; a
vision model reads the symbol, name and age heading at each box (81 units),
and printed labels choose between legend units that share a color. All five
sections are 100% named by area: 67-80% by `printed label and legend color`
on A, B and C (labels read by Tesseract and a vision model), the rest by fill
color. The lettering on that plate is drawn as filled outlines, and 515 of
the 637 polygons it had were letters; they are no longer taken as fills. The
other UGS vector quads (M-181, M-183, M-240) are 98-100% named, from their
legend fill colors.

## Issues, most serious first

### 1. Unit polygons depend on the clustering seed

Units on scans and folio strips are found by clustering colors (k-means).
Its seed is now fixed (OpenCV's random generator wasn't seeded before, so
results depended on what ran earlier in the process), which makes builds
repeatable. But the seed is an arbitrary choice, and the result swings with it.
The same three strips under seeds 0–4 (regions, % of area named):

| Strip | Seed 0 (released) | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| Asheville S1 | 14, 96% | 14, 96% | 23, 48% | 22, 45% | 15, 94% |
| Pisgah S3 | 25, 79% | 15, 99% | 15, 99% | 16, 99% | 21, 92% |
| Mount Mitchell S3 | 33, 58% | 31, 59% | 22, 72% | 30, 60% | 25, 66% |

Seed 0 happens to be good for Asheville S1 and poor for Pisgah S3. Named area,
unidentified units, raggedness (issue 3) and the contacts derived from polygon
edges all inherit this. Fix: cluster under several seeds and keep the result
that the strip's own labels agree with best (most area named, fewest
unidentified units), or replace k-means with a method that doesn't depend on
initialization.

### 2. Unidentified units

Polygons with no unit get `MapUnit` `UNID1`, `UNID2`, … per fill color.
In the public release they cover 0–64% of a section's area (PP 454-J A 64%,
Asheville S6 45%, Mount Mitchell S3 42%; median 8%). Each unlabeled fill color becomes its own
unit, and a strip's colors vary slightly, so one real unit can appear as
several: the folio GeoPackages hold 43 (Asheville), 46 (Mount Mitchell) and 12
(Pisgah) unidentified units. In the local build: GMS-13 D 74%, M-169 A 61%,
OF-97-04 57%, Map 74 31% (63 "units"), M-169 B 29%, M-171 A 24% (48 "units");
MS-36 fell from 24% to 3% when regions began taking a legend color that one
swatch matches and no other does. Causes: no label was read inside the region (labels sit
above the surface over the unit they name, and thin units carry the label);
the region is a fragment from issue 1 or 3; thin units drawn as hatched bands
aren't regions of their own (`LESSONS.md`).

### 3. Ragged boundaries in patterned units

Patterns (dashes, squares, dots) are blurred before clustering, but in units
drawn with coarse patterns region edges follow the pattern, not the contact:
Pisgah S3 between 20 and 32 km is broken into irregular blobs inside the
Henderson granite. Raggedness (perimeter per square-root area, on paper) is
highest among folio strips for Pisgah S3 (38) and Mount Mitchell S3 (36),
against 16–30 for the rest; on scans in the local build it reaches 71
(OF-14-14) and 55 (MS-36), and 97 (M-171 A) and 184 (Map 74) on color
scans; I-2088 A and B fell from 127 and 97 to 57 and 55 when their form lines
stopped being regions. The measure also grows with the number of units
(vector plates, whose edges are exact, range 13–45), so compare like with
like. Contacts on these sections are polygon edges, so they
are ragged too.

### 4. How units were named, and how far to trust it

`UnitAssignment` on each polygon says how its unit was decided. In the public
release, 55–100% of each strip's area was named from a label read by a vision
model; individual labels aren't verified. `adjacent color` (a name borrowed
from a labeled polygon of nearly the same color) covers up to 15% (Pisgah
S3), and 30% on OF-14-14 in the local build. The folio legends themselves
were read by a vision model (`LegendReader`); a second, full-resolution read
corrected the misreads found so far (Ꞓsh read as Ꞓsb), but a legend misread
would carry into every unit name on that map.

Since 2026-12-08 each record carries a `name_check` (`tools/name_check.py`;
not in the release yet): the share of a section's named area whose color
is another unit's legend color, and for framed sections how often the map
along the line shows the polygon's own unit. On born-digital plates the map
agrees on 92% of the named surface it speaks for, on scans 74%. It is the
first number on names; PLAN.md lists the sections it points at.

**Names on passes, looked at by eye (2026-12-24, records after v0.3.0):** of 60 passes picked at
random, 24 have a wrong unit's name on over 5% of their area and 6 on over a quarter. Among 356
sections in the right place and held at review by their geology it is 168 and 42. A pass says that enough
is named, not that each name was checked: [`UNIT_NAMES.md`](UNIT_NAMES.md).

**Since 2026-12-25, for the next release**, a vision model traces the bodies on scans, line drawings and strips and names them, and names the
shapes of vector plates ([`VECTORIZING.md`](VECTORIZING.md)). On 40 sections with names worked out by eye 90% of the area is under
its own unit and 5% under a wrong one (58% and 18% before); of 16 new passes picked at random one has a large area wrongly
named. `UnitAssignment` tells its names apart: `printed label (vision model)` and `pattern or place in the drawing (vision model)`. Issues 1 and
3 are then of the sections still read by their colors: those the model isn't asked about.

### 5. Vertical position: the folio strips sit high

The folio strips pass or nearly pass the shape test against 3DEP,
but they sit above the ground: bias median +48 m, positive on 11
of 13 strips (Asheville S6 excluded), from −63 to +97 m. Asheville S6 is
+399 m: it has no sea-level rule at either end and Asheville's strips are drawn
to different depths, so its sea level is the body's end (it is in review).
`VerticalDatum` is "source sea level". Along the line, the best fits are up to
230 m from where the strip was placed (Pisgah S4; the pass limit at 1:125,000
is 312 m), and RMSE is 54–114 m (401 m for S6). `ExtractionErrorMeters` on
every line is the section's RMSE. Use the folio sections at their map scale:
1 mm on the map is 125 m.

### 6. Contacts and faults are not distinguished on folio strips

Every boundary on the folio strips is `contact or fault, not distinguished`
except the 2 faults on Asheville S1. The strips draw faults at contact weight;
a vision model finds faults where the legend has a fault symbol, with the
weaknesses in `FAULT_DETECTION.md`. It found none on the other 10 Asheville
and Mount Mitchell strips (recall there unmeasured); Pisgah's legend has no
fault symbol, so its strips aren't searched. Vector plates (local build) do distinguish them.

### 7. Polygons in the JSON records can be invalid

The JSON records round coordinates to 0.1 m, which can make a thin ring cross
itself: it did for 20 polygons of 1,642 in an earlier local build. Such a
polygon is now written to 0.01 m, or 0.001 m, whichever first leaves it
valid. Three polygons are still invalid in JSON: one each on SIM-3151 B and
D (public release) and M-181 C (local build). The GeoPackages store full
precision (1,375 section polygons in the public release, 2,541 in the local
build). GDAL's `validate_gpkg.py` was last run on the five GeoPackages of the
earlier public release, which passed; the seven new ones haven't been
checked.

### 8. Review sections are in the release

95 of the 221 released sections are `review`, not `pass` (34 of 61 when
this was written). Filter on `QAStatus` where reliability matters. `bsgx
review` is where a person gives a verdict on one (`ReviewStatus`); none has
been given yet. Each record under `out/` now also says where the map's
colors put the section along its line (`map_match`; `tools/map_match.py`),
which is in place on 11 of the reviews with a clear match; it is not in the
release.

A review section fits within 10 mm of map along its line and short of the
end of the ±800 m search (a flat profile, which fits as well anywhere,
excepted). Before that rule, three sections that fit only at
or near the end of the search were `review` (Bulletin 841 C, PP 413 D and,
in the local build, GMS-13 D); they fail now and are not released.
SIM-3151 C would have been a fourth, but its drawing, 1.9 km shorter than
its line, is now laid along the part of the line it covers
(`GeoreferenceMethod` ends `+part of line by elevation`) and fits at +30 m.

**One is in the wrong place: PP 663-B D** (0.3.0, `ngmdb:4986`; found 2026-12-22).
Its line is not one the map prints. The small location map on plate 4, at about
1:250,000, has two sets of sections lettered from A, and the line runs from a D of
the one to a D′ of the other; it was then placed as if on the 1:48,000 map, whose
face had been laid over the plate's legend and drawings. Its position, bearing and
fit (r 0.90) mean nothing. Don't use it. Three more reviews
in the records have a line on a map that isn't theirs and are not in 0.3.0
(WSP 1410 B, PP 216 A, OF-75-625 A); others may, since it has not been looked for
over all maps (`NO_LINES.md`, "Lines that cannot be theirs").

**Ten more are off by more than 10 mm of their map** (0.3.0; found later on 2026-12-22 by trying
every place on the map against 3DEP, then by looking; `FAILED_SECTIONS.md`, "Placed sections
that are in the wrong place"). Only the 284 maps with a fail were searched, so there may be more.

| Section | QA | Off by | Why |
|---|---|---|---|
| `ngmdb:19576:C` (C-23) | **pass** | 28 mm, 1.3 km | the map is placed too far south |
| `ngmdb:19576:A` (C-23) | review | 33 mm, 1.6 km | the same |
| `ngmdb:4266:C` (PP 292) | review | 39 mm, 1.2 km at its middle, turned 21° | one end wrong |
| `ngmdb:4266:F` (PP 292) | review | 45 mm, 1.4 km at its middle, turned 23° | one end wrong |
| `ngmdb:9372:C` (I-589) | review | 45 mm, 2.8 km at its middle, turned 6° | one end wrong |
| `ngmdb:2451:S3` (Folio 45) | review | 16 mm, 2.0 km | the map is placed too far north |
| `ngmdb:2454:L` (Folio 48) | review | 13 mm, 0.4 km | the sheet's coordinates, probably an older datum |
| `ngmdb:7905:D` (OF-56-38) | review | 12 mm, 0.2 km | the map's edge is not where we put it |
| `ngmdb:2398:S2` (Folio 196) | review | 12 mm, 1.5 km | the map is placed too far north |
| `ngmdb:4345:F` (PP 349-B) | review | 10 mm, 0.6 km | not looked into |

Put right in the pipeline on 2026-12-23, for the next release: C-23 A and C and Folio 45 S3, whose maps are
now placed by the coordinates they print, and PP 663-B D, which fails. On 2026-12-25 three more: Folio 48 L, whose map
is moved to where its six sections agree, PP 349-B F, whose line follows its printed bend,
and Folio 196 S2, whose map is moved 11 mm south. The other four are as they were.

**Nine more are not on their printed line** (0.3.0; found 2026-12-25 by looking at every pass and at 390 reviews): their line is straight where the
printed one bends, or bends where it doesn't. PP 646-D A (`ngmdb:4969:A`, a **pass**) takes a detour over its last fifth; the reviews are GQ-438 A (`905:A`, 45 mm of map off at
its bend), PP 428 A (`4423:A`), PP 495-C Q and U (`4507`), OF-81-717 A (`12123:A`), Bulletin 803 H (`20460:H`), Bulletin 877 B (`21055:B`) and WSP 1997 D (`25500:D`). Put right in the
pipeline the same day, but for Bulletin 803 H and Bulletin 877 B, which are held at review.

### 9. Section letters can change between releases

GeMS letters (`CSA`, `CSB`, …) are given to the sections in a release, in
order: Pisgah S3 is `CSB` because S2 doesn't pass QA. If S2 passes later, S3
becomes `CSC`. Join on `SectionUID`. That changes too, in one case: when a
second section of a letter on one map is released, both take their plate
(`ngmdb:20901:B` in 0.1.0 is `ngmdb:20901:B.p2` in 0.2.0, beside `B.p4`).

### 10. Vision-model results are one cached sample

Strip labels, legends, section labels, section end letters and faults on
scans come from a vision model, whose replies are cached by image, prompt and
model. A build reuses them, so it is repeatable; a build without the cache,
or with a different model or prompt, asks again and can name units and find
faults differently (`FAULT_DETECTION.md` §4 shows fault counts changing
between two samples).

Until 2026-12-07 the images themselves weren't stable: a render's pixels
depended on what had been rendered before it (LESSONS.md, "Rendering"), so
adding a step could re-ask the model about an image it had already answered.
Renders are now the same every time, and `tools/recheck.py` on all 35 maps
gives the same records run after run.

A reply could also be no answer at all. Until d5db2d2 a usage-limit notice
from the model's service was cached like an answer and read as "nothing
found"; 263 such replies sat in the cache for two hours on 2026-12-07, all
for the New Jersey and New York maps. None of the other sets' replies were
affected (LESSONS.md, "Vision calls and the usage limit").

### 11. Smaller issues

- **Overlaps and gaps.** Overlaps between polygons are resolved smallest
  first, which is right for units nested in a surrounding unit; where two
  outlines overlap by error, the smaller wins. Interior gaps (mostly depths
  the source left blank) are under 1% of section area.
- **Legend colors aren't strip colors.** `AreaFillRGB` in the DMU is the
  legend swatch; polygons' `FillRGB` is the color on the strip. They often
  differ (the nearest swatch matched the polygon's own label in 39 of 72
  labeled regions): don't join on color.
- **Ages up to 0.3.0.** Of 2,423 ages of drawn units (a unit counted once a
  section) 291 are of a period the unit's own symbol rules out, on 25 maps and
  76 sections, 62 of them with interval links that are then wrong too: a
  heading or a bracket of the legend carried on to units that aren't its own.
  Others are a whole heading, with the formation's name in it. 67 more have
  links for only one of the ages named ("Upper and Middle Jurassic" as the
  Middle), and 2,708 of 4,402 drawn units have none. Fixed in the pipeline on
  2026-12-22 (PLAN.md), for the next release.
- **Unit links.** Up to 0.3.0 a name was linked by its spelling alone, and only
  if printed with a capital ("Mowry shale" and "MADISON LIMESTONE" were not):
  443 of 2,447 units have a Macrostrat name and 517 a Geolex entry, and of 430
  Macrostrat links whose age could be compared 43 are of another age in part or
  whole. In the pipeline since 2026-12-22 (PLAN.md), for the next release: 855
  and 1,073, chosen by place and age. Ages like "Age undetermined" get no age
  link.
- **DMU completeness.** No heading rows; `GeoMaterial` is empty; symbols read
  on a section but missing from the legend have no name (60% of OF-14-14's
  area in the local build: its bedrock units are described in the booklet,
  not on the plate).
- **The land surface at a section's ends.** Up to 0.3.0 its first or last hundredth could drop or climb along the drawing's
  own end line, by millimeters to centimeters on paper: on 184 of the 2,163 records with a line on 2026-12-25. Taken
  off since where the ground is nearer without it.
- **3-D layers.** Polygons can extend a few meters past the section line's
  ends; their 3-D vertices land up to 8 m beyond the line's end there.
  Vertical sheets show as lines in a 2-D map view.

## Ranked fixes

1. Units on scans, the remainder: segmentation that separates pale units
   (M-169) and similar colors (Map 74); labels the legend lacks; ages for
   UGS legends, which print them only in the correlation chart.
2. Choose the clustering among several seeds by agreement with the labels
   (issue 1). Largest effect on named area, unidentified units and contacts.
3. Done: JSON polygons that cross themselves after rounding (issue 7).
4. Find the source of the folio strips' +48 m bias (issue 5): sea-level
   placement and the strips' line widths are the first suspects.
5. Fault detection fixes in `FAULT_DETECTION.md` (issue 6).
6. A hand-checked answer set for vision reads (legends, labels, faults), to
   score Sonnet against Opus and to check unit naming at all: PLAN.md,
   "Follow-ups".
7. A hand-checked set of unit names for a few strips, to measure how often the
   vision-read labels and legends are wrong (issue 4).
