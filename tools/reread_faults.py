"""Read maps' scanned sections' faults again and put them in their records, leaving placement, polygons, names and grades as
they are. For a change to how faults are read off scans and strips, where a check would redo everything else too (first
used 2026-12-29 over 564 maps; a born-digital section's faults are the plate's own strokes and need a check).

    uv run python tools/reread_faults.py ID ...             writes the records
    uv run python tools/reread_faults.py --try DIR ID ...   writes what it would to DIR, and says how that differs

A section's drawing is rendered from its record as `check` renders it, its polygons are laid back on it
(`reviewui.to_drawing`), and `lines.vision_faults` and `lines.contacts_and_faults` are run as `check` runs them. Only
the fault lines and the contacts (which a fault takes its share of) are replaced, and the record says which code read them
(`faults_reread`). Against a full check of the same maps with the same code, the lines came out the same. The database and
the check's plot are not touched. A section with a reviewer's own lines is left alone. Exit 75: the vision model's usage
limit; 76: some questions went unanswered, run it again."""
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pymupdf
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bsgx import lines, vision  # noqa: E402
from bsgx.check import _faults_on_legend, _folio_legend, _line_records, map_bounds  # noqa: E402
from bsgx.db import connect  # noqa: E402
from bsgx.folio import _sea_row, rectify  # noqa: E402
from bsgx.raster import render  # noqa: E402
from bsgx.reviewui import _lift, _strip_mirrored, plate_of_record, plates_of, to_drawing  # noqa: E402
from bsgx.software import software_version  # noqa: E402

FT = 0.3048
KEPT = ("topographic profile", "cross section boundary")     # lines a fault has no say in


def said(*a):
    print(*a, flush=True)


def polygons(rec: dict, at) -> list:
    """The record's polygons at `at(d, z)`, as their exteriors stand. Cutting one round those it holds was tried and added
    contacts that `check` doesn't make (2454: 89 km to 103); as they stand, the contacts come out as `check`'s."""
    out = [Polygon(np.c_[at(*np.array(p["exterior"], float).T)]) for p in rec["polygons"] if len(p["exterior"]) >= 3]
    out = [p if p.is_valid else p.buffer(0) for p in out]
    return [g for p in out for g in getattr(p, "geoms", [p]) if g.geom_type == "Polygon" and not g.is_empty]


def framed(rec: dict, pl):
    """(faults found, line records) for a section read off a scan as check reads it."""
    s = rec["section"]
    drawn_at, space = to_drawing(rec)
    assert space == "page"
    polys = polygons(rec, drawn_at)
    if not polys:
        return None
    frame = pymupdf.Rect(s["frame_pt"])
    dpi = 300
    img = render(pl.page, dpi, clip=frame)
    k = dpi / 72.0
    at = np.array([p for g in polys for p in g.exterior.coords])
    rock = tuple((np.r_[at.min(axis=0), at.max(axis=0)] - [frame.x0, frame.y0] * 2) * k + [-60, -60, 60, 60])
    faults = lines.vision_faults(img, dpi, lambda x, y: (frame.x0 + x / k, frame.y0 + y / k), vision.READER, rock=rock)
    cf = lines.contacts_and_faults(polys, None, faults, 2.5, distinguished=False)

    # to_drawing run backwards: two points along and two up say what it is
    length = rec["trace"]["length_m"]
    x0, _ = drawn_at(0.0, 0.0)
    x1, _ = drawn_at(length, 0.0)
    ya0, yb0 = drawn_at(0.0, 0.0)[1], drawn_at(length, 0.0)[1]
    per_ft = drawn_at(0.0, 1000.0)[1] - ya0

    def back(x, y):
        t = (np.asarray(x, float) - x0) / (x1 - x0)
        return t * length, (np.asarray(y, float) - (ya0 + t * (yb0 - ya0))) / per_ft * 1000.0

    return faults, _line_records(cf, back)


def strip(rec: dict, pl):
    """The same for a folio strip."""
    s, scale = rec["section"], rec["map"]["scale"]
    length = rec["trace"]["length_m"]
    vs, shift = _lift(rec)
    dpi = 300
    mirror = _strip_mirrored(s)
    img = rectify(pl.page, s, dpi, mirror=mirror)
    hv, wv = img.shape[:2]
    sea = _sea_row(s, hv)
    heights = s.get("height_scale") or scale

    def to_m(x, y):
        t = x / (wv - 1)
        return ((1 - t) if mirror else t) * length, ((sea - y) / dpi * heights / 12.0 * vs + shift) * FT

    polys = polygons(rec, lambda d, z: (d, z * FT))
    if not polys:
        return None
    faults = lines.vision_faults(img, dpi, to_m, vision.READER, rock=(0, 0, wv, hv))
    cf = lines.contacts_and_faults(polys, None, faults, 0.015 * scale * 0.0254, distinguished=False)
    return faults, _line_records(cf, lambda x, y: (np.asarray(x), np.asarray(y) / FT))


