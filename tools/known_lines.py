"""How the pipeline does on the section lines whose place on the plate is known.

    uv run python tools/known_lines.py                     # the records as they are
    uv run python tools/known_lines.py --save before.json  # keep what each line came to
    uv run python tools/known_lines.py --against before.json  # and what has changed since
    uv run python tools/known_lines.py --ids 4320 4499     # those maps only
    uv run python tools/known_lines.py --list wrong_rectangle  # one line a section

The lines are those of the sections that failed or had no line on 2026-12-22,
each read off its plate by eye or from its letters: `right_ends_pt` in
sources/fails.json (374) and `ends_pt` in sources/no_lines.json (470). So this
is a list of what the pipeline got wrong, not a sample of what it does: a
change is measured by what moves here, and by the recheck of the core set for
what it costs elsewhere. Set BSGX_HOME to score a copy of the records.

For each section: its status now, and its line's two ends against the known
ones on the same plate, right where both are within 3 mm on paper. A bent line
is judged by its ends. The section a line is listed under is the letter the
pipeline had read that day: where it reads the letters otherwise now (map
19721's), a section that passes can be on a line listed for another.
"""

import argparse
import json
import math
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bsgx.config import DB_PATH  # noqa: E402

RIGHT_MM = 3.0
STATUS = {"qa_pass": "pass", "qa_review": "review", "qa_fail": "fail", "needs_trace": "no line", None: "gone"}


def known() -> list[dict]:
    out = []
    for name, ends, plate, why in (("fails", "right_ends_pt", "right_plate", "how"), ("no_lines", "ends_pt", "line_plate", "stops")):
        for o in json.loads((ROOT / "sources" / f"{name}.json").read_text()):
            if o[ends] and o[plate]:
                out.append({"id": o["ngmdb_id"], "label": o["label"], "sheet": o["section_sheet"][:16], "from": name,
                            "why": o[why] or o.get("cause") or "?", "plate": stem(o[plate]), "ends": o[ends],
                            "relief": o.get("relief") or o.get("ground")})
    return out


def stem(plate: str) -> str:
    return plate.rsplit(" p", 1)[0].removesuffix(".pdf")


def ends_mm(trace: dict, ends: list, factors: set) -> tuple[float, float] | None:
    """How far a line's ends are from the known ones, on paper, the way round
    and at the resizing (records give points of the page as it was resized;
    the known ends are the printed page's) that suit it best."""
    pts = trace.get("trace_pt")
    if not pts:
        return None
    best = None
    for k in factors:
        a, b = ([pts[0][0] * k, pts[0][1] * k], [pts[-1][0] * k, pts[-1][1] * k])
        for p, q in ((ends[0], ends[-1]), (ends[-1], ends[0])):
            d = tuple(round(math.dist(u, v) * 25.4 / 72, 1) for u, v in ((a, p), (b, q)))
            if best is None or sum(d) < sum(best):
                best = d
    return best


def score(lines: list[dict]) -> list[dict]:
    db = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    rows, factors = {}, defaultdict(lambda: {1.0})
    for i in {o["id"] for o in lines}:
        for label, sha, status, path in db.execute(
                "SELECT label, sha256, status, record_path FROM sections WHERE ngmdb_id=?", (i,)):
            try:
                rec = json.loads(Path(path).read_text())
            except (OSError, TypeError, ValueError):
                rec = {}
            rows[i, label, sha[:16]] = (status, rec)
            factors[i].add((rec.get("plate") or {}).get("page_scale") or 1.0)
    out = []
    for o in lines:
        status, rec = rows.get((o["id"], o["label"], o["sheet"]), (None, {}))
        trace = rec.get("trace") or {}
        if not trace:
            line, mm = "none", None
        elif stem(trace.get("plate") or "") != o["plate"]:
            line, mm = "other plate", None
        else:
            mm = ends_mm(trace, o["ends"], factors[o["id"]])
            line = "none" if mm is None else ("wrong", "one end", "right")[sum(d <= RIGHT_MM for d in mm)]
        out.append(o | {"status": STATUS.get(status, status), "line": line, "off_mm": mm,
                        "r": (rec.get("qa") or {}).get("corr_at_best_offset")})
    return out


def table(rows: list[dict], key: str) -> None:
    kinds = ["pass", "review", "fail", "no line", "gone"]
    by = defaultdict(Counter)
    for o in rows:
        by[o["from"], o[key]][o["status"]] += 1
        by[o["from"], o[key]]["right"] += o["line"] == "right"
    print(f"{'':34}{'all':>5}" + "".join(f"{k:>9}" for k in kinds) + f"{'line right':>12}")
    for (src, name), c in sorted(by.items(), key=lambda kv: (kv[0][0], -sum(kv[1][k] for k in kinds))):
        print(f"{src:9} {name:24}{sum(c[k] for k in kinds):5}" + "".join(f"{c[k] or '':>9}" for k in kinds) + f"{c['right'] or '':>12}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--ids", type=int, nargs="+")
    ap.add_argument("--save", type=Path)
    ap.add_argument("--against", type=Path)
    ap.add_argument("--list", metavar="CAUSE")
    a = ap.parse_args()
    lines = [o for o in known() if not a.ids or o["id"] in a.ids]
    rows = score(lines)
    table(rows, "why")
    c = Counter(o["status"] for o in rows)
    print(f"\n{len(rows)} known lines: " + ", ".join(f"{c[k]} {k}" for k in ("pass", "review", "fail", "no line", "gone") if c[k])
          + f"; {sum(o['line'] == 'right' for o in rows)} lines right at both ends")
    if a.list:
        for o in rows:
            if o["why"] == a.list:
                print(f"{o['id']:>6} {o['label']:8} {o['plate'][:24]:24} {o['status']:8} line {o['line']:11} "
                      f"{o['off_mm'] or ''}  r {o['r'] if o['r'] is None else round(o['r'], 3)}")
    if a.save:
        a.save.write_text(json.dumps(rows, indent=1, ensure_ascii=False))
    if a.against:
        old = {(o["id"], o["label"], o["sheet"], o["from"]): o for o in json.loads(a.against.read_text())}
        moved = Counter()
        for o in rows:
            was = old.get((o["id"], o["label"], o["sheet"], o["from"]))
            if was and (was["status"], was["line"]) != (o["status"], o["line"]):
                moved[was["status"], o["status"]] += 1
                print(f"{o['id']:>6} {o['label']:8} {o['why']:18} {was['status']} -> {o['status']}; line {was['line']} -> {o['line']}")
        print("status: " + (", ".join(f"{n} {p} -> {q}" for (p, q), n in moved.most_common() if p != q) or "none changed"))


if __name__ == "__main__":
    main()
