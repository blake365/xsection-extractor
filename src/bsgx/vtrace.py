"""Section lines on a map plate, located by a vision model.

The pipeline's own trace finders (vector strokes, dark-pixel lines between OCR
letters, a straight line of the section's length) fail most on scanned maps:
OCR misses or misreads the end letters, and a line of the right length is
often some other line. A vision model reads the letters reliably. It is shown
the plate in tiles at legible size and lists the cross-section end labels; the
drawn line between a letter and its primed partner is then traced in the image
(ink-following, so a bend survives), and its traced ends are the trace.

Coordinates are page points of the plate as printed.
"""

import math
import os
import re
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pymupdf

from . import vision
from .pdfgeom import PT_PER_IN as IN
from .raster import page_print, pixmap

TILE_DPI = 110
TILE_PX = 1400
OVERLAP_PX = 200
TRACE_DPI = 150

PROMPT = ("It is a tile of a geologic map. Cross-section lines are thin straight lines drawn across the map with a "
          "capital letter at each end, the second with a prime mark (A and A', B and B'), often with a short tick or "
          "arrow at the line's end. List every cross-section end label in this tile. Do not list other letters (unit "
          "symbols such as Qa or Jn, place names, grid or township letters). Reply with ONLY a JSON array of "
          "{\"letter\": str, \"prime\": bool, \"x\": int, \"y\": int} giving the label's centre in pixels of this "
          "tile, or [] if there are none.")

_labels_cache: dict[tuple, list[dict]] = {}


def section_labels(page: pymupdf.Page, key: str) -> list[dict]:
    """Every cross-section end label on a page: {"letter", "prime", "x", "y"} in
    page points. `key` identifies the page (sheet hash, page, scale) for the
    in-process cache; model replies are cached on disk by image anyway."""
    if key in _labels_cache:
        return _labels_cache[key]
    if not vision.available():
        return []
    k = TILE_DPI / 72.0
    W, H = page.rect.width * k, page.rect.height * k
    step = TILE_PX - OVERLAP_PX
    clips = []
    y = 0.0
    while y < H:
        x = 0.0
        while x < W:
            clips.append(pymupdf.Rect(x / k, y / k, min(W, x + TILE_PX) / k, min(H, y + TILE_PX) / k))
            x += step
        y += step

    def read(tile):
        clip, got = tile
        out = []
        for g in got if isinstance(got, list) else []:
            try:
                letter = str(g["letter"]).strip().upper()[:1]
                if not letter.isalpha():
                    continue
                out.append({"letter": letter, "prime": bool(g.get("prime")),
                            "x": clip.x0 + float(g["x"]) / k, "y": clip.y0 + float(g["y"]) / k})
            except (KeyError, TypeError, ValueError):
                continue
        return out

    found = [lab for tile in _ask_tiles(page, clips, k, PROMPT, "section letters") for lab in read(tile)]
    merged: list[dict] = []
    for f in found:   # tiles overlap: one label can be reported twice
        if not any(m["letter"] == f["letter"] and m["prime"] == f["prime"] and
                   math.hypot(m["x"] - f["x"], m["y"] - f["y"]) < 0.15 * IN for m in merged):
            merged.append(f)
    _labels_cache[key] = merged
    return merged


# Plates read again closer where a section's letters went unread (off with
# BSGX_VISION_REREAD=off). On the 21 maps of the eye pass's hairlines with no
# letter read (2026-12-16) it placed 52 sections, nearly all on the lines
# found by eye, for about 4,100 vision calls; the other 92 maps with a
# section with no line want some 15,000 more, once (Blake: not a cost to
# avoid).
REREAD = os.environ.get("BSGX_VISION_REREAD", "on") != "off"
REREAD_DPI = 200         # letters about 20 px high to the model, against 11 at TILE_DPI
REREAD_PROMPT = (
    "It is a tile of an old scanned geologic map. Lines of cross section cross it: thin straight lines, often as "
    "fine as the land-grid lines, with a capital letter at each end ({wanted}), the second with a prime. "
    "The letters can be small, italic, set at an angle or upside down, in the map's margin or on its border, or "
    "beside place names. List every one of these letters you can find: {wanted}. Reply with ONLY a JSON array of "
    "{{\"letter\": str, \"prime\": bool, \"x\": int, \"y\": int}} giving its centre in pixels of this tile, "
    "or [] if there are none.")

_closer_cache: dict[tuple, list[dict]] = {}


def section_labels_closer(page: pymupdf.Page, key: str, letters: list[str],
                          within: pymupdf.Rect | None = None) -> list[dict]:
    """The section letters `letters` (and their primes) on a page, read
    again at REREAD_DPI with a prompt that names them and says what they can
    look like: {"letter", "prime", "x", "y"} in page points. For the letters
    the plate's tiles at TILE_DPI missed on old scans, small italic letters
    among place names, at an angle or in a margin (the eye pass's hairlines,
    2026-12-15): on ten of those sections, the tile at 200 dpi holding a
    true end read its letter at 11 of 20 ends with PROMPT and 16 of 20 so.
    `within`: the part of the page to read (a map face and its margins),
    else all of it; about 35 tiles a plate of 30 by 40 in."""
    wanted = sorted({x for x in letters if x and len(x) == 1 and x.isalpha()})
    if not wanted or not vision.available():
        return []
    region = (within & page.rect) if within is not None else page.rect
    ck = (key, tuple(wanted), tuple(round(v, 1) for v in region))
    if ck in _closer_cache:
        return _closer_cache[ck]
    k = REREAD_DPI / 72.0
    step = (TILE_PX - OVERLAP_PX) / k
    clips = []
    y = region.y0
    while y < region.y1:
        x = region.x0
        while x < region.x1:
            clips.append(pymupdf.Rect(x, y, min(region.x1, x + TILE_PX / k), min(region.y1, y + TILE_PX / k)))
            x += step
        y += step
    prompt = REREAD_PROMPT.format(wanted=", ".join(f"{x} and {x}'" for x in wanted))
    found = []
    for clip, got in _ask_tiles(page, clips, k, prompt, "section letters closer"):
        for g in got if isinstance(got, list) else []:
            try:
                letter = str(g["letter"]).strip().upper()[:1]
                if letter in wanted:
                    found.append({"letter": letter, "prime": bool(g.get("prime")),
                                  "x": clip.x0 + float(g["x"]) / k, "y": clip.y0 + float(g["y"]) / k})
            except (KeyError, TypeError, ValueError):
                continue
    merged: list[dict] = []
    for f in found:
        if not any(m["letter"] == f["letter"] and m["prime"] == f["prime"] and
                   math.hypot(m["x"] - f["x"], m["y"] - f["y"]) < 0.15 * IN for m in merged):
            merged.append(f)
    _closer_cache[ck] = merged
    return merged


FRAMES_PROMPT = (
    "It is part of a published geologic map sheet, at low resolution. List every geologic CROSS SECTION drawn on "
    "it: a long, low drawing of rock layers seen from the side, under a land-surface profile, with a vertical "
    "elevation scale at one or both ends and usually a letter at each end (A and A', B and B'). Do not list the "
    "map itself, columnar sections (tall narrow columns of rock layers), correlation charts, legends or index "
    "maps. For each give its bounding box, from the elevation scale at its left end to the one at its right end "
    "and from its highest ground to its base, and its letter if you can read it (else null). Reply with ONLY a "
    "JSON array of {\"letter\": str|null, \"x0\": int, \"y0\": int, \"x1\": int, \"y1\": int}, in pixels of "
    "this image; [] if there are none.")
MARGIN_PROMPT = (
    "This is a strip along one edge of an old geologic map: the map's margin, with a little of the map beside "
    "it. Lines of cross section cross the map, and where each meets the edge a single capital letter is printed "
    "in the margin, alone, beside the map's border (not part of a place name, a number or a title). List those "
    "letters. Reply with ONLY a JSON array of {\"letter\": str, \"x\": int, \"y\": int}, the centre of each "
    "letter in pixels of this image; [] if there are none.")
MARGIN_DPI = 150
MARGIN_IN = 0.45     # how far outside the map's edge a section letter is looked for


def margin_letters(page: pymupdf.Page, corners_pt: dict) -> dict[str, list[tuple[str, float]]]:
    """The section letters a vision model reads in a map's four margins:
    {"left" | "right": [(letter, y)], "top" | "bottom": [(letter, x)]} in
    page points. For maps whose section lines run from edge to edge under one
    letter (the Tenmile special folio: A to F down its sides, G to M along its
    top and bottom); Tesseract reads two or three of six."""
    if not vision.available():
        return {}
    xs = [corners_pt[c][0] for c in ("tl", "tr", "br", "bl")]
    ys = [corners_pt[c][1] for c in ("tl", "tr", "br", "bl")]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    d, inn = MARGIN_IN * IN, 0.12 * IN
    k = MARGIN_DPI / 72.0
    clips, sides = [], []
    for side in ("left", "right", "top", "bottom"):
        for i in range(3):      # three pieces a side, overlapping, so a letter is a dozen pixels high to the model
            if side in ("left", "right"):
                a, b = y0 + (y1 - y0) * (i / 3) - 0.2 * IN, y0 + (y1 - y0) * ((i + 1) / 3) + 0.2 * IN
                r = pymupdf.Rect(x0 - d, a, x0 + inn, b) if side == "left" else pymupdf.Rect(x1 - inn, a, x1 + d, b)
            else:
                a, b = x0 + (x1 - x0) * (i / 3) - 0.2 * IN, x0 + (x1 - x0) * ((i + 1) / 3) + 0.2 * IN
                r = pymupdf.Rect(a, y0 - d, b, y0 + inn) if side == "top" else pymupdf.Rect(a, y1 - inn, b, y1 + d)
            # A face placed from its graticule can have a corner off the
            # page, and a margin beyond it is then no picture at all (I-2670:
            # a strip 0 px high, which MuPDF can't write as a PNG).
            if (r & page.rect).is_empty:
                continue
            clips.append(r & page.rect)
            sides.append(side)
    out: dict[str, list[tuple[str, float]]] = {"left": [], "right": [], "top": [], "bottom": []}
    for i, (clip, got) in enumerate(_ask_tiles(page, clips, k, MARGIN_PROMPT, "margin letters")):
        side = sides[clips.index(clip)] if clip in clips else sides[i]
        for g in got if isinstance(got, list) else []:
            try:
                letter = str(g["letter"]).strip().upper()
                x, y = clip.x0 + float(g["x"]) / k, clip.y0 + float(g["y"]) / k
            except (KeyError, TypeError, ValueError):
                continue
            if len(letter) == 1 and letter.isalpha():
                out[side].append((letter, y if side in ("left", "right") else x))
    return out


FRAMES_DPI = 45
FRAMES_CLOSER_DPI = 90
FRAMES_TILE_PX = 1400
FRAMES_OVERLAP_PX = 300


