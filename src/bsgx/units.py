"""Step 6: which map unit each section polygon is.

On a born-digital plate the legend ("Description of map units") is a column of
coloured swatches, each holding the unit's symbol, with its description beside
it: "Leadville Limestone (Mississippian)—Gray to bluish-gray…". A section
polygon is named by the symbol printed inside it, else by matching its fill to
a swatch. Geology symbol fonts encode age glyphs as ASCII or control
characters in the text layer (CGS `aaaGeology`: `&` = Pennsylvanian IP, `_` =
Cambrian Ꞓ; USGS `Stravetica`: `|` = Ꞓ), so symbols are decoded per font
before matching (`decode`, `glyphs`).

Ages are resolved to Macrostrat interval ranges, and names to Macrostrat strat
names and Geolex, at publish time (`unit_links`).
"""

import re

import numpy as np
import pymupdf
from shapely.geometry import Point

from .pdfgeom import PT_PER_IN as IN
from .pdfgeom import drawings as page_drawings
from .pdfgeom import text_blocks

# Each geology symbol font's stand-ins for age glyphs, where they are the same
# in every document (checked against the ages the legends give: PLAN.md,
# 2026-12-12). FGDCGeoAge's are control characters that differ from one
# PDF's subset of it to another's (\x02 is Cambrian on SIM-3151 and Triassic
# on SIM-3170, whose Cambrian is \x05), so they are read from each page's own
# legend (`glyphs`).
FIXED_GLYPHS = {
    "aaageology": {"&": "IP", "_": "Ꞓ", "^": "Ŧ"},
    "geoage": {"_": "Ꞓ", "^": "Ŧ", "*": "IP", "}": "Mz", "|": "Pz"},
    "stravetica": {"|": "Ꞓ"},
    "fgdcgeoage": {"*": "IP"},
}
# Ages whose glyph is not a plain letter, as a legend names them.
NAMED_AGE_GLYPHS = [(re.compile(r"\bCambrian\b", re.I), "Ꞓ"), (re.compile(r"\bTriassic\b", re.I), "Ŧ"),
              (re.compile(r"\bPennsylvanian\b", re.I), "IP"), (re.compile(r"\bMesozoic\b", re.I), "Mz"),
              (re.compile(r"\bPaleozoic\b", re.I), "Pz"), (re.compile(r"\bCenozoic\b", re.I), "Cz"),
              (re.compile(r"\b(Tertiary|Paleocene|Eocene|Oligocene|Miocene|Pliocene)\b", re.I), "T")]
SYMBOL_RE = re.compile(r"^[A-Za-zꞒŦ]{1,7}\??$")
RANKS = ("Formation", "Group", "Member", "Limestone", "Dolomite", "Shale", "Sandstone", "Quartzite",
         "Conglomerate", "Evaporite", "Siltstone", "Mudstone", "Granite", "Gneiss", "Schist", "Basalt",
         "Tuff", "Suite", "Complex", "Supergroup", "Alloformation", "Phyllite", "Marble", "Slate")


PERIODS = re.compile(r"\b(?:(?:Early|Middle|Late|Lower|Upper)\s+)?(?:Quaternary|Tertiary|Neogene|Paleogene|Cretaceous|Jurassic|"
                     r"Triassic|Permian|Pennsylvanian|Mississippian|Carboniferous|Devonian|Silurian|Ordovician|Cambrian|"
                     r"Precambrian|Proterozoic|Archean|Cenozoic|Mesozoic|Paleozoic)\b", re.I)


def _name_key(name: str | None) -> str:
    """A unit's name for comparing: small letters and figures only, without
    what is in brackets; its rank in the singular."""
    s = re.sub(r"\(.*?\)|\[.*?\]", " ", str(name or "")).lower()
    return " ".join(re.sub(r"formations\b", "formation", re.sub(r"[^a-z0-9]+", " ", s)).split())


def unit_in_words(name: str, symbol: str | None, legend: list[dict], reader: str) -> dict:
    """The unit a name printed in words on a section is: the legend's of that
    symbol (printed with it) or that name, else a unit of its own. Its symbol
    is then the one printed with it (C-82 A's "Cretaceous Dakota Sandstone
    (Kd)"), or the name as printed where there is none: Jurassic rocks,
    undivided. Its age is what its name says, where it says one."""
    known = {e["symbol"] for e in legend}
    symbol = symbol and unit_shaped(symbol.rstrip("? "))        # as the section's labels are read
    if symbol and (s := read_symbol(symbol, known)):
        return next(e for e in legend if e["symbol"] == s)
    key = _name_key(name)
    same = [e for e in legend if key and _name_key(e.get("name")) == key]
    if len(same) == 1:
        return same[0]
    ages = [] if re.match(r"pre\b", key) else [m[0] for m in PERIODS.finditer(name)]
    return {"symbol": symbol or name, "name": name, "age": " and ".join(ages) or None, "description": None, "fill": None,
            "source": f"vision:{reader}, named in words on the section"}


def _family(font: str) -> str | None:
    f = font.split("+")[-1].lower()
    for fam in ("fgdcgeoage", "geoage", "stravetica"):
        if fam in f:
            return fam
    return "aaageology" if "geology" in f else None


def decode(text: str, font: str, table: dict | None = None) -> str:
    """Undo a geology symbol font's stand-ins for age glyphs: the font's
    fixed ones, and those `glyphs` read for this page (`table`)."""
    fam = _family(font)
    if fam is None:
        return text
    sub = FIXED_GLYPHS[fam] | ((table or {}).get(fam) or {})
    return "".join(sub.get(ch, ch) for ch in text)


