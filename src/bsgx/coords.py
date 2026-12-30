"""Where a plate lies on the ground, from the latitudes and longitudes printed on it.

A map face found in a plate's pixels is a rectangle of the size the map should
be. A rectangle of the right size need not be the map: of 48 plates placed
wrongly from their pixels, 40 had not one printed coordinate where the face
put it, against 7 of 92 placed rightly (2026-12-22). So the coordinates a
plate prints judge its face (`settle`), and place the plate where they
disagree with it or it has none.

Every label is one equation: a meridian's label says the longitude at its
place, a parallel's the latitude. The page is taken to be the map at a scale
it may be at, laid true and upright: that is what a label is worth something
against. How far a sheet may depart from it (its paper shrunk, stretched,
turned or skewed) is known well enough to be held to (the priors), so few
labels place a plate, and one parallel labeled at both ends is enough of
latitude where the meridians show the scale. `georef.graticule_fit` needs two
values of each and five labels, and leaves out how the meridians draw
together, which on a map a degree wide is 20 points.
"""

import itertools
import math
import re

import numpy as np
import pymupdf

from .georef import EARTH_R_M, M_PER_IN, PageToLonLat, graticule_labels
from .pdfgeom import PT_PER_IN as IN

RAD = math.pi / 180
MM = IN / 25.4                  # page points to a millimeter
TOLERANCE_PT = 12.0             # how far a label's center may be from its line's place
LABEL_PT = 4.0                  # how far it usually is
# How far sheets depart from a page printed true and upright: its scale, its
# turn, how much more it is stretched one way than the other, its skew.
SPREAD = {"scale": 0.012, "turn": 0.6 * RAD, "stretch": 0.006, "skew": 0.3 * RAD}
SCALE_MOST, SCALE_MOST_GUESSED, TURN_MOST = 0.04, 0.02, 1.5
APART_MM = 5.0                  # a face this near the labels' placement, along the line, is let stand
AGREES_MM = 6.0                 # a label this near its place by a face agrees with it
BOTH_MM = 10.0                  # a label can agree with two placements this far apart
OUTWEIGHS = 1.7                 # how many times what sides with the face the labels against it must be worth
# The scales a plate may be at when it is not at the publication's: tried,
# but asked for more labels than the publication's or one the plate prints.
GUESSED_SCALES = (2_000, 2_400, 3_600, 4_800, 6_000, 7_200, 9_600, 10_000, 12_000, 14_400, 15_840, 18_000, 20_000,
                  24_000, 25_000, 30_000, 31_680, 36_000, 40_000, 48_000, 50_000, 62_500, 63_360, 80_000, 96_000,
                  100_000, 125_000, 126_720, 190_080, 200_000, 250_000, 300_000, 350_000, 500_000)


MINUTES_RE = re.compile(r"^(\d{1,2})['′’](?:(\d{2})[\"″”])?$")


def readings(words: list, bounds: dict, seen: list = (), anywhere: bool = False) -> list[tuple]:
    """(x, y, value, is_lat) for each coordinate label on a plate: its center
    in page points and its signed value. A label is given once however many
    readers read it, and as a latitude and as a longitude where it could be
    either. Within a degree of the map's bounds, or `anywhere` in the country
    (the catalog's bounds can be another map's). `seen` are the words a
    vision model read; both readers' labels go through `graticule_labels`."""
    lat_sign, lon_sign = (-1 if bounds["south"] < 0 else 1), (-1 if bounds["west"] < 0 else 1)
    lons = (-180.0, -64.0) if anywhere and lon_sign < 0 else (bounds["west"] - 1, bounds["east"] + 1)
    lats = (17.0, 72.0) if anywhere and lat_sign > 0 else (bounds["south"] - 1, bounds["north"] + 1)
    out: list[tuple] = []
    for lab in graticule_labels(list(words)) + graticule_labels(list(seen)):
        x, y = (lab["box"][0] + lab["box"][2]) / 2, (lab["box"][1] + lab["box"][3]) / 2
        lon = lab["value"] * {"W": -1, "E": 1}.get(lab["hemi"], lon_sign)
        lat = lab["value"] * {"S": -1, "N": 1}.get(lab["hemi"], lat_sign)
        for v, is_lat, (lo, hi), other in ((lon, False, lons, "NS"), (lat, True, lats, "EW")):
            if (lab["hemi"] or "?") in other or not lo <= v <= hi:
                continue
            if not any(o[3] == is_lat and abs(o[2] - v) < 1e-6 and math.hypot(o[0] - x, o[1] - y) < 0.75 * IN
                       for o in out):
                out.append((x, y, v, is_lat))
    # Between its corners a map often prints only the minutes ("50′", "47′30″"): with the degrees that put
    # them in or near the catalog's bounds, where only one does (`14′` is a latitude and a longitude of
    # PP 116's turned map). Those the vision model read, for OCR's minutes are dips and feet.
    def lon_box(v):
        return bounds["west"] - 0.002 <= v <= bounds["east"] + 0.002

    def lat_box(v):
        return bounds["south"] - 0.002 <= v <= bounds["north"] + 0.002

    for w in seen:
        got = MINUTES_RE.match(w[4])
        if not got or int(got[1]) > 59 or int(got[2] or 0) > 59 or int(got[2] or 0) % 15:
            continue
        x, y, part = (w[0] + w[2]) / 2, (w[1] + w[3]) / 2, int(got[1]) / 60 + int(got[2] or 0) / 3600
        fits = [(s * (d + part), is_lat) for is_lat, s, lo, hi in ((False, lon_sign, bounds["west"], bounds["east"]),
                                                                  (True, lat_sign, bounds["south"], bounds["north"]))
                for d in range(180) if lo - 0.12 <= s * (d + part) <= hi + 0.12]
        if len(fits) == 1 and (lon_box if not fits[0][1] else lat_box)(fits[0][0]) and not any(math.hypot(o[0] - x, o[1] - y) < 0.75 * IN for o in out):
            out.append((x, y, *fits[0], "minutes"))
    if len(out) > 80:
        # OCR of a dense plate reads dips and bearings as whole degrees
        out = [o for o in out if abs(o[2] - round(o[2])) > 1e-6][:80]
    return out


