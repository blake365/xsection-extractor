"""Step 5: does the extracted section agree with the ground?

The top edge of a cross section is the land surface along its line. Sampling
USGS 3DEP along the georeferenced trace and comparing profiles checks the trace
placement and both scales at once, with no person involved.

Hand-drafted profiles sit a millimetre or two off along the line, and on a canyon
wall that turns into hundreds of feet of vertical error. So the verdict allows a
small along-line offset and judges the fit at the best one; the raw numbers are
kept in the record too. Thresholds are provisional until the Glenwood pilot has
been reviewed by eye.
"""

import json
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path

import httpx
import matplotlib
import numpy as np
import pymupdf
from shapely.geometry import LineString, Point, Polygon

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from . import plate as plate_mod  # noqa: E402
from .config import OUT_DIR  # noqa: E402
from .dem import sample_ft  # noqa: E402
from .georef import (GEOD_NAD83, PageToLonLat, detect_datum, expected_face_in,  # noqa: E402
                     estimate_page_scale, map_face, raster_face, snap_bounds, stroke_face,
                     to_nad83)
from .pdfgeom import PT_PER_IN as IN  # noqa: E402
from .raster import content_face, merge_words, ocr_words, render  # noqa: E402
from .section import axis_from_dict, find_sections, find_trace, labels, trace_label_pairs  # noqa: E402
from .sources import sheet_files  # noqa: E402

PASS_MIN_CORR = 0.97          # at the best along-line offset
PASS_MAX_RMSE_FT = 80.0       # ... or PASS_MAX_RMSE_RELIEF of the relief, whichever is larger
PASS_MAX_RMSE_RELIEF = 0.05
PASS_MAX_OFFSET_M = 60.0      # 2.5 mm at 1:24,000
REVIEW_MIN_CORR = 0.85
OFFSET_SEARCH_M = 800.0
QUAD_SCALES = {20_000, 24_000, 25_000}


def _cumdist_m(lons, lats) -> np.ndarray:
    _, _, d = GEOD_NAD83.inv(lons[:-1], lats[:-1], lons[1:], lats[1:])
    return np.concatenate([[0.0], np.cumsum(d)])


def compare(t: np.ndarray, sec_ft: np.ndarray, dem_ft: np.ndarray, length_m: float) -> dict:
    ok = ~np.isnan(dem_ft) & ~np.isnan(sec_ft)
    diff = sec_ft[ok] - dem_ft[ok]
    out = {
        "n": int(ok.sum()),
        "rmse_ft": float(np.sqrt(np.mean(diff**2))),
        "bias_ft": float(np.mean(diff)),
        "mae_ft": float(np.mean(np.abs(diff))),
        "corr": float(np.corrcoef(sec_ft[ok], dem_ft[ok])[0, 1]),
        "dem_relief_ft": float(np.ptp(dem_ft[ok])),
    }
    # How far toward A′ the section's profile sits relative to the ground.
    best = (out["rmse_ft"], 0.0, out["corr"])
    for shift_m in np.arange(-OFFSET_SEARCH_M, OFFSET_SEARCH_M + 1, 10.0):
        shifted = np.interp(t + shift_m / length_m, t, sec_ft, left=np.nan, right=np.nan)
        m = ok & ~np.isnan(shifted)
        if m.sum() < 0.8 * len(t):
            continue
        e = float(np.sqrt(np.mean((shifted[m] - dem_ft[m]) ** 2)))
        if e < best[0]:
            best = (e, float(shift_m), float(np.corrcoef(shifted[m], dem_ft[m])[0, 1]))
    out["best_offset_m"] = best[1]
    out["rmse_at_best_offset_ft"] = best[0]
    out["corr_at_best_offset"] = best[2]
    return out


LOW_RELIEF_FT = 500.0


