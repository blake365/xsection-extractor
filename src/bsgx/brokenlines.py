"""Broken lines closed on a line drawing, so that they divide it.

An approximate contact is printed dashed and a concealed or hypothetical one
dotted, and `regions.region_labels` finds its regions between unbroken lines:
OF-59-90 A, whose contacts below the surface are all dotted, came out as one
region with nine units' labels in it. Here dashes that follow one another are
joined end to end, dots likewise, and the ends of such a row are carried on to
what it stops at. The joins are drawn on the picture in ink, and the regions
are then found as on any other line drawing.

A row of dashes is not always a contact. Two kinds are left alone: rows
straight up the page (where another section crosses, a bend, a drill hole),
and rows with others alongside on both sides over half their length on the
whole drawing, which are its pattern (foliation, shale: OF-93-709 A). Others
come through (dip marks, sparse foliation), so `check` closes a drawing's
lines only where its labels show it undivided, and keeps the result only
where they are better divided by it. VECTORIZING.md has the scores.
"""

import cv2
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

DARK = 20.0             # ink is this much darker than what is round it (Lab L, black-hat), as regions.DRAWN_DARK
INK_IN = 0.03           # ... in marks up to twice this wide
DASH_IN = (0.03, 0.40)  # a dash is between these long
DASH_WIDE_IN = 0.05     # ... and no wider than this
DASH_SLIM = 2.2         # ... and this many times as long as it is wide
DOT_IN = 0.035          # a dot is no larger than this
GAP_IN = 0.16           # the most between two dashes of one row, or its end and what it stops at
GAP_DASH = 1.6          # ... and no more than this many times the longer of the two dashes
DOT_GAP_IN = 0.09       # the most between two dots of one row
TURN = 35.0             # degrees a row can turn from one dash or dot to the next
WIDTHS = 1.8            # two dashes of one row are no further from each other in width than this
MIN_DASHES = 3          # dashes in a row; two will do where both its ends stop at something
MIN_DOTS = 6
BESIDE_IN = 0.32        # rows this near on both sides of a row ...
PATTERN = 0.5           # ... along this share of all the rows' length: a pattern
UPRIGHT = 1.5           # degrees from straight up the page
UPRIGHT_IN = 0.3        # ... in a row at least this long


def close(img: np.ndarray, body: np.ndarray, text: np.ndarray, dpi: int) -> tuple[np.ndarray, int]:
    """The picture with its broken lines closed, and how many rows were."""
    ink = _ink(img, body, text, dpi)
    dashes, dots, lines = _marks(ink, dpi)
    rows = _dash_rows(dashes, dpi) + _dot_rows(dots, dpi)
    rows = [r for r in rows if not _upright(r["pts"], dpi)]
    if not rows or _beside(rows, dpi) > PATTERN:
        return img, 0
    drawn = np.zeros(ink.shape, np.uint8)
    for r in rows:
        cv2.polylines(drawn, [np.round(r["pts"]).astype(np.int32)], False, 1, 3)
    out = img.copy()
    closed = 0
    for r in rows:
        own = np.zeros_like(drawn)
        cv2.polylines(own, [np.round(r["pts"]).astype(np.int32)], False, 1, 5)
        stop = lines | ((drawn > 0) & (own == 0)) | ~body
        ends = [(p, q) for p, d in ((r["pts"][0], r["out"][0]), (r["pts"][-1], r["out"][1]))
                if (q := _reach(p, d, stop, int(GAP_IN * dpi))) is not None]
        if r["short"] and len(ends) < 2:
            continue
        closed += 1
        cv2.polylines(out, [np.round(r["pts"]).astype(np.int32)], False, (20, 20, 20), 3)
        for p, q in ends:
            cv2.line(out, np.round(p).astype(int).tolist(), np.round(q).astype(int).tolist(), (20, 20, 20), 3)
    return (out, closed) if closed else (img, 0)


