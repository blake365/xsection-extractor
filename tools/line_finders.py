"""Score the ways of finding a section's straight line on a map plate, against lines whose place is known.

    uv run python tools/line_finders.py                        # both sets, every finder, asked at the true length
    uv run python tools/line_finders.py --set eye --asked drawing
    uv run python tools/line_finders.py --finders windows --param ANGLES=1440 --param TOL=0.08
    uv run python tools/line_finders.py --ids 4347 4154 --out /tmp/lines.json

Two sets of lines whose place is known:

- `eye`: the lines found by eye on 2026-12-15 for sections that had none
  (`sources/lines_by_eye.json`: plate, page and ends in the sheet's page
  points), the straight ones an inch long or more. What a finder is for.
- `ground`: the straight lines of the sections that pass or are reviews
  now, as their records give them (folio strips and turned plates left
  out). Lines some method found and the ground confirmed; they change with
  the records.

Each line's plate is loaded as `check` loads it (re-laid where it is, with
the replies cached for the vision model and nothing asked), and each finder
is asked for straight lines of a length: the true line's (`--asked truth`,
which scores the finding alone) or the drawing's, as the pipeline asks
(`--asked drawing`). The frames of the map's sections printed on the plate
are left out, as `check` leaves them out. A candidate is the line if it runs
within 0.15 in of both its ends and covers 80% of it. Counted: the line
first, in the first three, in the first twelve, anywhere among what was
given; for the length search, whether it was the one line within 5% of the
length (what `labels.length_only_trace` takes) and how often that one was
another line. And how far the right candidate's ends are from the line's.

Finders: `search`, the length search the pipeline has
(`labels.straight_lines`, candidates nearest the length first); `windows`,
the straight lines that stop at both ends (`linefind.window_lines`, best
first). `--param NAME=VALUE` sets a `linefind` setting for the run.

Reads only: nothing is written but caches (OCR of a plate not yet read,
renders' Hough segments).
"""

import argparse
import json
import math
import os
import sqlite3
import statistics
import sys
import time
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("BSGX_VISION", "cache")       # load plates as a check does, asking nothing
os.environ.setdefault("BSGX_CLASSIFIER", "cache")
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

import numpy as np  # noqa: E402

from bsgx.config import DB_PATH  # noqa: E402

IN = 72.0
EYE = REPO / "sources" / "lines_by_eye.json"
FINDERS = ("search", "windows")
PARAMS: dict = {}


def _db():
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def along(cand, truth, off_in: float = 0.15) -> bool:
    a, b = (np.asarray(v, float) for v in cand[:2])
    p, q = (np.asarray(v, float) for v in truth)
    L = float(np.hypot(*(b - a)))
    if L < 1:
        return False
    u = (b - a) / L
    off = [abs(u[0] * (v - a)[1] - u[1] * (v - a)[0]) for v in (p, q)]
    t = sorted(float(u @ (v - a)) for v in (p, q))
    return bool(max(off) < off_in * IN and (min(t[1], L) - max(t[0], 0.0)) / max(t[1] - t[0], 1e-9) >= 0.8)


def ends_off_in(cand, truth) -> float:
    a, b = (np.asarray(v, float) for v in cand[:2])
    p, q = (np.asarray(v, float) for v in truth)
    return float(min(max(np.hypot(*(a - p)), np.hypot(*(b - q))), max(np.hypot(*(a - q)), np.hypot(*(b - p)))) / IN)