def section_frames(page: pymupdf.Page, dpi: int = FRAMES_DPI, sideways: bool = False) -> list[dict]:
    """The cross sections drawn on a plate, boxed by a vision model:
    {"letter": str | None, "rect": [x0, y0, x1, y1]} in page points.

    The plate is shown whole at 45 dpi in a few overlapping tiles: a section
    is a large thing, and the model sees one where the page's OCR read neither
    its letters nor enough of its ticks (all five on Bulletin 1181-L, whose
    sections are an inch and a half wide, and on OF-64-108, a faint print).
    A section cut by a tile's edge comes back in pieces, which are joined.
    The boxes are rough; the section reader reads the axes inside them.

    `dpi` above 45 is a closer look, for a map on which nothing was found: a
    section an inch high on a sheet 44 in wide is 45 px of a tile, and the
    model passed over SIM 3073's (`FRAMES_CLOSER_DPI`).

    `sideways`: the drawings that run up the page and not across it. The
    model boxes those too, asked the same question: 183 that no section
    covered lay in the replies for 88 maps, dropped here as taller than wide
    (2026-12-31). They are read on the plate's turned copy (`check._readings`)."""
    if not vision.available():
        return []

    def along(r: pymupdf.Rect) -> pymupdf.Rect:
        """A rectangle with the way the drawings run as its x."""
        return pymupdf.Rect(r.y0, r.x0, r.y1, r.x1) if sideways else r

    far = page.rect.height if sideways else page.rect.width
    k = dpi / 72.0
    W, H = page.rect.width * k, page.rect.height * k
    T, step = FRAMES_TILE_PX, FRAMES_TILE_PX - FRAMES_OVERLAP_PX
    nx = max(1, math.ceil((W - FRAMES_OVERLAP_PX) / step))
    ny = max(1, math.ceil((H - FRAMES_OVERLAP_PX) / step))
    clips = []
    for iy in range(ny):
        for ix in range(nx):
            x0 = 0.0 if nx == 1 else ix * (W - T) / (nx - 1)
            y0 = 0.0 if ny == 1 else iy * (H - T) / (ny - 1)
            clips.append(pymupdf.Rect(x0 / k, y0 / k, min(W, x0 + T) / k, min(H, y0 + T) / k))
    found = []
    for clip, got in _ask_tiles(page, clips, k, FRAMES_PROMPT, "section frames"):
        for g in got if isinstance(got, list) else []:
            try:
                r = pymupdf.Rect(clip.x0 + float(g["x0"]) / k, clip.y0 + float(g["y0"]) / k,
                                 clip.x0 + float(g["x1"]) / k, clip.y0 + float(g["y1"]) / k)
            except (KeyError, TypeError, ValueError):
                continue
            letter = str(g.get("letter") or "").strip().upper()[:1]
            if r.width > 4 and r.height > 4:
                r, tile = along(r), along(clip)
                # an end the tile didn't cut is a reading of the section's end
                ends = ([r.x0] if r.x0 > tile.x0 + 0.3 * IN or tile.x0 <= 0 else [],
                        [r.x1] if r.x1 < tile.x1 - 0.3 * IN or tile.x1 >= far - 1 else [])
                found.append([r, [letter] if letter.isalpha() else [], ends])
    # Join the pieces of one section: boxes on one row that overlap or touch,
    # and don't carry different letters.
    joined = True
    while joined:
        joined = False
        for i in range(len(found)):
            for j in range(i + 1, len(found)):
                a, b = found[i][0], found[j][0]
                rows = min(a.y1, b.y1) - max(a.y0, b.y0)
                gap = max(a.x0, b.x0) - min(a.x1, b.x1)
                la, lb = set(found[i][1]), set(found[j][1])
                if rows >= 0.5 * min(a.height, b.height) and gap <= 0.3 * IN and (not la or not lb or la & lb):
                    found[i] = [a | b, found[i][1] + found[j][1],
                                (found[i][2][0] + found[j][2][0], found[i][2][1] + found[j][2][1])]
                    del found[j]
                    joined = True
                    break
            if joined:
                break
    out = []
    for r, letters, (lefts, rights) in found:
        # Joined pieces overlap, and each tile gave the section's end where it
        # saw it, half an inch to an inch and a half out at this resolution.
        # The union keeps the worst of them (I-2540-A B: 1.4 in past its right
        # scale, which the strip read at that end then missed); the middle one
        # is nearer.
        r = pymupdf.Rect(float(np.median(lefts)) if lefts else r.x0, r.y0,
                         float(np.median(rights)) if rights else r.x1, r.y1)
        if r.width < 1.0 * IN or r.width < 1.5 * r.height:
            continue    # a section is wide and low
        letter = max(set(letters), key=lambda c: (letters.count(c), c)) if letters else None
        out.append({"letter": letter, "rect": list(along(r))})
    return out


SURFACE_DPI = 170
SURFACE_PROMPT = (
    "It is part of a geologic cross section. On some, the rocks are coloured above the ground as well as below it, and "
    "the ground is a thin line across the drawing with the word SURFACE (or LAND SURFACE, GROUND SURFACE, PRESENT "
    "SURFACE) printed in small letters on or beside it. List every place in this image where such a word is printed. "
    "Do not list any other word. Reply with ONLY a JSON array of {\"text\": str, \"x\": int, \"y\": int} giving each "
    "word's centre in pixels of this image, or [] if there are none.")


def surface_words(page: pymupdf.Page, frame: pymupdf.Rect) -> list[tuple]:
    """Where SURFACE is printed on a drawing, as a vision model reads it: a
    box round each in page points. OCR reads one of two or three on a scan,
    set on a slope over dark color."""
    if not vision.available():
        return []
    k = SURFACE_DPI / 72.0
    clip = (frame + (0, -0.1 * IN, 0, 0.1 * IN)) & page.rect
    step, wide = 1200 / k, 1400 / k
    clips = [pymupdf.Rect(x, clip.y0, min(clip.x1, x + wide), clip.y1)
             for x in np.arange(clip.x0, max(clip.x0 + 1, clip.x1 - (wide - step)), step)]
    out = []
    for c, got in _ask_tiles(page, clips, k, SURFACE_PROMPT, "surface words"):
        for g in got if isinstance(got, list) else []:
            try:
                x, y, text = c.x0 + float(g["x"]) / k, c.y0 + float(g["y"]) / k, str(g["text"])
            except (KeyError, TypeError, ValueError):
                continue
            if "SURFACE" in text.upper() and not any(math.hypot(x - (o[0] + o[2]) / 2, y - (o[1] + o[3]) / 2) < 0.3 * IN
                                                     for o in out):
                out.append((x - 14, y - 4, x + 14, y + 4))
    return out


GRATICULE_PROMPT = (
    "It is a tile of a scanned geologic map. List every latitude or longitude label printed in it: degree "
    "values such as 35°30' or 82°22'30\", usually at the map's corners and along its edges, often small and "
    "faint. Do not list other numbers (elevations, section numbers, grid or township labels). Reply with ONLY "
    "a JSON array of {\"text\": str, \"x\": int, \"y\": int} giving each label's centre in pixels of this "
    "tile, or [] if there are none.")


def _ask_tiles(page: pymupdf.Page, clips: list, k: float, prompt: str, tag: str) -> list[tuple]:
    """(clip, the model's reply) for each tile of a page.

    A tile whose reply is cached isn't rendered: the index from (page, tile)
    to the reply finds it (rendering the tiles of a large scan only to look
    their answers up took 15-30 s a run). The rest are rendered one after
    another, since rendering in threads made the pixels depend on which tile
    got there first (see raster.pixmap), and then asked in threads."""
    here = page_print(page)
    replies: dict[int, object] = {}
    todo = []
    for i, clip in enumerate(clips):
        where = f"{here}:{[round(v, 2) for v in clip]}:{k:.5f}"
        hit = vision.cached_at(where, tag)
        if hit is not vision.MISSING:
            replies[i] = hit
            continue
        pix = pixmap(page, matrix=pymupdf.Matrix(k, k), clip=clip, alpha=False)
        todo.append((i, where, pix.tobytes("png"), pix.width, pix.height))

    def ask(t):
        i, where, png, w, h = t
        return i, vision.ask_image(png, f"The tile is {w}x{h} px. " + prompt, at=(where, tag))

    if todo:
        with ThreadPoolExecutor(max_workers=6) as pool:
            replies.update(pool.map(ask, todo))
    return [(clip, replies[i]) for i, clip in enumerate(clips)]


def _tiles(page: pymupdf.Page) -> list[pymupdf.Rect]:
    k = TILE_DPI / 72.0
    W, H = page.rect.width * k, page.rect.height * k
    step = TILE_PX - OVERLAP_PX
    clips = []
    y = 0.0
    while y < H:
        x = 0.0
        while x < W:
            clips.append(pymupdf.Rect(x / k, y / k, min(W, x + TILE_PX) / k, min(H, y + TILE_PX) / k))
            x += step
        y += step
    return clips


def graticule_words(page: pymupdf.Page) -> list[tuple]:
    """Lat/lon labels on a scanned plate read by a vision model, as word
    tuples (x0, y0, x1, y1, text) in page points with a nominal box around the
    model's center. For corner labels too small or faint for Tesseract (Bat
    Cave's, whose page scale then came out 0.36 instead of 0.50). Replies are
    cached on disk by image."""
    if not vision.available():
        return []
    k = TILE_DPI / 72.0

    def read(tile):
        clip, got = tile
        out = []
        for g in got if isinstance(got, list) else []:
            try:
                x, y = clip.x0 + float(g["x"]) / k, clip.y0 + float(g["y"]) / k
                out.append((x - 15, y - 4, x + 15, y + 4, str(g["text"]).replace(" ", "")))
            except (KeyError, TypeError, ValueError):
                continue
        return out

    return [w for tile in _ask_tiles(page, _tiles(page), k, GRATICULE_PROMPT, "graticule labels") for w in read(tile)]


LAND_PROMPT = (
    "It is a tile of a scanned geologic map. The map may show the public land survey: a grid of square-mile "
    "sections, each with its number (1 to 36) printed alone near the middle of its square, and townships and "
    "ranges labeled like T. 12 N. and R. 20 W., usually in the margins. List every section number and every "
    "township or range label in this tile. Do not list other numbers: elevations, contour labels, dips beside "
    "strike symbols, well, mine or sample numbers, road numbers, latitudes and longitudes. Reply with ONLY a JSON "
    "array of {\"kind\": \"section\" or \"town\", \"text\": str, \"x\": int, \"y\": int} giving each one's "
    "center in pixels of this tile, or [] if there are none.")


def land_words(page: pymupdf.Page) -> list[tuple]:
    """The section numbers and township and range labels a vision model reads
    on a plate, for landgrid.py: (x, y, "section" or "town", text) in page
    points. Tesseract reads a tenth of the section numbers of a colored map,
    among hundreds of dips. Replies are cached on disk by image."""
    if not vision.available():
        return []
    k = TILE_DPI / 72.0
    out: list[tuple] = []
    for clip, got in _ask_tiles(page, _tiles(page), k, LAND_PROMPT, "land survey labels"):
        for g in got if isinstance(got, list) else []:
            try:
                x, y = clip.x0 + float(g["x"]) / k, clip.y0 + float(g["y"]) / k
                what, text = str(g["kind"]), str(g["text"]).strip()
            except (KeyError, TypeError, ValueError):
                continue
            # tiles overlap: one reading to a label
            if what in ("section", "town") and not any(o[2:] == (what, text) and math.hypot(o[0] - x, o[1] - y) < 20 for o in out):
                out.append((x, y, what, text))
    return out


def thin_linework(img: np.ndarray, dpi: int, thick: bool = True) -> tuple[np.ndarray, np.ndarray | None]:
    """Thin dark lines by local contrast: darker than their neighborhood's
    median by 30 gray levels and unsaturated (brown contours and red lines drop
    out). Section lines on scanned quads are thin gray lines that an absolute
    darkness cut (made for faults) misses entirely."""
    import cv2
    from scipy import ndimage

    from .raster import brightness, near_grey

    lum = brightness(img).astype(np.float32)
    size = max(5, int(0.06 * dpi)) | 1
    background = cv2.medianBlur(lum.astype(np.uint8), size).astype(np.float32)
    dark = ((background - lum) > 30) & near_grey(img, 90)
    return dark, 2 * ndimage.distance_transform_edt(dark) if thick else None     # as `linework`


