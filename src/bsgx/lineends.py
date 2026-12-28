"""The ends of printed section lines read off the plates by eye (sources/line_ends.json).

In December 2026 an AI assistant looked at every section that failed or had no
line, one by one, and noted where on its plate the printed line begins and ends
(FAILED_SECTIONS.md, NO_LINES.md). They were kept to score the finders with. A
check tries them last (`check._placements`, `by_eye`): for a section that
still fails or has no line when all else has been tried, the line between its two
ends, which is then followed on the map like any other (`course.py`). The ground
judges it as it does every line. Records say so (method `by_eye`), and a
release calls it "line between ends read by an AI assistant".

An entry: `ngmdb_id`, `label`, `sheet` (first 16 of the hash of the sheet the drawing is on), `plate`
(the line's), `ends_pt` (points of the PDF page as displayed), `bends`, `read` (`eye`,
or `letters`: the record's own letters, found right). Drawings read under another's letter are left out,
unless `letters` says which they have at their two ends, first the one their line begins at (`["E", "L"]`: E to L).
`course_pt`: the line from end to end with every bend, where it was followed on the plate (`course.py`) and looked at
(2026-12-28); it is then the line itself, and not the straight one between its ends."""

import json
from functools import lru_cache
from pathlib import Path

LIST = Path(__file__).resolve().parents[2] / "sources" / "line_ends.json"


def stem(plate: str) -> str:
    return plate.rsplit(" p", 1)[0].removesuffix(".pdf")


@lru_cache(maxsize=1)
def _all() -> dict[int, dict[tuple[str, str], dict]]:
    out: dict[int, dict] = {}
    for e in json.loads(LIST.read_text()) if LIST.exists() else ():
        out.setdefault(e["ngmdb_id"], {})[e["sheet"], e["label"]] = {k: e.get(k) for k in ("plate", "ends_pt", "bends", "course_pt", "letters")}
    return out


def of_map(ngmdb_id: int) -> dict[tuple[str, str], dict]:
    """A map's known lines: (the first 16 of their section's sheet's hash, letter) ->
    {"plate", "ends_pt", "bends", "course_pt", "letters"}."""
    return _all().get(ngmdb_id, {})