_GLYPHS: dict = {}


def glyphs(page: pymupdf.Page) -> dict:
    """What a page's FGDCGeoAge control characters stand for: each is the age
    glyph the legend descriptions printed beside it name (a description of
    Carrara Formation, Cambrian, beside \x02c makes \x02 Ꞓ). Only the
    glyph ages count (Cambrian, Triassic, Pennsylvanian, and the eras): a
    description beside DꞒ that says Devonian and Cambrian is a vote for Ꞓ.
    A character the descriptions don't agree on is left as it is, and its
    symbols aren't read."""
    from .pdfgeom import page_key

    key = page_key(page)
    if key in _GLYPHS:
        return _GLYPHS[key]
    votes: dict = {}
    spans = [sp for b in text_blocks(page) for ln in b.get("lines", []) for sp in ln["spans"]]
    for sp in spans:
        if _family(sp["font"]) != "fgdcgeoage":
            continue
        odd = {ch for ch in sp["text"] if ord(ch) < 32 or (not ch.isalnum() and ch not in " -,?()*")}
        if not odd:
            continue
        x0, y0, x1, y1 = sp["bbox"]
        row = " ".join(o["text"] for o in spans if x1 < o["bbox"][0] < x1 + 4 * IN
                       and abs((o["bbox"][1] + o["bbox"][3]) / 2 - (y0 + y1) / 2) < 0.06 * IN)
        said = {g for rx, g in NAMED_AGE_GLYPHS if any(rx.search(m) for m in re.findall(r"\(([^()]*)\)", row))}
        for ch in odd:
            for g in said:
                votes.setdefault(ch, {}).setdefault(g, 0)
                votes[ch][g] += 1
    table = {}
    for ch, v in votes.items():
        top = max(v, key=v.get)
        if v[top] >= 0.6 * sum(v.values()):
            table[ch] = top
    _GLYPHS[key] = {"fgdcgeoage": table} if table else {}
    return _GLYPHS[key]


_SPANS: dict[tuple, list] = {}


def _spans(page: pymupdf.Page, clip: pymupdf.Rect | None = None) -> list[dict]:
    """Text spans of a page or a clip of it, read once: the text of a plate
    takes 2 s to extract even for a small clip, and a section's frame is
    asked for more than once."""
    from .pdfgeom import page_key

    key = (page_key(page), tuple(clip) if clip is not None else None)
    if key not in _SPANS:
        out = []
        for b in text_blocks(page, clip=clip):
            for line in b.get("lines", []):
                for s in line["spans"]:
                    if s["text"].strip():
                        out.append({"bbox": pymupdf.Rect(s["bbox"]), "text": s["text"], "font": s["font"]})
        _SPANS[key] = out
    return _SPANS[key]


def _line_text(line: dict, table: dict | None = None) -> str:
    return "".join(decode(ch["c"], sp["font"], table) for sp in line["spans"] for ch in sp.get("chars", []))


def _lines(page: pymupdf.Page) -> list[dict]:
    """Text lines with symbol fonts decoded, for reading legend descriptions.

    Uses the PDF's own space characters: PyMuPDF's synthesized spaces come from
    glyph widths, which some fonts get wrong ("Form ation"). PDFs with almost no
    real spaces fall back to synthesized ones.
    """
    flags = pymupdf.TEXTFLAGS_RAWDICT | pymupdf.TEXT_INHIBIT_SPACES
    real = text_blocks(page, "rawdict", flags=flags)
    n_real = sum(ch["c"] == " " for b in real for l in b.get("lines", [])
                 for sp in l["spans"] for ch in sp["chars"])
    n_chars = sum(len(sp["chars"]) for b in real for l in b.get("lines", []) for sp in l["spans"])
    blocks = real if n_chars and n_real / n_chars > 0.05 else text_blocks(page, "rawdict")
    table = glyphs(page)
    out = []
    for b in blocks:
        for line in b.get("lines", []):
            text = re.sub(r"\s+", " ", _line_text(line, table)).strip()
            if text:
                first = next((sp for sp in line["spans"] if any(ch["c"].strip() for ch in sp.get("chars", []))),
                             line["spans"][0])
                out.append({"bbox": pymupdf.Rect(line["bbox"]), "text": text,
                            "bold": "bold" in first["font"].lower()})
    return out


def read_text_legend(lines: list[dict]) -> list[dict]:
    """Legend entries from text alone, for scans whose swatch boxes are pixels:
    a short symbol, then on the same row a description with an age in parentheses."""
    entries: dict[str, dict] = {}
    rows = sorted(lines, key=lambda ln: (round(ln["bbox"].y1 / (0.04 * IN)), ln["bbox"].x0))
    for i, ln in enumerate(rows):
        words = ln["text"].split()
        if not words:
            continue
        sym = words[0].strip(".,:;()[]")
        rest = " ".join(words[1:])
        if not SYMBOL_RE.match(sym) or len(sym) > 6 or not sym[0].isupper():
            continue
        if not rest:  # symbol alone on its line: description is the next piece on the row
            nxt = [o for o in rows if o is not ln and abs(o["bbox"].y1 - ln["bbox"].y1) < 0.04 * IN
                   and 0 < o["bbox"].x0 - ln["bbox"].x1 < 1.0 * IN]
            if not nxt:
                continue
            rest = min(nxt, key=lambda o: o["bbox"].x0)["text"]
        parsed = _parse(rest)
        if parsed["age"] and len(parsed["name"]) >= 3:
            prev = entries.get(sym)
            if prev is None or len(parsed["description"]) > len(prev["description"]):
                entries[sym] = {"symbol": sym, "fill": None, **parsed}
    return list(entries.values())


