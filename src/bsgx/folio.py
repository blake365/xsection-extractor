"""Structure-section sheets of the USGS Geologic Atlas folios (1894–1945).

A folio's structure-section sheet prints the quadrangle map faintly and lays
each section on it as a strip of paper along its own line. Across a strip:

    map tint | cut edge | sky (paper) | land surface | section body | sea level | map tint

Elevation is height above the sea-level baseline x map scale (vertical and
horizontal scales are the same). The section's line on the ground is NOT the
baseline: the folios' own explanation says "their position with reference to
the map is on the line at the upper edge of the blank space", i.e. the straight
cut edge on the sky side. So a strip carries its own georeferencing and
elevations; no axes or labels needed.
"""

import numpy as np
import pymupdf
from matplotlib.path import Path as MplPath
from scipy import ndimage

from .pdfgeom import PT_PER_IN as IN
from .raster import render


def is_structure_sheet(words: list, member: str | None) -> bool:
    if member and "structure" in member.lower():
        return True
    text = " ".join(w[4].upper() for w in words)
    return "STRUCTURE" in text and "SECTIONS" in text


def _sample(img: np.ndarray, xs: np.ndarray, ys: np.ndarray) -> np.ndarray:
    h, w = img.shape[:2]
    xi = np.clip(np.round(xs).astype(int), 0, w - 1)
    yi = np.clip(np.round(ys).astype(int), 0, h - 1)
    return img[yi, xi]


def _runs(mask_row: np.ndarray, centre: int) -> tuple[int, int] | None:
    """The True run containing (or nearest to) index `centre`."""
    idx = np.where(mask_row)[0]
    if len(idx) == 0:
        return None
    j = idx[np.argmin(np.abs(idx - centre))]
    a = j
    while a - 1 >= 0 and mask_row[a - 1]:
        a -= 1
    b = j
    while b + 1 < len(mask_row) and mask_row[b + 1]:
        b += 1
    return a, b


