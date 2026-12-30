"""Faults and contacts in cross sections (GeMS CSxContactsAndFaults).

On born-digital (vector) plates the linework is exact: a fault is a stroke of
the weight, dash and color the plate's legend gives for faults ("Fault—Dashed
where approximately located; dotted where concealed", next to a 1.25 pt line).
Sections don't always use the legend's exact weight (MS-36 draws its faults at
1.0 pt against a 1.25 pt legend), so a stroke clearly heavier than the plate's
contacts also counts, recorded as identified by line weight only. Heavy lines
that are not faults (the section's frame and axes, the land-surface profile)
are removed first.

Every section then gets its GeMS line layer from its unit polygons: shared
edges are contacts, or faults where a fault stroke runs along them; the top of
the section is the topographic profile; its base and ends are the cross
section boundary. A fault is its drawn stroke, clipped to the section, whether
it runs along unit edges or ends inside a unit (GeMS allows dangling faults);
contacts end where they meet it. Without stroke data (scans, folio strips)
shared edges are "contact or fault, not distinguished".
"""

import math
import re

import numpy as np
import pymupdf
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import linemerge, unary_union
from shapely.strtree import STRtree

from .pdfgeom import PT_PER_IN as IN
from .pdfgeom import drawings as page_drawings
from .pdfgeom import subpaths, text_blocks
from .raster import below_paper, near_grey, render

# Legend entries for line symbols that are faults (GeMS Type terms on the right).
FAULT_ENTRY = re.compile(
    r"^\s*(?P<kind>(?:(?:high|low)-angle\s+)?(?:normal|reverse|thrust|strike-slip|oblique-slip|detachment|"
    r"right-lateral|left-lateral)?\s*fault|thrust|shear zone)\b(?P<rest>.*)", re.I)
CONTACT_ENTRY = re.compile(r"^\s*contact\b(?P<rest>.*)", re.I)


def _rgb(d) -> tuple:
    return tuple(float(c) for c in (d.get("color") or (0, 0, 0))[:3])


def _dark(rgb) -> bool:
    return max(rgb) < 0.35


def _pattern(d) -> str:
    """solid, dashed or dotted, from a PDF dash array."""
    dashes = (d.get("dashes") or "").strip()
    nums = [float(x) for x in re.findall(r"[\d.]+", dashes.split("]")[0])] if "[" in dashes else []
    if not nums or all(n == 0 for n in nums):
        return "solid"
    on = nums[0]
    return "dotted" if on <= max(1.0, 1.5 * (d.get("width") or 0.5)) else "dashed"


def _gems_type(kind: str) -> str:
    k = re.sub(r"\s+", " ", kind.strip().lower())
    return "thrust fault" if k == "thrust" else k


def read_line_legend(page: pymupdf.Page) -> dict:
    """Line symbols in a plate's legend: {"faults": [...], "contact": {...} | None,
    "kinds": the kinds of fault any entry names, its line sample read or not}.

    An entry is a text line beginning with a line type ("Fault—…", "Thrust
    fault—…", "Contact—…") with a line sample just left of it on the same
    baseline. Entries written as "Name—description" are preferred: plates also
    carry bare "FAULT" labels in diagrams drawn with other weights.
    """
    ds = [d for d in page_drawings(page)
          if d.get("color") is not None and d["rect"].height < 14 and d["rect"].width > 3]
    faults, contacts, kinds = [], [], set()
    for b in text_blocks(page):
        for ln in b.get("lines", []):
            txt = "".join(s["text"] for s in ln["spans"]).strip()
            if len(txt) > 200:
                continue
            fm, cm = FAULT_ENTRY.match(txt), CONTACT_ENTRY.match(txt)
            if not (fm or cm):
                continue
            if fm:
                kinds.add(_gems_type(fm.group("kind")))
            r = pymupdf.Rect(ln["bbox"])
            yc = (r.y0 + r.y1) / 2
            cand = [d for d in ds if abs((d["rect"].y0 + d["rect"].y1) / 2 - yc) < 7
                    and r.x0 - 110 < d["rect"].x1 <= r.x0 + 2]
            if not cand:
                continue
            main = max(cand, key=lambda d: d["rect"].width)
            entry = {"text": txt, "width": float(main.get("width") or 0), "rgb": _rgb(main),
                     "pattern": _pattern(main), "described": bool(re.match(r"^\s*\S[^—–-]*[—–-]", txt)),
                     "page": page.number}
            if fm:
                faults.append(entry | {"type": _gems_type(fm.group("kind"))})
            else:
                contacts.append(entry | {"type": "contact"})
    if any(e["described"] for e in faults):
        faults = [e for e in faults if e["described"]]
    if any(e["described"] for e in contacts):
        contacts = [e for e in contacts if e["described"]]
    contact = min(contacts, key=lambda e: e["width"]) if contacts else None
    return {"faults": faults, "contact": contact, "kinds": kinds}


def merge_line_legends(legends: list[dict]) -> dict:
    """One plate's legend can serve the map's other plates."""
    faults = [f for lg in legends for f in lg["faults"]]
    contacts = [lg["contact"] for lg in legends if lg["contact"]]
    return {"faults": faults, "contact": min(contacts, key=lambda e: e["width"]) if contacts else None,
            "kinds": set().union(*(lg["kinds"] for lg in legends))}


# ---------------------------------------------------------------- strokes

