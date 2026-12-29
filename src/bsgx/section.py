"""Steps 2–3 on born-digital plates: find each cross section and read its frame.

Everything here comes from the PDF's text layer and vector paths. Coordinates are
PDF points (1/72 in) with y growing downward.

A section is recognized by a pair of end labels on one baseline ("A" ... "A′",
at least 3 in apart) with a numeric elevation axis under the left label. The
same letter elsewhere on the plate, joined by a stroked line, is the section's
trace on the map face.
"""

import re
from dataclasses import asdict, dataclass

import numpy as np
import pymupdf
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree

from .pdfgeom import PT_PER_IN as IN
from .pdfgeom import fill_geometry, is_whiteish, subpaths

FT_PER_M = 3.280839895

LABEL_RE = re.compile(r"^([A-H])(['′’‘`´]?)$")
NUM_RE = re.compile(r"^([-−–]?)(\d{1,2}[,.]\d{3}|\d{1,5})(['′’`]|ft|m)?$")
NUM_UNIT = {"'": "ft", "′": "ft", "’": "ft", "`": "ft", "ft": "ft", "m": "m"}
UNIT_WORDS = {"FEET": "ft", "FT": "ft", "FT.": "ft", "METERS": "m", "METRES": "m", "M": "m"}


@dataclass
class Label:
    letter: str
    primed: bool
    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def xc(self) -> float:
        return (self.x0 + self.x1) / 2

    @property
    def yc(self) -> float:
        return (self.y0 + self.y1) / 2


@dataclass
class Axis:
    x0: float
    x1: float
    y_top: float
    y_bottom: float
    a: float          # value = a + b * y   (in `unit`)
    b: float
    unit: str         # "ft" | "m"
    values: list
    max_resid: float

    def elev_ft(self, y):
        v = self.a + self.b * np.asarray(y, dtype=float)
        return v if self.unit == "ft" else v * FT_PER_M

    @property
    def ft_per_pt(self) -> float:
        return abs(self.b) * (1.0 if self.unit == "ft" else FT_PER_M)


PRIME_ONLY = set("'′’‘`´ʹ")


def labels(words: list) -> list[Label]:
    """Section letters among a page's words, primed or not.

    A prime can be a word of its own: SIM 3491 sets A′ as "A" and "'" 0.09 in
    apart, so every letter read unprimed and no A-A′ pair was found among
    them. A prime-only word starting right after a letter, on its line,
    primes it (and the label takes it in)."""
    primes = [w for w in words if w[4] and set(w[4]) <= PRIME_ONLY]
    out = []
    for w in words:
        m = LABEL_RE.match(w[4].strip(".,:;()[]"))
        if m:
            out.append(Label(m.group(1), bool(m.group(2)), w[0], w[1], w[2], w[3]))
    whole = [l for l in out if l.primed]
    for i, l in enumerate(out):
        if l.primed:
            continue
        h = l.y1 - l.y0
        # Not where the same label was also read whole: a plate with a text
        # layer and our OCR has both ("A" and "'", and "A’"), and the one
        # read whole stands, as it did before primes were joined.
        if any(o.letter == l.letter and abs(o.xc - l.xc) < 1.5 * h and abs(o.yc - l.yc) < h for o in whole):
            continue
        for q in primes:
            if l.x1 - 0.15 * h <= q[0] <= l.x1 + 0.5 * h and q[1] < l.y1 and q[3] > l.y0:
                out[i] = Label(l.letter, True, l.x0, l.y0, q[2], l.y1)
                break
    return out


def _numeric_words(words: list) -> list[tuple[tuple, float]]:
    out = []
    for i, w in enumerate(words):
        t = w[4]
        m = NUM_RE.match(t)
        if m:
            # keep the sign: sections drawn below sea level label -1,000, -2,000 …
            v = float(re.sub(r"[,.]", "", m.group(2)))
            out.append((w, -v if m.group(1) else v))
        elif t.upper() == "SEA" and i + 1 < len(words) and words[i + 1][4].upper() == "LEVEL":
            out.append((w, 0.0))
        elif t.upper() == "SEALEVEL":    # the digits pass reads the two words as one
            out.append((w, 0.0))
    return out


def _depths_below_sea_level(column: list) -> list | None:
    """A column of tick labels with the numbers under its SEA LEVEL label
    taken as depths, or None if it has no such label or nothing under it.

    A section drawn far below sea level can count down from it without a
    sign: 5000, SEA LEVEL, 5,000, 10,000 ... 25,000 (I-2540-A, feet at one end
    and meters at the other). Read as printed, the values rise down the page
    and no axis fits."""
    def yc(nv):
        return (nv[0][1] + nv[0][3]) / 2

    seas = [yc(nv) for nv in column if nv[1] == 0.0 and nv[0][4].upper().startswith("SEA")]
    if not seas:
        return None
    sea = min(seas)
    if not any(nv[1] > 0 and yc(nv) > sea for nv in column):
        return None
    return [(nv[0], -nv[1]) if nv[1] > 0 and yc(nv) > sea else nv for nv in column]


def _cluster(items: list, key, tol: float) -> list[list]:
    items = sorted(items, key=key)
    groups: list[list] = []
    for it in items:
        if groups and abs(key(it) - key(groups[-1][-1])) <= tol:
            groups[-1].append(it)
        else:
            groups.append([it])
    return groups


AXIS_TOL_PT = 3.5  # a tick label's center may sit this far from the fitted axis


AXIS_PRUNE_FROM = 48     # numbers in a column from which lines are ruled out before they are counted
AXIS_PRUNE_SLACK = 0.01  # points added to the tolerance for that: a thousand times the arithmetic's error


def _most_on_lines(dy: np.ndarray, dv: np.ndarray, group: np.ndarray, slopes: np.ndarray, tol: float) -> np.ndarray:
    """For lines through one number of a column, no fewer than the tick values
    each has within `tol` of it: an upper bound, quick to make.

    The others are given by their offsets from that number, down the page
    (dy) and in value (dv), in order of value, with `group` counting the
    values; a line by its points per unit of value (`slopes`). A number is on
    a line if dv x slope is within tol of dy, so on every line whose slope is
    in an interval. A value's intervals are joined where they meet, and the
    intervals holding a slope are counted from their two ends, sorted. The
    number itself is on all of them."""
    other = dv != 0
    dy, dv, group = dy[other], dv[other], group[other]
    if not len(dv):
        return np.ones(len(slopes), dtype=np.intp)
    e1, e2 = (dy - tol) / dv, (dy + tol) / dv
    lo, hi = np.minimum(e1, e2), np.maximum(e1, e2)
    o = np.lexsort((lo, group))
    lo, hi, group = lo[o], hi[o], group[o]
    apart = 2.0 * (float(hi.max()) - float(lo.min()) + 1.0)        # sets each value's intervals clear of the next's
    reach = np.maximum.accumulate(hi + group * apart) - group * apart
    new = np.r_[True, (group[1:] != group[:-1]) | (lo[1:] > reach[:-1])]
    begins = np.sort(lo[new])
    ends = np.sort(reach[np.r_[new[1:], True]])
    return 1 + np.searchsorted(begins, slopes, "right") - np.searchsorted(ends, slopes, "left")