def _join(lines: list[str]) -> str:
    text = ""
    for ln in lines:
        if text.endswith("-") and ln[:1].islower():
            text = text[:-1] + ln
        else:
            text = (text + " " + ln).strip()
    return re.sub(r"\s+", " ", text)


AGE_WORDS = re.compile(
    r"(?i)holocene|pleistocene|pliocene|miocene|oligocene|eocene|paleocene|quaternary|tertiary|neogene|"
    r"paleogene|cretaceous|jurassic|triassic|permian|pennsylvanian|mississippian|carboniferous|devonian|"
    r"silurian|ordovician|cambrian|proterozoic|archean|precambrian|paleozoic|mesozoic|cenozoic")


def _parse(desc: str) -> dict:
    """'Leadville Limestone (Mississippian)—Gray to …' → name, age, description.

    The age is the first parenthesis that names a geologic time; the name is
    what precedes it; the description follows the dash after it.
    """
    for m in re.finditer(r"\(([^()]*)\)", desc):
        if AGE_WORDS.search(m[1]):
            name = desc[:m.start()].strip().rstrip(",")
            rest = desc[m.end():].lstrip()
            body = re.sub(r"^(—|–|--|-)\s*", "", rest)
            return {"name": name, "age": m[1].strip(), "description": body.strip()}
    head, _, body = re.split(r"(—|–|--)", desc, maxsplit=1) if re.search(r"—|–|--", desc) else (desc, "", "")
    return {"name": head.strip(), "age": None, "description": body.strip()}


def _is_box(d: dict) -> bool:
    """A rectangle object, or four axis-aligned lines closing a rectangle."""
    items = d["items"]
    if all(it[0] == "re" for it in items):
        return True
    if len(items) == 1 and items[0][0] == "qu":
        q = items[0][1]
        return abs(q.ul.y - q.ur.y) < 0.5 and abs(q.ul.x - q.ll.x) < 0.5
    if len(items) in (3, 4) and all(it[0] == "l" for it in items):
        return all(abs(it[1].x - it[2].x) < 0.5 or abs(it[1].y - it[2].y) < 0.5 for it in items)
    return False


def read_legend(page: pymupdf.Page, exclude: list[pymupdf.Rect]) -> list[dict]:
    """Legend entries: symbol, swatch fill, and the parsed description beside it."""
    swatches = _swatch_boxes(page, exclude)
    spans = _spans(page)
    lines = _lines(page)
    table = glyphs(page)
    blocks = page.get_text("blocks")
    found: list[dict] = []
    for r, fill in swatches:
        inside = sorted((s for s in spans if r.contains(Point((s["bbox"].x0 + s["bbox"].x1) / 2,
                                                                (s["bbox"].y0 + s["bbox"].y1) / 2).coords[0])),
                        key=lambda s: s["bbox"].x0)
        symbol = "".join(decode(s["text"], s["font"], table) for s in inside).strip()
        if not symbol or not SYMBOL_RE.match(symbol):
            continue
        below = [o.y0 for o, _ in swatches if abs(o.x0 - r.x0) < 0.3 * IN and o.y0 > r.y0 + 0.05 * IN]
        stop = min(below) if below else r.y0 + 3 * IN
        # The description column runs to the next column of swatches. A visual
        # line can be several text lines (a bold name, then regular text).
        right = [o.x0 for o, _ in swatches if o.x0 > r.x1 + 0.5 * IN and o.y1 > r.y0 - 2 * IN and o.y0 < stop]
        right_limit = (min(right) - 0.05 * IN) if right else r.x1 + 4.5 * IN
        band = [ln for ln in lines
                if r.x1 - 0.02 * IN <= ln["bbox"].x0 < right_limit
                and r.y0 - 0.06 * IN <= ln["bbox"].y0 < stop - 0.02 * IN]
        # A description is a left-aligned block: anchor on the line beside the
        # swatch, keep lines aligned with it, and same-row pieces that follow on
        # directly (a bold name, then regular text). Neighbouring columns' text
        # in the same band is dropped.
        first = [ln for ln in band if ln["bbox"].x0 <= r.x1 + 0.6 * IN and ln["bbox"].y0 < r.y1]
        if not first:
            continue
        anchor = min(ln["bbox"].x0 for ln in first)
        top = min(ln["bbox"].y0 for ln in first)
        # The next entry's title, back at the anchor and in bold, ends this one
        # (covers entries whose swatch wasn't recognised).
        titles = [ln["bbox"].y0 for ln in band
                  if ln["bold"] and abs(ln["bbox"].x0 - anchor) < 0.08 * IN and ln["bbox"].y0 > top + 0.05 * IN]
        if titles:
            band = [ln for ln in band if ln["bbox"].y0 < min(titles) - 0.01 * IN]
        # Continuation lines may hang-indent (CGS indents them 0.25 in).
        aligned = [ln for ln in band if -0.08 * IN < ln["bbox"].x0 - anchor < 0.35 * IN]
        desc_lines = list(aligned)
        for ln in sorted(band, key=lambda l: l["bbox"].x0):
            if ln in desc_lines:
                continue
            row = [a for a in desc_lines if abs(a["bbox"].y1 - ln["bbox"].y1) < 0.04 * IN]
            if row and min(abs(ln["bbox"].x0 - a["bbox"].x1) for a in row) < 0.3 * IN:
                desc_lines.append(ln)
        desc_lines.sort(key=lambda ln: (round(ln["bbox"].y1 / (0.04 * IN)), ln["bbox"].x0))
        entry = {"symbol": symbol, "fill": fill, **_parse(_join([ln["text"] for ln in desc_lines]))}
        if not entry["age"] and len(entry["name"].split()) < 2:
            continue  # a label boxed by map linework, not a legend entry
        if not entry["age"]:
            # NCGS-style: an age bracket label to the left of a group of swatches.
            left = [ln for ln in lines if AGE_WORDS.search(ln["text"]) and len(ln["text"]) < 60
                    and r.x0 - 2.0 * IN <= ln["bbox"].x0 and ln["bbox"].x1 <= r.x0 + 0.05 * IN
                    and abs((ln["bbox"].y0 + ln["bbox"].y1) / 2 - (r.y0 + r.y1) / 2) < 1.5 * IN]
            if left:
                near = min(left, key=lambda ln: abs((ln["bbox"].y0 + ln["bbox"].y1) / 2 - (r.y0 + r.y1) / 2))
                entry["age"] = near["text"].strip()
        if not entry["description"]:
            # ... and the description as a paragraph elsewhere, tagged "(SYMBOL)".
            tag = f"({symbol})"
            para = next((b for b in blocks if tag in b[4] and not r.intersects(pymupdf.Rect(b[:4]))), None)
            if para:
                entry["description"] = re.sub(r"\s+", " ", para[4]).strip()[:1200]
        found.append(entry)
    # Labels boxed on the map face look like swatches, and the text beside
    # them is the map's: strike-and-dip numbers, other units' symbols (I-2660
    # read "10 35 35 20 15 bc Ql 40 5" for Qgu, and a long one of them beat
    # the real Qt, "Terrace deposits"). Such a name is not taken; between two
    # real ones, the described one (the correlation chart repeats swatches
    # without descriptions). Keeping only swatches set in columns, tried
    # first, lost the units of correlation charts that aren't (I-2592: 9).
    symbols = {e["symbol"] for e in found}
    entries: dict[str, dict] = {}
    def rank(e):   # a name led by other units' symbols is the map's text run into a name
        return (e["name"].split()[0].strip("?,;") not in symbols, len(e["description"] or ""))
    for entry in found:
        if _junk_name(entry["name"], symbols):
            continue
        prev = entries.get(entry["symbol"])
        if prev is None or rank(entry) > rank(prev):
            entries[entry["symbol"]] = entry
    return list(entries.values())


