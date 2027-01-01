"""The ages a printed legend gives its units, for those read without one.

A legend prints an age in one of three places: in brackets after the unit's name, in a heading over it or after the name of the
formation it is a part of, or beside a brace along the boxes, set on its side: the epoch on the left, often, and the period on the
right ("Lower Cambrian" and "CAMBRIAN", Bulletin-sized columns of 1900 to 1980). The readers of legends (`units.py`,
`vision.legend_entries`) look at a box with its name, and a picture that begins at the boxes cuts the left brace off: in 0.6.2, 6,722
of the 18,390 units drawn had a name and no age, on 818 maps (Blake, 2027-01-01: "check for age in parentheses after name in
legend. Also check left side of legend boxes for age").

So a map's units that have a name and no age are looked up once more, after its sections are read: first in the words of its plates
and its text, for a bracket after the name (`in_words`), then by asking a vision model about a picture of the whole list with what
stands on both sides of it (`asked`). Where the list is, its units' names say (`lists`). An age the symbol's letters can't have is
not taken. An entry says where its age is from (`age_from`).

`check` does it at the end of a map, and `tools/fill_ages.py` for records made before."""
import hashlib
import json
import os
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

import numpy as np

from . import ages

IN = 72.0
NEAR_IN = 1.2           # names printed nearer each other than this are of one list
LEAST = 3               # names in a list
SIDES_IN = (2.3, 3.4)   # shown to the left of the names and to the right of where they begin: the boxes, the text and a brace on each side
ENDS_IN = 0.6           # ... and over and under them
AREA_IN2 = 190.0        # of a sheet in one picture: 78 dpi, where 8-point type can be read
OVERLAP_IN = 1.2        # two pieces of a list share this much
MOST = 45               # units asked about in one question
PICTURES = 6            # of one map, the longest lists first

ASK = (
    "It is the legend of a geologic map. A geologic age can be printed in it in these places: in parentheses after a unit's name; in a heading "
    "over a group of units; after the name of a formation or group, for the members and parts listed under it; or beside a brace, bracket or "
    "line that runs along a group of units, at their left or their right, often turned on its side. Many legends have a brace on both sides: one "
    "for the epoch ('Lower Cambrian', 'Pleistocene') and one for the period ('CAMBRIAN', 'QUATERNARY'). For each of the units listed below, find "
    "it in the picture and say which age is printed for it. Give the age that says most ('Lower Cambrian' and not 'CAMBRIAN' where a unit is "
    "within both braces; 'Upper Cretaceous' where one says 'Upper' and the other 'CRETACEOUS'), as printed, without words that are no age. Look where each "
    "brace begins and ends, and give its age only to the units within it. Do not work an age out from the letters of a symbol or from what you "
    "know of a formation: where the picture prints none for a unit, or the unit is not in the picture, give null. Reply with ONLY a JSON array of "
    "{{\"n\": int, \"age\": str|null, \"where\": \"name\"|\"heading\"|\"left\"|\"right\"|null}}, one for each number. The units: {units}")


# ---------------------------------------------------------------- where a legend is

def norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", text).lower())


def words_of(plate) -> list[tuple]:
    """A page's words with their boxes, in the order they are printed: of its text, or as OCR read them when it was checked
    (none is read here)."""
    from .config import CACHE_DIR

    words = [tuple(w[:5]) for w in plate.page.get_text("words")]
    if len(words) > 200 and plate.prof.get("text_layer") == "native":
        return words
    dpi = min(700, int(round(300 / plate.scale))) if plate.scale < 0.9 else 300        # as `check.Plate.add_ocr` asks for them
    key = hashlib.sha1(f"{plate.sha}:{(plate.orig_page or plate.page).number}:{dpi}:tsv2".encode()).hexdigest()[:20]
    if (CACHE_DIR / "ocr" / f"{key}.json").exists():
        plate.add_ocr()
    return [tuple(w[:5]) for w in plate.words or []] or words