def _fit_axes_in_column(column: list, min_span: float = 0.5 * IN) -> list[list]:
    """RANSAC over one column of numbers: each consistent linear run is an axis.

    Tolerates OCR misreads, duplicate readings of one label (text layer and our
    OCR disagreeing), stray numbers, and two sections' axes stacked in one column.

    Every pair of numbers proposes a line; the line with the most tick values
    on it wins. The count over all pairs is done in numpy: as three nested
    Python loops it took 4.5 of the 5 minutes NCGS GMS-14 needs (a plate with
    long columns of numbers, 2.8 billion residuals).

    That count is cubic in the column's length, and was still a seventh of the
    core set's time and a fifth of the slowest maps' (2,500 numbers: 12 s a
    fit). In a long column a line is first given an upper bound on its count
    (`_most_on_lines`), and counted only if that is over the best count so
    far: few are, and the winner is the same line, its count made by the same
    arithmetic as before (the core set's 10,222 columns: the same axes from
    each, 58 s for 261).
    """
    pts = [((nv[0][1] + nv[0][3]) / 2, nv[1], nv) for nv in column]
    axes = []
    while len(pts) >= 3:
        ys = np.array([q[0] for q in pts], dtype=float)
        vs = np.array([q[1] for q in pts], dtype=float)
        # columns grouped by tick value, to count each value once
        order = np.argsort(vs, kind="stable")
        starts = np.flatnonzero(np.r_[True, np.diff(vs[order]) != 0])
        # The numbers in order of value, so that each line's residuals come
        # out grouped by value as they are made (not made, then copied into
        # that order), and made in one array, not four.
        ys_by, vs_by = ys[order][None, :], vs[order][None, :]
        each_once = len(starts) == len(pts)     # no value read twice: nothing to group
        group = np.cumsum(np.r_[True, np.diff(vs_by[0]) != 0]) - 1.0
        top, pair = 0, None
        for i in range(len(pts)):
            ok = (ys - ys[i] >= 0.15 * IN) & (vs < vs[i])
            if not ok.any():
                continue
            js = np.flatnonzero(ok)
            b = (vs[js] - vs[i]) / (ys[js] - ys[i])
            if top and len(pts) >= AXIS_PRUNE_FROM:
                may = _most_on_lines(ys_by[0] - ys[i], vs_by[0] - vs[i], group, (ys[js] - ys[i]) / (vs[js] - vs[i]),
                                     AXIS_TOL_PT + AXIS_PRUNE_SLACK) > top
                if not may.any():
                    continue
                js, b = js[may], b[may]
            a = vs[i] - b * ys[i]
            off = vs_by - a[:, None]
            off /= b[:, None]
            off -= ys_by
            np.abs(off, out=off)
            on = off <= AXIS_TOL_PT
            count = np.count_nonzero(on, axis=1) if each_once else \
                np.logical_or.reduceat(on, starts, axis=1).sum(axis=1)
            k = int(np.argmax(count))                 # the first pair with the most, as the loops had it
            if count[k] > top:
                top, pair = int(count[k]), (i, int(js[k]))
        best = []
        if pair:
            (yi, vi, _), (yj, vj, _) = pts[pair[0]], pts[pair[1]]
            b = (vj - vi) / (yj - yi)
            a = vi - b * yi
            # one reading per tick value: the text layer and our OCR can both
            # have read the same label
            by_val: dict[float, tuple] = {}
            for q in pts:
                r = abs((q[1] - a) / b - q[0])
                if r <= AXIS_TOL_PT and (q[1] not in by_val or r < abs((q[1] - a) / b - by_val[q[1]][0])):
                    by_val[q[1]] = q
            # and one per tick: two readings of one label that differ ("20,000"
            # and "20,060" on I-2540-A) both sit on the line, and the misread
            # one, not a tick value, had the whole axis thrown out
            best = []
            for q in sorted(by_val.values(), key=lambda q: (not _round_tick(q[1]), abs((q[1] - a) / b - q[0]))):
                if not any(abs(q[0] - o[0]) < 2 for o in best):
                    best.append(q)
        if len(best) < 3 or max(q[0] for q in best) - min(q[0] for q in best) < min_span:
            break
        axes.append(sorted((q[2] for q in best), key=lambda nv: (nv[0][1] + nv[0][3]) / 2))
        used = {id(q[2]) for q in best}
        pts = [q for q in pts if id(q[2]) not in used and
               not any(abs(q[0] - r[0]) < 2 for r in best)]
    return axes


def _round_tick(v: float) -> bool:
    """An elevation tick value: a multiple of 50 (feet or meters), or a round
    value converted to the other unit and rounded (a meter axis beside a feet
    one reads 3048, 2438, 1829 for 10,000, 8,000, 6,000 ft: Coal Map C-97-A)."""
    if v % 50 == 0:
        return True
    if abs(v) < 50:
        return False
    for k in (FT_PER_M, 1 / FT_PER_M):   # rounded or truncated: within one unit
        c = v * k
        if abs(c - 50 * round(c / 50)) <= max(k, 1.0):
            return True
    return False


COLUMN_MOST = 4500        # numbers in one column before it is cut into strips
COLUMN_STRIP = 0.16 * IN  # twice the tolerance that makes a column


