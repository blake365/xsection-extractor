"""What a map says of a unit's age, and the intervals of time it stands for.

Three things say it: the text beside the unit ("Entrada Sandstone (Middle
Jurassic)"), the heading or bracket it stands under, and the letters its
symbol begins with. `units.py` and `vision.py` ask this module as they read
legends; `release.py` and `publish.py` as they link units to intervals.

The unit's own text is taken first. A heading is a weaker word: one that is
nothing but an age ("CRETACEOUS ROCKS") holds until the next, and a
formation's or a group's ("TWIN CREEK LIMESTONE (UPPER AND MIDDLE
JURASSIC)") for its own parts only. A reader misses headings, and then the
last one it read runs on: so an age taken from a heading has to agree with
the symbol's letters, and where it doesn't the heading is done with.
"""

import re

# ---------------------------------------------------------------- words

# Each age word, with the letters of the periods it holds.
OLDER_THAN_CAMBRIAN = "W X Y Z"
PALEOZOIC = "Ꞓ O S D M IP P"
HOLDS = {
    "holocene": "Q", "recent": "Q", "pleistocene": "Q", "quaternary": "Q",
    "pliocene": "T", "miocene": "T", "oligocene": "T", "eocene": "T", "paleocene": "T", "tertiary": "T", "neogene": "T",
    "neocene": "T", "paleogene": "T", "cretaceous": "K", "jurassic": "J", "juratrias": "J TR", "triassic": "TR",
    "permian": "P", "pennsylvanian": "IP", "mississippian": "M", "carboniferous": "M IP P", "devonian": "D", "silurian": "S",
    "ordovician": "O", "cambrian": "Ꞓ", "neoproterozoic": "Z", "mesoproterozoic": "Y", "paleoproterozoic": "X",
    "proterozoic": "X Y Z", "algonkian": "X Y Z", "archean": "W", "precambrian": OLDER_THAN_CAMBRIAN, "pre-cambrian": OLDER_THAN_CAMBRIAN,
    "paleozoic": PALEOZOIC, "mesozoic": "TR J K", "cenozoic": "Q T",
}
# Epochs and stages that maps print in place of a period ("Darwin Canyon Formation" of the "Owens Valley Group (Cisuralian)")
STAGES = {
    "K": "maastrichtian campanian santonian coniacian turonian cenomanian albian aptian barremian hauterivian valanginian berriasian",
    "J": "tithonian kimmeridgian oxfordian callovian bathonian bajocian aalenian toarcian pliensbachian sinemurian hettangian",
    "TR": "rhaetian norian carnian ladinian anisian olenekian spathian smithian dienerian griesbachian",
    "P": "lopingian guadalupian cisuralian ochoan capitanian wordian roadian leonardian wolfcampian kungurian artinskian sakmarian asselian",
    "IP": "virgilian missourian desmoinesian atokan morrowan", "M": "chesterian meramecian osagean kinderhookian",
    "D": "famennian frasnian givetian eifelian emsian pragian lochkovian chautauquan senecan erian ulsterian",
    "S": "cayugan niagaran", "O": "cincinnatian mohawkian whiterockian ibexian chazyan",
    "Y": "stenian ectasian calymmian",
}
HOLDS |= {word: k for k, words in STAGES.items() for word in words.split()}
HOLDS = {word: frozenset(v.split()) for word, v in HOLDS.items()}
PART = r"(?:lowermost|uppermost|lower|upper|middle|mid|earliest|latest|early|late)"
UNSURE = r"(?:\s*\(\?\)|\s?\?)?"
JOIN = r"(?:\s*(?:,\s*(?:and|or)?|\(?and\)?\s*(?:/|\()?\s*or\)?|and|or|to|through|/|-|–|—|&)\s*)"
WORD = r"(?:pre-?cambrian|" + "|".join(sorted((w for w in HOLDS if w != "pre-cambrian"), key=len, reverse=True)) + r")"
# "Upper and Middle Jurassic", "Pre-Tertiary", "Precambrian Y"
TERM = rf"(?:(?:pre|post)-\s?|(?:meso|paleo|neo)-\s?(?:and|to|or)\s)?(?:{PART}{UNSURE}(?:{JOIN}|\s+|-))*{WORD}(?:\s[WXYZ]\b)?{UNSURE}"
AGE_TEXT = re.compile(rf"(?i)(?<![a-z]){TERM}(?:{JOIN}{TERM})*")
AGE_WORDS = re.compile(rf"(?i)(?<![a-z]){WORD}(?![a-z])")
LOOSE = re.compile(rf"(?i){WORD}")      # words run together in a text layer: UpperCretaceous
# Words a heading has beside its age that say what the units are, not which formation's.
KIND = re.compile(
    r"(?i)\b(rocks?|deposits?|units?|strata|sediments?|formations?|bedrock|system|series|age|sedimentary|metasedimentary|"
    r"metamorphic|metamorphosed|igneous|intrusives?|extrusives?|volcanics?|metavolcanic|plutonic|metaplutonic|surficial|"
    r"crystalline|basement|consolidated|unconsolidated|undivided|undifferentiated|and|or|of|the)\b")
