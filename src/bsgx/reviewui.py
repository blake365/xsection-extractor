"""`bsgx review`: a local page for looking at sections and deciding on them.

A small server on localhost over the pipeline's own records. For each section
it shows the drawing as printed, its land surface against 3DEP, and its line
on a map with the plate laid over it; the reviewer can move the line, shift or
rescale the heights, see at once how the fit changes, and accept or reject.
It also lays the section's unit polygons and lines over the drawing they were
read from (`geology`), for a second verdict, on the geology. Decisions go to
reviews/<ngmdb_id>.json (review.py), as the reviewer's (`by`). Saving a correction runs `bsgx check` on
the map, which applies it.

Nothing here is a product: it reads ~/bsg-cross and writes one file in the
repo, and under ~/bsg-cross/cache/review the checks' output and each map's
georeference as last seen (`remember`). It binds to 127.0.0.1 only. What it
does is said in the terminal it was started from, the checks' own output
with it.
"""

import json
import os
import shutil
import sys
import subprocess
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import numpy as np
import pymupdf
from shapely.geometry import LineString

from . import db, geology, review
from .config import CACHE_DIR

IN = 72.0
_render = threading.Lock()     # one render at a time (raster.pixmap), and one load of a map's plates
_plates: dict[int, list] = {}
_turned: dict[tuple, object] = {}     # turned copies of plates (rotated_plate reads the page again)
_jobs: dict[str, dict] = {}
_records: dict[str, tuple] = {}       # record path -> (mtime, record)
_strips: dict[tuple, bytes] = {}      # (record path, mtime) -> a strip straightened, JPEG
STRIP_DPI = 300
GEOREF_DIR = CACHE_DIR / "review" / "georef"
_said = threading.Lock()


def say(what: str, text: str = "") -> None:
    """A line in the terminal the page was started from."""
    with _said:
        print(f"{time.strftime('%H:%M:%S')}  {what:<6} {text}", flush=True)


def name_of(rec: dict) -> str:
    return f"{(rec.get('map') or {}).get('series') or rec['ngmdb_id']} {rec.get('label')}"


def key_of(rec: dict) -> str:
    return f"{rec['ngmdb_id']}:{rec['sheet_sha256'][:16]}:{rec['label']}"


def records(conn) -> dict[str, dict]:
    out = {}
    for row in conn.execute("SELECT record_path FROM sections ORDER BY ngmdb_id, label"):
        path = Path(row["record_path"])
        try:
            mtime = path.stat().st_mtime_ns
        except OSError:
            continue
        had = _records.get(str(path))
        if not had or had[0] != mtime:
            rec = json.loads(path.read_text())
            rec["_path"], rec["_mtime"] = str(path), mtime
            had = _records[str(path)] = (mtime, rec)
        out[key_of(had[1])] = had[1]
    return out


def line_of(rec: dict) -> list | None:
    """The section's line in NAD83, from the drawing's left end to its right."""
    from .publish import _line_lonlat

    trace = rec.get("trace") or {}
    if trace.get("line_lonlat_nad83") or (trace.get("trace_pt") and (rec.get("map_face") or {}).get("corners_pt")):
        return _line_lonlat(rec)
    return None


def editable(line: list, most: int = 12) -> list:
    """A line with few enough vertices to drag: a followed line has hundreds."""
    if len(line) <= most:
        return line
    geom, tol = LineString(line), 1e-5
    while True:
        simple = geom.simplify(tol)
        if len(simple.coords) <= most:
            return [[round(x, 6), round(y, 6)] for x, y in simple.coords]
        tol *= 2


def applied(rec: dict) -> dict:
    """The reviewer's corrections a record was made with."""
    rv = (rec.get("scales") or {}).get("reviewer") or {}
    return review.corrections({"corrections": {
        "line_lonlat": (rec.get("trace") or {}).get("line_lonlat_nad83"),
        "shift_ft": rv.get("shift_ft"), "vertical_scale": rv.get("vertical_scale"),
        "names": (rec.get("reviewer_names") or {}).get("points"),
        "shapes": (rec.get("reviewer_shapes") or {}).get("ops")}})


def _same_fix(a: dict, b: dict) -> bool:
    if abs(a.get("shift_ft", 0.0) - b.get("shift_ft", 0.0)) > 0.05 or \
            abs(a.get("vertical_scale", 1.0) - b.get("vertical_scale", 1.0)) > 1e-6:
        return False
    if (a.get("names") or []) != (b.get("names") or []) or (a.get("shapes") or []) != (b.get("shapes") or []):
        return False
    la, lb = a.get("line_lonlat"), b.get("line_lonlat")
    if (la is None) != (lb is None):
        return False
    return la is None or (len(la) == len(lb) and np.allclose(np.array(la), np.array(lb), atol=2e-6))


def drawn_ft(rec: dict, n: int = 400) -> np.ndarray:
    """The drawing's land surface as the pipeline read it, left to right,
    without any reviewer's height correction."""
    from .publish import _reversed

    if rec.get("profile"):
        sec = np.array(rec["profile"]["section_ft"], dtype=float)
        if _reversed(rec):
            sec = sec[::-1]
        fix = applied(rec)
        return (sec - fix.get("shift_ft", 0.0)) / fix.get("vertical_scale", 1.0)
    from .check import _datum_slant_ft
    from .section import axis_from_dict

    s = rec["section"]
    ax = axis_from_dict(s["axis"])
    surf = np.array(s["surface_pt"], dtype=float)
    sx0, sx1 = s["extent_x_pt"]
    e = ax.elev_ft(surf[:, 1]) + _datum_slant_ft(s, sx1 - sx0) * (surf[:, 0] - sx0) / (sx1 - sx0)
    return np.interp(np.linspace(0, 1, n), (surf[:, 0] - sx0) / (sx1 - sx0), e)


def section_m(rec: dict) -> float | None:
    """The drawing's own length on the ground, at its scale."""
    sc, trace = rec.get("scales") or {}, rec.get("trace") or {}
    if sc.get("section_length_vs_trace") and trace.get("length_m"):
        return sc["section_length_vs_trace"] * trace["length_m"]
    s = rec.get("section") or {}
    if s.get("extent_x_pt"):
        scale = s.get("printed_scale") or rec["map"]["scale"]
        return (s["extent_x_pt"][1] - s["extent_x_pt"][0]) / IN * scale * 0.0254
    return None


