"""Reading small labels and legends with a vision model, where OCR can't.

Folio strip labels are tiny, rotated with the strip and set in old serif type;
scanned legends mix symbols, names and ages in a layout Tesseract can't follow.
A vision model reads them well. Coordinates it returns are approximate, which
is enough here: a label only has to land in (or just above) the right unit.

Backends (env BSGX_VISION): "claude-cli" (default; `claude -p`, the same route
bsg-corpus uses), "openrouter" (OPENROUTER_API_KEY; any vision model on
OpenRouter), "cache" (the replies cached for claude-cli, one's own or those
shared with a release by `tools/caches.py`, and no calls: a question not in
the cache goes unanswered), or "off". BSGX_VISION_MODEL picks the model ("sonnet", "haiku",
or an OpenRouter id like "google/gemini-2.5-flash"). Replies are cached by
image hash + prompt + model, so re-runs cost nothing.
"""

import base64
import contextlib
import fcntl
import hashlib
import json
import os
import re
import subprocess
import threading
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor

import cv2
import httpx
import numpy as np

from . import ages, caches
from .config import CACHE_DIR

BACKEND = os.environ.get("BSGX_VISION", "claude-cli")
CACHE_ONLY = BACKEND == "cache"
_ASKS = "claude-cli" if CACHE_ONLY else BACKEND     # whose replies are looked up
MODEL = os.environ.get("BSGX_VISION_MODEL") or ("sonnet" if _ASKS == "claude-cli" else "google/gemini-2.5-flash")
# How hard the model is asked to think (`claude -p --effort`). Pinned: left
# unset, a call took whatever the account's own Claude Code settings said
# (high, with thinking on, when every reply up to 2026-12-09 was made), and a
# change there would have changed the answers with no record of it.
EFFORT = os.environ.get("BSGX_VISION_EFFORT") or "high"
# What a reply is cached under besides its image and prompt. Replies at "high"
# keep the key they always had; another effort gets its own.
_WHO = f"{_ASKS}:{MODEL}" + ("" if EFFORT == "high" else f":{EFFORT}")
READER = f"{_ASKS}:{MODEL}"     # whose replies a record says it read, cached or not
TIMEOUT_S = 240


def available() -> bool:
    if BACKEND == "off":
        return False
    if CACHE_ONLY:
        return True
    if BACKEND == "openrouter":
        return bool(os.environ.get("OPENROUTER_API_KEY"))
    return subprocess.run(["which", "claude"], capture_output=True).returncode == 0


class UsageLimit(RuntimeError):
    """The model's account is out of usage. A run can't go on without its
    answers, and the notice isn't one: nothing is cached and the run stops."""


# What `claude -p` prints in place of a reply when the subscription's window
# is spent ("You've hit your 5-hour limit · resets 6:30pm").
LIMIT_NOTICE = re.compile(r"\b(hit|reached) your\b.{0,40}\blimit\b|\busage limit\b", re.I)

failed_calls = 0    # calls this process made that got no reply; they are asked again next run
not_cached = 0      # questions BSGX_VISION=cache had no reply for; they went unanswered


def _extract_json(text: str):
    """The JSON value in a reply: the whole of it, or the last complete value
    where there are several (a model that corrects itself writes its first
    answer, then "Wait", then the right one)."""
    text = text.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if m:
        text = m.group(1)
    start = min([i for i in (text.find("["), text.find("{")) if i >= 0], default=-1)
    if start < 0:
        return None
    try:
        return json.loads(text[start:])
    except json.JSONDecodeError:
        pass
    decoder, found, i = json.JSONDecoder(), [], start
    while 0 <= i < len(text):
        try:
            value, end = decoder.raw_decode(text, i)
        except json.JSONDecodeError:
            break    # cut short, or prose with a bracket in it: don't take a piece from inside a value
        found.append(value)
        nxt = [j for j in (text.find("[", end), text.find("{", end)) if j >= 0]
        i = min(nxt) if nxt else -1
    if found:
        return found[-1]
    end = max(text.rfind("]"), text.rfind("}"))
    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return None


def _cached(cache):
    """A cached reply's parsed value. One that didn't parse when it was
    cached is parsed again from its text, so a better parser reaches it."""
    d = json.loads(cache.read_text())
    if d.get("parsed") is None and d.get("raw"):
        return _extract_json(d["raw"])
    return d["parsed"]


MISSING = object()


def _at(where: str, tag: str):
    return CACHE_DIR / "vision" / "at" / hashlib.sha1(f"{where}:{tag}:{_WHO}".encode()).hexdigest()[:24]


def cached_at(where: str, tag: str):
    """The cached reply for the image at `where` (a page fingerprint and a
    region) asked `tag`, or MISSING: lets a caller skip rendering an image
    whose answer is already known. Replies are cached by image bytes; this
    index is filled by `ask_image(..., at=(where, tag))`."""
    index = _at(where, tag)
    if index.exists():
        cache = CACHE_DIR / "vision" / f"{index.read_text().strip()}.json"
        if cache.exists():
            caches.note(index, cache)
            return _cached(cache)
    return MISSING


