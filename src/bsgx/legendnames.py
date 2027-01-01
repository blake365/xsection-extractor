"""Unit names that were read with what isn't theirs, or only in part, put right.

The readers of legends (`units.py`, `vision.legend_entries`) cut a legend into columns and a column's text into entries, and some
cuts fall in the wrong place. Of the 18,073 units with a name that the sections of 0.6.3 draw, some 500 had one that was

- cut off by the edge of a picture ("…ed quartz m…", "[name cut off in image]"),
- a piece of a description, or the line above it ("to glassy dark gray to black flows, locally reddened by oxidation"),
- joined to a heading ("Fossil Mountain Member UNITS SHOWN ONLY IN CROSS SECTION", "Mowry Shale Member of ANGULAR UNCONFORMITY"),
- joined to a note ("Honaker Trail Formation (subsurface only)") or to its description ("Metadiabase dikes—Massive, medium-grained …").

What stands beside a good name goes by rule (`tidy`). Where the name itself is missing or in pieces (`broken`), a vision model is
shown the whole list of units, as for the ages (`legendages.py`), and asked for the names of those (`asked`). An answer has to
hold what was read of the name, or be printed on the plate (`fits`).

It is done after a map's sections are read and not as its legend is: the names are part of what is asked about the sections'
bodies (`bodies.py`), whose kept answers go by the wording. An entry put right says what was read before (`name_read`). Names
that people gave are left alone.

`check` does it at the end of a map, and `tools/fix_names.py` for records made before."""
import difflib
import json
import os
import re
from collections import Counter
from pathlib import Path

from . import ages, legendages, maptext
from .legendages import IN, norm
from .units import unit_shaped

LONG = 120              # letters: a longer name is a description, or has one in it
MOST = 40               # units asked about in one question
PICTURES = 6            # of one map, the longest lists first
CLOSE = 30              # units of one map looked for close up

ASK = (
    "It is the legend of a geologic map, or a part of it: boxes with a symbol, and beside or under each box the name of the unit, often with a "
    "description after the name. For each of the units listed below, find its box by its symbol and give the unit's name as printed: the whole "
    "name, its lines joined into one, without the symbol, without the age in parentheses after it and without the description. Where a "
    "description is printed and no name before it, give the description's first words, up to its first period, semicolon or dash. After each "
    "symbol stands what was read there before. That reading can be cut off ('...' is for what is missing), or be a piece of a description, "
    "another unit's text or a heading: use it only to find the place. If the unit is a member, tongue, bed or part of a formation or group and is "
    "listed under that one's name, give that name as 'of'; never give as 'of' an age, an area ('West part'), a kind of rock ('Bedded rocks'), an "
    "unconformity or a note. Do not complete a name from what you know: where the unit is not in the picture, or its name is not all there, give "
    "null. Reply with ONLY a JSON array of {{\"n\": int, \"name\": str|null, \"of\": str|null}}, one for each number. The units: {units}")


# ---------------------------------------------------------------- by rule

PLACE = re.compile(r"(?i)[\[(][^\[\]()]*\b(?:not shown|cut off)\b[^\])]*[\])]?")       # "[name cut off in image]"
CUT = re.compile(r"…|\.\.\.|^\[|\w\[|\]\w|\[\s*\]|(?i:[\[(][^\[\]()]*\b(?:cut off|not shown)\b|\bcut off (?:in|at|by)\b|\bname not shown\b)")
# an age in brackets that is cut off: "Dakota Sandstone (Upper and Low…"
CUT_AGE = re.compile(r"\s*\(((?:(?:early|middle|late|lower|upper|and|to|or)\s+)*)([a-z]+)(?:…|\.\.\.)$", re.I)
# "(subsurface only)", "—Shown in cross section only", ", undivided, shown only on cross section"
NOTE = re.compile(
    r"(?i)\s*(?:\(\s*(?:units?\s+)?(?:shown\s+)?(?:only\s+)?(?:(?:in|on)\s+)?(?:the\s+)?(?:cross[- ]?sections?|subsurface)(?:\s+(?:only|units?))?\s*\)"
    r"|(?:,|—|–|--|\.)\s*(?:(?:units?\s+)?shown\s+)?(?:only\s+)?(?:in|on)\s+(?:the\s+)?cross[- ]?sections?(?:\s+[A-Z]\b)?(?:\s+only)?\s*$)")
