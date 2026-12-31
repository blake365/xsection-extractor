"""Pictures of the whole plates of a release's maps, for the review page: a person names a unit by the printed legend and judges
a line by the printed map. The API serves them (`/v1/maps/{id}/plates`), and they are no part of the release.

    uv run python tools/plate_pictures.py                    every map of ~/bsg-cross/release
    uv run python tools/plate_pictures.py ngmdb-109163 ...   these
    uv run python tools/plate_pictures.py --missing          the maps with nothing here yet, after tools/beside_before.py
    uv run python tools/plate_pictures.py --boxes            only what is where on them, no pictures

A plate is ~/bsg-cross/beside/plates/<plate id>/: `whole.webp`, small, and `<column>-<row>.webp`, pieces of it PIECE pixels a side
at DPI. A plate is the same in every release, so one made already is kept (--redo makes it again). What of a map is on them is
~/bsg-cross/beside/<version>/plates/<map id>.json, in pixels at DPI: where the legend is, and each section's drawing and line.

The plates taken are those a released section is drawn on or has its line on, and the one that lists the most units. The legend is
found by its units' names, in the plate's text or in the words OCR read off it when the map was checked: a name printed in
full is hardly anywhere else on a sheet. Some maps' legends aren't found so, and the page then shows the plate."""
import argparse
import hashlib
import json
import re
import sys
import time
import unicodedata
from collections import defaultdict
from multiprocessing import get_context
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

IN = 72.0
DPI, PIECE, WHOLE = 150, 2500, 1600     # a unit's symbol in 6-point type is 12 pixels high at 150
QUALITY = 60
NEAR_IN = 1.2           # names printed nearer each other than this are of one list
LEAST = 3               # names in a list
AROUND_IN = (1.1, 0.5, 2.0, 0.5)        # left (its boxes), above, right (the rest of the text) and below of the names


def norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", text).lower())


def words_of(plate) -> list[tuple]:
    """A page's words with their boxes, in the order they are printed: of its text, or as OCR read them when it was checked
    (none is read here)."""
    from bsgx.config import CACHE_DIR

    words = [tuple(w[:5]) for w in plate.page.get_text("words")]
    if len(words) > 200 and plate.prof.get("text_layer") == "native":
        return words
    dpi = min(700, int(round(300 / plate.scale))) if plate.scale < 0.9 else 300        # as `check.Plate.add_ocr` asks for them
    key = hashlib.sha1(f"{plate.sha}:{(plate.orig_page or plate.page).number}:{dpi}:tsv2".encode()).hexdigest()[:20]
    if (CACHE_DIR / "ocr" / f"{key}.json").exists():
        plate.add_ocr()
    return [tuple(w[:5]) for w in plate.words or []] or words


def lists(words: list[tuple], names: list[str]) -> list[tuple[int, tuple]]:
    """Where units are listed on a page: how many of them, and the box of the list, the longest first."""
    at = defaultdict(list)
    for w in words:
        if t := norm(w[4]):
            at[t].append(w[:4])
    at = {t: np.array(b, float) for t, b in at.items()}
    found = []          # (which unit, box)
    for n, name in enumerate(names):
        want = [t for t in map(norm, re.split(r"[\s\-–—/,()]+", name)) if t and t not in ("of", "the", "and", "in", "or", "with")][:4]
        if not want or want[0] not in at or (len(want) == 1 and len(want[0]) < 6):
            continue
        for b in at[want[0]]:
            high = max(4.0, b[3] - b[1])
            boxes = [b]
            for t in want[1:]:      # after it on its line, or on the next one or two: words read off a scan are in no order
                c = at.get(t)
                if c is None:
                    continue
                dx, dy = c[:, 0] - b[0], c[:, 1] - b[1]
                same = (np.abs(dy) < 0.6 * high) & (dx > 0) & (dx < 4 * IN)
                under = (dy >= 0.6 * high) & (dy < 3.2 * high) & (np.abs(dx) < 2.5 * IN)
                k = np.flatnonzero(same | under)
                if len(k):
                    boxes.append(c[k[np.argmin(np.abs(dx[k]) + 3 * np.abs(dy[k]))]])
            if len(boxes) >= min(len(want), 2):
                q = np.array(boxes)
                found.append((n, (q[:, 0].min(), q[:, 1].min(), q[:, 2].max(), q[:, 3].max())))
    # names near one another are a list
    of = list(range(len(found)))

    def root(i: int) -> int:
        while of[i] != i:
            of[i] = of[of[i]]
            i = of[i]
        return i
    B = np.array([b for _, b in found]) if found else np.zeros((0, 4))
    for i in range(len(found)):
        dx = np.maximum(0, np.maximum(B[:, 0] - B[i, 2], B[i, 0] - B[:, 2]))
        dy = np.maximum(0, np.maximum(B[:, 1] - B[i, 3], B[i, 1] - B[:, 3]))
        for j in np.flatnonzero((dx < NEAR_IN * IN) & (dy < 2 * NEAR_IN * IN)):
            of[root(int(j))] = root(i)
    groups = defaultdict(list)
    for i in range(len(found)):
        groups[root(i)].append(i)
    out = []
    for g in groups.values():
        units = len({found[i][0] for i in g})
        if units >= min(LEAST, max(2, len(names))):
            b = B[g]
            out.append((units, (b[:, 0].min(), b[:, 1].min(), b[:, 2].max(), b[:, 3].max())))
    return sorted(out, key=lambda x: -x[0])


