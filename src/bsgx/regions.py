"""Unit polygons for sections that aren't vector fills: scans, line drawings,
patterned plates.

Inside the section body (below the land surface, above the section's base,
between its end lines), the shapes come from what is drawn: dark strokes and
changes of color bound basins, and every other pixel (a line, a letter, a
pattern mark) goes to the nearest basin, so the body is fully partitioned.
Color then only decides which basins are one unit: touching basins of one
color are joined, so a unit cut by a drill hole or a fault is whole again.
Nothing is blurred. VECTORIZING.md has the benchmark this is scored on
(`tools/polygon_benchmark.py`); `segment_image_colour` is the method it
replaced, kept as that benchmark's baseline.
"""

import collections
import heapq
import re

import cv2
import numpy as np
import pymupdf
from scipy import ndimage
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon

from . import brokenlines
from .raster import brightness, near_grey, render

DPI = 200
TEXT_MAX_IN = 0.2            # a word taller than this in a section is linework read as text (labels are ~0.1 in)
MIN_REGION_IN2 = 0.003       # a region smaller than this joins the neighbor most like it
SAME_UNIT = 7.0              # two regions whose colors are this close (OpenCV Lab units) are one unit
THIN_SEED_PX = 12            # quiet pixels a thin bed needs to start a basin (at 200 dpi)
LINE_IN = 0.03               # a basin no wider than this, and darker than what it lies between, is a drawn line
DRAWN_DARK = 20.0            # a pixel this much darker than its surroundings (Lab L, black-hat) is on a drawn line
LINED_SHARE = 0.5            # the share of the edge between two basins that runs on a drawn line, for a contact
BLANK_L, BLANK_CHROMA = 60.0, 12.0    # OpenCV Lab: a basin above this dark and this gray has no color of its own
LINE_DRAWING = 0.9           # the share of a body without color that makes it a line drawing
SHEET_DELTA_E = 8.0          # CIELAB: ... with the sheet's own color taken off, where this share of what has no line on it is this near it
SHEET_SHARE = 0.7
LINE_DRAWING_MIN_IN2 = 0.01  # on one, a region smaller than this is a pattern's cell and joins a neighbor
PAPER_L = 200.0              # OpenCV Lab: a colorless region this light is paper
UNDRAWN_INK = 0.04           # ink in a region of paper under which nothing is drawn in it (a line crossing it, its edges; a pattern is 0.10 or more)
UNDRAWN_TOP = 0.05           # ... and the share of its width along which it may touch the land surface
UNDRAWN_INK_COLOURED = 0.06  # ... on a colored section, in the color of its sheet: its edges, fringed by the tints above, are more of it
UNDRAWN_INK_BARE = 0.10      # ... and with nothing printed in it that says it is rock (`below_drawing`)
UNDER_DRAWN = 0.5            # sheet that comes up to the land surface, with this much of it under what is drawn, is not the unit lettered over it
CROPS_OUT = 0.15             # ... unless it does so along this much of the section in one stretch (I-1999 B's Tda, a mountain of it: 0.23; the
                             # gaps between drawn covers in I-680 B and Bulletin 1147-F C and D: 0.06 to 0.09)
BARE_LABEL_IN = 0.15         # a label in it no further than this from a drawn region is that region's, on a leader or crowded out
PAPER_DELTA_E = 5.0          # CIELAB: a region this near the color of the blank sheet above its section is paper
SKY_GAP_IN = 0.08            # that sheet is looked at from this far above the land surface (its line, thin deposits)
SKY_BIN = 6                  # ... for its commonest color, in steps of this much (OpenCV Lab)
SKY_MIN_IN2 = 0.05           # ... where there is this much of it
TEXTURE_IN = 0.12            # the window a pattern's texture is measured over
TEXTURED = 0.12              # ink in that window for a place to have a pattern
PATTERN_CELL_IN2 = 0.02      # a region this small on a line drawing can be a pattern's cell
PATTERN_MIN_IN2 = 0.04       # the least region of a patterned drawing read by texture (texture_regions)
TEXTURE_CLASSES = 10         # textures told apart on one drawing
COLOUR_MIN_REGION_IN2 = 0.012   # the replaced method's: smaller connected pieces are absorbed by neighbors
MERGE_DELTA_E = 12.0            # the replaced method's: color clusters closer than this are one color


def _body_mask(h: int, w: int, frame: pymupdf.Rect, s: float, surface_pt: list, x_range: tuple,
               y_bottom: float) -> np.ndarray:
    surf = np.array(surface_pt, dtype=float)
    cols = np.arange(w)
    x_pt = frame.x0 + (cols + 0.5) / s
    top_pt = np.interp(x_pt, surf[:, 0], surf[:, 1], left=np.nan, right=np.nan)
    rows = np.arange(h)[:, None]
    top_px = (top_pt - frame.y0) * s
    bottom_px = (y_bottom - frame.y0) * s
    inside_x = (x_pt >= x_range[0]) & (x_pt <= x_range[1]) & ~np.isnan(top_pt)
    return (rows > top_px[None, :] + 1) & (rows < bottom_px - 1) & inside_x[None, :]


THIN_IN = 0.035              # mean width under which an enclosed region is a form line, not a unit


def _absorb_thin(labels: np.ndarray, dpi: int) -> np.ndarray:
    """Thin regions lying inside one other region join it.

    Form lines drawn in a darker shade of their unit (foliation in a gneiss,
    bedding in a fold) each come out as a region: USGS I-2088 A was 171
    polygons, most of them slivers in one brown gneiss. A thin real unit lies
    between two different units, and stays; a dike wider than the limit stays."""
    out = labels.copy()
    box = np.ones((3, 3), bool)
    for _pass in range(3):
        changed = False
        slices = ndimage.find_objects(out)
        order = sorted((i for i, sl in enumerate(slices, start=1) if sl is not None),
                       key=lambda i: (slices[i - 1][0].stop - slices[i - 1][0].start) * (slices[i - 1][1].stop - slices[i - 1][1].start))
        for rid in order:
            sl = slices[rid - 1]
            pad = (slice(max(0, sl[0].start - 3), sl[0].stop + 3), slice(max(0, sl[1].start - 3), sl[1].stop + 3))
            mask = out[pad] == rid
            area = int(mask.sum())
            if area == 0:
                continue
            edge = mask & ~ndimage.binary_erosion(mask, structure=box, border_value=0)
            if 2.0 * area / max(1, int(edge.sum())) >= THIN_IN * dpi:
                continue
            ring = out[pad][ndimage.binary_dilation(mask, structure=box, iterations=2) & ~mask]
            ring = ring[ring > 0]
            if len(ring) == 0:
                continue
            ids, counts = np.unique(ring, return_counts=True)
            if counts.max() >= 0.7 * len(ring):
                out[pad][mask] = ids[counts.argmax()]
                changed = True
        if not changed:
            break
    return out


