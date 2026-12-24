"""Straight lines of a given length that stop at both ends: a section's line
on a map plate where none of its letters could be read.

Most sections with no line have one printed (PLAN.md, 2026-12-15): a
hairline of the weight of the township grid, across colored units and
contours, on a scan of the 1920s to 1960s. The tracer's thin-line ink holds
nearly all of such a line (a median 96% of 48 lines found by eye, with 6% of
the plate inked), and the length search (`labels.straight_lines`) still
misses it: it drops every piece shorter than a fifth of the line before it
joins pieces, and a long line leaves a quarter-degree bin of the
probabilistic transform within a few inches. It had 6 of the 48 among its
first twelve lines (2026-12-17).

Here the standard transform (`cv2.HoughLinesWithAccumulator`, once a plate:
its votes do not depend on the section) gives the strongest straight lines
of the plate's thin ink at a sixteenth of a degree. Along each, a window of
the length wanted is slid and scored by

- the share of it on ink,
- less the ink beside it, 0.04 in to either side: a hairline is thin, a
  pattern or a block of type is not,
- less half the ink that runs on past its ends: a section line stops, a
  grid line or a neatline does not.

The best window on each line is a candidate; candidates along the same line
are one. `tools/line_finders.py` scores this against the lines found by eye
and the lines the ground has confirmed.
"""

import math
import os

import cv2
import numpy as np
import pymupdf

from .pdfgeom import PT_PER_IN as IN
from .raster import TooLarge, kept, render

# On unless turned off (BSGX_WINDOW_LINES=off): its lines are offered to the
# ground as a line known by its length alone is, for sections that would
# otherwise have none, and one is taken only with the section's letter read
# at an end (check.py). In the live trials of 2026-12-17, 5 lines gained over
# 84 maps, all right; the wrong lines the ground let in had no letter read.
ON = os.environ.get("BSGX_WINDOW_LINES", "on") != "off"
TRIED = 3               # a section's best lines of its length offered to the ground, one after another

DPI = 150               # the tracer's (vtrace.TRACE_DPI): its thin-line ink is made for this
ANGLES = 2880           # steps of the half turn: a sixteenth of a degree
VOTES_LEAST_IN = 1.0    # a line of the plate needs this much ink on it to be one
VOTES_SHARE = 0.3       # ... and, for a section, votes for this share of the length wanted
PEAKS_MOST = 800        # the strongest lines looked along, for a section
TOL = 0.05              # windows from this much shorter to this much longer than the length wanted
COVER_LEAST = 0.55      # a window less on ink than this is no line
BESIDE_IN = 0.04        # how far to either side a hairline's neighbors are looked at
BEYOND_IN = 0.4         # how far past each end ink that runs on is counted
FRAME_PAD_IN = 0.3      # a section's own frame, and this much round it, is not searched
REFINE = 1              # each window's ends moved to where the ink along its line starts and stops
GAP_IN = 0.1            # ... a gap in the ink up to this long bridged
REFINED_RANGE = (0.9, 1.1)   # ... kept where the inked run is this share of the length wanted


def _plate(page: pymupdf.Page, exclude: list) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The plate's thin ink (and that grown a pixel, which a line's samples
    are read on: scans bow), with the frames in `exclude` blanked, and the
    strongest straight lines of it as rows of (rho, theta, votes), most
    votes first. Worked out once a plate and set of frames, and kept with
    the plate's picture (raster.kept)."""
    from .lines import linework
    from .vtrace import thin_linework

    img = render(page, DPI)
    s = DPI / 72.0
    rects = tuple(tuple(round(v, 1) for v in pymupdf.Rect(r)) for r in exclude or [])

    def make():
        thin, _ = thin_linework(img, DPI, thick=False)
        heavy, _ = linework(img, thick=False)
        ink = thin | heavy
        for r in rects:
            # A section's own frame lines are straight and of its length.
            g = (pymupdf.Rect(r) + (-FRAME_PAD_IN * IN, -FRAME_PAD_IN * IN, FRAME_PAD_IN * IN, FRAME_PAD_IN * IN)) \
                & page.rect
            ink[int(g.y0 * s):int(g.y1 * s), int(g.x0 * s):int(g.x1 * s)] = False
        u8 = ink.astype(np.uint8) * 255
        found = cv2.HoughLinesWithAccumulator(u8, 1, np.pi / ANGLES, int(VOTES_LEAST_IN * DPI))
        peaks = np.zeros((0, 3)) if found is None else np.asarray(found, float).reshape(-1, 3)
        near = cv2.dilate(u8, np.ones((3, 3), np.uint8)) > 0
        return ink, near, peaks

    return kept(img, ("line windows", rects, ANGLES, VOTES_LEAST_IN), make)


