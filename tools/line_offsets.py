"""Where do the along-line offsets come from? (PLAN.md, 2026-12-08)

    uv run python tools/line_offsets.py            # all three tests
    uv run python tools/line_offsets.py shift      # one shift per map, left-one-out
    uv run python tools/line_offsets.py length     # offset against the line's length mismatch
    uv run python tools/line_offsets.py bias       # verdicts if the offset were chosen on shape alone

Reads the records under ~/bsg-cross/out and the profiles stored in them. It
asks 3DEP nothing and changes nothing.

`shift`: a section's check finds the offset s (meters along its line, toward
the line's end) at which its drawn surface fits the ground best: the
drawing's point at t + s/L lies on the ground at t, so the line belongs s
meters back along its own direction u. If the whole map were misplaced by T
(east, north), every section on it would show s = -T.u. T is fitted from all
but one section and the one left out is predicted. Offsets here are found
with the constant height difference taken out, so a section sitting high or
low can't trade height for distance on a slope; a section is used if that
offset is short of the end of the search, r is 0.85 or more, the misfit
rises 5% within 300 m either side, and the line isn't a reviewer's.

`length`: for sections over the pass limit, the offset beside how much
longer or shorter the line is than the drawing laid on it.

`bias`: `check.verdict` on every section with the offset chosen on shape
alone, against the verdict as it is.
"""
import glob
import json
import math
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bsgx import check  # noqa: E402
from bsgx.config import HOME  # noqa: E402

OUT = str(HOME / "out")
SEARCH = check.OFFSET_SEARCH_M


def curve(t, sec, dem, L, unbiased):
    """Misfit against shift, as check.compare does it; with `unbiased` the
    mean difference is taken out first."""
    ok = ~np.isnan(dem) & ~np.isnan(sec)
    shifts = np.arange(-SEARCH, SEARCH + 1, 10.0)
    errs = np.full(len(shifts), np.nan)
    for i, s in enumerate(shifts):
        sh = np.interp(t + s / L, t, sec, left=np.nan, right=np.nan)
        m = ok & ~np.isnan(sh)
        if m.sum() < 0.8 * len(t):
            continue
        d = sh[m] - dem[m]
        if unbiased:
            d = d - d.mean()
        errs[i] = math.sqrt(np.mean(d**2))
    return shifts, errs


def best(shifts, errs):
    i = int(np.nanargmin(errs))
    lo = hi = i
    lim = errs[i] * 1.05
    while lo > 0 and errs[lo - 1] <= lim:
        lo -= 1
    while hi < len(errs) - 1 and errs[hi + 1] <= lim:
        hi += 1
    return float(shifts[i]), float(errs[i]), float((shifts[hi] - shifts[lo]) / 2 + 5)


def load():
    rows = []
    for f in sorted(glob.glob(f"{OUT}/*/*/*.json")):
        d = json.load(open(f))
        qa, tr, prof = d.get("qa"), d.get("trace"), d.get("profile")
        if not qa or not tr or not prof or "best_offset_m" not in qa:
            continue
        ll = np.array(tr["lonlat_nad83"], dtype=float)
        lat0 = math.radians(ll[:, 1].mean())
        e = (ll[:, 0] - ll[0, 0]) * 111320.0 * math.cos(lat0)
        n = (ll[:, 1] - ll[0, 1]) * 110540.0
        end = np.array([e[-1], n[-1]])
        chord = float(np.hypot(*end))
        path = float(np.hypot(np.diff(e), np.diff(n)).sum())
        t, sec, dem, L = profile(d)
        s_raw, _, _ = best(*curve(t, sec, dem, L, False))
        s_unb, e_unb, w_unb = best(*curve(t, sec, dem, L, True))
        face = d.get("map_face") or {}
        rows.append(dict(
            key=(d["ngmdb_id"], d["sheet_sha256"][:8], tr.get("plate"), face.get("method")),
            series=d["map"]["series"], scale=(d["qa"].get("limits_scale") or d["map"]["scale"]), label=d["label"],
            status=qa["status"], method=tr["method"], u=end / chord, bent=path / chord,
            az=math.degrees(math.atan2(end[0], end[1])) % 360,
            mid=(float(ll[:, 0].mean()), float(ll[:, 1].mean())),
            s_rec=qa["best_offset_m"], s_raw=s_raw, s=s_unb, width=w_unb, L=L,
            r=qa["corr_at_best_offset"], relief=qa["dem_relief_ft"],
            stretch=(d.get("scales") or {}).get("section_length_vs_trace"),
            face=face.get("method"),
        ))
    return rows


