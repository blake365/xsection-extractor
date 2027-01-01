"""Pictures of the printed map along a release's section lines, each turned so that the line is level and runs as its drawing
does, from the left. For the review page, where a person moves a line: they have to see the line's ink and its letters.
The API serves them beside a release (`/v1/sections/{id}/map`), and they are no part of it.

    uv run python tools/printed_maps.py                       every section of ~/bsg-cross/release
    uv run python tools/printed_maps.py ngmdb:4668:D ...      these
    uv run python tools/printed_maps.py --records DIR         by the records in DIR, for a release older than those in out/

Each is ~/bsg-cross/beside/<version>/map/<file id>.webp, with a .json beside it that says its size, the longitude and
latitude (NAD83) of its corners from the top left round with the clock, how far it was turned and its dpi. The plate lies on the ground
as the pipeline laid it. Along a line that a person moved, the plate is the one the line lies on now. A section with nothing that places its plate has none, and is named. One made already is kept
(--redo makes it again)."""
import argparse
import json
import math
import re
import sys
import time
from collections import defaultdict
from multiprocessing import get_context
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

IN = 72.0
DPI, LONGEST_PX = 150, 4000     # a picture is a texture on the page's map, and many machines take 4,096 pixels a side
ENDS_IN, ENDS_SHARE = 1.0, 0.05     # past the line's ends: the more of the two
SIDE_IN, SIDE_SHARE, SIDE_MOST_IN = 1.5, 0.2, 4.0       # to each side of the line, and of all its bends
QUALITY = 72
LINE_OFF_M = 30.0               # the record's line lies this near the release's, or it is another


def on_page(line: list, geo: dict) -> np.ndarray:
    """The page points of places on the ground, by what lays the plate there: the inverse of `georef.PageToLonLat`."""
    from pyproj import Transformer

    from bsgx.georef import PageToLonLat

    to_ll = PageToLonLat(geo["corners_pt"], geo["bounds"], geo.get("corners_lonlat"))
    lon, lat = np.array(line, float).T
    if geo["epsg"] not in (4269, 4326):
        lon, lat = Transformer.from_crs(4269, geo["epsg"], always_xy=True).transform(lon, lat)
    a, b = to_ll.lon, to_ll.lat
    x, y = np.linalg.solve([[a[1], a[2]], [b[1], b[2]]], [lon - a[0], lat - b[0]])
    for _ in range(20):         # the part in x*y is small
        x, y = np.linalg.solve([[a[1], a[2]], [b[1], b[2]]], [lon - a[0] - a[3] * x * y, lat - b[0] - b[3] * x * y])
    return np.stack([x, y], axis=1)


def moved_since(rec: dict, geo: dict, line: list) -> tuple[float, float]:
    """How far, in degrees, the plate's line was moved to where the ground is after the plate was laid (`+map_moved_by_dem`),
    where the record's corners are still those from before: the picture is to go with the line. Nothing for one that is
    turned or stretched instead, and for a folio's, which is ruled on a sheet of its own."""
    from bsgx.georef import PageToLonLat, to_nad83
    from bsgx.publish import _reversed

    t = rec.get("trace") or {}
    if not t.get("trace_pt") or "map_moved_by_dem" not in t["method"] or t["method"].startswith("folio"):
        return 0.0, 0.0
    ends = np.array(t["trace_pt"], float)[[0, -1]]
    lon, lat = PageToLonLat(geo["corners_pt"], geo["bounds"], geo.get("corners_lonlat"))(*ends[:: -1 if _reversed(rec) else 1].T)
    lon, lat, _ = to_nad83(lon, lat, geo["epsg"])
    by = np.array([line[0], line[-1]], float) - np.stack([lon, lat], axis=1)
    return tuple(by.mean(axis=0)) if np.abs(by[0] - by[1]).max() < 0.2 * np.abs(by).max() else (0.0, 0.0)


def holds(geo: dict, line: list, by: tuple = (0.0, 0.0)) -> bool:
    """Whether a line lies on a plate's map, half an inch over its edge at most."""
    pts = on_page([[a - by[0], b - by[1]] for a, b in line], geo)
    c = np.array(list(geo["corners_pt"].values()), float)
    return bool((pts >= c.min(axis=0) - IN / 2).all() and (pts <= c.max(axis=0) + IN / 2).all())


