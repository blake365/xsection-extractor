"""Parts of sections that people approved on the review page, laid over what the program read (SPEC.md §10.5).

The review page (bsg-cross-review) shows a release. What an approver confirms there, a section's placement, its geology
or its faults, comes here as `approved/<ngmdb_id>.json`, a file a map, written by that repository's `npm run export`:
the whole part as it was approved, in the section frame of the release it was reviewed in, with what that release's
reading is known by (`frame`: its picture's size and edges, its land surface, its line's ends). `bsgx release` puts it in
the place of the program's own, on every release from then on.

- `match` says whether two readings are of the same drawing, and then where every place in the one is in the other. The
  pictures of a drawing are equally wide, and its land surface is the same line on paper, whatever its heights were read
  as. (Release 0.5.0 against the records of 2026-12-31: of 2,929 sections 2,923 have their surfaces within half a point
  of each other, at the median.)
- `lay` puts the approved parts of a section on a reading. An approved placement sets the frame, and all the rest goes
  along with it. With only one of the geology and the faults approved, the other is the program's newest: each line is
  there once then, as the approved part has it.
- `settle` does it for a map of a release: it finds each section among the new readings, and takes it whole from the
  release before where it isn't among them. A section with an approved part never drops out unnoticed.
- `rejection_of` says whether a section was rejected outright, by itself or with its whole map. It is left out then, whatever
  is approved on it.

A "reading" here is what `release.section_model` makes of a record, with its picture's size and edges
(`publish.drawing`): `polys`, `lines`, `surface`, `line_lonlat`, `length_m`, `facts`, `units`, `picture`, `extent`."""

import json
import re
from pathlib import Path

import numpy as np
from shapely import make_valid
from shapely.affinity import affine_transform
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

from .publish import FT, IMAGE_DPI, UNVERIFIED

APPROVED = Path(__file__).resolve().parents[2] / "approved"
PARTS = ("placement", "geology", "faults")

WIDTH_PX = 3                    # pictures of one drawing are as wide as each other to this
SAME_PT, SAME_P90_PT = 1.0, 3.0  # and half of its surface lies this near, nine tenths this near, in points on paper
AS_READ_PT = 0.15               # heights this near are the same heights
RATIO = 0.02                    # vertical scales nearer than this are one
END_MM = 3.0                    # of map: a line whose ends moved further since is another (release.SAME_LINE_MM)
KNOWN_BY_PT = 15.0              # relief on paper by which a section is known under another name
CLIP_PT = 3.0                   # rock less than this past the approved bounds is the drawing's own edge
ALONG = 0.8                     # a contact with this share of it along a fault is that fault
IDENTITY = (1.0, 0.0, 1.0, 0.0)

DRAWN, TYPED, NAMED = "drawn by a reviewer", "typed by a reviewer", "named by a reviewer"
UNDECIDED = "contact or fault, not distinguished"


class NotReleasable(Exception):
    """Something approved that a release can't be built with, in words for whoever builds it."""


def load(folder: Path = APPROVED) -> dict[int, list[dict]]:
    """The approved sections by map. (The units corrected for whole maps are in the same files: mapunits.py.)"""
    out = {}
    for path in sorted(folder.glob("*.json"), key=lambda p: int(p.stem)):
        said = json.loads(path.read_text())
        if said["ngmdb_id"] != int(path.stem):
            raise NotReleasable(f"{path.name} is of map {said['ngmdb_id']}")
        if said["sections"]:
            out[said["ngmdb_id"]] = said["sections"]
    return out


# ---------------------------------------------------------------- what was rejected outright

WHYS = {"not_a_section": "no geologic cross section", "not_rock": "shows no rock units", "no_place": "can't be placed on the map",
        "unreadable": "the drawing can't be read", "repeat": "repeats another section", "other": ""}


def rejections(folder: Path = APPROVED) -> dict[int, list[dict]]:
    """The sections and whole maps that people rejected, by map: `of` is a section's uid, or `ngmdb:<id>`."""
    said = [json.loads(p.read_text()) for p in sorted(folder.glob("*.json"), key=lambda p: int(p.stem))]
    return {m["ngmdb_id"]: m["rejected"] for m in said if m.get("rejected")}


def why_rejected(r: dict) -> str:
    return ": ".join(x for x in (WHYS.get(r["why"], r["why"]), (r.get("note") or "").strip()) if x)


def rejection_of(said: list[dict], label: str, sheet: str, page: int, on_map: list[tuple]) -> dict | None:
    """What a section was rejected by, if it was: with its whole map, or by its letter on its page. Where the page has one section
    alone, that is the one, if its letter is read otherwise now. `on_map` is every section of the map (letter, sheet,
    page), whatever its status."""
    for r in said:
        if r["of"].count(":") == 1:
            return r
        at = r["sheet_sha256"], r["sheet_page"]
        if at == (sheet, page) and (r["of"].split(":")[2].partition(".")[0] == label or [x for x in on_map if x[1:] == at] == [(label, *at)]):
            return r
    return None


# ---------------------------------------------------------------- places in one reading and in another

def _through(first: tuple, then: tuple) -> tuple:
    """Two maps (x to ax x + bx, z to az z + bz) one after the other."""
    (a, b, c, d), (e, f, g, h) = first, then
    return a * e, b * e + f, c * g, d * g + h


def _back(m: tuple) -> tuple:
    a, b, c, d = m
    return 1 / a, -b / a, 1 / c, -d / c