def on_sheet(pts, page, turn: int) -> np.ndarray:
    """Points of a plate's turned copy as points of the plate (`check.rotated_plate`)."""
    p = np.array(pts, float).reshape(-1, 2)
    if turn == 90:
        return np.stack([page.rect.width - p[:, 1], p[:, 0]], axis=1)
    if turn == 270:
        return np.stack([p[:, 1], page.rect.height - p[:, 0]], axis=1)
    return p


def pictures(page, folder: Path) -> None:
    """A plate's pictures, made beside the folder and put in its place when all are there."""
    import pymupdf
    from PIL import Image

    from bsgx.raster import pixmap

    part = folder.with_name(folder.name + ".part")
    part.mkdir(parents=True, exist_ok=True)
    k = DPI / IN
    box = page.rect
    W, H = round(box.width * k), round(box.height * k)
    small = Image.new("RGB", (round(W * WHOLE / max(W, H)), round(H * WHOLE / max(W, H))), "white")
    z = small.width / W
    # drawn a column at a time: some pages hold images too large to be drawn whole
    for x in range(0, W, PIECE):
        clip = pymupdf.Rect(box.x0 + x / k, box.y0, min(box.x1, box.x0 + (x + PIECE) / k), box.y1)
        px = pixmap(page, matrix=pymupdf.Matrix(k, k), clip=clip, alpha=False)
        im = Image.frombuffer("RGB", (px.width, px.height), px.samples, "raw", "RGB", 0, 1)
        im = im.crop((0, 0, min(PIECE, W - x), H))
        for y in range(0, H, PIECE):
            im.crop((0, y, im.width, min(y + PIECE, H))).save(part / f"{x // PIECE}-{y // PIECE}.webp", "WEBP", quality=QUALITY, method=3)
        small.paste(im.resize((max(1, round(im.width * z)), small.height), Image.LANCZOS), (round(x * z), 0))
    small.save(part / "whole.webp", "WEBP", quality=QUALITY, method=4)
    (part / "size.json").write_text(json.dumps([W, H]))
    if folder.exists():
        for f in folder.iterdir():
            f.unlink()
        folder.rmdir()
    part.rename(folder)