def frame_of(pts: np.ndarray) -> tuple:
    """What of a page is shown along a line: where the picture begins, the ways along it and down it, how far each goes, all in
    page points, and its pixels to a point."""
    p, q = pts[0], pts[-1]
    long = float(np.hypot(*(q - p)))
    if long < 1:                # a line that comes back to where it began
        q, long = p + [1.0, 0.0], 1.0
    u = (q - p) / long
    v = np.array([-u[1], u[0]])
    along, off = (pts - p) @ u, (pts - p) @ v
    ends = max(ENDS_IN * IN, ENDS_SHARE * long)
    side = min(SIDE_MOST_IN, max(SIDE_IN, SIDE_SHARE * long / IN)) * IN
    x0, x1, y0, y1 = along.min() - ends, along.max() + ends, off.min() - side, off.max() + side
    return p + x0 * u + y0 * v, u, v, x1 - x0, y1 - y0, min(DPI / IN, LONGEST_PX / max(x1 - x0, y1 - y0))


def picture(page, pts: np.ndarray):
    """The page along a line, level. Returns the picture, its corners in page points, the turn in degrees and its dpi."""
    import cv2
    import pymupdf

    from bsgx.raster import pixmap

    origin, u, v, wide, high, k = frame_of(pts)
    corners = np.array([origin + x * u + y * v for x, y in ((0, 0), (wide, 0), (wide, high), (0, high))])
    clip = pymupdf.Rect(*(corners.min(axis=0) - 2), *(corners.max(axis=0) + 2)) & page.rect
    if clip.is_empty:
        return None
    px = pixmap(page, matrix=pymupdf.Matrix(k, k), clip=clip, alpha=False)
    img = np.frombuffer(px.samples, np.uint8).reshape(px.height, px.width, px.n)[:, :, :3]
    # from a pixel of the picture to one of the page as drawn
    M = np.array([[u[0], v[0], origin[0] * k - px.x], [u[1], v[1], origin[1] * k - px.y]])
    size = (round(wide * k), round(high * k))
    out = cv2.warpAffine(img, M, size, flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_CONSTANT, borderValue=(255, 255, 255))
    return out, corners, math.degrees(math.atan2(u[1], u[0])), k * IN


def one_map(job: tuple) -> list[str]:
    """The sections of one map."""
    import pymupdf
    from PIL import Image

    from bsgx.georef import PageToLonLat, to_nad83
    from bsgx.reviewui import _georef_of, _georeference, _has_georeference, plates_of

    pymupdf.TOOLS.mupdf_display_errors(False)
    out, ngmdb_id, records, sections = job
    said, recs = [], {}
    for path in records:
        rec = json.loads(Path(path).read_text())
        if isinstance(rec, dict) and rec.get("section"):
            recs[path] = rec
    plates = None
    for uid, path, released, own in sections:
        try:
            # its own first: a person's placement of the map is of one of its plates, and a section on that has it as its own
            geo = _georef_of(recs[path]) if _has_georeference(recs[path]) else _georeference(recs[path], recs)
            if not geo:
                said.append(f"{uid}: nothing places its plate")
                continue
            if (recs[path].get("trace") or {}).get("method", "").startswith("folio_ruled"):
                said.append(f"{uid}: its line is ruled on a sheet of sections, not on a map")
                continue
            line = json.loads(Path(released).read_text())["Line"]["coordinates"]
            by = moved_since(recs[path], geo, own or line)
            if own and not holds(geo, line, by):        # a person drew it on another sheet of the map
                others = {g["plate"]: g for r in recs.values() if _has_georeference(r) for g in [_georef_of(r)]}
                geo, by = next((g for g in others.values() if g["plate"] != geo["plate"] and holds(g, line)), None), (0.0, 0.0)
                if not geo:
                    said.append(f"{uid}: a person moved its line, and it is on no plate that is placed")
                    continue
            plates = plates or {p.name: p for p in plates_of(ngmdb_id)}
            plate = plates.get(geo["plate"])
            if plate is None:
                said.append(f"{uid}: its plate {geo['plate']} is not there")
                continue
            made = picture(plate.page, on_page([[a - by[0], b - by[1]] for a, b in line], geo))
            if made is None:
                said.append(f"{uid}: its line is off its plate")
                continue
            img, corners, turn, dpi = made
            lon, lat = PageToLonLat(geo["corners_pt"], geo["bounds"], geo.get("corners_lonlat"))(*corners.T)
            lon, lat, _ = to_nad83(lon, lat, geo["epsg"])
            name = uid.replace(":", "-")
            part = out / f"{name}.part"
            Image.fromarray(img).save(part, "WEBP", quality=QUALITY, method=4)
            part.replace(out / f"{name}.webp")
            (out / f"{name}.json").write_text(json.dumps({
                "uid": uid, "width": img.shape[1], "height": img.shape[0], "turned": round(turn, 2), "dpi": round(dpi, 1),
                "corners": [[round(float(a + by[0]), 7), round(float(b + by[1]), 7)] for a, b in zip(lon, lat)]}) + "\n")
        except Exception as e:  # noqa: BLE001 - the others are still made
            said.append(f"{uid}: FAILED, {type(e).__name__}: {e}")
    return said


