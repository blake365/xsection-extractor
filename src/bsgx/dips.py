"""Strike and dip symbols on a born-digital plate (STRIKE_DIP.md).

An inclined-bedding symbol is a bar along the strike and a tick about a third
as long, square to it from its middle, on the side the bed dips to, with the
dip as a number by the tick. Foliations are drawn with a filled or open
triangle for the tick, joints with a small box. The plate's strokes are read
as they were drawn, so where a symbol is found its direction is exact; what
can go wrong is what it is taken for."""

import math
import re
from collections import defaultdict

import numpy as np
import pymupdf
from scipy.spatial import cKDTree

from .pdfgeom import drawings, subpaths

BAR_PT = (5.0, 32.0)          # a bar's length on paper
TICK_SHARE = (0.1, 0.62)      # a tick's length as a share of its bar's
NUMBER_PT = 16.0              # how far from the tick's end a dip's middle may be
SAME_BAR = 0.08               # one map draws a kind of symbol at one size, within this share
MIN_OF_A_SIZE = 4             # so many bars of a size with a number, or it is taken for other linework
_NUM = re.compile(r"^(\d{1,2})°?$")


def shapes(page: pymupdf.Page) -> dict:
    """What a symbol can be made of: the page's small paths, as (filled,
    width, points), and the whole numbers of 1 to 90 that stand alone."""
    paths = []
    for d in drawings(page):
        if len(d["items"]) > 400:              # one path can hold many symbols; a contour is longer than this
            continue
        for path in subpaths(d):
            x, y = zip(*path)
            if len(path) > 40 or max(max(x) - min(x), max(y) - min(y)) > BAR_PT[1]:
                continue
            paths.append(("f" in d["type"], d.get("width") or 0.0, path))
    nums = []
    for x0, y0, x1, y1, word, *_ in page.get_text("words"):
        m = _NUM.match(word)
        if m and 1 <= int(m[1]) <= 90:
            nums.append(((x0 + x1) / 2, (y0 + y1) / 2, int(m[1])))
    return {"paths": paths, "numbers": nums}


def segments(paths: list) -> np.ndarray:
    """Every short straight stroke, and every thin filled box as its middle
    line: x0, y0, x1, y1, length, width."""
    out = []
    for filled, width, path in paths:
        if filled:
            pts = path[:-1] if len(path) > 1 and math.dist(path[0], path[-1]) < 0.05 else path
            if len(pts) != 4:
                continue
            a, b, c, d = (np.array(p) for p in pts)
            if np.hypot(*(b - a)) < np.hypot(*(c - b)):
                a, b, c, d = b, c, d, a
            ends, thick = ((a + d) / 2, (b + c) / 2), float(np.hypot(*(c - b)))
            if thick * 4 > np.hypot(*(ends[1] - ends[0])):
                continue
            pairs, width = [ends], thick
        elif len(path) <= 5:
            pairs = list(zip(path, path[1:]))
        else:
            continue
        for (x0, y0), (x1, y1) in pairs:
            length = math.hypot(x1 - x0, y1 - y0)
            if 0.8 < length < BAR_PT[1]:
                out.append((x0, y0, x1, y1, length, width))
    return np.array(out, dtype=float).reshape(-1, 6)


def outlined(paths: list) -> list[dict]:
    """Symbols drawn as one filled outline of the bar and its tick together.
    The longest edge is the bar's back; past the bar's thickness only the tick
    is left, and it stands at the middle."""
    out = []
    for filled, _, path in paths:
        pts = np.array(path[:-1] if len(path) > 1 and math.dist(path[0], path[-1]) < 0.05 else path, dtype=float)
        if not filled or not 7 <= len(pts) <= 14:
            continue
        nxt = np.roll(pts, -1, 0)
        long = np.hypot(*(nxt - pts).T)
        i = int(np.argmax(long))
        bar = float(long[i])
        if not BAR_PT[0] <= bar <= BAR_PT[1]:
            continue
        along = (nxt[i] - pts[i]) / bar
        square = np.array([-along[1], along[0]])
        s, h = (pts - pts[i]) @ along / bar, (pts - pts[i]) @ square / bar
        if abs(h.min()) > abs(h.max()):
            square, h = -square, -h
        tick = float(h.max())
        if h.min() < -0.03 or s.min() < -0.05 or s.max() > 1.05 or not TICK_SHARE[0] < tick < TICK_SHARE[1]:
            continue
        thin = tick * 0.6                       # the bar is thinner than this, the tick reaches past it
        if (((h > 0.15) & (h < thin)) | ((h > thin) & (np.abs(s - 0.5) > 0.13))).any() or (h > thin).sum() > 4:
            continue
        w = s[h > thin]
        mark = "triangle" if len(w) == 1 else "tick"
        if w.max() - w.min() > 0.18:            # as wide as that at its end it is a box
            continue
        # and both ends of the bar are there, thin
        if not ((s < 0.05).sum() >= 2 and (s > 0.95).sum() >= 2):
            continue
        mid = pts[i] + along * bar / 2
        out.append({"x": float(mid[0]), "y": float(mid[1]), "way": (float(square[0]), float(square[1])),
                    "bar": bar, "tick": tick * bar, "width": 0.0, "vertical": False, "mark": mark})
    return out