def straight_between(page: pymupdf.Page, a: tuple, b: tuple, dpi: int = TRACE_DPI,
                     shift_in: float = 0.2) -> tuple[list | None, float]:
    """The straight line nearest a label-to-label guide: ((end, end), coverage).

    Section lines are straight, so search straight lines whose ends are within
    `shift_in` of the labels (labels sit beside the line's ends), score each by
    the share of it on ink, then find where the best one starts and ends: the
    longest stretch where ink covers at least half of every 0.1 in window. A
    thin line crossing dark map units loses contrast in places; scoring a whole
    straight line tolerates that, where an ink-following trace breaks (UGS
    M-171: 100% coverage here, no trace there)."""
    from scipy import ndimage

    from .lines import linework
    from .raster import render

    pad = 0.5 * IN
    clip = pymupdf.Rect(min(a[0], b[0]) - pad, min(a[1], b[1]) - pad,
                        max(a[0], b[0]) + pad, max(a[1], b[1]) + pad) & page.rect
    if clip.is_empty or clip.width < 2 or clip.height < 2:
        return None, 0.0     # off the page
    img = render(page, dpi, clip=clip)
    k = dpi / 72.0
    thin, _ = thin_linework(img, dpi, thick=False)
    heavy, _ = linework(img, thick=False)
    dark = ndimage.binary_dilation(thin | heavy, iterations=1)
    h, w = dark.shape
    A = np.array([(a[0] - clip.x0) * k, (a[1] - clip.y0) * k])
    B = np.array([(b[0] - clip.x0) * k, (b[1] - clip.y0) * k])
    L = float(np.hypot(*(B - A)))
    if L < 2:
        return None, 0.0
    u = (B - A) / L
    nrm = np.array([-u[1], u[0]])
    S = int(shift_in * dpi)
    t = np.linspace(0, 1, int(L))

    def on_ink(p0, p1, ts):
        P = p0[None, :] + ts[:, None] * (p1 - p0)[None, :]
        xi = np.clip(P[:, 0].round().astype(int), 0, w - 1)
        yi = np.clip(P[:, 1].round().astype(int), 0, h - 1)
        return dark[yi, xi], P

    best = (-1.0, 0, 0)
    for cand in ([(i, j) for i in range(-S, S + 1, 3) for j in range(-S, S + 1, 3)], None):
        if cand is None:   # refine around the coarse best
            cand = [(best[1] + i, best[2] + j) for i in range(-3, 4) for j in range(-3, 4)]
        for sa, sb in cand:
            c = float(on_ink(A + sa * nrm, B + sb * nrm, t)[0].mean())
            if c > best[0]:
                best = (c, sa, sb)
    cov, sa, sb = best
    P0, P1 = A + sa * nrm, B + sb * nrm
    uu = (P1 - P0) / max(float(np.hypot(*(P1 - P0))), 1e-9)
    ext = 0.3 * dpi
    Q0, Q1 = P0 - ext * uu, P1 + ext * uu
    on, Q = on_ink(Q0, Q1, np.linspace(0, 1, int(np.hypot(*(Q1 - Q0)))))
    win = max(3, int(0.1 * dpi))
    good = np.convolve(on.astype(float), np.ones(win) / win, mode="same") >= 0.5
    # A thin line fades where it crosses dense contours or a dark unit (GM
    # 202-NW lost its first 1.4 in that way); bridge gaps up to 0.5 in.
    span = int(0.5 * dpi) | 1
    good = ndimage.binary_closing(np.pad(good, span), structure=np.ones(span))[span:-span]
    lab, n = ndimage.label(good)
    if n == 0:
        return None, cov
    sizes = ndimage.sum(on, lab, range(1, n + 1))
    idx = np.where(lab == int(np.argmax(sizes)) + 1)[0]
    E0, E1 = Q[idx[0]], Q[idx[-1]]
    # Scanned paper isn't flat: a ruled line drifts a pixel or three off the
    # best straight fit toward its ends (GM 202-NW: 3 px over its first 1.2
    # in, which the fit read as no ink). Follow the ink out from each end,
    # letting it drift, as far as the label beyond it.
    E0 = _follow(dark, E0, -uu, float(np.dot(E0 - A, uu)) + 0.3 * dpi, dpi)
    E1 = _follow(dark, E1, uu, float(np.dot(B - E1, uu)) + 0.3 * dpi, dpi)
    to_pt = lambda p: [clip.x0 + float(p[0]) / k, clip.y0 + float(p[1]) / k]  # noqa: E731
    return [to_pt(E0), to_pt(E1)], cov


def extend_line(page: pymupdf.Page, pts: list, extra_pt: float, dpi: int = TRACE_DPI) -> list:
    """A straight trace followed outward from both ends along its ink, each by
    up to `extra_pt` (for a trace shorter than its section: GMS-13 D's pixel
    trace stopped 0.22 of the way short of the face's corner). Returns the
    new ends, or the old ones where no ink continues."""
    from scipy import ndimage

    from .lines import linework
    from .raster import render

    a, b = np.asarray(pts[0], float), np.asarray(pts[-1], float)
    L = float(np.hypot(*(b - a)))
    if L < 1 or extra_pt <= 0:
        return pts
    u = (b - a) / L
    pad = extra_pt + 0.5 * IN
    clip = pymupdf.Rect(min(a[0], b[0]) - pad, min(a[1], b[1]) - pad,
                        max(a[0], b[0]) + pad, max(a[1], b[1]) + pad) & page.rect
    img = render(page, dpi, clip=clip)
    k = dpi / 72.0
    thin, _ = thin_linework(img, dpi, thick=False)
    heavy, _ = linework(img, thick=False)
    dark = ndimage.binary_dilation(thin | heavy, iterations=1)
    to_px = lambda p: np.array([(p[0] - clip.x0) * k, (p[1] - clip.y0) * k])  # noqa: E731
    to_pt = lambda q: [clip.x0 + float(q[0]) / k, clip.y0 + float(q[1]) / k]  # noqa: E731
    a2 = _follow(dark, to_px(a), -u, extra_pt * k, dpi)
    b2 = _follow(dark, to_px(b), u, extra_pt * k, dpi)
    return [to_pt(a2)] + [list(p) for p in pts[1:-1]] + [to_pt(b2)]


def _follow(dark: np.ndarray, end: np.ndarray, d: np.ndarray, limit: float, dpi: int) -> np.ndarray:
    """Walk from a line's end along direction d while ink continues (half of
    each 0.1 in step), drifting at most 1.5 px sideways per step and bridging
    gaps up to 0.5 in; stops after `limit` px. Returns the last inked point."""
    h, w = dark.shape
    nn = np.array([-d[1], d[0]])
    step = max(3, int(0.1 * dpi))
    ts = np.arange(step)
    off, last, gap, t = 0.0, end, 0, 0
    while t + step <= limit:
        best_c, best_o = -1.0, off
        for o in np.arange(off - 1.5, off + 1.51, 0.5):
            P = (end + t * d + o * nn)[None, :] + ts[:, None] * d[None, :]
            xi, yi = P[:, 0].round().astype(int), P[:, 1].round().astype(int)
            if xi.min() < 0 or yi.min() < 0 or xi.max() >= w or yi.max() >= h:
                return last
            c = float(dark[yi, xi].mean())
            if c > best_c:
                best_c, best_o = c, o
        t += step
        if best_c >= 0.5:
            off, last, gap = best_o, end + t * d + best_o * nn, 0
        else:
            gap += step
            if gap > 0.5 * dpi:
                break
    return last


def _ray_run(dark: np.ndarray, start: np.ndarray, u: np.ndarray, n: int, gap: int) -> int:
    """How far ink runs from `start` along u: the last inked sample before a
    gap longer than `gap` px, if the run is at least 75% ink; else 0."""
    h, w = dark.shape
    t = np.arange(2, n)
    P = start[None, :] + t[:, None] * u[None, :]
    xi, yi = P[:, 0].round().astype(int), P[:, 1].round().astype(int)
    inside = (xi >= 0) & (xi < w) & (yi >= 0) & (yi < h)
    if not inside.any():
        return 0
    stop = int(np.argmin(inside)) if not inside.all() else len(t)
    on = np.zeros(len(t), bool)
    on[:stop] = dark[yi[:stop], xi[:stop]]
    idx = np.where(on)[0]
    if len(idx) == 0:
        return 0
    cut = np.where(np.diff(idx) > gap)[0]
    last = idx[cut[0]] if len(cut) else idx[-1]
    if idx[0] > gap or on[:last + 1].mean() < 0.75:
        return 0
    return int(t[last])


def _ray_runs(dark: np.ndarray, start: np.ndarray, U: np.ndarray, n: int, gap: int) -> np.ndarray:
    """`_ray_run` for many directions at once (rows of U), the same numbers:
    polyline_between tries 241 directions from each of hundreds of starts,
    and one call per direction was a third of a large scan's time.

    Most directions run into blank paper within an inch, and a run is settled
    by its first gap: what lies beyond changes nothing. So the rays are
    sampled a stretch at a time, four times as far each round, and only those
    still on ink at the end of a stretch are sampled further. Every ray to
    its full length (a foot or two of samples, when the far label is that far
    off) was a sixth to a third of the slowest maps' checks."""
    t = np.arange(2, n)
    out = np.zeros(len(U), int)
    rows = np.arange(len(U))
    reach = 4 * gap + 8             # more than gap + 1: ink that starts later than `gap` is no run
    while len(rows) and len(t):
        if reach >= len(t):
            out[rows] = _runs_along(dark, start, U[rows], t, gap)[0]
            break
        runs, settled = _runs_along(dark, start, U[rows], t[:reach], gap)
        out[rows[settled]] = runs[settled]
        rows = rows[~settled]
        reach *= 4
    return out


def _runs_along(dark: np.ndarray, start: np.ndarray, U: np.ndarray, t: np.ndarray,
                gap: int) -> tuple[np.ndarray, np.ndarray]:
    """Each ray's run over the samples `t`, and whether more samples could not
    change it: no ink in them, ink that starts too late, or a gap that ends
    the run."""
    h, w = dark.shape
    xi = (start[0] + t[None, :] * U[:, 0:1]).round().astype(int)
    yi = (start[1] + t[None, :] * U[:, 1:2]).round().astype(int)
    inside = (xi >= 0) & (xi < w) & (yi >= 0) & (yi < h)
    reach = np.logical_and.accumulate(inside, axis=1)          # up to the first sample off the image
    on = reach & dark[np.clip(yi, 0, h - 1), np.clip(xi, 0, w - 1)]
    any_on = on.any(axis=1)
    cols = np.arange(len(t))[None, :]
    first = np.argmax(on, axis=1)
    # consecutive blank samples ending at each position
    blank = np.cumsum(~on, axis=1)
    blanks = blank - np.maximum.accumulate(np.where(on, blank, 0), axis=1)
    # the first gap longer than `gap` after the first ink ends the run
    broke = (blanks >= gap) & (cols > first[:, None])
    last_on = len(t) - 1 - np.argmax(on[:, ::-1], axis=1)
    last = np.where(broke.any(axis=1), np.argmax(broke, axis=1) - gap, last_on)
    last = np.clip(last, 0, len(t) - 1)
    inked = np.take_along_axis(np.cumsum(on, axis=1), last[:, None], axis=1)[:, 0] / (last + 1)
    ok = any_on & (first <= gap) & (inked >= 0.75)
    return np.where(ok, t[last], 0), ~any_on | (first > gap) | broke.any(axis=1)


def _track(strict: np.ndarray, start: np.ndarray, u: np.ndarray, max_len: float, dpi: int) -> list:
    """Follow a line from `start` along u: 0.05 in steps, each landing within
    2 px across of where the line was heading; the heading is refitted to the
    last inch of track (scans bow). Bridges up to 0.25 in without ink. Returns
    the tracked points (start first)."""
    h, w = strict.shape
    step = max(2, int(0.05 * dpi))
    ts = np.arange(step)
    pts = [start.copy()]
    pos, d, travelled, missed = start.copy(), u / np.hypot(*u), 0, 0
    while travelled < max_len:
        nn = np.array([-d[1], d[0]])
        best_c, best_o = -1.0, 0.0
        for o in np.arange(-2.0, 2.01, 0.5):
            P = (pos + o * nn)[None, :] + ts[:, None] * d[None, :]
            xi, yi = P[:, 0].round().astype(int), P[:, 1].round().astype(int)
            if xi.min() < 0 or yi.min() < 0 or xi.max() >= w or yi.max() >= h:
                return pts
            c = float(strict[yi, xi].mean())
            if c > best_c or (c == best_c and abs(o) < abs(best_o)):
                best_c, best_o = c, o
        if best_c >= 0.5:
            pos = pos + best_o * nn + step * d
            missed = 0
            pts.append(pos.copy())
            recent = np.array(pts[-int(1.0 * dpi / step):])
            if len(recent) >= 6:
                c0 = recent.mean(axis=0)
                d2 = np.linalg.svd(recent - c0)[2][0]
                d = d2 if d2 @ d > 0 else -d2
        else:
            missed += step
            if missed > 0.25 * dpi:
                break
            pos = pos + step * d
        travelled += step
    while len(pts) > 1 and np.hypot(*(pts[-1] - pts[-2])) < 1e-6:
        pts.pop()
    return pts