def _geom(g, m: tuple):
    return g if m == IDENTITY else affine_transform(g, [m[0], 0, 0, m[2], m[1], m[3]])


def _pieces(g, kind: str) -> list:
    """The polygons, or the lines, that a shape is of: a mended one has them in a collection within a collection."""
    if g.geom_type == kind:
        return [] if g.is_empty else [g]
    return [p for part in getattr(g, "geoms", ()) for p in _pieces(part, kind)]


def _points(l, m: tuple) -> list:
    return [[x * m[0] + m[1], z * m[2] + m[3]] for x, z in l]


def _paper(reading: dict) -> tuple[float, float]:
    """Meters along and up that a point on paper is."""
    e, (w, h) = reading["extent"], reading["picture"]
    k = IMAGE_DPI / 72
    return (e["xMax"] - e["xMin"]) / w * k, (e["yMax"] - e["yMin"]) / h * k


def match(was: dict, now: dict) -> tuple | None:
    """Where the places of a reading `was` are in another, `now`: (ax, bx, az, bz), x being ax x + bx there and z
    az z + bz. None where the two aren't of the same drawing, or it can't be told. Of both it uses `picture`, `extent`
    and `surface`."""
    e0, e1 = was["extent"], now["extent"]
    if abs(was["picture"][0] - now["picture"][0]) > WIDTH_PX:
        return None
    ax = (e1["xMax"] - e1["xMin"]) / (e0["xMax"] - e0["xMin"])
    bx = e1["xMin"] - ax * e0["xMin"]
    s0, s1 = np.array(was["surface"], dtype=float), np.array(now["surface"], dtype=float)
    if len(s0) < 5 or len(s1) < 5:
        return None
    x = s0[:, 0] * ax + bx
    slack = 2 * _paper(now)[0]
    on = (x >= s1[0, 0] - slack) & (x <= s1[-1, 0] + slack)
    if on.sum() < max(5, 0.9 * len(x)):
        return None
    z0, z1 = s0[on, 1], np.interp(x[on], s1[:, 0], s1[:, 1])
    pt = _paper(now)[1]
    by_picture = pt / _paper(was)[1]        # how much taller a meter is drawn, by the pictures' own edges

    def fits(c: float) -> float | None:
        """What to add at that scale, where the two surfaces are then one."""
        b = float(np.median(z1 - c * z0))
        off = np.abs(z1 - c * z0 - b) / pt
        good = np.median(off) <= SAME_PT and np.percentile(off, 90) <= SAME_P90_PT
        return None if not good else 0.0 if c == 1 and abs(b) / pt <= AS_READ_PT else b

    # heights as they were read, but for a constant; or read again, at the scale that the pictures' edges give. (Any scale at
    # all would do for too many: of 13,522 pairs of different sections on one map ten were each other's then.)
    same, again = fits(1.0), fits(by_picture) if abs(by_picture - 1) > RATIO else None
    if same is not None and again is not None:
        return None         # on ground too flat to say which, what lies deep could be wrong by far
    if same is not None:
        return ax, bx, 1.0, same
    return (ax, bx, by_picture, again) if again is not None else None


def is_it(was: dict, now: dict) -> bool:
    """Whether a section under another name is the one: at the very heights, and with ground of some shape to know it by."""
    m = match(was, now)
    return m is not None and m[2:] == (1.0, 0.0) and np.ptp([z for _, z in was["surface"]]) > KNOWN_BY_PT * _paper(was)[1]


# ---------------------------------------------------------------- what an approved part holds, as a release has it

def _fill(text: str | None) -> tuple | None:
    return tuple(int(v) / 255 for v in text.split(",")) if text else None


def unit_of(row: dict) -> dict:
    """A unit as records have them, from a row of a release's DescriptionOfMapUnits. One a reviewer added has no
    HierarchyKey."""
    added = "HierarchyKey" not in row or row.get("LegendReader") == "reviewer"
    key = row.get("HierarchyKey")
    return {"name": row.get("Name") or None, "age": row.get("Age"), "description": row.get("Description"),
            "fill": _fill(row.get("AreaFillRGB")), "legend_index": int(key) if key else None,
            "legend_source": "reviewer" if added else None, "legend_reader": "reviewer" if added else row.get("LegendReader")}


def _units(rows: list[dict]) -> dict[str, dict]:
    """Units by symbol; those without one, which the program didn't identify, are none."""
    return {r.get("Label") or r["MapUnit"]: unit_of(r) for r in rows if r.get("Name") != "Unidentified unit" and r.get("MapUnit")}


def _body(row: dict, m: tuple, unidentified: set) -> tuple[Polygon, dict] | None:
    rings = [_points(r, m) for r in row["coordinates"] if len(r) > 2]
    if not rings:
        return None
    g = Polygon(rings[0], rings[1:])
    g = g if g.is_valid else make_valid(g)
    how, who = row.get("UnitAssignment"), row.get("UnitAssignmentReader")
    if how in ("reviewer", "a reviewer"):
        how, who = NAMED, None
    symbol = row.get("Label") or (None if row["MapUnit"] in unidentified else row["MapUnit"])
    return g, {"symbol": symbol, "fill": _fill(row.get("FillRGB")), "UnitAssignment": how or "none", "UnitAssignmentReader": who}


