"""A plate placed by the old topographic map it was drawn on (MAP_PLACING.md, 2; SPEC.md §10.1.5).

USGS has scanned every edition of its topographic maps and placed each scan
on the ground (the Historical Topographic Map Collection, public domain). A
geologic map was mostly drawn on the topographic map in print, so the two share
contours, streams and names stroke for stroke. Small marks that look alike on
both (SIFT features) are paired; each pair says how large the plate would be
and which way it is turned, and where; the place most agree on is taken, and
an affine fit through them. Nothing is assumed of the plate's scale, its turn or
its edges, so what is found says itself whether it can be: `trusted`.

Tried on 26 plates placed well, their coordinates unused: all it trusted (18 of
them) were right, half within 0.5 mm of map, the furthest 2.3 (2026-12-26).

Memory is kept small on purpose (Blake, 2026-12-26): a sheet is looked at a
tile at a time, and of a topographic map only the features are kept
(`cache/topo/feats`, some 2 MB each), not its scan."""

import csv
import io
import math
import os
import sqlite3
import zipfile
from pathlib import Path

import numpy as np

from .config import CACHE_DIR, USER_AGENT

TOPO = CACHE_DIR / "topo"
CATALOG = "https://prd-tnm.s3.amazonaws.com/StagedProducts/Maps/Metadata/historicaltopo.zip"
SOURCE = "USGS Historical Topographic Map Collection"
SCALES = (24_000, 31_680, 48_000, 62_500, 63_360, 100_000, 125_000, 250_000)
SCALE_WITHIN = 2.7        # topographic maps up to this many times the plate's scale, or as many times smaller, are tried
SHEETS_EACH = 12          # of a scale, those over the most of the map (I-514-A runs from Washington to Boston)
SHEETS_MOST = 24
DPI = 100
TILE, PAD = 900, 40       # pixels
PLATE_FEATURES, SHEET_FEATURES = 24_000, 14_000
PAGE_MOST = 3.2e7         # square points: a larger page is left
PAIR_CLEAR = 0.9          # a feature's likeness to the next best, for a pair to count
FIT_PX = 2.5
AGREE_LEAST = 20          # pairs that agree
AGREE_SHARE = 0.4         # ... of those near the place
ANISO_MOST, SKEW_MOST = 0.015, 1.0
SPAN_LEAST = 200          # px, and SPAN_SHARE of its length: a strip of lettering fits a strip of lettering
SPAN_SHARE = 0.12


def _index(c) -> sqlite3.Connection:
    """USGS's list of the collection, 186,000 sheets, as a table."""
    path = TOPO / "index.db"
    if not path.exists():
        TOPO.mkdir(parents=True, exist_ok=True)
        packed = TOPO / "historicaltopo.zip"
        if not packed.exists():
            _download(c, CATALOG, packed)

        def whole(v):
            return int(v) if (v or "").strip().isdigit() else None
        tmp = path.with_suffix(f".{os.getpid()}")
        with zipfile.ZipFile(packed) as z, sqlite3.connect(tmp) as d:
            rows = csv.DictReader(io.TextIOWrapper(z.open("historicaltopo.csv"), "utf-8", errors="replace"))
            d.execute("CREATE TABLE t (id TEXT, name TEXT, state TEXT, w REAL, s REAL, e REAL, n REAL, year INT, imprint INT, "
                      "datum TEXT, scale INT, size TEXT, url TEXT, bytes INT)")
            d.executemany("INSERT INTO t VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
                (r["scan_id"], r["map_name"], r["primary_state"], float(r["westbc"]), float(r["southbc"]), float(r["eastbc"]),
                 float(r["northbc"]), whole(r["date_on_map"]), whole(r["imprint_year"]), r["datum"], whole(r["map_scale"]),
                 r["grid_size"], r["geotiff_url"], whole(r["product_filesize"])) for r in rows if r["geotiff_url"].startswith("http")))
            d.execute("CREATE INDEX i ON t (scale, w)")
        d.close()
        os.replace(tmp, path)
    return sqlite3.connect(path)


