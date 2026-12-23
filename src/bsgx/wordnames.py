"""Rock that a section names in words ("Jurassic rocks, undivided") and by no symbol.

Beds under a colored drawing are often left uncolored, with their names
printed on them in words, and the legend has no entry for them: I-2108 C's
"Jurassic rocks undivided", C-58 A's Tropic Shale, Dakota Formation and
Jurassic rocks. Being one color they come out of `regions.segment` as one
region without a name. A vision model reads the names (`vision.rock_names`);
here each is put on the region it stands in, and a region with several is
divided between them by the lines drawn in it (`divide`).

`regions.region_labels` doesn't divide such a region well: it blanks the ink
under printed words, so a contact that a name is printed over is open there,
and it has to stand on any drawing, where here several names say that there
are beds to part. A name is given only where the drawing bears it out; the
rules are in `name_in_words`.
"""

import re

import cv2
import numpy as np
import pymupdf
from scipy import ndimage
from scipy.spatial import cKDTree
from shapely.geometry import Point, Polygon

from . import brokenlines, geology
from .regions import DPI, MIN_REGION_IN2, ROCK_NAMED, _text_mask

WINDOW_IN = 7.0              # a picture no wider than this is shown a vision model at 200 dpi without being shrunk
BESIDE_IN, OVER_IN = 1.5, 0.7       # ... with this much round the word that says a rock is named there
LINE_IN = 0.35               # ... and the words of its printed line, this far from each other at the most, whole

WHOLE = re.compile(r"\brocks\b|^pre\b", re.I)    # a name for all that is there: Jurassic rocks, undivided
BETWEEN_IN, BETWEEN = 0.05, 0.10    # another region this thick between two parts of a region, along this share of its width

FAINT = 12.0                 # ink this much darker than what is round it (Lab L, black-hat) is a line's if part of it is darker
THROUGH_TEXT_IN = 0.12       # ink unbroken this far in one direction is a line, also under a word: no letter has such a stroke
STROKE_IN = 0.05             # the shortest dash
SLIM = 2.2                   # ... and it is this many times as long as wide
LETTER_IN = 0.15             # a steep stroke shorter than this is a letter's
TURNS = ((0.10, 30.0), (0.25, 20.0), (9.0, 14.0))       # degrees two dashes can point past each other, by the inches between
GAP_IN = 0.35                # the most between two dashes ...
TEXT_GAP_IN, IN_TEXT = 3.5, 0.6     # ... or this much, where this share of it is under words
OUT_IN = 0.22                # a line that ends this near another, or the region's edge, goes on to it
SAME_BED = 0.8               # two parts either side of an upright line with this share of their edges on it in common: one bed
INSIDE_IN = 0.5              # a line this long left inside a part: more than one bed
SLIVER_IN = 0.08             # a part along a region's foot thinner than this is what the section's base line cuts off
UNLIKE, UNLIKE_IN = 20.0, 0.10      # Lab color this far from what is round the name, over a patch this wide: not what the name is on
UNLIKE_IN2 = 0.2             # ... where there is this much of it: a thrust's name in spaced letters is 0.12 (PP 238 H)
CONTACT = 0.5                # the share of a part's width along which another part lies right above or below it


def _nameless(a: dict | None) -> bool:
    """Whether a region has no name, or labels in it that say it is several units."""
    return not (a and (a.get("symbol") or a.get("printed"))) or geology.undivided(a)


def name_windows(regions: list[dict], attribution: list, words: list, frame: pymupdf.Rect) -> list[pymupdf.Rect]:
    """The parts of a section to read for rocks named in words: round the words
    (`ROCK_NAMED`) printed in regions that no label or color has named, or
    that hold the labels of several units, with the rest of their printed line:
    "Paleozoic and/or Cretaceous rocks" is 3 in long (PP 461 A), and a name cut
    off by a picture's edge isn't read."""
    unnamed = [r["geom"] for r, a in zip(regions, attribution) if _nameless(a)]
    at = sorted((w for w in words if ROCK_NAMED.search(str(w[4])) and
                 any(g.contains(Point((w[0] + w[2]) / 2, (w[1] + w[3]) / 2)) for g in unnamed)), key=lambda w: w[0])
    out: list[pymupdf.Rect] = []
    for w in at:
        box = pymupdf.Rect(w[:4]) + (-BESIDE_IN * 72, -OVER_IN * 72, BESIDE_IN * 72, OVER_IN * 72)
        line = _printed_line(w, words)
        box |= line + (-LINE_IN * 72, 0, LINE_IN * 72, 0)
        if out and box.x0 < out[-1].x1 and (out[-1] | box).width <= WINDOW_IN * 72:
            out[-1] |= box
        else:
            out.append(box)
    return [b & frame for b in out if not (b & frame).is_empty]