def minutes(seen: list) -> list[tuple]:
    """(x, y, part of a degree) for each label of minutes alone the vision
    model read (`readings` takes those only one degree fits)."""
    out = []
    for w in seen:
        if (got := MINUTES_RE.match(w[4])) and int(got[1]) < 60 and int(got[2] or 0) < 60:
            out.append(((w[0] + w[2]) / 2, (w[1] + w[3]) / 2, int(got[1]) / 60 + int(got[2] or 0) / 3600))
    return out


def _minutes_borne(at: "Placement", parts: list[tuple]) -> float:
    """The share of the labels of minutes that a placement puts by a line of those minutes, less what chance
    gives: which degree a map's one labeled meridian is at (WSP 1497's 122° at the head of its map, and
    121° a step down its side)."""
    if len(parts) < 3:
        return 0.0
    xy = np.array([p[:2] for p in parts], float)
    part = np.array([p[2] for p in parts])
    lon, lat = at.lonlat(xy[:, 0], xy[:, 1])
    pt = RAD * at.per_rad * at.k        # points to a degree of latitude
    gap = [np.abs((np.abs(v) - part + 0.5) % 1.0 - 0.5) * k for v, k in ((lon, pt * np.cos(np.radians(lat))), (lat, pt))]
    return float((np.minimum(*gap) <= TOLERANCE_PT).mean())


def _weight(o: tuple, bounds: dict, scale: float) -> float:
    """What a label counts for: one the catalog's bounds hold, whole; one
    outside them less; and least a bare whole degree outside them, which is
    most often a label whose minutes went unread (map 20966's 37°52′30″, read as
    37° at both corners, agrees with itself and is a hundred kilometers off)."""
    lo, hi = (bounds["south"], bounds["north"]) if o[3] else (bounds["west"], bounds["east"])
    near = 0.02 + 0.006 * scale / 111_320
    if lo - near <= o[2] <= hi + near:
        return 1.0
    return 0.3 if abs(o[2] - round(o[2])) < 1e-6 else 0.6


class Placement:
    """A page on the ground: E = a + p·x + q·y and N = b + v·x − u·y in page
    points of ground at the map's scale, on a conic drawn at `lon0`, `lat0`
    (p = u = 1 and q = v = 0 on a sheet printed true and upright)."""

    def __init__(self, sol, lon0: float, lat0: float, scale: float):
        self.sol, self.lon0, self.lat0, self.scale = [float(v) for v in sol], lon0, lat0, scale
        self.per_rad = EARTH_R_M * IN / (scale * M_PER_IN)

    def lonlat(self, x, y):
        a, b, p, q, u, v = self.sol
        x, y = np.asarray(x, float), np.asarray(y, float)
        e, n = (a + p * x + q * y) / self.per_rad, (b + v * x - u * y) / self.per_rad
        lat = self.lat0 * RAD + n
        for _ in range(3):
            lon = e / np.cos(lat)
            lat = self.lat0 * RAD + n - lon * lon * np.sin(lat) * np.cos(lat) / 2
        return self.lon0 + lon / RAD, lat / RAD

    def page(self, lon: float, lat: float) -> tuple[float, float]:
        a, b, p, q, u, v = self.sol
        dl, la = (lon - self.lon0) * RAD, lat * RAD
        e = dl * math.cos(la) * self.per_rad - a
        n = ((lat - self.lat0) * RAD + dl * dl * math.sin(la) * math.cos(la) / 2) * self.per_rad - b
        d = p * u + q * v
        return (u * e + q * n) / d, (v * e - p * n) / d

    @property
    def k(self) -> float:
        """The page's size against the map's at its scale."""
        return 2 / (math.hypot(self.sol[2], self.sol[3]) + math.hypot(self.sol[4], self.sol[5]))

    @property
    def turn_deg(self) -> float:
        _, _, p, q, u, v = self.sol
        turn = math.degrees((q + v) / 2)
        return turn if abs(turn) < 5 and p + u > 0 else math.degrees(math.atan2(q + v, p + u))

    def turned(self, deg: float) -> "Placement":
        """This placement of a page that had been turned by `deg` about its corner (`_turn`), for the page as it is."""
        a, b, p, q, u, v = self.sol
        c, s = math.cos(deg * RAD), math.sin(deg * RAD)
        return Placement([a, b, p * c + q * s, q * c - p * s, u * c + v * s, v * c - u * s], self.lon0, self.lat0, self.scale)

    def off_pt(self, obs: np.ndarray) -> np.ndarray:
        """How far each label (rows of x, y, value, is_lat) is from its line, in page points."""
        lon, lat = self.lonlat(obs[:, 0], obs[:, 1])
        return np.where(obs[:, 3] > 0, np.abs(lat - obs[:, 2]),
                        np.abs(lon - obs[:, 2]) * np.cos(np.radians(lat))) * RAD * self.per_rad * self.k


