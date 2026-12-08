"""Score the scan path's unit polygons against sections whose answer is known.

    uv run python tools/polygon_benchmark.py [--images] [--id 113783] [--method regions.py] [--rebuild]

A section on a born-digital plate is drawn with the publisher's own vector
fills. Rendered to pixels it is a drawing whose right polygons are known, so
the method used on scans (`regions.segment_image`) can be run on the picture
and scored against the fills. VECTORIZING.md says what the scores mean and
what they leave out.

The sections are found once and kept in ~/bsg-cross/benchmark/cases/ (ten
minutes; `--rebuild` does it again, after a change to how sections are found
or a new vector map). Scoring them takes about a minute a method. `--images`
writes the picture, the truth and the prediction, one above the other, for
every section and condition to ~/bsg-cross/benchmark/.

Another method is scored by adding it to METHODS: a function from (image,
body mask, text mask, dpi) to a label image.
"""

import collections
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import pymupdf
from scipy import ndimage

from bsgx import db
from bsgx.check import QUAD_SCALES, SNAP_MAX_DEG, add_located, load_plates, rotated_plate, section_frames, upright
from bsgx.config import HOME
from bsgx.georef import snap_bounds
from bsgx.raster import render
from bsgx.regions import DPI, _body_mask, segment_image
from bsgx.section import find_sections

IN = 72.0
OUT = HOME / "benchmark"
CASES = OUT / "cases"
TOL_IN = 0.02            # a predicted contact this near a true one is right
SMALL_IN2 = 0.05         # truth regions under this are "small": thin beds, lenses, slivers of a unit
COVER_MIN = 0.4          # a case whose fills cover less of its body than this has the wrong frame
SPECK_IN2 = 0.0015       # truth regions under this are pattern marks, not units: given to their surroundings


# ---------------------------------------------------------------- methods

def regions_py(img: np.ndarray, body: np.ndarray, text: np.ndarray, dpi: int) -> np.ndarray:
    """The pipeline's scan path as it stands, scored on the polygons it
    returns (simplified outlines, outer rings), not on its internal labels."""
    h, w = body.shape
    regs = segment_image(img, body, text, lambda x, y: (x, y), 1.0, dpi=dpi, absorb_thin=True)
    out = np.zeros((h, w), dtype=np.int32)
    for i, r in enumerate(sorted(regs, key=lambda r: -r["geom"].area), start=1):
        cv2.fillPoly(out, [np.round(np.array(r["geom"].exterior.coords)).astype(np.int32)], i)
    return np.where(body, out, 0)


def as_polygons(labels: np.ndarray, body: np.ndarray) -> np.ndarray:
    """A label image as the polygons it would be released as: each region's
    outer rings, simplified to 1.5 px, the larger painted first."""
    out = np.zeros(labels.shape, dtype=np.int32)
    ids, areas = np.unique(labels[labels > 0], return_counts=True)
    boxes = ndimage.find_objects(labels)
    for rid in ids[np.argsort(-areas)]:
        sl = boxes[rid - 1]
        mask = (labels[sl] == rid).astype(np.uint8)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for cnt in contours:
            if len(cnt) < 3:
                continue
            approx = cv2.approxPolyDP(cnt, 1.5, True) + (sl[1].start, sl[0].start)
            if len(approx) >= 3:
                cv2.fillPoly(out, [approx.astype(np.int32)], int(rid))
    return np.where(body, out, 0)


SAME_UNIT = 7.0          # two regions whose colours are this close (OpenCV Lab units) are one unit
MIN_REGION_IN2 = 0.006   # a region smaller than this joins the neighbour most like it
LINE_IN = 0.03           # a basin no wider than this, and darker than what it lies between, is a drawn line


def _touching(labels: np.ndarray) -> np.ndarray:
    """Pairs of different regions that share an edge, each once."""
    pairs = np.concatenate([
        np.stack([labels[:, :-1].ravel(), labels[:, 1:].ravel()], axis=1),
        np.stack([labels[:-1, :].ravel(), labels[1:, :].ravel()], axis=1)])
    pairs = pairs[(pairs[:, 0] != pairs[:, 1]) & (pairs.min(axis=1) > 0)]
    pairs.sort(axis=1)
    return np.unique(pairs, axis=0)