def _columns(nums: list, edge: int) -> list[list]:
    """Numbers standing in a column: one edge within 0.08 in of the next's.

    Where numbers are dense that chains across the page: a digit pass over a
    patterned mine map (Bulletin 944-C, plate 14) read 6,692 "numbers", 6,634
    of them one column, and the fit below is cubic in a column's length, so
    the check never ended. So long a column is cut into strips twice the
    tolerance wide, each overlapping the next by half, which hold any real
    axis whole. A strip still that long is no axis and is left out.

    Only a column that cannot be fitted whole is cut. Strips do not give what
    the whole column gives: on Bulletin 877 (3,785 in one column, six minutes
    to fit) the whole column gives three axes and strips of any width give
    those three and five more, which turned its six sections into five and
    its one review into a fail. So the limit sits above every column that
    has been fitted so far, and their maps read as they did."""
    out = []
    for column in _cluster(nums, key=lambda nv: nv[0][edge], tol=0.08 * IN):
        if len(column) <= COLUMN_MOST:
            out.append(column)
            continue
        xs = np.array([nv[0][edge] for nv in column], dtype=float)
        x = float(xs.min())
        while x <= xs.max():
            strip = [column[k] for k in np.flatnonzero((xs >= x) & (xs < x + COLUMN_STRIP))]
            if 3 <= len(strip) <= COLUMN_MOST:
                out.append(strip)
            x += COLUMN_STRIP / 2
    return out


def find_axes(words: list, min_span: float = 0.5 * IN) -> list[Axis]:
    """Vertical runs of evenly spaced numbers whose value falls as y grows, at
    least `min_span` from top tick to bottom (half an inch on a whole page,
    where short runs of numbers are common; less where a section is known to
    be)."""
    nums = _numeric_words(words)
    axes: list[Axis] = []
    seen: set[frozenset] = set()
    for edge in (2, 0):  # right-aligned tick labels, then left-aligned ones
        for column in _columns(nums, edge):
            if len(column) < 3:
                continue
            # as depths under a SEA LEVEL label first: the longer axis is the
            # one kept
            mirrored = _depths_below_sea_level(column)
            runs = (_fit_axes_in_column(mirrored, min_span) if mirrored else []) + _fit_axes_in_column(column, min_span)
            for run in runs:
                ident = frozenset((round(nv[0][0]), round(nv[0][1])) for nv in run)
                if ident in seen:
                    continue
                seen.add(ident)
                # An end tick OCR'd with a stray digit ("20004" for 4000 on
                # GMS-13) fits the line only by luck; tick values are round.
                run = sorted(run, key=lambda nv: (nv[0][1] + nv[0][3]) / 2)
                while len(run) > 3 and not _round_tick(run[0][1]):
                    run = run[1:]
                while len(run) > 3 and not _round_tick(run[-1][1]):
                    run = run[:-1]
                ys = np.array([(nv[0][1] + nv[0][3]) / 2 for nv in run])
                vals = np.array([nv[1] for nv in run])
                if not all(_round_tick(v) for v in vals):
                    continue
                # Elevation ticks step by hundreds of feet or meters; grid-tick
                # labels in the collar (UTM 4385, 4384, ...) step by one. Interior
                # steps are multiples of one base step (OCR may drop a tick); the end
                # ticks may be irregular (MS-36 runs 8000, 6000, 4000, 2500).
                steps = np.abs(np.diff(vals))
                if len(steps) == 0 or steps.min() < 50:
                    continue
                inner = steps[1:-1]
                if len(inner) >= 2:
                    base = inner.min()
                    if np.any(np.abs(inner / base - np.round(inner / base)) > 0.05):
                        continue
                # Runs too short for the interior test still have to look like
                # ticks: falling down the page, round interior values, and steps
                # that differ only by a skipped tick. A digits-only OCR pass over a
                # map face found "axes" of 2000, 299, 4 and 4300, 0, 50 (UGS M-169).
                by_y = vals[np.argsort(ys)]
                if np.any(np.diff(by_y) >= 0):
                    continue
                if len(steps) == 2:
                    r = steps.max() / steps.min()
                    if r > 3.05 or abs(r - round(r)) > 0.05:
                        continue
                if np.ptp(ys) > 10 * IN:
                    continue
                b, a = np.polyfit(ys, vals, 1)
                resid = float(np.max(np.abs(a + b * ys - vals)))
                # The labels' common edges: a word that runs a letter-height
                # past the others on one side has something joined to it (a
                # digits-only read of "Tul 1000'" is "11000'", and put Bulletin
                # 1181-L A's right axis 0.2 in inside the section).
                reach = float(np.median([nv[0][3] - nv[0][1] for nv in run]))
                lefts = np.array([nv[0][0] for nv in run])
                rights = np.array([nv[0][2] for nv in run])
                x0 = float(lefts[lefts >= np.median(lefts) - reach].min())
                x1 = float(rights[rights <= np.median(rights) + reach].max())
                unit, best_d = "ft", None
                for w in words:
                    u = UNIT_WORDS.get(w[4].upper().strip(".,()"))
                    if u and ys[0] - 1.2 * IN <= w[1] <= ys[0] and x0 - 1.0 * IN <= w[0] <= x1 + 1.0 * IN:
                        d = np.hypot((w[0] + w[2]) / 2 - (x0 + x1) / 2, w[3] - ys[0])
                        if best_d is None or d < best_d:
                            unit, best_d = u, d
                axes.append(Axis(x0, x1, float(ys[0]), float(ys[-1]), float(a), float(b), unit,
                                 vals.tolist(), resid))
    # The same axis can be found from both edges; keep one.
    out: list[Axis] = []
    for ax in axes:
        if not any(abs(ax.y_top - o.y_top) < 3 and abs(ax.x0 - o.x0) < 0.3 * IN and
                   ax.values[0] == o.values[0] for o in out):
            out.append(ax)
    return out


def _stroke_paths(drawings: list) -> list[list]:
    return [pts for d in drawings if d.get("color") is not None
            for pts in subpaths(d) if len(pts) >= 2]


def _length_penalty(pts: list, expected_len_pt: float | None) -> float:
    """How far a trace's length is from the section's paper length (log ratio)."""
    if not expected_len_pt:
        return 0.0
    a = np.asarray(pts, dtype=float)
    length = float(np.hypot(*np.diff(a, axis=0).T).sum())
    return abs(np.log(max(length, 1.0) / expected_len_pt))


DOUBLES_BACK = 2.0      # a line this many times as long as its ends are apart is no section's: it goes round something


def _doubles_back(pts: list) -> bool:
    a = np.asarray(pts, dtype=float)
    return float(np.hypot(*np.diff(a, axis=0).T).sum()) > DOUBLES_BACK * float(np.hypot(*(a[-1] - a[0])))


