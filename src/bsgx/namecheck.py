"""Do a section's unit names agree with its colors, and with the map?

Nothing checked what a section holds. Two witnesses can, where the legend
has colors:

- **The polygon's own color.** A polygon named X whose fill is another
  unit's legend color, and far from X's, was named by a label that belongs
  to a neighbor (I-2201 B: a polygon named Qyf, alluvial fan, in exactly the
  Roberts Mountains Formation's purple).
- **The map along the line.** The map's color at each point of the line,
  taken to the nearest of the section's own units, is a vote for the polygon
  at the surface there (`mapmatch.map_sides`).

The map's color is the section's color (that is what `mapmatch` measures),
so the map cannot name a polygon its own color doesn't: both go through the
same legend. What the map adds is a second reading of that color from
another part of the sheet. So this is a check, in the record as
`name_check`, and it renames nothing.

A disagreement is not always a wrong name: the map shows surficial deposits
where the section shows the bedrock under them, a legend color read from a
scan can be off (folio legends are: LESSONS.md), and the legend known here
may lack the unit the map shows.
"""

from collections import Counter, defaultdict

import numpy as np
import pymupdf
from shapely.geometry import LineString, Polygon

from . import mapmatch

NEAR = 6.0        # a fill this close (CIELAB) to a legend color is that color
FAR = 10.0        # ... and this much nearer to it than to its own unit's contradicts its name
MAP_NEAR = 12.0   # the map's tint, sampled through linework, within this of a legend color
MAP_MARGIN = 3.0  # ... and this much nearer to it than to the next
MAP_SHARE = 0.5   # the share of a polygon's surface the map's unit must cover to speak for it
PAPER_L, PAPER_CHROMA = 88.0, 10.0   # a swatch this light and gray is the paper: a unit printed uncolored


def _legend_lab(legend: list[dict]) -> tuple[list[str], np.ndarray]:
    seen = {}
    for e in legend or []:
        if e.get("fill") is not None and e.get("symbol") and e["symbol"] not in seen:
            seen[e["symbol"]] = e["fill"]
    syms = list(seen)
    if not syms:     # a legend with no colors (a map printed without color)
        return [], np.zeros((0, 3))
    return syms, mapmatch._lab(np.array([seen[s] for s in syms], dtype=float).reshape(-1, 3))


def by_colour(polygons: list[dict], syms: list[str], lab: np.ndarray) -> dict:
    """Named polygons whose fill contradicts their name: within NEAR of another
    unit's legend color and FAR nearer to it than to their own. Shares are of
    the area of named polygons whose unit has a legend color.

    A body traced under a symbol printed on it (`traced_label`) is listed where
    its color speaks for another unit, and not counted against the section: of
    forty sections with names known by eye, the name was right on 83% of the
    area where the two differed. A box in a legend is a small sample of ink and
    paper; a folio's boxes are patterned as its sections are. A name given by a body's look was right on
    46%, and counts."""
    checked = against = 0.0
    found = []
    # A unit printed uncolored (Bulletin 1042-C's quartz veins), or whose
    # box was read as white (Bulletin 1131's greenstone), has the paper for
    # its swatch, and every blank polygon is "in its color": on colored
    # scans that was half of what this flagged (2026-12-20). It speaks for
    # no polygon; its own polygons are still checked against the rest.
    paper = (lab[:, 0] > PAPER_L) & (np.hypot(lab[:, 1], lab[:, 2]) < PAPER_CHROMA)
    for k, p in enumerate(polygons):
        sym = p.get("symbol")
        if not sym or sym not in syms or not p.get("fill_rgb") or len(p.get("exterior") or []) < 3:
            continue
        area = Polygon(p["exterior"]).buffer(0).area
        dist = np.linalg.norm(lab - mapmatch._lab(np.array([p["fill_rgb"]], dtype=float))[0], axis=1)
        i = syms.index(sym)
        own = float(dist[i])
        dist[i] = np.inf
        dist[paper] = np.inf
        checked += area
        if not np.isfinite(dist).any():
            continue
        other = int(np.argmin(dist))
        if dist[other] <= NEAR and own - dist[other] >= FAR:
            against += area if p.get("symbol_how") != "traced_label" else 0.0
            found.append((area, {"polygon": k, "symbol": sym, "colour_says": syms[other],
                                 "to_own": round(own, 1), "to_other": round(float(dist[other]), 1)}))
    found.sort(key=lambda f: -f[0])
    return {"checked_area": round(checked, 1),
            "contradicted_share": round(against / checked, 3) if checked else None,
            "contradicted": [f | {"area_share": round(a / checked, 3)} for a, f in found[:12]]}


