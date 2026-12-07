"""Section lines on a map plate, located by a vision model.

The pipeline's own trace finders (vector strokes, dark-pixel lines between OCR
letters, a straight line of the section's length) fail most on scanned maps:
OCR misses or misreads the end letters, and a line of the right length is
often some other line. A vision model reads the letters reliably. It is shown
the plate in tiles at legible size and lists the cross-section end labels; the
drawn line between a letter and its primed partner is then traced in the image
(ink-following, so a bend survives), and its traced ends are the trace.

Coordinates are page points of the plate as printed.
"""

import math
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pymupdf

from . import vision
from .pdfgeom import PT_PER_IN as IN

TILE_DPI = 110
TILE_PX = 1400
OVERLAP_PX = 200
TRACE_DPI = 150

PROMPT = ("It is a tile of a geologic map. Cross-section lines are thin straight lines drawn across the map with a "
          "capital letter at each end, the second with a prime mark (A and A', B and B'), often with a short tick or "
          "arrow at the line's end. List every cross-section end label in this tile. Do not list other letters (unit "
          "symbols such as Qa or Jn, place names, grid or township letters). Reply with ONLY a JSON array of "
          "{\"letter\": str, \"prime\": bool, \"x\": int, \"y\": int} giving the label's centre in pixels of this "
          "tile, or [] if there are none.")

_labels_cache: dict[tuple, list[dict]] = {}


def section_labels(page: pymupdf.Page, key: str) -> list[dict]:
    """Every cross-section end label on a page: {"letter", "prime", "x", "y"} in
    page points. `key` identifies the page (sheet hash, page, scale) for the
    in-process cache; model replies are cached on disk by image anyway."""
    if key in _labels_cache:
        return _labels_cache[key]
    if not vision.available():
        return []
    k = TILE_DPI / 72.0
    W, H = page.rect.width * k, page.rect.height * k
    step = TILE_PX - OVERLAP_PX
    clips = []
    y = 0.0
    while y < H:
        x = 0.0
        while x < W:
            clips.append(pymupdf.Rect(x / k, y / k, min(W, x + TILE_PX) / k, min(H, y + TILE_PX) / k))
            x += step
        y += step

    def ask(clip):
        pix = page.get_pixmap(matrix=pymupdf.Matrix(k, k), clip=clip, alpha=False)
        got = vision.ask_image(pix.tobytes("png"), f"The tile is {pix.width}x{pix.height} px. " + PROMPT)
        out = []
        for g in got if isinstance(got, list) else []:
            try:
                letter = str(g["letter"]).strip().upper()[:1]
                if not letter.isalpha():
                    continue
                out.append({"letter": letter, "prime": bool(g.get("prime")),
                            "x": clip.x0 + float(g["x"]) / k, "y": clip.y0 + float(g["y"]) / k})
            except (KeyError, TypeError, ValueError):
                continue
        return out

    with ThreadPoolExecutor(max_workers=6) as pool:
        found = [lab for labs in pool.map(ask, clips) for lab in labs]
    merged: list[dict] = []
    for f in found:   # tiles overlap: one label can be reported twice
        if not any(m["letter"] == f["letter"] and m["prime"] == f["prime"] and
                   math.hypot(m["x"] - f["x"], m["y"] - f["y"]) < 0.15 * IN for m in merged):
            merged.append(f)
    _labels_cache[key] = merged
    return merged


def thin_linework(img: np.ndarray, dpi: int) -> tuple[np.ndarray, np.ndarray]:
    """Thin dark lines by local contrast: darker than their neighbourhood's
    median by 30 grey levels and unsaturated (brown contours and red lines drop
    out). Section lines on scanned quads are thin grey lines that an absolute
    darkness cut (made for faults) misses entirely."""
    import cv2
    from scipy import ndimage

    lum = img.mean(axis=2).astype(np.float32)
    sat = img.max(axis=2).astype(int) - img.min(axis=2)
    size = max(5, int(0.06 * dpi)) | 1
    background = cv2.medianBlur(lum.astype(np.uint8), size).astype(np.float32)
    dark = ((background - lum) > 30) & (sat < 90)
    return dark, 2 * ndimage.distance_transform_edt(dark)


