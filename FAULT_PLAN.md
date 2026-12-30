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

Steps 1 to 4 are built (2026-12-29). The fixes of steps 1 to 3 are in the records of the maps they change. **Step 4's are
in no record yet**: a map gets them when it is next checked, and
the run over all of them waits for Blake (below).

**Born-digital**, the 87 sections with authors' data (`tools/fault_score.py`; it counts one fault's pieces once, so the
figures differ a little from those above):

| | Before | After |
|---|---|---|
| Mapped faults that show | 354 of 764 (46%) | 433 of 762 (57%) |
| The same, on sections that look well placed | 55% | 72% |
| Ours with a mapped one | 62% | 70% |

No section's grade changed by these fixes. Of 2,026 earlier lines on the first 30 maps two are gone: a stray arrow that
was never a fault, and on 53957 D a short dashed branch now taken for a motion arrow. Fault lines that carry a kind are
down from 2,458 to 19, on three maps whose legends name one kind.

Step 2 came out a little differently from the plan. A stroke read from a shared path is cut to the rock before the ink
test, because what a drawing carries above the ground, chained to the rest of its fault, got the whole fault thrown out.

**The worst over-counting is mended too.** Where a legend's lightest fault symbol is within 0.15 pt of the contacts, every
contact passed as a fault (82819: contacts 0.43 pt, "Thrust fault" 0.58). The stroke itself now has to be heavier than a
contact: 82819 B went from 355 fault lines to 66, 46653 B from 204 to 69. Every removal looked at was a contact or a
label's leader line. 30333 and SIM-3542 are over-counted for other reasons and still are. 71619, counted with them, was not:
it had only not been checked, for its size, and is down from 402 fault lines to 96, on the drawing's heavy lines.

**The scans now have a set to score by** (`sources/fault_marks.json`): 111 faults marked on 21 scanned sections and strips
of the audit's sample. 20846 B is left out, its red dashed lines and dikes' edges being one blur. The marks are Claude's,
from the drawing without our lines on it, and **no person has checked them**.

| Scans and strips | Marked faults found | Lines that are faults |
|---|---|---|
| As the records have them | 47 of 111 (42%) | 49 of 58 (84%) |
| Drawings the model saw under 150 dpi | 19 of 78 (24%) | |
| Drawings it saw at 150 dpi or more | 28 of 33 (85%) | |

**Step 4, tried on those 21** with the same questions of the same model, about pieces of the drawn rock at 200 dpi, the
answers joined and traced as now:

| Pieces asked for | Marked faults found | Lines that are faults |
|---|---|---|
| on every drawing | 81 of 111 (73%) | 75 of 82 (91%) |
| where the whole drawing is seen under 200 dpi | 82 of 111 (74%) | 76 of 81 (94%) |
| **where it is seen under 150 dpi** | **84 of 111 (76%)** | **78 of 82 (95%)** |

