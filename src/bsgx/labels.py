"""Finding small labels on old scans by looking where they must be.

Whole-page OCR on a busy colour scan misses the small bold letters that end a
section (A, A′) and many elevation ticks. But the pipeline usually knows where
to look: above the ends of a section it has already found, and at the ends of
a straight line on the map whose length matches the section. OCR on a small
upsampled crop, binarised and restricted to the expected characters, reads
them far more reliably.
"""

import csv
import hashlib
import io
import json
import math
import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import pymupdf
from PIL import Image

from . import caches
from .config import CACHE_DIR
from .pdfgeom import PT_PER_IN as IN
from .section import LABEL_RE, Label

LETTERS = "ABCDEFGHIJK'’′"
TESSERACT_MAX_PX = 32_000      # Tesseract's limit is 32,767 px a side; MuPDF rounds a crop out a pixel or two


def _otsu(gray: np.ndarray) -> int:
    hist = np.bincount(gray.ravel(), minlength=256).astype(float)
    total = gray.size
    sum_all = np.dot(np.arange(256), hist)
    w0 = s0 = 0.0
    best, thr = 0.0, 128
    for t in range(256):
        w0 += hist[t]
        if w0 == 0 or w0 == total:
            continue
        s0 += t * hist[t]
        m0, m1 = s0 / w0, (sum_all - s0) / (total - w0)
        between = w0 * (total - w0) * (m0 - m1) ** 2
        if between > best:
            best, thr = between, t
    return thr


def ocr_region(page: pymupdf.Page, rect: pymupdf.Rect, dpi: int = 500, psm: int = 11,
               whitelist: str | None = None, turn: int = 0) -> list[tuple]:
    """Tesseract words in one small region, as (x0, y0, x1, y1, text, conf) in points.

    `turn` (90 or 270) reads the crop turned that many degrees clockwise, for
    lettering set sideways: 90 for words that read up the page. The boxes
    come back on the page as printed.

    The crop is binarised (Otsu) so dark print stands out from map colours.
    Cached by the crop's pixels and the OCR settings; an index from (page,
    region, settings) to that entry saves rendering the crop just to find it,
    which was a quarter to a third of a large scan's time (174 crops of
    I-2088 at 0.3 s each, every run).
    """
    rect = rect & page.rect
    if rect.is_empty or rect.width < 4 or rect.height < 4:
        return []
    # Tesseract reads no picture over 32,767 px a side: the strip under
    # OF-84-684's 80-inch section was 32,817 at 400 dpi. Such a crop is read
    # coarser, its longest side within the limit.
    dpi = min(dpi, int(TESSERACT_MAX_PX * 72.0 / max(rect.width, rect.height)))
    from .raster import page_print, pixmap

    settings = f"{psm}:{whitelist}{':tsv2' if not whitelist else ''}{f':turn{turn}' if turn else ''}"
    where = hashlib.sha1(f"{page_print(page)}:{[round(v, 2) for v in rect]}:{dpi}:{settings}:"
                         f"{pymupdf.VersionBind}".encode()).hexdigest()[:24]
    index = CACHE_DIR / "ocr_region" / "at" / where
    rows = None
    if index.exists():
        cache = CACHE_DIR / "ocr_region" / f"{index.read_text().strip()}.json"
        if cache.exists():
            rows = json.loads(cache.read_text())
            caches.note(index, cache)
    if rows is None:
        pix = pixmap(page, dpi=dpi, clip=rect, alpha=False, colorspace=pymupdf.csGRAY)
        gray = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width)
        binary = np.where(gray <= _otsu(gray), 0, 255).astype(np.uint8)
        if turn:
            binary = np.ascontiguousarray(np.rot90(binary, k=-1 if turn == 90 else 1))
        buf = io.BytesIO()
        Image.fromarray(binary).save(buf, format="PNG")
        png = buf.getvalue()
        key = hashlib.sha1(png + settings.encode()).hexdigest()[:24]
        cache = CACHE_DIR / "ocr_region" / f"{key}.json"
        if cache.exists():
            rows = json.loads(cache.read_text())
        else:
            with tempfile.TemporaryDirectory() as td:
                img = Path(td) / "crop.png"
                img.write_bytes(png)
                cmd = ["tesseract", str(img), "stdout", "--psm", str(psm)]
                if whitelist:
                    cmd += ["-c", f"tessedit_char_whitelist={whitelist}"]
                out = subprocess.run(cmd + ["tsv"], capture_output=True, text=True, check=True).stdout
            rows = [r for r in csv.DictReader(io.StringIO(out), delimiter="\t", quoting=csv.QUOTE_NONE)
                    if (r.get("text") or "").strip()]
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_text(json.dumps(rows))
        index.parent.mkdir(parents=True, exist_ok=True)
        index.write_text(key)
        caches.note(index, cache)
    scale = 72.0 / dpi
    words = []
    for r in rows:
        left, top, w, h = int(r["left"]), int(r["top"]), int(r["width"]), int(r["height"])
        if turn == 90:       # turned clockwise: the crop's x runs down the turned picture, its y back along it
            left, top, w, h = top, round(rect.height / scale) - (left + w), h, w
        elif turn == 270:
            left, top, w, h = round(rect.width / scale) - (top + h), left, h, w
        x0 = rect.x0 + left * scale
        y0 = rect.y0 + top * scale
        words.append((x0, y0, x0 + w * scale, y0 + h * scale, r["text"].strip(), float(r["conf"])))
    return words