def _bodies(bodies: list[dict], rows: list[dict], m: tuple) -> list[tuple[Polygon, dict]]:
    unidentified = {r["MapUnit"] for r in rows if r.get("Name") == "Unidentified unit"}
    made = [b for b in (_body(p, m, unidentified) for p in bodies) if b]
    return [(piece, attrs) for g, attrs in made for piece in _pieces(g, "Polygon")]


KEPT = ("Type", "IsConcealed", "LocationConfidenceMeters", "ExistenceConfidence", "IdentityConfidence", "Notes", "TypeAssignment",
        "LineStyle", "FaultName", "LegendText", "MotionArrows")


def _number(name: str, lock: int | None) -> str:
    """A line's name without the section's letter, which another release can give otherwise: `5.1` for `CSBCAF5/1`, a piece of
    line 5, and `r7-1` for the first that was drawn in what lock 7 holds."""
    name = re.sub(r"^CS[A-Z]CAF", "", name).replace("/", ".")
    return re.sub(r"^new-", f"r{lock}-", name)


def _drawn(lines: list[dict], m: tuple, lock: int | None = None) -> list[tuple[LineString, dict]]:
    out = []
    for ln in lines:
        if len(ln["coordinates"]) < 2:
            continue
        attrs = {k: ln[k] for k in KEPT if ln.get(k) is not None}
        attrs["_no"] = [_number(i, lock) for i in (ln["ContactsAndFaults_ID"], *(ln.get("of") or []))]
        if attrs.get("TypeAssignment") == "a reviewer, approved":       # on an earlier approval: its id says which it was
            attrs["TypeAssignment"] = DRAWN if re.match(r"r\d+-", ln["ContactsAndFaults_ID"]) else TYPED
        out.append((LineString(_points(ln["coordinates"], m)), attrs))
    return out


def is_fault(kind: str) -> bool:
    return "contact" not in kind and ("fault" in kind or kind == "shear zone")


def is_outline(kind: str) -> bool:
    return kind in ("topographic profile", "cross section boundary")


# ---------------------------------------------------------------- laying parts on a reading

def _on_paper(g, mx: float, mz: float):
    return affine_transform(g, [1 / mx, 0, 0, 1 / mz, 0, 0])


def _off_paper(g, mx: float, mz: float):
    return affine_transform(g, [mx, 0, 0, mz, 0, 0])


def _apart(a: list, b: list, length_m: float) -> float:
    """The farthest two lines on the ground get from each other along the way, in meters."""
    from .release import GEOD, _along

    d = np.linspace(0, length_m, 41)
    (lon0, lat0), (lon1, lat1) = _along(a, d, length_m), _along(b, d, length_m)
    return float(np.max(GEOD.inv(lon0, lat0, lon1, lat1)[2]))


def _cut(rock: dict, keep) -> dict:
    """Bodies and lines, and what of them lies in `keep`."""
    polys = [(p, a) for g, a in rock["polys"] for p in _pieces(g.intersection(keep), "Polygon")]
    lines = [(p, a) for g, a in rock["lines"] for p in _pieces(g.intersection(keep), "LineString")]
    return {"polys": polys, "lines": lines}


def _to_surface(rock: dict, was: list, now: list, mx: float, mz: float) -> dict:
    """The program's rock under a land surface that a person drew again: cut where that is lower, and where it is higher
    each body that came up to the old one goes on up to it."""
    x = np.unique(np.r_[[p[0] for p in was], [p[0] for p in now], np.linspace(now[0][0], now[-1][0], 2000)])
    x = x[(x >= max(was[0][0], now[0][0])) & (x <= min(was[-1][0], now[-1][0]))]
    old, new = (np.interp(x, *np.array(l, dtype=float).T) for l in (was, now))

    def between(lower, upper) -> list:
        """The areas between the two where the upper is more than a point over the lower."""
        out, on = [], upper > lower
        starts = np.flatnonzero(on & ~np.r_[False, on[:-1]])
        for i in starts:
            j = i + int(np.argmin(np.r_[on[i:], False]))
            a, b = max(i - 1, 0), min(j, len(x) - 1)
            if b > a and np.max((upper - lower)[i:j]) > mz:
                g = Polygon(list(zip(x[a:b + 1], upper[a:b + 1])) + list(zip(x[a:b + 1], lower[a:b + 1]))[::-1])
                out += _pieces(g if g.is_valid else make_valid(g), "Polygon")
        return out

    lowered, raised = between(new, old), between(old, new)
    if lowered:
        # all that is over the new surface there, the lines along the old one too
        def over(x0: float, x1: float) -> Polygon:
            xs = np.unique(np.r_[x0, x[(x > x0) & (x < x1)], x1])
            return Polygon([*zip(xs, np.interp(xs, x, new)), (x1, 1e5), (x0, 1e5)]).buffer(0)

        away = unary_union([over(g.bounds[0], g.bounds[2]) for g in lowered])
        polys = [(p, a) for g, a in rock["polys"] for p in _pieces(g.difference(away), "Polygon")]
        lines = [(p, a) for g, a in rock["lines"] for p in _pieces(g.difference(away), "LineString")]
        rock = {"polys": polys, "lines": lines}
    rock["raised"] = raised
    for area in raised:
        # the bodies at the top there, each where it is that: three points under the old surface
        x0, _, x1, _ = area.bounds
        xs = np.unique(np.r_[x0, x[(x > x0) & (x < x1)], x1])
        z = np.interp(xs, x, old)
        at = LineString(list(zip(xs, z - 3 * mz)))
        over = Polygon(list(zip(xs, z - 4 * mz)) + list(zip(xs, np.interp(xs, x, new)))[::-1]).buffer(0)
        for k, (g, a) in enumerate(rock["polys"]):
            up = [over.intersection(box(p.bounds[0], -1e5, p.bounds[2], 1e5)) for p in _pieces(g.intersection(at), "LineString")]
            if up:
                others = unary_union([o for i, (o, _) in enumerate(rock["polys"]) if i != k])
                rock["polys"][k] = (unary_union([g, *(u.difference(others) for u in up)]), a)
        rock["polys"] = [(p, a) for g, a in rock["polys"] for p in _pieces(g, "Polygon")]
    return rock