def attempt(rec: dict, line: list | None, shift_ft: float, vertical_scale: float) -> dict:
    """The 3DEP check on a section with a reviewer's changes: its line (None
    keeps the record's), feet added, and a factor on heights about sea level."""
    from .check import WEAK_LINES, _but_for_a_constant, _cumdist_m, allowed, compare, proven_line, reasons, verdict
    from .dem import NoAnswer, sample_ft
    from .http import client
    from .publish import _reversed

    sec = drawn_ft(rec) * vertical_scale + shift_ft
    n = len(sec)
    t = np.linspace(0.0, 1.0, n)
    if line is not None:
        if len(line) < 2:
            return {"status": "needs_trace", "reasons": ["no line yet"], "profile": None}
        lon, lat = review.along(line, t)
        dist = _cumdist_m(lon, lat)
        try:
            with client() as c:
                dem = sample_ft(c, lon, lat, tries=3)      # someone is waiting
        except NoAnswer as e:
            return {"status": "error", "reasons": [f"3DEP did not answer ({e}): try again"], "profile": None}
    elif rec.get("profile"):
        dist = np.array(rec["profile"]["distance_m"], dtype=float)
        dem = np.array([np.nan if v is None else v for v in rec["profile"]["dem_ft"]], dtype=float)
        if _reversed(rec):
            dem, dist = dem[::-1], dist[-1] - dist[::-1]
    else:
        return {"status": "needs_trace", "reasons": ["no line yet"], "profile": None}
    length_m = float(dist[-1])
    if np.isnan(dem).sum() > 0.5 * n:
        return {"status": "error", "reasons": ["3DEP returned no elevations for most of this line"], "profile": None}
    m = compare(t, sec, dem, length_m)
    ve = (rec.get("scales") or {}).get("vertical_exaggeration")
    if ve:      # as read, with the reviewer's factor on heights: too flat a reading fails (check.verdict)
        m["vertical_exaggeration"] = ve / (vertical_scale or 1.0)
    scale = (rec.get("qa") or {}).get("limits_scale") or rec["map"]["scale"]
    if line is None:        # (what the map says of the line it has; one a reviewer draws needs no ink)
        m |= {k: v for k in ("line_on_ink", "line_traced") if (v := (rec.get("qa") or {}).get(k)) is not None}
    allow = allowed(m, scale, sure_line=line is not None or
                    ((rec.get("trace") or {}).get("method") or "").split("+")[0] not in WEAK_LINES,
                    level=_but_for_a_constant(t, sec, dem, length_m, m),
                    proven=line is None and proven_line(rec.get("qa") or {}, (rec.get("trace") or {}).get("method")))
    own = section_m(rec)
    return {
        "status": "qa_pass" if allow else verdict(m, scale), "reasons": [f"passes all the same: {allow['note']}"] if allow else reasons(m, scale),
        "metrics": m, "length_m": length_m,
        "length_ratio": (own / length_m) if own and length_m else None,
        "profile": {"distance_m": dist.round(1).tolist(), "dem_ft": _nums(dem), "section_ft": _nums(sec)},
    }


def _nums(a) -> list:
    return [None if v != v else round(float(v), 1) for v in a]


def _clean(o):
    if isinstance(o, float):
        return None if o != o or o in (float("inf"), float("-inf")) else o
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items() if not str(k).startswith("_")}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, np.generic):
        return _clean(o.item())
    return o


OVERLAY_PX_PER_IN = 150      # enough to read a section's end letters
OVERLAY_TILE_PX = 2048
OVERLAY_MAX_PX = 40e6


def _has_georeference(r: dict) -> bool:
    return bool((r.get("map_face") or {}).get("corners_pt")) and bool((r.get("trace") or {}).get("plate")) \
        and bool(r.get("bounds"))


def _georef_of(r: dict) -> dict:
    """What places a record's map: the plate, the map face's corners on the
    page and on the ground, the bounds and the datum."""
    face = r["map_face"]
    return {"plate": r["trace"]["plate"], "corners_pt": face["corners_pt"], "corners_lonlat": face.get("corners_lonlat"),
            "bounds": r["bounds"], "epsg": (r.get("datum") or {}).get("epsg") or 4267, "label": r["label"],
            "sheet_sha256": r["sheet_sha256"], "status": (r.get("qa") or {}).get("status")}


def _best_sister(sisters: list[dict]) -> dict | None:
    """Of the sections of a map, the one with a georeference whose plate most
    of them use, a passing one first."""
    sisters = [r for r in sisters if _has_georeference(r)]
    if not sisters:
        return None
    use = {}
    for r in sisters:
        use[r["trace"]["plate"]] = use.get(r["trace"]["plate"], 0) + 1
    order = {"qa_pass": 0, "qa_review": 1}
    return min(sisters, key=lambda r: (-use[r["trace"]["plate"]], order.get(r.get("qa", {}).get("status"), 2),
                                       r["map_face"].get("size_check", {}).get("max_size_error", 1.0), r["label"]))


_remembered: dict[int, dict] = {}


def remember(recs: dict) -> None:
    """Keep each map's georeference as last seen in its records, on disk.

    A line a reviewer draws replaces the pipeline's search for one and the
    map face with it (`check`), so once every section of a map with a
    georeference has a drawn line, no record places the map any more and
    the printed map could not be laid over the line. The one seen last
    still places it: it is the pipeline's reading of the map, not of the
    line."""
    by_map: dict[int, list] = {}
    for r in recs.values():
        by_map.setdefault(r["ngmdb_id"], []).append(r)
    seen = {k: _georef_of(best) for k, rs in by_map.items() if (best := _best_sister(rs))}
    for ngmdb_id, g in seen.items():
        if _remembered.get(ngmdb_id) == g:
            continue
        path = GEOREF_DIR / f"{ngmdb_id}.json"
        if ngmdb_id not in _remembered and path.exists() and json.loads(path.read_text()) == g:
            _remembered[ngmdb_id] = g
            continue
        GEOREF_DIR.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(g, indent=1) + "\n")
        _remembered[ngmdb_id] = g


def remembered(ngmdb_id: int) -> dict | None:
    if ngmdb_id not in _remembered:
        path = GEOREF_DIR / f"{ngmdb_id}.json"
        _remembered[ngmdb_id] = json.loads(path.read_text()) if path.exists() else None
    return _remembered[ngmdb_id]


def _placed(rec: dict) -> dict | None:
    """The map as a reviewer placed it (review.placement_face), as a georeference."""
    placement = review.map_placement(review.map_entry(review.load_maps(), rec["ngmdb_id"]))
    if not placement:
        return None
    with _render:
        pl = next((p for p in plates_of(rec["ngmdb_id"]) if p.name == placement["plate"]), None)
    if pl is None:
        return None
    face = review.placement_face(placement, pl.page.rect)
    return {"plate": placement["plate"], "corners_pt": face["corners_pt"], "corners_lonlat": face["corners_lonlat"],
            "bounds": rec.get("bounds") or {}, "epsg": 4269, "label": None, "from": "placement"}


