"""What a person decided about a section: reviews/decisions.json.

The 3DEP check sorts sections into pass, review, fail and untraced, and that
is as far as a machine's word goes. A reviewer looks at one and does up to
three things:

- a verdict, `accept` or `reject`, with a note;
- a line: where the section runs on the ground, drawn on a map (NAD83
  longitude and latitude, from the drawing's left end to its right);
- a height: feet to add to every elevation (a sea level read wrong), and a
  factor on elevations about sea level (a vertical scale read wrong);
- names: points on the drawing, in page points, each saying which unit the
  rock there is, or that what is there is not rock (a label, a scale, a
  patch of paper taken for a unit). The polygon under a point takes its
  name, or is dropped. A point and not a polygon, because the polygons are
  made again on every run and the place on the page is not. A symbol typed
  as a keyboard gives it (`pCpu`) takes the legend's spelling (`pꞒpu`)
  unless it is kept as typed (`as_typed`).

The line, the height and the names are corrections. They are inputs to the pipeline:
`check` applies them every time it runs, so a corrected section stays
corrected when the code that reads it changes. The verdict is about what the
reviewer saw: it is kept with the numbers the section had then (`seen`), and
it stops counting when the section's line or fit has moved since (`stale`),
until someone looks again.

A decision belongs to a drawing, not a letter. Letters change between runs
(a section read as "?" one day and "C" the next), so an entry is matched by
map, sheet, page and where the drawing is on the page.

Beside those, and apart from them, a reviewer can give a verdict on the
section's geology: its unit polygons, their names and its lines (`geology` in
the entry). The 3DEP check says nothing about what is below the surface, so
a section whose line was accepted has had no one's word on its units until
this is given. It is kept with what the polygons were then (how many, how
much of their area is named, which units) and stops counting when those have
moved. It is not in the release yet.

The file is curated and version-controlled, like sources/sheets.json.
"""

import datetime
import json
import math
from pathlib import Path

from .config import REPO_ROOT

DECISIONS = REPO_ROOT / "reviews" / "decisions.json"
IN = 72.0
VERDICTS = ("accept", "reject")


def load(path: Path = DECISIONS) -> list[dict]:
    if not path.exists():
        return []
    return json.loads(path.read_text()).get("decisions", [])


def save(entries: list[dict], path: Path = DECISIONS) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    entries = sorted(entries, key=lambda e: (e["ngmdb_id"], e["sheet_sha256"], e["page"], e.get("label") or ""))
    path.write_text(json.dumps({"version": 1, "decisions": entries}, indent=1, ensure_ascii=False) + "\n")


def place(section: dict) -> dict:
    """Where a section's drawing is on its page: its frame, or for a folio
    strip (no frame; it lies along its own line) the ends of the strip."""
    if section.get("frame_pt"):
        return {"frame_pt": [round(float(v), 1) for v in section["frame_pt"]]}
    if section.get("trace_pt") and section.get("surface_method") == "folio_strip":
        return {"ends_pt": [[round(float(v), 1) for v in p] for p in (section["trace_pt"][0], section["trace_pt"][-1])]}
    return {}


def same_place(a: dict, b: dict) -> bool:
    if a.get("frame_pt") and b.get("frame_pt"):
        (ax0, ay0, ax1, ay1), (bx0, by0, bx1, by1) = a["frame_pt"], b["frame_pt"]
        w = min(ax1, bx1) - max(ax0, bx0)
        h = min(ay1, by1) - max(ay0, by0)
        if w <= 0 or h <= 0:
            return False
        smaller = min((ax1 - ax0) * (ay1 - ay0), (bx1 - bx0) * (by1 - by0))
        return w * h >= 0.5 * smaller
    if a.get("ends_pt") and b.get("ends_pt"):
        def apart(p, q):
            return math.hypot(p[0] - q[0], p[1] - q[1])
        (a0, a1), (b0, b1) = a["ends_pt"], b["ends_pt"]
        return max(apart(a0, b0), apart(a1, b1)) <= 0.3 * IN or max(apart(a0, b1), apart(a1, b0)) <= 0.3 * IN
    return False


