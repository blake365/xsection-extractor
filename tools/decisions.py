"""Each decision the decision model takes, on cases whose answer is known.

    uv run python tools/decisions.py              # every use with a case file
    uv run python tools/decisions.py sections     # one use

A use of the decision model (src/bsgx/classify.py) is tried here before it
is switched on, and again whenever its question, its threshold or the model
changes. Its cases are in sources/decisions/<use>.json, a list of
{"ngmdb_id", "label", "sha16" (the sheet, where a map has two), "answer",
"note"}: a section record and what it truly is, as looked at by a person.
The frame is drawn on the plate the section was found on, turned where it
was; "rotation" (0, 90, 270) draws it on the plate turned that way instead,
which makes a case of what lies there (a column, a map) where the pipeline
has no false frame to show.
For each case: the answer the model gave, with its probabilities, and
whether the pipeline would act on it (the use's threshold); then how many
it got right, and the closest the cases came to the threshold from either
side, which is where to put it.

Asks the model what it has not been asked before, so it needs what `check`
needs to use it (BSGX_CLASSIFIER, Cloudflare credentials); answers are
cached, so a rerun costs nothing.
"""

import json
import sys
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bsgx import classify, db  # noqa: E402
from bsgx.check import load_plates, rotated_plate  # noqa: E402
from bsgx.config import REPO_ROOT  # noqa: E402

CASES = REPO_ROOT / "sources" / "decisions"

# use -> (ask, the answer's field, the option the pipeline acts on, its threshold, acts when at or over it)
USES = {
    "drawing": (classify.drawing_kind, "kind", "patterned", classify.PATTERNED_AT, True),
    "sections": (classify.is_section, "what", "section", classify.NOT_SECTION_AT, False),
}


def frame_of(conn, case: dict, plates: dict):
    q = "SELECT record_path FROM sections WHERE ngmdb_id = ? AND label = ?"
    paths = [r[0] for r in conn.execute(q, (case["ngmdb_id"], case["label"]))]
    if case.get("sha16"):
        paths = [p for p in paths if f"/{case['sha16']}/" in p]
    if not paths:
        return None, None
    rec = json.loads(Path(paths[0]).read_text())
    nid = case["ngmdb_id"]
    if nid not in plates:
        m = conn.execute("SELECT * FROM maps WHERE ngmdb_id = ?", (nid,)).fetchone()
        plates[nid] = load_plates(conn, nid, {k: m[k] for k in ("north", "south", "east", "west")}, m["scale"],
                                  log=lambda *a: None)
    pl = next((p for p in plates[nid] if p.sha == rec["sheet_sha256"] and p.number == rec["page"]), None)
    turn = case.get("rotation", (rec.get("plate") or {}).get("rotation") or 0)
    if pl is not None and turn:
        pl = rotated_plate(pl, turn)
    return (pl.page if pl else None), pymupdf.Rect(rec["section"]["frame_pt"])


def run(use: str) -> None:
    ask, field, option, threshold, acts_over = USES[use]
    cases = json.loads((CASES / f"{use}.json").read_text())
    conn, plates = db.connect(), {}
    right, near = 0, {"acted": [], "not acted": []}
    print(f"== {use}: {len(cases)} cases; acts on {option} {'≥' if acts_over else '<'} {threshold} ({classify.READER})")
    for c in cases:
        page, frame = frame_of(conn, c, plates)
        if page is None:
            print(f"  {c['ngmdb_id']} {c['label']}: no record or plate")
            continue
        a = ask(page, frame, log=print)
        if a is None:
            print(f"  {c['ngmdb_id']} {c['label']}: no answer")
            continue
        p = a["probabilities"].get(option, 0.0)
        acted = p >= threshold if acts_over else p < threshold
        should = (c["answer"] == option) if acts_over else (c["answer"] != option)
        right += a[field] == c["answer"]
        near["acted" if should else "not acted"].append(p)
        mark = "" if acted == should else "   <-- acted wrongly" if acted else "   <-- missed"
        probs = " ".join(f"{k} {v:.2f}" for k, v in a["probabilities"].items())
        turn = f" r{c['rotation']}" if "rotation" in c else ""
        print(f"  {c['ngmdb_id']:>6} {c['label'] + turn:7} {c['answer']:10} -> {a[field]:10} {probs}{mark}")
    print(f"  {right} of {len(cases)} answered as known; {option} on cases it should act on: "
          f"{min(near['acted'], default=float('nan')):.2f} to {max(near['acted'], default=float('nan')):.2f}, "
          f"on the others {min(near['not acted'], default=float('nan')):.2f} to "
          f"{max(near['not acted'], default=float('nan')):.2f}")


def main() -> None:
    uses = sys.argv[1:] or sorted(p.stem for p in CASES.glob("*.json"))
    for use in uses:
        run(use)


if __name__ == "__main__":
    main()