def _solve(obs: np.ndarray, start: Placement, sigma: np.ndarray | None = None) -> Placement:
    """The placement nearest the labels, held by the priors (`SPREAD`)."""
    x, y, value, is_lat = obs[:, 0], obs[:, 1], obs[:, 2], obs[:, 3] > 0
    w = 1 / (np.full(len(obs), LABEL_PT) if sigma is None else sigma)
    x0, y0 = x.mean(), y.mean()
    zero, one = np.zeros_like(x), np.ones_like(x)
    design = np.where(is_lat[:, None], np.c_[zero, one, zero, zero, y0 - y, x - x0],
                      np.c_[one, zero, x - x0, y - y0, zero, zero])
    prior = np.array([[0, 0, 0.5 / SPREAD["scale"], 0, 0.5 / SPREAD["scale"], 0],
                      [0, 0, 0, 0.5 / SPREAD["turn"], 0, 0.5 / SPREAD["turn"]],
                      [0, 0, 1 / SPREAD["stretch"], 0, -1 / SPREAD["stretch"], 0],
                      [0, 0, 0, 1 / SPREAD["skew"], 0, -1 / SPREAD["skew"]]])
    at = start
    for _ in range(2):
        # the other coordinate of each label, from the placement so far
        lon, lat = at.lonlat(x, y)
        la = np.radians(np.where(is_lat, value, lat))
        dl = np.radians(np.where(is_lat, lon, value) - at.lon0)
        rhs = np.where(is_lat, np.radians(value - at.lat0) + dl * dl * np.sin(la) * np.cos(la) / 2,
                       dl * np.cos(la)) * at.per_rad
        a, b, p, q, u, v = np.linalg.lstsq(np.r_[design * w[:, None], prior],
                                           np.r_[rhs * w, [1 / SPREAD["scale"], 0, 0, 0]], rcond=None)[0]
        at = Placement([a - p * x0 - q * y0, b - v * x0 + u * y0, p, q, u, v], at.lon0, at.lat0, at.scale)
    return at


