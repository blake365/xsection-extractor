"""The map checks the section: colours along the line against the section's top.

The map on a plate shows which unit is at the surface at every point of a
section's line, in the inks the section is drawn in. So the colours along the
line on the map should be the colours along the top of the section, in the
same order and at the same distances. Where they are, the drawing lies along
its line as it was placed; slid along the line, the match gets worse. That is
a second measure of where a section sits along its line, from the page alone:
it needs no elevation, so it speaks on flat ground, and it says nothing about
the georeference or the heights, which 3DEP checks.

It is a measurement in the record (`map_match`), not a verdict. What it can't
see (PLAN.md, 2026-12-08):

- a map printed without colour gives a flat curve (`map_spread` near 0);
- some maps leave a unit white that the section colours (I-2088's basement);
- the map shows surficial deposits and water where the section shows the
  bedrock under them (SIM 3491 A's east half), so a mismatch is not an error;
- a folio strip covers the map on one side of its line; the map is sampled on
  the other side only, and folio tints are alike, so its curve is shallow.

Offsets have the sign of `check.compare`'s: +s says the drawing's point at
t + s/L lies on the map at t.
"""

import cv2
import numpy as np
import pymupdf
from shapely.geometry import LineString, Polygon

from .pdfgeom import PT_PER_IN as IN
from .raster import pixmap

DPI = 150
SAMPLE_IN = 0.02               # one sample this far along the line, on paper
N_RANGE = (200, 2000)
LINE_BAND_IN = (0.035, 0.11)   # either side of a drawn line, clear of its ink and end letters
STRIP_MAP_BAND_IN = (0.02, 0.09)   # outside a folio strip's cut edge
STRIP_TOP_BAND_IN = (0.015, 0.06)  # under a strip's land surface
INK_SHARE = 0.35               # the darkest pixels of a patch are lines, lettering and pattern
SEARCH_M = 800.0               # as far as the 3DEP check slides a section, or
SEARCH_MM = 16.0               # this far on the map where that is further (2 km at 1:125,000)
MIN_COVER = 0.5                # the share of samples that must have a colour on both sides of the match


def n_samples(length_pt: float) -> int:
    return int(np.clip(round(length_pt / IN / SAMPLE_IN), *N_RANGE))


def _render(page: pymupdf.Page, pts: np.ndarray, pad_in: float):
    pad = pad_in * IN
    clip = pymupdf.Rect(pts[:, 0].min() - pad, pts[:, 1].min() - pad,
                        pts[:, 0].max() + pad, pts[:, 1].max() + pad) & page.rect
    pix = pixmap(page, dpi=DPI, clip=clip, alpha=False, colorspace=pymupdf.csRGB)
    img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, :3]
    return img, clip


def _along(pts: np.ndarray, n: int):
    """n points evenly along a polyline, with unit tangents and the spacing (points)."""
    seg = np.hypot(np.diff(pts[:, 0]), np.diff(pts[:, 1]))
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    s = np.linspace(0.0, cum[-1], n)
    x, y = np.interp(s, cum, pts[:, 0]), np.interp(s, cum, pts[:, 1])
    tx, ty = np.gradient(x), np.gradient(y)
    norm = np.hypot(tx, ty) + 1e-9
    return x, y, tx / norm, ty / norm, cum[-1] / n


def _band(img: np.ndarray, clip: pymupdf.Rect, x, y, tx, ty, nx, ny, band_in: tuple, step_pt: float) -> np.ndarray:
    """The paper's tint at each point (x, y): the median colour, ink left out,
    of a patch `band_in` inches out along (nx, ny) and two steps long. RGB 0-1,
    NaN where the patch is off the page or the point is NaN."""
    k = DPI / IN
    out = np.full((len(x), 3), np.nan)
    offs = np.arange(band_in[0] * IN, band_in[1] * IN + 0.01, 1.0 / k)
    along = np.arange(-step_pt, step_pt + 0.01, 1.0 / k)
    for i in range(len(x)):
        if not np.isfinite(x[i]) or not np.isfinite(y[i]):
            continue
        px = (x[i] + np.add.outer(offs * nx[i], along * tx[i]).ravel() - clip.x0) * k
        py = (y[i] + np.add.outer(offs * ny[i], along * ty[i]).ravel() - clip.y0) * k
        ok = (px >= 0) & (py >= 0) & (px < img.shape[1] - 1) & (py < img.shape[0] - 1)
        if ok.sum() < 8:
            continue
        c = img[py[ok].astype(int), px[ok].astype(int)].astype(float)
        light = c.sum(axis=1)
        out[i] = np.median(c[light >= np.percentile(light, 100 * INK_SHARE)], axis=0) / 255.0
    return out


