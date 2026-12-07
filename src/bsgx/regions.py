"""Unit polygons for sections that aren't vector fills: scans, line drawings,
patterned plates.

Inside the section body (below the land surface, above the section's base,
between its end lines), units are regions: areas of one colour bounded by
dark contact and fault lines. Colour patterns (dots, dashes) are smoothed
away first, text is lifted out of the linework so labels don't split units,
and every pixel the segmentation leaves unassigned (lines, text, slivers)
goes to its nearest region, so the body is fully partitioned. A line drawing
is the one-colour case: white regions between lines.
"""

import cv2
import numpy as np
import pymupdf
from scipy import ndimage
from shapely.geometry import Point, Polygon

from .raster import render

DPI = 200
MIN_REGION_IN2 = 0.012       # smaller connected pieces are absorbed by neighbours
MERGE_DELTA_E = 12.0         # colour clusters closer than this are one colour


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


def segment(page: pymupdf.Page, sec: dict, words: list, y_bottom: float) -> list[dict]:
    """Regions of one section: shapely polygon (page points), median colour, cluster."""
    frame = pymupdf.Rect(sec["frame_pt"])
    img = render(page, DPI, clip=frame)
    h, w = img.shape[:2]
    s = DPI / 72.0
    body = _body_mask(h, w, frame, s, sec["surface_pt"], tuple(sec["extent_x_pt"]), y_bottom)
    text = np.zeros((h, w), dtype=bool)
    for wd in words:  # text is neither linework nor a unit: its pixels go to the region around it
        if wd[2] < frame.x0 or wd[0] > frame.x1 or wd[3] < frame.y0 or wd[1] > frame.y1:
            continue
        c0, c1 = int((wd[0] - frame.x0) * s) - 2, int((wd[2] - frame.x0) * s) + 3
        r0, r1 = int((wd[1] - frame.y0) * s) - 2, int((wd[3] - frame.y0) * s) + 3
        text[max(0, r0):r1, max(0, c0):c1] = True
    return segment_image(img, body, text, lambda x, y: (frame.x0 + x / s, frame.y0 + y / s), s * s,
                         absorb_thin=True)


def segment_image(img: np.ndarray, body: np.ndarray, text: np.ndarray, to_xy, px_per_unit2: float,
                  dpi: int = DPI, merge_delta_e: float = MERGE_DELTA_E, k: int = 10,
                  absorb_thin: bool = False) -> list[dict]:
    """The segmentation itself, on any image: body mask in, regions out.

    `to_xy(col, row)` maps pixel coordinates to the output coordinates;
    `px_per_unit2` converts an output-unit area back to pixels.
    """
    h, w = img.shape[:2]
    if body.sum() < 1000:
        return []
    lum = img.mean(axis=2)
    paper = float(np.percentile(lum[body], 95))
    sat = img.max(axis=2).astype(int) - img.min(axis=2)
    lines = (lum < paper - 110) & (sat < 90) & ~text

    # Smooth patterns, then cluster colours (Lab) inside the body.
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
    min_px = MIN_REGION_IN2 * dpi * dpi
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
LABEL_REACH_DELTA_E = 40.0   # an inch of distance weighs this much colour difference
LEGEND_DELTA_E = 6.0         # a region this near one legend colour, and no other, is that unit


def label_regions(regions: list[dict], words: list, frame: pymupdf.Rect, known: set[str] | None,
                  canon, near: list | None = None, legend_fill: dict | None = None) -> list[dict]:
    """A symbol for each region: the unit label inside it, else (when the region's
    colour cluster carries exactly one label elsewhere) that label.

    `canon(word) -> symbol | None` decides what counts as a unit label.

    `near` are labels as (Point, symbol) that needn't lie in their unit: on a
    scanned section a label stands above the land surface over its unit, or
    beside it on a leader line. Each names a region within 0.35 in: the one
    whose colour is nearest the unit's legend swatch (`legend_fill`: symbol →
    rgb), nearer regions preferred; without a swatch colour, the nearest.
    With `legend_fill`, regions still unnamed take the unit whose swatch
    colour they match, where one swatch is near and no other is.
    """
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
    for pt, sym in near or []:
        cands = [(d, i) for i, r in enumerate(regions) if (d := r["geom"].distance(pt)) < LABEL_REACH_IN * 72]
        if not cands:
            continue
        if sym in swatch:
            _, i = min(cands, key=lambda c: float(np.linalg.norm(labs[c[1]] - swatch[sym]))
                       + LABEL_REACH_DELTA_E * c[0] / 72)
        else:
            _, i = min(cands)
        hits[i].append((pt, sym))
    out = [({"symbol": pick_label(h, r["geom"]), "how": "label"} if h else None) for r, h in zip(regions, hits)]
    out = borrow_labels(regions, out)
    # Swatch colours name regions only on a coloured map. A line drawing's
    # swatches are all paper: with one of them read, every blank region
    # "matched" it (Bat Cave's two regions both came out Qal).
    pairs = [float(np.linalg.norm(a - b)) for i, a in enumerate(swatch.values()) for b in list(swatch.values())[i + 1:]]
    if len(swatch) >= 3 and float(np.median(pairs)) > 2 * LEGEND_DELTA_E:
        for i, o in enumerate(out):
            if o["symbol"]:
                continue
            d = sorted((float(np.linalg.norm(labs[i] - l)), sym) for sym, l in swatch.items())
            if d[0][0] < LEGEND_DELTA_E and (len(d) == 1 or d[1][0] > d[0][0] + LEGEND_DELTA_E):
                out[i] = {"symbol": d[0][1], "how": "near_legend_colour"}
    return out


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
    """Fill the unlabelled entries of `out` (None) from labelled regions' colours."""
    # An unlabelled region takes a label only from a labelled region of nearly the
    # same colour, and only if no differently-labelled region is about as close:
    # units in one colour family (Dakota and Mancos greens) must not borrow each
    # other's names. Line drawings (all white) never borrow.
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
        white = labs[i][0] > 92 and abs(labs[i][1]) < 4 and abs(labs[i][2]) < 4
        if (best and best[0][1] < BORROW_DELTA_E and not white and
                (len(best) == 1 or best[1][1] > best[0][1] + BORROW_MARGIN)):
            out[i] = {"symbol": best[0][0], "how": "region_colour"}
        else:
            out[i] = {"symbol": None, "how": "unmatched"}
    return out


BORROW_DELTA_E = 6.0
BORROW_MARGIN = 6.0


def _lab(rgb) -> np.ndarray:
    px = np.array([[np.clip(np.array(rgb) * 255, 0, 255)]], dtype=np.uint8)
    lab = cv2.cvtColor(px, cv2.COLOR_RGB2LAB)[0, 0].astype(float)
    return np.array([lab[0] * 100 / 255, lab[1] - 128, lab[2] - 128])