def _junk_name(name: str, symbols: set[str]) -> bool:
    """Whether a legend entry's name is the map's text, not a unit's name:
    mostly numbers (strike and dip), mostly other units' symbols or "?", or
    nothing but an age."""
    words = name.split()
    if not words:
        return True
    digits = sum(c.isdigit() for c in name)
    letters = sum(c.isalpha() for c in name)
    if digits >= 2 and digits > 0.2 * letters:
        return True
    if sum(1 for w in words if w.strip("?,;") in symbols or not w.strip("?,;")) >= 0.5 * len(words):
        return True
    rest = re.sub(AGE_WORDS.pattern, "", name)
    rest = re.sub(r"(?i)\b(early|middle|late|lower|upper|and|or|to|age)\b|[?(),;.\-–]", "", rest)
    return not rest.strip()


def _swatch_boxes(page: pymupdf.Page, exclude: list[pymupdf.Rect]) -> list[tuple]:
    """Legend-swatch-sized rectangles drawn on a page, as (rect, fill or None)."""
    out = []
    for d in page_drawings(page):
        r = d["rect"]
        if not d["items"] or not _is_box(d):
            continue
        if not (0.15 * IN < r.width < 0.8 * IN and 0.08 * IN < r.height < 0.65 * IN):
            continue
        if any(ex.intersects(r) for ex in exclude):
            continue
        # Outline-only boxes (line-drawing maps) have no colour to match on.
        fill = tuple(round(c, 4) for c in d["fill"][:3]) if d.get("fill") is not None else None
        out.append((r, fill))
    return out