def reasons(m: dict) -> list[str]:
    """Why a section isn't a clean pass, in words a reviewer can act on."""
    out = []
    if abs(m["best_offset_m"]) > PASS_MAX_OFFSET_M:
        out.append(f"profile fits best {m['best_offset_m']:+.0f} m along the line (limit ±{PASS_MAX_OFFSET_M:.0f})")
    if m["corr_at_best_offset"] < PASS_MIN_CORR:
        if m["dem_relief_ft"] < LOW_RELIEF_FT:
            out.append(f"low relief ({m['dem_relief_ft']:.0f} ft): correlation is weak evidence here")
        else:
            out.append(f"shape match r={m['corr_at_best_offset']:.3f} below {PASS_MIN_CORR}")
    if m["rmse_at_best_offset_ft"] > max(PASS_MAX_RMSE_FT, PASS_MAX_RMSE_RELIEF * m["dem_relief_ft"]):
        out.append(f"RMSE {m['rmse_at_best_offset_ft']:.0f} ft")
    return out


def verdict(m: dict) -> str:
    rmse_ok = m["rmse_at_best_offset_ft"] <= max(PASS_MAX_RMSE_FT,
                                                 PASS_MAX_RMSE_RELIEF * m["dem_relief_ft"])
    if (m["corr_at_best_offset"] >= PASS_MIN_CORR and rmse_ok
            and abs(m["best_offset_m"]) <= PASS_MAX_OFFSET_M):
        return "qa_pass"
    if m["corr_at_best_offset"] >= REVIEW_MIN_CORR or (m["dem_relief_ft"] < LOW_RELIEF_FT and rmse_ok):
        return "qa_review"
    return "qa_fail"


def _plot(path: Path, title: str, plate, sec: dict, fills, to_dz, d_km, dem_ft, sec_ft,
          metrics: dict) -> None:
    """The section as extracted, in real distance and elevation, under the 3DEP profile.

    Vector sections are redrawn from their polygons; others show the plate's own
    pixels stretched into the same coordinates, so the overlay is the review.
    """
    fig, ax = plt.subplots(figsize=(14, 4.8), dpi=130)
    if fills:
        for geom, rgb in fills:
            for poly in getattr(geom, "geoms", [geom]):
                if poly.geom_type != "Polygon":
                    continue
                xs, ys = poly.exterior.xy
                dx, dz = to_dz(np.asarray(xs), np.asarray(ys))
                ax.fill(dx, dz, color=rgb, linewidth=0.2, edgecolor=(0.3, 0.3, 0.3))
    else:
        f = pymupdf.Rect(sec["frame_pt"])
        img = render(plate.page, 150, clip=f)
        x0, z1 = to_dz(np.array([f.x0]), np.array([f.y0]))
        x1, z0 = to_dz(np.array([f.x1]), np.array([f.y1]))
        ax.imshow(img, extent=[x0[0], x1[0], z0[0], z1[0]], aspect="auto", alpha=0.85)
    ax.plot(d_km, dem_ft, color="black", linewidth=1.2, label="3DEP ground surface")
    ax.plot(d_km, sec_ft, color="#d62728", linewidth=0.9, linestyle="--", label="section top (extracted)")
    ax.set_xlim(d_km[0], d_km[-1])
    lo = np.nanmin([np.nanmin(dem_ft), np.nanmin(sec_ft)])
    hi = np.nanmax([np.nanmax(dem_ft), np.nanmax(sec_ft)])
    ax.set_ylim(min(lo - 0.35 * (hi - lo), ax.get_ylim()[0] if fills else lo - 0.35 * (hi - lo)),
                hi + 0.15 * (hi - lo))
    ax.set_xlabel("distance along the section line (km)")
    ax.set_ylabel("elevation (ft)")
    ax.set_title(f"{title}   raw: r={metrics['corr']:.3f}, RMSE {metrics['rmse_ft']:.0f} ft   "
                 f"at {metrics['best_offset_m']:+.0f} m along-line offset: "
                 f"r={metrics['corr_at_best_offset']:.3f}, RMSE {metrics['rmse_at_best_offset_ft']:.0f} ft",
                 fontsize=9)
    ax.legend(loc="lower right", fontsize=8)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