def _colours(labels: np.ndarray, lab: np.ndarray, quiet: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Each region's mean colour over its quiet pixels (all of them if it has
    none), how many those are, and its area."""
    n = int(labels.max())
    flat = labels.ravel()
    area = np.bincount(flat, minlength=n + 1).astype(np.float64)
    out = []
    for sel in (quiet.ravel(), np.ones(flat.shape, dtype=bool)):
        cnt = np.bincount(flat[sel], minlength=n + 1).astype(np.float64)
        col = np.stack([np.bincount(flat[sel], weights=lab[..., c].ravel()[sel], minlength=n + 1)
                        for c in range(3)], axis=1) / np.maximum(cnt, 1)[:, None]
        out.append((cnt, col))
    (nq, cq), (_, call) = out
    return np.where(nq[:, None] > 0, cq, call), np.maximum(nq, 1), area


def _relabel(labels: np.ndarray, parent: np.ndarray) -> np.ndarray:
    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    roots = np.array([root(i) for i in range(len(parent))])
    roots[0] = 0
    _, dense = np.unique(roots, return_inverse=True)
    return dense[labels].astype(np.int32)


def _join_same(labels: np.ndarray, lab: np.ndarray, quiet: np.ndarray, same_unit: float) -> np.ndarray:
    """Touching regions of one colour become one: nearest colours first, each
    test against what the two have grown into."""
    colour, weight, _ = _colours(labels, lab, quiet)
    pairs = _touching(labels)
    parent = np.arange(int(labels.max()) + 1)

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    gap = np.linalg.norm(colour[pairs[:, 0]] - colour[pairs[:, 1]], axis=1)
    for i in np.argsort(gap):
        a, b = root(pairs[i, 0]), root(pairs[i, 1])
        if a != b and np.linalg.norm(colour[a] - colour[b]) < same_unit:
            colour[a] = (colour[a] * weight[a] + colour[b] * weight[b]) / (weight[a] + weight[b])
            weight[a] += weight[b]
            parent[b] = a
    return _relabel(labels, parent)


def _absorb(labels: np.ndarray, lab: np.ndarray, quiet: np.ndarray, which: np.ndarray) -> np.ndarray:
    """Regions flagged in `which` join the touching region most like them."""
    colour, _, area = _colours(labels, lab, quiet)
    neighbours = collections.defaultdict(set)
    for a, b in _touching(labels):
        neighbours[a].add(b)
        neighbours[b].add(a)
    parent = np.arange(int(labels.max()) + 1)

    def root(i):
        while parent[i] != i:
            i = parent[i]
        return i
    for rid in sorted(np.nonzero(which)[0], key=lambda i: area[i]):
        around = {root(j) for j in neighbours[rid]} - {rid}
        keep = [j for j in around if not which[j]] or list(around)
        if keep:
            parent[rid] = min(keep, key=lambda j: np.linalg.norm(colour[rid] - colour[j]))
    return _relabel(labels, parent)


def line_first(img: np.ndarray, body: np.ndarray, text: np.ndarray, dpi: int,
               same_unit: float = SAME_UNIT) -> np.ndarray:
    """Shapes from the drawn lines, names from colour.

    1. A boundary map: thin dark strokes (contacts, faults, pattern marks,
       any line) and changes of colour, with no blurring of the picture.
    2. Basins: the quiet places between boundaries, each an area no line or
       colour edge crosses, grown out to meet in the middle of the lines.
       Patterns and lines that are not contacts make too many basins on
       purpose.
    3. A basin that is a drawn line (thin, and darker than what lies either
       side) is shared out between its neighbours.
    4. Join basins that touch and are the same colour. A basin's colour is
       the mean of its quiet pixels, which is far steadier than a pixel's, so
       the test can be tight; a unit cut by a drill hole or a fault is joined
       back, and two pale units with a contact between them are not.
    5. A basin too small to be a unit joins the neighbour most like it, and
       what that brings together is joined again."""
    k = dpi / 200.0
    h, w = body.shape
    lab = cv2.cvtColor(cv2.medianBlur(img, 3), cv2.COLOR_RGB2LAB).astype(np.float32)
    r = 2 * int(round(3 * k)) + 1
    dark = cv2.morphologyEx(lab[..., 0], cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r)))
    soft = cv2.GaussianBlur(lab, (0, 0), sigmaX=1.0 * k)
    grad = np.sqrt(sum(cv2.Sobel(soft[..., c], cv2.CV_32F, 1, 0) ** 2 + cv2.Sobel(soft[..., c], cv2.CV_32F, 0, 1) ** 2
                       for c in range(3))) / 4.0
    edge = np.maximum(dark, grad)
    edge[text] = 0.0
    quiet = (edge < 6.0) & body & ~text
    seeds, n = ndimage.label(ndimage.binary_erosion(quiet, iterations=max(1, int(round(k)))))
    if n == 0:
        return np.zeros((h, w), dtype=np.int32)
    # Every other pixel (a line, a pattern mark, a letter) goes to the nearest
    # basin, so a line is split down its middle. Not a watershed on the
    # boundary map: scipy's and OpenCV's both price a step by the difference
    # between two pixels, not by how strong the boundary is, so a basin
    # creeps up the soft end of a stroke and runs the length of it.
    _, (iy, ix) = ndimage.distance_transform_edt(seeds == 0, return_indices=True)
    basins = np.where(body, seeds[iy, ix], 0).astype(np.int32)

    # drawn lines that came out as basins of their own
    walls = np.zeros((h, w), dtype=bool)
    walls[:, :-1] |= basins[:, :-1] != basins[:, 1:]
    walls[:-1, :] |= basins[:-1, :] != basins[1:, :]
    half_width = ndimage.maximum(ndimage.distance_transform_edt(~walls), basins, index=np.arange(n + 1))
    colour, _, _ = _colours(basins, lab, quiet)
    lightest_beside = np.full(n + 1, -np.inf)
    for a, b in _touching(basins):
        lightest_beside[a] = max(lightest_beside[a], colour[b, 0])
        lightest_beside[b] = max(lightest_beside[b], colour[a, 0])
    thin = half_width <= LINE_IN * dpi / 2
    line = thin & (colour[:, 0] < lightest_beside - 12)
    line[0] = False
    if line.any():
        gone = line[basins]
        _, (iy, ix) = ndimage.distance_transform_edt(gone | (basins == 0), return_indices=True)
        basins = np.where(gone & body, basins[iy, ix], basins)

    labels = _join_same(basins, lab, quiet, same_unit)
    area = np.bincount(labels.ravel(), minlength=int(labels.max()) + 1)
    small = area < MIN_REGION_IN2 * dpi * dpi
    small[0] = False
    labels = _absorb(labels, lab, quiet, small)
    labels = _join_same(labels, lab, quiet, same_unit)
    return as_polygons(labels, body)


METHODS = {"regions.py": regions_py, "line-first": line_first}


# ---------------------------------------------------------------- inputs

def scan_like(img: np.ndarray) -> np.ndarray:
    """A clean render made to look scanned: soft, on yellowed paper, grainy,
    JPEG-compressed. Always the same damage for the same picture."""
    x = cv2.GaussianBlur(img.astype(np.float32), (0, 0), sigmaX=0.8)
    x *= np.array([0.97, 0.95, 0.89], dtype=np.float32)
    x += np.random.default_rng(0).normal(0.0, 5.0, x.shape).astype(np.float32)
    x = np.clip(x, 0, 255).astype(np.uint8)
    ok, buf = cv2.imencode(".jpg", cv2.cvtColor(x, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 50])
    return cv2.cvtColor(cv2.imdecode(buf, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)


def truth_of(sec: dict, frame: pymupdf.Rect, body: np.ndarray) -> tuple[np.ndarray, np.ndarray, int]:
    """(region image, unit image, specks dropped). Fills painted in drawing
    order, a unit being a fill colour; regions are connected areas of a unit."""
    h, w = body.shape
    s = DPI / IN
    unit = np.zeros((h, w), dtype=np.int32)
    colours: dict[tuple, int] = {}
    for geom, rgb in sec["_fills"]:
        uid = colours.setdefault(rgb, len(colours) + 1)
        for poly in getattr(geom, "geoms", [geom]):
            if poly.geom_type != "Polygon" or poly.is_empty:
                continue
            mask = np.zeros((h, w), dtype=np.uint8)
            ring = lambda r: np.round((np.array(r.coords) - (frame.x0, frame.y0)) * s).astype(np.int32)
            cv2.fillPoly(mask, [ring(poly.exterior)], 1)
            for hole in poly.interiors:
                cv2.fillPoly(mask, [ring(hole)], 0)
            unit[mask.astype(bool)] = uid
    unit[~body] = 0
    region = np.zeros((h, w), dtype=np.int32)
    n = 0
    for uid in range(1, len(colours) + 1):
        comp, k = ndimage.label(unit == uid)
        region[comp > 0] = comp[comp > 0] + n
        n += k
    # pattern marks and slivers join what surrounds them
    sizes = np.bincount(region.ravel(), minlength=n + 1)
    speck = (sizes < SPECK_IN2 * DPI * DPI) & (np.arange(n + 1) > 0) & (sizes > 0)
    if speck.any():
        small = speck[region]
        _, (iy, ix) = ndimage.distance_transform_edt(small | (region == 0), return_indices=True)
        region = np.where(small, region[iy, ix], region)
        unit = np.where(small, unit[iy, ix], unit)
    return region, unit, int(speck.sum())


def sections_of(conn, ngmdb_id: int):
    """(plate, section) for every vector-fill section on a map's plates."""
    m = conn.execute("SELECT * FROM maps WHERE ngmdb_id = ?", (ngmdb_id,)).fetchone()
    raw = {k: m[k] for k in ("north", "south", "east", "west")}
    bounds, snap = snap_bounds(raw) if m["scale"] in QUAD_SCALES or m["scale"] >= 100_000 else (raw, 0.0)
    if snap > SNAP_MAX_DEG:
        bounds = raw
    plates = load_plates(conn, ngmdb_id, bounds, m["scale"], log=lambda *a: None)
    # as `check` finds them: on the plate as printed, on the plate turned (a
    # section drawn up the page), and where a vision model boxed a drawing
    # (its replies are cached from the map's last check)
    seen = set()
    for pl in plates + [rotated_plate(pl, d) for pl in plates for d in (90, 270)]:
        if not pl.drawings:
            continue
        secs = find_sections(pl.page, pl.words, pl.drawings)
        if pl.rotation:
            secs = [s for s in secs if upright(pl.page, pymupdf.Rect(s["frame_pt"]))]
        else:
            located = section_frames(pl.page)
            if located:
                secs = add_located(pl.page, pl.words, pl.drawings, secs, located)
        for s in secs:
            key = (pl.sha, pl.number, pl.rotation, tuple(round(v) for v in s["frame_pt"]))
            if s.get("_fills") and s.get("surface_method") == "vector" and key not in seen:
                seen.add(key)
                yield m, pl, s