def read_swatch_legend(page: pymupdf.Page, words: list, exclude: list[pymupdf.Rect], pixels: bool = False,
                       fine: bool = False) -> list[dict]:
    """Legend entries on a plate whose type is not text: a vector plate set in
    outlines (UGS M-180: no text layer on the plate with the description of
    map units, and Tesseract reads about half the symbols in its boxes), or,
    with `pixels`, a scan.

    The boxes and their fill colours come from the PDF, exactly, or from the
    scan's pixels (`raster.swatch_boxes`); a vision model reads each box's
    symbol, the unit's name and the age heading it stands under, a column at
    a time. `words` (OCR) tell legend boxes, which have a name beside them or
    (NCGS quads) centred under them, from the boxes of a correlation chart; a
    plate with both layouts (a chart of units and their descriptions) is read
    both ways. `fine` reads at 200 dpi, for scans made at half size.
    Descriptions aren't read."""
    from . import vision
    from .raster import render, swatch_boxes

    if pixels:
        boxes = [(r, f) for r, f in swatch_boxes(page) if not any(ex.intersects(r) for ex in exclude)]
    else:
        boxes = _swatch_boxes(page, exclude)
    dpi = 200 if fine else 150

    def free(w) -> bool:
        return len(w[4]) >= 3 and w[4][:1].isalpha() and not any(
            o.contains(pymupdf.Point((w[0] + w[2]) / 2, (w[1] + w[3]) / 2)) for o, _ in boxes)

    def described(r: pymupdf.Rect) -> str | None:
        for where, band in (("beside", pymupdf.Rect(r.x1, r.y0 - 3, r.x1 + 1.5 * IN, r.y1 + 3)),
                            ("under", pymupdf.Rect(r.x0 - 1.0 * IN, r.y1, r.x1 + 1.0 * IN, r.y1 + 0.3 * IN))):
            got = [w for w in words if band.contains(pymupdf.Point((w[0] + w[2]) / 2, (w[1] + w[3]) / 2)) and free(w)]
            if len(got) >= 2 or any(len(w[4]) >= 5 for w in got):   # "ALLUVIUM" is a whole name
                return where
        return None

    placed = [(r, f, described(r)) for r, f in boxes]
    entries: dict[str, dict] = {}
    for under in (False, True):
        legend = [(r, f) for r, f, where in placed if where == ("under" if under else "beside")]
        if len(legend) < 3:
            continue
        # Legend boxes are one width (a unit drawn in two patterns can be
        # taller); other described boxes are a chart's, and would cut the
        # columns short.
        wide = float(np.median([r.width for r, _ in legend]))
        tall = float(np.median([r.height for r, _ in legend]))
        legend = [(r, f) for r, f in legend if abs(r.width / wide - 1) < 0.1 and 0.9 * tall < r.height < 2.2 * tall]
        # Columns of boxes, left to right; each column's text runs to the next.
        cols: list[list] = []
        for r, f in sorted(legend, key=lambda b: b[0].x0):
            if cols and abs(r.x0 - cols[-1][0][0].x0) < 0.1 * IN:
                cols[-1].append((r, f))
            else:
                cols.append([(r, f)])
        pitch = float(np.median(np.diff([c[0][0].x0 for c in cols]))) if len(cols) > 1 else 3.0 * IN
        heading = None
        for k, col in enumerate(cols):
            col.sort(key=lambda b: b[0].y0)
            if under:
                # names centred under the boxes: the column is centred on them
                mid, half = (col[0][0].x0 + col[0][0].x1) / 2, min(pitch, 4.0 * IN) / 2
                clip = pymupdf.Rect(mid - half, page.rect.y0, mid + half, page.rect.y1) & page.rect
            else:
                x0 = col[0][0].x0 - 0.3 * IN
                nxt = cols[k + 1][0][0].x0 if k + 1 < len(cols) else col[0][0].x0 + pitch
                clip = pymupdf.Rect(x0, page.rect.y0, min(nxt, col[0][0].x0 + 1.5 * pitch) - 0.3 * IN,
                                    page.rect.y1) & page.rect
            img = render(page, dpi, clip=clip)
            s = dpi / 72.0
            px = [((r.x0 - clip.x0) * s, (r.y0 - clip.y0) * s, (r.x1 - clip.x0) * s, (r.y1 - clip.y0) * s)
                  for r, _ in col]
            got = vision.swatch_legend(img, px, dpi, under=under)
            if got is None:
                return []
            for g in got["boxes"]:
                heading = g["heading"] or heading
                r, fill = col[g["i"]]
                if not g["name"]:
                    continue
                name, age = g["name"], _heading_age(heading)
                if age is None:
                    # no age heading over it: the age may follow the name in
                    # parentheses ("Entrada Sandstone (Middle Jurassic)"), and a
                    # heading that isn't an age is the formation a member
                    # belongs to ("Chinle Formation" over "Upper member")
                    parsed = _parse(name)
                    if parsed["age"]:
                        name, age = parsed["name"] or name, parsed["age"]
                    if heading and not AGE_WORDS.search(heading) and heading.lower() not in name.lower() \
                            and re.search(r"(?i)\b(member|tongue|part)\b", name):
                        name = f"{name} of {heading}"
                for sym in re.split(r"[,;/]", g["symbol"]):   # one box for two units: "Qes, Qed"
                    sym = sym.rstrip("?")
                    if not SYMBOL_RE.match(sym):
                        continue
                    if sym not in entries:
                        entries[sym] = {"symbol": sym, "fill": fill, "name": name, "age": age, "description": None,
                                        "source": f"vision:{vision.READER}"}
                    elif entries[sym]["age"] is None and age:
                        entries[sym]["age"] = age     # the chart of units gives the age its description lacks
            heading = got["heading"] or heading
    return list(entries.values())


def _heading_age(heading: str | None) -> str | None:
    """'Cretaceous-Jurassic Rocks' → 'Cretaceous and Jurassic'; None if the
    heading names no geologic time."""
    if not heading or not AGE_WORDS.search(heading):
        return None
    age = re.sub(r"(?i)\b(rocks?|deposits?|units?|strata)\b", "", heading)
    age = re.sub(r"\s*[-–—/]\s*", " and ", age)
    return re.sub(r"\s+", " ", age).strip(" ,.:") or None


def canonical_symbol(text: str, known: set[str], strict: bool = False) -> str | None:
    """A map-unit symbol from a label's text, tolerant of how age glyphs come out.

    Geology fonts and OCR both mangle the Pennsylvanian IP and Cambrian Ꞓ:
    `&e`, `[Pe`, `Pe` for IPe; `_s`, `Cs` for Ꞓs. With a legend, only its
    symbols count; without one, only short symbol-shaped words.
    """
    t = text.strip(".,:;()[]{}'’ ")
    if not t or len(t) > 8:
        return None
    cands = [t, t.replace("&", "IP").replace("_", "Ꞓ")]
    if t[0] == "C":
        cands.append("Ꞓ" + t[1:])
    if t[:2] in ("[P", "|P", "lP", "1P", "]P", "!P", "IP", "lP"):
        cands.append("IP" + t[2:])
    if t[0] == "P":
        cands.append("I" + t)
    if t[:2] in ("Tr", "TR", "Ŧ"):
        cands.append("TR" + t[2:])
    for c in cands:
        if c in known:
            return c
    # Not in the legend (a plate's legend can be partial): a text-layer label is
    # still trusted if it is symbol-shaped; an OCR reading is not.
    sym = cands[1]
    if not strict and SYMBOL_RE.match(sym) and len(sym) <= 6 and sym[0] in AGE_LETTERS \
            and (len(sym) <= 3 or not sym[1:].islower() or sym[:2] in ("Kd", "Km", "Jm", "Je", "Tb", "Ts")):
        return sym
    return None