def apart(old: list, new: list, kind: str, scale: int) -> tuple[float, float, float, float]:
    """Length of `kind` lines in each, in meters, and the share of each that lies on the other (within 1 mm of the map)."""
    def whole(v):
        got = [LineString([(d, z * FT) for d, z in l["coordinates"]]) for l in v
               if l["Type"].startswith(kind) and len(l["coordinates"]) > 1]
        return unary_union(got) if got else LineString()
    a, b = whole(old), whole(new)
    tol = 0.001 * scale
    on = lambda x, y: x.intersection(y.buffer(tol)).length / x.length if x.length else 1.0
    return a.length, b.length, on(a, b), on(b, a)


def main() -> None:
    args = sys.argv[1:]
    trying = None
    if args[:1] == ["--try"]:
        trying, args = Path(args[1]), args[2:]
        trying.mkdir(parents=True, exist_ok=True)
    short = 0
    for i in (int(a) for a in args):
        began = time.time()
        with connect() as conn:
            m = conn.execute("SELECT * FROM maps WHERE ngmdb_id = ?", (i,)).fetchone()
            paths = [p for p, in conn.execute("SELECT record_path FROM sections WHERE ngmdb_id = ? ORDER BY sha256, label", (i,))]
        records = [(Path(p), json.loads(Path(p).read_text())) for p in paths]
        records = [(p, r) for p, r in records if r.get("polygons") and (r.get("trace") or {}).get("length_m")]
        gate = {}

        def asked(rec, is_strip):
            if any(str(l.get("TypeAssignment", "")).startswith("vision") for l in rec.get("contacts_and_faults") or []):
                return True     # it was asked before
            if is_strip not in gate:
                if is_strip:
                    bounds, _ = map_bounds(m, log=lambda *a: None)
                    gate[is_strip] = _folio_legend(plates_of(i), bounds, m["scale"], lambda *a: None)[1]
                else:
                    gate[is_strip] = _faults_on_legend(plates_of(i), {})
            return gate[is_strip]

        done = failed = before = after = 0
        for path, rec in records:
            s = rec["section"]
            name = f"{rec['label']} {rec['sheet_sha256'][:4]}"
            is_strip = s.get("surface_method") == "folio_strip"
            if not is_strip and ((rec.get("plate") or {}).get("kind") == "vector"
                                 or not str(s.get("surface_method", "")).startswith("pixels")):
                continue        # faults there are the plate's own strokes
            if "reviewer_shapes" in rec:
                said(f"{i} {name}: has a reviewer's lines, left alone")
                continue
            try:
                if not asked(rec, is_strip):
                    continue
                pl = plate_of_record(rec)
                if pl is None:
                    raise ValueError("its plate is not among the map's")
                was, now = (rec.get("plate") or {}).get("page_scale"), pl.prof.get("page_scale")
                if was != now:
                    raise ValueError(f"its plate was laid at {was}, loads at {now}")
                lost, unread = vision.failed_calls, vision.not_cached
                got = (strip if is_strip else framed)(rec, pl)
                if got is None:
                    continue
                if vision.failed_calls > lost or vision.not_cached > unread:
                    said(f"{i} {name}: a question went unanswered, left alone")
                    short += 1
                    continue
            except vision.UsageLimit as e:
                said(f"vision usage limit: {e}")
                raise SystemExit(75)
            except Exception as e:  # noqa: BLE001 - one section's record stays as it was
                said(f"{i} {name}: FAILED, left alone: {type(e).__name__}: {e}")
                failed += 1
                continue
            old = rec.get("contacts_and_faults") or []
            new = [l for l in old if l["Type"] in KEPT] + [l for l in got[1] if l["Type"] not in KEPT]
            count = lambda v: sum("fault" == l["Type"] for l in v)
            before, after, done = before + count(old), after + count(new), done + 1
            if trying:
                (trying / f"{i}_{rec['sheet_sha256'][:4]}_{rec['label']}.json").write_text(json.dumps(new))
                f, c = apart(old, new, "fault", m["scale"]), apart(old, new, "contact", m["scale"])
                said(f"{i} {name}: faults {count(old)} -> {count(new)}, {f[0]:.0f} -> {f[1]:.0f} m, on each other "
                     f"{f[2]:.3f} {f[3]:.3f}; contacts {c[0]:.0f} -> {c[1]:.0f} m, {c[2]:.3f} {c[3]:.3f}")
                continue
            rec["contacts_and_faults"] = new
            rec["faults_reread"] = software_version()
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(rec, indent=1))
            os.replace(tmp, path)
        said(f"DONE {i}: {done} section(s), fault lines {before} -> {after}, {failed} failed, {time.time() - began:.0f} s")
    if short:
        raise SystemExit(76)     # some questions went unanswered: ask again


if __name__ == "__main__":
    main()