def _trace_for(letter: str, cands: list[Label], strokes: list[list],
               expected_len_pt: float | None = None) -> list | None:
    """Stroked polyline joining a letter's unprimed and primed labels on the map face.

    Sections on quads are drawn at map scale, so among candidate strokes the one
    whose length matches the section's is preferred.
    """
    best = None
    pairs = trace_label_pairs(cands, letter)
    if not pairs or not strokes:
        return None
    # The strokes with an end near each label are picked out first, all at
    # once, and only those are weighed, in the order and by the arithmetic
    # they always were. A map drawn in half a million strokes, with a letter
    # that is also in its unit symbols (dozens of pairs of "labels"), was
    # every stroke against every pair, one call at a time: 750 s of I-2683's
    # 1,025.
    first = np.array([pts[0] for pts in strokes], dtype=float)
    last = np.array([pts[-1] for pts in strokes], dtype=float)
    near = 1.0 * IN + 1e-6
    for u, p in pairs:
        at_u = (np.hypot(first[:, 0] - u.xc, first[:, 1] - u.yc) < near, np.hypot(last[:, 0] - u.xc, last[:, 1] - u.yc) < near)
        at_p = (np.hypot(first[:, 0] - p.xc, first[:, 1] - p.yc) < near, np.hypot(last[:, 0] - p.xc, last[:, 1] - p.yc) < near)
        for i in np.flatnonzero((at_u[0] & at_p[1]) | (at_u[1] & at_p[0])):
            pts = strokes[i]
            for seq in (pts, pts[::-1]):
                da = np.hypot(seq[0][0] - u.xc, seq[0][1] - u.yc)
                db = np.hypot(seq[-1][0] - p.xc, seq[-1][1] - p.yc)
                # a frame round a figure passes for a line where both letters are its panels' (SIM-3360's A)
                if da < 1.0 * IN and db < 1.0 * IN and not _doubles_back(seq):
                    score = 10 * _length_penalty(seq, expected_len_pt) + (da + db) / IN
                    if best is None or score < best[0]:
                        best = (score, [list(q) for q in seq])
    return best[1] if best else None


def trace_label_pairs(cands: list[Label], letter: str,
                      expected_len_pt: float | None = None) -> list[tuple[Label, Label]]:
    """Unprimed/primed label pairs far enough apart to be a trace (not a legend symbol)."""
    ups = [l for l in cands if l.letter == letter and not l.primed]
    prs = [l for l in cands if l.letter == letter and l.primed]
    pairs = [(u, p) for u in ups for p in prs if np.hypot(p.xc - u.xc, p.yc - u.yc) >= 3 * IN]
    if expected_len_pt:
        return sorted(pairs, key=lambda up: _length_penalty(
            [[up[0].xc, up[0].yc], [up[1].xc, up[1].yc]], expected_len_pt))
    return sorted(pairs, key=lambda up: -np.hypot(up[1].xc - up[0].xc, up[1].yc - up[0].yc))


def find_trace(page: pymupdf.Page, words: list, drawings: list | None, letter: str,
               exclude: set[tuple], expected_len_pt: float | None = None,
               ) -> tuple[list | None, str | None, float | None]:
    """A section's line on the map face: vector stroke, else dark pixels, else labels.

    `exclude` holds label boxes already used as section end labels on this page.
    A trace more than 25% off the section's paper length is not accepted.
    """
    from .raster import trace_from_pixels

    def used(l) -> bool:
        # by position, not exact box: boxes mapped back from a rotated copy
        # don't match the printed word's box to the last decimal
        cx, cy = (l.x0 + l.x1) / 2, (l.y0 + l.y1) / 2
        return any(b[0] - 2 <= cx <= b[2] + 2 and b[1] - 2 <= cy <= b[3] + 2 for b in exclude)

    cands = [l for l in labels(words) if not used(l)]
    pairs = trace_label_pairs(cands, letter, expected_len_pt)
    if not pairs:
        return None, None, None
    ok = (lambda pts: _length_penalty(pts, expected_len_pt) < np.log(1.25))
    if drawings:
        pts = _trace_for(letter, cands, _stroke_paths(drawings), expected_len_pt)
        if pts and ok(pts):
            return pts, "stroke", 1.0
    best = (None, 0.0)
    for u, p in pairs[:6]:
        if not ok([[u.xc, u.yc], [p.xc, p.yc]]) and expected_len_pt:
            # labels sit beyond the line ends; allow some slack before giving up
            if _length_penalty([[u.xc, u.yc], [p.xc, p.yc]], expected_len_pt) > np.log(1.6):
                continue
        pts, score = trace_from_pixels(page, (u.xc, u.yc), (p.xc, p.yc))
        if pts and ok(pts) and score > best[1]:
            best = (pts, score)
    if best[0]:
        return best[0], "pixels", best[1]
    u, p = pairs[0]
    if ok([[u.xc, u.yc], [p.xc, p.yc]]):
        return [[u.xc, u.yc], [p.xc, p.yc]], "labels", None
    return None, None, None


PATTERN_MARK_IN2 = 0.004   # a fill smaller than this on paper may be a pattern's mark
PATTERN_MARKS = 50         # ... if its color has this many such fills on the section


def _without_pattern_marks(fills: list) -> list:
    """Fills without the marks of fill patterns.

    Some plates draw a unit's pattern (dashes, crosses, stipple) as thousands
    of tiny filled shapes over the unit's own fill: SIM 3451's one section
    came out as 42,406 polygons, 37,000 of them one gray and named for the
    granite they are printed on. A color is a pattern's ink if it has
    fifty small fills and either that many of them lie on a larger fill of
    another color, or it has no fill that isn't small (marks printed on a
    unit left white have nothing under them). Its small fills are dropped.

    Small units lie on their hosts too, but not in hundreds (SIM 3400 has 21
    small fills of one color that do: dikes); and the slivers a land surface
    cuts off a unit (SIM 3491 has 163 on one section) lie on nothing and are
    in the colors of units that have large fills."""
    def is_small(g) -> bool:      # by area: a pattern's form lines are long, and as thin as its dots
        return g.area < PATTERN_MARK_IN2 * IN * IN

    small: dict[tuple, list[int]] = {}
    has_large = set()
    for i, (g, colour) in enumerate(fills):
        if is_small(g):
            small.setdefault(colour, []).append(i)
        else:
            has_large.add(colour)
    many = {c: ids for c, ids in small.items() if len(ids) >= PATTERN_MARKS}
    if not many:
        return fills
    tree = STRtree([g for g, _ in fills])
    marks: set[int] = set()
    for colour, ids in many.items():
        lying = 0
        if colour in has_large:
            for i in ids:
                g = fills[i][0]
                pt = g.representative_point()
                lying += any(j != i and fills[j][1] != colour and fills[j][0].area > 20 * g.area and
                             fills[j][0].contains(pt) for j in tree.query(pt))
        if colour not in has_large or lying >= PATTERN_MARKS:
            marks.update(ids)
    return [f for i, f in enumerate(fills) if i not in marks] if marks else fills