def _georeference(rec: dict, recs: dict) -> dict | None:
    """What places this section's map: a reviewer's placement of it, which is
    their word on it; else its own georeference, or failing that a sister
    section's on the same map (a section with no line, or one whose line a
    reviewer drew, has none of its own), or failing that the map's as last
    seen (`remember`). `from` says which: "placement", None for its own, a
    sister's letter, or "before" for the one remembered."""
    placed = _placed(rec)
    if placed:
        return placed
    if _has_georeference(rec):
        return _georef_of(rec) | {"from": None}
    best = _best_sister([r for r in recs.values() if r["ngmdb_id"] == rec["ngmdb_id"]])
    if best:
        return _georef_of(best) | {"from": best["label"]}
    g = remembered(rec["ngmdb_id"])
    return g | {"from": "before"} if g else None


def overlay(rec: dict, recs: dict) -> dict | None:
    """The whole map, in tiles, with where each tile's corners are on the
    ground by the pipeline's georeference; and the part of the plate round the
    section's line, if it has one.

    The whole map and not only the part round the line: when the line is
    wrong, the right one is somewhere else on the map."""
    from .georef import PageToLonLat, to_nad83

    geo = _georeference(rec, recs)
    if not geo:
        return None
    plate = geo["plate"]
    with _render:
        pl = next((p for p in plates_of(rec["ngmdb_id"]) if p.name == plate), None)
    if pl is None:
        return None
    page = pl.page.rect
    to_ll = PageToLonLat(geo["corners_pt"], geo["bounds"], geo.get("corners_lonlat"))
    epsg = geo["epsg"]

    def ground(x0, y0, x1, y1):
        lon, lat = to_ll(np.array([x0, x1, x1, x0]), np.array([y0, y0, y1, y1]))
        lon, lat, _ = to_nad83(lon, lat, epsg)
        return [[round(float(a), 6), round(float(b), 6)] for a, b in zip(lon, lat)]

    cx, cy = zip(*geo["corners_pt"].values())
    pad = 0.6 * IN     # end letters sit just outside the neatline
    x0, y0 = max(min(cx) - pad, page.x0), max(min(cy) - pad, page.y0)
    x1, y1 = min(max(cx) + pad, page.x1), min(max(cy) + pad, page.y1)
    if x1 - x0 < 10 or y1 - y0 < 10:
        return None
    k = min(OVERLAY_PX_PER_IN / IN, (OVERLAY_MAX_PX / ((x1 - x0) * (y1 - y0))) ** 0.5)
    nx = max(1, int(np.ceil((x1 - x0) * k / OVERLAY_TILE_PX)))
    ny = max(1, int(np.ceil((y1 - y0) * k / OVERLAY_TILE_PX)))
    xs, ys = np.linspace(x0, x1, nx + 1), np.linspace(y0, y1, ny + 1)
    tiles = []
    for j in range(ny):
        for i in range(nx):
            r = [float(xs[i]), float(ys[j]), float(xs[i + 1]), float(ys[j + 1])]
            tiles.append({"rect": [round(v, 2) for v in r], "w": int(round((r[2] - r[0]) * k)), "corners": ground(*r)})
    out = {"plate": plate, "tiles": tiles, "corners": ground(x0, y0, x1, y1),
           "rect": [round(v, 1) for v in (x0, y0, x1, y1)],
           "from": geo["from"], "near": None}
    tp = (rec.get("trace") or {}).get("trace_pt")
    if tp and (rec.get("trace") or {}).get("plate") == plate:
        px, py = [p[0] for p in tp], [p[1] for p in tp]
        pad = max(1.0 * IN, 0.2 * max(max(px) - min(px), max(py) - min(py)))
        near = [max(min(px) - pad, x0), max(min(py) - pad, y0), min(max(px) + pad, x1), min(max(py) + pad, y1)]
        if near[2] - near[0] >= 10 and near[3] - near[1] >= 10:
            out["near"] = [round(v, 1) for v in near]
    return out


def drawing_rect(rec: dict) -> list | None:
    s = rec.get("section") or {}
    if s.get("frame_pt"):
        x0, y0, x1, y1 = s["frame_pt"]
        return [x0 - 0.5 * IN, y0 - 0.5 * IN, x1 + 0.5 * IN, y1 + 0.3 * IN]
    pts = [p for k in ("trace_pt", "sealevel_pt", "base_pt") for p in (s.get(k) or [])]
    if pts:
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return [min(xs) - 0.5 * IN, min(ys) - 0.5 * IN, max(xs) + 0.5 * IN, max(ys) + 0.5 * IN]
    return None


def plates_of(ngmdb_id: int) -> list:
    """The map's plates, laid out as the pipeline lays them (records are in
    those coordinates). Loaded once a session; call with `_render` held."""
    if ngmdb_id not in _plates:
        from .check import QUAD_SCALES, SNAP_MAX_DEG, load_plates
        from .georef import snap_bounds

        conn = db.connect()
        m = conn.execute("SELECT * FROM maps WHERE ngmdb_id = ?", (ngmdb_id,)).fetchone()
        raw = {k: m[k] for k in ("north", "south", "east", "west")}
        bounds, snap = snap_bounds(raw) if m["scale"] in QUAD_SCALES or m["scale"] >= 100_000 else (raw, 0.0)
        if snap > SNAP_MAX_DEG:
            bounds = raw
        _plates[ngmdb_id] = load_plates(conn, ngmdb_id, bounds, m["scale"], log=lambda *a: None)
    return _plates[ngmdb_id]


def plate_at(ngmdb_id: int, sha: str, page: int, member: str = "", rot: int = 0):
    """The plate a section was found on: by sheet hash and page, and the turn
    of the copy it was found on. Call with `_render` held."""
    from .check import rotated_plate

    pl = next((p for p in plates_of(ngmdb_id) if p.sha.startswith(sha) and p.number == page
               and (p.member or "") == (member or "")), None)
    if pl is None or not rot:
        return pl
    key = (ngmdb_id, pl.sha, page, member or "", rot)
    if key not in _turned:
        _turned[key] = rotated_plate(pl, rot)
    return _turned[key]


def plate_of_record(rec: dict):
    return plate_at(rec["ngmdb_id"], rec["sheet_sha256"], rec["page"], rec.get("sheet_member") or "",
                    int((rec.get("plate") or {}).get("rotation") or 0))