# ---------------------------------------------------------------- scores

def _contacts(lab: np.ndarray, scored: np.ndarray) -> np.ndarray:
    """Pixels where a region meets a different one, both scored."""
    out = np.zeros(lab.shape, dtype=bool)
    out[:, :-1] |= (lab[:, :-1] != lab[:, 1:]) & scored[:, :-1] & scored[:, 1:]
    out[:-1, :] |= (lab[:-1, :] != lab[1:, :]) & scored[:-1, :] & scored[1:, :]
    return out


def score(region: np.ndarray, unit: np.ndarray, pred: np.ndarray) -> dict:
    scored = region > 0
    n = int(scored.sum())
    t, u, p = region[scored], unit[scored], pred[scored]
    t_ids, t_inv = np.unique(t, return_inverse=True)
    p_ids, p_inv = np.unique(p, return_inverse=True)
    u_ids, u_inv = np.unique(u, return_inverse=True)
    tp = np.zeros((len(t_ids), len(p_ids)), dtype=np.int64)
    np.add.at(tp, (t_inv, p_inv), 1)
    up = np.zeros((len(u_ids), len(p_ids)), dtype=np.int64)
    np.add.at(up, (u_inv, p_inv), 1)
    t_area, p_area = tp.sum(axis=1), tp.sum(axis=0)
    # predicted area outside the scored pixels counts against a match too
    p_all = np.bincount(pred.ravel(), minlength=int(pred.max()) + 1)[p_ids]
    iou = tp / (t_area[:, None] + p_all[None, :] - tp)
    real = p_ids > 0                      # pred 0 is "no region here"
    best = iou[:, real].max(axis=1) if real.any() else np.zeros(len(t_ids))
    small = t_area < SMALL_IN2 * DPI * DPI
    tol = max(1, int(round(TOL_IN * DPI)))
    ct, cp = _contacts(region, scored), _contacts(pred, scored)
    near_t = ndimage.distance_transform_edt(~ct) <= tol
    near_p = ndimage.distance_transform_edt(~cp) <= tol
    prec = float((cp & near_t).sum() / cp.sum()) if cp.any() else 0.0
    rec = float((ct & near_p).sum() / ct.sum()) if ct.any() else 1.0
    return {
        "px": n, "truth_regions": len(t_ids), "small_regions": int(small.sum()),
        "pred_regions": int(real.sum()),
        "recovered": float((best * t_area).sum() / n),
        "found": float((best >= 0.5).mean()),
        "found_n": int((best >= 0.5).sum()),
        "found_small_n": int((best[small] >= 0.5).sum()),
        "found_small": float((best[small] >= 0.5).mean()) if small.any() else None,
        "purity": float(up[:, real].max(axis=0).sum() / n) if real.any() else 0.0,
        "unassigned": float((p == 0).mean()),
        "pieces": float(real.sum() / len(t_ids)),
        "precision": prec, "recall": rec,
        "f1": 2 * prec * rec / (prec + rec) if prec + rec else 0.0,
        "contact_px": int(ct.sum()), "pred_contact_px": int(cp.sum()),
        "contact_hit": int((ct & near_p).sum()), "pred_contact_hit": int((cp & near_t).sum()),
    }


