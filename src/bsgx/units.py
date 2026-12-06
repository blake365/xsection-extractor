"""Step 6: which map unit each section polygon is.

On a born-digital plate the legend ("Description of map units") is a column of
coloured swatches, each holding the unit's symbol, with its description beside
it: "Leadville Limestone (Mississippian)—Gray to bluish-gray…". A section
polygon is named by the symbol printed inside it, else by matching its fill to
a swatch. Geology symbol fonts encode age glyphs as ASCII in the text layer
(CGS `aaaGeology`: `&` = Pennsylvanian IP, `_` = Cambrian Ꞓ), so symbols are
decoded per font before matching.

Ages are resolved to Macrostrat interval ranges, and names to Macrostrat strat
names and Geolex, at publish time (`unit_links`).
"""

import re

import numpy as np
import pymupdf
from shapely.geometry import Point

from .pdfgeom import PT_PER_IN as IN

GEO_FONTS = ("geology", "geoage")
SYMBOL_RE = re.compile(r"^[A-Za-zꞒ]{1,7}\??$")
RANKS = ("Formation", "Group", "Member", "Limestone", "Dolomite", "Shale", "Sandstone", "Quartzite",
         "Conglomerate", "Evaporite", "Siltstone", "Mudstone", "Granite", "Gneiss", "Schist", "Basalt",
         "Tuff", "Suite", "Complex", "Supergroup", "Alloformation", "Phyllite", "Marble", "Slate")


def decode(text: str, font: str) -> str:
    """Undo a geology symbol font's ASCII stand-ins for age glyphs."""
    if any(g in font.lower() for g in GEO_FONTS):
        return text.replace("&", "IP").replace("_", "Ꞓ")
    return text


def _spans(page: pymupdf.Page, clip: pymupdf.Rect | None = None) -> list[dict]:
    out = []
    for b in page.get_text("dict", clip=clip)["blocks"]:
        for line in b.get("lines", []):
            for s in line["spans"]:
                if s["text"].strip():
                    out.append({"bbox": pymupdf.Rect(s["bbox"]), "text": s["text"], "font": s["font"]})
    return out


def _line_text(line: dict) -> str:
    return "".join(decode(ch["c"], sp["font"]) for sp in line["spans"] for ch in sp.get("chars", []))


def _lines(page: pymupdf.Page) -> list[dict]:
    """Text lines with symbol fonts decoded, for reading legend descriptions.

    Uses the PDF's own space characters: PyMuPDF's synthesized spaces come from
    glyph widths, which some fonts get wrong ("Form ation"). PDFs with almost no
    real spaces fall back to synthesized ones.
    """
    flags = pymupdf.TEXTFLAGS_RAWDICT | pymupdf.TEXT_INHIBIT_SPACES
    real = page.get_text("rawdict", flags=flags)
    n_real = sum(ch["c"] == " " for b in real["blocks"] for l in b.get("lines", [])
                 for sp in l["spans"] for ch in sp["chars"])
    n_chars = sum(len(sp["chars"]) for b in real["blocks"] for l in b.get("lines", []) for sp in l["spans"])
    d = real if n_chars and n_real / n_chars > 0.05 else page.get_text("rawdict")
    out = []
    for b in d["blocks"]:
        for line in b.get("lines", []):
            text = re.sub(r"\s+", " ", _line_text(line)).strip()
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
    swatches = []
    for d in page.get_drawings():
        r = d["rect"]
        if not d["items"] or not _is_box(d):
            continue
        if not (0.15 * IN < r.width < 0.8 * IN and 0.08 * IN < r.height < 0.65 * IN):
            continue
        if any(ex.intersects(r) for ex in exclude):
            continue
        # Outline-only boxes (line-drawing maps) have no colour to match on.
        fill = tuple(round(c, 4) for c in d["fill"][:3]) if d.get("fill") is not None else None
        swatches.append((r, fill))
    spans = _spans(page)
    lines = _lines(page)
    blocks = page.get_text("blocks")
    entries: dict[str, dict] = {}
    for r, fill in swatches:
        inside = sorted((s for s in spans if r.contains(Point((s["bbox"].x0 + s["bbox"].x1) / 2,
                                                                (s["bbox"].y0 + s["bbox"].y1) / 2).coords[0])),
                        key=lambda s: s["bbox"].x0)
        symbol = "".join(decode(s["text"], s["font"]) for s in inside).strip()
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
        prev = entries.get(symbol)
        # the correlation chart repeats swatches without descriptions; keep the described one
        if prev is None or len(entry["description"]) > len(prev["description"]):
            entries[symbol] = entry
    return list(entries.values())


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


# First letters of map-unit symbols: the age (Quaternary, Tertiary, Cretaceous,
# Jurassic, TRiassic, Permian, IPennsylvanian, Mississippian, Devonian,
# Silurian, Ordovician, Cambrian, Z/Y/X/W Proterozoic-Archean, p€ Precambrian).
AGE_LETTERS = set("QTKJPIMDSOꞒZYXWp")


def decoded_words(page: pymupdf.Page, clip: pymupdf.Rect) -> list[tuple]:
    """Text-layer words in a region with symbol fonts decoded, as word tuples."""
    return [(sp["bbox"].x0, sp["bbox"].y0, sp["bbox"].x1, sp["bbox"].y1, decode(sp["text"], sp["font"]).strip())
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


def attribute(page: pymupdf.Page, frame: pymupdf.Rect, fills: list, legend: list[dict]) -> list[dict]:
    """A unit for each section polygon: by a label inside it, else by colour.

    Returns one dict per fill, in order: {"symbol", "how"}.
    """
    known = {e["symbol"] for e in legend}
    labels = []
    for s in _spans(page, clip=frame):
        sym = decode(s["text"], s["font"]).strip()
        if SYMBOL_RE.match(sym):
            c = _canonical(sym, known)
            if c:
                labels.append((Point((s["bbox"].x0 + s["bbox"].x1) / 2, (s["bbox"].y0 + s["bbox"].y1) / 2), c))
    by_colour: dict[tuple, list[str]] = {}
    for e in legend:
        if e["fill"] is not None:
            by_colour.setdefault(e["fill"], []).append(e["symbol"])

    def exact(rgb) -> list[str]:
        return [sym for fill, syms in by_colour.items() if _colour_dist(fill, rgb) < 0.02 for sym in syms]

    # 1. A fill that is exactly a legend swatch's colour is that unit (labels can
    #    sit beside a thin unit rather than in it); a label only breaks ties
    #    between units that share a colour.
    out: list[dict | None] = []
    for geom, rgb in fills:
        hits = [c for pt, c in labels if geom.contains(pt)]
        cands = exact(rgb)
        if len(cands) == 1:
            out.append({"symbol": cands[0], "how": "legend_colour"})
        elif cands and any(h in cands for h in hits):
            out.append({"symbol": max((h for h in hits if h in cands), key=hits.count), "how": "label+colour"})
        elif hits and not cands:
            out.append({"symbol": max(set(hits), key=hits.count), "how": "label"})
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
        best = min(legend, key=lambda e: _colour_dist(e["fill"], rgb), default=None)
        if best and _colour_dist(best["fill"], rgb) < 0.06:
            out[i] = {"symbol": best["symbol"], "how": "near_legend_colour"}
        else:
            out[i] = {"symbol": None, "how": "unmatched"}
    return out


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