def _is_as_read(reading: dict, p: dict, m: tuple, to: tuple) -> bool:
    """Whether an approved placement, whose line is the program's, is all the program's: the reading then stays as it is."""
    b, e, (mx, mz) = p["bounds"], reading["extent"], _paper(reading)
    if b.get("beyond"):
        return False
    moved = max(abs(x * to[0] + to[1] - x) for x in (0.0, reading["length_m"])) / mx
    raised = max(abs(z * to[2] + to[3] - z) for z in (e["yMin"], e["yMax"])) / mz
    s = np.array(_points(p["surface"], m))
    r = np.array(reading["surface"], dtype=float)
    off = np.abs(np.interp(s[:, 0], r[:, 0], r[:, 1]) - s[:, 1]) / mz
    low = min((g.bounds[1] for g, _ in reading["polys"]), default=e["yMin"])
    return moved < 0.5 and raised < 0.5 and np.percentile(off, 98) < 1.0 and (b["base"] * m[2] + m[3] - low) / mz < CLIP_PT


def _placed(reading: dict, p: dict, m: tuple, scale: float) -> tuple[dict, tuple]:
    """A reading on an approved placement, and where its places went. `m` is where the approved one's are in it."""
    from .release import GEOD

    b, h = p["bounds"], p["heights"]
    same_line = _apart(p["line"], reading["line_lonlat"], reading["length_m"]) <= 0.2 * scale / 1000
    length = reading["length_m"] if same_line else float(sum(np.atleast_1d(GEOD.inv(*zip(*p["line"][:-1]), *zip(*p["line"][1:]))[2])))
    along = length / (b["right"] - b["left"])
    out = along, -b["left"] * along, h["times"], h["add"]        # from the frame it was approved in to the release's
    to = _through(_back(m), out)
    if same_line and _is_as_read(reading, p, m, to):
        return reading, IDENTITY
    e = reading["extent"]
    at = _points([(e["xMin"], e["yMin"]), (e["xMax"], e["yMax"])], to)
    surface = _points(p["surface"], out)
    now = reading | {
        "polys": [(_geom(g, to), a) for g, a in reading["polys"]], "lines": [(_geom(g, to), a) for g, a in reading["lines"]],
        "extent": {"xMin": round(at[0][0], 1), "yMin": round(at[0][1], 1), "xMax": round(at[1][0], 1), "yMax": round(at[1][1], 1)},
        "line_lonlat": reading["line_lonlat"] if same_line else p["line"], "length_m": length, "placed": True}
    if not same_line:
        now["drawn_line"] = None
    mx, mz = _paper(now)
    was = [q for q in _points(reading["surface"], to)]
    inside = [q for q in surface if -mx < q[0] < length + mx]
    now["surface"] = [[round(q[0], 1), round(q[1], 1)] for q in inside]
    rock = now
    if any(inside[0][0] <= x <= inside[-1][0] and abs(np.interp(x, *np.array(inside).T) - z) > mz for x, z in was):
        rock = _to_surface({"polys": list(now["polys"]), "lines": now["lines"]}, was, inside, mx, mz)
        now |= {"edges_changed": True, "raised": rock["raised"]}
    now |= {"polys": rock["polys"], "lines": rock["lines"]}
    # what of the drawing the bounds leave out, side by side: a hair past them is the drawing's own edge
    base = b["base"] * h["times"] + h["add"]
    now["bounds"] = (0.0, base, length)
    # how far the picture has to go, in the reading's own frame, for bounds pulled out past it
    if b["left"] * m[0] + m[1] < e["xMin"] - mx or b["right"] * m[0] + m[1] > e["xMax"] + mx or b["base"] * m[2] + m[3] < e["yMin"] - mz:
        now["reach"] = b["left"] * m[0] + m[1], b["right"] * m[0] + m[1], b["base"] * m[2] + m[3]
    now["to"] = _through(reading.get("to") or IDENTITY, to)

    f = dict(reading["facts"])
    if not same_line:
        f |= {"GeoreferenceMethod": "line approved by a reviewer", "DatumTransformation": None}
    shift, times = (f["ReviewerHeightShiftMeters"] or 0) * to[2] + to[3], (f["ReviewerVerticalScale"] or 1) * to[2]
    if abs(to[2] - 1) > 0.0005 or abs(to[3]) > 0.05:
        f |= {"ReviewerHeightShiftMeters": round(shift, 1) or None, "ReviewerVerticalScale": round(times, 4) if abs(times - 1) > 0.0005 else None}
    now["facts"] = f
    return now, to


