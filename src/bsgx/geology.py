"""Is a section's geology read well enough for it to pass?

The 3DEP check (`check.verdict`) says a section lies where its map puts it
and that its top is the ground. It says nothing of what is drawn below the
top, and that is what the dataset is for. Since 2026-12-12 (Blake) a section
passes only if its geology passes too: `placement` is the 3DEP verdict,
`geology` this grade, and the section's status is the two together
(`combined`).

What can be measured without the answer:

- **The legend.** Names come from the map's legend; with none read, a
  section's units are symbols at best.
- **How much is named.** The share of the drawn body in a unit the legend
  names. Points on a grid over the section are each given to the smallest
  polygon they fall in: as recorded, a unit that surrounds another covers
  it (the release cuts those out, smallest first, which this matches).
- **Symbols the legend lacks.** A label read off the section and not in the
  legend: a misread label, or a legend read short.
- **Colors against names** (`namecheck`): a polygon in another unit's
  legend color, far from its own. 20802 C (one polygon labeled Till, in
  the Flaxville's orange) and 4969 B (a brown body named granite, the
  legend's brown being pꞒm) were passes.
- **How much of the line has a body under it.** 20802 C's one polygon
  lies under 1.5 km of a 6.4 km line.
- **Polygons the drawing's lines didn't divide.** A polygon with two or
  more printed labels of another unit inside it (`other_labels`, from
  `regions.label_regions`) is two units or more read as one: OF-94-591 A, a
  line drawing, is one white polygon named Ttv with Ta, Thd and Tqd printed
  in it. So is one with a label each of four or more other units, more of
  them than of its own: thin beds are labeled once (OF-59-90 D was a pass
  as one polygon named Ꞓwb over 85% of it, eleven other units' labels in
  it). Fewer than four are often a label set beside its bed. Such a
  polygon's area doesn't count as named. Where no other unit's label is
  printed inside, a line drawing read as one blank region still shows: one
  polygon of paper white over nearly all of it (OF-96-537 A, one white
  polygon named Qls under a 14 km line). A colored section can be one unit
  through most of its length; a blank one read whole is the lines not
  followed.

The map's color along the line (`name_check.map`) is not used: the map
shows surficial deposits where a section draws the bedrock under them
(99068 A), so it disagrees with sections that are right.

A reviewer's verdict on the geology (`review.geology_standing`), while it
still describes the polygons, overrides the grade: accepted passes,
rejected fails. A geology that fails does not hold a section out of a
release (Blake, 2026-12-12); a section with no unit at all still is held
out (`release.has_units`).
"""

import numpy as np
from shapely import STRtree, points
from shapely.geometry import Polygon

from . import mapmatch

LEGEND_MIN = 2           # named units the map's legend must have, as read
NAMED_MIN = 0.25         # share of the body named, under which the geology fails
NAMED_PASS = 0.75        # ... and under which it is for review (Blake, 2026-12-12)
UNLISTED_MAX = 0.10      # share of the body in symbols the legend lacks
UNDIVIDED_MAX = 0.10     # share of the body in polygons holding another unit's labels
OTHER_LABELS = 2         # printed labels of another unit that make a polygon undivided
OTHER_UNITS = 4          # ... or labels of this many other units, one each, more of them than of its own
ONE_BLANK_MAX = 0.90     # share of the body one paper-white polygon may cover
PAPER_L, PAPER_CHROMA = 88.0, 10.0   # CIELAB: a fill this light and this gray is the paper
CONTRADICTED_MAX = 0.10  # share of the color-checked area in another unit's color
COVER_MIN = 0.90         # share of the line with a body drawn under it
GRID = (400, 200)        # points along and down the section, for the shares


def undivided(p: dict) -> bool:
    """Whether a polygon has labels of other units printed in it that say it
    is more than one unit: two or more of one, or one each of four or more
    others and more of them than of its own. A label that differs from the
    polygon's symbol in its capitals alone is the same unit's, read another
    way (51842 B: TRpu printed in Trpu; the legend has one of the two)."""
    same = str(p.get("symbol") or "").casefold()
    labels = p.get("other_labels") or {}
    others = {k: n for k, n in labels.items() if k.casefold() != same}
    own = p.get("own_labels", 0) + sum(labels.values()) - sum(others.values())
    return max(others.values(), default=0) >= OTHER_LABELS or \
        len(others) >= OTHER_UNITS and sum(others.values()) > own