So pieces go only where the drawing is seen under 150 dpi: at more than that today's reading is as good or better, and a
drawing of 300 dpi was shrunk by them. 300 dpi pieces are no better than 200 (46 against 49 faults of the three largest
drawings' 71) and take two and a half times the pictures. **Nearly all the gain is from three big, busy drawings**
(15205 B 8 to 13 of 14, 97702 A 3 to 21 of 33, 42276 A 1 to 15 of 24), and their marks are dense enough that a person
should look before the figures are leaned on. `~/bsg-cross/notes/fault-fixes-2026-12-29/tiled.py` is the trial and
`check/index.html` beside it shows every mark on its drawing.

**Step 4 is built** (`vision.find_faults`). A drawing the model would see under 150 dpi is asked about in pieces of its
drawn rock at 200 dpi: a scan's rock is the box of its polygons, and a strip is taken whole. Drawings seen at 150 dpi or
more are asked exactly as before. The model's lines on the marked drawings, scored as they come, before a check writes
them:

| Scans and strips | Marked faults found | Lines that are faults |
|---|---|---|
| Under 150 dpi, whole picture | 19 of 78 (24%) | 22 of 32 (69%) |
| The same, in pieces | 57 of 78 (73%) | 48 of 52 (92%) |
| All 21, as built | 86 of 111 (77%) | 76 of 83 (92%) |

Five of the maps were checked in a copy: 97702 A went from 7 fault lines to 24, 42276 A from 2 to 22 and B, which has no
marks, from 0 to 13, all 13 on printed and named faults. No grade changed. **One drawing's figure moves with how it is
cut**: 42276 A gave 15 of its marks in the trial and 12 as built, 97702 A 21 and 25, the pieces differing by a few pixels.
The totals held (84 and 86).

**Asking again for a missing verdict was tried and left out.** The checking question left 10 of 151 candidates without a
verdict. Asked again by themselves 9 were called faults, but they were second copies of faults already confirmed or
nearly so: 85 marks found against 86 without, and as many lines right.

**The model's answers were being joined wrongly** (found the same night, from 4620 B in the long run, which went from 9
fault lines to 2 with the model naming all three of its large faults). Two answers were joined whenever one's end touched
the other, a steep fault ending on a thrust among them, and their points sorted along one axis. The tracer then lost them.
Now two answers are one only where they come from two pieces and one runs alongside the other or past its end (what one
piece lists as two are two faults: 21027 F has a pair 16 px apart). On the marked set, from the same cached
answers:

| Scans and strips | Marked faults found | Lines that are faults |
|---|---|---|
| Under 150 dpi, before | 57 of 78 (73%) | 48 of 52 (92%) |
| Under 150 dpi, after | 67 of 78 (86%) | 69 of 78 (88%) |
| All 21, before | 86 of 111 (77%) | 76 of 83 (92%) |
| All 21, after | 96 of 111 (86%) | 98 of 110 (89%) |

The new lines that miss a mark are short or lie beside a marked fault, and are counted as wrong; a person's look at the
marks could say which are faults. The long run was stopped, given this code and started again. The fault had been there
since faults were first traced on scans, so the drawings seen at 150 dpi or more, which the run doesn't take in, have it
in their records too.

## Plan

In this order. Each step is checked, logged in `PLAN.md` and committed by itself. Steps 1 to 3 are done (above).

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
   verdict that didn't come back. Try it on the scoring set first. (Built without the second asking, which gained nothing.)
5. **Then the rest, by what each would gain.** The unexplained born-digital misses, the sections with too many faults,
   dashed faults on scans, kinds read from a fault's printed name ("... THRUST"), and a note on records that are likely to
   miss faults (a scan under 150 dpi, or a legend with faults and a section with none).

### What step 4 costs

1,281 scanned sections and strips on 568 maps are seen under 150 dpi (784 of them pass). By a random sample of 200, one
in five is never asked, its map's legend having no fault symbol; the other 1,000 or so come to some 4,700 pieces, and each
piece with a candidate has its checking question. A call took 9 s where nothing was listed and 14 s where something was,
so the asking is 3 to 5 hours with six asked at a time. A run stops at the subscription's usage limit and is started again
after it.

