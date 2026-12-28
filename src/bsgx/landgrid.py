"""Where a plate lies on the ground, by the federal land survey it prints.

Many maps print no latitude and longitude we can use and do print townships:
`T. 12 N.` and `R. 20 W.` in the margins, the sections' numbers inside, and
the section lines ruled across. The Bureau of Land Management publishes where
every township and section lies (PLSS, CadNSDI), so each of them is a
measurement.

`fit` works in two steps. A number from 1 to 36 on the page may be a section's:
each lies at a section of that number if the plate lies in one of some number
of places, and where many numbers say the same place, that is the plate's
(dips and other numbers agree on none). The pattern comes again every six
miles, and the township and range labels say which. Then the plate is laid on
its ruled lines: each section line of BLM's is looked for beside where it
should be, and the page is fitted to those found (`_on_lines`)."""

import hashlib
import json
import math
import re

import numpy as np
from scipy import ndimage

from . import caches
from .config import CACHE_DIR

URL = "https://gis.blm.gov/arcgis/rest/services/Cadastral/BLM_Natl_PLSS_CadNSDI/MapServer"
SOURCE = "BLM National PLSS CadNSDI"
MILE = 1609.344
PAGE_OF = 2000              # features a reply holds at most
TURNS = (-1.0, 0.0, 1.0)    # degrees a plate can lie from upright, tried before the lines are looked for
CELL = MILE / 16
SPREAD = 0.15 * MILE        # how far a section's number is printed from its middle, usually
NEAR = 0.32 * MILE          # ... and at most
WORD_WORTH = 0.3            # what a number among the words counts for beside those a vision model read as sections
BOUNDS_WORTH = 10.0         # and all of them lying in the catalog's bounds, for this many
LABEL_WORTH = 3.0           # a township's label counts for this many numbers
OFF_MIDDLE = 0.9 * MILE     # how far a township's label is printed from its middle, usually
DPI = 100
# What a placing must have to be taken (`trusted`)
NUMBERS_LEAST = 8           # sections' numbers that agree, read by a vision model
CLEAR_BY = 3.0              # ... and it must be worth this much more than the next best place
LINES_LEAST, EACH_WAY = 24, 8   # section lines found on ink, and of those that run north and those that run east
LINES_RMS_MM = 0.6
LINES_SHARE = 0.2          # ... and of the lines that should be there, that many on ink
LABELS_LEAST = 4            # labels of townships, and of ranges, where no numbers are read (`_by_labels`)


# ---------------------------------------------------------------- BLM's grid

def _asked(c, layer: int, box: tuple, fields: str) -> list[dict]:
    """The features of a layer in a box (west, south, east, north), asked once and kept."""
    box = tuple(round(v, 3) for v in box)
    path = CACHE_DIR / "plss" / (hashlib.sha1(f"{layer}:{box}:{fields}:1".encode()).hexdigest()[:20] + ".json")
    if path.exists():
        caches.note(path)
        return json.loads(path.read_text())["features"]
    out: list[dict] = []
    while True:
        r = c.get(f"{URL}/{layer}/query", timeout=90, params={
            "where": "1=1", "geometry": ",".join(map(str, box)), "geometryType": "esriGeometryEnvelope", "inSR": 4269,
            "outSR": 4269, "outFields": fields, "f": "geojson", "returnGeometry": "true", "geometryPrecision": 6,
            "maxAllowableOffset": 0.00005, "orderByFields": "OBJECTID", "resultOffset": len(out), "resultRecordCount": PAGE_OF})
        r.raise_for_status()
        got = r.json()
        if "features" not in got:
            raise RuntimeError(f"BLM's grid: {str(got)[:200]}")
        out += [{"p": f["properties"], "g": _ring(f["geometry"])} for f in got["features"] if f.get("geometry")]
        if len(got["features"]) < PAGE_OF:
            break
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"source": SOURCE, "layer": layer, "box": box, "features": out}))
    caches.note(path)
    return out


def _ring(g: dict) -> list:
    """A feature's largest outer ring."""
    rings = [g["coordinates"][0]] if g["type"] == "Polygon" else [p[0] for p in g["coordinates"]]
    return max(rings, key=len)