def lists(words: list[tuple], names: list[str]) -> list[tuple[int, tuple]]:
    """Where units are listed on a page: how many of them, and the box of the list, the longest first. Found by their names: one
    printed in full is hardly anywhere else on a sheet."""
    at = defaultdict(list)
    for w in words:
        if t := norm(w[4]):
            at[t].append(w[:4])
    at = {t: np.array(b, float) for t, b in at.items()}
    found = []          # (which unit, box)
    for n, name in enumerate(names):
        want = [t for t in map(norm, re.split(r"[\s\-–—/,()]+", name)) if t and t not in ("of", "the", "and", "in", "or", "with")][:4]
        if not want or want[0] not in at or (len(want) == 1 and len(want[0]) < 6):
            continue
        for b in at[want[0]]:
            high = max(4.0, b[3] - b[1])
            boxes = [b]
            for t in want[1:]:      # after it on its line, or on the next one or two: words read off a scan are in no order
                c = at.get(t)
                if c is None:
                    continue
                dx, dy = c[:, 0] - b[0], c[:, 1] - b[1]
                same = (np.abs(dy) < 0.6 * high) & (dx > 0) & (dx < 4 * IN)
                under = (dy >= 0.6 * high) & (dy < 3.2 * high) & (np.abs(dx) < 2.5 * IN)
                k = np.flatnonzero(same | under)
                if len(k):
                    boxes.append(c[k[np.argmin(np.abs(dx[k]) + 3 * np.abs(dy[k]))]])
            if len(boxes) >= min(len(want), 2):
                q = np.array(boxes)
                found.append((n, (q[:, 0].min(), q[:, 1].min(), q[:, 2].max(), q[:, 3].max())))
    # names near one another are a list
    of = list(range(len(found)))

    def root(i: int) -> int:
        while of[i] != i:
            of[i] = of[of[i]]
            i = of[i]
        return i
    B = np.array([b for _, b in found]) if found else np.zeros((0, 4))
    for i in range(len(found)):
        dx = np.maximum(0, np.maximum(B[:, 0] - B[i, 2], B[i, 0] - B[:, 2]))
        dy = np.maximum(0, np.maximum(B[:, 1] - B[i, 3], B[i, 1] - B[:, 3]))
        for j in np.flatnonzero((dx < NEAR_IN * IN) & (dy < 2 * NEAR_IN * IN)):
            of[root(int(j))] = root(i)
    groups = defaultdict(list)
    for i in range(len(found)):
        groups[root(i)].append(i)
    out = []
    for g in groups.values():
        units = len({found[i][0] for i in g})
        if units >= min(LEAST, max(2, len(names))):
            b = B[g]
            out.append((units, (b[:, 0].min(), b[:, 1].min(), b[:, 2].max(), b[:, 3].max())))
    return sorted(out, key=lambda x: -x[0])


# ---------------------------------------------------------------- what its words say

def in_words(texts: list[str], entry: dict) -> str | None:
    """The age in brackets right after a unit's name wherever that is printed: in a plate's own text or the map's. None where
    two places give two ages ("Upper member" of one formation and of another)."""
    name = re.sub(r"\s+", " ", entry["name"]).strip()
    if len(name) < 6 or " " not in name:
        return None
    found: dict[str, str] = {}
    want = re.compile(r"(?<![\w-])" + r"\s+".join(map(re.escape, name.split())), re.I)
    for text in texts:
        for m in want.finditer(text):
            got = ages.bracketed(text[m.start():m.end() + 160])
            if got and got[0] - (m.end() - m.start()) <= 2 and len(got[2]) < 80:
                found.setdefault(norm(got[2]), got[2])
    if len(found) != 1:
        return None
    age, = found.values()
    return None if ages.agrees(entry["symbol"], age) is False else age


def joined(text: str) -> str:
    """A text layer's lines as running text."""
    return re.sub(r"\s+", " ", re.sub(r"(?<=[a-z])-\s*\n\s*(?=[a-z])", "", text))


# ---------------------------------------------------------------- what its picture says

def pictures(page, box: tuple) -> list[tuple[np.ndarray, int]]:
    """A list of units with what stands on both sides of it, as (picture, pieces in it): in strips where it is wide, and a
    tall strip cut into pieces set side by side, so that its type can be read."""
    import pymupdf

    from .raster import render

    r = pymupdf.Rect(box[0] - SIDES_IN[0] * IN, box[1] - ENDS_IN * IN, box[2] + SIDES_IN[1] * IN, box[3] + ENDS_IN * IN) & page.rect
    wide, high = r.width / IN, r.height / IN
    n = max(1, int(np.ceil(wide * high / AREA_IN2)))
    step = (wide - OVERLAP_IN * 2) / n
    out = []
    for i in range(n):
        x0 = r.x0 + i * step * IN
        strip = pymupdf.Rect(x0, r.y0, min(r.x1, x0 + (step + OVERLAP_IN * 2) * IN), r.y1)
        w = strip.width / IN
        k = max(1, int(round((high / w) ** 0.5)))       # pieces, for a picture about as wide as tall
        dpi = int(min(150, (1_150_000 / (w * (high + (k - 1) * OVERLAP_IN))) ** 0.5))
        img = render(page, dpi, clip=strip)
        if k > 1:
            lap = int(OVERLAP_IN * dpi)
            tall = int(np.ceil((img.shape[0] + (k - 1) * lap) / k))
            sheet = np.full((tall, k * (img.shape[1] + 24) - 24, 3), 255, np.uint8)
            for j in range(k):
                part = img[j * (tall - lap):j * (tall - lap) + tall]
                x = j * (img.shape[1] + 24)
                sheet[:part.shape[0], x:x + part.shape[1]] = part
                if j:
                    sheet[:, x - 14:x - 10] = (255, 0, 0)
            img = sheet
        out.append((img, k))
    return out


