"""The formation a unit's name is, in Macrostrat's list of stratigraphic
names and in Geolex.

A name alone finds the wrong rock as easily as the right one: Macrostrat has
51,000 names, and an Orwell Member of the Eocene beside Vermont's Ordovician
Orwell Limestone. Place says which it is, before age does: of 42 units whose
name Macrostrat has with another age only, the 8 it has in its columns at the
map are the same rock, since given another age (the Kingston Peak Formation,
Mesoproterozoic in 2012), and those it has elsewhere are namesakes. So a name
is linked to the one at the map, else to one of the unit's age.
"""

import re
from math import cos, hypot, radians

from . import ages

NEAR_KM = 200.0

RANK = {"member": "Mbr", "tongue": "Mbr", "bed": "Bed", "beds": "Fm", "group": "Gp", "subgroup": "SubGp", "supergroup": "SGp"}
ROCKS = ("formation limestone dolomite dolostone shale sandstone quartzite conglomerate evaporite siltstone mudstone claystone "
         "granite gneiss schist basalt tuff suite complex alloformation phyllite marble slate chert argillite greenstone chalk "
         "marl andesite rhyolite dacite latite monzonite granodiorite tonalite diorite gabbro syenite anorthosite pluton stock "
         "batholith volcanics alluvium gravel till drift clay sand coal breccia graywacke greywacke redbeds").split()
# Words that make no formation's name by themselves: "Younger gravel", "Biotite gneiss". Beside another they can: Green River, Middle Canyon.
PLAIN = set("""upper lower middle older oldest younger youngest old young modern recent main massive undivided undifferentiated the a an and
    or in with to on at gray grey red green white black brown pink yellow purple blue light dark coarse fine medium very grained colored
    coloured porphyritic basal intrusive extrusive volcanic volcaniclastic sedimentary metamorphic igneous metasedimentary metavolcanic
    granitic gneissic dacitic andesitic basaltic rhyolitic biotite hornblende muscovite quartz mica garnet sillimanite kyanite staurolite
    chlorite feldspar feldspathic felsic mafic ultramafic calcareous sandy silty shaly cherty argillaceous dolomitic arkosic micaceous
    carbonaceous thin thick bedded banded altered welded unwelded nonwelded stream terrace glacial landslide pre post interbedded undated
    unnamed unknown local high low basement layered vitric crystal lithic ash flow air fall lacustrine eolian fluvial marine nonmarine
    continental amphibole augen leucocratic two alkali olivine pyroxene augite bearing phyric aphyric rich poor plagioclase potassium
    first second third fourth unit part of rocks deposits""".split())


def stems(name: str | None) -> list[tuple[str, str]]:
    """The formations a unit's name gives, each as the proper part of its name
    and the rank or rock it is printed with, whatever the capitals:
    ("leadville", "limestone") of "Leadville Limestone", ("mowry", "shale")
    of "MOWRY SHALE (UPPER CRETACEOUS)", ("blue gate", "member") of "Blue
    Gate Shale Member of Mancos Shale", two of "Woodside and Dinwoody
    Formations". None of a description ("Coarse red sandstone")."""
    text = re.sub(r"\(.*?\)|\[.*?\]|[\"“”?]", " ", name or "")
    text = re.split(r"[;:/]|\bof\b", text, maxsplit=1)[0]
    out: list[tuple[str, str]] = []
    waiting: list[str] = []         # named before the rank they share: Woodside, of "Woodside and Dinwoody Formations"
    for piece in re.split(r",|\band\b|&", text):
        low = [w if w in ("st.", "mt.") else w.strip(".") for w in piece.lower().split()]
        at = next((k for k, w in enumerate(low) if w in RANK or w.removesuffix("s") in RANK or w in ROCKS or w.removesuffix("s") in ROCKS), None)
        if not low:
            continue
        if at == 0:
            waiting = []        # "Sandstone and conglomerate"
            continue
        if at is None:
            if len(low) <= 3:
                waiting.append(" ".join(low))
            continue
        words = [w for w in low[at:] if w in RANK or w.removesuffix("s") in RANK] or [low[at]]
        rank = words[0] if words[0] in RANK or words[0] in ROCKS else words[0].removesuffix("s")
        shared = low[at].endswith("s") and low[at] not in ROCKS
        own = " ".join(low[:at]).removesuffix(" red") if low[at].startswith("bed") else " ".join(low[:at])     # Preuss red beds
        out += [(n, rank) for n in (waiting if shared else []) + [own]]
        waiting = []
    return [(n, r) for n, r in dict.fromkeys(out) if _proper(n)]


def _proper(name: str) -> bool:
    """Whether the words before a rock's name can be a formation's."""
    words = re.split(r"[\s-]+", name)
    return len(words) <= 4 and not any(re.search(r"\d", w) or w in ROCKS or w in ages.HOLDS for w in words) and \
        any(w not in PLAIN and len(w) > 2 for w in words)


def years(text: str | None, letters: list[tuple[str, str]], intervals: dict[str, tuple[float, float]]) -> tuple[float, float] | None:
    """(youngest, oldest) Ma of an age as printed, or of a symbol's letters where none is."""
    said = [intervals[n] for _, n in (ages.intervals(text, intervals) if text else letters) if n in intervals]
    return (min(t for t, _ in said), max(b for _, b in said)) if said else None


def together(a: tuple[float, float] | None, b: tuple[float, float] | None, spare: bool = True) -> bool | None:
    """Whether two spans of time meet, with a twentieth and a million years to
    `spare`: a boundary moves, and a map's age and a list's are of different
    decades. Without, they have to have time in common: what nothing but its
    age speaks for (a name used elsewhere) is not taken for the next period's.
    None where either is not known."""
    if not a or not b:
        return None
    return a[0] * 0.95 - 1 <= b[1] and b[0] * 0.95 - 1 <= a[1] if spare else a[0] < b[1] and b[0] < a[1]


