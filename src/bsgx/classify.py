"""Decisions asked of a decision model (Cloudflare's Clef), which answers a
fixed choice with a probability for each option. Each use has its question,
its threshold and a file of cases with known answers it is tested on
(`tools/decisions.py`, sources/decisions/<use>.json):

- `drawing`: what kind of drawing a scanned section is (`drawing_kind`).
- `sections`: whether a frame found as a section is a cross section at all,
  or a stratigraphic column, a well log, a map, a legend (`is_section`).

**drawing.** Coloured, patterned (black and white, each unit in a fill
pattern of its own), drawn with form lines (black and white, dashes
following bedding or foliation inside units divided by contacts), or a plain
line drawing. The polygons of a scanned section are made one way for colour and another
for a line drawing, and a black-and-white drawing whose units are patterns
needs a third (`regions.texture_regions`). Colour can be told from the
pixels; a patterned drawing can't be told from a plain one by anything in
them that was tried (VECTORIZING.md, step 4), and a decision model tells
them apart at a glance: Cloudflare's Clef-2 called 24 sections of known kind
right, twice, the true kind at 0.80 to 0.99. Form lines are asked apart
because they are patterns too, and asked only three ways Clef called the
North Carolina quadrangles' foliation patterned (0.88 to 0.94), where read
by texture a unit came apart at every fold. Asked four ways they are 0.13
to 0.69 patterned, the unit-patterned sections 0.82 to 0.97, and only
OF-93-391 A, form lines with a brick-patterned band, over 0.8 among the
others (PLAN.md, 2026-12-12).

Optional. Settings (environment):

- BSGX_CLASSIFIER: "clef" (ask Cloudflare Workers AI), "cache" (cached
  replies only, no calls: a question not in the cache goes unanswered), or
  "off". Default: "clef" when Cloudflare credentials are set, else "off";
  off, the pipeline decides as it did without it.
- BSGX_CLASSIFIER_MODEL: the Clef model (default "clef-2").
- BSGX_CLASSIFIER_USES: which uses are asked, comma-separated (default all of
  USES).
- CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN: a token with Workers AI
  permission. CLOUDFLARE_API_TOKEN=wrangler takes the login of Wrangler,
  Cloudflare's command line (run `wrangler whoami` to refresh it).

Replies are cached under CACHE_DIR/classify/ by images + question + model
and listed for the reviewers' pack (`caches.note`), as the vision model's
are. A section is sent as up to four pieces of about a megapixel each (Clef
scales larger images down, and a pattern's stipple goes with it).
"""

import base64
import fcntl
import hashlib
import json
import math
import os
import subprocess
import time
import tomllib
from pathlib import Path

import cv2
import httpx
import numpy as np
import pymupdf

from . import caches
from .config import CACHE_DIR, USER_AGENT
from .raster import render

_TOKEN_ENV = os.environ.get("CLOUDFLARE_API_TOKEN")
ACCOUNT = os.environ.get("CLOUDFLARE_ACCOUNT_ID")
BACKEND = os.environ.get("BSGX_CLASSIFIER") or ("clef" if _TOKEN_ENV and ACCOUNT else "off")
MODEL = os.environ.get("BSGX_CLASSIFIER_MODEL") or "clef-2"
READER = f"cloudflare:{MODEL}"
USES = ("drawing", "sections")
ON = {u.strip() for u in (os.environ.get("BSGX_CLASSIFIER_USES") or ",".join(USES)).split(",") if u.strip()}
PATTERNED_AT = 0.8          # the probability of "patterned" at which a section is read as patterned
DPI = 150
PIECE_PX = 1.0e6            # Clef reads an image at about a megapixel
MAX_PX = 4.0e6              # four pieces

QUESTION = {"kind": {
    "type": "choice",
    "instructions": "How are the rock units of this geologic cross section drawn and told apart?",
    "criteria": {
        "coloured": "The rock units are filled with colours or tints (any hue), even if some of them also carry a "
                    "pattern, or the colours are faded or cover only part of the section.",
        "patterned": "The section is black and white, and each rock unit is filled with a fill pattern of its own "
                     "(stipple dots, brick, crosses, circles, ruling, dashes) by which it is told from its "
                     "neighbours.",
        "form_lines": "The section is black and white, and the units are divided by contact lines; inside them, "
                      "dashed or thin form lines follow the bedding, foliation or folds, much the same in every "
                      "unit, rather than a different fill pattern for each unit.",
        "plain": "The section is black and white, and its rock units are blank, unfilled areas outlined by contact "
                 "lines and identified by printed labels, with no fill patterns or form lines, or only small "
                 "ones."}}}