INTO = re.compile(r"(?i)\s*(?:—|–|-|:|Ñ|,)?\s*(?:is |are )?divided into:?\s*$|\s+into:\s*$")
# a heading in capitals run on to a name in small letters
CAPITALS = re.compile(r"^(.*[a-z].*[a-z)])(?<!\bof)(?<!\band)(?<!\bthe)(?<!\bin)\s+((?:[A-Z][A-Z()'’,/-]+\s+){2,}[A-Z()'’-]{2,})$")
# what stands over a group of units and is no formation: "Cutoff shaly member of WEST PART". After an "of" that the legend's
# reader put there (units.read_swatch_legend), or by itself
SIDE = r"(?:[Ee]ast|[Ww]est|[Nn]orth|[Ss]outh|EAST|WEST|NORTH|SOUTH)"
NO_FORMATION = re.compile(
    rf"\s+of\s+(?:(?i:(?:angular |minor |major )?unconformity\??|(?:bedded|stratified|layered) rocks|physical-property stratigraphic units)|"
    rf"{SIDE}(?:ern|ERN)?\s(?i:part)|(?:East|West|North|South|EAST|WEST|NORTH|SOUTH)(?:\s(?i:of))\s[^,;]+|"
    r"(?i:(?:units?\s+)?(?:shown|present)?\s*(?:subsurface|only)\s+(?:only|in\s+.+))|[A-Z][a-z]+(?:-[a-z]+)?,? (?:[a-z-]+,? )*deposits(?: of .+)?)$"
    r"|\s+(?i:(?:local |angular |minor |major )?unconformity\??|units?\s+(?:shown|present)\s+only\s+.+|(?:description|correlation) of map units)$")
DASH = re.compile(r"\s*(?:—|–|--|Ñ(?=[A-Z])|(?<=[a-z)])-(?=\s?[A-Z][a-z]))\s*")
MEMBER = re.compile(r"(?i)\b(members?|tongues?|parts?|units?|beds?|facies|zone|lentils?|lenses)\b")
ASIDE_IN = 40           # letters: what follows a dash and is shorter is of the name ("Lower unit of member C—Metalimestone")


def tidy(name: str) -> tuple[str, str | None]:
    """A name without the heading, the note or the description that was read with it, and the note or description."""
    was = name = re.sub(r"\s+", " ", name.replace("_", " ")).strip().rstrip("*†‡ ")
    name = re.sub(r"\s*\[(?:\d+|unit [^\]]*)\]$", "", name)       # a footnote's number, "[unit Tab]"
    if (m := CUT_AGE.search(name)) and len(m[2]) > 2 and any(w.startswith(m[2].lower()) for w in (*ages.HOLDS, "latest", "earliest", "lower", "upper", "middle")):
        name = name[:m.start()]
    aside = None
    if (m := DASH.search(name)) and m[0].strip() == "—" and 4 <= m.start() <= LONG and len(name) > LONG and not CUT.search(name[:m.start()]) and re.match(r"[A-Z]", name):
        name, aside = name[:m.start()], name[m.end():]
    if CUT.search(name) or LINE.match(name):
        return (name, aside) if not CUT.search(name) else (was, None)
    if m := CAPITALS.match(name):
        name = m[1]
    if (m := NO_FORMATION.search(name)) and (not m[0].startswith(" of ") or MEMBER.search(name[:m.start()]) or "nconformity" in m[0].lower()):
        name = name[:m.start()].strip()
    name = INTO.sub("", name)
    if (m := NOTE.search(name)) and m.start() > 3:
        aside = m[0].strip(" ,.—–-()")
        name = (name[:m.start()] + name[m.end():]).strip(" ,")
    if m := DASH.search(name):
        head, rest = name[:m.start()], name[m.end():]
        hyphen = m[0].strip() == "-"
        if 4 <= len(head) <= LONG and len(rest) > ASIDE_IN and not name.isupper() and not re.match(r"[a-z]", name) and (len(name) > LONG or not hyphen) \
                and not (hyphen and re.search(r"\b[A-Z][\w’']*$", head)):
            aside = f"{rest} {aside or ''}".strip()
            name = head
    # an age in brackets that no reader took for one, by its misprint ("Lower Permain") or its lost end ("(Upper Cretaceous,")
    if (m := re.search(r"\s*\(([^()]*)(\)?)[\s,]*$", name)) and not ages.bracketed(name[:m.start()]) and (misprint(m[1]) if m[2] else ages.AGE_TEXT.match(m[1].strip()) and len(m[1]) < 60):
        name = name[:m.start()]
    name = name.strip(" ,;:")
    return (name, aside) if re.search(r"[A-Za-z]{3}", name) else (was, None)