def _download(c, url: str, to: Path) -> None:
    to.parent.mkdir(parents=True, exist_ok=True)
    tmp = to.with_suffix(f".{os.getpid()}")
    with c.stream("GET", url, headers={"User-Agent": USER_AGENT}) as r:
        r.raise_for_status()
        with open(tmp, "wb") as f:
            for part in r.iter_bytes():
                f.write(part)
    os.replace(tmp, to)


def sheets(c, bounds: dict, year: int | None, scales: list[float]) -> list[dict]:
    """The topographic maps a map of these bounds may have been drawn on: of
    each quadrangle the last edition before it, or the first after."""
    mx, my = (0.15 * abs(bounds[a] - bounds[b]) + 0.02 for a, b in (("east", "west"), ("north", "south")))
    w, e, s, n = bounds["west"] - mx, bounds["east"] + mx, bounds["south"] - my, bounds["north"] + my
    year, d, got = year or 2000, _index(c), []
    for scale in SCALES:
        if not any(v / SCALE_WITHIN <= scale <= v * SCALE_WITHIN for v in scales):
            continue
        last: dict[tuple, tuple] = {}
        for r in d.execute("SELECT id, name, w, s, e, n, year, imprint, scale, url FROM t WHERE scale = ? AND w < ? AND e > ? AND s < ? AND n > ?",
                           (scale, e, w, n, s)):
            made = r[6] or r[7] or 0
            late = max(0, made - year - 1)
            rank = (late > 0, late or year - made)
            k = (round(r[2], 3), round(r[3], 3), round(r[4], 3))
            if k not in last or rank < last[k][0]:
                last[k] = (rank, dict(zip(("id", "name", "w", "s", "e", "n", "year", "imprint", "scale", "url"), r)))

        def share(q):
            return max(0.0, min(q["e"], e) - max(q["w"], w)) * max(0.0, min(q["n"], n) - max(q["s"], s))
        got.append((min(abs(math.log(scale / v)) for v in scales), sorted((q for _, q in last.values()), key=share, reverse=True)[:SHEETS_EACH]))
    d.close()
    return [q for _, qs in sorted(got, key=lambda g: g[0]) for q in qs][:SHEETS_MOST]


def _dark(img: np.ndarray) -> np.ndarray:
    """How much darker each pixel is than what is about it: lines and letters of any color, and no tints."""
    import cv2
    g = img.min(axis=2) if img.ndim == 3 else img
    return np.clip((cv2.medianBlur(g, 21).astype(np.int16) - g) * 3, 0, 255).astype(np.uint8)


