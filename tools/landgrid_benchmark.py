"""Place plates by the land grid that are placed well already, and say how far off it comes.

    uv run python tools/landgrid_benchmark.py [--n 60] [--seed 1] [--ids 905 4499] [--seen] [--save F]

`landgrid.fit` is given each plate's words as read before (cached; nothing is
asked, but the section numbers with `--seen`), BLM's sections about the map and the map's scale, and not the
latitudes and longitudes the plate prints. The sections placed as passes on it say where
it lies: the error is how far their lines' ends come from there, in mm of
map (a pass itself may be 2.5 mm off). Sections laid or moved by the ground,
or part of a line, are left out."""

import argparse
import collections
import glob
import hashlib
import json
import math
import random
import sqlite3
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from bsgx.config import CACHE_DIR, DB_PATH, OUT_DIR, USER_AGENT


SEEN = False


def _with(seen: bool) -> None:
    global SEEN
    SEEN = seen


def words_of(page, sha: str) -> list[tuple]:
    from bsgx import raster
    key = hashlib.sha1(f"{sha}:{page.number}:{raster.OCR_DPI}:tsv2".encode()).hexdigest()[:20]
    f = CACHE_DIR / "ocr" / f"{key}.json"
    return [tuple(q[:5]) for q in page.get_text("words")] + ([tuple(q[:5]) for q in json.loads(f.read_text())] if f.exists() else [])


def cases(ids: set | None = None) -> list:
    on, about = collections.defaultdict(list), {}
    for f in glob.glob(str(OUT_DIR / "*" / "*" / "*.json")):
        if ids and int(Path(f).parts[-3]) not in ids:
            continue
        r = json.loads(Path(f).read_text())
        t = r.get("trace") or {}
        how = t.get("method", "")
        if r["qa"].get("placement") != "qa_pass" or not t.get("trace_pt") or any(
                w in how for w in ("folio", "map_by_dem", "map_moved", "map_placed", "part_by_dem", "reviewer")):
            continue
        member, page = t["plate"].split(" rotated")[0].rsplit(" p", 1)
        k = (r["ngmdb_id"], member, int(page))
        about[k] = (r["map"]["scale"], r["bounds"], (r.get("map_face") or {}).get("method"))
        on[k].append((t["trace_pt"][0], t["trace_pt"][-1], t["lonlat_nad83"][0], t["lonlat_nad83"][-1], r["label"]))
    return [(k, about[k], v) for k, v in sorted(on.items())]


def one(case):
    (nid, member, page), (scale, bounds, method), lines = case
    try:
        import cv2
        import httpx
        import pymupdf
        from pyproj import Geod

        from bsgx import landgrid
        from bsgx.plate import open_sheet
        cv2.setNumThreads(1)
        pymupdf.TOOLS.mupdf_display_errors(False)
        row = next((x for x in sqlite3.connect(DB_PATH).execute("SELECT path, sha256, member FROM sheets WHERE ngmdb_id = ?", (nid,))
                    if x[2] == member or x[0].endswith(member)), None)
        if not row:
            return case[0], "no sheet"
        p = open_sheet(row[0])[page - 1]
        a, b, x, y, _ = max(lines, key=lambda q: math.dist(q[0], q[1]))
        on_page = Geod(ellps="GRS80").inv(*x, *y)[2] / math.dist(a, b) / (0.0254 / 72)
        if abs(on_page / scale - 1) > 0.03:
            return case[0], "laid at another size"
        w = words_of(p, row[1])
        numbers, labels = landgrid.readings(w)
        if not SEEN and (len(labels) < 2 or len(numbers) < 12):
            return case[0], "no townships read"
        seen = []
        if SEEN:
            from bsgx.vtrace import land_words
            seen = land_words(p)
        t0 = time.time()
        grid = landgrid.Grid(httpx.Client(headers={"User-Agent": USER_AGENT}), bounds,
                             (p.rect.width * scale * 0.0254 / 72, p.rect.height * scale * 0.0254 / 72))
        t1 = time.time()
        r = landgrid.fit(p, w, grid, [scale], seen, bounds)
        if not r:
            return case[0], "no fit"

        def off(M):
            d = [float(np.hypot(*(M @ (*q, 1.0) - np.array(grid.to_m(*ll))))) / scale * 1000
                 for a, b, x, y, _ in lines for q, ll in ((a, x), (b, y))]
            return [round(float(np.median(d)), 2), round(max(d), 2)]
        return case[0], {"off_mm": off(r["M"]), "coarse_mm": off(r["coarse"]), "scale": scale, "face": method,
                         "seconds": [round(t1 - t0, 1), round(time.time() - t1, 1)]} | {
            k: v for k, v in r.items() if k not in ("M", "coarse", "scale")}
    except Exception as e:      # one bad plate is not to end the run
        return case[0], f"{type(e).__name__}: {e}"[:160]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--ids", type=int, nargs="*")
    ap.add_argument("--seen", action="store_true", help="with the section numbers a vision model reads (asked once, cached)")
    ap.add_argument("--save")
    args = ap.parse_args()
    todo = cases(set(args.ids) if args.ids else None)
    random.Random(args.seed).shuffle(todo)
    with ProcessPoolExecutor(6, initializer=_with, initargs=(args.seen,)) as pool:
        got = list(pool.map(one, todo[:args.n]))
    if args.save:
        Path(args.save).write_text(json.dumps(got))
    print(collections.Counter(r for _, r in got if isinstance(r, str)))
    for k, r in sorted((g for g in got if not isinstance(g[1], str)), key=lambda g: g[1]["off_mm"][1]):
        print(*k[:2], r)
