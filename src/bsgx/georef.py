"""Step 4: put the map face, and so each section trace, on the ground.

For quadrangle maps the corners are known: NGMDB records the map's bounds, and
1:24,000 quads sit on the 7.5-minute grid (NGMDB's own numbers can be off by a
minute, so they are snapped). The map face's corners on the page come from the
geology polygons, which tile the whole quadrangle. Four corners give a bilinear
page→lon/lat transform, which is accurate to well under a line width over a
7.5-minute polyconic quad.
"""

import math
import re

import numpy as np
import pymupdf
from pyproj import Geod, Transformer, network

from .pdfgeom import PT_PER_IN as IN
from .pdfgeom import drawings as page_drawings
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
        # support relative to the edge's own length, so small k isn't favored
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
    strokes = [d for d in page_drawings(page)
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
    for d in page_drawings(page):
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
    """Bilinear map from page points to lon/lat, fitted on the four face corners.

    The corners' lon/lat are the map's bounds unless the face carries its own
    (`corners_lonlat`, read from the map's graticule labels)."""

    def __init__(self, corners_pt: dict, bounds: dict, corners_lonlat: dict | None = None):
        order = ["tl", "tr", "br", "bl"]
        lonlat = corners_lonlat or {
            "tl": (bounds["west"], bounds["north"]), "tr": (bounds["east"], bounds["north"]),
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


# --- graticule labels -------------------------------------------------------

_DEG_RE = re.compile(r"^(\d{2,3})[°º˚](?:(\d{1,2})(?:['’′‘`]|$|(?=[NSEW]$)))?(?:(\d{1,2}(?:\.\d+)?)(?:[\"”″]|''|’’))?([NSEW])?$")
EARTH_R_M = 6_371_000.0


_MIN_RE = re.compile(r"^(\d{1,2})[′'’´`](?:(00|30)[″\"”]|(?:00|30)?[′'’]{2})?$")


def _parse_deg(text: str) -> tuple[float, str | None] | None:
    m = _DEG_RE.match(text)
    if not m:
        return None
    d, mi, se, hemi = int(m.group(1)), int(m.group(2) or 0), float(m.group(3) or 0), m.group(4)
    if m.group(2) is None and m.group(3) is not None:
        # No label gives seconds without minutes: 36°55" is 36°55' with its
        # prime read double (I-2201's corner label came out as 36°00'55").
        if se != int(se):
            return None
        mi, se = int(se), 0.0
    if mi >= 60 or se >= 60:
        return None
    return d + mi / 60 + se / 3600, hemi


def graticule_labels(words: list) -> list[dict]:
    """Degree labels on a plate ("110°00' W", "39° 00' N", "38°30'"), joined
    across the words a text layer or OCR splits them into: {"value", "hemi",
    "box"} with the value unsigned."""
    ws = sorted((w for w in words if len(w) >= 5 and w[4]), key=lambda w: (w[0]))
    out = []
    for i, w in enumerate(ws):
        if not re.match(r"^\d{2,3}[°º˚]", w[4]):
            continue
        h = max(w[3] - w[1], 1.0)
        cy = (w[1] + w[3]) / 2
        text, box, best = w[4], list(w[:4]), None
        got = _parse_deg(text)
        if got:
            best = (got, list(box))
        x1 = w[2]
        for v in ws[i + 1:]:
            if v[0] - x1 > 1.2 * h:
                break
            if abs((v[1] + v[3]) / 2 - cy) > 0.6 * h or v[0] < x1 - 0.5 * h:
                continue
            text += v[4]
            box = [min(box[0], v[0]), min(box[1], v[1]), max(box[2], v[2]), max(box[3], v[3])]
            x1 = v[2]
            got = _parse_deg(text)
            if got:
                best = (got, list(box))
            if len(text) > 14:
                break
        if best:
            (value, hemi), box = best
            out.append({"value": value, "hemi": hemi, "box": box})
    return out


def graticule_corners(words: list, corners_pt: dict, bounds: dict, scale: int) -> dict | None:
    """The face corners' lon/lat from the graticule labels printed around it.

    A face found from where the geology stops is a rectangle; a map whose
    geology stops at a river or county line has no corner there, and the bounds'
    west (say) lands on the wrong part of the page (UGS M-180: its 110° meridian
    sat 1.7 km east of where it is printed). Meridian labels above or below the
    face and parallel labels beside it fix that: two distinct values along an
    edge give that coordinate along the edge, extrapolated to the corners. A
    label within 0.35 in of a face corner labels the corner (corner labels sit
    beside it, not centered on it); others mark the tick at their center. A fit
    must imply the map's scale within 4%, which catches misread labels.

    Returns {"corners_lonlat", "graticule"} or None when no edge has two labels."""
    cn = corners_pt
    fx0, fx1 = min(cn["tl"][0], cn["bl"][0]), max(cn["tr"][0], cn["br"][0])
    fy0, fy1 = min(cn["tl"][1], cn["tr"][1]), max(cn["bl"][1], cn["br"][1])
    margin, snap = 0.6 * IN, 0.35 * IN
    lon_lo, lon_hi = min(bounds["west"], bounds["east"]) - 0.35, max(bounds["west"], bounds["east"]) + 0.35
    lat_lo, lat_hi = bounds["south"] - 0.35, bounds["north"] + 0.35
    lon_sign = -1 if bounds["west"] < 0 else 1
    lat_sign = -1 if bounds["south"] < 0 else 1
    edges: dict[str, list] = {"top": [], "bottom": [], "left": [], "right": []}
    for lab in graticule_labels(words):
        x0, y0, x1, y1 = lab["box"]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        lon = lab["value"] * (-1 if lab["hemi"] == "W" else 1 if lab["hemi"] == "E" else lon_sign)
        lat = lab["value"] * (-1 if lab["hemi"] == "S" else 1 if lab["hemi"] == "N" else lat_sign)
        if lab["hemi"] not in ("N", "S") and lon_lo <= lon <= lon_hi and fx0 - margin <= cx <= fx1 + margin:
            side = ("top" if y1 <= fy0 + 2 and cy >= fy0 - margin else
                    "bottom" if y0 >= fy1 - 2 and cy <= fy1 + margin else None)
            if side:
                along = cx
                for k in (("tl", "tr") if side == "top" else ("bl", "br")):
                    if abs(cx - cn[k][0]) < snap:
                        along = cn[k][0]
                edges[side].append((along, lon, lab))
        if lab["hemi"] not in ("E", "W") and lat_lo <= lat <= lat_hi and fy0 - margin <= cy <= fy1 + margin:
            side = ("left" if x1 <= fx0 + 2 and cx >= fx0 - margin else
                    "right" if x0 >= fx1 - 2 and cx <= fx1 + margin else None)
            if side:
                along = cy
                for k in (("tl", "bl") if side == "left" else ("tr", "br")):
                    if abs(cy - cn[k][1]) < snap:
                        along = cn[k][1]
                edges[side].append((along, lat, lab))

    m_per_pt = scale * M_PER_IN / IN
    mid_lat = math.radians((bounds["north"] + bounds["south"]) / 2)
    fits, used = {}, []
    for side, pts in edges.items():
        vals = {round(v, 4) for _, v, _ in pts}
        if len(vals) < 2:
            continue
        a = np.array([p[0] for p in pts])
        v = np.array([p[1] for p in pts])
        if np.ptp(a) < 0.25 * ((fx1 - fx0) if side in ("top", "bottom") else (fy1 - fy0)):
            continue
        slope, icpt = np.polyfit(a, v, 1)
        if side in ("top", "bottom"):
            ground = abs(slope) * math.radians(1) * EARTH_R_M * math.cos(mid_lat)
        else:
            ground = abs(slope) * math.radians(1) * EARTH_R_M
        if abs(ground / m_per_pt - 1) > 0.04:
            continue
        if (slope < 0) != (side in ("left", "right")):
            # Latitude falls down the page and longitude grows across it.
            # OF-82-834's 41°15′ at its top corner, read as 41°, stood as far
            # from the 41°07′30″ below it the other way: the map upside down.
            continue
        if np.max(np.abs(slope * a + icpt - v)) * (1 / abs(slope)) > 4.0:   # pt off the line
            continue
        fits[side] = (float(slope), float(icpt))
        used += [{"edge": side, "value": round(val, 5), "at_pt": round(float(al), 1),
                  "text_box": [round(t, 1) for t in lab["box"]]} for al, val, lab in pts]
    if not fits:
        return None

    def lon_at(k):
        side = "top" if k in ("tl", "tr") else "bottom"
        fit = fits.get(side) or fits.get("bottom" if side == "top" else "top")
        if not fit:
            return bounds["west"] if k in ("tl", "bl") else bounds["east"]
        return fit[0] * cn[k][0] + fit[1]

    def lat_at(k):
        side = "left" if k in ("tl", "bl") else "right"
        fit = fits.get(side) or fits.get("right" if side == "left" else "left")
        if not fit:
            return bounds["north"] if k in ("tl", "tr") else bounds["south"]
        return fit[0] * cn[k][1] + fit[1]

    corners = {k: [round(float(lon_at(k)), 6), round(float(lat_at(k)), 6)] for k in ("tl", "tr", "br", "bl")}
    return {"corners_lonlat": corners, "graticule": {"edges_fitted": sorted(fits), "labels": used}}


def _signed(lab: dict, bounds: dict) -> tuple[float | None, float | None]:
    """(lon, lat) readings of a label: either may be None. Hemisphere letters
    decide; unlettered values go by which of the bounds' ranges (±1°) they fit."""
    v, hemi = lab["value"], lab["hemi"]
    lon_sign = -1 if bounds["west"] < 0 else 1
    lat_sign = -1 if bounds["south"] < 0 else 1
    lon = v * (-1 if hemi == "W" else 1 if hemi == "E" else lon_sign) if hemi not in ("N", "S") else None
    lat = v * (-1 if hemi == "S" else 1 if hemi == "N" else lat_sign) if hemi not in ("E", "W") else None
    if lon is not None and not (min(bounds["west"], bounds["east"]) - 1 <= lon <= max(bounds["west"], bounds["east"]) + 1):
        lon = None
    if lat is not None and not (bounds["south"] - 1 <= lat <= bounds["north"] + 1):
        lat = None
    return lon, lat


def graticule_frame(words: list, scale: int, bounds: dict, page_rect: pymupdf.Rect) -> dict | None:
    """The page's scale from its own graticule labels: a row of meridian labels
    (two values at least 30% of the page width apart) and a column of parallel
    labels (30% of its height) that imply the same page scale within 4%.

    NGMDB's bounds can be the publication's, not the plate's: I-2088's are
    0.25° x 0.375° but its map is 0.21° x 0.17°, and a face sought at the
    bounds' size re-laid the plate at 0.75x when it is at real size.

    Returns {"k", "bounds", "rows", "cols"}: k is the page's size relative to the
    paper plate; bounds are the labeled extremes. None without a consistent
    row and column."""
    lons, lats = [], []
    for lab in graticule_labels(words):
        x0, y0, x1, y1 = lab["box"]
        lon, lat = _signed(lab, bounds)
        if lon is not None:
            lons.append(((x0 + x1) / 2, (y0 + y1) / 2, lon))
        if lat is not None:
            lats.append(((x0 + x1) / 2, (y0 + y1) / 2, lat))

    def dedupe(pts):
        """One reading per label: two readers (or overlapping vision tiles)
        report the same label up to 0.7 in apart. Labels sharing a value
        otherwise sit at opposite ends of the face, inches apart."""
        out: list[list] = []
        for x, y, v in pts:
            for o in out:
                if abs(o[2] - v) < 1e-6 and math.hypot(o[0] - x, o[1] - y) < 0.75 * IN:
                    o[0], o[1], o[3] = (o[0] * o[3] + x) / (o[3] + 1), (o[1] * o[3] + y) / (o[3] + 1), o[3] + 1
                    break
            else:
                out.append([x, y, v, 1])
        return [(x, y, v) for x, y, v, _ in out]

    lons, lats = dedupe(lons), dedupe(lats)

    def groups(pts, axis):
        pts = sorted(pts, key=lambda p: p[axis])
        out, cur = [], []
        for p in pts:
            if cur and p[axis] - cur[-1][axis] > 0.5 * IN:
                out.append(cur)
                cur = []
            cur.append(p)
        if cur:
            out.append(cur)
        return out

    m_per_true_pt = scale * M_PER_IN / IN
    mid = math.radians((bounds["north"] + bounds["south"]) / 2)
    per_deg = {"lon": math.radians(1) * EARTH_R_M * math.cos(mid), "lat": math.radians(1) * EARTH_R_M}

    def fits(pts, axis, kind, span):
        out = []
        for g in groups(pts, 1 - axis):
            along = np.array([p[axis] for p in g])
            vals = np.array([p[2] for p in g])
            if len({round(v, 4) for v in vals}) < 2 or np.ptp(along) < span:
                continue
            a, b = np.polyfit(along, vals, 1)
            # 10 pt: vision positions wander that much; a misread value is off
            # by a hundred or more
            if np.max(np.abs(a * along + b - vals)) / abs(a) > 10.0:
                continue
            k = m_per_true_pt / (abs(a) * per_deg[kind])   # page pt per paper pt
            out.append({"at": float(np.mean([p[1 - axis] for p in g])), "a": float(a), "b": float(b),
                        "k": float(k), "n": len(g)})
        return out

    rows = fits(lons, 0, "lon", 0.3 * page_rect.width)
    cols = fits(lats, 1, "lat", 0.3 * page_rect.height)
    if not rows or not cols:
        return None
    ks = np.array([f["k"] for f in rows + cols])
    k = float(np.median(ks))
    if not (0.15 <= k <= 1.6) or np.any(np.abs(ks / k - 1) > 0.04):
        return None
    lon_vals = [p[2] for p in lons]
    lat_vals = [p[2] for p in lats]
    return {"k": k, "bounds": {"west": min(lon_vals), "east": max(lon_vals),
                               "south": min(lat_vals), "north": max(lat_vals)},
            "rows": rows, "cols": cols}


def graticule_points(page: pymupdf.Page, words: list, bounds: dict, scale: int) -> dict | None:
    """An affine page→lon/lat fit from labeled points: a longitude label and a
    latitude label printed together mark a corner of the map's outline (Map
    74, a park with a stepped boundary, labels every step). Each pair is
    snapped to the nearest crossing of long dark straight runs (the outline's
    corner) within 0.8 in, else taken at the pair's center.

    Fitted by trying every three points and keeping the largest set that
    agrees within 15 pt (a misread label falls out), then least squares. The
    fit must rest on four points or more, sit within 6 pt of them, and imply
    the map's scale within 4% on both axes. Returns {"lon", "lat"} (affine
    coefficients on [1, x, y]), "points" and "rms_pt", or None."""
    import itertools

    from .raster import dark_segments

    lons, lats = [], []
    for lab in graticule_labels(words):
        lon, lat = _signed(lab, bounds)
        if lon is not None:
            lons.append((lab, lon))
        if lat is not None:
            lats.append((lab, lat))

    def gap(a, b):
        dx = max(0.0, max(a[0], b[0]) - min(a[2], b[2]))
        dy = max(0.0, max(a[1], b[1]) - min(a[3], b[3]))
        return math.hypot(dx, dy)

    pairs, used = [], set()
    for la_lab, la in lats:
        cands = [(gap(la_lab["box"], lo_lab["box"]), i, lo_lab, lo) for i, (lo_lab, lo) in enumerate(lons)
                 if i not in used and lo_lab is not la_lab and gap(la_lab["box"], lo_lab["box"]) < 0.3 * IN]
        if not cands:
            continue
        _, i, lo_lab, lo = min(cands, key=lambda c: c[0])
        used.add(i)
        b1, b2 = la_lab["box"], lo_lab["box"]
        pairs.append(([min(b1[0], b2[0]), min(b1[1], b2[1]), max(b1[2], b2[2]), max(b1[3], b2[3])], lo, la))
    if len(pairs) < 4:
        return None

    vs, hs = dark_segments(page, min_len_in=0.4)
    pts = []
    for bx, lo, la in pairs:
        cx, cy = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2
        near_v = vs[np.abs(vs[:, 0] - cx) <= 0.8 * IN] if len(vs) else vs
        near_h = hs[np.abs(hs[:, 0] - cy) <= 0.8 * IN] if len(hs) else hs
        best = None
        for v in near_v:
            for h in near_h:
                x, y = v[0], h[0]
                if v[1] - 4 <= y <= v[2] + 4 and h[1] - 4 <= x <= h[2] + 4:
                    d = math.hypot(x - cx, y - cy)
                    if best is None or d < best[0]:
                        best = (d, x, y)
        pts.append(((best[1], best[2]) if best else (cx, cy), (lo, la)))
    P = np.array([p[0] for p in pts], dtype=float)
    L = np.array([p[1] for p in pts], dtype=float)
    mid = math.radians((bounds["north"] + bounds["south"]) / 2)
    true_pt_per_deg = {"lon": math.radians(1) * EARTH_R_M * math.cos(mid) / (scale * M_PER_IN / IN),
                       "lat": math.radians(1) * EARTH_R_M / (scale * M_PER_IN / IN)}
    A = np.c_[np.ones(len(P)), P]

    def resid(cl, ca):
        return np.hypot((A @ cl - L[:, 0]) * true_pt_per_deg["lon"], (A @ ca - L[:, 1]) * true_pt_per_deg["lat"])

    best = None
    for idx in itertools.combinations(range(len(P)), 3):
        A3 = A[list(idx)]
        if abs(np.linalg.det(A3)) < 1e-6:
            continue
        r = resid(np.linalg.solve(A3, L[list(idx), 0]), np.linalg.solve(A3, L[list(idx), 1]))
        inl = r < 15
        if best is None or inl.sum() > best[0].sum() or (inl.sum() == best[0].sum() and r[inl].sum() < best[1]):
            best = (inl, float(r[inl].sum()))
    if best is None or best[0].sum() < 4:
        return None
    inl = best[0]
    cl = np.linalg.lstsq(A[inl], L[inl, 0], rcond=None)[0]
    ca = np.linalg.lstsq(A[inl], L[inl, 1], rcond=None)[0]
    r = resid(cl, ca)[inl]
    k_lon = (1 / math.hypot(cl[1], cl[2])) / true_pt_per_deg["lon"]
    k_lat = (1 / math.hypot(ca[1], ca[2])) / true_pt_per_deg["lat"]
    if r.max() > 6 or abs(k_lon - 1) > 0.04 or abs(k_lat - 1) > 0.04:
        return None
    return {"lon": cl.tolist(), "lat": ca.tolist(), "rms_pt": round(float(np.sqrt((r ** 2).mean())), 2),
            "points": [{"pt": [round(float(p[0][0]), 1), round(float(p[0][1]), 1)],
                        "lonlat": [round(p[1][0], 6), round(p[1][1], 6)], "used": bool(u)}
                       for p, u in zip(pts, inl)]}


# The scales a plate of a publication may be at besides the publication's: a
# district or a detail map, an index map. Two of them 1.4% apart (1:62,500
# and 1:63,360) both pass the 4% test; the fit nearer its scale is kept.
STANDARD_SCALES = (12_000, 20_000, 24_000, 31_680, 48_000, 62_500, 63_360, 96_000, 100_000, 125_000, 250_000)


def graticule_fit(words: list, scale: int, bounds: dict, cover: bool = True, holds: list | None = None,
                  scales: list | tuple | None = None, printed: list | tuple = ()) -> dict | None:
    """`_graticule_fit` on the plate's full labels, and only if those give no
    fit, with its minutes-only labels too. Where the full labels are enough
    the others add nothing but their own scatter: with them in, Map 180 lost
    three passes and SIM 2997 one.

    `scales` are other scales the plate may be at (the ones it prints, the
    standard ones): a publication's plates are not all at its scale (Bulletin
    1153's plate 3 is at 1:48,000 under a 1:24,000 publication, PP 478's
    plate 2 at 1:96,000). `holds` are page points the fit is to take in (a
    section's line): a plate can carry two maps of one area side by side,
    labeled alike (PP 478's plate 5), and the one with more labels need not
    be the line's. Of the fits found, the one kept holds the points, then
    rests on most labels, then is at the map's own scale; one at another
    scale says so (`graticule_fit.scale`). Minutes-only labels, each
    offered as a latitude and as a longitude, are used only at the map's
    scale and at scales the plate prints (`printed`): at an unprinted one
    they made a fit at 1:48,000 across PP 478's two maps."""
    best = None
    for s in dict.fromkeys([scale] + list(printed) + list(scales or [])):
        f = _graticule_fit(words, s, bounds, cover, False, holds) or \
            (_graticule_fit(words, s, bounds, cover, True, holds) if s == scale or s in printed else None)
        if not f:
            continue
        g = f["graticule_fit"]
        key = (g["holds"], sum(lab["used"] for lab in g["labels"]), s == scale, abs(g["k"] - 1) < 0.02, -g["rms_pt"])
        if best is None or key > best[0]:
            best = (key, f, s)
    if best is None:
        return None
    f, s = best[1], best[2]
    if s != scale:
        f["graticule_fit"]["scale"] = s
        f["source"] += f", the plate at 1:{s:,}"
    return f


def _graticule_fit(words: list, scale: int, bounds: dict, cover: bool, minutes: bool,
                   holds: list | None = None) -> dict | None:
    """A map face from every latitude and longitude label on a plate, wherever
    it is printed: along a neatline, at the ragged edge of a strip of mapping,
    beside a tick inside the map.

    `graticule_frame` wants a row of meridian labels and a column of parallel
    labels, each across 30% of the page. A map of an irregular area has
    neither: OF-64-108 is a diagonal strip with one label where each 5′ line
    leaves the mapping, and I-2201's quadrangle is under half of a sheet that
    is mostly text. Here every label is one equation of a similarity (shift,
    scale k, rotation t) from the page to the ground:

        lon · P_lon = cE + p·x + q·y       (a meridian label at x, y)
        lat · P_lat = cN + q·x − p·y       (a parallel label)

    with p = cos t / k, q = sin t / k, and P the paper points to a degree at
    the map's scale. Every four labels that fix the four unknowns are tried;
    the fit most labels sit within 12 pt of is kept and refitted by least
    squares. Labels of an index map or a figure (another scale), and misread
    ones, fall out. The fit must rest on five labels or more, two values of
    longitude and two of latitude among them, sit within 8 pt of all of them,
    be turned under 1.5°, and put the page within 4% of the map's scale.

    Returns a face like `graticule_face`'s: `corners_pt` are where the
    corners of the bounds (widened to take in every label used, if `cover`)
    fall on the page, `corners_lonlat` their values. None without a fit."""
    import itertools

    mid = math.radians((bounds["north"] + bounds["south"]) / 2)
    pt_per_m = IN / (scale * M_PER_IN)
    P_lon = math.radians(1) * EARTH_R_M * math.cos(mid) * pt_per_m
    P_lat = math.radians(1) * EARTH_R_M * pt_per_m
    obs: list[list] = []   # x, y, value, is_lat, count
    for lab in graticule_labels(words):
        x0, y0, x1, y1 = lab["box"]
        lon, lat = _signed(lab, bounds)
        for v, is_lat in ((lon, 0), (lat, 1)):
            if v is None:
                continue
            x, y = (x0 + x1) / 2, (y0 + y1) / 2
            for o in obs:
                # one reading per label (two readers, overlapping vision tiles)
                if o[3] == is_lat and abs(o[2] - v) < 1e-6 and math.hypot(o[0] - x, o[1] - y) < 0.75 * IN:
                    o[0], o[1], o[4] = (o[0] * o[4] + x) / (o[4] + 1), (o[1] * o[4] + y) / (o[4] + 1), o[4] + 1
                    break
            else:
                obs.append([x, y, v, is_lat, 1])
    # Labels between the corners give minutes only ("45'", "37′30″"): the
    # degrees are those of a full label on the plate, and whether it is a
    # latitude or a longitude isn't known, so each is offered both ways and
    # the fit takes the one that sits on it. PP 349-B has full labels at its
    # four corners only, one of them misread, and nine of these. Not from
    # our OCR's words (six fields, with a confidence): Tesseract reads the
    # seconds as a word of their own or not at all, and 37′30″ read as 37′ is
    # a label half a minute out that agrees with the next one read the same.
    full = [o[:] for o in obs]
    for w in words if minutes else []:
        m = _MIN_RE.match(w[4].strip()) if len(w) >= 5 and len(w) != 6 and w[4] else None
        if not m or int(m.group(1)) >= 60:
            continue
        part = int(m.group(1)) / 60 + int(m.group(2) or 0) / 3600
        x, y = (w[0] + w[2]) / 2, (w[1] + w[3]) / 2
        for is_lat in (0, 1):
            lo, hi = (bounds["south"], bounds["north"]) if is_lat else sorted((bounds["west"], bounds["east"]))
            for deg in sorted({math.floor(abs(o[2])) for o in full if o[3] == is_lat}):
                v = math.copysign(deg + part, lo)
                if lo - 0.3 <= v <= hi + 0.3 and not any(
                        o[3] == is_lat and abs(o[2] - v) < 1e-6 and math.hypot(o[0] - x, o[1] - y) < 0.75 * IN
                        for o in obs):
                    obs.append([x, y, v, is_lat, 1])
    if len(obs) < 5 or len(obs) > 60:
        return None
    X = np.array([o[0] for o in obs])
    Y = np.array([o[1] for o in obs])
    V = np.array([o[2] for o in obs])
    is_lat = np.array([bool(o[3]) for o in obs])
    # rows of the design matrix on (cE, cN, p, q)
    A = np.where(is_lat[:, None], np.c_[np.zeros_like(X), np.ones_like(X), -Y, X],
                 np.c_[np.ones_like(X), np.zeros_like(X), X, Y])
    rhs = V * np.where(is_lat, P_lat, P_lon)

    def resid_pt(sol):
        return np.abs(A @ sol - rhs) / math.hypot(sol[2], sol[3])   # paper pt → page pt

    def sane(sol):
        n = math.hypot(sol[2], sol[3])
        if n < 1e-9:
            return False
        k, turn = 1 / n, math.degrees(math.atan2(sol[3], sol[2]))
        # every fit placing a section was turned 1.25° or less (2026-12-13);
        # SIM-2860's three wrong ones, chosen for holding their lines, 2.71°
        return abs(k - 1) <= 0.04 and abs(turn) <= 1.5

    # within the longitudes and latitudes the fit's labels span, give or take
    # half an inch: a fit whose labels are another map's does not hold them
    hold_pts = np.array(holds, float).reshape(-1, 2) if holds else None

    def holding(sol, inl):
        if hold_pts is None:
            return True
        lons, lats = V[inl & ~is_lat], V[inl & is_lat]
        if len(set(np.round(lons, 5))) < 2 or len(set(np.round(lats, 5))) < 2:
            return False
        cE_, cN_, p_, q_ = sol
        lon = (cE_ + p_ * hold_pts[:, 0] + q_ * hold_pts[:, 1]) / P_lon
        lat = (cN_ + q_ * hold_pts[:, 0] - p_ * hold_pts[:, 1]) / P_lat
        dlon, dlat = 0.5 * IN / P_lon, 0.5 * IN / P_lat
        return bool(((lon >= lons.min() - dlon) & (lon <= lons.max() + dlon) &
                     (lat >= lats.min() - dlat) & (lat <= lats.max() + dlat)).all())

    def strays(sol, inl):
        """Labels over an inch past the end of the line they name, by the
        catalog's bounds: a meridian's far south of the map is its index map's.
        PP 490's plate 1 prints 109°00′ at its map's corner and on the index
        3 inches below, 46 points west: five labels fit with either."""
        cE_, cN_, p_, q_ = sol
        lon, lat = (cE_ + p_ * X + q_ * Y) / P_lon, (cN_ + q_ * X - p_ * Y) / P_lat
        past = np.where(is_lat, np.maximum(bounds["west"] - lon, lon - bounds["east"]) * P_lon,
                        np.maximum(bounds["south"] - lat, lat - bounds["north"]) * P_lat)
        return int((past[inl] > IN).sum())

    best = None
    combos = list(itertools.combinations(range(len(obs)), 4))
    if len(combos) > 20_000:
        # OCR of a dense plate reads dips and bearings as degrees too
        pick = np.random.default_rng(0).choice(len(combos), 20_000, replace=False)
        combos = [combos[i] for i in sorted(pick)]
    for idx in combos:
        A4 = A[list(idx)]
        if abs(np.linalg.det(A4 / np.array([1.0, 1.0, 72.0, 72.0]))) < 1e-3:
            continue
        sol = np.linalg.solve(A4, rhs[list(idx)])
        if not sane(sol):
            continue
        r = resid_pt(sol)
        inl = r < 12.0
        key = (holding(sol, inl), int(inl.sum()), -strays(sol, inl), -float(r[inl].sum()))
        if best is None or key > best[0]:
            best = (key, inl)
    if best is None:
        return None
    inl = best[1]
    for _ in range(3):
        if inl.sum() < 5:
            return None
        sol = np.linalg.lstsq(A[inl], rhs[inl], rcond=None)[0]
        if not sane(sol):
            return None
        again = resid_pt(sol) < 12.0
        if (again == inl).all():
            break
        inl = again
    r = resid_pt(sol)
    lon_vals = sorted({round(float(v), 5) for v in V[inl & ~is_lat]})
    lat_vals = sorted({round(float(v), 5) for v in V[inl & is_lat]})
    if inl.sum() < 5 or len(lon_vals) < 2 or len(lat_vals) < 2 or r[inl].max() > 8.0:
        return None
    cE, cN, p, q = (float(v) for v in sol)
    k = 1 / math.hypot(p, q)

    def to_page(lon, lat):
        """Where a lon/lat sits on the page: the two equations solved for x, y."""
        e, n = lon * P_lon - cE, lat * P_lat - cN
        d = p * p + q * q
        return [(p * e + q * n) / d, (q * e - p * n) / d]

    box = {"west": min(lon_vals), "east": max(lon_vals), "south": min(lat_vals), "north": max(lat_vals)}
    if cover:
        box = {"west": min(box["west"], bounds["west"]), "east": max(box["east"], bounds["east"]),
               "south": min(box["south"], bounds["south"]), "north": max(box["north"], bounds["north"])}
    ll = {"tl": [box["west"], box["north"]], "tr": [box["east"], box["north"]],
          "br": [box["east"], box["south"]], "bl": [box["west"], box["south"]]}
    return {"method": "graticule_fit",
            "source": f"{int(inl.sum())} latitude and longitude labels",
            "corners_pt": {c: [round(v, 2) for v in to_page(*ll[c])] for c in ll},
            "corners_lonlat": ll,
            "graticule_fit": {"k": round(k, 4), "turn_deg": round(math.degrees(math.atan2(q, p)), 3),
                              "holds": holding(sol, inl),
                              "rms_pt": round(float(np.sqrt((r[inl] ** 2).mean())), 2),
                              "max_pt": round(float(r[inl].max()), 2),
                              "labels": [{"pt": [round(float(X[i]), 1), round(float(Y[i]), 1)],
                                          "lat" if is_lat[i] else "lon": round(float(V[i]), 5),
                                          "used": bool(inl[i]), "off_pt": round(float(r[i]), 1)}
                                         for i in range(len(obs))]}}


def graticule_face(page: pymupdf.Page, gf: dict, bounds: dict, scale: int) -> dict | None:
    """A map face from a plate's graticule fits (`graticule_frame`): each
    edge where its row or column puts the bounds' longitude or latitude, then
    moved onto the longest straight dark run within 0.3 in, if any (the
    neatline). For faces the content rectangle gets wrong (Bat Cave's took in
    the section below the map). Corners as `corners_pt`, with the bounds'
    lon/lat as `corners_lonlat`."""
    rows, cols = gf["rows"], gf["cols"]

    def lon_x(lon, y):
        r = min(rows, key=lambda f: abs(f["at"] - y))
        return (lon - r["b"]) / r["a"]

    def lat_y(lat, x):
        c = min(cols, key=lambda f: abs(f["at"] - x))
        return (lat - c["b"]) / c["a"]

    y_n0 = lat_y(bounds["north"], 0.0)
    y_s0 = lat_y(bounds["south"], 0.0)
    x_w = (lon_x(bounds["west"], y_n0) + lon_x(bounds["west"], y_s0)) / 2
    x_e = (lon_x(bounds["east"], y_n0) + lon_x(bounds["east"], y_s0)) / 2
    y_n = (lat_y(bounds["north"], x_w) + lat_y(bounds["north"], x_e)) / 2
    y_s = (lat_y(bounds["south"], x_w) + lat_y(bounds["south"], x_e)) / 2
    if not (x_e - x_w > 2 * IN and y_s - y_n > 2 * IN):
        return None
    from .raster import render
    from .vtrace import thin_linework

    snapped = []
    dpi = 150
    k = dpi / 72.0

    def snap(pos, lo, hi, vertical):
        """The neatline near `pos` as (m, c), across = m * along + c: the
        straight line within 0.3 in, tilted up to 3% (scans are skewed), with
        the most thin dark line along the edge's middle 80%, if over half
        inked. Bat Cave's neatline is too faint for the dark-run finder and
        skewed about 1°. None if no line qualifies."""
        span = 0.3 * IN
        a, b = lo + 0.1 * (hi - lo), hi - 0.1 * (hi - lo)
        clip = (pymupdf.Rect(pos - span, a, pos + span, b) if vertical else
                pymupdf.Rect(a, pos - span, b, pos + span)) & page.rect
        if clip.is_empty:
            return None
        mask, _ = thin_linework(render(page, dpi, clip=clip), dpi, thick=False)
        rr, cc = np.nonzero(mask)
        along, across = (rr, cc) if vertical else (cc, rr)
        n_along = mask.shape[0] if vertical else mask.shape[1]
        n_across = mask.shape[1] if vertical else mask.shape[0]
        best = (0.0, 0.0, 0.0)
        for m in np.arange(-0.03, 0.03001, 0.0005):
            c = np.round(across - m * along).astype(int)
            ok = (c >= 0) & (c < n_across)
            hist = np.bincount(c[ok], minlength=n_across).astype(float)
            hist = np.convolve(hist, np.ones(3), mode="same")   # a line 2-3 px wide
            i = int(np.argmax(hist))
            if hist[i] > best[0]:
                best = (float(hist[i]), float(m), float(i))
        if best[0] / n_along < 0.5:
            return None
        snapped.append(1)
        m, c_px = best[1], best[2]
        # back to page points: across_pt = across0 + (m * along_px + c_px) / k
        along0, across0 = (clip.y0, clip.x0) if vertical else (clip.x0, clip.y0)
        mm = m
        cc_pt = across0 + c_px / k - mm * along0
        return mm, cc_pt

    def meet(v, h):
        """x = mv*y + cv meets y = mh*x + ch."""
        mv, cv = v
        mh, ch = h
        y = (mh * cv + ch) / (1 - mh * mv)
        return [mv * y + cv, y]

    label_edges = {"W": (0.0, x_w), "E": (0.0, x_e), "N": (0.0, y_n), "S": (0.0, y_s)}
    lines = {"W": snap(x_w, y_n, y_s, True), "E": snap(x_e, y_n, y_s, True),
             "N": snap(y_n, x_w, x_e, False), "S": snap(y_s, x_w, x_e, False)}
    # A snap can land on a road or a scale bar just inside the margin: keep the
    # set of snapped edges whose face is nearest the size the bounds give.
    import itertools

    ws, wn, h = expected_face_in(bounds, scale)
    best = None
    for use in itertools.product([False, True], repeat=4):
        if any(u and lines[e] is None for u, e in zip(use, "WENS")):
            continue
        ed = {e: (lines[e] if u else label_edges[e]) for u, e in zip(use, "WENS")}
        cn = {"tl": meet(ed["W"], ed["N"]), "tr": meet(ed["E"], ed["N"]),
              "br": meet(ed["E"], ed["S"]), "bl": meet(ed["W"], ed["S"])}
        err = max(abs((cn["br"][0] - cn["bl"][0]) / IN / ws - 1), abs((cn["tr"][0] - cn["tl"][0]) / IN / wn - 1),
                  abs((cn["bl"][1] - cn["tl"][1]) / IN / h - 1))
        key = (round(err / 0.005), -sum(use))
        if best is None or key < best[0]:
            best = (key, cn, sum(use))
    _, corners, n_snapped = best
    snapped[:] = [1] * n_snapped
    return {"method": "graticule", "source": "graticule labels" + (f", {len(snapped)} edge(s) on neatlines"
                                                                  if snapped else ""),
            "corners_pt": corners,
            "corners_lonlat": {"tl": [bounds["west"], bounds["north"]], "tr": [bounds["east"], bounds["north"]],
                               "br": [bounds["east"], bounds["south"]], "bl": [bounds["west"], bounds["south"]]}}