def page_image(ngmdb_id: int, q: dict) -> bytes | None:
    """A JPEG of part of a plate: by plate name, or by sheet hash and page
    (and the turn of a copy a section was found on)."""
    from .raster import pixmap

    with _render:
        if q.get("plate"):
            pl = next((p for p in plates_of(ngmdb_id) if p.name == q["plate"]), None)
        else:
            pl = plate_at(ngmdb_id, q.get("sha", "?"), int(q.get("page", -1)), q.get("member", ""),
                          int(q.get("rot") or 0))
        if pl is None:
            return None
        clip = pl.page.rect
        if q.get("rect"):
            clip = pymupdf.Rect([float(v) for v in q["rect"].split(",")]) & pl.page.rect
        if clip.is_empty:
            return None
        k = min(float(q.get("w") or 1600) / clip.width, 400 / 72.0)
        pix = pixmap(pl.page, matrix=pymupdf.Matrix(k, k), clip=clip, alpha=False)
        return pix.tobytes("jpg", jpg_quality=82)


def _lift(rec: dict) -> tuple[float, float]:
    """A reviewer's height correction a record was made with: factor, feet."""
    rv = (rec.get("scales") or {}).get("reviewer") or {}
    return float(rv.get("vertical_scale") or 1.0), float(rv.get("shift_ft") or 0.0)


def _strip_shape(s: dict, dpi: int) -> tuple[int, int]:
    """Columns and rows of a strip straightened by `folio.rectify`."""
    p0, p1 = (np.array(p, dtype=float) for p in s["trace_pt"])
    q0 = np.array((s.get("base_pt") or s["sealevel_pt"])[0], dtype=float)
    k = dpi / IN
    return max(2, int(round(np.linalg.norm(p1 - p0) * k))), max(2, int(round(np.linalg.norm(q0 - p0) * k)))


def _strip_mirrored(s: dict) -> bool:
    from .folio import is_mirrored

    return is_mirrored(s["trace_pt"][0], s["trace_pt"][1], s["sealevel_pt"][0])


def to_drawing(rec: dict):
    """A function from (meters along the line, feet) to where that is on the
    drawing as the review page shows it, and which picture that is: `page`
    (page points of the plate, turned as the section was found) or `strip` (a
    folio strip straightened, in pixels at STRIP_DPI, the way its lettering
    reads). None for a section with no polygons to place.

    It is `check`'s own mapping run backwards: polygons are recorded in
    meters and feet, after any reviewer's height correction, and the page
    shows them where they were read."""
    s, length_m = rec.get("section") or {}, (rec.get("trace") or {}).get("length_m")
    if not length_m:
        return None
    vs, shift = _lift(rec)
    if s.get("surface_method") == "folio_strip" and s.get("trace_pt") and s.get("sealevel_pt"):
        from .folio import _sea_row

        w, h = _strip_shape(s, STRIP_DPI)
        mirror, sea = _strip_mirrored(s), _sea_row(s, h)
        px_per_ft = 12.0 / (s.get("height_scale") or rec["map"]["scale"]) * STRIP_DPI

        def strip(d, z):
            t = np.asarray(d, dtype=float) / length_m
            return (1 - t if mirror else t) * (w - 1), sea - (np.asarray(z, dtype=float) - shift) / vs * px_per_ft
        return strip, "strip"
    if s.get("axis") and s.get("extent_x_pt"):
        from .check import _datum_slant_ft
        from .section import FT_PER_M, axis_from_dict

        ax = axis_from_dict(s["axis"])
        sx0, sx1 = s["extent_x_pt"]
        slant = (rec.get("scales") or {}).get("datum_slant_ft")       # as checked, whatever it was taken by
        slant = _datum_slant_ft(s, sx1 - sx0) if slant is None else slant
        per = 1.0 if ax.unit == "ft" else FT_PER_M

        def page(d, z):
            t = np.asarray(d, dtype=float) / length_m
            e = (np.asarray(z, dtype=float) - shift) / vs - slant * t
            return sx0 + t * (sx1 - sx0), (e / per - ax.a) / ax.b
        return page, "page"
    return None


def view_page(rec: dict):
    """Two functions between a place on the page (points, the coordinates a
    reviewer's names are kept in) and the same place on the picture the review
    page shows: page to picture, picture to page. They are the same thing for
    a framed section, whose picture is the page; a folio strip's picture is
    the strip straightened. The first returns None for a place off a strip."""
    s = rec.get("section") or {}
    if s.get("surface_method") == "folio_strip" and s.get("trace_pt") and s.get("sealevel_pt"):
        from .folio import strip_place, strip_point

        w, h = _strip_shape(s, STRIP_DPI)
        mirror = _strip_mirrored(s)

        def to_picture(x, y):
            tf = strip_place(s, x, y)
            return None if tf is None else [(1 - tf[0] if mirror else tf[0]) * (w - 1), tf[1] * (h - 1)]

        def to_page(c, r):
            t = c / (w - 1)
            x, y = strip_point(s, 1 - t if mirror else t, r / (h - 1))
            return [float(x), float(y)]
        return to_picture, to_page
    return (lambda x, y: [x, y]), (lambda x, y: [x, y])


def names_shown(rec: dict, entry: dict | None) -> list[dict]:
    """The reviewer's names for a section, each with where it is on the
    picture (`v`), whether the record was made with it, and whether it fell
    in no polygon then."""
    to_picture, _ = view_page(rec)
    done = rec.get("reviewer_names") or {}
    made, missed = done.get("points") or [], set(done.get("missed") or [])
    out = []
    for n in review.corrections(entry).get("names") or []:
        v = to_picture(*n["at"])
        k = made.index(n) if n in made else None
        out.append(n | {"v": [round(float(a), 2) for a in v] if v else None, "applied": k is not None,
                        "missed": k in missed})
    return out


def names_given(rec: dict, names: list | None) -> list[dict]:
    """Names as the page sends them, for the decisions file: a name already
    saved keeps its place on the page (`at`); a new one is placed from where
    it was clicked on the picture (`v`)."""
    _, to_page = view_page(rec)
    out = []
    for n in names or []:
        at = n.get("at") or (to_page(float(n["v"][0]), float(n["v"][1])) if n.get("v") else None)
        if at:
            out.append({"at": at, "symbol": n.get("symbol"), "not_rock": bool(n.get("not_rock")),
                        "as_typed": bool(n.get("as_typed"))})
    return out


def shapes_shown(rec: dict, entry: dict | None) -> list[dict]:
    """The reviewer's line edits for a section, each with whether the record
    was made with it and whether it changed nothing then. Framed sections
    only: the picture is the page."""
    done = rec.get("reviewer_shapes") or {}
    made, missed = done.get("ops") or [], set(done.get("missed") or [])
    out = []
    for o in review.corrections(entry).get("shapes") or []:
        k = made.index(o) if o in made else None
        out.append(o | {"applied": k is not None, "missed": k in missed})
    return out


