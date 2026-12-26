"""The course of a section's printed line on the map, as a vision model
follows it, fitted to the ink.

`vtrace` finds a line from its letters: a straight one, or one of legs. What it
takes for the line is off it where the printed line bends a little (Professional
Paper 1471's G), where a contact or a road runs near it, or where the letter
stands beside the line's end and not at it. Here the strip of the map along the
line, turned so that the line runs level and with rulers on it, is shown to a
vision model, which gives the points where the printed line begins, bends and
ends (`read`); each point is then moved to where the pieces between them lie
best on thin dark ink (`fitted`). Nothing found here is a section's line until
the ground agrees with it better than with the one it had (`check._course`).
"""

from __future__ import annotations

import hashlib
import math

import cv2
import numpy as np
import pymupdf

IN = 72.0
LEFT, TOP, GAP = 52, 24, 14          # px: the rulers' margins, and between rows
DRAWN_DPI = 220                      # the map is drawn at, before it is turned and made smaller
FINEST = 150.0                       # px an inch the strip is shown at, at most
ROWS_MOST = 3
SLACK = 0.015                        # a line's length is known to about this
# Of the picture, at most: (its longer side, its pixels, how fine rows are to
# bring it). Shown both, for each finds what the other does not: a hairline on
# a long line is seen only in the large one (WGQ-1775's H), and the small one is
# read to the pixel more often.
SIZES = ((1560, 1_150_000, 105.0), (2400, 3_300_000, 120.0))

PROMPT = (
    "The picture is a strip of a printed geologic map along one of its lines of cross section, turned so that the straight "
    "way from the capital letter {a} at its left to the letter {b} at its right runs level: {a} is near ({ax}, {ay}), {b} "
    "near ({bx}, {by}). {rows}The rulers count pixels. The line of section is printed on it: a thin line, black or gray "
    "unless the map draws all of them in another color, which runs from {a} to {b}. {marks}"
    "Much else is drawn across it and beside it: contacts between units, faults, streams, contour lines, roads, township and "
    "section lines, the map's edge, and other lines of section with letters of their own. A line of section is ruled in "
    "straight pieces. Many are one straight line from end to end; others bend, a little or sharply, at one point or "
    "several, often at a well or a drill hole. Find the printed line where it leaves {a} and follow it all the way to {b}.\n\n"
    'Reply with ONLY a JSON object: {{"points": [[x, y], ...], "seen": "all" | "most" | "little", "sure": 0 to 1}}. '
    '"points" are, as the rulers count them and in order from {a} to {b}: the place where the printed line itself begins '
    "(not the letter, which stands beside it or past it; the line often begins at the map's edge or at a small tick), every "
    "place where it bends, and the place where it ends. Give only the ends if it is straight. Do not add points along a "
    'straight piece, and do not guess at bends you cannot see. "seen" is how much of the line you could follow, "sure" how '
    "sure you are that these points are on it.")
ROWS = ("The strip is long and is cut into {n} rows, one under another: each row goes on to the right where the row above it "
        "stops, and shows a little of its end again. x goes on counting from row to row, along the ruler over each row; y "
        "is counted down from the top of each row, along the ruler at its left. ")


def _bent(share: float) -> float:
    """How far off the straight way, as a share of it, a line `share` times its
    length can go with one bend."""
    return 0.5 * math.sqrt(max(share, 1.0) ** 2 - 1.0)


def reach_beside(share: float) -> float:
    """How far to either side of the straight way to show, as a share of it."""
    return max(_bent(share + SLACK) + 0.02, 0.08)