def bars(segs: np.ndarray) -> list[dict]:
    """Each bar with a tick square to it from its middle."""
    if len(segs) < 2:
        return []
    ends = np.vstack([segs[:, :2], segs[:, 2:4]])
    far = np.vstack([segs[:, 2:4], segs[:, :2]])
    of = np.tile(np.arange(len(segs)), 2)
    tree, out, seen = cKDTree(ends), [], set()
    for i in np.flatnonzero((segs[:, 4] >= BAR_PT[0]) & (segs[:, 4] <= BAR_PT[1])):
        x0, y0, x1, y1, length, width = segs[i]
        mid, along = np.array([(x0 + x1) / 2, (y0 + y1) / 2]), np.array([x1 - x0, y1 - y0]) / length
        ticks = []
        for j in tree.query_ball_point(mid, max(0.5, 0.09 * length)):
            k, tick = of[j], segs[of[j], 4]
            if k == i or not TICK_SHARE[0] * length < tick < TICK_SHARE[1] * length:
                continue
            way = (far[j] - ends[j]) / tick
            if abs(way @ along) < 0.1:
                ticks.append((way, tick))
        if not ticks:
            continue
        way, tick = ticks[0]
        both = any(w @ way < -0.9 for w, _ in ticks)      # a tick on both sides: a vertical bed
        key = (round(mid[0], 0), round(mid[1], 0), round(float(way[0]), 1), round(float(way[1]), 1))
        if key in seen:
            continue
        seen.add(key)
        out.append({"x": float(mid[0]), "y": float(mid[1]), "way": (float(way[0]), float(way[1])),
                    "bar": float(length), "tick": float(tick), "width": float(width), "vertical": both})
    return out


def _mark(found: list[dict], paths: list) -> None:
    """What stands on each bar: a plain tick (bedding), or a tick with a
    triangle or a box drawn at it (foliation, joints; the map's explanation
    says which). Filled or open, a triangle has three corners."""
    at, kind = [], []
    for _, _, path in paths:
        pts = list(dict.fromkeys((round(x, 2), round(y, 2)) for x, y in path))
        if len(pts) not in (3, 4) or len(path) < len(pts):
            continue
        p = np.array(pts)
        # an area, not a stroke with a bend in it
        x, y = p.T
        area = abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1))) / 2
        size = float(np.ptp(p, 0).max())
        if size < 1.0 or size > 12 or area < 0.2 * size * size:
            continue
        at.append(p.mean(0))
        kind.append(("triangle" if len(pts) == 3 else "box", size))
    tree = cKDTree(at) if at else None
    for s in found:
        if "mark" in s:
            continue
        s["mark"] = "tick"
        if tree is None:
            continue
        mid = np.array([s["x"], s["y"]]) + np.array(s["way"]) * s["tick"] * 0.4
        for j in tree.query_ball_point(mid, max(1.0, 0.45 * s["tick"])):
            if 0.4 * s["tick"] < kind[j][1] < 2.5 * s["tick"]:
                s["mark"] = kind[j][0]
                break


def _give_numbers(found: list[dict], nums: list) -> None:
    """Each symbol the nearest number on its tick's side, each number once."""
    if not found or not nums:
        return
    tree = cKDTree([n[:2] for n in nums])
    pairs = []
    for i, s in enumerate(found):
        if s["vertical"]:
            continue
        way = np.array(s["way"])
        tip = np.array([s["x"], s["y"]]) + way * s["tick"]
        for q in tree.query_ball_point(tip, NUMBER_PT):
            d = np.array(nums[q][:2]) - tip
            ahead = float(d @ way)
            if ahead + s["tick"] > -4.0:
                pairs.append((float(np.hypot(*d)) + max(0.0, -ahead), i, q))
    has, used = set(), set()
    for _, i, q in sorted(pairs):
        if i not in has and q not in used:
            has.add(i)
            used.add(q)
            found[i]["dip"] = nums[q][2]


def read(page: pymupdf.Page) -> list[dict]:
    """The plate's strike and dip symbols (`from_shapes`)."""
    return from_shapes(shapes(page))


def from_shapes(got: dict) -> list[dict]:
    """The plate's strike and dip symbols, in page points: the bar's middle,
    the way down dip on the page, the dip where one is printed. A size of bar
    that hardly ever has a number is linework of another kind."""
    found = bars(segments(got["paths"])) + outlined(got["paths"])
    _mark(found, got["paths"])
    _give_numbers(found, got["numbers"])
    by_size: dict[int, int] = defaultdict(int)
    for s in found:
        by_size[round(math.log(s["bar"]) / SAME_BAR)] += "dip" in s
    out = []
    for s in found:
        k = round(math.log(s["bar"]) / SAME_BAR)
        if sum(by_size.get(k + o, 0) for o in (-1, 0, 1)) >= MIN_OF_A_SIZE:
            out.append(s)
    return out