TITLE = re.compile(r"(?i)\b(map units|description of|correlation of|explanation|legend)\b")
# A heading over units of any name, not only over its members and parts
WIDE = re.compile(r"(?i)\b(rocks?|deposits?|(super)?group|suite|complex|sequence|assemblage|terrane|belt|series|volcanics?|"
                  r"intrusives?|extrusives?|dome|plutons?|batholith|melange|mélange)\b")
OWN_PART = re.compile(r"(?i)\b(members?|parts?|units?|tongues?|beds?|facies|body|interval|zone|undivided|undifferentiated|"
                      r"upper|lower|middle|basal)\b")
OWN_RANK = re.compile(r"(?i)\b(formation|group|limestone|dolomite|dolostone|shale|sandstone|quartzite|conglomerate|siltstone|"
                      r"mudstone|granite|gneiss|schist|basalt|tuff|suite|complex|phyllite|marble|slate|chert|argillite)$")


MAYBE = re.compile(r"(?i)\b(probably|possibly|perhaps|questionably|mostly|chiefly|largely|mainly|dominantly|in|part|of|age|about|"
                   + PART[3:-1] + r")\b")
STAGE = re.compile(r"\b(?!Indian|American|Mexican)[A-Z][a-z]{3,}an\b|(?i:\b[a-z]{4,}ian\b|\b(unknown|undetermined)\b)")


def printed(text: str | None) -> str | None:
    """The age a legend's words give, as printed and without the rest of
    them: "middle Miocene" of "Timber Mountain Tuff (middle Miocene)",
    "PALEOZOIC" of "PALEOZOIC SEDIMENTARY ROCKS", all of "Pleistocene;
    Brunhes age". A stage by itself ("Meramecian") is one, and so is "Age
    unknown". None where they give none."""
    text = re.sub(r"\s+", " ", text or "").strip(" ,.:;")
    if inside := bracketed(text):
        if AGE_WORDS.search(text[:inside[0]]) is None:
            return inside[2]        # else what the brackets say is said of the age before them: "Miocene (post-Guye)"
    m = AGE_TEXT.search(text)
    if not m:
        return text if STAGE.search(text) and len(text.split()) <= 6 else None
    before, after = text[:m.start()], text[m.end():]
    said = MAYBE.sub(" ", before)
    if re.search(r"[A-Za-z]{2}", said):
        if len(said.split()) > 4 and not re.search(r"[,;:]\s*$", before):
            return None         # a sentence that has an age in it
        before = ""
    if after and not re.match(r"\s*(?:[;,(\[/?]|and\b|or\b|to\b|-)", after) and not re.search(r"\bage\b", after):
        after = ""
    if re.fullmatch(r"(?i)\s*[-,/&]?\s*(and|or|to)?\s*", after):
        after = ""
    return (before + m[0] + after).strip(" ,.:;") or None