def misprint(text: str) -> str | None:
    """The age that the words in a bracket after a name are, but for a letter or two: "Lower Permian" of "Lower Permain"."""
    out = []
    for w in re.findall(r"[^\W\d_]+|[^\w\s]+", text):
        near = difflib.get_close_matches(w.lower(), ages.HOLDS, 1, 0.85) if len(w) > 5 else []
        if not (near or re.fullmatch(rf"(?i){ages.PART}|and|or|to|[,?&-]+", w)):
            return None
        out.append(near[0].capitalize() if near else w)
    return re.sub(r"\s+([,?])", r"\1", " ".join(out)) if any(w.lower() in ages.HOLDS for w in out) else None


# ---------------------------------------------------------------- which are broken

LINE = re.compile(r"(?i)^(?:(?:thrust|normal|reverse|strike-slip)?\s*faults?|(?:minor |angular |local )?unconformity\??|contacts?|anticline|syncline)$")
OPEN_END = re.compile(r"(?i)(?:\b(?:of|of the|and|the|with|in|by|from|or|to|containing|including)|[-–,(&])$")
PROSE = re.compile(r"(?i)\b(thickness|contains?|consists?|mostly|locally|weathers?|weathering|composed of|unit is|includes?)\b")
WHY_HEADING = "another heading for its formation"


def broken(entry: dict, now: str, symbols: set[str], lower: bool, from_text: bool) -> str | None:
    """Why a unit's name is no name or not all of one, or None. `now`: the name tidied. `lower`: the map's names begin in
    small letters. `from_text`: the legend was read from the plate's own text, where lines go astray, and not by a model."""
    raw, symbol = entry["name"].strip(), entry["symbol"]
    if CUT.search(now):
        return "cut off"
    if not re.search(r"[A-Za-z]{3}", now):
        return "no words" if re.search(r"[A-Za-z]", symbol) else None
    words = now.split()
    if len(words) == 1 and (now == symbol or now.startswith(symbol) and len(now) <= len(symbol) + 2):
        return "its symbol"
    if re.fullmatch(r"[A-Z][a-z]{1,2}", now) and now.lower() not in ("mud", "ash", "ice", "tar", "bar", "fan", "bog"):
        return "cut off"
    if sum(w.strip("?,;()") in symbols and len(w) < 7 and not w.islower() for w in words[:4]) >= min(2, len(words)) or re.search(r"Unconformity Q", now):
        return "other units' symbols"
    if LINE.match(now):
        return "a line's name"
    if now.lower() in ("undivided", "undifferentiated"):
        return "no name"
    if now.count("(") < now.count(")"):
        return "a bracket's end"
    if OPEN_END.search(now) or re.search(r"[,&-]$", raw) and now == raw.rstrip(" ,&-"):
        return "no end"
    if re.match(r"[a-zﬀ-ﬆ(±,;.]", now) and not re.match(r"(?:pre|post)-", now) and \
            (len(now) > 45 and (from_text or not lower) or PROSE.search(now) or from_text and not lower):
        return "a description's middle"
    if re.search(r"(?i)\bthickness\b.*\d", now) or re.match(r"(?i)\d+ (?:to|–|-) ?\d+ m\b", now):
        return "the line above it"
    if len(now) > LONG and (PROSE.search(now) or re.search(r"[a-z]\. [A-Z]", now) or now.count(",") > 4 and not re.search(r"(?i)\bformation|shale|limestone", now)):
        return "a description"
    if (m := NO_FORMATION.search(raw)) and m[0].startswith(" of ") and MEMBER.search(now) and " of " not in now:
        return WHY_HEADING
    return None


