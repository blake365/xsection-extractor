"""Score the strike and dip symbols read off plates (bsgx.dips) against the dips their authors published as data.

    uv run python tools/dips.py score [--ids 96925 97960] [--save F]

The published dips are in ~/bsg-cross/notes/dips-2026-12-26/truth.json. What an azimuth means (strike by the right hand, dip
direction, the symbol's turn) is not said the same way by every map, so the way that agrees best is taken for each map, one for all its
symbols, and printed. A map's constant shift on paper is taken out too: this scores the reading, not the placing."""

import argparse
import json
import pickle
import re
import sqlite3
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pymupdf
from scipy.spatial import cKDTree

from bsgx import dips
from bsgx.config import DB_PATH, HOME
from bsgx.georef import PageToLonLat, to_nad83
from bsgx.plate import open_sheet

TRUTH = HOME / "notes" / "dips-2026-12-26" / "truth.json"
NEAR_PT = 6.0                  # 2 mm of paper
# azimuth as published -> degrees clockwise from north, down dip
WAYS = {f"{'' if s > 0 else '-'}az{k:+d}": (s, k) for s in (1, -1) for k in (0, 90, 180, 270)}
BEDDING = re.compile(r"bed|stratif|\b2\b", re.I)
PLANES = re.compile(r"joint|foliat|schist|cleav|fault|dike|lineat|fold|axis|linear|vein|slick|parting", re.I)


def on_paper(rec: dict, lonlat: np.ndarray) -> np.ndarray:
    """Where places on the ground are on the plate, by the record's own georeference turned about."""
    face = rec["map_face"]
    f = PageToLonLat(face["corners_pt"], rec["bounds"], face.get("corners_lonlat"))
    c = np.array(list(face["corners_pt"].values()), dtype=float)
    lo, hi = c.min(0), c.max(0)
    gx, gy = np.meshgrid(np.linspace(lo[0], hi[0], 12), np.linspace(lo[1], hi[1], 12))
    lon, lat = f(gx.ravel(), gy.ravel())
    lon, lat, _ = to_nad83(lon, lat, rec["datum"]["epsg"])
    mid = np.array([lon.mean(), lat.mean()])

    def basis(p):
        u, v = ((p - mid) * 10).T
        return np.stack([np.ones_like(u), u, v, u * v, u * u, v * v], 1)
    sol, *_ = np.linalg.lstsq(basis(np.stack([lon, lat], 1)), np.stack([gx.ravel(), gy.ravel()], 1), rcond=None)
    return basis(lonlat) @ sol


def sheet_path(ngmdb_id: int, sha: str) -> str:
    return sqlite3.connect(DB_PATH).execute("select path from sheets where ngmdb_id=? and sha256=?", (ngmdb_id, sha)).fetchone()[0]


