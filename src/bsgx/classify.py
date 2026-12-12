"""What kind of drawing a section is, asked of a decision model: coloured,
patterned (black and white, each unit in a fill pattern of its own), drawn
with form lines (black and white, dashes following bedding or foliation
inside units divided by contacts), or a plain line drawing.

The polygons of a scanned section are made one way for colour and another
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


def available() -> bool:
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
    along its length into pieces of about PIECE_PX."""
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


def drawing_kind(page: pymupdf.Page, frame: pymupdf.Rect, log=print) -> dict | None:
    """{"kind", "probabilities", "patterned", "reader"} for a section's frame,
    or None where the classifier is off or got no answer."""
    global failed_calls, not_cached
    if not available():
        return None
    jpgs = pieces(page, frame)
    key = hashlib.sha1(b"".join(jpgs) + json.dumps(QUESTION, sort_keys=True).encode() + MODEL.encode()).hexdigest()[:24]
    cache = CACHE_DIR / "classify" / f"{key}.json"
    if cache.exists():
        caches.note(cache)
        answer = json.loads(cache.read_text())
    elif BACKEND == "cache":
        not_cached += 1
        return None
    else:
        body = {"model": MODEL, "state": STATE, "questions": QUESTION,
                "images": ["data:image/jpeg;base64," + base64.b64encode(j).decode() for j in jpgs]}
        url = f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT}/ai/run/@cf/cloudflare/{MODEL}"
        try:
            for attempt in range(2):
                r = httpx.post(url, json=body, timeout=180,
                               headers={"Authorization": "Bearer " + _bearer(fresh=attempt > 0), "User-Agent": USER_AGENT})
                if r.status_code != 401 or _TOKEN_ENV != "wrangler":
                    break
            if r.status_code != 200:
                raise ValueError(f"HTTP {r.status_code}")
            d = r.json()
            answer = (d.get("result", d).get("answers") or {})["kind"]
        except (httpx.HTTPError, KeyError, ValueError) as e:
            failed_calls += 1
            log(f"  classifier ({READER}) gave no answer: {type(e).__name__} {str(e)[:60]}")
            return None
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(answer))
        caches.note(cache)
    probs = answer.get("probabilities") or {}
    return {"kind": answer.get("choice"), "probabilities": {k: round(float(v), 3) for k, v in probs.items()},
            "patterned": float(probs.get("patterned", 0.0)) >= PATTERNED_AT, "reader": READER}
