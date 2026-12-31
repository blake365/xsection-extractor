"""Pictures of a release's sections with more of the sheet around each: 1 in past its ends, 2 in under its base. For the
review page, where a person sets where a drawing ends and has to see past what was read; the API serves them beside a
release (`/v1/sections/{id}/around`), and they are no part of it.

    uv run python tools/pictures_around.py                       every section of ~/bsg-cross/release
    uv run python tools/pictures_around.py ngmdb:10011:D ...     these
    uv run python tools/pictures_around.py --records DIR         by the records in DIR, for a release older than those in out/

Each is ~/bsg-cross/beside/<version>/around/<file id>.webp, with a .json beside it that says its size and its edges in the section
frame (SPEC.md §7: meters along, meters above the datum). That is the release's frame, so each is held against the
release's own picture: one that doesn't show the same drawing in the same place, because its record has changed since, is
left out and named. One made already is kept (--redo makes it again)."""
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
DPI = 150                       # the release's own pictures' (publish.IMAGE_DPI)
ENDS_IN, UNDER_IN = 1.0, 2.0
OVER_IN = 0.6                   # above the highest place of the land surface, where the frame has less
WEBP_MOST = 16000               # WebP holds 16,383 pixels a side
SAME, SAME_LEAST = 0.93, 0.6    # as alike as this (r of their grays) and it is the release's picture inside ours (`same`)


def shown(page, rec: dict) -> tuple:
    """What of the page the release's picture shows: the frame, as far as the page goes (`publish._axis_frame`)."""
    import pymupdf

    return tuple(pymupdf.Rect(rec["section"]["frame_pt"]) & page.rect)


def framed(page, rec: dict, extent: dict):
    """A section in a frame: the page around it. Returns the picture and its edges in points."""
    import pymupdf
    from PIL import Image

    from bsgx.raster import pixmap

    f = shown(page, rec)
    top = f[1]
    heights = [v for v in rec["profile"]["section_ft"] if v is not None]
    if heights:
        per_pt = (extent["yMax"] - extent["yMin"]) / (f[3] - f[1])
        top = min(top, f[1] + (extent["yMax"] - max(heights) * 0.3048) / per_pt - OVER_IN * IN)
    clip = pymupdf.Rect(f[0] - ENDS_IN * IN, top, f[2] + ENDS_IN * IN, f[3] + UNDER_IN * IN) & page.rect
    px = pixmap(page, dpi=DPI, clip=clip)
    k = DPI / IN
    return Image.frombytes("RGB", (px.width, px.height), px.samples), (px.x / k, px.y / k, (px.x + px.width) / k, (px.y + px.height) / k)


def strip(img: np.ndarray, rec: dict):
    """A folio strip straightened as `folio.rectify` does it, and on past its ends and its base. Returns the picture, and
    its edges as shares of the strip's length and depth."""
    import cv2
    from PIL import Image

    s, k = rec["section"], DPI / IN
    p0, p1 = (np.array(p, dtype=float) for p in s["trace_pt"])
    q0, q1 = (np.array(p, dtype=float) for p in s.get("base_pt") or s["sealevel_pt"])
    cols, rows = (max(2, int(round(np.linalg.norm(v) * k))) for v in (p1 - p0, q0 - p0))
    ends, over, under = int(ENDS_IN * DPI), int(OVER_IN * DPI), int(UNDER_IN * DPI)
    t = (np.arange(-ends, cols + ends) / (cols - 1))[None, :, None]
    f = (np.arange(-over, rows + under) / (rows - 1))[:, None, None]
    xy = ((1 - f) * (p0 + t * (p1 - p0)) + f * (q0 + t * (q1 - q0))) * k
    out = cv2.remap(img, xy[..., 0].astype(np.float32), xy[..., 1].astype(np.float32), cv2.INTER_LINEAR,
                    borderMode=cv2.BORDER_CONSTANT, borderValue=(255, 255, 255))
    return Image.fromarray(out), (-ends / cols, -over / rows, 1 + ends / cols, 1 + under / rows)


def same(im, box: tuple, own: Path) -> bool:
    """Whether what lies in `box` of the wide picture is the release's own: as large, and alike there. Two renders of a scan
    in thin lines can be less alike than that; then no shift may make them more so. Both begin on a whole pixel of the
    page."""
    from PIL import Image

    with Image.open(own) as o:
        width, height = o.size
        if abs(box[2] - box[0] - width) > 3 + 0.004 * width or abs(box[3] - box[1] - height) > 3 + 0.004 * height:
            return False
        size = (min(500, width), max(12, round(height * min(500, width) / width)))
        b = np.asarray(o.convert("RGB").resize(size, Image.BOX).convert("L"), float).ravel()
    x, y = math.floor(box[0] + 0.001), math.floor(box[1] + 0.001)

    def alike(dx: int, dy: int) -> float:
        at = (max(0, x + dx), max(0, y + dy), min(im.width, x + dx + width), min(im.height, y + dy + height))
        a = np.asarray(im.resize(size, Image.BOX, box=at).convert("L"), float).ravel()
        return 1.0 if np.abs(a - b).mean() < 1.5 else float(np.corrcoef(a, b)[0, 1])

    here = alike(0, 0)
    return here >= SAME or (here >= SAME_LEAST and here > 0.05 + max(alike(dx, dy) for d in (5, 14) for dx, dy in ((d, 0), (-d, 0), (0, d), (0, -d))))