STATE = ("The images are pieces, from left to right, of one geologic cross section printed on a published "
         "geologic map (a scan or a PDF).")

failed_calls = 0            # calls this process made that got no answer
not_cached = 0              # questions BSGX_CLASSIFIER=cache had no reply for
_token: str | None = None
_refused = False            # Wrangler's login refused after every retry: no more calls this run


def available(use: str | None = None) -> bool:
    if use is not None and use not in ON:
        return False
    if BACKEND == "cache":
        return True
    return BACKEND == "clef" and bool(ACCOUNT) and bool(_TOKEN_ENV)


def _bearer(fresh: bool = False) -> str:
    """The token to send. With CLOUDFLARE_API_TOKEN=wrangler, Wrangler's
    login, refreshed by `wrangler whoami` under a lock: checks run side by
    side (tools/recheck.py), and refreshing at once they took tokens another
    had just replaced (38 of 189 calls refused, 2026-12-12)."""
    global _token
    if _token is None or fresh:
        if _TOKEN_ENV == "wrangler":
            lock = CACHE_DIR / "classify" / ".wrangler.lock"
            lock.parent.mkdir(parents=True, exist_ok=True)
            with open(lock, "w") as f:
                fcntl.flock(f, fcntl.LOCK_EX)
                subprocess.run(["wrangler", "whoami"], capture_output=True, timeout=120)
                conf = Path.home() / "Library/Preferences/.wrangler/config/default.toml"
                if not conf.exists():
                    conf = Path.home() / ".wrangler/config/default.toml"
                _token = tomllib.loads(conf.read_text())["oauth_token"]
        else:
            _token = _TOKEN_ENV or ""
    return _token


def pieces(page: pymupdf.Page, frame: pymupdf.Rect) -> list[bytes]:
    """The section's frame as JPEGs: at DPI, smaller if over MAX_PX, cut
    along its length into pieces of about PIECE_PX; none where the frame is
    off the page."""
    frame = pymupdf.Rect(frame) & page.rect
    if frame.is_empty:
        return []
    dpi = DPI
    w, h = frame.width / 72 * dpi, frame.height / 72 * dpi
    if w * h > MAX_PX:
        dpi = max(50, int(dpi * math.sqrt(MAX_PX / (w * h))))
    img = render(page, dpi, clip=frame)
    k = min(4, max(1, math.ceil(img.shape[0] * img.shape[1] / PIECE_PX)))
    along_x = img.shape[1] >= img.shape[0]
    n = img.shape[1] if along_x else img.shape[0]
    step = math.ceil(n / k)
    out = []
    for i in range(k):
        part = img[:, i * step:(i + 1) * step] if along_x else img[i * step:(i + 1) * step]
        ok, buf = cv2.imencode(".jpg", cv2.cvtColor(np.ascontiguousarray(part), cv2.COLOR_RGB2BGR),
                               [cv2.IMWRITE_JPEG_QUALITY, 88])
        out.append(buf.tobytes())
    return out


