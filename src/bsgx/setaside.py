"""Sections set aside: ones that can't be placed, or are none (sources/set_aside_sections.json).

Each was looked at, and the list says why it is on it: no section to the land
(`not_a_section`), the ground dug or flooded since (`ground_changed`), a plan
with nothing to place it by (`plan_no_coordinates`), no line printed
(`no_line_printed`), a generalized drawing (`generalized`), the sea floor, which
3DEP lacks (`sea_floor`), a map that is not in the file (`line_elsewhere`), boreholes with
nothing drawn between them (`wells_only`; Blake, 2026-12-26), a drawing of kinds of water and not of
rock (`water_chemistry`; Blake, 2026-12-31), one of how wells yield or of an aquifer's top alone
(`ground_water`; Blake, 2027-01-01). A check does not look for their lines and
keeps no record of them, and a release leaves out a record from before one was listed, so they are in no count and no release. Take one off
the list to have it checked again. Whole maps with nothing to find are in
sources/set_aside.json, which `tools/recheck.py` goes by."""

import json
from functools import lru_cache
from pathlib import Path

LIST = Path(__file__).resolve().parents[2] / "sources" / "set_aside_sections.json"


@lru_cache(maxsize=1)
def _all() -> dict[int, dict[tuple[str, str], str]]:
    out: dict[int, dict] = {}
    for e in json.loads(LIST.read_text()) if LIST.exists() else ():
        out.setdefault(e["ngmdb_id"], {})[e["sheet"], e["label"]] = e["why"]
    return out


def of_map(ngmdb_id: int) -> dict[tuple[str, str], str]:
    """A map's sections set aside: (the first 16 of their sheet's hash, letter) -> why."""
    return _all().get(ngmdb_id, {})