def ocr_turned(page: pymupdf.Page, rect: pymupdf.Rect, angle_deg: float, dpi: int = 400, psm: int = 11) -> str:
    """Tesseract's text in a region turned `angle_deg` counterclockwise, for
    lettering set at a slant (a folio strip's "3000 feet above sea level"
    runs along the strip, at whatever angle the strip lies on the map). One
    line of text a line; no word positions, which would not be the page's.

    The crop is turned grey and smoothly, then binarised: turning the black
    and white picture pixel by pixel broke Ray's "1000 feet" so that
    Tesseract did not read it. Cached by the turned crop's pixels."""
    rect = rect & page.rect
    if rect.is_empty or rect.width < 4 or rect.height < 4:
        return ""
    from .raster import pixmap

    dpi = min(dpi, int(TESSERACT_MAX_PX * 72.0 / (math.hypot(rect.width, rect.height))))
    pix = pixmap(page, dpi=dpi, clip=rect, alpha=False, colorspace=pymupdf.csGRAY)
    gray = Image.fromarray(np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width))
    turned = np.asarray(gray.rotate(angle_deg, expand=True, fillcolor=255, resample=Image.BICUBIC))
    binary = np.where(turned <= _otsu(turned), 0, 255).astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(binary).save(buf, format="PNG")
    png = buf.getvalue()
    settings = f"{psm}:text"
    cache = CACHE_DIR / "ocr_region" / f"{hashlib.sha1(png + settings.encode()).hexdigest()[:24]}.json"
    if cache.exists():
        caches.note(cache)
        return json.loads(cache.read_text())["text"]
    with tempfile.TemporaryDirectory() as td:
        img = Path(td) / "crop.png"
        img.write_bytes(png)
        text = subprocess.run(["tesseract", str(img), "stdout", "--psm", str(psm)],
                              capture_output=True, text=True, check=True).stdout
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps({"text": text}))
    caches.note(cache)
    return text


def letters_in(page: pymupdf.Page, rect: pymupdf.Rect) -> list[Label]:
    """Section letters (A, A′, …) in a region, most confident first."""
    found = []
    for w in sorted(ocr_region(page, rect, whitelist=LETTERS), key=lambda w: -w[5]):
        m = LABEL_RE.match(w[4].strip(".,:;()[]"))
        if m and w[5] >= 40:
            found.append(Label(m.group(1), bool(m.group(2)), w[0], w[1], w[2], w[3]))
    return found


def section_end_letters(page: pymupdf.Page, frame: pymupdf.Rect, top_y: float) -> tuple[Label | None, Label | None]:
    """The letters printed above a section's two ends."""
    def corner(x: float) -> Label | None:
        region = pymupdf.Rect(x - 1.2 * IN, top_y - 1.4 * IN, x + 1.2 * IN, top_y + 0.4 * IN)
        cands = letters_in(page, region)
        if not cands:
            return None
        return min(cands, key=lambda l: abs(l.xc - x) + abs(l.yc - top_y))
    return corner(frame.x0), corner(frame.x1)