def _fit(obs: list[tuple], weights: list[float], scale: float, hold, scale_most: float, inside=None) -> dict | None:
    """The set of labels worth most that one placement at this scale explains,
    each within `TOLERANCE_PT` of its line. Every pair of a meridian's label
    and a parallel's, on a page true and upright, says where the sheet lies to
    within what its size and turn may be off; from there the labels near their
    places are fitted, the worst left out until all agree."""
    if len(obs) < 2:
        return None
    arr = np.array([[o[0], o[1], o[2], float(o[3])] for o in obs])
    w, is_lat = np.array(weights), arr[:, 3] > 0
    if is_lat.all() or not is_lat.any():
        return None
    lon0, lat0 = float(np.median(arr[~is_lat, 2])), float(np.median(arr[is_lat, 2]))
    starts = []
    for i in np.nonzero(~is_lat)[0]:
        for j in np.nonzero(is_lat)[0]:
            at = Placement([0, 0, 1, 0, 1, 0], lon0, lat0, scale)
            la = arr[j, 2] * RAD
            at.sol[0] = (arr[i, 2] - lon0) * RAD * math.cos(la) * at.per_rad - arr[i, 0]
            at.sol[1] = (arr[j, 2] - lat0) * RAD * at.per_rad + arr[j, 1]
            off = at.off_pt(arr)
            away = np.minimum(np.abs(arr[:, 0] - arr[i, 0]) + np.abs(arr[:, 1] - arr[i, 1]),
                              np.abs(arr[:, 0] - arr[j, 0]) + np.abs(arr[:, 1] - arr[j, 1]))
            near = off < TOLERANCE_PT + 0.045 * away
            starts.append((-float(w[near].sum()), float(off[near].sum()), at, near))
    starts.sort(key=lambda s: s[:2])
    best, seen = None, set()
    for worth, _, at, near in starts[:120]:
        if best and -worth < best["worth"] - 1:
            break
        if near.tobytes() in seen:
            continue
        seen.add(near.tobytes())
        use = near.copy()
        while use.sum() >= 2 and is_lat[use].any() and not is_lat[use].all():
            at = _solve(arr[use], at)
            off = at.off_pt(arr)
            if off[use].max() <= TOLERANCE_PT:
                if not (off[~use] <= TOLERANCE_PT).any():
                    break
                use |= off <= TOLERANCE_PT
                if use.tobytes() in seen:
                    break
                seen.add(use.tobytes())
                continue
            use[int(np.argmax(np.where(use, off, 0)))] = False
        if use.sum() < 2 or not is_lat[use].any() or is_lat[use].all() or off[use].max() > TOLERANCE_PT:
            continue
        if abs(at.k - 1) > scale_most or abs(at.turn_deg) > TURN_MOST:
            continue
        lons = sorted({round(v, 5) for v in arr[use & ~is_lat, 2]})
        lats = sorted({round(v, 5) for v in arr[use & is_lat, 2]})
        outside = _outside(at, lons, lats, hold)
        score = float((w[use] * (1 - (off[use] / TOLERANCE_PT) ** 2)).sum()) + 0.8 * (len(lons) + len(lats) - 2) \
            - ((at.k - 1) / 0.02) ** 2 / 2 - at.turn_deg ** 2 / 2 - (0 if outside <= 0.3 else 4 if outside < 1 else 15)
        if inside and min(len(lons), len(lats)) < 2:
            score += MINUTES_WORTH * _minutes_borne(at, inside[2]) - OFF_PAGE * max(0.0, _off_page(at, *inside[:2]) - 0.1)
        if best is None or score > best["score"]:
            best = {"at": at, "use": use, "off": off, "obs": arr, "worth": float(w[use].sum()), "lons": lons, "lats": lats,
                    "n": int(use.sum()), "worth_lon": float(w[use & ~is_lat].sum()),
                    "worth_lat": float(w[use & is_lat].sum()), "score": score, "outside": outside}
    return best


OFF_PAGE = 3.0      # labels: what a placement loses that puts all of the catalog's bounds off the page (a tenth is let go)
MINUTES_WORTH = 3.0         # ... and gains whose lines have all the labels of minutes by them


def _off_page(at: Placement, bounds: dict, size: tuple[float, float]) -> float:
    """How much of the catalog's bounds a placement puts off the page, as a
    share of their width or height; none for bounds the page can't hold. Of two
    parallels labeled once each, one can be an inset's (OF-75-552: 33°30′ on
    the inset of Dana Point, which would lay the map 7 km south and a third
    of it off its sheet)."""
    corners = [at.page(lon, lat) for lon in (bounds["west"], bounds["east"]) for lat in (bounds["south"], bounds["north"])]
    far = 0.0
    for v, most in zip(zip(*corners), size):
        lo, hi = min(v), max(v)
        if hi - lo <= 1.05 * most:
            far = max(far, (max(0.0, -lo) + max(0.0, hi - most)) / max(hi - lo, 1.0))
    return min(far, 1.0)


def _outside(at: Placement, lons: list, lats: list, hold) -> float:
    """How far a point is outside the longitudes and latitudes labeled, as a
    share of what they span. A plate can carry two maps labeled alike, or a
    map and its index: the labels a line is not among are another map's. (Half
    an inch is let go, and a coordinate with one value spans nothing.)"""
    if hold is None:
        return 0.0
    lon, lat = (float(v) for v in at.lonlat(hold[0], hold[1]))
    half_in = IN / 2 / at.per_rad / RAD
    far = 0.0
    for v, vals, near in ((lon, lons, half_in / math.cos(lat * RAD)), (lat, lats, half_in)):
        if len(vals) > 1:
            beyond = max(vals[0] - v, v - vals[-1])
            far = max(far, 0.0 if beyond <= near else beyond / (vals[-1] - vals[0]))
    return float(far)


def _trusted(f: dict, guessed: bool, bounds: dict, hold) -> bool:
    """Whether a fit's labels are enough to place a plate by: two values of
    longitude or of latitude show the scale; without them the labels are a
    cross, which places a plate only at a scale it is known to be at. A fit
    that takes the line out of the catalog's bounds, by half their size and
    a quarter of a degree, is another map's on the sheet or a misreading
    (SIM 3379's index map, 2 m of map away), unless six labels in both
    coordinates agree on it: then the bounds are the ones that are wrong."""
    if f["outside"] >= 1:
        return False
    if hold is not None and not (f["n"] >= 6 and len(f["lons"]) > 1 and len(f["lats"]) > 1):
        lon, lat = (float(v) for v in f["at"].lonlat(hold[0], hold[1]))
        for v, lo, hi in ((lon, bounds["west"], bounds["east"]), (lat, bounds["south"], bounds["north"])):
            if not lo - max(0.25, (hi - lo) / 2) <= v <= hi + max(0.25, (hi - lo) / 2):
                return False
    if not shows_scale(f):
        return not guessed and f["worth"] >= 3.6
    if guessed:
        return f["n"] >= (4 if len(f["lons"]) > 1 and len(f["lats"]) > 1 else 5)
    return f["n"] >= 4 or f["worth"] >= 3


