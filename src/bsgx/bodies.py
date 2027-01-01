"""The bodies of rock on a section, as a vision model traces and names them.

A section is drawn to be read by eye. Its units are told apart by tint and by
pattern, and the marks inside a rock are what it looks like and not its edges:
the folds of a schist, the dashes of a granite, the dots of a sandstone.
Regions made from the drawn lines or the colors (regions.py) come apart along
them (Folio 126 S2: 39 pieces where Blake drew seven bodies, 2026-12-24). A
vision model shown the drawing and told what the marks are outlines the bodies
as a person does. VECTORIZING.md, "The vision model traces the bodies", has the
measurements: on the benchmark's patterned drawings 0.88 recovered against
0.60, on its line drawings 0.90 against 0.69.

Two questions are asked, one or the other of a section:

- `trace`, of a scan, a line drawing or a folio strip: the outline of each body
  and the unit it is.
- `name_areas`, of a section drawn with a plate's own vector fills, whose
  shapes are exact: which unit each of its polygons, outlined and numbered, is.

A section too long for one picture is shown in several that overlap, each under
a small view of the whole. The ruler along a picture reads the picture's own
pixels: with one that began at the drawing, some answers came in its scale and
some in the picture's, and whole pictures' bodies were moved by the margin.
"""

import contextlib
import hashlib
import os
import re

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

from . import vision
from .units import keyboard, read_symbol, typed_symbol, unit_shaped

ON = os.environ.get("BSGX_BODIES") != "off"
DPI = 200
LEFT, TOP = 34, 24           # the ruler's margins, px
OVERLAP = 200                # px two pictures of one section share
ABOVE, BELOW = 0.3, 0.25     # inches of the page shown over the section's top, and under its base, where symbols stand too
DEEP = 1000                  # px: a drawing deeper than this is shown smaller
OVERVIEW = 110               # px: the most the small view of the whole section takes
NEAR_IN = 0.05               # rock this near a traced body and in none is that body's
SAME = 0.6                   # share of the strip two pictures share that makes two bodies in it one
SNAP_IN = 0.2                # how far a traced edge is moved to the edge of a tint ...
SNAP_PRICE, SNAP_CLEAR = 0.3, 4.0    # ... for each pixel it is moved, and how much nearer the other side's tint must be (CIELAB ΔE)
SNAP_UNLIKE = 8.0            # two bodies' tints nearer than this are one tint (black and white, or a tint's shades): left as traced
SETTLE_IN = 0.35             # how far from a body a place can be given to it for its tint (`_settled`) ...
SETTLE_PRICE, SETTLE_FREE = 0.06, 6  # ... for each pixel beyond the first of these (CIELAB ΔE)
SETTLE_PX = 2.0              # the tint of a place is told over this much about it
SETTLE_STAY = 2.0            # the other body's tint must be this much nearer
SETTLE_UNLIKE = 6.0          # two bodies' tints nearer than this are one tint
SETTLE_BLANK = 8.0           # a place this near the sheet's color, by one with nothing printed on it, is blank too
SETTLE_STRIP_IN = 0.2        # no more than this much blank sheet under a drawing is a body drawn too low
SETTLE_THIN_PX = 6.0         # a bed no deeper than this from edge to middle has no tint of its own to go by, and stays as it was
SETTLE_TURNS = 3             # a body's own tint is read again after each
SETTLE_CRUMB_IN2 = 0.004     # less than this cut off from its body goes to what lies about it
SETTLE_RAGGED = 0.02         # a drawing whose edges come out this much more ragged (`_ragged`) keeps those it had
BARE = 4.0                   # the picture blurred (3 px) this near the sheet's color (CIELAB ΔE) has nothing printed on it, no tint and no pattern,
BARE_IN = 0.1                # ... where so much of it on a side has none (a pattern's marks stand closer);
BARE_LINE_IN = 0.09          # a line drawn across it, blurred, is no wider than this;
PRINTED, BARE_BODY = 8.0, 0.6        # only from a body that is this far from the sheet's color on all but this much of it (a line drawing on a
                             # dirty scan, a tint hardly off the sheet and a granite's few ticks are at 4 to 6: OF-89-309 A, Bulletin 1072-O A,
                             # Bulletin 1121-E B); one with no name of its own goes whole, where more than this of it is bare
FILLED = 0.6                 # and only in a drawing with this share of its rock in bodies so printed, and not bare (a line drawing is all bare)
BARE_WIDE_IN = 0.5           # what is narrower is left: a stain, or the gap in a pattern
SURE_LABEL = 0.5             # a traced body's name is taken from this sure where it goes by a printed symbol (right
SURE_LOOK = 0.8              # on 93% of the area and more), from this where by its look or place (92%; under it, half)
LOOK_AND_TINT = 0.4          # ... or from this, where the body's tint is also nearest that of rock with that symbol:
TINT_NEAR, TINT_CLEAR = 8.0, 3.0     # CIELAB ΔE it may be from it, and by how much every other unit's must be further
SURE_AREA = 0.85             # a numbered area's name is taken over ours from this
LEAST_SHARE = 0.004          # of the section: smaller areas are not numbered
TIMEOUT_S = 900              # a picture of thirty bodies is a long answer
TRACE_EFFORT = "medium"      # a drawing is traced at this (as right as at high, for a third less: VECTORIZING.md, 2026-12-25), but for
                             # the 1,511 sections traced at high before that, whose replies are kept and are looked for first

MARKS = (
    "The lines inside a rock are the pattern it is drawn with and not contacts: wavy or folded lines are the grain of a schist or gneiss; short scattered dashes or "
    "specks a granite or other intrusive rock; dots a sandstone, broken level dashes a shale, bricks a limestone or a lava. Such marks repeat across a body and never "
    "bound it.")

TRACE = (
    "The picture shows {part} geologic cross section, with the picture's own pixels ruled along its top (x) and its left side (y, downward, 0 at the picture's top edge)."
    "{whole}{swatches} Trace its bodies of rock as a geologist would.\n" + MARKS + " A contact is where the pattern or the tint is different on its two sides, or a drawn line "
    "that parts two units with symbols of their own. A body goes on under its pattern, its own symbols and its folds, and ends at a contact, a fault that brings another unit "
    "against it, the land surface, the foot of the drawing, or where the drawing itself stops: paper beyond the last contacts and symbols is no rock. Leave out no rock: a body "
    "that has no symbol here is traced too, also where it is plain paper between drawn lines.\n{legend}"
    "Reply with only a JSON array, one object for each body, the large ones first and thin beds, dikes and surface deposits that lie on or in them after: "
    "{{\"unit\": its symbol as printed on it, over it or at a leader line that ends in it, or of the unit it has the look of (a name where the drawing gives names and no symbols), "
    "or null where it cannot be told, \"how\": \"label\", \"pattern\" or \"order\", \"outline\": [[x, y], ...] around the body in the picture's pixels, 4 to 30 points, following its "
    "contacts closely, \"sure\": 0 to 1}}. The bodies together should cover all the rock drawn.")

WHOLE = (" At its very top is a small view of the whole section, with a box around the part shown under it: read symbols and the run of the beds there, and trace only the part "
         "below.")