def usable(r):
    return (abs(r["s"]) < SEARCH - 15 and r["r"] >= 0.85 and "reviewer" not in r["method"]
            and r["width"] <= 300)


def fit(rs):
    U = np.array([r["u"] for r in rs])
    y = -np.array([r["s"] for r in rs])
    w = 1.0 / np.maximum([r["width"] for r in rs], 20.0)
    T, *_ = np.linalg.lstsq(U * w[:, None], y * w, rcond=None)
    sv = np.linalg.svd(U * w[:, None], compute_uv=False)
    return T, float(sv[-1] / sv[0])

def shift(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[r["key"]].append(r)
    print(f"{len(rows)} placed sections on {len(groups)} map faces\n")

    # how often the record's offset is the height trading for distance
    moved = [r for r in rows if abs(r["s_rec"] - r["s"]) >= 50 and abs(r["s_rec"]) < SEARCH - 15]
    print(f"Offset recomputed with the constant height difference taken out: "
          f"{len(moved)} of {len(rows)} move by 50 m or more\n")

    pooled0 = pooled1 = 0.0
    npred = 0
    summary = []
    for key, rs in sorted(groups.items(), key=lambda kv: kv[1][0]["series"]):
        good = [r for r in rs if usable(r)]
        scale = rs[0]["scale"]
        lim = check.PASS_MAX_OFFSET_MM / 1000.0 * scale
        head = f"{rs[0]['series']}  (1:{scale:,}, face by {rs[0]['face']}; pass limit ±{lim:.0f} m)"
        if len(good) < 3:
            continue
        T, cond = fit(good)
        print(head)
        print(f"  shift fitted from all {len(good)}: {T[0]:+.0f} m east, {T[1]:+.0f} m north "
              f"= {np.hypot(*T):.0f} m, {np.hypot(*T) / scale * 1000:.1f} mm on the map; "
              f"directions span (cond) {cond:.2f}")
        res0, res1 = [], []
        for r in rs:
            tag = ""
            if usable(r):
                others = [o for o in good if o is not r]
                To, c = fit(others)
                pred = float(-To @ r["u"])
                if c < 0.15:
                    tag = f"   left out: others too nearly parallel (cond {c:.2f})"
                else:
                    resid = r["s"] - pred
                    res0.append(r["s"]); res1.append(resid)
                    tag = f"   left out: predicted {pred:+5.0f}, leaves {resid:+5.0f}"
            else:
                tag = "   not used (" + ("reviewer's line" if "reviewer" in r["method"] else
                                         "at the end of the search" if abs(r["s"]) >= SEARCH - 15 else
                                         f"r {r['r']:.2f}" if r["r"] < 0.85 else f"flat: ±{r['width']:.0f} m") + ")"
            print(f"    {r['label']:>3} {r['status'][3:]:7} az {r['az']:3.0f}°  s {r['s']:+5.0f} ±{r['width']:3.0f}"
                  f" (record {r['s_rec']:+5.0f})  r {r['r']:.3f}  len×{(r['stretch'] or 0):.3f}{tag}")
        if res0:
            a, b = np.array(res0), np.array(res1)
            rms0, rms1 = math.sqrt(np.mean(a**2)), math.sqrt(np.mean(b**2))
            in0, in1 = int((np.abs(a) <= lim).sum()), int((np.abs(b) <= lim).sum())
            print(f"  left-one-out, {len(a)} predictions: rms offset {rms0:.0f} m as placed, {rms1:.0f} m after; "
                  f"within the pass limit {in0} then {in1}")
            pooled0 += float((a**2).sum()); pooled1 += float((b**2).sum()); npred += len(a)
            summary.append((rs[0]["series"], scale, len(a), rms0, rms1, in0, in1, float(np.hypot(*T)), rs[0]["face"]))
        print()

    print("Summary (maps with three or more usable sections)")
    print(f"{'map':40} {'scale':>8} {'n':>2} {'rms as placed':>13} {'after':>6} {'in limit':>9} {'shift m':>8}  face")
    for s in sorted(summary, key=lambda x: x[4] / max(x[3], 1)):
        print(f"{s[0][:40]:40} {s[1]:>8,} {s[2]:>2} {s[3]:>13.0f} {s[4]:>6.0f} {s[5]:>4}→{s[6]:<4} {s[7]:>8.0f}  {s[8]}")
    if npred:
        print(f"\nAll {npred} left-out predictions: rms {math.sqrt(pooled0 / npred):.0f} m as placed, "
              f"{math.sqrt(pooled1 / npred):.0f} m after one shift per map")


def profile(d):
    prof, tr = d["profile"], d["trace"]
    sec = np.array([np.nan if v is None else v for v in prof["section_ft"]], dtype=float)
    dem = np.array([np.nan if v is None else v for v in prof["dem_ft"]], dtype=float)
    return np.linspace(0.0, 1.0, len(sec)), sec, dem, float(tr.get("length_m") or prof["distance_m"][-1])


def length(rows):
    print("Offset against the length mismatch, sections over the pass limit (folio strips are their own line)")
    n_all = n_match = 0
    for r in rows:
        if r["stretch"] is None or abs(r["stretch"] - 1) < 1e-4 or "reviewer" in r["method"]:
            continue
        if abs(r["s"]) >= SEARCH - 15 or r["r"] < 0.85:
            continue
        lim = check.PASS_MAX_OFFSET_MM / 1000.0 * r["scale"]
        excess = (1 / r["stretch"] - 1) * r["L"]   # meters the line is longer than the drawing
        if abs(r["s"]) <= lim:
            continue
        n_all += 1
        match = abs(excess) >= 0.6 * abs(r["s"])
        n_match += match
        print(f"  {r['series'][:40]:40} {r['label']:>3} {r['status'][3:]:6} s {r['s']:+5.0f} m (limit {lim:.0f})  "
              f"line {r['L'] / 1000:5.1f} km, {excess:+5.0f} m against the drawing"
              f"{'  <- as big as the offset' if match else ''}  [{r['method']}]")
    print(f"  {n_match} of {n_all}: the line's excess or shortfall is at least 0.6 of the offset\n")


def bias():
    print("Verdict with the offset chosen on shape (the constant height difference taken out)")
    moved = Counter()
    for f in sorted(glob.glob(f"{OUT}/*/*/*.json")):
        d = json.load(open(f))
        qa = d.get("qa")
        if not qa or not d.get("trace") or not d.get("profile") or "best_offset_m" not in qa:
            continue
        t, sec, dem, L = profile(d)
        m = check.compare(t, sec, dem, L)
        old = check.verdict(m, d["qa"].get("limits_scale") or d["map"]["scale"])
        s, _, _ = best(*curve(t, sec, dem, L, True))
        sh = np.interp(t + s / L, t, sec, left=np.nan, right=np.nan)
        ok = ~np.isnan(dem) & ~np.isnan(sh)
        diff = sh[ok] - dem[ok]
        m2 = dict(m, best_offset_m=s, rmse_at_best_offset_ft=float(np.sqrt(np.mean(diff**2))),
                  corr_at_best_offset=float(np.corrcoef(sh[ok], dem[ok])[0, 1]),
                  bias_at_best_offset_ft=float(diff.mean()),
                  rmse_unbiased_at_best_offset_ft=float(np.sqrt(np.mean((diff - diff.mean()) ** 2))))
        new = check.verdict(m2, d["map"]["scale"])
        if old != new:
            moved[(old, new)] += 1
            print(f"  {d['map']['series'][:44]:44} {d['label']:>3}  {old[3:]:>6} -> {new[3:]:<6}  "
                  f"offset {m['best_offset_m']:+5.0f} -> {s:+5.0f} m   "
                  f"RMSE {m['rmse_at_best_offset_ft']:.0f} -> {m2['rmse_at_best_offset_ft']:.0f} ft")
    print(f"  {dict(moved)}\n")


def main():
    which = sys.argv[1:] or ["shift", "length", "bias"]
    rows = load()
    if "shift" in which:
        shift(rows)
        print()
    if "length" in which:
        length(rows)
    if "bias" in which:
        bias()


if __name__ == "__main__":
    sys.exit(main())
