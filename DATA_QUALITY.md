# Release data quality

Known quality issues in the data `bsgx release` produces. First written at
commit 44ecb4d; the per-section table and the counts in this header were
remeasured at 4190198 (2026-12-09, with the Ozarks and Leadville sets and
Washington's first run in; PLAN.md). The numbered issues further down were
each measured when written, on the release as it then was, and say which
sections they looked at; they have not all been redone on the sections added
since.

The public release holds 221 sections from 94 USGS sources (126 pass, 95
review): 96 sections from 46 maps of Washington's first run
(`states/WA.md`), and the 125 from 48 sources there were before: 14 Asheville-area folio strips, 13 New Jersey folio strips, 11
folio strips from the Great Smoky Mountains set (Nantahala, Knoxville), 9
other Smokies sections (PP 349-A, PP 349-B, SIM 2997), 43 sections from the
24 maps of the Ozarks and Leadville sets (8 of them the Tenmile folio's
ruled sections), and 35 sections from 13 other maps
(`~/bsg-cross/release`). For other kinds of
sheet, numbers come from the local not-for-distribution build with
everything in it (262 sections from 117 sources, 155 pass, 107 review; `bsgx
release --include-unverified --include-unidentified`,
`~/bsg-cross/release-local`). Reproduce the per-section numbers with:

    uv run python tools/release_quality.py ~/bsg-cross/release
    uv run python tools/release_quality.py ~/bsg-cross/release --markdown   # the table below

Related: `FAILED_SECTIONS.md` (sections that don't reach the release) and
`FAULT_DETECTION.md` (fault detection on scans and strips).

## Public release, per section

| Section | QA | r | RMSE m | Offset m | Bias m | Polygons | Named % | Unidentified % (units) | Faults |
|---|---|---|---|---|---|---|---|---|---|
| Asheville S1 | review | 0.896 | 58 | 20 | 26 | 14 | 96 | 4 (2) | 2 |
| Asheville S2 | review | 0.878 | 82 | −20 | −53 | 18 | 95 | 5 (5) | 0 |
| Asheville S3 | pass | 0.972 | 54 | 100 | 44 | 32 | 64 | 36 (14) | 0 |
| Asheville S4 | pass | 0.921 | 111 | 50 | 97 | 21 | 98 | 2 (1) | 0 |
| Asheville S5 | pass | 0.954 | 86 | −100 | −63 | 31 | 76 | 24 (14) | 0 |
| Asheville S6 | review | 0.886 | 401 | 0 | 399 | 10 | 55 | 45 (6) | 0 |
| Bulletin 1131 B | pass | 0.981 | 22 | −120 | −2 | 32 | 88 | 12 (25) | 0 |
| Bulletin 1142-F D | review | 0.932 | 28 | 80 | −7 | 5 | 98 | 2 (2) | 1 |
| Bulletin 1142-F E | review | 0.914 | 52 | −10 | 21 | 2 | 100 | 0 (0) | 0 |
| Bulletin 1161-F C | review | 0.908 | 87 | −40 | 72 | 29 | 91 | 9 (7) | 3 |
| Bulletin 1169 A | review | 0.995 | 69 | −30 | 64 | 21 | 89 | 11 (2) | 4 |
| Bulletin 1169 B | pass | 0.994 | 34 | −20 | 27 | 21 | 82 | 18 (5) | 7 |
| Bulletin 1181-L A | review | 0.898 | 56 | 130 | 39 | 24 | 79 | 21 (9) | 3 |
| Bulletin 1181-L B | review | 0.990 | 30 | 170 | 48 | 14 | 96 | 4 (2) | 7 |
| Bulletin 1181-L C | review | 0.989 | 21 | 190 | 46 | 7 | 100 | 0 (0) | 4 |
| Bulletin 1181-L D | review | 0.927 | 21 | −10 | 14 | 8 | 100 | 0 (0) | 7 |
| C-97-A A | review | 0.960 | 107 | 50 | 88 | 9 | 99 | 1 (1) | 0 |
| C-97-A B | pass | 0.987 | 53 | −60 | 21 | 5 | 100 | 0 (1) | 0 |
| C-97-A C | pass | 0.993 | 44 | 20 | 21 | 5 | 92 | 8 (2) | 0 |
| Ellensburg S1 | pass | 0.984 | 65 | −50 | 44 | 4 | 100 | 0 (0) | 0 |
| Ellensburg S2 | pass | 0.984 | 74 | −80 | 48 | 11 | 8 | 92 (9) | 0 |
| Ellensburg S4 | review | 0.991 | 43 | 640 | 20 | 6 | 24 | 76 (2) | 0 |
| Franklin Furnace S1 | pass | 0.972 | 26 | −100 | 18 | 1 | 100 | 0 (0) | 0 |
| Franklin Furnace S2 | pass | 0.978 | 17 | −90 | 13 | 7 | 79 | 21 (1) | 0 |
| Franklin Furnace S3 | review | 0.963 | 40 | −230 | 44 | 6 | 85 | 15 (2) | 0 |
| Franklin Furnace S4 | review | 0.964 | 32 | −420 | 32 | 15 | 96 | 4 (2) | 0 |
| Franklin Furnace S5 | review | 0.911 | 21 | −240 | 5 | 11 | 67 | 33 (4) | 0 |
| Geologic Investigations Series Map I-2463 A | review | 0.999 | 11 | 20 | 5 | 39 | 100 | 0 (0) | 21 |
| Geologic Investigations Series Map I-2538 A | pass | 0.997 | 20 | −30 | 8 | 38 | 94 | 6 (2) | 0 |
| Geologic Investigations Series Map I-2538 B | pass | 0.996 | 24 | −10 | −0 | 31 | 100 | 0 (1) | 0 |
| Geologic Investigations Series Map I-2538 C | pass | 0.996 | 24 | −10 | 1 | 30 | 90 | 10 (4) | 0 |
| Geologic Investigations Series Map I-2592 A | pass | 0.987 | 60 | −120 | 46 | 17 | 90 | 10 (2) | 0 |
| Geologic Investigations Series Map I-2592 B | pass | 0.997 | 25 | 50 | 10 | 31 | 88 | 12 (3) | 0 |
| Geologic Investigations Series Map I-2592 C | pass | 0.998 | 39 | 60 | −19 | 59 | 92 | 8 (8) | 10 |
| Geologic Investigations Series Map I-2592 D | pass | 0.999 | 25 | 30 | 8 | 58 | 81 | 19 (7) | 7 |
| Geologic Investigations Series Map I-2618 A | review | 0.968 | 19 | −40 | −17 | 33 | 27 | 73 (5) | 2 |
| Geologic Investigations Series Map I-2653 A | pass | 0.983 | 6 | −10 | −0 | 20 | 71 | 9 (3) | 7 |
| Geologic Investigations Series Map I-2653 B | pass | 0.986 | 7 | −20 | 1 | 27 | 17 | 13 (1) | 3 |
| Geologic Investigations Series Map I-2656 A | review | 0.999 | 40 | 0 | −40 | 34 | 100 | 0 (3) | 3 |
| Geologic Investigations Series Map I-2656 B | pass | 0.998 | 30 | 40 | −29 | 38 | 99 | 1 (4) | 1 |
| Geologic Investigations Series Map I-2722 A | pass | 0.991 | 8 | 30 | 2 | 40 | 73 | 27 (6) | 4 |
| Geologic Investigations Series Map I-2749 A | review | 0.940 | 9 | 40 | −2 | 53 | 27 | 73 (6) | 3 |
| Geologic Investigations Series Map I-2767 A | review | 0.977 | 10 | 90 | 5 | 35 | 76 | 24 (6) | 2 |
| Geologic Investigations Series Map I-2775 A | review | 0.968 | 8 | −40 | 2 | 56 | 34 | 66 (6) | 3 |
| Geologic Investigations Series Map I-2802 A | review | 0.949 | 11 | 40 | 2 | 21 | 32 | 68 (6) | 2 |
| Geologic Investigations Series Map I-2803 A | review | 0.943 | 26 | −10 | 6 | 43 | 28 | 72 (6) | 9 |
| Geologic Quadrangle Map GQ-1681 A | review | 0.989 | 28 | 10 | −23 | 25 | 14 | 86 (18) | 0 |
| Geologic Quadrangle Map GQ-1681 B | pass | 0.999 | 11 | 10 | −0 | 86 | 73 | 27 (72) | 1 |
| Geologic Quadrangle Map GQ-1681 C | review | 0.962 | 29 | −30 | 9 | 76 | 87 | 13 (50) | 9 |
| Geologic Quadrangle Map GQ-1682 A | pass | 0.998 | 20 | 10 | 5 | 89 | 98 | 2 (31) | 2 |
| Geologic Quadrangle Map GQ-1682 B | pass | 0.999 | 15 | 0 | 8 | 35 | 99 | 1 (9) | 0 |
| I-2088 A | pass | 0.987 | 21 | −20 | 9 | 61 | 100 | 0 (5) | 2 |
| I-2088 B | pass | 0.978 | 23 | −10 | −1 | 64 | 100 | 0 (8) | 1 |
| I-2088 C | pass | 0.997 | 15 | 10 | 6 | 78 | 85 | 15 (32) | 2 |
| I-2088 D | pass | 0.998 | 14 | −10 | −0 | 19 | 100 | 0 (2) | 7 |
| I-2201 A | pass | 0.999 | 12 | 40 | 4 | 117 | 99 | 1 (25) | 3 |
| I-2201 B | pass | 0.992 | 31 | −20 | 9 | 65 | 97 | 3 (11) | 11 |
| I-2660 B | pass | 0.997 | 32 | 10 | 1 | 34 | 67 | 33 (15) | 6 |
| I-2660 E | pass | 0.998 | 30 | −20 | −3 | 39 | 83 | 17 (9) | 10 |
| I-2660 H | pass | 0.998 | 25 | 40 | −10 | 76 | 3 | 97 (22) | 1 |
| I-2719 B | pass | 0.977 | 5 | 0 | 4 | 1 | 100 | 0 (0) | 0 |
| I-330 A | pass | 0.998 | 1 | 30 | −1 | 52 | 0 | 18 (38) | 0 |
| I-330 B | pass | 0.999 | 1 | 0 | 0 | 42 | 0 | 2 (18) | 0 |
| I-830 A | review | 0.950 | 84 | −140 | 55 | 100 | 88 | 12 (29) | 7 |
| I-830 B | pass | 0.997 | 26 | −60 | −21 | 46 | 33 | 67 (10) | 10 |
| Knoxville S2 | review | 0.461 | 36 | 380 | −0 | 4 | 63 | 37 (2) | 3 |
| Knoxville S3 | pass | 0.964 | 120 | −270 | 16 | 46 | 56 | 44 (28) | 7 |
| Knoxville S4 | review | 0.186 | 53 | −340 | 42 | 9 | 55 | 45 (5) | 0 |
| Knoxville S5 | review | 0.903 | 75 | −630 | 57 | 9 | 64 | 36 (5) | 0 |
| Knoxville S7 | review | 0.918 | 150 | 320 | −9 | 38 | 64 | 36 (19) | 2 |
| Knoxville S8 | review | 0.860 | 163 | −680 | −40 | 37 | 49 | 51 (21) | 3 |
| Mount Mitchell S1 | pass | 0.977 | 79 | 170 | 43 | 30 | 77 | 23 (17) | 0 |
| Mount Mitchell S2 | review | 0.793 | 70 | 30 | 56 | 6 | 93 | 7 (2) | 0 |
| Mount Mitchell S3 | pass | 0.985 | 78 | −50 | 26 | 33 | 58 | 42 (18) | 0 |
| Mount Mitchell S4 | pass | 0.971 | 84 | −150 | 56 | 9 | 97 | 3 (3) | 0 |
| Mount Mitchell S5 | review | 0.858 | 87 | 50 | 48 | 5 | 99 | 1 (1) | 0 |
| Nantahala S1 | pass | 0.936 | 104 | −70 | 52 | 5 | 100 | 0 (0) | 0 |
| Nantahala S2 | review | 0.825 | 66 | −110 | 10 | 20 | 84 | 16 (11) | 0 |
| Nantahala S3 | pass | 0.972 | 119 | 50 | 71 | 50 | 69 | 31 (34) | 0 |
| Nantahala S4 | pass | 0.952 | 75 | −60 | −1 | 5 | 95 | 5 (3) | 0 |
| Nantahala S5 | review | 0.888 | 31 | −70 | 5 | 11 | 86 | 14 (7) | 2 |
| OF-56-38 A | review | 0.997 | 23 | 170 | −0 | 147 | 0 | 5 (88) | 9 |
| OF-56-38 D | review | 0.969 | 21 | 10 | 5 | 41 | 0 | 4 (12) | 6 |
| OF-64-108 C | pass | 0.992 | 18 | −50 | 14 | 1 | 0 | 0 (0) | 3 |
| OF-80-983 A | pass | 0.993 | 39 | 60 | 30 | 54 | 93 | 7 (40) | 0 |
| OF-81-169 B | pass | 0.995 | 18 | 30 | −4 | 13 | 100 | 0 (4) | 1 |
| OF-81-581 A | review | 0.994 | 39 | −160 | −44 | 21 | 97 | 3 (15) | 0 |
| OF-81-581 B | pass | 0.997 | 32 | 40 | −25 | 15 | 95 | 5 (10) | 2 |
| OF-89-309 A | pass | 0.997 | 22 | 10 | −14 | 16 | 0 | 2 (12) | 0 |
| OF-89-309 B | pass | 0.995 | 19 | −10 | −3 | 20 | 0 | 1 (11) | 0 |
| OF-89-309 C | pass | 0.993 | 23 | −10 | −1 | 24 | 0 | 3 (11) | 0 |
| OF-90-25 A | review | 0.953 | 74 | −30 | −11 | 21 | 0 | 0 (7) | 3 |
| OF-90-25 B | pass | 0.997 | 23 | −10 | −10 | 25 | 0 | 1 (18) | 10 |
| OF-91-314 A | review | 0.992 | 58 | 40 | 44 | 125 | 0 | 10 (79) | 0 |
| OF-91-314 B | review | 0.957 | 67 | −100 | 46 | 137 | 0 | 10 (88) | 0 |
| OF-92-336 A | pass | 0.998 | 30 | −30 | 27 | 15 | 0 | 2 (7) | 0 |
| OF-92-336 B | pass | 0.998 | 35 | −40 | 32 | 20 | 0 | 2 (16) | 0 |
| OF-92-336 C | review | 0.991 | 46 | −20 | 35 | 30 | 0 | 3 (20) | 0 |
| OF-93-297 A | pass | 0.996 | 28 | −20 | 24 | 8 | 0 | 0 (5) | 0 |
| OF-93-297 B | pass | 0.998 | 35 | −10 | 32 | 15 | 0 | 0 (5) | 0 |
| OF-93-297 D | pass | 0.998 | 25 | −10 | 22 | 7 | 0 | 0 (4) | 0 |
| OF-93-391 B | pass | 0.997 | 27 | −50 | 26 | 1 | 0 | 0 (0) | 0 |
| OF-93-709 B | review | 0.993 | 45 | 170 | −37 | 2 | 0 | 0 (1) | 0 |
| OF-94-591 A | pass | 0.998 | 25 | −30 | 23 | 2 | 0 | 0 (0) | 0 |
| OF-94-591 C | pass | 0.997 | 25 | −10 | 20 | 1 | 0 | 0 (0) | 0 |
| OF-96-704 A | pass | 0.999 | 22 | −30 | 14 | 1 | 0 | 0 (0) | 0 |
| OF-96-704 B | review | 0.935 | 88 | 160 | −42 | 1 | 0 | 0 (0) | 0 |
| OF-96-704 C | pass | 0.999 | 18 | −20 | 10 | 1 | 0 | 0 (0) | 0 |
| OF-97-157 A | pass | 0.997 | 22 | 10 | 5 | 7 | 0 | 0 (3) | 0 |
| OF-97-157 B | pass | 0.997 | 14 | 10 | 6 | 29 | 0 | 3 (21) | 0 |
| PP 1424-A D | pass | 0.981 | 8 | −10 | −6 | 7 | 15 | 85 (6) | 0 |
| PP 1424-A F | pass | 0.942 | 7 | 190 | −0 | 12 | 7 | 93 (10) | 0 |
| PP 235 A | review | 0.997 | 19 | 90 | −15 | 265 | 94 | 6 (102) | 8 |
| PP 235 C | review | 0.999 | 14 | 40 | −6 | 149 | 96 | 4 (52) | 6 |
| PP 235 D | pass | 0.994 | 32 | −10 | 0 | 146 | 91 | 9 (67) | 6 |
| PP 235 E | review | 0.994 | 10 | −90 | −12 | 55 | 91 | 9 (19) | 3 |
| PP 235 G | pass | 0.994 | 16 | 10 | 8 | 182 | 94 | 6 (111) | 4 |
| PP 235 H | review | 0.991 | 28 | 40 | 18 | 353 | 92 | 8 (136) | 5 |
| PP 237 A | review | 0.982 | 68 | −120 | −50 | 2 | 100 | 0 (0) | 0 |
| PP 287 A | pass | 0.973 | 14 | −10 | 4 | 21 | 99 | 1 (1) | 1 |
| PP 287 B | review | 0.932 | 34 | 0 | 28 | 32 | 99 | 1 (2) | 2 |
| PP 349-A A | review | 0.977 | 49 | −10 | 43 | 41 | 0 | 4 (25) | 7 |
| PP 349-A B | review | 0.951 | 15 | 60 | 4 | 41 | 0 | 9 (24) | 7 |
| PP 349-A C | pass | 0.990 | 29 | 10 | 22 | 34 | 0 | 20 (15) | 8 |
| PP 349-A D | review | 0.956 | 34 | −10 | 8 | 21 | 0 | 2 (7) | 7 |
| PP 349-A F | review | 0.870 | 17 | −10 | −8 | 32 | 0 | 5 (13) | 2 |
| PP 349-B B | review | 0.981 | 104 | 40 | 84 | 20 | 49 | 51 (12) | 10 |
| PP 349-B D | review | 0.977 | 92 | 160 | 60 | 30 | 50 | 50 (17) | 6 |
| PP 349-B E | review | 0.877 | 163 | 30 | 74 | 35 | 61 | 39 (27) | 7 |
| PP 388-B A | pass | 0.993 | 9 | 0 | 4 | 10 | 99 | 1 (2) | 1 |
| PP 388-B B | review | 0.893 | 22 | 10 | 14 | 11 | 99 | 1 (5) | 5 |
| PP 388-B C | review | 0.972 | 51 | −20 | 45 | 16 | 99 | 1 (10) | 4 |
| PP 413 A | review | 0.971 | 112 | −230 | 74 | 41 | 80 | 20 (23) | 8 |
| PP 413 B | review | 0.976 | 133 | 280 | 64 | 55 | 79 | 21 (35) | 11 |
| PP 413 C | review | 0.973 | 161 | 160 | 79 | 39 | 72 | 28 (27) | 5 |
| PP 413 D | review | 0.968 | 145 | 160 | 25 | 42 | 56 | 44 (24) | 3 |
| PP 444 A | pass | 0.991 | 39 | 10 | 9 | 22 | 95 | 5 (13) | 0 |
| PP 444 B | pass | 0.983 | 65 | 10 | −23 | 48 | 96 | 4 (14) | 0 |
| PP 444 D | review | 0.982 | 166 | −380 | 53 | 32 | 99 | 1 (8) | 0 |
| PP 454-J A | review | 0.946 | 89 | 10 | 83 | 65 | 59 | 41 (36) | 15 |
| PP 454-J C | review | 0.936 | 62 | −10 | 31 | 90 | 92 | 8 (20) | 13 |
| PP 726-C A | pass | 0.983 | 87 | −30 | 63 | 28 | 100 | 0 (1) | 2 |
| PP 726-C B | pass | 0.992 | 55 | 60 | 25 | 21 | 99 | 1 (3) | 11 |
| PP 806 A | review | 0.968 | 36 | 20 | −23 | 152 | 33 | 67 (118) | 5 |
| PP 806 B | pass | 0.999 | 23 | 10 | 17 | 56 | 22 | 78 (48) | 6 |
| PP 956 A | pass | 0.993 | 38 | −10 | −8 | 29 | 85 | 15 (18) | 9 |
| PP 956 C | review | 0.884 | 164 | 10 | −132 | 21 | 99 | 1 (13) | 9 |
| Passaic S1 | review | 0.780 | 80 | 800 | 67 | 25 | 21 | 79 (19) | 0 |
| Passaic S2 | review | 0.867 | 89 | 800 | 63 | 44 | 47 | 53 (25) | 1 |
| Passaic S3 | review | 0.458 | 54 | 740 | 41 | 39 | 6 | 94 (37) | 2 |
| Pisgah S1 | pass | 0.946 | 114 | 80 | 96 | 9 | 85 | 15 (2) | 0 |
| Pisgah S3 | pass | 0.993 | 81 | 200 | 64 | 16 | 91 | 9 (4) | 0 |
| Pisgah S4 | pass | 0.935 | 93 | 230 | 48 | 7 | 99 | 1 (1) | 0 |
| Raritan S1 | pass | 0.921 | 36 | 60 | 21 | 23 | 79 | 21 (13) | 6 |
| Raritan S2 | review | 0.784 | 28 | −210 | 19 | 4 | 98 | 2 (1) | 1 |
| Raritan S3 | review | 0.834 | 18 | 180 | 6 | 1 | 100 | 0 (0) | 0 |
| Raritan S4 | review | 0.734 | 54 | 110 | 1 | 18 | 51 | 49 (11) | 3 |
| Raritan S5 | review | 0.886 | 33 | −150 | 25 | 7 | 92 | 8 (2) | 0 |
| SIM 3491 A | pass | 1.000 | 2 | −10 | 1 | 110 | 100 | 0 (0) | 3 |
| SIM 3491 B | pass | 1.000 | 4 | 10 | 4 | 183 | 100 | 0 (0) | 5 |
| SIM 3491 C | pass | 1.000 | 4 | 0 | 4 | 48 | 100 | 0 (0) | 0 |
| SIM 3542 A | pass | 1.000 | 2 | 0 | 2 | 24 | 100 | 0 (0) | 43 |
| SIM 3542 B | pass | 1.000 | 2 | 0 | 1 | 28 | 100 | 0 (0) | 79 |
| SIM-2826 A | pass | 0.999 | 11 | 20 | 4 | 40 | 22 | 78 (3) | 4 |
| SIM-2826 B | pass | 0.994 | 9 | 10 | 4 | 5 | 100 | 0 (0) | 1 |
| SIM-2827 A | pass | 0.999 | 11 | 10 | 7 | 41 | 98 | 2 (6) | 5 |
| SIM-2827 B | pass | 0.999 | 7 | −10 | 1 | 43 | 98 | 2 (4) | 5 |
| SIM-2844 A | pass | 0.987 | 11 | −20 | 8 | 18 | 80 | 20 (3) | 2 |
| SIM-2844 B | pass | 0.997 | 10 | −10 | 9 | 12 | 93 | 7 (1) | 2 |
| SIM-2885 A | pass | 0.995 | 16 | −40 | −8 | 127 | 97 | 3 (6) | 2 |
| SIM-2901 A | pass | 0.998 | 11 | −30 | −10 | 54 | 97 | 3 (7) | 0 |
| SIM-2903 A | pass | 0.996 | 2 | 10 | −0 | 117 | 96 | 4 (7) | 0 |
| SIM-2903 B | pass | 0.995 | 3 | 20 | −0 | 118 | 94 | 6 (8) | 0 |
| SIM-2924 B | review | 1.000 | 10 | −80 | −6 | 16 | 6 | 94 (3) | 0 |
| SIM-2979 A | pass | 0.993 | 4 | 0 | 2 | 22 | 75 | 25 (3) | 3 |
| SIM-2979 B | pass | 0.988 | 3 | 0 | −0 | 13 | 74 | 26 (2) | 1 |
| SIM-2997 A | pass | 0.968 | 91 | −100 | −23 | 102 | 74 | 26 (24) | 7 |
| SIM-3073 A | pass | 0.994 | 4 | 0 | 0 | 22 | 46 | 54 (3) | 1 |
| SIM-3151 A | pass | 0.998 | 23 | −100 | 18 | 57 | 98 | 2 (2) | 12 |
| SIM-3151 B | review | 0.998 | 68 | −200 | 62 | 56 | 99 | 1 (2) | 24 |
| SIM-3151 C | review | 0.990 | 115 | 30 | 94 | 111 | 85 | 15 (3) | 21 |
| SIM-3151 D | review | 0.998 | 64 | 90 | −58 | 116 | 90 | 10 (2) | 20 |
| SIM-3151 E | review | 0.989 | 95 | 90 | 84 | 176 | 87 | 13 (2) | 37 |
| SIM-3160 A | pass | 0.999 | 5 | 10 | 0 | 14 | 99 | 1 (6) | 0 |
| SIM-3161 A | pass | 0.979 | 6 | −50 | 1 | 38 | 35 | 65 (6) | 6 |
| SIM-3170 A | pass | 0.998 | 20 | −30 | 2 | 58 | 88 | 6 (10) | 31 |
| SIM-3181 A | review | 0.998 | 26 | 0 | −20 | 315 | 85 | 15 (9) | 0 |
| SIM-3181 B | pass | 0.998 | 2 | 0 | −1 | 123 | 92 | 8 (7) | 0 |
| SIM-3181 C | review | 0.956 | 29 | 0 | −24 | 363 | 80 | 20 (9) | 0 |
| SIM-3181 E | review | 0.999 | 38 | 0 | −33 | 228 | 82 | 18 (8) | 0 |
| SIM-3187 A | pass | 0.999 | 8 | 20 | 6 | 47 | 46 | 54 (8) | 0 |
| SIM-3211 A | pass | 0.996 | 12 | −40 | −8 | 82 | 98 | 2 (11) | 0 |
| SIM-3248 A | pass | 0.993 | 4 | 10 | 2 | 17 | 77 | 23 (3) | 5 |
| SIM-3257 A | pass | 0.998 | 7 | 20 | −6 | 21 | 100 | 0 (1) | 0 |
| SIM-3257 B | pass | 0.998 | 5 | −10 | −4 | 44 | 100 | 0 (2) | 0 |
| SIM-3257 C | pass | 0.998 | 12 | −10 | −8 | 34 | 99 | 1 (5) | 0 |
| SIM-3280 A | pass | 0.954 | 13 | −80 | −4 | 204 | 65 | 35 (4) | 0 |
| SIM-3280 B | pass | 0.970 | 11 | 0 | 3 | 139 | 66 | 34 (4) | 0 |
| SIM-3320 A | pass | 0.975 | 6 | −10 | 0 | 30 | 100 | 0 (0) | 3 |
| SIM-3328 A | pass | 0.991 | 3 | 10 | 1 | 43 | 99 | 1 (4) | 0 |
| SIM-3349 B | pass | 0.999 | 3 | −30 | −3 | 40 | 97 | 3 (2) | 1 |
| SIM-3367 A | pass | 0.999 | 12 | −10 | 0 | 63 | 100 | 0 (1) | 1 |
| SIM-3367 B | pass | 0.999 | 13 | 40 | −4 | 87 | 99 | 1 (2) | 8 |
| SIM-3367 C | pass | 0.997 | 11 | 30 | −4 | 35 | 98 | 2 (2) | 0 |
| SIM-3400 A | pass | 1.000 | 6 | 10 | 2 | 904 | 93 | 7 (18) | 31 |
| SIM-3451 A | pass | 0.996 | 15 | 50 | 8 | 295 | 99 | 1 (13) | 22 |
| Snoqualmie S1 | pass | 0.955 | 115 | 10 | 61 | 34 | 51 | 49 (22) | 0 |
| Snoqualmie S2 | review | 0.893 | 144 | 170 | 71 | 7 | 96 | 4 (2) | 0 |
| Snoqualmie S3 | pass | 0.924 | 118 | 50 | 59 | 57 | 75 | 25 (22) | 0 |
| Snoqualmie S4 | pass | 0.969 | 80 | −20 | 21 | 58 | 28 | 72 (39) | 0 |
| Tenmile District special C | review | 0.933 | 62 | 270 | 13 | 83 | 33 | 67 (62) | 1 |
| Tenmile District special F | review | 0.967 | 55 | 250 | 30 | 63 | 22 | 78 (52) | 1 |
| Tenmile District special G | review | 0.909 | 86 | 90 | −21 | 53 | 53 | 47 (41) | 0 |
| Tenmile District special H | review | 0.919 | 71 | 220 | 12 | 102 | 17 | 83 (80) | 0 |
| Tenmile District special J | review | 0.930 | 60 | 150 | 19 | 103 | 36 | 64 (64) | 1 |
| Tenmile District special K | review | 0.945 | 64 | 300 | −8 | 107 | 25 | 75 (79) | 1 |
| Tenmile District special L | review | 0.966 | 49 | 120 | 14 | 84 | 56 | 44 (52) | 0 |
| Tenmile District special M | review | 0.959 | 74 | 190 | 46 | 90 | 68 | 32 (23) | 2 |
| Water-Supply Paper 1598 C | review | 0.943 | 39 | −20 | 29 | 43 | 0 | 65 (31) | 0 |
| Water-Supply Paper 1598 D | pass | 0.982 | 16 | −130 | 1 | 31 | 0 | 20 (20) | 0 |
| Water-Supply Paper 1598 E | review | 0.990 | 10 | −250 | −6 | 26 | 0 | 33 (13) | 0 |

Twelve sections that pass or need review are held out of the public build
for having no unit on any polygon: OF-90-467 A, Passaic S4, Raritan S6,
Knoxville S6; from the Ozarks and Leadville sets, I-2801 B, SIM-2980 A
and SIM-3271 A and B; and from Washington, I-2660 C, G and I and SIM-2924
A. The manifest lists them. No section has a reviewer's verdict yet
(`ReviewStatus` is null throughout).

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
  the printed base, and the added depth is unlabelled or blank paper, which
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
- **SIM 2997 A** has four legend units whose swatch colour was not read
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
- **The Washington rows** (96, added 2026-12-09: 69 pass, 27 review) are a
  first run with nothing fixed and no row-by-row look. `states/WA.md` has a
  line on every map and what was seen. What the numbers say:
  - **38 of the 96 are under 36% named.** Legends and labels on these
    plates have had no work.
  - **Eight have one or two polygons.** The Open-File quadrangles of 1989
    to 1997 are black-and-white line drawings: the line and the surface
    are right and the body is one polygon or a scatter of slivers. They
    are in the release as passes and hold almost no geology.
  - Borehole logs drawn on SIM-3181, SIM-3065 and SIM-2903 are polygons.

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
| I-2088 A, B, C | colour scan | 54, 70, 54 (172, 130, 91) | 99, 99, 84 | labels 81-92%, same colour as a labelled region 0-13% |
| C-97-A A, B, C | line scan, 1:100k | 8, 8, 8 | 100, 100, 90 | labels |
| M-171 A, B | colour scan | 128, 52 (138, 59) | 76, 80 | labels, colour |
| M-169 A, B | pale colour scan | 29, 31 | 39, 71 | labels, colour |
| Map 74 A | colour scan | 141 (145) | 69 | labels, colour |
| Black Mountain, Skyland, Fruitland A | line scans | 8, 10, 20 | 100, 88, 91 | labels |
| I-2201 A, B | colour scan | 85, 77 | 95, 76 | labels |
| PP 413 A, B, C | colour scan, 1:62,500 | 42, 35, 27 | 72, 77, 75 | labels, colour |
| Bulletin 1181-L A, B, C, D | colour scan, sections 1.7 to 3 in long | 12, 17, 11, 3 | 74, 76, 79, 100 | labels |
| PP 454-J A | colour scan, blurred | 33 | 36 | labels |
| OF-90-25 A, B | line scan | 58, 59 | 0 (95% with a symbol) | labels; legend not read |

How, and how far to trust it:

- The legend's boxes are found in the scan's pixels and a vision model reads
  the symbol and name at each, as on M-180. Ages come from a heading over the
  boxes or from parentheses after the name; UGS legends give neither, so
  M-169, M-171 and Map 74 units have names but no `Age`.
- Labels on a scanned section stand above the land surface or on leader
  lines. A label read by the vision model names a region within 0.35 in of
  it, the one whose colour is nearest the unit's legend swatch. Where the
  legend is on another sheet (I-2088) or is uncoloured (the NCGS quads,
  C-97-A), colour says little and the label goes to the nearest region. A
  label can therefore name a neighbour of its unit; individual labels aren't
  verified.
- Thin regions lying inside one other region (form lines, bedding traces) are
  merged into it. A thin dike or bed drawn inside one unit goes the same way.
- Still weak: M-169 A (39%: its pale colours merge in the segmentation, and
  one region spans several units), Map 74 A (bands of similar greens and
  yellows with few labels in its folded middle), M-171's Paradox salt (the
  legend box for IPp wasn't read, so its labels are dropped).
- The half-size NCGS scans read differently from one vision call to the next
  (a symbol came out `gms`, then `gr`); they are read at 200 dpi, which gave
  the fuller reading.

M-180's legend is boxes with exact fill colours but type that isn't text; a
vision model reads the symbol, name and age heading at each box (81 units),
and printed labels choose between legend units that share a colour. All five
sections are 100% named by area: 67-80% by `printed label and legend colour`
on A, B and C (labels read by Tesseract and a vision model), the rest by fill
colour. The lettering on that plate is drawn as filled outlines, and 515 of
the 637 polygons it had were letters; they are no longer taken as fills. The
other UGS vector quads (M-181, M-183, M-240) are 98-100% named, from their
legend fill colours.

## Issues, most serious first

### 1. Unit polygons depend on the clustering seed

Units on scans and folio strips are found by clustering colours (k-means).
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
initialisation.

### 2. Unidentified units

Polygons with no unit get `MapUnit` `UNID1`, `UNID2`, … per fill colour.
In the public release they cover 0–64% of a section's area (PP 454-J A 64%,
Asheville S6 45%, Mount Mitchell S3 42%; median 8%). Each unlabelled fill colour becomes its own
unit, and a strip's colours vary slightly, so one real unit can appear as
several: the folio GeoPackages hold 43 (Asheville), 46 (Mount Mitchell) and 12
(Pisgah) unidentified units. In the local build: GMS-13 D 74%, M-169 A 61%,
OF-97-04 57%, Map 74 31% (63 "units"), M-169 B 29%, M-171 A 24% (48 "units");
MS-36 fell from 24% to 3% when regions began taking a legend colour that one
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
(OF-14-14) and 55 (MS-36), and 97 (M-171 A) and 184 (Map 74) on colour
scans; I-2088 A and B fell from 127 and 97 to 57 and 55 when their form lines
stopped being regions. The measure also grows with the number of units
(vector plates, whose edges are exact, range 13–45), so compare like with
like. Contacts on these sections are polygon edges, so they
are ragged too.

### 4. How units were named, and how far to trust it

`UnitAssignment` on each polygon says how its unit was decided. In the public
release, 55–100% of each strip's area was named from a label read by a vision
model; individual labels aren't verified. `adjacent colour` (a name borrowed
from a labelled polygon of nearly the same colour) covers up to 15% (Pisgah
S3), and 30% on OF-14-14 in the local build. The folio legends themselves
were read by a vision model (`LegendReader`); a second, full-resolution read
corrected the misreads found so far (Ꞓsh read as Ꞓsb), but a legend misread
would carry into every unit name on that map.