def shapes_given(rec: dict, shapes: list | None) -> list[dict]:
    """Line edits as the page sends them, for the decisions file (page points:
    the picture of a framed section is its page)."""
    if (rec.get("section") or {}).get("surface_method") == "folio_strip":
        return []
    return [{k: o[k] for k in ("op", "line", "at", "type") if k in o} for o in shapes or []]


def geology_stats(rec: dict) -> dict:
    """A section's polygons in a few numbers, for the list."""
    if "_geology" not in rec:
        nc = rec.get("name_check") or {}
        lines = rec.get("contacts_and_faults") or []
        rec["_geology"] = review.geology_fingerprint(rec) | {
            "faults": sum(1 for ln in lines if "fault" in (ln.get("Type") or "") and "contact" not in ln["Type"]),
            "contradicted": nc.get("contradicted_share"),
            "map_disagrees": len((nc.get("map") or {}).get("disagree") or []),
        }
    return rec["_geology"]


def geology_view(rec: dict) -> dict | None:
    """A section's polygons and lines laid over its drawing: the picture, the
    box of it shown, every polygon's ring in the picture's coordinates with
    its unit and how it got it, and the units with their share of the area.

    Polygons are in the order to draw them, largest first: as recorded, a
    unit that surrounds another covers it."""
    from shapely.geometry import Polygon

    rect = drawing_rect(rec)
    found = to_drawing(rec) if rec.get("polygons") or rec.get("contacts_and_faults") else None
    s = rec.get("section") or {}
    if found is None:
        if not rect:
            return None
        found = (None, "page")
    f, kind = found
    nc = rec.get("name_check") or {}
    says = {c["polygon"]: c["colour_says"] for c in nc.get("contradicted") or []}
    map_says = {c["polygon"]: c["map_says"] for c in (nc.get("map") or {}).get("disagree") or []}
    polys, total = [], 0.0
    for k, p in enumerate(rec.get("polygons") or [] if f else []):
        ext = p.get("exterior") or []
        if len(ext) < 3:
            continue
        x, y = f([q[0] for q in ext], [q[1] for q in ext])
        ring = [[round(float(a), 2), round(float(b), 2)] for a, b in zip(x, y)]
        area = review.ring_area(ext)
        total += area
        g = Polygon(ring)
        if not g.is_valid:
            g = g.buffer(0)
        at = g.representative_point() if not g.is_empty else None
        polys.append({"k": k, "symbol": p.get("symbol"), "how": p.get("symbol_how"), "fill": p.get("fill_rgb"),
                      "ring": ring, "at": [round(at.x, 2), round(at.y, 2)] if at else ring[0], "_area": area,
                      "colour_says": says.get(k), "map_says": map_says.get(k)})
    polys.sort(key=lambda q: -q["_area"])
    units: dict = {}
    for q in polys:
        q["share"] = round(q.pop("_area") / total, 4) if total else 0.0
        u = units.setdefault(q["symbol"] or "", {"symbol": q["symbol"], "polygons": 0, "share": 0.0})
        u["polygons"] += 1
        u["share"] += q["share"]
    for sym, u in units.items():
        e = (rec.get("units") or {}).get(sym) or {}
        u |= {"name": e.get("name"), "age": e.get("age"), "description": e.get("description"),
              "fill": e.get("fill"), "legend_source": e.get("legend_source"), "share": round(u["share"], 4)}
    lines = []
    for ln in rec.get("contacts_and_faults") or [] if f else []:
        if len(ln.get("coordinates") or []) < 2:
            continue
        x, y = f([q[0] for q in ln["coordinates"]], [q[1] for q in ln["coordinates"]])
        lines.append({"type": ln.get("Type"), "how": ln.get("TypeAssignment"), "concealed": ln.get("IsConcealed") == "Y",
                      "name": ln.get("FaultName"), "pts": [[round(float(a), 2), round(float(b), 2)] for a, b in zip(x, y)]})
    pts = [q for p in polys for q in p["ring"]] + [q for ln in lines for q in ln["pts"]]
    if kind == "strip":
        w, h = _strip_shape(s, STRIP_DPI)
        box, image = [0.0, 0.0, float(w), float(h)], {"w": w, "h": h, "mirrored": _strip_mirrored(s)}
    else:
        with _render:
            pl = plate_of_record(rec)
        if pl is None:
            return None
        page = pl.page.rect
        box = list(rect) if rect else None
        if pts:
            xs, ys = [q[0] for q in pts], [q[1] for q in pts]
            got = [min(xs) - 0.2 * IN, min(ys) - 0.2 * IN, max(xs) + 0.2 * IN, max(ys) + 0.2 * IN]
            box = got if box is None else [min(box[0], got[0]), min(box[1], got[1]), max(box[2], got[2]), max(box[3], got[3])]
        box = [max(box[0], page.x0), max(box[1], page.y0), min(box[2], page.x1), min(box[3], page.y1)]
        if box[2] - box[0] < 10 or box[3] - box[1] < 10:
            return None
        image = None
    return {"kind": kind, "box": [round(v, 1) for v in box], "image": image, "polygons": polys, "lines": lines,
            "units": sorted(units.values(), key=lambda u: (u["symbol"] is None, -u["share"])),
            "stats": geology_stats(rec), "name_check": {k: v for k, v in nc.items() if k != "contradicted"} or None,
            "px_per_in": STRIP_DPI if kind == "strip" else IN, "stamp": rec.get("_mtime")}


def strip_image(rec: dict) -> bytes | None:
    """A folio strip straightened, the way its lettering reads: the picture
    `geology` places a strip's polygons on."""
    import cv2

    from .folio import rectify

    s = rec.get("section") or {}
    if s.get("surface_method") != "folio_strip" or not s.get("trace_pt") or not s.get("sealevel_pt"):
        return None
    key = (rec["_path"], rec.get("_mtime"))
    if key not in _strips:
        with _render:
            pl = plate_of_record(rec)
            if pl is None:
                return None
            img = rectify(pl.page, s, STRIP_DPI, mirror=_strip_mirrored(s))
        ok, jpg = cv2.imencode(".jpg", cv2.cvtColor(img, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88])
        if not ok:
            return None
        if len(_strips) > 40:
            _strips.clear()
        _strips[key] = jpg.tobytes()
    return _strips[key]


# how a grade that is a reviewer's begins its reasons (`geology.grade`)
WORD_ON_RECORD = ("accepted by a reviewer", "rejected by a reviewer")


