"""Step 4: put the map face, and so each section trace, on the ground.

For quadrangle maps the corners are known: NGMDB records the map's bounds, and
1:24,000 quads sit on the 7.5-minute grid (NGMDB's own numbers can be off by a
minute, so they are snapped). The map face's corners on the page come from the
geology polygons, which tile the whole quadrangle. Four corners give a bilinear
page→lon/lat transform, which is accurate to well under a line width over a
7.5-minute polyconic quad.
"""

import re

import numpy as np
import pymupdf
from pyproj import Geod, Transformer, network

from .pdfgeom import PT_PER_IN as IN
from .pdfgeom import is_whiteish, subpaths

GEOD_NAD27 = Geod(ellps="clrk66")
GEOD_NAD83 = Geod(ellps="GRS80")
QUAD_STEP_DEG = 0.125   # 7.5 minutes
M_PER_IN = 0.0254


def snap_bounds(bounds: dict, step: float = QUAD_STEP_DEG) -> tuple[dict, float]:
    snapped = {k: round(v / step) * step for k, v in bounds.items()}
    delta = max(abs(snapped[k] - bounds[k]) for k in bounds)
    return snapped, delta


def expected_face_in(bounds: dict, scale: int, geod: Geod = GEOD_NAD27) -> tuple[float, float, float]:
    """Expected map-face width at the south edge, width at the north edge, and height (inches)."""
    w, s, e, n = bounds["west"], bounds["south"], bounds["east"], bounds["north"]
    ws = geod.inv(w, s, e, s)[2] / scale / M_PER_IN
    wn = geod.inv(w, n, e, n)[2] / scale / M_PER_IN
    h = geod.inv(w, s, w, n)[2] / scale / M_PER_IN
    return ws, wn, h


def _axis_segments(fills: list) -> tuple[np.ndarray, np.ndarray]:
    """Near-vertical and near-horizontal polygon edges as (pos, lo, hi, length) rows.

    A polygon clipped at the neatline has one long straight edge on it with only
    two vertices, so the neatline shows up as length, not as vertex count.
    """
    vert, horiz = [], []
    for d in fills:
        for sp in subpaths(d):
            for (x0, y0), (x1, y1) in zip(sp, sp[1:] + sp[:1]):
                dx, dy = abs(x1 - x0), abs(y1 - y0)
                if dy > 2 and dx <= 0.02 * dy:
                    vert.append(((x0 + x1) / 2, min(y0, y1), max(y0, y1), dy))
                elif dx > 2 and dy <= 0.02 * dx:
                    horiz.append(((y0 + y1) / 2, min(x0, x1), max(x0, x1), dx))
    return np.array(vert).reshape(-1, 4), np.array(horiz).reshape(-1, 4)


def _edge_pair(segs: np.ndarray, expected: float, bin_pt: float = 0.5, tol: float = 0.015,
               smooth: int = 1):
    """Two lines of total segment length `expected` points apart: opposite face edges.

    Requiring the map's known size between them ignores scale bars and insets.
    """
    if len(segs) == 0:
        return None
    b = np.round(segs[:, 0] / bin_pt).astype(int)
    lo = b.min()
    weight = np.bincount(b - lo, weights=segs[:, 3])
    kernel = np.ones(2 * smooth + 1)
    smooth = np.convolve(weight, kernel, mode="same")
    top = np.argsort(smooth)[::-1][:60]
    best = None
    for i in top:
        for j in top:
            gap = (j - i) * bin_pt
            if gap <= 0 or abs(gap - expected) > tol * expected:
                continue
            score = min(smooth[i], smooth[j])
            if best is None or score > best[0]:
                best = (score, (i + lo) * bin_pt, (j + lo) * bin_pt)
    return None if best is None else (best[1], best[2], float(best[0]))


def _fit_edge(segs: np.ndarray, at: float, band: float = 2.5) -> tuple[float, float, float]:
    """Line through the segments on one edge: across = m * along + c, length-weighted."""
    sel = segs[np.abs(segs[:, 0] - at) <= band]
    if len(sel) == 0:
        return 0.0, at, 0.0
    along = np.concatenate([sel[:, 1], sel[:, 2]])
    across = np.concatenate([sel[:, 0], sel[:, 0]])
    w = np.concatenate([sel[:, 3], sel[:, 3]])
    if np.ptp(along) < 1:
        return 0.0, float(np.average(across, weights=w)), float(sel[:, 3].sum())
    m, c = np.polyfit(along, across, 1, w=np.sqrt(w))
    return float(m), float(c), float(sel[:, 3].sum())


def _intersect(v: tuple[float, float], h: tuple[float, float]) -> list[float]:
    """x = mv*y + cv meets y = mh*x + ch."""
    mv, cv = v
    mh, ch = h
    y = (mh * cv + ch) / (1 - mh * mv)
    return [mv * y + cv, y]


