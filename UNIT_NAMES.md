# Unit names

Why units go without a name, or get a wrong one. Looked at on 2026-12-24: every section that lies in the right place and is held at review by its geology (356, on 216 maps),
and 60 passes picked at random, for whether their names are right. A dated look, not a live count. `sources/unit_names.json` has each section, with its cause and a sentence of why.
`FAILED_SECTIONS.md` and `NO_LINES.md` are the same for sections that are not in place.

## What was found

1. **Half of what is held is held by its polygons, not its names** (177 of 356): units cut in pieces by their own pattern, two units read as one, blank paper taken for rock.
2. **The names we do give are often wrong.** 168 of the 356 have a wrong name on over 5% of their area, 42 on over a quarter.
3. **Passes too: 24 of the 60 have a wrong name on over 5% of their area, 18 on over 10%, 6 on over a quarter** (10% of the area on average). A pass says how much is named
   and that no color speaks against it, not that the names were checked. With 60 looked at, the true share over 5% is somewhere between 28 and 53%.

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

- **23 maps have a legend color that is not a number** (NaN, where a swatch had no pixels to read), some of them for every unit. A comparison with it is never true and a sort with it has no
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