def summary(rec: dict, entries: list, areas: dict) -> dict:
    q, st = rec.get("qa", {}), review.standing(entries, rec)
    entry = review.find_for(entries, rec)
    geo = st["geology"]
    if q.get("corr_at_best_offset") is not None:
        # with the reviewer's word on its geology as it is now. A record nobody has given a word on says its grade
        # already (`check` wrote it), and grading them all again takes minutes
        graded = q.get("geology")
        if not graded or geo["verdict"] or any(x.startswith(WORD_ON_RECORD) for x in graded.get("reasons") or []):
            geology.regrade(rec, geo)
    grade = q.get("geology") or {}
    return {
        "geology": geology_stats(rec) | {"verdict": geo["verdict"], "given": geo["given"], "stale": geo["stale"],
                                         "note": geo["note"], "date": geo["date"], "by": geo["by"],
                                         "grade": grade.get("status"), "grade_named": grade.get("named_share")},
        "key": key_of(rec), "ngmdb_id": rec["ngmdb_id"], "label": rec["label"],
        "series": rec["map"]["series"], "title": rec["map"]["title"], "year": rec["map"]["year"],
        "scale": rec["map"]["scale"], "areas": sorted(areas.get(rec["ngmdb_id"], [])),
        "status": q.get("status"), "r": q.get("corr_at_best_offset"), "rmse_ft": q.get("rmse_at_best_offset_ft"),
        "offset_m": q.get("best_offset_m"), "bias_ft": q.get("bias_at_best_offset_ft", q.get("bias_ft")),
        "verdict": st["verdict"], "given": st.get("given"), "stale": st["stale"], "note": st["note"],
        "date": st["date"], "by": st["by"], "corrected": bool(st["corrections"]),
        # corrections saved (or removed) since this record was made
        "pending": not _same_fix(review.corrections(entry), applied(rec)),
    }


def detail(rec: dict, entries: list, areas: dict, recs: dict) -> dict:
    q = rec.get("qa", {})
    line = line_of(rec)
    entry = review.find_for(entries, rec)
    fixes = review.corrections(entry)
    base = None
    if rec.get("profile"):
        base = attempt(rec, None, 0.0, 1.0)     # as the pipeline read it, before any correction
    now = attempt(rec, None, applied(rec).get("shift_ft", 0.0), applied(rec).get("vertical_scale", 1.0)) \
        if rec.get("profile") else {"status": "needs_trace", "reasons": [], "profile": None}
    rect = drawing_rect(rec)
    plate = rec.get("plate") or {}
    return summary(rec, entries, areas) | {
        "reasons": ([f"passes all the same: {q['allowed']['note']}"] if q.get("allowed") else []) + q.get("reasons", []), "method": (rec.get("trace") or {}).get("method"),
        "surface_method": (rec.get("section") or {}).get("surface_method"),
        "vertical_exaggeration": (rec.get("scales") or {}).get("vertical_exaggeration"),
        "line": line, "line_edit": editable(fixes.get("line_lonlat") or line) if (fixes.get("line_lonlat") or line) else None,
        "line_is_reviewers": bool(fixes.get("line_lonlat")),
        "corrections": {"shift_ft": fixes.get("shift_ft", 0.0), "vertical_scale": fixes.get("vertical_scale", 1.0)},
        "recorded": now, "uncorrected": base, "section_m": section_m(rec),
        "bounds": rec.get("bounds") or _bounds(rec),
        "overlay": overlay(rec, recs),
        "drawing": {"sha": rec["sheet_sha256"][:16], "member": rec.get("sheet_member") or "", "page": rec["page"],
                    "rot": plate.get("rotation", 0),
                    "rect": [round(v, 1) for v in rect]} if rect else None,
        "has_plot": Path(rec["_path"]).with_suffix(".png").exists(),
        "view": geology_view(rec),
        "names": names_shown(rec, entry),
        "shapes": shapes_shown(rec, entry),
        # every unit of the map's legend, to name a polygon from (records made before 2026-12-10 lack it)
        "legend": rec.get("legend"),
        # the map as a reviewer placed it by hand, if they have
        "placement": review.map_placement(review.map_entry(review.load_maps(), rec["ngmdb_id"])),
        "corners_nad83": corners_nad83(rec, recs),
    } | legend_state(rec)


def _legend_sig(entries: list) -> list:
    return sorted((e.get("symbol") or "", e.get("name") or "", e.get("age") or "", json.dumps(e.get("fill")))
                  for e in entries or [])


def legend_state(rec: dict) -> dict:
    """The map's legend corrections (review.py), and whether this record was
    made without them: laying them over its legend would change it."""
    fixes = review.legend_corrections(review.map_entry(review.load_maps(), rec["ngmdb_id"]))
    pending = rec.get("legend") is not None and \
        _legend_sig(review.legend_with(rec["legend"], fixes)) != _legend_sig(rec["legend"])
    return {"legend_fixes": fixes, "legend_pending": pending}


def _said_fix(f: dict) -> str:
    if f.get("drop"):
        return f"{f['was']} dropped"
    what = [k for k in ("name", "age", "description", "fill") if k in f]
    return (f"{f['was']} as {f['symbol']}" if f.get("was") else f["symbol"]) + (f" ({', '.join(what)})" if what else "")


def plate_list(ngmdb_id: int) -> list[dict]:
    """The map's plates, to read its legend from."""
    with _render:
        pls = plates_of(ngmdb_id)
    return [{"name": p.name, "x0": p.page.rect.x0, "y0": p.page.rect.y0, "w": p.page.rect.width, "h": p.page.rect.height}
            for p in pls]


def corners_nad83(rec: dict, recs: dict) -> dict | None:
    """Where a quadrangle's corners are in NAD83, for a reviewer placing it by
    hand: its bounds, where they lie on the 7.5′ grid (7.5′ and 15′ quads;
    elsewhere bounds are a box round an irregular map, not its corners), in
    the datum the pipeline read for the map (NAD27 where it says nothing; a
    line drawn by a reviewer says nothing of the map's)."""
    from .georef import to_nad83

    b = rec.get("bounds") or _bounds(rec)
    if not b or any(abs(b[k] * 8 - round(b[k] * 8)) > 0.008 for k in ("north", "south", "east", "west")):
        return None
    read = [r for r in recs.values() if r["ngmdb_id"] == rec["ngmdb_id"] and (r.get("datum") or {}).get("epsg")
            and "reviewer" not in ((r.get("trace") or {}).get("method") or "").split("+")]
    epsg = (read[0]["datum"]["epsg"] if read else None) or (remembered(rec["ngmdb_id"]) or {}).get("epsg") or 4267
    lon, lat, _ = to_nad83(np.array([b["west"], b["east"], b["east"], b["west"]]),
                           np.array([b["north"], b["north"], b["south"], b["south"]]), epsg)
    return {c: [round(float(x), 6), round(float(y), 6)] for c, x, y in zip(("nw", "ne", "se", "sw"), lon, lat)}


def _bounds(rec: dict) -> dict | None:
    conn = db.connect()
    m = conn.execute("SELECT north, south, east, west FROM maps WHERE ngmdb_id = ?", (rec["ngmdb_id"],)).fetchone()
    return dict(m) if m else None