**The checks take longer than the asking.** Simulated from each map's last peak and time (which gives 18.5 minutes for the
second batch, which took 17.9), they are 10 to 29 hours in 8 GB and 6 to 16 hours in 14 GB (Blake raised the limit to 16 GB
on 2026-12-29; the model's processes take up to 2). A check also brings whatever else has changed since a map's last one:
2 of the second batch's 44 maps came out worse for such reasons, so expect some 25 of these to need looking at. Maps whose
checks pass 45 minutes want `RECHECK_MINUTES` raised.

**A screen for "no faults here" was tried and isn't worth having.** Skip the pieces where the whole picture listed no fault,
which is known from the cache: that is 37 of the sample's 158 asked sections. Read in pieces all the same, 4 of the 37 gave
lines: two passing sections gained real faults (20923 A one, 20815 A two), 83141 A's line lay above the ground and was cut
away, and 4346 F, a failed section whose frame takes in its neighbors, gained 25. The screen would save about a quarter of
the pieces and a sixth of the calls, none of the run's length, and lose real faults on something like a dozen passing
sections (from two cases, so rough).

With cached replies only (`BSGX_VISION=cache`, as with 0.5.0's readings pack), a drawing whose pieces aren't cached is
read whole, as before, and the run counts the pieces unanswered.

### Step 4 over the records (2026-12-29 and 30)

747 maps had a vision model's faults to read again. The first 183 were checked in full (3.8 hours, at which rate the rest
would have taken about a day more). Blake then asked for faults only: `tools/reread_faults.py` renders each section's
drawing from its record, reads it as `check` does and swaps the fault and contact lines. It did the other 564 maps in
1 hour 46 minutes, six at a time, in at most 12 GB, with no failures and no usage limit. On maps checked both ways the
lines came out the same.

On the 1,419 sections reread that way, fault lines went from 5,056 to 6,779 and their length from 4,771 to 7,305 km. By
`tools/fault_score.py`, the records' own lines against the marks on 21 scans (still checked by no person):

| | Before | Now |
|---|---|---|
| Marked faults found | 42% | 86% |
| The same, seen under 150 dpi | 24% | 86% |
| Our lines that lie on a mark | 84% | 98% |

13 sections that lost lines were looked at, the largest losses among them. On 11 the old lines had been wrong: coal beds, dikes,
contacts, bedding, the edges of intrusions or a tangle. 42274 A loses the middle of its Marenisco fault, and 695 B gains a steep
fault and loses most of a low thrust.

### The lines the rereading lost (2026-12-30)

Held against the records from before it, 31.5 m of the 221.7 m of fault line on paper was gone (14%), far more than the
13 sections above showed: those had a net loss. The 2,096 lost pieces were sorted by what a replay of the cached answers
did with each:

| | Share of the lost length |
|---|---|
| The pieces never listed it | 48% |
| The pieces called it a fault; lost in our joining or tracing | 28% |
| Not one the model had named (old joining or tracing) | 10% |
| Listed and called a contact, a band, a blank edge or something else | 8% |
| Read whole (150 dpi or more), lost in our joining or tracing | 4% |
| Listed and given no verdict | 3% |

Of 66 pieces judged by eye (Claude's, not a person's), 23 were real faults, 41 were not and 2 couldn't be told. Among
those the pieces never listed, 1 of 18 was real. Keeping the whole picture's answers beside the pieces' was tried again,
with and without requiring movement arrows: it brings back real ones and more wrong ones with them.

What was our own fault, and is mended:

- **The tracer kept only the longest stretch of ink**, broken by no more than 0.03 in, so a dashed fault came out as one
  dash run of itself or as another line. Breaks of up to 0.08 in are now crossed within the model's line, and the unbroken
  trace is kept beside it unless the one is mostly the other (crossing alone replaced some solid faults by a longer stretch
  elsewhere).
- **The band test threw out real faults**: 34 of 36 looked at, and the other 2 couldn't be told. It was there from the first tracing; the checking pass
  calls a band a band now. Removed.
- **A line the checking pass left out of its answer was dropped** (406 of some 11,700 candidates in the sections replayed). It is kept where the
  answer covers at least half, and is not joined to another, which spoiled two confirmed thrusts.

Of the 23 judged real, 14 are drawn again, and 1 of the 41. On the records, by `tools/fault_score.py`, 89% of the marked
faults are found (86% before this) and 96% of our lines lie on a mark (98%). Fault line on paper went from 409.7 to
458.4 m: 48.2 m new and 2.3 m gone, which by the twelve largest is mostly land surface and contacts, with a real one or
two among them (4347 V's dashed thrust). Against the records from before any rereading, 27.0 m is still gone.

Not mended: a trace that follows a parallel line instead of the one pointed at (4344 F's Great Smoky fault), zigzags
through pattern symbols where breaks are crossed, and lines the model calls contacts.

## For Blake to decide

- Patch release 0.5.0 for the kinds, or leave it to the next release. `DATA_QUALITY.md` warns of them either way.
- Who checks the marked faults.
