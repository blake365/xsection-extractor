"""The pixel path: OCR, land surface, neatline and trace from a rendered plate.

Works on any plate, scanned or vector, because it reads what the page looks
like rather than how it was built. Coordinates in and out are PDF points.
"""

import csv
import hashlib
import io
import json
import math
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
import pymupdf
from scipy import ndimage

from . import caches
from .config import CACHE_DIR
from .pdfgeom import PT_PER_IN as IN
from .pdfgeom import page_key

OCR_DPI = 300
OCR_MIN_CONF = 30.0
TILE_PX = 4000
TILE_OVERLAP_PX = 300
OCR_TILE_SECONDS = 180      # for one tile; an ordinary one takes seconds


_RENDERS: dict[tuple, tuple] = {}          # whole pages and clips, each with its page's document, the last used last
RENDERS_MOST = 800_000_000                 # bytes of them kept
_KEPT: dict[int, dict] = {}                # what `kept` holds for a picture in _RENDERS, by its id


_DARK_SEGMENTS: dict[tuple, tuple] = {}


_LISTS: dict[tuple, tuple] = {}     # display lists slow to make, each with its page's document, the last used last
LISTS_KEPT = 2
LIST_SLOW = 0.05                    # seconds to make one, from which it is kept


def pixmap(page: pymupdf.Page, *, matrix=pymupdf.Identity, dpi: float | None = None, colorspace=None,
           clip=None, alpha: bool = False) -> pymupdf.Pixmap:
    """`page.get_pixmap`, with pixels that don't depend on what was rendered
    before.

    MuPDF keeps decoded images in a store, and a render at one resolution
    reuses an image decoded for a finer one, scaling it down, where a fresh
    render decodes it coarser: the same page, clip and dpi come out a level or
    two different in a few pixels. That was enough to move results: a legend
    render added before a trace search turned C-97-A B's bent line into a
    straight one (pass to review), and re-asks a vision model whose replies
    are cached by image. Emptying the store first makes every render fresh.

    `get_pixmap` makes the page's display list (every path and image on it,
    in drawing order) and draws from that, each time. On a plate of half a
    million paths the list is nearly all of it: 1.6 s of the 1.9 a clip of
    SIM-2860 takes, 0.1 s with the list in hand, the same pixels. So a list
    that was slow to make is kept, the last LISTS_KEPT of them (SIM-2860's
    largest is 290 MB), and this is `get_pixmap` step for step otherwise. A
    scan's list is made in no time and is not kept: its render is the
    decoding of the scan, which is what must stay fresh."""
    pymupdf.TOOLS.store_shrink(100)
    if colorspace is None:
        colorspace = pymupdf.csRGB
    if dpi:
        matrix = pymupdf.Matrix(dpi / 72, dpi / 72)
    key = page_key(page)
    if key in _LISTS:
        _LISTS[key] = _LISTS.pop(key)
        drawn = _LISTS[key][0]
    else:
        began = time.perf_counter()
        drawn = page.get_displaylist()
        if time.perf_counter() - began >= LIST_SLOW:
            _LISTS[key] = (drawn, page.parent)      # the document, so that its id names no other while the list is kept
            while len(_LISTS) > LISTS_KEPT:
                del _LISTS[next(iter(_LISTS))]
    pix = drawn.get_pixmap(matrix=matrix, colorspace=colorspace, alpha=alpha, clip=clip)
    if dpi:
        pix.set_dpi(dpi, dpi)
    return pix


_PAGE_PRINTS: dict[tuple, str] = {}


def page_print(page: pymupdf.Page) -> str:
    """A fingerprint of a page's content and size: a hash of a coarse render.
    Stable across runs (renders don't depend on history: `pixmap`), and
    different for a rotated or re-laid copy of the same sheet page. For
    indexes that find a cached reading of a region without rendering it."""
    key = page_key(page)
    if key not in _PAGE_PRINTS:
        pix = pixmap(page, dpi=30, alpha=False, colorspace=pymupdf.csGRAY)
        _PAGE_PRINTS[key] = hashlib.sha1(pix.samples + repr(tuple(page.rect)).encode()).hexdigest()
    return _PAGE_PRINTS[key]


def channel_sum(img: np.ndarray) -> np.ndarray:
    """An 8-bit RGB picture's channels added up, each pixel a whole number to 765."""
    s = img[..., 0].astype(np.uint16)
    s += img[..., 1]
    s += img[..., 2]
    return s


def brightness(img: np.ndarray) -> np.ndarray:
    """`img.mean(axis=2)` of an RGB picture, the same numbers.

    A reduction over an axis three long is the slowest loop numpy has: on a
    plate at 300 dpi the mean, the maximum and the minimum over the channels
    took 1.4 s each, and they were over half of `dark_segments` and a tenth
    of a check. The channels summed as whole numbers and divided once give
    the mean to the last bit (the sum is exact either way)."""
    if img.dtype != np.uint8 or img.ndim != 3 or img.shape[2] != 3:
        return img.mean(axis=2)
    return channel_sum(img) / 3.0


def brightness_cut(sums: np.ndarray, q: float, less: float = 0.0) -> int | None:
    """The channel sum from which a pixel is as bright as the picture's q-th
    percentile of brightness less `less`: with lum = sums / 3.0,
    `lum < np.percentile(lum, q) - less` is `sums < brightness_cut(...)`,
    pixel for pixel. None where it can't be said without the brightnesses
    themselves (an empty picture, or a percentile that falls between two
    different values, which numpy interpolates).

    The percentile is read off a count of the 766 sums there can be. Made the
    plain way, a plate at 300 dpi is a gigabyte of brightnesses and a second
    gigabyte for numpy to sort them in, held at once: the peak of a check's
    memory, which is what limits how many checks run together."""
    flat = sums.reshape(-1)
    n = flat.size
    if n == 0:
        return None
    counts = np.zeros(766, dtype=np.int64)
    for a in range(0, n, 1 << 24):
        counts += np.bincount(flat[a:a + (1 << 24)], minlength=766)
    at = (n - 1) * (q / 100)                    # where numpy's "linear" percentile reads the sorted values
    lo = min(math.floor(at), n - 1)
    hi = min(lo + 1, n - 1)
    upto = np.cumsum(counts)
    k, k_next = (int(np.searchsorted(upto, i, side="right")) for i in (lo, hi))
    if k != k_next:
        return None
    return int(np.count_nonzero(np.arange(766) / 3.0 < k / 3.0 - less))


def below_paper(img: np.ndarray, q: float, less: float) -> np.ndarray:
    """`lum < np.percentile(lum, q) - less` with lum = `img.mean(axis=2)`:
    the pixels darker than the picture's paper by `less`, the same pixels,
    without the brightnesses where `brightness_cut` can say."""
    if img.dtype == np.uint8 and img.ndim == 3 and img.shape[2] == 3:
        sums = channel_sum(img)
        cut = brightness_cut(sums, q, less)
        if cut is not None:
            return sums < cut
    lum = brightness(img)
    return lum < np.percentile(lum, q) - less


def channel_max(img: np.ndarray) -> np.ndarray:
    """`img.max(axis=2)` of an RGB picture (see `brightness`)."""
    if img.ndim != 3 or img.shape[2] != 3:
        return img.max(axis=2)
    return np.maximum(np.maximum(img[..., 0], img[..., 1]), img[..., 2])


def channel_min(img: np.ndarray) -> np.ndarray:
    """`img.min(axis=2)` of an RGB picture (see `brightness`)."""
    if img.ndim != 3 or img.shape[2] != 3:
        return img.min(axis=2)
    return np.minimum(np.minimum(img[..., 0], img[..., 1]), img[..., 2])


def off_colour(img: np.ndarray, colour: np.ndarray) -> np.ndarray:
    """`np.abs(img.astype(int) - colour).sum(axis=2)`: how far each pixel is
    from a color, summed over the channels. A channel at a time: the whole
    picture as 64-bit numbers, three times over, was 72 bytes a pixel (2 GB
    for a plate at 150 dpi), and the sum over the channels numpy's slow
    loop. The terms are whole or half numbers, so the sum is the same."""
    if img.dtype != np.uint8 or img.ndim != 3 or img.shape[2] != 3:
        return np.abs(img.astype(int) - colour).sum(axis=2)
    colour = np.asarray(colour, dtype=float)
    d = np.abs(img[..., 0] - colour[0])
    for c in (1, 2):
        d += np.abs(img[..., c] - colour[c])
    return d


def chroma(img: np.ndarray) -> np.ndarray:
    """`img.max(axis=2).astype(int) - img.min(axis=2)`: how far a pixel is
    from gray."""
    return channel_max(img).astype(int) - channel_min(img)


def near_grey(img: np.ndarray, under: int) -> np.ndarray:
    """`chroma(img) < under`, in the picture's own 8 bits where it has them
    (the largest channel is never under the smallest): as 64-bit numbers a
    plate re-laid 236 in wide (PP 478) is 3.6 GB at 100 dpi."""
    if img.dtype != np.uint8:
        return chroma(img) < under
    return channel_max(img) - channel_min(img) < under


