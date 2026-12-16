"""Decisions asked of a decision model (Cloudflare's Clef), which answers a
fixed choice with a probability for each option. Each use has its question,
its threshold and a file of cases with known answers it is tested on
(`tools/decisions.py`, sources/decisions/<use>.json):

- `drawing`: what kind of drawing a scanned section is (`drawing_kind`).
- `sections`: whether a frame found as a section is a cross section at all,
  or a stratigraphic column, a well log, a map, a legend (`is_section`).
- `plates`: what a plate is (a map, a plan, sections, columns and logs, a
  diagram, text) and whether sections are drawn on it (`plate_kind`).
- `lines`: whether a straight line on a map is a section's line, lettered
  at its ends (`is_line`).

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
- BSGX_CLASSIFIER_USES: which uses are asked, comma-separated (default
  DEFAULT_USES: all but `lines`).
- CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN: a token with Workers AI
  permission. CLOUDFLARE_API_TOKEN=wrangler takes the login of Wrangler,
  Cloudflare's command line (run `wrangler whoami` to refresh it).

Replies are cached under CACHE_DIR/classify/ by images + question + model
and listed for the reviewers' pack (`caches.note`), as the vision model's
are. A section is sent as up to four pieces of about a megapixel each (Clef
scales larger images down, and a pattern's stipple goes with it).
"""

import base64
import concurrent.futures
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
from .raster import page_print, render

