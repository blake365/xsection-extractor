"""Each decision the decision model takes, on cases whose answer is known.

    uv run python tools/decisions.py              # every use with a case file
    uv run python tools/decisions.py sections     # one use

A use of the decision model (src/bsgx/classify.py) is tried here before it
is switched on, and again whenever its question, its threshold or the model
changes. Its cases are in sources/decisions/<use>.json, a list of
{"ngmdb_id", "label", "sha16" (the sheet, where a map has two), "answer",
"note"}: a section record and what it truly is, as looked at by a person.
A frame no record keeps (one `check` now drops) is given by "frame_pt",
"sha16" and "page". A plate's case has "sha16" and "page" and no label, and
may say what else is known of it ("drawn": whether a section is drawn on
it).
A line's case has "sha16", "page", "line" (its two ends in page points, as
`check` loads the plate) and "letter", and "answer" yes or no: whether it
is that section's line.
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
from bsgx.plate import open_sheet  # noqa: E402
from bsgx.sources import sheet_files  # noqa: E402

CASES = REPO_ROOT / "sources" / "decisions"


def check(case_field, choice, p, option, threshold, over):
    """One decision a use takes: the case's field it is judged by, the
    model's choice and the probability of `option` from an answer, and the
    threshold the pipeline acts at (at or over it, or under it)."""
    return {"case": case_field, "choice": choice, "p": p, "option": option, "threshold": threshold, "over": over}


# use -> (ask, its decisions)
USES = {
    "drawing": (classify.drawing_kind, [check("answer", lambda a: a["kind"], lambda a: a["probabilities"].get("patterned", 0.0),
                                              "patterned", classify.PATTERNED_AT, True)]),
    "sections": (classify.is_section, [check("answer", lambda a: a["what"], lambda a: a["probabilities"].get("section", 0.0),
                                             "section", classify.NOT_SECTION_AT, False)]),
    "lines": (classify.is_line, [check("answer", lambda a: "yes" if a["p"] >= 0.5 else "no", lambda a: a["p"],
                                       "yes", classify.LINE_AT, True)]),
    "plates": (classify.plate_kind, [
        check("answer", lambda a: a["kind"], lambda a: a["probabilities"].get("map", 0.0),
              "map", classify.PLATE_NOT_MAP_AT, False),
        check("drawn", lambda a: "yes" if a["drawn"] >= 0.5 else "no", lambda a: a["drawn"],
              "yes", classify.PLATE_NOT_DRAWN_AT, False)]),
}


def plate_of(conn, case: dict):
    for pdf, sha, member in sheet_files(conn, case["ngmdb_id"]):
        if sha.startswith(case["sha16"]):
            return open_sheet(pdf)[case["page"]]
    return None


def loaded_page(conn, case: dict, plates: dict):
    """The case's plate as `check` loads it (a scan re-laid at real size)."""
    nid = case["ngmdb_id"]
    if nid not in plates:
        m = conn.execute("SELECT * FROM maps WHERE ngmdb_id = ?", (nid,)).fetchone()
        plates[nid] = load_plates(conn, nid, {k: m[k] for k in ("north", "south", "east", "west")}, m["scale"],
                                  log=lambda *a: None)
    pl = next((p for p in plates[nid] if p.sha.startswith(case["sha16"]) and p.number == case["page"]), None)
    return pl.page if pl else None


def frame_of(conn, case: dict, plates: dict):
    """The case's page (as `check` loads it) and frame: the frame it gives
    ("frame_pt", with "sha16" and "page": a frame no record keeps, such as
    one `check` now drops), else its section record's."""
    nid = case["ngmdb_id"]
    if "frame_pt" in case:
        sha16, page, frame, turn = case["sha16"], case["page"], case["frame_pt"], case.get("rotation", 0)
    else:
        q = "SELECT record_path FROM sections WHERE ngmdb_id = ? AND label = ?"
        paths = [r[0] for r in conn.execute(q, (nid, case["label"]))]
        if case.get("sha16"):
            paths = [p for p in paths if f"/{case['sha16']}/" in p]
        if not paths:
            return None, None
        rec = json.loads(Path(paths[0]).read_text())
        sha16, page, frame = rec["sheet_sha256"][:16], rec["page"], rec["section"]["frame_pt"]
        turn = case.get("rotation", (rec.get("plate") or {}).get("rotation") or 0)
    if nid not in plates:
        m = conn.execute("SELECT * FROM maps WHERE ngmdb_id = ?", (nid,)).fetchone()
        plates[nid] = load_plates(conn, nid, {k: m[k] for k in ("north", "south", "east", "west")}, m["scale"],
                                  log=lambda *a: None)
    pl = next((p for p in plates[nid] if p.sha.startswith(sha16) and p.number == page), None)
    if pl is not None and turn:
        pl = rotated_plate(pl, turn)
    return (pl.page if pl else None), pymupdf.Rect(frame)


def run(use: str) -> None:
    ask, checks = USES[use]
    cases = json.loads((CASES / f"{use}.json").read_text())
    conn, plates = db.connect(), {}
    right = {c["case"]: [0, 0] for c in checks}
    near = {c["case"]: {"act": [], "keep": []} for c in checks}
    acts = "; ".join(f"{c['option']} {'≥' if c['over'] else '<'} {c['threshold']}" for c in checks)
    print(f"== {use}: {len(cases)} cases; acts on {acts} ({classify.READER})")
    for c in cases:
        if "line" in c:
            page = loaded_page(conn, c, plates)
            args, name = (page, c["line"][0], c["line"][1], c["letter"]), f"{c['letter']} p{c['page'] + 1}"
        elif "label" in c:
            page, frame = frame_of(conn, c, plates)
            args, name = (page, frame), f"{c['label']}" + (f" r{c['rotation']}" if "rotation" in c else "")
        else:
            page = plate_of(conn, c)
            args, name = (page,), f"p{c['page'] + 1} {c['sha16'][:6]}"
        if page is None:
            print(f"  {c['ngmdb_id']} {name}: no record or plate")
            continue
        a = ask(*args, log=print)
        if a is None:
            print(f"  {c['ngmdb_id']} {name}: no answer")
            continue
        marks = []
        for k in checks:
            if k["case"] not in c:
                continue
            p = k["p"](a)
            acted = p >= k["threshold"] if k["over"] else p < k["threshold"]
            should = (c[k["case"]] == k["option"]) == k["over"]
            right[k["case"]][0] += k["choice"](a) == c[k["case"]]
            right[k["case"]][1] += 1
            near[k["case"]]["act" if should else "keep"].append(p)
            if acted != should:
                marks.append(f"{k['option']} {'acted on wrongly' if acted else 'missed'}")
        known = " ".join(f"{c[k['case']]}" for k in checks if k["case"] in c)
        got = " ".join(f"{k['choice'](a)} ({k['option']} {k['p'](a):.2f})" for k in checks)
        print(f"  {c['ngmdb_id']:>6} {name:12} {known:16} -> {got}" + (f"   <-- {'; '.join(marks)}" if marks else ""))
    for k in checks:
        n = near[k["case"]]
        lo = lambda v: f"{min(v):.2f} to {max(v):.2f}" if v else "none"
        print(f"  {k['case']}: {right[k['case']][0]} of {right[k['case']][1]} answered as known; {k['option']} where "
              f"it should act: {lo(n['act'])}; where it should not: {lo(n['keep'])}")


def main() -> None:
    uses = sys.argv[1:] or sorted(p.stem for p in CASES.glob("*.json"))
    for use in uses:
        run(use)


if __name__ == "__main__":
    main()