def _ink(img: np.ndarray, body: np.ndarray, text: np.ndarray, dpi: int) -> np.ndarray:
    k = 2 * int(round(INK_IN * dpi)) + 1
    light = cv2.cvtColor(img, cv2.COLOR_RGB2LAB)[..., 0]
    dark = cv2.morphologyEx(light, cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    return (dark > DARK) & ~text & ndimage.binary_dilation(body, iterations=2)


def _marks(ink: np.ndarray, dpi: int) -> tuple[list[dict], np.ndarray, np.ndarray]:
    """The drawing's marks: dashes (both ends, the direction out of each,
    length and width), dots (centers) and the lines, as a mask."""
    n, lab, stats, centres = cv2.connectedComponentsWithStats(ink.astype(np.uint8), connectivity=8)
    dashes, dots, line = [], [], np.zeros(n, dtype=bool)
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if max(w, h) <= DOT_IN * dpi:
            if area >= 3:
                dots.append(centres[i])
            continue
        across = float(np.hypot(w, h))
        if across > DASH_IN[1] * dpi * 1.1:
            line[i] = True
            continue
        if across < DASH_IN[0] * dpi:
            continue
        ys, xs = np.nonzero(lab[y:y + h, x:x + w] == i)
        pts = np.stack([xs + x, ys + y], axis=1).astype(float)
        mid = pts.mean(axis=0)
        along = np.linalg.svd(pts - mid, full_matrices=False)[2][0]
        t = (pts - mid) @ along
        length = float(t.max() - t.min() + 1)
        wide = area / length
        if wide > DASH_WIDE_IN * dpi or length < DASH_SLIM * wide:
            line[i] = True          # a triangle on a thrust, an arrow's head
            continue
        near = 2 * min(0.4 * length, 0.06 * dpi)
        ends, outs = [], []
        for tip, back, away in ((t <= t.min() + 1, t <= t.min() + near, -along), (t >= t.max() - 1, t >= t.max() - near, along)):
            end = pts[tip].mean(axis=0)
            d = end - pts[back].mean(axis=0)
            ends.append(end)
            outs.append(d / np.linalg.norm(d) if np.linalg.norm(d) > 1 else away)
        dashes.append({"ends": ends, "out": outs, "length": length, "wide": wide})
    return dashes, np.array(dots, dtype=float).reshape(-1, 2), line[lab]


def _dash_rows(dashes: list[dict], dpi: int) -> list[dict]:
    """Rows of dashes: an end is joined to the end of another dash that lies
    ahead of it and points back at it, where each is the other's best."""
    if len(dashes) < 2:
        return []
    ends = np.array([e for d in dashes for e in d["ends"]])          # dash i's ends are 2i and 2i + 1
    outs = np.array([o for d in dashes for o in d["out"]])
    length = np.repeat([d["length"] for d in dashes], 2)
    wide = np.repeat([d["wide"] for d in dashes], 2)
    tree = cKDTree(ends)
    straight = np.cos(np.radians(TURN))
    best: dict[int, int] = {}
    for i in range(len(ends)):
        found = None
        for j in tree.query_ball_point(ends[i], GAP_IN * dpi):
            if j // 2 == i // 2 or max(wide[i], wide[j]) > WIDTHS * min(wide[i], wide[j]):
                continue
            gap = ends[j] - ends[i]
            g = float(np.linalg.norm(gap))
            if g > max(GAP_DASH * max(length[i], length[j]), 0.05 * dpi):
                continue
            a, b = (outs[i] @ gap / g, -(outs[j] @ gap) / g) if g >= 3 else (-(outs[i] @ outs[j]),) * 2
            if min(a, b) < straight:
                continue
            cost = g * (1 + 2 * (2 - a - b))
            if found is None or cost < found[0]:
                found = (cost, j)
        if found:
            best[i] = found[1]
    joined = {i: j for i, j in best.items() if best.get(j) == i}
    rows, seen = [], set()
    for s in range(len(dashes)):
        if s in seen:
            continue
        end, steps = 2 * s, 0
        while end in joined and steps < len(dashes):       # back to where the row starts
            end, steps = joined[end] ^ 1, steps + 1
        row = []
        while True:
            row.append(end)
            seen.add(end // 2)
            ahead = joined.get(end ^ 1)
            if ahead is None or ahead // 2 in seen:
                break
            end = ahead
        if len(row) >= 2:
            rows.append({"pts": np.array([ends[e] for a in row for e in (a, a ^ 1)]),
                         "out": (outs[row[0]], outs[row[-1] ^ 1]), "short": len(row) < MIN_DASHES})
    return rows


def _dot_rows(dots: np.ndarray, dpi: int) -> list[dict]:
    """Rows of dots: each dot between two others about as far from it, in
    line with it."""
    if len(dots) < MIN_DOTS:
        return []
    tree = cKDTree(dots)
    straight = np.cos(np.radians(TURN))
    pair: dict[int, tuple] = {}
    for i in range(len(dots)):
        near = [j for j in tree.query_ball_point(dots[i], DOT_GAP_IN * dpi) if j != i]
        found = None
        for k, a in enumerate(near):
            for b in near[k + 1:]:
                u, v = dots[a] - dots[i], dots[b] - dots[i]
                lu, lv = float(np.linalg.norm(u)), float(np.linalg.norm(v))
                if min(lu, lv) < 3 or max(lu, lv) > 1.6 * min(lu, lv) or u @ v > -lu * lv * straight:
                    continue
                if found is None or lu + lv < found[0]:
                    found = (lu + lv, a, b)
        if found:
            pair[i] = found[1:]
    beside: dict[int, set] = {}
    for i, two in pair.items():
        for j in two:
            if i in pair.get(j, (i,)):          # a row's last dot has no pair of its own
                beside.setdefault(i, set()).add(j)
                beside.setdefault(j, set()).add(i)
    rows, seen = [], set()
    for i in sorted(beside, key=lambda i: (len(beside[i]), i)):
        if i in seen:
            continue
        row = [i]
        seen.add(i)
        while ahead := sorted(j for j in beside[row[-1]] if j not in seen):
            row.append(ahead[0])
            seen.add(ahead[0])
        if len(row) >= MIN_DOTS:
            pts = dots[row]
            back, on = pts[0] - pts[2], pts[-1] - pts[-3]
            rows.append({"pts": pts, "out": (back / np.linalg.norm(back), on / np.linalg.norm(on)), "short": False})
    return rows


def _upright(pts: np.ndarray, dpi: int) -> bool:
    d = pts[-1] - pts[0]
    length = float(np.linalg.norm(d))
    if length <= UPRIGHT_IN * dpi or abs(d[0]) >= np.sin(np.radians(UPRIGHT)) * length:
        return False
    return bool(np.abs(pts[:, 0] - (pts[0, 0] + d[0] * (pts[:, 1] - pts[0, 1]) / d[1])).max() < 3)


def _beside(rows: list[dict], dpi: int) -> float:
    """The share of the rows' length with other rows alongside on both sides."""
    at, across, of = [], [], []
    for k, r in enumerate(rows):
        for a, b in zip(r["pts"][:-1], r["pts"][1:]):
            step = float(np.linalg.norm(b - a))
            m = max(1, int(step / 8))
            u = (b - a) / max(1e-6, step)
            for t in (np.arange(m) + 0.5) / m:
                at.append(a + (b - a) * t)
                across.append((-u[1], u[0]))
                of.append(k)
    at, across, of = np.array(at), np.array(across), np.array(of)
    both = np.zeros(len(at), dtype=bool)
    for i, near in enumerate(cKDTree(at).query_ball_point(at, BESIDE_IN * dpi)):
        near = np.array(near)
        near = near[of[near] != of[i]]
        if len(near) == 0:
            continue
        n = across[i]
        side = (at[near] - at[i]) @ n
        level = np.abs((at[near] - at[i]) @ np.array([n[1], -n[0]])) < 10
        side = side[level & (np.abs(across[near] @ n) > 0.9)]
        both[i] = (side > 4).any() and (side < -4).any()
    return float(both.mean())


def _reach(p: np.ndarray, d: np.ndarray, stop: np.ndarray, far: int) -> np.ndarray | None:
    """Where a row's end, carried on the way it points (or a little to either
    side), meets something: a line, another row, the edge of the body."""
    h, w = stop.shape
    best = None
    for turn in (0, -12, 12, -24, 24):
        c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
        way = np.array([c * d[0] - s * d[1], s * d[0] + c * d[1]])
        for t in range(1, far):
            x, y = np.round(p + way * t).astype(int)
            if not (0 <= x < w and 0 <= y < h):
                break
            if stop[y, x]:
                cost = t + abs(turn) * 0.4
                if best is None or cost < best[0]:
                    best = (cost, p + way * (t + 1))
                break
    return None if best is None else best[1]
