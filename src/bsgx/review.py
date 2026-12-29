"""What a person decided about a section: reviews/<ngmdb_id>.json, a file a map.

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
- lines (`shapes`, framed sections): a contact or fault drawn where the
  extraction missed one (`cut`, a polyline), a line deleted (`delete`, a
  point on it), or a line said to be a fault or a contact (`retype`, a point
  and the type). In page points, like names, and applied the same way: a cut
  divides the polygons it crosses and a delete joins the two either side,
  before they are named (`edit_shapes`); the lines follow (`line_ops`).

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
moved. While it counts it takes the place of the geology's grade
(`geology.grade`), and with it of whether the section can pass.

A map's legend can be corrected too, once for all its sections (`maps` in
the file): a unit the legend as read lacks added, an entry corrected, one
that is not a unit (a map symbol read as one) dropped. Like the other
corrections it is an input: `check` applies it wherever it reads the map's
legend (`legend_with`). And a map can be placed on the ground by hand
(`placement`): points on one of its plates, each with where it is on a base
map; `check` georeferences that plate by them (`placement_face`).
A placement or a line that an AI assistant made says so (`made_by`,
`line_made_by`: "ai"), and a release with it.

Every decision says who saved it last and when (`by`, `date`): `by` is
BSGX_REVIEWER, else the repository's git user.name. The files are curated
and version-controlled, like sources/sheets.json, a file to each map so that
two reviewers working on different maps never touch the same file; their git
history says who changed what before the last save.
"""

import datetime
import json
import math
import os
import subprocess
from pathlib import Path

from .config import REPO_ROOT

REVIEWS = REPO_ROOT / "reviews"
IN = 72.0
VERDICTS = ("accept", "reject")


def reviewer() -> str | None:
    """Who is deciding: BSGX_REVIEWER, else the repository's git user.name."""
    who = os.environ.get("BSGX_REVIEWER", "").strip()
    if not who:
        try:
            who = subprocess.run(["git", "config", "user.name"], cwd=REPO_ROOT, capture_output=True,
                                 text=True).stdout.strip()
        except OSError:
            who = ""
    return who or None


def _files(root: Path) -> list[Path]:
    return sorted((p for p in root.glob("*.json") if p.stem.isdigit()), key=lambda p: int(p.stem)) \
        if root.exists() else []


def _docs(root: Path) -> list[dict]:
    return [json.loads(p.read_text()) for p in _files(root)]


def load(root: Path = REVIEWS) -> list[dict]:
    """Every map's decisions about its sections."""
    return [e for d in _docs(root) for e in d.get("decisions", [])]


def load_maps(root: Path = REVIEWS) -> list[dict]:
    """Decisions about a whole map: its legend's corrections, its placement."""
    return [d["map"] for d in _docs(root) if d.get("map")]


def save(entries: list[dict], root: Path = REVIEWS, maps: list[dict] | None = None) -> None:
    """Write the decisions, a file to each map (reviews/<ngmdb_id>.json), with
    the maps' own as they are unless given. A map with nothing decided has no
    file, and a file is written only when what it says has changed."""
    maps = load_maps(root) if maps is None else maps
    by_map: dict[int, dict] = {}
    for e in entries:
        by_map.setdefault(e["ngmdb_id"], {"decisions": [], "map": None})["decisions"].append(e)
    for m in maps:
        by_map.setdefault(m["ngmdb_id"], {"decisions": [], "map": None})["map"] = m
    root.mkdir(parents=True, exist_ok=True)
    for ngmdb_id, d in by_map.items():
        decisions = sorted(d["decisions"], key=lambda e: (e["sheet_sha256"], e["page"], e.get("label") or ""))
        series = (d["map"] or {}).get("series") or next((e["series"] for e in decisions if e.get("series")), None)
        doc = {"version": 2, "ngmdb_id": ngmdb_id, "series": series}
        if d["map"]:
            doc["map"] = d["map"]
        doc["decisions"] = decisions
        text = json.dumps(doc, indent=1, ensure_ascii=False) + "\n"
        path = root / f"{ngmdb_id}.json"
        if not path.exists() or path.read_text() != text:
            tmp = path.with_name(path.name + ".tmp")    # a check reading the file never sees half of it
            tmp.write_text(text)
            tmp.replace(path)
    for path in _files(root):
        if int(path.stem) not in by_map:
            path.unlink()


