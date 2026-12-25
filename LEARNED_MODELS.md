# Learned models: what could be learned and what stays code

As of 2026-12-09. Conclusions from a discussion of whether the pipeline
could become one model. Nothing here is built. `VECTORIZING.md` holds the
polygon plan and the benchmark that the steps below are scored on; `PLAN.md`
keeps the dated log.

The numbers below are from the morning of 2026-12-09, before Washington was
run. By that evening there were 435 records and 155 passes, and three
things in `states/WA.md` bear on what is said here:

- **Sections with the publisher's own polygons: 80 on 42 maps**, up from
  the 25 on 10 the benchmark was built on. Step 2 below is partly done by
  running states newest first.
- **Black-and-white line drawings have no body.** Fourteen Open-File
  quadrangles of 1989 to 1997 pass with one polygon under a correct
  surface. That is the case for a contact-line model stated in maps: the
  lines are all there is to read.
- **A vision-language model is not cheap at scale, as said**: about 10
  calls for a born-digital map and 65 for an old publication, 3,600 for
  Washington's 73 maps.

- **Contacts and textures below the surface, the table's third row, went to the vision model** (2026-12-25): it outlines the bodies of
  rock on scans, line drawings and strips (`bodies.py`), and 576 passes became 833. Nothing was trained.

## The question

The pipeline is rules, with a vision model reading labels, legends and
faults. Could one model take a plate and return georeferenced sections?

## Conclusion: not one model

- **Nothing to train it on.** Nobody has published cross sections as data.
  The only exact answers are the born-digital plates: 25 sections on 10
  maps, 1,326 polygons. The pipeline's own verified output is 84 passing
  sections of 242 records.
- **The output is coordinates, and image models are loose with them.**
  `FAULT_DETECTION.md` has the measurement: the vision model sees a scanned
  quad at 55 to 77 dpi, where a fault is a pixel or two wide. A pass at
  1:24,000 needs the line within 60 m, 2.5 mm of paper.
- **Much of the pipeline is arithmetic with a known right answer.** The
  7.5′ grid, page to lon/lat, NAD27 to NAD83. A model can only do worse
  than pyproj there.
- **The 3DEP check is still needed, and failures would have no cause.**
  `FAILED_SECTIONS.md` can be written because each rule fails in a way that
  can be named.

What to expect instead: a learned proposer for the steps that are
perception, geometry in code, 3DEP as the judge.

## Where a learned model would help

| Step | Why | Evidence that it is a loss today | Labels |
|---|---|---|---|
| Finding the drawings on a plate | object detection; a small detector is cheap over 9,454 maps where a vision-language model is not | the Great Smoky Mountains set found 40 of 63 printed sections | records of passing and accepted sections |
| Finding the section's line on the map | a line among a map's linework | 32 of 242 records have no trace | the same records, and lines a reviewer drew |
| Contacts and textures below the surface | telling a contact from hatching, stipple, a leader or a label stroke | small regions found 44% on the benchmark; folio strips gained nothing from line-first | vector plates, rendered |
| Lettering | a text spotter tuned on map type | not measured against Tesseract | none yet |

## Where the labels come from

- **The 3DEP check labels placement for free.** Every passing section is a
  verified example of where the drawing sits on its plate, where its line
  runs and what its frame is. Records already keep `section.frame_pt`,
  `section.end_label_boxes`, `trace.trace_pt` and the map face's corners,
  so the labels build up with every map checked and nothing needs building
  for them now.
- **A reviewer's lines** in `reviews/<ngmdb_id>.json` cover what the rules
  missed.
- **Passing sections skew easy.** They are the layouts the rules already
  read. A model trained on them alone learns what the pipeline already does.
- **3DEP says nothing below the surface.** Polygon truth comes only from
  vector plates. A plate with vector fills is truth whether or not its
  section georeferences.

## Steps, in order

Each decides whether the next is worth doing. Only the last trains a model.

1. **Segment at 300 dpi and score it.** No model. `regions.DPI` from 200 to
   300; the thresholds in `region_labels` already scale with dpi,
   `THIN_SEED_PX` among them. Scored by `tools/polygon_benchmark.py` on the
   scan condition. Kept if small regions found rises above 44% and
   recovered holds at 0.93. If thin beds come back, resolution was the
   limit and a learned model has less to gain. If not, finding the lines is
   the limit, which is the condition `VECTORIZING.md` sets for step 4 of
   its plan.