def face_from_segments(vsegs: np.ndarray, hsegs: np.ndarray, expected_pt: tuple[float, float],
                       bin_pt: float = 0.5, tol: float = 0.015, smooth: int = 1,
                       band: float = 2.5) -> dict | None:
    """Four neatline edges from straight segments, constrained by the face's expected size."""
    xs = _edge_pair(vsegs, expected_pt[0], bin_pt, tol, smooth)
    ys = _edge_pair(hsegs, expected_pt[1], bin_pt, tol, smooth)
    if not (xs and ys):
        return None
    left, right = _fit_edge(vsegs, xs[0], band), _fit_edge(vsegs, xs[1], band)
    top, bottom = _fit_edge(hsegs, ys[0], band), _fit_edge(hsegs, ys[1], band)
    return {
        "method": "edge_fit",
        "edge_length_in": {k: round(e[2] / IN, 2) for k, e in
                           (("left", left), ("right", right), ("top", top), ("bottom", bottom))},
        "corners_pt": {
            "tl": _intersect(left[:2], top[:2]), "tr": _intersect(right[:2], top[:2]),
            "br": _intersect(right[:2], bottom[:2]), "bl": _intersect(left[:2], bottom[:2]),
        },
    }


def raster_face(page: pymupdf.Page, expected_pt: tuple[float, float]) -> dict | None:
    """Neatline from long dark pixel runs, for scans and plates without geology fills.

    Paper shrinks and scans skew, so the size tolerance and smoothing are looser.
    """
    from .raster import dark_segments

    vsegs, hsegs = dark_segments(page)
    face = face_from_segments(vsegs, hsegs, expected_pt, bin_pt=1.5, tol=0.03, smooth=3, band=6.0)
    return face | {"source": "pixels"} if face else None


def estimate_page_scale(page: pymupdf.Page, expected_pt: tuple[float, float],
                        k_lo: float = 0.25, k_hi: float = 1.3,
                        hint: float | None = None) -> tuple[float, dict] | None:
    """How big the page is relative to the real plate, from the map face it must contain.

    Scanned PDFs are often wrapped at an arbitrary page size (a 36 in plate on a
    15 in page). Search scale factors for a neatline pair in both directions at
    the expected size times k; the best-supported k wins. Falls back to where
    dense content stops.
    """
    from .raster import content_face, dark_segments

    vsegs, hsegs = dark_segments(page)
    long_side = max(page.rect.width, page.rect.height)
    cands = []
    for k in np.arange(k_lo, k_hi, 0.01):
        if long_side / k > 60 * IN:  # no paper plate is over 60 in long
            continue
        ex, ey = expected_pt[0] * k, expected_pt[1] * k
        xs = _edge_pair(vsegs, ex, 1.5, 0.012, 3)
        ys = _edge_pair(hsegs, ey, 1.5, 0.012, 3)
        if not (xs and ys):
            continue
        # support relative to the edge's own length, so small k isn't favoured
        cands.append((min(xs[2] / ey, ys[2] / ex), float(k)))
    best = None
    if cands:
        top = max(c[0] for c in cands)
        good = [c for c in cands if c[0] >= 0.8 * top]
        # among well-supported scales, the one nearest the text-height hint
        best = min(good, key=lambda c: abs(c[1] - hint)) if hint else max(good)
    if best and best[0] > 0.5:
        k = best[1]
        face = face_from_segments(vsegs, hsegs, (expected_pt[0] * k, expected_pt[1] * k),
                                  bin_pt=1.5, tol=0.02, smooth=3, band=6.0)
        if face:
            cn = face["corners_pt"]
            k = ((cn["tr"][0] - cn["tl"][0] + cn["br"][0] - cn["bl"][0]) / 2 / expected_pt[0] +
                 (cn["bl"][1] - cn["tl"][1]) / expected_pt[1]) / 2
            return float(k), face | {"source": "pixels", "support": best[0]}
    found = None
    for k in np.arange(k_lo, k_hi, 0.02):
        face = content_face(page, (expected_pt[0] * k, expected_pt[1] * k), tol=0.02)
        if not face:
            continue
        cn = face["corners_pt"]
        kx = (cn["tr"][0] - cn["tl"][0]) / expected_pt[0]
        ky = (cn["bl"][1] - cn["tl"][1]) / expected_pt[1]
        if abs(kx / ky - 1) < 0.02 and (found is None or face["score"] > found[1]["score"]):
            found = ((kx + ky) / 2, face)
    return (float(found[0]), found[1]) if found else None


def stroke_face(page: pymupdf.Page, expected_pt: tuple[float, float],
                exclude: list[pymupdf.Rect]) -> dict | None:
    """Neatline from stroked vector lines, for plates whose geology is an image."""
    strokes = [d for d in page.get_drawings()
               if d.get("color") is not None and not any(ex.intersects(d["rect"]) for ex in exclude)]
    vsegs, hsegs = _axis_segments(strokes)
    face = face_from_segments(vsegs, hsegs, expected_pt, tol=0.02, smooth=2, band=3.0)
    return face | {"source": "strokes"} if face else None