def save_maps(maps: list[dict], root: Path = REVIEWS) -> None:
    save(load(root), root, maps)


def map_entry(maps: list[dict], ngmdb_id: int) -> dict | None:
    return next((e for e in maps if e["ngmdb_id"] == ngmdb_id), None)


LEGEND_FIELDS = ("symbol", "name", "age", "description", "fill")


def legend_corrections(entry: dict | None) -> list[dict]:
    """A map's legend corrections, without the ones that say nothing. Each is
    a unit to add or correct ({"symbol", and any of "name", "age",
    "description", "fill"}), an entry read as `was` to correct, or one to
    drop ({"was", "drop": true})."""
    out = []
    for f in (entry or {}).get("legend") or []:
        was = (f.get("was") or "").strip() or None
        if f.get("drop"):
            if was:
                out.append({"was": was, "drop": True})
            continue
        sym = (f.get("symbol") or "").strip()
        if not sym and not was:
            continue
        g = ({"was": was} if was and was != sym else {}) | ({"symbol": sym} if sym else {})
        for k in ("name", "age", "description"):
            if f.get(k) not in (None, ""):
                g[k] = str(f[k]).strip()
        if f.get("fill") and len(f["fill"]) == 3:
            g["fill"] = [round(min(1.0, max(0.0, float(v))), 4) for v in f["fill"]]
        out.append(g)
    return out


def legend_with(entries: list[dict], fixes: list[dict], add: bool = True) -> list[dict]:
    """A legend as read, with a reviewer's corrections (`legend_corrections`):
    entries dropped, corrected (found by the symbol read, `was`, else by the
    symbol) or, where `add`, added. A corrected or added entry's `source` is
    `reviewer`, `read_as` is the symbol it was read as (None for one added)
    and `read` the entry as read. Symbols are matched by their keyboard form
    where they are not the same (units.keyboard). `add` is False for a plate's own legend that is empty: the map's
    legend stands in for it, and an entry added there would not.

    Applying the corrections to a legend that has them already changes
    nothing, so the review page can lay them over a record's legend."""
    from .units import keyboard

    out = [dict(e) for e in entries]

    def find(sym):
        """The entry of a symbol: the same, else the one with its keyboard
        form (a legend read with Cambrian as a plain C, a unit added with Ꞓ)."""
        if not sym:
            return None
        same = next((e for e in out if e.get("symbol") == sym), None)
        if same:
            return same
        alike = [e for e in out if e.get("symbol") and keyboard(e["symbol"]) == keyboard(sym)]
        return alike[0] if len(alike) == 1 else None

    for f in fixes:
        hit = find(f.get("was"))
        if f.get("drop"):
            if hit:
                out.remove(hit)
            continue
        hit = hit or find(f.get("symbol"))
        given = {k: f[k] for k in LEGEND_FIELDS if k in f}
        if hit:
            if "read_as" not in hit:
                hit["read_as"] = hit.get("symbol")
                hit["read"] = {k: hit.get(k) for k in LEGEND_FIELDS + ("source",)}
            hit.update(given)
            hit["source"] = "reviewer"
        elif add and not f.get("was"):
            out.append({k: None for k in LEGEND_FIELDS} | given | {"source": "reviewer", "read_as": None})
    return out


def _decide_map(maps: list[dict], ngmdb_id: int, series: str | None, key: str, value,
                by: str | None = None) -> dict | None:
    """Set one kind of decision about a map (`legend`, `placement`), keeping
    the others; a map with none left has no entry."""
    old = map_entry(maps, ngmdb_id)
    entry = dict(old or {"ngmdb_id": ngmdb_id, "series": series})
    if old:
        maps.remove(old)
    if value:
        entry[key] = value
    else:
        entry.pop(key, None)
    if not any(entry.get(k) for k in ("legend", "placement")):
        return None
    if not old or any(old.get(k) != entry.get(k) for k in ("legend", "placement")):
        entry["date"] = datetime.date.today().isoformat()
        entry["by"] = by
    maps.append(entry)
    return entry