def _index_maps(f: dict) -> bool:
    """Whether the labels of a cross (one longitude, one latitude) are an
    index map's: labels of other values stand as far from it as they do on a
    map of a far smaller scale, one of each at one scale (Bulletin 1030-I's
    plates 19 and 21: 42° and 108° among 41°, 43°, 107° and 109°, a degree
    every 210 points)."""
    if shows_scale(f):
        return False
    used, at = f["obs"][f["use"]], f["at"]
    x0 = float(used[used[:, 3] == 0][:, 0].mean())
    y0 = float(used[used[:, 3] == 1][:, 1].mean())
    scales = []
    for x, y, v, is_lat in f["obs"][~f["use"]]:
        apart, on_page = ((v - f["lats"][0]), y0 - y) if is_lat else \
            ((v - f["lons"][0]) * math.cos(f["lats"][0] * RAD), x - x0)
        if apart and apart * on_page > 0:
            scales.append((abs(apart) * RAD * at.per_rad / abs(on_page), bool(is_lat)))
    # in both directions: the index of another corner of the sheet can match in one by chance
    return any(a > 3 and len({lat for b, lat in scales if abs(b / a - 1) < 0.12}) > 1 for a, _ in scales)


def fit(obs: list[tuple], bounds: dict, scale: int, printed: list | tuple = (), relaid: float = 1.0,
        hold=None, size=None, parts=()) -> dict | None:
    """The best placement the labels give, at the publication's scale, one the
    plate prints or one maps are drawn at. `relaid` is what the page was
    resized by to the publication's scale: that is worked out from a face or
    from labels, and where it is wrong the page as printed is the one at the
    map's scale (PP 478's plate 4, resized to 0.23). `size`: the page's width and
    height, for `_off_page`; `parts`: the labels of minutes alone (`minutes`)."""
    own = [float(scale)] + ([scale * relaid] if abs(relaid - 1) > 0.02 else [])
    known = own + [float(p) for p in printed if 1_000 <= p <= 1_000_000]
    total = sum(_weight(o, bounds, scale) for o in obs)
    whole = [o for o in obs if len(o) == 4]         # (a scale that is guessed is not to be borne out by degrees that are)
    found: list[tuple] = []
    for s in dict.fromkeys(known + [float(v) for v in GUESSED_SCALES]):
        guessed = s not in known
        if guessed and any(f["worth"] >= 0.6 * total and shows_scale(f) for _, f in found):
            break       # most of the labels are explained and show the scale: no other is looked at
        use = whole if guessed else obs
        f = _fit(use, [_weight(o, bounds, s) for o in use], s, hold, SCALE_MOST_GUESSED if guessed else SCALE_MOST,
                 (bounds, size, parts) if size and not guessed else None)
        if f and _trusted(f, guessed, bounds, hold) and not _index_maps(f):
            found.append((f["score"] - (1 if guessed else 0), f | {"scale": s, "own": s in own}))
    if (not found or max(f["worth"] for _, f in found) < 0.5 * total) and len(obs) >= TURNED_LEAST:
        if turned := _turned_fit(obs, bounds, {s: s in own for s in known}):
            return turned
    if not found:
        return None
    best = max(found, key=lambda t: t[0])[1]
    if not shows_scale(best):
        # A cross fits any scale. A fit that takes in the cross and two labels
        # more says which it is, wherever the line lies (PP 205's plate 2, at
        # 1:62,500 in a paper at 1:250,000).
        # (by the labels themselves: a guessed scale's fit is of the whole ones only, so the two don't count alike)
        had = {tuple(o) for o in best["obs"][best["use"]]}
        more = [(score, f) for score, f in found
                if shows_scale(f) and had <= {tuple(o) for o in f["obs"][f["use"]]} and f["worth"] >= best["worth"] + 1.5]
        best = max(more, key=lambda t: t[0])[1] if more else best
    return best


TURNED_LEAST = 6        # labels that agree on a sheet printed at an angle, two longitudes and two latitudes among them


def _turn(x, y, deg: float):
    c, s = math.cos(deg * RAD), math.sin(deg * RAD)
    return c * x - s * y, s * x + c * y


