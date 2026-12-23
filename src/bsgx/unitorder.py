"""What lies over what: a loose deposit of the Quaternary under older rock is misnamed.

Alluvium, a landslide or a gravel lies on the rock; rock older than it lies
on it only where a thrust or a slide has put it there, and no such place is
known in the sections read. What is common is a thin cover's label taken for
the rock it lies on, or a yellowed sheet under a drawing taken for the palest
unit of the legend, which is a Quaternary one (Blake, 2026-12-23: "alluvium
will never be under rock"). Deposits that may be older than the Quaternary
(QTa: the oldest piedmont alluvium under the Bouse Formation) and young lava
are not asked about.
"""

import collections
import re

import numpy as np
from shapely import STRtree
from shapely.geometry import LineString

from . import ages

LAVA = re.compile(r"(?i)basalt|volcan|lava|tuff|rhyolit|andesit|dacit|latite|obsidian|cinder|pumice|scoria|\bash\b|ignimbrit|"
                  r"(?<!mud)(?<!earth)(?<!debris )(?<!debris-)\bflows?\b")
MADE = re.compile(r"(?i)\b(artificial|highway|railroad|road|made|mine|modern)\b.*\b(fill|land|ground|dumps?|waste|tailings)\b")
COLUMNS = 40             # cuts down through a polygon
UNDER_SHARE = 0.25       # a polygon with this much of it under older rock lies under it (of 45 at 0.25 to 0.5 in
                         # the records of 2026-12-22, 14 of 15 looked at were misnamed, and one can't be told)
ROUNDS = 4
LEAST_IN = 0.06          # rock drawn thinner than this over a point is a line's edge or a speck


def loose(entry: dict | None) -> bool:
    """Whether a legend's unit is a loose deposit of the Quaternary: Q alone by its symbol,
    or by its age where the symbol says none (f, highway fill), and no lava."""
    entry = entry or {}
    own = ages.letters(entry.get("symbol"))
    name = entry.get("name") or ""
    young = own == ["Q"] if own else ages.holds(entry.get("age")) == {"Q"} or bool(MADE.search(name))
    return young and bool(name) and not LAVA.search(name)


def older(entry: dict | None) -> bool:
    """Whether a legend's unit is older than the Quaternary for certain."""
    entry = entry or {}
    own = ages.letters(entry.get("symbol")) or ages.holds(entry.get("age"))
    return bool(own) and "Q" not in own


def _cuts(geom, x: float, lo: float, hi: float) -> list[tuple[float, float]]:
    cut = LineString([(x, lo), (x, hi)]).intersection(geom)
    return [(g.bounds[1], g.bounds[3]) for g in getattr(cut, "geoms", [cut]) if not g.is_empty and g.length > 0]


def under_older(geoms: list, symbols: list, legend: dict[str, dict], up: int, least: float) -> dict[int, float]:
    """The polygons named for a loose deposit that lie under older rock: {index:
    the share of it that does}. `up` is +1 where y is a height and -1 where it
    is a place on a page; rock thinner than `least` over a point isn't counted.
    A point belongs to the smallest polygon round it, as everywhere."""
    below = [k for k, s in enumerate(symbols) if s and loose(legend.get(s))]
    rock = {k for k, s in enumerate(symbols) if s and older(legend.get(s))}
    if not below or not rock:
        return {}
    tree = STRtree(geoms)
    area = [g.area for g in geoms]
    lo, hi = min(g.bounds[1] for g in geoms) - 1, max(g.bounds[3] for g in geoms) + 1
    out = {}
    for k in below:
        x0, _, x1, _ = geoms[k].bounds
        whole = under = 0.0
        for x in np.linspace(x0, x1, COLUMNS + 2)[1:-1]:
            own = _cuts(geoms[k], x, lo, hi)
            if not own:
                continue
            hits = [int(j) for j in tree.query(LineString([(x, lo), (x, hi)]), predicate="intersects") if j != k]
            cuts = {j: _cuts(geoms[j], x, lo, hi) for j in hits}
            inside = [c for j in hits if area[j] < area[k] for c in cuts[j]]        # drawn over this polygon
            over = [c for j in hits if j in rock for c in cuts[j] if c[1] - c[0] >= least]
            for a, b in _left(own, inside):
                whole += b - a
                if any((c[0] >= b - 1e-6) if up > 0 else (c[1] <= a + 1e-6) for c in over):
                    under += b - a
        if whole and under / whole >= UNDER_SHARE:
            out[k] = under / whole
    return out


def _left(own: list, taken: list) -> list[tuple[float, float]]:
    """What is left of some stretches of a line where others are taken out."""
    out = list(own)
    for c, d in taken:
        out = [p for a, b in out for p in ((a, min(b, c)), (max(a, d), b)) if p[1] - p[0] > 1e-9]
    return out


def _said(low: dict[int, float], symbols: list, geoms: list) -> str:
    whole = max(sum(g.area for g in geoms), 1e-9)
    names = sorted({symbols[k] for k in low})
    return (f"{len(low)} polygon(s) named {', '.join(names)}, a loose deposit, under older rock "
            f"({sum(geoms[k].area for k in low) / whole:.0%} of the drawing)")


def settled(name, geoms: list, legend: dict[str, dict], up: int, least: float, log) -> list:
    """The polygons' names, `name(barred)`, asked again without those that put
    a loose deposit under older rock until none does. `barred` is {index:
    symbols it may not have}."""
    barred: dict[int, set] = {}
    out = name(barred)
    for _ in range(ROUNDS):
        symbols = [a and a.get("symbol") for a in out]
        low = under_older(geoms, symbols, legend, up, least)
        if not low:
            return out
        for k in low:
            barred.setdefault(k, set()).add(symbols[k])
        out = name(barred)
        now = collections.Counter(out[k].get("symbol") or "no name" for k in low if out[k])
        log(_said(low, symbols, geoms) + "; now " + ", ".join(f"{s} ({n})" for s, n in now.most_common()))
    return dropped(out, geoms, legend, up, least, log)


def dropped(attribution: list, geoms: list, legend: dict[str, dict], up: int, least: float, log, sure: tuple = ()) -> list:
    """The names without those that put a loose deposit under older rock. One
    given in a `sure` way (by the publisher's own fill, exactly the legend's)
    is left: there the drawing says so."""
    symbols = [a and a.get("symbol") for a in attribution]
    low = {k: v for k, v in under_older(geoms, symbols, legend, up, least).items() if attribution[k].get("how") not in sure}
    if low:
        log(_said(low, symbols, geoms) + "; the names dropped")
    return [{"symbol": None, "how": "unmatched"} if k in low else a for k, a in enumerate(attribution)]
