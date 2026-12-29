# Fault detection: what is wrong, and the plan

Written 2026-12-29, after an audit of the records behind release 0.5.0.

Faults are not reliably classified. Three things are wrong, with separate causes. The kinds (thrust, normal, strike-slip and
so on) are mostly wrong. Born-digital sections show only about half the faults their authors mapped across the line. Scans
miss most faults when the drawing reaches the vision model small.

The audit's scripts and pictures are in `~/bsg-cross/notes/fault-audit-2026-12-29/` on Blake's machine.
[`FAULT_DETECTION.md`](FAULT_DETECTION.md) has the older, longer account of how faults are found on scans and strips.

## Where it stands

| Check | Result |
|---|---|
| Born-digital, 88 passing sections: faults on the authors' maps that cross the line and show on our section | 355 of 766 (46%); 11% by chance |
| The same sections: our faults at the surface that have a mapped one there | 56% |
| Born-digital: our fault kinds against the authors' | 24 of 122 agree |
| Scans, 15 sections by eye: fault lines that are faults | 39 of 47 (83%) |
| The same: drawn faults found | about 37 of 90 (41%) |
| Folio strips, 6 by eye: lines that are faults | 5 of 5 |
| The same: drawn faults found | about 5 of 8 |

The counts by eye are an AI's reading, not a geologist's, and on busy sections they are approximate. An author can leave a
mapped fault out of a drawing, so not every born-digital miss is ours.

## Causes

### Kinds

A legend draws a thrust, a normal and a strike-slip fault as the same line with different teeth, bars or arrows. A section
carries only the line. `classify_faults` takes the first legend entry of the stroke's color and weight. On SIM-3151
(`ngmdb:97960`) that is "Strike-slip fault", the first of eight entries in one style, so all 114 faults get that kind. The
authors' data disagrees for 59 of the 63 it can be checked on.

Of the 2,458 lines with a kind, 2,028 are in a style the legend also uses for another kind. A style of its own doesn't help:
10 of 31 agree, because the legend's other entries had no line sample to read. Release 0.5.0 has 2,210 lines with a kind, on
37 maps.

### Born-digital misses

A PDF can hold all of a sheet's faults as one path of many strokes. `section_strokes` drops a whole path when any of it lies
outside the section's frame (78280 A, 76910 C). It drops faults the same way where a drawing runs below its frame (96384 A).

Two fixes were tried on the 88 sections, with the pipeline's own classifying after them:

| | Now | Stroke by stroke | Trimmed to the drawn rock |
|---|---|---|---|
| Mapped faults found, of 766 | 348 (45%) | 397 (52%) | 419 (55%) |
| Ours with a mapped fault there | 60% | 62% | 63% |
| Fault lines on passing born-digital sections | 3,380 | 3,592 | 3,702 |
| Sections that gain | | 30, on 15 maps | 56, on 31 maps (2 lose) |

The rerun reads "Now" a little differently from the records (45% against 46%), so compare within the table.

Trimming also takes in strokes the page hides. 96384 A gains one line with no ink under it, so the fix has to look at the
render.

160 of the misses are on 110667 A and B, where the units agree with the map on only 0.1 and 0.2 of the line. Those two
pass but look wrongly placed, which is for placing to sort out. On the sections where units agree on half the line or more,
55% are found now and trimming takes that to about 70%.

Two well-placed sections are still unexplained. 62285 B has 25 mapped faults and none found, and 110059 C has 9 and none.

### Scans

The model lists faults from one picture of the whole section, cut into pieces, stacked and shrunk to fit its size limit. A
long, tall section arrives tiny. 42276 A is 11,050 pixels wide at 300 dpi, and the model sees it 1,560 pixels wide, about
16 dpi.

| Dpi the model sees | Passing scanned sections | Fault lines per inch of section |
|---|---|---|
| under 100 | 480 | 0.20 |
| 100 to 150 | 271 | 0.28 |
| 150 to 200 | 310 | 0.34 |
| 200 to 300 | 217 | 0.40 |
| 300 | 83 | 0.51 |

Section size goes with dpi, so the table alone doesn't prove it. The counts by eye agree. Under 150 dpi the model found 20
of 69 drawn faults, and at 150 or more it found 17 of 21.

The false lines (8 of 47) were thin beds and contacts. `FAULT_DETECTION.md` lists other weaknesses: a verdict that never
comes back counts as "not a fault", dashed faults are traced badly, and each answer is one sample of a model that varies.

### Too many faults