def _path_lines(d) -> list[LineString]:
    """A drawing's strokes as polylines, Bézier curves sampled (faults sweep:
    a chord would straighten a listric fault)."""
    out = []
    for pts in subpaths(d):
        if len(pts) >= 2:
            g = LineString(pts)
            if g.length > 0:
                out.append(g)
    return out


def _duty(d) -> float:
    """The share of a dash pattern that is drawn; 1 for a solid line."""
    dashes = (d.get("dashes") or "").strip()
    nums = [float(x) for x in re.findall(r"[\d.]+", dashes.split("]")[0])] if "[" in dashes else []
    if len(nums) == 1:
        nums *= 2
    return sum(nums[::2]) / sum(nums) if sum(nums) else 1.0


def _within(g: LineString, box: tuple) -> list[LineString]:
    """The parts of a stroke inside a box (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = g.bounds
    if x0 >= box[0] and y0 >= box[1] and x1 <= box[2] and y1 <= box[3]:
        return [g]
    if x1 < box[0] or x0 > box[2] or y1 < box[1] or y0 > box[3]:
        return []
    return [part for part in _lines(g.intersection(shapely.box(*box))) if part.length > 0]


def section_strokes(page: pymupdf.Page, frame: pymupdf.Rect, extent_x: tuple, surface_pt: list,
                    y_base: float, polys: list = ()) -> list[dict]:
    """Strokes inside a section, without its frame, axes, ticks and land-surface
    profile.

    One path of a PDF can hold many strokes, all of a sheet's faults among them
    (78280 and 76910 draw them so), so a path is taken stroke by stroke, each cut
    to the section: its frame, and what its rock (`polys`) reaches above or below
    it. A stroke of a path that runs outside the frame is marked "shared"
    (`seen_faults`)."""
    surface = LineString(surface_pt) if len(surface_pt) >= 2 else None
    x0, x1 = extent_x
    top = min([frame.y0] + [p.bounds[1] for p in polys])
    bottom = max([frame.y1] + [p.bounds[3] for p in polys])
    box = (frame.x0 - 3, top - 3, frame.x1 + 3, bottom + 3)
    out = []
    for d in page_drawings(page):
        if d.get("color") is None:
            continue
        # by the numbers: a level or upright path's rectangle is empty to PyMuPDF
        r = d["rect"]
        if r.x1 < box[0] or r.x0 > box[2] or r.y1 < box[1] or r.y0 > box[3]:
            continue
        shared = not frame.contains(r)
        for g in [part for line in _path_lines(d) for part in _within(line, box)]:
            (ax, ay), (bx, by) = g.coords[0], g.coords[-1]
            vertical = abs(ax - bx) < 0.5
            horizontal = abs(ay - by) < 0.5
            # frame and axes: verticals at the section's ends, horizontals along
            # its base, short ticks off the ends
            if vertical and (min(abs(ax - x0), abs(ax - x1)) < 3 or ax < x0 - 1 or ax > x1 + 1):
                continue
            if horizontal and (abs(ay - y_base) < 3 or g.length < 0.12 * IN or max(ax, bx) <= x0 + 1
                               or min(ax, bx) >= x1 - 1):
                continue
            # the land-surface profile
            if surface is not None:
                near = sum(1 for p in g.interpolate(np.linspace(0, 1, 8), normalized=True)
                           if surface.distance(p) < 2.0)
                if near >= 7:
                    continue
            out.append({"geom": g, "width": float(d.get("width") or 0), "rgb": _rgb(d), "pattern": _pattern(d),
                        "shared": shared, "duty": _duty(d)})
    return out


SEEN_DPI = 300


def seen_faults(page: pymupdf.Page, faults: list[dict], polys: list) -> list[dict]:
    """The "shared" strokes cut to the rock, and without those the page doesn't
    show; the others as they are.

    Cut, because what runs on above the ground or below the base, chained to the
    rest of its fault, leaves the fault mostly outside the rock and
    `faults_in_body` drops all of it (70004 A). Not shown, because a clip cuts it
    off or a fill covers it (96384 A): less of it has its color under it than
    half of what its dashes should draw. Of the strokes read from whole paths on
    born-digital sections, 99.7% have it under nine tenths or more (2026-12-29)."""
    if not any(f["shared"] for f in faults):
        return faults
    rock = unary_union([p.buffer(2.0) for p in polys])
    out, doubt = [], []
    for f in faults:
        if not f["shared"]:
            out.append(f)
            continue
        for g in _lines(f["geom"].intersection(rock)):
            # not the stub a line leaves that only runs into the rock
            if g.length >= min(0.08 * IN, f["geom"].length - 0.01):
                doubt.append(f | {"geom": g})
    if not doubt:
        return out
    bounds = np.array([f["geom"].bounds for f in doubt])
    clip = pymupdf.Rect(*bounds[:, :2].min(axis=0), *bounds[:, 2:].max(axis=0)) + (-2, -2, 2, 2)
    img = render(page, SEEN_DPI, clip=clip)
    origin = (math.floor(clip.x0 * SEEN_DPI / IN), math.floor(clip.y0 * SEEN_DPI / IN))
    return out + [f for f in doubt if ink_share(img, origin, f) >= 0.5 * f["duty"]]


def ink_share(img: np.ndarray, origin: tuple, stroke: dict) -> float:
    """The share of a stroke that has its color under it in a render at SEEN_DPI
    whose first pixel is `origin`."""
    k = SEEN_DPI / IN
    g = stroke["geom"]
    pts = np.array([g.interpolate(u).coords[0] for u in np.arange(0.0, g.length, 1.0 / k)] or [g.coords[0]])
    at = np.rint(pts * k - origin).astype(int)
    colour = np.array(stroke["rgb"]) * 255
    h, w = img.shape[:2]
    hit = np.zeros(len(at), bool)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            y, x = np.clip(at[:, 1] + dy, 0, h - 1), np.clip(at[:, 0] + dx, 0, w - 1)
            hit |= np.abs(img[y, x, :3].astype(float) - colour).max(axis=1) <= 90
    return float(hit.mean())


def classify_faults(strokes: list[dict], legend: dict) -> list[dict]:
    """The fault strokes among a section's strokes, each with its Type and how it
    was identified ("legend style" or "line weight").

    A legend's kinds of fault are one line with different teeth, bars and arrows,
    which a section doesn't carry, so a stroke's style doesn't say its kind: it is
    the legend's kind only where the legends name no other, a plain "Fault"
    counting as one, and otherwise `fault`."""
    contact_w = legend["contact"]["width"] if legend["contact"] else None
    if contact_w is None and strokes:
        # the plate's commonest stroke weight, by length, stands in for contacts
        by_w: dict[float, float] = {}
        for s in strokes:
            by_w[round(s["width"], 2)] = by_w.get(round(s["width"], 2), 0) + s["geom"].length
        contact_w = max(by_w, key=by_w.get)
    contact_w = contact_w or 0.25
    kind = next(iter(legend["kinds"])) if len(legend["kinds"]) == 1 else "fault"
    out = []
    for s in strokes:
        alike = [f for f in legend["faults"]
                 if max(abs(a - b) for a, b in zip(s["rgb"], f["rgb"])) < 0.25
                 and abs(s["width"] - f["width"]) <= 0.15 and f["width"] > contact_w + 0.1]
        # and the stroke itself heavier than a contact: within the tolerance, a
        # plate's contacts matched its lightest fault entry (82819: contacts
        # 0.43 pt, "Thrust fault" 0.58; all 610 read as faults)
        if alike and s["width"] > contact_w + 0.05:
            entry = next((f for f in alike if f["type"] == kind), None)
            out.append(s | {"Type": kind, "TypeAssignment": "legend style",
                            "legend_text": entry["text"] if entry else None})
        elif _dark(s["rgb"]) and s["width"] >= max(0.9, 1.8 * contact_w) and s["geom"].length >= 0.15 * IN:
            out.append(s | {"Type": "fault", "TypeAssignment": "line weight", "legend_text": None})
    return out


def chain_faults(faults: list[dict], gap_max: float = 0.15 * IN, angle_max: float = 25.0) -> list[dict]:
    """Join a fault's pieces into one line. Dashed faults are often drawn as
    separate short strokes; pieces in a chain separated by gaps are its dashed
    part."""
    def ends(g):
        a, b = np.array(g.coords[0]), np.array(g.coords[-1])
        return a, b

    def direction(g, at_end):
        c = np.array(g.coords)
        v = (c[-1] - c[-2]) if at_end else (c[0] - c[1])
        n = np.linalg.norm(v)
        return v / n if n else v

    pieces = [dict(f) for f in faults]
    used = [False] * len(pieces)
    chains = []
    for i in range(len(pieces)):
        if used[i]:
            continue
        used[i] = True
        chain = [pieces[i]]
        for forward in (True, False):
            while True:
                tip = chain[-1] if forward else chain[0]
                g = tip["geom"]
                a, b = ends(g)
                p, dvec = (b, direction(g, True)) if forward else (a, direction(g, False))
                best, best_d, flip = None, gap_max, False
                for j, q in enumerate(pieces):
                    if used[j] or q["Type"] != tip["Type"]:
                        continue
                    qa, qb = ends(q["geom"])
                    for end_pt, rev in ((qa, False), (qb, True)):
                        dist = float(np.linalg.norm(end_pt - p))
                        qdir = (qb - qa) if not rev else (qa - qb)
                        n = np.linalg.norm(qdir)
                        if n == 0 or dist >= max(best_d, 0.3 * IN):
                            continue
                        cosang = float(np.dot(dvec, qdir / n))
                        if cosang < math.cos(math.radians(angle_max)):
                            continue
                        # a longer gap only when the next piece lies on the line's
                        # extension (the dashes at a fault's queried end)
                        off = end_pt - p
                        lateral = abs(float(off[0] * dvec[1] - off[1] * dvec[0]))
                        if dist > gap_max and (cosang < math.cos(math.radians(8)) or lateral > 3.0):
                            continue
                        if dist < best_d or best is None:
                            best, best_d, flip = j, dist, rev
                if best is None:
                    break
                used[best] = True
                q = dict(pieces[best])
                if flip:
                    q["geom"] = LineString(list(q["geom"].coords)[::-1])
                if not forward:
                    q["geom"] = LineString(list(q["geom"].coords)[::-1])
                chain.append(q) if forward else chain.insert(0, q)
        chains.append(chain)

    # Each chain becomes runs: its solid part(s) and its dashed part(s). A
    # dash is a short piece with a gap beside it; gaps are bridged into the run
    # of dashes they belong to.
    out = []
    for key, chain in enumerate(chains):
        lead = max(chain, key=lambda p: p["geom"].length)
        gap_before = [k > 0 and math.dist(chain[k - 1]["geom"].coords[-1], chain[k]["geom"].coords[0]) > 0.5
                      for k in range(len(chain))]
        gap_after = gap_before[1:] + [False]
        kinds = []
        for k, piece in enumerate(chain):
            dash = piece["geom"].length < 0.35 * IN and (gap_before[k] or gap_after[k])
            kinds.append("dashed" if dash or piece["pattern"] == "dashed" else
                         "dotted" if piece["pattern"] == "dotted" else "solid")
        runs: list[tuple[str, list]] = []
        for k, piece in enumerate(chain):
            c = list(piece["geom"].coords)
            if runs and runs[-1][0] == kinds[k]:
                runs[-1][1].extend(c if math.dist(runs[-1][1][-1], c[0]) > 0.01 else c[1:])
            else:
                if runs and kinds[k] != "solid":
                    c = [runs[-1][1][-1]] + c      # the gap into a dashed run is part of it
                elif runs and runs[-1][0] != "solid":
                    runs[-1][1].append(c[0])        # and the gap out of one
                runs.append((kinds[k], c))
        for pattern, coords in runs:
            if len(coords) < 2:
                continue
            out.append({"geom": LineString(coords), "Type": lead["Type"], "TypeAssignment": lead["TypeAssignment"],
                        "legend_text": lead["legend_text"], "width": lead["width"], "pattern": pattern,
                        "chain": key})
    return out


def drop_motion_arrows(faults: list[dict]) -> list[dict]:
    """Half-arrows showing a fault's sense of motion are drawn beside it, often
    at the fault's own weight (MS-36). A short stroke lying alongside a longer
    fault is its arrow, not another fault."""
    length = {}
    for f in faults:
        length[f["chain"]] = length.get(f["chain"], 0.0) + f["geom"].length
    keep, dropped = [], set()
    for f in sorted(faults, key=lambda f: -length[f["chain"]]):
        g = f["geom"]
        host = None
        if length[f["chain"]] < 0.5 * IN:
            for k in keep:
                if k["chain"] == f["chain"]:
                    continue
                pts = [g.interpolate(u, normalized=True) for u in (0.0, 0.5, 1.0)]
                if max(k["geom"].distance(p) for p in pts) < 0.12 * IN:
                    host = k
                    break
        if host is not None:
            if f["chain"] not in dropped:
                for k in keep:
                    if k["chain"] == host["chain"]:
                        k["motion_arrows"] = k.get("motion_arrows", 0) + 1
            dropped.add(f["chain"])
        else:
            keep.append(f)
    return keep


def annotate_faults(page: pymupdf.Page, frame: pymupdf.Rect, faults: list[dict]) -> None:
    """Names ("GRIZZLY CREEK FAULT") and queries ("?") printed beside faults."""
    lines = []
    for b in text_blocks(page, clip=frame):
        for ln in b.get("lines", []):
            txt = "".join(s["text"] for s in ln["spans"]).strip()
            if txt:
                lines.append((txt, pymupdf.Rect(ln["bbox"])))
    for f in faults:
        f.setdefault("FaultName", None)
        f.setdefault("queried", False)
    names: dict[int, str] = {}
    for txt, r in lines:
        box = LineString([(r.x0, r.y0), (r.x1, r.y1)]).envelope
        if re.search(r"\bfault\b", txt, re.I) and len(txt) < 60 and faults:
            d, f = min(((box.distance(f["geom"]), f) for f in faults), key=lambda x: x[0])
            if d < 0.4 * IN and f["chain"] not in names:
                names[f["chain"]] = re.sub(r"\s+", " ", txt)
        elif txt.strip() in ("?", "(?)") and faults:
            # the query applies to the run it sits beside (usually the dashed end)
            centre = Point((r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2)
            d, f = min(((f["geom"].distance(centre), f) for f in faults), key=lambda x: x[0])
            if d < 0.15 * IN:
                runs = [g for g in faults if g["chain"] == f["chain"]]
                dashed = [g for g in runs if g["pattern"] != "solid"]
                target = min(dashed, key=lambda g: g["geom"].distance(centre)) if dashed else f
                target["queried"] = True
    for f in faults:
        f["FaultName"] = names.get(f["chain"])


def faults_in_body(faults: list[dict], polys: list, tol: float) -> list[dict]:
    """Faults run through a section's body. A heavy stroke that mostly runs
    along the body's outline is its frame, base or profile (GMS-14 draws its
    frame at 1.5 pt and its profile at 1.0 pt); one mostly outside the body is
    annotation."""
    polys = [p for p in polys if not p.is_empty]
    if not polys:
        return faults
    body = unary_union([p.buffer(tol / 2) for p in polys]).buffer(-tol / 2)
    outline, near_body = body.boundary, body.buffer(tol)
    minx, _, maxx, _ = body.bounds
    out = []
    for f in faults:
        gx0, gy0, gx1, gy1 = f["geom"].bounds
        tall_narrow = (gx1 - gx0) < 0.12 * IN and (gy1 - gy0) > 4 * (gx1 - gx0)
        cx = (gx0 + gx1) / 2
        if tall_narrow and min(abs(cx - minx), abs(cx - maxx)) < 0.12 * IN:
            continue  # an elevation axis (with its ticks) at the section's end; fills can run under it
        pts = [f["geom"].interpolate(u, normalized=True) for u in np.linspace(0, 1, 12)]
        along = sum(1 for p in pts if outline.distance(p) < 2.5 * tol) / len(pts)
        inside = sum(1 for p in pts if near_body.contains(p)) / len(pts)
        if along < 0.7 and inside >= 0.5:
            out.append(f)
    return out


# ---------------------------------------------------------------- the GeMS layer

def _lines(geom) -> list[LineString]:
    if geom.is_empty:
        return []
    if geom.geom_type == "LineString":
        return [geom]
    if geom.geom_type in ("MultiLineString", "GeometryCollection"):
        return [g for part in geom.geoms for g in _lines(part)]
    return []


def contacts_and_faults(polys: list, surface: LineString | None, faults: list[dict], tol: float,
                        distinguished: bool) -> list[dict]:
    """GeMS lines for a section from its unit polygons and fault strokes, all in
    one isotropic coordinate system (`tol` in its units)."""
    # A traced outline can cross itself where it pinches to a point, and such a
    # polygon can't be merged with its neighbors (PP 819's check stopped on one).
    polys = [p if p.is_valid else p.buffer(0) for p in polys]
    polys = [p for p in polys if not p.is_empty]
    if not polys:
        return []
    # Polygons traced from pixels sit a pixel apart; close those slivers so the
    # outline is the section's, not every region's.
    body = unary_union([p.buffer(tol / 2) for p in polys]).buffer(-tol / 2)
    outer = body.boundary
    # Each shared edge once: the part of a polygon's boundary that lies along
    # an earlier polygon. Only earlier polygons within `tol` can lie along it,
    # so those are found through an index; merging every earlier polygon for
    # each one is the same answer at a cost that grows with the square of
    # their number (SIM 3451's section did not finish in 74 minutes).
    tree = STRtree(polys)
    parts = []
    for i in range(1, len(polys)):
        near = [polys[j] for j in sorted(tree.query(polys[i].buffer(tol))) if j < i and polys[j].distance(polys[i]) <= tol]
        if near:
            parts += _lines(polys[i].boundary.intersection(unary_union(near).buffer(tol)))
    shared = unary_union(parts).difference(outer.buffer(tol)) if parts else LineString()
    out = []

    # the section's outline: topographic profile along the top, boundary elsewhere
    band = surface.buffer(tol * 1.5) if surface is not None else None
    top = outer.intersection(band) if band is not None else LineString()
    rest = outer.difference(band) if band is not None else outer
    for g in _lines(linemerge(_lines(top))):
        if g.length >= tol:
            out.append(_line(g, "topographic profile", "land surface"))
    for g in _lines(linemerge(_lines(rest))):
        if g.length >= tol:
            out.append(_line(g, "cross section boundary", "section outline"))

    # faults: the drawn stroke itself, within the section; the shared edges it
    # runs along are the fault, not contacts, and contacts end at it
    remaining = shared
    for f in faults:
        fband = f["geom"].buffer(max(tol, f.get("width", 0)))
        remaining = remaining.difference(fband)
        for g in _lines(linemerge(_lines(f["geom"].intersection(body.buffer(tol))))):
            if g.length >= tol:
                out.append(_line(g, f["Type"], f["TypeAssignment"], fault=f))
    kind = "contact" if distinguished else "contact or fault, not distinguished"
    how = "polygon boundary, no fault stroke" if distinguished else "polygon boundary"
    for g in _lines(linemerge(_lines(remaining))):
        if g.length >= tol:
            out.append(_line(g, kind, how))
    return out


def _line(g: LineString, gems_type: str, how: str, fault: dict | None = None) -> dict:
    pattern = fault["pattern"] if fault else "solid"
    return {
        "geom": g,
        "Type": gems_type,
        "IsConcealed": "Y" if pattern == "dotted" else "N",
        "LocationConfidenceMeters": -9,
        "ExistenceConfidence": "questionable" if fault and fault.get("queried") else "unspecified",
        "IdentityConfidence": "unspecified",
        "TypeAssignment": how,
        "LineStyle": pattern if fault else None,
        "FaultName": fault.get("FaultName") if fault else None,
        "LegendText": fault.get("legend_text") if fault else None,
        "MotionArrows": fault.get("motion_arrows", 0) if fault else None,
        "Notes": f"vision model: {fault['why']}" if fault and fault.get("why") else None,
    }


# ---------------------------------------------------------------- faults on scans and strips

def linework(img: np.ndarray, thick: bool = True) -> tuple[np.ndarray, np.ndarray | None]:
    """Dark linework of an image and each pixel's stroke thickness (px), or
    None for the thickness where it isn't wanted: twelve of the fourteen
    callers threw it away, and it is the costlier half (180 s of four slow
    maps' checks)."""
    from scipy import ndimage

    dark = below_paper(img, 95, 100) & near_grey(img, 100)
    return dark, 2 * ndimage.distance_transform_edt(dark) if thick else None


def trace_fault(dark: np.ndarray, thick: np.ndarray, points, dpi: int, half_in: float = 0.08,
                bridge: float = 0.0) -> list | None:
    """The printed fault line along a model-given guide polyline, as image-pixel
    points; None if no printed line follows the guide.

    Faults sweep (listric faults flatten with depth, thrusts curve), so the
    line is traced, not fitted: stations every couple of pixels along the
    guide (extended a little past its ends), offsets across it within a
    corridor, and a dynamic-programming path that stays on dark ink (thicker
    ink weighs more: scans draw faults heavier than contacts) while moving at
    most two pixels sideways per station. The fault is the longest stretch of
    that path that stays on ink, allowing short breaks (dashes, crossings)."""
    from scipy import ndimage

    h, w = dark.shape
    P = np.asarray(points, float)
    if len(P) < 2:
        return None
    seg = np.hypot(*np.diff(P, axis=0).T)
    P = np.vstack([P[0], P[1:][seg > 0]])
    if len(P) < 2 or seg.sum() < 0.1 * dpi:
        return None
    ext = 0.15 * dpi
    t0 = (P[1] - P[0]) / np.linalg.norm(P[1] - P[0])
    t1 = (P[-1] - P[-2]) / np.linalg.norm(P[-1] - P[-2])
    P = np.vstack([P[0] - ext * t0, P, P[-1] + ext * t1])
    cum = np.r_[0.0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    step = max(1.0, dpi / 150.0)
    s = np.arange(0.0, cum[-1], step)
    xs, ys = np.interp(s, cum, P[:, 0]), np.interp(s, cum, P[:, 1])
    # tangents, smoothed over ~0.05 in so the guide's corners don't kink the normals
    win = max(3, int(0.05 * dpi / step) | 1)
    kern = np.ones(win) / win
    tx = np.convolve(np.gradient(xs), kern, mode="same")
    ty = np.convolve(np.gradient(ys), kern, mode="same")
    tn = np.hypot(tx, ty)
    tn[tn == 0] = 1.0
    nx, ny = -ty / tn, tx / tn
    K = max(3, int(half_in * dpi))
    ks = np.arange(-K, K + 1)
    X = xs[:, None] + ks[None, :] * nx[:, None]
    Y = ys[:, None] + ks[None, :] * ny[:, None]
    inside = (X >= 0) & (X <= w - 1) & (Y >= 0) & (Y <= h - 1)
    D = ndimage.map_coordinates(dark.astype(np.float32), [Y, X], order=1, mode="constant")
    T = ndimage.map_coordinates(thick.astype(np.float32), [Y, X], order=1, mode="constant")
    score = D * (1.0 + np.minimum(T, 0.03 * dpi) / (0.01 * dpi))
    score[~inside] = 0.0
    # a mild preference for the model's guide, so a continuous contact beside
    # a dashed fault doesn't win on ink alone
    score -= 0.4 * (np.abs(ks)[None, :] / K)
    # Viterbi: the best path across offsets, at most 2 px sideways per station
    n, m = score.shape
    V = score[0].copy()
    back = np.zeros((n, m), dtype=np.int32)
    idx = np.arange(m)
    lam = 0.15
    for i in range(1, n):
        best = np.full(m, -np.inf)
        arg = np.zeros(m, dtype=np.int32)
        for dk in (-2, -1, 0, 1, 2):
            shifted = np.roll(V, dk) - lam * abs(dk)        # V[k - dk]
            if dk > 0:
                shifted[:dk] = -np.inf
            elif dk < 0:
                shifted[dk:] = -np.inf
            better = shifted > best
            best[better] = shifted[better]
            arg[better] = (idx - dk)[better]
        V = best + score[i]
        back[i] = arg
    path = np.empty(n, dtype=np.int32)
    path[-1] = int(np.argmax(V))
    for i in range(n - 1, 0, -1):
        path[i - 1] = back[i, path[i]]
    rows = np.arange(n)
    px, py = X[rows, path], Y[rows, path]
    on = D[rows, path] > 0.5
    # the stretches on ink, a break of up to 0.03 in being a dash or a crossing
    gap_max = max(1, int(0.03 * dpi / step))
    runs = []
    for i in np.flatnonzero(on):
        if runs and i - runs[-1][1] <= gap_max:
            runs[-1][1] = i
        else:
            runs.append([i, i])
    if not runs:
        return None
    # A longer break, up to `bridge` inches, is crossed where it lies within the
    # guide's own length, where the model says the line goes on: the dashes of
    # many faults are further apart than 0.03 in, and only one of them was kept
    wide = max(gap_max, int(bridge * dpi / step))
    lo, hi = ext / step - gap_max, (cum[-1] - ext) / step + gap_max
    joined = [[runs[0]]]
    for run in runs[1:]:
        at = joined[-1][-1][1]
        if run[0] - at <= wide and at >= lo and run[0] <= hi:
            joined[-1].append(run)
        else:
            joined.append([run])
    stretch = max(joined, key=lambda g: g[-1][1] - g[0][0])
    a, b = stretch[0][0], stretch[-1][1]
    inked = sum(on[u:v + 1].sum() for u, v in stretch) / sum(v - u + 1 for u, v in stretch)
    if (b - a) * step < 0.15 * dpi or inked < 0.75:
        return None
    pts = np.c_[px[a:b + 1], py[a:b + 1]]
    for (_, v), (u, _) in zip(stretch, stretch[1:]):   # straight across a break
        f = np.linspace(0.0, 1.0, u - v + 1)[:, None]
        pts[v - a:u - a + 1] = pts[v - a] + f * (pts[u - a] - pts[v - a])
    # A few guide points can cut a fault's corners (a listric fault turning
    # steep near the surface), leaving part of it outside the corridor, where
    # the path slides along whatever ink is left (a contact). Cut that back,
    # then follow the ink on from both ends.
    cut = min(int(0.1 * dpi / step), len(pts) // 4)
    if cut:
        pts = pts[cut:len(pts) - cut]
    guide = LineString(np.asarray(points, float))
    span = max(2, min(int(0.04 * dpi / step), len(pts) // 3))
    head = _walk(dark, thick, pts[-1], pts[-1] - pts[max(0, len(pts) - 1 - span)], guide, dpi)
    tail = _walk(dark, thick, pts[0], pts[0] - pts[min(len(pts) - 1, span)], guide, dpi)
    pts = np.vstack([tail[::-1], pts, head]) if len(tail) or len(head) else pts
    return [tuple(p) for p in _trim_hooks(pts, dpi).tolist()]


def _trim_hooks(pts: np.ndarray, dpi: int) -> np.ndarray:
    """Cut a hook off either end: where a fault meets a contact the trace can
    turn onto it for a short way. Faults curve gradually; a turn of more than
    ~50° within the last 0.15 in (or quarter of the trace) is the contact."""
    def heading(a, b):
        v = b - a
        n = np.linalg.norm(v)
        return v / n if n else v

    for _ in range(2):
        if len(pts) < 6:
            return pts
        cum = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        total = cum[-1]
        look = min(0.15 * dpi, total / 4)
        if look < 0.02 * dpi:
            return pts
        body = heading(pts[np.searchsorted(cum, look)], pts[np.searchsorted(cum, total - look)])
        # from the end: the last point still heading the body's way
        for end in (0, 1):
            idx = range(len(pts) - 1, 0, -1) if end else range(0, len(pts) - 1)
            cut = None
            for i in idx:
                if (cum[i] if not end else total - cum[i]) > look:
                    break
                j = i + 1 if not end else i - 1
                seg = heading(pts[i], pts[j]) if not end else heading(pts[j], pts[i])
                if float(np.dot(seg, body)) < math.cos(math.radians(50)):
                    cut = i
            if cut is not None:
                pts = pts[cut + 1:] if not end else pts[:cut]
    return pts


def _walk(dark: np.ndarray, thick: np.ndarray, p, d, guide: LineString, dpi: int) -> np.ndarray:
    """Follow ink from p in direction d, a pen-length at a time: of the
    directions within 35° of the heading, the one along most ink, with a small
    cost for turning (so a crossing contact doesn't divert it); short breaks
    are stepped over. Stops where the ink ends, where the path strays more than
    0.3 in from the model's guide, or 0.08 in past the guide's ends."""
    h, w = dark.shape
    p = np.asarray(p, float)
    d = np.asarray(d, float)
    n = np.linalg.norm(d)
    if n == 0:
        return np.empty((0, 2))
    d /= n
    r = max(3.0, 0.02 * dpi)
    out = []
    angles = np.radians(np.arange(-35, 36, 5))
    for _ in range(int(3.0 * dpi / r)):
        best, best_score, best_dir = None, 0.0, None
        for reach in (r, 2 * r, 3 * r):            # breaks up to ~0.06 in
            for a in angles:
                c, s = math.cos(a), math.sin(a)
                v = np.array([c * d[0] - s * d[1], s * d[0] + c * d[1]])
                q = p + reach * v
                if not (0 <= q[0] < w - 1 and 0 <= q[1] < h - 1):
                    continue
                ts = np.linspace(0.2, 1.0, 6) if reach == r else np.linspace(0.85, 1.0, 3)
                xs = np.clip((p[0] + ts * reach * v[0]).round().astype(int), 0, w - 1)
                ys = np.clip((p[1] + ts * reach * v[1]).round().astype(int), 0, h - 1)
                ink = dark[ys, xs].mean()
                if ink < 0.6:
                    continue
                score = ink * (1.0 + min(float(thick[ys, xs].mean()), 0.03 * dpi) / (0.01 * dpi)) - 0.3 * abs(a)
                if score > best_score:
                    best, best_score, best_dir = q, score, v
            if best is not None:
                break
        if best is None or guide.distance(Point(*best)) > 0.3 * dpi:
            break
        # nor run on past the guide's ends (onto a contact the fault meets)
        at = guide.project(Point(*best))
        if at <= 0.5 or at >= guide.length - 0.5:
            end = Point(*(guide.coords[0] if at <= 0.5 else guide.coords[-1]))
            if end.distance(Point(*best)) > 0.08 * dpi:
                break
        out.append(best)
        d = 0.7 * d + 0.3 * best_dir
        d /= np.linalg.norm(d)
        p = best
    return np.array(out) if out else np.empty((0, 2))


def _heading(line: LineString, at: float, half: float) -> np.ndarray:
    """The direction `line` runs, `at` along it, over `half` pixels either way."""
    p = line.interpolate(max(0.0, at - half))
    q = line.interpolate(min(line.length, at + half))
    v = np.array([q.x - p.x, q.y - p.y])
    n = np.linalg.norm(v)
    return v / n if n else v


def _one_fault(a: np.ndarray, b: np.ndarray, dpi: int) -> np.ndarray | None:
    """Two guides as one, or None where they are two faults. One fault answered
    twice runs alongside itself, or carries on past an end. Faults that only
    meet (a branch, a steep fault ending on a thrust) leave the other to one
    side of it."""
    a, b = sorted((a, b), key=lambda p: -LineString(p).length)
    la, lb = LineString(a), LineString(b)
    if not lb.length or la.distance(lb) > 0.08 * dpi:
        return None
    step, half = 0.02 * dpi, 0.1 * dpi
    ends = np.array([a[0], a[-1]])
    before, after, off, along = [], [], 0, 0
    for s in np.arange(0.0, lb.length + step, step):
        s = min(s, lb.length)
        p = lb.interpolate(s)
        t = la.project(p)
        same = abs(float(_heading(la, t, half) @ _heading(lb, s, half))) > 0.82   # within 35 degrees
        if la.distance(p) <= 0.08 * dpi and same:
            along += 1
        elif t <= step or t >= la.length - step:
            end = 0 if t <= step else 1
            # past an end it may bend away (a listric fault does), not turn
            # off at once as another fault does
            if math.dist((p.x, p.y), ends[end]) < 0.3 * dpi and not same:
                off += 1
            (before if end == 0 else after).append((math.dist((p.x, p.y), ends[end]), (p.x, p.y)))
        else:
            off += 1
    if not along or off * step > 0.12 * dpi:
        return None
    return np.array([q for _, q in sorted(before, reverse=True)] + list(map(tuple, a))
                    + [q for _, q in sorted(after)], float)


def _merge_guides(found: list[dict], dpi: int) -> list[dict]:
    """Stacked pieces overlap, so one fault can come back once per piece: make
    those one guide (`_one_fault`). What one piece lists as two stays two, so
    that faults running close side by side aren't taken for one."""
    guides = [dict(f, points=np.asarray(f["points"], float), seen={f["from"]} if "from" in f else set())
              for f in found]
    merged = True
    while merged:
        merged = False
        for i in range(len(guides)):
            for j in range(i + 1, len(guides)):
                a, b = guides[i], guides[j]
                # one the check never answered for is left by itself: joined to another it can spoil that one's line
                apart = a["seen"] & b["seen"] or a.get("unsure") or b.get("unsure")
                pts = None if apart else _one_fault(a["points"], b["points"], dpi)
                if pts is None:
                    continue
                guides[i] = {"points": pts, "arrows": a["arrows"] or b["arrows"], "why": a["why"] or b["why"],
                             "seen": a["seen"] | b["seen"]}
                del guides[j]
                merged = True
                break
            if merged:
                break
    return guides


def _once(lines: list[LineString], dpi: int) -> list[list[LineString]]:
    """Traced lines with what two of them share left to the longer one, which
    two answers for one fault are when their guides weren't made one. For each
    line given, what is left of it."""
    taken, out = [], [[] for _ in lines]
    for i in sorted(range(len(lines)), key=lambda i: -lines[i].length):
        rest = lines[i]
        if taken:
            near = unary_union(taken)
            if rest.intersection(near).length > 0.2 * dpi:   # less is a junction or a crossing
                rest = rest.difference(near)
        out[i] = [g for g in getattr(rest, "geoms", [rest]) if g.length >= 0.1 * dpi]
        taken += [g.buffer(0.04 * dpi) for g in out[i]]
    return out


# the widest break in a dashed fault crossed inside the model's line for it
FAULT_BREAK_IN = 0.08


def _followed(dark: np.ndarray, thick: np.ndarray, points, dpi: int, bridge: float) -> LineString | None:
    """`trace_fault` along a guide, and where nothing follows it, once more in a
    wider corridor: the model's line can sit a little further off."""
    pts = (trace_fault(dark, thick, points, dpi, bridge=bridge)
           or trace_fault(dark, thick, points, dpi, half_in=0.14, bridge=bridge))
    return LineString(pts).simplify(0.01 * dpi) if pts else None


def vision_faults(img: np.ndarray, dpi: int, to_xy, model: str, rock: tuple | None = None) -> list[dict]:
    """Faults in a section image found by a vision model (vision.find_faults, which
    `rock`, the box of the image where rock is drawn, lets read a large one in
    pieces), traced along the printed line, in output coordinates via `to_xy(x, y)`."""
    from . import vision

    found = vision.find_faults(img, dpi, rock) or []
    if not found:
        return []
    dark, thick = linework(img)
    traced = []
    for g in _merge_guides(found, dpi):
        # A fault the model can't be matched to a printed line is left out:
        # wrong geometry is worse than a missed fault.
        # Traced twice: with breaks crossed, and along unbroken ink alone. Crossing
        # them can make a longer stretch elsewhere along the guide the longest,
        # and the line that was there is then lost; so both are kept, unless the
        # one is mostly the other
        across, plain = (_followed(dark, thick, g["points"], dpi, bridge) for bridge in (FAULT_BREAK_IN, 0.0))
        if across and plain and plain.intersection(across.buffer(0.04 * dpi)).length >= 0.5 * plain.length:
            plain = None
        traced += [(line, g) for line in (across, plain) if line]
    out = []
    for k, (parts, (_, g)) in enumerate(zip(_once([line for line, _ in traced], dpi), traced)):
        out += [{"geom": LineString([to_xy(x, y) for x, y in line.coords]), "Type": "fault",
                 "TypeAssignment": f"vision model ({model})", "legend_text": None, "width": 0.0,
                 "pattern": "solid", "chain": k, "motion_arrows": 1 if g["arrows"] else 0,
                 "FaultName": None, "queried": False, "why": g["why"]} for line in parts]
    return out