def straight_between(page: pymupdf.Page, a: tuple, b: tuple, dpi: int = TRACE_DPI,
                     shift_in: float = 0.2) -> tuple[list | None, float]:
    """The straight line nearest a label-to-label guide: ((end, end), coverage).

    Section lines are straight, so search straight lines whose ends are within
    `shift_in` of the labels (labels sit beside the line's ends), score each by
    the share of it on ink, then find where the best one starts and ends: the
    longest stretch where ink covers at least half of every 0.1 in window. A
    thin line crossing dark map units loses contrast in places; scoring a whole
    straight line tolerates that, where an ink-following trace breaks (UGS
    M-171: 100% coverage here, no trace there)."""
    from scipy import ndimage

    from .lines import linework
    from .raster import render

    pad = 0.5 * IN
    clip = pymupdf.Rect(min(a[0], b[0]) - pad, min(a[1], b[1]) - pad,
                        max(a[0], b[0]) + pad, max(a[1], b[1]) + pad) & page.rect
    img = render(page, dpi, clip=clip)
    k = dpi / 72.0
    thin, _ = thin_linework(img, dpi)
    heavy, _ = linework(img)
    dark = ndimage.binary_dilation(thin | heavy, iterations=1)
    h, w = dark.shape
    A = np.array([(a[0] - clip.x0) * k, (a[1] - clip.y0) * k])
    B = np.array([(b[0] - clip.x0) * k, (b[1] - clip.y0) * k])
    L = float(np.hypot(*(B - A)))
    if L < 2:
        return None, 0.0
    u = (B - A) / L
    nrm = np.array([-u[1], u[0]])
    S = int(shift_in * dpi)
    t = np.linspace(0, 1, int(L))

    def on_ink(p0, p1, ts):
        P = p0[None, :] + ts[:, None] * (p1 - p0)[None, :]
        xi = np.clip(P[:, 0].round().astype(int), 0, w - 1)
        yi = np.clip(P[:, 1].round().astype(int), 0, h - 1)
        return dark[yi, xi], P

    best = (-1.0, 0, 0)
    for cand in ([(i, j) for i in range(-S, S + 1, 3) for j in range(-S, S + 1, 3)], None):
        if cand is None:   # refine around the coarse best
            cand = [(best[1] + i, best[2] + j) for i in range(-3, 4) for j in range(-3, 4)]
        for sa, sb in cand:
            c = float(on_ink(A + sa * nrm, B + sb * nrm, t)[0].mean())
            if c > best[0]:
                best = (c, sa, sb)
    cov, sa, sb = best
    P0, P1 = A + sa * nrm, B + sb * nrm
    uu = (P1 - P0) / max(float(np.hypot(*(P1 - P0))), 1e-9)
    ext = 0.3 * dpi
    Q0, Q1 = P0 - ext * uu, P1 + ext * uu
    on, Q = on_ink(Q0, Q1, np.linspace(0, 1, int(np.hypot(*(Q1 - Q0)))))
    win = max(3, int(0.1 * dpi))
    good = np.convolve(on.astype(float), np.ones(win) / win, mode="same") >= 0.5
    # A thin line fades where it crosses dense contours or a dark unit (GM
    # 202-NW lost its first 1.4 in that way); bridge gaps up to 0.5 in.
    span = int(0.5 * dpi) | 1
    good = ndimage.binary_closing(np.pad(good, span), structure=np.ones(span))[span:-span]
    lab, n = ndimage.label(good)
    if n == 0:
        return None, cov
    sizes = ndimage.sum(on, lab, range(1, n + 1))
    idx = np.where(lab == int(np.argmax(sizes)) + 1)[0]
    E0, E1 = Q[idx[0]], Q[idx[-1]]
    # Scanned paper isn't flat: a ruled line drifts a pixel or three off the
    # best straight fit toward its ends (GM 202-NW: 3 px over its first 1.2
    # in, which the fit read as no ink). Follow the ink out from each end,
    # letting it drift, as far as the label beyond it.
    E0 = _follow(dark, E0, -uu, float(np.dot(E0 - A, uu)) + 0.3 * dpi, dpi)
    E1 = _follow(dark, E1, uu, float(np.dot(B - E1, uu)) + 0.3 * dpi, dpi)
    to_pt = lambda p: [clip.x0 + float(p[0]) / k, clip.y0 + float(p[1]) / k]  # noqa: E731
    return [to_pt(E0), to_pt(E1)], cov