def straight_lines(page: pymupdf.Page, expected_len_pt: float, within: pymupdf.Rect | None = None,
                   exclude: list[pymupdf.Rect] | None = None,
                   dpi: int = 100, tol: float = 0.2) -> list[tuple[np.ndarray, np.ndarray, float]]:
    """Straight lines of about the expected length, trying fainter ink until some turn up.

    Pale 1970s scans print section lines barely darker than the paper.
    """
    for margin in (80, 50, 35):
        found = _straight_lines(page, expected_len_pt, within, exclude, dpi, tol, margin)
        if found:
            return found
    return []


_HOUGH: dict[str, np.ndarray] = {}     # segments found, by the pixels searched and how


def _hough(dark: np.ndarray, min_len: int, gap: int) -> np.ndarray:
    """`cv2.HoughLinesP` of a mask, its segments as rows of x1, y1, x2, y2,
    kept: in this check, and under `cache/hough/` for the next.

    The transform is a sixth of the slowest maps' time (0.4 millionths of a
    second a dark pixel: 0.4 to 1.7 s a search on PP 478, 243 searches), and
    its work cannot be shared between searches: each section masks its own
    frame and asks its own least length, and what the transform finds after
    its first line depends on both. But it gives the same segments for the
    same pixels and settings (it draws its points with a generator seeded
    the same on every call), so they are kept by a hash of the pixels, the
    settings and OpenCV's version, like every other reading here that is
    cached by what was read. A recheck then looks its searches up (5 ms to
    hash a plate) where nothing about them has changed. Not packed for
    reviewers: a clone makes them again, the same, with the OpenCV the lock
    file names."""
    import cv2

    key = hashlib.sha1(dark.tobytes() + f"{dark.shape}:1:720:60:{min_len}:{gap}:{cv2.__version__}".encode()).hexdigest()[:24]
    if key not in _HOUGH:
        cache = CACHE_DIR / "hough" / f"{key}.npy"
        if cache.exists():
            _HOUGH[key] = np.load(cache)
        else:
            segs = cv2.HoughLinesP(dark, 1, np.pi / 720, threshold=60, minLineLength=min_len, maxLineGap=gap)
            _HOUGH[key] = np.zeros((0, 4), np.int32) if segs is None else np.asarray(segs).reshape(-1, 4)
            cache.parent.mkdir(parents=True, exist_ok=True)
            part = cache.with_suffix(f".{os.getpid()}.part")
            with open(part, "wb") as f:
                np.save(f, _HOUGH[key])
            part.replace(cache)         # whole or not there: another check may be reading
    return _HOUGH[key]


