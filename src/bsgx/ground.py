"""Where a sheet lies, by the land surfaces of the sections drawn along its lines.

A plate whose lines are known on the page and whose scale is known is off by
one shift, and a degree or so of turn, from its place on the ground. Every
shift is tried at once (`places`: a line's misfit to the ground at every
position is three correlations, done by FFT), all the plate's sections
together, over the ground its map may be of. A place is taken only where it
stands clear of every other (`RULES`).

Tried on 140 sheets that pass where they are, it finds 112 of them, 47 of the
49 with two sections or more, a median 1.9 mm on the map from there; one, with
one section, 24 mm off along a line it can as well lie by. On the ground
beside such sheets, where nothing right is to be found, it places none in 461
tries (2026-12-23).
"""

import math

import numpy as np
from scipy import fft, ndimage, optimize

TURNS = (-1.0, 0.0, 1.0)        # degrees a sheet can lie from upright, tried; then fitted
# What places a sheet, the first of these that holds: how well a section must be
# explained by a place to agree with it, how many must, how well they must be
# together, and the most their misfit may be against the next best place's.
RULES = ((0.80, 3, 0.80, 0.50),
         (0.60, 3, 0.60, 0.50),     # rough drawings, or a sheet out of shape
         (0.80, 2, 0.80, 0.40),
         (0.90, 1, 0.90, 0.35))     # one, and the only one there is on the sheet: another that disagrees speaks against it
AGREES_NSE = RULES[0][0]
ROUGHLY = 0.6                   # a place one line fits this well is one the rest are laid at (turned_sheet)
CELLS_MOST = 2000               # along a side of the ground tried
SAMPLES_LEAST = 14              # cells along a line, below which the files are too coarse for it
LEANS = 0.004                   # what a degree of turn or a hundredth of stretch must gain in the share explained
APART_MM = 6.0                  # on the map: nearer than this, two places are one


