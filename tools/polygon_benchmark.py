"""Score the scan path's unit polygons against sections whose answer is known.

    uv run python tools/polygon_benchmark.py [--images] [--id 113783] [--method line-first] [--condition dashed]
                                             [--jobs 4] [--rebuild]

A section on a born-digital plate is drawn with the publisher's own vector
fills. Rendered to pixels it is a drawing whose right polygons are known, so
the method used on scans (`regions.segment_image`) can be run on the picture
and scored against the fills. VECTORIZING.md says what the scores mean and
what they leave out.

The sections are found once and kept in ~/bsg-cross/benchmark/cases/ (ten
minutes; `--rebuild` does it again, after a change to how sections are found
or a new vector map). Scoring them takes two or three minutes a method, four
sections at a time (`--jobs`: one can take 2 GB). `--images`
writes the picture, the truth and the prediction, one above the other, for
every section and condition to ~/bsg-cross/benchmark/.

Another method is scored by adding it to METHODS: a function from (image,
body mask, text mask, dpi, the sheet's colour) to a label image. Try a new one here first; it
goes into regions.py when it wins.
"""

import collections
import json
import sys
from concurrent.futures import ProcessPoolExecutor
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
from bsgx.regions import DPI, _body_mask, segment_image, segment_image_colour
from bsgx.section import find_sections

IN = 72.0
OUT = HOME / "benchmark"
CASES = OUT / "cases"
TOL_IN = 0.02            # a predicted contact this near a true one is right
SMALL_IN2 = 0.05         # truth regions under this are "small": thin beds, lenses, slivers of a unit
COVER_MIN = 0.4          # a case whose fills cover less of its body than this has the wrong frame
SPECK_IN2 = 0.0015       # truth regions under this are pattern marks, not units: given to their surroundings


# ---------------------------------------------------------------- methods

def _released(regs: list[dict], body: np.ndarray) -> np.ndarray:
    """Regions as they would be released (simplified outlines, outer rings),
    painted back to pixels, the larger first."""
    out = np.zeros(body.shape, dtype=np.int32)
    for i, r in enumerate(sorted(regs, key=lambda r: -r["geom"].area), start=1):
        cv2.fillPoly(out, [np.round(np.array(r["geom"].exterior.coords)).astype(np.int32)], i)
    return np.where(body, out, 0)


def line_first(img: np.ndarray, body: np.ndarray, text: np.ndarray, dpi: int, paper=None, **how) -> np.ndarray:
    """The pipeline's scan path: shapes from drawn lines, joined by colour."""
    return _released(segment_image(img, body, text, lambda x, y: (x, y), 1.0, dpi=dpi, absorb_thin=True,
                                   paper=paper, **how), body)


def broken_closed(img: np.ndarray, body: np.ndarray, text: np.ndarray, dpi: int, paper=None) -> np.ndarray:
    """What the pipeline tries on a line drawing its labels show undivided:
    its dashed and dotted lines closed first (brokenlines.py)."""
    return line_first(img, body, text, dpi, paper, close=True)


def colour_first(img: np.ndarray, body: np.ndarray, text: np.ndarray, dpi: int, paper=None) -> np.ndarray:
    """The method it replaced: blur, cluster colours, connected areas."""
    return _released(segment_image_colour(img, body, text, lambda x, y: (x, y), 1.0, dpi=dpi, absorb_thin=True), body)


def texture(img: np.ndarray, body: np.ndarray, text: np.ndarray, dpi: int, paper=None) -> np.ndarray:
    """What the pipeline does with a section a decision model calls patterned
    (classify.py): regions by texture class alone (regions.texture_regions)."""
    return line_first(img, body, text, dpi, paper, patterned=True)


METHODS = {"line-first": line_first, "line-first, broken lines closed": broken_closed, "colour-first (replaced)": colour_first,
           "texture (patterned sections)": texture}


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


def line_drawing(img: np.ndarray, region: np.ndarray, body: np.ndarray) -> np.ndarray:
    """The section as a black-and-white line drawing: paper where the fills
    were, the true contacts drawn as thin dark lines, and the drawing's own
    dark marks (strokes, letters, pattern) kept. What the Open-File
    quadrangles of 1989 to 1997 print (OF-94-591, OF-92-336)."""
    lum = cv2.cvtColor(img, cv2.COLOR_RGB2LAB)[..., 0].astype(np.float32)
    # a fill's own lightness, region by region: a mark is much darker than the fill it lies on
    n = int(region.max())
    fill = ndimage.median(lum, region, index=np.arange(n + 1)) if n else np.zeros(1)
    fill = np.nan_to_num(np.asarray(fill, dtype=np.float32), nan=255.0)
    ref = np.where(region > 0, fill[region], 255.0)
    out = np.full_like(img, 255)
    mark = lum < np.minimum(ref - 60, 150)
    out[mark] = np.repeat(lum[mark][:, None], 3, axis=1).astype(np.uint8)
    contacts = np.zeros(region.shape, dtype=bool)
    contacts[:, :-1] |= region[:, :-1] != region[:, 1:]
    contacts[:-1, :] |= region[:-1, :] != region[1:, :]
    contacts &= body
    contacts = ndimage.binary_dilation(contacts, iterations=1)       # about 0.5 pt at 200 dpi, as printed
    out[contacts] = 20
    return out


