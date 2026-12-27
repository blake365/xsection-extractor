"""A section's drawing read again by a vision model, where what was read of it
is not the ground: where it begins and ends, its letters, its land surface and
its heights.

What is read by rule goes wrong in a few ways that a person sees at once. The
frame stops at a fold or runs on over the next drawing; the surface follows the
base line, the frame's top rule, a label's leader or rock drawn above the
ground; the heights are the next drawing's. The model is shown the page about
the frame and says which drawings are there (`drawings`), then the drawing by
itself, a piece at a time, and gives its land surface (`ground`), which is moved
onto the ink. Nothing it says counts until the ground agrees with it
(`check._placements`): it doesn't know the ground.
"""

from __future__ import annotations

import re

import cv2
import numpy as np
import pymupdf

from . import vision

IN = 72.0
LEFT, TOP = 46, 24                  # px: the rulers' margins
WIDER, WIDER_IN = 1.3, 3.0          # the page is shown this much of the frame's width past each end of it, and this far at least
OVER_IN, UNDER_IN = 1.6, 1.2        # ... and this far over and under it
PIECE_DPI = 130                     # the drawing itself is shown at this,
PIECE_PX, SHARED_PX = 1250, 150     # in pieces this wide that share this much
DEEP_PX = 820                       # a deeper drawing is shown smaller
AIR_IN, FOOT_IN = 0.7, 0.25         # over its top and under its foot
APART_IN = 0.12                     # two pieces' lines this far apart where they overlap are two lines
BAND_IN = 0.07                      # how far a point may be moved to lie on ink

DRAWINGS = (
    "The picture is a piece of a sheet of geologic cross sections, or of a map with cross sections beside it, with rulers along its top and left side that count the picture's own pixels from its top left corner. "
    "Find every geologic cross section drawn in it: a long picture of the ground cut open, with the land surface along its top, rock units under it, and mostly a scale of heights "
    "standing at one or both ends. A program took the part from x {x0} to {x1}, y {y0} to {y1} for one section, lettered {letter}; it can be cut short, hold two drawings, or "
    "have another's letter. For each drawing give the letters or numerals printed over or beside its two ends (A and A′; prime marks as ' ), where its rock begins and ends "
    "(\"left\" and \"right\": x of the ends of the drawn section itself, not of its letters or numbers), the highest and lowest y of what is drawn (\"top\": of the land surface or of rock "
    "drawn over it; \"bottom\": of its base line), and whether an end is cut off by the edge of this picture. A section that goes on in a second row, or that is bent and stands in "
    "one piece, is one drawing for each row. Leave out maps, legends, columns and scale bars.\n"
    "Reply with ONLY a JSON array: {{\"letters\": [left, right] (null where none is printed), \"left\": x, \"right\": x, \"top\": y, \"bottom\": y, \"cut\": [bool, bool], \"sure\": 0 to 1}}.")

GROUND = (
    "The picture shows {part} geologic cross section, with rulers along its top and left side that count the picture's own pixels from its top left corner. Trace its land surface from left to right: the line of the ground as drawn, with rock under it "
    "and air over it. It is NOT: the frame's top or bottom rule; a level line ruled at a height of the scale; the base line at the foot; a contact, fault or water table under the ground; a "
    "label, its leader line, a well's mast or a tree over the ground; the top of rock drawn restored in the air above the ground (dashed or solid lines, or color, "
    "that go on above a thin line lettered SURFACE, PRESENT SURFACE or the like: then that thin line is the ground). Where a label or a fold in the paper breaks "
    "it, go on straight across. Give a point at every peak, valley and change of slope, and no two more than 60 pixels apart, each right on the line. Begin where the drawn section begins "
    "in this picture and stop where it ends.\n"
    "Reply with ONLY a JSON object: {{\"points\": [[x, y], ...], \"sure\": 0 to 1}}. If no land surface is drawn here, give an empty list.")

GOES_ON = (
    "\nIn the picture beside this one, which overlaps its {side} end, the land surface was found to pass x {x}, y {y} of this picture. It is the same line: find it there and follow it "
    "through the whole picture, also where rock is drawn above it.")


def available() -> bool:
    return vision.available()


