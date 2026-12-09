"""Recheck every map in parallel and say what changed.

    uv run python tools/recheck.py                 # every map with a sheet fetched
    uv run python tools/recheck.py --area moab
    uv run python tools/recheck.py --ids 67308 10118 --workers 2

Runs `bsgx check --id <id>` for each map in its own process, several at a
time, then compares every section's record with what it was before: QA
status, fit, polygons, share of area with a unit, units, faults, and where
the map says it lies along its line (`map_match`). A change
anywhere in the pipeline is scored on all maps, passing ones included (three
of the regressions caught on 2026-12-07 were on maps that passed).

Each check uses one core, and from under 1 GB to 5 GB at its peak (large
scans: I-2088). Measured on 28 maps with the default 5 workers: 6.3 min
against 33 min one after another, 12.9 GB at the peak, and the same records
to the last field. Vision calls are capped across processes
(BSGX_VISION_SLOTS, default 6), so a run on maps the model hasn't seen is
slower, not riskier.

Logs go to ~/bsg-cross/cache/recheck/<time>/<id>.log.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bsgx import db  # noqa: E402
from bsgx.config import CACHE_DIR  # noqa: E402

FIELDS = ("status", "r", "rmse_ft", "offset_m", "polygons", "unit_area_pct", "units", "faults", "map_offset_m")


def snapshot(conn, ids: list[int]) -> dict[str, dict]:
    """What each section's record says now, keyed "<ngmdb_id>:<label>:<sheet>"."""
    out = {}
    marks = ",".join("?" * len(ids))
    for row in conn.execute(f"SELECT ngmdb_id, label, sha256, record_path, m.series FROM sections "
                            f"JOIN maps m USING (ngmdb_id) WHERE ngmdb_id IN ({marks})", ids):
        path = Path(row["record_path"])
        if not path.exists():
            continue
        d = json.loads(path.read_text())
        q = d.get("qa", {})
        total = with_unit = 0.0
        for p in d.get("polygons", []):
            if len(p["exterior"]) < 3:
                continue
            a = Polygon(p["exterior"]).buffer(0).area
            total += a
            with_unit += a if p.get("symbol") else 0.0
        out[f"{row['ngmdb_id']}:{row['label']}:{row['sha256'][:4]}"] = {
            "series": row["series"],
            "status": q.get("status"),
            "r": round(q["corr_at_best_offset"], 3) if "corr_at_best_offset" in q else None,
            "rmse_ft": round(q["rmse_at_best_offset_ft"]) if "rmse_at_best_offset_ft" in q else None,
            "offset_m": q.get("best_offset_m"),
            "polygons": len(d.get("polygons", [])),
            "unit_area_pct": round(100 * with_unit / total) if total else None,
            "units": len(d.get("units", {})),
            "faults": sum(1 for ln in d.get("contacts_and_faults", []) if ln.get("Type") == "fault"),
            "map_offset_m": (d.get("map_match") or {}).get("best_offset_m"),
        }
    return out


def run_one(ngmdb_id: int, log_dir: Path) -> tuple[int, float, int]:
    start = time.time()
    exe = shutil.which("bsgx")
    cmd = [exe, "check", "--id", str(ngmdb_id)] if exe else ["uv", "run", "bsgx", "check", "--id", str(ngmdb_id)]
    with open(log_dir / f"{ngmdb_id}.log", "w") as log:
        code = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT).returncode
    return ngmdb_id, time.time() - start, code


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--ids", type=int, nargs="*", help="NGMDB ids (default: every map with sections)")
    ap.add_argument("--area", help="only maps of this area")
    ap.add_argument("--workers", type=int, default=5, help="checks at once (1-5 GB each; default 5)")
    args = ap.parse_args()

    conn = db.connect()
    if args.ids:
        ids = args.ids
    elif args.area:
        ids = [r[0] for r in conn.execute(
            "SELECT DISTINCT ngmdb_id FROM sections WHERE ngmdb_id IN (SELECT ngmdb_id FROM area_maps WHERE area = ?) "
            "ORDER BY ngmdb_id", (args.area,))]
    else:
        # every map with a sheet fetched, not only those with a section found:
        # a map on which nothing was found is the one a fix is most likely for
        ids = [r[0] for r in conn.execute("SELECT ngmdb_id FROM sheets UNION SELECT ngmdb_id FROM sections ORDER BY 1")]
    if not ids:
        raise SystemExit("no maps to check")

    # Slowest first, going by the last run, so the long ones don't end up alone at the end.
    times_path = CACHE_DIR / "recheck" / "durations.json"
    last = json.loads(times_path.read_text()) if times_path.exists() else {}
    ids.sort(key=lambda i: -last.get(str(i), 1e9))

    before = snapshot(conn, ids)
    log_dir = CACHE_DIR / "recheck" / time.strftime("%Y%m%d-%H%M%S")
    log_dir.mkdir(parents=True, exist_ok=True)
    print(f"{len(ids)} map(s), {args.workers} at a time; logs in {log_dir}")
    start = time.time()
    failed, limited, unanswered = [], [], 0
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for done in as_completed([pool.submit(run_one, i, log_dir) for i in ids]):
            ngmdb_id, secs, code = done.result()
            last[str(ngmdb_id)] = round(secs, 1)
            text = (log_dir / f"{ngmdb_id}.log").read_text()
            if code != 0 or "Traceback" in text:
                failed.append(ngmdb_id)
            if re.search(r"^vision usage limit", text, re.M):   # the message itself, not a traceback quoting it
                limited.append(ngmdb_id)
            unanswered += sum(int(n) for n in re.findall(r"^(\d+) vision call\(s\) got no reply", text, re.M))
            print(f"  {ngmdb_id}: {secs:.0f} s" + ("  FAILED, see its log" if ngmdb_id in failed else ""), flush=True)
    times_path.write_text(json.dumps(last, indent=1))
    wall = time.time() - start

    after = snapshot(db.connect(), ids)
    changed = 0
    for key in sorted(set(before) | set(after)):
        x, y = before.get(key), after.get(key)
        if x is None or y is None:
            one = x or y
            print(f"{key:16} {one['series'][:26]:26} {'gone' if y is None else 'new'}: {one['status']}")
            changed += 1
            continue
        diff = [f"{f} {x[f]} -> {y[f]}" for f in FIELDS if x[f] != y[f]]
        if diff:
            changed += 1
            print(f"{key:16} {x['series'][:26]:26} " + "; ".join(diff))
    counts = {}
    for v in after.values():
        counts[v["status"]] = counts.get(v["status"], 0) + 1
    print(f"\n{changed} section(s) changed of {len(after)}; " +
          ", ".join(f"{k}: {v}" for k, v in sorted(counts.items(), key=lambda kv: str(kv[0]))) +
          f"; {wall / 60:.1f} min")
    if unanswered:
        print(f"{unanswered} vision call(s) got no reply; they are asked again on the next run")
    if limited:
        print(f"vision usage limit hit on {len(limited)} map(s): {', '.join(map(str, limited))}. "
              "Their records are unchanged; run again after the reset.")
    if failed:
        raise SystemExit(f"checks failed for: {', '.join(map(str, failed))}")


if __name__ == "__main__":
    main()
