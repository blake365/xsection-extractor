"""`bsgx review`: a local page for looking at sections and deciding on them.

A small server on localhost over the pipeline's own records. For each section
it shows the drawing as printed, its land surface against 3DEP, and its line
on a map with the plate laid over it; the reviewer can move the line, shift or
rescale the heights, see at once how the fit changes, and accept or reject.
Decisions go to reviews/decisions.json (review.py). Saving a correction runs
`bsgx check` on the map, which applies it.

Nothing here is a product: it reads ~/bsg-cross and writes one file in the
repo. It binds to 127.0.0.1 only.
"""

import json
import os
import shutil
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import numpy as np
import pymupdf
from shapely.geometry import LineString

from . import db, review
from .config import CACHE_DIR

IN = 72.0
_render = threading.Lock()     # one render at a time (raster.pixmap), and one load of a map's plates
_plates: dict[int, list] = {}
_jobs: dict[str, dict] = {}


def key_of(rec: dict) -> str:
    return f"{rec['ngmdb_id']}:{rec['sheet_sha256'][:16]}:{rec['label']}"


def records(conn) -> dict[str, dict]:
    out = {}
    for row in conn.execute("SELECT record_path FROM sections ORDER BY ngmdb_id, label"):
        path = Path(row["record_path"])
        if path.exists():
            rec = json.loads(path.read_text())
            rec["_path"] = str(path)
            out[key_of(rec)] = rec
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
        "shift_ft": rv.get("shift_ft"), "vertical_scale": rv.get("vertical_scale")}})


def _same_fix(a: dict, b: dict) -> bool:
    if abs(a.get("shift_ft", 0.0) - b.get("shift_ft", 0.0)) > 0.05 or \
            abs(a.get("vertical_scale", 1.0) - b.get("vertical_scale", 1.0)) > 1e-6:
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
    from .check import _cumdist_m, compare, reasons, verdict
    from .dem import sample_ft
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
        with client() as c:
            dem = sample_ft(c, lon, lat)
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
    scale = rec["map"]["scale"]
    own = section_m(rec)
    return {
        "status": verdict(m, scale), "reasons": reasons(m, scale), "metrics": m, "length_m": length_m,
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


def _georeference(rec: dict, recs: dict) -> tuple[dict, str] | None:
    """The record whose georeference places this section's map: its own, or
    failing that a sister section's on the same map (a section with no line,
    or one whose line a reviewer drew, has none of its own). Of several
    sisters, the map plate most of them use, a passing one first."""
    def has(r):
        return bool((r.get("map_face") or {}).get("corners_pt")) and bool((r.get("trace") or {}).get("plate")) \
            and bool(r.get("bounds"))
    if has(rec):
        return rec, rec["label"]
    sisters = [r for r in recs.values() if r["ngmdb_id"] == rec["ngmdb_id"] and has(r)]
    if not sisters:
        return None
    use = {}
    for r in sisters:
        use[r["trace"]["plate"]] = use.get(r["trace"]["plate"], 0) + 1
    order = {"qa_pass": 0, "qa_review": 1}
    best = min(sisters, key=lambda r: (-use[r["trace"]["plate"]], order.get(r.get("qa", {}).get("status"), 2),
                                       r["map_face"].get("size_check", {}).get("max_size_error", 1.0), r["label"]))
    return best, best["label"]


def overlay(rec: dict, recs: dict) -> dict | None:
    """The whole map, in tiles, with where each tile's corners are on the
    ground by the pipeline's georeference; and the part of the plate round the
    section's line, if it has one.

    The whole map and not only the part round the line: when the line is
    wrong, the right one is somewhere else on the map."""
    from .georef import PageToLonLat, to_nad83

    found = _georeference(rec, recs)
    if not found:
        return None
    src, label = found
    face, plate = src["map_face"], src["trace"]["plate"]
    with _render:
        pl = next((p for p in plates_of(rec["ngmdb_id"]) if p.name == plate), None)
    if pl is None:
        return None
    page = pl.page.rect
    to_ll = PageToLonLat(face["corners_pt"], src["bounds"], face.get("corners_lonlat"))
    epsg = src["datum"]["epsg"] or 4267

    def ground(x0, y0, x1, y1):
        lon, lat = to_ll(np.array([x0, x1, x1, x0]), np.array([y0, y0, y1, y1]))
        lon, lat, _ = to_nad83(lon, lat, epsg)
        return [[round(float(a), 6), round(float(b), 6)] for a, b in zip(lon, lat)]

    cx, cy = zip(*face["corners_pt"].values())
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
           "from": None if src is rec else label, "near": None}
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


def page_image(ngmdb_id: int, q: dict) -> bytes | None:
    """A JPEG of part of a plate: by plate name, or by sheet hash and page
    (and the turn of a copy a section was found on)."""
    from .check import rotated_plate
    from .raster import pixmap

    with _render:
        plates = plates_of(ngmdb_id)
        if q.get("plate"):
            pl = next((p for p in plates if p.name == q["plate"]), None)
        else:
            pl = next((p for p in plates if p.sha.startswith(q.get("sha", "?")) and p.number == int(q.get("page", -1))
                       and (p.member or "") == q.get("member", "")), None)
            if pl and int(q.get("rot") or 0):
                pl = rotated_plate(pl, int(q["rot"]))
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


