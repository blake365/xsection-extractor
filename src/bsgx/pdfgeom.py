"""Turn PyMuPDF drawing paths into shapely geometry (PDF points, y grows downward)."""

import pymupdf
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

PT_PER_IN = 72.0
_JOIN_TOL = 0.05  # points; a gap larger than this starts a new subpath


def _cubic(p0, p1, p2, p3, n: int = 8) -> list[tuple[float, float]]:
    out = []
    for i in range(1, n + 1):
        t = i / n
        mt = 1 - t
        x = mt**3 * p0.x + 3 * mt**2 * t * p1.x + 3 * mt * t**2 * p2.x + t**3 * p3.x
        y = mt**3 * p0.y + 3 * mt**2 * t * p1.y + 3 * mt * t**2 * p2.y + t**3 * p3.y
        out.append((x, y))
    return out


def subpaths(d: dict) -> list[list[tuple[float, float]]]:
    """Split a drawing's items into point lists, one per subpath."""
    paths: list[list[tuple[float, float]]] = []
    cur: list[tuple[float, float]] = []

    def start(p) -> None:
        nonlocal cur
        if cur and (abs(cur[-1][0] - p.x) > _JOIN_TOL or abs(cur[-1][1] - p.y) > _JOIN_TOL):
            paths.append(cur)
            cur = []
        if not cur:
            cur.append((p.x, p.y))

    for it in d["items"]:
        kind = it[0]
        if kind == "l":
            start(it[1])
            cur.append((it[2].x, it[2].y))
        elif kind == "c":
            start(it[1])
            cur.extend(_cubic(it[1], it[2], it[3], it[4]))
        elif kind == "re":
            r: pymupdf.Rect = it[1]
            if cur:
                paths.append(cur)
                cur = []
            paths.append([(r.x0, r.y0), (r.x1, r.y0), (r.x1, r.y1), (r.x0, r.y1)])
        elif kind == "qu":
            q: pymupdf.Quad = it[1]
            if cur:
                paths.append(cur)
                cur = []
            paths.append([(q.ul.x, q.ul.y), (q.ur.x, q.ur.y), (q.lr.x, q.lr.y), (q.ll.x, q.ll.y)])
    if cur:
        paths.append(cur)
    return paths


def fill_geometry(d: dict):
    """Filled area of a drawing; even-odd paths XOR their rings, others union them."""
    rings = [Polygon(p).buffer(0) for p in subpaths(d) if len(p) >= 3]
    rings = [r for r in rings if not r.is_empty]
    if not rings:
        return None
    if d.get("even_odd"):
        geom = rings[0]
        for r in rings[1:]:
            geom = geom.symmetric_difference(r)
        return geom
    return unary_union(rings)


def stroke_lines(d: dict) -> list[LineString]:
    return [LineString(p) for p in subpaths(d) if len(p) >= 2]


def is_whiteish(rgb, tol: float = 0.985) -> bool:
    return rgb is not None and all(c >= tol for c in rgb[:3])