class TooLarge(Exception):
    """A page, or a clip of one, that is over the renderer's limit for one
    picture at the size asked for.

    A plate re-laid at several times its page is: PP 478 has index maps at a
    fifth of the paper's scale, laid out 236 in wide so that they measure at
    that scale, and one whole at 150 dpi is 2.5 GB. Whoever asked for the
    picture decides what to do without it; nothing here makes a smaller one,
    since the callers work in pixels at the size they asked for."""


def render(page: pymupdf.Page, dpi: int, clip: pymupdf.Rect | None = None) -> np.ndarray:
    """RGB pixels of a page (or a clip of it), not to be written to. Raises
    TooLarge where the renderer will not make a picture that big.

    Pictures are kept, the least recently used dropped first once they pass
    RENDERS_MOST. They were kept seven at a time and all dropped at the
    eighth, whatever their size: a map of a dozen plates, each section's
    line looked for on every one, drew every plate again for every section
    (584 whole pages for PP 152 and three others, 96 s), and seven plates at
    300 dpi are 2.8 GB. Clips are kept too: a line fitted between the same
    two letters is fitted more than once (a sixth of PP 349-B's renders were
    repeats). A picture drawn again is the same picture (`pixmap`), so what
    is kept changes no result."""
    key = (id(page.parent), page.parent.name, page.number, dpi,
           None if clip is None else tuple(float(v) for v in clip))
    if key in _RENDERS:
        _RENDERS[key] = _RENDERS.pop(key)
        return _RENDERS[key][0]
    try:
        pix = pixmap(page, dpi=dpi, clip=clip, alpha=False, colorspace=pymupdf.csRGB)
    except Exception as e:  # noqa: BLE001 - MuPDF's limit error, which pymupdf gives no class to name
        if "large image" not in str(e).lower():
            raise
        r = clip or page.rect
        raise TooLarge(f"{r.width / 72:.0f} x {r.height / 72:.0f} in at {dpi} dpi") from e
    arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, :3]
    # with the document the key names by its id, so that no other can be
    # given that id while the picture is kept
    _RENDERS[key] = (arr, page.parent)
    while _held() > RENDERS_MOST and len(_RENDERS) > 1:
        _KEPT.pop(id(_RENDERS.pop(next(iter(_RENDERS)))[0]), None)
    return arr


def _bytes(made) -> int:
    if isinstance(made, np.ndarray):
        return made.nbytes
    return sum(_bytes(m) for m in made) if isinstance(made, (tuple, list)) else 0


def _held() -> int:
    """Bytes in the pictures kept and in what is kept with them."""
    return sum(a.nbytes for a, _ in _RENDERS.values()) + sum(_bytes(m) for d in _KEPT.values() for m in d.values())


def kept(img: np.ndarray, name, make):
    """`make()`, worked out once for a picture `render` is keeping and held
    as long as the picture is, where there is room (RENDERS_MOST): each
    section's line is looked for on the same picture of a map, and its dark
    pixels were made again for each."""
    made = _KEPT.get(id(img), {})
    if name in made:
        return made[name]
    value = make()
    if any(a is img for a, _ in _RENDERS.values()) and _held() + _bytes(value) <= RENDERS_MOST:
        _KEPT.setdefault(id(img), {})[name] = value
    return value


# ---------------------------------------------------------------- OCR

def _tesseract(png: bytes, seconds: float) -> list[dict] | None:
    """Tesseract's words for an image, or None if it has not finished in time."""
    with tempfile.TemporaryDirectory() as td:
        img = Path(td) / "tile.png"
        img.write_bytes(png)
        try:
            out = subprocess.run(
                ["tesseract", str(img), "stdout", "--psm", "11", "tsv"],
                capture_output=True, text=True, check=True, timeout=seconds,
            ).stdout
        except subprocess.TimeoutExpired:
            return None
    # QUOTE_NONE: Tesseract reads seconds marks and ditto marks as '"', which
    # the csv default takes for an opening quote, swallowing every row up to
    # the next one (about a tenth of all words, 79 of 137 pages).
    return [r for r in csv.DictReader(io.StringIO(out), delimiter="\t", quoting=csv.QUOTE_NONE)
            if (r.get("text") or "").strip()]


def _ocr_tile(png: bytes) -> list[dict] | None:
    """A tile's words. Tesseract can run without end on a tile of dense
    pattern (38 minutes on one of I-589's, stopped by hand), so it is given
    OCR_TILE_SECONDS, then a third of that on the tile at half its size,
    where the pattern is finer than it reads. None if neither finishes."""
    rows = _tesseract(png, OCR_TILE_SECONDS)
    if rows is not None:
        return rows
    img = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR)
    half = cv2.resize(img, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    rows = _tesseract(cv2.imencode(".png", half)[1].tobytes(), OCR_TILE_SECONDS / 3)
    if rows is None:
        return None
    for r in rows:
        for k in ("left", "top", "width", "height"):
            r[k] = str(int(r[k]) * 2)
    return rows


def ocr_words(page: pymupdf.Page, sheet_sha: str, dpi: int = OCR_DPI) -> list[tuple]:
    """Tesseract words for a whole page, as (x0, y0, x1, y1, text, conf) in points.

    Tiled so a 44 x 34 in plate at 300 dpi stays tractable; cached per sheet page.
    """
    key = hashlib.sha1(f"{sheet_sha}:{page.number}:{dpi}:tsv2".encode()).hexdigest()[:20]
    cache = CACHE_DIR / "ocr" / f"{key}.json"
    if cache.exists():
        caches.note(cache)
        return [tuple(w) for w in json.loads(cache.read_text())]

    scale = 72.0 / dpi
    tile_pt = TILE_PX * scale
    step_pt = (TILE_PX - TILE_OVERLAP_PX) * scale
    clips = []
    y = page.rect.y0
    while y < page.rect.y1:
        x = page.rect.x0
        while x < page.rect.x1:
            clips.append(pymupdf.Rect(x, y, min(x + tile_pt, page.rect.x1), min(y + tile_pt, page.rect.y1)))
            x += step_pt
        y += step_pt
    pngs = [pixmap(page, dpi=dpi, clip=c, alpha=False).tobytes("png") for c in clips]
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(_ocr_tile, pngs))
    gave_up = sum(1 for r in results if r is None)
    if gave_up:
        print(f"  OCR gave up on {gave_up} of {len(pngs)} tile(s) of page {page.number + 1} after "
              f"{OCR_TILE_SECONDS} s each; their words are missing", flush=True)
    results = [r or [] for r in results]

    words: list[tuple] = []
    for clip, rows in zip(clips, results):
        for r in rows:
            conf = float(r["conf"])
            if conf < OCR_MIN_CONF:
                continue
            x0 = clip.x0 + int(r["left"]) * scale
            y0 = clip.y0 + int(r["top"]) * scale
            words.append((x0, y0, x0 + int(r["width"]) * scale, y0 + int(r["height"]) * scale,
                          r["text"].strip(), conf))
    words = _dedupe(words)
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(words))
    caches.note(cache)
    return words


def _iou(a, b) -> float:
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def _dedupe(words: list[tuple]) -> list[tuple]:
    """Drop repeats of the same word read twice in overlapping tiles."""
    words = sorted(words, key=lambda w: -w[5])
    kept: list[tuple] = []
    for w in words:
        if not any(k[4] == w[4] and _iou(k, w) > 0.4 for k in kept
                   if abs(k[0] - w[0]) < 20 and abs(k[1] - w[1]) < 20):
            kept.append(w)
    return kept


def merge_words(pdf_words: list, ocr: list[tuple], keep_both: bool = False) -> list[tuple]:
    """Text-layer words win; OCR fills in where the page has none (scanned regions).

    When the text layer is itself OCR (invisible text over a scan) neither reading
    is trusted over the other: both are kept and the axis fit picks.
    """
    out = [tuple(w[:5]) + (100.0,) for w in pdf_words]
    if keep_both:
        return out + list(ocr)
    # Words within 50 pt of each other (left and top) are in the same cell of
    # a 50 pt grid or in neighboring ones. Every OCR word against every word
    # kept so far was 1.2 billion comparisons on the core set, a twentieth of
    # its time; the words kept are the same.
    cells: dict[tuple, list] = {}
    for p in out:
        cells.setdefault((math.floor(p[0] / 50), math.floor(p[1] / 50)), []).append(p)
    for w in ocr:
        cx, cy = math.floor(w[0] / 50), math.floor(w[1] / 50)
        if not any(_iou(w, p) > 0.2
                   for i in (cx - 1, cx, cx + 1) for j in (cy - 1, cy, cy + 1) for p in cells.get((i, j), ())
                   if abs(p[0] - w[0]) < 50 and abs(p[1] - w[1]) < 50):
            out.append(w)
            cells.setdefault((cx, cy), []).append(w)
    return out


# ---------------------------------------------------------------- land surface

def _paper_colour(img: np.ndarray) -> np.ndarray:
    if img.dtype == np.uint8 and img.ndim == 3 and img.shape[2] == 3:
        sums = channel_sum(img)
        cut = brightness_cut(sums, 90)
        if cut is not None:
            return np.median(img[sums >= cut], axis=0)
    lum = brightness(img)
    bright = img[lum >= np.percentile(lum, 90)]
    return np.median(bright, axis=0)