def _printed_line(w, words: list) -> pymupdf.Rect:
    """The words printed on one line with a word, no further from each other
    than spaced lettering puts them."""
    line, more = pymupdf.Rect(w[:4]), True
    level = [pymupdf.Rect(o[:4]) for o in words if min(o[3], w[3]) - max(o[1], w[1]) > 0.5 * min(o[3] - o[1], w[3] - w[1])]
    while more:
        beside = [o for o in level if o.x0 < line.x1 + LINE_IN * 72 and o.x1 > line.x0 - LINE_IN * 72
                  and (o.x0 < line.x0 or o.x1 > line.x1)]
        more = bool(beside)
        for o in beside:
            line = pymupdf.Rect(min(line.x0, o.x0), line.y0, max(line.x1, o.x1), line.y1)
    return line


def with_their_symbols(attribution: list, names: list, labels: list, new: list[dict]) -> tuple[list, list]:
    """The regions' names, and the names in words, once `new` units have been
    read with their symbols beside their names: a region labeled with such a
    symbol has its unit now, unless as many labels of other units are in it
    (PP 238 J's blank sheet under its thrust), and its other `labels` (Point,
    symbol) are names of it like the words."""
    name = {e["symbol"]: e["name"] for e in new}
    out = [a | {"symbol": a["printed"], "how": "label"}
           if a and not a.get("symbol") and a.get("printed") in name
           and a.get("own_labels", 1) > sum((a.get("other_labels") or {}).values()) else a for a in attribution]
    return out, names + [(pt, t, name[t]) for pt, t in labels if t in name]


