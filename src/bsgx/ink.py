"""What a born-digital plate fills that is no rock of its own.

A plate drawn in Illustrator fills more than its units: strokes turned to
outlines (dashes of a dip, contacts, a frame), the box behind a label that
keeps a pattern off it, and the crumbs a land surface leaves when it is cut
through a unit. Each came out as a body with a contact round it: SIM 3436 A
had 671, 648 of them ink, and SIM 3429 A had 51 boxes and scraps named for the
diabase whose label stood in one of them (Blake, 2026-12-31).

`cleaned` is asked when a placed section's rock is read, not where its land
surface is found, so it moves no section.
"""

from collections import defaultdict

import pymupdf
from shapely.geometry import Point
from shapely.ops import unary_union
from shapely.strtree import STRtree

PEN_PT = 1.2        # a line on paper is no wider than this
CRUMB_PT = 0.6      # ... and what a cut leaves of a unit along its edge is thinner than this
DARK = 0.25         # black and what is printed for it, as in `section._vector_fills`
SAME = 0.02         # two colors a hair apart are one, as for a legend's swatch
LEGEND = 0.06       # ... and one this near a swatch (its three parts' differences together) is named for it by `units.attribute`: no ink
ON = 2 / 3          # so much of a bright ink lies on rock; a thin bed lies between others
BOX_SHARE = 0.05    # a label's box is no more than this of the body it stands in
BOX_CORNERS = 8     # ... and has straight sides: a block in a breccia has the breccia's color and a drawn, round outline
LETTERED = 0.2      # ... or is this much covered by what is printed in it: boxes of 37% and up, bodies with their label in them 8% and less
MARK_PT2 = 8.0      # a round one no larger than this is a pattern's pebble
UPRIGHT = 0.93      # a box fills this much of the upright rectangle about it
LOG_WIDE_PT = 40.0  # a drill log is no wider than this on paper
LOG_SIDE_PT = 0.6   # the boxes of one stand so exactly over one another
LOG_GAP_PT = 1.5    # ... and so close
LOG_SAME_PT = 0.15  # a section's logs are as wide as each other within this
LOGS = 8            # places with boxes so alike that they are logs though none shows two colors


def thickness(g) -> float:
    """How wide a shape is on paper, taken as a band: twice its area by its outline's length."""
    return 2 * g.area / max(g.length, 1e-9)


def _near(a, b) -> bool:
    return max(abs(x - y) for x, y in zip(a, b)) < SAME


def _straight(g) -> bool:
    return not g.interiors and len(g.simplify(0.15).exterior.coords) - 1 <= BOX_CORNERS


def _letters(page, frame) -> list[tuple]:
    """Each printed letter in the frame: its middle, and about how much paper it covers."""
    out = []
    for b in page.get_text("rawdict", clip=pymupdf.Rect(frame))["blocks"]:
        for line in b.get("lines", []):
            for s in line["spans"]:
                for ch in s["chars"]:
                    if ch["c"].strip():
                        x0, y0, x1, y1 = ch["bbox"]
                        out.append((Point((x0 + x1) / 2, (y0 + y1) / 2), 0.4 * s["size"] ** 2))
    return out


def _polygons(geom) -> list:
    return [g for g in getattr(geom, "geoms", [geom]) if g.geom_type == "Polygon" and not g.is_empty]


def _logs(parts: list, legend_colours: list) -> set[int]:
    """The drill logs drawn over a section: boxes of one width stacked
    upright, each for what a hole went through, in colors of their own. All of a
    section's logs are drawn equally wide, which beds cut by upright faults are
    not (I-2766 B, SIM 2900 A), and those have the legend's colors. The boxes behind
    a section's labels can be as alike (OF 99-34), and go too: they are no rock either."""
    boxes = {}
    for n, (_, g, _) in enumerate(parts):
        x0, y0, x1, y1 = g.bounds
        if 0.5 < x1 - x0 < LOG_WIDE_PT and y1 - y0 > 0.2 and g.area > UPRIGHT * (x1 - x0) * (y1 - y0):
            boxes[n] = (x0, y0, x1, y1)
    foreign = {n for n in boxes if not any(sum(abs(x - y) for x, y in zip(parts[n][2], c)) < LEGEND for c in legend_colours)}
    stacks: list[list[int]] = []
    for n in sorted(boxes, key=lambda n: (boxes[n][1], boxes[n][0])):       # from the top down
        b = boxes[n]
        on = next((s for s in stacks if abs(boxes[s[0]][0] - b[0]) < LOG_SIDE_PT and abs(boxes[s[0]][2] - b[2]) < LOG_SIDE_PT and
                   b[1] - max(boxes[m][3] for m in s) < LOG_GAP_PT), None)
        stacks.append([n]) if on is None else on.append(n)
    width = {n: b[2] - b[0] for n, b in boxes.items()}
    gone: set[int] = set()
    for n in foreign:       # each width the section has boxes of
        if n in gone:
            continue
        same = [m for m in boxes if abs(width[m] - width[n]) < LOG_SAME_PT]
        of = [s for s in stacks if s[0] in same]
        tall = [s for s in of if len({parts[m][2] for m in s}) > 1 and max(boxes[m][3] for m in s) - boxes[s[0]][1] > 1.2 * width[n]]
        if sum(m in foreign for m in same) < ON * len(same) or (len(tall) < 2 and len(of) < LOGS):
            continue
        gone |= {m for s in of for m in s if any(k in foreign for k in s)}
    return gone