def main() -> None:
    from beside_release import metres, of_a_person
    from bsgx.config import HOME
    from bsgx.publish import _line_lonlat

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("uids", nargs="*")
    ap.add_argument("--release", type=Path, default=HOME / "release")
    ap.add_argument("--records", type=Path, default=HOME / "out")
    ap.add_argument("--workers", type=int, default=3, help="maps at once, 1 to 3 GB each")
    ap.add_argument("--redo", action="store_true")
    a = ap.parse_args()
    version = re.search(r"\d+\.\d+\.\d+", json.loads((a.release / "manifest.json").read_text())["SoftwareVersion"])[0]
    out = HOME / "beside" / version / "map"
    out.mkdir(parents=True, exist_ok=True)
    jobs, said, had = defaultdict(list), [], 0
    for f in json.loads((a.release / "catalog.geojson").read_text())["features"]:
        p = f["properties"]
        uid = p["SectionUID"]
        if not p["LicenseVerified"] or (a.uids and uid not in a.uids):
            continue
        if not a.redo and (out / f"{uid.replace(':', '-')}.json").exists():
            had += 1
            continue
        released = a.release / p["Record"]
        r = json.loads(released.read_text())
        ngmdb_id = int(uid.split(":")[1])
        path = a.records / str(ngmdb_id) / r["Provenance"]["SheetSHA256"][:16] / f"{r['Label'].split('–')[0]}.json"
        if not path.exists():
            said.append(f"{uid}: no record")
            continue
        rec = json.loads(path.read_text())
        line, now = r["Line"]["coordinates"], _line_lonlat(rec) if rec.get("trace") else None
        off = max(metres(line[0], now[0]), metres(line[-1], now[-1])) if now else math.inf
        moved = of_a_person(r) and now is not None and off > 1
        if off > LINE_OFF_M and not moved:
            said.append(f"{uid}: its line has moved {off:.0f} m since the release")
            continue
        jobs[ngmdb_id].append((uid, str(path), str(released), now if moved else None))
    began, done, count = time.time(), 0, sum(map(len, jobs.values()))
    print(f"{count} pictures of {len(jobs)} maps, into {out} ({had} there already)", flush=True)
    todo = [(out, i, sorted(str(p) for p in (a.records / str(i)).glob("*/*.json")), v) for i, v in jobs.items()]
    with get_context("spawn").Pool(a.workers, maxtasksperchild=6) as pool:
        for n, (job, got) in enumerate(zip(todo, pool.imap(one_map, todo)), 1):
            done += len(job[3])
            for line in got:
                print(line, flush=True)
            if n % 50 == 0:
                print(f"[{done}/{count}, {(time.time() - began) / 60:.1f} min]", flush=True)
    print("\n".join(said))
    print(f"DONE: {len(list(out.glob('*.webp')))} of {version} made, {sum(p.stat().st_size for p in out.glob('*.webp')) / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