def _turned_fit(obs: list[tuple], bounds: dict, known: dict) -> dict | None:
    """The placement of a map printed at an angle on its sheet, north not up
    (OF-88-691's Caliente Range, 45 degrees; PP 116's oil field, 48): the
    turn and the scale that any four of its labels in full give and most of
    the others bear out, at a scale the plate can be at (`known`: whether
    each is its own) or a standard one. Six labels or more and three quarters
    of them all, or None: one not upright has more ways to agree by chance."""
    whole = [o for o in obs if len(o) == 4]
    arr = np.array([[o[0], o[1], o[2], float(o[3])] for o in whole])
    if len(whole) < TURNED_LEAST or not 2 <= arr[:, 3].sum() <= len(whole) - 2:
        return None
    lat = arr[:, 3] > 0
    lon0, lat0 = float(np.median(arr[~lat, 2])), float(np.median(arr[lat, 2]))
    x, y = arr[:, 0], arr[:, 1]
    # inches of ground east (p·x + q·y + a) or north (q·x − p·y + b) of the middle
    rows = np.where(lat[:, None], np.c_[-y, x, np.zeros(len(x)), np.ones(len(x))], np.c_[x, y, np.ones(len(x)), np.zeros(len(x))])
    there = np.where(lat, arr[:, 2] - lat0, (arr[:, 2] - lon0) * math.cos(lat0 * RAD)) * RAD * EARTH_R_M / M_PER_IN
    best = None
    for pick in itertools.islice(itertools.combinations(range(len(whole)), 4), 3000):
        pick = list(pick)
        if not 1 <= lat[pick].sum() <= 3 or abs(np.linalg.det(rows[pick])) < 1e-3:
            continue
        got = np.linalg.solve(rows[pick], there[pick])
        size = math.hypot(got[0], got[1])       # inches of ground to a point
        if not 1_000 <= size * IN <= 1_000_000:
            continue
        off = np.abs(rows @ got - there) / size
        n = int((off <= 3 * TOLERANCE_PT).sum())
        if best is None or (n, -float(np.sort(off)[:n].sum())) > best[:2]:
            best = (n, -float(np.sort(off)[:n].sum()), size * IN, math.degrees(math.atan2(got[1], got[0])))
    if not best or best[0] < max(TURNED_LEAST, 0.75 * len(whole)) or abs(best[3]) < 3:
        return None
    s = min([*known, *map(float, GUESSED_SCALES)], key=lambda v: abs(best[2] / v - 1))
    if abs(best[2] / s - 1) > SCALE_MOST:
        return None
    use = obs if s in known else whole
    out = None
    for deg in np.arange(best[3] - 1.0, best[3] + 1.01, 0.5):       # (the page turned back by its turn)
        f = _fit([(*_turn(o[0], o[1], -deg), o[2], o[3]) for o in use], [_weight(o, bounds, s) for o in use], s, None, SCALE_MOST)
        if f and f["n"] >= TURNED_LEAST and min(len(f["lons"]), len(f["lats"])) > 1 and (out is None or f["score"] > out["score"]):
            out = f | {"at": f["at"].turned(-deg), "obs": np.array([[o[0], o[1], o[2], float(o[3])] for o in use]), "scale": s,
                       "own": known.get(s, False)}
    return out


def shows_scale(f: dict) -> bool:
    """Whether a fit's labels say what scale the plate is at."""
    return len(f["lons"]) > 1 or len(f["lats"]) > 1


def support(face: dict, obs: list[tuple], bounds: dict, scale: float) -> tuple[float, float]:
    """What the labels a face agrees with are worth: (longitudes, latitudes)."""
    if not obs:
        return 0.0, 0.0
    lon, lat = PageToLonLat(face["corners_pt"], bounds, face.get("corners_lonlat"))(
        [o[0] for o in obs], [o[1] for o in obs])
    got = [0.0, 0.0]
    for o, a, b in zip(obs, lon, lat):
        off = abs(o[2] - b) if o[3] else abs(o[2] - a) * math.cos(b * RAD)
        if off * RAD * EARTH_R_M / scale * 1000 <= AGREES_MM:
            got[o[3]] += _weight(o, bounds, scale)
    return got[0], got[1]


def apart_mm(face: dict, f: dict, bounds: dict, line: list, scale: float) -> tuple[float, float]:
    """How far a face and a fit put a line from each other, east and north, in
    millimeters of the map: the most of its points."""
    pts = np.array(line, float)
    lon1, lat1 = PageToLonLat(face["corners_pt"], bounds, face.get("corners_lonlat"))(pts[:, 0], pts[:, 1])
    lon2, lat2 = f["at"].lonlat(pts[:, 0], pts[:, 1])
    mm = RAD * EARTH_R_M / scale * 1000
    return (float(np.max(np.abs(lon1 - lon2) * np.cos(np.radians(lat2)))) * mm, float(np.max(np.abs(lat1 - lat2))) * mm)