def ask(images: list[bytes], question: dict, state: str, log=print) -> dict | None:
    """The answer to one question (a dict of one {id: {type, instructions,
    criteria}}) about these images, cached; None where nothing answered."""
    global failed_calls, not_cached, _refused
    if not images:
        return None
    (qid, q), = question.items()
    key = hashlib.sha1(b"".join(images) + json.dumps(question, sort_keys=True).encode() + MODEL.encode()).hexdigest()[:24]
    cache = CACHE_DIR / "classify" / f"{key}.json"
    if cache.exists():
        caches.note(cache)
        return json.loads(cache.read_text())
    if BACKEND == "cache":
        not_cached += 1
        return None
    if _refused:
        failed_calls += 1
        return None
    body = {"model": MODEL, "state": state, "questions": question,
            "images": ["data:image/jpeg;base64," + base64.b64encode(j).decode() for j in images]}
    url = f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT}/ai/run/@cf/cloudflare/{MODEL}"
    try:
        # A refused login is refreshed and tried again, and once more a while
        # later: a token at its expiry was refused while Wrangler, by its own
        # clock, still had it current and handed it back (2026-12-12).
        for attempt in range(3):
            if attempt == 2:
                time.sleep(90)
            r = httpx.post(url, json=body, timeout=180,
                           headers={"Authorization": "Bearer " + _bearer(fresh=attempt > 0), "User-Agent": USER_AGENT})
            if r.status_code != 401 or _TOKEN_ENV != "wrangler":
                break
        else:
            _refused = True
            log("  Wrangler's login is refused: run `wrangler login`; the classifier asks nothing more this run")
        if r.status_code != 200:
            raise ValueError(f"HTTP {r.status_code}")
        d = r.json()
        answer = (d.get("result", d).get("answers") or {})[qid]
    except (httpx.HTTPError, KeyError, ValueError) as e:
        failed_calls += 1
        log(f"  classifier ({READER}) gave no answer: {type(e).__name__} {str(e)[:60]}")
        return None
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(answer))
    caches.note(cache)
    return answer


def _probabilities(answer: dict) -> dict:
    return {k: round(float(v), 3) for k, v in (answer.get("probabilities") or {}).items()}


def drawing_kind(page: pymupdf.Page, frame: pymupdf.Rect, log=print) -> dict | None:
    """{"kind", "probabilities", "patterned", "reader"} for a section's frame,
    or None where the classifier is off or got no answer."""
    if not available("drawing"):
        return None
    answer = ask(pieces(page, frame), QUESTION, STATE, log)
    if answer is None:
        return None
    probs = _probabilities(answer)
    return {"kind": answer.get("choice"), "probabilities": probs,
            "patterned": probs.get("patterned", 0.0) >= PATTERNED_AT, "reader": READER}


# **sections.** A frame found as a section (two letters and an elevation
# axis, or a drawing the vision model boxed) can be something else drawn the
# same way: a piece of the map face, a scale bar, a stratigraphic column, a
# well log. Of all 706 framed sections (2026-12-12) two are not sections,
# and Clef-2 put them at 0.003 (PP 344-D B, the map face: map 0.98) and 0.08
# (PP 1424-A B, a scale bar and a note: blank 0.89); every other was a
# section at 0.62 or more. Asked first without the blank answer, and without
# wells and drill holes among what a section shows, it called the scale bar
# a section (0.78) and put two sections drawn with drill holes at 0.17 and
# 0.20 (logs, it said).
SECTION_QUESTION = {"what": {
    "type": "choice",
    "instructions": "What is this figure from a geologic map sheet?",
    "criteria": {
        "section": "A geologic cross section: a vertical slice through the ground along a line, with a "
                   "land-surface profile along its top and rock units, contacts, faults, or wells and drill holes "
                   "drawn below it, usually with an elevation scale at its ends.",
        "column": "A stratigraphic or columnar section: one vertical column of rock layers with their names and "
                  "thicknesses, not a slice along a line across the land.",
        "log": "Well logs, borehole or drill-hole diagrams, or core logs on their own: narrow columns of layers or "
               "curves for single holes, with no land-surface profile joining them.",
        "map": "A map: the ground seen from above (a geologic map, an index or location map).",
        "legend": "A legend, explanation, correlation chart or table of map units.",
        "other": "Another figure: a block diagram, a graph, a photograph, a topographic profile with no rock "
                 "units, or text.",
        "blank": "No figure: blank paper, or only a scale bar, a north arrow, a note or a caption."}}}
SECTION_STATE = "The images are pieces, from left to right, of one figure on a published geologic map sheet."
NOT_SECTION_AT = 0.25       # under this probability of "section", a frame is not one


def is_section(page: pymupdf.Page, frame: pymupdf.Rect, log=print) -> dict | None:
    """{"what", "probabilities", "section", "reader"} for a frame found as a
    section, or None where the classifier is off or got no answer."""
    if not available("sections"):
        return None
    answer = ask(pieces(page, frame), SECTION_QUESTION, SECTION_STATE, log)
    if answer is None:
        return None
    probs = _probabilities(answer)
    return {"what": answer.get("choice"), "probabilities": probs,
            "section": probs.get("section", 1.0) >= NOT_SECTION_AT, "reader": READER}
