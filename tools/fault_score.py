"""Score the faults in the records against what is known of them.

    uv run python tools/fault_score.py                       # the records under BSGX_HOME
    uv run python tools/fault_score.py --save before.json    # keep the figures
    uv run python tools/fault_score.py --against before.json # and show what changed since

Born-digital sections are scored against their authors' own map data
(`sources/fault_truth.json`): where the authors' faults cross a section's line,
does the section draw a fault at its surface, and has each fault of ours there
one mapped? An author can leave a mapped fault out of a drawing, so neither
figure should reach 100%. "Placed" counts only the sections whose surface units
are the authors' on half the line or more.

Scans and folio strips are scored against faults marked on the drawings
(`sources/fault_marks.json`): a mark is found when half of it has a fault of
ours within 1.5 mm on paper, and a line of ours is right when half of it has a
mark within that. A mark says whether a person has checked it.

It reads records only, so it says what the maps' last checks found: run it on a
copy (BSGX_HOME) to score a change before keeping it.
"""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from pyproj import Transformer
from shapely.geometry import LineString
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bsgx.db import connect  # noqa: E402
from bsgx.reviewui import STRIP_DPI, to_drawing  # noqa: E402

PAPER_MM = 1.5


def records(conn, ngmdb_id: int, label: str) -> list[dict]:
    rows = conn.execute("SELECT record_path FROM sections WHERE ngmdb_id = ? AND label = ?", (ngmdb_id, label))
    return [json.loads(Path(p).read_text()) for p, in rows if Path(p).exists()]


def fault_lines(rec: dict) -> list[dict]:
    return [ln for ln in rec.get("contacts_and_faults") or [] if "fault" in ln["Type"] and not ln["Type"].startswith("contact")]


def dense(points: np.ndarray, step: float) -> np.ndarray:
    at = np.r_[0.0, np.cumsum(np.hypot(*np.diff(points, axis=0).T))]
    s = np.r_[np.arange(0.0, at[-1], step), at[-1]]
    return np.c_[np.interp(s, at, points[:, 0]), np.interp(s, at, points[:, 1])]


# ---------------------------------------------------------------- against the authors' maps

def mapped_crossings(rec: dict, faults: list[dict]) -> list[float]:
    """Meters along the record's line at which the authors' faults cross it."""
    ll = np.array(rec["trace"]["lonlat_nad83"], float)
    to_m = Transformer.from_crs("EPSG:4269", f"+proj=aeqd +lon_0={ll[:, 0].mean()} +lat_0={ll[:, 1].mean()} +datum=NAD83",
                                always_xy=True)
    line = LineString(np.c_[to_m.transform(*ll.T)])
    stretch = rec["trace"]["length_m"] / line.length
    at = []
    for f in faults:
        x = LineString(np.c_[to_m.transform(*np.array(f["line"], float).T)]).intersection(line)
        at += [line.project(p) * stretch for p in getattr(x, "geoms", [x]) if p.geom_type == "Point" and not p.is_empty]
    return at


def at_surface(rec: dict) -> list[float]:
    """Meters along the line at which the record's faults come within 150 m of
    the drawn land surface."""
    p = rec["profile"]
    top = [(d, z * 0.3048) for d, z in zip(p["distance_m"], p["section_ft"]) if z is not None]
    d_top, z_top = np.array(top).T
    out = []
    for ln in fault_lines(rec):
        c = np.array(ln["coordinates"], float) * [1.0, 0.3048]
        if len(c) < 2:
            continue
        c = dense(c, 10.0)
        depth = np.interp(c[:, 0], d_top, z_top) - c[:, 1]
        if depth.min() < 150:
            out.append(float(c[depth.argmin(), 0]))
    return out


def apart(at: list[float], by: float) -> list[float]:
    """The places, those within `by` of the last one kept taken as one (a fault
    drawn in solid and dashed pieces crosses once)."""
    out = []
    for x in sorted(at):
        if not out or x - out[-1] > by:
            out.append(x)
    return out