def map_sides(page: pymupdf.Page, trace_pt: list, n: int) -> list[np.ndarray]:
    """The map's colour either side of a line drawn on it, at n points along it."""
    pts = np.array(trace_pt, dtype=float)
    img, clip = _render(page, pts, LINE_BAND_IN[1] + 0.2)
    x, y, tx, ty, step = _along(pts, n)
    return [_band(img, clip, x, y, tx, ty, side * -ty, side * tx, LINE_BAND_IN, step) for side in (1, -1)]


def polygon_tops(polygons: list[dict], length_m: float, n: int) -> np.ndarray:
    """The colour of the polygon at the surface, at n points along the section
    (polygon records: exterior in metres along, feet)."""
    polys = []
    for p in polygons:
        if len(p.get("exterior") or []) < 3 or not p.get("fill_rgb"):
            continue
        g = Polygon(p["exterior"]).buffer(0)
        if not g.is_empty:
            polys.append((g, g.bounds, p["fill_rgb"]))
    out = np.full((n, 3), np.nan)
    for i, d in enumerate(np.linspace(0.0, length_m, n)):
        d = min(max(d, 1.0), length_m - 1.0)
        col = LineString([(d, -1e6), (d, 1e6)])
        top = None
        for g, b, rgb in polys:
            if b[0] <= d <= b[2]:
                hit = g.intersection(col)
                if not hit.is_empty and (top is None or hit.bounds[3] > top[0]):
                    top = (hit.bounds[3], rgb)
        if top:
            out[i] = top[1]
    return out


def strip_colours(page: pymupdf.Page, s: dict, profile_ft, scale: int, n: int) -> tuple[np.ndarray, np.ndarray]:
    """A folio strip: the map just outside its line, and the strip as printed
    just under its land surface, at n points along it. `profile_ft` is the
    surface above the strip's sea level as read (no reviewer's lift)."""
    p0, p1 = np.array(s["trace_pt"][0], dtype=float), np.array(s["trace_pt"][-1], dtype=float)
    z0, z1 = np.array(s["sealevel_pt"][0], dtype=float), np.array(s["sealevel_pt"][-1], dtype=float)
    inward = (z0 + z1) / 2 - (p0 + p1) / 2          # from the line into the strip
    inward /= np.hypot(*inward)
    img, clip = _render(page, np.array([p0, p1, z0, z1]), STRIP_MAP_BAND_IN[1] + 0.2)
    x, y, tx, ty, step = _along(np.array([p0, p1]), n)
    ones = np.ones(n)
    outside = _band(img, clip, x, y, tx, ty, -inward[0] * ones, -inward[1] * ones, STRIP_MAP_BAND_IN, step)
    # the land surface: up from sea level by its height at the map's scale, then down into the rock
    up_pt = np.interp(np.linspace(0, 1, n), np.asarray(s["profile_t"], dtype=float),
                      np.asarray(profile_ft, dtype=float)) * 12.0 / scale * IN
    zx, zy, _, _, _ = _along(np.array([z0, z1]), n)
    top = _band(img, clip, zx - up_pt * inward[0], zy - up_pt * inward[1], tx, ty,
                inward[0] * ones, inward[1] * ones, STRIP_TOP_BAND_IN, step)
    return outside, top


