"""Structure-section sheets of the USGS Geologic Atlas folios (1894–1945).

A folio's structure-section sheet prints the quadrangle map faintly and lays
each section on it as a strip of paper along its own line. Across a strip:

    map tint | cut edge | sky (paper) | land surface | section body | sea level | map tint

Elevation is height above the sea-level baseline x map scale (vertical and
horizontal scales are the same). The section's line on the ground is NOT the
baseline: the folios' own explanation says "their position with reference to
the map is on the line at the upper edge of the blank space", i.e. the straight
cut edge on the sky side. So a strip carries its own georeferencing and
elevations; no axes or labels needed.
"""

import re

import numpy as np
import pymupdf
from matplotlib.path import Path as MplPath
from scipy import ndimage

from .pdfgeom import PT_PER_IN as IN
from .raster import render


def is_structure_sheet(words: list, member: str | None, series: str | None = None) -> bool:
    """A Geologic Atlas folio's structure-section sheet. Only folios: other maps
    say "structure section" too (UGS plates, USGS I-maps), and their sections,
    rotated 90 degrees, look like folio strips (16 bogus strips on the Moab
    baseline)."""
    if series is not None and "folio" not in series.lower():
        return False
    if member and "structure" in member.lower():
        return True
    text = " ".join(w[4].upper() for w in words)
    return "STRUCTURE" in text and "SECTIONS" in text


QUAD_DEG = {62_500: 0.25, 125_000: 0.5, 250_000: 1.0}      # a folio quadrangle's side, by its scale
QUAD_OVER = 0.02           # as a share of it: a face may miss its edge by this much


def own_quadrangle(face: dict, bounds: dict, scale: int) -> dict:
    """The corners on the page of the map this sheet shows. A folio of several
    quadrangles prints each on sheets of its own, and a face placed by the
    coordinates printed on one reaches for the whole folio's bounds, over the
    sheet's margin and legend to its edge: strips were looked for in all that
    and none found on 12 sheets of 10 folios (2026-12-25). Where it holds one
    quadrangle whole and a part of others, it is that one; else as it is."""
    corners, side = face["corners_pt"], QUAD_DEG.get(scale)
    at = face.get("corners_lonlat") or {
        "tl": (bounds["west"], bounds["north"]), "tr": (bounds["east"], bounds["north"]),
        "br": (bounds["east"], bounds["south"]), "bl": (bounds["west"], bounds["south"])}
    w, e = (at["tl"][0] + at["bl"][0]) / 2, (at["tr"][0] + at["br"][0]) / 2
    s, n = (at["bl"][1] + at["br"][1]) / 2, (at["tl"][1] + at["tr"][1]) / 2
    if not side or max(e - w, n - s) < side * (1 + QUAD_OVER):
        return corners
    near = side * QUAD_OVER
    whole = [(x, y) for x in np.arange(bounds["west"], bounds["east"] - near, side)
             for y in np.arange(bounds["south"], bounds["north"] - near, side)
             if x >= w - near and x + side <= e + near and y >= s - near and y + side <= n + near]
    if len(whole) != 1:
        return corners
    x, y = whole[0]
    c = {k: np.array(v, dtype=float) for k, v in corners.items()}

    def pt(lon, lat):
        u, v = (lon - w) / (e - w), (n - lat) / (n - s)
        return [float(q) for q in (1 - v) * ((1 - u) * c["tl"] + u * c["tr"]) + v * ((1 - u) * c["bl"] + u * c["br"])]
    return {"tl": pt(x, y + side), "tr": pt(x + side, y + side), "br": pt(x + side, y), "bl": pt(x, y)}


def _sample(img: np.ndarray, xs: np.ndarray, ys: np.ndarray) -> np.ndarray:
    h, w = img.shape[:2]
    xi = np.clip(np.round(xs).astype(int), 0, w - 1)
    yi = np.clip(np.round(ys).astype(int), 0, h - 1)
    return img[yi, xi]


def _runs(mask_row: np.ndarray, centre: int) -> tuple[int, int] | None:
    """The True run containing (or nearest to) index `centre`."""
    idx = np.where(mask_row)[0]
    if len(idx) == 0:
        return None
    j = idx[np.argmin(np.abs(idx - centre))]
    a = j
    while a - 1 >= 0 and mask_row[a - 1]:
        a -= 1
    b = j
    while b + 1 < len(mask_row) and mask_row[b + 1]:
        b += 1
    return a, b


# The strips' paper is taken from this share of the map's brightest pixels on up, in turn: on a pale map with
# one strip or two the first is map (Folios 92, 94, 110), and the second cuts others short (Folio 48).
PAPER_PCT = (92, 97)
OFF_MAP_IN = 0.1           # a strip's line may lie this far off the map's edge
PAPER_APART = 8.0          # two papers nearer than this, their three channels added, are one