Since 2026-12-08 each record carries a `name_check` (`tools/name_check.py`;
not in the release yet): the share of a section's named area whose colour
is another unit's legend colour, and for framed sections how often the map
along the line shows the polygon's own unit. On born-digital plates the map
agrees on 92% of the named surface it speaks for, on scans 74%. It is the
first number on names; PLAN.md lists the sections it points at.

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
colours put the section along its line (`map_match`; `tools/map_match.py`),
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

### 9. Section letters can change between releases

GeMS letters (`CSA`, `CSB`, …) are given to the sections in a release, in
order: Pisgah S3 is `CSB` because S2 doesn't pass QA. If S2 passes later, S3
becomes `CSC`. Join on `SectionUID`.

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
- **Legend colours aren't strip colours.** `AreaFillRGB` in the DMU is the
  legend swatch; polygons' `FillRGB` is the colour on the strip. They often
  differ (the nearest swatch matched the polygon's own label in 39 of 72
  labelled regions): don't join on colour.
- **Unit links.** Macrostrat strat-name links come from a name search and are
  `close`; a name can return several units, all listed. Ages like "Age
  undetermined" get no age link.
- **DMU completeness.** No heading rows; `GeoMaterial` is empty; symbols read
  on a section but missing from the legend have no name (60% of OF-14-14's
  area in the local build: its bedrock units are described in the booklet,
  not on the plate).
- **3-D layers.** Polygons can extend a few metres past the section line's
  ends; their 3-D vertices land up to 8 m beyond the line's end there.
  Vertical sheets show as lines in a 2-D map view.

## Ranked fixes

1. Units on scans, the remainder: segmentation that separates pale units
   (M-169) and similar colours (Map 74); labels the legend lacks; ages for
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