def name_in_words(regions: list[dict], attribution: list, names: list, img: np.ndarray, frame: pymupdf.Rect,
                  words: list) -> tuple[list[dict], list]:
    """The regions and their names, with the ones without a name (`_nameless`)
    that have a rock's name printed in them in words named by it. `names` are
    (Point, symbol, name), the symbol a legend unit's or the name itself;
    `img` is the frame's picture at `DPI`.

    A region with one name takes it: the whole of it where it has a color of
    its own, and so is one unit, or where the name is one for all that is there
    ("Pre-Mississippian rocks"); else what the lines in it leave round the
    name. Not a region with another drawn between two parts of it over a tenth
    of its width: Bulletin 1147-F E's "Tertiary rocks" stand on its basement,
    and the blank sheet under that is one region with them round its end. What
    is of another color than round the name stays without it (`_unlike`):
    GQ-438 A's patterned lava beside its blank "Pre-Tertiary rocks".

    A region with several names is divided by the lines in it (`divide`) and
    each part takes the name in it, if it is one. A part is left without its
    name where a line still runs through it, or where no other part lies right
    above or below it: PP 495-C L names beds in the blank sheet under its
    drawing, and nothing but drill holes stands between them. A part without a
    name is rock where a line is drawn under it (C-90 B's beds right of its
    fault), else what the region was: C-95 B's Kayenta Formation has blank
    sheet below it."""
    out_r, out_a = [], []
    s = img.shape[1] / frame.width

    def px(geom):
        return np.round((np.array(geom.exterior.coords) - (frame.x0, frame.y0)) * s).astype(np.int32)

    # a region's outline goes round the ones inside it: a name is the smallest's it is in
    held: dict[int, list] = {}
    for pt, sym, name in names:
        around = [k for k, r in enumerate(regions) if r["geom"].contains(pt)]
        if around:
            held.setdefault(min(around, key=lambda k: regions[k]["geom"].area), []).append((pt, sym, name))
    given = {"how": "printed_name", "inside": True}
    for k, (r, a) in enumerate(zip(regions, attribution)):
        inside = held.get(k, []) if _nameless(a) else []
        syms = {sym for _, sym, _ in inside}
        if not inside:
            out_r.append(r)
            out_a.append(a)
            continue
        x0, y0, x1, y1 = (int(v) for v in (*(px(r["geom"]).min(axis=0) - 2).clip(0), *px(r["geom"]).max(axis=0) + 3))
        mask, others = np.zeros(img.shape[:2], np.uint8), np.zeros(img.shape[:2], np.uint8)
        cv2.fillPoly(mask, [px(r["geom"])], 1)
        for j, other in enumerate(regions):
            if j != k and not (other["geom"].area > r["geom"].area and other["geom"].contains(r["geom"].representative_point())):
                cv2.fillPoly(others, [px(other["geom"])], 1)
        mask[others > 0] = 0
        # (OCR reads a dash of a contact as a word, "—")
        text = _text_mask(*mask.shape, frame, s, [w for w in words if re.search(r"[^\W_]", str(w[4]))])
        cut = np.s_[y0:y1, x0:x1]
        mask, others, text = mask[cut], others[cut], text[cut]
        spots = [((p.x - frame.x0) * s - x0, (p.y - frame.y0) * s - y0, sym) for p, sym, _ in inside]
        lone = len(syms) == 1 and not (a and geology.undivided(a))
        whole = lone and (not r.get("paper") or any(WHOLE.search(name) for _, _, name in inside))
        parts = [] if whole else divide(img[cut], mask, text, spots)
        if not parts:       # one unit, or not divided between its names (None)
            named = parts is not None and lone and _between(mask, others) < BETWEEN
            other = _unlike(img[cut], mask, text, spots) if named else None
            if not named or not other.any():
                out_r.append(r)
                out_a.append({"symbol": syms.pop()} | given if named else a)
                continue
            parts = [((mask > 0) & ~other, syms.pop(), True), (other, None, True)]
        for shape, sym, rock in parts:
            for geom in _polygons(shape, lambda x, y: (frame.x0 + (x + x0) / s, frame.y0 + (y + y0) / s)):
                out_r.append(r | {"geom": geom} | ({"undrawn": False, "undrawn_if_bare": False, "sheet_to_top": False} if rock else {}))
                out_a.append({"symbol": sym} | given if sym else {"symbol": None, "how": "unmatched"})
    return out_r, out_a


def _between(mask: np.ndarray, others: np.ndarray) -> float:
    """The share of a region's width with other regions between two parts of it."""
    m = mask > 0
    above = np.maximum.accumulate(m, axis=0)
    below = np.maximum.accumulate(m[::-1], axis=0)[::-1]
    between = ((others > 0) & above & below).sum(axis=0)
    return float((between[m.any(axis=0)] >= BETWEEN_IN * DPI).mean())


def _unlike(img: np.ndarray, mask: np.ndarray, text: np.ndarray, spots: list) -> np.ndarray:
    """What of a region is not of the color round the names in it: rock drawn
    in a pattern that came out as one region with the blank sheet beside it."""
    ok = ((mask > 0) & ~text).astype(np.float32)
    size = (0, 0), UNLIKE_IN / 2 * DPI
    much = cv2.GaussianBlur(ok, *size)
    lab = cv2.cvtColor(img, cv2.COLOR_RGB2LAB).astype(np.float32)
    lab = np.dstack([cv2.GaussianBlur(c * ok, *size) for c in cv2.split(lab)]) / np.maximum(much, 1e-3)[..., None]
    y, x = np.ogrid[:mask.shape[0], :mask.shape[1]]
    near = np.zeros_like(text)
    for px, py, _ in spots:
        near |= (np.abs(x - px) < 0.75 * DPI) & (np.abs(y - py) < 0.3 * DPI)
    near &= ok > 0
    if not near.any():
        return near
    far = (np.linalg.norm(lab - np.median(lab[near], axis=0), axis=2) > UNLIKE) & (mask > 0) & (much > 0.05)
    far = cv2.morphologyEx(far.astype(np.uint8), cv2.MORPH_OPEN, np.ones((int(UNLIKE_IN * DPI),) * 2, np.uint8))
    n, comp, stats, _ = cv2.connectedComponentsWithStats(far, connectivity=4)
    big = stats[:, 4] >= UNLIKE_IN2 * DPI * DPI
    big[0] = False
    return big[comp]