def _within(now: dict) -> dict:
    """The rock inside the approved bounds."""
    if "bounds" not in now or not now["polys"]:
        return now
    (left, base, right), (mx, mz) = now["bounds"], _paper(now)
    x0, z0, x1, _ = unary_union([g.envelope for g, _ in now["polys"]]).bounds
    far = 1e7
    keep = box(left if x0 < left - CLIP_PT * mx else -far, base if z0 < base - CLIP_PT * mz else -far, right if x1 > right + CLIP_PT * mx else far, far)
    return now if keep.bounds == (-far, -far, far, far) else now | _cut(now, keep) | {"edges_changed": True}


def _tolerance(facts: dict) -> float:
    """How far apart, in points, the edges of two bodies that meet can be (`lines.contacts_and_faults`)."""
    return {"vector fills": 1.5, "folio strip": 1.1}.get(facts["ExtractionMethod"], 2.5)


def _same_reading(was: dict, reading: dict) -> bool:
    """Whether a reading is the very one a part was approved on: as many bodies and lines, and the lines as long. They then
    have the same numbers. (`bodies_read` counts those too that a person said are no rock on the whole map: mapunits.py.)"""
    r, (mx, mz) = was["rock"], _paper(reading)
    long = sum(_on_paper(g, mx, mz).length for g, _ in reading["lines"])
    return (r["bodies"], r["lines"]) == (reading.get("bodies_read", len(reading["polys"])), len(reading["lines"])) and abs(long - r["points"]) <= 0.005 * long + 1


def _not_theirs(lines: list, others: list) -> list:
    """Of one reading's lines those that aren't among the others, nor in pieces there, nor a piece of one."""
    taken = [n for _, a in others for n in a["_no"]]
    return [(g, a) for g, a in lines if not any(t == n or t.startswith(f"{n}.") or n.startswith(f"{t}.") for n in a["_no"] for t in taken)]


def _once(lines: list, others: list, mx: float, mz: float, tol: float) -> list:
    """Of one reading's lines, beside another's: without those that run along the others, and without the parts that do."""
    if not others:
        return lines
    bands = unary_union([_on_paper(g, mx, mz).buffer(tol) for g, _ in others])
    out = []
    for g, a in lines:
        flat = _on_paper(g, mx, mz)
        along = flat.intersection(bands).length
        if along >= ALONG * flat.length:
            continue
        rest = [flat] if along <= 2.5 * tol else [p for p in _pieces(flat.difference(bands), "LineString") if p.length >= tol]
        out += [(g, a)] if rest == [flat] else [(_off_paper(p, mx, mz), a) for p in rest]
    return out


def _ruled(now: dict, mixed: str | None = None, was: list = ()) -> list:
    """The lines of a section whose edges moved (its outline as it is now), or one of whose geology and faults alone is
    approved: with a contact on each edge between two bodies that has lost its line. That is `mixed`: `same`, the rest being
    of the reading it was approved on, whose lines `was` are, or `other`."""
    from .lines import contacts_and_faults

    if not mixed and not now.get("edges_changed"):
        return now["lines"]
    (mx, mz), tol = _paper(now), _tolerance(now["facts"])
    made = contacts_and_faults([_on_paper(g, mx, mz) for g, _ in now["polys"]],
                               LineString([(x / mx, z / mz) for x, z in now["surface"]]), [], tol, distinguished=True)
    inner = [(g, a) for g, a in now["lines"] if not is_outline(a["Type"])]
    outer = [(g, a) for g, a in now["lines"] if is_outline(a["Type"])]
    if now.get("edges_changed"):
        outer = [(_off_paper(d["geom"], mx, mz), {k: d[k] for k in KEPT if d.get(k) is not None}) for d in made if is_outline(d["Type"])]
    bare = []
    for area in now.get("raised", ()):       # between bodies that went up to a surface drawn higher
        near = _on_paper(area, mx, mz)
        bare += [p for d in made if d["Type"] == "contact" and d["geom"].intersects(near)
                 for p in _pieces(d["geom"].intersection(near), "LineString") if p.length >= tol]
    if mixed:
        def bands(lines):
            return unary_union([_on_paper(g, mx, mz).buffer(2 * tol) for g, _ in lines])

        lined, before = bands(inner), bands([x for x in was if not is_outline(x[1]["Type"])]) if mixed == "same" else None
        for d in made:
            g = d["geom"].difference(lined) if d["Type"] == "contact" else LineString()
            bare += [p for p in _pieces(g if before is None else g.intersection(before), "LineString") if p.length >= 6 * tol]
    return outer + inner + [(_off_paper(p, mx, mz), {"Type": "contact", "TypeAssignment": "polygon boundary"}) for p in bare]