@dataclass
class Plate:
    pdf: Path
    sha: str
    member: str | None
    page: pymupdf.Page
    prof: dict
    words: list
    drawings: list | None
    ocr: bool = False
    used_labels: set = field(default_factory=set)
    scale: float = 1.0                 # page points per real point
    orig_page: pymupdf.Page | None = None
    _doc: pymupdf.Document | None = None

    @property
    def name(self) -> str:
        return f"{self.member or self.pdf.name} p{(self.orig_page or self.page).number + 1}"

    def add_ocr(self, keep_both: bool = False) -> None:
        """Merge Tesseract words in. OCR runs on the original page (cached).

        On a shrunken scan it runs at 300 dpi of *paper*, i.e. upsampled: small
        tick labels are a dozen pixels tall at page resolution, too small for
        Tesseract.
        """
        if not self.ocr:
            src = self.orig_page or self.page
            k = self.scale
            dpi = min(700, int(round(300 / k))) if k < 0.9 else 300
            words = [(w[0] / k, w[1] / k, w[2] / k, w[3] / k, w[4], w[5]) for w in ocr_words(src, self.sha, dpi)]
            self.words = merge_words(self.words, words,
                                     keep_both=keep_both or self.prof.get("text_layer") == "ocr")
            self.ocr = True

    def redo_ocr(self) -> None:
        """Drop OCR words and read the page again (after the scale is known)."""
        self.words = [w for w in self.words if len(w) <= 5 or w[5] >= 100]
        self.ocr = False
        self.add_ocr()

    def normalise(self, k: float) -> None:
        """Re-lay the page at real size, so every inch-based threshold holds."""
        src = self.page
        doc = pymupdf.open()
        page = doc.new_page(width=src.rect.width / k, height=src.rect.height / k)
        page.show_pdf_page(page.rect, src.parent, src.number)
        self.words = [(w[0] / k, w[1] / k, w[2] / k, w[3] / k) + tuple(w[4:]) for w in self.words]
        self.drawings = page.get_drawings() if self.drawings is not None else None
        self.orig_page, self.page, self._doc, self.scale = src, page, doc, k
        self.prof = self.prof | {"page_scale": round(k, 4)}


def _text_scale_hint(words: list) -> float | None:
    """Rough page scale from OCR word heights (full-size scans read about 5.8 pt)."""
    hs = [w[3] - w[1] for w in words if len(w) > 5 and w[5] < 100 and len(w[4]) >= 3 and w[4].isalpha()]
    return float(np.median(hs)) / 5.8 if len(hs) >= 50 else None


def load_plates(conn: sqlite3.Connection, ngmdb_id: int, bounds: dict | None = None,
                scale: int | None = None, log=print) -> list[Plate]:
    """Every plate of a map, with words; scans re-laid at real size when shrunk.

    A scan wrapped in a smaller (or larger) page than the paper plate is found by
    looking for the map face at the size it must be, across scale factors.
    """
    plates = []
    for pdf, sha, member in sheet_files(conn, ngmdb_id):
        doc = pymupdf.open(pdf)
        for pno in plate_mod.plate_pages(doc):
            page = doc[pno]
            prof = plate_mod.profile(page)
            pl = Plate(pdf, sha, member, page, prof, [tuple(w[:5]) for w in page.get_text("words")],
                       page.get_drawings() if prof["kind"] != "raster" else None)
            if prof["kind"] != "vector":
                pl.add_ocr()
                if bounds and scale:
                    ws, wn, h = expected_face_in(bounds, scale)
                    expected = ((ws + wn) / 2 * IN, h * IN)
                    # Most PDFs are at true size; only search when the face isn't
                    # where it should be at scale 1.
                    if raster_face(page, expected) or content_face(page, expected):
                        plates.append(pl)
                        continue
                    hint = _text_scale_hint(pl.words)
                    lo, hi = ((0.6 * hint, 1.5 * hint) if hint else (0.25, 1.3))
                    est = estimate_page_scale(page, expected, max(0.2, lo), min(1.5, hi), hint=hint)
                    if est and abs(est[0] - 1) > 0.08:
                        log(f"{pl.name}: page is {est[0]:.2f}× the paper plate; re-laid at real size")
                        pl.normalise(est[0])
                        if est[0] < 0.9:
                            pl.redo_ocr()
            plates.append(pl)
    return plates