def pooled(rows: list[dict]) -> dict:
    """All sections as one: by area, by region and by length of contact."""
    px = sum(r["px"] for r in rows)
    tr, sm = sum(r["truth_regions"] for r in rows), sum(r["small_regions"] for r in rows)
    prec = sum(r["pred_contact_hit"] for r in rows) / max(1, sum(r["pred_contact_px"] for r in rows))
    rec = sum(r["contact_hit"] for r in rows) / max(1, sum(r["contact_px"] for r in rows))
    return {
        "px": px, "truth_regions": tr, "small_regions": sm, "pred_regions": sum(r["pred_regions"] for r in rows),
        "recovered": sum(r["recovered"] * r["px"] for r in rows) / px,
        "found": sum(r["found_n"] for r in rows) / tr,
        "found_small": sum(r["found_small_n"] for r in rows) / sm if sm else None,
        "purity": sum(r["purity"] * r["px"] for r in rows) / px,
        "unassigned": sum(r["unassigned"] * r["px"] for r in rows) / px,
        "pieces": sum(r["pred_regions"] for r in rows) / tr,
        "precision": prec, "recall": rec, "f1": 2 * prec * rec / (prec + rec) if prec + rec else 0.0,
    }


# ---------------------------------------------------------------- pictures

def _paint(lab: np.ndarray) -> np.ndarray:
    rng = np.random.default_rng(1)
    table = rng.integers(60, 235, size=(int(lab.max()) + 1, 3), dtype=np.uint8)
    table[0] = 255
    img = table[lab]
    edge = np.zeros(lab.shape, dtype=bool)
    edge[:, :-1] |= lab[:, :-1] != lab[:, 1:]
    edge[:-1, :] |= lab[:-1, :] != lab[1:, :]
    img[edge] = 30
    return img