def _follow(dark: np.ndarray, end: np.ndarray, d: np.ndarray, limit: float, dpi: int) -> np.ndarray:
    """Walk from a line's end along direction d while ink continues (half of
    each 0.1 in step), drifting at most 1.5 px sideways per step and bridging
    gaps up to 0.5 in; stops after `limit` px. Returns the last inked point."""
    h, w = dark.shape
    nn = np.array([-d[1], d[0]])
    step = max(3, int(0.1 * dpi))
    ts = np.arange(step)
    off, last, gap, t = 0.0, end, 0, 0
    while t + step <= limit:
        best_c, best_o = -1.0, off
        for o in np.arange(off - 1.5, off + 1.51, 0.5):
            P = (end + t * d + o * nn)[None, :] + ts[:, None] * d[None, :]
            xi, yi = P[:, 0].round().astype(int), P[:, 1].round().astype(int)
            if xi.min() < 0 or yi.min() < 0 or xi.max() >= w or yi.max() >= h:
                return last
            c = float(dark[yi, xi].mean())
            if c > best_c:
                best_c, best_o = c, o
        t += step
        if best_c >= 0.5:
            off, last, gap = best_o, end + t * d + best_o * nn, 0
        else:
            gap += step
            if gap > 0.5 * dpi:
                break
    return last


def trace_between(page: pymupdf.Page, a: tuple, b: tuple, dpi: int = TRACE_DPI) -> list | None:
    """The drawn line from near label a to near label b, as page points, or None:
    a straight line when one runs between them (most section lines), else the
    ink followed along the guide (a bent line)."""
    from .lines import trace_fault
    from .raster import render

    pts, cov = straight_between(page, a, b, dpi)
    dist = math.hypot(b[0] - a[0], b[1] - a[1])
    if pts and cov >= 0.85 and math.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]) >= 0.6 * dist:
        return pts
    pad = 0.4 * IN
    clip = pymupdf.Rect(min(a[0], b[0]) - pad, min(a[1], b[1]) - pad,
                        max(a[0], b[0]) + pad, max(a[1], b[1]) + pad) & page.rect
    img = render(page, dpi, clip=clip)
    k = dpi / 72.0
    dark, thick = thin_linework(img, dpi)
    guide = [((a[0] - clip.x0) * k, (a[1] - clip.y0) * k), ((b[0] - clip.x0) * k, (b[1] - clip.y0) * k)]
    for half in (0.06, 0.12):
        traced = trace_fault(dark, thick, guide, dpi, half_in=half)
        if traced:
            return [[clip.x0 + x / k, clip.y0 + y / k] for x, y in traced]
    return None


def vision_trace(page: pymupdf.Page, key: str, letter: str, expected_len_pt: float | None,
                 exclude: list[pymupdf.Rect] | None = None) -> tuple[list, dict] | None:
    """The section line for `letter` on a plate: (points, evidence) or None.

    Pairs the model's unprimed and primed labels for the letter (outside any
    section frame on the plate); for each pair, traces the drawn line between
    them; keeps the pair whose traced line covers most of the distance between
    its labels. The trace must cover 60% of that distance: a line that stops
    short is something else."""
    labs = [lb for lb in section_labels(page, key) if lb["letter"] == letter and
            not any(r.contains(pymupdf.Point(lb["x"], lb["y"])) for r in (exclude or []))]
    un = [lb for lb in labs if not lb["prime"]]
    pr = [lb for lb in labs if lb["prime"]]
    best = None
    for u in un:
        for p in pr:
            dist = math.hypot(p["x"] - u["x"], p["y"] - u["y"])
            if dist < 1.0 * IN:
                continue
            pts = trace_between(page, (u["x"], u["y"]), (p["x"], p["y"]))
            if not pts:
                continue
            arr = np.asarray(pts)
            covered = float(np.hypot(*(arr[-1] - arr[0])))
            if covered < 0.6 * dist:
                continue
            # orient from the unprimed end
            if math.hypot(arr[0][0] - u["x"], arr[0][1] - u["y"]) > math.hypot(arr[-1][0] - u["x"], arr[-1][1] - u["y"]):
                pts = pts[::-1]
            length = float(np.sum(np.hypot(*np.diff(np.asarray(pts), axis=0).T)))
            ratio = length / expected_len_pt if expected_len_pt else None
            score = covered / dist
            if best is None or score > best[1]["coverage"]:
                best = (pts, {"coverage": round(score, 3), "labels": [[round(u["x"], 1), round(u["y"], 1)],
                                                                      [round(p["x"], 1), round(p["y"], 1)]],
                              "length_vs_section": round(ratio, 3) if ratio else None})
    return best