def polyline_between(page: pymupdf.Page, a: tuple, b: tuple, dpi: int = 100,
                     max_turn: float = 60.0, max_segs: int = 8) -> list | None:
    """A section line with bends, from near label a to near label b. From a
    start within 0.25 in of a, take the direction (within `max_turn` of the
    way to b) along which ink runs furthest toward b, follow the ink that way
    (it drifts: scans bow), and at its end look for the next direction, until
    the track ends within 0.4 in of b. Returns page points (bend points and
    ends) or None. C-97-A's lines bend; a straight fit covered a third of A."""
    from scipy import ndimage

    from .lines import linework
    from .raster import render

    pad = 1.0 * IN
    clip = pymupdf.Rect(min(a[0], b[0]) - pad, min(a[1], b[1]) - pad,
                        max(a[0], b[0]) + pad, max(a[1], b[1]) + pad) & page.rect
    img = render(page, dpi, clip=clip)
    k = dpi / 72.0
    thin, _ = thin_linework(img, dpi, thick=False)
    heavy, _ = linework(img, thick=False)
    strict = ndimage.binary_dilation(thin | heavy, iterations=1)
    loose = ndimage.binary_dilation(strict, iterations=1)
    A = np.array([(a[0] - clip.x0) * k, (a[1] - clip.y0) * k])
    B = np.array([(b[0] - clip.x0) * k, (b[1] - clip.y0) * k])
    gap = int(0.2 * dpi)

    def direction(start):
        """(progress toward b, unit vector) of the best straight start."""
        to_b = B - start
        base = math.atan2(to_b[1], to_b[0])
        n = int(np.hypot(*to_b) * 1.15) + gap
        angs = np.arange(-max_turn, max_turn + 0.25, 0.5)
        U = np.array([[math.cos(base + math.radians(ang)), math.sin(base + math.radians(ang))] for ang in angs])
        runs = np.minimum(_ray_runs(loose, start, U, n, gap), int(0.6 * dpi) * 4)
        prog = runs * np.array([math.cos(math.radians(ang)) for ang in angs])
        i = int(np.argmax(prog))          # the first direction with the most progress
        return (float(prog[i]), U[i]) if prog[i] > 0 else (0.0, None)

    R = int(0.25 * dpi)
    starts = [A + [dx, dy] for dx in range(-R, R + 1, 2) for dy in range(-R, R + 1, 2)]
    scored = [(direction(s0), s0) for s0 in starts]
    (prog, u), cur = max(scored, key=lambda r: r[0][0])
    if u is None or prog < 0.3 * dpi:
        return None
    def turn(start):
        """(progress, unit vector) of the direction a short track gets furthest
        toward b: at a bend the new leg starts where the last one ended."""
        to_b = B - start
        dist = float(np.hypot(*to_b))
        base = math.atan2(to_b[1], to_b[0])
        best = (0.0, None)
        for ang in np.arange(-max_turn, max_turn + 0.5, 1.0):
            th = base + math.radians(ang)
            v = np.array([math.cos(th), math.sin(th)])
            tr = _track(strict, start, v, min(1.0 * dpi, dist), dpi)
            prog = float((tr[-1] - start) @ to_b) / dist
            if prog > best[0]:
                best = (prog, v)
        return best

    verts = [cur]
    for _ in range(max_segs):
        track = _track(strict, cur, u, float(np.hypot(*(B - cur))) * 1.2, dpi)
        # stop where the track passes b (a line can run on past its label)
        dists = [float(np.hypot(*(B - q))) for q in track]
        near = int(np.argmin(dists))
        if dists[near] < 0.4 * dpi:
            track = track[:near + 1]
        if len(track) < 3:
            return None
        cur = track[-1]
        verts.extend(track[1:])
        if np.hypot(*(B - cur)) < 0.4 * dpi:
            break
        prog, u = turn(cur)
        if u is None or prog < 0.15 * dpi:
            return None
    else:
        return None
    from shapely.geometry import LineString as _LS
    # A section line is a few straight legs: keep the bends (0.1 in tolerance
    # drops jogs onto contours the track took), then fit each leg to its ink.
    legs = list(_LS([tuple(v) for v in verts]).simplify(0.1 * dpi).coords)
    out = [[clip.x0 + float(x) / k, clip.y0 + float(y) / k] for x, y in legs]
    fitted = []
    for p0, p1 in zip(out, out[1:]):
        if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) < 0.5 * IN:
            fitted.append((p0, p1))
            continue
        pts, cov = straight_between(page, tuple(p0), tuple(p1), shift_in=0.1)
        fitted.append((pts[0], pts[1]) if pts and cov >= 0.6 else (p0, p1))
    # join legs at the meeting of consecutive fitted lines
    res = [list(fitted[0][0])]
    for (a0, a1), (b0, b1) in zip(fitted, fitted[1:]):
        x = _meet(a0, a1, b0, b1)
        res.append(list(x) if x is not None else [(a1[0] + b0[0]) / 2, (a1[1] + b0[1]) / 2])
    res.append(list(fitted[-1][1]))
    # Drop a bend the ink doesn't need: a jog onto a contour adds length, and
    # length shifts the section along its line (C-97-A A: +450 m).
    changed = True
    while changed and len(res) > 2:
        changed = False
        for i in range(1, len(res) - 1):
            pts, cov = straight_between(page, tuple(res[i - 1]), tuple(res[i + 1]), shift_in=0.04)
            if pts and cov >= 0.85:
                del res[i]
                changed = True
                break
    return res


BENT_DPI = 100          # the bent-line search's resolution (polyline_between's)
BENT_BEAM = 12          # polylines kept from leg to leg
BENT_TURN = (1.5, 120.0)   # a bend turns the line by this much, in degrees
BENT_SLIP = 0.03        # a bend found this share of its leg either side of where the drawing puts it


def _coverage(dark: np.ndarray, p: np.ndarray, U: np.ndarray, n: int, t0: int = 0) -> np.ndarray:
    """The share of ink along straight runs from p, one along each row of U,
    from t0 to n px out: a run off the picture counts as no ink."""
    h, w = dark.shape
    t = np.arange(t0, max(n, t0 + 1))
    xi = (p[0] + t[None, :] * U[:, 0:1]).round().astype(int)
    yi = (p[1] + t[None, :] * U[:, 1:2]).round().astype(int)
    inside = (xi >= 0) & (xi < w) & (yi >= 0) & (yi < h)
    on = inside & dark[np.clip(yi, 0, h - 1), np.clip(xi, 0, w - 1)]
    return on.mean(axis=1)


def _bent_search(dark: np.ndarray, A: np.ndarray, legs: list[float], B: np.ndarray | None, dpi: int) -> list:
    """Polylines of the given leg lengths (px) from near A (and to near B),
    best first, as (vertices, coverage): a beam search over the legs'
    directions, each leg scored by the ink along it."""
    def unit(angs):
        return np.stack([np.cos(angs), np.sin(angs)], axis=1)

    every = np.radians(np.arange(0.0, 360.0, 0.5))
    # Where the line starts near its letter, and which way: the first 1.5 in
    # of the first leg from each point within 0.25 in of the letter.
    R, step, head = int(0.25 * dpi), max(2, int(0.03 * dpi)), int(min(legs[0], 1.5 * dpi))
    starts = []
    for dx in range(-R, R + 1, step):
        for dy in range(-R, R + 1, step):
            if dx * dx + dy * dy <= R * R:
                p = A + [dx, dy]
                c = _coverage(dark, p, unit(every), head)
                i = int(np.argmax(c))
                starts.append((float(c[i]), p, float(every[i])))
    starts.sort(key=lambda s: -s[0])
    beam, seen = [], []
    for c, p, ang in starts:
        if any(np.hypot(*(p - q)) < 0.1 * dpi and abs((ang - a2 + math.pi) % (2 * math.pi) - math.pi) < math.radians(4)
               for q, a2 in seen):
            continue
        seen.append((p, ang))
        full = float(_coverage(dark, p, unit(np.array([ang])), int(legs[0]))[0])
        beam.append(([p, p + legs[0] * unit(np.array([ang]))[0]], full * legs[0], ang))
        if len(seen) >= BENT_BEAM:
            break
    for i, L in enumerate(legs[1:], start=1):
        last = i == len(legs) - 1
        grown = []
        for verts, score, ang in beam:
            prev = verts[-1] - verts[-2]
            plen = float(np.hypot(*prev))
            u_prev = prev / max(plen, 1e-9)
            for slip in (-BENT_SLIP, 0.0, BENT_SLIP):
                V = verts[-1] + slip * plen * u_prev
                hi = math.radians(BENT_TURN[1])
                if last and B is not None:
                    d = B - V
                    dist = float(np.hypot(*d))
                    turn = abs((math.atan2(d[1], d[0]) - ang + math.pi) % (2 * math.pi) - math.pi)
                    if not (0.75 * L <= dist <= 1.25 * L and turn <= hi):
                        continue
                    angs = np.array([math.atan2(d[1], d[0])])
                    n = int(dist)
                else:
                    offs = np.radians(np.arange(BENT_TURN[0], BENT_TURN[1] + 0.25, 0.5))
                    angs = ang + np.concatenate([offs, -offs])
                    n = int(L)
                c = _coverage(dark, V, unit(angs), n)
                for j in np.argsort(-c)[:4]:
                    end = V + n * unit(angs[j:j + 1])[0]
                    grown.append((verts[:-1] + [V, end], score + float(c[j]) * n, float(angs[j])))
        if not grown:
            return []
        grown.sort(key=lambda g: -g[1])
        beam = grown[:BENT_BEAM]
    out = []
    for verts, score, _ in beam:
        length = sum(float(np.hypot(*(q - p))) for p, q in zip(verts, verts[1:]))
        out.append((verts, score / max(length, 1.0)))
    return sorted(out, key=lambda o: -o[1])


def bent_trace(page: pymupdf.Page, a: tuple, legs_pt: list[float], b: tuple | None = None,
               dpi: int = BENT_DPI) -> tuple[list, float] | None:
    """A section line that bends where its drawing says (`BEND IN SECTION`):
    legs of the given lengths, in order, from the line's letter read at `a`
    and, where its other letter is read, to `b`. ((points), coverage) in
    page points, or None.

    The drawing gives each leg's length, and the letter where it starts; a
    beam search over the legs' directions keeps the polylines most on ink
    (`_bent_search`, each bend free to fall 3% of its leg either side of
    where the drawing puts it), and the best is fitted leg by leg to its
    ink at full resolution (`straight_between`), its bends where the fitted
    legs meet. With both letters it is searched from each end. Bulletin
    1181-B's lines bend two to six times through dense color; the
    pipeline's other tracers, which follow ink from a letter, left them
    within an inch of it."""
    from scipy import ndimage

    from .lines import linework
    from .raster import render

    total = float(sum(legs_pt))
    ends = [np.asarray(a, float)] + ([np.asarray(b, float)] if b is not None else [])
    pad = 0.6 * IN
    if b is None:
        clip = pymupdf.Rect(a[0] - total - pad, a[1] - total - pad, a[0] + total + pad, a[1] + total + pad)
    else:
        clip = pymupdf.Rect(min(a[0], b[0]) - total / 2 - pad, min(a[1], b[1]) - total / 2 - pad,
                            max(a[0], b[0]) + total / 2 + pad, max(a[1], b[1]) + total / 2 + pad)
    clip &= page.rect
    if clip.is_empty:
        return None
    img = render(page, dpi, clip=clip)
    k = dpi / 72.0
    thin, _ = thin_linework(img, dpi, thick=False)
    heavy, _ = linework(img, thick=False)
    dark = ndimage.binary_dilation(thin | heavy, iterations=1)
    to_px = lambda p: np.array([(p[0] - clip.x0) * k, (p[1] - clip.y0) * k])  # noqa: E731
    to_pt = lambda q: [clip.x0 + float(q[0]) / k, clip.y0 + float(q[1]) / k]  # noqa: E731
    legs = [L * k for L in legs_pt]
    found = _bent_search(dark, to_px(ends[0]), legs, to_px(ends[1]) if b is not None else None, dpi)
    if b is not None:
        back = _bent_search(dark, to_px(ends[1]), legs[::-1], to_px(ends[0]), dpi)
        found = sorted(found + [(v[::-1], c) for v, c in back], key=lambda o: -o[1])
    best = None
    inside = page.rect + (-0.1 * IN, -0.1 * IN, 0.1 * IN, 0.1 * IN)
    for verts, _ in found[:3]:
        pts = [to_pt(v) for v in verts]
        if not all(inside.contains(pymupdf.Point(q)) for q in pts):
            continue     # a line does not run off its page
        fitted, covs = [], []
        for p0, p1 in zip(pts, pts[1:]):
            seg, cov = straight_between(page, tuple(p0), tuple(p1), shift_in=0.1)
            fitted.append((seg[0], seg[1]) if seg and cov >= 0.5 else (p0, p1))
            covs.append((cov if seg else 0.0, math.hypot(p1[0] - p0[0], p1[1] - p0[1])))
        res = [list(fitted[0][0])]
        for (a0, a1), (b0, b1) in zip(fitted, fitted[1:]):
            x = _meet(a0, a1, b0, b1)
            res.append(list(x) if x is not None else [(a1[0] + b0[0]) / 2, (a1[1] + b0[1]) / 2])
        res.append(list(fitted[-1][1]))
        cov = sum(c * L for c, L in covs) / max(sum(L for _, L in covs), 1.0)
        if best is None or cov > best[1]:
            best = (res, cov)
    return best