def find(entries: list[dict], ngmdb_id: int, sha: str, page: int, where: dict, label: str | None = None,
         member: str | None = None) -> dict | None:
    """The entry for the drawing at `where` on a page of a sheet (and, in a
    sheet that is several files, which file). With nowhere to match on, the
    letter decides."""
    mine = [e for e in entries if e["ngmdb_id"] == ngmdb_id and e["sheet_sha256"] == sha and e["page"] == page
            and (e.get("sheet_member") or None) == (member or None)]
    for e in mine:
        if where and e.get("where") and same_place(e["where"], where):
            return e
    if not where and label:
        return next((e for e in mine if e.get("label") == label), None)
    return None


def find_for(entries: list[dict], rec: dict) -> dict | None:
    return find(entries, rec["ngmdb_id"], rec["sheet_sha256"], rec["page"], place(rec.get("section", {})),
                rec.get("label"), rec.get("sheet_member"))


def corrections(entry: dict | None) -> dict:
    """The corrections an entry carries, without the ones that change nothing."""
    c = (entry or {}).get("corrections") or {}
    out = {}
    if c.get("line_lonlat") and len(c["line_lonlat"]) >= 2:
        out["line_lonlat"] = [[float(a), float(b)] for a, b in c["line_lonlat"]]
    if c.get("shift_ft"):
        out["shift_ft"] = float(c["shift_ft"])
    if c.get("vertical_scale") and abs(float(c["vertical_scale"]) - 1.0) > 1e-6:
        out["vertical_scale"] = float(c["vertical_scale"])
    names = []
    for n in c.get("names") or []:
        at = n.get("at") or []
        if len(at) != 2:
            continue
        at = [round(float(at[0]), 1), round(float(at[1]), 1)]
        symbol = (n.get("symbol") or "").strip()
        if n.get("not_rock"):
            names.append({"at": at, "not_rock": True})
        elif symbol:
            # as_typed: the symbol stands as typed, not matched to the legend's spelling (units.typed_symbol)
            names.append({"at": at, "symbol": symbol} | ({"as_typed": True} if n.get("as_typed") else {}))
    if names:
        out["names"] = names
    return out


def name_polygons(geoms: list, attribution: list, names: list[dict], where=None) -> tuple[list, list[int], list[int]]:
    """A reviewer's names put on a section's polygons.

    `geoms` are the polygons and `attribution` what the pipeline made of each
    ({"symbol", "how"} or None). Each name is a point on the page; `where`
    takes it to the polygons' coordinates (None where they are page points
    already) and may return None for a point off the drawing. The polygon
    under a point is the smallest that holds it: a unit that surrounds
    another is traced round the outside and covers it. Returns the
    attribution with the names in it (`how` is `reviewer`), the indices of
    the polygons that are not rock, and the indices of the names that fell
    in no polygon."""
    from shapely.geometry import Point

    out, drop, missed = list(attribution), set(), []
    sound = [g if g.is_valid else g.buffer(0) for g in geoms]
    for i, n in enumerate(names):
        xy = where(*n["at"]) if where else n["at"]
        hit = None
        if xy is not None:
            pt = Point(float(xy[0]), float(xy[1]))
            for k, g in enumerate(sound):
                if not g.is_empty and g.contains(pt) and (hit is None or g.area < sound[hit].area):
                    hit = k
        if hit is None:
            missed.append(i)
        elif n.get("not_rock"):
            drop.add(hit)
        else:
            out[hit] = {"symbol": n["symbol"], "how": "reviewer"}
    return out, sorted(drop), missed