def _straight_lines(page: pymupdf.Page, expected_len_pt: float, within: pymupdf.Rect | None,
                    exclude: list[pymupdf.Rect] | None, dpi: int, tol: float,
                    margin: int) -> list[tuple[np.ndarray, np.ndarray, float]]:
    """Straight dark lines about `expected_len_pt` long: (end A, end B, length) in points.

    Hough segments are merged when collinear, so a line broken by labels or
    crossing symbols still counts at its full length.
    """
    from .raster import below_paper, kept, near_grey, render

    img = render(page, dpi)
    # Asked of one picture of a map for every section and at up to three
    # margins: its ink at each margin is worked out once.
    dark = kept(img, ("dark", margin),
                lambda: (below_paper(img, 90, margin) & near_grey(img, 80)).astype(np.uint8) * 255).copy()
    if within is not None:
        s = dpi / 72.0
        mask = np.zeros_like(dark)
        r = (within & page.rect)
        mask[int(r.y0 * s):int(r.y1 * s), int(r.x0 * s):int(r.x1 * s)] = 255
        dark &= mask
    for r in exclude or []:
        # A section's own frame lines are straight, the right length and have
        # its letters at their ends; they must not pass for its map trace.
        s = dpi / 72.0
        g = (r + (-0.3 * IN, -0.3 * IN, 0.3 * IN, 0.3 * IN)) & page.rect
        dark[int(g.y0 * s):int(g.y1 * s), int(g.x0 * s):int(g.x1 * s)] = 0
    min_len = max(int(0.2 * expected_len_pt / 72.0 * dpi), int(0.5 * dpi))
    segs = _hough(dark, min_len, int(0.15 * dpi))
    segs = segs.astype(float)
    # A segment joins the first group within a degree of its direction and 4
    # px of its line. Groups are kept by distance from the origin in cells 4
    # px wide, so a segment is tried against the few in its cell and the two
    # beside it, not against every group: a dense map gives thousands of
    # segments, and every pair of them was 218 s of PP 152's check.
    groups: list[dict] = []
    cells: dict[int, list[int]] = {}
    half_turn, quarter_turn, degree = math.pi, math.pi / 2, math.radians(1.0)
    for x1, y1, x2, y2 in segs:
        ang = np.arctan2(y2 - y1, x2 - x1) % np.pi
        nrm = np.array([-np.sin(ang), np.cos(ang)])
        rho = float(nrm @ [x1, y1])
        a, cell = float(ang), math.floor(rho / 4)
        k = min((k for c in (cell - 1, cell, cell + 1) for k in cells.get(c, ())
                 if abs((groups[k]["a"] - a + quarter_turn) % half_turn - quarter_turn) < degree
                 and abs(groups[k]["rho"] - rho) < 4), default=None)
        if k is None:
            cells.setdefault(cell, []).append(len(groups))
            groups.append({"ang": ang, "a": a, "rho": rho, "pts": [(x1, y1), (x2, y2)]})
        else:
            groups[k]["pts"] += [(x1, y1), (x2, y2)]
    out = []
    for g in groups:
        pts = np.array(g["pts"])
        u = np.array([np.cos(g["ang"]), np.sin(g["ang"])])
        proj = pts @ u
        a, b = pts[np.argmin(proj)] * 72.0 / dpi, pts[np.argmax(proj)] * 72.0 / dpi
        length = float(np.hypot(*(b - a)))
        if (1 - tol) * expected_len_pt <= length <= (1 + tol) * expected_len_pt:
            out.append((a, b, length))
    return sorted(out, key=lambda t: abs(t[2] - expected_len_pt))


def line_first_trace(page: pymupdf.Page, expected_len_pt: float, letter: str | None,
                     within: pymupdf.Rect | None = None, exclude: list[pymupdf.Rect] | None = None,
                     max_lines: int = 12):
    """A section line found as a straight line of the right length with its letters at the ends.

    Returns (points, letter, evidence) or None. With `letter` None, any matching
    unprimed/primed pair is accepted and its letter returned.
    """
    for a, b, length in straight_lines(page, expected_len_pt, within, exclude)[:max_lines]:
        ends = []
        for p in (a, b):
            region = pymupdf.Rect(p[0] - 0.6 * IN, p[1] - 0.6 * IN, p[0] + 0.6 * IN, p[1] + 0.6 * IN)
            ends.append(letters_in(page, region))
        for la in ends[0]:
            for lb in ends[1]:
                if la.letter != lb.letter or la.primed == lb.primed:
                    continue
                if letter and la.letter != letter:
                    continue
                first, second = (a, b) if not la.primed else (b, a)
                return ([list(map(float, first)), list(map(float, second))], la.letter,
                        {"length_in": length / IN, "letters": "both ends"})
    return None


def length_only_trace(page: pymupdf.Page, expected_len_pt: float, within: pymupdf.Rect | None = None,
                      exclude: list[pymupdf.Rect] | None = None, tol: float = 0.05):
    """The one straight line within 5% of the section's length, when its letters can't be read.

    Italic or rotated end letters defeat OCR; a unique line of the right length
    is still strong evidence, and the 3DEP check confirms or rejects it. Returns
    None when there is no such line or more than one.
    """
    cands = straight_lines(page, expected_len_pt, within, exclude, tol=tol)
    if len(cands) != 1:
        return None
    a, b, length = cands[0]
    return [list(map(float, a)), list(map(float, b))], {"length_in": length / IN, "letters": "unread"}