def _best_window(ink: np.ndarray, near: np.ndarray, rho: float, theta: float, L_px: float,
                 tol: float) -> tuple | None:
    """The best window of about L_px along one line: (score, cover, (x, y), (x, y)) in pixels, or None."""
    h, w = ink.shape
    side = max(4, int(BESIDE_IN * DPI))
    beyond = max(1, int(BEYOND_IN * DPI))
    D = int(math.hypot(h, w)) + 2
    t = np.arange(-D, D + 1, dtype=float)
    c, s = math.cos(theta), math.sin(theta)
    fx, fy = rho * c - t * s, rho * s + t * c
    xs, ys = np.rint(fx).astype(int), np.rint(fy).astype(int)
    inside = (xs >= side) & (xs < w - side) & (ys >= side) & (ys < h - side)
    if inside.sum() < L_px * (1 - tol):
        return None
    xs, ys, fx, fy = xs[inside], ys[inside], fx[inside], fy[inside]
    on = near[ys, xs]
    n = len(on)
    beside = 0.5 * (ink[np.rint(fy + side * c).astype(int), np.rint(fx + side * s).astype(int)].astype(float) +
                    ink[np.rint(fy - side * c).astype(int), np.rint(fx - side * s).astype(int)])
    cs = np.concatenate([[0.0], np.cumsum(on)])
    cb = np.concatenate([[0.0], np.cumsum(beside)])
    best = None
    for W in sorted({int(L_px * f) for f in (1 - tol, 1 - tol / 2, 1.0, 1 + tol / 2, 1 + tol)}):
        if W < 2 or W >= n:
            continue
        a = np.arange(0, n - W)
        cover = (cs[a + W] - cs[a]) / W
        left = (cs[a] - cs[np.maximum(a - beyond, 0)]) / beyond
        right = (cs[np.minimum(a + W + beyond, n)] - cs[a + W]) / beyond
        score = cover - (cb[a + W] - cb[a]) / W - 0.5 * (left + right)
        i = int(np.argmax(np.where(cover >= COVER_LEAST, score, -9.0)))
        if cover[i] >= COVER_LEAST and (best is None or score[i] > best[0]):
            best = (float(score[i]), float(cover[i]), (float(xs[i]), float(ys[i])),
                    (float(xs[i + W - 1]), float(ys[i + W - 1])))
    return best


def _refined(near: np.ndarray, a: tuple, b: tuple, L_px: float) -> tuple | None:
    """A window's ends moved to where the ink along its line starts and
    stops: the inked run holding the window's middle, gaps up to GAP_IN
    bridged, looked for up to a third of the length past each end. None
    where that run is not of about the length wanted (the line runs on
    into other ink, or the window spanned gaps).

    The window's ends are where its score is best, and that is not where
    the line ends: on the lines confirmed by the ground they were 0.4 in
    off (median), and a drawing laid along a line 0.4 in out is 10 mm off
    on paper, a fail however well its shape fits."""
    h, w = near.shape
    a, b = np.asarray(a, float), np.asarray(b, float)
    span = float(np.hypot(*(b - a)))
    if span < 2:
        return None
    u = (b - a) / span
    t = np.arange(-L_px / 3, span + L_px / 3)
    x, y = np.rint(a[0] + t * u[0]).astype(int), np.rint(a[1] + t * u[1]).astype(int)
    inside = (x >= 0) & (x < w) & (y >= 0) & (y < h)
    on = np.zeros(len(t), bool)
    on[inside] = near[y[inside], x[inside]]
    mid = int(np.argmin(np.abs(t - span / 2)))
    idx = np.flatnonzero(on)
    if len(idx) == 0:
        return None
    gap = max(2, int(GAP_IN * DPI))
    breaks = np.flatnonzero(np.diff(idx) > gap)
    starts, ends = np.r_[idx[0], idx[breaks + 1]], np.r_[idx[breaks], idx[-1]]
    k = int(np.searchsorted(ends, mid))
    if k >= len(starts) or starts[k] > mid:
        return None
    lo, hi = t[starts[k]], t[ends[k]]
    if not REFINED_RANGE[0] <= (hi - lo) / L_px <= REFINED_RANGE[1]:
        return None
    return (float(a[0] + lo * u[0]), float(a[1] + lo * u[1])), (float(a[0] + hi * u[0]), float(a[1] + hi * u[1]))


