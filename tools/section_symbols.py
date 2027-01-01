"""What the symbols on folios' sections are, from the legend's column of section symbols, in records made before `check` read it
(`sectionsymbols.py`; first used 2027-01-01). Changes names, the symbols of beds drawn as one, and the geology's grade; no polygon moves.

    uv run python tools/section_symbols.py 2328 2424     these folios
    uv run python tools/section_symbols.py --all         every one with sections read off strips (144; some 20 min the first time)

A sheet whose question has a kept answer asks nothing. Exit 75: the vision model's usage limit; run it again after the reset."""
import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


def one(i: int) -> tuple[int, str, int]:
    import pymupdf

    from bsgx import caches, sectionsymbols, vision
    from bsgx.check import OUT_DIR
    from bsgx.db import connect
    from bsgx.reviewui import plates_of

    pymupdf.TOOLS.mupdf_display_errors(False)
    caches.begin()
    said: list[str] = []
    try:
        sectionsymbols.fill(connect(), i, plates_of(i), said.append)
    except vision.UsageLimit as e:
        return i, f"vision usage limit: {e}", 75
    kept = OUT_DIR / str(i) / "caches.json"
    if kept.exists():
        caches.used.update(json.loads(kept.read_text()))
        caches.write(i)
    return i, "\n  ".join(said) or "no column of section symbols", 76 if vision.failed_calls else 0


def main() -> None:
    from bsgx.db import connect

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("maps", nargs="*", type=int)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--workers", type=int, default=5)
    a = ap.parse_args()
    ids = a.maps or sorted({i for i, p in connect().execute("SELECT ngmdb_id, record_path FROM sections WHERE status != 'needs_trace'")
                            if Path(p).exists() and json.loads(Path(p).read_text())["section"].get("label_source") == "folio_strip"}) if a.maps or a.all else []
    codes = []
    with ProcessPoolExecutor(a.workers, mp_context=get_context("spawn")) as pool:
        for i, said, code in pool.map(one, ids):
            codes.append(code)
            print(f"{i} {said}" + (" (a call failed)" if code == 76 else ""), flush=True)
    raise SystemExit(max(codes, default=0))


if __name__ == "__main__":
    main()