def bracketed(text: str, cut: bool = True) -> tuple[int, int, str] | None:
    """The first brackets of a text that hold an age, as (start, end, what is
    in them): they begin with one, give or take a "probably" or a "mostly".
    (67403 has a mass of Mesozoic rock in brackets, eight words in.) A
    model can leave the last bracket off a name or a heading (`cut`); in a
    line of OCR words an open bracket is any scrap of the plate (5800: May,
    Creek and Quartz were units by it)."""
    for m in re.finditer(r"\(((?:[^()]|\([^()]*\))*)(\)|$)", text):
        hit = AGE_TEXT.search(m[1]) or LOOSE.search(m[1])
        if hit and len(m[1][:hit.start()].split()) <= 3 and (m[2] or cut and len(m[1]) < 80):
            return m.start(), m.end(), m[1].strip()
    return None


def after_name(name: str | None) -> str | None:
    """The age in brackets after a unit's name, or each of them where a name
    has several: "Pediment gravel (Quaternary) and siltstone (Tertiary)"."""
    name, out = re.sub(r"\s+", " ", name or "").strip(), []
    while got := bracketed(name):
        out.append(got[2])
        name = name[got[1]:]
    return " and ".join(dict.fromkeys(out)) or None


def in_name(name: str | None) -> str | None:
    """The age a unit's name begins with: "Triassic rocks", "Permian to
    Mississippian rocks". A weaker word than a heading that goes with it: a
    Tertiary intrusive can stand under MIOCENE."""
    name = re.sub(r"\s+", " ", name or "").strip()
    m = AGE_TEXT.match(name)
    return m[0].strip() if m and (m.end() == len(name) or KIND.match(name[m.end():].lstrip(" ,"))) else None


ASIDE = re.compile(r"(?i)\((?:pre|post)-[^()]*\)")        # "Miocene (post-Guye)": beside another formation, not an age


def _open(age: str) -> bool:
    """Whether an age has no bound on one side: "Pre-Tertiary", "Jurassic or older"."""
    return bool(re.search(r"(?i)\b(pre|post)-\s?(?!cambrian)|\b(older|younger)\b", ASIDE.sub(" ", age)))


def holds(age: str | None) -> frozenset:
    """The letters of the periods an age names. None of one open at an end
    ("Pre-Tertiary", "Jurassic or older"), which holds no period for sure."""
    age = ASIDE.sub(" ", age or "")
    if _open(age):
        return frozenset()
    out: set = set()
    for m in AGE_WORDS.finditer(age):
        out |= HOLDS[re.sub("(?i)^pre-?c", "prec", m[0]).lower()]
    letter = re.search(r"(?i)\b(?:pre-?cambrian|proterozoic)\s([WXYZ])\b", age)
    return frozenset(letter[1].upper()) if letter else frozenset(out)


# ---------------------------------------------------------------- the letters of a symbol

# What each letter has been printed for. The first is what the USGS has used
# since about 1920; P is also the Pleistocene and A the Algonkian on folios,
# P the Pennsylvanian where a map has no glyph for it, and the Proterozoic.
LETTERS = {"Q": ["Q"], "T": ["T"], "K": ["K"], "J": ["J", "J TR"], "TR": ["TR"], "Ŧ": ["TR"], "Tr": ["T", "TR"],
           "P": ["P", "IP", "Q", "X Y Z"], "IP": ["IP"], "M": ["M"], "D": ["D"], "S": ["S", "O"], "O": ["O"], "Ꞓ": ["Ꞓ"],
           "C": ["M IP P", "Ꞓ"], "Z": ["Z"], "Y": ["Y"], "X": ["X"], "W": ["W"], "AR": ["W"], "A": ["W", "X Y Z"], "N": ["T"],
           "pꞒ": [OLDER_THAN_CAMBRIAN], "Cz": ["Q T"], "Mz": ["TR J K"], "Pz": [PALEOZOIC]}