def _top_polygon(polygons: list[dict], length_m: float, n: int) -> np.ndarray:
    """The index of the polygon at the surface at n points along the section, -1 where none."""
    polys = []
    for k, p in enumerate(polygons):
        if len(p.get("exterior") or []) < 3:
            continue
        g = Polygon(p["exterior"]).buffer(0)
        if not g.is_empty:
            polys.append((g, g.bounds, k))
    out = np.full(n, -1)
    for i, d in enumerate(np.linspace(0.0, length_m, n)):
        d = min(max(d, 1.0), length_m - 1.0)
        col = LineString([(d, -1e6), (d, 1e6)])
        top = None
        for g, b, k in polys:
            if b[0] <= d <= b[2]:
                hit = g.intersection(col)
                if not hit.is_empty and (top is None or hit.bounds[3] > top[0]):
                    top = (hit.bounds[3], k)
        if top:
            out[i] = top[1]
    return out


def by_map(page: pymupdf.Page, trace_pt: list, polygons: list[dict], length_m: float,
           syms: list[str], lab: np.ndarray, turned: bool = False) -> dict | None:
    """What the map says the polygons at the surface are. Shares are of the
    section's surface, by length: `named` has a polygon with a unit; `spoken`
    is the part of that where the map's unit covers MAP_SHARE of the polygon's
    surface; `agree` the part of `spoken` where it is the polygon's unit;
    `unnamed_spoken` the part of the unnamed surface the map has a unit for."""
    pts = np.array(trace_pt, dtype=float)
    n = mapmatch.n_samples(float(np.hypot(np.diff(pts[:, 0]), np.diff(pts[:, 1])).sum()))
    sides = [mapmatch._lab(s) for s in mapmatch.map_sides(page, trace_pt, n)]
    top = _top_polygon(polygons, length_m, n)
    if turned:
        top = top[::-1]
    votes: dict[int, Counter] = defaultdict(Counter)
    span: Counter = Counter()
    for i in range(n):
        if top[i] < 0:
            continue
        span[int(top[i])] += 1
        for side in sides:
            if not np.isfinite(side[i]).all():
                continue
            dist = np.linalg.norm(lab - side[i], axis=1)
            o = np.argsort(dist)
            if dist[o[0]] <= MAP_NEAR and dist[o[1]] - dist[o[0]] >= MAP_MARGIN:
                votes[int(top[i])][syms[o[0]]] += 0.5
    if not span:
        return None
    c: Counter = Counter()
    apart = []
    for k, cnt in span.items():
        have = polygons[k].get("symbol")
        win, weight = votes[k].most_common(1)[0] if votes.get(k) else (None, 0.0)
        speaks = win is not None and weight / cnt >= MAP_SHARE
        c["surface"] += cnt
        if have:
            c["named"] += cnt
            if speaks:
                c["spoken"] += cnt
                c["agree"] += cnt * (win == have)
                if win != have:
                    apart.append((cnt, {"polygon": k, "symbol": have, "map_says": win}))
        elif speaks:
            c["unnamed_spoken"] += cnt
    apart.sort(key=lambda a: -a[0])
    share = lambda a, b: round(c[a] / c[b], 3) if c[b] else None  # noqa: E731
    return {"named": share("named", "surface"), "spoken": share("spoken", "named"), "agree": share("agree", "spoken"),
            "unnamed_spoken": round(c["unnamed_spoken"] / (c["surface"] - c["named"]), 3) if c["surface"] > c["named"] else None,
            "disagree": [a | {"surface_share": round(cnt / c["surface"], 3)} for cnt, a in apart[:12]]}


def check(polygons: list[dict], legend: list[dict], page: pymupdf.Page | None = None, trace_pt: list | None = None,
          length_m: float | None = None, turned: bool = False) -> dict | None:
    """The `name_check` of a section: its polygons against the legend's
    colors, and, given the map plate and the line on it, against the map.
    None where the legend has under two colors."""
    syms, lab = _legend_lab(legend)
    if len(syms) < 2 or not polygons:
        return None
    out = {"legend_colours": len(syms)} | by_colour(polygons, syms, lab)
    # The map is asked which of this section's own units is at the surface. A
    # section lumps formations into the group it draws (Map 180 draws Jgc where
    # its map shows Jk), so against the whole legend the map names units the
    # section never uses, and that is no disagreement.
    used = {p.get("symbol") for p in polygons}
    keep = [i for i, sym in enumerate(syms) if sym in used]
    if page is not None and trace_pt and len(keep) >= 2:
        out["map"] = by_map(page, trace_pt, polygons, length_m, [syms[i] for i in keep], lab[keep], turned)
    return out