def _crease(img: np.ndarray, ink: np.ndarray, lc: int, rc: int, dpi: int) -> np.ndarray:
    """The pixels of a fold's shadow across a section: a band of darker paper
    from one end of the drawing to the other, up to 0.3 in thick, with clean
    paper under it. PP 454-J's plate was folded just above its sections; the
    crease was "ink", the widest thing in each frame, and the land surface
    of all four ran along it, 2,500 ft up.

    A shade of the paper is the paper's hue (each channel's share within
    0.02) at 75% of its brightness or more. A row is in the band when such
    pixels, counted as ink, are 70% of the strip between the section's ends
    (columns lc to rc); only those pixels are returned, so a peak or a label
    that crosses the crease stays."""
    out = np.zeros(ink.shape, bool)
    if rc - lc < 10:
        return out
    paper = _paper_colour(img)
    px = img.astype(float)
    total = np.maximum(px.sum(axis=2), 1.0)
    shade = ink & (total >= 0.75 * paper.sum()) & \
        (np.abs(px / total[..., None] - paper / paper.sum()).max(axis=2) <= 0.02)
    n_shade = shade[:, lc:rc].sum(axis=1)
    n_ink = ink[:, lc:rc].sum(axis=1)
    in_band = n_shade >= 0.7 * (rc - lc)
    # A crease fades out over a tenth of an inch or more on each side: rows
    # whose ink is still nearly all shade belong to it.
    fringe = (n_shade >= 0.8 * np.maximum(n_ink, 1)) & (n_ink > 0)
    h = len(in_band)
    thick = int(0.3 * dpi)
    r = 0
    while r < h:
        if not in_band[r]:
            r += 1
            continue
        r1 = r
        while r1 < h and in_band[r1]:
            r1 += 1
        top, end = r, r1
        while top > 0 and r - top < thick and fringe[top - 1]:
            top -= 1
        while end < h and end - r1 < thick and fringe[end]:
            end += 1
        # clean paper under it: the rows after the fringe hold little ink
        if r1 - r <= thick and end < h and n_ink[end:end + max(2, int(0.03 * dpi))].mean() < 0.3 * (rc - lc):
            out[top:end] = shade[top:end]
        r = r1
    return out