LETTERS = {k: [frozenset(v.split()) for v in vs] for k, vs in LETTERS.items()}
LETTER = re.compile(r"pꞒ|Cz|Mz|Pz|AR|TR|Ŧ|Tr|IP|[QTKJPMDSOꞒZYXWACN]")
INTERVAL = {frozenset(k.split()): v for k, v in {
    "Q": "Quaternary", "T": "Tertiary", "K": "Cretaceous", "J": "Jurassic", "TR": "Triassic", "J TR": "Triassic-Jurassic",
    "P": "Permian", "IP": "Pennsylvanian", "M": "Mississippian", "M IP P": "Carboniferous", "D": "Devonian", "S": "Silurian",
    "O": "Ordovician", "Ꞓ": "Cambrian", "Z": "Neoproterozoic", "Y": "Mesoproterozoic", "X": "Paleoproterozoic", "W": "Archean",
    "X Y Z": "Proterozoic", OLDER_THAN_CAMBRIAN: "Precambrian", "Q T": "Cenozoic", "TR J K": "Mesozoic",
    PALEOZOIC: "Paleozoic"}.items()}


def letters(symbol: str | None) -> list[str]:
    """The age letters a symbol begins with: Q and T of QTg, J and TR of JTRn.
    None of one that begins with no such letter, is one capital alone (A to E
    number a map's flows on 20692) or is a word or several (Tropic, Creek: what
    a legend read as text gives for symbols; "Morrison formation": a unit the
    section names in words, units.unit_in_words)."""
    symbol = symbol or ""
    if len(symbol) == 1 and symbol != "Q" or " " in symbol or re.fullmatch(r"[A-Z](?:[a-z]{4,}|[A-Z]{4,})", symbol):
        return []
    out, at = [], 0
    while m := LETTER.match(symbol, at):
        out.append(m[0])
        at = m.end()
    return ["P", "IP"] if out == ["P", "P"] else out       # (units.pennsylvanian)


def after_letters(symbol: str) -> str:
    """What follows a symbol's age letters: dbl of Tdbl."""
    at = 0
    while m := LETTER.match(symbol, at):
        at = m.end() - (m[0] == "Tr")       # Trcl, of the Rhyolite Canyon Tuff
        if m[0] == "Tr":
            break
    return symbol[at:]


def agrees(symbol: str | None, age: str | None) -> bool | None:
    """Whether an age is one the symbol's letters can mean: True where each of
    them can be in it, False where none can, None where only some can or
    either says nothing."""
    said, own = holds(age), letters(symbol)
    if not said or not own:
        return None
    can = [any(m & said for m in LETTERS[k]) for k in own]
    return True if all(can) else None if any(can) else False


def meanings(legend: list[dict]) -> dict[str, frozenset]:
    """What the age letters stand for on this map, by its own units that have
    an age in words. A letter that has been used for one thing only stands
    for that, unless the map's units say otherwise; one used for several (P,
    C, A, Tr) for what they say, or what the map's other letters leave it:
    P is the Permian where IP stands beside it, C the Carboniferous beside
    Ꞓ, Tr a Tertiary rhyolite or the like beside TR, A the Algonkian beside
    AR. The Carboniferous of a folio can have the Permian in it, and then C
    says no interval of today's."""
    votes: dict[str, list] = {}
    used, permian = set(), False
    for e in legend:
        own = letters(e.get("symbol"))
        used.update(own)
        said = holds(e.get("age"))
        if len(own) == 1 and said:
            hit = next((m for m in LETTERS[own[0]] if m & said), None)
            votes.setdefault(own[0], []).append(hit)
            permian |= own[0] == "C" and "P" in said and "M" not in said
    out = {}
    for k in used:
        can, got = LETTERS[k], votes.get(k, [])
        top = max(can, key=got.count)
        if got:
            if got.count(top) >= 0.8 * len(got):
                out[k] = top
        elif len(can) == 1 or k in "SJ":
            out[k] = can[0]
        elif (k == "P" and "IP" in used) or (k == "C" and "Ꞓ" in used) or (k == "Tr" and used & {"TR", "Ŧ"}):
            out[k] = can[0]
        elif k == "A" and "AR" in used:
            out[k] = can[1]
    if permian:
        out.pop("C", None)
    return out