def _paper(img: np.ndarray, frame: pymupdf.Rect, s: float, surface_pt: list, x_range: tuple) -> np.ndarray | None:
    """The color of the sheet a section is printed on (rgb, 0 to 1): the
    commonest color of the picture above its land surface. Scanned sheets are
    cream, tan or green (Bulletin 1147-F), not white. The commonest and not
    the median, since a frame can hold the map or another drawing above the
    land (PP 349-C R) and the sheet is one color where they are many. None
    where the frame shows too little above the land."""
    surf = np.array(surface_pt, dtype=float)
    h, w = img.shape[:2]
    x_pt = frame.x0 + (np.arange(w) + 0.5) / s
    top_px = (np.interp(x_pt, surf[:, 0], surf[:, 1], left=np.nan, right=np.nan) - frame.y0) * s
    top_px[(x_pt < x_range[0]) | (x_pt > x_range[1])] = np.nan
    sky = np.arange(h)[:, None] < top_px[None, :] - SKY_GAP_IN * 72 * s
    if sky.sum() < SKY_MIN_IN2 * (72 * s) ** 2:
        return None
    px = img[sky]
    lab = cv2.cvtColor(px[None], cv2.COLOR_RGB2LAB)[0].astype(np.int32)
    n = 256 // SKY_BIN + 2
    count = np.bincount(np.ravel_multi_index((lab // SKY_BIN).T, (n, n, n)), minlength=n ** 3).reshape(n, n, n)
    # a color on the edge of a step is spread over two: each step is counted with those beside it
    top = np.unravel_index(int(np.argmax(ndimage.uniform_filter(count.astype(np.float64), 3, mode="constant"))), count.shape)
    near = (np.abs(lab // SKY_BIN - np.array(top)) <= 1).all(axis=1)
    return np.median(px[near], axis=0) / 255.0


def _text_mask(h: int, w: int, frame: pymupdf.Rect, s: float, words: list) -> np.ndarray:
    """Where the words stand, in the pixels of a frame drawn at s to the point."""
    text = np.zeros((h, w), dtype=bool)
    for wd in words:  # text is neither linework nor a unit: its pixels go to the region around it
        if wd[2] < frame.x0 or wd[0] > frame.x1 or wd[3] < frame.y0 or wd[1] > frame.y1:
            continue
        if wd[3] - wd[1] > TEXT_MAX_IN * 72:
            # Tesseract reading linework as a word: no type in a section is
            # this tall, and masked it hid OF-94-591 A's contacts under a box
            # 2 by 0.9 in ("Pe"), which made half the section one region
            continue
        c0, c1 = int((wd[0] - frame.x0) * s) - 2, int((wd[2] - frame.x0) * s) + 3
        r0, r1 = int((wd[1] - frame.y0) * s) - 2, int((wd[3] - frame.y0) * s) + 3
        text[max(0, r0):r1, max(0, c0):c1] = True
    return text


def segment(page: pymupdf.Page, sec: dict, words: list, y_bottom: float, patterned: bool = False,
            close: bool = False) -> list[dict]:
    """Regions of one section: shapely polygon (page points), median color, cluster."""
    frame = pymupdf.Rect(sec["frame_pt"])
    img = render(page, DPI, clip=frame)
    h, w = img.shape[:2]
    s = DPI / 72.0
    body = _body_mask(h, w, frame, s, sec["surface_pt"], tuple(sec["extent_x_pt"]), y_bottom)
    text = _text_mask(h, w, frame, s, words)
    return segment_image(img, body, text, lambda x, y: (frame.x0 + x / s, frame.y0 + y / s), s * s,
                         absorb_thin=True, patterned=patterned, close=close,
                         paper=_paper(img, frame, s, sec["surface_pt"], tuple(sec["extent_x_pt"])))


def _touching(labels: np.ndarray) -> np.ndarray:
    """Pairs of different regions that share an edge, each once."""
    pairs = np.concatenate([
        np.stack([labels[:, :-1].ravel(), labels[:, 1:].ravel()], axis=1),
        np.stack([labels[:-1, :].ravel(), labels[1:, :].ravel()], axis=1)])
    pairs = pairs[(pairs[:, 0] != pairs[:, 1]) & (pairs.min(axis=1) > 0)]
    pairs.sort(axis=1)
    return np.unique(pairs, axis=0)


def _colours(labels: np.ndarray, lab: np.ndarray, quiet: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Each region's mean color over its quiet pixels (all of them if it has
    none), how many those are, and its area."""
    n = int(labels.max())
    flat = labels.ravel()
    area = np.bincount(flat, minlength=n + 1).astype(np.float64)
    out = []
    for sel in (quiet.ravel(), np.ones(flat.shape, dtype=bool)):
        cnt = np.bincount(flat[sel], minlength=n + 1).astype(np.float64)
        col = np.stack([np.bincount(flat[sel], weights=lab[..., c].ravel()[sel], minlength=n + 1)
                        for c in range(3)], axis=1) / np.maximum(cnt, 1)[:, None]
        out.append((cnt, col))
    (nq, cq), (_, call) = out
    return np.where(nq[:, None] > 0, cq, call), np.maximum(nq, 1), area


def _relabel(labels: np.ndarray, parent: np.ndarray) -> np.ndarray:
    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    roots = np.array([root(i) for i in range(len(parent))])
    roots[0] = 0
    _, dense = np.unique(roots, return_inverse=True)
    return dense[labels].astype(np.int32)


def _off_sheet(lab: np.ndarray, paper: np.ndarray | None) -> np.ndarray:
    """OpenCV's Lab with its colors told from the sheet's own (`paper`): paper
    and what is printed on it in black have none, on a cream or tan sheet too.
    Differences between colors are as they were."""
    if paper is None:
        return lab
    out = lab.copy()
    out[..., 1:] -= _lab(paper)[1:].astype(np.float32)
    return out


def _line_drawing(lab: np.ndarray, body: np.ndarray, quiet: np.ndarray, paper: np.ndarray | None,
                  loosely: bool = False) -> bool:
    """Whether a section is a line drawing, whose contacts are all there is
    between its units.

    It is where nearly all of its body, leaving out what is near black, is
    without color. Color, not lightness: a scanned patterned drawing's ink
    blurs its body gray (0.76 to 0.94 of it light, 1.00 of it colorless).
    The benchmark's colored sections are 0.79 colorless or less (MS-38 B,
    its basement gray), their line-drawing and patterned versions 1.00.

    It is also where nearly all of its body is without color once the
    sheet's is taken off, and most of what has no line on it (`quiet`) is the
    color of the sheet: OF-83-725's sheets are cream, which counted as
    color, and its sections were joined across every contact into one
    region. It takes both. By how little color is left alone, PP 465 J's and
    Bulletin 863 C's pale tints pass for paper, and their ruling cut them
    into 1,543 and 183 pieces; by nearness to the sheet alone, a colored
    section with much blank sheet in it does (I-330 A and B, cut from 75
    pieces into 374 and from 36 into 234). `loosely` goes by the first all
    the same, for a section its labels show undivided (check.py)."""
    m = body & (lab[..., 0] > BLANK_L)
    if not m.any():
        return False

    def colourless(x):
        return float((np.hypot(x[..., 1] - 128.0, x[..., 2] - 128.0) < BLANK_CHROMA)[m].mean()) >= LINE_DRAWING

    if colourless(lab):
        return True
    if paper is None or not colourless(_off_sheet(lab, paper)):
        return False
    if loosely:
        return True
    flat = m & quiet
    near = np.linalg.norm(lab[flat] / (2.55, 1.0, 1.0) - (0.0, 128.0, 128.0) - _lab(paper), axis=1) < SHEET_DELTA_E
    return len(near) > 0 and float(near.mean()) >= SHEET_SHARE


def _blank(colour: np.ndarray) -> np.ndarray:
    """Which regions have no color of their own: paper, a gray fill, or a
    pattern's cell blurred gray on a scan."""
    return (colour[:, 0] > BLANK_L) & (np.hypot(colour[:, 1] - 128.0, colour[:, 2] - 128.0) < BLANK_CHROMA)


def _textures(ink: np.ndarray, body: np.ndarray, dpi: int) -> np.ndarray:
    """Each pixel's texture over a window TEXTURE_IN wide: the share of ink,
    and the shares of it in horizontal, vertical and both diagonal strokes
    (an opening with a line 0.035 in long keeps a stroke, not a dot). Stipple
    is ink with no strokes, ruling ink in one direction, brick horizontal
    with a little vertical, crosses both diagonals."""
    n = max(5, int(round(0.035 * dpi)) | 1)
    lines = [np.ones((1, n), np.uint8), np.ones((n, 1), np.uint8), np.eye(n, dtype=np.uint8),
             np.fliplr(np.eye(n, dtype=np.uint8))]
    u8 = ink.astype(np.uint8)
    k = max(3, int(round(TEXTURE_IN * dpi)) | 1)
    area = cv2.boxFilter(body.astype(np.float32), -1, (k, k), normalize=True) + 1e-6
    out = [cv2.boxFilter(u8.astype(np.float32), -1, (k, k), normalize=True) / area]
    for se in lines:
        stroke = cv2.morphologyEx(u8, cv2.MORPH_OPEN, se).astype(np.float32)
        out.append(cv2.boxFilter(stroke, -1, (k, k), normalize=True) / area)
    return np.stack(out, axis=-1)


def _texture_classes(tex: np.ndarray, body: np.ndarray, dpi: int) -> np.ndarray:
    """Each body pixel's texture class (-1 outside): its texture (`_textures`:
    the amount of ink, as a log, and the share in each stroke direction)
    clustered into TEXTURE_CLASSES, then each pixel given the class most of
    its neighbors have. Seeded, so a map reads the same on every run."""
    tot = tex[..., 0]
    x = np.concatenate([np.log(tot + 0.02)[..., None] * 1.5, tex[..., 1:] / (tot[..., None] + 0.02)], axis=-1)
    ys, xs = np.nonzero(body)
    take = np.random.default_rng(0).choice(len(ys), min(40_000, len(ys)), replace=False)
    cv2.setRNGSeed(0)
    k = int(min(TEXTURE_CLASSES, len(take)))
    _, _, centres = cv2.kmeans(x[ys[take], xs[take]].astype(np.float32), k, None,
                               (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.01), 3,
                               cv2.KMEANS_PP_CENTERS)
    px = x[ys, xs]
    near = np.argmin(np.stack([((px - c) ** 2).sum(-1) for c in centres], axis=1), axis=1)
    raw = np.full(body.shape, -1, np.int32)
    raw[ys, xs] = near
    w = max(3, int(round(TEXTURE_IN * dpi / 2)) | 1)
    votes = np.stack([cv2.boxFilter((raw == c).astype(np.float32), -1, (w, w)) for c in range(k)], axis=-1)
    return np.where(body, votes.argmax(-1), -1).astype(np.int32)


def texture_regions(ink: np.ndarray, body: np.ndarray, dpi: int) -> np.ndarray:
    """The regions of a patterned drawing by texture alone: each pixel's
    texture class (`_texture_classes`), connected areas of one class, and
    pieces under PATTERN_MIN_IN2 given to the nearest larger one. Drawn lines
    are not followed: on a patterned drawing they bound every cell, and a
    unit's edge is where its pattern changes, and its depth where its
    patterns stop. 0.57 recovered on the
    benchmark's patterned drawings and 0.62 scanned, purity 89%, against 0.36
    and 0.30 by the drawn lines; small units are lost. Used only where a
    decision model has said the section is patterned (classify.py): on a
    plain drawing the contacts would be the texture."""
    tex = _textures(ink, body, dpi)
    # A patterned drawing is drawn where its patterns are: under the lowest of
    # them in a column is paper, below a drawing that stops short of its base
    # (OF-90-25 B: 42% of it a region of that paper, named by a label printed
    # in the band above). A column with no pattern in it keeps its depth.
    # The base line and lines drawn along it are not a pattern: the lowest
    # tenth of an inch of each column isn't looked at (1142-F D's base was
    # the lowest "pattern" of every column), and a column patterned to within
    # 0.15 in of its base keeps its depth.
    h = body.shape[0]
    rows = np.arange(h)[:, None]
    base = np.where(body.any(axis=0), h - 1 - np.argmax(body[::-1], axis=0), -1)
    patt = (tex[..., 0] >= TEXTURED) & body & (rows < base[None, :] - int(0.1 * dpi))
    has = patt.any(axis=0)
    lowest = np.where(has, h - 1 - np.argmax(patt[::-1], axis=0), h)
    lowest = ndimage.median_filter(lowest, size=max(3, int(0.2 * dpi)), mode="nearest")
    cut = has & (lowest < base - int(0.15 * dpi))
    body = body & ((rows <= lowest[None, :] + int(TEXTURE_IN * dpi / 2)) | ~cut[None, :])
    cls = _texture_classes(tex, body, dpi)
    out = np.zeros(body.shape, np.int32)
    n = 0
    for c in range(int(cls.max()) + 1):
        comp, m = ndimage.label(cls == c)
        out[comp > 0] = comp[comp > 0] + n
        n += m
    area = np.bincount(out.ravel(), minlength=n + 1)
    small = area < PATTERN_MIN_IN2 * dpi * dpi
    small[0] = False
    if small.any():
        gone = small[out]
        _, (iy, ix) = ndimage.distance_transform_edt(gone | (out == 0), return_indices=True)
        out = np.where(gone & body, out[iy, ix], out)
    ids = np.union1d([0], np.unique(out))       # 0 stays outside the body
    lookup = np.zeros(int(out.max()) + 1, np.int32)
    lookup[ids] = np.arange(len(ids), dtype=np.int32)
    return lookup[out]


def _join_texture(labels: np.ndarray, ink: np.ndarray, body: np.ndarray, dpi: int) -> np.ndarray:
    """On a patterned drawing, touching regions of one pattern become one: a
    unit is told by its pattern, and every cell of a brick or a ruling is a
    region of its own (OF-90-25 B came out in 848). The regions keep the
    drawn lines' shapes; each takes the texture class most of its pixels
    have (`_texture_classes`), and touching cells (regions under
    PATTERN_CELL_IN2) of one textured class are joined. A thin bed or a lens
    between drawn contacts is larger than a cell and stays: there the ink is
    the contacts, and beds side by side would be joined as one ruling.
    Telling a patterned drawing from a plain one by its share of inked body
    didn't work: undrawn paper below a patterned drawing's band dilutes it
    (Bulletin 1142-F D 0.45) and a plain one's contacts fill it (OF-94-591 A
    0.48). Blank regions are left to the drawn lines between them."""
    n = int(labels.max())
    if n < 2:
        return labels
    tex = _textures(ink, body, dpi)
    area = np.bincount(labels.ravel(), minlength=n + 1)
    cell = area < PATTERN_CELL_IN2 * dpi * dpi
    if not cell[1:].any():
        return labels
    cls = _texture_classes(tex, body, dpi)
    k = int(cls.max()) + 1
    ok = (labels > 0) & (cls >= 0)
    counts = np.zeros((n + 1, k), np.int64)
    np.add.at(counts, (labels[ok], cls[ok]), 1)
    major = counts.argmax(axis=1)
    inked = ndimage.mean(tex[..., 0], cls, index=np.arange(k))
    textured = np.asarray(inked) >= TEXTURED
    parent = np.arange(n + 1)

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for a, b in _touching(labels):
        if cell[a] and cell[b] and major[a] == major[b] and textured[major[a]]:
            ra, rb = root(a), root(b)
            if ra != rb:
                parent[rb] = ra
    return _relabel(labels, parent)


def _join_same(labels: np.ndarray, lab: np.ndarray, quiet: np.ndarray, same_unit: float) -> np.ndarray:
    """Touching regions of one color become one: nearest colors first, each
    test against what the two have grown into. Across a drawn line too, so
    that a unit cut by a fault or a drill hole is whole: kept apart, MS-38
    B's gray basement came out a piece to each fault block. On a line drawing,
    `_join_drawn`."""
    colour, weight, _ = _colours(labels, lab, quiet)
    pairs = _touching(labels)
    parent = np.arange(int(labels.max()) + 1)

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    gap = np.linalg.norm(colour[pairs[:, 0]] - colour[pairs[:, 1]], axis=1)
    for i in np.argsort(gap):
        a, b = root(pairs[i, 0]), root(pairs[i, 1])
        if a != b and np.linalg.norm(colour[a] - colour[b]) < same_unit:
            colour[a] = (colour[a] * weight[a] + colour[b] * weight[b]) / (weight[a] + weight[b])
            weight[a] += weight[b]
            parent[b] = a
    return _relabel(labels, parent)

def _edges(labels: np.ndarray, drawn: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Pairs of regions that share an edge, the length of each edge, and how
    much of it runs on a drawn line (either pixel of a neighboring pair on one)."""
    a = np.concatenate([labels[:, :-1].ravel(), labels[:-1, :].ravel()])
    b = np.concatenate([labels[:, 1:].ravel(), labels[1:, :].ravel()])
    on = np.concatenate([(drawn[:, :-1] | drawn[:, 1:]).ravel(), (drawn[:-1, :] | drawn[1:, :]).ravel()])
    keep = (a != b) & (a > 0) & (b > 0)
    lo, hi, on = np.minimum(a[keep], b[keep]).astype(np.int64), np.maximum(a[keep], b[keep]), on[keep]
    n = int(labels.max()) + 1
    keys, inv = np.unique(lo * n + hi, return_inverse=True)
    return np.stack([keys // n, keys % n], axis=1), np.bincount(inv).astype(float), np.bincount(inv, weights=on)


def _join_drawn(labels: np.ndarray, lab: np.ndarray, quiet: np.ndarray, same_unit: float,
                drawn: np.ndarray) -> np.ndarray:
    """`_join_same` on a line drawing: two regions without color of their own
    (`_blank`) are not joined across a drawn line, since every region is paper
    and the contacts are the only thing between its units (OF-92-336 B was
    joined into one region under its whole line).

    The edge between two regions is all the edges between what they have
    grown from, and the pair with the least line between them is joined
    first. Judged once, on the basins as they were found, a contact held its
    two sides apart and a speck beside it (the tip of a lens, the inside of a
    letter) joined first one and then the other: OF-94-591 A's Ttv and Thd
    came out one region."""
    colour, weight, _ = _colours(labels, lab, quiet)
    pairs, length, lined = _edges(labels, drawn)
    beside: list[dict] = [{} for _ in range(len(colour))]
    for (a, b), l, o in zip(pairs.tolist(), length, lined):
        beside[a][b] = beside[b][a] = (l, o)
    parent = np.arange(len(colour))
    version = [0] * len(colour)
    blank = _blank(colour).tolist()
    queue: list = []

    def offer(a, b):
        gap = float(np.linalg.norm(colour[a] - colour[b]))
        if gap >= same_unit:
            return
        l, o = beside[a][b]
        share = o / l if blank[a] and blank[b] else 0.0
        if share < LINED_SHARE:
            heapq.heappush(queue, (share, gap, a, b, version[a], version[b]))
    for a, b in pairs.tolist():
        offer(a, b)
    while queue:
        _, _, a, b, va, vb = heapq.heappop(queue)
        if version[a] != va or version[b] != vb:
            continue               # one of them has grown since: offered again as it is now
        if len(beside[a]) < len(beside[b]):
            a, b = b, a
        colour[a] = (colour[a] * weight[a] + colour[b] * weight[b]) / (weight[a] + weight[b])
        weight[a] += weight[b]
        blank[a] = bool(_blank(colour[a][None])[0])
        parent[b] = a
        version[a] += 1
        version[b] = -1
        del beside[a][b]
        for c, (l, o) in beside[b].items():
            if c != a:
                l0, o0 = beside[a].get(c, (0.0, 0.0))
                beside[a][c] = beside[c][a] = (l + l0, o + o0)
                del beside[c][b]
        beside[b] = {}
        for c in beside[a]:
            offer(a, c)
    return _relabel(labels, parent)


def _absorb(labels: np.ndarray, lab: np.ndarray, quiet: np.ndarray, which: np.ndarray) -> np.ndarray:
    """Regions flagged in `which` join the touching region most like them."""
    colour, _, area = _colours(labels, lab, quiet)
    neighbours = collections.defaultdict(set)
    for a, b in _touching(labels):
        neighbours[a].add(b)
        neighbours[b].add(a)
    parent = np.arange(int(labels.max()) + 1)

    def root(i):
        while parent[i] != i:
            i = parent[i]
        return i
    for rid in sorted(np.nonzero(which)[0], key=lambda i: area[i]):
        around = {root(j) for j in neighbours[rid]} - {rid}
        keep = [j for j in around if not which[j]] or list(around)
        if keep:
            parent[rid] = min(keep, key=lambda j: np.linalg.norm(colour[rid] - colour[j]))
    return _relabel(labels, parent)


def region_labels(img: np.ndarray, body: np.ndarray, text: np.ndarray, dpi: int = DPI,
                  same_unit: float = SAME_UNIT, thin_seeds: bool = True,
                  patterned: bool = False, paper: np.ndarray | None = None,
                  close: bool = False) -> tuple[np.ndarray, np.ndarray, bool]:
    """Shapes from the drawn lines, names from color: (label image, quiet
    pixels, whether it was divided as a line drawing). 0 is outside the body.

    1. A boundary map: thin dark strokes (contacts, faults, pattern marks,
       any line) and changes of color, with no blurring of the picture.
    2. Basins: the quiet places between boundaries, each an area no line or
       color edge crosses, grown out to meet in the middle of the lines.
       Patterns and lines that are not contacts make too many basins on
       purpose.
    3. A basin that is a drawn line (thin, and darker than what lies either
       side) is shared out between its neighbors.
    4. Join basins that touch and are the same color. A basin's color is
       the mean of its quiet pixels, which is far steadier than a pixel's, so
       the test can be tight; a unit cut by a drill hole or a fault is joined
       back, and two pale units with a contact between them are not. On a
       line drawing, basins with no color of their own are not joined
       across a drawn line: the line is all there is between two units.
       With `close`, a drawing is more readily taken for one
       (`_line_drawing`, loosely), and its dashed and dotted lines are closed
       before any of this (brokenlines.py).
    5. A basin too small to be a unit joins the neighbor most like it, and
       what that brings together is joined again."""
    k = dpi / 200.0
    h, w = body.shape
    r = 2 * int(round(3 * k)) + 1

    def boundaries(img):
        lab = cv2.cvtColor(cv2.medianBlur(img, 3), cv2.COLOR_RGB2LAB).astype(np.float32)
        dark = cv2.morphologyEx(lab[..., 0], cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r)))
        soft = cv2.GaussianBlur(lab, (0, 0), sigmaX=1.0 * k)
        grad = np.sqrt(sum(cv2.Sobel(soft[..., c], cv2.CV_32F, 1, 0) ** 2 + cv2.Sobel(soft[..., c], cv2.CV_32F, 0, 1) ** 2
                           for c in range(3))) / 4.0
        edge = np.maximum(dark, grad)
        edge[text] = 0.0
        return lab, dark, (edge < 6.0) & body & ~text
    lab, dark, quiet = boundaries(img)
    lined = _line_drawing(lab, body, quiet, paper, loosely=close)
    if patterned:
        # a black-and-white drawing whose units are patterns (classify.py)
        return texture_regions((dark > DRAWN_DARK) & ~text & body, body, dpi), quiet, lined
    if lined and close:
        img, closed = brokenlines.close(img, body, text, dpi)
        if closed:
            lab, dark, quiet = boundaries(img)
    if lined:
        lab = _off_sheet(lab, paper)
    seeds, n = ndimage.label(ndimage.binary_erosion(quiet, iterations=max(1, int(round(k)))))
    if thin_seeds:
        # A bed a few pixels wide has quiet pixels but none left after the
        # erosion that keeps basins from leaking into each other: it starts
        # a basin of its own, whole.
        whole, m = ndimage.label(quiet)
        has_seed = np.zeros(m + 1, dtype=bool)
        has_seed[np.unique(whole[seeds > 0])] = True
        size = np.bincount(whole.ravel(), minlength=m + 1)
        extra = ~has_seed & (size >= THIN_SEED_PX * k * k)
        extra[0] = False
        if extra.any():
            ids = np.zeros(m + 1, dtype=np.int32)
            ids[extra] = np.arange(n + 1, n + 1 + int(extra.sum()))
            seeds = np.where(seeds > 0, seeds, ids[whole])
            n += int(extra.sum())
    if n == 0:
        return np.zeros((h, w), dtype=np.int32), quiet, lined
    # Every other pixel (a line, a pattern mark, a letter) goes to the nearest
    # basin, so a line is split down its middle. Not a watershed on the
    # boundary map: scipy's and OpenCV's both price a step by the difference
    # between two pixels, not by how strong the boundary is, so a basin
    # creeps up the soft end of a stroke and runs the length of it.
    _, (iy, ix) = ndimage.distance_transform_edt(seeds == 0, return_indices=True)
    basins = np.where(body, seeds[iy, ix], 0).astype(np.int32)

    # drawn lines that came out as basins of their own
    walls = np.zeros((h, w), dtype=bool)
    walls[:, :-1] |= basins[:, :-1] != basins[:, 1:]
    walls[:-1, :] |= basins[:-1, :] != basins[1:, :]
    half_width = ndimage.maximum(ndimage.distance_transform_edt(~walls), basins, index=np.arange(n + 1))
    colour, _, _ = _colours(basins, lab, quiet)
    lightest_beside = np.full(n + 1, -np.inf)
    for a, b in _touching(basins):
        lightest_beside[a] = max(lightest_beside[a], colour[b, 0])
        lightest_beside[b] = max(lightest_beside[b], colour[a, 0])
    thin = half_width <= LINE_IN * dpi / 2
    line = thin & (colour[:, 0] < lightest_beside - 12)
    line[0] = False
    if line.any():
        gone = line[basins]
        _, (iy, ix) = ndimage.distance_transform_edt(gone | (basins == 0), return_indices=True)
        basins = np.where(gone & body, basins[iy, ix], basins)

    drawn = ndimage.binary_dilation((dark > DRAWN_DARK) & ~text, iterations=2) if lined else None

    def join(labels):
        return _join_drawn(labels, lab, quiet, same_unit, drawn) if lined else _join_same(labels, lab, quiet, same_unit)
    labels = join(basins)
    if lined:
        labels = _join_texture(labels, (dark > DRAWN_DARK) & ~text & body, body, dpi)
    area = np.bincount(labels.ravel(), minlength=int(labels.max()) + 1)
    small = area < (LINE_DRAWING_MIN_IN2 if lined else MIN_REGION_IN2) * dpi * dpi
    small[0] = False
    labels = join(_absorb(labels, lab, quiet, small))
    return labels, quiet, lined


def segment_image(img: np.ndarray, body: np.ndarray, text: np.ndarray, to_xy, px_per_unit2: float,
                  dpi: int = DPI, same_unit: float = SAME_UNIT, absorb_thin: bool = False,
                  patterned: bool = False, paper: np.ndarray | None = None, close: bool = False) -> list[dict]:
    """The segmentation itself, on any image: body mask in, regions out.

    `to_xy(col, row)` maps pixel coordinates to the output coordinates;
    `px_per_unit2` converts an output-unit area back to pixels. A region's
    `cluster` says which regions are one color, touching or not. `paper` is
    the color of the sheet (`_paper`), and a region of that color is marked.
    `close`: a line drawing's broken lines divide it too (brokenlines.py).
    """
    if body.sum() < 1000:
        return []
    labels, quiet, lined = region_labels(img, body, text, dpi, same_unit, patterned=patterned, paper=paper, close=close)
    if absorb_thin and not patterned:
        labels = _absorb_thin(labels, dpi)
    n = int(labels.max())
    if n == 0:
        return []
    lab = cv2.cvtColor(cv2.medianBlur(img, 3), cv2.COLOR_RGB2LAB).astype(np.float32)
    # A colored section divided as a line drawing, loosely, is colored still
    # when it is named: PP 152 V's blank sheet under its thrust was named Cpa.
    line_drawing = lined and _line_drawing(lab, body, quiet, paper)
    colour, _, area = _colours(labels, lab, quiet)
    # regions of one color, wherever they are
    ids = [i for i in range(1, n + 1) if area[i] > 0]
    cluster = {i: i for i in ids}
    for a in sorted(ids, key=lambda i: -area[i]):
        for b in ids:
            if cluster[b] == b and b != a and cluster[a] == a and area[b] <= area[a] and \
                    np.linalg.norm(colour[a] - colour[b]) < same_unit:
                cluster[b] = a
    min_px = MIN_REGION_IN2 * dpi * dpi
    boxes = ndimage.find_objects(labels)
    # Which regions reach the land surface (the body's top) and the section's
    # base (its bottom), and how much ink is drawn in them: paper that reaches
    # the base and never the surface, with nothing drawn in it, is below a
    # drawing that stops short of the base (Bulletin 1142-F D's patterns fill
    # a band under the surface) and is not rock (`undrawn`, used by check
    # where no label names it).
    top = body & ~np.vstack([np.zeros((1, body.shape[1]), bool), body[:-1]])
    bottom = body & ~np.vstack([body[1:], np.zeros((1, body.shape[1]), bool)])
    # reaching the surface: along more than a twentieth of its width (paper
    # under a drawing touches it through gaps between the patterns)
    cols = np.zeros(n + 1)
    for rid, sl in enumerate(ndimage.find_objects(labels), start=1):
        if sl is not None:
            cols[rid] = sl[1].stop - sl[1].start
    at_top = np.bincount(labels[top], minlength=n + 1) > UNDRAWN_TOP * np.maximum(cols, 1)
    at_bottom = np.bincount(labels[bottom], minlength=n + 1) > 0
    dark = cv2.morphologyEx(lab[..., 0], cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    inked = np.asarray(ndimage.mean((dark > DRAWN_DARK).astype(np.float32), labels, np.arange(n + 1)))
    blank = _blank(colour) & (colour[:, 0] > PAPER_L)
    # Regions in the sheet's own color (`colour` is in OpenCV's Lab). Under
    # nine tenths of the body, and it not colorless: tints on a sheet left
    # partly blank, though the sheet may be enough of it for a line drawing
    # (WSP 1771 A, whose blank sheet a label would name).
    on_paper = np.zeros(n + 1, dtype=bool)
    if paper is not None:
        on_paper = np.linalg.norm(colour / (2.55, 1.0, 1.0) - (0.0, 128.0, 128.0) - _lab(paper), axis=1) < PAPER_DELTA_E
        on_paper[0] = False
    tinted = not _line_drawing(lab, body, quiet, None) and area[on_paper].sum() < LINE_DRAWING * area[ids].sum()
    ink_limit = np.where(on_paper & tinted, UNDRAWN_INK_COLOURED, UNDRAWN_INK)
    out = []
    for rid in ids:
        if area[rid] < min_px:
            continue
        sl = boxes[rid - 1]
        mask = (labels[sl] == rid)
        m = mask & quiet[sl]
        px = img[sl][m] if m.any() else img[sl][mask]
        rgb = np.median(px, axis=0) / 255.0
        contours, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for cnt in contours:
            if cv2.contourArea(cnt) < min_px:
                continue
            approx = (cv2.approxPolyDP(cnt, 1.5, True)[:, 0, :] + (sl[1].start, sl[0].start)).astype(float)
            if len(approx) < 3:
                continue
            poly = Polygon([to_xy(x + 0.5, y + 0.5) for x, y in approx]).buffer(0)
            for piece in getattr(poly, "geoms", [poly]):
                if piece.is_empty or piece.geom_type != "Polygon" or piece.area * px_per_unit2 < min_px:
                    continue
                out.append({"geom": piece, "rgb": tuple(round(float(c), 4) for c in rgb), "cluster": int(cluster[rid]),
                            "mask_id": int(rid),
                            "paper": bool(on_paper[rid]), "on_tints": bool(tinted),
                            "undrawn": bool(at_bottom[rid] and not at_top[rid] and (blank[rid] or on_paper[rid])
                                            and inked[rid] < ink_limit[rid]),
                            "undrawn_if_bare": bool(at_bottom[rid] and not at_top[rid] and on_paper[rid] and tinted
                                                    and inked[rid] < UNDRAWN_INK_BARE),
                            "sheet_to_top": bool(at_bottom[rid] and at_top[rid] and on_paper[rid] and tinted
                                                 and inked[rid] < UNDRAWN_INK_BARE),
                            "line_drawing": line_drawing})
    for r in out:
        r["_labels"] = labels
    return out


def segment_image_colour(img: np.ndarray, body: np.ndarray, text: np.ndarray, to_xy, px_per_unit2: float,
                         dpi: int = DPI, merge_delta_e: float = MERGE_DELTA_E, k: int = 10,
                         absorb_thin: bool = False) -> list[dict]:
    """The method `segment_image` replaced: blur, cluster colors, take
    connected areas of one color. Body mask in, regions out.

    `to_xy(col, row)` maps pixel coordinates to the output coordinates;
    `px_per_unit2` converts an output-unit area back to pixels.
    """
    h, w = img.shape[:2]
    if body.sum() < 1000:
        return []
    lum = brightness(img)
    paper = float(np.percentile(lum[body], 95))
    lines = (lum < paper - 110) & near_grey(img, 90) & ~text

    # Smooth patterns, then cluster colors (Lab) inside the body.
    blur = cv2.GaussianBlur(img, (0, 0), sigmaX=3.0 * dpi / DPI)
    lab = cv2.cvtColor(blur, cv2.COLOR_RGB2LAB).astype(np.float32)
    usable = body & ~lines & ~text
    pix = lab[usable]
    if len(pix) < 500:
        return []
    sample = pix[np.random.default_rng(0).choice(len(pix), min(len(pix), 60_000), replace=False)]
    # k-means++ draws from OpenCV's global RNG: unseeded, a section's regions
    # depended on how many k-means calls ran before it in the process.
    cv2.setRNGSeed(0)
    _, _, centers = cv2.kmeans(sample, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5),
                               3, cv2.KMEANS_PP_CENTERS)
    # merge near-identical clusters
    parent = list(range(k))
    def root(i):
        while parent[i] != i:
            i = parent[i]
        return i
    for i in range(k):
        for j in range(i + 1, k):
            if np.linalg.norm(centers[i] - centers[j]) < merge_delta_e:
                parent[root(j)] = root(i)
    best = np.full((h, w), np.inf, dtype=np.float32)
    arg = np.zeros((h, w), dtype=np.int32)
    for i, c in enumerate(centers):
        d = ((lab - c) ** 2).sum(axis=-1)
        closer = d < best
        best[closer] = d[closer]
        arg[closer] = i
    roots = np.array([root(i) for i in range(k)])
    cluster = roots[arg]

    labels = np.zeros((h, w), dtype=np.int32)
    next_id = 1
    min_px = COLOUR_MIN_REGION_IN2 * dpi * dpi
    for c in np.unique(cluster[usable]):
        comp, n = ndimage.label(usable & (cluster == c))
        if n == 0:
            continue
        sizes = np.bincount(comp.ravel(), minlength=n + 1)
        keep = np.where(sizes >= min_px)[0]
        keep = keep[keep > 0]
        if len(keep) == 0:
            continue
        mapping = np.zeros(n + 1, dtype=np.int32)
        mapping[keep] = np.arange(next_id, next_id + len(keep))
        mapped = mapping[comp]
        labels = np.where(mapped > 0, mapped, labels)
        next_id += len(keep)
    if next_id == 1:
        return []
    # Everything else in the body (lines, text, slivers) joins its nearest region.
    _, (iy, ix) = ndimage.distance_transform_edt(labels == 0, return_indices=True)
    labels = np.where(body, labels[iy, ix], 0)
    if absorb_thin:
        labels = _absorb_thin(labels, dpi)

    out = []
    for rid in range(1, next_id):
        mask = (labels == rid).astype(np.uint8)
        if mask.sum() < min_px:
            continue
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        m = mask.astype(bool) & ~lines
        rgb = np.median(img[m], axis=0) / 255.0 if m.any() else np.array([1.0, 1.0, 1.0])
        dominant = int(np.bincount(cluster[mask.astype(bool)]).argmax())
        for cnt in contours:
            if cv2.contourArea(cnt) < min_px:
                continue
            approx = cv2.approxPolyDP(cnt, 1.5, True)[:, 0, :].astype(float)
            if len(approx) < 3:
                continue
            poly = Polygon([to_xy(x + 0.5, y + 0.5) for x, y in approx]).buffer(0)
            for piece in getattr(poly, "geoms", [poly]):
                if piece.is_empty or piece.geom_type != "Polygon" or piece.area * px_per_unit2 < min_px:
                    continue
                out.append({"geom": piece, "rgb": tuple(round(float(c), 4) for c in rgb), "cluster": dominant,
                            "mask_id": rid})
    out_labels = labels
    for r in out:
        r["_labels"] = out_labels
    return out


LABEL_REACH_IN = 0.35        # how far from its letters a label's unit can be
LABEL_REACH_DELTA_E = 40.0   # an inch of distance weighs this much color difference
LEGEND_DELTA_E = 6.0         # a region this near one legend color, and no other, is that unit
SWATCH_PAPER_L, SWATCH_PAPER_CHROMA = 88.0, 10.0   # CIELAB: a swatch this light and gray is the paper (as in namecheck)
LABEL_AGAINST_DELTA_E = 10.0 # a label whose unit's swatch is this much further from a region than the
                             # swatch the region matches is a neighbor's label (namecheck.FAR); on a colored
                             # section, one whose swatch is this far from the sheet's color is not blank sheet's
LABEL_FAR_DELTA_E = 20.0     # a label from outside a region whose unit's swatch is this far from it is a
                             # neighbor's, whatever swatch the region matches


def label_regions(regions: list[dict], words: list, frame: pymupdf.Rect, known: set[str] | None,
                  canon, near: list | None = None, legend_fill: dict | None = None,
                  own_swatches: bool = False, unlisted: list | None = None, covers: set | None = None,
                  barred: dict[int, set] | None = None) -> list[dict]:
    """A symbol for each region: the unit label inside it, else (when the region's
    color cluster carries exactly one label elsewhere) that label.

    `canon(word) -> symbol | None` decides what counts as a unit label.

    `near` are labels as (Point, symbol) that needn't lie in their unit: on a
    scanned section a label stands above the land surface over its unit, or
    beside it on a leader line. Each names a region within 0.35 in: the one
    whose color is nearest the unit's legend swatch (`legend_fill`: symbol →
    rgb), nearer regions preferred; without a swatch color, the nearest.
    With `legend_fill`, regions still unnamed take the unit whose swatch
    color they match, where one swatch is near and no other is.

    `own_swatches`: the swatch colors are the publisher's own fills (a
    born-digital plate), so a region in one swatch's color is that unit
    whatever label lies in it. A label for a unit whose swatch is far from
    the region's color is a neighbor's (a thin unit's label printed in the
    unit under it) and is dropped: MS-36 A had 14% of its named area in the
    Maroon Formation's blue named Tb, basalt.

    Without it (a scan, whose swatch colors are read off the scan) such a
    label is dropped too, going by colored swatches only, but the swatch the
    region matches does not name it. Of 40 such regions looked at on 25 maps
    (2026-12-21) the label was wrong on 36 (a thin cover's Qal naming the
    bedrock, a dike's label the rock it cuts, a label naming blank paper) and
    the matched swatch right on 15: many scanned tints are alike, and the
    paper of a yellowed sheet is some unit's. The region takes another label
    printed in it, or that of a labeled region of its color, or none.

    A region in the color of the sheet itself (`paper`, `_paper`) takes
    neither: no second label once its own is dropped, and no name from its
    color. Paper under a drawing, or units left uncolored, went from one
    wrong name to the next (Bulletins 723 B, 1147-F E and 1087-H A passed so).
    On a colored section (`on_tints`: not nearly all of it in the sheet's
    color) any label whose unit the legend prints in a color goes against
    it, whatever other swatch it is near: the label is a neighbor's, whose
    drawing stops above the blank sheet. Of 38 sections that passed with over
    40% of their area so named, 22 were false (2026-12-21); of the largest
    such name on each of 40 maps, 3 were right (units left uncolored on the
    section: WSP 1598 A's Te, I-2540-A D's fnd, Bulletin 1147-F E's Ts) and 4
    half right. A unit whose swatch is itself nearly the sheet's color is
    still taken at its label's word.

    Three more, for the labels a completed legend brings (2026-12-21, the
    largest regions they rename looked at, two a map). A label from outside a
    region, or standing on the land surface over it (`_over_surface`), whose
    unit's swatch is LABEL_FAR_DELTA_E from the region's color is dropped
    whatever swatch the region matches: of 38 so renamed 27 were better and 7
    worse. (Not where its unit shares one swatch with another, a box read for
    both, no other label is by the region and no swatch is near its color:
    PP 344-E's wq and ws.) Where one of a region's labels has its color, one
    from outside whose unit has no color to go by, or one
    LABEL_AGAINST_DELTA_E further from it, gives way to it; its color being
    the legend's nearest to the region will do at twice LEGEND_DELTA_E, a
    scan's section and legend not being one tint, but not for a Quaternary
    unit, whose pale one is near most (27 of 31 so renamed the better). A label
    inside gives way so too where the one with the region's color is itself
    printed in it (PP 956 B's PIPm, outvoted by three lenses' ls; 12 so renamed,
    9 the better and none the worse). And blank sheet with two or more
    labels of another unit printed in it is undivided, whatever their colors
    (WSP 969 A, WSP 1771 A).

    And a Quaternary unit's labels name no rock THICK_COVER_IN thick or more
    where all of them stand beside it or at its top (OVER_COVER_IN), the land
    surface: they are its cover's, too thin to be a region. Of the 60 largest
    such regions looked at, a section each (2026-12-22), some 40 were named
    wrong, and each of the ten with the label printed well down in the bed
    was named right. A bed in the unit's own color is still its, unless
    another label by it has the color as nearly (C-141 A's Qas and Kh) or the
    unit's box is the sheet's own white, which any pale bed is near (WSP 1771
    A's Qal), and so is one that lies under other beds (PP 1050 D's Qao).

    `unlisted` are labels as (Point, text) of units the legend lacks. They name
    nothing, but a region is theirs as it would be a listed unit's, and is left
    without a name: Bulletin 1137 B's Navajo sandstone, labeled Jn three times
    over it, took Qs from the one label of a dune, and MR-72 A's PIPw the Ppr
    beside it on a leader. On a line drawing they count, like a listed unit's, among the
    other units' labels printed in a region (`other_labels`): OF-81-658 D
    passed as one region named Qoa with 39 labels in it of units the legend, as
    it was read, lacks (Zf, Ze, Zd and others).

    `covers` are the legend's loose deposits (`unitorder.loose`), a Quaternary
    unit's rule for those whose symbols have no Q: f, highway fill, on the
    slope of a sill, named the sill (PP 388-B A).

    `barred`: names a region may not have, {its place in `regions`: symbols},
    as where they put alluvium under older rock (unitorder.py). It takes
    another label that has its color or is printed well inside it, or its
    color's name, but not where its color is nearest a barred unit's: that
    says no other's.
    """
    barred = barred or {}
    labelled = []
    for wd in words:
        if not (frame.x0 <= wd[0] and wd[2] <= frame.x1 and frame.y0 <= wd[1] and wd[3] <= frame.y1):
            continue
        sym = canon(wd)
        if sym:
            labelled.append((Point((wd[0] + wd[2]) / 2, (wd[1] + wd[3]) / 2), sym))
    hits: list[list] = [[(pt, sym) for pt, sym in labelled if r["geom"].contains(pt)] for r in regions]
    labs = [_lab(r["rgb"]) for r in regions]
    swatch = {sym: _lab(rgb) for sym, rgb in (legend_fill or {}).items() if rgb is not None}
    # A region traced by its outer boundary covers the regions inside it, so a
    # label is printed in the smallest region it lies in (a lens's label is
    # not printed in the unit around the lens).
    owners: dict = {}
    tree = STRtree([r["geom"] for r in regions]) if regions else None
    area = [r["geom"].area for r in regions]

    def owner(pt):
        if id(pt) not in owners:
            inside = tree.query(pt, predicate="intersects") if tree is not None else []
            owners[id(pt)] = min(inside, key=lambda j: area[j]) if len(inside) else None
        return owners[id(pt)]
    lacking = {sym for _, sym in unlisted or []}
    for pt, sym in [*(near or []), *(unlisted or [])]:
        cands = [(d, i) for i, r in enumerate(regions) if (d := r["geom"].distance(pt)) < LABEL_REACH_IN * 72]
        if not cands:
            continue
        # Every region whose outline goes round the label is at no distance
        # from it; the one it is printed in is the smallest of them, and the
        # others are as far as the edge of that one (Bulletin 1141-K D's Kgd,
        # printed in its pluton, named the formation the pluton lies in).
        home = owner(pt)
        if home is not None:
            edge = float(regions[home]["geom"].exterior.distance(pt))
            cands = [(edge if d == 0 and i != home else d, i) for d, i in cands]
        if sym in swatch:
            _, i = min(cands, key=lambda c: float(np.linalg.norm(labs[c[1]] - swatch[sym]))
                       + LABEL_REACH_DELTA_E * c[0] / 72)
        else:
            _, i = min(cands)
        hits[i].append((pt, sym))
    for i, syms in barred.items():
        # the next label over is as likely another neighbor's: it needs the region's color, or to be printed well inside it
        hits[i] = [(pt, sym) for pt, sym in hits[i] if sym not in syms and (
            float(np.linalg.norm(labs[i] - swatch[sym])) < 2 * LEGEND_DELTA_E
            if sym in swatch and not _paper_swatch(swatch[sym]) and not regions[i].get("paper") else
            owner(pt) == i and not _over_surface(pt, regions[i]["geom"]))]
    # Swatch colors name regions only on a colored map. A line drawing's
    # swatches are all paper: with one of them read, every blank region
    # "matched" it (Bat Cave's two regions both came out Qal).
    pairs = [float(np.linalg.norm(a - b)) for i, a in enumerate(swatch.values()) for b in list(swatch.values())[i + 1:]]
    coloured = len(swatch) >= 3 and float(np.median(pairs)) > 2 * LEGEND_DELTA_E
    if own_swatches and coloured:
        for i, h in enumerate(hits):
            if not h:
                continue
            d = {sym: float(np.linalg.norm(labs[i] - l)) for sym, l in swatch.items()}
            nearest = min(d.values())
            if nearest < LEGEND_DELTA_E:
                hits[i] = [(pt, sym) for pt, sym in h if sym not in d or d[sym] - nearest < LABEL_AGAINST_DELTA_E]
    unlabelled = set()     # regions of a scan whose every label went against their color
    if not own_swatches and coloured:
        tinted = {sym: l for sym, l in swatch.items() if not _paper_swatch(l)}
        shared = {a for a in tinted for b in tinted if a != b and np.linalg.norm(tinted[a] - tinted[b]) < 0.5}     # one box read for two
        for i, h in enumerate(hits):
            if not h or not tinted:
                continue
            d = {sym: float(np.linalg.norm(labs[i] - l)) for sym, l in tinted.items()}
            nearest = min(d.values())
            blank = regions[i].get("paper")
            # the least a label's swatch must be from the region to go against it
            least = 0.0 if blank and regions[i].get("on_tints") else nearest if nearest < LEGEND_DELTA_E else np.inf
            against = {sym for _, sym in h if sym in d and d[sym] - least >= LABEL_AGAINST_DELTA_E}
            within = {sym for pt, sym in h if owner(pt) == i and not _over_surface(pt, regions[i]["geom"])}
            syms = {sym for _, sym in h}
            if len(syms) > 1 or blank or not syms <= shared or nearest < 2 * LEGEND_DELTA_E:
                against |= {sym for sym in syms if d.get(sym, 0.0) >= LABEL_FAR_DELTA_E} - within
            right = {sym for sym in syms if d.get(sym) == nearest and nearest < 2 * LEGEND_DELTA_E}      # a label with its color
            if right:
                against |= {sym for sym in syms if d.get(sym, 0.0) - nearest >= LABEL_AGAINST_DELTA_E} - within
            if any(sym[0] != "Q" for sym in right) or any(d.get(sym, np.inf) < LEGEND_DELTA_E for sym in syms):
                # another whose unit has no color to go by gives way to it
                against |= {sym for sym in syms if sym not in d} - within
            if nearest < LEGEND_DELTA_E and not blank and right & within:
                # nor does another printed in it outvote the unit printed in it whose color it has (a lens's label)
                against |= {sym for sym in syms if d.get(sym, np.inf) - nearest >= LABEL_AGAINST_DELTA_E}
            if blank and regions[i].get("on_tints"):
                # nor is blank sheet a unit's whose swatch was not read, on a map that prints its units in colors
                against |= {sym for _, sym in h if sym in (legend_fill or {}) and sym not in swatch}
            if against:
                hits[i] = [(pt, sym) for pt, sym in h if sym not in against]
                if blank and \
                        pick_label([(pt, sym) for pt, sym in h if owner(pt) == i] or h, regions[i]["geom"]) in against:
                    hits[i] = []
                if not hits[i]:
                    unlabelled.add(i)
    # A Quaternary deposit's label over thick rock is its cover's, too thin to be a region
    for i, (r, h) in enumerate(zip(regions, hits)):
        cover = {sym for _, sym in h if sym[0] == "Q" and sym[:2] != "QT" or sym in (covers or ())}
        if not cover:
            continue
        deep = {sym for pt, sym in h if sym in cover and (_depth_in(pt, r["geom"])[0] > OVER_COVER_IN or
                                                          owner(pt) == i and _buried(i, regions, tree))}
        if coloured and not r.get("paper"):
            d = {sym: float(np.linalg.norm(labs[i] - l)) for sym, l in swatch.items()}
            rock = min((d[sym] for _, sym in h if sym in d and sym not in cover), default=np.inf)
            deep |= {sym for sym in cover if sym in d and d[sym] < rock and not _paper_swatch(swatch[sym]) and
                     (d[sym] < LEGEND_DELTA_E or d[sym] == min(d.values()) < 2 * LEGEND_DELTA_E)}
        hits[i] = [(pt, sym) for pt, sym in h
                   if sym not in cover - deep or _depth_in(pt, r["geom"])[1] <= THICK_COVER_IN]
    out = []
    for i, (r, h) in enumerate(zip(regions, hits)):
        if not h:
            out.append(None)
            continue
        # Labels printed in the region name it. A label above the land surface
        # names what is under it, and where that is a deposit too thin to be a
        # region it falls to the region below: OF-92-336 A's two Qls over a
        # landslide named the Ta under Jumbo Peak, outvoting the Ta printed in
        # it. Labels from outside count only for a region with none of its own.
        own = [(pt, sym) for pt, sym in h if owner(pt) == i]
        deep = [(pt, sym) for pt, sym in own if not _over_surface(pt, r["geom"])]
        if deep or not own:
            name = pick_label(deep or h, r["geom"])
        else:
            # none stands clear of the surface: the commonest over it, and of two alike the one its outline takes in
            most = collections.Counter(sym for _, sym in h)
            most.update({sym: 0.5 for sym in {sym for _, sym in own}})
            top = max(most.values())
            name = pick_label([(pt, sym) for pt, sym in h if most[sym] == top], r["geom"])
        out.append({"symbol": None, "how": "unmatched", "printed": name} if name in lacking else
                   {"symbol": name, "how": "label"} | ({"inside": True} if own else {}))
    # Labels of other units printed inside a region: it is two units or more
    # that the drawing's lines didn't divide (OF-94-591 A, a line drawing read
    # as one white region with Ttv, Ta, Thd and Tqd printed in it). Kept on the
    # region for the geology's grade (geology.py), which doesn't count it named.
    lined = bool(regions and regions[0].get("line_drawing"))
    strange: dict[int, list] = {}
    for pt, text in (unlisted or []) if lined else []:
        if (i := owner(pt)) is not None:
            strange.setdefault(i, []).append((pt, text))
    for i, (o, h) in enumerate(zip(out, hits)):
        if o:
            if regions[i].get("paper") and not lined:
                # blank sheet with several units' labels in it is no one of them, whatever their colors
                h = [(pt, sym) for pt, sym in [*h, *(near or []), *(unlisted or [])] if owner(pt) == i]
                others = _printed_inside([(pt, sym) for pt, sym in h if sym not in (o["symbol"], o.get("printed"))])
            else:
                others = _printed_inside([(pt, sym) for pt, sym in h if sym != o["symbol"] and sym not in lacking and owner(pt) == i]
                                         + [q for q in strange.get(i, []) if q[1] != o.get("printed")])
            if others:
                own = _printed_inside([(pt, sym) for pt, sym in h if sym in (o["symbol"], o.get("printed")) and owner(pt) == i])
                o |= {"other_labels": others, "own_labels": sum(own.values())}
    # On a line drawing a region's color is its ink and paper mixed: patterned
    # units come out grays alike, and a name borrowed by it is anyone's
    # (Bulletin 1142-F D's units took Klg). Names are not borrowed there.
    if lined:
        out = [o or {"symbol": None, "how": "unmatched"} for o in out]
    else:
        out = borrow_labels(regions, out)
        out = [{"symbol": None, "how": "unmatched"} if o["symbol"] in barred.get(i, ()) else o for i, o in enumerate(out)]
    if coloured:
        for i, o in enumerate(out):
            if o["symbol"] or o.get("printed") or i in unlabelled or (regions[i].get("paper") and not own_swatches):
                continue
            d = sorted((float(np.linalg.norm(labs[i] - l)), sym) for sym, l in swatch.items())
            if d[0][0] < LEGEND_DELTA_E and (len(d) == 1 or d[1][0] > d[0][0] + LEGEND_DELTA_E) and d[0][1] not in barred.get(i, ()):
                out[i] = {"symbol": d[0][1], "how": "near_legend_colour"}
    return out


OVER_IN, THICK_IN = 0.08, 0.4     # a label this near the land surface over rock this thick stands on it, not in the rock


OVER_COVER_IN, THICK_COVER_IN = 0.12, 0.2     # the same of a Quaternary deposit's label, over rock


ROCK_NAMED = re.compile(r"\b(rock|undivided|undifferentiated|formation|group|member|limestone|dolomite|shale|sandstone|"
                        r"quartzite|conglomerate|siltstone|mudstone|granite|gneiss|schist|basalt|tuff|marble|slate)s?\b", re.I)


def below_drawing(regions: list[dict], attribution: list, words: list, labels: list) -> list[int]:
    """The regions that are the sheet under a drawing that stops short of the
    section's base, and no rock: which of them no label printed inside names
    (`undrawn`), and, with more ink in them (`undrawn_if_bare`: the ends of
    faults and leaders, the drawing's lower edge), which nothing names and
    nothing printed in them says are rock. Left in, they counted as rock without a
    name: Bulletin 1078 A, C and D, colored to the last bed, were 60 to 68%
    named (Blake, 2026-12-22).

    Rock left uncolored says so: by its name in words (PP 461 A's Paleozoic
    and/or Cretaceous rocks), or by a unit's label well clear of anything drawn
    (Bulletin 1205 B's beds, which go on below its colors). Words are asked only
    of the second kind: under some fifty drawings the first holds rock no legend
    lists (Jurassic rocks, undivided), left out since item 8. `words` are the
    page's, (x0, y0, x1, y1, text, ..);
    `labels` are (Point, text) read on the section.

    The sheet can also come up to the land surface (`sheet_to_top`), between
    thin covers or where a drawing leaves a stretch blank (Blake,
    2026-12-23). It goes by the same signs: left out where nothing names it,
    and where the label that does isn't printed well inside it and half of it or
    more lies under what is drawn (I-680 B, 78% QTmv by a label over its
    surface). Less than half, or where it crops out along a good stretch
    (`CROPS_OUT`), it is an uncolored unit: a basin's fill, a mountain."""
    at = [(r, a or {}) for r, a in zip(regions, attribution)]
    blank = {k for k, (r, a) in enumerate(at) if r.get("undrawn") and not a.get("inside")}
    bare = {k for k, (r, a) in enumerate(at) if k not in blank and r.get("undrawn_if_bare") and not (a.get("symbol") or a.get("printed"))}
    up = {k for k, (r, a) in enumerate(at) if k not in blank | bare and r.get("sheet_to_top")}
    drawn = [r["geom"] for k, r in enumerate(regions) if k not in blank | bare | up]

    def clear(k, only=None, below=None) -> bool:
        """Whether a unit's label (the unit `only`'s) is printed in region k clear of what is
        drawn, and `below` inches under its top."""
        geom = regions[k]["geom"]
        return any((only is None or text == only) and geom.contains(pt) and (below is None or _depth_in(pt, geom)[0] > below) and
                   min((g.distance(pt) for g in drawn), default=np.inf) > BARE_LABEL_IN * 72 for pt, text in labels)

    def named_in_words(k) -> bool:
        geom = regions[k]["geom"]
        return any(ROCK_NAMED.search(str(w[4])) and geom.contains(Point((w[0] + w[2]) / 2, (w[1] + w[3]) / 2)) for w in words)

    # the label of a unit the legend lacks keeps a region as another's does (OF-92-280 A's DOs, three blocks of it)
    out = {k for k in blank if not (at[k][1].get("printed") and clear(k, at[k][1]["printed"]))}
    out |= {k for k in bare if not clear(k) and not named_in_words(k)}
    for k in up if drawn else ():
        name = at[k][1].get("symbol") or at[k][1].get("printed")
        if at[k][1].get("how") == "printed_name" or named_in_words(k):
            continue
        # a label at the land surface is a thin cover's, or stands over the drawing
        if clear(k, name, BARE_LABEL_IN):
            continue
        under, open_run = _under(regions[k]["geom"], drawn)
        wide = max(r["geom"].bounds[2] for r in regions) - min(r["geom"].bounds[0] for r in regions)
        if not name or under >= UNDER_DRAWN and open_run < CROPS_OUT * wide:
            out.add(k)
    return sorted(out)


def _under(geom, drawn: list) -> tuple[float, float]:
    """The share of a region that lies under others, by cuts down through it,
    and the longest stretch of it with none over it."""
    x0, y0, x1, y1 = geom.bounds
    tree = STRtree(drawn) if drawn else None
    xs = np.linspace(x0, x1, 82)[1:-1]
    whole = under = run = longest = 0.0
    for x in xs:
        cut = LineString([(x, y0 - 1), (x, y1 + 1)]).intersection(geom)
        parts = sorted((g.bounds[1], g.length) for g in getattr(cut, "geoms", [cut]) if not g.is_empty and g.length)
        covered = []
        for top, length in parts:
            over = LineString([(x, top - 1000), (x, top - 0.5)])
            covered.append(tree is not None and any(drawn[j].intersection(over).length > 1.0
                                                    for j in tree.query(over, predicate="intersects")))
            whole += length
            under += length * covered[-1]
        run = run + (xs[1] - xs[0]) if parts and not covered[0] else 0.0
        longest = max(longest, run)
    return (under / whole if whole else 0.0), longest


def _depth_in(pt, geom) -> tuple[float, float]:
    """How far below a region's top a label is (0 for one beside it), and how
    thick the region is there or on the average, the more of the two, in inches."""
    x0, y0, x1, y1 = geom.bounds
    mean = _mean_thickness(geom)
    cut = LineString([(pt.x, y0 - 1), (pt.x, y1 + 1)]).intersection(geom)
    if cut.is_empty:
        return 0.0, mean
    top, base = cut.bounds[1], cut.bounds[3]
    return (min(pt.y, base) - top) / 72, max((base - top) / 72, mean)


def _mean_thickness(geom) -> float:
    x0, _, x1, _ = geom.bounds
    return geom.area / max(x1 - x0, 1e-6) / 72


def _buried(i: int, regions: list[dict], tree) -> bool:
    """Whether region `i` lies under other beds, not a cover's thin ones, along
    most of its length: its top is a contact and not the land surface."""
    geom = regions[i]["geom"]
    x0, y0, x1, y1 = geom.bounds
    under = []
    for x in np.linspace(x0, x1, 14)[1:-1]:
        cut = LineString([(x, y0 - 1), (x, y1 + 1)]).intersection(geom)
        if not cut.is_empty:
            over = tree.query(LineString([(x, cut.bounds[1] - 6), (x, cut.bounds[1] - 2)]), predicate="intersects")
            under.append(any(j != i and not regions[j]["geom"].covers(geom) and
                             _mean_thickness(regions[j]["geom"]) > OVER_COVER_IN for j in over))
    return bool(under) and float(np.mean(under)) > 0.5


def _over_surface(pt, geom) -> bool:
    """Whether a label inside a region stands on the land surface over it: its
    ink runs into the surface line and the region's outline goes round it.
    Bulletin 1137 B's Qs, over a dune on 2,000 ft of Navajo sandstone, was
    so the only label in the sandstone, whose own three stand clear of it."""
    x0, y0, x1, y1 = geom.bounds
    cut = LineString([(pt.x, y0 - 1), (pt.x, y1 + 1)]).intersection(geom)
    if cut.is_empty:
        return False
    top, base = cut.bounds[1], cut.bounds[3]
    return pt.y - top < OVER_IN * 72 and base - top > THICK_IN * 72


SAME_LABEL_IN = 0.15   # two readings of one symbol this close are one printed label (OCR and the model both read it)


def _printed_inside(hits: list) -> dict[str, int]:
    """How many printed labels of each symbol there are among `hits`: points
    of one symbol within SAME_LABEL_IN of each other count once."""
    seen: dict[str, list] = {}
    for pt, sym in hits:
        pts = seen.setdefault(sym, [])
        if all(pt.distance(q) > SAME_LABEL_IN * 72 for q in pts):
            pts.append(pt)
    return {sym: len(pts) for sym, pts in seen.items()}


def pick_label(hits: list, geom) -> str:
    """The symbol for a polygon holding several labels: the commonest; between
    equally common ones, the one printed nearest the polygon's middle. (It was
    `max(set(...))`, whose ties fall by string hash: OF-98-03's Jm/Je region
    changed name from run to run.)"""
    count: dict[str, int] = {}
    for _, sym in hits:
        count[sym] = count.get(sym, 0) + 1
    top = max(count.values())
    mid = geom.representative_point()
    return min((mid.distance(pt), sym) for pt, sym in hits if count[sym] == top)[1]


def borrow_labels(regions: list[dict], out: list) -> list[dict]:
    """Fill the unlabeled entries of `out` (None) from labeled regions' colors."""
    # An unlabeled region takes a label only from a labeled region of nearly the
    # same color, and only if no differently-labeled region is about as close:
    # units in one color family (Dakota and Mancos greens) must not borrow each
    # other's names. Line drawings (all white) and paper never borrow.
    labs = [_lab(r["rgb"]) for r in regions]
    for i, r in enumerate(regions):
        if out[i]:
            continue
        near: dict[str, float] = {}
        for j, o in enumerate(out):
            if o and o["how"] == "label":
                d = float(np.linalg.norm(labs[i] - labs[j]))
                near[o["symbol"]] = min(near.get(o["symbol"], 1e9), d)
        best = sorted(near.items(), key=lambda kv: kv[1])
        white = r.get("paper") or (labs[i][0] > 92 and abs(labs[i][1]) < 4 and abs(labs[i][2]) < 4)
        if (best and best[0][1] < BORROW_DELTA_E and not white and
                (len(best) == 1 or best[1][1] > best[0][1] + BORROW_MARGIN)):
            out[i] = {"symbol": best[0][0], "how": "region_colour"}
        else:
            out[i] = {"symbol": None, "how": "unmatched"}
    return out


BORROW_DELTA_E = 6.0
BORROW_MARGIN = 6.0


def _paper_swatch(lab: np.ndarray) -> bool:
    """A swatch that is the paper: a unit printed uncolored, or a box read white (namecheck.by_colour)."""
    return bool(lab[0] > SWATCH_PAPER_L and np.hypot(lab[1], lab[2]) < SWATCH_PAPER_CHROMA)


def _lab(rgb) -> np.ndarray:
    px = np.array([[np.clip(np.array(rgb) * 255, 0, 255)]], dtype=np.uint8)
    lab = cv2.cvtColor(px, cv2.COLOR_RGB2LAB)[0, 0].astype(float)
    return np.array([lab[0] * 100 / 255, lab[1] - 128, lab[2] - 128])
