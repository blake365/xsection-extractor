"""Which cached readings a map's check used.

The vision model's replies (`vision/`) and Tesseract's words (`ocr/`,
`ocr_region/`) are cached under CACHE_DIR by what was read, not by map, and
they decide what a check finds: another machine with another Tesseract, or
asking the model again, reads a sheet differently. A whole-map check notes
every such file it reads or writes and leaves the list in
out/<ngmdb_id>/caches.json, so `tools/caches.py export` can pack the readings
of the public-domain maps for others to check the same sheets the same way.
"""

import json
from pathlib import Path

from .config import CACHE_DIR, OUT_DIR

used: set[str] = set()


def note(*paths) -> None:
    """Paths under CACHE_DIR that this check read or wrote."""
    for p in paths:
        if p is not None:
            used.add(Path(p).relative_to(CACHE_DIR).as_posix())


def begin() -> None:
    used.clear()


def write(ngmdb_id: int) -> Path:
    path = OUT_DIR / str(ngmdb_id) / "caches.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sorted(used), indent=0) + "\n")
    return path