def start_check(rec: dict, geology_given: bool = False, whole: bool = False) -> str:
    """Run `bsgx check` on the section's map in the background, so the
    corrections just saved are applied. One section of a quadrangle map; the
    whole sheet for a folio, whose strips are read together, and for a
    correction to the map's legend (`whole`). `geology_given` says a geology
    verdict was saved with them (see `_verdict_on_names`)."""
    job = f"{rec['ngmdb_id']}-{int(time.time() * 1000)}"
    exe = shutil.which("bsgx")
    cmd = ([exe] if exe else [shutil.which("uv") or "uv", "run", "bsgx"]) + ["check", "--id", str(rec["ngmdb_id"])]
    strip = (rec.get("section") or {}).get("surface_method") == "folio_strip"
    if not strip and not whole and rec["label"] != "?":
        cmd += ["--label", rec["label"]]
    log = CACHE_DIR / "review" / f"{job}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    env = os.environ | {"PYTHONUNBUFFERED": "1"}     # so the page can show the check's progress
    # close_fds=False lets Python start it with posix_spawn. A fork from this
    # process segfaults in the child once pyproj has been used here: PROJ's
    # at-fork handler closes its SQLite handles and dies doing it. (Python's
    # own descriptors aren't inheritable, so nothing leaks.)
    # (a pipe keeps it so: the child's ends of it are above 2)
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, close_fds=False)
    _jobs[job] = {"proc": proc, "log": log, "ngmdb_id": rec["ngmdb_id"], "started": time.time(),
                  "geology_of": dict(rec) if geology_given else None, "name": name_of(rec),
                  "pumped": threading.Event()}
    say("check", f"{name_of(rec)}: " + " ".join(["bsgx"] + cmd[cmd.index("check"):]))
    threading.Thread(target=_pump, args=(job,), daemon=True).start()
    return job


def _pump(job: str) -> None:
    """A check's output, line by line, to its log (which the page shows the
    end of) and to the terminal."""
    j = _jobs[job]
    with open(j["log"], "w") as f:
        for raw in j["proc"].stdout:
            line = raw.decode(errors="replace").rstrip()
            f.write(line + "\n")
            f.flush()
            if line:
                say("", f"│ {line}")
    code = j["proc"].wait()
    took = time.time() - j["started"]
    say("check", f"{j['name']}: " + (f"done in {took:.0f} s" if code == 0 else f"ended with code {code} after {took:.0f} s"))
    j["pumped"].set()


def _verdict_on_names(old: dict) -> None:
    """A geology verdict saved along with new names was given on the polygons
    with those names on them, which only exist once the check has run. Tie it
    to them now, unless a name fell in no polygon: then the reviewer did not
    get what they judged, and the verdict waits for another look."""
    entries = review.load()
    entry = review.find_for(entries, old)
    if not entry or not (entry.get("geology") or {}).get("verdict"):
        return
    for rec in records(db.connect()).values():
        if review.find_for(entries, rec) is entry:
            if not (rec.get("reviewer_names") or {}).get("missed"):
                entry["geology"]["seen"] = review.geology_fingerprint(rec)
                review.save(entries)
            return


