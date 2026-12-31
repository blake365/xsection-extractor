"""Graphic scales: a bar with a row of numbers over it and a unit after them
("1000  0  1000  2000 FEET"), read from the page's words.

A sheet of detail maps and sections often gives each a bar and prints no
ratio: WSP 1695's sections are drawn at 1:12,000 under maps at 1:31,680, and
the only thing that says so is the bar beside them."""

from __future__ import annotations

import re

import pymupdf

IN = 72.0
UNIT_FT = {"feet": 1.0, "foot": 1.0, "ft": 1.0, "mile": 5280.0, "miles": 5280.0,
           "kilometer": 3280.84, "kilometers": 3280.84, "kilometre": 3280.84, "kilometres": 3280.84, "km": 3280.84,
           "meters": 3.28084, "metres": 3.28084}
NUMBER_RE = re.compile(r"^\d{1,3}(?:[ ,.]\d{3})+$|^\d{1,6}(?:\.\d+)?$")
ROW_IN = 0.08           # numbers of one bar stand this near one height
REACH_IN = 14.0         # how far left of its unit a bar runs
OFF_IN = 0.035          # a number stands this near its tick, or
OFF_SHARE = 0.02        # this share of its distance from zero


def _number(text: str) -> float | None:
    t = text.strip("'\"′|_-—.,:;()")
    if t in ("O", "o", "Q", "D"):
        return 0.0
    if not NUMBER_RE.match(t):
        return None
    return float(re.sub(r"[ ,]", "", t)) if not re.match(r"^\d{1,3}\.\d{3}$", t) else float(t.replace(".", ""))


def scale_bars(words: list) -> list[dict]:
    """Every graphic scale among a page's words: `scale` (its ratio on the
    page), `box`, `numbers` (how many stand at their places, zero with them)
    and `unit`. Three numbers at least must agree, zero one of them, and the
    one before the unit."""
    out = []
    nums = [((w[0] + w[2]) / 2, (w[1] + w[3]) / 2, v, w) for w in words if (v := _number(w[4])) is not None]
    for u in words:
        unit = u[4].strip(".,:;()").lower()
        if unit not in UNIT_FT:
            continue
        yc = (u[1] + u[3]) / 2
        row = sorted((n for n in nums if abs(n[1] - yc) <= ROW_IN * IN and u[0] - REACH_IN * IN <= n[0] < u[0]), key=lambda n: n[0])
        if len(row) < 3 or not 0 <= u[0] - row[-1][3][2] <= 0.6 * IN or not row[-1][2]:
            continue
        last, best = row[-1], []
        for other in row[:-1]:
            # two numbers right of zero, or zero and one, or one each side of it: where zero stands
            for v in {other[2], -other[2]}:
                if v >= last[2] or other[0] == last[0]:     # two readings of one place say nothing
                    continue
                per = (last[2] - v) / (last[0] - other[0])      # units a point
                zero = last[0] - last[2] / per
                fits = [n for n in row if abs(zero + (n[2] if n[0] >= zero else -n[2]) / per - n[0])
                        <= max(OFF_IN * IN, OFF_SHARE * abs(last[0] - n[0]))]
                if len(fits) > len(best):
                    best, k = fits, per
        if len(best) >= 3:
            boxes = [n[3] for n in best] + [u]
            out.append({"scale": k * UNIT_FT[unit] * 12.0 * IN, "numbers": len(best), "unit": unit,
                        "box": [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]})
    return out


MOST_OFF_IN = 8.0       # a drawing's bar is this near it
LEAST_WIDE_IN = 0.7     # and this wide: numbers in a sentence stand closer
LEAST_SCALE = 1000
ROUND_OFF = 0.015
FEET_AN_INCH = (100, 200, 250, 300, 400, 500, 600, 800, 1000, 1500, 2000, 2500, 3000, 4000, 5000)


def round_scale(scale: float, others: tuple = ()) -> int:
    """A measured scale as the round one it is within 1.5% of (so many feet
    to the inch, or one of `others`), else to three figures."""
    near = min([12 * f for f in FEET_AN_INCH] + list(others), key=lambda v: abs(scale / v - 1))
    return int(near) if abs(scale / near - 1) <= ROUND_OFF else int(float(f"{scale:.3g}"))


def page_bars(page: pymupdf.Page, words: list, ocr: bool) -> list[dict]:
    """The graphic scales of a page. On a scan, the row before a unit with a
    number in front of it and no bar made of them is read again close up."""
    from .labels import ocr_region

    bars = scale_bars(words)
    if not ocr:
        return bars
    for u in words:
        if u[4].strip(".,:;()").lower() not in UNIT_FT or not u[4].strip("(")[:1].isupper():      # not a word in a sentence
            continue
        yc = (u[1] + u[3]) / 2
        if any(b["box"][1] - 2 <= yc <= b["box"][3] + 2 and abs(b["box"][2] - u[2]) < 2 for b in bars):
            continue
        if not any(_number(w[4]) and abs((w[1] + w[3]) / 2 - yc) <= ROW_IN * IN and -0.1 * IN <= u[0] - w[2] <= 4 * IN for w in words):
            continue
        row = pymupdf.Rect(u[0] - 6 * IN, yc - 0.13 * IN, u[2] + 0.1 * IN, yc + 0.13 * IN)
        for psm in (11, 6):
            got = scale_bars([w for w in ocr_region(page, row, dpi=400, psm=psm) if w[4].strip(".,:;()").lower() not in UNIT_FT] + [u])
            if got:
                bars.append(got[0])
                break
    return bars


def for_drawing(bars: list, frame, map_scale: int, others: tuple = ()) -> list[int]:
    """The scales a drawing may be at by the bars near it, the nearest first:
    those larger than its map's (a smaller one is an index map's)."""
    near = []
    for b in bars:
        x0, y0, x1, y1 = b["box"]
        if x1 - x0 < LEAST_WIDE_IN * IN or not LEAST_SCALE <= b["scale"] < 0.95 * map_scale:
            continue
        off = max(frame[1] - y1, y0 - frame[3], frame[0] - x1, x0 - frame[2], 0) / IN
        if off <= MOST_OFF_IN:
            near.append((off, round_scale(b["scale"], others)))
    return list(dict.fromkeys(v for _, v in sorted(near)))