def _lab(rgb: np.ndarray) -> np.ndarray:
    a = (np.clip(np.nan_to_num(rgb), 0, 1) * 255).astype(np.uint8).reshape(-1, 1, 3)
    lab = cv2.cvtColor(a, cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(float) * [100 / 255.0, 1, 1] - [0, 128, 128]
    lab[np.isnan(rgb).any(axis=1)] = np.nan
    return lab


def slide(top: np.ndarray, sides: list[np.ndarray], length_m: float, scale: int) -> dict | None:
    """Where along the line the section's top colours match the map's best.

    The difference is the CIELAB distance between the top and the map, the
    nearer side where there are two, averaged along the line. `clearness` is
    how much better the best place is than the worst in the search, as a
    share: near 0 the match says nothing (no colour, or the same colour all
    along). None if under half the line has a colour on both."""
    n = len(top)
    tl, sl = _lab(top), [_lab(s) for s in sides]
    have = np.isfinite(tl).all(axis=1) & np.any([np.isfinite(s).all(axis=1) for s in sl], axis=0)
    if have.mean() < MIN_COVER:
        return None
    search = max(SEARCH_M, SEARCH_MM / 1000.0 * scale)
    step = max(10.0, round(length_m / n / 10.0) * 10.0)
    shifts = np.arange(-search, search + step / 2, step)
    t = np.linspace(0.0, 1.0, n)
    diffs = np.full(len(shifts), np.nan)
    for j, s in enumerate(shifts):
        at = t + s / length_m
        inside = (at >= 0) & (at <= 1)
        idx = np.clip(np.round(at * (n - 1)).astype(int), 0, n - 1)
        d = np.fmin.reduce([np.linalg.norm(tl[idx] - side, axis=1) for side in sl])
        d = d[inside & np.isfinite(d)]
        if inside.sum() >= 0.7 * n and len(d) >= MIN_COVER * 0.8 * n:
            diffs[j] = d.mean()
    if not np.isfinite(diffs).any():
        return None
    best = int(np.nanargmin(diffs))
    most = float(np.nanmax(diffs))
    mids = np.where(np.isfinite(sl[0]), sl[0], sl[-1])
    spread = float(np.nanmean(np.linalg.norm(mids - np.nanmedian(mids, axis=0), axis=1)))
    return {
        "best_offset_m": float(shifts[best]),
        "diff_in_place": round(float(diffs[len(shifts) // 2]), 2),
        "diff_at_best": round(float(diffs[best]), 2),
        "diff_most": round(most, 2),
        "clearness": round((most - float(diffs[best])) / most, 3) if most > 0 else 0.0,
        "covered": round(float(have.mean()), 3),
        "map_spread": round(spread, 2),
        "n": n, "search_m": float(search), "step_m": float(step),
    }


def framed(page: pymupdf.Page, trace_pt: list, polygons: list[dict], length_m: float, scale: int,
           turned: bool = False) -> dict | None:
    """A framed section against the map along its line. `turned`: the drawing
    runs against its line (its polygons are stored the way it is drawn)."""
    pts = np.array(trace_pt, dtype=float)
    n = n_samples(float(np.hypot(np.diff(pts[:, 0]), np.diff(pts[:, 1])).sum()))
    top = polygon_tops(polygons, length_m, n)
    got = slide(top[::-1] if turned else top, map_sides(page, trace_pt, n), length_m, scale)
    return got and {"method": "map colour either side of the line", "top": "polygons"} | got


def strip(page: pymupdf.Page, s: dict, profile_ft, polygons: list[dict], length_m: float, scale: int) -> dict | None:
    """A folio strip against the map outside its line: the strip as printed,
    and its polygons beside it (`polygons` in the result)."""
    p0, p1 = np.array(s["trace_pt"][0], dtype=float), np.array(s["trace_pt"][-1], dtype=float)
    n = n_samples(float(np.hypot(*(p1 - p0))))
    outside, top = strip_colours(page, s, profile_ft, scale, n)
    got = slide(top, [outside], length_m, scale)
    if not got:
        return None
    by_polygons = slide(polygon_tops(polygons, length_m, n), [outside], length_m, scale)
    return {"method": "map colour outside the strip's line", "top": "strip as printed"} | got | {
        "polygons": by_polygons and {k: by_polygons[k] for k in ("best_offset_m", "diff_in_place", "diff_at_best",
                                                                 "diff_most", "clearness")}}