def by_letters(symbol: str | None, means: dict[str, frozenset]) -> list[tuple[str, str]]:
    """The ages a symbol's letters say, as [(letter, interval's name)]; none
    if one of them is not known to stand for an age on this map."""
    own = letters(symbol)
    if not own or any(k not in means for k in own):
        return []
    return [(k, INTERVAL[means[k]]) for k in own]


def settled(entry: dict) -> dict:
    """A legend entry as a vision model gave it, with its age as printed: the
    one in its own name, which is then without it, else the one the model
    says it stands under, if its symbol can have it. One it can't is kept
    apart (`age_unlike`): the model read a heading on past its units, or the
    symbol wrong."""
    own, age = after_name(entry.get("name")), printed(entry.get("age"))
    if own:
        return entry | {"name": without_age(entry["name"]), "age": own}
    if age and agrees(entry.get("symbol"), age) is False:
        return entry | {"age": in_name(entry.get("name")), "age_unlike": age}
    return entry | {"age": with_name(age, entry.get("name"))}


def with_name(age: str | None, name: str | None) -> str | None:
    """The age a heading or a bracket gives a unit, or the one its name
    begins with where there is none, or where they have no period in common."""
    said = in_name(name)
    return said if said and (not age or holds(age) and holds(said) and not holds(age) & holds(said)) else age


def without_age(name: str) -> str:
    """A unit's name without the age in brackets after it. One with several
    keeps them: each is of the rock before it, not of the whole."""
    got = bracketed(name)
    if not got or bracketed(name[got[1]:]):
        return name
    return re.sub(r"\s+", " ", f"{name[:got[0]].rstrip(' ,')} {name[got[1]:].strip()}").strip(" ,") or name


# ---------------------------------------------------------------- headings

class Under:
    """The heading that a legend's units stand under as it is read down, and
    the age it gives each of them."""

    def __init__(self):
        self.text = self.age = self.of = None
        self.open = False

    def take(self, heading: str | None) -> None:
        """The heading as read beside the next unit; the same as before is the same heading."""
        if heading == self.text:
            return
        self.text, self.age, self.of, self.open = heading, None, None, bool(heading)
        if not heading or not AGE_WORDS.search(heading):
            return
        if got := bracketed(heading):
            self.age, self.of = got[2], heading[:got[0]].strip(" ,:-–—") or None
            return
        # no more than a word or two that are neither an age nor a kind of rock:
        # "SEQUENCE BROKEN ON ACCOUNT OF TERTIARY COVERING" dates nothing
        rest = re.sub(rf"(?i)\b{PART}\b", " ", KIND.sub(" ", AGE_TEXT.sub(" ", heading)))
        if len(re.findall(r"[^\W\d_]{2,}", rest)) <= 2:
            self.age = " and ".join(printed(m[0]) or m[0] for m in AGE_TEXT.finditer(heading))

    def gives(self, symbol: str, name: str) -> str | None:
        """The age this heading gives a unit that has none in its own words,
        and None where it isn't the unit's: it has run past its last."""
        if not self.open or not self.age:
            return None
        fits = agrees(symbol, self.age)
        if fits is False or (self.of and not self.covers(symbol, name)):
            self.open = False
            return None
        return self.age if fits or not letters(symbol) or not holds(self.age) else None

    def covers(self, symbol: str, name: str) -> bool:
        """Whether a unit under a formation's or a group's heading can be of
        it: any under a group's; under a formation's one whose symbol goes on
        with the formation's initial after its age (Tdbl, Basalt of Long
        Butte, of the Deschutes), a member or a part, or a rock with no name
        of its own ("Dacite and andesite")."""
        initial = re.search(r"[A-Za-z]", self.of)
        if WIDE.search(self.of) or OWN_PART.search(name) or \
                (initial and after_letters(symbol)[:1].lower() == initial[0].lower()):
            return True
        own = name if not name.isupper() else name.title()
        return not (OWN_RANK.search(own) and len(own.split()) > 1 and own.split()[-1][:1].isupper() or re.search(r"\bof\b", own))

    def formation(self) -> str | None:
        """What a unit here can be a member or a part of: the formation or group the heading names."""
        name = self.of if self.age else None if AGE_WORDS.search(self.text or "") else self.text
        return name if name and self.open and not TITLE.search(name) and re.search(r"[A-Za-z]{3}", KIND.sub(" ", name)) else None

    def own_age(self) -> None:
        """A unit with an age of its own stands beside a formation, not under it."""
        if self.of and not WIDE.search(self.of):
            self.open = False


