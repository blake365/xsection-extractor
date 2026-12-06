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
from pathlib import Path

import httpx
import matplotlib
import numpy as np
import pymupdf

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from . import plate as plate_mod  # noqa: E402
from .config import OUT_DIR  # noqa: E402
from .dem import sample_ft  # noqa: E402
from .georef import (GEOD_NAD83, PageToLonLat, detect_datum, expected_face_in,  # noqa: E402
                     map_face, snap_bounds, to_nad83)
from .pdfgeom import PT_PER_IN as IN  # noqa: E402
from .section import axis_from_dict, find_sections  # noqa: E402
from .sources import sheet_path  # noqa: E402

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


def verdict(m: dict) -> str:
    rmse_ok = m["rmse_at_best_offset_ft"] <= max(PASS_MAX_RMSE_FT,
                                                 PASS_MAX_RMSE_RELIEF * m["dem_relief_ft"])
    if (m["corr_at_best_offset"] >= PASS_MIN_CORR and rmse_ok
            and abs(m["best_offset_m"]) <= PASS_MAX_OFFSET_M):
        return "qa_pass"
    if m["corr_at_best_offset"] >= REVIEW_MIN_CORR:
        return "qa_review"
    return "qa_fail"


def _plot(path: Path, title: str, fills, to_dz, d_km, dem_ft, sec_ft, metrics: dict) -> None:
    fig, ax = plt.subplots(figsize=(14, 4.5), dpi=130)
    for geom, rgb in fills:
        polys = getattr(geom, "geoms", [geom])
        for poly in polys:
            if poly.geom_type != "Polygon":
                continue
            xs, ys = poly.exterior.xy
            dx, dz = to_dz(np.asarray(xs), np.asarray(ys))
            ax.fill(dx, dz, color=rgb, linewidth=0.2, edgecolor=(0.3, 0.3, 0.3))
    ax.plot(d_km, dem_ft, color="black", linewidth=1.2, label="3DEP ground surface")
    ax.plot(d_km, sec_ft, color="#d62728", linewidth=0.8, linestyle="--", label="section top (extracted)")
    ax.set_xlabel("distance along A–A′ (km)")
    ax.set_ylabel("elevation (ft)")
    ax.set_title(f"{title}   raw: r={metrics['corr']:.3f}, RMSE {metrics['rmse_ft']:.0f} ft   "
                 f"at {metrics['best_offset_m']:+.0f} m along-line offset: "
                 f"r={metrics['corr_at_best_offset']:.3f}, RMSE {metrics['rmse_at_best_offset_ft']:.0f} ft")
    ax.legend(loc="lower right", fontsize=8)
    ax.margins(x=0)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def check_sheet(conn: sqlite3.Connection, c: httpx.Client, ngmdb_id: int,
                n_samples: int = 400, only: str | None = None) -> list[dict]:
    pdf, sha = sheet_path(conn, ngmdb_id)
    m = conn.execute("SELECT * FROM maps WHERE ngmdb_id = ?", (ngmdb_id,)).fetchone()
    if m is None:
        raise SystemExit(f"NGMDB {ngmdb_id} isn't in the inventory; run `bsgx inventory` for its area")
    out_dir = OUT_DIR / str(ngmdb_id) / sha[:16]
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(pdf)
    records = []

    for pno in plate_mod.plate_pages(doc):
        page = doc[pno]
        prof = plate_mod.profile(page)
        if prof["kind"] == "raster":
            print(f"page {pno + 1}: scanned plate; needs the vision path (not built yet)")
            continue
        sections = find_sections(page)
        if only:
            sections = [s for s in sections if s["label"] == only]
        if not sections:
            continue

        raw = {k: m[k] for k in ("north", "south", "east", "west")}
        if m["scale"] in QUAD_SCALES:
            bounds, snap = snap_bounds(raw)
        else:
            bounds, snap = raw, 0.0
        ws, wn, h = expected_face_in(bounds, m["scale"])
        face = map_face(page, exclude=[pymupdf.Rect(s["frame_pt"]) for s in sections],
                        expected_pt=((ws + wn) / 2 * IN, h * IN))
        cn = face["corners_pt"]
        face_check = {
            "measured_in": {"width_south": (cn["br"][0] - cn["bl"][0]) / IN,
                            "width_north": (cn["tr"][0] - cn["tl"][0]) / IN,
                            "height": (cn["bl"][1] - cn["tl"][1]) / IN},
            "expected_in": {"width_south": ws, "width_north": wn, "height": h},
        }
        face_check["max_size_error"] = max(
            abs(face_check["measured_in"][k] / face_check["expected_in"][k] - 1)
            for k in ("width_south", "width_north", "height"))
        to_ll = PageToLonLat(cn, bounds)
        epsg, datum_note = detect_datum(page)

        for s in sections:
            if not s["trace_pt"]:
                print(f"{s['label']}: no trace found on the map face; skipping")
                continue
            ax = axis_from_dict(s["axis"])
            trace = np.array(s["trace_pt"], dtype=float)
            seg = np.hypot(np.diff(trace[:, 0]), np.diff(trace[:, 1]))
            cum = np.concatenate([[0.0], np.cumsum(seg)])
            t = np.linspace(0.0, 1.0, n_samples)
            px = np.interp(t * cum[-1], cum, trace[:, 0])
            py = np.interp(t * cum[-1], cum, trace[:, 1])
            lon_src, lat_src = to_ll(px, py)
            lon, lat, xform = to_nad83(lon_src, lat_src, epsg or 4267)
            dist_m = _cumdist_m(lon, lat)
            length_m = float(dist_m[-1])
            dem_ft = sample_ft(c, lon, lat)

            surf = np.array(s["surface_pt"], dtype=float)
            sx0, sx1 = s["extent_x_pt"]
            ts = (surf[:, 0] - sx0) / (sx1 - sx0)
            sec_ft = np.interp(t, ts, ax.elev_ft(surf[:, 1]))
            metrics = compare(t, sec_ft, dem_ft, length_m)
            status = verdict(metrics)

            horiz_ft_per_pt = m["scale"] / IN / 12.0
            scales = {
                "section_length_vs_trace": ((sx1 - sx0) / IN * m["scale"] * 0.0254) / length_m,
                "vertical_exaggeration": horiz_ft_per_pt / ax.ft_per_pt,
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

            stem = f"{s['label']}"
            title = f"{m['series']} {s['label']}–{s['label']}′"
            _plot(out_dir / f"{stem}.png", title, fills, to_dz, dist_m / 1000.0, dem_ft, sec_ft, metrics)
            record = {
                "ngmdb_id": ngmdb_id,
                "sheet_sha256": sha,
                "map": {"title": m["title"], "series": m["series"], "year": m["year"], "scale": m["scale"]},
                "label": s["label"],
                "page": pno,
                "plate": prof,
                "bounds": bounds,
                "bounds_snap_deg": snap,
                "datum": {"epsg": epsg, "note": datum_note, "transform": xform},
                "map_face": face | {"size_check": face_check},
                "section": {k: v for k, v in s.items() if k not in ("surface_pt",)},
                "trace": {
                    "method": s["trace_method"],
                    "lonlat_nad83": [[round(float(a), 6), round(float(b), 6)]
                                     for a, b in zip(lon[[0, -1]], lat[[0, -1]])],
                    "length_m": length_m,
                },
                "scales": scales,
                "qa": metrics | {"status": status},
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
                (ngmdb_id, sha, s["label"], pno, str(rec_path), status, metrics["rmse_ft"], metrics["corr"]),
            )
            conn.commit()
            records.append(record)
    return records
