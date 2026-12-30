# Fault detection on scans and folio strips: known weaknesses

As of commit 3086386 (2026-12-06). How faults are found is in `SPEC.md` §10.4
and `src/bsgx/lines.py` / `src/bsgx/vision.py`. This file is about where that
falls short on raster sections (scanned quads and folio strips). Faults on
vector plates are read from the PDF's own linework and aren't covered here.

See [`FAULT_PLAN.md`](FAULT_PLAN.md) (2026-12-29) for a later audit of all faults, scans and born-digital, and the order of work.

The method in one paragraph: where the map's legend has a fault symbol, a
vision model lists the faults it sees as points along each line; shown the
candidates again, numbered, it classes each as fault, band, contact or blank
edge; each "fault", and each candidate that answer leaves out, is then traced
along the printed line near the model's points, once along unbroken ink and
once with breaks of up to 0.08 in crossed, and what can't be traced onto ink
is dropped.

## What it finds now

Measured from inside the `check` runs that produced the current records (the
cached model replies those records came from):

| Section | Model listed | Classed fault | Not traced | Band-dropped | In record |
|---|---|---|---|---|---|
| OF-97-04 A (scan) | 8 | 8 | 3 | 0 | 5 |
| OF-14-14 A (scan) | 7 | 4 (3 got no verdict) | 0 | 0 | 4 |
| Skyland A (scan) | 6 | 3 (3 classed contact) | 0 | 0 | 3 |
| Asheville folio S1 | 3 | 2 | 0 | 0 | 2 |
| Asheville folio S6 | 4 | 2 | 0 | 2 | 0 |
| Mount Mitchell folio S1 | 1 | 0 (contact) | – | – | 0 |
| 9 other Asheville and Mount Mitchell strips | 0 | – | – | – | 0 |
| Pisgah strips | not asked (legend has no fault symbol) | | | | |

Checked by eye against the drawings:

- OF-97-04: 7 faults drawn (all with motion arrows); 5 found, all correct.
- Asheville S1: the fault with arrows found; the second (a straight line
  from the base to the surface beside an intrusive body) is plausible.
- OF-14-14: 3 thrusts in the Grand Hogback correct; the 4th is wrong in
  geometry (see "Dashed faults" below). How many faults the section draws in
  all wasn't counted, so recall there is unknown.
- Skyland: 3 lines in the Brevard zone; whether they are faults couldn't be
  told from the drawing. Unverified.
- The 9 folio strips with nothing listed: not audited. Recall on folio strips
  is unmeasured beyond Asheville S1.

## Weaknesses

### 1. The model sees scanned quads at low resolution

Long sections are cut into pieces and stacked so the model's image keeps a
usable size, but each piece is the section's full frame height. Tall frames
(scanned quads include sky, margins and axes) make tall stacks, which are then
shrunk to fit the model's ~1,560 px limit:

| Section | Image at 300 dpi | Pieces | Model sees | Effective dpi | Tracing corridor in model px |
|---|---|---|---|---|---|
| OF-14-14 A | 6210 x 1676 | 5 | 257 x 1560 | 55 | ±4 (±8 on retry) |
| OF-97-04 A | 5741 x 1294 | 5 | 332 x 1560 | 71 | ±6 (±10) |
| Skyland A | 8573 x 842 | 7 | 361 x 1559 | 77 | ±6 (±11) |
| Mount Mitchell S1 | 4869 x 211 | 4 | 1325 x 867 | 284 | ±23 (±40) |
| Asheville S1 | 1842 x 192 | 2 | 1400 x 408 | 300 | ±24 (±42) |

Folio strips are short and reach the model at ~300 dpi; scanned quads at
55–77 dpi. At that size a fault is a pixel or two wide and the model's points
land off the line. OF-97-04's 3 untraced candidates are this: their points sit
in the blank sky above the land surface and 40–60 px (at 300 dpi) to one side
of the printed fault, outside the corridor. Two of them are the two real
faults that are missing (the rightmost two, both with arrows).

Fix: crop to the section body (not the frame) and cut it into roughly square
tiles so every tile reaches the model at 200 dpi or more; or ask a second time
on a crop around each candidate to refine its points.

**Done 2026-12-29**: a drawing that would be shown under 150 dpi is asked about in pieces at 200
([`FAULT_PLAN.md`](FAULT_PLAN.md), step 4), and the records have been read so since 2026-12-30.

The pieces replace the whole picture's answers, and can miss a long fault the whole picture showed: on
42274 A the middle two thirds of the Marenisco fault went that way. Keeping both sets of answers was
tried on the marked set: 97 of 111 marks found in place of 96, lines right 83% in place of 89%. Not done.

### 2. Missing verdicts are treated as "not a fault"

The checking pass is asked about every numbered candidate, but the model
doesn't always answer for all of them. OF-14-14: 7 candidates, verdicts for 4
(all "fault"); the other 3 were dropped silently. A missing verdict should be
asked again, or kept and marked unverified, not read as a no.

**Tried 2026-12-29 and left out**: asked again, the missing ones were mostly second copies of faults already
confirmed, and no more marked faults were found ([`FAULT_PLAN.md`](FAULT_PLAN.md)).

**Since 2026-12-30** a candidate left out of an answer that covers at least half of them is kept: of 12 sampled, about
10 were faults.