def _polygons(shape: np.ndarray, to_xy) -> list:
    out = []
    contours, _ = cv2.findContours(shape.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for c in contours:
        c = cv2.approxPolyDP(c, 1.5, True)[:, 0, :].astype(float)
        if len(c) < 3:
            continue
        g = Polygon([to_xy(x + 0.5, y + 0.5) for x, y in c]).buffer(0)
        out += [p for p in getattr(g, "geoms", [g])
                if p.geom_type == "Polygon" and p.area >= MIN_REGION_IN2 * 72 * 72]
    return out


def divide(img: np.ndarray, mask: np.ndarray, text: np.ndarray, spots: list) -> list[tuple] | None:
    """A region divided by the lines drawn in it: (mask, name or None, whether
    it is rock) of each part, at `DPI`. `spots` are the names in it, (x, y,
    name); a part with two has none. Rock is what gets a name and what has a
    line drawn under it: blank sheet below the last line is not. None where no
    part gets a name; empty where no line parts what lies above it from what
    lies below."""
    lines = _lines(img, mask, text)
    free = ((mask > 0) & (cv2.dilate(lines, np.ones((3, 3), np.uint8)) == 0)).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(free, connectivity=4)
    keep = stats[:, 4] >= MIN_REGION_IN2 * DPI * DPI / 2
    keep[0] = False
    if not keep.any():
        return None
    _, (iy, ix) = ndimage.distance_transform_edt(~keep[lab], return_indices=True)
    lab = np.where(mask > 0, lab[iy, ix], 0)
    h, w = lab.shape

    def names_in(lab):
        out: dict[int, set] = {}
        for x, y, name in spots:
            out.setdefault(int(lab[min(max(int(y), 0), h - 1), min(max(int(x), 0), w - 1)]), set()).add(name)
        out.pop(0, None)
        return out
    lab = _across_uprights(_no_sliver(lab), names_in(lab))
    named = names_in(lab)
    ids = [int(i) for i in np.unique(lab) if i]
    beside = {i: _neighbours(lab, i) for i in ids}
    level = {i: max(sum(up.values()), sum(down.values())) for i, (up, down) in beside.items()}
    if max(level.values()) < CONTACT:
        return []
    open_ = _left_inside(lab, lines)
    named = {i: next(iter(v)) for i, v in named.items() if len(v) == 1 and i not in open_ and level[i] >= CONTACT}
    if not named:
        return None
    rock = set(named) | {i for i, (_, down) in beside.items() if sum(down.values()) >= CONTACT}
    return [(lab == i, named.get(i), i in rock) for i in ids]


def _lines(img: np.ndarray, mask: np.ndarray, text: np.ndarray) -> np.ndarray:
    """The lines drawn in a region, their dashes joined end to end and their
    ends carried on to the next line or the region's edge; letters left out."""
    body = mask > 0
    ink = _ink(img, body)
    # ink under words stays where it runs on in one direction
    square = np.ones((3, 3), np.uint8)
    under = cv2.dilate(text.astype(np.uint8), square) & ink
    line = np.zeros_like(ink)
    for a in range(0, 180, 4):
        line |= cv2.morphologyEx(under, cv2.MORPH_OPEN, _rod(int(THROUGH_TEXT_IN * DPI), a))
    ink[text & (cv2.dilate(line, square) == 0)] = 0
    ink, ends = _strokes(ink)
    for d in brokenlines._dot_rows(brokenlines._marks(ink > 0, DPI)[1], DPI):
        cv2.polylines(ink, [np.round(d["pts"]).astype(np.int32)], False, 1, 2)
    if not ends:
        return ink & mask
    at, way, of = (np.array(v) for v in zip(*ends))
    worded = cv2.dilate(text.astype(np.uint8), np.ones((9, 9), np.uint8))
    h, w = ink.shape
    best: dict[int, tuple] = {}
    for i, near in enumerate(cKDTree(at).query_ball_point(at, TEXT_GAP_IN * DPI)):
        for j in near:
            if of[j] == of[i]:
                continue
            d = at[j] - at[i]
            gap = float(np.hypot(*d))
            a, b = (way[i] @ d / gap, -(way[j] @ d) / gap) if gap >= 3 else (-(way[i] @ way[j]),) * 2
            if min(a, b) < np.cos(np.radians(next(t for most, t in TURNS if gap < most * DPI))):
                continue
            if gap > GAP_IN * DPI:
                x, y = np.round(at[i] + np.linspace(0, 1, 40)[:, None] * d).astype(int).T
                if worded[y.clip(0, h - 1), x.clip(0, w - 1)].mean() < IN_TEXT:
                    continue
            cost = gap * (1 + 6 * (2 - a - b))
            if i not in best or cost < best[i][0]:
                best[i] = (cost, j)
    out = ink.copy()
    stop = (ink > 0) | ~body
    for i in range(len(at)):
        j = best.get(i, (0, -1))[1]
        if j >= 0 and best.get(j, (0, -1))[1] == i:
            if i < j:
                cv2.polylines(out, [np.round(_curve(at[i], way[i], at[j], way[j])).astype(np.int32)], False, 1, 2)
            continue
        for t in range(2, int(OUT_IN * DPI)):
            x, y = np.round(at[i] + way[i] * t).astype(int)
            if not (0 <= x < w and 0 <= y < h) or stop[y, x]:
                cv2.line(out, np.round(at[i]).astype(int).tolist(), (int(x), int(y)), 1, 2)
                break
    return out & mask


def _ink(img: np.ndarray, body: np.ndarray) -> np.ndarray:
    """The ink in a region, faint dashes whole (C-61 A's fade to the right):
    what is FAINT and touches what is dark enough for ink anywhere else."""
    light = cv2.cvtColor(img, cv2.COLOR_RGB2LAB)[..., 0]
    dark = cv2.morphologyEx(light, cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))
    dark[~ndimage.binary_dilation(body, iterations=2)] = 0
    lab, n = ndimage.label(dark > FAINT, structure=np.ones((3, 3)))
    sure = np.zeros(n + 1, dtype=bool)
    sure[np.unique(lab[dark > brokenlines.DARK])] = True
    sure[0] = False
    return sure[lab].astype(np.uint8)