def centre(bounds) -> tuple[float, float] | None:
    """(latitude, longitude) of the middle of a map, from its north, south, east and west."""
    try:
        return (float(bounds["north"]) + float(bounds["south"])) / 2, (float(bounds["east"]) + float(bounds["west"])) / 2
    except (KeyError, IndexError, TypeError):
        return None


class Macrostrat:
    """Macrostrat's list of names, and which of them its columns hold at a place."""

    ABOVE = ("mbr_id", "fm_id", "subgp_id", "gp_id", "sgp_id")

    def __init__(self, get):
        self.get = get          # get(url) -> the reply's data
        self.by: dict[str, list[dict]] | None = None
        self.ids: dict[int, dict] = {}
        self.columns: list | None = None
        self._in: dict[int, set[int]] = {}      # a column -> the names in it

    def _load(self) -> None:
        self.by = {}
        for x in self.get("https://macrostrat.org/api/v2/defs/strat_names?all"):
            self.by.setdefault(x["strat_name"].lower(), []).append(x)
            self.ids[x["strat_name_id"]] = x

    def near(self, where: tuple[float, float] | None) -> set[int]:
        """The names of the units in Macrostrat's columns at a place
        (latitude, longitude), with what each is part of. A column stands for
        some 20,000 km2, and those within 200 km are the one there and its
        neighbours. (Asked for the neighbours itself, the service fails where
        two columns overlap: 44.2, -114.5.)"""
        if where is None:
            return set()
        if self.columns is None:
            self.columns = [(c["col_id"], float(c["lat"]), float(c["lng"]))
                            for c in self.get("https://macrostrat.org/api/v2/columns?all") if c.get("lat") and c["project_id"] == 1]
        out: set[int] = set()
        for col, lat, lon in self.columns:
            if hypot((lat - where[0]) * 111.2, (lon - where[1]) * 111.2 * cos(radians(where[0]))) > NEAR_KM:
                continue
            if col not in self._in:
                units = self.get(f"https://macrostrat.org/api/v2/units?col_id={col}&response=long")
                found = {u["strat_name_id"] for u in units if u.get("strat_name_id")}
                self._in[col] = found | {self.ids[i][k] for i in found if i in self.ids for k in self.ABOVE if self.ids[i].get(k)}
            out |= self._in[col]
        return out

    def names(self, name: str, rank: str, span: tuple[float, float] | None, where) -> tuple[list[dict], str]:
        """The names a unit's can be, best first, and how they were chosen:
        those in the columns at the map if any is, of the unit's age before
        others, else all whose age is known to meet the unit's. The one of
        the unit's own rank comes first."""
        if self.by is None:
            self._load()
        fits = []
        for x in self.by.get(name, []):
            own = (float(x["t_age"] or 0), float(x["b_age"] or 0))
            own = own if own[1] else None
            fits.append((x, together(span, own), together(span, own, spare=False)))
        close = self.near(where) if fits else set()
        near = [(x, f) for x, f, _ in fits if x["strat_name_id"] in close]
        if out := [x for x, f in near if f is not False]:
            how = "name and age match" if all(f for x, f in near if x in out) else "name match"
            how += ", in Macrostrat's columns at the map"
        elif out := [x for x, _ in near]:
            how = "name match, in Macrostrat's columns at the map, where it has another age"
        else:
            out, how = [x for x, _, f in fits if f], "name and age match, not in Macrostrat's columns at the map"
        want = RANK.get(rank, "Fm")
        return sorted(out, key=lambda x: (x["rank"] != want, x["strat_name_id"])), how


STATES = dict(zip("""alabama alaska arizona arkansas california colorado connecticut delaware florida georgia hawaii idaho illinois
    indiana iowa kansas kentucky louisiana maine maryland massachusetts michigan minnesota mississippi missouri montana nebraska
    nevada new_hampshire new_jersey new_mexico new_york north_carolina north_dakota ohio oklahoma oregon pennsylvania rhode_island
    south_carolina south_dakota tennessee texas utah vermont virginia washington west_virginia wisconsin wyoming""".split(),
    """AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX
    UT VT VA WA WV WI WY""".split()))


def states(title: str | None) -> set[str]:
    """The states a map's title names."""
    text = (title or "").lower()
    out = {ab for s, ab in STATES.items() if re.search(rf"\b{s.replace('_', ' ')}\b", text)}
    return out - ({"VA"} if "WV" in out and not re.search(r"(?<!west )\bvirginia\b", text) else set())


def geolex_entry(found: list[dict], name: str, span: tuple[float, float] | None, at: set[str],
                 intervals: dict[str, tuple[float, float]]) -> dict | None:
    """The Geolex entry of a unit's name among those a search gave (it gives
    related units too, and only an exact name is a link): one used in the
    map's state (`at`) whose age is not another, before one used elsewhere,
    whose age has to be known and the unit's."""
    best = None
    for g in found:
        if g["unit_name"].lower() != name:
            continue
        age = years("; ".join(g.get("age_description") or []) or None, [], intervals)
        used = {re.sub(r"[^A-Z].*", "", s) for u in g.get("usages") or [] for s in u.get("states") or []}
        elsewhere = bool(used and at and not used & at)
        fits = together(span, age, spare=not elsewhere)
        if fits is False or (elsewhere and fits is None):
            continue
        rank = (bool(used & at), bool(fits))
        if best is None or rank > best[0]:
            best = (rank, g)
    return best[1] if best else None