def cleaned(fills: list, legend_colours: list, page=None, frame=None) -> tuple[list, dict, list[int]]:
    """`fills` (shape in page points, color) without what is no body of rock, how many shapes went as what, and which of
    the fills given each one left is:

    - `logs`: the drill logs drawn over it (`_logs`);
    - `ink`: a color near none of the legend's, with nothing on the section
      wider than a pen line, that is dark or lies mostly on rock. A thin bed in a color of its own lies between others, and stays;
    - `boxes`: a straight-sided shape, or one as small as a pattern's mark, on a body at least twenty times its size and
      of its own color, or one full of printed letters (`page` and `frame` say where to look): it adds nothing to it;
    - `crumbs`: thinner than a line, against a real body of its own color. It is joined to it."""
    parts = [(k, g, c) for k, (geom, c) in enumerate(fills) for g in _polygons(geom)]
    as_it_was = fills, {}, list(range(len(fills)))
    if not parts:
        return as_it_was
    tree = STRtree([g for _, g, _ in parts])
    thick = [thickness(g) for _, g, _ in parts]
    colours: list[tuple] = []
    of = []
    for _, _, c in parts:
        i = next((i for i, o in enumerate(colours) if _near(o, c)), None)
        if i is None:
            i = len(colours)
            colours.append(c)
        of.append(i)
    members = defaultdict(list)
    for n, i in enumerate(of):
        members[i].append(n)

    def on(n: int, same: bool) -> bool:
        """Whether part n lies on a larger one, of its color or of another."""
        g = parts[n][1]
        most = BOX_SHARE if same else 0.25
        return any(m != n and (of[m] == of[n]) == same and g.area <= most * parts[m][1].area and
                   parts[m][1].intersection(g).area > 0.9 * g.area for m in tree.query(g))

    printed = None

    def lettered(g) -> bool:
        nonlocal printed
        if page is None:
            return False
        if printed is None:
            printed = _letters(page, frame)
        return sum(area for pt, area in printed if g.contains(pt)) >= LETTERED * g.area

    gone: dict[int, str] = {n: "logs" for n in _logs(parts, legend_colours)}
    for i, ns in members.items():
        ns = [n for n in ns if n not in gone]
        if not ns or any(sum(abs(x - y) for x, y in zip(colours[i], c)) < LEGEND for c in legend_colours) or max(thick[n] for n in ns) > PEN_PT:
            continue
        if max(colours[i]) < DARK or sum(on(n, False) for n in ns) >= ON * len(ns):
            gone.update((n, "ink") for n in ns)
    joins = defaultdict(list)
    for n, (_, g, _) in enumerate(parts):
        if n in gone:
            continue
        if on(n, True) and (thick[n] < CRUMB_PT or g.area < MARK_PT2 or _straight(g) or lettered(g)):
            gone[n] = "boxes"
        elif thick[n] < CRUMB_PT:
            near = [m for m in tree.query(g.buffer(CRUMB_PT)) if m != n and of[m] == of[n] and m not in gone and
                    thick[m] > PEN_PT and parts[m][1].area > 4 * g.area and parts[m][1].distance(g) < CRUMB_PT / 2]
            if near:
                gone[n] = "crumbs"
                joins[min(near, key=lambda m: parts[m][1].distance(g))].append(g)
    if not gone:
        return as_it_was
    kept = defaultdict(list)
    for n, (k, g, _) in enumerate(parts):
        if n in gone:
            continue
        if n in joins:      # only what makes one shape with it: a hair's gap is left out rather than bridged
            whole = _polygons(unary_union([g, *joins[n]]))
            g = max(whole, key=lambda p: p.area)
        kept[k].append(g)
    touched = {parts[n][0] for n in gone} | {parts[n][0] for n in joins}
    out = [(fills[k][0] if k not in touched else unary_union(gs) if len(gs) > 1 else gs[0], fills[k][1]) for k, gs in sorted(kept.items())]
    counts: dict[str, int] = defaultdict(int)
    for what in gone.values():
        counts[what] += 1
    return out, dict(counts), sorted(kept)