def picture(path: Path, img: np.ndarray, region: np.ndarray, pred: np.ndarray) -> None:
    gap = np.full((6, img.shape[1], 3), 255, dtype=np.uint8)
    path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(path), cv2.cvtColor(np.vstack([img, gap, _paint(region), gap, _paint(pred)]), cv2.COLOR_RGB2BGR))


# ---------------------------------------------------------------- run

CONDITIONS = ["clean", "scan", "scan, no words"]


def vector_maps(conn) -> list[int]:
    """Maps with a section whose record says its surface came from vector fills."""
    ids = set()
    for (path,) in conn.execute("SELECT record_path FROM sections"):
        p = Path(path)
        if p.exists():
            rec = json.loads(p.read_text())
            if (rec.get("section") or {}).get("surface_method") == "vector" and rec.get("polygons"):
                ids.add(rec["ngmdb_id"])
    return sorted(ids)


def short(series: str) -> str:
    return (series or "").replace("Scientific Investigations Map", "SIM").replace("Open-File Report", "").strip()


def build_cases(conn, only: int | None) -> None:
    """Find every vector section and keep what scoring needs: its picture, the
    body and word masks and the truth. Finding them is the slow part (every
    plate is also read turned both ways), so it is done once."""
    CASES.mkdir(parents=True, exist_ok=True)
    for ngmdb_id in ([only] if only else vector_maps(conn)):
        for old in CASES.glob(f"{ngmdb_id}-*.npz"):
            old.unlink()
        for m, pl, sec in sections_of(conn, ngmdb_id):
            frame = pymupdf.Rect(sec["frame_pt"])
            s = DPI / IN
            clean = np.ascontiguousarray(render(pl.page, DPI, clip=frame))
            h, w = clean.shape[:2]
            y_bottom = sec.get("base_y_pt", sec["axis"]["y_bottom"]) + 0.03 * IN
            body = _body_mask(h, w, frame, s, sec["surface_pt"], tuple(sec["extent_x_pt"]), y_bottom)
            region, unit, specks = truth_of(sec, frame, body)
            if (region > 0).sum() < 2000:
                continue
            text = np.zeros((h, w), dtype=bool)
            for wd in pl.words:
                if wd[2] < frame.x0 or wd[0] > frame.x1 or wd[3] < frame.y0 or wd[1] > frame.y1:
                    continue
                c0, c1 = int((wd[0] - frame.x0) * s) - 2, int((wd[2] - frame.x0) * s) + 3
                r0, r1 = int((wd[1] - frame.y0) * s) - 2, int((wd[3] - frame.y0) * s) + 3
                text[max(0, r0):r1, max(0, c0):c1] = True
            name = f"{short(m['series'])} {sec['label']}"
            np.savez_compressed(CASES / f"{ngmdb_id}-{sec['label']}-{pl.rotation}.npz", clean=clean, body=body,
                                text=text, region=region, unit=unit, name=name, ngmdb_id=ngmdb_id, specks=specks)
            print(f"  {name}: {int(region.max())} truth regions", file=sys.stderr)