class Grid:
    """The townships and sections about a map, in meters east and north on a
    transverse Mercator about its middle."""

    def __init__(self, c, bounds: dict, sheet_m: tuple = (0.0, 0.0), past_deg: float = 0.1):
        """`sheet_m`: the ground a sheet covers at its scale, across and up.
        The grid takes in that much about the bounds' middle, for they can be
        of a part of the map (map 20527's are the southern quarter)."""
        from pyproj import Transformer
        lon, lat = (bounds["west"] + bounds["east"]) / 2, (bounds["south"] + bounds["north"]) / 2
        half_x = 0.75 * sheet_m[0] / (111_320 * math.cos(math.radians(lat)))
        half_y = 0.75 * sheet_m[1] / 111_320
        w, e = min(bounds["west"] - past_deg, lon - half_x), max(bounds["east"] + past_deg, lon + half_x)
        s, n = min(bounds["south"] - past_deg, lat - half_y), max(bounds["north"] + past_deg, lat + half_y)
        crs = f"+proj=tmerc +lat_0={(s + n) / 2} +lon_0={(w + e) / 2} +k=1 +x_0=0 +y_0=0 +datum=NAD83 +units=m"
        self.to_m = Transformer.from_crs(4269, crs, always_xy=True).transform
        self.to_ll = Transformer.from_crs(crs, 4269, always_xy=True).transform
        self.sections, self.townships = [], []
        for f in _asked(c, 2, (w, s, e, n), "PLSSID,FRSTDIVNO,FRSTDIVTYP"):
            p = f["p"]
            if (p.get("FRSTDIVTYP") or "SN") != "SN" or not str(p.get("FRSTDIVNO") or "").strip().isdigit():
                continue
            xy = self._xy(f["g"])
            self.sections.append({"no": int(p["FRSTDIVNO"]), "town": p["PLSSID"], "xy": xy, "mid": _middle(xy)})
        for f in _asked(c, 1, (w, s, e, n), "PLSSID,TWNSHPNO,TWNSHPDIR,RANGENO,RANGEDIR"):
            p, xy = f["p"], self._xy(f["g"])
            try:
                self.townships.append({"t": int(p["TWNSHPNO"]), "td": p["TWNSHPDIR"], "r": int(p["RANGENO"]), "rd": p["RANGEDIR"],
                                       "id": p["PLSSID"], "xy": xy, "mid": _middle(xy)})
            except (TypeError, ValueError):
                continue

    def _xy(self, ring) -> np.ndarray:
        a = np.array(ring, float)
        return np.c_[self.to_m(a[:, 0], a[:, 1])]

    def edges(self) -> np.ndarray:
        """The section lines, a mile each: rows of x0, y0, x1, y1, each once."""
        out, seen = [], set()
        for s in self.sections:
            c = _corners(s["xy"])
            if c is None:
                continue
            for a, b in zip(c, np.roll(c, -1, axis=0)):
                if not 0.6 * MILE < math.hypot(*(b - a)) < 1.3 * MILE:
                    continue
                m = (a + b) / 2
                key = tuple(np.round(m / 150).astype(int))
                if any((key[0] + i, key[1] + j) in seen for i in (-1, 0, 1) for j in (-1, 0, 1)):
                    continue
                seen.add(key)
                out.append([*a, *b])
        return np.array(out).reshape(-1, 4)


    def town_lines(self, edges: np.ndarray) -> np.ndarray:
        """Which of the section lines are the edges of townships."""
        if not len(edges):
            return np.zeros(0, bool)
        from shapely import points
        from shapely.geometry import MultiLineString
        rims = MultiLineString([t["xy"] for t in self.townships]).buffer(120)
        from shapely import contains, prepare
        prepare(rims)
        return contains(rims, points(edges[:, :2])) & contains(rims, points(edges[:, 2:])) & contains(rims, points((edges[:, :2] + edges[:, 2:]) / 2))


def _middle(xy: np.ndarray) -> np.ndarray:
    return (xy.min(axis=0) + xy.max(axis=0)) / 2


def _corners(xy: np.ndarray) -> np.ndarray | None:
    """A section's four corners: NW, NE, SE, SW."""
    q = xy - _middle(xy)
    return np.array([xy[int(np.argmax(q @ np.array(s, float)))] for s in ((-1, 1), (1, 1), (1, -1), (-1, -1))]) if len(xy) >= 4 else None


# ---------------------------------------------------------------- what a plate prints

_LABEL = re.compile(r"^([TR])\.?(\d{1,3})\.?([NSEW])?\.?$")