def _meet(a0, a1, b0, b1):
    """Where lines a0-a1 and b0-b1 cross, or None if nearly parallel or the
    crossing is far (over 0.3 in) from the legs' shared end."""
    d1 = np.subtract(a1, a0)
    d2 = np.subtract(b1, b0)
    den = d1[0] * d2[1] - d1[1] * d2[0]
    if abs(den) < 1e-6 * np.hypot(*d1) * np.hypot(*d2):
        return None
    t = ((b0[0] - a0[0]) * d2[1] - (b0[1] - a0[1]) * d2[0]) / den
    x = np.asarray(a0) + t * d1
    if np.hypot(*(x - np.asarray(a1))) > 0.3 * IN:
        return None
    return x


def trace_between(page: pymupdf.Page, a: tuple, b: tuple, dpi: int = TRACE_DPI) -> list | None:
    """The drawn line from near label a to near label b, as page points, or None:
    a straight line when one runs between them (most section lines), else the
    ink followed along the guide (a bent line)."""
    from .lines import trace_fault
    from .raster import render

    pts, cov = straight_between(page, a, b, dpi)
    dist = math.hypot(b[0] - a[0], b[1] - a[1])
    if pts and cov >= 0.85 and math.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]) >= 0.6 * dist:
        return pts
    poly = polyline_between(page, a, b)
    if poly:
        return poly
    pad = 0.4 * IN
    clip = pymupdf.Rect(min(a[0], b[0]) - pad, min(a[1], b[1]) - pad,
                        max(a[0], b[0]) + pad, max(a[1], b[1]) + pad) & page.rect
    img = render(page, dpi, clip=clip)
    k = dpi / 72.0
    dark, thick = thin_linework(img, dpi)
    guide = [((a[0] - clip.x0) * k, (a[1] - clip.y0) * k), ((b[0] - clip.x0) * k, (b[1] - clip.y0) * k)]
    for half in (0.06, 0.12):
        traced = trace_fault(dark, thick, guide, dpi, half_in=half)
        if traced:
            return [[clip.x0 + x / k, clip.y0 + y / k] for x, y in traced]
    return None


def anchored_line(page: pymupdf.Page, anchor: tuple, length_pt: float, exclude: list[pymupdf.Rect],
                  dpi: int = 50, jitter_in: float = 0.25) -> tuple[list, float] | None:
    """The straight line of a known length that leaves one end label: (ends,
    coverage), the end near the label first. Every direction is tried (0.5°
    steps) from points within `jitter_in` of the label, at low resolution,
    scored by ink coverage; section frames are blanked so a section drawing
    can't supply the ink. For a line whose other label the model missed or
    that sits inside a section's frame (Map 74: its A is just above the
    section drawing)."""
    from scipy import ndimage

    from .lines import linework
    from .raster import render

    k = dpi / 72.0
    img = render(page, dpi)
    thin, _ = thin_linework(img, dpi, thick=False)
    heavy, _ = linework(img, thick=False)
    dark = ndimage.binary_dilation(thin | heavy, iterations=1)
    for r in exclude:
        dark[max(0, int(r.y0 * k)):int(r.y1 * k) + 1, max(0, int(r.x0 * k)):int(r.x1 * k) + 1] = False
    h, w = dark.shape
    A = np.array([anchor[0] * k, anchor[1] * k])
    L = length_pt * k
    J = int(jitter_in * dpi)
    t = np.linspace(0, 1, max(2, int(L)))
    angs = np.radians(np.arange(0, 360, 0.5))
    U = np.stack([np.cos(angs), np.sin(angs)], axis=1)
    best = (-1.0, None)
    for dx in range(-J, J + 1, 2):
        for dy in range(-J, J + 1, 2):
            P0 = A + [dx, dy]
            if not (0 <= P0[0] < w - 1 and 0 <= P0[1] < h - 1):
                continue
            P1 = P0[None, :] + L * U
            ok = (P1[:, 0] >= 0) & (P1[:, 0] < w - 1) & (P1[:, 1] >= 0) & (P1[:, 1] < h - 1)
            if not ok.any():
                continue
            xs = (P0[0] + t[None, :] * (P1[ok, 0:1] - P0[0])).round().astype(int)
            ys = (P0[1] + t[None, :] * (P1[ok, 1:2] - P0[1])).round().astype(int)
            cov = dark[ys, xs].mean(axis=1)
            i = int(np.argmax(cov))
            if cov[i] > best[0]:
                best = (float(cov[i]), (P0 / k, P1[ok][i] / k))
    if best[1] is None:
        return None
    (p0, p1) = best[1]
    return [[float(p0[0]), float(p0[1])], [float(p1[0]), float(p1[1])]], best[0]


def _without_spurs(page: pymupdf.Page, pts: list) -> list:
    """A followed line without the corners it took onto other linework. Near
    a letter the follower can step out along a contact and come back (PP
    454-J C: 1.4 in added to a 9.9 in line, by way of two corners).

    A section line bends by tens of degrees. A corner over 90° is a doubling
    back and goes. A corner over 45° goes if the line is drawn straight
    between its neighbors (ink on 80% of the chord): then the corner was a
    detour, where at a real bend the chord crosses open map."""
    pts = [list(p) for p in pts]
    kept: set[tuple] = set()
    while len(pts) > 2:
        worst, at = 45.0, None
        for i in range(1, len(pts) - 1):
            if tuple(pts[i]) in kept:
                continue
            a = np.subtract(pts[i], pts[i - 1])
            b = np.subtract(pts[i + 1], pts[i])
            na, nb = float(np.hypot(*a)), float(np.hypot(*b))
            if na < 1e-6 or nb < 1e-6:
                worst, at = 181.0, i
                break
            turn = math.degrees(math.acos(max(-1.0, min(1.0, float(a @ b) / (na * nb)))))
            if turn > worst:
                worst, at = turn, i
        if at is None:
            break
        if worst <= 90.0:
            chord, cov = straight_between(page, tuple(pts[at - 1]), tuple(pts[at + 1]), shift_in=0.05)
            if not chord or cov < 0.8:
                kept.add(tuple(pts[at]))
                continue
        del pts[at]
    return pts


def _short_of_letters(pts: list, a: tuple, b: tuple) -> list:
    """A straight traced line cut back where it runs into or past its end
    letters. The ink is followed 0.3 in beyond each letter in case the line
    drifts, and a letter set in line with the line is ink too: Bulletin
    1181-L's A-A′ ran through its A′ and on along a contact, 0.3 in too far
    on a line 1.75 in long. An end stops at the letter's center, or 0.06 in
    (half a letter) before it when the letter lies on the line."""
    p0, p1 = np.asarray(pts[0], dtype=float), np.asarray(pts[1], dtype=float)
    d = p1 - p0
    n = float(np.hypot(*d))
    if n < 1e-6:
        return pts
    u = d / n
    nrm = np.array([-u[1], u[0]])

    def limit(letter):
        v = np.asarray(letter, dtype=float) - p0
        on_line = abs(float(v @ nrm)) < 0.08 * IN
        return float(v @ u), (0.06 * IN if on_line else 0.0)

    t0, back0 = limit(a)
    t1, back1 = limit(b)
    start = max(0.0, t0 + back0)
    end = min(n, t1 - back1)
    if end - start < 0.5 * n:      # letters nowhere near the ends: leave it
        return pts
    return [list(p0 + u * start), list(p0 + u * end)]


def _to_section_length(pts: list, a: tuple, b: tuple, length_pt: float) -> tuple[list, list | None]:
    """A straight traced line that stops short of its end letters, run on to
    the section's length: (points, inches added at each end or None).

    The letters stand just past the line's ends. An end over 0.4 in short of
    its letter (measured along the line) wasn't followed that far: I-2201's
    A-A′ starts at the neatline over solid orange, where a thin black line
    reads as colored, and was picked up 1.3 in on. The shortfall against the
    section's own length is added at such ends, in proportion to how far short
    each is, and never past the letter."""
    p0, p1 = np.asarray(pts[0], dtype=float), np.asarray(pts[1], dtype=float)
    d = p1 - p0
    n = float(np.hypot(*d))
    if n < 1e-6:
        return pts, None
    u = d / n
    short0 = float((p0 - np.asarray(a, dtype=float)) @ u)     # how far the letter is behind the start
    short1 = float((np.asarray(b, dtype=float) - p1) @ u)     # ... and beyond the end
    need = length_pt - n
    gaps = [g if g > 0.4 * IN else 0.0 for g in (short0, short1)]
    if need <= 0.2 * IN or not sum(gaps):
        return pts, None
    add = [min(g, need * g / sum(gaps)) for g in gaps]
    out = [list(p0 - u * add[0]), list(p1 + u * add[1])]
    return out, [round(v / IN, 2) for v in add]


PAIR_WORD = re.compile(r"([A-Z])[-–—]([A-Z])['’′]?[.,;:]?")


def pair_lettered(words: list) -> bool:
    """Whether a map letters its sections by pairs of letters, A–B and C–D,
    not A–A′: "Sections along lines A-B to O-P" (Bulletin 804). Bulletins
    803, 804 and 806-D and PP 145 print such pairs beside their sections."""
    return any((m := PAIR_WORD.fullmatch(w[4])) and ord(m[2]) == ord(m[1]) + 1 for w in words)


def _end_letter(labs: list[dict], r: pymupdf.Rect, x: float) -> str | None:
    """The letter the vision model read nearest a drawing's end at `x`."""
    near = [lb for lb in labs if abs(lb["x"] - x) <= 0.8 * IN and r.y0 - 0.6 * IN <= lb["y"] <= r.y1 + 0.2 * IN]
    return min(near, key=lambda lb: abs(lb["x"] - x))["letter"] if near else None


def _next_letter(a: str | None, b: str | None) -> bool:
    return bool(a and b and len(a) == len(b) == 1 and ord(b) == ord(a) + 1)


def pair_ends(page: pymupdf.Page, key: str, frame: pymupdf.Rect, letter: str) -> tuple[str, str] | None:
    """A drawing's two letters on a pair-lettered map, (A, B), where the
    letters read at its ends follow one another and one is its own: for a
    section found by the plate's own words, which reads one letter."""
    labs = section_labels(page, key)
    left, right = _end_letter(labs, frame, frame.x0), _end_letter(labs, frame, frame.x1)
    if _next_letter(left, right) and letter in (left, right):
        return left, right
    if _next_letter(letter, right):
        return letter, right
    if _next_letter(left, letter):
        return left, letter
    return None


