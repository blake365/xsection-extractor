"""Faults and contacts in cross sections (GeMS CSxContactsAndFaults).

On born-digital (vector) plates the linework is exact: a fault is a stroke of
the weight, dash and colour the plate's legend gives for faults ("Fault—Dashed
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
from shapely.geometry import LineString, MultiLineString, Point
from shapely.ops import linemerge, unary_union

from .pdfgeom import PT_PER_IN as IN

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
    """Line symbols in a plate's legend: {"faults": [...], "contact": {...} | None}.

    An entry is a text line beginning with a line type ("Fault—…", "Thrust
    fault—…", "Contact—…") with a line sample just left of it on the same
    baseline. Entries written as "Name—description" are preferred: plates also
    carry bare "FAULT" labels in diagrams drawn with other weights.
    """
    ds = [d for d in page.get_drawings()
          if d.get("color") is not None and d["rect"].height < 14 and d["rect"].width > 3]
    faults, contacts = [], []
    for b in page.get_text("dict")["blocks"]:
        for ln in b.get("lines", []):
            txt = "".join(s["text"] for s in ln["spans"]).strip()
            if len(txt) > 200:
                continue
            fm, cm = FAULT_ENTRY.match(txt), CONTACT_ENTRY.match(txt)
            if not (fm or cm):
                continue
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
    return {"faults": faults, "contact": contact}


def merge_line_legends(legends: list[dict]) -> dict:
    """One plate's legend can serve the map's other plates."""
    faults = [f for lg in legends for f in lg["faults"]]
    contacts = [lg["contact"] for lg in legends if lg["contact"]]
    return {"faults": faults, "contact": min(contacts, key=lambda e: e["width"]) if contacts else None}


# ---------------------------------------------------------------- strokes

def _path_lines(d) -> list[LineString]:
    """A drawing's strokes as polylines (consecutive segments joined)."""
    out, cur = [], []
    for it in d["items"]:
        if it[0] == "l":
            a, b = it[1], it[2]
        elif it[0] == "c":
            a, b = it[1], it[4]
        else:
            continue
        if cur and math.dist(cur[-1], (a.x, a.y)) < 0.01:
            cur.append((b.x, b.y))
        else:
            if len(cur) >= 2:
                out.append(LineString(cur))
            cur = [(a.x, a.y), (b.x, b.y)]
    if len(cur) >= 2:
        out.append(LineString(cur))
    return [g for g in out if g.length > 0]


def section_strokes(page: pymupdf.Page, frame: pymupdf.Rect, extent_x: tuple, surface_pt: list,
                    y_base: float) -> list[dict]:
    """Strokes inside a section, without its frame, axes, ticks and land-surface
    profile."""
    surface = LineString(surface_pt) if len(surface_pt) >= 2 else None
    x0, x1 = extent_x
    out = []
    for d in page.get_drawings():
        if d.get("color") is None:
            continue
        if not frame.contains(d["rect"]):
            continue
        for g in _path_lines(d):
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
            out.append({"geom": g, "width": float(d.get("width") or 0), "rgb": _rgb(d), "pattern": _pattern(d)})
    return out


def classify_faults(strokes: list[dict], legend: dict) -> list[dict]:
    """The fault strokes among a section's strokes, each with its Type and how it
    was identified ("legend style" or "line weight")."""
    contact_w = legend["contact"]["width"] if legend["contact"] else None
    if contact_w is None and strokes:
        # the plate's commonest stroke weight, by length, stands in for contacts
        by_w: dict[float, float] = {}
        for s in strokes:
            by_w[round(s["width"], 2)] = by_w.get(round(s["width"], 2), 0) + s["geom"].length
        contact_w = max(by_w, key=by_w.get)
    contact_w = contact_w or 0.25
    out = []
    for s in strokes:
        match = None
        for f in legend["faults"]:
            same_colour = max(abs(a - b) for a, b in zip(s["rgb"], f["rgb"])) < 0.25
            if same_colour and abs(s["width"] - f["width"]) <= 0.15 and f["width"] > contact_w + 0.1:
                match = f
                break
        if match:
            out.append(s | {"Type": match["type"], "TypeAssignment": "legend style",
                            "legend_text": match["text"]})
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
    for b in page.get_text("dict", clip=frame)["blocks"]:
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
    polys = [p for p in polys if not p.is_empty]
    if not polys:
        return []
    # Polygons traced from pixels sit a pixel apart; close those slivers so the
    # outline is the section's, not every region's.
    body = unary_union([p.buffer(tol / 2) for p in polys]).buffer(-tol / 2)
    outer = body.boundary
    # Each shared edge once: the part of a polygon's boundary that lies along
    # an earlier polygon.
    parts = []
    for i in range(1, len(polys)):
        earlier = unary_union(polys[:i]).buffer(tol)
        parts += _lines(polys[i].boundary.intersection(earlier))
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
    }