def one_map(job: tuple) -> list[str]:
    import pymupdf

    from bsgx.reviewui import plates_of

    pymupdf.TOOLS.mupdf_display_errors(False)
    beside, version, map_id, sections, boxes_only, redo = job
    said = []
    try:
        plates = plates_of(int(map_id.split("-")[1]))
        if not plates:
            return [f"{map_id}: no plate"]
        by_name = {p.name: p for p in plates}
        on = defaultdict(list)          # by plate: what of the sections is on it
        names: dict[str, None] = {}
        for uid, path in sections:
            rec = json.loads(Path(path).read_text())
            names |= {e["name"]: None for e in rec.get("legend") or [] if e.get("name") and len(e["name"]) < 120}
            s, t = rec["section"], rec.get("trace") or {}
            own = next((p for p in plates if p.sha == rec["sheet_sha256"] and p.number == rec["page"] and (p.member or "") == (rec.get("sheet_member") or "")), None)
            if own is None:
                said.append(f"{uid}: its plate is not there")
                continue
            if s.get("frame_pt"):
                f = s["frame_pt"]
                pts = on_sheet([[f[0], f[1]], [f[2], f[3]]], own.page, int((rec.get("plate") or {}).get("rotation") or 0))
            else:
                pts = np.array([*s["trace_pt"], *s["base_pt"]], float)
            on[own.name].append((uid, "drawing", [*pts.min(axis=0), *pts.max(axis=0)]))
            where = by_name.get(t.get("plate"))
            if where is not None and t.get("trace_pt") and not t["method"].startswith("folio_ruled"):
                on[where.name].append((uid, "line", t["trace_pt"]))
        legends = {p.name: lists(words_of(p), list(names)) for p in plates} if names else {}
        most = max((l[0][0] for l in legends.values() if l), default=0)
        used = [p for p in plates if p.name in on]
        if most and max((legends[p.name][0][0] for p in used if legends.get(p.name)), default=0) < 0.8 * most:
            used.append(next(p for p in plates if legends.get(p.name) and legends[p.name][0][0] == most))
        k = DPI / IN
        rows = []
        for p in used:
            pid = hashlib.sha1(f"{p.sha}:{p.member or ''}:{p.number}".encode()).hexdigest()[:16]
            folder = beside / "plates" / pid
            if not boxes_only and (redo or not (folder / "size.json").exists()):
                pictures(p.page, folder)
            W, H = json.loads((folder / "size.json").read_text()) if (folder / "size.json").exists() else (round(p.page.rect.width * k), round(p.page.rect.height * k))
            org = np.array([p.page.rect.x0, p.page.rect.y0])

            def px(pts) -> list:
                return [[round(float(a), 1), round(float(b), 1)] for a, b in (np.array(pts, float).reshape(-1, 2) - org) * k]

            def box(b) -> list:
                (x0, y0), (x1, y1) = px([[b[0], b[1]], [b[2], b[3]]])
                return [max(0, x0), max(0, y0), min(W, x1), min(H, y1)]
            a = AROUND_IN
            here = [(n, box((b[0] - a[0] * IN, b[1] - a[1] * IN, b[2] + a[2] * IN, b[3] + a[3] * IN))) for n, b in legends.get(p.name, []) if n >= max(LEAST, 0.25 * most)]
            of = defaultdict(dict)
            for uid, what, v in on[p.name]:
                of[uid][what] = box(v) if what == "drawing" else px(v)
            rows.append({"id": pid, "file": re.sub(r" p\d+$", "", p.name), "page": p.number + 1, "width": W, "height": H, "dpi": DPI, "piece": PIECE,
                         "legends": [{"units": n, "box": b} for n, b in here[:4]],
                         "sections": [{"uid": u} | v for u, v in sorted(of.items())]})
        # the plate that lists the units first
        rows.sort(key=lambda r: -max((g["units"] for g in r["legends"]), default=0))
        out = beside / version / "plates"
        out.mkdir(parents=True, exist_ok=True)
        (out / f"{map_id}.json").write_text(json.dumps({"map_id": map_id, "plates": rows}, ensure_ascii=False) + "\n")
        if not any(r["legends"] for r in rows):
            said.append(f"{map_id}: no legend found on its {len(rows)} plate(s), {len(names)} names")
    except Exception as e:  # noqa: BLE001 - the others are still made
        said.append(f"{map_id}: FAILED, {type(e).__name__}: {e}")
    return said


def main() -> None:
    from bsgx.config import HOME

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("maps", nargs="*")
    ap.add_argument("--release", type=Path, default=HOME / "release")
    ap.add_argument("--records", type=Path, default=HOME / "out")
    ap.add_argument("--beside", type=Path, default=HOME / "beside")
    ap.add_argument("--workers", type=int, default=5, help="maps at once, 1 to 3 GB each")
    ap.add_argument("--boxes", action="store_true", help="what is where on the plates, and no pictures")
    ap.add_argument("--missing", action="store_true", help="only maps that have nothing beside this release yet")
    ap.add_argument("--redo", action="store_true")
    a = ap.parse_args()
    version = re.search(r"\d+\.\d+\.\d+", json.loads((a.release / "manifest.json").read_text())["SoftwareVersion"])[0]
    jobs, said = defaultdict(list), []
    for f in json.loads((a.release / "catalog.geojson").read_text())["features"]:
        p = f["properties"]
        map_id = "-".join(p["SectionUID"].split(":")[:2])
        if not p["LicenseVerified"] or (a.maps and map_id not in a.maps):
            continue
        if a.missing and (a.beside / version / "plates" / f"{map_id}.json").exists():
            continue
        r = json.loads((a.release / p["Record"]).read_text())
        path = a.records / map_id.split("-")[1] / r["Provenance"]["SheetSHA256"][:16] / f"{r['Label'].split('–')[0]}.json"
        if path.exists():
            jobs[map_id].append((p["SectionUID"], str(path)))
        else:
            said.append(f"{p['SectionUID']}: no record")
    began = time.time()
    todo = [(a.beside, version, i, v, a.boxes, a.redo) for i, v in jobs.items()]
    print(f"{len(todo)} maps, {sum(map(len, jobs.values()))} sections, into {a.beside}", flush=True)
    with get_context("spawn").Pool(a.workers, maxtasksperchild=6) as pool:
        for n, got in enumerate(pool.imap_unordered(one_map, todo), 1):
            for line in got:
                print(line, flush=True)
            if n % 25 == 0:
                print(f"[{n}/{len(todo)}, {(time.time() - began) / 60:.1f} min]", flush=True)
    print("\n".join(said))
    made = [f for f in (a.beside / "plates").glob("*/*.webp")]
    print(f"DONE in {(time.time() - began) / 60:.1f} min: {len(list((a.beside / version / 'plates').glob('*.json')))} maps, "
          f"{len({f.parent for f in made})} plates, {len(made)} pictures, {sum(f.stat().st_size for f in made) / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