def decide_legend(maps: list[dict], ngmdb_id: int, series: str | None, fixes: list[dict],
                  by: str | None = None) -> dict | None:
    """Record a map's legend corrections, replacing any earlier ones."""
    return _decide_map(maps, ngmdb_id, series, "legend", legend_corrections({"legend": fixes}), by)


def map_placement(entry: dict | None) -> dict | None:
    """A map placed by hand: {"plate", "points": [{"pt": page [x, y], "lonlat":
    NAD83 [lon, lat]}]}, three points at least; None without. `made_by`: "ai"
    says that an AI assistant and not a person placed the points (SPEC.md §10.1),
    `points_from`: "blm" that they are township corners of BLM's survey, "ground" that
    they are where the ground fits all the plate's sections together, at the scale it prints. The
    page saves neither, so a person's own placement never says so. `others`: more
    of the map's plates placed so, each as the first (`placed_plate` finds a plate's own)."""
    pl = (entry or {}).get("placement") or {}
    others = [o for q in pl.get("others") or [] if (o := map_placement({"placement": q}))]
    pts = [{"pt": [round(float(p["pt"][0]), 2), round(float(p["pt"][1]), 2)],
            "lonlat": [round(float(p["lonlat"][0]), 6), round(float(p["lonlat"][1]), 6)]}
           for p in pl.get("points") or [] if len(p.get("pt") or []) == 2 and len(p.get("lonlat") or []) == 2]
    if not pl.get("plate") or len(pts) < 3:
        return None
    return {"plate": pl["plate"], "points": pts} | {k: pl[k] for k in ("made_by", "points_from") if pl.get(k)} | \
        ({"others": others} if others else {})


def placed_plate(placement: dict | None, plate: str) -> dict | None:
    """The placement of one plate among those of a map (`map_placement`), or None."""
    return next((p for p in [placement, *(placement.get("others") or [])] if p["plate"] == plate), None) if placement else None


def decide_placement(maps: list[dict], ngmdb_id: int, series: str | None, placement: dict | None,
                     by: str | None = None) -> dict | None:
    """Record a map's placement by hand, replacing any earlier one; None takes it off.
    The map's other plates placed so stay, unless the new one names its own."""
    had = map_placement(map_entry(maps, ngmdb_id))
    if placement and had and "others" not in placement:
        placement = placement | {"others": [p for p in had.get("others") or [] if p["plate"] != placement.get("plate")]}
    return _decide_map(maps, ngmdb_id, series, "placement", map_placement({"placement": placement}), by)