def ask_image(png: bytes, prompt: str, at: tuple[str, str] | None = None):
    """Ask the vision model about one image; returns parsed JSON or None. A
    reply is found by the image's bytes, else by `at` (see `cached_at`, and
    `_shrink` for a picture made smaller to be shown)."""
    if not available():
        return None
    key = hashlib.sha1(png + prompt.encode() + _WHO.encode()).hexdigest()[:24]
    cache = CACHE_DIR / "vision" / f"{key}.json"
    index = _at(*at) if at else None
    if cache.exists():
        if at:
            index.parent.mkdir(parents=True, exist_ok=True)
            index.write_text(key)
        caches.note(cache, index)
        return _cached(cache)
    if at and (known := cached_at(*at)) is not MISSING:
        return known
    if CACHE_ONLY:
        global not_cached
        not_cached += 1
        return None
    cache.parent.mkdir(parents=True, exist_ok=True)
    with _slot():
        if BACKEND == "openrouter":
            text, cost = _openrouter(png, prompt), None
        else:
            text, cost = _claude_cli(png, prompt, cache.with_suffix(".png"))
    if text is not None and len(text) < 300 and LIMIT_NOTICE.search(text):
        raise UsageLimit(text.strip())
    if text is None:
        # The call failed or timed out: not an answer, so not cached. (It
        # used to be cached as "nothing found", for good.) Its image goes too:
        # the next run writes it again.
        global failed_calls
        failed_calls += 1
        cache.with_suffix(".png").unlink(missing_ok=True)
        return None
    parsed = _extract_json(text)
    cache.write_text(json.dumps({"backend": BACKEND, "model": MODEL, "effort": EFFORT, "cost_usd": cost, "raw": text,
                                 "parsed": parsed}))
    if parsed is not None:
        # The image was written for `claude -p` to read and is not looked at
        # again: a megabyte a call, 10.7 GB after 9,338 of them. It is kept
        # only beside a reply that did not parse, to see what was shown.
        cache.with_suffix(".png").unlink(missing_ok=True)
    if at:
        index.parent.mkdir(parents=True, exist_ok=True)
        index.write_text(key)
    caches.note(cache, index)
    return parsed


@contextlib.contextmanager
def _slot():
    """One of BSGX_VISION_SLOTS (default 6) places to ask the model from,
    shared by every bsgx process on the machine: maps checked in parallel
    each ask from several threads, and an unbounded burst times calls out."""
    slots = max(1, int(os.environ.get("BSGX_VISION_SLOTS", "6")))
    folder = CACHE_DIR / "vision" / "slots"
    folder.mkdir(parents=True, exist_ok=True)
    held = None
    while held is None:
        for i in range(slots):
            f = open(folder / f"{i}.lock", "w")
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                held = f
                break
            except OSError:
                f.close()
        else:
            time.sleep(0.5)
    try:
        yield
    finally:
        fcntl.flock(held, fcntl.LOCK_UN)
        held.close()


# What the model says when the picture was gone before it looked: no answer, though some end in an empty list.
NOT_SEEN = re.compile(r"(?i)(doesn.t|does not|didn.t) exist|no such file|not returning `?\[\]|there( i|.)s no (png|file)|"
                      r"could(n.t| not) (look at|view|open) the (tile|image|file|picture)|could(n.t| not) read the tile")


def _claude_cli(png: bytes, prompt: str, kept) -> tuple[str | None, float | None]:
    # A file of this question's own: two checks asking about one picture at a time shared one, and the first to
    # be answered took it from under the other, whose "the file doesn't exist" was kept as "nothing found"
    # (95 replies, found 2026-12-25).
    path = kept.with_name(f"{kept.stem}-{os.getpid()}-{threading.get_ident()}.png")
    path.write_bytes(png)
    # Only the Read tool, and none of the account's MCP servers, skills or
    # commands: their descriptions rode along on every call, about 100,000
    # tokens of context for a one-image question against 10,000 without
    # them, which is what spent a 5-hour window in the middle of a run.
    cmd = ["claude", "-p", f"Read the image file {path}. {prompt}", "--allowedTools", "Read", "--tools", "Read",
           "--strict-mcp-config", "--disable-slash-commands", "--output-format", "json", "--model", MODEL,
           "--effort", EFFORT]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT_S, cwd=str(path.parent))
        reply = json.loads(out.stdout)
    except (subprocess.TimeoutExpired, json.JSONDecodeError):
        return None, None
    finally:
        path.replace(kept)
    text = reply.get("result")
    if reply.get("is_error") and not (isinstance(text, str) and LIMIT_NOTICE.search(text)):
        return None, None    # an error from the service, not the model's answer
    if isinstance(text, str) and NOT_SEEN.search(text) and not _extract_json(text):
        return None, None
    return text, reply.get("total_cost_usd")


def _openrouter(png: bytes, prompt: str) -> str | None:
    body = {"model": MODEL, "messages": [{"role": "user", "content": [
        {"type": "text", "text": prompt},
        {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(png).decode()}},
    ]}]}
    try:
        r = httpx.post("https://openrouter.ai/api/v1/chat/completions", json=body, timeout=TIMEOUT_S,
                       headers={"Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}"})
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    except (httpx.HTTPError, KeyError, IndexError):
        return None


STRIP_LABELS = (
    "It is a strip from a geologic cross section, straightened so the section runs left to right with "
    "the land surface near the top. List every map-unit label printed in it: short symbols such as "
    "'Cs', 'Ok', 'ARc', 'Xgn' (keep the exact letters; write the Cambrian glyph as 'Ꞓ' and the Archean ligature as 'AR'). Ignore place "
    "names, words and numbers. Reply with ONLY a JSON array of {\"text\": str, \"x\": int, \"y\": int}, "
    "each label's centre in pixels of that image. If the text is upside down, still give positions in "
    "the image as shown.")