def run(only: int | None, images: bool, methods: list[str]) -> dict:
    results = collections.defaultdict(list)        # (method, condition) -> rows
    for path in sorted(CASES.glob(f"{only}-*.npz" if only else "*.npz")):
        case = np.load(path)
        clean, body, text, region, unit = (case[k] for k in ("clean", "body", "text", "region", "unit"))
        if (region > 0).sum() < COVER_MIN * body.sum():
            # the frame takes in something that isn't this section (a rough
            # box from the vision model, a neighbouring drawing)
            print(f"  left out, fills cover {(region > 0).sum() / body.sum():.0%} of its frame: {case['name']}", file=sys.stderr)
            continue
        damaged = scan_like(clean)
        for cond, img, txt in (("clean", clean, text), ("scan", damaged, text),
                               ("scan, no words", damaged, np.zeros_like(text))):
            for method in methods:
                pred = METHODS[method](img, body, txt, DPI)
                row = score(region, unit, pred) | {"section": str(case["name"]), "ngmdb_id": int(case["ngmdb_id"]),
                                                   "specks": int(case["specks"])}
                results[(method, cond)].append(row)
                if images:
                    tag = cond.replace(", ", "-").replace(" ", "-")
                    picture(OUT / f"{path.stem}-{method}-{tag}.png", img, region, pred)
    return results


def pct(v) -> str:
    return "" if v is None else f"{100 * v:.0f}"


def table(rows: list[tuple[str, dict]]) -> str:
    head = ["", "Recovered", "Regions found %", "Small found %", "Unit purity %", "Pieces", "Contact P %", "Contact R %",
            "Contact F1"]
    out = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    for name, r in rows:
        out.append("| " + " | ".join([name, f"{r['recovered']:.2f}", pct(r["found"]), pct(r["found_small"]),
                                      pct(r["purity"]), f"{r['pieces']:.1f}", pct(r["precision"]), pct(r["recall"]),
                                      f"{r['f1']:.2f}"]) + " |")
    return "\n".join(out)


def main() -> None:
    args = sys.argv[1:]
    only = int(args[args.index("--id") + 1]) if "--id" in args else None
    methods = args[args.index("--method") + 1].split(",") if "--method" in args else list(METHODS)
    if "--rebuild" in args or not list(CASES.glob("*.npz")):
        build_cases(db.connect(), only)
    results = run(only, "--images" in args, methods)
    first = results[(methods[0], "clean")]
    n_px = sum(r["px"] for r in first)
    print(f"{len(first)} sections on {len({r['ngmdb_id'] for r in first})} maps; "
          f"{sum(r['truth_regions'] for r in first)} truth regions ({sum(r['small_regions'] for r in first)} small), "
          f"{n_px / DPI / DPI:.0f} in² of section scored\n")
    print(table([(f"{method}, {cond}", pooled(results[(method, cond)]))
                 for method in methods for cond in CONDITIONS]))
    for method in methods:
        print(f"\n{method}, scan, by section\n")
        print(table([(r["section"] + f" ({r['truth_regions']})", r) for r in results[(method, "scan")]]))
    saved = {}
    if (OUT / "results.json").exists() and (only or methods != list(METHODS)):
        saved = json.loads((OUT / "results.json").read_text())
    if not only:
        saved.update({f"{m} | {c}": rows for (m, c), rows in results.items()})
        (OUT / "results.json").write_text(json.dumps(saved, indent=1))


if __name__ == "__main__":
    main()