def _vector_fills(drawings: list, frame: pymupdf.Rect) -> list:
    fills = []
    grown = frame + (-0.2 * IN, -0.2 * IN, 0.2 * IN, 0.2 * IN)
    # The frame's bottom is half an inch under the lowest tick read. A unit
    # drawn deeper than that starts in the frame and runs out below it, and is
    # still the section's: SIM-3151 E lost 35 fills that way, its last 2.7 in
    # among them (9% short of its line). Up to the frame's height below.
    deep = pymupdf.Rect(grown.x0, grown.y0, grown.x1, frame.y1 + frame.height)
    for d in drawings:
        if d.get("fill") is None or is_whiteish(d["fill"]):
            continue
        if not grown.contains(d["rect"]) and not (deep.contains(d["rect"]) and d["rect"].y0 < frame.y1 - 0.2 * IN):
            continue
        # Type set as outlines (UGS M-180: no text layer, every letter a black
        # filled path) and arrowheads are not units: 515 of that map's 637
        # "polygons" were letters.
        if max(d["fill"][:3]) < 0.25 and d["rect"].width < 0.3 * IN and d["rect"].height < 0.3 * IN:
            continue
        g = fill_geometry(d)
        if g is not None and not g.is_empty:
            fills.append((g, tuple(round(c, 4) for c in d["fill"][:3])))
    if not fills:
        return fills
    fills = _without_pattern_marks(fills)
    if not fills:       # every fill was a pattern's marks (I-2725): nothing to keep a body of
        return fills
    # Keep the section body. Shaded label panels and legend boxes inside the
    # frame float free of it, and are small; but a body can also be split into
    # blocks that don't touch (a fault drawn as a gap: UGS M-183 kept only its
    # left 9 of 23 inches). Keep every block at least a fifth of the main
    # block's area or half its height.
    body = unary_union([g.buffer(0.75) for g, _ in fills])
    parts = list(getattr(body, "geoms", [body]))
    main = max(parts, key=lambda g: g.area)
    main_h = main.bounds[3] - main.bounds[1]
    keep = [p for p in parts if p.area >= 0.2 * main.area or (p.bounds[3] - p.bounds[1]) >= 0.5 * main_h]
    return [(g, c) for g, c in fills if any(g.intersects(p) for p in keep)]


def _surface_line(drawings: list, union, top: list) -> tuple | None:
    """The land surface of a section drawn as a filled box: (xs, ys) of the
    one stroke that crosses it from end to end, or None.

    Some sections show the rocks eroded off as well as those in the ground:
    the fills run up to the top of the scale and the land surface is a line
    drawn through them, labeled SURFACE (USGS SIM 3491 and SIM 3542: "the
    Iberville Formation is not mapped but is projected in the air"). The top
    of the fills is then the top of the box, 2,200 to 3,500 ft above the
    ground. Taken only where both signs are there: the top of the fills is
    one level line for a quarter of the section's length, and exactly one
    solid, open stroke that isn't level runs the section's whole length
    under it."""
    ys = np.array([q[1] for q in top])
    if len(ys) < 20 or np.mean(ys <= ys.min() + 0.5) < 0.25:
        return None
    x0, y0, x1, y1 = union.bounds
    found = []
    for d in drawings:
        if d.get("color") is None or d.get("fill") is not None or d.get("closePath"):
            continue
        if str(d.get("dashes") or "[] 0").strip() not in ("[] 0", ""):
            continue
        r = d["rect"]
        if r.x1 - r.x0 < 0.95 * (x1 - x0) or r.x0 < x0 - 2 or r.x1 > x1 + 2 or r.y0 < y0 - 1 or r.y1 > y1 + 1:
            continue
        for pts in subpaths(d):
            px, py = np.array([q[0] for q in pts]), np.array([q[1] for q in pts])
            if len(pts) < 8 or np.ptp(px) < 0.95 * (x1 - x0) or np.ptp(py) < 2.0 or np.ptp(py) > 0.9 * (y1 - y0):
                continue
            order = np.argsort(px, kind="stable")
            found.append((px[order], py[order]))
    if len(found) != 1:
        return None
    gx, gy = found[0]
    below = np.interp([q[0] for q in top], gx, gy) - ys
    return (gx, gy) if np.mean(below) > 3.0 else None


def _candidates(labs: list[Label], axes: list[Axis]) -> list[dict]:
    """Section frames from label pairs with an axis, then from axis pairs alone.

    OCR misses bold-italic end letters often enough that a left/right pair of
    axes over the same height range has to count as a section by itself.
    """
    out = []

    def paired(o: Label) -> bool:
        """A letter that labels a section: its primed partner on the same row."""
        return any(q.primed and q.letter == o.letter and abs(q.yc - o.yc) <= 0.35 * IN and q.xc - o.xc >= 3 * IN
                   for q in labs)

    for u in [l for l in labs if not l.primed]:
        for p in [l for l in labs if l.primed and l.letter == u.letter]:
            if abs(p.yc - u.yc) > 0.35 * IN or p.xc - u.xc < 3 * IN:
                continue
            # The axis below the letter, unless another section's letter sits
            # between them: sections stacked tight share a column of axes, and
            # one whose own ticks OCR missed would take the next one's
            # (NCGS GMS-13: A framed on D's axis).
            left = [ax for ax in axes
                    if u.x0 - 2.5 * IN <= ax.x1 <= u.x1 + 1.0 * IN
                    and u.yc - 0.3 * IN <= ax.y_top <= u.yc + 3.0 * IN
                    and not any(o.letter != u.letter and not o.primed and u.yc + 0.2 * IN < o.yc < ax.y_top
                                and abs(o.xc - u.xc) < 1.5 * IN and paired(o) for o in labs)]
            if not left:
                continue
            left.sort(key=lambda ax: (ax.unit != "ft", abs(ax.x1 - u.x0)))
            ax = left[0]
            right = [r for r in axes
                     if r is not ax and p.x0 - 1.0 * IN <= r.x0 <= p.x1 + 2.5 * IN
                     and abs(r.y_top - ax.y_top) <= 1.0 * IN]
            cand = {"letter": u.letter, "u": u, "p": p, "ax": ax,
                    "rax": right[0] if right else None, "source": "labels"}
            prev = next((c for c in out if c["u"] is u), None)
            if prev is None:
                out.append(cand)
            elif (cand["rax"] is not None, p.xc - u.xc) > (prev["rax"] is not None, prev["p"].xc - u.xc):
                out[out.index(prev)] = cand

    for L in axes:
        for R in axes:
            if R is L or R.x0 - L.x1 < 3 * IN:
                continue
            overlap = min(L.y_bottom, R.y_bottom) - max(L.y_top, R.y_top)
            if overlap < 0.5 * min(L.y_bottom - L.y_top, R.y_bottom - R.y_top):
                continue
            if any(c["ax"] is L or c["rax"] is R for c in out):
                continue
            # Nearest axis to the right only; skip L–R pairs that span another axis.
            if any(o is not L and o is not R and L.x1 < o.x0 < R.x0 and
                   min(o.y_bottom, R.y_bottom) - max(o.y_top, R.y_top) > 0 for o in axes):
                continue
            near = [l for l in labs if abs(l.yc - L.y_top) < 1.2 * IN and
                    (abs(l.xc - L.x1) < 1.5 * IN or abs(l.xc - R.x0) < 1.5 * IN)]
            letter = near[0].letter if near else "?"
            u = next((l for l in near if not l.primed and abs(l.xc - L.x1) < 1.5 * IN), None)
            p = next((l for l in near if l.primed and abs(l.xc - R.x0) < 1.5 * IN), None)
            out.append({"letter": letter, "u": u, "p": p, "ax": L, "rax": R, "source": "axes"})
    for c in out:
        _pair_units(c["ax"], c["rax"])
    return out