def job_state(job: str) -> dict:
    j = _jobs.get(job)
    if not j:
        return {"state": "unknown"}
    code = j["proc"].poll()
    text = j["log"].read_text() if j["log"].exists() else ""
    tail = "\n".join(text.strip().splitlines()[-6:])
    if code is None or not j["pumped"].is_set():
        return {"state": "running", "seconds": round(time.time() - j["started"]), "log": tail}
    _plates.pop(j["ngmdb_id"], None)
    for k in [k for k in _turned if k[0] == j["ngmdb_id"]]:
        del _turned[k]
    ok = code == 0 and "Traceback" not in text
    if ok and j.get("geology_of"):
        _verdict_on_names(j.pop("geology_of"))
    return {"state": "done" if ok else "failed",
            "log": tail or (f"bsgx check ended with code {code} and printed nothing" if not ok else "")}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):   # requests are said in `say`'s words instead
        pass

    def _failed(self, e: Exception) -> None:
        say("error", f"{self.command} {urlparse(self.path).path}: {type(e).__name__}: {e}")
        traceback.print_exc(file=sys.stdout)
        sys.stdout.flush()
        self._json({"error": f"{type(e).__name__}: {e}"}, 500)

    def _send(self, body: bytes, ctype: str, code: int = 200, cache: bool = False) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "max-age=600" if cache else "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code: int = 200) -> None:
        self._send(json.dumps(_clean(obj)).encode(), "application/json", code)

    def _context(self):
        conn = db.connect()
        areas: dict[int, set] = {}
        for r in conn.execute("SELECT area, ngmdb_id FROM area_maps"):
            areas.setdefault(r["ngmdb_id"], set()).add(r["area"])
        return records(conn), review.load(), areas

    def do_GET(self):
        url = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        try:
            if url.path == "/":
                return self._send((Path(__file__).parent / "review.html").read_bytes(), "text/html; charset=utf-8")
            if url.path == "/api/queue":
                recs, entries, areas = self._context()
                remember(recs)
                items = [summary(r, entries, areas) for r in recs.values()]
                matched = {id(review.find_for(entries, r)) for r in recs.values()}
                orphans = [{"series": e.get("series"), "label": e.get("label"), "verdict": e.get("verdict"),
                            "note": e.get("note"), "date": e.get("date"), "by": e.get("by")}
                           for e in entries if id(e) not in matched]
                return self._json({"items": items, "orphans": orphans, "file": str(review.REVIEWS),
                                   "reviewer": REVIEWER})
            if url.path == "/api/section":
                recs, entries, areas = self._context()
                if q.get("key") not in recs:
                    return self._json({"error": "no such section"}, 404)
                t0 = time.time()
                out = detail(recs[q["key"]], entries, areas, recs)
                say("open", f"{name_of(recs[q['key']])}  ({time.time() - t0:.1f} s)")
                return self._json(out)
            if url.path == "/api/job":
                return self._json(job_state(q.get("id", "")))
            if url.path == "/api/plates":
                return self._json({"plates": plate_list(int(q["id"]))})
            if url.path == "/img/plot":
                recs, _, _ = self._context()
                path = Path(recs[q["key"]]["_path"]).with_suffix(".png")
                return self._send(path.read_bytes(), "image/png")
            if url.path == "/img/strip":
                recs, _, _ = self._context()
                img = strip_image(recs[q["key"]]) if q.get("key") in recs else None
                if img is None:
                    return self._json({"error": "no such strip"}, 404)
                return self._send(img, "image/jpeg", cache=True)
            if url.path == "/img/page":
                t0 = time.time()
                img = page_image(int(q["id"]), q)
                if img is None:
                    return self._json({"error": "no such plate"}, 404)
                if time.time() - t0 > 2:
                    say("image", f"map {q['id']}, {q.get('plate') or 'page ' + str(q.get('page'))}, "
                                 f"{q.get('w', '?')} px wide  ({time.time() - t0:.1f} s)")
                return self._send(img, "image/jpeg", cache=True)
            self._json({"error": "not found"}, 404)
        except Exception as e:  # noqa: BLE001 - a local tool: say what went wrong on the page
            self._failed(e)

    def do_POST(self):
        url = urlparse(self.path)
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
            recs, entries, areas = self._context()
            rec = recs.get(body.get("key"))
            if rec is None:
                return self._json({"error": "no such section"}, 404)
            line = body.get("line") or None
            shift, vs = float(body.get("shift_ft") or 0.0), float(body.get("vertical_scale") or 1.0)
            if not 0.2 <= vs <= 5:
                return self._json({"error": "vertical scale must be between 0.2 and 5"}, 400)
            if url.path == "/api/try":
                t0 = time.time()
                out = attempt(rec, line, shift, vs)
                mt = out.get("metrics") or {}
                say("try", f"{name_of(rec)}: " + ", ".join(
                    ([f"line of {len(line)} points"] if line else []) +
                    ([f"heights ×{vs:g} {shift:+.0f} ft"] if (vs, shift) != (1.0, 0.0) else []) or ["as recorded"]) +
                    f" → {out['status']}" + (f", r {mt['corr_at_best_offset']:.3f}, RMSE {mt['rmse_at_best_offset_ft']:.0f} ft"
                                             if mt.get("corr_at_best_offset") is not None else "") +
                    f"  ({time.time() - t0:.1f} s)")
                return self._json(out)
            if url.path == "/api/decide":
                fixes = {"line_lonlat": line, "shift_ft": shift, "vertical_scale": vs}
                had = review.find_for(entries, rec)
                was = review.corrections(had)
                if was.get("line_made_by") and line and [[float(a), float(b)] for a, b in line] == was.get("line_lonlat"):
                    fixes["line_made_by"] = was["line_made_by"]     # the line as it was: a verdict on it doesn't make it a person's
                # the page sends its names; a page that sends none (no polygons shown) leaves what is saved
                fixes["names"] = names_given(rec, body["names"]) if "names" in body else \
                    review.corrections(had).get("names")
                fixes["shapes"] = shapes_given(rec, body["shapes"]) if "shapes" in body else \
                    review.corrections(had).get("shapes")
                before = review.corrections(review.find_for(entries, rec))
                tried = attempt(rec, line, shift, vs)
                if tried["status"] == "error":
                    return self._json({"error": tried["reasons"][0]}, 502)
                ends = line or line_of(rec)
                seen = review.fingerprint({"qa": (tried.get("metrics") or {}) | {"status": tried["status"]}},
                                          line=ends)
                geo = body.get("geology")
                if geo is not None:
                    geo = {"verdict": geo.get("verdict") or None, "note": geo.get("note") or ""}
                entry = review.decide(entries, rec, body.get("verdict") or None, body.get("note") or "", fixes, seen,
                                      geology=geo, by=REVIEWER)
                review.save(entries)
                fx = review.corrections(entry)
                say("save", f"{name_of(rec)}: " + ", ".join(
                    [f"line {entry.get('verdict') or 'no verdict'}"] +
                    ([f"geology {(entry.get('geology') or {}).get('verdict') or 'no verdict'}"] if entry.get("geology") else []) +
                    ([f"line of {len(fx['line_lonlat'])} points"] if fx.get("line_lonlat") else []) +
                    ([f"heights ×{fx.get('vertical_scale', 1.0):g} {fx.get('shift_ft', 0.0):+.0f} ft"]
                     if "vertical_scale" in fx or "shift_ft" in fx else []) +
                    ([f"{len(fx['names'])} name(s)"] if fx.get("names") else []) +
                    ([f"{len(fx['shapes'])} line edit(s)"] if fx.get("shapes") else [])))
                job = None
                if not _same_fix(fx, before) or not _same_fix(fx, applied(rec)):
                    remember(recs)     # before the check takes the map face away with a drawn line
                    job = start_check(rec, geology_given=bool((entry.get("geology") or {}).get("verdict")))
                return self._json({"saved": True, "job": job})
            if url.path == "/api/recheck":
                remember(recs)
                return self._json({"job": start_check(rec)})
            if url.path == "/api/place":
                maps = review.load_maps()
                placement = body.get("placement")
                if placement and not review.map_placement({"placement": placement}):
                    return self._json({"error": "a placement needs three points, each on the plate and on the map"}, 400)
                review.decide_placement(maps, rec["ngmdb_id"], (rec.get("map") or {}).get("series"), placement,
                                        by=REVIEWER)
                review.save_maps(maps)
                pm = review.map_placement({"placement": placement})
                if pm:
                    with _render:
                        pl = next((p for p in plates_of(rec["ngmdb_id"]) if p.name == pm["plate"]), None)
                    fit = review.placement_face(pm, pl.page.rect)["source"] if pl else "a plate not found"
                say("place", f"{(rec.get('map') or {}).get('series')}: " + (fit if pm else "placement taken off"))
                remember(recs)
                return self._json({"saved": True, "job": start_check(rec, whole=True)})
            if url.path == "/api/legend":
                maps = review.load_maps()
                entry = review.decide_legend(maps, rec["ngmdb_id"], (rec.get("map") or {}).get("series"),
                                             body.get("legend") or [], by=REVIEWER)
                review.save_maps(maps)
                fx = (entry or {}).get("legend") or []
                say("legend", f"{(rec.get('map') or {}).get('series')}: " + (", ".join(map(_said_fix, fx)) or "no corrections"))
                remember(recs)
                return self._json({"saved": True, "job": start_check(rec, whole=True)})
            self._json({"error": "not found"}, 404)
        except Exception as e:  # noqa: BLE001
            self._failed(e)


REVIEWER: str | None = None     # who the page's decisions are saved as (`serve`)


def serve(port: int = 8765, open_browser: bool = True) -> None:
    global REVIEWER
    REVIEWER = review.reviewer()
    if not REVIEWER:
        raise SystemExit("Who is reviewing? Set BSGX_REVIEWER (your GitHub handle), pass --reviewer, "
                         "or set git's user.name; every decision is saved with it.")
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}/"
    print(f"review: {url}  (as {REVIEWER}; decisions in {review.REVIEWS}/; Ctrl-C to stop)", flush=True)
    if open_browser:
        import webbrowser

        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