def _drawing_ink(img: np.ndarray, dpi: int) -> np.ndarray:
    """What is drawn in a section's frame: every pixel that isn't paper.

    Paper is one color (`_paper_colour`) and ink anything 60 levels (summed
    over the channels) from it, except on an uncolored drawing whose paper
    is uneven. A folded sheet scans darker on one side of the fold and yellow
    along it: against one paper color, OF-90-25's sheet right of its fold
    was ink from top to bottom, a stain along the top of section B's frame
    was ink too, and the section's land surface ran along the top of its
    frame for its last 6 km. There:

    - the paper is estimated in tiles 1.5 in across. A tile whose estimate is
      a tone of aged paper (cream to tan: red over green over blue, 75% to
      105% as bright as the whole drawing's paper) is paper, and any other
      tile takes the whole drawing's;
    - ink is what is darker than the paper in its brightest channel, by 25
      levels. A stain keeps its red; a line, however gray, doesn't.

    Uneven means a tile 20 levels (summed) from the whole drawing's paper, or
    1% of the pixels stained (aged-paper tones, yellower than the paper, that
    the plain rule calls ink). Only on line drawings (under 2% of the pixels
    colored, aged-paper tones aside): on a colored section a tile can lie
    inside one pale fill, which would pass for paper, and fills are ink."""
    whole = _paper_colour(img)
    plain = off_colour(img, whole) > 60
    h, w = img.shape[:2]
    step = max(8, int(1.5 * dpi))

    def aged(c):
        """Cream to tan, at least 75% as bright as the paper (c: (..., 3))."""
        r, g, b = (c[..., ch].astype(float) for ch in range(3))
        return (r >= g - 3) & (g >= b - 3) & (r - g <= 25) & (r + g + b >= 0.75 * whole.sum())

    old = aged(img)
    grey_off = chroma(img)
    if w < 2 * step or ((grey_off > (whole.max() - whole.min()) + 40) & ~old).mean() >= 0.02:
        return plain
    ys = list(range(0, max(1, h - step // 2), step)) + [h]
    xs = list(range(0, w - step // 2, step)) + [w]
    grid = np.empty((len(ys) - 1, len(xs) - 1, 3))
    for i, (r0, r1) in enumerate(zip(ys[:-1], ys[1:])):
        for j, (c0, c1) in enumerate(zip(xs[:-1], xs[1:])):
            c = _paper_colour(img[r0:r1, c0:c1])
            grid[i, j] = c if aged(c) and c.sum() <= 1.05 * whole.sum() else whole
    yellower = (img[..., 0].astype(int) - img[..., 2]) >= (whole[0] - whole[2]) + 20
    stained = (plain & old & yellower).mean() >= 0.01
    if np.abs(grid - whole).sum(axis=2).max() < 20 and not stained:
        return plain
    cy = [(a + b) / 2 for a, b in zip(ys[:-1], ys[1:])]
    cx = [(a + b) / 2 for a, b in zip(xs[:-1], xs[1:])]
    # the tiles' brightest channel, bilinear between their centers
    peak = grid.max(axis=2)
    rows = np.stack([np.interp(np.arange(w), cx, peak[i]) for i in range(len(cy))])   # (tile rows, w)
    if len(cy) > 1:
        f = np.interp(np.arange(h), cy, np.arange(len(cy)))
        lo = np.floor(f).astype(int).clip(0, len(cy) - 2)
        t = (f - lo)[:, None]
        rows = rows[lo] * (1 - t) + rows[lo + 1] * t
    return (rows - channel_max(img)) > 25


def swatch_boxes(page: pymupdf.Page, dpi: int = 150) -> list[tuple]:
    """Legend-swatch-sized boxes on a scanned plate, as (rect in points, fill
    rgb): rectangles standing alone on the paper, outlined or filled.

    A box is a connected patch of anything that isn't paper (its outline, its
    fill, the symbol in it) whose filled-in shape is a rectangle of swatch
    size. Looking for a dark outline round a light inside missed every box
    with a dull fill (half of UGS M-171's legend): olive and gray fills are as
    dark as linework. Boxes that touch each other (a correlation chart, a
    table) are one patch of another shape, and are left out. The fill color
    is the box's middle without the symbol's ink."""
    try:
        img = render(page, dpi)
    except TooLarge as e:
        # PP 478's whole check ended here, 29 minutes in, on a legend it didn't need.
        print(f"  a plate of {e} is too large to render; no legend boxes are looked for on it")
        return []
    ink = off_colour(img, _paper_colour(img)) > 60
    lab, _ = ndimage.label(ink)
    k = 72.0 / dpi
    m = max(2, int(0.03 * dpi))
    out = []
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        if not (0.2 * dpi < w < 0.9 * dpi and 0.1 * dpi < h < 0.6 * dpi and w >= 0.9 * h):
            continue
        if ndimage.binary_fill_holes(lab[sl] == i).sum() < 0.9 * w * h:
            continue
        y0, x0 = sl[0].start, sl[1].start
        inner = img[y0 + m:y0 + h - m, x0 + m:x0 + w - m].reshape(-1, 3)
        lum = inner.mean(axis=1)
        light = lum > np.percentile(lum, 35)
        # (in a swatch of one plain color none is lighter than the rest: it is all of them)
        fill = np.median(inner[light] if light.any() else inner, axis=0) / 255.0
        out.append((pymupdf.Rect(x0 * k, y0 * k, (x0 + w) * k, (y0 + h) * k), tuple(round(float(c), 4) for c in fill)))
    return out


def _vertical_run_max(mask: np.ndarray) -> np.ndarray:
    """Longest run of True in each column."""
    h, w = mask.shape
    best = np.zeros(w, dtype=int)
    run = np.zeros(w, dtype=int)
    for r in range(h):
        run = np.where(mask[r], run + 1, 0)
        best = np.maximum(best, run)
    return best


def _runs(v: np.ndarray) -> list[tuple[int, int]]:
    """The runs of True in a row of them, as (first, past the last)."""
    d = np.flatnonzero(np.diff(np.r_[0, v.astype(np.int8), 0]))
    return [(int(a), int(b)) for a, b in zip(d[::2], d[1::2])]


def _past_end(comp: np.ndarray, end: int, dpi: int) -> int:
    """Where a drawing ends on its right, when `end` was taken for its end line: `end`, or farther out where the rock goes on.

    The tallest run of ink near an end is the line ruled there. Where none is ruled, or it is no taller than the rock, in
    colored rock it is wherever the rock stands highest, and at times a well or a fault: some 150 drawings lost up to 0.4 in
    at an end so (20639 C a fifth of its length, 2027-01-01). Past an end line there is a height scale or nothing. So what
    is just past `end` is held against what is just before it. A tick alone over the ground is a scale, and so are three. Rock in color
    goes on where the rows inked before are inked after, for as long as the columns stay as full. On line drawings the
    ground goes on, as a line that climbs and falls and doesn't jump, for longer than a tick and its figures are wide."""
    def inch(x: float) -> int:
        return int(round(x * dpi))

    cols = np.where(comp.any(axis=0))[0]
    lo, hi = int(cols[0]), int(cols[-1])
    before = comp[:, max(lo, end - inch(0.10)):max(lo, end - inch(0.03))]
    after = comp[:, end + inch(0.02):min(hi + 1, end + inch(0.08))]
    if hi - end <= inch(0.035) or min(before.shape[1], after.shape[1]) < 3:
        return end
    was, now = before.mean(axis=1) > 0.5, after.mean(axis=1) > 0.5
    if not was.any() or not now.any():
        return end
    ground, over = int(was.argmax()), _runs(now)
    above = [run for run in over if run[0] < ground - inch(0.05)]
    if above and (above[0][1] - above[0][0] <= inch(0.04) and (len(over) == 1 or over[1][0] - over[0][1] >= inch(0.04)) or
                  len(above) >= 3 and max(b - a for a, b in above) <= inch(0.06)):
        return end
    near = np.convolve(now, np.ones(2 * inch(0.02) + 1), "same") > 0
    kept = (was & near).sum() / was.sum()
    got = end
    if kept >= 0.5 and was.sum() >= inch(0.12) and max(b - a for a, b in _runs(was)) >= inch(0.08):
        full = comp.sum(axis=0).astype(float)
        k = max(3, inch(0.03) | 1)
        smooth = np.convolve(full, np.ones(k) / k, "same")
        x = end + inch(0.02)
        while x < hi and smooth[x + 1] >= 0.5 * np.median(full[max(lo, x - inch(0.1)):x]):
            x += 1
        return x if x - end > inch(0.05) else end
    y, missed = float(ground), 0
    runs = _vertical_run_max(comp)
    tall = max(0.6 * runs[max(0, end - 2):end + 3].max(), 0.3 * np.ptp(np.where(comp.any(axis=1))[0]), inch(0.15))
    for x in range(end + inch(0.02), hi + 1):
        if x - end > inch(0.1) and runs[x] >= tall:     # a line as tall as the one taken: the one ruled at the end
            return x
        rows = np.where(comp[:, x])[0]
        rows = rows[np.abs(rows - y) <= inch(0.05)]
        if len(rows):
            y, got, missed = 0.5 * y + 0.5 * float(rows[0]), x, 0
        else:
            missed += 1
            if missed > inch(0.04):
                break
    return got if got - end > inch(0.25) else end


def surface_from_pixels(page: pymupdf.Page, frame: pymupdf.Rect, words: list,
                        left_x: float, right_x: float | None, dpi: int = 200) -> dict | None:
    """Top edge of the section drawing, column by column.

    The section is the connected ink component with the widest span, found on
    unmasked ink so labels sitting on the profile line don't cut it in two. Its
    top edge is read with word boxes masked; where the line runs through a label
    the gap is interpolated, lettering joined to the surface is taken off it
    (`_under_lettering`), and narrow upward spikes (fault traces drawn above
    ground, well symbols) are closed off. Section ends are the tall vertical end
    lines when there are any.
    """
    img = render(page, dpi, clip=frame)
    h, w = img.shape[:2]
    s = dpi / 72.0
    ink = _drawing_ink(img, dpi)

    # Keep the strip between the axes (tick labels and ticks sit outside it).
    lc = max(0, int((left_x - frame.x0) * s))
    rc = min(w, int(((right_x if right_x is not None else frame.x1) - frame.x0) * s))
    ink[:, :lc] = False
    ink[:, rc:] = False
    ink &= ~_crease(img, ink, lc, rc, dpi)

    lab, n = ndimage.label(ink, structure=np.ones((3, 3)))
    if n == 0:
        return None
    spans = [(sl[1].stop - sl[1].start if sl else 0) for sl in ndimage.find_objects(lab)]
    # Ink running in across the frame's top edge belongs to whatever is above:
    # a section stacked close above this one (UGS M-171: A's bottom unit became
    # B's "land surface"). Skip it, unless nothing wide is left without it.
    from_above = set(np.unique(lab[0][lab[0] > 0]).tolist())
    rest = [sp if (i + 1) not in from_above else 0 for i, sp in enumerate(spans)]
    if max(rest, default=0) >= 0.3 * (rc - lc):
        spans = rest
    k = int(np.argmax(spans)) + 1
    comp = lab == k
    # A drawing with a break in it is two components or more: OF-90-25's A-A′
    # stops for 0.1 in at a fault and came out 20% short. A piece beside the
    # widest one (not over or under it), at its height on the page, a tenth
    # of the strip wide and a quarter as tall as it, is more of the section.
    objs = ndimage.find_objects(lab)
    main_r, main_c = objs[k - 1]
    pieces = [(main_c.start, main_c.stop)]
    for i, sl in enumerate(objs):
        if sl is None or i + 1 == k or spans[i] < 0.1 * (rc - lc):
            continue
        r, c = sl
        beside = min(c.stop, main_c.stop) - max(c.start, main_c.start) <= 0.1 * (c.stop - c.start)
        level = min(r.stop, main_r.stop) - max(r.start, main_r.start) >= 0.5 * (r.stop - r.start)
        if beside and level and (r.stop - r.start) >= 0.25 * (main_r.stop - main_r.start):
            comp |= lab == i + 1
            pieces.append((c.start, c.stop))
    cols = np.where(comp.any(axis=0))[0]
    if len(cols) < 0.3 * (rc - lc):
        return None

    # Section ends: the tallest vertical line in the first/last 0.4 in of the span.
    runs = _vertical_run_max(comp)
    win = int(0.4 * dpi)
    tall = 0.3 * (comp.any(axis=1).sum())
    c_lo, c_hi = int(cols[0]), int(cols[-1])
    left_end, right_end = c_lo, c_hi
    counts = comp.sum(axis=0)

    def end_line(cols_near: np.ndarray, cols_past: np.ndarray) -> int | None:
        """The end line among the columns nearest an end: the tallest unbroken
        run of ink, or on a faint scan, where the line comes out in pieces
        (OF-90-25: an axis 700 px tall, its longest piece 185), the column
        with that much ink in all and 2.5 times what the columns past it have
        (inside a color fill every column is full, and none stands out)."""
        if not len(cols_near):
            return None
        if runs[cols_near].max() >= tall:
            return int(cols_near[np.argmax(runs[cols_near])])
        most = int(cols_near[np.argmax(counts[cols_near])])
        if len(cols_past) and counts[most] >= tall and \
                counts[most] >= 2.5 * max(1.0, float(np.median(counts[cols_past]))):
            return most
        return None

    lw = np.arange(c_lo, min(c_lo + win, c_hi))
    rw = np.arange(max(c_hi - win, c_lo), c_hi + 1)
    hit = end_line(lw, np.arange(min(c_lo + win, c_hi), min(c_lo + win + dpi, c_hi)))
    if hit is not None:
        left_end = w - 1 - _past_end(comp[:, ::-1], w - 1 - hit, dpi)
    hit = end_line(rw, np.arange(max(c_hi - win - dpi, c_lo), max(c_hi - win, c_lo)))
    if hit is not None:
        right_end = _past_end(comp, hit, dpi)

    boxes = []
    env = comp.copy()
    # A thin straight line across most of the span with paper under it (a box
    # around the section, an elevation grid line in the sky) is not the land
    # surface: UGS M-171's section read as flat at the top of its frame.
    span = max(1, right_end - left_end)
    below = max(2, int(0.03 * dpi))
    cover = env[:, left_end:right_end + 1].mean(axis=1)
    for r in np.where(cover >= 0.7)[0]:
        if r + below < h and cover[r + below] < 0.3:
            env[max(0, r - 1):r + 2, :] = False
    lettered = env.copy()   # grid lines gone, lettering still in
    for wd in words:
        if wd[2] < frame.x0 or wd[0] > frame.x1 or wd[3] < frame.y0 or wd[1] > frame.y1:
            continue
        # Only text-shaped words: OCR reads hatch patterns as "SSS", "SRS",
        # "Sees" (often at confidence 100), boxes too tall or too wide for their
        # letters, and masking those erased GM 202-NW's land surface.
        wh, ww = wd[3] - wd[1], wd[2] - wd[0]
        nch = max(1, len(wd[4]))
        texty = (wh <= 0.2 * 72 and ww / nch <= 1.2 * wh) or (ww <= 0.2 * 72 and wh / nch <= 1.2 * ww)
        if not texty or (len(wd) > 5 and isinstance(wd[5], (int, float)) and wd[5] < 50):
            continue
        c0 = max(0, int((wd[0] - frame.x0) * s) - 2)
        c1 = min(w, int((wd[2] - frame.x0) * s) + 3)
        r0 = max(0, int((wd[1] - frame.y0) * s) - 2)
        r1 = min(h, int((wd[3] - frame.y0) * s) + 3)
        env[r0:r1, c0:c1] = False
        boxes.append((r0, r1, c0, c1))

    span_cols = np.arange(left_end + 2, right_end - 1)
    sub = env[:, span_cols]
    has = sub.any(axis=0)
    top = np.full(len(span_cols), np.nan)
    top[has] = np.argmax(sub[:, has], axis=0)

    # At a break between two pieces of the drawing, each piece's side is a
    # fault or a cut running down from its surface, not ground, and the top
    # edge there runs down it (OF-90-25 A: to the base of the section). From a
    # piece's side, columns are left for the interpolation across the break
    # while the edge still climbs steeper than 56° toward the piece's surface,
    # for up to 0.5 in.
    pieces.sort()
    reach, settle = int(0.5 * dpi), max(4, int(0.1 * dpi))
    for (_, stop_a), (start_b, _) in zip(pieces[:-1], pieces[1:]):
        for edge, step in ((start_b - span_cols[0], 1), (stop_a - 1 - span_cols[0], -1)):
            j, gone = edge, 0
            while 0 <= j < len(top) and gone < reach:
                look = top[j + 1:j + 1 + settle] if step > 0 else top[max(0, j - settle):j]
                look = look[~np.isnan(look)]
                if not np.isnan(top[j]) and (not len(look) or top[j] - look.min() <= 1.5 * settle):
                    break
                j, gone = j + step, gone + 1
            if 0 < gone < reach:
                lo_j, hi_j = (edge, j) if step > 0 else (j + 1, edge + 1)
                top[max(0, lo_j):max(0, hi_j)] = np.nan

    # Where the profile passes through a label, the top edge under the box falls
    # to a lower line; blank those columns and interpolate across.
    margin = int(0.05 * dpi)
    # What the sky can't pass (see _under_lettering): the ink with read labels
    # masked out, except a label lying on or just under the surface line,
    # whose box would open a way through it. A label held above the ground by
    # leaders to two spots has paper under it, and stays masked: with it in,
    # the leaders and the label close the pocket beneath them.
    barrier = env.copy()
    under = max(2, int(0.03 * dpi))
    for r0, r1, c0, c1 in boxes:
        i0, i1 = c0 - span_cols[0], c1 - span_cols[0]
        if i1 <= 0 or i0 >= len(top):
            continue
        nb = [top[j] for j in (i0 - 2, i1 + 1) if 0 <= j < len(top) and not np.isnan(top[j])]
        if nb and any(r0 - margin <= v <= r1 + margin for v in nb):
            top[max(0, i0):min(len(top), i1)] = np.nan
            if r1 < h and env[r1:r1 + under, c0:c1].mean() >= 0.2:
                barrier[r0:r1, c0:c1] = lettered[r0:r1, c0:c1]
    good = ~np.isnan(top)
    if good.sum() < 20:
        return None
    top = np.interp(np.arange(len(top)), np.where(good)[0], top[good])
    top = _under_lettering(top, barrier[:, span_cols], dpi)
    top = _fill_wells(top, sub, int(0.08 * dpi), int(1.5 * dpi))
    top = ndimage.grey_closing(top, size=max(3, int(0.08 * dpi)))

    xs = frame.x0 + (span_cols + 0.5) / s
    ys = frame.y0 + top / s
    return {
        "surface_pt": [[float(x), float(y)] for x, y in zip(xs, ys)],
        "extent_x_pt": [float(frame.x0 + (left_end + 0.5) / s), float(frame.x0 + (right_end + 0.5) / s)],
        "ends": "end_lines" if (left_end, right_end) != (c_lo, c_hi) else "component",
    }


def _under_lettering(top: np.ndarray, ink: np.ndarray, dpi: int) -> np.ndarray:
    """The top edge with lettering that touches the surface taken off it.

    A unit label joined to the land surface by its leader line, or an arrow
    pointing at it, is part of the section's connected ink, so the top edge
    climbs over it (UGS M-171 A: eight bumps of 100-300 ft). Unlike a hill,
    such a thing has sky under it: paper that connects round it to the sky
    above. Where the sky reaches under the edge, the surface is its floor.

    On an uncolored drawing the inside of the section is paper too, and a gap
    in a faint surface line lets the sky in (GM 202-NW: 300 columns dropped
    onto hatch marks). So the sky is followed only down to just below the
    lowest ground within 0.3 in, ink is thickened a pixel to close hairline
    gaps, and a stretch is lowered only if it is narrow and its new floor is
    ink nearly all the way: under lettering the sky stands on the surface
    line, inside a section it runs down to the limit."""
    h = ink.shape[0]
    width, slack, rise = int(0.6 * dpi), int(0.04 * dpi), int(0.03 * dpi)
    solid = ndimage.binary_dilation(ink, structure=np.ones((3, 3), bool))
    rows = np.arange(h)[:, None]
    out = top.copy()
    # Labels crowd together, each hiding the ground level beside the next;
    # every pass uncovers more of it.
    for _pass in range(4):
        limit = np.minimum(h - 1, ndimage.grey_dilation(out, size=max(3, width)) + slack).astype(int)
        lab, _ = ndimage.label(~solid & (rows <= limit[None, :]))
        sky = np.isin(lab, np.unique(lab[0][lab[0] > 0]))
        last = h - 1 - np.argmax(sky[::-1], axis=0)          # lowest sky pixel in each column
        floor = np.where(sky.any(axis=0), last + 2, out)     # the ink under it, less the thickening
        lower = out.copy()
        stretches, _ = ndimage.label(floor - out > rise)
        for sl in ndimage.find_objects(stretches):
            a, b = sl[0].start, sl[0].stop
            if b - a <= width and np.mean(last[a:b] < limit[a:b]) >= 0.9:
                lower[a:b] = floor[a:b]
        if np.array_equal(lower, out):
            break
        out = lower
    return out


def _fill_wells(top: np.ndarray, ink: np.ndarray, jump: int, max_w: int) -> np.ndarray:
    """Interpolate across stretches where the top edge drops abruptly onto a
    lower line and comes back up: the profile line is broken or too light
    there, and the edge fell onto a fault or contact below (GM 202-NW: 1,700
    ft deep for 1.5 km at Cane Creek). A canyon wall is drawn, so a drop with
    ink running down it is kept."""
    t = top.copy()
    n = len(t)

    def drawn(c: int, r0: float, r1: float) -> bool:
        lo, hi = int(min(r0, r1)), int(max(r0, r1))
        cols = ink[lo:hi + 1, max(0, c - 2):min(n, c + 3)]
        return cols.size > 0 and cols.any(axis=1).mean() >= 0.7

    i = 0
    while i < n - 1:
        if t[i + 1] - t[i] > jump and not drawn(i, t[i], t[i + 1]):
            level = t[i]
            for j in range(i + 1, min(n - 1, i + max_w)):
                if t[j + 1] <= level + 0.5 * jump and t[j] - t[j + 1] > 0.6 * jump:
                    if not drawn(j, t[j], t[j + 1]):
                        t[i + 1:j + 1] = np.interp(np.arange(i + 1, j + 1), [i, j + 1], [t[i], t[j + 1]])
                    i = j
                    break
        i += 1
    return t


# ---------------------------------------------------------------- neatline

def _runs_1d(mask: np.ndarray, min_len: int):
    """(index, start, stop) of every True run at least min_len long, per row of `mask`."""
    out = []
    padded = np.pad(mask, ((0, 0), (1, 1)))
    d = np.diff(padded.view(np.int8), axis=1)      # a mask's bytes are 0 and 1: no copy
    for i in range(mask.shape[0]):
        starts = np.where(d[i] == 1)[0]
        stops = np.where(d[i] == -1)[0]
        for a, b in zip(starts, stops):
            if b - a >= min_len:
                out.append((i, a, b))
    return out


def native_dpi(page: pymupdf.Page, cap: int = 300) -> int | None:
    """Resolution of the largest image on the page, in pixels per page inch."""
    info = page.get_image_info()
    if not info:
        return None
    im = max(info, key=lambda i: i["width"] * i["height"])
    w_in = (im["bbox"][2] - im["bbox"][0]) / 72.0
    return min(cap, int(im["width"] / w_in)) if w_in > 0 else None


def dark_segments(page: pymupdf.Page, dpi: int | None = None, min_len_in: float = 1.0):
    """Long straight dark runs as (pos, lo, hi, length) rows in points: (vertical, horizontal).

    Thin printed lines render gray once anti-aliased and pale scans have no true
    black, so "dark" is any unsaturated pixel well below the paper's brightness.
    Scans are read at their native resolution so hairlines survive.
    """
    if dpi is None:
        dpi = max(150, native_dpi(page) or 150)
    # Once per page: every map-face search asks again (8 times on I-2088,
    # 5 s each). Copies, since callers filter the arrays.
    key = (page_key(page), dpi, min_len_in)
    if key not in _DARK_SEGMENTS:
        img = render(page, dpi)
        dark = below_paper(img, 90, 80) & near_grey(img, 70)
        s = dpi / 72.0
        m = int(min_len_in * dpi)
        v = [((c + 0.5) / s, a / s, b / s, (b - a) / s) for c, a, b in _runs_1d(dark.T, m)]
        hz = [((r + 0.5) / s, a / s, b / s, (b - a) / s) for r, a, b in _runs_1d(dark, m)]
        _DARK_SEGMENTS[key] = (np.array(v).reshape(-1, 4), np.array(hz).reshape(-1, 4))
    v, hz = _DARK_SEGMENTS[key]
    return v.copy(), hz.copy()


def _step_pair(profile: np.ndarray, expected_px: float, win: int, tol: float):
    """Indices (i, j) about expected_px apart where ink density steps up, then down."""
    n = len(profile)
    c = np.concatenate([[0.0], np.cumsum(profile)])
    idx = np.arange(win, n - win)
    inside_r = (c[idx + win] - c[idx]) / win
    inside_l = (c[idx] - c[idx - win]) / win
    up = np.full(n, -1.0)
    down = np.full(n, -1.0)
    up[idx] = inside_r - inside_l
    down[idx] = inside_l - inside_r
    lo, hi = int(expected_px * (1 - tol)), int(expected_px * (1 + tol)) + 1
    best = None
    for i in np.argsort(up)[::-1][:200]:
        if up[i] <= 0.05:
            break
        js = np.arange(i + lo, min(n, i + hi))
        if len(js) == 0:
            continue
        j = js[np.argmax(down[js])]
        score = up[i] + down[j]
        if best is None or score > best[0]:
            best = (score, int(i), int(j))
    return best


def content_face(page: pymupdf.Page, expected_pt: tuple[float, float], dpi: int = 50,
                 tol: float = 0.03) -> dict | None:
    """Map-face rectangle where dense map content starts and stops.

    For scans whose map image is simply cropped at the quadrangle boundary, with
    no neatline drawn. Gives a rectangle, so the polyconic trapezoid's 0.03 in
    is not modeled; the DEM check absorbs that.
    """
    img = render(page, dpi)
    ink = off_colour(img, _paper_colour(img)) > 60
    s = dpi / 72.0
    win = max(3, int(0.25 * dpi))
    ex, ey = expected_pt[0] * s, expected_pt[1] * s
    ys = _step_pair(ink.mean(axis=1), ey, win, tol)
    if not ys:
        return None
    xs = _step_pair(ink[ys[1]:ys[2]].mean(axis=0), ex, win, tol)
    if not xs:
        return None
    ys = _step_pair(ink[:, xs[1]:xs[2]].mean(axis=1), ey, win, tol) or ys
    x0, x1 = xs[1] / s, xs[2] / s
    y0, y1 = ys[1] / s, ys[2] / s
    return {"method": "content_edges", "source": "pixels", "score": float(xs[0] + ys[0]),
            "corners_pt": {"tl": [x0, y0], "tr": [x1, y0], "br": [x1, y1], "bl": [x0, y1]}}


# ---------------------------------------------------------------- trace on the map face

def _darkness_between(dark: np.ndarray, starts: list, ends: list, n: int = 160) -> np.ndarray:
    """The share of dark pixels along the straight line from each start to
    each end, sampled at n points: one row a start, one column an end. A
    start's lines to every end are sampled together; one line a call was 8
    million calls on the core set, a twentieth of its time, for the same
    numbers."""
    t = np.linspace(0.0, 1.0, n)
    ends = np.array(ends, dtype=float)
    out = np.empty((len(starts), len(ends)))
    for i, p0 in enumerate(starts):
        xs = np.clip((p0[0] + t[None, :] * (ends[:, 0] - p0[0])[:, None]).astype(int), 0, dark.shape[1] - 1)
        ys = np.clip((p0[1] + t[None, :] * (ends[:, 1] - p0[1])[:, None]).astype(int), 0, dark.shape[0] - 1)
        out[i] = dark[ys, xs].mean(axis=1)
    return out


def trace_from_pixels(page: pymupdf.Page, a_xy, b_xy, dpi: int = 100,
                      radius_in: float = 0.7, min_dark: float = 0.6):
    """Straight dark line with one end near each label; returns ([p0, p1], score) in points.

    Searches endpoint positions on a grid around both labels, refines the best,
    then walks each end outward while the line continues.
    """
    img = render(page, dpi)
    dark = kept(img, "dark, grown", lambda: ndimage.binary_dilation(channel_max(img) < 120, iterations=1))
    s = dpi / 72.0
    A = np.array(a_xy) * s
    B = np.array(b_xy) * s

    def grid(c, r, step):
        o = np.arange(-r, r + 1e-9, step)
        return [c + np.array([dx, dy]) for dx in o for dy in o]

    def darkest(ps, qs):
        """(share dark, start, end) of the darkest line: the first of them, starts in order and then ends."""
        sc = _darkness_between(dark, ps, qs)
        i, j = np.unravel_index(int(np.argmax(sc)), sc.shape)
        return float(sc[i, j]), ps[i], qs[j]

    best = darkest(grid(A, radius_in * dpi, 0.1 * dpi), grid(B, radius_in * dpi, 0.1 * dpi))
    if not best[0] > 0.0:
        best = (0.0, A, B)
    _, p, q = best
    for step, r in ((0.02 * dpi, 0.1 * dpi), (0.005 * dpi, 0.02 * dpi)):
        best = darkest(grid(p, r, step), grid(q, r, step))
        _, p, q = best
    if best[0] < min_dark:
        return None, best[0]

    u = (q - p) / np.linalg.norm(q - p)
    def walk(start, direction):
        pos = start.copy()
        miss = 0
        for _ in range(int(0.5 * dpi)):
            nxt = pos + direction
            xi, yi = int(nxt[0]), int(nxt[1])
            if not (0 <= xi < dark.shape[1] and 0 <= yi < dark.shape[0]):
                break
            miss = 0 if dark[yi, xi] else miss + 1
            if miss > 2:
                break
            pos = nxt
        return pos - direction * miss
    p = walk(p, -u)
    q = walk(q, u)
    return [[float(p[0] / s), float(p[1] / s)], [float(q[0] / s), float(q[1] / s)]], best[0]


def colour_ends_below(page: pymupdf.Page, surface: list, most_in: float = 8.0, dpi: int = 100) -> float | None:
    """Where the color under a drawing's land surface ends: the page height
    the deepest of its columns reach without a gap, from the surface down (a
    gap is the paper between it and the drawing below); None where fewer than
    half of them are colored there."""
    xs, ys = np.array(surface, float).T
    clip = pymupdf.Rect(xs.min(), ys.min(), xs.max(), ys.max() + most_in * 72.0) & page.rect
    if clip.height < 2 or clip.width < 20:
        return None
    s = dpi / 72.0
    img = render(page, dpi, clip=clip).astype(np.float32)
    lum, chroma = img.mean(axis=2), img.max(axis=2) - img.min(axis=2)
    light = lum >= np.percentile(lum, 90)       # the paper, or the lightest color where there is none
    ink = (lum < np.median(lum[light]) - 20) | (chroma > np.median(chroma[light]) + 20)
    gap = max(2, round(0.04 * dpi))
    h, w = ink.shape
    top = np.clip((np.interp(np.arange(w) / s + clip.x0, xs, ys) - clip.y0) * s + gap, 0, h - 1).astype(int)
    ink |= np.arange(h)[:, None] <= top[None, :]
    ink = ndimage.binary_closing(np.pad(ink, ((gap, gap), (0, 0)), mode="edge"), np.ones((gap + 1, 1), bool))[gap:-gap]
    end = np.where(ink.all(axis=0), h, np.argmin(ink, axis=0))
    if (end - top > 2 * gap).mean() < 0.5:
        return None
    return float(clip.y0 + np.percentile(end, 98) / s)


DEEPER_DPI = 150
DEEPER_MOST_IN = 6.0        # as far under the lowest tick read as a drawing is followed
DEEPER_LEAST_IN = 0.07      # color that goes on less is a scan's lean
DEEPER_SIDE_IN = 0.15       # ... and a frame's side line that does is a tick or a caption's stroke
DEEPER_SHARE = 0.06         # this much of the width in one color on both sides of the cut, or no rock was cut
DEEPER_TINT = 6.5           # as far apart in Lab, and two colors are not one paper
DEEPER_FILM = 62            # a sheet darker than this (L in Lab) was copied from film, and its shades aren't the rock's
DEEPER_BESIDE_IN = 0.6      # paper is looked for this far beside the drawing
DEEPER_FLOOR = 0.4          # this much of the width on a dark line, and it is the frame's bottom
DEEPER_STROKES = 2          # or as many contacts and faults drawn across the cut


def _side_line_ends(dark: np.ndarray, x: int, cut: int, inch) -> int:
    """How many rows a line down the drawing's side, near column `x`, goes on
    under the row `cut`; 0 where there is none that comes down to it."""
    h, w = dark.shape
    best = 0
    for c in range(max(1, x - inch(0.2)), min(w - 2, x + inch(0.2))):
        on = dark[:, c - 1:c + 2].any(axis=1)
        up, miss = cut, 0
        while up > 0 and miss <= 3:
            miss = 0 if on[up] else miss + 1
            up -= 1
        if cut - up < inch(0.25):
            continue
        down, miss = cut, 0
        while down < h - 1 and miss <= 4:
            miss = 0 if on[down] else miss + 1
            down += 1
        best = max(best, down - miss - cut)
    return best


def _edges(lab: np.ndarray, end: np.ndarray, inch) -> np.ndarray:
    """The row in each column where the color above `end` turns into the one
    under it, halfway: a tint is still told from paper some way into the blur
    at its edge. NaN where the two are one color, or the picture ends."""
    out = np.full(len(end), np.nan)
    for c, e in enumerate(end):
        above, under = lab[max(0, e - inch(0.2)):max(0, e - inch(0.08)), c], lab[e + inch(0.04):e + inch(0.1), c]
        if len(above) < 3 or len(under) < 3:
            continue
        above, under = np.median(above, axis=0), np.median(under, axis=0)
        if np.linalg.norm(above - under) <= DEEPER_TINT:
            continue
        first = max(0, e - inch(0.14))
        near = lab[first:e + inch(0.04), c]
        turned = np.linalg.norm(near - under, axis=1) < np.linalg.norm(near - above, axis=1)
        out[c] = first + (int(np.argmax(turned)) if turned.any() else len(near))
    return out


BARE_DPI = 100
BARE_IN = 0.25          # a strip of paper this high, right across a drawing and its side lines, and the drawing has ended
BARE_INK = 45           # this much darker than the paper is ink or a tint
BARE_BESIDE_IN = 0.08   # taken this far past the drawing's two ends, for its side lines


def bare_strip(page: pymupdf.Page, extent: tuple, top: float, bottom: float) -> float | None:
    """Where the first strip of bare paper begins between two heights of a
    page, over the whole width of a drawing with its side lines, or None. A
    drawing's own rock can be bare for as much (one in line, deep down), but
    its two sides are ruled down to its base."""
    s = BARE_DPI / 72.0
    clip = pymupdf.Rect(extent[0] - BARE_BESIDE_IN * 72, top, extent[1] + BARE_BESIDE_IN * 72, bottom) & page.rect
    if clip.is_empty or clip.height < BARE_IN * 72:
        return None
    lum = render(page, BARE_DPI, clip=clip).min(axis=2).astype(np.float32)
    bare = (lum < np.percentile(lum, 90) - BARE_INK).mean(axis=1) < 0.002
    run = 0
    for i, b in enumerate(bare):
        run = run + 1 if b else 0
        if run >= BARE_IN * BARE_DPI:
            return float(clip.y0 + (i + 1 - run) / s)
    return None


def drawn_below(page: pymupdf.Page, surface: list, extent: tuple, base: float, limit: float | None = None) -> dict | None:
    """Where a drawing ends that goes on under `base`, the lowest tick read on
    its scale: {"y": page height, "by": "color" or "frame"}, or None where it
    ends there. A scale's lowest ticks go unread (SEA LEVEL is in words, and
    under it the numbers count up again), and many drawings run on past the
    last one. `limit` is where the next drawing down begins.

    Two things say so. The rock's own color is on both sides of the cut, over
    a good part of the width, and not the paper's beside the drawing, down to
    where it stops: a caption or the next drawing under the base has other
    colors, or paper between. Or the frame's side lines go on, to a line
    along the bottom or with contacts and faults drawn across the cut, which
    is all there is on a drawing in black and white."""
    s = DEEPER_DPI / 72.0

    def inch(v):
        return int(round(v * DEEPER_DPI))
    xs, ys = np.array(sorted(map(tuple, surface)), float).T
    x0, x1 = extent
    low = min(base + DEEPER_MOST_IN * 72.0, limit if limit is not None else math.inf)
    clip = pymupdf.Rect(x0 - DEEPER_BESIDE_IN * 72, ys.min() - 30, x1 + DEEPER_BESIDE_IN * 72, low) & page.rect
    if clip.width < 40 or clip.y1 < base + 0.12 * 72:
        return None
    img = render(page, DEEPER_DPI, clip=clip)
    h, w = img.shape[:2]
    cut = min(h - 1, int((base - clip.y0) * s))
    left, right = int((x0 - clip.x0) * s), int((x1 - clip.x0) * s)
    top = (np.interp(np.arange(w) / s + clip.x0, xs, ys) - clip.y0) * s
    inner = np.zeros(w, bool)
    inner[left + inch(0.05):right - inch(0.05)] = True
    if cut + inch(0.12) >= h or cut < inch(0.1) or inner.sum() < inch(0.5):
        return None

    # the tints, with strokes and small type taken out
    clean = cv2.morphologyEx(img, cv2.MORPH_CLOSE, np.ones((inch(0.05), inch(0.05)), np.uint8))
    lab = cv2.GaussianBlur(cv2.cvtColor(clean.astype(np.float32) / 255.0, cv2.COLOR_RGB2LAB), (0, 0), 3)
    rows = np.arange(h)[:, None]
    sky = (rows < top - inch(0.06)) & (rows > top - inch(0.3)) & inner
    color = None
    if sky.sum() >= 300 and np.median(lab[sky][:, 0]) >= DEEPER_FILM:
        tint = np.linalg.norm(lab - np.median(lab[sky], axis=0), axis=-1) > DEEPER_TINT
        over, under = slice(max(0, cut - inch(0.1)), cut - inch(0.03)), slice(cut + inch(0.03), cut + inch(0.1))
        deep = cut - top > inch(0.06)
        alike = np.linalg.norm(lab[over].mean(axis=0) - lab[under].mean(axis=0), axis=-1) < 12
        goes_on = inner & (tint[under].mean(axis=0) > 0.8)
        # nor is it the paper beside the drawing: on a stained sheet, or one laid on another, that is not the paper above it
        at_cut = slice(over.start, under.stop)
        for a, b in ((0, left - inch(0.12)), (right + inch(0.12), w)):
            if b - a >= inch(0.12):
                beside = np.median(lab[at_cut, a:b].reshape(-1, 3), axis=0)
                goes_on &= np.linalg.norm(lab[at_cut].mean(axis=0) - beside, axis=-1) > DEEPER_TINT
        through = goes_on & deep & alike & (tint[over].mean(axis=0) > 0.8)
        if deep[inner].mean() < 0.5:        # the lowest tick read is at the land surface, or over it
            through |= goes_on & ~deep & (top < cut + inch(0.5))
        through = ndimage.binary_opening(through, np.ones(inch(0.12), bool))
        if through.sum() >= DEEPER_SHARE * inner.sum():
            gap = inch(0.04)
            t = np.pad(tint[cut:, through].astype(np.uint8), ((gap, gap), (0, 0)), mode="edge")
            t = cv2.morphologyEx(t, cv2.MORPH_CLOSE, np.ones((gap, 1), np.uint8))[gap:-gap].astype(bool)
            end = np.where(t.all(axis=0), len(t), np.argmin(t, axis=0))
            if (end >= len(t) - 1).mean() <= 0.3:       # else it is the sheet's own color
                ends = _edges(lab[:, through], cut + end, inch)
                if np.isfinite(ends).mean() >= 0.5:     # else the color only fades: a stain, or the light it was scanned in
                    color = int(np.nanpercentile(ends, 95)) - cut

    dark = cv2.morphologyEx(cv2.cvtColor(img, cv2.COLOR_RGB2GRAY), cv2.MORPH_BLACKHAT, np.ones((inch(0.06), inch(0.06)), np.uint8)) > 22
    sides = [_side_line_ends(dark, x, cut, inch) for x in (left, right)]
    long = [v for v in sides if v >= inch(DEEPER_SIDE_IN)]
    frame, floor = None, 0.0
    if long and cut + min(long) < h - inch(0.1):
        side = min(long)
        flat = cv2.morphologyEx(dark[:, left + inch(0.1):right - inch(0.1)].astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 9), np.uint8))
        floor = float(flat[max(0, cut + side - inch(0.05)):cut + side + inch(0.05)].mean(axis=1).max())
        band = dark[cut - inch(0.07):cut + inch(0.07), left + inch(0.12):right - inch(0.12)].astype(np.uint8)
        band = cv2.dilate(band & ~cv2.morphologyEx(band, cv2.MORPH_OPEN, np.ones((1, inch(0.12)), np.uint8)), np.ones((1, 3), np.uint8))
        _, parts = cv2.connectedComponents(band)
        strokes = len((set(np.unique(parts[0])) & set(np.unique(parts[-1]))) - {0})
        if floor >= DEEPER_FLOOR or strokes >= DEEPER_STROKES:
            frame = side
    if color is not None and color >= inch(DEEPER_LEAST_IN):
        if frame is not None and frame > color and floor >= DEEPER_FLOOR:
            color = frame
        return {"y": float(base + color / s), "by": "color"}
    return {"y": float(base + frame / s), "by": "frame"} if frame is not None else None


EDGE_COST = 0.4         # what lying between two colors costs a line against lying off ink
LINE_ON_INK = 0.6       # this much of the way on a thin line, or no line was followed


ACROSS_DPI = 150
ACROSS_STEEP = 4            # rows a line may climb from one column to the next
ACROSS_BEND = 0.06          # what a row climbed costs, against a column off the ink
ACROSS_SKY_IN = 0.25        # the land surface has blank paper this far above it ...
ACROSS_SKY = 0.8            # ... and what a column with none costs a line looked for by that


def lines_across(page: pymupdf.Page, rect: pymupdf.Rect, plain: int = 4, under_sky: int = 3) -> list[tuple]:
    """The lines drawn right across a drawing, from the left side of `rect` to
    the right: (x, y in page points, share of the way on ink), one after
    another, each kept off those before it. `plain` of them are the ways
    across that lie most on dark line and climb least; `under_sky` of them are
    the same with blank paper above counted for them, as a land surface has
    and a contact, a base line or a horizon has not."""
    z = ACROSS_DPI / 72.0
    img = render(page, ACROSS_DPI, clip=rect).astype(np.float32)
    h, w = img.shape[:2]
    if h < 20 or w < 100:
        return []
    lum = img.mean(axis=2)
    # darker than the paper or the color round it (lines up to a tenth of an inch wide)
    dark = np.clip((ndimage.grey_closing(lum, size=(11, 11)) - lum) / 60.0, 0, 1)
    off = 1 - np.maximum(dark, np.roll(dark, 1, axis=0))
    paper = np.median(img[:max(4, h // 12)].reshape(-1, 3), axis=0)
    drawn = np.clip(np.abs(img - paper).max(axis=2) / 50.0, 0, 1)
    so_far = np.vstack([np.zeros((1, w), np.float32), np.cumsum(drawn, axis=0)])
    n = int(ACROSS_SKY_IN * ACROSS_DPI)
    under = np.maximum(np.arange(h) - 3, 0)
    above = (so_far[under] - so_far[np.maximum(under - n, 0)]) / n
    out = []
    for first, count in ((off, plain), (off + ACROSS_SKY * above, under_sky)):
        cost = first.astype(np.float32)
        for _ in range(count):
            total, came = cost[:, 0].copy(), np.zeros((w, h), np.int8)
            for x in range(1, w):
                best, arg = total.copy(), np.zeros(h, np.int8)
                for k in range(1, ACROSS_STEEP + 1):
                    for way in (k, -k):
                        q = np.full(h, np.inf, np.float32)
                        if way > 0:
                            q[k:] = total[:-k]
                        else:
                            q[:-k] = total[k:]
                        q += ACROSS_BEND * k
                        better = q < best
                        best[better], arg[better] = q[better], way
                total, came[x] = best + cost[:, x], arg
            rows = np.zeros(w, int)
            y = int(np.argmin(total))
            for x in range(w - 1, -1, -1):
                rows[x] = y
                y -= int(came[x, y])
            cols = np.arange(w)
            out.append((rect.x0 + (cols + 0.5) / z, rect.y0 + (rows + 0.5) / z, float(1 - off[rows, cols].mean())))
            for d in range(-5, 6):      # the next keeps off it
                at = np.clip(rows + d, 0, h - 1)
                cost[at, cols] = np.maximum(cost[at, cols], 1.6)
    return out


LEVEL_DPI = 150
LEVEL_LEAN = 0.026            # rise over run, the most a drawing's level lines are looked for at


def level_line(page: pymupdf.Page, rect: pymupdf.Rect) -> tuple[float, float, float] | None:
    """The straight line ruled right across a drawing nearest level, as a base
    line, sea level or a height line is: (its y at the left side of `rect`, at
    the right, the share of the way on ink), or None. How far it is off level
    is how far askew the drawing lies on its sheet."""
    z = LEVEL_DPI / 72.0
    rect = rect & page.rect
    lum = render(page, LEVEL_DPI, clip=rect).mean(axis=2, dtype=np.float32)
    h, w = lum.shape
    if h < 12 or w < 150:
        return None
    # darker than what is just above and below: a rule, and not the edge of a tint
    up, down = np.roll(lum, 4, axis=0), np.roll(lum, -4, axis=0)
    dark = (np.minimum(up, down) - np.minimum(np.minimum(lum, np.roll(lum, 1, axis=0)), np.roll(lum, -1, axis=0))) > 28
    dark[:4], dark[-4:] = False, False
    most = int(LEVEL_LEAN * w) + 1
    cols = np.linspace(2, w - 3, min(w - 4, 700)).astype(int)
    on = dark[:, cols]
    best = None
    rows = np.arange(h)[:, None]
    for rise in range(-most, most + 1):
        at = rows + np.round(rise * (cols / (w - 1.0))).astype(int)[None, :]
        ok = (at >= 0) & (at < h)
        share = np.where(ok, on[np.clip(at, 0, h - 1), np.arange(len(cols))[None, :]], False).mean(axis=1)
        k = int(share.argmax())
        if best is None or share[k] > best[0] + 1e-9:
            best = (float(share[k]), k, rise)
    share, y, rise = best
    return rect.y0 + (y + 0.5) / z, rect.y0 + (y + rise + 0.5) / z, share


def lettered_line(page: pymupdf.Page, frame: pymupdf.Rect, boxes: list, x0: float, x1: float, top_pt: list,
                  dpi: int = 200) -> tuple[np.ndarray, np.ndarray, float] | None:
    """The thin line across a drawing that a word is printed on, from `x0` to
    `x1`: (x, y in page points, the share of the way on ink), or None.

    The way across that lies most on thin dark line, bending as little as it
    can, passes each of `boxes` (the word's places) within a letter's height
    and a half, and stays in the drawing: under `top_pt`, its top edge. Contacts cross the line, darker than it, and have
    another color on each side, which it has not. (The
    land surface of drawings colored above the ground, lettered SURFACE:
    three Vermont maps' seven at r 0.96 to 0.999, whose top of color had
    0.25 to 0.59.)"""
    s = dpi / 72.0
    clip = pymupdf.Rect(x0, frame.y0, x1, frame.y1) & page.rect
    img = render(page, dpi, clip=clip).astype(np.float32)
    lum = img.mean(axis=2)
    h, w = lum.shape
    if h < 20 or w < 100:
        return None
    # darker than what is just above and below: on dark colors too
    dark = np.clip((ndimage.median_filter(lum, size=(int(0.075 * dpi) | 1, 3)) - lum) / 22.0, 0, 1)
    # along a tenth of an inch at every slope the ground can have
    half = max(1, int(0.06 * dpi))
    along = np.zeros_like(dark)
    for slope in np.linspace(-1.0, 1.0, 21):
        run = np.zeros_like(dark)
        for t in range(-half, half + 1):
            run += np.roll(np.roll(dark, -t, axis=1), -int(round(slope * t)), axis=0)
        along = np.maximum(along, run / (2 * half + 1))
    # a contact has another color under it than over it; the line has one rock on both sides
    off = max(2, int(0.035 * dpi))
    even = ndimage.uniform_filter(img, size=(3, int(0.05 * dpi) | 1, 1))
    other = np.abs(np.roll(even, off, axis=0) - np.roll(even, -off, axis=0)).mean(axis=2)
    cost = 1 - along + EDGE_COST * np.clip(other / 25.0, 0, 1)
    lo, hi = np.zeros(w, int), np.full(w, h)
    worded = np.zeros(w, bool)
    for bx in boxes:
        c0, c1 = max(0, int((bx[0] - clip.x0) * s) - 3), min(w, int((bx[2] - clip.x0) * s) + 3)
        tall = (bx[3] - bx[1]) * s
        if c1 - c0 < 3:
            continue
        lo[c0:c1] = max(0, int((bx[1] - clip.y0) * s - 1.6 * tall))
        hi[c0:c1] = min(h, int((bx[3] - clip.y0) * s + 1.6 * tall))
        worded[c0:c1] = True
        cost[:, c0:c1] = np.minimum(cost[:, c0:c1], 0.6)       # the letters hide the line
    if not worded.any():
        return None
    top = np.array(top_pt, float)
    edge = np.interp(clip.x0 + (np.arange(w) + 0.5) / s, top[:, 0], top[:, 1])
    lo = np.maximum(lo, np.clip((edge - clip.y0) * s - 4, 0, h - 10).astype(int))
    hi = np.maximum(hi, lo + 5)
    steps = range(-2, 3)
    far = np.float32(1e6)
    total, came = cost[:, 0].copy(), np.zeros((w, h), np.int8)
    total[:lo[0]], total[hi[0]:] = far, far
    for x in range(1, w):
        best, arg = np.full(h, far, np.float32), np.zeros(h, np.int8)
        for k in steps:
            q = np.full(h, far, np.float32)
            if k >= 0:
                q[k:] = total[:h - k]
            else:
                q[:k] = total[-k:]
            q += 0.18 * abs(k)
            better = q < best
            best[better], arg[better] = q[better], k
        total = best + cost[:, x]
        total[:lo[x]], total[hi[x]:] = far, far
        came[x] = arg
    y = int(np.argmin(total))
    if total[y] >= far:
        return None
    ys = np.zeros(w, int)
    for x in range(w - 1, -1, -1):
        ys[x] = y
        y -= int(came[x][y])
    on = float((along[ys, np.arange(w)][~worded] > 0.5).mean()) if (~worded).any() else 0.0
    return (clip.x0 + (np.arange(w) + 0.5) / s, clip.y0 + (ndimage.uniform_filter1d(ys.astype(float), 5) + 0.5) / s, on)