def shares(rec: dict) -> dict:
    """The body's area by what its polygons were given: a unit the legend
    names, a symbol the legend lacks, or nothing, and polygons that hold
    another unit's labels (undivided); and the symbols lacking."""
    units = rec.get("units") or {}
    geoms, kinds, syms, fills = [], [], [], []
    for p in rec.get("polygons") or []:
        if len(p.get("exterior") or []) < 3:
            continue
        g = Polygon(p["exterior"]).buffer(0)
        if g.is_empty or g.area <= 0:
            continue
        s = p.get("symbol")
        geoms.append(g)
        fills.append(p.get("fill_rgb"))
        kinds.append(3 if undivided(p) else 0 if s and (units.get(s) or {}).get("name") else 1 if s else 2)
        syms.append(s)
    empty = {"named": 0.0, "unlisted": 0.0, "unnamed": 0.0, "undivided": 0.0, "one_blank": 0.0,
             "unlisted_symbols": []}
    if not geoms:
        return empty
    x0 = min(g.bounds[0] for g in geoms)
    y0 = min(g.bounds[1] for g in geoms)
    x1 = max(g.bounds[2] for g in geoms)
    y1 = max(g.bounds[3] for g in geoms)
    xs = np.linspace(x0, x1, GRID[0] + 2)[1:-1]
    ys = np.linspace(y0, y1, GRID[1] + 2)[1:-1]
    gx, gy = np.meshgrid(xs, ys)
    pts = points(gx.ravel(), gy.ravel())
    hit_pt, hit_poly = STRtree(geoms).query(pts, predicate="within")
    if len(hit_pt) == 0:
        return empty
    area = np.array([g.area for g in geoms])
    # the smallest polygon a point is in is the one it shows: largest first, smallest written last
    order = np.argsort(-area[hit_poly], kind="stable")
    owner = np.full(len(pts), -1)
    owner[hit_pt[order]] = hit_poly[order]
    owner = owner[owner >= 0]
    kind = np.array(kinds)[owner]
    n = len(owner)
    lacking = sorted({syms[k] for k in set(owner.tolist()) if kinds[k] == 1})
    counts = np.bincount(owner, minlength=len(geoms))
    top = int(np.argmax(counts))
    blank = [k for k, g in enumerate(geoms) if _paper(fills[k])]
    one_blank = float(counts[top] / n) if top in blank else 0.0
    return {"named": float((kind == 0).sum() / n), "unlisted": float((kind == 1).sum() / n),
            "unnamed": float((kind == 2).sum() / n), "undivided": float((kind == 3).sum() / n),
            "one_blank": one_blank, "unlisted_symbols": lacking}


def _paper(rgb) -> bool:
    """A fill that is the paper: light and nearly without color (a line
    drawing's regions, or a colored section's blank ones). Scanned paper is
    yellowed: OF-89-431's reads (0.96, 0.95, 0.88), chroma 9."""
    if not rgb:
        return False
    L, a, b = mapmatch._lab(np.array(rgb, dtype=float).reshape(-1, 3))[0]
    return bool(L > PAPER_L and np.hypot(a, b) < PAPER_CHROMA)


def cover(rec: dict) -> float | None:
    """The share of the section's line with a polygon drawn under it."""
    d = (rec.get("profile") or {}).get("distance_m") or []
    if len(d) < 2 or d[-1] <= d[0]:
        return None
    lo, hi = float(d[0]), float(d[-1])
    spans = []
    for p in rec.get("polygons") or []:
        ext = p.get("exterior") or []
        if len(ext) >= 3:
            xs = [q[0] for q in ext]
            a, b = max(min(xs), lo), min(max(xs), hi)
            if b > a:
                spans.append((a, b))
    covered, end = 0.0, lo
    for a, b in sorted(spans):
        a = max(a, end)
        if b > a:
            covered += b - a
            end = b
    return covered / (hi - lo)