def _pair_units(left: Axis, right: Axis | None) -> None:
    """Axes at both ends of a section a factor of 3.28 apart are feet and meters.

    The ratio is stronger evidence than whichever unit word happens to be closest.
    """
    if right is None:
        return
    lt, rt = max(left.values), max(right.values)
    if rt and abs(lt / rt / FT_PER_M - 1) < 0.03:
        left.unit, right.unit = "ft", "m"
    elif lt and abs(rt / lt / FT_PER_M - 1) < 0.03:
        left.unit, right.unit = "m", "ft"


def _same_scale(a: Axis, b: Axis) -> bool:
    """Whether two axes are one scale: the same feet per point within 2%, and
    the same elevation at one height within 0.2 in. Not closer: on a skewed
    scan the two ends of a section sit at different heights on the page (UGS
    M-171 A's axes are 6 pt apart)."""
    if abs(b.ft_per_pt / a.ft_per_pt - 1) > 0.02:
        return False
    mid = (a.y_top + a.y_bottom) / 2
    return abs(float(a.elev_ft(mid)) - float(b.elev_ft(mid))) <= 0.2 * IN * a.ft_per_pt


def _read_section(page: pymupdf.Page, words: list, drawings: list | None, ax: Axis, rax: Axis | None,
                  left: float, right: float, right_bound: float | None, top: float, n_surface: int) -> dict | None:
    """A section's frame, base and land surface, between `left` and `right`
    under `top`. `ax` gives its elevations; `right_bound` is where its drawing
    must stop (an axis at its right end), if known."""
    from .raster import surface_from_pixels

    # The section's base is its lowest tick, on whichever axis reads
    # deeper. The left axis often reads fewer ticks than the right, and a
    # body cut at the left one lost its lower part (UGS M-169 B stopped at
    # 1,000 ft on a drawing that runs to -14,000; I-2088 A at 1,000 ft
    # where the right axis runs to sea level).
    base = ax.y_bottom
    if rax is not None and rax.y_bottom > base and _same_scale(ax, rax):
        base = rax.y_bottom
    frame = pymupdf.Rect(left, top, right, max(ax.y_bottom + 0.5 * IN, base + 0.1 * IN))

    fills = _vector_fills(drawings, frame) if drawings else []
    union = unary_union([g for g, _ in fills]) if fills else None
    sec = None
    if union is not None and union.area >= 0.2 * frame.width * frame.height:
        sx0, _, sx1, _ = union.bounds
        surface = []
        for x in np.linspace(sx0 + 0.02, sx1 - 0.02, n_surface):
            hit = union.intersection(LineString([(x, frame.y0 - IN), (x, frame.y1 + IN)]))
            if not hit.is_empty:
                surface.append([float(x), float(hit.bounds[1])])
        sec = {"surface_pt": surface, "extent_x_pt": [sx0, sx1], "surface_method": "vector"}
        ground = _surface_line(drawings, union, surface)
        if ground is not None:
            # The drawing is filled above the ground (rocks projected into
            # the air) and the land surface is a line through it: that line
            # is the surface, and only what is under it is in the ground.
            gx, gy = ground
            surface = [[x, float(np.interp(x, gx, gy))] for x, _ in surface]
            under = Polygon([(sx0 - 1, frame.y1 + 2 * frame.height)] + [(sx0 - 1, surface[0][1])] +
                            [tuple(q) for q in surface] + [(sx1 + 1, surface[-1][1]),
                                                           (sx1 + 1, frame.y1 + 2 * frame.height)])
            cut = [(g.intersection(under), col) for g, col in fills]
            fills = [(g, col) for g, col in cut if not g.is_empty and g.area > 0.5]
            sec |= {"surface_pt": surface, "surface_line": True}
    else:
        px = surface_from_pixels(page, frame, words, left_x=left + 0.03 * IN,
                                 right_x=(right_bound - 0.03 * IN) if right_bound is not None else None)
        if px:
            sec = {"surface_pt": px["surface_pt"], "extent_x_pt": px["extent_x_pt"],
                   "surface_method": f"pixels/{px['ends']}"}
        fills = []
    if not sec or len(sec["surface_pt"]) < 20:
        return None
    return {
        "page": page.number,
        "frame_pt": [frame.x0, frame.y0, frame.x1, frame.y1],
        "axis": asdict(ax),
        "axis_right": asdict(rax) if rax else None,
        "base_y_pt": float(base),
        "n_fills": len(fills),
        "fill_colors": sorted({col for _, col in fills}),
        **sec,
        "_fills": fills,  # (shapely geometry, rgb) in page points; not serialized
    }


def _overlap(a: pymupdf.Rect, b: pymupdf.Rect) -> tuple[float, float]:
    """How much of b's width and of b's height a covers."""
    w = max(0.0, min(a.x1, b.x1) - max(a.x0, b.x0)) / max(b.width, 1e-6)
    h = max(0.0, min(a.y1, b.y1) - max(a.y0, b.y0)) / max(b.height, 1e-6)
    return w, h


