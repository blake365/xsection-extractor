"""What a born-digital plate fills that is no rock of its own, or that doesn't show.

A plate drawn in Illustrator fills more than its units: strokes turned to
outlines (dashes of a dip, contacts, a frame), the box behind a label that
keeps a pattern off it, and the crumbs a land surface leaves when it is cut
through a unit. Each came out as a body with a contact round it: SIM 3436 A
had 671, 648 of them ink, and SIM 3429 A had 51 boxes and scraps named for the
diabase whose label stood in one of them (Blake, 2026-12-31).

The file also keeps what the drawing covers: the beds under an intrusion, the
whole of a unit another was painted over. And it can fill one body in dozens of
pieces, one beside another. SIM 3400 A came out as 834 bodies, a fourteenth of
its rock named for what lies unseen beneath it (Blake, 2026-12-31). `visible`
leaves of each shape what is printed, `joined` makes one of such pieces.

All are asked when a placed section's rock is read, not where its land
surface is found, so they move no section.
"""

from collections import defaultdict

import numpy as np
import pymupdf
from shapely import contains, points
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
OVERLAP_PT2 = 0.05  # two shapes that share less than this only fail to meet exactly
SHOWS_PT = 0.15     # a remnant thinner than this is the edge of what covers it
PRINTED = 12        # of 255: a color is printed where the page comes this near it
TOUCH_PT = 0.2      # pieces this near one another touch
EDGE_PT = 1.0       # ... along this much of their edges at least
DARKER = 28         # of 255: a printed line against the rock on both its sides
OPEN_PT = 6.0       # an edge with this long a stretch and no line on it divides nothing. The gaps of a dashed line are 2 to 4 points
INKED = 0.2         # ... nor does a shorter one with less than this of it under a line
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


def _pixels(page, frame, scale: int, colorspace) -> tuple[np.ndarray, int, int]:
    """The page about the frame as printed, and the page's pixel at its top left."""
    clip = (pymupdf.Rect(frame) + (-4, -4, 4, 4)) & page.rect
    pm = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), clip=clip, colorspace=colorspace, alpha=False)
    px = np.frombuffer(pm.samples, np.uint8).reshape(pm.height, pm.stride)[:, :pm.width * pm.n]
    return px.reshape(pm.height, pm.width, pm.n).astype(int), pm.x, pm.y


def visible(fills: list, page, frame) -> tuple[list, list[int], int]:
    """Of each fill what the page shows, which of the fills given each one left is, and how many lost some of theirs.
    Where two lie over one another it is the one whose color is printed there, and where that doesn't tell them apart
    (a pattern over both, one color) the one painted last."""
    scale = 3
    px, ox, oy = _pixels(page, frame, scale, pymupdf.csRGB)
    shapes = [g if g.is_valid else g.buffer(0) for g, _ in fills]

    def printed(where, colours) -> list[float]:
        """The share of a place that is printed in each of two colors."""
        x0, y0, x1, y1 = where.bounds
        step = max(1 / scale, ((x1 - x0) * (y1 - y0) / 4000) ** 0.5)
        x, y = (v.ravel() for v in np.meshgrid(np.arange(x0 + step / 2, x1, step), np.arange(y0 + step / 2, y1, step)))
        inside = contains(where, points(x, y)) if len(x) else np.zeros(0, bool)
        if not inside.any():
            return [0.0, 0.0]
        seen = px[np.clip((y[inside] * scale - oy).astype(int), 0, px.shape[0] - 1),
                  np.clip((x[inside] * scale - ox).astype(int), 0, px.shape[1] - 1)]
        a, b = (np.abs(seen - np.array(c) * 255).max(axis=1) for c in colours)
        return [float(np.mean((a < b) & (a <= PRINTED))), float(np.mean((b < a) & (b <= PRINTED)))]

    tree = STRtree(shapes)
    covered = defaultdict(list)
    for i, g in enumerate(shapes):
        for j in sorted(int(j) for j in tree.query(g) if j > i):        # painted after it
            both = g.intersection(shapes[j])
            if both.area < OVERLAP_PT2:
                continue
            a, b = fills[i][1], fills[j][1]
            lower = upper = 0.0
            if a and b and not _near(a, b):
                lower, upper = printed(both, (a, b))
            covered[j if lower > upper else i].append(both)
    out, which = [], []
    for i, g in enumerate(shapes):
        if i in covered:
            left = [p for p in _polygons(g.difference(unary_union(covered[i]))) if thickness(p) > SHOWS_PT and p.area > OVERLAP_PT2]
            if not left:
                continue
            g = unary_union(left) if len(left) > 1 else left[0]
        out.append((g if i in covered else fills[i][0], fills[i][1]))
        which.append(i)
    return out, which, len(covered)