def outweighs(face: dict, f: dict, obs: list[tuple], bounds: dict, line: list, scale: float) -> bool:
    """Whether the labels put a plate somewhere else than its face does, and
    are the better evidence. The two are over `APART_MM` apart along the line,
    the labels are worth `OUTWEIGHS` times those that side with the face, and
    in each coordinate the two disagree in, two labels or more say so, and
    more than side with the face (within `BOTH_MM` of each other, the same
    labels can agree with both). Where not one label sides with the face,
    three that show the scale are enough.

    A face the labels agree with stands however they would place the plate: a
    neatline is sharper than labels beside it (Map 180 lost three passes to
    them)."""
    east, north = apart_mm(face, f, bounds, line, scale)
    if max(east, north) <= APART_MM:
        return False
    lon, lat = support(face, obs, bounds, scale)
    if lon + lat == 0 and f["worth"] >= 3 and max(len(f["lons"]), len(f["lats"])) > 1:
        return True
    if f["worth"] < max(OUTWEIGHS * (lon + lat), lon + lat + 1.5):
        return False
    return not (east > BOTH_MM and (f["worth_lon"] < 1.5 or f["worth_lon"] <= lon)) and \
        not (north > BOTH_MM and (f["worth_lat"] < 1.5 or f["worth_lat"] <= lat))


def _ruled(page: pymupdf.Page, a: tuple, b: tuple, reach_pt: float) -> list[tuple]:
    """The straight lines printed within `reach_pt` of the one from `a` to
    `b`, inked along half of it or more, the most inked first: (its end by a,
    its end by b, how much of it is inked), four at most."""
    from .raster import render
    from .vtrace import thin_linework

    upright = abs(a[0] - b[0]) < abs(a[1] - b[1])
    i, j = (1, 0) if upright else (0, 1)      # along, across
    if a[i] > b[i]:
        a, b = b, a
    lo, hi = a[i] + 0.04 * (b[i] - a[i]), b[i] - 0.04 * (b[i] - a[i])
    slope = (b[j] - a[j]) / (b[i] - a[i])
    ends = [a[j] + slope * (t - a[i]) for t in (lo, hi)]
    box = [0.0] * 4
    box[i], box[i + 2] = lo, hi
    box[j], box[j + 2] = min(ends) - reach_pt - 2, max(ends) + reach_pt + 2
    clip = pymupdf.Rect(*box) & page.rect
    if clip.is_empty or (clip.height if upright else clip.width) < 0.6 * (hi - lo):
        return []
    dpi = 150
    k = dpi / 72.0
    mask, _ = thin_linework(render(page, dpi, clip=clip), dpi, thick=False)
    rows, cols = np.nonzero(mask)
    along, across = (rows, cols) if upright else (cols, rows)
    along0, across0 = (clip.y0, clip.x0) if upright else (clip.x0, clip.y0)
    n_along = mask.shape[0 if upright else 1]
    # each inked pixel's place against the line looked for, in page points
    t = along0 + (along + 0.5) / k
    d = across0 + (across + 0.5) / k - (a[j] + slope * (t - a[i]))
    mid = (lo + hi) / 2
    peaks = []
    for tilt in np.arange(-0.008, 0.00801, 0.0005):
        c = d - tilt * (t - mid)
        ok = np.abs(c) <= reach_pt
        cell = np.round((c[ok] + reach_pt) * k).astype(int)
        hist = np.convolve(np.bincount(cell, minlength=int(2 * reach_pt * k) + 3).astype(float), np.ones(3), mode="same")
        for m in np.nonzero(hist >= 0.5 * n_along)[0]:
            peaks.append((min(1.0, float(hist[m]) / n_along), float(tilt), m / k - reach_pt))
    peaks.sort(key=lambda p: (-p[0], abs(p[2]), abs(p[1])))
    out, kept = [], []
    for share, tilt, c in peaks:
        if all(abs(c - o) > 1.5 for o in kept):
            kept.append(c)
            pts = []
            for q in (lo, hi):
                pt = [0.0, 0.0]
                pt[i], pt[j] = q, a[j] + slope * (q - a[i]) + c + tilt * (q - mid)
                pts.append(tuple(pt))
            out.append((pts[0], pts[1], share))
            if len(out) == 4:
                break
    return out