On a few born-digital plates other strokes pass for faults: 30333 A (540 lines), 82819 A and B (407 and 350), 46653 A
(321), 71619 A (197) and SIM-3542 A and B. On SIM-3542 they are foliation ticks, the paired lines of a shear zone and
half-arrows.

## Done so far

Steps 1 and 2 are built, and so is the born-digital half of step 3 (2026-12-29). On the check of 30 maps that changed most,
against the authors' maps (`tools/fault_score.py`; the figures count one fault's pieces once, so they differ a little from
those above):

| | Before | After |
|---|---|---|
| Mapped faults that show | 354 of 764 (46%) | 419 of 762 (55%) |
| The same, on sections that look well placed | 55% | 71% |
| Ours with a mapped one | 62% | 65% |

No section's grade changed. The check added 370 fault lines on 49 sections, and of 2,026 earlier lines two are gone: a stray
arrow that was never a fault, and on 53957 D a short dashed branch now taken for a motion arrow.

Step 2 came out a little differently from the plan. A stroke read from a shared path is cut to the rock before the ink test,
because what a drawing carries above the ground, chained to the rest of its fault, got the whole fault thrown out.

Maps not in that check keep their old faults and kinds until they are checked again. 71619 needs more than 10 GB.

**The worst over-counting is mended too.** Where a legend's lightest fault symbol is within 0.15 pt of the contacts, every
contact passed as a fault (82819: contacts 0.43 pt, "Thrust fault" 0.58). The stroke itself now has to be heavier than a
contact. Over all born-digital sections the share of our faults that the authors confirm rose from 63% to 68% with no more
than one mapped fault fewer found; 82819 B went from 197 fault lines to 47, 71619 C from 83 to 11. Every removal looked at
was a contact or a label's leader line. SIM-3542 is over-counted for other reasons and still is.

## Plan

In this order. Each step is checked, logged in `PLAN.md` and committed by itself. Steps 1 and 2 are done (above), and step 3
for born-digital sections.

1. **Give a kind only where the legend names one.** A fault gets the legend's kind only when no legend on the map's plates
   names another kind of fault, a plain "Fault" counting as one. Otherwise it is `fault`. `SPEC.md` §10.4 changes first.
   Nearly every kinded line becomes `fault`. Check the maps that have them with `--saved`.
2. **Read fault strokes out of shared paths.** Take a path stroke by stroke, keep what lies in the section's drawn rock, and
   only where the render shows ink under it. About 55% of mapped faults should then show, with no fewer than 60% of ours
   confirmed. The sections with too many faults must not gain. Check some 30 maps.
3. **Make a set to score by.** A `tools/fault_score.py` with two sources under `sources/`. One is the authors' faults where
   they cross the 88 born-digital lines, kept by longitude and latitude so it survives a section being placed again. The
   other is faults marked by hand on some 20 scanned sections and strips from every dpi band. I draft the marks from
   renders and a person corrects them.
4. **Show the model scans at 200 dpi or more.** Crop to the drawn rock, cut into overlapping pieces that fit the model's
   limit (`bodies.py` does this to trace bodies), ask about each, and join the lines that cross a cut. Ask again for a
   verdict that didn't come back. Try it on the scoring set first.
5. **Then the rest, by what each would gain.** The unexplained born-digital misses, the sections with too many faults,
   dashed faults on scans, kinds read from a fault's printed name ("... THRUST"), and a note on records that are likely to
   miss faults (a scan under 150 dpi, or a legend with faults and a section with none).

### What step 4 costs

There are 3,063 scanned sections and strips with polygons. Listing their faults takes about these numbers of pictures, and
each section also has its checking question.

| Dpi | Pictures | Median a section | 9 in 10 need at most | Largest |
|---|---|---|---|---|
| 150 | 6,143 | 2 | 3 | 54 |
| 200 | 8,533 | 2 | 4 | 96 |
| 300 | 15,110 | 3 | 8 | 180 |

The last full checks of the 868 maps add up to 118 CPU-hours. A run with `--saved` is shorter but still long, so it needs
Blake's yes. A map keeps its present faults until it is checked again. The changed pictures are new cache keys, so a
`BSGX_VISION=cache` check with 0.5.0's readings pack would leave the new fault questions unanswered.

## For Blake to decide

- Patch release 0.5.0 for the kinds, or leave it to the next release. `DATA_QUALITY.md` warns of them either way.
- Who corrects the hand-marked faults.
- The long run of step 4, once the score says it is worth it.