def find_strips(page: pymupdf.Page, corners_pt: dict, scale: int, dpi: int = 200,
                min_len_in: float = 2.0) -> list[dict]:
    """Every section strip inside the map face, as baseline + heights in feet."""
    img = render(page, dpi).astype(np.int16)
    h, w = img.shape[:2]
    s = dpi / 72.0
    lum = img.mean(axis=2)
    quad = np.array([corners_pt[k] for k in ("tl", "tr", "br", "bl")]) * s
    yy, xx = np.mgrid[0:h, 0:w]
    on_map = MplPath(quad)
    inside = on_map.contains_points(np.c_[xx.ravel(), yy.ravel()]).reshape(h, w)
    inside = ndimage.binary_erosion(inside, iterations=3)
    # The strips' paper (often cream) is the brightest thing inside the face; the
    # page margin can be a different white.
    face_px = img[inside]
    bright = face_px.mean(axis=1)
    papers = []
    for pct in PAPER_PCT:
        paper = np.median(face_px[bright >= np.percentile(bright, pct)], axis=0)
        if not any(np.abs(paper - p).sum() < PAPER_APART for p in papers):
            papers.append(paper)
    out = []
    sides = []      # other-side readings of strips read upside down
    for paper in papers:
        raw_light = (np.abs(img - paper).sum(axis=2) < 40) & inside
        light = ndimage.binary_opening(raw_light, iterations=max(1, dpi // 100))
        lab, n = ndimage.label(light)
        for k, sl in enumerate(ndimage.find_objects(lab), start=1):
            if sl is None:
                continue
            ys, xs = np.nonzero(lab[sl] == k)
            if len(xs) < (0.4 * dpi) ** 2:
                continue
            pts = np.c_[xs + sl[1].start, ys + sl[0].start].astype(float)
            c = pts.mean(axis=0)
            evals, evecs = np.linalg.eigh(np.cov((pts - c).T))
            u = evecs[:, 1]
            nrm = evecs[:, 0]
            pu = (pts - c) @ u
            pn = (pts - c) @ nrm
            # (across, but for its outer twentieths: the paper at a strip's ends stands as high as its drawing, and
            # six of Folios 141 and 142 were taken for too wide by it)
            length, width = np.ptp(pu) / dpi, float(np.diff(np.percentile(pn, [5, 95]))[0]) / dpi
            if length < min_len_in or width > 1.0 or length / max(width, 1e-6) < 5:
                continue
            strip = _read_strip(img, lum, light | ~inside, c, u, nrm, pu.min(), pu.max(), dpi,
                                raw_light=raw_light | ~inside)
            if strip is None:
                continue
            main = _strip_reading(strip, c, s, dpi, scale)
            if main is None:
                continue
            p0, p1 = (np.array(p) for p in main["trace_pt"])
            if not on_map.contains_point((p0 + p1) / 2 * s, radius=0) and \
                    not on_map.contains_point((p0 + p1) / 2 * s, radius=OFF_MAP_IN * dpi) and \
                    not on_map.contains_point((p0 + p1) / 2 * s, radius=-OFF_MAP_IN * dpi):
                continue            # read off the map's margin or its legend
            # The sky band and the thin margin of one strip can both start a read.
            # Group readings of the same line; the caller keeps the best of a group.
            # One that lies along two groups' lines shows them to be one strip read in pieces.
            same = {o["group"] for o in out if _duplicate_of([o], p0, p1) is not None}
            group = min(same) if same else 1 + max((o["group"] for o in out), default=-1)
            for o in out + sides:
                if o["group"] in same:
                    o["group"] = group
            out.append(main | {"group": group})
            # A strip read upside down, its sea level above its line on the page,
            # is mostly read from the wrong side: of 31 so read, 27 failed and
            # none passed (Bisbee S1, S2 and S9, Clifton S1, Central Black Hills
            # S12 and S17). Its other side is offered too, as a reading the check
            # takes only where it fits clearly better: Mount Mitchell's strip is
            # printed upside down and reads right so.
            # (Those of strips read upright were tried on 2026-12-28: none fits.)
            alt = strip.get("_other_side")
            if abs(main["strip"]["angle_deg"]) > 90 and alt is not None:
                other_side = _strip_reading(alt, c, s, dpi, scale)
                if other_side is not None and abs(other_side["strip"]["angle_deg"]) <= 90:
                    sides.append(other_side | {"group": group, "side_tried": True})
    # The other side of one strip where another reading has its line already: that is the strip's own side.
    for o in [o for o in sides if any(q["group"] != o["group"] and _duplicate_of([q], *map(np.array, o["trace_pt"])) is not None for q in out)]:
        same = {q["group"] for q in out if q["group"] != o["group"] and _duplicate_of([q], *map(np.array, o["trace_pt"])) is not None}
        sides = [q for q in sides if q is not o]
        for q in out + sides:
            if q["group"] in same:
                q["group"] = min(same)
        out.append({k: v for k, v in o.items() if k != "side_tried"} | {"group": min(same), "from_other_edge": True})
    for o in out:
        o["on_sheet"] = strip_on_sheet(page, o)
    # Where the vision model sees every reading of a strip to be upside down, its other side is the strip's own,
    # and gets what the readings get: what is lettered along it, the sheet's depth.
    for g in {o["group"] for o in out if all((q.get("on_sheet") or {}).get("upright") is False for q in out if q["group"] == o["group"])}:
        for o in [o for o in sides if o["group"] == g]:
            sides = [q for q in sides if q is not o]
            o = {k: v for k, v in o.items() if k != "side_tried"} | {"from_other_edge": True}
            out.append(o | {"on_sheet": strip_on_sheet(page, o)})
    _apply_sheet_depth(out, scale)
    return out + _other_readings(page, out, scale) + sides


NO_STRIP_R = 0.5        # a strip at review whose shape is the ground's by less than this is dropped too


def no_strip(s: dict, status: str, r: float) -> str | None:
    """Why a strip read is none, by how a vision model sees it on its sheet: a
    piece of the map or the margin beside a strip, or a strip read from its
    lower edge, whose right reading is another's. Asked of a strip that
    fails, and of one at review that has nothing of the ground's shape, which
    level country lets through (GF-164). Of 64 that failed 32 were one or the
    other, of 109 at review three, one of them wrongly (r 0.93), of 59 that
    passed none (2026-12-23)."""
    on = s.get("on_sheet") or {}
    if s.get("side_tried") or s.get("letter") or status == "qa_pass" or (status == "qa_review" and r >= NO_STRIP_R):
        return None
    if on.get("what") in ("map", "margin"):
        return f"a piece of the {on['what']}"
    return "a strip read upside down" if on.get("upright") is False else None


def _strip_reading(strip: dict, c: np.ndarray, s: float, dpi: int, scale: int) -> dict | None:
    """One reading of a strip (`_read_strip`'s pixels) as page points and
    heights in feet, left to right as printed; None for a margin sliver."""
    u, nrm = strip["u"], strip["n"]
    p0 = (c + strip["t0"] * u + strip["d_line"] * nrm) / s
    p1 = (c + strip["t1"] * u + strip["d_line"] * nrm) / s
    q0 = (c + strip["t0"] * u + strip["d0"] * nrm) / s   # sea level under p0
    q1 = (c + strip["t1"] * u + strip["d0"] * nrm) / s
    b0 = (c + strip["t0"] * u + strip["d_base"] * nrm) / s   # bottom of the drawn section
    b1 = (c + strip["t1"] * u + strip["d_base"] * nrm) / s
    heights_in = strip["heights_px"] / dpi
    prof_t = strip["t"]
    angle = float(np.degrees(np.arctan2(u[1], u[0])))
    # A strip runs from its left end as printed to its right, like a
    # framed section: read the other way, straightening it gives a mirror
    # image, with its labels backwards.
    if is_mirrored(p0, p1, q0):
        p0, p1, q0, q1, b0, b1 = p1, p0, q1, q0, b1, b0
        heights_in, prof_t = heights_in[::-1], (1.0 - prof_t)[::-1]
        angle = (angle + 360.0) % 360.0 - 180.0
    # A strip whose drawing is under 0.1 in tall at its tallest (1,000 ft at
    # 1:125k) is a margin sliver, not a section. Measured from the bottom
    # of the drawing, not from sea level: a section across the Newark
    # basin never stands 0.1 in above the sea but is drawn 0.15 in below it.
    if np.max(heights_in) + abs(strip["d0"] - strip["d_base"]) / dpi < 0.1:
        return None
    return {
        "label": "?",
        "label_source": "folio_strip",
        "surface_method": "folio_strip",
        "trace_pt": [p0.tolist(), p1.tolist()],
        "sealevel_pt": [q0.tolist(), q1.tolist()],
        "base_pt": [b0.tolist(), b1.tolist()],
        "sea_level_from": "mark" if strip["sea_level_mark"] else "body_end",
        "profile_t": prof_t.tolist(),
        "profile_ft": (heights_in * scale / 12.0).tolist(),
        "strip": {"length_in": float((strip["t1"] - strip["t0"]) / dpi), "angle_deg": angle,
                  "baseline_contrast": strip["contrast"]},
    }


def _depth_pt(s: dict) -> float:
    """How far below sea level a strip's drawing goes, in points."""
    p0, q0, b0 = (np.array(s[k][0], dtype=float) for k in ("trace_pt", "sealevel_pt", "base_pt"))
    return float(np.linalg.norm(b0 - p0) - np.linalg.norm(q0 - p0))


def _with_sea_level(s: dict, below_base_pt: float, scale: int, how: str) -> dict:
    """A copy of a strip reading with sea level `below_base_pt` points below
    its drawn base (negative: above it), its heights moved to match."""
    p0, b0, b1 = (np.array(v, dtype=float) for v in (s["trace_pt"][0], s["base_pt"][0], s["base_pt"][1]))
    down = (b0 - p0) / np.linalg.norm(b0 - p0)
    rise_ft = (below_base_pt + _depth_pt(s)) / IN * scale / 12.0   # added to every height
    return s | {"sealevel_pt": [(b0 + below_base_pt * down).tolist(), (b1 + below_base_pt * down).tolist()],
                "profile_ft": (np.array(s["profile_ft"]) + rise_ft).tolist(), "sea_level_from": how}


def _other_readings(page: pymupdf.Page, strips: list[dict], scale: int) -> list[dict]:
    """Second readings of strips whose sea level may be elsewhere than where
    it was read; the check keeps, of each strip's readings, the one that fits
    the ground (check.py), so a misread here costs nothing.

    - The sheet's depth below sea level, for a strip read to its drawing's
      end: where a sheet's sections go below sea level, a strip with no rule
      of its own sat high by the depth (Coos Bay's eight, 2,300 to 2,800 ft,
      beside its one rule 2,550 ft deep; Port Orford's three rules, 0.03 in
      apart, too far apart for `_apply_sheet_depth`). Not a correction: not
      every sheet draws all its sections to one depth (Sundance's ruled S2
      goes 470 ft below sea level, its other strips end at it).
    - A height printed at the strip's base ("2500 feet above sea level",
      Philipsburg; "5300' above sea level", Butte): the drawing stands on
      that height, not on sea level, and its rule was read as sea level, so
      the strips sat 2,300 to 5,500 ft under the ground. Where it is set
      along a strip that lies aslant on the map (Globe, Bisbee, Clifton,
      Ray), it is read turned to the strip's angle (`strip_datum_ft`).
    - Sea level at the drawing's base, for a strip whose sea level was a
      mark: on a sheet whose strips lie on the map, the map's own lines past
      a strip's end can read as a sea-level rule (Central Black Hills: the
      mark inside the body, "Sea level" printed at its base, the strips
      1,700 to 4,700 ft under the ground)."""
    out = []
    marked = [_depth_pt(s) for s in strips if s["sea_level_from"] == "mark"]
    dz = float(np.median(marked)) if marked else 0.0
    if dz >= 0.01 * IN:
        out += [_with_sea_level(s, -dz, scale, "sheet_depth_tried")
                for s in strips if s["sea_level_from"] == "body_end"]
    # The heights lettered along a strip, as a vision model reads them on the
    # sheet: of 14 strips standing on a height that Tesseract didn't read it
    # read 10 (2026-12-23). Where a strip has none, the one its sheet's
    # others stand on: a sheet's strips are cut to one base (Philipsburg).
    at_base = [lv["feet"] for s in strips for lv in ((s.get("on_sheet") or {}).get("levels") or [])[:1]
               if abs(lv["under_base_pt"]) <= LEVEL_NEAR_PT]
    common = max(set(at_base), key=at_base.count) if at_base else None
    lettered = _lettered_depths(strips)
    for s in strips:
        datum = ruled_datum_ft(page, s, step=100) or strip_datum_ft(page, s, step=100)
        if datum:
            out.append(_with_sea_level(s, datum * 12.0 / scale * IN, scale, "datum_label") | {"datum_ft": datum})
        levels = (s.get("on_sheet") or {}).get("levels") or []
        tried = {(lv["feet"], under) for lv in levels for under in (lv["under_base_pt"], 0.0)
                 if under or abs(lv["under_base_pt"]) <= LEVEL_NEAR_PT}
        if not levels and common is not None and at_base.count(common) >= 2:
            tried = {(common, 0.0)}
        for feet, under in sorted(tried):
            if feet != datum or under:
                out.append(_with_sea_level(s, under + feet * 12.0 / scale * IN, scale, "datum_label") | {"datum_ft": feet})
        if s["sea_level_from"] == "mark":
            out.append(_with_sea_level(s, 0.0, scale, "base_tried"))
        if not levels and not datum:
            out += [_with_sea_level(s, -deep, scale, "sheet_level_tried") for deep in lettered]
    return out


def _lettered_depths(strips: list[dict]) -> list[float]:
    """How far below sea level a sheet's strips are drawn (points), by the
    "Sea level" lettered along them: each depth once, those within
    SAME_DEPTH_IN of each other as their median. A strip whose own end is cut
    by a bend or by another strip has no such words, and its sheet's others
    say how deep it may go (Folio 12 S1 and S8, Folio 175 S3)."""
    deep = sorted(-lv["under_base_pt"] for s in strips for lv in ((s.get("on_sheet") or {}).get("levels") or [])
                  if lv["feet"] == 0 and 0.01 * IN <= -lv["under_base_pt"] < 0.8 * _drawn_pt(s))
    out: list[list[float]] = []
    for d in deep:
        if out and d - out[-1][0] <= SAME_DEPTH_IN * IN:
            out[-1].append(d)
        else:
            out.append([d])
    return [float(np.median(g)) for g in out]


def _drawn_pt(s: dict) -> float:
    """From a strip's line down to the bottom of its drawing, in points."""
    return float(np.linalg.norm(np.subtract(s["base_pt"][0], s["trace_pt"][0])))


def _apply_sheet_depth(strips: list[dict], scale: int) -> None:
    """A sheet's sections are drawn to one depth. Where two or more strips have
    sea-level rules that agree on how far below sea level the drawing goes,
    strips without rules (their ends cut by a bend or the map edge) get sea
    level that far above their drawn bottom.

    The rules that agree are those within 0.015 in of the median depth; there
    must be two, and they must be most of the rules read. A rule read
    somewhere else is a misreading (Franklin Furnace: a fragment of one strip
    read its rule 0.12 in high, and one such reading used to stop the sheet's
    depth being used at all); that strip gets the sheet's depth too."""
    def depth(s):
        p0, q0, b0 = (np.array(s[k][0], dtype=float) for k in ("trace_pt", "sealevel_pt", "base_pt"))
        return np.linalg.norm(b0 - p0) - np.linalg.norm(q0 - p0)
    # (a strip read from its other edge has no say: one such rule made Folio 16's two of three into two of four,
    # and all its strips lay 1,100 ft high)
    marked = np.array([depth(s) for s in strips if s["sea_level_from"] == "mark" and not s.get("from_other_edge")])
    if len(marked) < 2:
        return
    agree = marked[np.abs(marked - np.median(marked)) <= 0.015 * IN]
    if len(agree) < 2 or len(agree) <= len(marked) / 2:
        return
    dz = float(np.median(agree))
    for s in strips:
        was = depth(s)
        if s["sea_level_from"] == "mark" and abs(was - dz) <= 0.03 * IN:
            continue
        p0, p1 = (np.array(p, dtype=float) for p in s["trace_pt"])
        b0, b1 = (np.array(p, dtype=float) for p in s["base_pt"])
        unit = (p0 - b0) / np.linalg.norm(p0 - b0)
        s["sealevel_pt"] = [(b0 + dz * unit).tolist(), (b1 + dz * unit).tolist()]
        s["profile_ft"] = (np.array(s["profile_ft"]) - (dz - was) / IN * scale / 12.0).tolist()
        s["sea_level_from"] = "sheet_depth"


def _duplicate_of(found: list, p0: np.ndarray, p1: np.ndarray) -> int | None:
    """Index of an already-found strip lying along the same line, if any."""
    d = (p1 - p0) / np.linalg.norm(p1 - p0)
    mid = (p0 + p1) / 2
    for i, o in enumerate(found):
        q0, q1 = np.array(o["trace_pt"][0]), np.array(o["trace_pt"][1])
        e = (q1 - q0) / np.linalg.norm(q1 - q0)
        if abs(float(np.dot(d, e))) < np.cos(np.radians(3)):
            continue
        # perpendicular distance between the lines, and overlap along them
        w = mid - q0
        off = abs(float(e[0] * w[1] - e[1] * w[0]))  # 2-D cross product
        a = sorted([float(np.dot(p0 - q0, e)), float(np.dot(p1 - q0, e))])
        b = (0.0, float(np.linalg.norm(q1 - q0)))
        if off < 0.15 * IN and min(a[1], b[1]) - max(a[0], b[0]) > 0.3 * IN:
            return i
    return None


BESIDE_IN = 0.4          # no two strips have their lines this near side by side: the drawing of one is wider


def beside(a: dict, b: dict) -> bool:
    """Whether two strips' lines run side by side, nearer than two strips can:
    the one strip read twice, from its sky and from the paper left under or
    over its drawing (Folio 217's S4 lay so, 8 in long, 0.16 in from S1)."""
    a, b = sorted((np.array(s["trace_pt"], dtype=float) for s in (a, b)), key=lambda p: np.hypot(*(p[1] - p[0])))
    d, e = ((p[1] - p[0]) / np.linalg.norm(p[1] - p[0]) for p in (a, b))
    if abs(float(d @ e)) < np.cos(np.radians(4)):
        return False
    w = a.mean(axis=0) - b[0]
    along = sorted(float((q - b[0]) @ e) for q in a)
    both = min(along[1], float(np.linalg.norm(b[1] - b[0]))) - max(along[0], 0.0)
    return abs(float(e[0] * w[1] - e[1] * w[0])) < BESIDE_IN * IN and both > 0.6 * (along[1] - along[0])


_DEBUG = False


def _read_strip(img, lum, light, c, u, nrm, t_lo, t_hi, dpi, raw_light=None) -> dict | None:
    """Cross-sections of one strip: cut edge, land surface and sea-level baseline."""
    span = int(1.0 * dpi)
    ds = np.arange(-span, span + 1)
    ts = np.arange(t_lo, t_hi, 1.0)
    # Refine the direction: the baseline is straightest when its averaged dark peak is sharpest.
    best = None
    for ang in np.radians(np.arange(-2.0, 2.01, 0.25)):
        ca, sa = np.cos(ang), np.sin(ang)
        uu = np.array([ca * u[0] - sa * u[1], sa * u[0] + ca * u[1]])
        nn = np.array([-uu[1], uu[0]]) if np.dot([-uu[1], uu[0]], nrm) > 0 else np.array([uu[1], -uu[0]])
        X = c[0] + ts[:, None] * uu[0] + ds[None, :] * nn[0]
        Y = c[1] + ts[:, None] * uu[1] + ds[None, :] * nn[1]
        dark = 255 - _sample(lum, X, Y).mean(axis=0)
        sharp = float(np.max(dark - ndimage.uniform_filter1d(dark, max(5, int(0.15 * dpi)))))
        if best is None or sharp > best[0]:
            best = (sharp, uu, nn)
    _, u, nrm = best
    X = c[0] + ts[:, None] * u[0] + ds[None, :] * nrm[0]
    Y = c[1] + ts[:, None] * u[1] + ds[None, :] * nrm[1]
    L = _sample(light, X, Y)
    L_raw = _sample(raw_light, X, Y) if raw_light is not None else L
    D = 255 - _sample(lum, X, Y)

    # Sky: the widest band of paper across the strip (a thin margin of paper
    # beyond the sea-level line can also be what triggered this strip).
    frac = L.mean(axis=0)
    runs, i = [], 0
    while i < len(frac):
        if frac[i] >= 0.6:
            j = i
            while j + 1 < len(frac) and frac[j + 1] >= 0.6:
                j += 1
            runs.append((i, j))
            i = j + 1
        else:
            i += 1
    runs = [r for r in runs if r[1] - r[0] >= int(0.12 * dpi)]
    if not runs:
        return None
    lo_i, hi_i = max(runs, key=lambda r: r[1] - r[0])
    mid = (lo_i + hi_i) // 2

    # Per station, the sky's two edges; the ragged one is the land surface.
    a = np.full(len(ts), np.nan)
    b = np.full(len(ts), np.nan)
    for k in range(len(ts)):
        r = _runs(L[k], mid)
        if r and r[1] - r[0] >= max(3, int(0.03 * dpi)):
            a[k], b[k] = r

    def ragged(v):
        good = ~np.isnan(v)
        if good.sum() < 10:
            return 0.0
        fit = np.polyval(np.polyfit(ts[good], v[good], 1), ts[good])
        return float(np.median(np.abs(v[good] - fit)))

    body_dir = +1 if ragged(b) > ragged(a) else -1
    if _DEBUG:
        print(f"  strip len {len(ts) / dpi:.1f} in: sky rows {lo_i}..{hi_i} (of {len(ds)}), ragged a {ragged(a):.1f} "
              f"b {ragged(b):.1f}, body_dir {body_dir}, frac {np.round(frac[::max(1, len(ds) // 40)], 1).tolist()}")

    def oriented(body_dir: int) -> dict | None:
        edge = hi_i if body_dir > 0 else lo_i
        line_i = lo_i if body_dir > 0 else hi_i

        # Scan limit for the surface: 0.9 in past the sky (no section here is deeper).
        far = edge + body_dir * int(0.9 * dpi)
        far = int(np.clip(far, 0, len(ds) - 1))
        if abs(far - edge) < 5:
            return None
        d0 = far  # provisional, refined below once the surface is known

        # Surface per station: scanning from the sky's cut edge toward sea level, the
        # first sustained run of ink. (Scanning the other way stops inside pale rock
        # units; stream symbols hanging in the sky are short and get filtered out.)
        # Unit labels and other symbols standing in the sky are islands of ink; lift
        # them out first or the scan stops on them (each label became a spike).
        lo_b, hi_b = sorted((line_i + body_dir * max(2, int(0.02 * dpi)), far))
        # Islands are found on the unopened paper mask: opening closes the hairline
        # gap between a label and the surface line under it.
        band = ~L[:, lo_b:hi_b + 1]
        comp, _ = ndimage.label(~L_raw[:, lo_b:hi_b + 1])
        for i, sl in enumerate(ndimage.find_objects(comp), start=1):
            if sl is not None and (sl[0].stop - sl[0].start) < 0.25 * dpi and (sl[1].stop - sl[1].start) < 0.12 * dpi:
                band[sl] &= comp[sl] != i
        sky_clean = L.copy()
        sky_clean[:, lo_b:hi_b + 1] = ~band

        surf = np.full(len(ts), np.nan)
        run = max(4, int(0.06 * dpi))
        for k in range(len(ts)):
            row = ~sky_clean[k]
            d = line_i + body_dir * max(2, int(0.02 * dpi))
            while 0 <= d < len(row) and (d0 - d) * body_dir > 0:
                window = row[d:d + run] if body_dir > 0 else row[d - run + 1:d + 1]
                if len(window) == run and window.all():
                    surf[k] = d
                    break
                d += body_dir
        ok = ~np.isnan(surf)
        if ok.sum() < 0.5 * len(ts):
            return None
        # Work on height toward the sky. Narrow dips first: where the surface line
        # has a gap the scan falls through into pale rock, and a dip that deep would
        # then be taken for the lowest point of the land (sea level is searched for
        # below it). Then what stands on the surface: labels, stream symbols.
        filled = np.interp(np.arange(len(surf)), np.where(ok)[0], surf[ok])
        hh = ndimage.grey_closing(-filled * body_dir, size=max(3, int(0.05 * dpi)))
        hh = _drop_surface_bumps(hh, dpi)
        surf = -hh * body_dir

        # Where the section is: a strip's ends carry "Sea level" lettering, blank
        # margin, or the junction at a bend, all of which read as land. Everything
        # past the section's real ends is left out from here on: it would spoil
        # the profile, and its low points would be taken for the lowest land
        # (sea level is searched for below that).
        k0, k1 = _section_extent(hh, dpi)
        inside = np.zeros(len(ts), bool)
        inside[k0:k1 + 1] = True
        frac_s = L[inside].mean(axis=0)
        D_s = D[inside].mean(axis=0)

        # Sea level: where the body ends. Past the surface's deepest point, the first
        # place the averaged strip turns back to paper (the thin margin beyond the
        # sea-level line); failing that, the sharpest straight dark line.
        deepest = int(np.nanmax(surf[inside] * body_dir) * body_dir)
        j = deepest + body_dir * max(2, int(0.02 * dpi))
        d0 = None
        while 0 <= j < len(ds) and (far - j) * body_dir >= 0:
            if frac_s[j] >= 0.6:
                d0 = j - body_dir
                break
            j += body_dir
        dark = D_s - ndimage.uniform_filter1d(D_s, max(7, int(0.2 * dpi)))
        if d0 is None:
            lo_s, hi_s = sorted((deepest + body_dir * 2, far))
            if hi_s - lo_s < 3:
                return None
            d0 = lo_s + int(np.argmax(dark[lo_s:hi_s]))
        contrast = float(dark[d0])

        heights = np.abs(surf - d0)
        body = (heights > max(1, int(0.01 * dpi))) & inside
        if body.sum() < 0.5 * inside.sum():
            return None
        t_idx = np.where(body)[0]
        # Some folios draw sections below sea level and mark sea level at a strip's
        # end: "Sea level" beside a short rule. Where there is one, it is sea level;
        # the body's end is only how deep the section was drawn.
        base = d0
        ext = np.arange(1, int(0.6 * dpi))
        ends = []
        for st in (ts[t_idx[-1]] + ext, ts[t_idx[0]] - ext):   # stations beyond each end, outward
            X = c[0] + st[:, None] * u[0] + ds[None, :] * nrm[0]
            Y = c[1] + st[:, None] * u[1] + ds[None, :] * nrm[1]
            ends.append(255 - _sample(lum, X, Y))
        mark = _sea_level_mark(ends, deepest, d0, body_dir, dpi)
        if mark is not None:
            d0 = mark
            heights = np.abs(surf - d0)
        t0, t1 = ts[t_idx[0]], ts[t_idx[-1]]
        sel = slice(t_idx[0], t_idx[-1] + 1)
        hv = heights[sel]
        tt = (ts[sel] - t0) / (t1 - t0)
        good = ~np.isnan(hv)
        hv = np.interp(tt, tt[good], hv[good])

        # How much of the body (between the land surface and the drawn bottom) is
        # paper: a little in pale units and blank depths, nearly all of it when the
        # sky band was taken for the body.
        rows = np.arange(L.shape[1])[None, :]
        top, bottom = np.minimum(surf, base)[:, None], np.maximum(surf, base)[:, None]
        inside = ((rows > top + 2) & (rows < bottom - 2))[sel]
        body_paper = float(L[sel][inside].mean()) if inside.any() else 1.0

        # The line on the ground is the sky's straight cut edge (line_i), opposite the body.
        return {"t0": t0, "t1": t1, "d0": float(ds[d0]), "d_line": float(ds[line_i]), "d_base": float(ds[base]),
                "u": u, "n": nrm, "t": tt, "heights_px": hv, "contrast": contrast, "sea_level_mark": mark is not None,
                "body_paper": body_paper}

    # Raggedness picks the side the land surface is on, but pale map past the
    # straight cut edge can make that edge look ragged (Mount Mitchell's strip
    # printed upside down). Read it the other way too; if the first reading's
    # "body" is mostly paper and the other's isn't, the first had it backwards.
    first, other = oriented(body_dir), oriented(-body_dir)
    if _DEBUG:
        print(f"    body paper: chosen {first and round(first['body_paper'], 2)}, "
              f"other {other and round(other['body_paper'], 2)}")
    if first is None or (other is not None and first["body_paper"] > 0.5
                         and other["body_paper"] < first["body_paper"] - 0.3):
        first, other = other, first
    if first is not None and other is not None:
        first["_other_side"] = other      # for find_strips, where a strip reads upside down
    return first


def _section_extent(hh: np.ndarray, dpi: int) -> tuple[int, int]:
    """First and last station of the section proper on a strip, from its land
    surface (height toward the sky, per station).

    Lettering or margin at a strip's end meets the section's surface in a
    near-vertical step: 0.04 in within two stations is a 400 ft cliff at
    1:125k, which no true-scale hillside has. The innermost such step within
    1.5 in of each end is where the section stops. Never trims away more than
    half the strip."""
    n = len(hh)
    w, zone = 2, int(1.5 * dpi)
    if n < 2 * w + 1:
        return 0, n - 1
    step = np.abs(hh[w:] - hh[:-w])          # step[i]: change from station i to i + w
    big = step > 0.04 * dpi
    k0, k1 = 0, n - 1
    left = np.where(big[:min(zone, len(big))])[0]
    if len(left):
        k0 = int(left[-1]) + w
    start = max(0, len(big) - zone)
    right = np.where(big[start:])[0]
    if len(right):
        k1 = start + int(right[0])
    if k1 - k0 < 0.5 * n:
        return 0, n - 1
    return k0, k1


def _drop_surface_bumps(hh: np.ndarray, dpi: int) -> np.ndarray:
    """Land surface (height toward the sky, per station) with labels and symbols
    that touch it taken off.

    A label standing on the surface line reads as a narrow bump with near-
    vertical walls. The sections are drawn at true scale, where hillsides are
    rarely steeper than 45°, so a bump narrower than 0.3 in whose walls on both
    sides climb faster than 1.5 px per px is lettering, and the surface under it
    is the opening's floor. Needle-thin spikes go regardless of their walls."""
    base = ndimage.grey_opening(hh, size=max(3, int(0.3 * dpi)))
    out = hh.copy()
    needle = ndimage.grey_opening(hh, size=max(3, int(0.035 * dpi)))
    out = np.where(hh - needle > 0.03 * dpi, needle, out)
    bumps, _ = ndimage.label(hh - base > 0.015 * dpi)
    win = max(2, int(0.02 * dpi))
    for sl in ndimage.find_objects(bumps):
        if sl is None:
            continue
        a, b = sl[0].start, sl[0].stop
        if b - a > 0.3 * dpi:
            continue
        rise = np.abs(np.diff(hh[max(0, a - win):min(len(hh), a + win)]))
        fall = np.abs(np.diff(hh[max(0, b - win):min(len(hh), b + win)]))
        if len(rise) and len(fall) and min(rise.max(), fall.max()) >= 1.5:
            out[a:b] = np.minimum(out[a:b], base[a:b])
    return out


def _sea_level_mark(ends: list[np.ndarray], deepest: int, d0: int, body_dir: int, dpi: int) -> int | None:
    """Row of the sea-level rules beside the strip: a dark line along the strip,
    starting at each of its ends (`ends`: darkness beyond each end, stations
    outward x rows), between the land surface's deepest point and the body's end."""
    # From just above the land surface's lowest point: where a section reaches
    # the coast, its lowest ground is sea level and the rule lines up with it
    # (Passaic folio: every strip ends at New York Bay or the Hackensack
    # meadows, and searching only below the lowest ground missed every rule;
    # the strips sat 500 to 1,800 ft high on a sea level taken at their base).
    start, stop = deepest - body_dir * max(2, int(0.03 * dpi)), d0 - body_dir * int(0.03 * dpi)
    if (stop - start) * body_dir < 2:
        return None   # no room between the land surface and the body's end
    lo, hi = sorted((start, stop))
    found = []
    k = max(2, int(0.015 * dpi))
    for E in ends:
        # A thin rule along the strip is a ridge across it: darker than the rows
        # a little above and below (the map tint around it varies, so no
        # absolute threshold).
        E = E.astype(float)
        a, b = max(lo, k), min(hi, E.shape[1] - 1 - k)
        if b <= a:
            continue
        ridge = E[:, a:b + 1] - np.maximum(E[:, a - k:b + 1 - k], E[:, a + k:b + 1 + k])
        dark = ridge > 25
        # a printed rule wanders a pixel and has small breaks
        dark = dark | np.roll(dark, 1, axis=1) | np.roll(dark, -1, axis=1)
        dark = ndimage.binary_closing(dark, structure=np.ones((max(3, int(0.02 * dpi)), 1)))
        lo_j = a
        best_row, best_run = None, 0
        for j in range(dark.shape[1]):
            col = np.concatenate([[False], dark[:, j], [False]])
            edges = np.flatnonzero(np.diff(col.astype(int)))
            starts, stops = edges[::2], edges[1::2]
            near = starts < 0.15 * dpi          # the rule starts at the strip's end
            if near.any():
                run = int((stops[near] - starts[near]).max())
                if run > best_run:
                    best_row, best_run = lo_j + j, run
        if best_row is not None and best_run >= 0.12 * dpi:
            found.append(best_row)
    # Two ends that disagree: not a sea-level mark. One end is enough (a bend or
    # the map edge often takes the other end's rule away), but only well clear
    # of the body's end: where a section ends at sea level, its rule lines up
    # with the body's end, outside the search, and the "Sea level" lettering
    # just above it reads as a rule ~0.04 in up (Mount Mitchell S2, S3).
    if not found or (len(found) == 2 and abs(found[0] - found[1]) > 0.03 * dpi):
        return None
    if len(found) == 1 and abs(found[0] - d0) < 0.06 * dpi:
        return None
    return int(round(np.mean(found)))


# ---------------------------------------------------------------- strip units

def is_mirrored(p0, p1, q0) -> bool:
    """Whether straightening a strip (columns p0 -> p1, rows line -> sea level)
    mirrors it relative to the page, i.e. its printed text reads backwards."""
    u, v = np.subtract(p1, p0), np.subtract(q0, p0)
    return float(u[0] * v[1] - u[1] * v[0]) < 0


def rectify(page: pymupdf.Page, s: dict, dpi: int, mirror: bool = False) -> np.ndarray:
    """A strip straightened: columns along the line from p0 to p1 (reversed if
    `mirror`), rows from the line (sky cut edge, top) down to the bottom of the
    drawn section (sea level, or below it where the folio drew deeper)."""
    import cv2

    p0, p1 = (np.array(p, dtype=float) for p in s["trace_pt"])
    q0, q1 = (np.array(p, dtype=float) for p in s.get("base_pt") or s["sealevel_pt"])
    img = render(page, dpi)
    k = dpi / 72.0
    ncols = max(2, int(round(np.linalg.norm(p1 - p0) * k)))
    nrows = max(2, int(round(np.linalg.norm(q0 - p0) * k)))
    t = np.linspace(0, 1, ncols)
    if mirror:
        t = t[::-1]
    t = t[None, :, None]
    f = np.linspace(0, 1, nrows)[:, None, None]
    xy = ((1 - f) * (p0 + t * (p1 - p0)) + f * (q0 + t * (q1 - q0))) * k
    return cv2.remap(img, xy[..., 0].astype(np.float32), xy[..., 1].astype(np.float32),
                     cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


SAME_DEPTH_IN = 0.03        # two strips of a sheet lettered this near one depth below sea level go to one
LEVEL_NEAR_PT = 16.0        # a height lettered this near a strip's base may be the base's: it is set beside its line
SHEET_DPI = 200
SHEET_PAST_IN = 1.3         # of the sheet shown past a strip's ends, where its base is often lettered
SHEET_UNDER_IN = 0.45       # ... and under its base


def strip_on_sheet(page: pymupdf.Page, s: dict) -> dict | None:
    """What a vision model reads on a strip as it lies on its sheet, with the
    paper round it (`vision.strip_sheet`): "what", "upright", and "levels",
    the heights lettered along it, each with how far under the strip's base
    (points, negative above it) the level line it names runs."""
    from . import vision
    import cv2

    p0, p1 = (np.array(p, dtype=float) for p in s["trace_pt"])
    b0, b1 = (np.array(p, dtype=float) for p in s["base_pt"])
    along, down = (p1 - p0) / np.linalg.norm(p1 - p0), (b0 - p0) / np.linalg.norm(b0 - p0)
    k = SHEET_DPI / 72.0
    if is_mirrored(p0, p1, b0):         # seen from the other end its lettering reads
        p0, p1, b0, b1, along = p1, p0, b1, b0, -along
    past, over, under = SHEET_PAST_IN * IN, 0.1 * IN, SHEET_UNDER_IN * IN
    deep = float(np.linalg.norm(b0 - p0))
    w, h = int((np.linalg.norm(p1 - p0) + 2 * past) * k), int((deep + over + under) * k)
    x, y = np.meshgrid(np.arange(w) / k - past, np.arange(h) / k - over)
    at = p0 + x[..., None] * along + y[..., None] * down
    img = cv2.remap(render(page, SHEET_DPI), (at[..., 0] * k).astype(np.float32), (at[..., 1] * k).astype(np.float32),
                    cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(255, 255, 255))
    got = vision.strip_sheet(img)
    return got and got | {"levels": [{"text": lv["text"], "feet": lv["feet"], "x_in": round((lv["x"] / k - past) / IN, 2),
                                      "under_base_pt": round(lv["y"] / k - over - deep, 1)} for lv in got["levels"]]}


AGAIN_PAST_IN = 0.5         # of the sheet shown past a strip's ends where its drawing is read again
AGAIN_UNDER_IN = 0.3        # ... and under its base
HEIGHTS_DRAWN = (1.0, 2.0)  # a folio's strips are drawn true, but for a few late ones with their heights doubled (Folio 194)
AGAIN_BASE_PT = 5.0         # a level is set at the ruled line this near where it was read


def read_again(page: pymupdf.Page, readings: list[dict], strips: list[dict], scale: int) -> list[dict]:
    """A strip's drawing read by the vision model (`drawing.ground`) on a
    straightened picture of it: its land surface, with heights from each level
    lettered along it, or from the one its sheet's others stand on. A strip drawn
    in black patterns on white, or in tints as pale as its paper, has no edge
    that the scan of `_read_strip` stops at. A reading for each level; the check
    keeps one where the ground says so."""
    import cv2

    from . import drawing

    if not readings:
        return []
    s = max(readings, key=lambda r: r["strip"]["length_in"])
    p0, p1, b0 = (np.array(v, dtype=float) for v in (s["trace_pt"][0], s["trace_pt"][1], s["base_pt"][0]))
    if is_mirrored(p0, p1, b0):
        p0, p1, b0 = p1, p0, np.array(s["base_pt"][1], dtype=float)
    along, down = (p1 - p0) / np.linalg.norm(p1 - p0), (b0 - p0) / np.linalg.norm(b0 - p0)
    deep = float(np.linalg.norm(b0 - p0))
    # (feet, how far under the strip's line) of each level lettered on it; else of its sheet's, at the depth they have
    levels = [(lv["feet"], deep + lv["under_base_pt"]) for lv in (s.get("on_sheet") or {}).get("levels") or []]
    if not levels:
        others = [(lv["feet"], float(np.linalg.norm(np.subtract(o["base_pt"][0], o["trace_pt"][0]))) + lv["under_base_pt"])
                  for o in strips for lv in (o.get("on_sheet") or {}).get("levels") or []]
        feet = [f for f, _ in others]
        levels = [(f, deep) for f in sorted(set(feet)) if feet.count(f) >= 2]
    levels = [(f, d) for f, d in levels if d > 0.05 * IN]
    if not levels:
        return []
    lettered = bool((s.get("on_sheet") or {}).get("levels"))
    k, past = SHEET_DPI / 72.0, AGAIN_PAST_IN * IN
    foot = max([deep] + [d for _, d in levels])
    w, h = int((np.linalg.norm(p1 - p0) + 2 * past) * k), int((foot + AGAIN_UNDER_IN * IN) * k)
    x, y = np.meshgrid(np.arange(w) / k - past, np.arange(h) / k)
    at = p0 + x[..., None] * along + y[..., None] * down
    img = cv2.remap(render(page, SHEET_DPI), (at[..., 0] * k).astype(np.float32), (at[..., 1] * k).astype(np.float32),
                    cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(255, 255, 255))
    with pymupdf.open() as doc:
        own = doc.new_page(width=w / k, height=h / k)
        own.insert_image(own.rect, stream=cv2.imencode(".png", cv2.cvtColor(img, cv2.COLOR_RGB2BGR))[1].tobytes())
        got = drawing.ground(own, [past, 0, w / k - past, foot])
    if not got:
        return []
    pts = np.array(got["points"], dtype=float)
    x0, x1 = pts[0, 0] - past, pts[-1, 0] - past
    if x1 - x0 < 1.0 * IN:
        return []
    # the ruled line nearest where a level was read, by the darkest row over the drawing's length
    rows = 255.0 - img[:, int(pts[0, 0] * k):int(pts[-1, 0] * k)].mean(axis=(1, 2))
    rows = rows - ndimage.uniform_filter1d(rows, int(0.1 * SHEET_DPI))
    under = int(np.percentile(pts[:, 1], 90) * k) + 3
    out = []
    for feet, d in levels:
        # (with no level of its own the strip was read to the wrong depth as like as not: its base is the darkest row under the land)
        lo, hi = (int(max(0, (d - AGAIN_BASE_PT) * k)), int((d + AGAIN_BASE_PT) * k) + 1) if lettered else (under, h)
        ruled = {round((lo + int(np.argmax(rows[lo:hi]))) / k, 1)} if len(rows[lo:hi]) else set()
        for base, ve in [(b, e) for b in {round(d, 1)} | ruled for e in (HEIGHTS_DRAWN if lettered and feet else (1.0,))]:
            sea = base + feet * 12.0 / scale * IN * ve
            a, b = p0 + x0 * along, p0 + x1 * along
            out.append({k2: v for k2, v in s.items() if k2 not in ("profile_t", "profile_ft")} | {
                "trace_pt": [a.tolist(), b.tolist()],
                "base_pt": [(a + base * down).tolist(), (b + base * down).tolist()],
                "sealevel_pt": [(a + sea * down).tolist(), (b + sea * down).tolist()],
                "sea_level_from": "datum_label", "datum_ft": feet,
                "profile_t": ((pts[:, 0] - pts[0, 0]) / (pts[-1, 0] - pts[0, 0])).tolist(),
                "profile_ft": ((sea - pts[:, 1]) / IN * scale / 12.0 / ve).tolist(),
                **({"height_scale": scale / ve} if ve != 1 else {}),
                "strip": s["strip"] | {"length_in": float((x1 - x0) / IN)},
                "seen_again": {"ink": got["ink"], "sure": got["sure"]}})
    return out


ENDS_DEEP_PT = 30.0         # how far under its cut edge a strip between ends read by eye is looked at
ENDS_NEAR_PT = 45.0         # a strip's line this near such ends' is a reading of theirs: some were read from inside the drawing
ENDS_TURN_DEG = 6.0


def given_ends(s: dict, known: list) -> list | None:
    """The ends of the whole strip that `s` is a reading of, among those read by eye off
    its sheet (`lineends.py`), in the order `s` has its own; None where there are none."""
    p0, p1 = (np.array(p, dtype=float) for p in s["trace_pt"])
    u, mid = (p1 - p0) / np.linalg.norm(p1 - p0), (p0 + p1) / 2
    out = []
    for ends in known:
        q0, q1 = (np.array(q, dtype=float) for q in (ends[0], ends[-1]))
        if (q1 - q0) @ u < 0:
            q0, q1 = q1, q0
        length = float(np.linalg.norm(q1 - q0))
        v = (q1 - q0) / length
        along, across = float((mid - q0) @ v), float((mid - q0) @ np.array([-v[1], v[0]]))
        if abs(across) <= ENDS_NEAR_PT and 0 <= along <= length and u @ v >= np.cos(np.radians(ENDS_TURN_DEG)):
            out.append((abs(across), [q0.tolist(), q1.tolist()]))
    return min(out)[1] if out else None


def on_line(s: dict, ends: list) -> bool:
    """Whether a strip's own line lies along the one between these ends."""
    q0, q1 = (np.array(q, dtype=float) for q in ends)
    n = np.array([-(q1 - q0)[1], (q1 - q0)[0]]) / np.linalg.norm(q1 - q0)
    return all(abs(float((np.array(p, dtype=float) - q0) @ n)) <= 0.1 * IN for p in s["trace_pt"])


def between_ends(page: pymupdf.Page, s: dict, ends: list) -> dict:
    """A strip as it lies between the ends of its cut edge, with what is lettered on it there: its
    first reading had only a piece of it, or took a line inside the drawing for its edge."""
    q0, q1 = (np.array(q, dtype=float) for q in ends)
    n = np.array([-(q1 - q0)[1], (q1 - q0)[0]]) / np.linalg.norm(q1 - q0)
    mid, base = np.mean(np.array(s["trace_pt"], dtype=float), axis=0), np.mean(np.array(s["base_pt"], dtype=float), axis=0)
    off = float((mid - q0) @ n)
    down = n * (np.sign(off) if abs(off) > 4 else np.sign((base - mid) @ n) or 1.0) * ENDS_DEEP_PT
    out = {k: v for k, v in s.items() if k != "on_sheet"} | {
        "trace_pt": [q0.tolist(), q1.tolist()], "base_pt": [(q0 + down).tolist(), (q1 + down).tolist()],
        "sealevel_pt": [(q0 + down).tolist(), (q1 + down).tolist()],
        "strip": s["strip"] | {"length_in": float(np.linalg.norm(q1 - q0) / IN)}}
    return out | {"on_sheet": strip_on_sheet(page, out)}


def strip_point(s: dict, t, f) -> tuple:
    """Where on the page a place on a strip is: `t` of the way along its line
    from its first end, `f` of the way down from the line to the bottom of
    the drawing (the frame `rectify` straightens)."""
    p0, p1 = (np.array(p, dtype=float) for p in s["trace_pt"])
    q0, q1 = (np.array(p, dtype=float) for p in s.get("base_pt") or s["sealevel_pt"])
    t, f = np.asarray(t, dtype=float)[..., None], np.asarray(f, dtype=float)[..., None]
    xy = (1 - f) * (p0 + t * (p1 - p0)) + f * (q0 + t * (q1 - q0))
    return xy[..., 0], xy[..., 1]


def strip_place(s: dict, x: float, y: float) -> tuple[float, float] | None:
    """`strip_point` backwards: (t, f) of a place on the page, or None if it
    is off the strip."""
    p0, p1 = (np.array(p, dtype=float) for p in s["trace_pt"])
    q0, q1 = (np.array(p, dtype=float) for p in s.get("base_pt") or s["sealevel_pt"])
    u, v, w = p1 - p0, q0 - p0, (q1 - q0) - (p1 - p0)
    d = np.array([x, y], dtype=float) - p0
    t = f = 0.5
    for _ in range(8):   # Newton; the frame is nearly a parallelogram, so it is nearly linear
        r = t * u + f * v + t * f * w - d
        J = np.column_stack([u + f * w, v + t * w])
        if abs(np.linalg.det(J)) < 1e-9:
            return None
        dt, df = np.linalg.solve(J, -r)
        t, f = t + dt, f + df
    return (float(t), float(f)) if -0.01 <= t <= 1.01 and -0.01 <= f <= 1.01 else None


def strip_ground(s: dict, scale: int, length_m: float):
    """A function from a place on the page to (meters along the strip's line,
    feet above sea level) as `strip_regions` has them, before any reviewer's
    height correction; None off the strip."""
    p0 = np.array(s["trace_pt"][0], dtype=float)
    depth_pt = float(np.linalg.norm(np.array((s.get("base_pt") or s["sealevel_pt"])[0], dtype=float) - p0))
    sea = float(np.linalg.norm(np.array(s["sealevel_pt"][0], dtype=float) - p0)) / max(depth_pt, 1e-9)

    def ground(x: float, y: float):
        tf = strip_place(s, x, y)
        if tf is None:
            return None
        return tf[0] * length_m, (sea - tf[1]) * depth_pt / 72.0 * scale / 12.0
    return ground


def strip_regions(page: pymupdf.Page, s: dict, profile_t, profile_ft, scale: int, length_m: float,
                  dpi: int = 200) -> tuple[list[dict], dict]:
    """Unit regions of a folio strip, as polygons in (meters along the line, feet
    above sea level). The body is everything between the land surface (the
    strip's own profile) and sea level. Paper-colored regions are where the
    section was left blank, not a unit, and are dropped."""
    from .regions import _lab, segment_image_colour

    img = rectify(page, s, dpi)
    h, w = img.shape[:2]
    sea_row = _sea_row(s, h)
    z_row = sea_row - np.interp(np.linspace(0, 1, w), profile_t, profile_ft) * 12.0 / scale * dpi
    rows = np.arange(h)[:, None]
    body = (rows > z_row[None, :] + 1) & (rows < h - 2)
    sky = (rows < z_row[None, :] - 0.08 * dpi) & (rows > 0.03 * dpi)
    paper = np.median(img[sky], axis=0) / 255.0 if sky.sum() > 100 else np.array([1.0, 1.0, 1.0])
    ft_per_px = scale / 12.0 / dpi
    m_per_px = length_m / (w - 1)

    def to_dz(x, y):
        return x * m_per_px, (sea_row - y) * ft_per_px

    # Folio units come in close tints of one family (pale and darker pinks for
    # two granites, tan gneiss); the scans' default merge of ΔE 12 chains them
    # into one region.
    # Still the color-first method. Line-first (regions.segment_image) takes
    # its shapes from drawn lines, and a strip is hatching and stipple from
    # end to end: tried on the 46 strips it left their named area where it
    # was and cut them into half as many pieces again (VECTORIZING.md).
    regs = segment_image_colour(img, body, np.zeros_like(body), to_dz, 1.0 / (m_per_px * ft_per_px), dpi,
                                merge_delta_e=STRIP_MERGE_DELTA_E)
    paper_lab = _lab(paper)
    regs = [r for r in regs if np.linalg.norm(_lab(r["rgb"]) - paper_lab) > BLANK_DELTA_E]
    lum = img.mean(axis=2)
    sat = img.max(axis=2).astype(int) - img.min(axis=2)
    linework = (lum < np.percentile(lum[body], 95) - 110) & (sat < 90) if body.any() else lum < 0

    def colour_under(d_m: float) -> np.ndarray | None:
        """Color of the rock just under the land surface at d_m, linework
        excluded as in the regions' own colors; None where it is mostly
        linework (a dike or band drawn as a dark line)."""
        c = int(round(d_m / m_per_px))
        half, top, depth = int(0.02 * dpi), int(0.015 * dpi), int(0.06 * dpi)
        cols = range(max(0, c - half), min(w, c + half + 1))
        rows = [np.arange(max(0, int(z_row[cc]) + top), min(h, max(0, int(z_row[cc]) + depth))) for cc in cols]
        px = np.concatenate([img[r, cc] for r, cc in zip(rows, cols)]) if cols else np.empty((0, 3))
        ln = np.concatenate([linework[r, cc] for r, cc in zip(rows, cols)]) if cols else np.empty(0, bool)
        if len(px) == 0 or ln.mean() > 0.6:
            return None
        return np.median(px[~ln], axis=0) / 255.0

    return regs, {"colour_under": colour_under, "paper": paper.tolist(), "ft_per_px": ft_per_px}

# ---------------------------------------------------------------- ruled sheets (special folios)
RULED_DPI = 150
RULED_LINE_FRAC = 0.5      # a ruled line is ink across this share of the sheet's width
RULED_BLANK = 0.12         # paper beside a line: under this share of ink
RULED_FRAME_TOL = 0.04     # the frame is the map's size within this


def _mask_runs(mask: np.ndarray) -> list[tuple[int, int]]:
    edges = np.flatnonzero(np.diff(np.concatenate([[0], mask.astype(np.int8), [0]])))
    return [(int(a), int(b) - 1) for a, b in zip(edges[::2], edges[1::2])]


def find_ruled_sections(page: pymupdf.Page, scale: int, face_in: tuple[float, float]) -> tuple[list[dict], dict] | None:
    """The sections of a structure-section sheet printed as ruled drawings in
    the map's frame, with no map under them: (strips, frame corners), or None
    if the sheet is not laid out so.

    The Tenmile special folio (1898) prints its twelve sections on two sheets
    that repeat the map's neatline. Each section hangs from a ruled line
    lettered in the margin, which is where it runs on the map, down to a base
    ruled at a stated height ("9000' above Sea level"), at the map's scale.
    One sheet's lines run across the page and the other's up it. The strip
    reader looks for bands of paper cut into a printed map and finds none of
    this; here the lines are found by their rule.

    `face_in` is the map face's (width, height) in inches, which picks the
    frame among the ruled lines. A strip is what `find_strips` gives, with
    sea level placed below the drawing by the base's height; that height is
    `datum_ft`, None until it is read (`ruled_datum_ft`)."""
    img = render(page, RULED_DPI).astype(np.int16)
    k = RULED_DPI
    best = None
    for turned in (False, True):
        A = img.transpose(1, 0, 2) if turned else img
        lum = A.mean(axis=2)
        paper = np.median(A[lum >= np.percentile(lum, 60)], axis=0)
        ink = np.abs(A - paper).sum(axis=2) > 90
        frac = ndimage.maximum_filter1d(ink.astype(np.uint8), 5, axis=0).astype(bool).mean(axis=1)
        thin = []
        for a, b in _mask_runs(frac >= RULED_LINE_FRAC):
            if b - a > 0.06 * k or a < 0.12 * k or b > len(frac) - 0.12 * k:
                continue
            above = frac[max(0, a - int(0.1 * k)):a - int(0.02 * k)]
            below = frac[b + int(0.02 * k):b + int(0.1 * k)]
            if len(above) and len(below) and above.mean() < RULED_BLANK and below.mean() < RULED_BLANK:
                thin.append((a + b) // 2)
        if best is None or len(thin) > len(best[1]):
            best = (turned, thin, ink)
    turned, thin, ink = best
    want_rows, want_cols = (face_in[0], face_in[1]) if turned else (face_in[1], face_in[0])
    # the frame: the widest pair of rules that is the map's size (a scan's dark
    # edge and the last lettered line can be nearer that size than the frame is)
    frames = [(b - a, a, b) for i, a in enumerate(thin) for b in thin[i + 1:]
              if abs((b - a) / k / want_rows - 1) <= RULED_FRAME_TOL]
    if not frames:
        return None
    _, top, bot = max(frames)
    lettered = [y for y in thin if top + 0.05 * k < y < bot - 0.05 * k]
    colfrac = ndimage.maximum_filter1d(ink.astype(np.uint8), 5, axis=1).astype(bool)[top:bot].mean(axis=0)
    cols = [(a + b) // 2 for a, b in _mask_runs(colfrac >= 0.55) if b - a <= 0.06 * k]
    sides = [(b - a, a, b) for i, a in enumerate(cols) for b in cols[i + 1:]
             if abs((b - a) / k / want_cols - 1) <= RULED_FRAME_TOL]
    if len(lettered) < 2 or not sides:
        return None
    _, x0, x1 = max(sides)
    inside = ink[:, x0 + 4:x1 - 3]
    if inside[top + 4:bot - 3].mean() > 0.5:      # a printed map fills its frame; these sheets are mostly paper
        return None
    row_ink = ndimage.maximum_filter1d(inside.astype(np.uint8), 5, axis=0).astype(bool).mean(axis=1)

    def to_page(col: float, row: float) -> list[float]:
        x, y = (row, col) if turned else (col, row)
        return [x * IN / k, y * IN / k]

    strips = []
    for i, line in enumerate(lettered):
        nxt = lettered[i + 1] if i + 1 < len(lettered) else bot
        rows = np.flatnonzero(row_ink[line + int(0.1 * k):nxt - int(0.03 * k)] >= RULED_LINE_FRAC)
        if not len(rows):
            continue
        base = int(rows[-1]) + line + int(0.1 * k) - 2      # the base rule, under everything drawn
        band = inside[line + 4:base + 1]
        lab, _ = ndimage.label(band)
        body = np.isin(lab, np.unique(lab[-3:][lab[-3:] > 0]))      # what stands on the base; labels float free
        has = body.any(axis=0)
        surf = np.where(has, body.argmax(axis=0), band.shape[0] - 1).astype(float)
        surf = ndimage.median_filter(surf, size=max(3, int(0.05 * k)) | 1)     # a leader line down to the body
        heights_in = (band.shape[0] - 1 - surf) / k
        if heights_in.max() < 0.1:
            continue
        t = np.linspace(0.0, 1.0, len(heights_in))
        if turned:     # read with the sheet turned clockwise: its left end is the page's bottom
            p0, p1 = to_page(x1, line), to_page(x0, line)
            b0, b1 = to_page(x1, base), to_page(x0, base)
            heights_in = heights_in[::-1]
        else:
            p0, p1 = to_page(x0, line), to_page(x1, line)
            b0, b1 = to_page(x0, base), to_page(x1, base)
        step = max(1, len(t) // 600)
        strips.append({
            "label": "?", "group": len(strips), "label_source": "folio_ruled", "surface_method": "folio_strip",
            "trace_pt": [p0, p1], "base_pt": [b0, b1], "sealevel_pt": [b0, b1], "sea_level_from": "datum",
            "datum_ft": None, "heights_in": heights_in[::step].tolist(), "profile_t": t[::step].tolist(),
            "strip": {"length_in": float((x1 - x0) / k), "angle_deg": -90.0 if turned else 0.0, "baseline_contrast": 0.0},
        })
    if len(strips) < 2:
        return None
    c = [to_page(x0, top), to_page(x1, top), to_page(x1, bot), to_page(x0, bot)]
    corners = dict(zip(("tl", "bl", "br", "tr") if turned else ("tl", "tr", "br", "bl"), c))
    return strips, corners


def place_ruled(strips: list[dict], frame: dict, marks: dict, map_corners: dict) -> bool:
    """Give ruled sections their lines on the map: `line_pt` and `letter`.

    The rules the sections hang from are spaced to fit the sheet, not where
    the sections run. Each line runs across the map between two margin marks
    of one letter (`marks`: vtrace.margin_letters on the map sheet, whose face
    is `map_corners`), and the sheet draws them in letter order, down the page
    or across it. A mark's place in the map's face is carried into this
    sheet's frame, which is the same neatline. False if the letters read
    don't number the sections."""
    def box(c: dict) -> tuple[float, float, float, float]:
        xs, ys = [c[k][0] for k in c], [c[k][1] for k in c]
        return min(xs), min(ys), max(xs), max(ys)

    mx0, my0, mx1, my1 = box(map_corners)
    fx0, fy0, fx1, fy1 = box(frame)
    turned = abs(strips[0]["strip"]["angle_deg"]) > 45
    a_side, b_side = ("bottom", "top") if turned else ("left", "right")
    ends = []
    for side in (a_side, b_side):
        by: dict[str, list[float]] = {}
        for letter, pos in marks.get(side, []):
            by.setdefault(letter, []).append(pos)
        ends.append({k: float(np.median(v)) for k, v in by.items()})
    letters = sorted(set(ends[0]) & set(ends[1]))
    if len(letters) != len(strips):
        letters = sorted(set(ends[0]) | set(ends[1]))
    if len(letters) != len(strips):
        return False
    for s, letter in zip(strips, letters):
        a, b = ends[0].get(letter, ends[1].get(letter)), ends[1].get(letter, ends[0].get(letter))
        if turned:      # from the mark on the bottom margin up to the one on the top
            s["line_pt"] = [[fx0 + (a - mx0) / (mx1 - mx0) * (fx1 - fx0), fy1],
                            [fx0 + (b - mx0) / (mx1 - mx0) * (fx1 - fx0), fy0]]
        else:
            s["line_pt"] = [[fx0, fy0 + (a - my0) / (my1 - my0) * (fy1 - fy0)],
                            [fx1, fy0 + (b - my0) / (my1 - my0) * (fy1 - fy0)]]
        s["letter"] = letter
    return True


def ruled_datum_ft(page: pymupdf.Page, strip: dict, step: int = 500) -> float | None:
    """The height printed at a ruled section's base ("9000' above Sea level"),
    read beside the base rule's ends, upright or sideways: a round number of
    feet, a multiple of `step` (Butte's strips stand on 5300')."""
    from .labels import ocr_region

    b0, b1 = np.array(strip["base_pt"][0]), np.array(strip["base_pt"][1])
    u = (b1 - b0) / np.linalg.norm(b1 - b0)
    found = []
    for end, out in ((b0, -u), (b1, u)):
        a, b = end - out * 1.6 * IN, end + out * 0.9 * IN
        rect = pymupdf.Rect(min(a[0], b[0]) - 0.3 * IN, min(a[1], b[1]) - 0.3 * IN,
                            max(a[0], b[0]) + 0.3 * IN, max(a[1], b[1]) + 0.3 * IN)
        for turn in (0, 90, 270):
            for w in ocr_region(page, rect, dpi=400, whitelist="0123456789,'’′", turn=turn):
                digits = "".join(ch for ch in w[4] if ch.isdigit())
                if 4 <= len(digits) <= 5 and int(digits) % step == 0 and 1000 <= int(digits) <= 15000:
                    found.append(float(digits))
    return max(set(found), key=found.count) if found else None


DATUM_PHRASE = re.compile(r"(\d[\d,.]{2,5})\s*(?:feet|ft\b)", re.I)


def strip_datum_ft(page: pymupdf.Page, strip: dict, step: int = 100) -> float | None:
    """The height printed along a strip's base where the strip lies aslant
    ("3000 feet above sea level"), read beside the base's ends with the crop
    turned level both ways: a round number of feet, a multiple of `step`,
    followed by "feet". `ruled_datum_ft` reads only upright or sideways, and
    missed it on every strip of Globe, Bisbee and Clifton (33° to 47°) and
    Ray (65°); the word "feet" keeps other numbers out."""
    from .labels import ocr_turned

    b0, b1 = np.array(strip["base_pt"][0]), np.array(strip["base_pt"][1])
    u = (b1 - b0) / np.linalg.norm(b1 - b0)
    angle = float(np.degrees(np.arctan2(u[1], u[0])))
    found = []
    for end, out in ((b0, -u), (b1, u)):
        a, b = end - out * 1.6 * IN, end + out * 0.9 * IN
        rect = pymupdf.Rect(min(a[0], b[0]) - 0.3 * IN, min(a[1], b[1]) - 0.3 * IN,
                            max(a[0], b[0]) + 0.3 * IN, max(a[1], b[1]) + 0.3 * IN)
        for turn in (angle, angle + 180.0):
            for hit in DATUM_PHRASE.findall(ocr_turned(page, rect, turn, dpi=400)):
                digits = re.sub(r"[,.]", "", hit)
                if digits.isdigit() and 1000 <= int(digits) <= 15000 and int(digits) % step == 0:
                    found.append(float(digits))
    return max(set(found), key=found.count) if found else None


def set_ruled_datum(strips: list[dict], datum_ft: float, scale: int) -> None:
    """Heights above sea level for ruled sections whose base is at `datum_ft`:
    sea level goes below the drawing by that much at the map's scale."""
    for s in strips:
        p0, b0, b1 = (np.array(v, dtype=float) for v in (s["trace_pt"][0], s["base_pt"][0], s["base_pt"][1]))
        down = (b0 - p0) / np.linalg.norm(b0 - p0) * datum_ft * 12.0 / scale * IN
        s["sealevel_pt"] = [(b0 + down).tolist(), (b1 + down).tolist()]
        s["datum_ft"] = datum_ft
        s["profile_ft"] = [datum_ft + h * scale / 12.0 for h in s.pop("heights_in")]


BLANK_DELTA_E = 8.0          # a strip region this close to the paper color is blank paper
STRIP_MERGE_DELTA_E = 8.0


def _sea_row(s: dict, h: int) -> float:
    """Row of sea level in a strip rectified by `rectify` (h rows)."""
    p0 = np.array(s["trace_pt"][0], dtype=float)
    q0 = np.array(s["sealevel_pt"][0], dtype=float)
    b0 = np.array((s.get("base_pt") or s["sealevel_pt"])[0], dtype=float)
    return (h - 1) * np.linalg.norm(q0 - p0) / max(np.linalg.norm(b0 - p0), 1e-9)


def assign_labels(regions: list[dict], labels: list[tuple[float, float, str]], drop_ft: float,
                  colour_under=None) -> list:
    """Each folio label (d_m, z_ft, symbol) names the region it sits in or, as
    folio labels usually sit just above the land surface, the first region
    below it within `drop_ft`.

    Thin units (dikes, narrow bands drawn dark) are too small to be regions and
    merge into their neighbors; a label standing over one would name the wrong
    region. So a label counts only if the rock right under it has the region's
    color, and a region with several symbols takes the best color match."""
    from shapely.geometry import LineString, Point

    from .regions import _lab

    hits: list[list[tuple[str, float]]] = [[] for _ in regions]
    for d, z, sym in labels:
        pt = Point(d, z)
        idx = next((i for i, r in enumerate(regions) if r["geom"].contains(pt)), None)
        if idx is None:
            ray = LineString([(d, z), (d, z - drop_ft)])
            top = -np.inf
            for i, r in enumerate(regions):
                inter = r["geom"].intersection(ray)
                if not inter.is_empty and inter.bounds[3] > top:
                    top, idx = inter.bounds[3], i
        if idx is None:
            continue
        de = 0.0
        if colour_under is not None:
            under = colour_under(d)
            if under is None:
                continue
            de = float(np.linalg.norm(_lab(under) - _lab(regions[idx]["rgb"])))
            if de > LABEL_DELTA_E:
                continue
        hits[idx].append((sym, de))
    # A region that collects several symbols takes the one whose labeled rock
    # looks most like it: the drafters label every thin band where it reaches
    # the surface, so the region's own unit is often outvoted.
    out = []
    for hs in hits:
        if not hs:
            out.append(None)
            continue
        best = {}
        for sym, de in hs:
            best[sym] = min(best.get(sym, 1e9), de)
        sym = min(best, key=lambda k: (best[k], -sum(1 for s_, _ in hs if s_ == k)))
        out.append({"symbol": sym, "how": "label"})
    return out


LABEL_DELTA_E = 20.0


def traced_strip(page: pymupdf.Page, s: dict, scale: int, length_m: float, legend: list[dict]) -> tuple[list[dict], list[dict]] | None:
    """A strip's bodies of rock as a vision model traces them (bodies.trace):
    regions as `strip_regions` has them, and for each the unit the model says
    it is. None where it can't be asked."""
    from . import bodies

    if not bodies.available():
        return None
    mirror = is_mirrored(s["trace_pt"][0], s["trace_pt"][1], s["sealevel_pt"][0])
    img = rectify(page, s, bodies.DPI, mirror=mirror)
    h, w = img.shape[:2]
    sea_row = _sea_row(s, h)
    t = np.linspace(0, 1, w)
    rows = np.arange(h)[:, None]

    def under(profile_ft):
        z_row = sea_row - np.interp(1 - t if mirror else t, s["profile_t"], profile_ft) * 12.0 / scale * bodies.DPI
        return (rows > z_row[None, :] + 1) & (rows < h - 2)
    body = under(s["profile_ft"])
    got = bodies.trace(img, body, legend, under(s["_profile_shown"]) if s.get("_profile_shown") else None)
    if got is None:
        return None
    ft_per_px, m_per_px = scale / 12.0 / bodies.DPI, length_m / (w - 1)
    regs = bodies.regions(img, body, got[0], lambda x, y: (((w - 1 - x) if mirror else x) * m_per_px, (sea_row - y) * ft_per_px),
                          1.0 / (m_per_px * ft_per_px))
    return (regs, [got[1][r["mask_id"] - 1] for r in regs]) if regs else None


def strip_units(page: pymupdf.Page, s: dict, scale: int, length_m: float, known: set[str], canon,
                legend: list[dict] | None = None, trace: bool = True) -> dict:
    """Regions of a folio strip and the unit each one is, from the strip's labels
    (read by a vision model; see vision.py) and, failing a label, a labeled
    region of the same color. Where a vision model traced its bodies (`traced`:
    what it says each is), the regions are those and the names are for
    check._traced_names to give."""
    from . import vision
    from .regions import borrow_labels

    traced = traced_strip(page, s, scale, length_m, legend or []) if trace else None
    regs, ctx = (traced[0], {"colour_under": None, "paper": None}) if traced else \
        strip_regions(page, s, s["profile_t"], s["profile_ft"], scale, length_m)
    if not regs:
        return {"regions": [], "attribution": [], "labels": [], "label_reader": None}
    dpi = 300
    mirror = is_mirrored(s["trace_pt"][0], s["trace_pt"][1], s["sealevel_pt"][0])
    img = rectify(page, s, dpi, mirror=mirror)
    h, w = img.shape[:2]
    read = vision.strip_labels(img)
    labels = []
    for lb in read or []:
        sym = canon(lb["text"])
        if not sym:
            continue
        t = lb["x"] / (w - 1)
        d = (1 - t if mirror else t) * length_m
        z = (_sea_row(s, h) - lb["y"]) / dpi * scale / 12.0
        labels.append((d, z, sym))
    out = assign_labels(regs, labels, drop_ft=0.3 * scale / 12.0, colour_under=ctx["colour_under"])
    return {"regions": regs, "attribution": [a or {"symbol": None, "how": "unmatched"} for a in out] if traced else borrow_labels(regs, out),
            "traced": traced[1] if traced else None,
            "labels": [[round(d, 1), round(z, 1), sym] for d, z, sym in labels],
            "label_reader": f"vision:{vision.READER}" if read is not None else None,
            "paper_rgb": ctx["paper"]}


def legend_columns(page: pymupdf.Page, corners_pt: dict, dpi: int = 200) -> list[np.ndarray]:
    """The legend columns beside an areal-geology sheet's map face (right, and
    on some folios a continuation on the left), trimmed to their ink."""
    xs = [corners_pt[k][0] for k in ("tl", "tr", "br", "bl")]
    ys = [corners_pt[k][1] for k in ("tl", "tr", "br", "bl")]
    pr = page.rect
    y0, y1 = max(pr.y0, min(ys) - 0.4 * IN), min(pr.y1, max(ys) + 0.1 * IN)
    cols = []
    for x0, x1 in ((max(xs[1], xs[2]) + 3, pr.x1), (pr.x0, min(xs[0], xs[3]) - 3)):
        if x1 - x0 < 0.5 * IN:
            continue
        img = render(page, dpi, clip=pymupdf.Rect(x0, y0, x1, y1))
        lum = img.mean(axis=2)
        paper = np.percentile(lum, 90)
        ink = lum < paper - 60
        colfrac = ink.mean(axis=0)
        rowfrac = ink.mean(axis=1)
        if ink.mean() < 0.01:
            continue
        # trim blank paper around the legend (keep a small margin)
        c = np.where(colfrac > 0.004)[0]
        r = np.where(rowfrac > 0.004)[0]
        pad = int(0.05 * dpi)
        cols.append(img[max(0, r[0] - pad):r[-1] + pad, max(0, c[0] - pad):c[-1] + pad])
    return cols