# ---------------------------------------------------------------- intervals

# Names no longer in use, or not Macrostrat's, and the interval nearest to each.
OLD_NAMES = {
    "recent": "Holocene", "neocene": "Neogene", "juratrias": "Triassic-Jurassic", "algonkian": "Proterozoic",
    "keweenawan": "Mesoproterozoic", "huronian": "Paleoproterozoic",
    "precambrian": "Precambrian", "early proterozoic": "Paleoproterozoic", "middle proterozoic": "Mesoproterozoic",
    "late proterozoic": "Neoproterozoic", "precambrian w": "Archean", "precambrian x": "Paleoproterozoic",
    "precambrian y": "Mesoproterozoic", "precambrian z": "Neoproterozoic", "proterozoic x": "Paleoproterozoic",
    "proterozoic y": "Mesoproterozoic", "proterozoic z": "Neoproterozoic",
}
EARLY_LATE = {"lower": "early", "lowermost": "early", "early": "early", "earliest": "early", "middle": "middle", "mid": "middle",
              "upper": "late", "uppermost": "late", "late": "late", "latest": "late"}


def intervals(age: str | None, names) -> list[tuple[str, str]]:
    """The ages a text names, as [(words as printed, interval's name)], of the
    intervals in `names` (Macrostrat's). "Upper and Middle Jurassic" is two,
    the Late and the Middle Jurassic: a part named before an "and" is a part
    of the period after it. "late middle Pleistocene" is the Middle
    Pleistocene. None for an age open at one end ("Pre-Tertiary", "Jurassic
    or older"): no interval holds such a unit."""
    text = age or ""
    if _open(text):
        return []
    text = ASIDE.sub(" ", text)
    text = re.sub(r"(?i)\bpre(?:-\s?|\s)cambrian\b", "Precambrian", text)
    text = re.sub(r"(?i)\b(meso|paleo|neo)-(?=\s*(?:and|to|or|,))", r"\1proterozoic", text)
    known = {n.lower(): n for n in names}

    def find(low: str) -> str | None:
        return known.get(OLD_NAMES.get(low, low).lower())

    out: list[tuple[str, str]] = []
    parts: list[str] = []
    joined = True
    tokens = re.findall(r"[^\W\d_]+|[^\s\w]|\d+", text)
    k = 0
    while k < len(tokens):
        tok, low = tokens[k], tokens[k].lower()
        if low in EARLY_LATE:
            if parts and not joined:
                parts[-1] = tok     # late middle Pleistocene
            else:
                parts.append(tok)
            joined = False
        elif low in ("and", "or", "to", "through") or tok in ",/-–—&":
            joined = True
        elif find(low) and (AGE_WORDS.fullmatch(tok) or re.search("(?:ian|an)$", low)):
            letter = tokens[k + 1] if k + 1 < len(tokens) and tokens[k + 1] in ("W", "X", "Y", "Z") else None
            if letter and find(f"{low} {letter}".lower()):
                out.append((f"{tok} {letter}", find(f"{low} {letter}".lower())))
                k += 1
            else:
                for p in parts or [None]:
                    of = find(f"{EARLY_LATE[p.lower()]} {low}") if p else None
                    out.append((f"{p} {tok}" if p else tok, of or find(low)))
            parts, joined = [], True
        elif tok[0].isalpha():
            parts, joined = [], True
        k += 1
    return list(dict.fromkeys(out))