LIGATURES = ("TR", "IP", "pꞒ", "Ꞓ")
LIGATURE_READINGS = ("TR", "Tr", "Ƭr", "Ƭ", "T", "IP", "lP", "pꞒ", "Ꞓ", "C", "P", "p")


def read_symbol(text: str, known: set[str], strict: bool = True) -> str | None:
    """The legend symbol a label read by a vision model stands for.

    The age ligatures come out many ways: the Triassic TR as 'Tr', 'T', 'Ƭr'
    or the Cambrian glyph (USGS I-2088's 'TRk' was read 'Trk', 'Tk' and
    'Ꞓk'). A label that is one of those readings and a tail is the legend's
    ligature symbol with that tail, when there is exactly one. With no legend
    to go by, or one that may be partial (`strict` False), any
    symbol-shaped label counts.

    A symbol written another way is read last, where one unit of the legend
    alone fits: pꞒ as pC, the PIP of Permian and Pennsylvanian rocks as IPP,
    PPP or PP, a small l or i as a capital I (`_ways_to_write`; Bulletin
    1118's three Precambrian units and the Wells formation's PIPwu went
    without a name, 2026-12-21), the Triassic ligature as Tk (PP 855's TRt
    and JTRn, read as Tkt and JTkn)."""
    if text in known:
        return text
    t = _cambrian(text).strip(".,:;()[]{}'’ ").rstrip("?")
    if not t or len(t) > 8:
        return None
    if t in known:
        return t
    c = canonical_symbol(t, known, strict=bool(known))
    if c:
        return c
    for pre in LIGATURE_READINGS:
        if t.startswith(pre) and len(t) > len(pre):
            tail = t[len(pre):]
            hits = [k for k in known if any(k.startswith(lig) and k[len(lig):] == tail for lig in LIGATURES)]
            if len(hits) == 1:
                return hits[0]
    ways = _ways_to_write(t) | _ways_to_write(TRIASSIC_AS_TK.sub("TR", re.sub("['’]", "", t)))
    hits = [k for k in known if ways & _ways_to_write(k)]
    if len(hits) == 1:
        return hits[0]
    return None if strict else canonical_symbol(t, known, strict=False)


TRIASSIC_AS_TK = re.compile(r"^Tk(?=[a-z])|(?<=^J)Tk?(?=[a-z])")
CAMBRIAN = str.maketrans({"€": "Ꞓ", "Є": "Ꞓ", "Ɛ": "Ꞓ", "Ћ": "Ŧ"})     # how a vision model writes the barred C, and the T with an R


def _cambrian(text: str) -> str:
    return str(text).translate(CAMBRIAN).replace("Ŧ", "TR")


UNIT_SHAPED = re.compile(r"(?:pꞒ[A-Za-z]{0,4}|(?:[QTKJPMDSOꞒZYXWAI]|Cz|Mz|Pz|TR|Ti)+[a-z]{0,5})(?:\d{1,2}[a-z]{0,2})?"
                         r"|[A-Z][a-z]{1,5}\d{0,2}[a-z]?|[a-z]{2,4}\d{0,2}|[a-z]\d{1,2}")


def unit_shaped(text: str) -> str | None:
    """A label a vision model read on a section, as a symbol, where it has the
    shape of one: age letters and small ones with or without a number after
    them (Tru2, pꞒp1, Klfs3), or small letters alone (ls, wq1). Not one letter
    by itself, and not two units in one label (Qal+Qc). For labels of units
    the legend lacks. What `canonical_symbol` takes for a symbol without a
    legend is meant for words any reader gave: 2,562 labels of 633 kinds on
    1,076 scanned sections were dropped by it, and the rock each stood in was
    a neighbour's to name (Bulletin 1141-K's Prichard, pꞒp1, was Kgd;
    Bulletin 1141-H's gneiss, p€pi, Tgp, 2026-12-22)."""
    t = re.sub(r"[\s.,:;()\[\]{}'’?]", "", _cambrian(text))
    return t if len(t) <= 8 and UNIT_SHAPED.fullmatch(t) and t not in ("UL", "RB", "SL", "MSL") else None


PERMO_PENNSYLVANIAN = re.compile(r"^(?:PIPP|IPPP|IPIP|PPIP|PIP|IPP|PPP|PlP|P1P|PP)(?!P)")


def _ways_to_write(symbol: str) -> set[str]:
    """A symbol as a keyboard gives it, with its PIP written one way, and that
    with each capital I after its age letters as an l or an i."""
    s = PERMO_PENNSYLVANIAN.sub("PIP", keyboard(symbol.replace("€", "Ꞓ")))
    at = [i for i, ch in enumerate(s) if ch == "I" and i and s[i + 1:i + 2] != "P"]
    return {s} | {s[:i] + ch + s[i + 1:] for i in at for ch in "li"}