### 3. Dashed faults

The tracer follows ink and steps over breaks of up to 0.03 in, so a dashed
fault comes out as its longest run of dashes, or the trace slides onto a
continuous line beside it. OF-14-14's 4th fault: the model correctly
described "a printed dashed fault line with a movement arrow" cutting the IPe
unit, but the traced geometry follows the solid IPe/IPee contact next to it.
Dashed faults are the commonest kind at depth (approximately located), so this
costs both recall and geometry.

Fix: ask the model for the line style with the points, and when it says
dashed, trace with gap tolerance sized to the dashes and a stronger pull to
the model's points.

**In part since 2026-12-30**, without asking for the style: breaks of up to 0.08 in are crossed within the model's line.
It can zigzag through pattern symbols.

### 4. Results are one sample of a nondeterministic model

Model replies are cached by image bytes + prompt + model, so reruns are
stable, but only because they replay one sample. Any change to the image asks
again, and the answers differ. Two renders of OF-97-04's section that differ
by ±1 in 5,713 pixels (a different page object for the same PDF page) gave
different samples: 6 vs 5 faults for OF-97-04, 3 vs 6 for Skyland, 4 vs 5
for OF-14-14. Changing the renderer, the dpi, the model or a prompt changes
results the same way.

Fix: ask 2–3 times and keep faults found in a majority, with the agreement
recorded; render scans through one fixed path.

### 5. No attributes beyond the line

On scans and strips every fault is written as Type `fault`, solid, not
concealed, existence `unspecified`, unnamed. Not read: dashed/dotted style,
"?" queries, printed fault names, thrust vs normal (the model often says
"thrust" in its reason, which goes only into `Notes`), and the sense of
movement (`MotionArrows` is just whether the model saw arrows, 0 or 1).
Vector plates get style, queries and names from the PDF; scans don't.

### 6. Tracing assumptions that can cut real faults

- **Sparse points lose sharp bends.** A synthetic listric fault traced from
  3 guide points kept 76% of its length (the steep top was lost); from 6
  points, 95%. The model gives 3–10 points.
- **Hooks are trimmed.** A turn of more than ~50° within the last 0.15 in of
  a trace is cut as a step onto a contact. A real fault with a sharp bend
  near its end (a ramp to a flat) loses that end.
- **Traces stop 0.08 in past the model's points.** If the model under-extends
  a fault, the trace is short too.
- **The band test** (removed 2026-12-30). A line with another close and parallel to it was dropped as a band edge
  unless the model saw movement arrows: 34 of 36 lines so dropped and looked at were faults, the other 2 unclear. The checking pass tells bands apart.
- **Color.** Linework is dark, unsaturated pixels. A fault printed in a
  color (red is common on newer maps) wouldn't be traced. All faults in the
  current sample are black, so this is untested.
- **Joining pieces.** Until 2026-12-29 two answers were joined whenever an
  end of one came within 0.06 in of the other, and all their points were
  ordered along one main direction. Faults that meet became a zigzag the
  tracer lost: 10 of the 111 marked faults went that way. Now two answers are
  one only where they come from two pieces and one runs alongside the other or carries on past its end
  (`lines._one_fault`), and what two traced lines share is left to the longer
  (`lines._once`).
- **Clipping.** Faults are clipped to the unit polygons. Where segmentation
  left part of a section without polygons, the fault there is lost. A trace
  that ran along the land surface (seen once, on Skyland) was removed only
  because it fell entirely outside the polygons.

### 7. The legend gate

- Scans are searched if any plate's text (layer or OCR) has the word "fault"
  or the vector legend has a fault entry. On most maps some text mentions a
  fault (Skyland: the Brevard fault zone), so the gate rarely says no; a
  legend whose fault entry isn't read and no other "fault" text means the
  section is never searched.
- Folios are searched if the model says a legend column has a fault symbol:
  one yes/no answer per map. A wrong "no" skips every strip on the map.

### 8. Evaluation

There is no ground truth. Precision was judged by eye on four sections, and
recall measured on one (OF-97-04, 5 of 7) and part of another (Asheville S1).
The tracer was tested on three synthetic drawings (clean lines on a light
background). Before relying on fault counts, hand-mark the faults on the 14
folio strips and the three scans and score against them.

## Ranked fixes

1. Tile scans at 200+ dpi (weakness 1). Most of the recall loss on scans.
2. ~~Re-ask missing verdicts (2).~~ Kept instead (2026-12-30).
3. Line style with the points, and dash-aware tracing (3, 5). Breaks are crossed (2026-12-30); the style isn't read.
4. Majority of 2–3 samples (4).
5. A hand-marked fault set for the current sections (8), so each change can
   be scored.

## Over-counted on SIM 3542 (found 2026-12-07, not fixed)

SIM 3542 (Eagle Lake, 2026, vector) A and B come out with 43 and 79 lines
typed `fault` by `legend style`, on 24 and 28 polygons. The drawing has
about a dozen faults. The rest are strokes that share the legend's fault
style: magenta foliation ticks at the surface, the paired lines of a
mylonitic shear zone, and half-arrows. SIM 3491, by the same authors, has 3,
5 and 0, which look right. Until this is fixed, don't count faults on SIM
3542.