def on_sheet(img: np.ndarray, tan: bool) -> np.ndarray:
    """A drawing printed on a cream sheet (OF-83-725's) or a tan one (OF-59-90's)."""
    return np.clip(img.astype(np.float32) * np.float32((0.90, 0.79, 0.70) if tan else (0.99, 0.98, 0.84)), 0, 255).astype(np.uint8)


def dashed_drawing(img: np.ndarray, region: np.ndarray, body: np.ndarray) -> np.ndarray:
    """The line drawing with its contacts solid, dashed (22 px and a gap of
    12) or dotted (every 8 px), a kind to each pair of regions: contacts known,
    approximate and concealed, as OF-59-90 and OF-82-778 draw them. What was
    printed within 5 px of a contact goes: some of the publisher's own
    contacts are strokes, and would show through as unbroken lines."""
    out = line_drawing(img, region, np.zeros_like(body))         # the drawing's own marks, no contacts
    h, w = region.shape
    edge = np.zeros(region.shape, dtype=bool)
    edge[:, :-1] |= region[:, :-1] != region[:, 1:]
    edge[:-1] |= region[:-1] != region[1:]
    out[ndimage.binary_dilation(edge & body, iterations=5)] = 255
    drawn = np.zeros(region.shape, dtype=bool)
    for a, sl in enumerate(ndimage.find_objects(region), start=1):
        if sl is None:
            continue
        mask = np.pad((region[sl] == a).astype(np.uint8), 1)
        for cnt in cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)[0]:
            pts = cnt[:, 0, :] + (sl[1].start - 1, sl[0].start - 1)
            beside = np.zeros(len(pts), dtype=np.int64)          # the region over the contact, once a pair
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                x, y = np.clip(pts[:, 0] + dx, 0, w - 1), np.clip(pts[:, 1] + dy, 0, h - 1)
                v = region[y, x] * body[y, x]
                beside = np.where((v != a) & (v > a), v, beside)
            along = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
            for b in np.unique(beside[beside > 0]):
                on = beside == b
                if (a + b) % 3 == 1:
                    on &= along % 34 < 22
                elif (a + b) % 3 == 2:
                    on &= along % 8 < 2.5
                drawn[pts[on][:, 1], pts[on][:, 0]] = True
    out[ndimage.binary_dilation(drawn, iterations=1) & body] = 20
    return out