AREAS = (
    "The picture shows part of a geologic cross section twice: {first} as printed, {second} the same with the outlines (magenta) of areas a "
    "computer program traced, each with a number at one point inside it.{swatches} Say which map unit each numbered area is.\n"
    "Go by what is printed: a symbol printed inside the area; a symbol outside it whose leader line ends in it, or that stands right above it at the "
    "land surface; the same color and pattern as an area that has a symbol; the order of the layers, across a fault or along a contact. A symbol "
    "belongs to the area its leader line ends in, not to the one it stands on. The outlines are the program's and can be wrong: an area can take in "
    "several units, be only a piece of one, or be no rock at all (blank paper, air over the ground, water, a margin).\n"
    "{legend}"
    "Numbers in this picture: {numbers}.\n"
    "Reply with only a JSON array with one object for each number: {{\"n\": the number, \"unit\": the symbol of the unit that fills most of the area, "
    "exactly as printed (its name where the drawing gives names and no symbols), or null, \"also\": [symbols of other units that fill more than a "
    "tenth of the area], \"kind\": \"rock\", \"not_rock\" or \"unknown\" (rock, but which unit cannot be told), \"how\": \"inside\", \"leader\", "
    "\"above\", \"like\" (looks like an area with a symbol), \"order\" or \"legend\" (its color or pattern in the legend only), \"sure\": 0 to 1}}.")


def available() -> bool:
    return ON and vision.available()


# ---------------------------------------------------------------- pictures

def _font(size: int):
    """A font every machine draws alike (Pillow's own), so that a picture and
    the reply kept for it are the same everywhere."""
    return ImageFont.load_default(size=size)


def _legend(legend: list[dict]) -> tuple[list[tuple[str, tuple]], str]:
    """The legend for a question: its colored boxes (symbol, rgb), and its list in words."""
    units = [e for e in legend if e.get("symbol") or e.get("name")]
    boxes = [(e.get("symbol") or "?", tuple(int(v * 255) for v in e["fill"])) for e in units
             if e.get("fill") and all(v is not None and v == v for v in e["fill"])]
    if not units:
        return [], ""
    words = "; ".join(f"{e.get('symbol') or '?'} {(e.get('name') or '').strip()[:60]}".strip() for e in units)
    words = words.replace("\x00", "")      # a symbol font's stand-in can be one, and no question can hold it
    return boxes, ("The map's legend, as a program read it: " + words + ". It can lack units and hold mistakes: where the drawing prints a symbol the legend lacks, "
                   "give the drawing's.\n")


