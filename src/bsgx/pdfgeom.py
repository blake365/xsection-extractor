"""Turn PyMuPDF drawing paths into shapely geometry (PDF points, y grows downward)."""

import re
from collections.abc import Sequence

import pymupdf
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

PT_PER_IN = 72.0
_JOIN_TOL = 0.05  # points; a gap larger than this starts a new subpath
_DRAWINGS: dict[tuple, list] = {}


def page_key(page: pymupdf.Page) -> tuple:
    """A page's identity within this process, for memoising what is read from it."""
    return (id(page.parent), page.number, round(page.rect.width, 2), round(page.rect.height, 2))


def drawings(page: pymupdf.Page) -> list:
    """`page.get_drawings()`, read once per page. A plate has tens of
    thousands of paths and the list takes seconds to build; the legend,
    line-legend, face and swatch readers each asked for it again (19 times
    on UGS M-180, 62 s of its 139). Don't modify the list."""
    key = page_key(page)
    if key not in _DRAWINGS:
        _DRAWINGS[key] = page.get_drawings()
    return _DRAWINGS[key]


class DrawingsWhenAsked(Sequence):
    """A page's drawings (`drawings(page)`), read when first looked at.

    For the copies of each plate turned a quarter turn either way, on which
    sections drawn up the page are looked for: their drawings are wanted only
    once a number column on the copy has fitted an axis, and on most copies
    none does. Read up front for every copy, a map drawn in half a million
    paths (SIM-2860) held its four plates' paths three times over, 12 GB
    where the plates as printed are 7.5, and spent minutes reading them."""

    def __init__(self, page: pymupdf.Page):
        self.page = page

    def __len__(self) -> int:
        return len(drawings(self.page))

    def __getitem__(self, i):
        return drawings(self.page)[i]

    def __iter__(self):
        return iter(drawings(self.page))


_NOT_TEXT = re.compile(r"^<(?:image|/?block)\b[^\n]*\n", re.M)


def text_blocks(page: pymupdf.Page, kind: str = "dict", clip=None, flags: int | None = None) -> list[dict]:
    """The text blocks of `page.get_text(kind, clip=clip, flags=flags)` ("dict"
    or "rawdict"), without the time its image blocks take.

    PyMuPDF hands back every image on the page with the text, each encoded as
    a PNG, on every call and for a clip too: a scan laid down as 1,700 tiles
    (SIR 2007-5046's plates) took 5 s a call for text that takes 0.1 s, and
    nothing here reads the images (200 s of the core set's 2,180). Leaving the images
    out of the reading is not the same reading, though: an image between two
    words ends a line, and without it they can join ("46", "°00'" as one
    line). So the text is read both ways, which is quick, and the lines of
    the two compared (MuPDF's own listing of blocks, lines and characters);
    where they are the same the one without images is used, and where they
    are not, the slow one, as before."""
    if kind not in ("dict", "rawdict"):
        raise ValueError(kind)
    if flags is None:
        flags = pymupdf.TEXTFLAGS_RAWDICT if kind == "rawdict" else pymupdf.TEXTFLAGS_DICT
    if clip is not None:
        clip = pymupdf.Rect(clip)
    read = page.get_textpage(clip=clip, flags=flags)
    listed = read.extractXML() if flags & pymupdf.TEXT_PRESERVE_IMAGES else ""
    if "<image" in listed:      # with no image in the reading there is nothing to leave out
        bare = page.get_textpage(clip=clip, flags=flags & ~pymupdf.TEXT_PRESERVE_IMAGES)
        if _NOT_TEXT.sub("", listed) == _NOT_TEXT.sub("", bare.extractXML()):
            read = bare
    return [b for b in page.get_text(kind, clip=clip, textpage=read)["blocks"] if b["type"] == 0]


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