def fingerprint(rec: dict, line: list | None = None) -> dict:
    """The numbers a verdict was given on."""
    q = rec.get("qa", {})
    ends = line or (rec.get("trace") or {}).get("lonlat_nad83")
    return {
        "status": q.get("status"),
        "r": round(q["corr_at_best_offset"], 3) if "corr_at_best_offset" in q else None,
        "rmse_ft": round(q["rmse_at_best_offset_ft"], 1) if "rmse_at_best_offset_ft" in q else None,
        "offset_m": q.get("best_offset_m"),
        "bias_ft": round(q["bias_ft"], 1) if "bias_ft" in q else None,
        "ends": [[round(float(a), 5), round(float(b), 5)] for a, b in (ends[0], ends[-1])] if ends else None,
    }


def _metres(p, q) -> float:
    lat = math.radians((p[1] + q[1]) / 2)
    return math.hypot((p[0] - q[0]) * 111_320 * math.cos(lat), (p[1] - q[1]) * 110_540)


def stale(entry: dict, rec: dict) -> str | None:
    """Why an entry's verdict no longer describes the section, or None.

    The line may move a millimetre of map (50 m at least) and the RMSE by 15%
    (15 ft at least) before the verdict needs another look."""
    seen, now = entry.get("seen") or {}, fingerprint(rec)
    if not seen:
        return None
    if (seen.get("ends") is None) != (now["ends"] is None):
        return "it had no line when reviewed and has one now" if now["ends"] else "it had a line when reviewed and has none now"
    if seen.get("ends") and now["ends"]:
        scale = (rec.get("map") or {}).get("scale") or 24_000
        limit = max(50.0, 0.001 * scale)
        a, b = seen["ends"], now["ends"]
        moved = min(max(_metres(a[0], b[0]), _metres(a[1], b[1])), max(_metres(a[0], b[1]), _metres(a[1], b[0])))
        if moved > limit:
            return f"its line has moved {moved:.0f} m since it was reviewed"
    if seen.get("rmse_ft") is not None and now["rmse_ft"] is not None:
        if abs(now["rmse_ft"] - seen["rmse_ft"]) > max(15.0, 0.15 * seen["rmse_ft"]):
            return f"its RMSE was {seen['rmse_ft']:.0f} ft when reviewed and is {now['rmse_ft']:.0f} ft now"
    return None


def ring_area(ring: list) -> float:
    """Area of a closed ring of [x, y] (either winding)."""
    a = 0.0
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        a += x0 * y1 - x1 * y0
    return abs(a) / 2.0


def geology_fingerprint(rec: dict) -> dict:
    """What a section's polygons were when a geology verdict was given: how
    many, the share of their area with a unit, and the units.

    Areas are of the polygons as recorded, where a unit that surrounds
    another covers it (the release cuts those out), so the share is a little
    off the released one; it is for telling a change, and for sorting."""
    polys = rec.get("polygons") or []
    areas = [ring_area(p["exterior"]) if len(p.get("exterior") or []) >= 3 else 0.0 for p in polys]
    total = sum(areas)
    named = sum(a for a, p in zip(areas, polys) if p.get("symbol"))
    return {"polygons": len(polys), "named_share": round(named / total, 3) if total else None,
            "units": sorted({p["symbol"] for p in polys if p.get("symbol")})}


def geology_stale(entry: dict, rec: dict) -> str | None:
    """Why a geology verdict no longer describes the section's polygons, or
    None. The count may move by a tenth (two at least) and the named share by
    three points before it needs another look; any change of units does."""
    seen, now = (entry.get("geology") or {}).get("seen") or {}, geology_fingerprint(rec)
    if not seen:
        return None
    if seen.get("units") is not None and seen["units"] != now["units"]:
        gone, new = sorted(set(seen["units"]) - set(now["units"])), sorted(set(now["units"]) - set(seen["units"]))
        return "its units have changed since it was reviewed (" + "; ".join(
            ([f"no longer {', '.join(gone)}"] if gone else []) + ([f"new: {', '.join(new)}"] if new else [])) + ")"
    if seen.get("polygons") is not None and abs(now["polygons"] - seen["polygons"]) > max(2, 0.1 * seen["polygons"]):
        return f"it had {seen['polygons']} polygons when reviewed and has {now['polygons']} now"
    if seen.get("named_share") is not None and now["named_share"] is not None and \
            abs(now["named_share"] - seen["named_share"]) > 0.03:
        return (f"{100 * seen['named_share']:.0f}% of its area was named when reviewed and "
                f"{100 * now['named_share']:.0f}% is now")
    return None