def lines_to_score(which: str, only: set) -> dict[int, list[dict]]:
    """{ngmdb_id: [{"label", "sheet", "page", "truth", "drawing_pt", "set", "status", "why"}]}"""
    conn = _db()
    status = {}
    for r in conn.execute("SELECT ngmdb_id, label, sha256, status FROM sections"):
        status[(r["ngmdb_id"], r["label"], r["sha256"][:16])] = r["status"]
    out: dict[int, list] = {}
    if which in ("eye", "both"):
        for v in json.loads(EYE.read_text()):
            if v["vertices"] != 2 or (only and v["ngmdb_id"] not in only):
                continue
            out.setdefault(v["ngmdb_id"], []).append({
                "set": "eye", "label": v["label"], "sheet": v["line_sheet"], "page": v["line_page"],
                "truth": v["ends_pt"], "on_sheet_page": True,
                "drawing_pt": v["drawing_width_in"] * IN if v.get("drawing_width_in") else None,
                "status": status.get((v["ngmdb_id"], v["label"], v["section_sheet"]), "gone"),
                "why": v["why_missed"]})
    if which in ("ground", "both"):
        for r in conn.execute("SELECT ngmdb_id, record_path, status FROM sections "
                              "WHERE status IN ('qa_pass', 'qa_review')"):
            if only and r["ngmdb_id"] not in only:
                continue
            d = json.loads(Path(r["record_path"]).read_text())
            t = d.get("trace") or {}
            if len(t.get("trace_pt") or []) != 2 or "folio" in (t.get("method") or "") or \
                    "rotated" in (t.get("plate") or ""):
                continue
            Lt = math.dist(*t["trace_pt"])
            out.setdefault(r["ngmdb_id"], []).append({
                "set": "ground", "label": d["label"], "plate_name": t["plate"], "truth": t["trace_pt"],
                "on_sheet_page": False, "drawing_pt": Lt * (d.get("scales", {}).get("section_length_vs_trace") or 1.0),
                "status": r["status"], "why": t.get("method")})
    return out


def _frames(conn, ngmdb_id: int, sheet16: str, page: int) -> list:
    """Frames of the map's sections printed on that page, from their records."""
    import pymupdf
    out = []
    for (path,) in conn.execute("SELECT record_path FROM sections WHERE ngmdb_id = ? AND substr(sha256, 1, 16) = ?",
                                (ngmdb_id, sheet16)):
        d = json.loads(Path(path).read_text())
        fr = (d.get("section") or {}).get("frame_pt")
        if fr and d.get("page") == page and not (d.get("plate") or {}).get("rotation"):
            out.append(pymupdf.Rect(fr))
    return out


def score_map(job) -> list[dict]:
    ngmdb_id, lines, finders, asked, params = job
    from bsgx import check, labels, linefind, raster
    from bsgx.check import QUAD_SCALES, SNAP_MAX_DEG, snap_bounds
    for k, v in params.items():
        setattr(linefind, k, type(getattr(linefind, k))(v))
    conn = _db()
    m = conn.execute("SELECT * FROM maps WHERE ngmdb_id = ?", (ngmdb_id,)).fetchone()
    raw = {k: m[k] for k in ("north", "south", "east", "west")}
    bounds, snap = snap_bounds(raw) if m["scale"] in QUAD_SCALES or m["scale"] >= 100_000 else (raw, 0.0)
    if snap > SNAP_MAX_DEG:
        bounds = raw
    try:
        plates = check.load_plates(conn, ngmdb_id, bounds, m["scale"], log=lambda *a: None)
    except BaseException as e:      # noqa: BLE001 - a map that won't load is reported, not fatal
        return [{"id": ngmdb_id, "label": v["label"], "set": v["set"], "error": f"plates: {str(e)[:60]}"} for v in lines]
    rows = []
    for v in lines:
        row = {"id": ngmdb_id, "label": v["label"], "set": v["set"], "status": v["status"], "why": v["why"]}
        if "plate_name" in v:
            pl = next((p for p in plates if p.name == v["plate_name"]), None)
        else:
            pl = next((p for p in plates if p.sha[:16] == v["sheet"] and p.number == v["page"] and not p.rotation), None)
        if pl is None:
            rows.append(row | {"error": "plate not found"})
            continue
        truth = [[x / pl.scale, y / pl.scale] for x, y in v["truth"]] if v["on_sheet_page"] else v["truth"]
        L_true = math.dist(*truth)
        L = L_true if asked == "truth" else (v["drawing_pt"] / pl.scale if v["on_sheet_page"] and v["drawing_pt"]
                                             else v["drawing_pt"])
        if L_true < IN or not L:
            rows.append(row | {"error": "under an inch" if L_true < IN else "no drawing width"})
            continue
        row |= {"len_in": round(L_true / IN, 1), "asked_vs_true": round(L / L_true, 3), "kind": pl.prof["kind"]}
        exclude = _frames(conn, ngmdb_id, pl.sha[:16], pl.number)
        try:
            for f in finders:
                t0 = time.time()
                if f == "search":
                    got = [(a, b) for a, b, _ in labels.straight_lines(pl.page, L, None, exclude, tol=0.2)]
                    narrow = [(a, b) for a, b, _ in labels.straight_lines(pl.page, L, None, exclude, tol=0.05)]
                else:
                    got = [c["ends"] for c in linefind.window_lines(pl.page, L, exclude, n=12)]
                    narrow = None
                rank = next((i for i, c in enumerate(got) if along(c, truth)), None)
                row[f] = {"n": len(got), "rank": rank, "s": round(time.time() - t0, 2),
                          "ends_off_in": None if rank is None else round(ends_off_in(got[rank], truth), 2)}
                if narrow is not None:
                    row[f] |= {"alone": len(narrow) == 1 and along(narrow[0], truth),
                               "alone_wrong": len(narrow) == 1 and not along(narrow[0], truth)}
        except raster.TooLarge:
            rows.append(row | {"error": "too large"})
            continue
        rows.append(row)
    return rows


