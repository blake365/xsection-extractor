# Unit names

Why units go without a name, or get a wrong one. Looked at on 2026-12-24: every section that lies in the right place and is held at review by its geology (356, on 216 maps),
and 60 passes picked at random, for whether their names are right. A dated look, not a live count. `sources/unit_names.json` has each section, with its cause and a sentence of why.
`FAILED_SECTIONS.md` and `NO_LINES.md` are the same for sections that are not in place.

**Since then** (2026-12-25): the vision model traces and names the bodies (`src/bsgx/bodies.py`), and of the sections in the right place **99 are held by their geology, where 356 were**. On the forty sections below, the check now has 90% of the area under its own unit and 5% under a
wrong one. What follows is how things stood before that.

## What was found

1. **Half of what is held is held by its polygons, not its names** (177 of 356): units cut in pieces by their own pattern, two units read as one, blank paper taken for rock.
2. **The names we do give are often wrong.** 168 of the 356 have a wrong name on over 5% of their area, 42 on over a quarter.
3. **Passes too: 24 of the 60 have a wrong name on over 5% of their area, 18 on over 10%, 6 on over a quarter** (10% of the area on average). A pass says how much is named
   and that no color speaks against it, not that the names were checked. With 60 looked at, the true share over 5% is somewhere between 28 and 53%.

## Asking the model: a test (2026-12-24)

Blake: "lets run that test". The pipeline reads labels, finds which polygon each one belongs to, and carries names on by color. Instead, the vision model it already uses was shown each drawing with our polygons
outlined and numbered, and asked what unit each number is.

**Forty sections**, one to a map: 26 of the 356 reviews, spread over the causes below, and 14 of the 60 passes; 729 areas, each 0.4% of its section or more. The right names were worked out by eye before
either way's names were looked at. Shares are of the area, each section counting the same.

| | right (blank paper left unnamed too) | wrong | unnamed |
| --- | ---: | ---: | ---: |
| Our names now | 59% | 18% | 23% |
| The model's | 92% | 8% | 0% |
| The model's where it is sure (0.85), or ours say the same | 87% | 2% | 12% |

- **No section came out worse**, 29 came out better. Resampling the forty, the model is right on 21 to 38 points more of the area.
- **Its confidence can be used.** Where it says 0.95 or more (56% of the area) it was right every time; from 0.85, 95%; below that, about half.
- **Where both give the same name (58% of the area) it is right 98% of the time.** Where they differ (13%), the model is right on 78% and we are on 1%.
- **Every kind gains**: scans 60% to 88%, vector plates 76% to over 99%, folio strips 52% to 94%, the 14 passes 85% to 97%.
- **Sections 75% named and with no wrong names on over 5%**: 10 of the 40 now, 31 with the third row's names.
- It reads **units our legend lacks**: 9% of the area, on 12 sections, is named right with a symbol the legend doesn't have.
- **Asked again** past the cache, 12 sections came back the same but for three areas; the one of any size was an answer it had put at 0.35.
- **What it costs**: 4 pictures a section, 9 minutes for the forty. The 2,163 sections with a line would take about 8 hours, once; a polygon that changes shape asks its picture again.

**Where it fails.** A polygon over a dozen units (OF-59-90 E, where one such is 77% of the section and no single name is right); a groundwater section whose units are not in the legend read for the map (PP 1424-A D); a unit named
only in words beside one with a symbol and the same color (PP 465 G). It cannot mend polygons: 10% of the area is in ones that hold a second unit on a fifth or more. It says so for 59 of those 102, and for 57 that don't.

**How far to trust it.** The sample leans to sections with trouble, so our 59% is not the share for the collection; the 14 passes were half chosen for having wrong names. The right names were worked out by helper agents
with close-ups and the printed legends; 80 areas done again without looking agreed on 74, the other six small or half blank paper, and the largest disagreements were looked at one by one and stand. But the eye and the
model tested are both Claude: a mistake both make would not show here. A few sections checked by a person would settle that.

**Proposed**: make it the naming step. Take its name where it is sure or ours agree, leave the rest unnamed, and hold a section at review where it contradicts a name we are keeping. That is also the check on names
before a pass asked about below, and takes the place of steps 2 to 4 there and part of 6. Still needed: NaN legend colors, a name from the printed legend for each symbol it adds, reading to the drawing's foot, blank paper and
contacts. For Blake to decide; nothing is built.

**Later that day**: asked to trace the bodies itself, never seeing our polygons, the model puts 90% of the same area under its own unit, and does best where our polygons are wrong to begin with. On vector plates naming our
polygons stays better (99% to 92%). [`VECTORIZING.md`](VECTORIZING.md), "The vision model traces the bodies".

## What stops the names