def placement_face(placement: dict, rect) -> dict:
    """A map face from a placement by hand: the affine transformation from the
    plate's page to NAD83 that fits the points best, given as the page's four
    corners and where they fall (so `georef.PageToLonLat`, bilinear on the
    corners, is that transformation). With how far each point is from where
    the fit puts it."""
    import numpy as np

    pts = placement["points"]
    A = np.array([[1.0, p["pt"][0], p["pt"][1]] for p in pts])
    lon = np.linalg.lstsq(A, np.array([p["lonlat"][0] for p in pts]), rcond=None)[0]
    lat = np.linalg.lstsq(A, np.array([p["lonlat"][1] for p in pts]), rcond=None)[0]

    def at(x, y):
        return [float(lon @ [1.0, x, y]), float(lat @ [1.0, x, y])]
    x0, y0, x1, y1 = (float(v) for v in rect)
    corners = {"tl": [x0, y0], "tr": [x1, y0], "br": [x1, y1], "bl": [x0, y1]}
    off = [_metres(at(*p["pt"]), p["lonlat"]) for p in pts]
    rms = float(np.sqrt(np.mean(np.square(off))))
    # the scale it lays the plate at: the ground's meters to the page's
    span = math.sqrt(_metres(at(x0, y0), at(x1, y0)) * _metres(at(x0, y0), at(x0, y1)) / ((x1 - x0) * (y1 - y0)))
    who = "an AI assistant" if placement.get("made_by") == "ai" else "a reviewer"
    return {"method": "reviewer_placement", "corners_pt": corners,
            "corners_lonlat": {k: at(*c) for k, c in corners.items()},
            "source": f"map placed by {who} from {len(pts)} points" +
            {"blm": " of BLM's survey", "ground": ", where the ground fits its sections together"}.get(
                placement.get("points_from"), "") + f" (RMS {rms:.0f} m)",
            "size_check": {"max_size_error": 0.0},
            "placement": {"points": len(pts), "rms_m": round(rms, 1), "off_m": [round(v, 1) for v in off],
                          "scale": round(span / 0.0254 * IN)} |
            {k: placement[k] for k in ("made_by", "points_from") if placement.get(k)}}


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
        if c.get("line_made_by"):       # "ai": an AI assistant placed it, not a person
            out["line_made_by"] = c["line_made_by"]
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
    shapes = []
    for o in c.get("shapes") or []:
        kind = "fault" if o.get("type") == "fault" else "contact"
        if o.get("op") == "cut" and len(o.get("line") or []) >= 2:
            shapes.append({"op": "cut", "line": [[round(float(x), 1), round(float(y), 1)] for x, y in o["line"]],
                           "type": kind})
        elif o.get("op") in ("delete", "retype") and len(o.get("at") or []) == 2:
            shapes.append({"op": o["op"], "at": [round(float(o["at"][0]), 1), round(float(o["at"][1]), 1)]}
                          | ({"type": kind} if o["op"] == "retype" else {}))
    if shapes:
        out["shapes"] = shapes
    return out


SHAPE_TOL = 4.0      # page points: how near a line a click on it must be (1.4 mm)


def _extended(line, reach: float):
    """A polyline with its ends carried on `reach` along their last segments,
    so a line drawn to a contact and stopping just short of it still meets it."""
    import numpy as np
    from shapely.geometry import LineString

    pts = [np.array(p, dtype=float) for p in line.coords]

    def out(a, b):
        d = a - b
        n = float(np.hypot(*d))
        return a + d / n * reach if n > 0 else a
    return LineString([out(pts[0], pts[1])] + pts[1:-1] + [out(pts[-1], pts[-2])])


def edit_shapes(items: list, ops: list[dict], tol: float = SHAPE_TOL) -> tuple[list, set[int]]:
    """A reviewer's cuts and deletes put on a section's polygons, before they
    are named: `items` are (polygon, anything) pairs, in page points. A cut
    divides each polygon it crosses, the pieces keeping what the polygon
    carried, unless a piece would be a sliver under a point wide (a line
    drawn along an edge wanders across it); a delete joins the two polygons nearest its point (within `tol`
    of it), as the larger of them. Returns the pairs, and which ops did
    something to them."""
    from shapely.geometry import LineString, Point
    from shapely.ops import split, unary_union

    out, done = list(items), set()
    for i, op in enumerate(ops):
        if op["op"] == "cut":
            line = _extended(LineString(op["line"]), tol)
            nxt = []
            for g, x in out:
                pieces = [p for p in getattr(split(g, line), "geoms", []) if p.geom_type == "Polygon" and p.area > 0.5] \
                    if g.intersects(line) else []
                if len(pieces) > 1 and all(2 * p.area / p.length >= 1.0 for p in pieces):
                    nxt += [(p, x) for p in pieces]
                    done.add(i)
                else:
                    nxt.append((g, x))
            out = nxt
        elif op["op"] == "delete":
            pt = Point(op["at"])
            near = sorted((g.distance(pt), k) for k, (g, _) in enumerate(out) if g.distance(pt) <= tol)
            if len(near) < 2:
                continue
            (_, a), (_, b) = near[:2]
            ga, gb = out[a][0], out[b][0]
            # traced polygons sit a pixel apart: close the gap between them
            joined = unary_union([ga.buffer(1.0), gb.buffer(1.0)]).buffer(-1.0)
            if joined.geom_type != "Polygon":
                continue
            keep = out[a][1] if ga.area >= gb.area else out[b][1]
            out = [p for k, p in enumerate(out) if k not in (a, b)] + [(joined, keep)]
            done.add(i)
    return out, done