def _end_axis(page: pymupdf.Page, words: list, box: pymupdf.Rect, side: str) -> Axis | None:
    """The elevation axis at one end of a section someone has pointed out: its
    tick labels are read again in a strip round that end, digits only, at
    500 dpi. The page pass at 300 dpi reads two of four ticks on a section an
    inch and a half wide (Bulletin 1181-L), too few to fit."""
    from .labels import ocr_region

    # the box's ends are rough, and tick labels can stand inside them or out
    edge = box.x0 if side == "left" else box.x1
    # (1.2 in toward the drawing: the box of PP 454-J's C starts an inch
    # before its scale, over the next section's)
    strip = pymupdf.Rect(edge - (0.9 if side == "left" else 1.2) * IN, box.y0 - 0.5 * IN,
                         edge + (1.2 if side == "left" else 0.9) * IN, box.y1 + 0.5 * IN) & page.rect
    near = [w for w in words if strip.x0 <= (w[0] + w[2]) / 2 <= strip.x1 and strip.y0 <= (w[1] + w[3]) / 2 <= strip.y1]
    read = ocr_region(page, strip, dpi=500, whitelist="0123456789,-'’′SEALV")
    # a small section drawn at true scale has little height: three ticks span
    # 0.4 in on a 1:62,500 quad
    axes = find_axes(near + read, min_span=0.3 * IN)
    axes = [ax for ax in axes if ax.y_bottom > box.y0 and ax.y_top < box.y1]
    if not axes:
        # Tick labels set sideways, reading up or down the page beside an
        # upright section (PP 956: "12,000" printed up its scale). The strip
        # is read again turned each way.
        for turn in (90, 270):
            read = ocr_region(page, strip, dpi=500, whitelist="0123456789,-'’′SEALV", turn=turn)
            axes = [ax for ax in find_axes(read, min_span=0.3 * IN) if ax.y_bottom > box.y0 and ax.y_top < box.y1]
            if axes:
                break
    if not axes:
        return None
    # Two sections drawn end to end have their scales back to back in the gap
    # between them, and both are in the strip: the section's own is the one
    # toward its drawing. (PP 454-J: A took C's left scale for its right one
    # and C took A's, so each ran 0.5 in into the gap, over the other's
    # labels.) Readings of one scale (within 0.2 in) count as one: the one
    # with most ticks.
    cols: list[list[Axis]] = []
    for ax in sorted(axes, key=lambda a: (a.x0 + a.x1) / 2):
        if cols and (ax.x0 + ax.x1) / 2 - (cols[-1][-1].x0 + cols[-1][-1].x1) / 2 <= 0.2 * IN:
            cols[-1].append(ax)
        else:
            cols.append([ax])
    own = cols[-1] if side == "left" else cols[0]
    return max(own, key=lambda ax: (len(ax.values), -abs((ax.x0 + ax.x1) / 2 - edge)))


def find_sections(page: pymupdf.Page, words: list | None = None, drawings: list | None = None,
                  n_surface: int = 600) -> list[dict]:
    """Every cross section on a plate that its own words give away, with its
    frame and land surface: a letter pair with an axis, or two axes.

    The surface comes from vector fills when the section is drawn with them,
    otherwise from pixels (line-only vector sections and scans).
    """
    if words is None:
        words = page.get_text("words")
    labs = labels(words)
    axes = find_axes(words)
    sections = []
    for c in _candidates(labs, axes):
        u, p, ax, rax = c["u"], c["p"], c["ax"], c["rax"]
        top = min(l.y0 for l in (u, p) if l) - 0.5 * IN if (u or p) else ax.y_top - 0.8 * IN
        # Sections stacked closely: don't reach into the one above (its lowest
        # tick marks where it ends). UGS M-171 B took A's bottom unit for its sky.
        above = [o.y_bottom for o in axes if o is not ax and o.y_bottom < ax.y_top - 0.1 * IN
                 and abs(o.x0 - ax.x0) < 1.0 * IN]
        if above:
            top = max(top, max(above) + 0.1 * IN)
        right = rax.x0 if rax else p.x1 + 0.5 * IN
        sec = _read_section(page, words, drawings, ax, rax, ax.x1, right, rax.x0 if rax else None, top, n_surface)
        if sec is None:
            continue
        sections.append({"label": c["letter"], "label_source": c["source"],
                         "end_label_boxes": [[l.x0, l.y0, l.x1, l.y1] for l in (u, p) if l]} | sec)
    return sections