POINTED_LABELS = (
    "It is part of a geologic cross section, with the land surface near the top. List every map-unit label "
    "printed in it: short symbols such as 'Jk', 'TRc', 'Xfg', 'Qal' (keep the exact letters; write the Triassic "
    "ligature as 'TR', the Pennsylvanian one as 'IP' and the Cambrian glyph as 'Ꞓ'). For each give the point in "
    "the rock unit it names: where a leader line runs from the label, the far end of the leader; where the "
    "label is printed inside the unit, the label's centre; where it stands just above the land surface with "
    "no leader, the point on the land surface right under it. Ignore place names, words and numbers. Reply "
    "with ONLY a JSON array of {\"text\": str, \"x\": int, \"y\": int}, in pixels of that image.")

LEGEND = (
    "It is the legend of a geologic map. List every map unit (a coloured or patterned box with a symbol in "
    "it and a name under or beside it): its symbol exactly as printed, its name, the short description in "
    "parentheses if any, and its age as the legend gives it (a bracket or heading such as 'Cambrian'; for "
    "symbols starting with the Archean 'AR' ligature, 'Archean'; null if none). Write the Cambrian glyph as "
    "'Ꞓ' and the Archean ligature as 'AR'. Skip faults, section lines and other non-unit symbols. Reply with "
    "ONLY a JSON array of {\"symbol\": str, \"name\": str, \"description\": str|null, \"age\": str|null}.")


DMU = (
    "It is a page of the text published with a geologic map, from its description of map units. List every "
    "map unit described on this page: its map symbol exactly as printed (in the margin beside the entry, or "
    "at its start), its name, and its age as the entry gives it (in parentheses after the name; else the "
    "heading the unit is under; null if none). Write the Cambrian glyph as 'Ꞓ' and the Archean ligature as "
    "'AR'. Leave out a unit whose symbol is not printed on this page, and words that only begin a line. If "
    "the page describes no map units, reply []. Reply with ONLY a JSON array of "
    "{\"symbol\": str, \"name\": str, \"age\": str|null}.")


# ---------------------------------------------------------------- packing
# Vision models downscale big images (Claude: long side 1568 px, ~1.15 MP), and a
# 14 in strip is 4,000 px long and 200 px tall. Cut long images into overlapping
# pieces and stack them, so the labels keep their size.

STRIP_SHEET = (
    "It was cut from a map sheet of a U.S. Geological Survey folio of about 1900 and straightened. Such sheets have "
    "geologic cross sections laid along their lines on the map: a strip with blank paper (sky) over an uneven land "
    "surface, and under it a body of rock drawn in colours or patterns down to a straight lower edge. (1) Say what "
    "the picture mostly shows: 'section' for such a strip, 'map' for a piece of the map itself (contour lines, "
    "streams, roads, towns) with no section in it, 'margin' for the sheet's margin, its neat line, a legend or blank "
    "paper. (2) For a section, say whether it is the right way up as shown, the sky over the rock and its lettering "
    "upright: true or false. (3) List each piece of lettering that says how high a level line of the section is, such as "
    "'Sea level', '2500 feet above sea level', \"5300' above sea level\" or '1000 feet below sea level', printed "
    "along the lower edge, under it or beside an end of the strip: its text as printed, that height in feet (0 for sea level, negative "
    "below it) and the y pixel of the level line it belongs to, with the x pixel of the lettering. Do not guess: "
    "only what is printed. Reply with ONLY a JSON object {\"what\": \"section\"|\"map\"|\"margin\", \"upright\": "
    "true|false|null, \"levels\": [{\"text\": str, \"feet\": number, \"x\": int, \"y\": int}]}.")

MAX_SIDE = 1560
MAX_PIXELS = 1_150_000
GAP = 24


def _fit(h: int, w: int) -> float:
    """By what factor a picture `h` by `w` is shown smaller."""
    return min(1.0, MAX_SIDE / max(h, w), (MAX_PIXELS / (h * w)) ** 0.5)


def _shrink(img: np.ndarray) -> tuple[np.ndarray, float, str | None]:
    """`img` made small enough to show the model, by what factor, and a
    fingerprint of it as it was before, with the size it was made (None where
    it was small enough). A reply is looked up by that where the picture shown
    isn't in the cache: `cv2.resize` rounds a pixel differently here and there
    on another kind of processor, and games-1 missed the readings of pictures
    that were the Mac's until they were shrunk (LESSONS.md)."""
    h, w = img.shape[:2]
    f = _fit(h, w)
    if f == 1.0:
        return img, f, None
    size = (int(w * f), int(h * f))
    before = hashlib.sha1(np.ascontiguousarray(img).tobytes()).hexdigest()
    return cv2.resize(img, size, interpolation=cv2.INTER_AREA), f, f"shrunk:{before}:{w}x{h}:{size[0]}x{size[1]}"


def _ask_shrunk(img: np.ndarray, prompt: str, before: str | None):
    """`ask_image` of a picture `_shrink` made, or one drawn on since: then
    `before` says what was drawn too."""
    return ask_image(_png(img), prompt, at=(before, prompt) if before else None)