def summary(rec: dict, entries: list, areas: dict) -> dict:
    q, st = rec.get("qa", {}), review.standing(entries, rec)
    entry = review.find_for(entries, rec)
    return {
        "key": key_of(rec), "ngmdb_id": rec["ngmdb_id"], "label": rec["label"],
        "series": rec["map"]["series"], "title": rec["map"]["title"], "year": rec["map"]["year"],
        "scale": rec["map"]["scale"], "areas": sorted(areas.get(rec["ngmdb_id"], [])),
        "status": q.get("status"), "r": q.get("corr_at_best_offset"), "rmse_ft": q.get("rmse_at_best_offset_ft"),
        "offset_m": q.get("best_offset_m"), "bias_ft": q.get("bias_at_best_offset_ft", q.get("bias_ft")),
        "verdict": st["verdict"], "given": st.get("given"), "stale": st["stale"], "note": st["note"],
        "date": st["date"], "corrected": bool(st["corrections"]),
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
        "reasons": q.get("reasons", []), "method": (rec.get("trace") or {}).get("method"),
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
    }


def _bounds(rec: dict) -> dict | None:
    conn = db.connect()
    m = conn.execute("SELECT north, south, east, west FROM maps WHERE ngmdb_id = ?", (rec["ngmdb_id"],)).fetchone()
    return dict(m) if m else None


def start_check(rec: dict) -> str:
    """Run `bsgx check` on the section's map in the background, so the
    corrections just saved are applied. One section of a quadrangle map; the
    whole sheet for a folio, whose strips are read together."""
    job = f"{rec['ngmdb_id']}-{int(time.time() * 1000)}"
    exe = shutil.which("bsgx")
    cmd = ([exe] if exe else [shutil.which("uv") or "uv", "run", "bsgx"]) + ["check", "--id", str(rec["ngmdb_id"])]
    strip = (rec.get("section") or {}).get("surface_method") == "folio_strip"
    if not strip and rec["label"] != "?":
        cmd += ["--label", rec["label"]]
    log = CACHE_DIR / "review" / f"{job}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    env = os.environ | {"PYTHONUNBUFFERED": "1"}     # so the page can show the check's progress
    # close_fds=False lets Python start it with posix_spawn. A fork from this
    # process segfaults in the child once pyproj has been used here: PROJ's
    # at-fork handler closes its SQLite handles and dies doing it. (Python's
    # own descriptors aren't inheritable, so nothing leaks.)
    proc = subprocess.Popen(cmd, stdout=open(log, "w"), stderr=subprocess.STDOUT, env=env, close_fds=False)
    _jobs[job] = {"proc": proc, "log": log, "ngmdb_id": rec["ngmdb_id"], "started": time.time()}
    return job


def job_state(job: str) -> dict:
    j = _jobs.get(job)
    if not j:
        return {"state": "unknown"}
    code = j["proc"].poll()
    text = j["log"].read_text() if j["log"].exists() else ""
    tail = "\n".join(text.strip().splitlines()[-6:])
    if code is None:
        return {"state": "running", "seconds": round(time.time() - j["started"]), "log": tail}
    _plates.pop(j["ngmdb_id"], None)
    ok = code == 0 and "Traceback" not in text
    return {"state": "done" if ok else "failed",
            "log": tail or (f"bsgx check ended with code {code} and printed nothing" if not ok else "")}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):   # quiet
        pass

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
                items = [summary(r, entries, areas) for r in recs.values()]
                matched = {id(review.find_for(entries, r)) for r in recs.values()}
                orphans = [{"series": e.get("series"), "label": e.get("label"), "verdict": e.get("verdict"),
                            "note": e.get("note"), "date": e.get("date")} for e in entries if id(e) not in matched]
                return self._json({"items": items, "orphans": orphans, "file": str(review.DECISIONS)})
            if url.path == "/api/section":
                recs, entries, areas = self._context()
                if q.get("key") not in recs:
                    return self._json({"error": "no such section"}, 404)
                return self._json(detail(recs[q["key"]], entries, areas, recs))
            if url.path == "/api/job":
                return self._json(job_state(q.get("id", "")))
            if url.path == "/img/plot":
                recs, _, _ = self._context()
                path = Path(recs[q["key"]]["_path"]).with_suffix(".png")
                return self._send(path.read_bytes(), "image/png")
            if url.path == "/img/page":
                img = page_image(int(q["id"]), q)
                if img is None:
                    return self._json({"error": "no such plate"}, 404)
                return self._send(img, "image/jpeg", cache=True)
            self._json({"error": "not found"}, 404)
        except Exception as e:  # noqa: BLE001 - a local tool: say what went wrong on the page
            self._json({"error": f"{type(e).__name__}: {e}"}, 500)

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
                return self._json(attempt(rec, line, shift, vs))
            if url.path == "/api/decide":
                fixes = {"line_lonlat": line, "shift_ft": shift, "vertical_scale": vs}
                before = review.corrections(review.find_for(entries, rec))
                tried = attempt(rec, line, shift, vs)
                if tried["status"] == "error":
                    return self._json({"error": tried["reasons"][0]}, 502)
                ends = line or line_of(rec)
                seen = review.fingerprint({"qa": (tried.get("metrics") or {}) | {"status": tried["status"]}},
                                          line=ends)
                entry = review.decide(entries, rec, body.get("verdict") or None, body.get("note") or "", fixes, seen)
                review.save(entries)
                job = None
                if not _same_fix(review.corrections(entry), before) or \
                        not _same_fix(review.corrections(entry), applied(rec)):
                    job = start_check(rec)
                return self._json({"saved": True, "job": job})
            if url.path == "/api/recheck":
                return self._json({"job": start_check(rec)})
            self._json({"error": "not found"}, 404)
        except Exception as e:  # noqa: BLE001
            self._json({"error": f"{type(e).__name__}: {e}"}, 500)


def serve(port: int = 8765, open_browser: bool = True) -> None:
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}/"
    print(f"review: {url}  (decisions in {review.DECISIONS}; Ctrl-C to stop)")
    if open_browser:
        import webbrowser

        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

