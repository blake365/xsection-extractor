"""A release's born-digital sections against the colors printed on them: on how much of each one's rock the color of another of
its units is printed. For a change to how a plate's fills are read (`ink.py`): a shape hidden under another and taken for rock
shows here and in no grade (2026-12-31). A unit filled in two colors is no fault. Seconds for a whole release.

    uv run python tools/printed_colors.py [RELEASE_DIR] [--least 0.01] [--pairs]

Drill logs printed over the rock are left out of the bodies, and count here as another color (96385 A)."""
import argparse
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

Image.MAX_IMAGE_PIXELS = None
IS, NOT = 6, 14         # of 255: a pixel this near a color is of it, and this far from one is not
MOST = 60_000           # pixels looked at in a section


def one(path: Path, pairs: bool = False) -> tuple | None:
    """(section, bodies, the share of its rock printed in another unit's color, which for which)"""
    r = json.loads(path.read_text())
    if r["Provenance"].get("ExtractionMethod") != "vector fills":
        return None
    printed = np.asarray(Image.open(path.parents[1] / r["Image"]["file"]).convert("RGB")).astype(int)
    h, w = printed.shape[:2]
    e = r["Image"]["extent"]
    at = lambda ring: [((x - e["xMin"]) / (e["xMax"] - e["xMin"]) * w, (e["yMax"] - z) / (e["yMax"] - e["yMin"]) * h) for x, z in ring]
    which, colors, units = Image.new("I", (w, h), 0), [(0, 0, 0)], [None]
    draw = ImageDraw.Draw(which)
    for p in r["MapUnitPolys"]:
        if not p.get("FillRGB"):
            continue
        colors.append(tuple(int(v) for v in p["FillRGB"].split(",")))
        units.append(p["MapUnit"])
        parts = p["geometry"]["coordinates"] if "geometry" in p else p["coordinates"]
        for outer, *holes in ([parts] if isinstance(parts[0][0][0], (int, float)) else parts):
            draw.polygon(at(outer), fill=len(colors) - 1)
            for hole in holes:
                draw.polygon(at(hole), fill=0)
    which, colors = np.asarray(which), np.array(colors)
    inside = which > 0
    for by in ((2, 0), (-2, 0), (0, 2), (0, -2)):       # two pixels from any edge
        inside &= np.roll(which, by, (0, 1)) == which
    y, x = np.nonzero(inside)
    if len(y) > MOST:
        take = np.random.default_rng(1).choice(len(y), MOST, replace=False)
        y, x = y[take], x[take]
    if not len(y):
        return r["SectionUID"], len(r["MapUnitPolys"]), 0.0, []
    seen, own, body = printed[y, x], colors[which[y, x]], which[y, x]
    other = np.full(len(y), -1)
    for c in np.unique(colors[1:], axis=0):
        of = np.nonzero((colors == c).all(axis=1))[0]       # the bodies of that color, which can be of several units
        theirs = np.isin(body, [k for k in range(1, len(units)) if units[k] in {units[i] for i in of}])
        other[(np.abs(seen - c).max(axis=1) <= IS) & (np.abs(seen - own).max(axis=1) > NOT) & ~theirs] = of[-1]
    wrong = other >= 0
    told = Counter((units[a], units[b]) for a, b in zip(body[wrong], other[wrong])).most_common(4) if pairs else []
    return r["SectionUID"], len(r["MapUnitPolys"]), float(wrong.mean()), [(a, b, round(n / len(y), 3)) for (a, b), n in told]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("release", nargs="?", type=Path, default=Path.home() / "bsg-cross/release")
    ap.add_argument("--least", type=float, default=0.01, help="list the sections with this share or more")
    ap.add_argument("--pairs", action="store_true", help="say which unit's color is printed where which was read")
    a = ap.parse_args()
    with ProcessPoolExecutor(6) as pool:
        got = [g for g in pool.map(partial(one, pairs=a.pairs), sorted(a.release.glob("ngmdb-*/sections/*.json")), chunksize=10) if g]
    for uid, bodies, share, pairs in sorted(got, key=lambda g: -g[2]):
        if share >= a.least:
            print(f"{uid:24s} {bodies:4d} bodies  {share:6.1%}", "; ".join(f"read {p}, printed {q} {n:.1%}" for p, q, n in pairs))
    print(f"{len(got)} born-digital sections; over 1%: {sum(g[2] > 0.01 for g in got)}, over 5%: {sum(g[2] > 0.05 for g in got)}")


if __name__ == "__main__":
    main()
