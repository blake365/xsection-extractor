"""Put the rules as they are now to every record, without checking a map.

    uv run python tools/rejudge.py                   # what would change, in seconds
    uv run python tools/rejudge.py --ids 4206 20535
    uv run python tools/rejudge.py --write           # and change the records it can

A section's status comes from what was measured (its surface against the
ground along its line) and from rules put to that: the limits, the
allowances, the grade of its geology (SPEC.md §10.3). A record keeps all that
the rules go by, so a change to them needs no map to be read again. On
2026-12-25 one morning's changes to the rules were about to be tried by
checking 382 maps, for hours; this takes seconds.

It does not know what a change to a rule would have led a check to do next: a
section that fails is looked for on other plates, one that doesn't pass has its
line followed on the map, and one that fails is not asked for its bodies. So a
section that a new rule takes from a fail, or makes one, is listed as a
map to check (`tools/recheck.py --ids`), and --write leaves it as it is.
"""

import argparse
import json
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pyproj

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bsgx import check, db, geology, review  # noqa: E402

np.seterr(invalid="ignore")      # a flat profile has no correlation

TO_NAD27 = pyproj.Transformer.from_crs(4269, 4267, always_xy=True)


def _nums(v: list) -> np.ndarray:
    return np.array([np.nan if x is None else x for x in v], dtype=float)


def placed_by_itself(rec: dict) -> bool:
    """Whether the section's map lies where its own surface put it, with no
    other section to say so: no pass then (SPEC.md §10.1.1)."""
    return ((rec.get("map_face") or {}).get("ground_fit") or {}).get("sections") == [rec["label"]]


def line_is(rec: dict) -> str:
    """What the section's line rests on ("sure", "weak", "doubtful": the
    allowances go by it). Kept in a record since 2026-12-25; for one from
    before, as near as the rest of it tells: a drawing that marks bends and a
    straight line is taken as doubtful, for whether that line is on ink is
    seen only on the map (check it to know)."""
    q, t = rec["qa"], rec["trace"]
    if q.get("line_is"):
        return q["line_is"]
    method, s = t.get("method") or "", rec["section"]
    if placed_by_itself(rec):
        return "doubtful"
    if not method.startswith("reviewer") and len(t.get("trace_pt") or ()) == 2:      # (its ends alone are kept in degrees)
        ll = np.array(t["lonlat_nad83"], dtype=float)
        lon, lat = ll[:, 0], ll[:, 1]
        if rec["datum"]["epsg"] == 4267:
            lon, lat = TO_NAD27.transform(lon, lat)
        scale = q.get("limits_scale") or check.limits_scale(rec.get("map_face"), rec["map"]["scale"])
        if check._on_graticule(lon, lat, scale) or s.get("bends") or s.get("bends_tried"):
            return "doubtful"
    return "weak" if method.split("+")[0] in check.WEAK_LINES else "sure"


def rejudged(rec: dict) -> dict | None:
    """What the rules say of a record now: {"placement", "allowed",
    "reasons"}, or None for one with nothing measured."""
    q, prof = rec.get("qa") or {}, rec.get("profile")
    if not prof or "rmse_ft" not in q:
        return None
    sec, dem = _nums(prof["section_ft"]), _nums(prof["dem_ft"])
    t, length_m = np.linspace(0.0, 1.0, len(sec)), rec["trace"]["length_m"]
    scale = q.get("limits_scale") or check.limits_scale(rec.get("map_face"), rec["map"]["scale"])
    m = check.compare(t, sec, dem, length_m)
    m["vertical_exaggeration"] = q.get("vertical_exaggeration", (rec.get("scales") or {}).get("vertical_exaggeration"))
    if q.get("held"):
        m["held"] = q["held"]
    m["line_on_ink"], s, tr = q.get("line_on_ink"), rec["section"], rec["trace"]
    m["line_traced"] = q.get("line_traced", check.traced_line(tr.get("method"), len(tr.get("trace_pt") or ()),
                                                              bool(s.get("bends") or s.get("bends_tried"))))
    status = check.verdict(m, scale)
    rests = line_is(rec)
    allow = None if q.get("held") or rests == "doubtful" else check.allowed(
        m, scale, sure_line=rests == "sure", level=check._but_for_a_constant(t, sec, dem, length_m, m),
        proven=check.proven_line(q | {"line_is": rests}, rec["trace"].get("method")))
    if status == "qa_pass" and (q.get("held") or placed_by_itself(rec)):
        status = "qa_review"
    if status == "qa_review" and q.get("held") == check.STRAIGHT_FOR_BENT:
        status = "qa_fail"
    return {"placement": "qa_pass" if allow else status, "allowed": allow, "limits_scale": scale,
            "reasons": [] if allow else check.reasons(m, scale)}


