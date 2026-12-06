"""Steps 2–3 on born-digital plates: find each cross section and read its frame.

Everything here comes from the PDF's text layer and vector paths. Coordinates are
PDF points (1/72 in) with y growing downward.

A section is recognised by a pair of end labels on one baseline ("A" ... "A′",
at least 3 in apart) with a numeric elevation axis under the left label. The
same letter elsewhere on the plate, joined by a stroked line, is the section's
trace on the map face.
"""

import re
from dataclasses import asdict, dataclass

import numpy as np
import pymupdf
from shapely.geometry import LineString
from shapely.ops import unary_union

from .pdfgeom import PT_PER_IN as IN
from .pdfgeom import fill_geometry, is_whiteish, subpaths

FT_PER_M = 3.280839895

LABEL_RE = re.compile(r"^([A-H])(['′’‘`´]?)$")
NUM_RE = re.compile(r"^-?(\d{1,2},\d{3}|\d{1,5})$")
UNIT_WORDS = {"FEET": "ft", "FT": "ft", "FT.": "ft", "METERS": "m", "METRES": "m", "M": "m"}


@dataclass
class Label:
    letter: str
    primed: bool
    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def xc(self) -> float:
        return (self.x0 + self.x1) / 2

    @property
    def yc(self) -> float:
        return (self.y0 + self.y1) / 2


@dataclass
class Axis:
    x0: float
    x1: float
    y_top: float
    y_bottom: float
    a: float          # value = a + b * y   (in `unit`)
    b: float
    unit: str         # "ft" | "m"
    values: list
    max_resid: float

    def elev_ft(self, y):
        v = self.a + self.b * np.asarray(y, dtype=float)
        return v if self.unit == "ft" else v * FT_PER_M

    @property
    def ft_per_pt(self) -> float:
        return abs(self.b) * (1.0 if self.unit == "ft" else FT_PER_M)


def labels(words: list) -> list[Label]:
    out = []
    for w in words:
        m = LABEL_RE.match(w[4])
        if m:
            out.append(Label(m.group(1), bool(m.group(2)), w[0], w[1], w[2], w[3]))
    return out


def _numeric_words(words: list) -> list[tuple[tuple, float]]:
    out = []
    for i, w in enumerate(words):
        t = w[4]
        if NUM_RE.match(t):
            out.append((w, float(t.replace(",", ""))))
        elif t.upper() == "SEA" and i + 1 < len(words) and words[i + 1][4].upper() == "LEVEL":
            out.append((w, 0.0))
    return out


def _cluster(items: list, key, tol: float) -> list[list]:
    items = sorted(items, key=key)
    groups: list[list] = []
    for it in items:
        if groups and abs(key(it) - key(groups[-1][-1])) <= tol:
            groups[-1].append(it)
        else:
            groups.append([it])
    return groups


def find_axes(words: list) -> list[Axis]:
    """Vertical runs of evenly spaced numbers whose value falls as y grows."""
    nums = _numeric_words(words)
    axes: list[Axis] = []
    seen: set[frozenset] = set()
    for edge in (2, 0):  # right-aligned tick labels, then left-aligned ones
        for group in _cluster(nums, key=lambda nv: nv[0][edge], tol=0.08 * IN):
            if len(group) < 3:
                continue
            ident = frozenset(id(nv[0]) for nv in group)
            if ident in seen:
                continue
            group.sort(key=lambda nv: (nv[0][1] + nv[0][3]) / 2)
            ys = np.array([(nv[0][1] + nv[0][3]) / 2 for nv in group])
            vals = np.array([nv[1] for nv in group])
            if np.any(np.diff(vals) >= 0) or np.ptp(ys) < 0.5 * IN:
                continue
            b, a = np.polyfit(ys, vals, 1)
            resid = float(np.max(np.abs(a + b * ys - vals)))
            if resid > 0.02 * np.ptp(vals):
                continue
            seen.add(ident)
            x0 = min(nv[0][0] for nv in group)
            x1 = max(nv[0][2] for nv in group)
            unit = "ft"
            for w in words:
                u = UNIT_WORDS.get(w[4].upper())
                if u and ys[0] - 1.2 * IN <= w[1] <= ys[0] and x0 - 1.0 * IN <= w[0] <= x1 + 1.0 * IN:
                    unit = u
                    break
            axes.append(Axis(x0, x1, float(ys[0]), float(ys[-1]), float(a), float(b), unit,
                             vals.tolist(), resid))
    return axes


def _stroke_paths(drawings: list) -> list[list]:
    return [pts for d in drawings if d.get("color") is not None
            for pts in subpaths(d) if len(pts) >= 2]