def lay(reading: dict, parts: list[dict], scale: float) -> dict | None:
    """A reading with approved parts (those called good) in the place of its own, or None where one of them can't be laid
    on it: it isn't of the same drawing. `scale` is the map's."""
    of = {p["part"]: p["result"] for p in parts if p["label"] == "good"}
    now, to = reading, IDENTITY
    if "placement" in of:
        m = match(of["placement"]["frame"], reading)
        if m is None:
            return None
        now, to = _placed(reading, of["placement"], m, scale)
    at = {}
    for part in ("geology", "faults"):
        if part in of:
            m = match(of[part]["frame"], reading)
            # reviewed in a release that had the approved placement in it already
            at[part] = _through(m, to) if m else match(of[part]["frame"], now) if now is not reading else None
            if at[part] is None:
                return None
    if not at:
        now = _within(now)
        drawn = {a["symbol"] for _, a in now["polys"]}
        return now | {"lines": _ruled(now)} | \
            ({"units": {k: u for k, u in now["units"].items() if k in drawn}} if now.get("edges_changed") else {})

    now, units, was = dict(now), dict(now["units"]), now["lines"]
    lock = {p["part"]: p["lock"] for p in parts}
    theirs = {k: [(g, a) for g, a in now["lines"] if (is_outline(a["Type"]), is_fault(a["Type"])) == v]
              for k, v in (("outline", (True, False)), ("faults", (False, True)), ("contacts", (False, False)))}
    if "geology" in of:
        from .release import _clean_polygons

        g = of["geology"]
        now["polys"] = _clean_polygons(_bodies(g["bodies"], g["units"], at["geology"]))[0]
        approved_at = next(p["at"] for p in parts if p["part"] == "geology")
        for sym, u in _units(g["units"]).items():      # as approved, and as it is read now where that says more
            had = units.get(sym) or {}
            units[sym] = had | {k: v for k, v in u.items() if v is not None and not (had and k == "legend_index")} | {"approved": approved_at}
        lines = _drawn(g["contacts"], at["geology"], lock["geology"])
        theirs["contacts"] = [x for x in lines if not is_outline(x[1]["Type"])]
        theirs["outline"] = [x for x in lines if is_outline(x[1]["Type"])]
        # with its surface drawn again, or rock where there was none, a section's outline is another, and is made below
        if not any(a["Type"] == "topographic profile" for _, a in theirs["outline"]) or \
                any(re.match(r"new-|r\d+-", b["MapUnitPolys_ID"]) for b in g["bodies"]):
            now["edges_changed"] = True
        now["geology_as"] = "approved"
    also = []
    if "faults" in of:
        theirs["faults"], also = (_drawn(of["faults"][k], at["faults"], lock["faults"]) for k in ("faults", "contacts"))
    # Of one reading's lines, each is known by its number; of two readings', by where it runs. The geology and the faults
    # are of one where both are approved on the same release, or the program's own is still what the approved one was made on.
    frames = [of[p]["frame"] for p in at]
    same = _same_reading(frames[0], reading) if len(at) == 1 else frames[0]["rock"] == frames[1]["rock"]
    first = theirs["faults"] + also
    contacts = _not_theirs(theirs["contacts"], first) if same else _once(theirs["contacts"], first, *_paper(now), _tolerance(now["facts"]))
    if "faults" in of:
        also, contacts = ([(g, a | {"Type": "contact"} if a["Type"] == UNDECIDED else a) for g, a in l] for l in (also, contacts))
    now["lines"] = theirs["outline"] + theirs["faults"] + also + contacts
    now = _within(now)
    now["lines"] = _ruled(now, ("same" if same else "other") if len(at) == 1 else None, was)
    drawn = {a["symbol"] for _, a in now["polys"]}
    now["units"] = {k: u for k, u in units.items() if k in drawn}
    return now


# ---------------------------------------------------------------- what the record says of it

def _who(p: dict) -> str:
    said = f"by {p['by']} on {p['at'][:10]}" + ("" if p["by"] == p["approved_by"] else f", approved by {p['approved_by']}")
    return f"({said})" + (f": {p['note']}" if p["note"] else "")


def rows_of(parts: list[dict]) -> list[dict]:
    """The rows of SectionReviews (SPEC §5.5) for a section's parts."""
    return [{"Part": p["part"], "Label": p["label"], "Changes": p["changes"], "Note": p["note"], "ReviewedBy": p["by"],
             "ApprovedBy": p["approved_by"], "ApprovedDate": p["at"][:10], "ReviewedRelease": p["release"], "ReviewID": p["review"]}
            for p in sorted(parts, key=lambda p: PARTS.index(p["part"]))]


def named_share(now: dict) -> float:
    """The share of the bodies' area in a unit that has a name."""
    all_, named = 0.0, 0.0
    for g, a in now["polys"]:
        all_ += g.area
        named += g.area if (now["units"].get(a["symbol"]) or {}).get("name") else 0.0
    return round(named / all_, 3) if all_ else 0.0


def on_the_ground(now: dict, scale: float, client) -> dict:
    """The program's check of a section as it is now, against today's ground along its line (check.py), for its row."""
    from . import check, dem
    from .release import _along, _word

    t = np.linspace(0, 1, 400)
    ground = dem.sample_ft(client, *_along(now["line_lonlat"], t * now["length_m"], now["length_m"]))
    x, z = np.array(now["surface"], dtype=float).T
    drawn = np.interp(t * now["length_m"], x, z / FT, left=np.nan, right=np.nan)
    if (~np.isnan(ground) & ~np.isnan(drawn)).sum() < 0.5 * len(t):
        raise NotReleasable(f"{now['uid']}: there is no ground to check its approved line against")
    m = check.compare(t, drawn, ground, now["length_m"])
    m["vertical_exaggeration"] = now["facts"]["PrintedVerticalExaggeration"]
    status, level = check.verdict(m, scale), check._but_for_a_constant(t, drawn, ground, now["length_m"], m)
    allow = check.allowed(m, scale, sure_line=True, level=level)       # a person's line is as sure as there are (check.WEAK_LINES)
    return {"QACorrelation": round(m["corr_at_best_offset"], 3), "QARmseMeters": round(m["rmse_at_best_offset_ft"] * FT, 1),
            "QABiasMeters": round(m["bias_ft"] * FT, 1), "QAOffsetMeters": float(m["best_offset_m"]),
            "QAReliefMeters": round(m["dem_relief_ft"] * FT, 1), "QAPlacementStatus": "pass" if allow else _word(status),
            "QAPlacementNotes": allow["note"] if allow else "; ".join(check.reasons(m, scale)) or None}


