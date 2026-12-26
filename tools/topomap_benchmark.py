"""Place plates by old topographic maps that are placed well already, and say how far off it comes.

    uv run python tools/topomap_benchmark.py [--n 8] [--seed 1] [--ids 45786 8998] [--gb 3]

`topomap.fit` is given a plate's picture, its map's bounds, year and scale, and
none of the coordinates the plate prints. The sections placed as passes on it say
where it lies (`landgrid_benchmark.cases`): the error is how far their lines' ends come from there, in
mm of map (a pass itself may be 2.5 mm off). One plate at a time, each in a process of its
own that stops at --gb: the matching takes 1 to 3 GB. Some 10 s a plate, more where
the topographic maps are not in the cache yet (5 to 10 MB each)."""

import argparse
import json
import random
import resource
import sqlite3
import subprocess
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))


def one(case: list, gb: float) -> str:
    import os

    import numpy as np
    from pyproj import Geod

    import landgrid_benchmark
    from bsgx import topomap
    from bsgx.georef import PageToLonLat
    from bsgx.http import client
    from bsgx.plate import open_sheet

    def peak() -> float:
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1e9 if sys.platform == "darwin" else 1e6)

    def guard():
        while True:
            if peak() > gb:
                print(f"stopped at {gb:g} GB", flush=True)
                os._exit(0)
            time.sleep(0.2)
    threading.Thread(target=guard, daemon=True).start()
    (nid, member, number), (scale, bounds, _), lines = case
    db = sqlite3.connect(landgrid_benchmark.DB_PATH)
    path = next(p for p, m in db.execute("SELECT path, member FROM sheets WHERE ngmdb_id = ?", (nid,))
                if m == member or p.endswith(member))
    year = db.execute("SELECT year FROM maps WHERE ngmdb_id = ?", (nid,)).fetchone()[0]
    page = open_sheet(path)[number - 1]
    with client() as c:
        got = topomap.fit(c, page, bounds, int(str(year)[:4]) if year else None, [float(scale)])
    if not got:
        return "no place found"
    f = got[0]
    face = topomap.as_face(f, page)
    to_ll, off = PageToLonLat(face["corners_pt"], bounds, face["corners_lonlat"]), []
    for a, b, x, y, _ in lines:
        for p, at in ((a, x), (b, y)):
            lon, lat = to_ll(np.array([p[0]]), np.array([p[1]]))
            off.append(Geod(ellps="GRS80").inv(float(lon[0]), float(lat[0]), *at)[2] / scale * 1000)
    return (f"{'taken ' if topomap.trusted(f) else 'not taken'}  off {np.median(off):.2f} mm, at most {max(off):.2f}  "
            f"1:{f['scale']:,.0f} for 1:{scale:,}  {f['agree']} of {f['near']} pairs agree  {peak():.1f} GB")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, default=8)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--ids", type=int, nargs="*")
    ap.add_argument("--gb", type=float, default=3.0)
    ap.add_argument("--one", action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.one:
        print(one(json.load(sys.stdin), a.gb), flush=True)
        return
    import landgrid_benchmark
    cases = landgrid_benchmark.cases(set(a.ids) if a.ids else None)
    random.Random(a.seed).shuffle(cases)
    for case in cases[:None if a.ids else a.n]:
        t = time.time()
        r = subprocess.run([sys.executable, __file__, "--one", "--gb", str(a.gb)], input=json.dumps(case), capture_output=True, text=True)
        print(*case[0], f"{r.stdout.strip() or r.stderr.strip().splitlines()[-1]}  {time.time() - t:.0f} s", flush=True)


if __name__ == "__main__":
    main()