def cleaned(age, symbol: str) -> str | None:
    """A model's answer as an age, or None: one that is no age, or one the symbol's letters can't have."""
    if not isinstance(age, str) or not (said := ages.printed(age)):
        return None
    return None if ages.agrees(symbol, said) is False or not ages.holds(said) and not ages.AGE_TEXT.search(said) else said


def asked(plates: list, entries: list[dict], names: list[str], log=print) -> dict[str, dict]:
    """What a vision model reads on the map's lists of units for entries without an age: {symbol: {"age", "where"}}. `names` are
    all its units', by which the lists are found."""
    from . import vision

    if not vision.available() or not entries:
        return {}
    places = [(n, box, p) for p in plates for n, box in lists(words_of(p), names)]
    places = [x for x in sorted(places, key=lambda x: -x[0]) if x[0] >= max(LEAST, 0.2 * max(n for n, _, _ in places))]
    out: dict[str, dict] = {}
    shown = 0
    for _, box, p in places:
        for img, pieces in pictures(p.page, box):
            left = [e for e in entries if e["symbol"] not in out]
            if not left or shown >= PICTURES:
                return out
            shown += 1
            img, _, before = vision._shrink(img)
            cut = (f"The picture shows one tall legend cut into {pieces} pieces, laid left to right with red lines between them; a brace can go "
                   f"on from one piece to the next. " if pieces > 1 else "")
            for a in range(0, len(left), MOST):
                part = left[a:a + MOST]
                units = re.sub(r"[\x00-\x08\x0b-\x1f]", "", "; ".join(f"{i}. {e['symbol']} {e['name'][:90]}" for i, e in enumerate(part, 1)))    # (a font's stray codes)
                got = vision._ask_shrunk(img, cut + ASK.format(units=units), before)
                for g in got if isinstance(got, list) else []:
                    if not isinstance(g, dict) or not isinstance(g.get("n"), int) or not 1 <= g["n"] <= len(part):
                        continue
                    e = part[g["n"] - 1]
                    if said := cleaned(g.get("age"), e["symbol"]):
                        out.setdefault(e["symbol"], {"age": said, "where": g.get("where")})
    return out


# ---------------------------------------------------------------- a map's records

FINE = re.compile(r"(?i)\b(holocene|recent|pleistocene|pliocene|miocene|oligocene|eocene|paleocene|neogene|neocene|paleogene|"
                  + ages.PART[3:-1] + "|" + "|".join(w for names in ages.STAGES.values() for w in names.split()) + r")\b|\bprecambrian\s[WXYZ]\b|terozoic|archean")


def plain(entry: dict) -> bool:
    """Whether a unit's age is a period's name, or an era's, and was read off a heading or a brace: the legend may print the
    epoch beside it. Not one in brackets after the name in the plate's own text, which is all the map says."""
    age, by = entry.get("age") or "", str(entry.get("source") or entry.get("legend_source") or "")
    return bool(ages.holds(age)) and not FINE.search(age) and (by.startswith("vision") or entry.get("age_from") not in (None, "name", "words"))


def finer(age: str | None, new: str | None) -> bool:
    """Whether an age says more than another and nothing against it: "Upper Jurassic" than "JURASSIC", "Mississippian" than
    "Carboniferous". Of several periods it has to have them all: "Cambrian" is no closer than "Cambrian and possibly also
    Ordovician and Silurian", and leaves out what the map says."""
    had, has = ages.holds(age), ages.holds(new)
    if not has or not has <= had:
        return False
    inside = ages.holds((re.search(r"\(([^()]*)\)\s*$", age or "") or [None, None])[1])     # "Carboniferous (Mississippian)" is of one
    several = len({w.lower() for w in ages.AGE_WORDS.findall(age or "")}) > 1 and not (inside and inside < had and inside <= has)
    return (has < had and not several) or has == had and bool(FINE.search(new)) and not FINE.search(age or "")


