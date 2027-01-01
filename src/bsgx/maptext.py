"""A map's text: the description of map units in the pamphlet published with
its plates.

Some maps print no legend on their plates. The black-and-white Open-File
quadrangles of 1989 to 1997 (OF-94-591, OF-92-336 and the rest of
Washington's southern Cascades) carry the map and the sections and nothing
else; the units are described in the text that comes with them, which the
Publications Warehouse lists as the publication's document (`report.pdf`).
`sources/sheets.json` lists it as a map's `text`, and `sources.fetch_text`
keeps it apart from the sheets, which are searched for sections.

The description is found by its heading on a line of its own ("DESCRIPTION
OF MAP UNITS", or of rock units, OF-83-599; a contents line has leaders and
a page number after it), in the text layer or, without one, Tesseract's
words, and read to the next heading that ends it (references, the
correlation chart, the explanation of symbols), at most MAX_PAGES pages.
Each page is read by a vision model: the symbols stand in a margin apart
from the entries, and a text layer gives them out of order (OF-94-591's
lists a page's five symbols, then its five entries; read from text the
way plates are, `units.read_text_legend`, it gave 14 of its 31 units, and
words that begin a line, "Gravel", "Basalt", as symbols). A text with no such heading, like
a Bulletin's report, is looked through for the symbols a section prints and
no legend has (`units_named`): OF-78-293 describes its units on one page with
no heading. A report that names its formations in words and prints no symbol
still gives nothing.
"""

import re

import numpy as np
import pymupdf

from . import vision
from .plate import open_sheet
from .raster import ocr_words, render
from .units import keyboard, pennsylvanian

FOOTNOTE = r"(?:\s*[\d¹²³*†'’]{1,2})?"       # OF-96-700: "DESCRIPTION OF MAP UNITS 1"
HEADING = re.compile(rf"^\s*(?:DESCRIPTIONS?|EXPLANATION)\s+OF\s+(?:THE\s+)?(?:(?:MAP|ROCK|GEOLOGIC)\s+)?UNITS{FOOTNOTE}\s*$", re.I | re.M)
ENDS = re.compile(rf"^\s*(?:REFERENCES(?:\s+CITED)?|CORRELATION\s+OF\s+(?:MAP\s+)?UNITS|"
                  rf"EXPLANATION\s+OF\s+(?:MAP\s+)?SYMBOLS){FOOTNOTE}\s*$", re.I | re.M)
MAX_PAGES = 12
NAMED_PAGES = 4        # read of a text for symbols no legend has (`units_named`)
NAMED_TEXT = 120       # pages: a longer text is not looked through for them
MAX_SIDE = 1560        # px, the long side a vision model reads without downscaling (vision.MAX_SIDE)


def _text(page: pymupdf.Page, sha: str) -> str:
    """A page's words as lines: the text layer, or Tesseract's where it has none."""
    t = page.get_text()
    if len(t.strip()) >= 200:
        return t
    words = ocr_words(page, sha, dpi=150)
    lines: dict[int, list] = {}
    for w in words:
        lines.setdefault(round((w[1] + w[3]) / 2 / 6), []).append(w)
    return "\n".join(" ".join(w[4] for w in sorted(ws, key=lambda w: w[0])) for _, ws in sorted(lines.items()))


def dmu_pages(doc: pymupdf.Document, sha: str) -> list[int]:
    """The pages of a text that hold its description of map units."""
    start = None
    for i, page in enumerate(doc):
        t = _text(page, sha)
        if start is None:
            if HEADING.search(t):
                start = i
                after = t[HEADING.search(t).end():]
                if ENDS.search(after):     # the whole description on this page
                    return [i]
        elif ENDS.search(t) or i - start >= MAX_PAGES:
            return list(range(start, i + 1)) if ENDS.search(t) else list(range(start, i))
    return list(range(start, len(doc))) if start is not None else []


def text_legend(texts: list[tuple], log=print) -> list[dict]:
    """Legend entries from a map's text, (path, sha256) each: symbol, name and
    age of every unit its description of map units describes."""
    entries: dict[str, dict] = {}
    for path, sha in texts:
        doc = open_sheet(path)
        pages = dmu_pages(doc, sha)
        if not pages:
            log(f"map's text {path.name}: no description of map units found ({len(doc)} pages)")
            continue
        for i in pages:
            page = doc[i]
            dpi = int(MAX_SIDE * 72 / max(page.rect.width, page.rect.height))
            img: np.ndarray = render(page, dpi)
            for e in vision.dmu_entries(img) or []:
                e = e | {"symbol": pennsylvanian(e["symbol"], e.get("age")),
                         "source": f"vision:{vision.READER}, from the map's text"}
                entries.setdefault(e["symbol"], e)
        log(f"map's text {path.name}: description of map units on page(s) "
            f"{pages[0] + 1}–{pages[-1] + 1} of {len(doc)}, {len(entries)} unit(s) via vision ({vision.READER})")
    return list(entries.values())


def _begins(text: str, symbols: set[str]) -> set[str]:
    """Which of some symbols (as a keyboard gives them) begin a line of a page, with a name after them or on the next line."""
    lines = [ln.strip() for ln in text.replace("€", "C").splitlines() if ln.strip()]
    out = set()
    for ln, after in zip(lines, [*lines[1:], ""]):
        first, _, rest = ln.partition(" ")
        first = keyboard(first.strip("().,:;-–—"))
        if first in symbols and re.match(r"[\W\d_]*[A-Z][a-z]{2}|[\W\d_]*[A-Z]{4}", rest or after):
            out.add(first)
    return out


def units_named(texts: list[tuple], symbols: set[str], log=print, between: bool = False) -> list[dict]:
    """Legend entries for symbols drawn on a section and in no legend, from the pages of the map's text that print them at the
    start of a line: those that print the most first, until each was seen, NAMED_PAGES at most. Of what a page describes only
    these symbols are taken. `between`: and, where some are left, the pages between those and the two after them, whose symbols OCR
    can have missed (13825's Cambrian ones)."""
    want = {keyboard(s): s for s in symbols if len(s) >= 2}
    entries: dict[str, dict] = {}
    for path, sha in texts:
        doc = open_sheet(path)
        on = {i: _begins(_text(page, sha), set(want)) for i, page in enumerate(doc)} if want and len(doc) <= NAMED_TEXT else {}
        read: list[int] = []

        def take(i: int) -> None:
            page = doc[i]
            read.append(i + 1)
            for e in vision.dmu_entries(render(page, int(MAX_SIDE * 72 / max(page.rect.width, page.rect.height)))) or []:
                s = want.get(keyboard(e["symbol"]))
                if s and e.get("name"):
                    entries.setdefault(s, e | {"symbol": s, "source": f"vision:{vision.READER}, from the map's text"})

        for i in sorted(on, key=lambda i: (-len(on[i]), i)):
            if len(read) < NAMED_PAGES and on[i] - {keyboard(s) for s in entries}:
                take(i)
        said = [i for i in on if on[i]]
        for i in range(said[0], min(len(doc), said[-1] + 3)) if between and said else ():
            if i + 1 not in read and len(read) < 4 * NAMED_PAGES and len(entries) < len(want):
                take(i)
        if read:
            log(f"map's text {path.name}: {len(entries)} of {len(want)} symbols the legend lacks are described on page(s) "
                f"{', '.join(map(str, read))} ({vision.READER})")
    return list(entries.values())