OWN_PAIR_MIN = 0.4      # a drawing's two letters are at least this share of its width apart
OWN_CHAIN_MIN = 0.5     # a first X′ along a chain (X, X′, X″) is its end only this far along


OVER_ENDS_IN = 1.9      # two different letters over a drawing's ends stand at most this far above it,
OVER_ENDS_X = 0.04      # ... this share of its width, at most, from the ends themselves,
OVER_ENDS_LEVEL = (0.12, 0.01)  # ... and level with each other within this: inches, or this share of its width (a scan a little askew)


def _over_ends(labs: list[dict], frame: pymupdf.Rect, extent: tuple[float, float], label: str | None) -> tuple | None:
    """Two different letters over a drawing's two ends, (left, right): a section
    named by them, whichever they are (PP 420-D's E to L and M to F; Bulletin
    1255's D to F, with E where it bends). Not where one of them has its primed
    partner near, or the record's own letter has: then A′ is there to be read,
    and the other letter is a neighbor's (20845's A)."""
    e0, e1 = extent
    tol = max(0.15 * IN, OVER_ENDS_X * (e1 - e0))
    near = [lb for lb in labs if frame.y0 - OVER_ENDS_IN * IN <= lb["y"] <= frame.y1 and e0 - tol <= lb["x"] <= e1 + tol]
    primed = {lb["letter"] for lb in near if lb["prime"]}
    if label in primed:
        return None
    near = [lb for lb in near if not lb["prime"] and lb["letter"] not in primed]
    got = [(u, v) for u in near for v in near if u["letter"] != v["letter"] and abs(u["x"] - e0) <= tol and abs(v["x"] - e1) <= tol
           and abs(u["y"] - v["y"]) <= max(OVER_ENDS_LEVEL[0] * IN, OVER_ENDS_LEVEL[1] * (e1 - e0))]
    # (of two such pairs the one nearest the ground: PP 420-D's M to F has T to X's T under it)
    return min(got, key=lambda q: abs(q[0]["y"] - (frame.y0 - 0.3 * IN))) if got else None


def own_letters(labs: list[dict], frame: pymupdf.Rect, extent: tuple[float, float],
                label: str | None, top_y: float | None = None) -> dict | None:
    """What the section letters a vision model read over a drawing
    (`section_labels`) say it is: {"letter", "to", "span", "read"}, or None.

    The letters are those within 0.8 in of the frame's ends, from 0.7 in
    above it to 0.2 in below. The drawing's own are an unprimed letter and
    its primed partner the most of its width apart from end to end (either
    way round: a drawing can run from A′ to A): the record's own letter's
    pair where it is there, else the pair nearest the drawing's ends. A
    letter taken from the axes or a neighbor is wrong this way (PP 292's
    "A" reads B and B′ at its ends, Bulletin 1141-P's "D" A and A′), and two
    drawings framed as one read X, X′, Y, Y′ (WSP 1697's D). Along a chain
    (X, X′, X″, read as one letter primed twice) the first X′ is the end
    of the line on this map, if it is half the drawing along (I-2540-A's C
    and D run on to C″ and D″ on another sheet). With no primed partner, an
    unprimed letter at each end, one after the other, is a pair-lettered
    drawing (C to D: Bulletin 803, Bulletin 1164). `span` is where its two
    letters stand, left to right, in page points. A drawing's own letters
    stand over the top of its scale (`top_y`); a pair further down is the
    letters of a drawing below, in the frame's foot (OF-64-108's D, with
    E and E′ under it)."""
    e0, e1 = extent
    W = max(e1 - e0, 1.0)
    band = sorted((lb for lb in labs if frame.x0 - 0.8 * IN <= lb["x"] <= frame.x1 + 0.8 * IN
                   and frame.y0 - 0.7 * IN <= lb["y"] <= frame.y1 + 0.2 * IN), key=lambda lb: lb["x"])
    # Two different letters level with each other, right over the drawing's two ends, can stand
    # higher than that (PP 420-D's E to L, 1.7 in over the ground they name).
    over = _over_ends(labs, frame, extent, label)
    if not band and not over:
        return None
    if over and not band:
        band = list(over)
    read = " ".join(f"{lb['letter']}{'′' if lb['prime'] else ''}@{(lb['x'] - e0) / W:.2f}" for lb in band)
    pairs = []
    for u in (lb for lb in band if not lb["prime"]):
        mates = [p for p in band if p["prime"] and p["letter"] == u["letter"] and abs(p["x"] - u["x"]) >= OWN_PAIR_MIN * W]
        for side in (-1, 1):
            these = sorted((p for p in mates if (p["x"] - u["x"]) * side > 0), key=lambda p: abs(p["x"] - u["x"]))
            if not these:
                continue
            # a chain read as X, X′, X′: the nearer is X′, if far enough along
            # and the letters are read clean (I-589's B reads B′ on its B too,
            # and a B′ two-thirds along that is no end)
            noisy = any(q["prime"] and q["letter"] == u["letter"] and abs(q["x"] - u["x"]) < 0.1 * W for q in band)
            chain = len(these) > 1 and abs(these[0]["x"] - u["x"]) >= OWN_CHAIN_MIN * W and not noisy
            p = these[0] if chain else these[-1]
            a, b = sorted((u["x"], p["x"]))
            low = 0.0 if top_y is None else \
                max(0.0, (u["y"] + p["y"]) / 2 - (top_y + 0.3 * IN)) / max(frame.height, 1.0)
            pairs.append({"letter": u["letter"], "span": [a, b], "cost": (abs(a - e0) + abs(b - e1)) / W + low,
                          "reversed": p["x"] < u["x"]})
    if pairs:
        own = [q for q in pairs if q["letter"] == label]
        best = min(own or pairs, key=lambda q: q["cost"])
        return {"letter": best["letter"], "to": None, "span": best["span"], "read": read,
                "reversed": best["reversed"]}
    # Pair-lettered: the first letter at the left end, the next one at least
    # half the drawing along (Bulletin 803's H runs on past I into the next
    # quadrangle); the furthest such.
    tol = max(0.5 * IN, 0.1 * W)
    for u in (lb for lb in band if not lb["prime"] and abs(lb["x"] - e0) <= tol):
        if any(lb["prime"] and lb["letter"] == u["letter"] for lb in band):
            continue
        nxt = [v for v in band if not v["prime"] and _next_letter(u["letter"], v["letter"])
               and v["x"] - u["x"] >= OWN_CHAIN_MIN * W]
        if nxt:
            v = max(nxt, key=lambda v: v["x"])
            return {"letter": u["letter"], "to": v["letter"], "span": [u["x"], v["x"]], "read": read,
                    "reversed": False}
    if over:
        u, v = over
        return {"letter": u["letter"], "to": v["letter"], "span": [u["x"], v["x"]], "read": read, "reversed": False}
    return {"letter": None, "to": None, "span": None, "read": read, "reversed": False}


def pair_boxes(page: pymupdf.Page, key: str, boxes: list[dict]) -> list[dict]:
    """Section drawings boxed on a plate of a pair-lettered map, each named by
    the letter at its left end, with the next letter, at its right end, the
    far end of its line (`to`). Boxed by its two letters, one drawing came
    back twice (Bulletin 804: A and B, K and L, M and N, O and P), and part of
    it each time: two boxes on a row that meet, lettered one after the
    other, are one drawing. The letters at a box's ends are the vision
    model's (`section_labels`); the box's own letter stands where they are
    not read."""
    labs = section_labels(page, key)

    def end_letter(r: pymupdf.Rect, x: float) -> str | None:
        return _end_letter(labs, r, x)

    nxt = _next_letter

    out = [{"rect": list(b["rect"]), "letter": b.get("letter")} for b in boxes]
    merged = True
    while merged:
        merged = False
        for i, a in enumerate(out):
            for b in out[i + 1:]:
                ra, rb = pymupdf.Rect(a["rect"]), pymupdf.Rect(b["rect"])
                rows = min(ra.y1, rb.y1) - max(ra.y0, rb.y0) >= 0.5 * min(ra.height, rb.height)
                # two boxes of one drawing overlap (804's A and B by 1,300 pt of
                # 2,000); neighboring sections on a row only come near
                meet = min(ra.x1, rb.x1) - max(ra.x0, rb.x0) > 0.25 * min(ra.width, rb.width)
                lo, hi = sorted([a.get("letter"), b.get("letter")], key=lambda v: v or "")
                if rows and meet and nxt(lo, hi):
                    a["rect"], a["letter"], a["to"] = list(ra | rb), lo, hi
                    out.remove(b)
                    merged = True
                    break
            if merged:
                break
    for b in out:
        r = pymupdf.Rect(b["rect"])
        left, right, own = end_letter(r, r.x0), end_letter(r, r.x1), b.get("letter")
        if nxt(left, right):
            b["letter"], b["to"] = left, right
        elif nxt(own, right) and not b.get("to"):
            b["to"] = right
        elif nxt(left, own) and not b.get("to"):
            b["letter"], b["to"] = left, own
    return out


def _map_letters(page: pymupdf.Page, key: str, letter: str, partner: str | None,
                 exclude: list[pymupdf.Rect] | None, closer: tuple | None = None) -> tuple[list, list, list]:
    """A section's letters as the vision model reads them on a plate, its
    own drawings' letters left out: (all of them, its first letter, its
    second: X′, or the next letter on a pair-lettered map). With `closer`
    ((letters, within), `section_labels_closer`), the plate read again
    closer too, its letters added where the first reading has none."""
    # A section's own end letters stand over its scales: just outside its
    # frame sideways (the frame runs from scale to scale), and above it when
    # the frame starts at a top tick that wasn't the scale's highest. On a
    # sheet that is only sections, I-2540-A's B and C took their own letters,
    # the section's length apart, for a line on a map. So: 0.4 in to each
    # side of a frame, and 0.7 in above each of its ends.
    own = []
    for r in (exclude or []):
        own.append(r + (-0.4 * IN, 0, 0.4 * IN, 0))
        for x in (r.x0, r.x1):
            own.append(pymupdf.Rect(x - 0.6 * IN, r.y0 - 0.7 * IN, x + 0.6 * IN, r.y0))
    # On a pair-lettered map the line runs from its letter to the next one
    # (A to B), primed or not (`partner`, pair_boxes).
    read = list(section_labels(page, key))
    if closer:
        for lb in section_labels_closer(page, key, closer[0], closer[1]):
            if not any(m["letter"] == lb["letter"] and m["prime"] == lb["prime"] and
                       math.hypot(m["x"] - lb["x"], m["y"] - lb["y"]) < 0.15 * IN for m in read):
                read.append(lb)
    labs = [lb for lb in read if lb["letter"] in (letter, partner) and
            not any(r.contains(pymupdf.Point(lb["x"], lb["y"])) for r in own)]
    if partner:
        un = [lb for lb in labs if lb["letter"] == letter]
        pr = [lb for lb in labs if lb["letter"] == partner]
    else:
        un = [lb for lb in labs if not lb["prime"]]
        pr = [lb for lb in labs if lb["prime"]]
    return labs, un, pr


def line_coverage(page: pymupdf.Page, pts: list) -> float:
    """How much of a line is on ink, leg by leg as bent_trace scores its
    lines (`straight_between` on each leg), weighted by length: to set a
    line some other method found against a bent one."""
    covs = []
    for p0, p1 in zip(pts, pts[1:]):
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if L >= 1.0:
            seg, cov = straight_between(page, tuple(p0), tuple(p1), shift_in=0.1)
            covs.append((cov if seg else 0.0, L))
    return sum(c * L for c, L in covs) / max(sum(L for _, L in covs), 1.0)


BENT_MIN_COVER = 0.75   # a bent line's legs are this much on ink, fitted
BENT_STRETCH = (1.0, 1.1, 1.2, 0.9)   # its length, from one letter, as a share of the drawing's