def pennsylvanian(symbol: str, age: str | None) -> str:
    """A symbol read from a legend with its Pennsylvanian IP as IP: a vision
    model writes the glyph as a plain P where it reads a column of names, and
    the age beside the unit tells it from the Permian. Pwl of the
    Pennsylvanian is IPwl, PPe PIPe whatever its age says (two capital Ps are
    nothing else), PMb of the Mississippian and Pennsylvanian IPMb."""
    m = re.match(r"[A-Z]+", symbol)
    if not m or symbol[m.end():m.end() + 1] == "z":
        return symbol       # Pz, the Paleozoic
    ages, tail = PERMO_PENNSYLVANIAN.sub("PIP", m[0]), symbol[m.end():]
    old = (age or "").lower()
    if "pennsylvanian" in old:
        ages = {"PM": "IPM", "MP": "MIP", "P": "P" if "permian" in old else "IP"}.get(ages, ages)
    return ages + tail


# Age characters a keyboard has no key for, and the letters typed for them.
AGE_GLYPHS = {"Ꞓ": "C", "€": "C", "Ŧ": "TR", "ᴚ": "R"}


def keyboard(symbol: str) -> str:
    """A symbol as a keyboard gives it: its age characters as plain letters
    (Ꞓ as C, Ŧ as TR), as the release's ASCII `MapUnit` has them. Two symbols
    with one keyboard form are one unit, whoever typed it and however the
    legend was read."""
    for glyph, typed in AGE_GLYPHS.items():
        symbol = symbol.replace(glyph, typed)
    return symbol


def _pennsylvanian_as_p(s: str) -> str:
    return keyboard(s).replace("IP", "P")


def typed_symbol(text: str, known) -> str | None:
    """The legend symbol a reviewer typed on a keyboard: `pCpu` for `pꞒpu`,
    `PPwu` for `PIPwu`, `Trdl` for `TRdl`. The one symbol of `known` with the
    same keyboard form, then the same with the Pennsylvanian IP typed as P
    (as Permian is), then with case ignored too; None when none is, or
    several are. A Permian Pm typed where the legend lacks it and has a
    Pennsylvanian IPm comes back IPm: the review page shows the match before
    it is used, and a reviewer can keep what they typed (`as_typed`)."""
    t = text.strip()
    if t in known:
        return t
    for f in (keyboard, _pennsylvanian_as_p, lambda s: _pennsylvanian_as_p(s).upper()):
        hits = [k for k in known if f(k) == f(t)]
        if len(hits) == 1:
            return hits[0]
        if hits:
            return None
    return None


def _ages(symbol: str):
    """Where a symbol's age letters are: an optional Precambrian p and the
    capitals that follow it (`pC` of pCrb, `PIP` of PIPwu, `DC` of DCs)."""
    return re.match(r"p?[A-ZꞒŦ€]+", symbol)


def _cambrian_at(symbol: str) -> list[int]:
    """Where a plain C stands for Cambrian among a symbol's age letters (Cz is
    the Cenozoic)."""
    m = _ages(symbol)
    return [i for i in range(m.end()) if symbol[i] == "C" and symbol[i + 1:i + 2] != "z"] if m else []


def printed_symbol(text: str, known) -> str:
    """A symbol typed on a keyboard for a unit the legend lacks, as the map
    prints its ages: a Cambrian C as Ꞓ (pCb as pꞒb, DC as DꞒ), unless the
    map's legend (`known`) writes Cambrian as a plain C and never as Ꞓ. With
    nothing in the legend to go by, Ꞓ, as USGS prints it. A P can't be told
    Permian from Pennsylvanian (IP) on a keyboard and is left as typed."""
    t = text.strip()
    at = _cambrian_at(t)
    if not at:
        return t
    if any(_cambrian_at(k) for k in known) and not any("Ꞓ" in k for k in known):
        return t
    return "".join("Ꞓ" if i in at else ch for i, ch in enumerate(t))


# First letters of map-unit symbols: the age (Quaternary, Tertiary, Cretaceous,
# Jurassic, TRiassic, Permian, IPennsylvanian, Mississippian, Devonian,
# Silurian, Ordovician, Cambrian, Z/Y/X/W Proterozoic-Archean, p€ Precambrian).
AGE_LETTERS = set("QTKJPIMDSOꞒZYXWp")


def decoded_words(page: pymupdf.Page, clip: pymupdf.Rect) -> list[tuple]:
    """Text-layer words in a region with symbol fonts decoded, as word tuples."""
    table = glyphs(page)
    return [(sp["bbox"].x0, sp["bbox"].y0, sp["bbox"].x1, sp["bbox"].y1, decode(sp["text"], sp["font"], table).strip())
            for sp in _spans(page, clip=clip)]


def _canonical(sym: str, known: set[str]) -> str | None:
    """Match a section label to a legend symbol (Cambrian is sometimes set as plain C)."""
    sym = sym.rstrip("?")
    if sym in known:
        return sym
    if sym.startswith("C") and "Ꞓ" + sym[1:] in known:
        return "Ꞓ" + sym[1:]
    return None


def _colour_dist(a, b) -> float:
    if a is None or b is None:
        return float("inf")
    return float(np.abs(np.array(a) - np.array(b)).sum())