def map_face(page: pymupdf.Page, exclude: list[pymupdf.Rect],
             expected_pt: tuple[float, float] | None = None, cell_in: float = 0.2) -> dict:
    """The map face on the plate: its four corners in page points.

    Takes the largest connected block of geology fills (legend swatches and chart
    boxes are plain rectangles and are skipped; section frames are excluded),
    then, given the expected face size, fits each neatline edge as a line.
    """
    fills = []
    for d in page.get_drawings():
        if d.get("fill") is None or is_whiteish(d["fill"]):
            continue
        if all(it[0] == "re" for it in d["items"]):
            continue
        r = d["rect"]
        if r.is_empty or any(ex.intersects(r) for ex in exclude):
            continue
        fills.append(d)

    cell = cell_in * IN
    W = int(page.rect.width / cell) + 1
    H = int(page.rect.height / cell) + 1
    owner: dict[tuple[int, int], list[int]] = {}
    for i, d in enumerate(fills):
        r = d["rect"]
        for cx in range(int(r.x0 / cell), min(W, int(r.x1 / cell) + 1)):
            for cy in range(int(r.y0 / cell), min(H, int(r.y1 / cell) + 1)):
                owner.setdefault((cx, cy), []).append(i)

    seen: set[tuple[int, int]] = set()
    best: set[tuple[int, int]] = set()
    for start in owner:
        if start in seen:
            continue
        comp, stack = set(), [start]
        while stack:
            c = stack.pop()
            if c in seen or c not in owner:
                continue
            seen.add(c)
            comp.add(c)
            x, y = c
            stack.extend([(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)])
        if len(comp) > len(best):
            best = comp

    members = sorted({i for c in best for i in owner[c]})
    if not members:
        return {"method": "none", "n_fills": 0}
    verts = np.array([pt for i in members for sp in subpaths(fills[i]) for pt in sp])
    x0, y0 = verts.min(axis=0)
    x1, y1 = verts.max(axis=0)
    out = {"bbox_pt": [float(x0), float(y0), float(x1), float(y1)], "n_fills": len(members)}

    vsegs, hsegs = _axis_segments([fills[i] for i in members])
    face = face_from_segments(vsegs, hsegs, expected_pt) if expected_pt else None
    if face:
        return out | face

    # No size prior, or no clean edges: nearest vertices to the bbox corners.
    def nearest(cx: float, cy: float) -> list[float]:
        k = np.argmin((verts[:, 0] - cx) ** 2 + (verts[:, 1] - cy) ** 2)
        return [float(verts[k, 0]), float(verts[k, 1])]

    out["method"] = "bbox_nearest"
    out["corners_pt"] = {"tl": nearest(x0, y0), "tr": nearest(x1, y0),
                         "br": nearest(x1, y1), "bl": nearest(x0, y1)}
    return out


class PageToLonLat:
    """Bilinear map from page points to lon/lat, fitted on the four face corners."""

    def __init__(self, corners_pt: dict, bounds: dict):
        order = ["tl", "tr", "br", "bl"]
        lonlat = {"tl": (bounds["west"], bounds["north"]), "tr": (bounds["east"], bounds["north"]),
                  "br": (bounds["east"], bounds["south"]), "bl": (bounds["west"], bounds["south"])}
        A = np.array([[1, x, y, x * y] for x, y in (corners_pt[k] for k in order)])
        self.lon = np.linalg.solve(A, [lonlat[k][0] for k in order])
        self.lat = np.linalg.solve(A, [lonlat[k][1] for k in order])

    def __call__(self, x, y):
        x = np.asarray(x, dtype=float)
        y = np.asarray(y, dtype=float)
        basis = np.stack([np.ones_like(x), x, y, x * y])
        return self.lon @ basis, self.lat @ basis


def detect_datum(text: str) -> tuple[int | None, str]:
    """EPSG code of the base map's horizontal datum, from the collar text."""
    t = re.sub(r"\s+", " ", text).lower()
    if re.search(r"1927 north american datum|north american datum (of )?1927|nad ?27", t):
        return 4267, "NAD27 (collar text)"
    if re.search(r"1983 north american datum|north american datum (of )?1983|nad ?83", t):
        return 4269, "NAD83 (collar text)"
    if re.search(r"wgs ?84|world geodetic system", t):
        return 4326, "WGS84 (collar text)"
    return None, "not stated"


def to_nad83(lons, lats, src_epsg: int) -> tuple[np.ndarray, np.ndarray, str]:
    """Shift coordinates onto NAD83, which 3DEP uses. NAD27 needs the NADCON grid."""
    if src_epsg in (4269, 4326):
        return np.asarray(lons), np.asarray(lats), "none"
    network.set_network_enabled(True)  # lets PROJ fetch the NADCON grid from cdn.proj.org
    t = Transformer.from_crs(src_epsg, 4269, always_xy=True)
    x, y = t.transform(lons, lats)
    try:
        used = t.get_last_used_operation().description
    except Exception:  # noqa: BLE001 - older PROJ: report the pipeline instead
        used = t.definition
    return np.asarray(x), np.asarray(y), used