def coarse(records: list[dict]) -> dict[tuple[str, str], dict]:
    """The units of a map's legend that have a name and an age that is a period only, where a section draws one of them."""
    drawn = any(u.get("name") and plain(u) for r in records for u in (r.get("units") or {}).values())
    return {(e["symbol"], e["name"]): e for r in records for e in [*(r.get("units") or {}).values(), *(r.get("legend") or [])]
            if drawn and e.get("symbol") and e.get("name") and plain(e) and len(e["name"]) < 300}


def missing(records: list[dict]) -> dict[tuple[str, str], dict]:
    """The units of a map's legend that have a name and no age, by symbol and name, where a section draws one of them."""
    drawn = any(u.get("name") and not u.get("age") for r in records for u in (r.get("units") or {}).values())
    return {(e["symbol"], e["name"]): e for r in records for e in [*(r.get("legend") or []), *(r.get("units") or {}).values()]
            if drawn and e.get("symbol") and e.get("name") and not e.get("age") and len(e["name"]) < 300}


def found(records: list[dict], plates: list, texts: list[tuple], log=print) -> dict[tuple[str, str], dict]:
    """The ages the map prints for units without one, and the epochs for those with a period only: {(symbol, name): {"age",
    "where"}}, `where` the place: `name` (in brackets after it), `heading`, `left` or `right` (beside a brace), or `words`
    (after the name, in the text and not seen on the picture)."""
    import pymupdf

    wants = [w for w in (missing(records), coarse(records)) if w]       # asked apart: the first had been asked when the second was thought of
    if not wants:
        return {}
    names = {e["name"]: None for r in records for e in r.get("legend") or [] if e.get("name") and len(e["name"]) < 120}
    said = [joined(p.page.get_text()) for p in plates] + \
        [joined("\n".join(page.get_text() for page in pymupdf.open(path))) for path, _ in texts or () if str(path).lower().endswith(".pdf")]
    out = {}
    for want in wants:
        # one entry a symbol in a question: the other names of it (two readings of one unit) get what it gets, if they read alike
        by_symbol: dict[str, dict] = {}
        for (symbol, _), e in want.items():
            by_symbol.setdefault(symbol, e)
        seen = asked(plates, list(by_symbol.values()), list(names), log)
        for (symbol, name), e in want.items():
            one = by_symbol[symbol]["name"]
            got = seen.get(symbol) if name == one or norm(name)[:8] == norm(one)[:8] else None
            own = in_words(said, e)
            if own and (not got or ages.holds(own) < ages.holds(got["age"])):
                got = {"age": own, "where": "words"}        # "Upper Cretaceous" after its name, under LOWER TERTIARY TO LOWER CRETACEOUS
            if got and (not e.get("age") or finer(e["age"], got["age"])):
                out[symbol, name] = got
    return out


def lay(record: dict, got: dict[tuple[str, str], dict]) -> tuple[int, int]:
    """These ages on a record's units and its legend, where they have none or one that says less, which is kept as `age_read`.
    How many units it draws have one now that had none, and how many a closer one."""
    n = [0, 0]
    for e, drawn in [*((e, 0) for e in record.get("legend") or []), *((u, 1) for u in (record.get("units") or {}).values())]:
        g = got.get((e.get("symbol"), e.get("name")))
        if not g or "reviewer" in (e.get("source"), e.get("legend_source")) or e.get("age") and not (plain(e) and finer(e["age"], g["age"])):
            continue
        n[bool(e.get("age"))] += drawn
        if e.get("age"):
            e["age_read"] = e["age"]
        e["age"], e["age_from"] = g["age"], g["where"]
    return n[0], n[1]


def fill(paths: list[Path], plates: list, texts: list[tuple], log=print) -> tuple[int, int, int, int]:
    """A map's records on disk with the ages its legend prints for units that have none, or a period only: how many drawn
    units had none, how many of them have one now, how many had a period only, and how many of them have an epoch now."""
    records = {p: json.loads(p.read_text()) for p in paths if p.exists()}
    drawn = [u for r in records.values() for u in (r.get("units") or {}).values() if u.get("name")]
    lacked, period = sum(not u.get("age") for u in drawn), sum(plain(u) for u in drawn)
    got = found(list(records.values()), plates, texts, log) if lacked or period else {}
    n = m = 0
    for p, r in records.items() if got else ():
        a, b = lay(r, got)
        n, m = n + a, m + b
        part = p.with_suffix(".part")
        part.write_text(json.dumps(r, indent=1))
        os.replace(part, p)
    if lacked or period:
        log(f"ages: {lacked} unit(s) drawn without one, {n} found on the printed legend; {period} with a period only, {m} made closer")
    return lacked, n, period, m