def picture(page: pymupdf.Page, a, b, off: float, size=SIZES[0]):
    """The strip of the page along a to b: (picture, page point to (x, y) on
    its rulers, and back, its rows, px an inch, what it was made from). `off`
    is how far to either side it must reach, as a share of a to b."""
    from .raster import render

    side, pixels, clear = size
    a, b = np.asarray(a, float), np.asarray(b, float)
    chord = float(np.hypot(*(b - a)))
    u = (b - a) / chord
    v = np.array([-u[1], u[0]])
    past = min(max(0.05 * chord, 0.5 * IN), 1.2 * IN)
    half = max(off * chord, 0.6 * IN)
    wide = side - LEFT - 6
    best = None
    for n in range(1, ROWS_MOST + 1):
        # n rows of `wide` px, a twelfth of each shown again in the next
        z = wide * (1 + (n - 1) * 11 / 12) / (chord + 2 * past)
        z = min(z, FINEST / IN, (pixels / side / n - TOP - GAP) / (2 * half))
        if best is None or z > 1.15 * best[1]:
            best = (n, z)
        if best[1] * IN >= clear:
            break
    n, z = best
    # what the picture has room for beyond what it must reach
    half = max(half, min(0.5 * (pixels / side / n - TOP - GAP) / z, 0.24 * chord))
    long, tall = int(round((chord + 2 * past) * z)), int(round(2 * half * z))
    row = min(long, wide)
    step = (long - row) / (n - 1) if n > 1 else 0
    q0 = a - past * u - half * v             # the strip's top left corner on the page
    corners = np.array([q0, q0 + u * long / z, q0 + v * tall / z, q0 + u * long / z + v * tall / z])
    clip = pymupdf.Rect(*corners.min(0) - 4, *corners.max(0) + 4) & page.rect
    dpi = int(min(DRAWN_DPI, max(z * IN * 2.2, 100)))
    drawn = render(page, dpi, clip=clip)
    s = dpi / IN
    f = max(1, int(round(s / z)))
    # turned at a whole multiple of the size shown, then made smaller: half of
    # it the mean of each block and half its darkest, so that a hairline stays
    m = np.array([[u[0], v[0]], [u[1], v[1]]]) * s / (z * f)
    o = (q0 - np.array([clip.x0, clip.y0])) * s
    turned = cv2.warpAffine(drawn, np.c_[m, o], (long * f, tall * f), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                            borderMode=cv2.BORDER_CONSTANT, borderValue=(255, 255, 255))
    if f > 1:
        cells = turned.reshape(tall, f, long, f, 3)
        mean = cells.mean((1, 3))
        lum = cells.astype(np.float32).sum(4).transpose(0, 2, 1, 3).reshape(tall, long, f * f)
        dark = cells.transpose(0, 2, 1, 3, 4).reshape(tall, long, f * f, 3)
        dark = np.take_along_axis(dark, lum.argmin(2)[:, :, None, None], 2)[:, :, 0]
        turned = (0.5 * mean + 0.5 * dark).astype(np.uint8)
    out = np.full((n * (TOP + tall + GAP), LEFT + row + 6, 3), 255, np.uint8)
    starts = [int(round(i * step)) for i in range(n)]
    for i, x0 in enumerate(starts):
        y0 = i * (TOP + tall + GAP) + TOP
        out[y0:y0 + tall, LEFT:LEFT + row] = turned[:, x0:x0 + row]
        for x in range((x0 + 49) // 50 * 50, x0 + row + 1, 50):
            at = LEFT + x - x0
            cv2.line(out, (at, y0 - (8 if x % 100 == 0 else 4)), (at, y0 - 1), (0, 0, 0), 1)
            if x % 100 == 0:
                w = cv2.getTextSize(str(x), cv2.FONT_HERSHEY_SIMPLEX, 0.42, 1)[0][0]
                cv2.putText(out, str(x), (at - w // 2, y0 - 11), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 0, 0), 1, cv2.LINE_AA)
        for y in range(0, tall + 1, 50):
            cv2.line(out, (LEFT - (8 if y % 100 == 0 else 4), y0 + y), (LEFT - 1, y0 + y), (0, 0, 0), 1)
            if y % 100 == 0:
                w = cv2.getTextSize(str(y), cv2.FONT_HERSHEY_SIMPLEX, 0.42, 1)[0][0]
                cv2.putText(out, str(y), (LEFT - 11 - w, y0 + y + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 0, 0), 1, cv2.LINE_AA)

    def to(p):
        d = np.asarray(p, float) - q0
        return float(d @ u * z), float(d @ v * z)

    def back(p):
        q = q0 + u * (p[0] / z) + v * (p[1] / z)
        return [float(q[0]), float(q[1])]

    made = f"course:{hashlib.sha1(np.ascontiguousarray(drawn).tobytes()).hexdigest()}:{np.round(a, 1).tolist()}:{np.round(b, 1).tolist()}:{n}:{tall}:{side}"
    return out, to, back, n, z * IN, made


def asked(page: pymupdf.Page, a, b, first: str, last: str, marks=(), share: float = 1.0) -> list[dict]:
    """The questions for one line, from the letter `first` at `a` to `last` at
    `b`: [{"png", "prompt", "at", "back", "dpi"}], for `answered`. `share`: the
    drawing's length over the straight way's; `marks`: where along it, 0 to 1,
    the drawing says that it bends."""
    from . import vision

    out, seen = [], set()
    for size in SIZES:
        img, to, back, n, dpi, made = picture(page, a, b, reach_beside(share), size)
        if img.shape in seen:
            continue            # already as fine as it is shown at most
        seen.add(img.shape)
        (ax, ay), (bx, by) = to(a), to(b)
        said = ""
        if marks:
            times = "once" if len(marks) == 1 else f"{len(marks)} times"
            said = (f"The section's drawing says that the line bends {times}, about "
                    f"{', '.join(f'{100 * m:.0f}%' for m in marks)} of the way from its left end. ")
        prompt = PROMPT.format(a=first, b=last, ax=round(ax), ay=round(ay), bx=round(bx), by=round(by), marks=said,
                               rows=ROWS.format(n=n) if n > 1 else "")
        out.append({"png": vision._png(img), "prompt": prompt, "at": (made, prompt), "back": back, "dpi": round(dpi)})
    return out


def answered(q: dict) -> dict | None:
    """What the vision model follows, for one of `asked`'s questions: {"points"
    (on the page), "seen", "sure", "dpi"}, or None."""
    from . import vision

    got = vision.ask_image(q["png"], q["prompt"], at=q["at"])
    try:
        pts = [q["back"]([float(c) for c in p[:2]]) for p in got["points"]]
        sure = float(got.get("sure") or 0)
    except (TypeError, KeyError, ValueError, IndexError, AttributeError):
        return None
    return {"points": pts, "seen": got.get("seen"), "sure": sure, "dpi": q["dpi"]} if len(pts) >= 2 else None


def _ink(page, pts, pad_in=0.6, dpi=150):
    from scipy import ndimage

    from .lines import linework
    from .raster import render
    from .vtrace import thin_linework

    P = np.asarray(pts, float)
    clip = pymupdf.Rect(*P.min(0) - pad_in * IN, *P.max(0) + pad_in * IN) & page.rect
    if clip.is_empty or min(clip.width, clip.height) * dpi / IN < 4:     # off the sheet, where a line carried on past it goes
        return np.zeros((1, 1), dtype=bool), np.array([clip.x0, clip.y0]), dpi / IN
    img = render(page, dpi, clip=clip)
    thin, _ = thin_linework(img, dpi, thick=False)
    heavy, _ = linework(img, thick=False)
    return ndimage.binary_dilation(thin | heavy, iterations=1), np.array([clip.x0, clip.y0]), dpi / IN


def _on(ink, p, q):
    """Along p to q (px): the share of it on ink, with p and q arrays of points."""
    h, w = ink.shape
    n = int(max(8, min(1500, np.hypot(*(np.asarray(q) - np.asarray(p)).reshape(-1, 2)[0]))))
    t = np.linspace(0, 1, n)
    p, q = np.atleast_2d(p), np.atleast_2d(q)
    x = (p[:, :1] + (q - p)[:, :1] * t).round().astype(int)
    y = (p[:, 1:] + (q - p)[:, 1:] * t).round().astype(int)
    ok = (x >= 0) & (y >= 0) & (x < w) & (y < h)
    return (ink[np.clip(y, 0, h - 1), np.clip(x, 0, w - 1)] & ok).mean(1)


def fitted(page: pymupdf.Page, pts, ends=((), ()), shift_in: float = 0.14) -> tuple[list, float, list]:
    """`pts` moved so that the pieces between them lie best on thin dark ink:
    (points, share on ink, each piece's share). A bend moves any way, an end
    only across the line: ink says nothing here of where along it an end is.
    `ends`: other places each end may be near (its letter), which are tried as
    the one in `pts` is; the model is surer of a bend than of an end."""
    ends = [[pts[0], *ends[0]], [pts[-1], *ends[1]]]
    ink, o, s = _ink(page, [*pts, *ends[0], *ends[1]])
    P = (np.asarray(pts, float) - o) * s
    close = 0.04 * IN * s
    P = np.array([p for i, p in enumerate(P) if i in (0, len(P) - 1)
                  or (np.hypot(*(p - P[i - 1])) > close and np.hypot(*(p - P[-1])) > close)])
    ends = [(np.asarray(e, float) - o) * s for e in ends]
    home = P.copy()
    reach = shift_in * IN * s

    def across(p, d, k):
        v = np.array([-d[1], d[0]]) / max(np.hypot(*d), 1e-9)
        return p + k[:, None] * v

    if len(P) == 2:                 # both ends at once, as the ink of the one says nothing without the other
        best = None
        for e0 in ends[0]:
            for e1 in ends[1]:
                d = e1 - e0
                i, j = np.meshgrid(*[np.arange(-reach, reach + 1e-6, 2.0)] * 2, indexing="ij")
                i, j = i.ravel(), j.ravel()
                c = _on(ink, across(e0, d, i), across(e1, d, j)) - 0.0006 * (np.abs(i) + np.abs(j))
                n = int(c.argmax())
                if best is None or c[n] > best[0]:
                    best = (c[n], e0, e1, i[n], j[n])
        _, e0, e1, i0, j0 = best
        d = e1 - e0
        i, j = np.meshgrid(i0 + np.arange(-2, 2.1, 0.5), j0 + np.arange(-2, 2.1, 0.5), indexing="ij")
        i, j = i.ravel(), j.ravel()
        c = _on(ink, across(e0, d, i), across(e1, d, j)) - 0.0006 * (np.abs(i) + np.abs(j))
        n = int(c.argmax())
        P = np.array([across(e0, d, i[n:n + 1])[0], across(e1, d, j[n:n + 1])[0]])
    else:
        def total(i, Q):
            """the pieces that end at point i, for i moved to each of Q"""
            c = np.zeros(len(Q))
            for j in (i - 1, i + 1):
                if 0 <= j < len(P):
                    c += np.hypot(*(home[i] - home[j])) * _on(ink, Q, np.repeat(P[j][None], len(Q), 0))
            return c

        last = len(P) - 1
        for turn, (step, r) in enumerate(((3.0, reach), (3.0, reach), (3.0, reach), (1.0, 4.0), (0.5, 1.5))):
            k = np.arange(-r, r + 1e-6, step)
            for i in ([*range(1, last), 0, last] if turn == 0 else range(last + 1)):
                if i in (0, last):
                    d = P[i] - P[1 if i == 0 else last - 1]
                    spots = ends[0 if i == 0 else 1] if turn < 3 else [P[i]]
                    Q = np.vstack([across(e, d, k) for e in spots])
                    off = np.tile(np.abs(k), len(spots))
                else:
                    X, Y = np.meshgrid(k, k)
                    Q = P[i] + np.c_[X.ravel(), Y.ravel()]
                    off = np.hypot(*(Q - home[i]).T)
                    Q, off = Q[off <= 1.6 * reach], off[off <= 1.6 * reach]
                P[i] = Q[int((total(i, Q) - 0.02 * off).argmax())]
    legs = [(float(_on(ink, P[i][None], P[i + 1][None])[0]), float(np.hypot(*(P[i + 1] - P[i])))) for i in range(len(P) - 1)]
    cover = sum(c * L for c, L in legs) / max(sum(L for _, L in legs), 1e-9)
    return [[float(x) for x in p / s + o] for p in P], cover, [round(c, 2) for c, _ in legs]


def stops(page: pymupdf.Page, p, q, spots, reach_in: float = 0.3) -> list[tuple[float, float]]:
    """Where the ink of the line from q to its end p stops, within `reach_in`
    of any of `spots` (points past p along the line): [(points past p, how
    clear)], the clearest first."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    L = float(np.hypot(*(p - q)))
    lo, hi = min(spots) - reach_in * IN, max(spots) + reach_in * IN
    lo = max(lo, -0.8 * L)
    if L < 0.1 * IN or hi <= lo:
        return []
    u = (p - q) / L
    pad = 0.12 * IN
    a, b = p + (lo - pad) * u, p + (hi + pad) * u
    ink, o, s = _ink(page, [a, b], 0.15, 200)
    n = int((hi - lo + 2 * pad) * s)
    X = ((a + np.linspace(0, 1, n)[:, None] * (b - a)) - o) * s
    h, w = ink.shape
    x, y = X.round().astype(int).T
    ok = (x >= 0) & (y >= 0) & (x < w) & (y < h)
    on = np.where(ok, ink[np.clip(y, 0, h - 1), np.clip(x, 0, w - 1)], False).astype(float)
    k = int(0.08 * IN * s)
    c = np.r_[0, np.cumsum(on)]
    i = np.arange(k, n - k)
    before, after = (c[i] - c[i - k]) / k, (c[i + k] - c[i]) / k
    past = lo - pad + i / s
    good = (before >= 0.7) & (before - after >= 0.45) & (np.min([np.abs(past - m) for m in spots], 0) <= reach_in * IN)
    keep = []
    for g, at in sorted(zip((before - after)[good], past[good]), reverse=True):
        if all(abs(at - r) > 0.05 * IN for r, _ in keep):
            keep.append((float(at), round(float(g), 2)))
        if len(keep) == 5:
            break
    return keep


def _crossing(p, q, ring) -> list[float]:
    """Where the line from q through p crosses the map's edge: points past p."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    u = (p - q) / max(np.hypot(*(p - q)), 1e-9)
    out = []
    for a, b in zip(ring, [*ring[1:], ring[0]]):
        a, b = np.asarray(a, float), np.asarray(b, float)
        m = np.array([u, a - b]).T
        if abs(np.linalg.det(m)) < 1e-9:
            continue
        t, k = np.linalg.solve(m, a - p)
        if -0.01 <= k <= 1.01:
            out.append(float(t))
    return out


def settled(page: pymupdf.Page, P, want: float, model, letters, before, ring=None, most: int = 6) -> list[dict]:
    """The line P with its ends where the evidence puts them: the likeliest few,
    [{"points", "length" (over the drawing's), "score", "ends"}]. An end is
    where the ink stops, at the map's edge, where the model put it, across from
    its letter or where the line before had it; the drawing's length, `want`
    points, says which two go together. What the ground says is not asked here."""
    P = [np.asarray(p, float) for p in P]
    inner = sum(float(np.hypot(*(b - a))) for a, b in zip(P, P[1:]))
    sides = []
    for i, j in ((0, 1), (-1, -2)):
        p, q = P[i], P[j]
        L = float(np.hypot(*(p - q)))
        u = (p - q) / max(L, 1e-9)
        foot = [float((np.asarray(e[i], float) - p) @ u) for e in (model, letters, before)]
        spots = [f for f in foot if abs(f) <= max(0.6 * IN, 0.12 * want)] or [0.0]
        edge = [t for t in (_crossing(p, q, ring) if ring else []) if min(abs(t - f) for f in spots) <= 0.35 * IN]
        found = [(t, 3.0 * g, "ink") for t, g in stops(page, p, q, [*spots, *edge])]
        found += [(t, 1.6, "edge") for t in edge]
        found += [(f, w, n) for f, w, n in zip(foot, (0.8, 0.5, 0.5), ("model", "letter", "before")) if f in spots]
        # two kinds of evidence for one place add up
        near = 0.05 * IN
        sides.append([(t, w + sum(max([x for r, x, m in found if m == other and abs(r - t) <= near], default=0) * 0.6
                                  for other in {m for _, _, m in found} - {n}), n) for t, w, n in found if t > -0.9 * L])
    out = []
    for t0, w0, n0 in sides[0]:
        for t1, w1, n1 in sides[1]:
            length = (inner + t0 + t1) / want
            score = w0 + w1 - 0.5 * ((length - 1) / 0.01) ** 2
            u0 = (P[0] - P[1]) / max(np.hypot(*(P[0] - P[1])), 1e-9)
            u1 = (P[-1] - P[-2]) / max(np.hypot(*(P[-1] - P[-2])), 1e-9)
            pts = [P[0] + t0 * u0, *P[1:-1], P[-1] + t1 * u1]
            out.append({"points": [[float(x) for x in p] for p in pts], "length": length, "score": score, "ends": (n0, n1), "at": (t0, t1)})
    out.sort(key=lambda r: -r["score"])
    keep = []
    for r in out:
        if all(max(abs(r["at"][0] - m["at"][0]), abs(r["at"][1] - m["at"][1])) > 0.03 * IN for m in keep):
            keep.append(r)
        if len(keep) == most:
            break
    return keep