def one(job) -> dict | None:
    ngmdb_id, sha, page, record, truth = job
    pymupdf.TOOLS.mupdf_display_errors(False)
    rec = json.load(open(record))
    if not (rec.get("map_face") or {}).get("corners_pt"):
        return None
    kept = HOME / "cache" / "dips" / f"{sha[:16]}-{page}.pkl"      # the page's small shapes: reading them takes most of the time
    if kept.exists():
        shapes = pickle.loads(kept.read_bytes())
    else:
        shapes = dips.shapes(open_sheet(sheet_path(ngmdb_id, sha))[page])
        kept.parent.mkdir(parents=True, exist_ok=True)
        kept.write_bytes(pickle.dumps(shapes))
    got = dips.from_shapes(shapes)
    t = [r for r in truth if 0 < r[3] < 90 and 0 <= r[2] <= 360]
    if len(t) < 10:
        return None
    at = on_paper(rec, np.array([r[:2] for r in t], dtype=float))
    c = np.array(list(rec["map_face"]["corners_pt"].values()), dtype=float)
    inside = ((at > c.min(0)) & (at < c.max(0))).all(1)
    t, at = [r for r, k in zip(t, inside) if k], at[inside]
    if len(t) < 10:
        return None
    keep = [s for s in got if (c.min(0) < (s["x"], s["y"])).all() and ((s["x"], s["y"]) < c.max(0)).all()]
    num = [s for s in keep if "dip" in s]
    out = {"id": ngmdb_id, "truth": len(t), "bedding": sum(bool(BEDDING.search(r[4])) and not PLANES.search(r[4]) for r in t),
           "found": len(keep), "numbered": len(num)}
    if len(num) < 5:
        return out
    P = np.array([(s["x"], s["y"]) for s in num])
    D, dip_t = np.array([s["dip"] for s in num]), np.array([round(r[3]) for r in t])
    # the map's shift: where pairs of one dip pile up
    offs = []
    for v in set(D.tolist()):
        a, b = P[D == v], at[dip_t == v]
        if len(b):
            o = (a[:, None] - b[None]).reshape(-1, 2)
            offs.append(o[np.abs(o).max(1) < 60])
    offs = np.vstack(offs) if offs else np.zeros((0, 2))
    if len(offs) < 5:
        return out
    tree = cKDTree(offs)
    best = offs[np.argmax(tree.query_ball_point(offs, 2.5, return_length=True))]
    shift = np.median(offs[tree.query_ball_point(best, 3.5)], 0)
    kd = cKDTree(at + shift)
    pairs = sorted((d, i, j) for i, (ds, js) in enumerate(zip(*kd.query(P, k=min(4, len(t)), distance_upper_bound=NEAR_PT)))
                   for d, j in zip(ds, js) if np.isfinite(d))
    a, b, m = set(), set(), []
    for _, i, j in pairs:
        if i not in a and j not in b:
            a.add(i)
            b.add(j)
            m.append((i, j))
    if len(m) < 5:
        return out | {"shift_pt": shift.round(1).tolist(), "matched": len(m)}
    # a station can have several measurements, at one place: the symbol is held to the one it says
    alike = cKDTree(at)
    m = [(i, min(alike.query_ball_point(at[j], 0.3), key=lambda q: abs(D[i] - t[q][3]))) for i, j in m]
    way = np.array([num[i]["way"] for i, _ in m])
    # up on the page isn't quite north: turn by the face's own left side
    fc = rec["map_face"]["corners_pt"]
    side = np.array(fc["tl"], dtype=float) - np.array(fc["bl"], dtype=float)
    down_dip = np.degrees(np.arctan2(way[:, 0], -way[:, 1])) - np.degrees(np.arctan2(side[0], -side[1]))
    az = np.array([t[j][2] for _, j in m])
    err = {k: np.abs((s * az + o - down_dip + 180) % 360 - 180) for k, (s, o) in WAYS.items()}
    conv = min(err, key=lambda k: np.mean(np.minimum(err[k], 30)))
    e = err[conv]
    same = np.array([num[i]["dip"] == round(t[j][3]) for i, j in m])
    is_bed = np.array([bool(BEDDING.search(r[4])) and not PLANES.search(r[4]) for r in t])
    hit = np.zeros(len(t), bool)
    hit[[j for _, j in m]] = True
    tick = np.array([num[i]["mark"] == "tick" for i, _ in m])
    other = np.array([bool(re.search("foliat|schist|cleav|joint|gneiss", t[j][4], re.I)) for _, j in m])
    bed = is_bed[[j for _, j in m]]
    kinds = {"beds_as_tick": [int((bed & tick).sum()), int(bed.sum())], "others_as_tick": [int((other & tick).sum()), int(other.sum())]}
    return out | kinds | {"shift_pt": shift.round(1).tolist(), "matched": len(m), "azimuth": conv, "dip_right": round(float(same.mean()), 3),
                  "direction_right": round(float((e <= 10).mean()), 3), "reversed": round(float((e >= 170).mean()), 3),
                  "both_right": round(float((same & (e <= 10)).mean()), 3), "precision": round(len(m) / len(num), 3),
                  "recall": round(float(hit.mean()), 3), "recall_bedding": round(float(hit[is_bed].mean()), 3) if is_bed.any() else None}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("what", choices=["score"])
    ap.add_argument("--ids", type=int, nargs="*")
    ap.add_argument("--save")
    a = ap.parse_args()
    truth = json.loads(TRUTH.read_text())
    jobs = []
    for i, sha, page, rec in sqlite3.connect(DB_PATH).execute(
            "select ngmdb_id, sha256, page, min(record_path) from sections group by 1, 2, 3 order by 1"):
        if str(i) in truth and (not a.ids or i in a.ids):
            jobs.append((i, sha, page, rec, truth[str(i)]))
    with ProcessPoolExecutor(8) as ex:
        rows = [r for r in ex.map(one, jobs) if r]
    cols = ["id", "truth", "bedding", "found", "numbered", "matched", "precision", "recall", "recall_bedding", "dip_right", "direction_right", "reversed", "both_right", "beds_as_tick", "others_as_tick", "azimuth", "shift_pt"]
    print("  ".join(cols))
    for r in rows:
        print("  ".join(str(r.get(c, "-")).rjust(len(c)) for c in cols))
    ok = [r for r in rows if r.get("azimuth")]
    n = sum(r["matched"] for r in ok)
    if n:
        print(f"{len(ok)} of {len(rows)} maps read; {n} matched; dip right {sum(r['dip_right'] * r['matched'] for r in ok) / n:.3f}, "
              f"direction {sum(r['direction_right'] * r['matched'] for r in ok) / n:.3f}, both {sum(r['both_right'] * r['matched'] for r in ok) / n:.3f}; "
              f"of the numbered {n / sum(r['numbered'] for r in ok):.3f} are published")
        for k in ("beds_as_tick", "others_as_tick"):
            print(f"{k}: {sum(r[k][0] for r in ok)} of {sum(r[k][1] for r in ok)}")
    if a.save:
        json.dump(rows, open(a.save, "w"), indent=1)


if __name__ == "__main__":
    main()