| Cause | Sections | Maps | Main cause or another | Enough by itself |
|---|---|---|---|---|
| **The polygons** | **177** | **113** | | **140** |
| Two units or more read as one: a contact dashed, faint, or ending in mid-air (`not_divided`) | 66 | 42 | 149 | 56 |
| A unit cut in patches by its own pattern; those with no label have no name (`pattern_cut`) | 45 | 29 | 101 | 42 |
| Blank paper taken for rock, or joined with it (`blank_joined`) | 34 | 28 | 69 | 17 |
| Part of the drawing not read, most often below a height tick above its foot (`cut_off`) | 23 | 22 | 68 | 17 |
| The same without a pattern: sea-level lines, drill holes, a stipple tone (`tint_cut`) | 9 | 5 | 29 | 8 |
| **The names** | **158** | **108** | | **129** |
| The symbol is printed and our legend lacks it (`legend_short`) | 45 | 30 | 79 | 42 |
| The symbol is printed, our legend has it, and it was not used (`label_unused`) | 42 | 29 | 102 | 37 |
| Our legend is garbled, nearly empty or without colors (`legend_bad`) | 19 | 11 | 51 | 13 |
| Nothing is printed: only color or pattern says what it is (`no_label`) | 16 | 13 | 54 | 11 |
| The label went to a neighbor (`label_astray`) | 15 | 13 | 70 | 12 |
| Units named in words, not symbols (`in_words`) | 14 | 11 | 25 | 9 |
| The symbol was misread (`symbol_misread`) | 7 | 6 | 23 | 5 |
| **Nothing much wrong** | **21** | **17** | | **16** |
| Read right, and held by a rule of ours (`rule`), mostly a thin bed's leader label inside a body counted against it | 15 | 12 | 29 | 15 |
| The map leaves it unnamed (`author`) | 6 | 5 | 28 | 1 |

"Enough by itself": with that one thing right the section would pass 75% named. Half of those (151 of 285) are also free of wrong names over 5%.

## What makes names wrong

On the 24 passes: one polygon over two units (13), a neighbor's or a thin bed's label (6), a unit our legend lacks (3), others (2). A missing unit does the most harm where it happens:

- I-2670 O: Ꞓms is not in our legend, and the body it is printed in is named Ozal. With Ꞓmf and Ozl, named so too, that is 63% of the section.
- Bulletin 1063-H A: "Minnelusa Formation" is printed in words on a purple band, which we name Kflss, a Cretaceous unit, for its color. It lies under Permian rock.
- SIM-2979 A: Og takes the name of the thin Ojc over it, and Ꞓb that of the thin Ꞓl under it.

## Seen on the way

- **23 maps have a legend color that is not a number** (NaN; found since: a swatch of one plain color, `OPEN_ISSUES.md`, 4), some of them for every unit. A comparison with it is never true and a sort with it has no
  order, so it can stop color from naming anything on the map. It is not valid JSON either.
- **One symbol written two ways**: Tr in the legend and TR on the drawing (PP 322), pꞒS for pꞒs; the Cambrian C lost from a vector plate's text (SIM-2814).
- **A label whose ink touches the ground**: the polygon goes round it, or the letters are cut out as a scrap that takes the name.

## What to do, in the order proposed

1. **Leave out legend colors that are not numbers** (23 maps). Small.
2. **Ask the legend for what the drawing prints.** A symbol or a name in words printed on the drawing and missing from our list is looked for on the printed legend again (`legend_short`, `legend_bad`,
   `in_words`: 78 sections, and three of the six worst passes). Until it is found, its body gets no other name.
3. **Use the labels that are printed** (`label_unused`, `symbol_misread`: 49): first find for each whether the label was not read, or read and turned down.
4. **A leader's label names what its line points to** (`label_astray` and `rule`: 30, and a quarter of the wrong names in passes).
5. **Read to the foot of the drawing** (`cut_off`: 23), not to the lowest tick.
6. **Join a unit's patches** (`pattern_cut`, `tint_cut`: 54): touching pieces of one color with no contact between them. Taking the name of the one touching unit of the same color would bring 54 of the 315 sections short of names past 75%.
7. **Blank paper** (34) and **contacts not followed** (66): the hardest, and what `VECTORIZING.md` is about.

And **a check on names before a pass**: a body whose printed label says otherwise, a symbol printed that our legend lacks, or a unit younger than the one over it with no fault between, should hold a
section at review. It would take passes away. How many is to be measured first.

## How it was done, and how far to trust it

- Each section was drawn as printed and with our polygons over it, what is unnamed marked, over the legend as we read it. Six helper agents sorted 59 or 60 each on one written guide; two more looked at the passes. No code and no record was changed.
- Twelve of the 356 were judged again without seeing the answers: nine had the same cause, two had it as the second, one differed. Three of the worst passes were looked at again and stand.
- The shares of wrong area are by eye. Polygons already held for other units' labels in them were mostly not counted as wrong. 310 of the 356 were marked sure, 46 fairly sure.