def _pack(img: np.ndarray, piece: int, overlap: int, along_x: bool):
    """Cut `img` into pieces `piece` px long (with `overlap`) along x (stacked
    vertically) or along y (laid side by side). Returns the packed image, a
    function mapping packed (x, y) back to `img` (x, y), the number of pieces,
    and what the packed image was before it was shrunk (`_shrink`)."""
    h, w = img.shape[:2]
    length = w if along_x else h
    step = max(1, piece - overlap)
    starts = list(range(0, max(1, length - overlap), step)) or [0]
    if along_x:
        out = np.full((len(starts) * (h + GAP) - GAP, min(piece, w), 3), 255, np.uint8)
        for i, a in enumerate(starts):
            part = img[:, a:a + piece]
            out[i * (h + GAP):i * (h + GAP) + h, :part.shape[1]] = part
    else:
        out = np.full((min(piece, h), len(starts) * (w + GAP) - GAP, 3), 255, np.uint8)
        for i, a in enumerate(starts):
            part = img[a:a + piece]
            out[:part.shape[0], i * (w + GAP):i * (w + GAP) + w] = part
    out, f, before = _shrink(out)

    def back(x: float, y: float) -> tuple[float, float]:
        x, y = x / f, y / f
        if along_x:
            i = min(len(starts) - 1, max(0, int(y // (h + GAP))))
            return starts[i] + x, y - i * (h + GAP)
        i = min(len(starts) - 1, max(0, int(x // (w + GAP))))
        return x - i * (w + GAP), starts[i] + y

    return out, back, len(starts), before


def _png(img: np.ndarray) -> bytes:
    ok, buf = cv2.imencode(".png", cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
    return buf.tobytes()


def strip_labels(img: np.ndarray, ask: str = STRIP_LABELS) -> list[dict] | None:
    """Unit labels on a straightened strip, as {"text", "x", "y"} in `img` pixels.
    None when no vision backend is available."""
    if not available():
        return None
    h, w = img.shape[:2]
    piece = min(w, 1400)
    packed, back, n, before = _pack(img, piece, overlap=min(160, piece // 4), along_x=True)
    ph, pw = packed.shape[:2]
    prompt = (f"The image ({pw}x{ph} px) shows one long strip cut into {n} piece(s), stacked top to bottom "
              f"with white gaps; pieces overlap a little. " + ask) if n > 1 else \
        f"The image is {pw}x{ph} px. " + ask
    got = _ask_shrunk(packed, prompt, before)
    if not isinstance(got, list):
        return []
    out = []
    for g in got:
        try:
            x, y = back(float(g["x"]), float(g["y"]))
            text = symbol(g["text"])   # unit symbols have no spaces ("AR c" = ARc)
        except (KeyError, TypeError, ValueError):
            continue
        # pieces overlap: drop a second reading of the same label
        if text and not any(o["text"] == text and abs(o["x"] - x) < 40 and abs(o["y"] - y) < 30 for o in out):
            out.append({"text": text, "x": x, "y": y})
    return out


def strip_sheet(img: np.ndarray) -> dict | None:
    """What a strip cut from a folio's section sheet is, whether it is the
    right way up, and the heights lettered along it: {"what", "upright",
    "levels": [{"text", "feet", "x", "y"}]} in `img` pixels. None without a
    backend or an answer."""
    if not available():
        return None
    piece = min(img.shape[1], 1400)
    packed, back, n, before = _pack(img, piece, overlap=min(160, piece // 4), along_x=True)
    ph, pw = packed.shape[:2]
    got = _ask_shrunk(packed, (f"The image ({pw}x{ph} px) shows one long strip cut into {n} pieces, stacked top to bottom with white "
                               f"gaps; pieces overlap a little. " if n > 1 else f"The image is {pw}x{ph} px. ") + STRIP_SHEET, before)
    if not isinstance(got, dict):
        return None
    levels = []
    for g in got.get("levels") or []:
        try:
            x, y = back(float(g["x"]), float(g["y"]))
            levels.append({"text": str(g["text"]), "feet": float(g["feet"]), "x": x, "y": y})
        except (KeyError, TypeError, ValueError):
            continue
    return {"what": got.get("what"), "upright": got.get("upright"), "levels": levels}


def section_labels(img: np.ndarray, pointed: bool = False) -> list[dict] | None:
    """Unit labels on a section's frame image, as {"text", "x", "y"} in `img`
    pixels. A frame is taller than a folio strip, so few pieces stack before
    the model shrinks them: it is read in chunks, each as many full-size
    pieces as fit. With `pointed`, each label's position is the point in the
    unit it names (the far end of its leader line, or the surface under a
    label standing above the ground), not where the letters are. None without
    a backend."""
    if not available():
        return None
    h, w = img.shape[:2]
    piece, overlap = 1400, 160
    n = max(1, MAX_SIDE // (h + GAP))                 # pieces that stack without shrinking
    chunk = n * (piece - overlap) + overlap
    out: list[dict] = []
    for a in range(0, max(1, w - overlap), chunk - overlap):
        got = strip_labels(img[:, a:a + chunk], POINTED_LABELS if pointed else STRIP_LABELS)
        for g in got or []:
            x = g["x"] + a
            if not any(o["text"] == g["text"] and abs(o["x"] - x) < 40 and abs(o["y"] - g["y"]) < 30 for o in out):
                out.append({"text": g["text"], "x": x, "y": g["y"]})
    return out


SECTION_SCALE = (
    "It is one end of a geologic cross section, cut from a map plate. Read the section's vertical "
    "(elevation) scale at this end, if there is one: a vertical line or column of tick labels beside the "
    "drawing, numbered in feet, meters, kilometers or thousands of feet (as printed, e.g. '4000', '1,000', "
    "'4060'', '2'), often with 'Sea level' for 0 and negative numbers below it. Give the x pixel of the "
    "scale's vertical line (or of the tick labels' inner edge if no line is drawn), the unit ('feet', "
    "'meters', 'kilometers' or 'thousands of feet', as printed or as the numbers make plain), and every tick "
    "label: its value as a number (Sea level as 0, below it negative) and the y pixel of its tick. Do not "
    "read numbers that are not elevation ticks (distances along the section, well depths, years). Reply "
    "with ONLY a JSON array of {\"x\": int, \"unit\": str, \"ticks\": [{\"value\": number, \"y\": int}]} "
    "(one entry per scale; usually one), or [] if this end has no vertical scale.")

SCALE_UNITS = {"feet": ("ft", 1.0), "foot": ("ft", 1.0), "ft": ("ft", 1.0), "meters": ("m", 1.0),
               "metres": ("m", 1.0), "m": ("m", 1.0), "kilometers": ("m", 1000.0), "kilometres": ("m", 1000.0),
               "km": ("m", 1000.0), "thousands of feet": ("ft", 1000.0)}


def section_scale(img: np.ndarray) -> list[dict] | None:
    """The vertical scales a vision model reads on one end of a section:
    [{"x", "unit" ("ft" | "m"), "ticks": [(value in that unit, y)]}] in `img`
    pixels, kilometers and thousands of feet multiplied out. None without a
    backend. For a section the vision model boxed whose ticks OCR does not
    read as an axis (section._end_axis): ticks every 20 ft (PP 401), labels
    in kilometers (OF-99-533-B), two labels and METERS (SIM-2892), faint
    print."""
    if not available():
        return None
    h, w = img.shape[:2]
    got = ask_image(_png(img), f"The image is {w}x{h} px. " + SECTION_SCALE)
    if not isinstance(got, list):
        return []
    out = []
    for g in got:
        try:
            unit, times = SCALE_UNITS[str(g.get("unit") or "feet").strip().lower()]
            ticks = [(float(t["value"]) * times, float(t["y"])) for t in g.get("ticks") or []]
            out.append({"x": float(g["x"]), "unit": unit, "ticks": ticks})
        except (KeyError, TypeError, ValueError):
            continue
    return out


ROCK_NAMES = (
    "It is a piece of a geologic cross section, cut from a map plate. Some bodies of rock in it are named in "
    "words printed on the drawing instead of by a short symbol: 'Jurassic rocks, undivided', 'Dakota Formation', "
    "'Pre-Mississippian rocks', 'Tropic Shale'. Read every such name. Give each as printed, its lines joined into "
    "one with single spaces, with the capitals and commas it has; if a symbol is printed with it in parentheses, "
    "give that apart. A name that is cut off by the edge of the image: leave it out. For each, give the pixel "
    "position of a point inside the body of rock it names: the middle of the words where they are printed in the "
    "body, or the far end of the leader line or arrow where they stand outside it. A name printed twice is two "
    "entries. Do not give: unit symbols alone (Kd, Qal); names of faults, folds, places, streams or wells; coal "
    "beds and coal zones; notes and sentences about the section; names of a line or surface and not of a body "
    "('Top of Navajo Sandstone', 'Base of ...', 'Potentiometric surface'). Reply with ONLY a JSON array of "
    "{\"name\": str, \"symbol\": str or null, \"x\": int, \"y\": int}, or [] if there are none.")


def rock_names(img: np.ndarray) -> list[dict] | None:
    """Bodies of rock named in words on a piece of a section, as {"name",
    "symbol" (printed with it, or None), "x", "y"} in `img` pixels. None
    without a backend."""
    if not available():
        return None
    h, w = img.shape[:2]
    got = ask_image(_png(img), f"The image is {w}x{h} px. " + ROCK_NAMES)
    out = []
    for g in got if isinstance(got, list) else []:
        try:
            name = re.sub(r"\s+", " ", str(g["name"])).strip(" .,;")
            if name:
                out.append({"name": name, "symbol": symbol(g["symbol"]) if g.get("symbol") else None,
                            "x": float(g["x"]), "y": float(g["y"])})
        except (KeyError, TypeError, ValueError):
            continue
    return out


def legend_entries(img: np.ndarray, dpi: int = 200) -> list[dict] | None:
    """Legend entries read from a (tall) legend column image.

    Two reads. The whole column in one image gives names, descriptions and
    ages (age brackets span many entries, so they need the whole column), but
    is downscaled enough to misread small symbols (Ꞓsh as Ꞓsb). Then each
    piece at full resolution gives each box's symbol and where the box is; its
    symbols win, and the box gives the unit's legend color."""
    if not available():
        return None
    h, w = img.shape[:2]
    # side by side pieces about as tall as the packed image is wide
    n = max(1, int(round((h / max(w, 1)) ** 0.5)))
    piece = int(np.ceil(h / n)) + 120
    packed, _, n, before = _pack(img, piece, overlap=120 if n > 1 else 0, along_x=False)
    prompt = (f"The image shows one tall legend column cut into {n} piece(s), laid left to right in reading "
              f"order; pieces overlap a little, so list each unit once. " if n > 1 else "") + LEGEND
    got = _ask_shrunk(packed, prompt, before)
    if not isinstance(got, list):
        return []
    entries: list[dict] = []
    for g in got:
        if isinstance(g, dict) and g.get("symbol"):
            entries.append({"symbol": symbol(g["symbol"]), "name": g.get("name") or None,
                            "age": g.get("age") or None, "description": g.get("description") or None,
                            "fill": None, "source": "vision"})

    boxes = _legend_boxes(img, dpi)
    used = set()
    for e in entries:
        key = _name_key(e["name"])
        for i, b in enumerate(boxes):
            bk = _name_key(b["name"])
            if i not in used and key and bk and (key == bk or key.startswith(bk) or bk.startswith(key)):
                used.add(i)
                best = _better_symbol(e["symbol"], b["symbol"])
                if best != e["symbol"]:
                    e["symbol_first_read"] = e["symbol"]
                    e["symbol"] = best
                e["fill"] = b["fill"]
                break
    for i, b in enumerate(boxes):
        if i not in used and not any(_name_key(e["name"]) == _name_key(b["name"]) for e in entries):
            entries.append({"symbol": b["symbol"], "name": b["name"], "age": None, "description": None,
                            "fill": b["fill"], "source": "vision"})
    seen: dict[str, dict] = {}
    for e in entries:
        seen.setdefault(e["symbol"], ages.settled(e))
    return list(seen.values())


def dmu_entries(img: np.ndarray) -> list[dict] | None:
    """Map units described on one page of a map's text (its description of
    map units), as legend entries without colors; None without a backend."""
    if not available():
        return None
    got = ask_image(_png(img), DMU)
    if not isinstance(got, list):
        return []
    return [ages.settled({"symbol": symbol(g["symbol"]), "name": g.get("name") or None, "age": g.get("age") or None,
                          "description": None, "fill": None})
            for g in got if isinstance(g, dict) and g.get("symbol") and g.get("name")]


def symbol(text) -> str:
    """A map-unit symbol as read by a model, normalized: no spaces, no stray
    diacritics (an italic g read as ġ), the turned-R Triassic ligature as R, and
    the whole ligature as TR where the model writes it as one letter (Ћ)."""
    s = unicodedata.normalize("NFKD", re.sub(r"\s+", "", str(text or "")))
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return unicodedata.normalize("NFC", s.replace("ᴚ", "R").replace("Ћ", "TR"))


def _better_symbol(whole: str, box: str) -> str:
    """The symbol to keep when the whole-column read and the full-resolution box
    read disagree. The box read sees more pixels, but drops ligatures (ARc as
    Rc) and loses case (TRb as Trb)."""
    if whole.lower() == box.lower():
        return whole
    if whole.endswith(box) or box.endswith(whole):
        return max(whole, box, key=len)
    return box


def _name_key(name) -> str:
    return re.sub(r"[^a-z]", "", str(name or "").lower())


def _legend_boxes(img: np.ndarray, dpi: int) -> list[dict]:
    """Symbol, name and swatch color of each legend box, from full-resolution
    pieces of the column."""
    h, w = img.shape[:2]
    piece, overlap = min(h, 1400), 220
    starts = list(range(0, max(1, h - overlap), piece - overlap)) or [0]
    from .raster import below_paper, near_grey

    ink = below_paper(img, 90, 110) & near_grey(img, 90)
    out = []
    for a in starts:
        part = img[a:a + piece]
        part, f, before = _shrink(part)
        got = _ask_shrunk(part, f"The image is {part.shape[1]}x{part.shape[0]} px. " + LEGEND_BOXES, before)
        for g in got if isinstance(got, list) else []:
            try:
                sym = symbol(g["symbol"])
                x, y = float(g["x"]) / f, float(g["y"]) / f + a
            except (KeyError, TypeError, ValueError):
                continue
            if not sym or any(o["symbol"] == sym and abs(o["y"] - y) < 0.3 * dpi for o in out):
                continue
            # the swatch's color: its middle, without the symbol's ink
            x0, x1 = int(max(0, x - 0.12 * dpi)), int(min(w, x + 0.12 * dpi))
            y0, y1 = int(max(0, y - 0.07 * dpi)), int(min(h, y + 0.07 * dpi))
            px = img[y0:y1, x0:x1][~ink[y0:y1, x0:x1]]
            fill = (np.median(px, axis=0) / 255.0).round(4).tolist() if len(px) > 20 else None
            out.append({"symbol": sym, "name": g.get("name"), "x": x, "y": y, "fill": fill})
    return out


LEGEND_BOXES = (
    "It is part of a geologic map legend. For every map-unit box in it (a coloured or patterned rectangle "
    "with a symbol printed inside), give the symbol exactly as printed inside the box (write the Cambrian "
    "glyph as 'Ꞓ' and the Archean ligature as 'AR'), the unit name printed under or beside the box, and the "
    "centre of the box in pixels of this image. Skip boxes cut off by the image's top or bottom edge. Reply "
    "with ONLY a JSON array of {\"symbol\": str, \"name\": str, \"x\": int, \"y\": int}.")


SWATCH_LEGEND = (
    "It is part of the description of map units of a geologic map. Each map unit has a coloured or patterned "
    "box with its symbol printed in it and, beside the box, its name (in bold) followed by a description. A "
    "red number is printed just left of each box. Headings between the units give their age ('Quaternary "
    "Deposits', 'Cretaceous Rocks'). List, in reading order, every heading and every numbered box: a heading "
    "as {\"heading\": str}; a box as {\"n\": int, \"symbol\": str, \"name\": str|null}, with the symbol "
    "exactly as printed inside the box (write the Triassic ligature as 'TR', the Pennsylvanian one as 'IP' and "
    "the Cambrian glyph as 'Ꞓ') and the unit's name as printed beside it, without its description (null if "
    "the box has no name of its own beside it). Reply with ONLY a JSON array.")


def swatch_legend(img: np.ndarray, boxes: list[tuple], dpi: int = 150, under: bool = False) -> dict | None:
    """What a model reads at known legend boxes in a legend column image: for
    each box (x0, y0, x1, y1 in `img` pixels) its symbol and name, and the
    age heading it stands under, as {"i", "symbol", "name", "heading"} with
    `i` the box's index, and the last heading read (the next column carries
    on under it). For legends whose boxes are vector rectangles but
    whose text is not a text layer (UGS M-180: outlined type), where
    Tesseract reads about half the symbols in the boxes.

    The boxes are numbered on the image so the model's answers can be tied to
    them; the column is read in chunks at full resolution. None without a
    backend."""
    if not available():
        return None
    vis = img.copy()
    for i, (x0, y0, x1, y1) in enumerate(boxes, start=1):
        cv2.putText(vis, str(i), (max(0, int(x0) - 16 - 12 * len(str(i))), int((y0 + y1) / 2) + 6),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (215, 0, 0), 2)
    h = vis.shape[0]
    chunk, overlap = int((12 if dpi <= 150 else 9) * dpi), int(1.0 * dpi)   # as tall as two full-size pieces
    out: dict[int, dict] = {}
    heading = None
    for a in range(0, max(1, h - overlap), chunk - overlap):
        part = vis[a:a + chunk]
        packed, _, n, before = _pack(part, int(np.ceil(part.shape[0] / 2)) + 100, overlap=100, along_x=False)
        prompt = (f"The image shows one tall column cut into {n} piece(s), laid left to right in reading order; "
                  f"pieces overlap a little, so list each numbered box once. " if n > 1 else "") + SWATCH_LEGEND
        if under:   # NCGS quads: the name is centered under its box, not beside it
            prompt += " In this legend each unit's name is printed under its box, centred, with the description under that."
        got = _ask_shrunk(packed, prompt, before)
        for g in got if isinstance(got, list) else []:
            if not isinstance(g, dict):
                continue
            if g.get("heading"):
                heading = str(g["heading"]).strip()
                continue
            try:
                i = int(g["n"])
            except (KeyError, TypeError, ValueError):
                continue
            sym = symbol(g.get("symbol"))
            if 1 <= i <= len(boxes) and sym and i not in out:
                out[i] = {"i": i - 1, "symbol": sym, "name": (g.get("name") or None), "heading": heading}
    return {"boxes": [out[i] for i in sorted(out)], "heading": heading}


# ---------------------------------------------------------------- faults

FAULTS_FIND = (
    "List every FAULT drawn in it: a line along which the rock layers are displaced. Faults cut across the "
    "layering; they may be straight or sweep and curve (flattening with depth, bending along a thrust), may run "
    "past the section's base or above the land surface, and are often marked with half-arrows showing the "
    "movement. Do NOT list contacts between units, the land surface, thin rock bands or dikes (they carry unit "
    "labels), patterns inside units, or the section's border. For each fault give 3 to 10 points along it, in "
    "order from one end to the other, close enough together to follow its shape (one entry per piece if a fault "
    "runs into another piece). Reply with ONLY a JSON array of "
    "{\"points\": [[x, y], ...], \"arrows\": bool}, in pixels of this image; reply [] if there are none.")

FAULTS_VERIFY = (
    "Numbered magenta lines mark candidate faults. Say what the printed line under each one is: \"fault\" "
    "only if it displaces or cuts off the rock layers, or carries half-arrows showing movement, or runs past "
    "the section's base or above the land surface; \"band\" if it is a thin rock unit (a pair of parallel "
    "lines, or a dark strip, usually with a unit symbol printed where it reaches the land surface); "
    "\"contact\" if it is a boundary between two units that follows or wraps the layering, or the edge of an "
    "intrusive body; \"blank edge\" if it is the edge of a blank (unshaded) area; otherwise \"other\". "
    "Reply with ONLY a JSON array of {\"n\": int, \"kind\": str, \"why\": str}.")

LEGEND_FAULTS = (
    "It is part of a geologic map legend. Does it include a symbol for faults (a line symbol labelled fault, "
    "faults, thrust fault, or similar)? Reply with ONLY a JSON object {\"faults\": bool}.")


def legend_has_faults(img: np.ndarray) -> bool | None:
    """Whether a legend column lists a fault symbol (None without a backend)."""
    if not available():
        return None
    packed, _, n, before = _pack(img, int(np.ceil(img.shape[0] / max(1, round((img.shape[0] / max(img.shape[1], 1)) ** 0.5))))
                         + 120, overlap=120, along_x=False)
    got = _ask_shrunk(packed, LEGEND_FAULTS, before)
    return bool(got.get("faults")) if isinstance(got, dict) else None


# A long or large drawing is shown to the model much smaller than it was rendered,
# and under this many dots an inch of the page it misses most of its faults. Of 78
# marked by eye on six such drawings (sources/fault_marks.json) the whole picture
# gave 19, pieces at FAULTS_PIECE_DPI 56; where the model sees 150 or more, the
# whole picture finds them and pieces gain nothing (FAULT_PLAN.md).
FAULTS_LEAST_DPI = 150
FAULTS_PIECE_DPI = 200


def find_faults(img: np.ndarray, dpi: int | None = None, rock: tuple | None = None) -> list[dict] | None:
    """Faults in a section image (land surface up): a listing pass, then a
    check of each candidate drawn back onto the image. Returns guide polylines
    in `img` pixels, {"points", "arrows", "why", "from", "unsure"} (unsure: the
    check left it out of its answer); None without a backend.

    `img` was rendered at `dpi`, and `rock` is the box (x0, y0, x1, y1) of it
    where rock is drawn. Where the whole picture would be shown under
    FAULTS_LEAST_DPI, the box is asked about in pieces instead. A fault in two
    pieces then comes back twice (`lines.vision_faults` joins them).

    A first pass alone confirms straight contacts and the edges of blank areas
    as faults; the check, against what makes a line a fault, drops most of
    those. Callers should only ask where the map's legend has a fault symbol.
    """
    if not available():
        return None
    if dpi and rock and dpi * _faults_shown(*img.shape[:2]) < FAULTS_LEAST_DPI:
        unanswered = not_cached
        found = _faults_in_pieces(img, dpi, rock)
        # with cached replies only, a drawing read whole before is still read so
        if found is not None and not (CACHE_ONLY and not_cached > unanswered):
            return found
    return _faults_in_one(img)


def _faults_shown(h: int, w: int) -> float:
    """By what factor the whole picture of a drawing `h` by `w` is shown to the model
    (`_faults_in_one`: cut along its length into pieces stacked one under another)."""
    piece = min(w, 1400)
    n = len(_starts(w, piece, min(160, piece // 4)))
    return _fit(n * (h + GAP) - GAP, piece)


def _starts(length: int, piece: int, overlap: int = 160) -> list[int]:
    """Where pieces `piece` long begin, to cover `length` with `overlap`."""
    return [0] if piece >= length else list(range(0, length - overlap, piece - overlap))


def _faults_in_pieces(img: np.ndarray, dpi: int, rock: tuple) -> list[dict] | None:
    """`find_faults` of the box `rock`, cut into pieces at FAULTS_PIECE_DPI, none
    so large that it is shown smaller; None where there is no box to speak of."""
    h, w = img.shape[:2]
    # outward to whole 50 px, so that a polygon moved a little asks nothing again
    x0, y0 = (max(0, int(v // 50) * 50) for v in rock[:2])
    x1, y1 = (min(n, int(-(-v // 50)) * 50) for v, n in zip(rock[2:], (w, h)))
    if x1 - x0 < 50 or y1 - y0 < 50:
        return None
    f = min(1.0, FAULTS_PIECE_DPI / dpi)
    crop = cv2.resize(img[y0:y1, x0:x1], None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
    ch, cw = crop.shape[:2]
    tw, th = (min(1400, MAX_PIXELS // ch), ch) if ch <= 1100 else (1400, 800)
    # each piece is found again by what it was before it was made smaller, as a shrunk picture is (`_shrink`)
    whole = hashlib.sha1(np.ascontiguousarray(img[y0:y1, x0:x1]).tobytes()).hexdigest()
    parts = [(crop[b:b + th, a:a + tw], x0 + a / f, y0 + b / f, f"piece:{whole}:{cw}x{ch}:{a},{b}:{tw}x{th}")
             for b in _starts(ch, th) for a in _starts(cw, tw)]
    with ThreadPoolExecutor(6) as pool:
        replies = list(pool.map(lambda part: _faults_in_one(part[0], part[3]), parts))
    return [g | {"points": [(x / f + ax, y / f + ay) for x, y in g["points"]]}
            for (_, ax, ay, _), found in zip(parts, replies) for g in found or []]


def _faults_in_one(img: np.ndarray, at: str | None = None) -> list[dict]:
    """`find_faults` of one picture, however small it must be shown; `at` says
    what a picture made smaller elsewhere was made of."""
    h, w = img.shape[:2]
    piece = min(w, 1400)
    packed, back, n, before = _pack(img, piece, overlap=min(160, piece // 4), along_x=True)
    before = before or at
    ph, pw = packed.shape[:2]
    intro = (f"The image ({pw}x{ph} px) shows one long geologic cross section cut into {n} piece(s), stacked top "
             f"to bottom with white gaps; pieces overlap a little. " if n > 1 else
             f"The image ({pw}x{ph} px) is a geologic cross section. ")
    got = _ask_shrunk(packed, intro + FAULTS_FIND, before)
    cands = []
    for g in got if isinstance(got, list) else []:
        try:
            pts = [(int(p[0]), int(p[1])) for p in g["points"]]
        except (KeyError, TypeError, ValueError, IndexError):
            continue
        if len(pts) >= 2:
            cands.append({"points": pts, "arrows": bool(g.get("arrows"))})
    if not cands:
        return []
    vis = packed.copy()
    for i, c in enumerate(cands, start=1):
        cv2.polylines(vis, [np.array(c["points"], np.int32)], False, (255, 0, 255), 2)
        top = min(c["points"], key=lambda p: p[1])
        cv2.putText(vis, str(i), (top[0] + 4, top[1] + 12), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 0, 200), 2)
    verdicts = _ask_shrunk(vis, f"The image shows a geologic cross section (in {n} stacked piece(s)). " + FAULTS_VERIFY,
                           before and f"{before}:{json.dumps([c['points'] for c in cands])}")
    said = {}
    for v in verdicts if isinstance(verdicts, list) else []:
        try:
            said[int(v["n"])] = (str(v.get("kind", "")).strip().lower(), str(v.get("why") or ""))
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
    # The check now and then leaves a number out of its answer (numbers are
    # written over one another where lines meet): what the listing said of that
    # line stands, where the check answered for at least half of them
    answered = 2 * sum(i in said for i in range(1, len(cands) + 1)) >= len(cands)
    unsaid = ("fault" if answered else "", "")
    keep = {i: why for i in range(1, len(cands) + 1) for kind, why in [said.get(i, unsaid)] if kind == "fault"}
    out = []
    for i, c in enumerate(cands, start=1):
        if i in keep:
            # which picture and which row of it: what one row lists as two are two faults (`lines._merge_guides`)
            row = int(np.median([y for _, y in c["points"]]) // (h + GAP))
            out.append({"points": [back(x, y) for x, y in c["points"]], "arrows": c["arrows"], "why": keep[i],
                        "from": (at, row), "unsure": i not in said})
    return out