def sheet(job: tuple) -> list[str]:
    """The sections of one sheet page."""
    import sqlite3

    from PIL import Image

    from bsgx.config import DB_PATH
    from bsgx.publish import _page
    from bsgx.raster import render

    out, on_page, sections = job
    said, whole = [], {}
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    for uid, path, extent, own in sections:
        try:
            rec = json.loads(Path(path).read_text())
            if rec["page"] != on_page:
                said.append(f"{uid}: left out, its record is of another page of the sheet")
                continue
            s, name = rec["section"], uid.replace(":", "-")
            page = _page(conn, rec)
            if "sealevel_pt" in s:
                key = (rec.get("plate", {}).get("page_scale"), rec.get("plate", {}).get("rotation"))
                if key not in whole:
                    whole[key] = render(page, DPI)
                im, (x0, y0, x1, y1) = strip(whole[key], rec)
                f = (0.0, 0.0, 1.0, 1.0)
            else:
                f = shown(page, rec)
                im, (x0, y0, x1, y1) = framed(page, rec, extent)
            box = ((f[0] - x0) / (x1 - x0) * im.width, (f[1] - y0) / (y1 - y0) * im.height,
                   (f[2] - x0) / (x1 - x0) * im.width, (f[3] - y0) / (y1 - y0) * im.height)
            box = (max(0, box[0]), max(0, box[1]), min(im.width, box[2]), min(im.height, box[3]))
            if not same(im, box, Path(own)):
                said.append(f"{uid}: left out, its record no longer gives the release's picture")
                continue
            along = lambda x: extent["xMin"] + (x - f[0]) / (f[2] - f[0]) * (extent["xMax"] - extent["xMin"])
            above = lambda y: extent["yMax"] - (y - f[1]) / (f[3] - f[1]) * (extent["yMax"] - extent["yMin"])
            if max(im.size) > WEBP_MOST:
                by = WEBP_MOST / max(im.size)
                im = im.resize((round(im.width * by), round(im.height * by)), Image.LANCZOS)
            part = out / f"{name}.part"
            im.save(part, "WEBP", quality=85, method=4)
            part.replace(out / f"{name}.webp")
            (out / f"{name}.json").write_text(json.dumps({
                "uid": uid, "width": im.width, "height": im.height,
                "extent": {"x_min": round(along(x0), 1), "x_max": round(along(x1), 1), "y_min": round(above(y1), 1),
                           "y_max": round(above(y0), 1)}}) + "\n")
        except Exception as e:  # noqa: BLE001 - the others are still made
            said.append(f"{uid}: FAILED, {type(e).__name__}: {e}")
    return said


def main() -> None:
    from bsgx.config import HOME

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("uids", nargs="*")
    ap.add_argument("--release", type=Path, default=HOME / "release")
    ap.add_argument("--records", type=Path, default=HOME / "out")
    ap.add_argument("--workers", type=int, default=2, help="sheets at once, 1 to 2 GB each")
    ap.add_argument("--redo", action="store_true")
    a = ap.parse_args()
    version = re.search(r"\d+\.\d+\.\d+", json.loads((a.release / "manifest.json").read_text())["SoftwareVersion"])[0]
    out = HOME / "beside" / version / "around"
    out.mkdir(parents=True, exist_ok=True)
    wanted = {}
    for f in json.loads((a.release / "catalog.geojson").read_text())["features"]:
        p = f["properties"]
        if not p["LicenseVerified"] or (a.uids and p["SectionUID"] not in a.uids):
            continue
        if a.redo or not (out / f"{p['SectionUID'].replace(':', '-')}.json").exists():
            wanted[p["SectionUID"]] = a.release / p["Record"]
    jobs, found, said = defaultdict(list), set(), []
    for uid, released in sorted(wanted.items()):
        r = json.loads(released.read_text())
        sha, page = r["Provenance"]["SheetSHA256"], r["Provenance"]["SheetPage"]
        # by its sheet and letter: two sections of a map can have one letter, and the id then has more to it
        path = a.records / uid.split(":")[1] / sha[:16] / f"{r['Label'].split('–')[0]}.json"
        if not path.exists():
            said.append(f"{uid}: no record")
            continue
        found.add(uid)
        jobs[sha, page].append((uid, str(path), r["Image"]["extent"], str(released.parents[1] / r["Image"]["file"])))
    began, done = time.time(), 0
    print(f"{len(found)} pictures from {len(jobs)} sheet pages, into {out}", flush=True)
    # (a new process every few sheets, for the memory; concurrent.futures stopped for good when its first ones were done)
    with get_context("spawn").Pool(a.workers, maxtasksperchild=8) as pool:
        for n, (job, got) in enumerate(zip(jobs.values(), pool.imap(sheet, [(out, page, v) for (_, page), v in jobs.items()])), 1):
            done += len(job)
            for line in got:
                print(line, flush=True)
            if n % 50 == 0:
                print(f"[{done}/{len(found)}, {(time.time() - began) / 60:.1f} min]", flush=True)
    print("\n".join(said))
    print(f"DONE: {len(list(out.glob('*.webp')))} of {version} made, {sum(p.stat().st_size for p in out.glob('*.webp')) / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