def _ruled(img: np.ndarray) -> np.ndarray:
    """A picture with rulers along its top and left side. They count the whole picture's own pixels, its margins
    with them: with rulers that began at the drawing, answers came moved by the margin (as bodies.py found)."""
    h, w = img.shape[:2]
    out = np.full((TOP + h + 4, LEFT + w + 4, 3), 255, np.uint8)
    out[TOP:TOP + h, LEFT:LEFT + w] = img
    for x in range(50, LEFT + w + 1, 50):
        cv2.line(out, (x, TOP - (8 if x % 100 == 0 else 4)), (x, TOP - 1), (0, 0, 0), 1)
        if x % 100 == 0:
            tw = cv2.getTextSize(str(x), cv2.FONT_HERSHEY_SIMPLEX, 0.42, 1)[0][0]
            cv2.putText(out, str(x), (x - tw // 2, TOP - 11), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 0, 0), 1, cv2.LINE_AA)
    for y in range(50, TOP + h + 1, 50):
        cv2.line(out, (LEFT - (8 if y % 100 == 0 else 4), y), (LEFT - 1, y), (0, 0, 0), 1)
        if y % 100 == 0:
            tw = cv2.getTextSize(str(y), cv2.FONT_HERSHEY_SIMPLEX, 0.42, 1)[0][0]
            cv2.putText(out, str(y), (LEFT - 11 - tw, y + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 0, 0), 1, cv2.LINE_AA)
    return out


def _shown(page: pymupdf.Page, clip: pymupdf.Rect, dpi: float, wide: int, deep: int) -> tuple[np.ndarray, float]:
    """The page's part drawn at `dpi` or smaller, within wide x deep px: (picture, px a point)."""
    from .raster import render

    k = min(dpi / IN, wide / clip.width, deep / clip.height)
    big = render(page, int(min(300, max(100, k * IN * 1.6))), clip=clip)
    size = (max(1, int(round(clip.width * k))), max(1, int(round(clip.height * k))))
    return cv2.resize(big, size, interpolation=cv2.INTER_AREA), k


def _num(v) -> float | None:
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return v if np.isfinite(v) else None


def drawings(page: pymupdf.Page, frame, letter: str) -> list[dict]:
    """The section drawings on the page about a frame, in page points:
    {"letters", "box", "cut", "sure", "share": how much of the narrower of the two the frame and it have in common}."""
    f = pymupdf.Rect(frame) & page.rect
    if f.is_empty or f.width < 20 or f.height < 10:
        return []
    wide = max(WIDER * f.width, WIDER_IN * IN)
    clip = pymupdf.Rect(f.x0 - wide, f.y0 - OVER_IN * IN, f.x1 + wide, f.y1 + UNDER_IN * IN) & page.rect
    img, k = _shown(page, clip, 110, vision.MAX_SIDE - LEFT - 8, 690)
    at = lambda x, y: (LEFT + int((x - clip.x0) * k), TOP + int((y - clip.y0) * k))     # noqa: E731
    (x0, y0), (x1, y1) = at(f.x0, f.y0), at(f.x1, f.y1)
    got = vision.ask_image(vision._png(_ruled(img)), DRAWINGS.format(x0=x0, x1=x1, y0=y0, y1=y1, letter=letter or "?"))
    out = []
    for g in got if isinstance(got, list) else []:
        v = [_num(g.get(n)) for n in ("left", "top", "right", "bottom")] if isinstance(g, dict) else [None]
        if None in v or v[2] - v[0] < 40 or v[3] - v[1] < 8:
            continue
        box = pymupdf.Rect(clip.x0 + (v[0] - LEFT) / k, clip.y0 + (v[1] - TOP) / k, clip.x0 + (v[2] - LEFT) / k, clip.y0 + (v[3] - TOP) / k)
        both = box & f
        letters = g.get("letters") if isinstance(g.get("letters"), list) else []
        cut = g.get("cut") if isinstance(g.get("cut"), list) else []
        share = 0.0 if both.is_empty else both.width / min(box.width, f.width) * both.height / min(box.height, f.height)
        out.append({"letters": [(str(t).strip() or None) if t is not None else None for t in (letters + [None, None])[:2]], "box": list(box),
                    "cut": [bool(c) for c in (cut + [False, False])[:2]], "sure": _num(g.get("sure")) or 0.0, "share": round(share, 2)})
    return out


def _dark(page: pymupdf.Page, clip: pymupdf.Rect, dpi: int) -> np.ndarray:
    """How much darker each pixel is than what is just over and under it, 0 to 1: thin lines."""
    from .raster import render

    lum = render(page, dpi, clip=clip).astype(np.float32).mean(axis=2)
    size = int(0.06 * dpi) | 1
    paper = cv2.morphologyEx(lum, cv2.MORPH_CLOSE, np.ones((size, 1), np.uint8))
    return np.clip((paper - lum) / 60.0, 0, 1)


def on_ink(page: pymupdf.Page, pts: np.ndarray, dpi: int = 150, band_in: float = BAND_IN) -> tuple[np.ndarray, float]:
    """A surface moved onto the drawn line it runs beside, a point every 2 pt: (points, the share of the way on ink)."""
    from scipy import ndimage

    s = dpi / IN
    clip = pymupdf.Rect(pts[0, 0], pts[:, 1].min() - 0.2 * IN, pts[-1, 0], pts[:, 1].max() + 0.2 * IN) & page.rect
    ink = _dark(page, clip, dpi)
    h, w = ink.shape
    base = np.interp(clip.x0 + (np.arange(w) + 0.5) / s, pts[:, 0], pts[:, 1])
    mid = (base - clip.y0) * s
    r = max(3, int(band_in * dpi))
    rows = np.clip(np.round(mid[:, None] + np.arange(-r, r + 1)[None, :]), 0, h - 1).astype(int)
    near = ink[rows, np.arange(w)[:, None]]                                 # (w, 2r+1): the band about the line as given
    cost = 1 - near + 0.25 * (np.abs(np.arange(-r, r + 1)) / r)[None, :] ** 2
    total, came = cost[0].copy(), np.zeros((w, 2 * r + 1), np.int8)
    for x in range(1, w):
        stay = total
        up = np.r_[np.inf, total[:-1]] + 0.15
        down = np.r_[total[1:], np.inf] + 0.15
        pick = np.argmin([stay, up, down], axis=0)
        came[x] = np.array([0, -1, 1], np.int8)[pick]
        total = np.choose(pick, [stay, up, down]) + cost[x]
    j = int(np.argmin(total))
    path = np.zeros(w, int)
    for x in range(w - 1, -1, -1):
        path[x] = j
        j += int(came[x, j])
    share = float((ndimage.maximum_filter1d(near[np.arange(w), path], 3) > 0.35).mean())
    ys = clip.y0 + (np.clip(mid + path - r, 0, h - 1) + 0.5) / s
    ys = ndimage.median_filter(ys, size=max(3, int(0.03 * dpi) | 1))
    xs = np.arange(pts[0, 0], pts[-1, 0] + 0.5, 2.0)
    return np.c_[xs, np.interp(xs, clip.x0 + (np.arange(w) + 0.5) / s, ys)], share


def ground(page: pymupdf.Page, box) -> dict | None:
    """The land surface of a drawing: {"points" on ink, "raw" as given, "ink", "sure"}, or None."""
    b = pymupdf.Rect(box) & page.rect
    if b.is_empty or b.width < 20 or b.height < 8:
        return None
    clip = pymupdf.Rect(b.x0 - 0.15 * IN, b.y0 - AIR_IN * IN, b.x1 + 0.15 * IN, b.y1 + FOOT_IN * IN) & page.rect
    k = min(PIECE_DPI / IN, DEEP_PX / clip.height)
    step = (PIECE_PX - SHARED_PX) / k
    n = 1 if clip.width * k <= PIECE_PX else int(np.ceil((clip.width * k - SHARED_PX) / (PIECE_PX - SHARED_PX)))
    asks = []
    for i in range(n):
        x0 = clip.x0 if n == 1 else min(clip.x0 + i * step, clip.x1 - PIECE_PX / k)
        piece = pymupdf.Rect(x0, clip.y0, min(x0 + PIECE_PX / k, clip.x1), clip.y1)
        img, kk = _shown(page, piece, k * IN, PIECE_PX, DEEP_PX)
        asks.append((piece, kk, _ruled(img)))
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as pool:
        said = list(pool.map(lambda a: vision.ask_image(vision._png(a[2]), GROUND.format(part="a" if n == 1 else "part of a")), asks))
    def placed(i: int, g) -> tuple[np.ndarray, float] | None:
        piece, kk, _ = asks[i]
        raw = g.get("points") if isinstance(g, dict) else None
        pts = sorted((piece.x0 + (p[0] - LEFT) / kk, piece.y0 + (p[1] - TOP) / kk) for p in raw or []
                     if isinstance(p, (list, tuple)) and len(p) == 2 and all(_num(v) is not None for v in p))
        return (np.array(pts, float), _num(g.get("sure")) or 0.0) if len(pts) >= 2 else None

    got = [placed(i, g) for i, g in enumerate(said)]
    # Where two pieces part company in the strip they share, one of them followed the rock drawn above the ground, or
    # a bed under it: asked again beside the one that reads lowest there, told where the line comes in.
    for order, back in ((range(1, n), -1), (range(n - 2, -1, -1), 1)):
        for i in order:
            a, b = got[i + back], got[i]
            if a is None or b is None:
                continue
            x = (max(asks[i][0].x0, asks[i + back][0].x0) + min(asks[i][0].x1, asks[i + back][0].x1)) / 2
            ya, yb = (float(np.interp(x, q[0][:, 0], q[0][:, 1])) for q in (a, b))
            if ya - yb < APART_IN * IN:
                continue
            piece, kk, picture = asks[i]
            side, at = ("left", int(TOP + (ya - piece.y0) * kk)) if back < 0 else ("right", int(TOP + (ya - piece.y0) * kk))
            told = GROUND.format(part="part of a") + GOES_ON.format(side=side, y=at, x=int(LEFT + (x - piece.x0) * kk))
            new = placed(i, vision.ask_image(vision._png(picture), told))
            if new is not None and abs(float(np.interp(x, new[0][:, 0], new[0][:, 1])) - ya) < APART_IN * IN:
                got[i] = new
    parts, sure = [q[0] for q in got if q is not None], [q[1] for q in got if q is not None]
    if not parts:
        return None
    # two pieces share a strip: each goes as far as its middle
    line: list = []
    for i, p in enumerate(parts):
        lo = -np.inf if i == 0 else (parts[i - 1][-1, 0] + p[0, 0]) / 2
        hi = np.inf if i == len(parts) - 1 else (p[-1, 0] + parts[i + 1][0, 0]) / 2
        line += [q for q in p if lo <= q[0] < hi]
    pts = np.array(line)
    pts = pts[np.r_[True, np.diff(pts[:, 0]) > 0.3]]
    if len(pts) < 3 or pts[-1, 0] - pts[0, 0] < 0.5 * IN:
        return None
    moved, share = on_ink(page, pts)
    return {"points": moved.tolist(), "raw": pts.tolist(), "ink": round(share, 2), "sure": round(min(sure), 2)}


LETTER_MOST = 2             # letters in a section's name (AA, BB)
ROMAN_RE = re.compile(r"^X{0,3}(?:IX|IV|V?I{0,3})$")       # PP 281's are numbered I to XXX
COMPASS = {"N", "S", "E", "W", "NE", "NW", "SE", "SW"}


def _name(text: str | None) -> str | None:
    """A section's letter from what is printed at one end of it, its primes off."""
    t = (text or "").replace(" ", "").rstrip("'′’‘`\"″´").upper()
    return t if t.isascii() and t.isalpha() and (1 <= len(t) <= LETTER_MOST or ROMAN_RE.match(t)) else None


def read(page: pymupdf.Page, frame, letter: str) -> dict | None:
    """A section's drawing read again: its frame, ends, land surface, scales of
    height (None where none was read) and letters, or None where the model finds
    no drawing at the frame, or no land surface in it. The one taken holds the most
    of the frame; of two much alike in that, the one with the section's letter."""
    from dataclasses import asdict

    from .section import _vision_end_axes

    near = [d for d in drawings(page, frame, letter) if d["share"] > 0.25]
    if not near:
        return None
    lettered = [d for d in near if letter in (_name(d["letters"][0]), _name(d["letters"][1]))]
    got = max(lettered or near, key=lambda d: d["share"] * (d["box"][2] - d["box"][0]))
    top = ground(page, got["box"])
    if not top:
        return None
    pts, box = top["points"], pymupdf.Rect(got["box"])
    a, b = _vision_end_axes(page, box)
    left, right = (_name(t) for t in got["letters"])
    if not left and not right:      # numbered: map 4470's 8 to 8'
        n = [re.sub(r"\W", "", t or "") for t in got["letters"]]
        left = right = n[0] if n[0] == n[1] and n[0].isdigit() and len(n[0]) <= 2 else None
    if left in COMPASS and right in COMPASS and left != right:      # which way it looks, not its letters
        left = right = None
    own = left or right
    return {"frame_pt": [box.x0, min(box.y0, min(q[1] for q in pts) - 2), box.x1, box.y1], "extent_x_pt": [pts[0][0], pts[-1][0]],
            "surface_pt": pts, "base_y_pt": box.y1, "axis": asdict(a or b) if a or b else None, "axis_right": asdict(b) if a and b else None,
            "letters": got["letters"], "letter": own if own and letter not in (left, right) else letter if letter in (left, right) else None,
            "line_to": right if left and right and left != right else None, "ink": top["ink"], "sure": min(got["sure"], top["sure"]),
            "said": f"{' to '.join(str(t) for t in got['letters'])}, {box.width / IN:.1f} in wide (read before: "
                    f"{(frame[2] - frame[0]) / IN:.1f}), its land surface {top['ink']:.0%} on ink"}