class Line:
    """A section's line on a page and the surface drawn along it: `page`
    points from the end the drawing starts at, `t` and `feet` along it.
    `both`: which end that is isn't known."""

    def __init__(self, key, page, t, feet, both: bool):
        self.key, self.both = key, both
        self.page = np.asarray(page, float)
        self.t, self.feet = np.asarray(t, float), np.asarray(feet, float)
        d = np.r_[0.0, np.cumsum(np.hypot(*np.diff(self.page, axis=0).T))]
        self.length_pt, self.share = float(d[-1]), d / d[-1]

    def at(self, share, m_per_pt: float, turn: float, about) -> np.ndarray:
        """Meters east and south of `about`'s place, at shares of the line."""
        q = np.c_[np.interp(share, self.share, self.page[:, 0]), np.interp(share, self.share, self.page[:, 1])]
        q = (q - about) * m_per_pt
        co, si = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        return np.c_[q[:, 0] * co - q[:, 1] * si, q[:, 0] * si + q[:, 1] * co]

    def sampled(self, n: int) -> tuple[np.ndarray, np.ndarray]:
        s = np.linspace(self.t[0], self.t[-1], n)
        return s, np.interp(s, self.t, ndimage.uniform_filter1d(self.feet, max(1, len(self.feet) // n)))


def _nse(z, y) -> float:
    return float(1 - np.mean((z - y) ** 2) / max(float(np.var(y)), 1.0))


def places(z: np.ndarray, east_m: float, south_m: float, lines: list[Line], m_per_pt: float, map_mm: float,
           turns=TURNS) -> list[dict]:
    """The best places of a page on a grid of heights (feet), best first and
    apart: {"nse", the mean over the lines of the share of each drawn
    surface's variance the ground there explains; "x", "y", meters of the
    lines' middle (`about`) east and south of the grid's corner; "turn"}."""
    rows, cols = z.shape
    level = float(np.nanmean(z))
    ground = np.nan_to_num(z - level, nan=0.0).astype(np.float32)
    about = np.vstack([ln.page for ln in lines]).mean(axis=0)
    reach = max(float(np.abs(ln.page - about).max()) for ln in lines) * m_per_pt * 1.02
    shape = (fft.next_fast_len(rows + int(2 * reach / south_m) + 4, True), fft.next_fast_len(cols + int(2 * reach / east_m) + 4, True))
    f1, f2 = fft.rfft2(ground, shape), fft.rfft2(ground * ground, shape)
    found = []
    radius = max(APART_MM * map_mm, 0.1 * max(ln.length_pt for ln in lines) * m_per_pt)
    for turn in turns:
        total = np.zeros((rows, cols), np.float32)
        for ln in lines:
            n = int(min(200, max(24, ln.length_pt * m_per_pt / max(east_m, south_m) * 1.2)))
            s, y = ln.sampled(n)
            y = (y - level).astype(np.float32)
            q = ln.at(s, m_per_pt, turn, about)
            gx, gy = q[:, 0] / east_m, q[:, 1] / south_m
            fx, fy = np.floor(gx).astype(int), np.floor(gy).astype(int)
            ax, ay = gx - fx, gy - fy
            best = None
            for way in ((y, y[::-1]) if ln.both else (y,)):
                ones, drawn = np.zeros(shape, np.float32), np.zeros(shape, np.float32)
                for dx in (0, 1):
                    for dy in (0, 1):
                        w = (ax if dx else 1 - ax) * (ay if dy else 1 - ay) / n
                        cell = ((fy + dy) % shape[0], (fx + dx) % shape[1])
                        np.add.at(ones, cell, w)
                        np.add.at(drawn, cell, w * way)
                mse = (fft.irfft2(f2 * np.conj(fft.rfft2(ones)) - 2 * f1 * np.conj(fft.rfft2(drawn)), shape)[:rows, :cols]
                       + float(np.mean(way ** 2)))
                nse = 1 - mse / max(float(np.var(way)), 1.0)
                best = nse if best is None else np.maximum(best, nse)
            # off the grid's edge there is no ground to say anything
            x0, x1, y0, y1 = -gx.min(), cols - 1 - gx.max(), -gy.min(), rows - 1 - gy.max()
            best[:max(0, math.ceil(y0)), :] = best[max(0, math.floor(y1) + 1):, :] = 0
            best[:, :max(0, math.ceil(x0))] = best[:, max(0, math.floor(x1) + 1):] = 0
            total += np.clip(best, 0, 1)
        total /= len(lines)
        for _ in range(3):
            i, j = np.unravel_index(int(np.argmax(total)), total.shape)
            if total[i, j] <= 0:
                break
            found.append({"nse": float(total[i, j]), "x": (j + 0.5) * east_m, "y": (i + 0.5) * south_m, "turn": turn, "about": about})
            total[max(0, int(i - radius / south_m)):int(i + radius / south_m) + 2,
                  max(0, int(j - radius / east_m)):int(j + radius / east_m) + 2] = 0
    found.sort(key=lambda p: -p["nse"])
    apart: list[dict] = []
    for p in found:
        if all(math.hypot(p["x"] - o["x"], p["y"] - o["y"]) > radius for o in apart):
            apart.append(p)
    return apart


def gap(found: list[dict]) -> float:
    """The best place's misfit over the next one's: 0 stands alone, 1 is a tie."""
    return (1 - found[0]["nse"]) / max(1 - found[1]["nse"], 1e-6) if len(found) > 1 else 1.0 - found[0]["nse"]


def fitted(z: np.ndarray, east_m: float, south_m: float, lines: list[Line], m_per_pt: float, place: dict,
           sheet_turn: bool = True) -> dict:
    """A place moved, turned a little and stretched by up to 1.5% to where its
    lines fit best, with each line's own share explained (`each`). The turn
    is a sheet's, which lies nearly upright, or (not `sheet_turn`) a line's,
    which can run any way."""
    ground = np.nan_to_num(z, nan=float(np.nanmean(z)))
    samples = [(ln, *ln.sampled(160)) for ln in lines]
    step = 1.5 * max(east_m, south_m)
    half = max(float(np.abs(ln.page - place["about"]).max()) for ln in lines) * m_per_pt
    turn_step = max(0.1, math.degrees(step / max(half, 1.0)))

    def each(p):
        out = []
        for ln, s, y in samples:
            q = ln.at(s, m_per_pt * (1 + 0.01 * p[3]), place["turn"] + p[2] * turn_step, place["about"])
            gx = (place["x"] + p[0] * step + q[:, 0]) / east_m - 0.5
            gy = (place["y"] + p[1] * step + q[:, 1]) / south_m - 0.5
            h = ndimage.map_coordinates(ground, [gy, gx], order=1, mode="nearest")
            out.append(max(_nse(h, y), _nse(h, y[::-1])) if ln.both else _nse(h, y))
        return out

    def cost(p):
        turned = abs(place["turn"] + p[2] * turn_step) if sheet_turn else abs(p[2] * turn_step) / 3
        return -float(np.mean(np.clip(each(p), 0, 1))) + LEANS * (turned ** 2 + p[3] ** 2) + \
            0.02 * (max(0.0, abs(p[3]) - 1.5) ** 2 + max(0.0, turned - 1.5) ** 2)
    start = np.zeros((5, 4))
    start[1:] = np.eye(4)
    best = optimize.minimize(cost, start[0], method="Nelder-Mead", options={"maxiter": 220, "initial_simplex": start,
                                                                          "xatol": 0.02, "fatol": 1e-5}).x
    got = each(best)
    out = place | {"x": place["x"] + best[0] * step, "y": place["y"] + best[1] * step, "turn": place["turn"] + best[2] * turn_step,
                   "stretch": 1 + 0.01 * float(best[3]), "each": got, "nse": float(np.mean(np.clip(got, 0, 1)))}
    # where its first line starts and ends, meters east and south of the grid's corner
    out["ends"] = lines[0].at(np.array([0.0, 1.0]), m_per_pt * out["stretch"], out["turn"], out["about"]) + (out["x"], out["y"])
    return out


def sheet(z: np.ndarray, east_m: float, south_m: float, lines: list[Line], m_per_pt: float, map_mm: float) -> dict | None:
    """The one place the ground picks for a sheet, or None: what `fitted`
    gives, with `keys`, the lines that agree on it, and `gap`.

    All the lines are tried together, then each alone, since some of a sheet's
    may be wrong or have a surface misread; the place most of them agree on is
    tried again with those that do, and must stand clear of the next."""
    lone = lines[0] if len(lines) == 1 else None
    least = min(ln.length_pt for ln in lines) * m_per_pt
    if least / max(east_m, south_m) < SAMPLES_LEAST:
        lines = [ln for ln in lines if ln.length_pt * m_per_pt / max(east_m, south_m) >= SAMPLES_LEAST]
        if not lines:
            return None
    alone = {id(ln): places(z, east_m, south_m, [ln], m_per_pt, map_mm) for ln in lines}
    seeds = [p[0] for p in alone.values() if p and p[0]["nse"] >= AGREES_NSE]
    if len(lines) > 1:
        seeds += places(z, east_m, south_m, lines, m_per_pt, map_mm)[:2]
    tried = [fitted(z, east_m, south_m, lines, m_per_pt, seed) if len(lines) > 1 else seed | {"each": [seed["nse"]]} for seed in seeds]
    for agrees, least, nse, most in RULES:
        sets = [(sum(v >= agrees for v in got["each"]), got["nse"], [ln for ln, v in zip(lines, got["each"]) if v >= agrees])
                for got in tried]
        n, _, agree = max(sets, key=lambda q: q[:2], default=(0, 0.0, []))
        # (two of a sheet's five, the other three drawn as well and nowhere near: PP 216's plate 14)
        if n < least or (least == 1 and lone is None) or (n == 2 and 2 * n < len(lines)):
            continue
        found = alone[id(agree[0])] if n == 1 else places(z, east_m, south_m, agree, m_per_pt, map_mm)
        if found and found[0]["nse"] >= nse and gap(found) <= most:
            return fitted(z, east_m, south_m, agree, m_per_pt, found[0]) | {"keys": [ln.key for ln in agree],
                                                                            "gap": round(gap(found), 3)}
    return None


def lines_like(z: np.ndarray, east_m: float, south_m: float, line: Line, m_per_pt: float, map_mm: float, n: int = 5) -> list[dict]:
    """Where on a map a straight line of a section's length fits the ground
    along its surface, best first: places as `fitted` gives them, the line
    at every bearing three degrees apart and then fitted. The ground alone
    does not say which is the section's: of 59 printed lines that fit it, 14
    were its first and 19 among its first three (2026-12-23)."""
    found = places(z, east_m, south_m, [line], m_per_pt, map_mm, turns=[float(v) for v in range(0, 360, 3)])[:30]
    got = sorted((fitted(z, east_m, south_m, [line], m_per_pt, p, sheet_turn=False) for p in found), key=lambda p: -p["nse"])
    apart: list[dict] = []
    for p in got:       # the same line found twice
        if not any(np.abs(p["ends"] - o["ends"]).max() < APART_MM * map_mm / 2 for o in apart):
            apart.append(p)
    return apart[:n]


TURNED_STEP = 3.0       # degrees between the turns tried for a sheet that can lie any way
TURNED_BY = 5           # of its lines, those with most relief, whose places are the ones looked at: a misread surface has the most
TURNED_PLACES = 25      # of each
TURNED_GAP = 0.30       # the most the misfit may be against the next best place's: 23 of 24 right ones had 0.14 or less


def turned_sheet(z: np.ndarray, east_m: float, south_m: float, lines: list[Line], m_per_pt: float, map_mm: float) -> dict | None:
    """As `sheet`, for a map printed at an angle on its page: every turn is
    tried. The places one line fits are few enough to lay the rest at each.
    Three sections must agree, as `sheet` asks of three. Of 29
    sheets turned by any angle on purpose it finds 26, all within 3.5 mm; on
    the ground beside them it places none in 116 tries (2026-12-23)."""
    lines = [ln for ln in lines if ln.length_pt * m_per_pt / max(east_m, south_m) >= SAMPLES_LEAST]
    if len(lines) < 3:
        return None
    turns = [float(v) for v in np.arange(-180.0, 180.0, TURNED_STEP)]
    laid = []
    for ln in sorted(lines, key=lambda ln: -float(np.std(ln.feet)))[:TURNED_BY]:
        for p in places(z, east_m, south_m, [ln], m_per_pt, map_mm, turns)[:TURNED_PLACES]:
            if p["nse"] >= ROUGHLY:
                laid.append(fitted(z, east_m, south_m, lines, m_per_pt, p, sheet_turn=False))
    if not laid:
        return None
    radius = max(2 * APART_MM * map_mm, 0.1 * max(ln.length_pt for ln in lines) * m_per_pt)      # as in `places`
    for agrees, least, nse, _ in RULES[:2]:
        best = max(laid, key=lambda p: (sum(v >= agrees for v in p["each"]), p["nse"]))
        agree = [k for k, v in enumerate(best["each"]) if v >= agrees]
        if len(agree) < least:
            continue
        kept = [lines[k] for k in agree]
        found = fitted(z, east_m, south_m, kept, m_per_pt, best, sheet_turn=False)

        def middle(p, ln=kept[0]):
            return ln.at(np.array([0.5]), m_per_pt, p["turn"], p["about"])[0] + (p["x"], p["y"])
        apart = [float(np.mean(np.clip([p["each"][k] for k in agree], 0, 1))) for p in laid
                 if np.hypot(*(middle(p) - middle(found))) > radius or
                 abs((p["turn"] - found["turn"] + 180) % 360 - 180) > 2 * TURNED_STEP]
        left = (1 - found["nse"]) / max(1 - max(apart, default=0.0), 1e-6)
        if found["nse"] >= nse and left <= TURNED_GAP:
            return found | {"keys": [ln.key for ln in kept], "gap": round(left, 3)}
    return None


SHIFT_MM = 12.0             # the most a sheet is moved by its sections together (`shared_shift`), on the map each way,
SHIFT_FAR_MM = 25.0         # ... or this much, where SHIFT_FAR_LEAST of its letters are nearer by it and none is further
SHIFT_FAR_LEAST = 3
SHIFT_STEP_MM = 0.75
SHIFT_LEAST_MM = 1.0        # ... and the least worth it
SHIFT_TELLS = 0.25          # a surface with more of its variance than this unexplained wherever it is moved says nothing
SHIFT_NEARER = 1.25         # a section is for a move that leaves this many times less unexplained, against one that leaves as many more
SHIFT_FLOOR = 0.002         # ... of what is more than this: drawing and reading


def _unexplained(at, xy: np.ndarray, feet: np.ndarray, moves: np.ndarray) -> np.ndarray:
    """The share of a drawn surface's variance the ground leaves unexplained,
    a constant height apart, with its line (meters east and south) moved by
    each of `moves`. `at` gives the ground's heights at points."""
    q = (xy[None, :, :] + moves[:, None, :]).reshape(-1, 2)
    z = at(q).reshape(len(moves), len(xy))
    return np.maximum(np.var(feet[None, :] - z, axis=1) / max(float(np.var(feet)), 1.0), SHIFT_FLOOR)


def shared_shift(lines: list[tuple], map_mm: float, known: list[tuple] = ()) -> dict | None:
    """How far a sheet lies from its place, where its sections agree: {"east_m",
    "south_m", "agree" (their keys), "against", "known" (which of `known`)}, or None.

    An old sheet's latitudes and longitudes can be on a datum of its own (the
    five sections of Folio 45, 1898, all want 560 m east), a wide one's
    parallels bow, and a frame can be put on a line beside the map's edge. The
    sections then all lie off by one shift, each fitting well a few mm away.
    One alone can fit better elsewhere for its line's end or its drawing's cut
    edge, so each is asked of the shift the *others* want: two at least must
    be clearly nearer the ground with it and none further, or three and
    four times as many as are further, or four times as long together (by
    heads alone a 3 in scrap spoke as loud as a 15 in strip, on Folio 219). On 24 maps it moved, 4 of 37 passes no
    longer were, and 21 reviews were passes (2026-12-25).

    `lines`: (key, points in meters east and south, feet at them, a function
    of points giving the ground's height). `known`: shifts there is another
    reason for (east, south), as from one datum to another, which can be
    further than SHIFT_MM; one that serves as well is taken before a free one.

    Where none within SHIFT_MM serves, one up to SHIFT_FAR_MM: the error of an old
    survey is in meters and not in mm of paper (the Nevada City folio of 1896, at
    1:14,400, lies 250 m off), and a frame can be put a township line off (OF-66-21)."""
    return _shift_within(lines, map_mm, known, SHIFT_MM, 2) or _shift_within(lines, map_mm, (), SHIFT_FAR_MM, SHIFT_FAR_LEAST)


def _shift_within(lines: list[tuple], map_mm: float, known, most_mm: float, least: int) -> dict | None:
    """`shared_shift` within `most_mm`; `least`: how many different letters must be nearer by it, and beyond two none further."""
    steps = np.arange(-most_mm, most_mm + 1e-6, SHIFT_STEP_MM) * map_mm
    free = np.array([(e, v) for v in steps for e in steps])
    here = len(free) // 2
    moves = np.vstack([free] + [np.array(known, float).reshape(-1, 2)])
    misfit, keys, long = [], [], []
    for key, xy, feet, at in lines:
        if len(feet) < 20 or float(np.std(feet)) < 1e-6:
            continue
        u = _unexplained(at, xy, feet, moves)
        if np.isfinite(u).all() and u.min() <= SHIFT_TELLS:
            misfit.append(u)
            keys.append(key)
            long.append(float(np.hypot(*np.ptp(xy, axis=0))))
    if len(keys) < 2:
        return None
    long = np.array(long)
    misfit = np.array(misfit)
    logs = np.log(misfit)
    together = logs.sum(axis=0)
    n = len(free)

    def agreed(gains: np.ndarray, most: float) -> tuple[bool, list, list]:
        nearer, further = gains >= SHIFT_NEARER, gains <= 1 / SHIFT_NEARER
        good = (nearer.sum() >= 2 and not further.any()) or (nearer.sum() >= 3 and (
            nearer.sum() >= 4 * further.sum() or long[nearer].sum() >= 4 * long[further].sum()))
        return bool(good and gains.max() >= most), [keys[i] for i in np.flatnonzero(nearer)], [keys[i] for i in np.flatnonzero(further)]

    # each section by the best shift of the others
    others = np.array([int(np.argmin((together - logs[i])[:n])) for i in range(len(keys))])
    ok, agree, against = agreed(misfit[:, here] / misfit[np.arange(len(keys)), others], SHIFT_NEARER)
    best = int(np.argmin(together[:n]))
    out = None
    if least > 2:
        ok = ok and len(set(agree)) >= least and not against
    if ok and max(abs(free[best])) < most_mm * map_mm - 1e-6 and math.hypot(*free[best]) >= SHIFT_LEAST_MM * map_mm:
        out = {"east_m": float(free[best][0]), "south_m": float(free[best][1]), "agree": agree, "against": against, "known": None}
    for i in range(len(known)):
        ok, agree, against = agreed(misfit[:, here] / misfit[:, n + i], 2 * SHIFT_NEARER)
        # (no worse than the free one by a tenth a section)
        if ok and math.hypot(*moves[n + i]) >= SHIFT_LEAST_MM * map_mm and \
                (out is None or together[n + i] <= together[best] + 0.1 * len(keys)):
            out = {"east_m": float(moves[n + i][0]), "south_m": float(moves[n + i][1]), "agree": agree, "against": against, "known": i}
    return out