def geology_standing(entry: dict | None, rec: dict) -> dict:
    """How a section's geology stands with its reviewer."""
    g = (entry or {}).get("geology") or {}
    why = geology_stale(entry, rec) if g.get("verdict") else None
    return {"verdict": g.get("verdict") if not why else None, "given": g.get("verdict"), "note": g.get("note", ""),
            "stale": why, "date": g.get("date")}


def standing(entries: list[dict], rec: dict) -> dict:
    """How a section stands with its reviewer: the verdict if it still holds,
    why not if it doesn't, the corrections in force, and the same for its
    geology."""
    e = find_for(entries, rec)
    if not e:
        return {"verdict": None, "note": "", "stale": None, "corrections": {}, "date": None,
                "geology": geology_standing(None, rec)}
    why = stale(e, rec) if e.get("verdict") else None
    return {"verdict": e.get("verdict") if not why else None, "given": e.get("verdict"), "note": e.get("note", ""),
            "stale": why, "corrections": corrections(e), "date": e.get("date"),
            "geology": geology_standing(e, rec)}


def decide(entries: list[dict], rec: dict, verdict: str | None, note: str, fixes: dict, seen: dict,
           geology: dict | None = None) -> dict:
    """Record a decision on a section's drawing, replacing any earlier one.
    `geology` is {"verdict", "note"} for its polygons, or None to keep what
    the entry had. An entry with no verdict, note or correction is removed."""
    if verdict not in VERDICTS + (None,):
        raise ValueError(f"verdict must be one of {VERDICTS} or None")
    old = find_for(entries, rec)
    geo = (old or {}).get("geology")
    if geology is not None:
        if geology.get("verdict") not in VERDICTS + (None,):
            raise ValueError(f"geology verdict must be one of {VERDICTS} or None")
        geo = {"verdict": geology.get("verdict"), "note": (geology.get("note") or "").strip(),
               "seen": geology_fingerprint(rec), "date": datetime.date.today().isoformat()}
        was = (old or {}).get("geology") or {}
        if (was.get("verdict"), was.get("note"), was.get("seen")) == (geo["verdict"], geo["note"], geo["seen"]):
            geo = was     # nothing about it changed: it keeps the day it was given
        if not geo["verdict"] and not geo["note"]:
            geo = None
    if old:
        entries.remove(old)
    entry = {
        "ngmdb_id": rec["ngmdb_id"], "sheet_sha256": rec["sheet_sha256"],
        "sheet_member": rec.get("sheet_member"), "page": rec["page"],
        "label": rec.get("label"), "series": (rec.get("map") or {}).get("series"),
        "where": place(rec.get("section", {})),
        "verdict": verdict, "note": (note or "").strip(),
        "corrections": corrections({"corrections": fixes}),
        "seen": seen, "date": datetime.date.today().isoformat(),
    }
    if geo:
        entry["geology"] = geo
    if entry["verdict"] or entry["note"] or entry["corrections"] or geo:
        entries.append(entry)
    return entry


def along(line: list, t) -> tuple:
    """Longitude and latitude at fractions `t` of a line's length."""
    import numpy as np
    from pyproj import Geod

    pts = np.asarray(line, dtype=float)
    _, _, d = Geod(ellps="GRS80").inv(pts[:-1, 0], pts[:-1, 1], pts[1:, 0], pts[1:, 1])
    cum = np.concatenate([[0.0], np.cumsum(d)])
    at = np.asarray(t, dtype=float) * cum[-1]
    return np.interp(at, cum, pts[:, 0]), np.interp(at, cum, pts[:, 1])
