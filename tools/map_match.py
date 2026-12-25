"""What the map says about where each section lies along its line.

    uv run python tools/map_match.py              # every placed section
    uv run python tools/map_match.py --markdown   # the same as a table

Reads `map_match` from the records under ~/bsg-cross/out (`bsgx.mapmatch`
writes it during `check`): the colors along a section's line on the map
against the colors along the section's top, and where along the line they
match best. Columns: QA status; 3DEP's best offset and the map's (meters
along the line; the pass limit is 2.5 mm of map); `clear`, how much better
the map's best place is than its worst, as a share (under 0.15 the match
says little); `spread`, how much the map's color varies along the line
(near 0: a map without color); for folio strips, the offset by the strip's
polygons beside the offset by the strip as printed.

A match is called clear when `clear` is 0.25 or more and the worst place in
the search differs by 5 or more (CIELAB): on a map without color the
differences are all small and their ratio means nothing (C-97-A B: 0.63 on
differences of 2 to 5).
"""

import glob
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bsgx.check import PASS_MAX_OFFSET_MM  # noqa: E402
from bsgx.config import HOME  # noqa: E402

CLEAR = 0.25
CLEAR_MIN_DIFF = 5.0


def rows():
    for f in sorted(glob.glob(str(HOME / "out" / "*" / "*" / "*.json"))):
        d = json.loads(Path(f).read_text())
        q, mm = d.get("qa") or {}, d.get("map_match")
        if "best_offset_m" not in q:
            continue
        folio = d["section"].get("surface_method") == "folio_strip"
        yield {
            "name": f"{d['map']['series']} {d['label']}",
            "kind": "folio strip" if folio else d["plate"]["kind"],
            "scale": d["map"]["scale"],
            "limit": PASS_MAX_OFFSET_MM / 1000.0 * (q.get("limits_scale") or d["map"]["scale"]),
            "status": q["status"][3:],
            "reasons": " ".join(q.get("reasons") or []),
            "dem": q["best_offset_m"],
            "mm": mm,
        }


def main() -> None:
    md = "--markdown" in sys.argv
    all_rows = list(rows())
    head = ["Section", "Kind", "QA", "3DEP m", "Map m", "Limit m", "Clear", "Spread", "By polygons m"]
    if md:
        print("| " + " | ".join(head) + " |")
        print("|" + "---|" * len(head))
    tally = Counter()
    for r in all_rows:
        mm = r["mm"]
        if not mm:
            cells = [r["name"], r["kind"], r["status"], f"{r['dem']:+.0f}", "", f"{r['limit']:.0f}", "", "", ""]
        else:
            pol = (mm.get("polygons") or {}).get("best_offset_m")
            cells = [r["name"], r["kind"], r["status"], f"{r['dem']:+.0f}", f"{mm['best_offset_m']:+.0f}",
                     f"{r['limit']:.0f}", f"{mm['clearness']:.2f}", f"{mm['map_spread']:.1f}",
                     "" if pol is None else f"{pol:+.0f}"]
        if md:
            print("| " + " | ".join(cells) + " |")
        else:
            print(f"{cells[0][-44:]:44} {cells[1]:11} {cells[2]:6} {cells[3]:>6} {cells[4]:>6} {cells[5]:>5} "
                  f"{cells[6]:>5} {cells[7]:>6} {cells[8]:>6}")
        if r["status"] == "fail":
            continue
        group = "folio strips" if r["kind"] == "folio strip" else "born-digital" if r["kind"] == "vector" else "scans and mixed"
        tally[group, "sections"] += 1
        if mm:
            tally[group, "measured"] += 1
            inside = abs(mm["best_offset_m"]) <= r["limit"]
            tally[group, "in place"] += inside
            if mm["clearness"] >= CLEAR and mm["diff_most"] >= CLEAR_MIN_DIFF:
                tally[group, "clear"] += 1
                tally[group, "clear, in place"] += inside
            pol = (mm.get("polygons") or {}).get("best_offset_m")
            if pol is not None:
                tally[group, "in place by polygons"] += abs(pol) <= r["limit"]
    print()
    print("Pass and review sections:")
    for group in ("born-digital", "scans and mixed", "folio strips"):
        t = {k[1]: v for k, v in tally.items() if k[0] == group}
        if not t:
            continue
        line = (f"  {group}: {t.get('sections', 0)} sections, {t.get('measured', 0)} measured, "
                f"{t.get('in place', 0)} in place by the map; {t.get('clear', 0)} clear, "
                f"{t.get('clear, in place', 0)} of them in place")
        if group == "folio strips":
            line += f"; by polygons {t.get('in place by polygons', 0)} in place"
        print(line)


if __name__ == "__main__":
    main()