def sheet_colour(img: np.ndarray, body: np.ndarray) -> np.ndarray | None:
    """The sheet's own colour, as the pipeline measures it (regions._paper):
    the commonest above the land surface."""
    top = np.where(body.any(axis=0), body.argmax(axis=0), 0)
    sky = np.arange(body.shape[0])[:, None] < top[None, :] - 16
    if sky.sum() < 2000:
        return None
    px = img[sky]
    key = (px // 8).astype(np.int64) @ (1 << 10, 1 << 5, 1)
    return np.median(px[key == np.bincount(key).argmax()], axis=0) / 255.0


def _pattern(kind: int, h: int, w: int) -> np.ndarray:
    """One black-and-white fill pattern over an h by w canvas, as ink (True),
    at 200 dpi: the kinds old sections use for their units."""
    yy, xx = np.mgrid[0:h, 0:w]
    rng = np.random.default_rng(kind)
    if kind == 0:                                   # blank
        return np.zeros((h, w), bool)
    if kind == 1:                                   # stipple
        ink = np.zeros((h, w), bool)
        ink[rng.random((h, w)) < 0.012] = True
        return ndimage.binary_dilation(ink)
    if kind == 2:                                   # ruling at 45°
        return (xx + yy) % 9 < 2
    if kind == 3:                                   # ruling at 135°
        return (xx - yy) % 9 < 2
    if kind == 4:                                   # dashes, staggered (shale)
        return (yy % 8 < 2) & (((xx + (yy // 8) % 2 * 8) % 16) < 10)
    if kind == 5:                                   # brick (limestone)
        return (yy % 10 < 2) | (((xx + (yy // 10) % 2 * 10) % 20) < 2)
    if kind == 6:                                   # crosses (granite)
        cx, cy = xx % 16, yy % 16
        return ((np.abs(cx - cy) < 1.5) | (np.abs(cx + cy - 10) < 1.5)) & (cx < 11) & (cy < 11)
    if kind == 7:                                   # vertical ruling
        return xx % 7 < 2
    if kind == 8:                                   # circles (conglomerate)
        cx, cy = xx % 14 - 7, yy % 14 - 7
        r = np.hypot(cx, cy)
        return (r > 3.5) & (r < 5.0)
    return (yy % 6 < 2)                             # horizontal ruling


def patterned_drawing(img: np.ndarray, region: np.ndarray, unit: np.ndarray, body: np.ndarray) -> np.ndarray:
    """The section as a black-and-white drawing whose units are told apart by
    their patterns, as on old scanned sections (Bulletin 1142-F, OF-90-25):
    each unit filled with one of ten patterns, the contacts drawn, the
    drawing's own dark marks kept."""
    out = line_drawing(img, region, body)
    h, w = region.shape
    for uid in range(1, int(unit.max()) + 1):
        m = (unit == uid) & body
        if m.any():
            ink = _pattern(uid % 10, h, w) & m
            out[ink] = np.minimum(out[ink], 40)
    return out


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

CONDITIONS = ["clean", "scan", "scan, no words", "line drawing", "line drawing, scan", "line drawing, tinted sheet",
              "dashed", "dashed, scan", "patterned", "patterned, scan"]


def pictures(case, conditions: list[str]):
    """(condition, picture, word mask) of one section."""
    clean, body, text, region, unit = (case[k] for k in ("clean", "body", "text", "region", "unit"))
    made: dict[str, np.ndarray] = {}

    def drawing(kind):
        if kind not in made:
            made[kind] = clean if kind == "clean" else line_drawing(clean, region, body) if kind == "line drawing" else \
                dashed_drawing(clean, region, body) if kind == "dashed" else patterned_drawing(clean, region, unit, body)
        return made[kind]
    for cond in conditions:
        if cond.startswith("scan"):
            yield cond, scan_like(clean), np.zeros_like(text) if cond.endswith("no words") else text
        elif cond.endswith("tinted sheet"):
            yield cond, scan_like(on_sheet(drawing("line drawing"), tan=bool(int(case["ngmdb_id"]) % 2))), text
        elif cond.endswith(", scan"):
            yield cond, scan_like(drawing(cond.removesuffix(", scan"))), text
        else:
            yield cond, drawing(cond), text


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


def score_case(job: tuple) -> list[tuple]:
    """One section under every condition by every method: ((method, condition), row)."""
    path, images, methods, conditions = job
    case = np.load(path)
    body, region, unit = (case[k] for k in ("body", "region", "unit"))
    if (region > 0).sum() < COVER_MIN * body.sum():
        # the frame takes in something that isn't this section (a rough
        # box from the vision model, a neighbouring drawing)
        print(f"  left out, fills cover {(region > 0).sum() / body.sum():.0%} of its frame: {case['name']}", file=sys.stderr)
        return []
    out = []
    for cond, img, txt in pictures(case, conditions):
        paper = sheet_colour(img, body)
        for method in methods:
            pred = METHODS[method](img, body, txt, DPI, paper)
            out.append(((method, cond), score(region, unit, pred) | {
                "section": str(case["name"]), "ngmdb_id": int(case["ngmdb_id"]), "specks": int(case["specks"])}))
            if images:
                tag = cond.replace(", ", "-").replace(" ", "-")
                picture(OUT / f"{path.stem}-{method}-{tag}.png", img, region, pred)
    return out


def run(only: int | None, images: bool, methods: list[str], conditions: list[str], jobs: int) -> dict:
    results = collections.defaultdict(list)        # (method, condition) -> rows
    paths = sorted(CASES.glob(f"{only}-*.npz" if only else "*.npz"))
    with ProcessPoolExecutor(jobs) as pool:
        for rows in pool.map(score_case, [(p, images, methods, conditions) for p in paths]):
            for key, row in rows:
                results[key].append(row)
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
    # a method's or a condition's name can have a comma in it: several are parted by semicolons
    methods = args[args.index("--method") + 1].split(";") if "--method" in args else list(METHODS)
    conditions = args[args.index("--condition") + 1].split(";") if "--condition" in args else CONDITIONS
    if "--rebuild" in args or not list(CASES.glob("*.npz")):
        build_cases(db.connect(), only)
    results = run(only, "--images" in args, methods, conditions,
                  int(args[args.index("--jobs") + 1]) if "--jobs" in args else 4)
    first = results[(methods[0], conditions[0])]
    n_px = sum(r["px"] for r in first)
    print(f"{len(first)} sections on {len({r['ngmdb_id'] for r in first})} maps; "
          f"{sum(r['truth_regions'] for r in first)} truth regions ({sum(r['small_regions'] for r in first)} small), "
          f"{n_px / DPI / DPI:.0f} in² of section scored\n")
    print(table([(f"{method}, {cond}", pooled(results[(method, cond)]))
                 for method in methods for cond in conditions]))
    for method in methods if "scan" in conditions else []:
        print(f"\n{method}, scan, by section\n")
        print(table([(r["section"] + f" ({r['truth_regions']})", r) for r in results[(method, "scan")]]))
    saved = {}
    if (OUT / "results.json").exists() and (only or methods != list(METHODS) or conditions != CONDITIONS):
        saved = json.loads((OUT / "results.json").read_text())
    if not only:
        saved.update({f"{m} | {c}": rows for (m, c), rows in results.items()})
        (OUT / "results.json").write_text(json.dumps(saved, indent=1))


if __name__ == "__main__":
    main()