2. **More sections with known answers.** 25 sections on 10 maps is too few
   to train on and still hold whole maps out. Seven born-digital maps are
   classed `raster` (SIM 2979, 2980, 2997, 3073, 3248, 3280, I-2801; PLAN.md
   2026-12-08): reclassing them puts the publisher's polygons in the
   release and those maps in the benchmark. More born-digital plates can be
   fetched as truth only. A first target of about a hundred sections is a
   guess. Worth doing whatever step 1 shows.
3. **The training set.** The benchmark already renders each vector section
   with scan damage and holds the publisher's linework as the answer. Save
   those pairs as tiles with a contact-line mask, rendered to disk ahead of
   training. Overprint hatching and stipple, which modern vector plates
   carry little of and old scans are full of.
4. **A small contact-line model, swapped in.** It replaces the line finder
   in `regions.region_labels` behind a switch like `BSGX_VISION`. Kept if,
   on maps held out of training, contact F1 beats 0.88 and small regions
   found beats what step 1 reached. Then a full recheck and a look at real
   scans. For folio strips the score is `map_match`: strip polygons match
   the map on 19 of 41 strips today, and that number needs no truth.

Step 4 adds PyTorch and a weights file to the repository. That is Blake's
decision before it starts.

**What waits.** The detector and the line model need more labels than 242
records give. Look again at about a thousand passing or accepted sections
(a guess). The way there is the census worklists.

These steps come after what PLAN.md leaves open on 2026-12-08: the map
shift for folios before 1927, SPEC's wording for ruled sections, the
release rebuild.

## What to start from

Not a standard edge detector. HED, PiDiNet, DexiNed and TEED learned object
boundaries in photographs. On a printed section every ink line is already
an edge, and the line-first method finds ink well enough (contact F1 0.88).
The hard part is saying which ink is a contact, which is classification
from context, and a photo-trained detector knows nothing about it.

Worth trying, on the same tiles, the benchmark choosing:

- **From scratch.** A U-Net of a few million parameters. The data is
  synthetic, so damage and pattern can be varied without limit, which
  weakens the usual case for pretraining.
- **A pretrained general encoder.** The same U-Net with an ImageNet encoder
  such as ResNet-34 and a fresh decoder. The usual route when labels are
  thin.
- **The historical-map models** of
  `soduco/Benchmark_historical_map_vectorization`: a learned edge filter,
  then watershed, trained on printed city atlases. The nearest existing
  work, with the same watershed step the pipeline has.

Not now: large segmentation models such as SAM. They are heavy to run
locally and do worst on beds a few pixels wide.

## Where to train

The pipeline runs on Blake's machine (Apple M5 Pro, 16-core GPU, 24 GB,
160 GB of disk free on 2026-12-09), so the model must be small enough to
run there, and a model that small can be trained there with PyTorch's MPS
backend.

- **Local first.** The training script picks its device in the order CUDA,
  MPS, CPU, so a move to a rented GPU later is a copy of the data and no
  change to the code.
- **What local costs.** One run at a time; memory shared with everything
  else open; a few operations fall back to the CPU on MPS; a recheck wants
  every core for 20 minutes.
- **Rent** (RunPod or the like) when one run takes longer than a night, for
  a sweep of settings run side by side, for a large pretrained encoder, or
  for the later detector trained on whole plates.

## Rules that apply

- **Licenses of the plates.** A weights file in a public repository is
  derived from the plates it was trained on. Train only on USGS plates or
  on state plates whose license is verified, as with anything else
  published (CLAUDE.md).
- **Licenses of the weights.** Some research weights are for non-commercial
  use only, and Backseat Geologist is a commercial app. Check before
  building on any.

## Not checked

- Whether the soduco weights can be downloaded, and under what license.
- How long a training run takes here. Somewhere between under an hour and
  a few hours is an estimate with no run behind it.
- What a rented GPU costs now. A single consumer-class GPU was well under
  a dollar an hour.
- That a tuned text spotter beats Tesseract on scans.
- The targets of a hundred sections of truth and a thousand sections of
  labels. Both are guesses.