def wrong(records: list[dict]) -> tuple[dict, dict]:
    """A map's names to put right: {(symbol, name): {"name", "aside", "age"}} by rule and {(symbol, name): (entry, why)} to be asked for
    (which can be among the first too: what the rule makes of it, where there is no answer)."""
    entries = {(e["symbol"], e["name"]): e for r in records for e in [*(r.get("units") or {}).values(), *(r.get("legend") or [])]
               if e.get("symbol") and e.get("name") and "reviewer" not in (e.get("source"), e.get("legend_source"))}
    drawn = {(u.get("symbol"), u.get("name")) for r in records for u in (r.get("units") or {}).values()}
    symbols = {s for s, _ in entries if len(s) > 1}
    small = [len(n) for _, n in entries if n[:1].islower()]
    lower = len(small) > 0.2 * len(entries) and sorted(small)[len(small) // 2] <= 45
    rule, ask = {}, {}
    for (symbol, name), e in entries.items():
        if (symbol, name) not in drawn and re.fullmatch(r"[A-Z][a-z]{2,}", symbol) and unit_shaped(symbol) is None or symbol == name and re.search(r"\s|^[A-Za-z]?[a-z]{4,}$", name):
            continue            # a word of the text taken for a symbol, or a rock that the section names in words
        now, aside = tidy(name)
        said = str(e.get("source") or e.get("legend_source") or "")
        if why := broken(e, now, symbols, lower, not said.startswith("vision")):
            ask[symbol, name] = (e, why)
        if now != name and now not in symbols:
            bracket = re.search(r"\(([^()]*)\)\s*$", name)
            rule[symbol, name] = {"name": now, "aside": aside, "age": misprint(bracket[1]) if bracket and bracket[1] not in now else None}
    return rule, ask


# ---------------------------------------------------------------- on the printed legend

def pieces(name: str) -> list[str]:
    """What was read of a name that is cut off: "ed quartz m" of "…ed quartz m…"; "Dekkas andesite" and "mudstone and tuffaceous"
    of "Dekkas andesite (mudstone and tuffaceous…)". Not an age, or the beginning of one."""
    left = re.split(r"…|\.\.\.|[\[\]();—–]|(?<=^Member [A-Z]),|(?<=^A unit),", PLACE.sub("…", name))
    return [p for p in map(norm, left) if len(p) > 2 and not ages.AGE_TEXT.fullmatch(p) and not (len(p) > 5 and any(w.startswith(p) for w in ages.HOLDS))]


def to_find(words: list[tuple], name: str) -> str | None:
    """A name to look for on the page in place of one that is cut off: its broken words as the page has them whole."""
    if not CUT.search(name):
        return name
    there = Counter(norm(w[4]) for w in words)
    out = []
    parts = re.split(r"(…|\.\.\.|\[|\])", name)
    for k, part in enumerate(parts):
        toks = part.split()
        for j, t in enumerate(toks):
            n = norm(t)
            torn_before = j == 0 and k > 0 and not part[:1].isspace()
            torn_after = j == len(toks) - 1 and k < len(parts) - 1 and not part[-1:].isspace()
            if len(n) < 3:
                continue
            if torn_before or torn_after:
                fit = [w for w in there if len(w) > len(n) and (w.endswith(n) if torn_before else w.startswith(n))] if len(n) >= 4 else []
                n = max(fit, key=lambda w: there[w]) if fit else n if n in there and len(n) > 4 else ""
            if n:
                out.append(n)
    return " ".join(out) or None


def holds(whole: str, piece: str) -> bool:
    """Whether a name has a piece of it that was read before, give or take a letter at its torn ends, or is all of it that is
    a name ("olivine andesite" of "olivine andesite, locally at or nea…")."""
    if len(whole) > 7 and piece.startswith(whole):
        return True
    m = difflib.SequenceMatcher(None, whole, piece, False).find_longest_match()
    return m.size >= max(3, 0.7 * len(piece))


def fits(entry: dict, why: str, new: str, of: str, text: str, symbols: set[str] = frozenset()) -> bool:
    """Whether a name the model gives can be the one that was read wrong: it holds what was read of it, or is printed on the
    plate. `of`: the formation it is listed under; `text`: the plates' words run together; `symbols`: the map's."""
    if not re.search(r"[A-Za-z]{3}", new) or CUT.search(new) or OPEN_END.search(new) or LINE.match(new) or all(w in symbols for w in new.split()):
        return False
    whole = norm(new)
    had = pieces(entry["name"]) if why in ("cut off", "no end") else []
    held = sum(holds(whole, p) or holds(norm(of), p) for p in had)
    if len(new) > LONG and not (len(new) <= 2 * LONG and why == "a description" or len(new) <= 5 * LONG and whole in text or
                                had and held == len(had) and sum(map(len, had)) >= 0.4 * len(whole)):
        return False
    words = [w for w in map(norm, new.split()) if len(w) > 3]
    printed = whole in text or bool(words) and sum(w in text for w in words) >= 0.8 * len(words)
    if why == WHY_HEADING:
        return norm(tidy(entry["name"])[0]) in whole
    if whole == norm(tidy(entry["name"])[0]) or why == "its symbol" and len(entry["name"]) > 2 and norm(entry["name"]) in whole:
        return True
    if had:
        # what was read can be a piece of the description; then the name has to go with the symbol (Qe, "End moraines")
        initial = ages.after_letters(entry["symbol"])[:1].lower()
        under = len(norm(of)) if any(holds(norm(of), p) for p in had) else 0
        most = held >= 0.5 * len(had) and len(whole) + under > sum(map(len, had)) or \
            len(had[0]) >= 12 and holds(whole, had[0]) and len(whole) > len(had[0]) or any(len(whole) > 7 and p.startswith(whole) for p in had)
        return held == len(had) or printed and (why == "no end" or most or not held and initial in [w[:1].lower() for w in new.split()])
    return printed or why == "no words" or why == "cut off" and bool(PLACE.search(entry["name"])) or not text   # (a text layer of stray codes has none of its names)


def where(words: list[tuple], name: str) -> tuple | None:
    """Where on a page a text stands, by the first run of its words that is printed there once."""
    want = [w for w in map(norm, name.split()) if w]
    there = [norm(w[4]) for w in words]
    for a in range(0, max(1, min(len(want) - 2, 12))):
        run = want[a:a + 4]
        if len("".join(run)) < 12:
            continue
        at = [i for i in range(len(there) - len(run) + 1) if there[i] == run[0] and there[i:i + len(run)] == run]
        if len(at) == 1:
            b = words[at[0]:at[0] + len(run)]
            return min(w[0] for w in b), min(w[1] for w in b), max(w[2] for w in b), max(w[3] for w in b)
    return None


def asked(plates: list, ask: dict, names: list[str], symbols: set[str], log=print) -> dict[tuple[str, str], str]:
    """The names a vision model reads on the map's lists of units for those read wrong: {(symbol, name as read): name}. What
    the picture of the whole list doesn't give is looked for close up, where the text that was read stands, or the symbol."""
    import pymupdf

    from . import vision
    from .raster import render

    if not vision.available() or not ask:
        return {}
    read = [(p, legendages.words_of(p)) for p in plates]
    text = norm("".join(w[4] for _, words in read for w in words))
    places = [(n, box, p) for p, words in read for n, box in legendages.lists(words, [n for n in (to_find(words, n) for n in names) if n])]
    places = [x for x in sorted(places, key=lambda x: -x[0]) if x[0] >= max(legendages.LEAST, 0.2 * max(n for n, _, _ in places))]
    by_symbol: dict[str, tuple] = {}
    for (symbol, name), (e, why) in ask.items():
        by_symbol.setdefault(symbol, (name, e, why))
    got: dict[str, str] = {}

    def look(img, before: str, part: list[str]) -> None:
        units = "; ".join(f"{i}. {s} ({re.sub('…', '...', re.sub(r'[^ -~–—’“”…±]', '', by_symbol[s][0]))[:60]})" for i, s in enumerate(part, 1))
        img, _, shrunk = vision._shrink(img)
        said = vision._ask_shrunk(img, before + ASK.format(units=units), shrunk)
        for g in said if isinstance(said, list) else []:
            if not isinstance(g, dict) or not isinstance(g.get("n"), int) or not 1 <= g["n"] <= len(part) or not isinstance(g.get("name"), str):
                continue
            symbol = part[g["n"] - 1]
            _, e, why = by_symbol[symbol]
            new, of = (tidy(ages.without_age(re.sub(r"\s+", " ", str(g.get(k) or "")).strip()))[0].strip(" .,;:") for k in ("name", "of"))
            new = re.sub(r"^(?i:includes?)\s+", "", new)
            if not fits(e, why, new, of, text, symbols):
                log(f"names: {symbol} {e['name'][:50]!r} ({why}): {new[:60]!r} doesn't go with it")
                continue
            if of and norm(of) not in norm(new) and not NO_FORMATION.search(" of " + of) and not ages.AGE_WORDS.search(of) and \
                    (norm(of) in text or any(holds(norm(of), p) for p in pieces(e["name"]))):
                had = pieces(e["name"]) if why == "cut off" else []
                new = f"{new} of {of}" if MEMBER.search(new) else f"{of}, {new}" if any(holds(norm(of), p) and not holds(norm(new), p) for p in had) else new
            first = e["name"].split(",")[0].strip()     # "Member A, Gray shale…": the part that wasn't cut is not to be lost
            if why == "cut off" and re.fullmatch(r"Member [A-Z]|[A-Z] unit", first) and norm(first) not in norm(new):
                new = f"{first}, {new}"
            got.setdefault(symbol, new)

    shown = 0
    for _, box, p in places:
        for img, k in legendages.pictures(p.page, box):
            left = [s for s in by_symbol if s not in got]
            if not left or shown >= PICTURES:
                break
            shown += 1
            before = f"The picture shows one tall legend cut into {k} pieces, laid left to right with red lines between them. " if k > 1 else ""
            for a in range(0, len(left), MOST):
                look(img, before, left[a:a + MOST])
    close: dict[tuple, list] = {}       # the units left, by where they stand: neighbors in one picture
    for s in [s for s in by_symbol if s not in got][:CLOSE]:
        for i, (p, words) in enumerate(read):
            lists = [pymupdf.Rect(b) + (-legendages.SIDES_IN[0] * IN, -legendages.ENDS_IN * IN, 0, legendages.ENDS_IN * IN) for _, b, q in places if q is p]
            # by the text that was read, else by the symbol in the list
            if b := where(words, by_symbol[s][0]) or next((w[:4] for w in words if w[4].strip("(),.") == s and any(r.contains(w[:2]) for r in lists)), None):
                key = next((k for k in close if k[0] == i and abs(k[1] - b[0]) < 1.0 * IN and abs(k[2] - b[1]) < 1.0 * IN), (i, b[0], b[1]))
                close.setdefault(key, []).append(s)
                break
    for (i, x, y), part in close.items():
        p = read[i][0]
        clip = pymupdf.Rect(x - 2.5 * IN, y - 2.0 * IN, x + 4.5 * IN, y + 2.0 * IN) & p.page.rect
        look(render(p.page, 170, clip=clip), "", part)
    for _, (x0, y0, x1, y1), p in places[:2]:       # a unit by itself under the list, or over it (2400: Pikes Peak granite)
        for a, b in ((y1 - 0.8 * IN, y1 + 3.0 * IN), (y0 - 3.0 * IN, y0 + 0.8 * IN)):
            left = [s for s in by_symbol if s not in got][:MOST]
            clip = pymupdf.Rect(x0 - legendages.SIDES_IN[0] * IN, a, x1 + legendages.SIDES_IN[1] * IN, b) & p.page.rect
            if left and clip.height > 0.5 * IN:
                look(render(p.page, int(min(150, (1_150_000 / (clip.width * clip.height / IN**2)) ** 0.5)), clip=clip), "", left)
    return {(s, n): got[s] for s, n in ask if s in got}


# ---------------------------------------------------------------- a map's records

def nothing(name: str, why: str) -> bool:
    """Whether what was read for a name says nothing at all: "…", the unit's own symbol, "[name cut off in image]"."""
    return why in ("no words", "its symbol", "other units' symbols") or \
        why == "cut off" and not pieces(name) and len(re.findall(r"[A-Za-z]{4,}", PLACE.sub("", name))) < 2     # ("Devonian through Ordovician...")


def found(records: list[dict], plates, texts=(), log=print) -> dict[tuple[str, str], dict]:
    """A map's names put right: {(symbol, name as read): {"name", "aside", "how"}}. `plates`: its plates, or what gives them,
    called only when something is to be asked. What they don't give is looked for in the map's report (`texts`), by its symbol.
    One that is nowhere found and says nothing as read is no name: the unit has none then, and people can give it one."""
    from . import vision

    rule, ask = wrong(records)
    out = {k: v | {"how": "rule"} for k, v in rule.items()}
    if ask:
        names = list({e["name"]: None for r in records for e in r.get("legend") or [] if e.get("name") and len(e["name"]) < 300})
        symbols = {e["symbol"] for r in records for e in r.get("legend") or [] if e.get("symbol")}
        new_names = asked(plates() if callable(plates) else plates, ask, names, symbols, log)
        if left := {s for s, n in ask if (s, n) not in new_names} if texts else ():
            said = {e["symbol"]: tidy(ages.without_age(e["name"]))[0] for e in maptext.units_named(texts, left, log, between=True)}
            new_names |= {(s, n): said[s] for s, n in ask if (s, n) not in new_names and s in said and fits(*ask[s, n], said[s], "", "")}
        if vision.available() and not vision.failed_calls:
            out |= {(s, n): {"name": None, "aside": None, "age": None, "how": "none"} for (s, n), (_, why) in ask.items()
                    if (s, n) not in new_names and nothing(n, why)}
        for k, new in new_names.items():
            if new != k[1]:
                # the piece of a description that stood for the name is the description's
                out[k] = {"name": new, "aside": k[1] if ask[k][1].startswith("a description") else (rule.get(k) or {}).get("aside"), "age": None, "how": "legend"}
    return out


def lay(record: dict, got: dict[tuple[str, str], dict]) -> int:
    """These names on a record's units and its legend. How many units it draws have another name now."""
    n = 0
    for e, drawn in [*((e, 0) for e in record.get("legend") or []), *((u, 1) for u in (record.get("units") or {}).values())]:
        g = got.get((e.get("symbol"), e.get("name")))
        if not g or "reviewer" in (e.get("source"), e.get("legend_source")):
            continue
        e.setdefault("name_read", e["name"])
        e["name"] = g["name"]
        if g["age"] and not e.get("age"):
            e["age"], e["age_from"] = g["age"], "name"
        if g["aside"] and norm(g["aside"])[:60] not in norm(e.get("description") or ""):
            e["description"] = f"{g['aside']} {e.get('description') or ''}".strip()
        n += drawn
    return n


def fill(paths: list[Path], plates, texts=(), log=print) -> tuple[int, int, int]:
    """A map's records on disk with the names that were read wrong put right: how many were wrong, how many could be put
    right, and how many units drawn have another name now."""
    records = {p: json.loads(p.read_text()) for p in paths if p.exists()}
    rule, ask = wrong(list(records.values()))
    got = found(list(records.values()), plates, texts, log) if rule or ask else {}
    n = 0
    for p, r in records.items() if got else ():
        n += lay(r, got)
        part = p.with_suffix(".part")
        part.write_text(json.dumps(r, indent=1))
        os.replace(part, p)
    if rule or ask:
        log(f"names: {len({*rule, *ask})} read wrong, {len(got)} put right")
    return len({*rule, *ask}), len(got), n