def report(rows: list[dict], finders: list[str]) -> None:
    ok = [r for r in rows if "error" not in r]
    errors: dict = {}
    for r in rows:
        if "error" in r:
            errors[r["error"].split(":")[0]] = errors.get(r["error"].split(":")[0], 0) + 1
    print(f"{len(ok)} lines scored" + (f"; left out: {errors}" if errors else ""))

    def table(sel: list, title: str) -> None:
        if not sel:
            return
        print(f"\n{title}: {len(sel)} lines")
        print(f"  {'finder':9} {'first':>6} {'top 3':>6} {'top 12':>7} {'given':>6} {'alone':>6} {'alone, wrong':>13} "
              f"{'ends off (in)':>14} {'s a line':>9}")
        for f in finders:
            g = [r[f] for r in sel if f in r]
            rk = [x["rank"] for x in g]
            offs = [x["ends_off_in"] for x in g if x["ends_off_in"] is not None]
            alone = sum(x.get("alone", False) for x in g) if "alone" in g[0] else "-"
            wrong = sum(x.get("alone_wrong", False) for x in g) if "alone" in g[0] else "-"
            print(f"  {f:9} {sum(r == 0 for r in rk):>6} {sum(r is not None and r < 3 for r in rk):>6} "
                  f"{sum(r is not None and r < 12 for r in rk):>7} {sum(r is not None for r in rk):>6} {alone:>6} "
                  f"{wrong:>13} {statistics.median(offs) if offs else float('nan'):>14.2f} "
                  f"{statistics.median(x['s'] for x in g):>9.2f}")

    for s in ("eye", "ground"):
        sel = [r for r in ok if r["set"] == s]
        table(sel, "found by eye" if s == "eye" else "confirmed by the ground")
        if s == "eye":
            table([r for r in sel if r["status"] == "needs_trace"], "  found by eye, the section still with no line")
            table([r for r in sel if r["status"] == "needs_trace" and r["why"].startswith("straight")],
                  "  ... of those, 'straight, right letter and length: hard to find'")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--set", choices=("eye", "ground", "both"), default="both")
    ap.add_argument("--asked", choices=("truth", "drawing"), default="truth",
                    help="the length asked for: the true line's, or the drawing's as the pipeline asks")
    ap.add_argument("--finders", nargs="*", default=list(FINDERS), choices=FINDERS)
    ap.add_argument("--ids", type=int, nargs="*", help="only these maps")
    ap.add_argument("--param", action="append", default=[], help="a linefind setting for this run, NAME=VALUE")
    ap.add_argument("--workers", type=int, default=5, help="maps at once (1-5 GB each)")
    ap.add_argument("--out", help="write every line's numbers here (JSON)")
    args = ap.parse_args()
    params = dict(p.split("=", 1) for p in args.param)
    jobs = lines_to_score(args.set, set(args.ids or []))
    todo = [(i, v, args.finders, args.asked, params) for i, v in sorted(jobs.items(), key=lambda kv: -len(kv[1]))]
    print(f"{sum(len(v) for v in jobs.values())} lines on {len(jobs)} maps; asked at the "
          f"{'true line' if args.asked == 'truth' else 'drawing'}'s length" + (f"; {params}" if params else ""), flush=True)
    rows: list = []
    start = time.time()
    with Pool(args.workers) as pool:
        for got in pool.imap_unordered(score_map, todo, chunksize=1):
            rows += got
    report(rows, args.finders)
    print(f"\n{(time.time() - start) / 60:.1f} min")
    if args.out:
        Path(args.out).write_text(json.dumps(rows))


if __name__ == "__main__":
    main()