def readings(words: list, seen: list | tuple = ()) -> tuple[list[tuple], list[tuple]]:
    """(numbers, labels) of a plate's words: (x, y, n, worth) for every number a
    section can have, and (x, y, "T" or "R", number, direction or None) for
    each township or range. A label is often three words, side by side or
    under each other (`T.` `13` `N.`). `seen` is what a vision model read
    (vtrace.land_words): it was asked for sections' numbers, where most of the words' are dips."""
    ws = [((w[0] + w[2]) / 2, (w[1] + w[3]) / 2, str(w[4]).strip().strip(",;:'|_-—").upper(), abs(w[3] - w[1])) for w in words]
    numbers, labels, used = [], [], set()
    digits = [(i, w) for i, w in enumerate(ws) if re.fullmatch(r"\d{1,3}\.?", w[2])]
    ways = [(i, w) for i, w in enumerate(ws) if re.fullmatch(r"[NSEW]\.?", w[2])]
    for x, y, t, h in ws:
        t = t.replace(" ", "")
        m = _LABEL.match(t)
        if m and (m[3] is None or (m[3] in "NS") == (m[1] == "T")):
            labels.append((x, y, m[1], int(m[2]), m[3]))
            continue
        if not re.fullmatch(r"[TR]\.?", t):
            continue
        tall = max(h, 6.0)
        near = [(math.hypot(w[0] - x, w[1] - y), i, w) for i, w in digits
                if (0 < w[0] - x < 5 * tall and abs(w[1] - y) < 0.7 * tall) or (0 < w[1] - y < 2.6 * tall and abs(w[0] - x) < 1.2 * tall)]
        if near:
            _, i, w = min(near)
            way = [v for _, v in ways if (v[2][0] in "NS") == (t[0] == "T") and math.hypot(v[0] - w[0], v[1] - w[1]) < 4 * tall]
            labels.append((w[0], w[1], t[0], int(w[2].strip(".")), way[0][2][0] if way else None))
            used.add(i)
    for i, w in digits:
        n = int(w[2].strip("."))
        if i not in used and 1 <= n <= 36:
            numbers.append((w[0], w[1], n, WORD_WORTH if seen else 1.0))
    for x, y, what, text in seen:
        if what == "section":
            m = re.fullmatch(r"(?:SEC(?:TION)?\.?\s*)?(\d{1,2})", text.upper())
            if m and 1 <= int(m[1]) <= 36:
                numbers = [o for o in numbers if o[2] != int(m[1]) or o[3] == 1.0 or math.hypot(o[0] - x, o[1] - y) > 12]
                numbers.append((x, y, int(m[1]), 1.0))
        else:
            m = _LABEL.match(re.sub(r"[\s,]", "", text.upper()))
            if m and (m[3] is None or (m[3] in "NS") == (m[1] == "T")):
                labels = [o for o in labels if o[2] != m[1] or math.hypot(o[0] - x, o[1] - y) > 25]
                labels.append((x, y, m[1], int(m[2]), m[3]))
    return numbers, _of_the_grid(numbers, labels)


def _of_the_grid(numbers: list, labels: list) -> list:
    """The labels that stand on the grid. A township and a range side by side
    are a place told in words, in the explanation or a title (`T. 37 S., R. 1
    W.`); one with no direction is as often a sample or a road where others have theirs; and one
    far from every section's number is another map's."""
    out = [a for a in labels if not any(b[2] != a[2] and abs(b[1] - a[1]) < 7 and abs(b[0] - a[0]) < 75 for b in labels)]
    if sum(o[4] is not None for o in out) >= 2:
        out = [o for o in out if o[4] is not None]
    sure = np.array([(x, y) for x, y, _, w in numbers if w == 1.0]).reshape(-1, 2)
    if len(sure) > 40:          # (a map may number the sections of one township to show how they run)
        lo, hi = np.percentile(sure, 3, axis=0), np.percentile(sure, 97, axis=0)
        past = np.maximum(0.25 * (hi - lo), 110)
        out = [o for o in out if (lo - past < o[:2]).all() and (o[:2] < hi + past).all()]
    return out


# ---------------------------------------------------------------- the place