def bent_line(page: pymupdf.Page, key: str, letter: str, partner: str | None, length_pt: float,
              bends: list[float], reversed_: bool = False,
              exclude: list[pymupdf.Rect] | None = None) -> tuple[list, dict] | None:
    """A section's line with the bends its drawing marks (`bends`, shares of
    its width from its left end), on a plate: from its letters as the vision
    model reads them there, both if both are read (letters no further apart
    than the line is long, nor less than half), else from one. The legs run
    from the drawing's left-hand letter (its unprimed one, unless the
    drawing runs from X′ to X: `reversed_`). (points from the unprimed end,
    evidence) or None; the best line whose fitted legs are BENT_MIN_COVER
    on ink."""
    if not bends or length_pt <= 0:
        return None
    labs, un, pr = _map_letters(page, key, letter, partner, exclude)
    cuts = [0.0] + list(bends) + [1.0]
    legs = [(b - a) * length_pt for a, b in zip(cuts, cuts[1:])]
    if reversed_:
        legs = legs[::-1]     # from the unprimed end, which is the drawing's right
    tries = []
    # Letters up to a quarter further apart than the drawing is wide: the
    # surface can be read short of its ends (OF-94-591's B, 13%); the legs
    # are then stretched to them, a bent line a little longer than its chord.
    pairs = sorted(((u, p) for u in un for p in pr
                    if 0.5 * length_pt <= math.hypot(p["x"] - u["x"], p["y"] - u["y"]) <= 1.25 * length_pt),
                   key=lambda q: -math.hypot(q[1]["x"] - q[0]["x"], q[1]["y"] - q[0]["y"]))
    for u, p in pairs[:3]:
        tries.append(("both", u, p))
    if not tries:
        tries = [("one", u, None) for u in un[:3]] + [("one", None, p) for p in pr[:3]]
    best = None
    for how, u, p in tries:
        if how == "both":
            chord = math.hypot(p["x"] - u["x"], p["y"] - u["y"])
            k = max(1.0, 1.02 * chord / length_pt)
            hit = bent_trace(page, (u["x"], u["y"]), [L * k for L in legs], (p["x"], p["y"]))
        else:
            # From one letter nothing fixes the line's length but the
            # drawing, whose surface can be read short (WSP 1997's D: its
            # line's chord is longer than the drawing is wide): at a tenth
            # and a fifth longer, and a tenth shorter, too, taken only where
            # clearly more on ink.
            hit = None
            for k in BENT_STRETCH:
                if u is not None:
                    h = bent_trace(page, (u["x"], u["y"]), [L * k for L in legs])
                else:
                    h = bent_trace(page, (p["x"], p["y"]), [L * k for L in legs[::-1]])
                    h = (h[0][::-1], h[1]) if h else None
                if h and (hit is None or h[1] > hit[1] + 0.03):
                    hit = h
        if hit and hit[1] >= BENT_MIN_COVER and (best is None or hit[1] > best[1]["coverage"]):
            used = [q for q in (u, p) if q is not None]
            best = (hit[0], {"coverage": round(hit[1], 3), "bends": list(bends), "letters_read": how,
                             "labels": [[round(q["x"], 1), round(q["y"], 1)] for q in used]})
    return best


def vision_trace(page: pymupdf.Page, key: str, letter: str, expected_len_pt: float | None,
                 exclude: list[pymupdf.Rect] | None = None, partner: str | None = None,
                 closer: tuple | None = None, one_letter: bool = True) -> tuple[list, dict] | None:
    """The section line for `letter` on a plate: (points, evidence) or None.

    Pairs the model's unprimed and primed labels for the letter (outside any
    section frame on the plate). Pairs within 5% of the section's length apart
    come first: the drawn line is traced between them (run on to the section's
    length where it stops short of a letter), and if none can be followed the
    letters themselves are the ends. Otherwise, for each pair, the drawn line
    between them is traced and the pair whose line covers most of the distance
    between its labels is kept. A trace must cover 60% of that distance: a
    line that stops short is something else. With no X/X′ pair to give a
    line, two letters read alike (the prime missed) the section's length
    apart are its ends (`same_prime` in the evidence; the direction is the
    ground's to pick). With one letter read and `one_letter`, the line of the
    section's length leaving it (`anchored` in the evidence): one letter is
    weak evidence, and check.py asks for the other (`far_letter`)."""
    labs, un, pr = _map_letters(page, key, letter, partner, exclude, closer)

    def apart(u, p):
        return math.hypot(p["x"] - u["x"], p["y"] - u["y"])

    def traced(pairs):
        """The pair whose traced line covers most of the way between its letters."""
        best = None
        for u, p in pairs:
            dist = apart(u, p)
            if dist < 1.0 * IN:
                continue
            pts = trace_between(page, (u["x"], u["y"]), (p["x"], p["y"]))
            if not pts:
                continue
            arr = np.asarray(pts)
            covered = float(np.hypot(*(arr[-1] - arr[0])))
            if covered < 0.6 * dist:
                continue
            # orient from the unprimed end
            if math.hypot(arr[0][0] - u["x"], arr[0][1] - u["y"]) > math.hypot(arr[-1][0] - u["x"], arr[-1][1] - u["y"]):
                pts = pts[::-1]
            if len(pts) == 2:
                pts = _short_of_letters(pts, (u["x"], u["y"]), (p["x"], p["y"]))
            else:
                pts = _without_spurs(page, pts)
            score = covered / dist
            if best is None or score > best[1]["coverage"]:
                best = (pts, {"coverage": round(score, 3), "labels": [[round(u["x"], 1), round(u["y"], 1)],
                                                                      [round(p["x"], 1), round(p["y"], 1)]]})
        return best

    def with_ratio(hit):
        pts, ev = hit
        length = float(np.sum(np.hypot(*np.diff(np.asarray(pts), axis=0).T)))
        ev["length_vs_section"] = round(length / expected_len_pt, 3) if expected_len_pt else None
        return pts, ev

    def at_length(pairs):
        """Letters the section's length apart (within 5%) are its ends,
        whatever else is on the plate: I-2201's B and B′ are, and a third "B"
        by the neatline made a pair with a fully inked line between (the
        neatline) that won on coverage."""
        close = sorted(((abs(apart(u, p) / expected_len_pt - 1), i) for i, (u, p) in enumerate(pairs)
                        if abs(apart(u, p) / expected_len_pt - 1) <= 0.05)) if expected_len_pt else []
        if not close:
            return None
        best = traced([pairs[i] for _, i in close])
        if best:
            pts, ev = best
            u, p = next((u, p) for u, p in pairs if [round(u["x"], 1), round(u["y"], 1)] == ev["labels"][0]
                        and [round(p["x"], 1), round(p["y"], 1)] == ev["labels"][1])
            if len(pts) == 2:
                pts, grown = _to_section_length(pts, (u["x"], u["y"]), (p["x"], p["y"]), expected_len_pt)
                if grown:
                    ev["extended_in"] = grown
            return with_ratio((pts, ev))
        # No line could be followed between them: a thin line over dense
        # color is covered for a quarter of its length (PP 413: four
        # sections, each pair of letters within 3% of its section's length).
        # The letters are the ends, and the 3DEP check judges the result.
        u, p = pairs[close[0][1]]
        return [[u["x"], u["y"]], [p["x"], p["y"]]], {
            "coverage": None, "letters_only": True,
            "labels": [[round(u["x"], 1), round(u["y"], 1)], [round(p["x"], 1), round(p["y"], 1)]],
            "length_vs_section": round(apart(u, p) / expected_len_pt, 3)}

    # Not two letters standing over the ends of a drawing on the plate: its
    # own, beside its frame further out than `_map_letters` leaves out
    # (OF-70-333's C and C′, 0.55 in either side of its drawing, made a line
    # of exactly its length).
    apart_from_drawings = (lambda u, p: _over_a_drawing((u["x"], u["y"]), (p["x"], p["y"]), exclude or []) is None)
    every = [(u, p) for u in un for p in pr if apart_from_drawings(u, p)]
    hit = at_length(every)
    if hit:
        return hit
    best = traced(every)
    if best is None and not partner:
        # Both ends read and the prime missed at one (B and B, never B′): on
        # the eye pass's hairlines (2026-12-15) all ten sections with both
        # letters read came back so, and with no X/X′ pair had no line. Two
        # letters of its name its length apart, primed alike, are a pair too;
        # which end is which is not known, and the ground picks it.
        same = [(a, b) for group in (un, pr) for i, a in enumerate(group) for b in group[i + 1:]
                if apart_from_drawings(a, b)]
        hit = at_length(same)
        if hit:
            hit[1]["same_prime"] = True
            return hit
    if best:
        best = with_ratio(best)
    if best is None and one_letter and expected_len_pt and expected_len_pt >= 3 * IN and len(labs) == 1:
        # One end label: the line of the section's length leaving it, refined
        # at full resolution between the coarse ends.
        lb = labs[0]
        hit = anchored_line(page, (lb["x"], lb["y"]), expected_len_pt, exclude or [])
        if hit and hit[1] >= 0.5:
            pts, cov = straight_between(page, tuple(hit[0][0]), tuple(hit[0][1]))
            if pts and cov >= 0.8:
                length = math.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1])
                ratio = length / expected_len_pt
                if 0.85 <= ratio <= 1.15:
                    near0 = math.hypot(pts[0][0] - lb["x"], pts[0][1] - lb["y"]) < \
                        math.hypot(pts[1][0] - lb["x"], pts[1][1] - lb["y"])
                    if near0 == lb["prime"]:   # run from the unprimed end
                        pts = pts[::-1]
                    best = (pts, {"coverage": round(cov, 3), "labels": [[round(lb["x"], 1), round(lb["y"], 1)]],
                                  "anchored": "prime" if lb["prime"] else "unprimed",
                                  "length_vs_section": round(ratio, 3)})
    return best


CLOSE_DPI = 200          # a letter read close up: about 20 px high to the model, against 11 in the plate's tiles
CLOSE_PROMPT = (
    "It is a small piece of a scanned geologic map, enlarged. Lines of cross section are thin lines with a single "
    "capital letter printed alone at each end (A and A', B and B'; the second often with a prime mark). List every "
    "capital letter in this image that stands alone like that: not part of a word, a place name, a number or a "
    "map-unit symbol such as Qal or Tb. Reply with ONLY a JSON array of {\"letter\": str, \"prime\": bool, "
    "\"x\": int, \"y\": int}, the letter's centre in pixels of this image, or [] if there are none.")
# The same, saying what a hard letter looks like: at the ends of the lines found by eye, the right letter was read at
# an end of 84 of 102 with it and 75 with CLOSE_PROMPT; 87 with the square turned level as well, 92 either way
# (2026-12-17). Used where a window line's letters are read (check._window_lettered).
CLOSE_TURNED_PROMPT = CLOSE_PROMPT.replace(
    "the second often with a prime mark). ",
    "the second often with a prime mark). The letters may be small, italic or faint, may be turned at an angle to run "
    "along their line, and may stand on coloured or patterned ground. ")
CLOSE_LINES = 4         # lines leaving a letter whose far ends are read close up, best on ink first
CLOSE_OFF_IN = 0.35      # the far letter this near the line, across it ...
CLOSE_SHORT = 0.97       # ... and from this share of the section's length (a letter stands at its line's end
                         # or past it: true lines' letters 0.99 to 1.08 of it apart, PP 454-J's false B 0.96) ...
CLOSE_BEYOND_IN = 0.9    # ... to this far past 5% over it (margin letters)