def _along(p, q, tol_pt: float) -> bool:
    """Whether two lines (end, end) are one: the shorter's ends within tol_pt of the longer's course, most of it alongside."""
    (a, b), (c, d) = sorted((p, q), key=lambda l: -math.dist(l[0], l[1]))
    a, b, c, d = (np.asarray(v, float) for v in (a, b, c, d))
    L = float(np.hypot(*(b - a)))
    if L < 1:
        return False
    u = (b - a) / L
    off = [abs(u[0] * (v - a)[1] - u[1] * (v - a)[0]) for v in (c, d)]
    t = sorted(float(u @ (v - a)) for v in (c, d))
    return max(off) < tol_pt and (min(t[1], L) - max(t[0], 0.0)) >= 0.8 * (t[1] - t[0])


def window_lines(page: pymupdf.Page, length_pt: float, exclude: list | None = None, n: int = 3,
                 tol: float | None = None) -> list[dict]:
    """The best `n` straight lines of about `length_pt` on a plate that stop
    at both ends, best first: {"ends": [[x, y], [x, y]] in page points,
    "length_pt", "score", "cover"}. `exclude`: frames not to search (the
    sections printed on the plate)."""
    tol = TOL if tol is None else tol
    if length_pt < 0.5 * IN:
        return []
    try:
        ink, near, peaks = _plate(page, exclude or [])
    except TooLarge:        # I-514-B's plate 8, re-laid 13 ft wide
        return []
    s = DPI / 72.0
    L_px = length_pt * s
    peaks = peaks[peaks[:, 2] >= VOTES_SHARE * L_px][:PEAKS_MOST]
    found = []
    for rho, theta, _ in peaks:
        got = _best_window(ink, near, float(rho), float(theta), L_px, tol)
        if got:
            found.append(got)
    out: list[dict] = []
    for score, cover, a, b in sorted(found, key=lambda g: -g[0]):
        moved = _refined(near, a, b, L_px) if REFINE else None
        a, b = moved or (a, b)
        ends = [[a[0] / s, a[1] / s], [b[0] / s, b[1] / s]]
        if any(_along(ends, o["ends"], 0.08 * IN) for o in out):
            continue
        out.append({"ends": ends, "length_pt": round(math.dist(*ends), 1), "score": round(score, 3),
                    "cover": round(cover, 3), "refined": bool(moved)})
        if len(out) >= n:
            break
    return out


REACH_IN = 1.0          # how far to either side of where the ground puts a line its ink is looked for
REACH_STEP_IN = 0.02
NEAR_COVER = 0.6        # a line looked for near one place is taken for ink with this much of it


def line_near(page: pymupdf.Page, ends: list, length_pt: float, exclude: list | None = None) -> dict | None:
    """The straight line drawn nearest to where one is expected (`ends`, page
    points): of all that start and end within an inch to the side of there,
    the one most on thin ink with least beside it; its ends where that ink
    starts and stops. As `window_lines` gives one, or None where there is none."""
    try:
        ink, near, _ = _plate(page, exclude or [])
    except TooLarge:
        return None
    s = DPI / 72.0
    a, b = (np.asarray(e, float) * s for e in ends)
    L = float(np.hypot(*(b - a)))
    if L < 0.5 * DPI:
        return None
    u = (b - a) / L
    v = np.array([-u[1], u[0]])
    h, w = ink.shape
    off = np.arange(-REACH_IN, REACH_IN + 1e-6, REACH_STEP_IN) * DPI
    t = np.linspace(0.0, 1.0, int(min(400, max(120, L / 3))))
    side = max(4, int(BESIDE_IN * DPI))
    x = np.rint(a[0] + (b[0] - a[0]) * t + v[0] * (off[:, None, None] * (1 - t) + off[None, :, None] * t)).astype(np.int32)
    y = np.rint(a[1] + (b[1] - a[1]) * t + v[1] * (off[:, None, None] * (1 - t) + off[None, :, None] * t)).astype(np.int32)
    inside = (x >= side) & (x < w - side) & (y >= side) & (y < h - side)
    x, y = np.clip(x, side, w - side - 1), np.clip(y, side, h - side - 1)
    on = near[y, x] & inside
    dx, dy = int(round(side * v[0])), int(round(side * v[1]))
    beside = 0.5 * (ink[y + dy, x + dx].astype(np.float32) + ink[y - dy, x - dx])
    cover = on.mean(axis=2)
    score = np.where(cover >= NEAR_COVER, cover - beside.mean(axis=2), -9.0)
    i, j = np.unravel_index(int(np.argmax(score)), score.shape)
    if score[i, j] <= 0:
        return None
    p, q = a + v * off[i], b + v * off[j]
    moved = _refined(near, tuple(p), tuple(q), length_pt * s)
    p, q = moved or (p, q)
    got = [[float(p[0] / s), float(p[1] / s)], [float(q[0] / s), float(q[1] / s)]]
    return {"ends": got, "length_pt": round(math.dist(*got), 1), "score": round(float(score[i, j]), 3),
            "cover": round(float(cover[i, j]), 3), "refined": bool(moved)}