def line_ops(faults: list[dict], polys: list, ops: list[dict], tol: float = SHAPE_TOL) -> tuple[list, list, set[int]]:
    """A reviewer's line edits put on a section's lines, after its polygons
    are made: the lines they draw (a cut's line, an edge typed a fault), and
    the faults they take away (a delete or a contact at a fault). In page
    points. Returns the faults left, the lines drawn (as `lines.contacts_and_
    faults` takes faults, with their own Type), and which ops did something."""
    from shapely.geometry import LineString, MultiLineString, Point
    from shapely.ops import linemerge, unary_union

    body = unary_union([p.buffer(tol / 4) for p in polys]) if polys else None
    drawn, done = [], set()

    def line(g, kind, how, i):
        return {"geom": g, "Type": kind, "TypeAssignment": how, "legend_text": None, "width": 0.0,
                "pattern": "solid", "chain": f"reviewer{i}", "motion_arrows": 0}

    for i, op in enumerate(ops):
        if op["op"] == "cut" and body is not None:
            g = _extended(LineString(op["line"]), tol).intersection(body)
            for part in getattr(g, "geoms", [g]):
                if part.geom_type == "LineString" and part.length >= tol:
                    drawn.append(line(part, op["type"], "drawn by a reviewer", i))
                    done.add(i)
        elif op["op"] == "delete" or (op["op"] == "retype" and op["type"] == "contact"):
            pt = Point(op["at"])
            chains = {f["chain"] for f in faults if f["geom"].distance(pt) <= tol}
            if chains:
                faults = [f for f in faults if f["chain"] not in chains]
                done.add(i)
            gone = [k for k, d in enumerate(drawn) if d["geom"].distance(pt) <= tol]
            if gone:
                drawn = [d for k, d in enumerate(drawn) if k not in gone]
                done.add(i)
        elif op["op"] == "retype" and op["type"] == "fault":
            pt = Point(op["at"])
            near = sorted((p.distance(pt), k) for k, p in enumerate(polys) if p.distance(pt) <= tol)
            if len(near) < 2:
                continue
            a, b = polys[near[0][1]], polys[near[1][1]]
            edge = a.boundary.intersection(b.buffer(tol / 4))
            parts = [ln for g in getattr(edge, "geoms", [edge]) if g.geom_type in ("LineString", "MultiLineString")
                     for ln in getattr(g, "geoms", [g])]
            merged = linemerge(MultiLineString(parts)) if len(parts) > 1 else (parts[0] if parts else None)
            pieces = [g for g in getattr(merged, "geoms", [merged]) if g is not None and g.geom_type == "LineString"]
            if pieces:
                drawn.append(line(min(pieces, key=lambda g: g.distance(pt)), "fault", "typed by a reviewer", i))
                done.add(i)
    return faults, drawn, done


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


# What a reviewer's name may take the place of on a polygon of the same
# color: no unit, or one borrowed from another polygon's color. Not a
# printed label, nor a legend color, which is the publisher's own word.
SPREAD_OVER = (None, "unmatched", "section_colour", "map_colour", "region_colour")