def born_digital(conn) -> tuple[Counter, dict]:
    truth = json.loads((ROOT / "sources" / "fault_truth.json").read_text())["sections"]
    total, each = Counter(), {}
    for t in truth:
        rec = next((r for r in records(conn, t["ngmdb_id"], t["label"])
                    if (r.get("plate") or {}).get("kind") == "vector" and r.get("polygons")), None)
        if rec is None or not rec.get("trace", {}).get("lonlat_nad83"):
            total["sections without a record"] += 1
            continue
        length, tol = rec["trace"]["length_m"], max(100.0, rec["map"]["scale"] * 0.003)
        mapped = apart(mapped_crossings(rec, t["faults"]), tol / 2)
        ours = apart(at_surface(rec), tol / 2)
        found = sum(any(abs(x - y) <= tol for y in ours) for x in mapped)
        right = sum(any(abs(x - y) <= tol for x in mapped) for y in ours)
        # the same faults shifted along the line: what chance alone would find
        chance = np.mean([sum(any(abs((x + s) % length - y) <= tol for y in ours) for x in mapped)
                          for s in np.linspace(0.1, 0.9, 9) * length]) if mapped else 0.0
        kinds = Counter(ln["Type"] for ln in fault_lines(rec) if ln["Type"] != "fault")
        total.update({"sections": 1, "mapped": len(mapped), "found": found, "ours": len(ours), "right": right,
                      "chance": float(chance), "lines": len(fault_lines(rec)), "lines with a kind": sum(kinds.values())})
        if t["units_agree"] >= 0.5:
            total.update({"placed: mapped": len(mapped), "placed: found": found})
        each[f"{t['ngmdb_id']}:{t['label']}"] = [len(mapped), found, len(ours), right]
    return total, each


# ---------------------------------------------------------------- against marks

def marked(conn) -> tuple[Counter, dict]:
    path = ROOT / "sources" / "fault_marks.json"
    total, each = Counter(), {}
    if not path.exists():
        return total, each
    for m in json.loads(path.read_text())["sections"]:
        rec = next((r for r in records(conn, m["ngmdb_id"], m["label"])
                    if r["sheet_sha256"].startswith(m["sheet"]) and r.get("polygons")), None)
        drawing = to_drawing(rec) if rec else None
        if drawing is None or drawing[1] != m["space"]:
            total["sections without a record"] += 1
            continue
        to_px, space = drawing
        tol = PAPER_MM / 25.4 * (STRIP_DPI if space == "strip" else 72)
        marks = [LineString(f) for f in m["faults"]]
        ours = []
        for ln in fault_lines(rec):
            c = np.array(ln["coordinates"], float)
            if len(c) >= 2:
                ours.append(LineString(np.c_[to_px(c[:, 0], c[:, 1])]))

        def share(line, others):
            if not others:
                return 0.0
            return line.intersection(unary_union([o.buffer(tol) for o in others])).length / line.length

        found = [share(k, ours) for k in marks]
        right = [share(k, marks) for k in ours]
        row = {"sections": 1, "checked sections": int(bool(m.get("checked"))), "marked": len(marks),
               "found": sum(v >= 0.5 for v in found), "lines": len(ours), "right": sum(v >= 0.5 for v in right),
               "marked length": sum(k.length for k in marks), "found length": sum(v * k.length for v, k in zip(found, marks))}
        total.update(row)
        band = "under 150 dpi" if m.get("seen_dpi", 300) < 150 else "150 dpi or more"
        total.update({f"{band}: marked": row["marked"], f"{band}: found": row["found"]})
        each[f"{m['ngmdb_id']}:{m['label']}"] = [row["marked"], row["found"], row["lines"], row["right"]]
    return total, each


# ---------------------------------------------------------------- printed

def of(n, d) -> str:
    return f"{n:g} of {d:g} ({n / d:.0%})" if d else "none"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--save", type=Path)
    ap.add_argument("--against", type=Path)
    a = ap.parse_args()
    conn = connect()
    b, b_each = born_digital(conn)
    s, s_each = marked(conn)

    print(f"born-digital, against the authors' maps: {b['sections']} sections"
          + (f" ({b['sections without a record']} without a record)" if b["sections without a record"] else ""))
    print(f"  mapped faults that show     {of(b['found'], b['mapped'])}; by chance {b['chance'] / max(1, b['mapped']):.0%}")
    print(f"  the same, placed sections   {of(b['placed: found'], b['placed: mapped'])}")
    print(f"  ours with a mapped one      {of(b['right'], b['ours'])}")
    print(f"  fault lines, with a kind    {b['lines']}, {b['lines with a kind']}")
    if s["sections"]:
        print(f"scans and strips, against marks: {s['sections']} sections, {s['checked sections']} checked by a person")
        print(f"  marked faults found         {of(s['found'], s['marked'])}; of their length {s['found length'] / max(1, s['marked length']):.0%}")
        for band in ("under 150 dpi", "150 dpi or more"):
            print(f"    seen at {band:18s}{of(s[f'{band}: found'], s[f'{band}: marked'])}")
        print(f"  lines that are faults       {of(s['right'], s['lines'])}")

    now = {"born-digital": b_each, "marks": s_each}
    if a.against:
        was = json.loads(a.against.read_text())
        for part, rows in now.items():
            changed = [(k, was[part].get(k), v) for k, v in rows.items() if was[part].get(k) != v]
            print(f"{part}: {len(changed)} section(s) changed [of the authors' or marked, found, our lines, right]")
            for k, x, y in changed:
                print(f"  {k:12s} {x} -> {y}")
    if a.save:
        a.save.write_text(json.dumps(now))


if __name__ == "__main__":
    main()