def _trace_for(letter: str, cands: list[Label], strokes: list[list]) -> tuple[list, str] | None:
    """Stroked polyline joining a letter's unprimed and primed labels on the map face."""
    ups = [l for l in cands if l.letter == letter and not l.primed]
    prs = [l for l in cands if l.letter == letter and l.primed]
    best = None
    for u in ups:
        for p in prs:
            if np.hypot(p.xc - u.xc, p.yc - u.yc) < 3 * IN:
                continue  # legend symbol, not a trace
            for pts in strokes:
                for seq in (pts, pts[::-1]):
                    da = np.hypot(seq[0][0] - u.xc, seq[0][1] - u.yc)
                    db = np.hypot(seq[-1][0] - p.xc, seq[-1][1] - p.yc)
                    if da < 1.0 * IN and db < 1.0 * IN and (best is None or da + db < best[0]):
                        best = (da + db, [list(q) for q in seq])
    if best:
        return best[1], "stroke"
    # Fallback: straight line between the farthest-apart label pair.
    pairs = [(np.hypot(p.xc - u.xc, p.yc - u.yc), u, p) for u in ups for p in prs]
    pairs = [t for t in pairs if t[0] >= 3 * IN]
    if not pairs:
        return None
    _, u, p = max(pairs, key=lambda t: t[0])
    return [[u.xc, u.yc], [p.xc, p.yc]], "labels"


def find_sections(page: pymupdf.Page, n_surface: int = 600) -> list[dict]:
    words = page.get_text("words")
    labs = labels(words)
    axes = find_axes(words)
    drawings = page.get_drawings()
    sections = []
    used: set[int] = set()

    for u in [l for l in labs if not l.primed]:
        for p in [l for l in labs if l.primed and l.letter == u.letter]:
            if abs(p.yc - u.yc) > 0.35 * IN or p.xc - u.xc < 3 * IN:
                continue
            left = [ax for ax in axes
                    if u.x0 - 2.5 * IN <= ax.x1 <= u.x1 + 1.0 * IN
                    and u.yc - 0.3 * IN <= ax.y_top <= u.yc + 3.0 * IN]
            if not left:
                continue
            left.sort(key=lambda ax: (ax.unit != "ft", abs(ax.x1 - u.x0)))
            ax = left[0]
            right = [r for r in axes
                     if r is not ax and p.x0 - 1.0 * IN <= r.x0 <= p.x1 + 2.5 * IN
                     and abs(r.y_top - ax.y_top) <= 1.0 * IN]
            rax = right[0] if right else None

            frame = pymupdf.Rect(ax.x1, min(u.y0, p.y0) - 0.5 * IN,
                                 rax.x0 if rax else p.x1 + 0.5 * IN, ax.y_bottom + 0.5 * IN)
            fills = []
            for d in drawings:
                if d.get("fill") is None or is_whiteish(d["fill"]):
                    continue
                if not (frame + (-0.2 * IN, -0.2 * IN, 0.2 * IN, 0.2 * IN)).contains(d["rect"]):
                    continue
                g = fill_geometry(d)
                if g is not None and not g.is_empty:
                    fills.append((g, tuple(round(c, 4) for c in d["fill"][:3])))
            if len(fills) < 3:
                continue
            union = unary_union([g for g, _ in fills])
            sx0, _, sx1, _ = union.bounds

            xs = np.linspace(sx0 + 0.02, sx1 - 0.02, n_surface)
            surface = []
            for x in xs:
                hit = union.intersection(LineString([(x, frame.y0 - IN), (x, frame.y1 + IN)]))
                if not hit.is_empty:
                    surface.append([float(x), float(hit.bounds[1])])

            used.update({id(u), id(p)})
            sections.append({
                "label": u.letter,
                "page": page.number,
                "end_labels_pt": [[u.xc, u.yc], [p.xc, p.yc]],
                "frame_pt": [frame.x0, frame.y0, frame.x1, frame.y1],
                "extent_x_pt": [sx0, sx1],
                "axis": asdict(ax),
                "axis_right": asdict(rax) if rax else None,
                "n_fills": len(fills),
                "fill_colors": sorted({c for _, c in fills}),
                "surface_pt": surface,
                "_fills": fills,  # (shapely geometry, rgb) in page points; not serialized
            })

    others = [l for l in labs if id(l) not in used]
    strokes = _stroke_paths(drawings) if sections else []
    for s in sections:
        tr = _trace_for(s["label"], others, strokes)
        s["trace_pt"], s["trace_method"] = tr if tr else (None, None)
    return sections


def axis_from_dict(d: dict) -> Axis:
    return Axis(**d)