def _features(dark: np.ndarray, most: int) -> tuple[np.ndarray, np.ndarray]:
    """Features (x, y, size, angle) and what each looks like, a tile at a time
    and so many to a tile at most: the memory is a tile's, not the sheet's."""
    import cv2
    H, W = dark.shape
    ny, nx = max(1, math.ceil(H / TILE)), max(1, math.ceil(W / TILE))
    sift = cv2.SIFT_create(nfeatures=max(200, most // (nx * ny)), contrastThreshold=0.02, edgeThreshold=12)
    K, D = [np.zeros((0, 4), np.float32)], [np.zeros((0, 128), np.uint8)]
    for a in range(ny):
        for b in range(nx):
            y0, x0 = max(0, a * TILE - PAD), max(0, b * TILE - PAD)
            ks, d = sift.detectAndCompute(dark[y0:(a + 1) * TILE + PAD, x0:(b + 1) * TILE + PAD], None)
            if d is None or not len(ks):
                continue
            k = np.array([(q.pt[0] + x0, q.pt[1] + y0, q.size, q.angle) for q in ks], np.float32)
            own = (k[:, 0] >= b * TILE) & (k[:, 0] < (b + 1) * TILE) & (k[:, 1] >= a * TILE) & (k[:, 1] < (a + 1) * TILE)
            K.append(k[own])
            D.append((np.sqrt(d[own] / np.maximum(d[own].sum(1, keepdims=True), 1e-6)) * 255).astype(np.uint8))
    return np.vstack(K), np.vstack(D)


def _sheet_features(c, q: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """A topographic map's features and the longitude and latitude (NAD83) of each; kept, its scan not."""
    path = TOPO / "feats" / f"{q['id']}_{DPI}.npz"
    if not path.exists():
        import rasterio
        from pyproj import Transformer
        path.parent.mkdir(parents=True, exist_ok=True)
        scan = TOPO / "tif" / f"{q['id']}_{os.getpid()}.tif"
        _download(c, q["url"], scan)
        try:
            with rasterio.open(scan) as f:
                z = f.res[0] / (q["scale"] * 0.0254 / DPI)
                img = f.read(out_shape=(3, int(f.height * z), int(f.width * z)), resampling=rasterio.enums.Resampling.average).transpose(1, 2, 0)
                T, crs, sx, sy = f.transform, f.crs, f.width / img.shape[1], f.height / img.shape[0]
        finally:
            scan.unlink(missing_ok=True)
        k, d = _features(_dark(img), SHEET_FEATURES)
        x, y = k[:, 0].astype(float) * sx, k[:, 1].astype(float) * sy
        lon, lat = (np.asarray(v, float) for v in Transformer.from_crs(crs, 4269, always_xy=True).transform(
            T.a * x + T.b * y + T.c, T.d * x + T.e * y + T.f)) if len(k) else (np.zeros(0), np.zeros(0))
        # the map, and not the credits printed round it, which every sheet has
        on = (lon > q["w"] - 1e-3) & (lon < q["e"] + 1e-3) & (lat > q["s"] - 1e-3) & (lat < q["n"] + 1e-3)
        tmp = path.with_suffix(f".{os.getpid()}.npz")
        np.savez_compressed(tmp, k=k[on], d=d[on], ll=np.c_[lon, lat][on])
        os.replace(tmp, path)
    got = np.load(path)
    return got["k"], got["d"], got["ll"]


def _pairs(pk, pd, tk, td, at, mpp: float) -> np.ndarray:
    """(x, y on the plate, E, N, the meters a plate pixel would be, the turn, how clear) of each likely pair."""
    import cv2
    if len(pk) < 10 or len(tk) < 10:
        return np.zeros((0, 7))
    index, out = cv2.FlannBasedMatcher(dict(algorithm=1, trees=4), dict(checks=48)), []
    index.add([td.astype(np.float32)])
    index.train()
    for a in range(0, len(pd), 4000):
        for ms in index.knnMatch(pd[a:a + 4000].astype(np.float32), k=4):
            j, i = ms[0].trainIdx, a + ms[0].queryIdx
            # (the next best that is not the same mark at another size)
            second = next((m.distance for m in ms[1:] if np.hypot(*(tk[m.trainIdx, :2] - tk[j, :2])) > 4), ms[-1].distance * 1.05)
            r = ms[0].distance / max(second, 1e-6)
            if r < PAIR_CLEAR:
                out.append((pk[i, 0], pk[i, 1], *at[j], mpp * tk[j, 2] / pk[i, 2], (tk[j, 3] - pk[i, 3] + 180) % 360 - 180, 1 - r))
    return np.array(out, float).reshape(-1, 7)


def _shift(P: np.ndarray, m: float, turn: float) -> np.ndarray:
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return np.c_[P[:, 2] - m * (c * P[:, 0] - s * P[:, 1]), P[:, 3] + m * (s * P[:, 0] + c * P[:, 1])]


def _affine(Q: np.ndarray, m: float) -> dict | None:
    import cv2
    M, used = cv2.estimateAffine2D(Q[:, :2].copy(), Q[:, 2:4].copy(), method=cv2.USAC_MAGSAC, ransacReprojThreshold=FIT_PX * m,
                                   maxIters=20_000, confidence=0.999)
    if M is None or not used.any():
        return None
    a, b = math.hypot(M[0, 0], M[1, 0]), math.hypot(M[0, 1], M[1, 1])
    if min(a, b) <= 0 or not 0.93 < a / b < 1.07 or np.linalg.det(M[:, :2]) > 0 or not 1_000 < math.sqrt(a * b) * DPI / 0.0254 < 600_000:
        return None
    U = Q[used.ravel() > 0]
    span = U[:, :2].max(0) - U[:, :2].min(0)
    off = np.hypot(*(U[:, :2] @ M[:, :2].T + M[:, 2] - U[:, 2:4]).T)
    return {"M": M, "agree": len(U), "near": len(Q), "mpp": math.sqrt(a * b), "aniso": a / b,
            "skew": abs(math.degrees(math.asin(max(-1.0, min(1.0, (M[0, 0] * M[0, 1] + M[1, 0] * M[1, 1]) / (a * b)))))),
            "turn": math.degrees(math.atan2(M[1, 0], M[0, 0])), "rms_px": float(np.sqrt(np.mean(off ** 2))) / math.sqrt(a * b),
            "span": [float(v) for v in span], "box": [float(v) for v in (*U[:, :2].min(0), *U[:, :2].max(0))]}


def _agreed(P: np.ndarray, tries: int = 12) -> list[dict]:
    """The places, sizes and turns of the plate that most pairs say, fitted, the
    most agreed on first: more than one where a sheet holds several maps."""
    if len(P) < 12:
        return []
    size, votes = np.log(P[:, 4]), []

    def alike(m, turn, by, within):
        return (np.abs(size - math.log(m)) < by) & (np.abs((P[:, 5] - turn + 180) % 360 - 180) < within)
    lo, hi = np.percentile(size, [2, 98])
    for m0 in np.arange(lo, hi + 0.01, 0.14):
        for turn0 in range(-180, 180, 15):
            Q = P[alike(math.exp(m0), turn0, 0.16, 11)]
            if len(Q) < 8:
                continue
            for dm in np.arange(-0.07, 0.071, 0.014):
                for dt in (-5, 0, 5):
                    m, turn = math.exp(m0 + dm), turn0 + dt
                    cell = np.floor(_shift(Q, m, turn) / (35 * m)).astype(np.int64)
                    _, which = np.unique(cell[:, 0] * 1_000_003 + cell[:, 1], return_inverse=True)
                    v = np.bincount(which, weights=Q[:, 6])
                    k = int(v.argmax())
                    votes.append((v[k], m, turn, *(cell[which == k][0] * 35 * m)))
    votes.sort(reverse=True)
    done, best = [], []
    for _, m, turn, x, y in votes[:400]:
        if any(abs(math.log(m / a)) < 0.05 and abs(turn - b) < 8 and math.hypot(x - u, y - v) < 150 * m for a, b, u, v in done):
            continue
        done.append((m, turn, x, y))
        Q = P[alike(m, turn, 0.2, 14)]
        S = _shift(Q, m, turn)
        near = np.hypot(S[:, 0] - x, S[:, 1] - y) < 110 * m
        r = _affine(Q[near], m) if near.sum() >= 8 else None
        if r:       # and again, from all that agree with what it says
            at = np.hypot(*(P[:, :2] @ r["M"][:, :2].T + r["M"][:, 2] - P[:, 2:4]).T) < 12 * r["mpp"]
            Q = P[at & alike(r["mpp"], -r["turn"], 0.25, 14)]
            best.append((_affine(Q, r["mpp"]) if len(Q) >= 8 else None) or r)
        if len(done) >= tries:
            break
    out: list[dict] = []
    for r in sorted((r for r in best if r), key=lambda r: -r["agree"]):
        mid = np.array([(r["box"][0] + r["box"][2]) / 2, (r["box"][1] + r["box"][3]) / 2, 1.0])
        if not any(np.hypot(*(r["M"] @ mid - o["M"] @ mid)) < 50 * o["mpp"] for o in out):      # (the same place again)
            out.append(r)
    return out


def trusted(f: dict | None) -> bool:
    return bool(f) and f["agree"] >= AGREE_LEAST and f["agree"] >= AGREE_SHARE * f["near"] and abs(f["aniso"] - 1) < ANISO_MOST and \
        f["skew"] < SKEW_MOST and min(f["span"]) >= max(SPAN_LEAST, SPAN_SHARE * max(f["span"]))


def holds(f: dict, x: float, y: float, by_in: float = 1.0) -> bool:
    """Whether a point of the page is among the marks a fit rests on, or within
    an inch of them. What it says of the rest of the sheet is nothing: C-28 has two
    maps of one quadrangle side by side, and where one lies the other does not."""
    x, y, by = x * DPI / 72, y * DPI / 72, by_in * DPI
    return f["box"][0] - by <= x <= f["box"][2] + by and f["box"][1] - by <= y <= f["box"][3] + by


def fit(c, page, bounds: dict, year: int | None, scales: list[float]) -> list[dict]:
    """Where a page lies by the topographic maps over a map's bounds, trusted or
    not: a place for each map on it that agrees with them, the clearest first.
    None where nothing agrees, or the page is too large to look at."""
    import pymupdf
    from pyproj import Transformer

    from .raster import render
    if page.rect.width * page.rect.height > PAGE_MOST:
        return []
    qs = sheets(c, bounds, year, scales)
    if not qs:
        return []
    pymupdf.TOOLS.store_shrink(100)
    pk, pd = _features(_dark(render(page, DPI)), PLATE_FEATURES)
    ground = Transformer.from_crs(4269, f"+proj=aeqd +lat_0={(bounds['north'] + bounds['south']) / 2} "
                                  f"+lon_0={(bounds['east'] + bounds['west']) / 2} +datum=NAD83", always_xy=True)
    P, of = [], []
    for q in qs:
        tk, td, ll = _sheet_features(c, q)
        at = np.c_[ground.transform(ll[:, 0], ll[:, 1])] if len(ll) else np.zeros((0, 2))
        P.append(_pairs(pk, pd, tk, td, at, q["scale"] * 0.0254 / DPI))
        of += [q] * len(P[-1])
    P = np.vstack(P)
    out = []
    for f in _agreed(P):
        on = np.hypot(*(P[:, :2] @ f["M"][:, :2].T + f["M"][:, 2] - P[:, 2:4]).T) < 1.5 * FIT_PX * f["mpp"]
        by = {}
        for q, ok in zip(of, on):
            if ok:
                by[q["id"]] = (by.get(q["id"], (0,))[0] + 1, q)
        out.append(f | {"scale": f["mpp"] * DPI / 0.0254, "ground": ground,
                        "sheets": [q | {"agree": n} for n, q in sorted(by.values(), key=lambda v: -v[0]) if n >= 5]})
    return out


def as_face(f: dict, page) -> dict:
    """A fit as a map face on NAD83: the box of the page its pairs take up, and
    its corners' longitudes and latitudes, put so that what lies between them
    (`georef.PageToLonLat`) is off the least."""
    from pyproj.enums import TransformDirection
    k, r = 72.0 / DPI, page.rect
    x0, y0 = np.maximum(np.array(f["box"][:2]) * k - 72, (r.x0, r.y0))
    x1, y1 = np.minimum(np.array(f["box"][2:]) * k + 72, (r.x1, r.y1))
    u, v = (a.ravel() for a in np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, 9)))
    at = np.c_[(x0 + u * (x1 - x0)) / k, (y0 + v * (y1 - y0)) / k, np.ones(len(u))] @ f["M"].T
    lonlat = np.c_[f["ground"].transform(at[:, 0], at[:, 1], direction=TransformDirection.INVERSE)]
    by_corner = np.linalg.lstsq(np.c_[(1 - u) * (1 - v), u * (1 - v), u * v, (1 - u) * v], lonlat, rcond=None)[0]
    pts = {"tl": (x0, y0), "tr": (x1, y0), "br": (x1, y1), "bl": (x0, y1)}
    names = [f"{q['name']} ({q['year'] or q['imprint']}, 1:{q['scale']:,})" for q in f["sheets"]]
    return {"method": "topo_map", "source": f"{f['agree']} marks shared with USGS topographic map{'s' if len(names) > 1 else ''} " + ", ".join(names[:4]),
            "corners_pt": {n: [round(float(a), 2) for a in p] for n, p in pts.items()},
            "corners_lonlat": {n: [round(float(a), 7) for a in ll] for n, ll in zip(pts, by_corner)},
            "size_check": {"max_size_error": 0.0}, "box_px": f["box"],
            "topo_fit": {"scale": int(round(f["scale"])), "agree": f["agree"], "near": f["near"], "turn_deg": round(-f["turn"], 2),
                         "rms_mm": round(f["rms_px"] / DPI * 25.4, 2),
                         "sheets": [{k: q[k] for k in ("id", "name", "year", "imprint", "scale", "url", "agree")} for q in f["sheets"]]}}