def attribute(page: pymupdf.Page, frame: pymupdf.Rect, fills: list, legend: list[dict],
              words: list | None = None, prior: dict | None = None) -> list[dict]:
    """A unit for each section polygon: by a label inside it, else by colour.

    `words` are OCR words, for a plate whose labels aren't in a text layer;
    they count only when they match a legend symbol. `prior` is what labels
    on the map's other sections say a fill colour is (`colour_votes`), for
    colours several legend units share.

    Returns one dict per fill, in order: {"symbol", "how"}.
    """
    known = {e["symbol"] for e in legend}
    labels = []
    table = glyphs(page)
    for s in _spans(page, clip=frame):
        sym = decode(s["text"], s["font"], table).strip()
        if SYMBOL_RE.match(sym):
            c = _canonical(sym, known)
            if c:
                labels.append((Point((s["bbox"].x0 + s["bbox"].x1) / 2, (s["bbox"].y0 + s["bbox"].y1) / 2), c))
    for w in words or []:
        if frame.x0 <= (w[0] + w[2]) / 2 <= frame.x1 and frame.y0 <= (w[1] + w[3]) / 2 <= frame.y1:
            c = canonical_symbol(w[4], known, strict=True)
            if c:
                labels.append((Point((w[0] + w[2]) / 2, (w[1] + w[3]) / 2), c))
    by_colour: dict[tuple, list[str]] = {}
    for e in legend:
        if e["fill"] is not None:
            by_colour.setdefault(e["fill"], []).append(e["symbol"])

    def exact(rgb) -> list[str]:
        return [sym for fill, syms in by_colour.items() if _colour_dist(fill, rgb) < 0.02 for sym in syms]

    # 1. A fill that is exactly a legend swatch's colour is that unit (labels can
    #    sit beside a thin unit rather than in it); a label only breaks ties
    #    between units that share a colour.
    from .regions import pick_label

    out: list[dict | None] = []
    for geom, rgb in fills:
        hits = [(pt, c) for pt, c in labels if geom.contains(pt)]
        cands = exact(rgb)
        if len(cands) == 1:
            out.append({"symbol": cands[0], "how": "legend_colour"})
        elif cands and any(c in cands for _, c in hits):
            out.append({"symbol": pick_label([h for h in hits if h[1] in cands], geom), "how": "label+colour"})
        elif hits and not cands:
            out.append({"symbol": pick_label(hits, geom), "how": "label"})
        else:
            out.append(None)
    # 2. Unresolved polygons take the unit of a resolved one with the same fill,
    #    else the nearest legend colour within tolerance.
    votes: dict[tuple, dict[str, int]] = {}
    for (geom, rgb), r in zip(fills, out):
        if r:
            votes.setdefault(rgb, {}).setdefault(r["symbol"], 0)
            votes[rgb][r["symbol"]] += 1
    for i, (geom, rgb) in enumerate(fills):
        if out[i]:
            continue
        if rgb in votes:
            out[i] = {"symbol": max(votes[rgb], key=votes[rgb].get), "how": "section_colour"}
            continue
        if prior and rgb in prior:
            out[i] = {"symbol": max(prior[rgb], key=prior[rgb].get), "how": "map_colour"}
            continue
        if len(exact(rgb)) > 1:
            # Several units share this colour (a formation and the group it is
            # lumped into on sections) and no label on the map says which:
            # don't guess.
            out[i] = {"symbol": None, "how": "unmatched"}
            continue
        best = min(legend, key=lambda e: _colour_dist(e["fill"], rgb), default=None)
        if best and _colour_dist(best["fill"], rgb) < 0.06:
            out[i] = {"symbol": best["symbol"], "how": "near_legend_colour"}
        else:
            out[i] = {"symbol": None, "how": "unmatched"}
    return out


def colour_votes(fills: list, attribution: list, into: dict | None = None) -> dict:
    """Fill colour → {symbol: polygons} for polygons a printed label named,
    added to `into`: evidence one section's labels give the others."""
    votes = into if into is not None else {}
    for (_, rgb), a in zip(fills, attribution):
        if a and a["symbol"] and a["how"] in ("label", "label+colour"):
            votes.setdefault(rgb, {}).setdefault(a["symbol"], 0)
            votes[rgb][a["symbol"]] += 1
    return votes


# ---------------------------------------------------------------- publish-time links

def base_name(name: str | None) -> str | None:
    """'Leadville Limestone' → 'Leadville'; generic descriptions → None."""
    if not name:
        return None
    words = name.replace(",", " ").split()
    for i, w in enumerate(words):
        if w in RANKS and i > 0:
            stem = " ".join(words[:i])
            return stem if stem[:1].isupper() else None
    return None


# Pre-1990s maps divide the Proterozoic into Early/Middle/Late.
OLD_AGE_NAMES = {"Late Proterozoic": "Neoproterozoic", "Middle Proterozoic": "Mesoproterozoic",
                 "Early Proterozoic": "Paleoproterozoic", "Precambrian": "Precambrian"}


def age_range(age: str | None, intervals: dict[str, tuple[float, float]]) -> tuple[float, float] | None:
    """'Permian and Pennsylvanian' → (298.9 … 251.9 young, 323.4 old) via Macrostrat intervals."""
    if not age:
        return None
    tops, bottoms = [], []
    for part in re.split(r"\band\b|\bto\b|,|/", age.replace("?", "")):
        p = part.strip()
        if not p:
            continue
        p = re.sub(r"(?i)^lower\b", "Early", p)
        p = re.sub(r"(?i)^upper\b", "Late", p)
        p = re.sub(r"(?i)^(early|middle|late|latest|earliest)\b", lambda m: m[1].capitalize(), p)
        p = p.replace("Latest ", "Late ").replace("Earliest ", "Early ")
        p = OLD_AGE_NAMES.get(p, p)
        hit = intervals.get(p) or intervals.get(p.split()[-1])
        if hit:
            tops.append(hit[0])
            bottoms.append(hit[1])
    return (min(tops), max(bottoms)) if tops else None