def _rod(length: int, degrees: float) -> np.ndarray:
    r = length // 2
    dx, dy = r * np.cos(np.radians(degrees)), -r * np.sin(np.radians(degrees))
    k = np.zeros((2 * r + 1, 2 * r + 1), np.uint8)
    cv2.line(k, (round(r - dx), round(r - dy)), (round(r + dx), round(r + dy)), 1, 1)
    return k


def _strokes(ink: np.ndarray) -> tuple[np.ndarray, list]:
    """The ink without what is letters, and both ends of each stroke: where it
    is, the way it points and which stroke's it is. Dots stay, without ends."""
    n, lab, stats, _ = cv2.connectedComponentsWithStats(ink, connectivity=8)
    ends, letter = [], np.zeros(n, dtype=bool)
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        across = float(np.hypot(w, h))
        if across < STROKE_IN * DPI:
            continue
        ys, xs = np.nonzero(lab[y:y + h, x:x + w] == i)
        p = np.stack([xs + x, ys + y], axis=1).astype(float)
        if across < 2 * LETTER_IN * DPI:
            mid = p.mean(axis=0)
            along = np.linalg.svd(p - mid, full_matrices=False)[2][0]
            length = float(np.ptp((p - mid) @ along)) + 1
            if length < SLIM * area / length or (length < LETTER_IN * DPI and abs(along[1]) > 0.87):
                letter[i] = True
                continue
        t = p[:, 0] if w >= h else p[:, 1]
        for tip in (t <= t.min() + 1, t >= t.max() - 1):
            end = p[tip].mean(axis=0)
            b = p[np.hypot(*(p - end).T) < 0.14 * DPI]
            if len(b) < 3:
                continue
            mid = b.mean(axis=0)
            u = np.linalg.svd(b - mid, full_matrices=False)[2][0]
            ends.append((end, u if u @ (end - mid) >= 0 else -u, i))
    return np.where(letter[lab], 0, ink).astype(np.uint8), ends