def find_strips(page: pymupdf.Page, corners_pt: dict, scale: int, dpi: int = 200,
                min_len_in: float = 2.0) -> list[dict]:
    """Every section strip inside the map face, as baseline + heights in feet."""
    img = render(page, dpi).astype(np.int16)
    h, w = img.shape[:2]
    s = dpi / 72.0
    lum = img.mean(axis=2)
    quad = np.array([corners_pt[k] for k in ("tl", "tr", "br", "bl")]) * s
    yy, xx = np.mgrid[0:h, 0:w]
    inside = MplPath(quad).contains_points(np.c_[xx.ravel(), yy.ravel()]).reshape(h, w)
    inside = ndimage.binary_erosion(inside, iterations=3)
    # The strips' paper (often cream) is the brightest thing inside the face; the
    # page margin can be a different white.
    face_px = img[inside]
    paper = np.median(face_px[face_px.mean(axis=1) >= np.percentile(face_px.mean(axis=1), 92)], axis=0)
    light = (np.abs(img - paper).sum(axis=2) < 40) & inside
    light = ndimage.binary_opening(light, iterations=max(1, dpi // 100))

    lab, n = ndimage.label(light)
    out = []
    for k, sl in enumerate(ndimage.find_objects(lab), start=1):
        if sl is None:
            continue
        ys, xs = np.nonzero(lab[sl] == k)
        if len(xs) < (0.4 * dpi) ** 2:
            continue
        pts = np.c_[xs + sl[1].start, ys + sl[0].start].astype(float)
        c = pts.mean(axis=0)
        evals, evecs = np.linalg.eigh(np.cov((pts - c).T))
        u = evecs[:, 1]
        nrm = evecs[:, 0]
        pu = (pts - c) @ u
        pn = (pts - c) @ nrm
        length, width = np.ptp(pu) / dpi, np.ptp(pn) / dpi
        if length < min_len_in or width > 1.0 or length / max(width, 1e-6) < 5:
            continue
        strip = _read_strip(img, lum, light | ~inside, c, u, nrm, pu.min(), pu.max(), dpi)
        if strip is None:
            continue
        u, nrm = strip["u"], strip["n"]
        p0 = (c + strip["t0"] * u + strip["d_line"] * nrm) / s
        p1 = (c + strip["t1"] * u + strip["d_line"] * nrm) / s
        q0 = (c + strip["t0"] * u + strip["d0"] * nrm) / s   # sea level under p0
        q1 = (c + strip["t1"] * u + strip["d0"] * nrm) / s
        heights_in = strip["heights_px"] / dpi
        # A strip whose highest point is under 0.1 in (1,000 ft at 1:125k) is a
        # margin sliver, not a section.
        if np.max(heights_in) < 0.1:
            continue
        # The sky band and the thin margin of one strip can both start a read.
        # Group readings of the same line; the caller keeps the best of a group.
        dup = _duplicate_of(out, p0, p1)
        group = out[dup]["group"] if dup is not None else len({o["group"] for o in out})
        out.append({
            "label": "?",
            "group": group,
            "label_source": "folio_strip",
            "surface_method": "folio_strip",
            "trace_pt": [p0.tolist(), p1.tolist()],
            "sealevel_pt": [q0.tolist(), q1.tolist()],
            "profile_t": strip["t"].tolist(),
            "profile_ft": (heights_in * scale / 12.0).tolist(),
            "strip": {"length_in": float((strip["t1"] - strip["t0"]) / dpi), "angle_deg": float(
                np.degrees(np.arctan2(u[1], u[0]))), "baseline_contrast": strip["contrast"]},
        })
    return out


def _duplicate_of(found: list, p0: np.ndarray, p1: np.ndarray) -> int | None:
    """Index of an already-found strip lying along the same line, if any."""
    d = (p1 - p0) / np.linalg.norm(p1 - p0)
    mid = (p0 + p1) / 2
    for i, o in enumerate(found):
        q0, q1 = np.array(o["trace_pt"][0]), np.array(o["trace_pt"][1])
        e = (q1 - q0) / np.linalg.norm(q1 - q0)
        if abs(float(np.dot(d, e))) < np.cos(np.radians(3)):
            continue
        # perpendicular distance between the lines, and overlap along them
        w = mid - q0
        off = abs(float(e[0] * w[1] - e[1] * w[0]))  # 2-D cross product
        a = sorted([float(np.dot(p0 - q0, e)), float(np.dot(p1 - q0, e))])
        b = (0.0, float(np.linalg.norm(q1 - q0)))
        if off < 0.15 * IN and min(a[1], b[1]) - max(a[0], b[0]) > 0.3 * IN:
            return i
    return None


def _read_strip(img, lum, light, c, u, nrm, t_lo, t_hi, dpi) -> dict | None:
    """Cross-sections of one strip: cut edge, land surface and sea-level baseline."""
    span = int(1.0 * dpi)
    ds = np.arange(-span, span + 1)
    ts = np.arange(t_lo, t_hi, 1.0)
    # Refine the direction: the baseline is straightest when its averaged dark peak is sharpest.
    best = None
    for ang in np.radians(np.arange(-2.0, 2.01, 0.25)):
        ca, sa = np.cos(ang), np.sin(ang)
        uu = np.array([ca * u[0] - sa * u[1], sa * u[0] + ca * u[1]])
        nn = np.array([-uu[1], uu[0]]) if np.dot([-uu[1], uu[0]], nrm) > 0 else np.array([uu[1], -uu[0]])
        X = c[0] + ts[:, None] * uu[0] + ds[None, :] * nn[0]
        Y = c[1] + ts[:, None] * uu[1] + ds[None, :] * nn[1]
        dark = 255 - _sample(lum, X, Y).mean(axis=0)
        sharp = float(np.max(dark - ndimage.uniform_filter1d(dark, max(5, int(0.15 * dpi)))))
        if best is None or sharp > best[0]:
            best = (sharp, uu, nn)
    _, u, nrm = best
    X = c[0] + ts[:, None] * u[0] + ds[None, :] * nrm[0]
    Y = c[1] + ts[:, None] * u[1] + ds[None, :] * nrm[1]
    L = _sample(light, X, Y)
    D = 255 - _sample(lum, X, Y)

    # Sky: the widest band of paper across the strip (a thin margin of paper
    # beyond the sea-level line can also be what triggered this strip).
    frac = L.mean(axis=0)
    runs, i = [], 0
    while i < len(frac):
        if frac[i] >= 0.6:
            j = i
            while j + 1 < len(frac) and frac[j + 1] >= 0.6:
                j += 1
            runs.append((i, j))
            i = j + 1
        else:
            i += 1
    runs = [r for r in runs if r[1] - r[0] >= int(0.12 * dpi)]
    if not runs:
        return None
    lo_i, hi_i = max(runs, key=lambda r: r[1] - r[0])
    mid = (lo_i + hi_i) // 2

    # Per station, the sky's two edges; the ragged one is the land surface.
    a = np.full(len(ts), np.nan)
    b = np.full(len(ts), np.nan)
    for k in range(len(ts)):
        r = _runs(L[k], mid)
        if r and r[1] - r[0] >= max(3, int(0.03 * dpi)):
            a[k], b[k] = r

    def ragged(v):
        good = ~np.isnan(v)
        if good.sum() < 10:
            return 0.0
        fit = np.polyval(np.polyfit(ts[good], v[good], 1), ts[good])
        return float(np.median(np.abs(v[good] - fit)))

    body_dir = +1 if ragged(b) > ragged(a) else -1
    edge = hi_i if body_dir > 0 else lo_i
    line_i = lo_i if body_dir > 0 else hi_i

    # Scan limit for the surface: 0.9 in past the sky (no section here is deeper).
    far = edge + body_dir * int(0.9 * dpi)
    far = int(np.clip(far, 0, len(ds) - 1))
    if abs(far - edge) < 5:
        return None
    d0 = far  # provisional, refined below once the surface is known

    # Surface per station: scanning from the sky's cut edge toward sea level, the
    # first sustained run of ink. (Scanning the other way stops inside pale rock
    # units; stream symbols hanging in the sky are short and get filtered out.)
    surf = np.full(len(ts), np.nan)
    run = max(4, int(0.06 * dpi))
    for k in range(len(ts)):
        row = ~L[k]
        d = line_i + body_dir * max(2, int(0.02 * dpi))
        while 0 <= d < len(row) and (d0 - d) * body_dir > 0:
            window = row[d:d + run] if body_dir > 0 else row[d - run + 1:d + 1]
            if len(window) == run and window.all():
                surf[k] = d
                break
            d += body_dir
    ok = ~np.isnan(surf)
    if ok.sum() < 0.5 * len(ts):
        return None
    # Remove narrow spikes toward the sky (stream and label symbols at the surface).
    filled = np.interp(np.arange(len(surf)), np.where(ok)[0], surf[ok])
    width = max(3, int(0.05 * dpi))
    surf = (ndimage.grey_opening(filled, size=width) if body_dir > 0
            else ndimage.grey_closing(filled, size=width))

    # Sea level: where the body ends. Past the surface's deepest point, the first
    # place the averaged strip turns back to paper (the thin margin beyond the
    # sea-level line); failing that, the sharpest straight dark line.
    deepest = int(np.nanmax(surf * body_dir) * body_dir)
    j = deepest + body_dir * max(2, int(0.02 * dpi))
    d0 = None
    while 0 <= j < len(ds) and (far - j) * body_dir >= 0:
        if frac[j] >= 0.6:
            d0 = j - body_dir
            break
        j += body_dir
    dark = D.mean(axis=0) - ndimage.uniform_filter1d(D.mean(axis=0), max(7, int(0.2 * dpi)))
    if d0 is None:
        lo_s, hi_s = sorted((deepest + body_dir * 2, far))
        if hi_s - lo_s < 3:
            return None
        d0 = lo_s + int(np.argmax(dark[lo_s:hi_s]))
    contrast = float(dark[d0])

    heights = np.abs(surf - d0)
    body = heights > max(1, int(0.01 * dpi))
    if body.sum() < 0.5 * len(ts):
        return None
    t_idx = np.where(body)[0]
    t0, t1 = ts[t_idx[0]], ts[t_idx[-1]]
    sel = slice(t_idx[0], t_idx[-1] + 1)
    hv = heights[sel]
    tt = (ts[sel] - t0) / (t1 - t0)
    good = ~np.isnan(hv)
    hv = np.interp(tt, tt[good], hv[good])

    # The line on the ground is the sky's straight cut edge (line_i), opposite the body.
    return {"t0": t0, "t1": t1, "d0": float(ds[d0]), "d_line": float(ds[line_i]), "u": u, "n": nrm,
            "t": tt, "heights_px": hv, "contrast": contrast}