_TOKEN_ENV = os.environ.get("CLOUDFLARE_API_TOKEN")
ACCOUNT = os.environ.get("CLOUDFLARE_ACCOUNT_ID")
BACKEND = os.environ.get("BSGX_CLASSIFIER") or ("clef" if _TOKEN_ENV and ACCOUNT else "off")
MODEL = os.environ.get("BSGX_CLASSIFIER_MODEL") or "clef-2"
READER = f"cloudflare:{MODEL}"
USES = ("drawing", "sections", "plates", "lines")
# `lines` is asked only when named: it gained no section where tried (PLAN.md,
# 2026-12-12) and adds minutes to a map of many sections with no line.
DEFAULT_USES = ("drawing", "sections", "plates")
ON = {u.strip() for u in (os.environ.get("BSGX_CLASSIFIER_USES") or ",".join(DEFAULT_USES)).split(",") if u.strip()}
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
    login, renewed by `wrangler whoami` (one check at a time: checks run side
    by side, tools/recheck.py)."""
    global _token
    if _token is None or fresh:
        if _TOKEN_ENV == "wrangler":
            lock = CACHE_DIR / "classify" / ".wrangler.lock"
            lock.parent.mkdir(parents=True, exist_ok=True)
            with open(lock, "w") as f:
                fcntl.flock(f, fcntl.LOCK_EX)
                # without CLOUDFLARE_API_TOKEN: set ("wrangler"), Wrangler takes it
                # for an API token and never renews its own login
                env = {k: v for k, v in os.environ.items() if k != "CLOUDFLARE_API_TOKEN"}
                subprocess.run(["wrangler", "whoami"], capture_output=True, timeout=120, env=env)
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


def ask_of(page: pymupdf.Page, frame: pymupdf.Rect, question: dict, state: str, log=print) -> dict | None:
    """`ask` of a frame's pieces, without drawing them where the answer is
    cached. Answers are cached by the pictures asked about, so each run drew
    every plate and every section's frame again only to look its answer up
    (58 s of the core set, 274 pictures; LESSONS.md, Speed). An index from
    the place (the page's fingerprint, the frame, how pieces are cut, the
    question and the model) to the cached answer finds it first; the index
    is packed for reviewers with the answers."""
    frame = pymupdf.Rect(frame) & page.rect
    where = hashlib.sha1(f"{page_print(page)}:{[float(v) for v in frame]}:{DPI}:{PIECE_PX}:{MAX_PX}:"
                         f"{json.dumps(question, sort_keys=True)}:{MODEL}:{pymupdf.VersionBind}".encode()).hexdigest()[:24]
    index = CACHE_DIR / "classify" / "at" / where
    if index.exists():
        cache = CACHE_DIR / "classify" / f"{index.read_text().strip()}.json"
        if cache.exists():
            caches.note(index, cache)
            return json.loads(cache.read_text())
    images = pieces(page, frame)
    answer = ask(images, question, state, log)
    if answer is not None:
        index.parent.mkdir(parents=True, exist_ok=True)
        index.write_text(_key(images, question))
        caches.note(index)
    return answer


def _key(images: list[bytes], question: dict) -> str:
    return hashlib.sha1(b"".join(images) + json.dumps(question, sort_keys=True).encode() + MODEL.encode()).hexdigest()[:24]


def ask(images: list[bytes], question: dict, state: str, log=print) -> dict | None:
    """The answer to a question (a dict of {id: {type, instructions,
    criteria}}) about these images, cached; None where nothing answered. Of
    one question, its answer; of several, asked in one call (the images are
    what is paid for), {id: answer}."""
    global failed_calls, not_cached, _refused
    if not images:
        return None
    cache = CACHE_DIR / "classify" / f"{_key(images, question)}.json"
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
        # A refused login is renewed and tried again, and once more a while
        # later.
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
        answers = d.get("result", d).get("answers") or {}
        answer = answers[next(iter(question))] if len(question) == 1 else {q: answers[q] for q in question}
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
    answer = ask_of(page, frame, QUESTION, STATE, log)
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
    answer = ask_of(page, frame, SECTION_QUESTION, SECTION_STATE, log)
    if answer is None:
        return None
    probs = _probabilities(answer)
    return {"what": answer.get("choice"), "probabilities": probs,
            "section": probs.get("section", 1.0) >= NOT_SECTION_AT, "reader": READER}


# **plates.** What each plate of a publication is, before anything is looked
# for on it: a report's plates can be dozens of columns, logs, mine plans and
# figures of sections (Bulletin 1055-H's 47, OF-75-625's 37), on each of which
# the vision model was asked to box sections and read letters, for nothing.
# Asked of all 771 plates (2026-12-12): outside the folios (not sorted), every
# plate a section was read from is 0.39 or more drawn, and every one a passing
# or reviewed section's line was found on 0.53 or more a map; under 0.2 a map
# are 257 plates, sheets of sections, columns, plans and text, and the lines
# found on them fail. Plans are often called maps (0.6 to 0.9 on the cases):
# their lines are looked for, as before.
PLATE_QUESTION = {
    "kind": {
        "type": "choice",
        "instructions": "What is mainly on this sheet of a published geologic map or report?",
        "criteria": {
            "map": "A map of an area of the ground seen from above, with latitude and longitude, township and "
                   "range, or other geographic ticks or a grid at its edges: a geologic map of a quadrangle, a "
                   "region or a district, or a topographic, structure-contour, isopach, water or aquifer map, or "
                   "an index or location map. Cross sections, a legend or text may be printed beside it.",
            "plan": "A plan at a large scale of a mine and its workings or levels, a quarry, a damsite, a tunnel, "
                    "or a small site such as a plant or a burial ground, usually on a local grid in feet with no "
                    "latitude or longitude; sections may be printed beside it.",
            "sections": "Geologic cross sections or profiles, one or several, with no map of the ground.",
            "columns": "Stratigraphic columns, well, drill-hole or core logs, correlation charts, graphs or tables "
                       "of measurements.",
            "diagram": "A block diagram, a sketch or drawing of an outcrop or an exposure, or photographs.",
            "text": "Pages of text, or an explanation or description of map units on its own."}},
    "drawn": {
        "type": "choice",
        "instructions": "Is a geologic cross section drawn anywhere on this sheet: a vertical slice of the ground "
                        "along a line, with a land-surface profile along its top and rock units, contacts, faults "
                        "or wells below it?",
        "criteria": {
            "yes": "At least one cross section or geologic profile is drawn on the sheet, large or small, beside a "
                   "map or plan or on its own.",
            "no": "No cross section is drawn on the sheet: only maps or plans, columns or logs, block diagrams, "
                  "sketches or text."}}}
PLATE_NOT_MAP_AT = 0.2      # under this probability of "map", no other plate's line is looked for on it
PLATE_NOT_DRAWN_AT = 0.1    # under this probability of a section drawn on it, the vision model isn't asked to box one
PLATE_STATE = ("The images are pieces, in order from left to right or from top to bottom, of one sheet (a plate) "
               "of a published geologic map or report.")


def plate_kind(page: pymupdf.Page, log=print) -> dict | None:
    """{"kind", "probabilities", "drawn" (the probability that a section is
    drawn on it), "reader"} for a plate as printed, or None where the
    classifier is off or got no answer."""
    if not available("plates"):
        return None
    answers = ask_of(page, page.rect, PLATE_QUESTION, PLATE_STATE, log)
    if not answers:
        return None
    return {"kind": answers["kind"].get("choice"), "probabilities": _probabilities(answers["kind"]),
            "drawn": _probabilities(answers["drawn"]).get("yes", 1.0), "reader": READER}


# **lines.** A section whose line no method finds (no letters read on the map,
# or more than one straight line of its length) had none: 180 sections, the
# largest loss. The straight lines of its length on a map are each shown to
# the decision model, marked by guides along both sides, with its two ends
# close up, and the one it is sure is the section's (lettered A and A′ at its
# ends) is taken, if the ground confirms it (check.WEAK_LINES). It tells true
# lines from others well (true 0.68 to 0.99, others 0.77 at most, on 61), but
# rechecked on the core set and 28 maps with sections with no line it gained
# none (2026-12-12): of 129 such sections, 45 had a line found on a plate with
# no map face to place it by, 43 a line the ground rejected, 41 none, and
# where it took one the ground rejected it or the length rule took it anyway.
def line_question(letter: str) -> dict:
    return {
        "is_line": {
            "type": "choice",
            "instructions": f"On this geologic map, the magenta guides run along both sides of one line (the first "
                            f"image; the other two are its two ends, close up). Is that line the line of geologic "
                            f"cross section {letter}-{letter}′: a straight line drawn on the map with the letter "
                            f"{letter} at one end and {letter}′ ({letter} prime) at the other?",
            "criteria": {
                "yes": f"It is the line of section {letter}-{letter}′, lettered {letter} at one end and {letter}′ at "
                       f"the other (the letters may be small, rotated or in a circle).",
                "no": f"It is another line: a different section's line, a fault, a contact, a road, a grid line, a "
                      f"border or something else, or its ends carry no {letter} and {letter}′."}},
        "what": {
            "type": "choice",
            "instructions": "What is the line between the magenta guides?",
            "criteria": {"section": "A line of cross section, with letters at its ends.", "fault": "A fault.",
                         "contact": "A geologic contact.", "road": "A road, railway or trail.",
                         "grid": "A grid, township or graticule line, or a map border or neatline.",
                         "other": "Something else: a stream, a power line, a leader, a frame of a figure, part of "
                                  "the legend."}}}


LINE_TOL = 0.15             # the straight lines within this share of the section's length are candidates
LINE_MAX = 8                # of them, the nearest its length, a plate
LINE_AT = 0.9               # a candidate this sure is taken ...
LINE_MARGIN = 0.3           # ... unless another line comes within this of it
LINE_STATE = ("The images come from one scanned or printed geologic map sheet: an overview of one line marked by "
              "magenta guides along both sides, then close-ups of its two ends.")


def line_crops(page: pymupdf.Page, a, b) -> list[bytes]:
    """The line from a to b (page points) with magenta guides along both
    sides: an overview of about a megapixel and its two ends close up."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    u = d / np.hypot(*d)
    n = np.array([-u[1], u[0]])

    def shot(rect: pymupdf.Rect, dpi: int) -> bytes:
        rect = rect & page.rect
        img = render(page, dpi, clip=rect).copy()
        s = dpi / 72.0
        off = 0.09 * 72.0
        for sgn in (1, -1):
            p0 = (a + sgn * off * n - [rect.x0, rect.y0]) * s
            p1 = (b + sgn * off * n - [rect.x0, rect.y0]) * s
            cv2.line(img, tuple(int(v) for v in p0), tuple(int(v) for v in p1), (230, 0, 200),
                     max(1, int(dpi / 75)), cv2.LINE_AA)
        ok, buf = cv2.imencode(".jpg", cv2.cvtColor(img, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88])
        return buf.tobytes()

    m, e = 0.8 * 72.0, 0.7 * 72.0
    over = pymupdf.Rect(min(a[0], b[0]) - m, min(a[1], b[1]) - m, max(a[0], b[0]) + m, max(a[1], b[1]) + m)
    w, h = over.width / 72, over.height / 72
    dpi = max(40, min(150, int(math.sqrt(1.0e6 / (w * h)))))
    return [shot(over, dpi)] + [shot(pymupdf.Rect(p[0] - e, p[1] - e, p[0] + e, p[1] + e), 200) for p in (a, b)]


def _line_answer(answers: dict | None) -> dict | None:
    if not answers:
        return None
    return {"p": _probabilities(answers["is_line"]).get("yes", 0.0), "what": answers["what"].get("choice"),
            "reader": READER}


def is_line(page: pymupdf.Page, a, b, letter: str, log=print) -> dict | None:
    """{"p" (that it is section `letter`'s line), "what", "reader"} for the
    straight line from a to b, or None where the classifier is off or got
    no answer."""
    if not available("lines"):
        return None
    return _line_answer(ask(line_crops(page, a, b), line_question(letter), LINE_STATE, log))


def are_lines(page: pymupdf.Page, lines: list, letter: str, log=print) -> list[dict | None]:
    """is_line for each of several lines (a, b) on one page: drawn one after
    another (MuPDF is not to be shared between threads), asked side by side
    (the time is in the calls: a section's eight candidates on each of a
    publication's plates kept PP 152's check past 45 minutes one by one)."""
    if not available("lines"):
        return [None] * len(lines)
    shots = [line_crops(page, a, b) for a, b in lines]
    q = line_question(letter)
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        return [_line_answer(r) for r in ex.map(lambda im: ask(im, q, LINE_STATE, log), shots)]