def _curve(p: np.ndarray, u: np.ndarray, q: np.ndarray, v: np.ndarray) -> np.ndarray:
    """From one stroke's end to another's, bent as the ways they point meet;
    straight where they don't meet between them."""
    mid = (p + q) / 2
    ways = np.array([u, -v]).T
    if abs(np.linalg.det(ways)) > 0.02:
        c = p + u * np.linalg.solve(ways, q - p)[0]
        if 0 < (c - p) @ (q - p) < (q - p) @ (q - p):
            mid = c
    t = np.linspace(0, 1, 24)[:, None]
    return (1 - t) ** 2 * p + 2 * t * (1 - t) * mid + t * t * q


def _across_uprights(lab: np.ndarray, named: dict[int, set]) -> np.ndarray:
    """Parts joined that are one bed either side of an upright line (a drill
    hole, a fault without throw): their edges on it are the same."""
    parent = list(range(int(lab.max()) + 1))

    def root(i):
        while parent[i] != i:
            i = parent[i]
        return i
    a, b = lab[:, :-1], lab[:, 1:]
    ys, xs = np.nonzero((a != b) & (a > 0) & (b > 0))
    pairs = np.stack([a[ys, xs], b[ys, xs]], axis=1)
    for q in np.unique(pairs, axis=0):
        at = xs[(pairs == q).all(axis=1)]
        if len(at) < 0.04 * DPI or np.ptp(np.percentile(at, [5, 95])) > 4:
            continue
        x = int(np.median(at))
        edge = max((lab[:, max(0, x - 4)] == q[0]).sum(), (lab[:, min(lab.shape[1] - 1, x + 5)] == q[1]).sum())
        i, j = root(q[0]), root(q[1])
        both = named.get(i, set()) | named.get(j, set())
        if i != j and len(at) >= SAME_BED * edge and len(both) < 2:
            parent[j] = i
            named[i] = both
    return np.array([root(i) for i in range(len(parent))])[lab]


def _left_inside(lab: np.ndarray, lines: np.ndarray) -> set[int]:
    """The parts a line still runs through, more along than up; not the
    section's base line."""
    foot = int(SLIVER_IN * DPI) + 3
    lines = lines & np.vstack([lab[foot:] > 0, np.zeros((min(foot, len(lab)), lab.shape[1]), bool)])[:len(lab)]
    over, under = np.roll(lab, 6, axis=0), np.roll(lab, -6, axis=0)
    inside = ((lines > 0) & (over == under) & (over == lab) & (lab > 0)).astype(np.uint8)
    n, comp, stats, _ = cv2.connectedComponentsWithStats(cv2.dilate(inside, np.ones((3, 7), np.uint8)), connectivity=8)
    return {int(np.bincount(lab[(comp == i) & (inside > 0)]).argmax()) for i in range(1, n)
            if stats[i, 2] >= INSIDE_IN * DPI and stats[i, 3] < 1.7 * stats[i, 2]}


def _no_sliver(lab: np.ndarray) -> np.ndarray:
    """Without the sliver the section's base line cuts off a region's foot:
    given to what is above it."""
    m = lab > 0
    foot = m & ~np.vstack([m[1:], np.zeros((1, m.shape[1]), bool)])
    size, at_foot = np.bincount(lab.ravel()), np.bincount(lab[foot], minlength=int(lab.max()) + 1)
    thin = (at_foot > 0) & (size < SLIVER_IN * DPI * at_foot)
    thin[0] = False
    if not thin.any() or thin[np.unique(lab[m])].all():
        return lab
    _, (iy, ix) = ndimage.distance_transform_edt(~m | thin[lab], return_indices=True)
    return np.where(m, lab[iy, ix], 0)


def _neighbours(lab: np.ndarray, i: int) -> tuple[dict, dict]:
    """What lies right above a part and right below it: other parts, each with
    the share of its width it does so along."""
    m = lab == i
    cols = np.nonzero(m.any(axis=0))[0]
    top, bottom = m[:, cols].argmax(axis=0) - 1, lab.shape[0] - m[::-1][:, cols].argmax(axis=0)
    out = []
    for rows in (top, bottom):
        ok = (rows >= 0) & (rows < lab.shape[0])
        got = lab[rows[ok], cols[ok]]
        out.append({int(j): float((got == j).sum() / len(cols)) for j in np.unique(got) if j})
    return out[0], out[1]