def _face(pl: Plate, bounds: dict, scale: int, exclude: list, inside: list | None = None) -> dict | None:
    """The map face on a plate, by the first method whose face holds the trace.

    Legend panels and other boxed areas can match the face's size; the face is
    the one the section line actually runs across.
    """
    ws, wn, h = expected_face_in(bounds, scale)
    expected = ((ws + wn) / 2 * IN, h * IN)
    finders = []
    if pl.drawings:
        finders.append(lambda: (lambda f: f if f.get("method") == "edge_fit" else None)(
            map_face(pl.page, exclude=exclude, expected_pt=expected)))
        finders.append(lambda: stroke_face(pl.page, expected, exclude))
    finders.append(lambda: raster_face(pl.page, expected))
    finders.append(lambda: content_face(pl.page, expected))
    face = None
    for find in finders:
        cand = find()
        if not cand:
            continue
        quad = Polygon([cand["corners_pt"][k] for k in ("tl", "tr", "br", "bl")]).buffer(0.5 * IN)
        if inside and not all(quad.contains(Point(p)) for p in inside):
            continue
        face = cand
        break
    if face is None:
        return None
    cn = face["corners_pt"]
    measured = {"width_south": (cn["br"][0] - cn["bl"][0]) / IN,
                "width_north": (cn["tr"][0] - cn["tl"][0]) / IN,
                "height": (cn["bl"][1] - cn["tl"][1]) / IN}
    expect = {"width_south": ws, "width_north": wn, "height": h}
    face["size_check"] = {"measured_in": measured, "expected_in": expect,
                          "max_size_error": max(abs(measured[k] / expect[k] - 1) for k in expect)}
    return face


def _resolve_letter(sec: dict, plates: list[Plate], taken: set[str]) -> str | None:
    """A section found from its axes alone: the one letter with a map-face trace left over."""
    if sec["label"] != "?":
        return sec["label"]
    free = {l.letter for pl in plates for l in labels(pl.words)} - taken
    free = {L for L in free if any(trace_label_pairs(labels(pl.words), L) for pl in plates)}
    return free.pop() if len(free) == 1 else None


def _record_untraced(conn: sqlite3.Connection, ngmdb_id: int, m, pl: "Plate", s: dict) -> None:
    """Keep a section whose line we couldn't place, so review can place it by hand."""
    s.pop("_fills", None)
    out_dir = OUT_DIR / str(ngmdb_id) / pl.sha[:16]
    out_dir.mkdir(parents=True, exist_ok=True)
    rec_path = out_dir / f"{s['label']}.json"
    rec_path.write_text(json.dumps({
        "ngmdb_id": ngmdb_id, "sheet_sha256": pl.sha, "sheet_member": pl.member,
        "map": {"title": m["title"], "series": m["series"], "year": m["year"], "scale": m["scale"]},
        "label": s["label"], "page": pl.page.number, "plate": pl.prof | {"ocr": pl.ocr},
        "section": s, "qa": {"status": "needs_trace"},
    }, indent=1))
    conn.execute(
        """INSERT OR REPLACE INTO sections
           (ngmdb_id, sha256, label, page, record_path, status, rmse_ft, corr, updated_at)
           VALUES (?,?,?,?,?,?,NULL,NULL, datetime('now'))""",
        (ngmdb_id, pl.sha, s["label"], pl.page.number, str(rec_path), "needs_trace"),
    )
    conn.commit()