def grade(rec: dict, standing: dict | None = None) -> dict:
    """The geology grade of a section record: pass, review or fail, why, and
    the numbers it was given on. `standing` is the reviewer's word on the
    geology (`review.geology_standing`), if any."""
    legend_units = sum(1 for e in rec.get("legend") or [] if e.get("name"))
    sh = shares(rec)
    contradicted = (rec.get("name_check") or {}).get("contradicted_share")
    cov = cover(rec)
    numbers = {"legend_units": legend_units, "named_share": round(sh["named"], 3),
               "unlisted_share": round(sh["unlisted"], 3), "unlisted_symbols": sh["unlisted_symbols"],
               "undivided_share": round(sh["undivided"], 3), "one_blank_share": round(sh["one_blank"], 3),
               "contradicted_share": contradicted, "cover": round(cov, 3) if cov is not None else None}
    pct = lambda v: f"{100 * v:.0f}%"  # noqa: E731
    reasons = []
    undivided = (f"{pct(sh['undivided'])} of its area is in polygons with two or more labels of another unit, "
                 f"or labels of {OTHER_UNITS} or more others, printed in them: the drawing is not divided "
                 f"between its units") if sh["undivided"] > UNDIVIDED_MAX else None
    if legend_units < LEGEND_MIN:
        status = "fail"
        reasons.append(f"no legend read ({legend_units} named unit{'s' if legend_units != 1 else ''})")
    elif sh["named"] < NAMED_MIN:
        status = "fail"
        reasons.append(f"{pct(sh['named'])} of its area is in a unit the legend names "
                       f"(under {pct(NAMED_MIN)}: shapes without geology)")
        reasons += [undivided] if undivided else []
    else:
        if sh["named"] < NAMED_PASS:
            reasons.append(f"{pct(sh['named'])} of its area is in a unit the legend names (a pass needs {pct(NAMED_PASS)})")
        if undivided:
            reasons.append(undivided)
        if sh["one_blank"] >= ONE_BLANK_MAX:
            reasons.append(f"one blank region covers {pct(sh['one_blank'])} of the drawing: the lines between its "
                           f"units were not followed")
        if sh["unlisted"] > UNLISTED_MAX:
            reasons.append(f"{pct(sh['unlisted'])} of its area is in symbols the legend lacks: "
                           + ", ".join(sh["unlisted_symbols"][:6]))
        if contradicted is not None and contradicted > CONTRADICTED_MAX:
            worst = sorted((rec.get("name_check") or {}).get("contradicted") or [], key=lambda c: -c["area_share"])
            said = sorted({f"{c['symbol']} in {c['colour_says']}'s color" for c in worst[:3]})
            reasons.append(f"on {pct(contradicted)} of the area its color can check, the color is another unit's"
                           + (f" ({'; '.join(said)})" if said else ""))
        if cov is not None and cov < COVER_MIN:
            reasons.append(f"a body is drawn under {pct(cov)} of its line")
        status = "review" if reasons else "pass"
    verdict = (standing or {}).get("verdict")
    if verdict in ("accept", "reject"):
        who = " ".join(x for x in (f"by {standing['by']}" if standing.get("by") else "",
                                   f"on {standing['date']}" if standing.get("date") else "") if x)
        said = f"{'accepted' if verdict == 'accept' else 'rejected'} by a reviewer" + (f" ({who})" if who else "")
        if standing.get("note"):
            said += f": {standing['note']}"
        status = "pass" if verdict == "accept" else "fail"
        reasons = [said] + [f"measured: {r}" for r in reasons]
    return {"status": status, "reasons": reasons} | numbers


def combined(placement: str, geology_status: str) -> str:
    """A section's status from its placement (the 3DEP verdict) and its
    geology grade: a pass is both; a placement pass whose geology isn't is
    for review; otherwise the placement's."""
    if placement == "qa_pass":
        return "qa_pass" if geology_status == "pass" else "qa_review"
    return placement


def regrade(rec: dict, standing: dict | None = None) -> str:
    """Grade a record's geology in place and set its status; returns it.
    The record's 3DEP verdict is kept as `qa.placement` (a record made before
    there was one has it as `qa.status`)."""
    q = rec["qa"]
    q.setdefault("placement", q.get("status"))
    q.setdefault("placement_reasons", q.get("reasons", []))
    g = grade(rec, standing)
    q["geology"] = g
    q["status"] = combined(q["placement"], g["status"])
    q["reasons"] = q["placement_reasons"] + g["reasons"]
    return q["status"]