def letters_close(page: pymupdf.Page, centre: tuple, half_in: float, prompt: str = CLOSE_PROMPT,
                  tag: str = "close letters", level_deg: float | None = None) -> list[dict]:
    """The single letters a vision model reads in a square of the plate
    `half_in` either side of `centre`, at CLOSE_DPI: {"letter", "prime", "x",
    "y"} in page points. Asked openly, not for one letter, so that it can't
    just agree. With `level_deg`, the angle of a line through the square
    (page y down), the square is turned so that the line runs level before it
    is shown: a letter printed along its line then stands upright
    (`_turned_level`)."""
    clip = pymupdf.Rect(centre[0] - half_in * IN, centre[1] - half_in * IN,
                        centre[0] + half_in * IN, centre[1] + half_in * IN) & page.rect
    if clip.is_empty or clip.width < 0.2 * IN or clip.height < 0.2 * IN:
        return []
    k = CLOSE_DPI / 72.0
    if level_deg is None:
        asked = [(c, got, lambda x, y: (x, y)) for c, got in _ask_tiles(page, [clip], k, prompt, tag)]
    else:
        th = (level_deg + 90.0) % 180.0 - 90.0
        pix = pixmap(page, matrix=pymupdf.Matrix(k, k), clip=clip, alpha=False)
        png, w, h, back = _turned_level(pix.tobytes("png"), th)
        where = f"{page_print(page)}:{[round(v, 2) for v in clip]}:{k:.5f}:level {th:.2f}"
        asked = [(clip, vision.ask_image(png, f"The tile is {w}x{h} px. " + prompt, at=(where, tag)), back)]
    out = []
    for c, got, back in asked:
        for g in got if isinstance(got, list) else []:
            try:
                letter = str(g["letter"]).strip().upper()[:1]
                if letter.isalpha():
                    x, y = back(float(g["x"]), float(g["y"]))
                    out.append({"letter": letter, "prime": bool(g.get("prime")), "x": c.x0 + x / k, "y": c.y0 + y / k})
            except (KeyError, TypeError, ValueError):
                continue
    return out


def _turned_level(png: bytes, th: float) -> tuple:
    """An image turned by `th` degrees (a line at that angle, page y down,
    comes out level), white where the turn uncovers, and its size; with a map
    from its pixels back to the image's."""
    import io

    from PIL import Image

    im = Image.open(io.BytesIO(png)).convert("RGB")
    W, H = im.size
    out = im.rotate(th, expand=True, fillcolor="white", resample=Image.BICUBIC)
    W2, H2 = out.size
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))

    def back(x: float, y: float) -> tuple[float, float]:
        dx, dy = x - W2 / 2, y - H2 / 2
        return W / 2 + dx * c - dy * s, H / 2 + dx * s + dy * c

    buf = io.BytesIO()
    out.save(buf, "PNG")
    return buf.getvalue(), W2, H2, back


def anchored_lines(page: pymupdf.Page, anchor: tuple, length_pt: float, exclude: list[pymupdf.Rect],
                   n: int = CLOSE_LINES, dpi: int = 50, jitter_in: float = 0.25) -> list[tuple[list, float]]:
    """The straight lines of a known length leaving one end label, best on
    ink first, one to a direction (peaks 3° apart at least): [(ends,
    coverage)], the end near the label first. `anchored_line` keeps only
    the best; on the eye pass's hairlines (2026-12-15) the true line was the
    best for 6 of 15 where it was among the first ten, and second to fourth
    for the rest: a grid line or a contact beside it is as much on ink."""
    from scipy import ndimage

    from .lines import linework
    from .raster import render

    k = dpi / 72.0
    img = render(page, dpi)
    thin, _ = thin_linework(img, dpi, thick=False)
    heavy, _ = linework(img, thick=False)
    dark = ndimage.binary_dilation(thin | heavy, iterations=1)
    for r in exclude:
        dark[max(0, int(r.y0 * k)):int(r.y1 * k) + 1, max(0, int(r.x0 * k)):int(r.x1 * k) + 1] = False
    h, w = dark.shape
    A = np.array([anchor[0] * k, anchor[1] * k])
    L = length_pt * k
    J = int(jitter_in * dpi)
    t = np.linspace(0, 1, max(2, int(L)))
    angs = np.radians(np.arange(0, 360, 0.5))
    U = np.stack([np.cos(angs), np.sin(angs)], axis=1)
    best = np.full(len(angs), -1.0)
    ends: list = [None] * len(angs)
    for dx in range(-J, J + 1, 2):
        for dy in range(-J, J + 1, 2):
            P0 = A + [dx, dy]
            if not (0 <= P0[0] < w - 1 and 0 <= P0[1] < h - 1):
                continue
            P1 = P0[None, :] + L * U
            ok = (P1[:, 0] >= 0) & (P1[:, 0] < w - 1) & (P1[:, 1] >= 0) & (P1[:, 1] < h - 1)
            xs = (P0[0] + t[None, :] * (P1[:, 0:1] - P0[0])).round().astype(int).clip(0, w - 1)
            ys = (P0[1] + t[None, :] * (P1[:, 1:2] - P0[1])).round().astype(int).clip(0, h - 1)
            cov = np.where(ok, dark[ys, xs].mean(axis=1), -1.0)
            for i in np.where(cov > best)[0]:
                best[i], ends[i] = cov[i], (P0 / k, P1[i] / k)
    m, win = len(angs), 6
    peaks = sorted(((best[i], i) for i in range(m) if best[i] > 0 and
                    best[i] >= max(best[(i + j) % m] for j in range(-win, win + 1))), reverse=True)
    out: list = []
    for c, i in peaks:
        if all(abs((i - j + m / 2) % m - m / 2) > win for _, j in out):
            out.append((c, i))
        if len(out) >= n:
            break
    return [([[float(v) for v in ends[i][0]], [float(v) for v in ends[i][1]]], float(c)) for c, i in out]


def _over_a_drawing(a: tuple, b: tuple, frames: list[pymupdf.Rect]) -> pymupdf.Rect | None:
    """The section drawing whose two ends two letters stand beside (within
    0.8 in of its ends across, between its base and 1 in above its top), if
    any: its own end letters, which `_map_letters` leaves out only within
    0.4 in of its sides and 0.7 in of its top (OF-70-333's C and C′, 0.55 in
    either side of its drawing and level with it). Not further up: PP 454-J
    prints each drawing at the map's scale under the map, its ends under its
    line's, and its A and A′ on the map stand 2.7 in above drawing A."""
    for f in frames:
        for p, q in ((a, b), (b, a)):
            if abs(p[0] - f.x0) <= 0.8 * IN and abs(q[0] - f.x1) <= 0.8 * IN and \
                    all(f.y0 - 1.0 * IN <= y <= f.y1 for y in (p[1], q[1])):
                return f
    return None


def far_letter(page: pymupdf.Page, pts: list, anchor: tuple, letter: str, partner: str | None) -> dict | None:
    """The other letter of a line found from one (`vision_trace`'s
    `anchored`), read close up at its far end, as printed and turned level
    with it: the letter's name, on the line or its run past the end."""
    a, b = (pts[0], pts[-1]) if math.dist(pts[0], anchor) <= math.dist(pts[-1], anchor) else (pts[-1], pts[0])
    p0, p1 = np.asarray(a, float), np.asarray(b, float)
    u = (p1 - p0) / max(float(np.hypot(*(p1 - p0))), 1e-9)
    level = math.degrees(math.atan2(u[1], u[0]))
    for how, tag in ((None, "window letters"), (level, "window letters level")):
        for lb in letters_close(page, tuple(p1), 0.75, prompt=CLOSE_TURNED_PROMPT, tag=tag, level_deg=how):
            v = np.array([lb["x"], lb["y"]]) - p1
            if lb["letter"] == (partner or letter) and abs(float(u[0] * v[1] - u[1] * v[0])) <= CLOSE_OFF_IN * IN and \
                    -0.25 * IN <= float(u @ v) <= CLOSE_BEYOND_IN * IN:
                return lb
    return None


def letter_pairs(page: pymupdf.Page, key: str, letter: str, partner: str | None,
                 exclude: list[pymupdf.Rect] | None) -> list[float]:
    """How far apart a section's two letters stand on a plate, for every pair
    of them the vision model read there, an inch or more, not over a drawing."""
    _, un, pr = _map_letters(page, key, letter, partner, exclude)
    return [d for u in un for p in pr
            if (d := math.hypot(p["x"] - u["x"], p["y"] - u["y"])) >= IN and
            _over_a_drawing((u["x"], u["y"]), (p["x"], p["y"]), exclude or []) is None]


def close_letter_line(page: pymupdf.Page, key: str, letter: str, partner: str | None, length_pt: float,
                      exclude: list[pymupdf.Rect] | None = None, log=print,
                      closer: tuple | None = None) -> tuple[list, dict] | None:
    """A section's line from one end letter the vision model read on the
    plate, its other end confirmed by a letter read close up: (points,
    evidence) or None. For each letter of its name read there, the lines of
    its length leaving it best on ink (`anchored_lines`) are tried, and the
    far end of each read at CLOSE_DPI (`letters_close`). A line whose far
    end has the other letter (the same letter, primed or not, the prime
    being easily missed; the partner on a pair-lettered map) beside it,
    from the section's length to CLOSE_BEYOND_IN past it, is its line. A
    letter short of the length is some other (PP 454-J's B of "BM 4552"),
    and two standing over a drawing's ends are its own (`_over_a_drawing`).
    Two lines found so, not one drawn line, are none. On the eye pass's
    hairlines with one letter read: 12 of 14 true lines among the first four
    confirmed, 1 false line of 83."""
    labs, un, pr = _map_letters(page, key, letter, partner, exclude, closer)
    want = partner or letter
    anchors = un if partner else un + pr
    if not anchors or not length_pt or length_pt < 1.0 * IN:
        return None
    if len(anchors) > 3:
        log(f"  {letter}: {len(anchors)} letters {letter} read on the plate; the first three tried close up")
    found = []
    for anc in anchors[:3]:
        a = (anc["x"], anc["y"])
        lines = anchored_lines(page, a, length_pt, exclude or [])
        half = min(1.5, 0.05 * length_pt / IN + 0.45)
        for rank, (pts, cov) in enumerate(lines, 1):
            p0, p1 = np.asarray(pts[0]), np.asarray(pts[1])
            u = (p1 - p0) / max(float(np.hypot(*(p1 - p0))), 1e-9)
            for lb in letters_close(page, tuple(p1), half):
                if lb["letter"] != want:
                    continue
                v = np.array([lb["x"], lb["y"]]) - np.asarray(a)
                off, along = abs(float(u[0] * v[1] - u[1] * v[0])), float(u @ v)
                if off <= CLOSE_OFF_IN * IN and CLOSE_SHORT * length_pt <= along <= \
                        1.05 * length_pt + CLOSE_BEYOND_IN * IN:
                    found.append((anc, lb, rank, cov))
                    break
    if not found:
        return None
    distinct = []
    for f in found:
        if not any(math.hypot(f[1]["x"] - g[1]["x"], f[1]["y"] - g[1]["y"]) < 0.5 * IN and
                   math.hypot(f[0]["x"] - g[0]["x"], f[0]["y"] - g[0]["y"]) < 0.5 * IN for g in distinct):
            distinct.append(f)
    if len(distinct) > 1:
        log(f"  {letter}: {len(distinct)} lines from a letter to a letter read close up; none taken")
        return None
    anc, far, rank, cov = distinct[0]
    a, b = (anc["x"], anc["y"]), (far["x"], far["y"])
    over = _over_a_drawing(a, b, exclude or [])
    if over is not None:
        log(f"  {letter}: the letters read stand over the ends of the drawing at "
            f"{[round(v) for v in over]}, not on a map; not taken")
        return None
    # unprimed (or the pair's first letter) first where the primes say which is which
    directed = bool(partner) or anc["prime"] != far["prime"]
    if not partner and anc["prime"] and not far["prime"]:
        a, b = b, a
    pts, line_cov = straight_between(page, a, b)
    ev = {"labels": [[round(a[0], 1), round(a[1], 1)], [round(b[0], 1), round(b[1], 1)]],
          "read_close": [round(far["x"], 1), round(far["y"], 1)], "rank": rank, "coverage": round(cov, 3),
          "line_coverage": round(line_cov, 3), "directed": directed}
    if pts and math.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]) >= 0.5 * math.dist(a, b):
        # as between two letters read on the plate (vision_trace): cut at the
        # letters, and run on to the section's length where it stops short
        pts, grown = _to_section_length(_short_of_letters(pts, a, b), a, b, length_pt)
        if grown:
            ev["extended_in"] = grown
    else:
        # a hairline over dense color, not followed: the letters are its ends
        pts, ev["letters_only"] = [list(a), list(b)], True
    ev["length_vs_section"] = round(math.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]) / length_pt, 3)
    return pts, ev