def one(job: tuple) -> dict | None:
    path, entries, write = job
    rec = json.loads(Path(path).read_text())
    now = rejudged(rec)
    if not now:
        return None
    q = rec["qa"]
    was, placed = q["status"], q.get("placement", q["status"])
    q["status"], q["placement"], q["placement_reasons"] = now["placement"], now["placement"], now["reasons"]
    q["limits_scale"] = now["limits_scale"]
    q.pop("allowed", None)
    if now["allowed"]:
        q["allowed"] = now["allowed"]
    status = geology.regrade(rec, review.geology_standing(review.find_for(entries, rec), rec))
    to_check = (placed == "qa_fail") != (now["placement"] == "qa_fail")
    if write and not to_check:
        Path(path).write_text(json.dumps(rec, indent=1))
    return {"path": path, "id": rec["ngmdb_id"], "name": f"{rec['map']['series']} {rec['label']}", "was": was, "now": status,
            "placed": placed, "placement": now["placement"], "geology": q["geology"]["status"], "to_check": to_check,
            "why": (now["allowed"] or {}).get("note") or "; ".join(q["reasons"])}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--ids", type=int, nargs="*", help="only these maps")
    ap.add_argument("--write", action="store_true", help="change the records that need no check for it")
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    conn, entries = db.connect(), review.load()
    rows = [r for r in conn.execute("SELECT ngmdb_id, record_path FROM sections WHERE status != 'needs_trace'")
            if not args.ids or r[0] in args.ids]
    with ProcessPoolExecutor(args.workers) as pool:
        got = [r for r in pool.map(one, [(p, [e for e in entries if e["ngmdb_id"] == i], args.write) for i, p in rows],
                                   chunksize=16) if r]
    moved = [r for r in got if r["was"] != r["now"] or r["placed"] != r["placement"]]
    print(f"{len(got)} sections judged again, {len(moved)} would change:")
    for (a, b), n in Counter((r["was"], r["now"]) for r in moved).most_common():
        print(f"  {n:4} {a[3:]} -> {b[3:]}" + (" (its placement's grade alone)" if a == b else ""))
    for r in sorted(moved, key=lambda r: (r["id"], r["name"])):
        print(f"{r['id']} {r['name']}: {r['was'][3:]} -> {r['now'][3:]} (placement {r['placed'][3:]} -> {r['placement'][3:]}, geology "
              f"{r['geology']}){' TO CHECK' if r['to_check'] else ''}  {r['why'][:150]}")
    again = sorted({r["id"] for r in moved if r["to_check"]})
    if again:
        print(f"\n{len(again)} map(s) to check, a section there coming from a fail or going to one: {' '.join(map(str, again))}")
    if args.write:
        for r in got:
            if not r["to_check"]:
                conn.execute("UPDATE sections SET status = ? WHERE record_path = ?", (r["now"], r["path"]))
        conn.commit()
        print(f"written: {sum(not r['to_check'] for r in moved)} section(s) changed")


if __name__ == "__main__":
    main()