def judged(now: dict, parts: list[dict], scale: float, client) -> dict:
    """A section with its approved parts, and what its row says of them: a person's word goes before the program's check
    (Blake, 2026-12-30), whose numbers are measured again where the placement isn't the one it had."""
    f, said = dict(now["facts"]), {p["part"]: p for p in parts}
    if now.pop("placed", False):
        f |= on_the_ground(now | {"facts": f}, scale, client)
        now["rmse_m"] = f["QARmseMeters"]
    geo = said.get("geology")
    if now.pop("geology_as", None):
        f["QANamedShare"] = named_share(now)
    if geo and geo["label"] == "good":
        f |= {"QAGeologyStatus": "pass", "QAGeologyNotes": f"approved by a reviewer {_who(geo)}"}
    elif geo:
        f |= {"QAGeologyStatus": "fail", "QAGeologyNotes": "; ".join(
            [f"found not right by a reviewer {_who(geo)}"] + ([f"measured: {f['QAGeologyNotes']}"] if f["QAGeologyNotes"] else []))}
    placed = said.get("placement", {}).get("label") == "good" or f["QAPlacementStatus"] == "pass"
    f["QAStatus"] = "pass" if placed and f["QAGeologyStatus"] == "pass" else "review"
    now["lines"] = [(g, a | {"ExtractionErrorMeters": now["rmse_m"]}) for g, a in now["lines"]]
    return now | {"facts": f, "parts": rows_of(parts)}


# ---------------------------------------------------------------- the release before, read back

def section_before(folder: Path, uid: str) -> dict | None:
    """A section of an earlier release as a reading, or None where it isn't in it."""
    from PIL import Image

    fid = uid.replace(":", "-")
    root = folder / "-".join(uid.split(":")[:2])
    path = root / "sections" / f"{fid}.json"
    if not path.exists():
        return None
    r = json.loads(path.read_text())
    png = root / r["Image"]["file"]
    with Image.open(png) as im:
        size = list(im.size)
    rows, review = r["DescriptionOfMapUnits"], r.get("Review") or {}
    facts = {"PrintedVerticalExaggeration": r["PrintedVerticalExaggeration"]} | \
        {k: v for part in ("Provenance", "QA", "Review") for k, v in (r.get(part) or {}).items() if k not in ("Reference", "Parts")}
    day = json.loads((folder / "manifest.json").read_text())["ReleaseDate"]
    facts["KeptFromRelease"] = review.get("KeptFromRelease") or day
    label, _, plate = uid.split(":")[2].partition(".")
    line = r["Line"]["coordinates"]
    model = {"uid": uid, "polys": _bodies(r["MapUnitPolys"], rows, IDENTITY), "lines": _drawn(r["ContactsAndFaults"], IDENTITY),
             "surface": r["LandSurface"]["coordinates"], "line_lonlat": line, "drawn_line": line, "length_m": float(r["LengthMeters"]),
             "rmse_m": facts["QARmseMeters"], "overlap_m2": 0.0, "gaps_m2": 0.0, "facts": facts, "units": _units(rows),
             "picture": size, "extent": r["Image"]["extent"], "png": png, "parts": review.get("Parts") or []}
    model["lines"] = [(g, a | {"ExtractionErrorMeters": model["rmse_m"]}) for g, a in model["lines"]]
    # what its ground is from: said for all of a map's sections together, or for one kept before by itself
    ground, own = next(s["Notes"] for s in r["DataSources"] if s["DataSources_ID"] == "DAS3"), f"For {uid}, kept from an earlier release: "
    ground = (ground.split(own)[1] if own in ground else ground).split(" For ngmdb:")[0]
    return {"ngmdb_id": int(uid.split(":")[1]), "label": label, "sheet_sha256": facts["SheetSHA256"], "page": facts["SheetPage"],
            "units": model["units"], "legend": [], "ground": None, "map_face": {}, "model": model,
            "ground_note": own + ground,
            # what its map was placed by, where that is a source of its own (release.build_map)
            "sources": [s for s in r["DataSources"] if re.match(r"Bureau of Land|U\.S\. Geological Survey, ", s["Source"])]} | \
        ({"_plate": plate} if plate else {})


# ---------------------------------------------------------------- all of a release's

def _still(frame: dict, reading: dict, scale: float) -> bool:
    """Whether a section lies where it did when a person said that is wrong: on the same line, at the same heights."""
    from .release import GEOD

    m = match(frame, reading)
    if m is None:
        return False
    ends = reading["line_lonlat"][0], reading["line_lonlat"][-1]
    off = max(GEOD.inv(*a[:2], *b[:2])[2] for a, b in zip(ends, frame["ends"]))
    return off <= END_MM * scale / 1000 and m[2:] == (1.0, 0.0)