def _votes(grid: Grid, numbers: list, labels: list, m_per_pt: float, turn: float, about: tuple, bounds: dict | None = None,
           centered: bool = False) -> list[dict]:
    """The best places of a page at one scale and turn, best first: where its
    point `about` lies ("x", "y" in the grid's meters), how many numbers agree
    ("n") and labels ("l"), and what they are worth together. `centered`: a
    label is taken to stand at the middle of its township, where most are
    printed, and not only somewhere in it."""
    mids = {n: np.array([s["mid"] for s in grid.sections if s["no"] == n]).reshape(-1, 2) for n in range(1, 37)}
    allm = np.vstack([v for v in mids.values() if len(v)])
    x0, y0 = allm.min(axis=0) - 3 * MILE
    x1, y1 = allm.max(axis=0) + 3 * MILE
    nx, ny = int((x1 - x0) / CELL) + 1, int((y1 - y0) / CELL) + 1
    co, si = math.cos(math.radians(turn)), math.sin(math.radians(turn))

    def ground(x, y):
        dx, dy = (x - about[0]) * m_per_pt, -(y - about[1]) * m_per_pt
        return np.array([dx * co - dy * si, dx * si + dy * co])
    votes = np.zeros((ny, nx), np.float32)
    at = [(ground(x, y), n, w) for x, y, n, w in numbers]
    for g, n, w in at:
        q = ((mids[n] - g - (x0, y0)) / CELL).astype(int)
        ok = (q[:, 0] >= 0) & (q[:, 0] < nx) & (q[:, 1] >= 0) & (q[:, 1] < ny)
        votes[q[ok, 1], q[ok, 0]] += w      # (one number votes once for a place)
    s = SPREAD / CELL
    score = ndimage.gaussian_filter(votes, s, mode="constant") * (2 * math.pi * s * s)
    # a township's label lies in its row of townships, a range's in its column
    named = np.zeros_like(score)
    lab = [(ground(x, y), k, n, d) for x, y, k, n, d in labels]
    for g, k, n, d in lab:
        axis, no, way = (1, "t", "td") if k == "T" else (0, "r", "rd")
        line = np.zeros(ny if axis else nx, np.float32)
        for t in grid.townships:
            if t[no] == n and (d is None or t[way] == d):
                lo, hi = t["xy"][:, axis].min() - g[axis], t["xy"][:, axis].max() - g[axis]
                o = y0 if axis else x0
                if centered:
                    line = np.maximum(line, np.exp(-0.5 * ((o + (np.arange(len(line)) + 0.5) * CELL - (lo + hi) / 2) / OFF_MIDDLE) ** 2).astype(np.float32))
                else:
                    line[max(0, int((lo - o) / CELL)):max(0, int((hi - o) / CELL) + 1)] = 1
        named += line[:, None] if axis else line[None, :]
    total = score + LABEL_WORTH * named
    if bounds:
        # The catalog says roughly where the map is, and so which of the places six miles apart.
        bx, by = grid.to_m([bounds["west"], bounds["east"], bounds["west"], bounds["east"]],
                           [bounds["south"], bounds["south"], bounds["north"], bounds["north"]])
        box = (min(bx), max(bx), min(by), max(by))
        some = at if at else [(g, 0, 1.0) for g, *_ in lab]
        some = some[::max(1, len(some) // 60)]
        X, Y = x0 + (np.arange(nx) + 0.5) * CELL, y0 + (np.arange(ny) + 0.5) * CELL
        inx = np.array([(X + g[0] > box[0]) & (X + g[0] < box[1]) for g, *_ in some], np.float32)
        iny = np.array([(Y + g[1] > box[2]) & (Y + g[1] < box[3]) for g, *_ in some], np.float32)
        total += BOUNDS_WORTH * (iny.T @ inx) / len(some)
    out = []
    for _ in range(4):
        j, i = np.unravel_index(int(np.argmax(total)), total.shape)
        if total[j, i] <= 0:
            break
        X, Y = x0 + (i + 0.5) * CELL, y0 + (j + 0.5) * CELL
        out.append({"x": X, "y": Y, "turn": turn, "m_per_pt": m_per_pt, "about": about, "worth": float(total[j, i]),
                    "n": sum(w == 1.0 and bool(len(mids[n]) and np.hypot(*(mids[n] - g - (X, Y)).T).min() < NEAR) for g, n, w in at),
                    "l": int(round(float(named[j, i])))})
        r = int(0.75 * MILE / CELL)
        total[max(0, j - r):j + r + 1, max(0, i - r):i + r + 1] = 0
    return out


def _affine(place: dict) -> np.ndarray:
    """A place as the 2 by 3 matrix from (x, y, 1) of the page to meters."""
    k, (ax, ay) = place["m_per_pt"], place["about"]
    co, si = math.cos(math.radians(place["turn"])) * k, math.sin(math.radians(place["turn"])) * k
    M = np.array([[co, si, 0.0], [si, -co, 0.0]])
    M[:, 2] = np.array([place["x"], place["y"]]) - M[:, :2] @ (ax, ay)
    return M


def _numbers_fit(grid: Grid, numbers: list, M: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The numbers near a section of their own by a placement: (their page points, those sections' middles)."""
    by = {n: np.array([s["mid"] for s in grid.sections if s["no"] == n]).reshape(-1, 2) for n in range(1, 37)}
    P, G = [], []
    sure = max((o[3] for o in numbers), default=1.0)
    for x, y, n, w in numbers:
        if w < sure:
            continue
        g = M @ (x, y, 1.0)
        if len(by[n]):
            d = np.hypot(*(by[n] - g).T)
            if d.min() < NEAR:
                P.append((x, y))
                G.append(by[n][int(d.argmin())])
    return np.array(P).reshape(-1, 2), np.array(G).reshape(-1, 2)


def _similar(P: np.ndarray, G: np.ndarray) -> np.ndarray:
    """The turn, size and shift that lay page points on the ground's best."""
    p0, g0 = P.mean(axis=0), G.mean(axis=0)
    a, b = (P - p0) * (1, -1), G - g0
    d = (a ** 2).sum()
    c, s = (a * b).sum() / d, (a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum() / d
    M = np.array([[c, s, 0.0], [s, -c, 0.0]])
    M[:, 2] = g0 - M[:, :2] @ p0
    return M


def _dark(page) -> np.ndarray:
    """How much darker each pixel is than what is about it, in any color: land lines are often red or brown."""
    import cv2

    from bsgx.raster import render
    img = render(page, DPI).min(axis=2)
    back = cv2.medianBlur(img, 15).astype(np.float32)
    return np.clip(back - img, 0, 80)


def _on_lines(page, edges: np.ndarray, M: np.ndarray, m_per_pt: float, dark: np.ndarray) -> tuple[np.ndarray, dict]:
    """A placement moved onto the section lines the plate rules: (the matrix,
    {"lines": how many of the grid's lie on ink, "of", "rms_mm", "upright", "level"}).
    Each mile of line is looked for beside where it should be, the page
    fitted to those found, and again nearer."""
    k = DPI / 72.0
    r = page.rect

    def on_page(M, E):
        inv = np.linalg.inv(np.vstack([M, [0, 0, 1]]))[:2]
        return np.stack([E[:, :2] @ inv[:, :2].T + inv[:, 2], E[:, 2:] @ inv[:, :2].T + inv[:, 2]], axis=1)
    q = on_page(M, edges)
    inside = ((q > (r.x0, r.y0)) & (q < (r.x1, r.y1))).all(axis=(1, 2))
    E = edges[inside]
    info = {"lines": 0, "of": int(len(E)), "rms_mm": None, "upright": 0, "level": 0}
    if len(E) < 6:
        return M, info
    q = q[inside]
    mile = MILE / m_per_pt
    t = np.linspace(0.06, 0.94, int(min(160, max(30, 0.9 * mile * k))))
    kept = None
    for step, (reach, free) in enumerate(((0.14, False), (0.08, False), (0.05, True), (0.03, True))):
        q = on_page(M, E)
        d = q[:, 1] - q[:, 0]
        u = d / np.hypot(*d.T)[:, None]
        nrm = np.c_[-u[:, 1], u[:, 0]]
        half = max(reach * mile, 3.0)
        off = np.arange(-half, half + 0.01, 0.5 / k * 1.0)
        pts = q[:, 0][:, None, None] + d[:, None, None] * t[None, None, :, None] + nrm[:, None, None] * off[None, :, None, None]
        ink = ndimage.map_coordinates(dark, [(pts[..., 1] - r.y0) * k, (pts[..., 0] - r.x0) * k], order=1, mode="constant")
        prof = np.minimum(ink, 40).mean(axis=2)       # (a thick letter is no more than a line)
        prof = ndimage.uniform_filter1d(prof, 3, axis=1)
        level = np.median(prof, axis=1)
        dev = 1.5 * np.median(np.abs(prof - level[:, None]), axis=1) + 0.7
        best = prof.argmax(axis=1)
        clear = (prof.max(axis=1) - level) / dev
        good = (clear > 4.0) & (prof.max(axis=1) - level > 3.0) & (best > 0) & (best < len(off) - 1)
        if good.sum() < 6:
            break
        found = off[best]
        # each says how far the page's point is from the line, across it: solved for the page's own small move
        mid = q.mean(axis=1)
        c0 = mid.mean(axis=0)
        z = (mid - c0) / 500.0
        n = nrm
        if free and good.sum() >= 24:
            A = np.c_[n[:, 0], n[:, 1], n[:, 0] * z[:, 0], n[:, 0] * z[:, 1], n[:, 1] * z[:, 0], n[:, 1] * z[:, 1]]
        else:
            A = np.c_[n[:, 0], n[:, 1], n[:, 0] * z[:, 0] + n[:, 1] * z[:, 1], n[:, 1] * z[:, 0] - n[:, 0] * z[:, 1]]
        w = good * np.minimum(clear, 12.0)
        for _ in range(12):
            sol = np.linalg.lstsq(A * w[:, None], found * w, rcond=None)[0]
            res = np.abs(found - A @ sol)
            s = max(1.5 * float(np.median(res[good])), 0.4)
            w = good * np.minimum(clear, 12.0) / (1 + (res / s) ** 2)
        if A.shape[1] == 6:
            L = np.array([[sol[2], sol[3]], [sol[4], sol[5]]]) / 500.0
        else:
            L = np.array([[sol[2], -sol[3]], [sol[3], sol[2]]]) / 500.0
        # a page point p of the placement so far belongs at p + move(p): so the new placement takes p + move(p) to M p
        F = np.vstack([np.c_[np.eye(2) + L, sol[:2] - L @ c0], [0, 0, 1]])
        M = M @ np.linalg.inv(F)
        on = good & (res < max(3 * s, 1.2))
        level_line = np.abs(u[:, 0]) > 0.7
        kept = {"lines": int(on.sum()), "of": int(len(E)), "rms_mm": round(float(np.sqrt((res[on] ** 2).mean())) / 72 * 25.4, 2) if on.any() else None,
                "upright": int((on & ~level_line).sum()), "level": int((on & level_line).sum())}
    return M, kept or info


def _labels_off(grid: Grid, labels: list, M: np.ndarray) -> dict:
    """How far the labels stand from their townships' middles by a placement,
    in miles: {"T": (mean, its error, how many), "R": ...}. A placing a mile
    off along the lines shows here and nowhere else."""
    out = {}
    for k, axis, no, way in (("T", 1, "t", "td"), ("R", 0, "r", "rd")):
        d = []
        for x, y, kind, n, w in labels:
            mids = [t["mid"] for t in grid.townships if t[no] == n and (w is None or t[way] == w)]
            if kind != k or not mids:
                continue
            g = M @ (x, y, 1.0)
            near = min(mids, key=lambda m: abs(m[axis] - g[axis]) + 0.05 * abs(m[1 - axis] - g[1 - axis]))
            d.append((g[axis] - near[axis]) / MILE)
        d = [v for v in d if abs(v) < 4]
        mid = float(np.median(d)) if d else 0.0
        out[k] = (mid, 1.25 * 1.48 * float(np.median(np.abs(np.array(d) - mid))) / math.sqrt(len(d)), len(d)) if len(d) > 2 else (0.0, 9.0, len(d))
    return out


def _labels_place(grid: Grid, labels: list, M: np.ndarray) -> np.ndarray:
    """A placement shifted to where the labels stand at the middle of their townships, by the median of each way's."""
    for _ in range(3):
        off = _labels_off(grid, labels, M)
        M = M.copy()
        M[0, 2] -= off["R"][0] * MILE
        M[1, 2] -= off["T"][0] * MILE
    return M


def _best_mile(page, grid: Grid, edges: np.ndarray, labels: list, M: np.ndarray, m_per_pt: float, dark: np.ndarray) -> tuple[np.ndarray, dict]:
    """The lines tried from about where the labels put the page: they repeat
    every mile, so of the places that have nearly as many of them on ink as
    the best, the one whose labels stand nearest the middles is taken."""
    M = _labels_place(grid, labels, M)
    towns = grid.town_lines(edges)
    got = []
    for e in (edges, edges[towns]):
        for dx in (-0.8, -0.4, 0.0, 0.4, 0.8):
            for dy in (-0.8, -0.4, 0.0, 0.4, 0.8):
                at = M.copy()
                at[:, 2] += (dx * MILE, dy * MILE)
                at, info = _on_lines(page, e, at, m_per_pt, dark)
                if min(info["upright"], info["level"]) >= EACH_WAY and info["rms_mm"] <= LINES_RMS_MM:
                    off = _labels_off(grid, labels, at)
                    got.append((info["lines"] / info["of"], math.hypot(off["T"][0], off["R"][0]), at, info))
        if got and max(g[0] for g in got) > 0.25:
            break
        # (a map at a small scale rules its townships only)
    if not got:
        return M, {"lines": 0, "of": int(len(edges)), "rms_mm": None, "upright": 0, "level": 0}
    most = max(g[0] for g in got)
    _, _, M, info = min((g for g in got if g[0] >= 0.8 * most), key=lambda g: g[1])
    return M, info | {"share": round(info["lines"] / info["of"], 2)}


PAIRS_LEAST = 5             # township lines named by the two labels astride them that agree, two or more each way
PAIRS_RMS_MM = 1.5          # ... within this of where BLM has them, on the map,
PAIRS_OFF_MM = 3.0          # ... and none further than this
PAIRS_SCALE = 0.04          # ... at a scale this near one the plate can be at


def _pairs(labels: list) -> list[tuple]:
    """The township lines a map names by a label on either side of them, `R. 22 E. | R. 23 E.` over a line
    or `T. 28 S.` above and `T. 29 S.` under it: (x, y, "T" or "R", the lower number, direction).
    Such a pair says where the line is, and a label by itself only which township it is in."""
    out = []
    for i, a in enumerate(labels):
        for b in labels[i + 1:]:
            if a[2] != b[2] or a[4] != b[4] or a[4] is None or abs(a[3] - b[3]) != 1:
                continue
            dx, dy = abs(a[0] - b[0]), abs(a[1] - b[1])
            if (dx < 80 and dy < 8) if a[2] == "R" else (dy < 32 and dx < 40):
                out.append(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, a[2], min(a[3], b[3]), a[4]))
    return out


def by_pairs(grid: Grid, words: list, seen: list | tuple, scales: list[float], hold: tuple | None = None) -> dict | None:
    """The place the pairs of labels astride township lines give a page (`_pairs`), as `fit` gives its own, or
    None. `hold`: a point that must lie among them, on a plate of two maps. OF-66-21's maps of the Kern
    River fan print nothing else, and were laid 21 mm off on the edge of their content."""
    labels = [o for o in readings(words)[1] if o[4]]        # (with those the model read all kept: readings has one to a place)
    for x, y, what, text in seen:
        m = _LABEL.match(re.sub(r"[\s,]", "", text.upper())) if what == "town" else None
        if m and m[3] and (m[3] in "NS") == (m[1] == "T"):
            labels = [o for o in labels if o[2:4] != (m[1], int(m[2])) or math.hypot(o[0] - x, o[1] - y) > 25]
            labels.append((x, y, m[1], int(m[2]), m[3]))
    pairs = _pairs(labels)
    if len(pairs) < PAIRS_LEAST:
        return None
    lines = {}      # each pair's line: the townships' edges it can be, as (middle along it, where it is)
    for x, y, k, n, d in pairs:
        axis, no, way = (1, "t", "td") if k == "T" else (0, "r", "rd")
        # the side of township n that n + 1 lies on
        side = 1 if d in ("E", "N") else -1
        lines[k, n, d] = np.array([(t["mid"][1 - axis], t["xy"][:, axis].max() if side > 0 else t["xy"][:, axis].min())
                                   for t in grid.townships if t[no] == n and t[way] == d]).reshape(-1, 2)
    pairs = [p for p in pairs if len(lines[p[2:]])]

    def rows(use, M):
        A, b = [], []
        for x, y, k, n, d in use:
            at = lines[k, n, d]
            v = float(np.median(at[:, 1]))
            if M is not None:       # the edge of the township nearest along the line
                g = M @ (x, y, 1.0)
                v = float(at[np.argmin(np.abs(at[:, 0] - g[1 if k == "R" else 0])), 1])
            A.append([x, y, 1, 0] if k == "R" else [-y, x, 0, 1])
            b.append(v)
        return np.array(A, float), np.array(b)

    def solved(use, M):
        A, b = rows(use, M)
        p, q, tx, ty = np.linalg.lstsq(A, b, rcond=None)[0]
        return np.array([[p, q, tx], [q, -p, ty]])

    def off(M):
        A, b = rows(pairs, M)
        return np.abs(A @ (M[0, 0], M[0, 1], M[0, 2], M[1, 2]) - b)

    best = None
    R, T = [p for p in pairs if p[2] == "R"], [p for p in pairs if p[2] == "T"]
    for r1 in R:
        for r2 in R:
            if r2[2:] == r1[2:]:
                continue
            for t1 in T:
                # to begin with, upright
                (_, e), (_, w), (_, nn) = [(p, float(np.median(lines[p[2:]][:, 1]))) for p in (r2, r1, t1)]
                k = (e - w) / (r2[0] - r1[0]) if abs(r2[0] - r1[0]) > 1 else 0.0
                if k <= 0:
                    continue
                M = np.array([[k, 0.0, w - k * r1[0]], [0.0, -k, nn + k * t1[1]]])
                scale = math.hypot(M[0, 0], M[0, 1]) * 72 / 0.0254
                near = min(scales, key=lambda s: abs(scale / s - 1))
                if abs(scale / near - 1) > 2 * PAIRS_SCALE or abs(math.degrees(math.atan2(M[0, 1], M[0, 0]))) > 6:
                    continue
                mm = near / 1000.0
                for _ in range(3):
                    use = [p for p, o in zip(pairs, off(M)) if o <= PAIRS_OFF_MM * mm * (1.5 if _ == 0 else 1)]
                    if min(len({p[3] for p in use if p[2] == k}) for k in "RT") < 2 or len({p[2:] for p in use}) < PAIRS_LEAST:
                        break
                    M = solved(use, M)
                else:
                    o = np.array([v for p, v in zip(pairs, off(M)) if p in use])
                    scale = math.hypot(M[0, 0], M[0, 1]) * 72 / 0.0254
                    rms = float(np.sqrt((o ** 2).mean())) / mm
                    if rms > PAIRS_RMS_MM or o.max() > PAIRS_OFF_MM * mm or abs(scale / near - 1) > PAIRS_SCALE:
                        continue
                    if hold is not None:
                        q = np.array([p[:2] for p in use])
                        lo, hi = q.min(axis=0), q.max(axis=0)
                        if ((np.array(hold) < lo - 0.25 * (hi - lo)) | (np.array(hold) > hi + 0.25 * (hi - lo))).any():
                            continue
                    if best is None or (len(use), -rms) > (best["pairs"], -best["rms_mm"]):
                        best = {"M": M, "scale": near, "pairs": len(use), "rms_mm": round(rms, 2), "numbers": 0, "of_numbers": 0,
                                "labels": 2 * len(use), "of_labels": len(labels), "lines": 0, "of": 0}
    return best


def _by_labels(f: dict) -> bool:
    """Whether the labels alone say which mile a placing is at: four or more
    each way, their mean known to a sixth of a mile and within a third of the
    middle."""
    return f.get("share", 0) >= LINES_SHARE and all(n >= LABELS_LEAST and err <= 0.17 and abs(mean) <= 0.33 for mean, err, n in f["labels_off"].values())


def trusted(f: dict) -> bool:
    """Whether a fit is enough to place a plate by. Of 44 plates placed well
    already and tried without their coordinates (2026-12-25), it takes 29, all in the right
    place: half within 0.9 mm of it at the middle of its lines, the furthest 3.0."""
    if f.get("pairs"):
        return True             # (`by_pairs` gives only what is enough)
    on_lines = (f["lines"] >= LINES_LEAST or f["lines"] >= LINES_LEAST / 2 and f["lines"] >= f["of"] / 2) and \
        min(f["upright"], f["level"]) >= EACH_WAY and f["rms_mm"] <= LINES_RMS_MM
    by_numbers = f["numbers"] >= max(NUMBERS_LEAST, 0.4 * f["of_numbers"]) and f["clear_by"] >= CLEAR_BY
    return on_lines and (by_numbers or _by_labels(f))


def fit(page, words: list, grid: Grid, scales: list[float], seen: list | tuple = (),
        bounds: dict | None = None) -> dict | None:
    """The place the land grid gives a page, or None: {"M": page points to the
    grid's meters, "scale", "numbers", "labels", "next": what the next best
    place is worth against this one's, and `_on_lines`' account}."""
    numbers, labels = readings(words, seen)
    if not grid.sections or len(numbers) + len(labels) < 5:
        return None
    r = page.rect
    about = (r.x0 + r.width / 2, r.y0 + r.height / 2)
    if numbers:
        about = tuple(np.median(np.array([(x, y) for x, y, *_ in numbers]), axis=0))
    centered = sum(o[3] == 1.0 for o in numbers) < NUMBERS_LEAST
    if centered:
        numbers = [o for o in numbers if o[3] == 1.0 and seen]
        about = tuple(np.median(np.array([o[:2] for o in labels]), axis=0)) if labels else about
    if len(numbers) + len(labels) < 5:
        return None
    found = [p | {"scale": s} for s in scales for turn in TURNS
             for p in _votes(grid, numbers, labels, s * 0.0254 / 72, turn, about, bounds, centered)]
    if not found:
        return None
    found.sort(key=lambda p: -p["worth"])
    top = found[0]
    apart = [p for p in found if math.hypot(p["x"] - top["x"], p["y"] - top["y"]) > 0.7 * MILE and p["scale"] == top["scale"]]
    M = _affine(top)
    for _ in range(3):
        P, G = _numbers_fit(grid, numbers, M)
        if len(P) < 6 or np.ptp(P, axis=0).min() * top["m_per_pt"] < 1.5 * MILE:
            break
        M = _similar(P, G)
    coarse = M
    edges = grid.edges()
    _, G = _numbers_fit(grid, numbers, M)
    if len(G) >= 6 and len(edges):
        # the lines about the sections whose numbers were read: the rest of the page need have none
        mid = (edges[:, :2] + edges[:, 2:]) / 2
        edges = edges[np.array([np.hypot(*(G - m).T).min() < 1.2 * MILE for m in mid])]
    elif len(edges) and labels:
        # as far as the labels stand about the map
        q = np.array([M @ (*o[:2], 1.0) for o in labels])
        mid = (edges[:, :2] + edges[:, 2:]) / 2
        edges = edges[((mid > q.min(axis=0) - MILE) & (mid < q.max(axis=0) + MILE)).all(axis=1)]
    dark = _dark(page)
    M, info = _best_mile(page, grid, edges, labels, M, top["m_per_pt"], dark) if centered else _on_lines(page, edges, M, top["m_per_pt"], dark)
    return {"M": M, "coarse": coarse, "scale": top["scale"], "numbers": top["n"], "of_numbers": sum(o[3] == 1.0 for o in numbers), "labels": top["l"], "of_labels": len(labels),
            "labels_off": _labels_off(grid, labels, M),
            "worth": round(top["worth"], 1), "clear_by": round(top["worth"] - (apart[0]["worth"] if apart else 0.0), 1)} | info


# ---------------------------------------------------------------- as a map face

def shows_townships(words: list) -> bool:
    """Whether a plate's words look to have townships or ranges among them: what says to ask a vision model for them."""
    _, labels = readings(words)
    bare = sum(bool(re.fullmatch(r"[TR]\.", str(w[4]).strip())) for w in words)
    return len(labels) + bare >= 2


def as_face(f: dict, page, grid: Grid, words: list, seen: list) -> dict:
    """A fit as a map face on NAD83: the box of the page the grid's numbers and
    labels take up, and its corners' longitudes and latitudes, put so that
    what lies between them (`georef.PageToLonLat`) is off the least."""
    numbers, labels = readings(words, seen)
    P = np.array([o[:2] for o in numbers if o[3] == 1.0 and seen] + [o[:2] for o in labels])
    r = page.rect
    x0, y0 = np.maximum(P.min(axis=0) - 72, (r.x0, r.y0))
    x1, y1 = np.minimum(P.max(axis=0) + 72, (r.x1, r.y1))
    u, v = (a.ravel() for a in np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, 9)))
    at = np.c_[x0 + u * (x1 - x0), y0 + v * (y1 - y0), np.ones(len(u))] @ f["M"].T
    lonlat = np.c_[grid.to_ll(at[:, 0], at[:, 1])]
    by_corner = np.linalg.lstsq(np.c_[(1 - u) * (1 - v), u * (1 - v), u * v, (1 - u) * v], lonlat, rcond=None)[0]
    pts = {"tl": (x0, y0), "tr": (x1, y0), "br": (x1, y1), "bl": (x0, y1)}
    read = f"{f['numbers']} section numbers and " if f["numbers"] >= NUMBERS_LEAST else ""
    said = f"{f['pairs']} pairs of labels astride township lines" if f.get("pairs") else \
        f"{read}{f['labels']} township and range labels, {f['lines']} miles of section line"
    return {"method": "land_grid", "source": said,
            "corners_pt": {k: [round(float(a), 2) for a in p] for k, p in pts.items()},
            "corners_lonlat": {k: [round(float(a), 7) for a in ll] for k, ll in zip(pts, by_corner)},
            "size_check": {"max_size_error": 0.0},
            "land_fit": {"grid": SOURCE, "scale": int(f["scale"]), "k": round(float(1 / (np.sqrt(abs(np.linalg.det(f["M"][:, :2]))) / (f["scale"] * 0.0254 / 72))), 4)}
            | {k: f[k] for k in ("numbers", "of_numbers", "labels", "of_labels", "lines", "of", "rms_mm")} | ({"pairs": f["pairs"]} if f.get("pairs") else {})}