def on_lines(page: pymupdf.Page, f: dict) -> tuple[Placement, int]:
    """A fit moved onto the lines its labels name, where they are ruled (the
    neatlines of a quadrangle, the graticule across a map): (placement, how
    many lines). A label's center is 2 to 3 points from its line; the line
    itself is where it is. Lines are looked for within 4 mm of where the
    outermost labeled meridians and parallels should be. Other lines run
    close by (a double border, a township line half an inch inside a
    neatline), so of each edge's the set is taken that one sheet, stretched
    and skewed no more than sheets are, fits to within a point, and that
    leaves the labels where they were."""
    at, lons, lats = f["at"], f["lons"], f["lats"]
    obs = f["obs"][f["use"]]
    if len(lons) < 2 or len(lats) < 2 or abs(at.turn_deg) > TURN_MOST:
        return at, 0
    w, e, s, n = lons[0], lons[-1], lats[0], lats[-1]
    edges = []
    for value, is_lat, p, q in ((w, 0.0, (w, n), (w, s)), (e, 0.0, (e, n), (e, s)),
                                (n, 1.0, (w, n), (e, n)), (s, 1.0, (w, s), (e, s))):
        edges.append([None] + [([[*a, value, is_lat], [*b, value, is_lat]], share)
                               for a, b, share in _ruled(page, at.page(*p), at.page(*q), 4 * MM)])
    rms = float(np.sqrt((at.off_pt(obs) ** 2).mean()))
    best = None
    for pick in itertools.product(*edges):
        lines = [x for x in pick if x]
        if len(lines) < 3:
            continue
        ruled = np.array([row for x in lines for row in x[0]])
        new = _solve(np.r_[ruled, obs], at, np.r_[np.full(len(ruled), 0.5), np.full(len(obs), LABEL_PT)])
        off, labels = new.off_pt(ruled), new.off_pt(obs)
        _, _, p, q, u, v = new.sol
        if off.max() > 1.0 or labels.max() > TOLERANCE_PT or float(np.sqrt((labels ** 2).mean())) > rms + 2 or \
                abs(new.k - 1) > SCALE_MOST or abs(p - u) > 2 * SPREAD["stretch"] or abs(q - v) > 2 * SPREAD["skew"]:
            continue
        cost = float((off / 0.5) @ (off / 0.5) + (labels / LABEL_PT) @ (labels / LABEL_PT)) + \
            ((p - u) / SPREAD["stretch"]) ** 2 + ((q - v) / SPREAD["skew"]) ** 2 - sum(4 * x[1] for x in lines)
        if best is None or cost < best[0]:
            best = (cost, new, len(lines))
    return (best[1], best[2]) if best else (at, 0)


def as_face(f: dict, page: pymupdf.Page, bounds: dict) -> dict:
    """A fit as a map face: the corners of the longitudes and latitudes
    labeled, widened on a plate at the publication's scale to the catalog's
    bounds as far as they lie on the page (a detail map's are its own)."""
    at, lines = on_lines(page, f)
    r = page.rect
    lon, lat = at.lonlat([r.x0, r.x1, r.x1, r.x0], [r.y0, r.y0, r.y1, r.y1])
    west = min(f["lons"][0], max(bounds["west"], float(lon.min())))
    east = max(f["lons"][-1], min(bounds["east"], float(lon.max())))
    south = min(f["lats"][0], max(bounds["south"], float(lat.min())))
    north = max(f["lats"][-1], min(bounds["north"], float(lat.max())))
    if west >= east or len(f["lons"]) < 2 and east - west < 0.2 * float(np.ptp(lon)):
        west, east = min(west, float(lon.min())), max(east, float(lon.max()))
    if south >= north or len(f["lats"]) < 2 and north - south < 0.2 * float(np.ptp(lat)):
        south, north = min(south, float(lat.min())), max(north, float(lat.max()))
    if not f["own"]:
        if len(f["lons"]) > 1:
            west, east = f["lons"][0], f["lons"][-1]
        if len(f["lats"]) > 1:
            south, north = f["lats"][0], f["lats"][-1]
    corners = {"tl": [west, north], "tr": [east, north], "br": [east, south], "bl": [west, south]}
    page_corners = {c: at.page(*ll) for c, ll in corners.items()}
    turned = abs(at.turn_deg) > TURN_MOST + 1
    if turned:      # by the page's corners: what lies between is worked out along the page's sides (`PageToLonLat`)
        page_corners = {"tl": (r.x0, r.y0), "tr": (r.x1, r.y0), "br": (r.x1, r.y1), "bl": (r.x0, r.y1)}
        corners = {c: [float(v) for v in at.lonlat(*q)] for c, q in page_corners.items()}
    labels = [{"pt": [round(float(o[0]), 1), round(float(o[1]), 1)], "lat" if o[3] else "lon": round(float(o[2]), 5),
               "used": bool(u), "off_pt": round(float(d), 1)}
              for o, u, d in zip(f["obs"], f["use"], at.off_pt(f["obs"]))]
    used = at.off_pt(f["obs"])[f["use"]]
    return {"method": "graticule_fit",
            "source": f"{f['n']} latitude and longitude labels" + (f", {lines} of their lines" if lines else ""),
            "corners_pt": {c: [round(float(v), 2) for v in q] for c, q in page_corners.items()},
            "corners_lonlat": {c: [round(v, 6) for v in ll] for c, ll in corners.items()},
            "graticule_fit": {"k": round(at.k, 4), "turn_deg": round(at.turn_deg, 3), "holds": bool(f["outside"] <= 0.3),
                              "reach": 0.3, "rms_pt": round(float(np.sqrt((used ** 2).mean())), 2),
                              "max_pt": round(float(used.max()), 2), "lines": lines, "labels": labels}
            | ({} if f["own"] else {"scale": int(f["scale"])})} | ({"size_check": {"max_size_error": 0.0}} if turned else {})