def joined(fills: list, names: list, page, frame, lines: list = ()) -> tuple[list, list[int]]:
    """Pieces of one color and one unit (`names`, for each fill) that meet where no line is printed, made one body: the fills
    left, and for each which of those given is the largest of its pieces. A fault or a contact between two beds of one
    unit is printed, and keeps them apart; so do `lines`, drawn there by a reviewer."""
    scale = 5
    px, ox, oy = _pixels(page, frame, scale, pymupdf.csGRAY)
    px = px[:, :, 0]
    shapes = [g for g, _ in fills]
    drawn = unary_union([x.buffer(EDGE_PT) for x in lines]) if lines else None

    def shade(at: np.ndarray) -> np.ndarray:
        return px[np.clip(np.round(at[:, 1] * scale - oy - 0.5).astype(int), 0, px.shape[0] - 1),
                  np.clip(np.round(at[:, 0] * scale - ox - 0.5).astype(int), 0, px.shape[1] - 1)]

    def divided(edges: list) -> bool:
        """Whether a line is printed along where two pieces meet."""
        under, bare = [], 0.0
        for e in edges:
            n = max(1, int(e.length / 0.4))
            along = (np.arange(n) + 0.5) / n * e.length
            at, before, after = (np.array([e.interpolate(min(e.length, max(0.0, v + d))).coords[0] for v in along]) for d in (0, -0.15, 0.15))
            way = after - before
            way /= np.maximum(np.hypot(*way.T), 1e-9)[:, None]
            across = np.stack([-way[:, 1], way[:, 0]], axis=1)
            on = np.min([shade(at + across * d) for d in np.arange(-1.0, 1.01, 0.2)], axis=0)
            beside = np.minimum(*(np.median([shade(at + across * d * side) for d in (1.6, 2.0, 2.4)], axis=0) for side in (1, -1)))
            line = on < beside - DARKER
            if drawn is not None:
                line |= contains(drawn, points(at))
            under.extend(line)
            run = 0
            for inked in line:
                run = 0 if inked else run + 1
                bare = max(bare, run * e.length / n)
        return bare < OPEN_PT and np.mean(under) >= INKED

    of = list(range(len(fills)))

    def first(i: int) -> int:
        while of[i] != i:
            of[i] = of[of[i]]
            i = of[i]
        return i

    tree = STRtree(shapes)
    for i, g in enumerate(shapes):
        for j in (int(j) for j in tree.query(g.buffer(TOUCH_PT)) if j > i):
            a, b = fills[i][1], fills[j][1]
            if names[i] != names[j] or not a or not b or not _near(a, b) or first(i) == first(j):
                continue
            meet = g.boundary.intersection(shapes[j].buffer(TOUCH_PT))
            edges = [e for e in getattr(meet, "geoms", [meet]) if e.geom_type == "LineString" and e.length > 0]
            if sum(e.length for e in edges) >= EDGE_PT and not divided(edges):
                of[first(i)] = first(j)
    bodies = defaultdict(list)
    for i in range(len(fills)):
        bodies[first(i)].append(i)
    out, largest = [], []
    close = TOUCH_PT / 2 + 0.02
    for members in bodies.values():
        big = max(members, key=lambda i: shapes[i].area)
        whole = shapes[big] if len(members) == 1 else \
            unary_union([shapes[i].buffer(close, join_style="mitre") for i in members]).buffer(-close, join_style="mitre")
        out.append((whole, fills[big][1]))
        largest.append(big)
    return out, largest