def check_map(conn: sqlite3.Connection, c: httpx.Client, ngmdb_id: int,
              n_samples: int = 400, only: str | None = None, log=print) -> list[dict]:
    m = conn.execute("SELECT * FROM maps WHERE ngmdb_id = ?", (ngmdb_id,)).fetchone()
    if m is None:
        raise SystemExit(f"NGMDB {ngmdb_id} isn't in the inventory; run `bsgx inventory` for its area")
    raw = {k: m[k] for k in ("north", "south", "east", "west")}
    bounds, snap = snap_bounds(raw) if m["scale"] in QUAD_SCALES or m["scale"] >= 100_000 else (raw, 0.0)

    plates = load_plates(conn, ngmdb_id, bounds, m["scale"], log=log)
    found: list[tuple[Plate, dict]] = []
    for pl in plates:
        secs = find_sections(pl.page, pl.words, pl.drawings)
        if not secs and not pl.ocr:
            # Nothing from the text layer; it may be garbled (fonts without a
            # Unicode map), so keep both readings rather than letting it win.
            pl.add_ocr(keep_both=True)
            secs = find_sections(pl.page, pl.words, pl.drawings)
        for s in secs:
            pl.used_labels.update(tuple(b) for b in s["end_label_boxes"])
            found.append((pl, s))
        log(f"{pl.name}: {pl.prof['kind']}, {len(secs)} section(s)"
            f"{' ' + ', '.join(s['label'] + '/' + s['surface_method'] for s in secs) if secs else ''}")
    taken = {s["label"] for _, s in found if s["label"] != "?"}
    if only:
        found = [(pl, s) for pl, s in found if s["label"] == only]

    faces: dict[int, dict | None] = {}
    records = []
    for pl, s in found:
        letter = _resolve_letter(s, plates, taken)
        if not letter:
            log(f"  section on {pl.name} has no letter and no unclaimed trace; skipped")
            continue
        s["label"] = letter
        trace = fallback = None
        for cand in [pl] + [o for o in plates if o is not pl]:
            pts, method, score = find_trace(cand.page, cand.words, cand.drawings, letter,
                                            cand.used_labels,
                                            expected_len_pt=s["extent_x_pt"][1] - s["extent_x_pt"][0])
            if pts and method != "labels":
                trace = (cand, pts, method, score)
                break
            if pts and fallback is None:
                fallback = (cand, pts, method, score)
        trace = trace or fallback
        if not trace:
            log(f"  {letter}: no {letter}/{letter}′ line found on any map face; queued as needs_trace")
            _record_untraced(conn, ngmdb_id, m, pl, s)
            continue
        tpl, tpts, tmethod, tscore = trace
        key = id(tpl)
        mid = list(LineString(tpts).interpolate(0.5, normalized=True).coords[0])
        if key not in faces:
            faces[key] = _face(tpl, bounds, m["scale"],
                               [pymupdf.Rect(x["frame_pt"]) for p2, x in found if p2 is tpl], inside=[mid])
        face = faces[key]
        if not face:
            log(f"  {letter}: couldn't find the map face's neatline on {tpl.name}; skipped")
            continue
        to_ll = PageToLonLat(face["corners_pt"], bounds)
        # A line found from its labels can run on past the neatline to a label in
        # the margin; the section only covers the part on the map.
        quad = Polygon([face["corners_pt"][k] for k in ("tl", "tr", "br", "bl")])
        line = LineString(tpts)
        clipped = line.intersection(quad.buffer(0.5))
        if not clipped.is_empty and clipped.geom_type == "LineString" and clipped.length < line.length - 1:
            tpts = [list(xy) for xy in clipped.coords]
            tmethod = f"{tmethod}+clipped"
        epsg, datum_note = detect_datum(" ".join(w[4] for w in tpl.words))
        if epsg is None:
            epsg, datum_note = 4267, "not stated; assumed NAD27 (USGS topo bases before the 1990s)"

        ax = axis_from_dict(s["axis"])
        trace_arr = np.array(tpts, dtype=float)
        seg = np.hypot(np.diff(trace_arr[:, 0]), np.diff(trace_arr[:, 1]))
        cum = np.concatenate([[0.0], np.cumsum(seg)])
        t = np.linspace(0.0, 1.0, n_samples)
        px = np.interp(t * cum[-1], cum, trace_arr[:, 0])
        py = np.interp(t * cum[-1], cum, trace_arr[:, 1])
        lon_src, lat_src = to_ll(px, py)
        lon, lat, xform = to_nad83(lon_src, lat_src, epsg)
        dist_m = _cumdist_m(lon, lat)
        length_m = float(dist_m[-1])
        dem_ft = sample_ft(c, lon, lat)

        surf = np.array(s["surface_pt"], dtype=float)
        sx0, sx1 = s["extent_x_pt"]
        ts = (surf[:, 0] - sx0) / (sx1 - sx0)
        sec_ft = np.interp(t, ts, ax.elev_ft(surf[:, 1]))
        metrics = compare(t, sec_ft, dem_ft, length_m)
        status = verdict(metrics)
        scales = {
            "section_length_vs_trace": ((sx1 - sx0) / IN * m["scale"] * 0.0254) / length_m,
            "vertical_exaggeration": (m["scale"] / IN / 12.0) / ax.ft_per_pt,
        }

        def to_dz(x, y, sx0=sx0, sx1=sx1, L=length_m, ax=ax):
            return (x - sx0) / (sx1 - sx0) * L / 1000.0, ax.elev_ft(y)

        fills = s.pop("_fills")
        polygons = []
        for geom, rgb in fills:
            for poly in getattr(geom, "geoms", [geom]):
                if poly.geom_type != "Polygon":
                    continue
                xs, ys = poly.exterior.xy
                dk, dz = to_dz(np.asarray(xs), np.asarray(ys))
                polygons.append({"fill_rgb": rgb,
                                 "exterior": [[round(a * 1000, 1), round(b, 1)] for a, b in zip(dk, dz)]})

        out_dir = OUT_DIR / str(ngmdb_id) / pl.sha[:16]
        out_dir.mkdir(parents=True, exist_ok=True)
        stem = letter
        title = f"{m['series']} {letter}–{letter}′"
        _plot(out_dir / f"{stem}.png", title, pl, s, fills, to_dz, dist_m / 1000.0, dem_ft, sec_ft, metrics)
        record = {
            "ngmdb_id": ngmdb_id,
            "sheet_sha256": pl.sha,
            "sheet_member": pl.member,
            "map": {"title": m["title"], "series": m["series"], "year": m["year"], "scale": m["scale"]},
            "label": letter,
            "page": pl.page.number,
            "plate": pl.prof | {"ocr": pl.ocr},
            "bounds": bounds,
            "bounds_snap_deg": snap,
            "datum": {"epsg": epsg, "note": datum_note, "transform": xform},
            "map_face": face | {"plate": tpl.name},
            "section": {k: v for k, v in s.items() if k not in ("surface_pt",)},
            "trace": {
                "plate": tpl.name,
                "method": tmethod,
                "score": tscore,
                "trace_pt": tpts,
                "lonlat_nad83": [[round(float(a), 6), round(float(b), 6)]
                                 for a, b in zip(lon[[0, -1]], lat[[0, -1]])],
                "length_m": length_m,
            },
            "scales": scales,
            "qa": metrics | {"status": status, "reasons": reasons(metrics)},
            "polygons": polygons,
            "profile": {"distance_m": dist_m.round(1).tolist(),
                        "dem_ft": np.round(dem_ft, 1).tolist(),
                        "section_ft": np.round(sec_ft, 1).tolist()},
        }
        rec_path = out_dir / f"{stem}.json"
        rec_path.write_text(json.dumps(record, indent=1))
        conn.execute(
            """INSERT OR REPLACE INTO sections
               (ngmdb_id, sha256, label, page, record_path, status, rmse_ft, corr, updated_at)
               VALUES (?,?,?,?,?,?,?,?, datetime('now'))""",
            (ngmdb_id, pl.sha, letter, pl.page.number, str(rec_path), status,
             metrics["rmse_ft"], metrics["corr"]),
        )
        conn.commit()
        records.append(record)
    return records