def add_located(page: pymupdf.Page, words: list, drawings: list | None, sections: list[dict],
                located: list[dict], n_surface: int = 600) -> list[dict]:
    """The plate's sections with those a vision model pointed out added.

    `located` are section drawings boxed on the plate ({"letter", "rect"};
    vtrace.section_frames). `sections` are what the plate's own words gave,
    after every fallback (a second OCR, the digits pass): they stand. That
    misses a section whose letters and ticks no OCR pass read (15 of 28 on the
    Death Valley maps: small sections, a faint print). A located drawing no
    section covers is read where it was pointed out: its ticks are OCR'd again
    at each end, and one axis is enough.

    Two corrections to `sections` on the way. Two axes with no letters between
    them can be the ends of two different sections (Bulletin 1181-L: A's left
    axis and B's): such a section goes, and the drawings are read instead. And
    a located letter settles a section with no letter, or with the same letter
    as another on the plate (PP 454-J: C read as a second A).
    """
    boxes = [(pymupdf.Rect(L["rect"]), L.get("letter")) for L in located]
    kept = []
    for s in sections:
        frame = pymupdf.Rect(s["frame_pt"])
        mine = max(boxes, key=lambda b: min(_overlap(frame, b[0])), default=None)
        if s["label_source"].startswith("axes") and mine and min(_overlap(frame, mine[0])) >= 0.5:
            # an axis nearer the end of another located drawing on the row than
            # the end of this one (the boxes are rough, a third of an inch)
            others = [o for o, _ in boxes if o is not mine[0] and _overlap(o, mine[0])[1] > 0.3]
            if any(abs(o.x0 - frame.x1) < abs(mine[0].x1 - frame.x1) or abs(o.x1 - frame.x0) < abs(mine[0].x0 - frame.x0)
                   for o in others):
                continue
        kept.append(s)
    sections = kept

    covered = set()
    wants = {}
    for s in sections:
        frame = pymupdf.Rect(s["frame_pt"])
        hit = [(i, letter) for i, (box, letter) in enumerate(boxes) if min(_overlap(frame, box)) >= 0.5]
        covered.update(i for i, _ in hit)
        wants[id(s)] = next((letter for _, letter in hit if letter), None)
    for s in sections:
        letter = wants[id(s)]
        twin = any(o is not s and o["label"] == s["label"] for o in sections)
        if letter and letter != s["label"] and (s["label"] == "?" or twin) and \
                not any(o is not s and o["label"] == letter for o in sections):
            s["label"], s["label_source"] = letter, s["label_source"] + "+located"

    for i, (box, letter) in enumerate(boxes):
        if i in covered:
            continue
        lax, rax = _end_axis(page, words, box, "left"), _end_axis(page, words, box, "right")
        scale_read = None
        if lax is None and rax is None:
            # no scale OCR reads as one: a vision model reads each end
            lax, rax = _vision_end_axes(page, box)
            if lax is None and rax is None:
                continue
            scale_read = "vision"
        if lax is not None and rax is not None:
            _pair_units(lax, rax)
        # not into a located drawing above this one
        above = [o.y1 for o, _ in boxes if o is not box and o.y1 <= box.y0 + 0.1 * IN and _overlap(o, box)[0] > 0.2]
        top = max([box.y0 - 0.6 * IN] + [y + 0.05 * IN for y in above])
        if lax is not None:
            sec = _read_section(page, words, drawings, lax, rax, lax.x1, rax.x0 if rax else box.x1 + 0.1 * IN,
                                rax.x0 if rax else None, top, n_surface)
        else:   # an axis at the right end only: it gives the elevations
            sec = _read_section(page, words, drawings, rax, None, box.x0 - 0.1 * IN, rax.x0, rax.x0, top, n_surface)
        if sec is None:
            continue
        # a letter another section on the plate already has is a misread: two
        # records of one letter would overwrite each other
        if letter and any(o["label"] == letter for o in sections):
            letter = None
        # a pair-lettered drawing's second letter, where its line ends (vtrace.pair_boxes)
        to = {"line_to": located[i]["to"]} if letter and located[i].get("to") else {}
        how = {"scale_read": scale_read} if scale_read else {}
        sections.append({"label": letter or "?", "label_source": "located", "end_label_boxes": []} | sec | to | how)
    return sections


SCALE_STRIP_IN = (1.2, 1.0)   # a strip round each end of a boxed drawing: outward, inward (the box is rough)
SCALE_FIT_IN = 0.04           # ticks this far off one straight line of value against height are no scale


def _vision_end_axes(page: pymupdf.Page, box: pymupdf.Rect, dpi: int = 200) -> tuple:
    """The elevation axes at the two ends of a boxed drawing, read by a
    vision model (`vision.section_scale`) where OCR reads none (`_end_axis`):
    a strip round each end at full size, its tick values, their heights and
    the unit. A reading counts as an axis only with two ticks or more, their
    values falling down the page, on one straight line within 0.04 in. The
    section it gives is placed and checked against the ground like any
    other. (None, None) without a backend or with no scale read."""
    from . import vision
    from .raster import render

    if not vision.available():
        return None, None
    out = []
    for side in ("left", "right"):
        edge = box.x0 if side == "left" else box.x1
        a, b = SCALE_STRIP_IN if side == "left" else SCALE_STRIP_IN[::-1]
        strip = pymupdf.Rect(edge - a * IN, box.y0 - 0.5 * IN, edge + b * IN, box.y1 + 0.5 * IN) & page.rect
        if strip.is_empty:
            out.append(None)
            continue
        d = min(dpi, int(vision.MAX_SIDE * 72.0 / max(strip.height, strip.width)))
        k = d / 72.0
        got = vision.section_scale(render(page, d, clip=strip)) or []
        best = None
        for g in got:
            ticks = sorted({(round(v, 3), y) for v, y in g["ticks"]}, key=lambda t: t[1])
            if len(ticks) < 2:
                continue
            vals = np.array([v for v, _ in ticks])
            ys = np.array([strip.y0 + y / k for _, y in ticks])
            if np.any(np.diff(vals) >= 0) or np.ptp(ys) < 0.2 * IN:
                continue        # values must fall down the page
            bb, aa = np.polyfit(ys, vals, 1)
            if len(ticks) > 2 and np.max(np.abs((vals - aa) / bb - ys)) > SCALE_FIT_IN * IN:
                continue        # off a straight line: not one scale
            x = strip.x0 + g["x"] / k
            ax = Axis(x, x, float(ys.min()), float(ys.max()), float(aa), float(bb), g["unit"],
                      vals.tolist(), float(np.max(np.abs(aa + bb * ys - vals))))
            if best is None or len(ticks) > len(best.values):
                best = ax
        out.append(best)
    lax, rax = out
    if lax is not None and rax is not None and not _same_scale(lax, rax) and \
            abs(rax.ft_per_pt / lax.ft_per_pt - 1) > 0.02:
        rax = None      # two different scales: the left one gives the heights
    return lax, rax


def trim_section(sec: dict, left: float, right: float) -> dict | None:
    """The part of a section between two places along its row, or None if
    too little of its surface is there: its surface, extent and frame cut
    to them and its fills clipped. For a frame that holds more than the
    drawing (two drawings side by side, or one that runs on past the end of
    its line on this map: check._own_letters). The left scale still gives
    the heights; a right scale cut away is no longer the section's."""
    from shapely.geometry import box

    surf = [q for q in sec["surface_pt"] if left <= q[0] <= right]
    if len(surf) < 20:
        return None
    out = dict(sec)
    out["surface_pt"] = surf
    out["extent_x_pt"] = [float(surf[0][0]), float(surf[-1][0])]
    f = sec["frame_pt"]
    out["frame_pt"] = [max(f[0], left), f[1], min(f[2], right), f[3]]
    if right < sec["extent_x_pt"][1] - 0.1 * IN:
        out["axis_right"] = None
    if sec.get("_fills"):
        cut = box(left, f[1] - 100 * IN, right, f[3] + 100 * IN)
        fills = [(g.intersection(cut), col) for g, col in sec["_fills"]]
        out["_fills"] = [(g, col) for g, col in fills if not g.is_empty and g.area > 0.5]
        out["n_fills"] = len(out["_fills"])
        out["fill_colors"] = sorted({col for _, col in out["_fills"]})
    return out


def axis_from_dict(d: dict) -> Axis:
    return Axis(**d)