def _boxes_under(im: Image.Image, boxes: list) -> Image.Image:
    """`im` with the legend's colors and symbols in rows under it."""
    if not boxes:
        return im
    n = max(1, im.width // 110)
    out = Image.new("RGB", (im.width, im.height + _rows(im.width, boxes)), "white")
    out.paste(im, (0, 0))
    d = ImageDraw.Draw(out)
    for k, (sym, rgb) in enumerate(boxes):
        x, y = (k % n) * 110 + 3, im.height + 4 + (k // n) * 22
        d.rectangle((x, y + 2, x + 24, y + 17), fill=rgb, outline="gray")
        d.text((x + 28, y + 2), keyboard(sym)[:10], font=_font(13), fill="black")
    return out


def _rows(width: int, boxes: list) -> int:
    n = max(1, width // 110)
    return ((len(boxes) + n - 1) // n) * 22 + 6 if boxes else 0


def _fits(w: int, h: int) -> bool:
    return max(w, h) <= vision.MAX_SIDE and w * h <= vision.MAX_PIXELS


def _windows(width: int, wide: int) -> list[int]:
    """Where the pictures of a drawing `width` px long begin, `wide` px each."""
    at = [0]
    while at[-1] + wide < width:
        at.append(at[-1] + max(50, wide - OVERLAP))
    if len(at) > 1:
        at[-1] = max(0, width - wide)
    return at


def _views(img: np.ndarray, body: np.ndarray, boxes: list) -> tuple[list[dict], float, tuple[int, int]]:
    """The pictures to show of a drawing: each {"picture", "x", "at"} (where in the drawing it begins, and where in the
    picture the drawing does), with the scale it is shown at and the rows of `img` shown."""
    ys = np.flatnonzero(body.any(axis=1))
    y0, y1 = max(0, int(ys[0] - ABOVE * DPI)), min(body.shape[0], int(ys[-1] + BELOW * DPI) + 1)
    part = Image.fromarray(img[y0:y1])
    k = min(1.0, DEEP / part.height)
    if k < 1:
        part = part.resize((int(part.width * k), int(part.height * k)), Image.LANCZOS)
    w, h = part.size

    def small(wide: int) -> int:
        return 0 if wide >= w else min(OVERVIEW, max(24, int(h * wide / w))) + 8
    wide = min(w, vision.MAX_SIDE - LEFT - 8)
    while wide > 300 and not _fits(LEFT + wide + 8, small(wide) + TOP + h + 6 + _rows(LEFT + wide + 8, boxes)):
        wide -= 10
    out = []
    starts = _windows(w, wide)
    for x in starts:
        piece = part.crop((x, 0, min(x + wide, w), h))
        over = small(wide)
        im = Image.new("RGB", (LEFT + piece.width + 8, over + TOP + h + 6), "white")
        d = ImageDraw.Draw(im)
        if over:
            s = min(im.width / w, (over - 8) / h)
            view = part.resize((max(1, int(w * s)), max(1, int(h * s))), Image.LANCZOS)
            im.paste(view, (0, 0))
            d.rectangle((x * s, 0, (x + piece.width) * s - 1, view.height - 1), outline=(255, 0, 160), width=2)
            d.line((0, over - 3, im.width, over - 3), fill="black", width=2)
        top = over + TOP
        im.paste(piece, (LEFT, top))
        for a in range(50, LEFT + piece.width, 50):
            d.line((a, top - (8 if a % 100 == 0 else 4), a, top - 1), fill="black")
            if a % 100 == 0:
                d.text((a, top - 22), str(a), font=_font(12), anchor="ma", fill="black")
        for b in range((top // 50 + 1) * 50, top + h, 50):
            d.line((LEFT - 6, b, LEFT - 1, b), fill="black")
            d.text((LEFT - 8, b), str(b), font=_font(12), anchor="rm", fill="black")
        out.append({"picture": _boxes_under(im, boxes), "x": x, "at": (LEFT, top)})
    return out, k, (y0, y1)


def _ask(im: Image.Image, prompt: str):
    """The model's reply to a picture (a list of objects), or None."""
    img, _, before = vision._shrink(np.array(im))
    reply = vision._ask_shrunk(img, prompt, before)
    return [r for r in reply if isinstance(r, dict)] if isinstance(reply, list) else None


def _kept(im: Image.Image, prompt: str) -> bool:
    """Whether a reply to a picture is kept at the pipeline's own effort."""
    img, _, before = vision._shrink(np.array(im))
    key = hashlib.sha1(vision._png(img) + prompt.encode() + vision._WHO.encode()).hexdigest()[:24]
    return (vision.CACHE_DIR / "vision" / f"{key}.json").exists() or \
        bool(before) and vision.cached_at(before, prompt) is not vision.MISSING


@contextlib.contextmanager
def _at_effort(effort: str):
    """The model asked at another effort than the rest of the pipeline's, its
    replies under a key of their own (as `vision._WHO` makes it). Nothing else
    asks while a section's bodies are asked about."""
    was = vision.EFFORT, vision._WHO
    vision.EFFORT, vision._WHO = effort, f"{vision._ASKS}:{vision.MODEL}" + ("" if effort == "high" else f":{effort}")
    try:
        yield
    finally:
        vision.EFFORT, vision._WHO = was


def _ask_all(asks: list[tuple[Image.Image, str]], effort: str | None = None) -> list | None:
    """Every picture's reply, asked together; None if one went without. With
    `effort`, a picture whose reply is not kept at the pipeline's own is asked at that."""
    from concurrent.futures import ThreadPoolExecutor

    def ask(which: list[int]) -> None:
        with ThreadPoolExecutor(max(1, min(6, len(which)))) as pool:
            for i, reply in zip(which, pool.map(lambda i: _ask(*asks[i]), which)):
                replies[i] = reply

    replies: list = [None] * len(asks)
    other = effort if effort != vision.EFFORT and vision._ASKS == "claude-cli" else None
    new = [i for i, a in enumerate(asks) if other and not _kept(*a)]
    was, vision.TIMEOUT_S = vision.TIMEOUT_S, max(vision.TIMEOUT_S, TIMEOUT_S)
    try:
        ask([i for i in range(len(asks)) if i not in new])
        if new:
            with _at_effort(other):
                ask(new)
    finally:
        vision.TIMEOUT_S = was
    return None if any(r is None for r in replies) else replies


# ---------------------------------------------------------------- tracing

def _outline(points) -> np.ndarray | None:
    try:
        a = np.array([[float(p[0]), float(p[1])] for p in points or []], dtype=float)
    except (TypeError, ValueError, IndexError):
        return None
    return a if len(a) >= 3 and np.isfinite(a).all() else None


def _sure(r: dict) -> float:
    try:
        return min(1.0, max(0.0, float(r.get("sure") or 0)))
    except (TypeError, ValueError):
        return 0.0


def _unit(r: dict) -> str | None:
    u = r.get("unit")
    u = u.strip() if isinstance(u, str) else None
    return u if u and u.lower() not in ("null", "none", "unknown", "?") else None


def trace(img: np.ndarray, body: np.ndarray, legend: list[dict], shown: np.ndarray | None = None,
          colored: bool = False) -> tuple[np.ndarray, list[dict]] | None:
    """The bodies of rock in a drawing at DPI: a label image (0 where there is
    none) and, for each label from 1, {"unit": as the model wrote it, "how",
    "sure"}. `img` shows the page about the section, with the symbols over it;
    `body` is where rock can be, from the land surface to the base; `shown`,
    where it was before labels were taken off the surface, sets what is
    pictured, so that a drawing is not asked about again for it; `colored`, one
    in flat tints, has its edges brought all the way to them (`_settled`). None where
    there is no model, or a picture went without a reply: the section is then
    read as it was before."""
    if not available() or not body.any():
        return None
    boxes, words = _legend(legend)
    views, k, (y0, _) = _views(img, body if shown is None else shown, boxes)
    ask = TRACE.format(part="a" if len(views) == 1 else "part of a", whole="" if len(views) == 1 else WHOLE, legend=words,
                       swatches=" Under it are the legend's colors and symbols, as a program read them." if boxes else "")
    replies = _ask_all([(v["picture"], ask) for v in views], TRACE_EFFORT)
    if replies is None:
        return None
    traced = []             # one list a picture, outlines in the pixels of `img`
    for v, reply in zip(views, replies):
        found = []
        for r in reply:
            a = _outline(r.get("outline"))
            if a is not None:
                a = (a - v["at"] + (v["x"], 0)) / k + (0, y0)
                found.append({"at": a, "unit": _unit(r), "how": r.get("how") if r.get("how") in ("label", "pattern", "order") else "pattern", "sure": _sure(r)})
        traced.append(found)
    wide = (views[0]["picture"].width - LEFT - 8) / k
    for b in (b for found in traced for b in found):
        b["key"] = _key(b["unit"], legend)
    got = _painted(traced, [v["x"] / k for v in views], wide, body)
    if not got:
        return None
    labels = _snapped(got[0], img, body)
    return _drawn(_settled(labels, img, body) if colored else labels, got[1], img, body), got[1]


def _drawn(labels: np.ndarray, units: list[dict], img: np.ndarray, body: np.ndarray) -> np.ndarray:
    """The label image without the blank sheet under a drawing that stops
    short of its base. The model draws the lowest bodies down to the base, or
    a little under what is printed (PP 216 H, Bulletin 1151 C), or gives the
    sheet as a body of no name (Folio 111 S5). Told by nothing being printed
    there, and not by the tint: a pale one is dots, with the sheet between
    them. A unit left white and named by its symbol stays (WSP 969 C's Brule
    formation), and so does what is white up to the land surface."""
    lab = cv2.cvtColor(img.astype(np.float32) / 255.0, cv2.COLOR_RGB2LAB)
    if (sheet := _sheet(lab, body)) is None:
        return labels
    off, bare = _bare(lab, sheet)
    square, line = (max(3, int(v * DPI)) | 1 for v in (BARE_IN, BARE_LINE_IN))
    area = np.bincount(labels.ravel(), minlength=len(units) + 1).astype(float)
    empty = np.bincount(labels[bare], minlength=len(units) + 1)
    printed = np.bincount(labels[off >= PRINTED], minlength=len(units) + 1) >= (1 - BARE_BODY) * area
    if min(area[1:][printed[1:]].sum(), area[1:].sum() - empty[1:].sum()) < FILLED * area[1:].sum():
        return labels
    named = np.array([True] + [u["how"] == "label" and is_sure(u) for u in units])
    nameless = (empty > BARE_BODY * area) & ~named
    # from the base up, over lines drawn across it, as far as the first rock
    under = ((bare & printed[labels]) | nameless[labels] | (labels == 0)).astype(np.uint8)
    under = cv2.morphologyEx(np.pad(under, ((line, line), (0, 0)), mode="edge"), cv2.MORPH_CLOSE, np.ones((line, 1), np.uint8))[line:-line].astype(bool)
    under = np.cumprod((under | ~body)[::-1], axis=0)[::-1].astype(bool)
    under[:, under.all(axis=0)] = False
    under = cv2.morphologyEx(np.pad(under.astype(np.uint8), ((0, square), (0, 0)), mode="edge"), cv2.MORPH_OPEN, np.ones((square, square), np.uint8))[:-square]
    parts, _ = ndimage.label(under.astype(bool) & (labels > 0))
    wide = np.array([False] + [at[1].stop - at[1].start >= BARE_WIDE_IN * DPI for at in ndimage.find_objects(parts)])
    return np.where(wide[parts], 0, labels)


def _sheet(lab: np.ndarray, body: np.ndarray) -> np.ndarray | None:
    """The sheet's own color along a drawing, from what is over its land surface, or None where too little is. Inch by
    inch: a scan's is not even (OF-99-138's line drawing passed for printed over on one color for all of it)."""
    top = np.where(body.any(axis=0), body.argmax(axis=0), 0)
    sky = np.arange(body.shape[0])[:, None] < top[None, :] - 6
    at = [(x + DPI / 2, np.median(lab[:, x:x + DPI][m], axis=0)) for x in range(0, body.shape[1], DPI // 2)
          if (m := sky[:, x:x + DPI]).sum() >= 500]
    if not at:
        return None
    return np.stack([np.interp(np.arange(body.shape[1]), [x for x, _ in at], [c[i] for _, c in at]) for i in range(3)], axis=-1)


def _bare(lab: np.ndarray, sheet: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """How far each place is from the sheet's color, told over some pixels, and where nothing is printed."""
    square = max(3, int(BARE_IN * DPI)) | 1
    off = np.linalg.norm(cv2.GaussianBlur(lab, (0, 0), 3) - sheet, axis=-1)
    return off, cv2.morphologyEx((off < BARE).astype(np.uint8), cv2.MORPH_OPEN, np.ones((square, square), np.uint8)).astype(bool)


def _snapped(labels: np.ndarray, img: np.ndarray, body: np.ndarray) -> np.ndarray:
    """The label image with its edges moved to where the tint changes. The
    model's outlines are a few pixels off a contact, and up to 0.15 in off the
    edge of a tint with no line drawn along it (PP 587 D). A pixel near an edge goes to the
    body on the other side where it clearly has that body's tint and not its
    own, and to none where it has the sheet's. Bodies of one tint, and
    those of a drawing in black and white, are left as traced."""
    band = int(SNAP_IN * DPI)
    lab = cv2.cvtColor(img.astype(np.float32) / 255.0, cv2.COLOR_RGB2LAB)
    ink = cv2.morphologyEx(lab[..., 0], cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))) > 5
    quiet = (cv2.dilate(ink.astype(np.uint8), np.ones((3, 3), np.uint8)) == 0).astype(np.float32)
    share = cv2.GaussianBlur(quiet, (0, 0), 2.5)
    tint = np.stack([cv2.GaussianBlur(lab[..., c] * quiet, (0, 0), 2.5) / (share + 1e-3) for c in range(3)], axis=-1)
    clear = share > 0.1
    n = int(labels.max())
    boxes = ndimage.find_objects(labels)
    own = np.zeros((n + 1, 3), np.float32)
    good = np.zeros(n + 1, bool)
    for i, at in enumerate(boxes, 1):
        if at is None:
            continue
        m = labels[at] == i
        inside = ndimage.distance_transform_edt(np.pad(m, 1))[1:-1, 1:-1]
        core = m & clear[at] & (inside > min(8.0, 0.5 * inside.max()))
        if core.sum() >= 30:
            own[i], good[i] = np.median(tint[at][core], axis=0), True
    top = np.where(body.any(axis=0), body.argmax(axis=0), 0)
    sky = (np.arange(body.shape[0])[:, None] < top[None, :] - 6) & clear
    sheet = np.median(tint[sky], axis=0) if sky.sum() > 500 else None
    away = np.linalg.norm(tint - own[labels], axis=-1)
    away[(labels == 0) | ~good[labels]] = 0.0
    if sheet is not None:
        away = np.where(body & (labels == 0), np.linalg.norm(tint - sheet, axis=-1), away)
    best, to = away.copy(), labels.copy()
    h, w = labels.shape
    for i in [*range(1, n + 1), *([0] if sheet is not None else [])]:
        if i and (boxes[i - 1] is None or not good[i]):
            continue
        if i:
            r, c = boxes[i - 1]
            at = (slice(max(0, r.start - band), min(h, r.stop + band)), slice(max(0, c.start - band), min(w, c.stop + band)))
        else:
            at = (slice(0, h), slice(0, w))
        m = (labels[at] == i) & body[at]
        if not m.any():
            continue
        d = ndimage.distance_transform_edt(~m)
        near = (d > 0) & (d <= band) & body[at] & clear[at]
        cost = np.linalg.norm(tint[at] - (own[i] if i else sheet), axis=-1) + SNAP_PRICE * d
        unlike = np.linalg.norm(own - (own[i] if i else sheet), axis=1) >= SNAP_UNLIKE      # which bodies' tints are not this one's
        if sheet is not None:
            unlike[0] = bool(i) and bool(np.linalg.norm(own[i] - sheet) >= SNAP_UNLIKE)
        take = near & (cost < best[at] - 1e-6) & (away[at] > cost + SNAP_CLEAR) & unlike[labels[at]]
        best[at] = np.where(take, cost, best[at])
        to[at] = np.where(take, i, to[at])
    moved = ndimage.binary_opening(to != labels, np.ones((3, 3), bool))
    out = np.where(moved & body, to, labels)
    # scraps the moving left go to what lies about them
    scrap = np.zeros_like(body)
    for i, at in enumerate(ndimage.find_objects(out), 1):
        if at is None:
            continue
        parts, m = ndimage.label(out[at] == i)
        if m > 1:
            size = np.bincount(parts.ravel())
            size[0] = 0
            scrap[at] |= (parts > 0) & (size[parts] < 0.004 * DPI * DPI) & (size[parts] < size.max())
    if scrap.any():
        _, (iy, ix) = ndimage.distance_transform_edt(scrap, return_indices=True)
        out = np.where(scrap, out[iy, ix], out)
    return np.where(body, out, 0)


def _settled(labels: np.ndarray, img: np.ndarray, body: np.ndarray) -> np.ndarray:
    """The label image with the edges that `_snapped` left partway brought to the change of tint. It asks each pixel by
    itself, and a price for distance stops it where two tints are alike: the greens of I-1937 B came out in stairs, a
    tenth of an inch and more off their contacts (Blake, 2026-12-31).

    Here every body near a place competes for it by its tint, told over a few pixels together, and a body's tint is
    read again after each turn, as its core then holds less of its neighbors. Blank sheet stays as it was found, and so
    do thin beds and bodies of one tint, which is all of a drawing in black and white.

    Only for framed drawings in flat tints (`of_section`), where it was tried most. Where a place's tint is mostly a
    pattern's or a stain's it makes things worse: a yellow stain on map 24761's C and E took over the beds under it, and
    the stippled beds of a folio strip (2443, S1) came out more jagged than they were. The edges of those come out more
    ragged, by 0.02 to 0.06 (`_ragged`), and those of a drawing it mends by 0.014 at most: so a drawing it does that to
    keeps the edges it had. Asking two tints to differ by more than each body strays from its own spared none of them,
    and lost half of what is gained on the others."""
    n, (h, w) = int(labels.max()), labels.shape
    if not n:
        return labels
    lab = cv2.cvtColor(cv2.medianBlur(img, 3).astype(np.float32) / 255.0, cv2.COLOR_RGB2LAB)
    ink = cv2.morphologyEx(lab[..., 0], cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))) > 5
    quiet = cv2.dilate(ink.astype(np.uint8), np.ones((3, 3), np.uint8)) == 0
    share = cv2.GaussianBlur(quiet.astype(np.float32), (0, 0), SETTLE_PX)
    reach = int(SETTLE_IN * DPI)
    was = out = labels.astype(np.int32)
    depth = np.zeros(n + 1)
    for i, at in enumerate(ndimage.find_objects(out, n), 1):
        if at is not None:
            depth[i] = ndimage.distance_transform_edt(np.pad(out[at] == i, 1)).max()
    thin = depth < SETTLE_THIN_PX
    # where nothing is printed, to the very edge of what is, only a unit left white can have a place, and the strip of
    # sheet a body has under it, where it was drawn a little below its tint, stays the body's: the palest one near by,
    # or the sheet itself drawn as one, took it for a sliver along the base (map 20429's G)
    blank, strip = np.zeros_like(body), np.zeros_like(body)
    if (sheet := _sheet(lab, body)) is not None:
        blank = cv2.dilate(_bare(lab, sheet)[1].astype(np.uint8), np.ones((15, 15), np.uint8)).astype(bool) & \
            (np.linalg.norm(lab - sheet, axis=-1) < SETTLE_BLANK)
        strip = np.cumprod((blank | (out == 0))[::-1], axis=0)[::-1].astype(bool) & (out > 0)
        strip &= strip.sum(axis=0) <= SETTLE_STRIP_IN * DPI

    def about(at, by: int) -> tuple[slice, slice]:
        return slice(max(0, at[0].start - by), min(h, at[0].stop + by)), slice(max(0, at[1].start - by), min(w, at[1].stop + by))

    for _ in range(SETTLE_TURNS):
        boxes = ndimage.find_objects(out, n)
        own = np.full((n + 1, 3), np.nan)
        for i, at in enumerate(boxes, 1):
            if at is None:
                continue
            m = out[at] == i
            inside = ndimage.distance_transform_edt(np.pad(m, 1))[1:-1, 1:-1]
            core = m & quiet[at] & (inside > min(8.0, 0.5 * inside.max()))
            if core.sum() >= 30:
                own[i] = np.median(lab[at][core], axis=0)
        known = ~np.isnan(own[:, 0])
        stays = np.full((h, w), np.inf, np.float32)     # what a place costs the body it is in, and the best other
        best, to = stays.copy(), out.copy()
        for i, at in enumerate(boxes, 1):
            if at is None or not known[i] or thin[i]:
                continue
            at = about(at, reach)
            m = out[at] == i
            far = ndimage.distance_transform_edt(~m)
            unlike = (np.minimum(np.linalg.norm(lab[at] - own[i], axis=-1), 40.0) * quiet[at]).astype(np.float32)
            cost = cv2.GaussianBlur(unlike, (0, 0), SETTLE_PX) / (share[at] + 1e-3) + SETTLE_PRICE * np.maximum(0, far - SETTLE_FREE)
            stays[at] = np.where(m, cost - SETTLE_STAY, stays[at])
            others = known & (np.linalg.norm(np.nan_to_num(own) - own[i], axis=1) >= SETTLE_UNLIKE)
            take = ~m & (far <= reach) & body[at] & ~strip[at] & (cost < best[at]) & others[out[at]] & (share[at] > 0.05)
            if sheet is not None and np.linalg.norm(own[i] - np.median(sheet[at[1]], axis=0)) >= SETTLE_UNLIKE:
                take &= ~blank[at]
            best[at] = np.where(take, cost, best[at])
            to[at] = np.where(take, i, to[at])
        now = np.where(body & (out > 0) & (best < stays) & known[out] & ~thin[out], to, out)
        # what came loose from its body, and what it took with no hold on it
        loose = np.zeros_like(body)
        for i, at in enumerate(ndimage.find_objects(now, n), 1):
            if at is None or thin[i]:
                continue
            parts, k = ndimage.label(now[at] == i)
            if k > 1:
                size = np.bincount(parts.ravel())
                size[0] = 0
                held = np.bincount(parts.ravel(), weights=(was[at] == i).ravel())
                gone = (size < size.max()) & ((size < SETTLE_CRUMB_IN2 * DPI * DPI) | (held < 0.05 * size))
                gone[0] = False
                loose[at] |= gone[parts]
        if loose.any() and (body & ~loose).any():
            _, (iy, ix) = ndimage.distance_transform_edt(loose | ~body, return_indices=True)
            now = np.where(loose, now[iy, ix], now)
        # the stairs of the pixels: each goes to the body that has most of what is about it
        most, to = np.zeros((h, w), np.float32), now.copy()
        for i, at in enumerate(ndimage.find_objects(now, n), 1):
            if at is None:
                continue
            at = about(at, 6)
            m = now[at] == i
            weight = 1.25 if ndimage.distance_transform_edt(m).max() < 6 else 1.0       # a narrow one would lose its tips
            v = weight * cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.5)
            more = v > most[at]
            most[at] = np.where(more, v, most[at])
            to[at] = np.where(more, i, to[at])
        now = np.where(body & (now > 0) & ~thin[now], to, now)
        same = (now != out).mean() < 2e-4
        out = now
        if same:
            break
    out = np.where(body, out, 0)
    return labels if _ragged(out) > _ragged(labels) + SETTLE_RAGGED else out


def _ragged(labels: np.ndarray) -> float:
    """How much longer the bodies' outlines are, smoothed only over their pixels' stairs, than with what wanders within a
    tenth of an inch smoothed away too."""
    fine = coarse = 0.0
    for i, at in enumerate(ndimage.find_objects(labels), 1):
        if at is None:
            continue
        for c in cv2.findContours((labels[at] == i).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]:
            if len(c) >= 60:
                one, other = (ndimage.gaussian_filter1d(c[:, 0].astype(float), s, axis=0, mode="wrap") for s in (2, 10))
                fine, coarse = (v + np.hypot(*(p - np.roll(p, 1, axis=0)).T).sum() for v, p in ((fine, one), (coarse, other)))
    return fine / coarse if coarse else 1.0


def _filled(shape: tuple[int, int], at: np.ndarray, x0: int = 0) -> np.ndarray:
    m = np.zeros(shape, np.uint8)
    cv2.fillPoly(m, [(at - (x0, 0)).round().astype(np.int32)], 1)
    return m.astype(bool)


def _key(unit: str | None, legend: list[dict]) -> str | None:
    """A unit as one string, however the model wrote its symbol: p€t in one
    picture and pꞒt in the next are one (PP 349-B B was cut in two there)."""
    return unit and keyboard(symbol_of(unit, legend) or _plain(unit))


def _painted(traced: list[list[dict]], starts: list[float], wide: float, body: np.ndarray) -> tuple[np.ndarray, list[dict]] | None:
    """The traced outlines as one label image: a body that two pictures show is
    one, under the surer name; the smaller lie on the larger; each column is as
    the picture shows it that has it nearest its middle."""
    h, w = body.shape
    bodies = [b for found in traced for b in found]
    if not bodies:
        return None
    root = {id(b): b for b in bodies}

    def head(b):
        while root[id(b)] is not b:
            b = root[id(b)]
        return b
    for i in range(len(traced) - 1):
        a, b = int(starts[i + 1]), int(min(w, starts[i] + wide))
        if b - a < 20:
            continue
        left, right = ([(q, _filled((h, b - a), q["at"], a)) for q in found] for found in traced[i:i + 2])
        for p, mp in left:
            for q, mq in right:
                both = int((mp & mq).sum())
                if both > 60 and both > SAME * max(mp.sum(), mq.sum()):
                    p_, q_ = head(p), head(q)
                    # two symbols read surely are two units, one a picture: they meet somewhere between (Bulletin 1147-D E's Tfu and Tf)
                    two = all(z["how"] == "label" and z["sure"] >= SURE_LOOK and z["unit"] for z in (p_, q_)) and p_["key"] != q_["key"]
                    if p_ is not q_ and not two:
                        best = max(p_, q_, key=lambda z: (z["unit"] is not None, z["how"] == "label", z["sure"]))
                        root[id(p_ if best is q_ else q_)] = best
    heads: list[dict] = []      # the bodies, those two pictures show taken once
    number = {}
    for b in bodies:
        r = head(b)
        if not any(r is q for q in heads):
            heads.append(r)
        number[id(b)] = next(n for n, q in enumerate(heads, 1) if q is r)
    own = np.argmin(np.stack([np.abs(np.arange(w) - (x + min(wide, w) / 2)) for x in starts]), axis=0)
    out = np.zeros((h, w), np.int32)
    for i, found in enumerate(traced):
        view = np.zeros((h, w), np.int32)
        for b in sorted(found, key=lambda b: -cv2.contourArea(b["at"].astype(np.float32))):
            cv2.fillPoly(view, [b["at"].round().astype(np.int32)], number[id(b)])
        out[:, own == i] = view[:, own == i]
    # rock between a traced outline and the surface, the base or the next body is the nearest body's
    far, (iy, ix) = ndimage.distance_transform_edt(out == 0, return_indices=True)
    out = np.where((out == 0) & (far <= NEAR_IN * DPI), out[iy, ix], out)
    out = np.where(body, out, 0)
    # a region is one unit's bodies as far as they touch (a fault may cut them), under the surest of their names
    unit = [None] + [r["key"] if r["unit"] else n for n, r in enumerate(heads, 1)]
    kinds = {u: n for n, u in enumerate(dict.fromkeys(unit[1:]), 1)}
    kind = np.array([0] + [kinds[u] for u in unit[1:]], dtype=np.int32)[out]
    regions, units = np.zeros_like(out), []
    for n in kinds.values():
        parts, m = ndimage.label(kind == n)
        for j, at in enumerate(ndimage.find_objects(parts), 1):
            mine = parts[at] == j
            who, px = np.unique(out[at][mine], return_counts=True)
            named = [heads[q - 1] for q, c in zip(who, px) if c >= 0.2 * px.sum()] or [heads[who[int(np.argmax(px))] - 1]]
            best = max(named, key=lambda r: (r["how"] == "label", r["sure"]))
            regions[at][mine] = len(units) + 1
            units.append({q: best[q] for q in ("unit", "how", "sure")})
    return (regions, units) if units else None


# ---------------------------------------------------------------- names

def is_sure(u: dict) -> bool:
    """Whether a traced body's name is to be taken."""
    return bool(u["unit"]) and u["sure"] >= (SURE_LABEL if u["how"] == "label" else SURE_LOOK)


def by_tint(regions: list[dict], symbols: list[str | None], units: list[dict]) -> set[int]:
    """The bodies whose name goes by their look alone and is not sure, and
    whose tint bears it out: nearest that of a body with the same symbol
    printed on it, and every other unit's clearly further. Two readings of
    two things (the band under the basalt of Folio 126 S2, pink and dashed, is
    Ayh). On a drawing in black and white the tints are all one, and it says nothing."""
    from .regions import _lab

    tint = [_lab(r["rgb"]) for r in regions]
    printed: dict[str, list] = {}
    for t, sym, u in zip(tint, symbols, units):
        if sym and u["how"] == "label" and is_sure(u):
            printed.setdefault(sym, []).append(t)
    out = set()
    for i, (t, sym, u) in enumerate(zip(tint, symbols, units)):
        if sym not in printed or is_sure(u) or u["sure"] < LOOK_AND_TINT or len(printed) < 2:
            continue
        d = {k: min(float(np.linalg.norm(t - v)) for v in vs) for k, vs in printed.items()}
        if d[sym] < TINT_NEAR and all(v > d[sym] + TINT_CLEAR for k, v in d.items() if k != sym):
            out.add(i)
    return out


def symbol_of(text: str | None, legend: list[dict]) -> str | None:
    """The legend's symbol for a unit as the model wrote it: its symbol, or
    its name where the drawing gives names. A symbol the legend lacks comes
    back as printed, where it has the shape of one; None for anything else."""
    if not text:
        return None
    if NO_UNIT.search(text):
        return None
    known = {e["symbol"] for e in legend if e.get("symbol")}
    if text in known:
        return text
    # the Pennsylvanian glyph and the Permian and Pennsylvanian pair come out many ways, in legends too: lPee, IPee, a double-struck P,
    # PlPee for one unit (OF-98-03's Eagle Valley Evaporite)
    text = _glyphs(text)
    for form in (_glyphs, lambda s: PERMO_PENN.sub("P", _glyphs(s))):
        hits = [k for k in known if form(k) == form(text)]
        if len(hits) == 1:
            return hits[0]
    sym = read_symbol(text, known) or typed_symbol(text, known)
    if sym in known and _precambrian(sym) == _precambrian(text):       # pꞒc is not the legend's Ꞓc (PP 587 D)
        return sym
    said = _plain(text)
    named = {e["symbol"] for e in legend if e.get("symbol") and _plain(e.get("name")) == said and said}
    if len(named) == 1:
        return named.pop()
    # one letter is a symbol where the model reads it as one (Bulletin 1277 A's s); other readers take a hatch mark for one
    return unit_shaped(text) or (text if ONE_LETTER.fullmatch(text) else None)


PERMO_PENN = re.compile(r"P*IP|PP")


def _glyphs(symbol: str) -> str:
    s = symbol.strip().replace("\u2119", "IP").replace("\u2c63", "IP").replace("\u20ac", "\ua792").replace("\u0404", "\ua792")
    s = re.sub(r"Tr(?=[A-Z])", "TR", re.sub(r"[l1|](?=P)", "I", s))         # TrPs is TRPs
    return re.sub(r"^pC(?=[a-z]|$)", "p\ua792", s)                          # pCsm is p\ua792sm


def in_words(text: str | None) -> bool:
    """Whether a unit the model names has a name and not a symbol: words, not letters that say an age."""
    return bool(text) and bool(re.search(r"[A-Za-z]{2,}\s+[A-Za-z]{2,}|[a-z]{5}", text)) and not NO_UNIT.search(text)


ONE_LETTER = re.compile(r"[A-Za-z]")
NO_UNIT = re.compile(r"\bunknown\b|\bnot (?:mapped|shown|determined)\b|\bno data\b", re.I)       # "Geology unknown; probably Mississippian": no unit


def _precambrian(symbol: str) -> bool:
    return bool(re.match(r"p[CꞒ€Є]", symbol.strip()))


def _plain(name) -> str:
    return " ".join("".join(c if c.isalnum() else " " for c in (name or "").lower()).split())


def name_areas(img: np.ndarray, shapes: list, legend: list[dict]) -> list[dict | None] | None:
    """Which unit each of a drawing's own polygons is: for each of `shapes`
    (shapely, in the pixels of `img` at DPI), {"unit", "how", "sure",
    "also", "rock"} as the model says, None for one too small to be asked
    about. A shape is seen where no smaller one covers it. The model is not
    told what the polygons are thought to be. None where there is no model or a
    picture went without a reply."""
    from shapely.geometry import box
    from shapely.ops import polylabel, unary_union
    from shapely.strtree import STRtree

    if not available() or not shapes:
        return None
    h, w = img.shape[:2]
    order = sorted(range(len(shapes)), key=lambda i: -shapes[i].area)
    rank = {i: r for r, i in enumerate(order)}
    tree = STRtree(shapes)
    seen = []
    for i, g in enumerate(shapes):
        over = [shapes[j] for j in tree.query(g) if rank[j] > rank[i] and shapes[j].intersects(g)]
        left = g.difference(unary_union(over)) if over else g
        seen.append(g if left.is_empty else left)
    total = sum(g.area for g in seen) or 1.0
    asked = sorted((i for i in range(len(shapes)) if seen[i].area / total >= LEAST_SHARE), key=lambda i: seen[i].centroid.x)
    if not asked:
        return None
    number = {i: n for n, i in enumerate(asked, 1)}
    y0 = max(0, int(min(g.bounds[1] for g in shapes) - ABOVE * DPI))
    y1 = min(h, int(max(g.bounds[3] for g in shapes) + BELOW * DPI) + 1)
    deep = y1 - y0
    k = min(1.0, DEEP / deep)
    page = Image.fromarray(img[y0:y1])
    if k < 1:
        page = page.resize((int(page.width * k), int(page.height * k)), Image.LANCZOS)
    boxes, words = _legend(legend)
    beside = 2 * page.height + 10 > 1500          # a deep drawing's two pictures side by side
    wide = min(page.width, 770 if beside else vision.MAX_SIDE)
    while wide > 250 and not _fits(*((2 * wide + 10, page.height + _rows(2 * wide + 10, boxes)) if beside else
                                     (wide, 2 * page.height + 10 + _rows(wide, boxes)))):
        wide -= 10
    asks, shown = [], []
    for x in _windows(page.width, wide):
        plain = page.crop((x, 0, min(x + wide, page.width), page.height))
        lined = plain.copy()
        d = ImageDraw.Draw(lined)
        here = box(x / k, y0, (x + plain.width) / k, y1)
        marks, part = [], {}
        for i in asked:
            t = seen[i].intersection(here)
            if t.is_empty:
                continue
            for g in (g for g in getattr(shapes[i], "geoms", [shapes[i]]) if g.geom_type == "Polygon"):
                d.line([((a * k) - x, (b - y0) * k) for a, b in g.exterior.coords], fill=(255, 0, 160), width=2)
            if t.area < 0.15 * seen[i].area and t.area / total < LEAST_SHARE:
                continue
            g = max((g for g in getattr(t, "geoms", [t]) if g.geom_type == "Polygon"), key=lambda g: g.area, default=None)
            if g is None:
                continue
            try:
                at = polylabel(g, 2)
            except Exception:       # a shape too thin for it
                at = g.representative_point()
            marks.append((at.x * k - x, (at.y - y0) * k, str(number[i])))
            part[number[i]] = t.area / seen[i].area
        if not marks:
            continue
        for a, b, text in marks:
            z = d.textbbox((a, b), text, font=_font(14), anchor="mm")
            d.rectangle((z[0] - 2, z[1] - 2, z[2] + 2, z[3] + 2), fill="white", outline=(255, 0, 160))
            d.text((a, b), text, font=_font(14), anchor="mm", fill="black")
        im = Image.new("RGB", (2 * plain.width + 10, plain.height) if beside else (plain.width, 2 * plain.height + 10), "black")
        im.paste(plain, (0, 0))
        im.paste(lined, (plain.width + 10, 0) if beside else (0, plain.height + 10))
        asks.append((_boxes_under(im, boxes), AREAS.format(
            first="on the left" if beside else "above", second="on the right" if beside else "below it", legend=words,
            numbers=", ".join(str(n) for n in sorted(part)),
            swatches=" Under them are the legend's colors and symbols, as a program read them." if boxes else "")))
        shown.append(part)
    replies = _ask_all(asks)
    if replies is None:
        return None
    votes: dict[int, dict] = {}
    for part, reply in zip(shown, replies):
        for r in reply:
            n = r.get("n")
            if n not in part:
                continue
            rock = r.get("kind") != "not_rock"
            unit = _unit(r) if rock and r.get("kind") != "unknown" else None
            v = votes.setdefault(n, {}).setdefault((unit, rock), {"weight": 0.0, "sure": 0.0, "how": r.get("how"), "also": []})
            v["weight"] += part[n] * (max(0.05, _sure(r)) if unit or not rock else 0.05)
            v["sure"] = max(v["sure"], _sure(r))
            v["also"] += [a for a in r.get("also") or [] if isinstance(a, str)]
    out: list[dict | None] = [None] * len(shapes)
    for i, n in number.items():
        if n in votes:
            (unit, rock), v = max(votes[n].items(), key=lambda kv: kv[1]["weight"])
            out[i] = {"unit": unit, "rock": rock, "how": v["how"], "sure": round(v["sure"], 2), "also": sorted(set(v["also"]))}
    return out


# ---------------------------------------------------------------- the printed list of units

LISTS = (
    "The picture shows a whole sheet published with a geologic map. Where on it are its lists of map units: the explanation or legend (boxes with a symbol and a name), the "
    "description of map units (symbols with names and paragraphs of text), the list of map units? Reply with only a JSON array of {\"what\": \"legend\", \"description\" or "
    "\"list\", \"box\": [x0, y0, x1, y1]} in the picture's pixels, a box around the whole of each list with all its columns, or [] if the sheet has none.")

LISTED = (
    "The picture shows part of the list of map units printed with a geologic map: its legend, or its description of map units. List every map unit whose symbol and name are both "
    "in the picture: its symbol exactly as printed (write the barred C of the Cambrian as '\ua792', the Triassic ligature as 'TR', the Pennsylvanian one as 'IP'), its name as printed, "
    "and its age as printed with it or as the heading or bracket it is under gives it (null if none can be seen). Leave out a unit cut off by the picture's edge so that its symbol or "
    "name can't be read. Reply with only a JSON array of {\"symbol\": str, \"name\": str, \"age\": str or null}, [] if there is none.")

LIST_DPI = 150
LIST_PX = 1070               # px a side of the pieces a list is read in
LIST_MOST = 40               # pieces read of one map


def listed_units(pages: list) -> dict[str, dict]:
    """The units a map's plates list, by symbol, as legend entries without
    colors: the lists found on each plate by a vision model, and read in
    pieces at full size. For the symbols a section prints and the legend as
    read lacks (check._with_listed): a legend is read from its colored boxes,
    or under a heading, and a map can print its units in ways that are neither
    (34 of 202 sections held for such symbols, 2026-12-24)."""
    import pymupdf

    from . import ages
    from .raster import render
    from .units import pennsylvanian

    if not available():
        return {}
    dpi = [max(10, int(72 * min(vision.MAX_SIDE / max(p.rect.width, p.rect.height), (vision.MAX_PIXELS / (p.rect.width * p.rect.height)) ** 0.5))) for p in pages]
    k = [d / 72.0 for d in dpi]
    found = _ask_all([(Image.fromarray(render(p, d)), LISTS) for p, d in zip(pages, dpi)])
    pieces = []
    for p, q, boxes in zip(pages, k, found or []):
        for b in boxes:
            try:
                r = pymupdf.Rect(*(float(v) / q for v in b["box"])) + (p.rect.x0 - 18, p.rect.y0 - 18, p.rect.x0 + 18, p.rect.y0 + 18)
            except (KeyError, TypeError, ValueError):
                continue
            r &= p.rect
            side = LIST_PX / LIST_DPI * 72.0
            if r.is_empty or r.width < 36 or r.height < 36:
                continue
            for x in _windows(int(r.width), int(side)):
                for y in _windows(int(r.height), int(side)):
                    pieces.append((p, pymupdf.Rect(r.x0 + x, r.y0 + y, min(r.x1, r.x0 + x + side), min(r.y1, r.y0 + y + side))))
    out: dict[str, dict] = {}
    replies = _ask_all([(Image.fromarray(render(p, LIST_DPI, clip=r)), LISTED) for p, r in pieces[:LIST_MOST]]) if pieces else None
    for g in (g for reply in replies or [] for g in reply):
        name = g.get("name")
        if not (isinstance(g.get("symbol"), str) and isinstance(name, str) and len(name.strip()) > 2):
            continue
        age = g.get("age") if isinstance(g.get("age"), str) else None
        e = ages.settled({"symbol": pennsylvanian(vision.symbol(g["symbol"]), age), "name": name.strip(), "age": age, "description": None, "fill": None,
                          "source": f"vision:{vision.READER}, the plate's list of units"})
        old = out.get(e["symbol"])
        if e["symbol"] and (old is None or not old.get("age") and e.get("age")):
            out[e["symbol"]] = e
    return out


# ---------------------------------------------------------------- for the check

CORE_PX = 8.0           # a body's core is further than this from its edge, or than half its depth
QUIET_CORE = 0.02       # ... of which this much at least must be free of ink for its color to be read from what is


def regions(img: np.ndarray, body: np.ndarray, labels: np.ndarray, to_xy, px_per_unit2: float) -> list[dict]:
    """The regions of a label image (`trace`'s) as regions.segment gives
    them: shapely polygon by `to_xy(col, row)`, median color of what is not
    ink (of its core, where all of that is), and the label it is (`mask_id`).

    Measured on 2,291 bodies with their unit's symbol printed on them, against
    the legend's swatches (2026-12-25): of the 336 with next to no quiet core,
    168 are clearly nearer theirs so and 78 further; with more of it, nothing is gained."""
    from shapely.geometry import Polygon

    from .regions import MIN_REGION_IN2

    lum = cv2.cvtColor(img, cv2.COLOR_RGB2LAB)[..., 0].astype(np.float32)
    ink = cv2.dilate((cv2.morphologyEx(lum, cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))) > 12).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    least = MIN_REGION_IN2 * DPI * DPI
    out = []
    for rid, at in enumerate(ndimage.find_objects(labels), 1):
        if at is None:
            continue
        mask = labels[at] == rid
        if mask.sum() < least:
            continue
        quiet = mask & ~ink[at]
        # The dots of a dark tint are ink too. Where they leave next to
        # nothing of a bed's core, what is quiet is its edge, the neighbor's color.
        inside = ndimage.distance_transform_edt(np.pad(mask, 1))[1:-1, 1:-1]
        core = mask & (inside > min(CORE_PX, 0.5 * inside.max()))
        if (core & quiet).sum() < QUIET_CORE * core.sum() or not quiet.any():
            quiet = core
        rgb = np.median(img[at][quiet], axis=0) / 255.0
        contours, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for c in contours:
            line = (cv2.approxPolyDP(c, 1.0, True)[:, 0, :] + (at[1].start, at[0].start)).astype(float)
            if len(line) < 3:
                continue
            poly = Polygon([to_xy(x + 0.5, y + 0.5) for x, y in line]).buffer(0)
            for piece in getattr(poly, "geoms", [poly]):
                if not piece.is_empty and piece.geom_type == "Polygon" and piece.area * px_per_unit2 >= least:
                    out.append({"geom": piece, "rgb": tuple(round(float(v), 4) for v in rgb), "cluster": rid, "mask_id": rid})
    return out


def of_section(page, sec: dict, y_bottom: float, legend: list[dict]) -> tuple[list[dict], list[dict]] | None:
    """The traced bodies of a section framed on a page: (regions in page
    points, for each the unit the model says it is), or None (`trace`)."""
    import pymupdf

    from .raster import render
    from .regions import _body_mask

    if not available():
        return None
    shown = sec.get("_surface_shown") or sec["surface_pt"]
    surface = [y for _, y in shown]
    x0, x1 = sec["extent_x_pt"]
    clip = pymupdf.Rect(x0 - 10, min(surface) - (ABOVE + 0.05) * 72, x1 + 10, y_bottom + (BELOW + 0.05) * 72) & page.rect
    img = render(page, DPI, clip=clip)
    k = DPI / 72.0
    body, was = (_body_mask(*img.shape[:2], clip, k, line, (x0, x1), y_bottom) for line in (sec["surface_pt"], shown))
    # what kind of drawing it is, where a decision model said (classify.py); one it wasn't asked about counts as colored
    got = trace(img, body, legend, was, colored=(sec.get("drawing") or {}).get("kind", "coloured") == "coloured")
    if got is None:
        return None
    regs = regions(img, body, got[0], lambda x, y: (clip.x0 + x / k, clip.y0 + y / k), k * k)
    return (regs, [got[1][r["mask_id"] - 1] for r in regs]) if regs else None


def of_fills(page, sec: dict, shapes: list, legend: list[dict]) -> list[dict | None] | None:
    """`name_areas` for a section's vector fills, `shapes` in page points."""
    import pymupdf
    from shapely import affinity

    from .raster import render

    if not available() or not shapes:
        return None
    b = np.array([g.bounds for g in shapes])
    clip = pymupdf.Rect(b[:, 0].min() - 10, b[:, 1].min() - (ABOVE + 0.05) * 72, b[:, 2].max() + 10, b[:, 3].max() + (BELOW + 0.05) * 72) & page.rect
    k = DPI / 72.0
    return name_areas(render(page, DPI, clip=clip), [affinity.affine_transform(g, [k, 0, 0, k, -clip.x0 * k, -clip.y0 * k]) for g in shapes], legend)