def spread_names(colours: list, attribution: list, exact: bool) -> tuple[list, int]:
    """A reviewer's names carried to the section's other polygons of the same
    color that nothing better named (`SPREAD_OVER`): told what one is, the
    pipeline names the rest of that unit. The same color on a vector plate
    (`exact`); on a scan or a strip, within the distance at which a region
    borrows a labeled region's name, and nearer that than any polygon named
    otherwise, by the reviewer or by a label printed in it (two units of one
    color). Paper white never: an uncolored drawing is white throughout.
    Returns the attribution and how many it named."""
    import numpy as np

    from .regions import BORROW_DELTA_E, BORROW_MARGIN, _lab

    named = [(i, a["symbol"]) for i, a in enumerate(attribution) if a and a.get("how") == "reviewer"]
    if not named:
        return attribution, 0
    printed = [(i, a["symbol"]) for i, a in enumerate(attribution)
               if a and a.get("symbol") and a.get("how") in ("label", "label+colour")]
    labs = [None if c is None else _lab(c) for c in colours]
    # the same color on a vector plate as `units.attribute` takes a legend's: channels off by 0.02 in all
    limit, margin = (0.02, 0.0) if exact else (BORROW_DELTA_E, BORROW_MARGIN)

    def apart(i, j):
        if exact:
            return float(np.abs(np.array(colours[i], dtype=float) - np.array(colours[j], dtype=float)).sum())
        return float(np.linalg.norm(labs[i] - labs[j]))

    out, n = list(attribution), 0
    for i, a in enumerate(attribution):
        if (a or {}).get("how") not in SPREAD_OVER or labs[i] is None:
            continue
        if labs[i][0] > 92 and abs(labs[i][1]) < 4 and abs(labs[i][2]) < 4:
            continue
        near: dict[str, float] = {}
        for j, sym in named:
            if labs[j] is not None:
                near[sym] = min(near.get(sym, 1e9), apart(i, j))
        best = sorted(near.items(), key=lambda kv: kv[1])
        if not best or best[0][1] >= limit:
            continue
        rival = min((apart(i, j) for j, sym in named + printed if sym != best[0][0] and labs[j] is not None),
                    default=1e9)
        if rival >= max(limit, best[0][1] + margin):
            out[i] = {"symbol": best[0][0], "how": "reviewer_colour"}
            n += 1
    return out, n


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

    The line may move a millimeter of map (50 m at least) and the RMSE by 15%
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
            "stale": why, "date": g.get("date"), "by": g.get("by")}


def standing(entries: list[dict], rec: dict) -> dict:
    """How a section stands with its reviewer: the verdict if it still holds,
    why not if it doesn't, the corrections in force, and the same for its
    geology."""
    e = find_for(entries, rec)
    if not e:
        return {"verdict": None, "note": "", "stale": None, "corrections": {}, "date": None, "by": None,
                "geology": geology_standing(None, rec)}
    why = stale(e, rec) if e.get("verdict") else None
    return {"verdict": e.get("verdict") if not why else None, "given": e.get("verdict"), "note": e.get("note", ""),
            "stale": why, "corrections": corrections(e), "date": e.get("date"), "by": e.get("by"),
            "geology": geology_standing(e, rec)}


def decide(entries: list[dict], rec: dict, verdict: str | None, note: str, fixes: dict, seen: dict,
           geology: dict | None = None, by: str | None = None) -> dict:
    """Record a decision on a section's drawing, replacing any earlier one,
    as `by`'s. `geology` is {"verdict", "note"} for its polygons, or None to
    keep what the entry had. An entry with no verdict, note or correction is
    removed."""
    if verdict not in VERDICTS + (None,):
        raise ValueError(f"verdict must be one of {VERDICTS} or None")
    old = find_for(entries, rec)
    geo = (old or {}).get("geology")
    if geology is not None:
        if geology.get("verdict") not in VERDICTS + (None,):
            raise ValueError(f"geology verdict must be one of {VERDICTS} or None")
        geo = {"verdict": geology.get("verdict"), "note": (geology.get("note") or "").strip(),
               "seen": geology_fingerprint(rec), "date": datetime.date.today().isoformat(), "by": by}
        was = (old or {}).get("geology") or {}
        if (was.get("verdict"), was.get("note"), was.get("seen")) == (geo["verdict"], geo["note"], geo["seen"]):
            geo = was     # nothing about it changed: it keeps the day it was given, and who gave it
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
        "seen": seen, "date": datetime.date.today().isoformat(), "by": by,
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