def settle(conn, nid: int, recs: list[dict], sections: list[dict], reading_of, before: Path | None, out_for: dict,
           include_unverified: bool) -> dict:
    """Lays what is approved on a map's sections. `recs` are its records to be released, each with its `uid`, `reading_of` makes
    a reading of one, and `out_for` says why a section (map, label, sheet, page) is held out whatever is approved on it. Returns
    its records now, and what is to be said of it: `kept`, `renamed` and `held` sections by name, `missing` those that would
    drop out, `laid` how many parts of each kind, and `said`."""
    from .http import client as http_client

    scale = conn.execute("SELECT scale FROM maps WHERE ngmdb_id = ?", (nid,)).fetchone()["scale"]
    client = http_client()
    recs, taken, made, uids = list(recs), set(), [], {s["uid"] for s in sections}
    out = {"kept": {}, "renamed": {}, "held": {}, "missing": [], "laid": {k: 0 for k in PARTS}, "said": []}

    def without(uid: str) -> None:
        recs[:] = [r for r in recs if r["uid"] != uid]

    def count(parts: list[dict]) -> None:
        for p in parts:
            out["laid"][p["part"]] += p["label"] == "good"

    for s in sorted(sections, key=lambda s: s["uid"]):
        uid, parts = s["uid"], s["parts"]
        good = [p for p in parts if p["label"] == "good"]
        wrong = next((p for p in parts if p["part"] == "placement" and p["label"] == "not_right"), None)
        said = [p for p in parts if p is not wrong]
        why = out_for.get((nid, uid.split(":")[2].partition(".")[0], s["sheet_sha256"], s["sheet_page"]))
        if why:
            out["held"][uid] = f"approved in part ({', '.join(p['part'] for p in parts)}), and {why}"
            without(uid)
            continue

        # the section of its name first, then others on its page that no other approval names
        order = [r for r in recs if r["uid"] == uid] + [r for r in recs if r["uid"] not in uids and
                 (r["sheet_sha256"], r["page"]) == (s["sheet_sha256"], s["sheet_page"])]
        found = now = None
        for rec in (r for r in order if r["uid"] not in taken):
            reading = reading_of(rec)
            if rec["uid"] != uid and not is_it(parts[0]["result"]["frame"], reading):
                continue
            if wrong and _still(wrong["result"]["frame"], reading, scale):
                found = rec
                break
            now = lay(reading, good, scale) if good else reading if match(parts[0]["result"]["frame"], reading) else None
            if now:
                found = rec
                break
        if found is not None and now is None:
            out["held"][uid] = f"its placement was found not right by a reviewer {_who(wrong)}"
            without(found["uid"])
        elif found is not None:
            taken.add(found["uid"])
            if found["uid"] != uid:
                out["renamed"][uid] = found["uid"]
            if wrong:       # a word on a placement that has changed since is no longer about it
                out["said"].append(f"{uid}: placed otherwise since its placement was found not right in {wrong['release']}")
            found["model"] = judged(now, said, scale, client)
            found["units"] = now["units"]
            count(said)
        elif not good:
            out["said"].append(f"{uid}: a reviewer's word is on a reading that is no longer there ({', '.join(p['part'] for p in parts)})")
        else:
            why = "read otherwise since, so that what was approved can't be laid on it" if any(r["uid"] == uid for r in recs) \
                else "not among the sections that can be released from what is read now"
            old = section_before(before, uid) if before else None
            if old is None:
                out["missing"].append(f"{uid} ({', '.join(p['part'] for p in good)} approved): {why}" + (f", nor is it in {before}" if before else ""))
                continue
            licence = conn.execute("SELECT licence FROM sheets WHERE sha256 = ?", (old["sheet_sha256"],)).fetchone()
            if not include_unverified and (licence is None or licence["licence"] in UNVERIFIED):
                out["missing"].append(f"{uid}: its sheet's license is not verified, and so it can't be kept from the release before")
                continue
            in_it = {(p["Part"], p["ReviewID"]) for p in old["model"]["parts"]}
            new = [p for p in good if (p["part"], p["review"]) not in in_it]
            now = lay(old["model"], new, scale) if new else old["model"]
            if now is None:
                out["missing"].append(f"{uid}: {why}; and it can't be laid on the section in {before} either")
                continue
            rows = [r for r in old["model"]["parts"] if r["Part"] not in {p["part"] for p in said}]
            now = judged(now, said, scale, client)
            now["parts"] = sorted(rows + now["parts"], key=lambda r: PARTS.index(r["Part"]))
            made.append(old | {"model": now, "units": now["units"], "uid": uid})
            out["kept"][uid] = why
            count(said)
            without(uid)            # the new reading of that name, which it stands in for
    return out | {"recs": recs + made}


def reported(maps: list[dict], before: Path | None, log=print) -> dict:
    """What a release's manifest says of the approved parts in it, from what `settle` said of each map. Raises NotReleasable,
    with all of them, where sections with something approved would drop out."""
    missing = [w for m in maps for w in m["missing"]]
    if missing:
        raise NotReleasable("Sections with something approved on them would drop out:\n  " + "\n  ".join(missing) +
                            ("" if before else "\nGive the folder of the release before (--before), and they are kept as they were in it."))
    kept, renamed, held = ({k: v for m in maps for k, v in sorted(m[what].items())} for what in ("kept", "renamed", "held"))
    for what, them in (("kept from the release before", kept), ("released under another name", renamed), ("held out by review", held)):
        if them:
            log(f"{what}: " + "; ".join(f"{k}, {v}" for k, v in them.items()))
    for m in maps:
        for w in m["said"]:
            log(w)
    return {"ApprovedParts": {k: sum(m["laid"][k] for m in maps) for k in PARTS}, "KeptSections": kept, "RenamedSections": renamed,
            "SkippedByReview": held}
