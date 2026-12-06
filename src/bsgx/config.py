import os
from pathlib import Path

# Data lives outside the repo so the repo stays clonable (same split as bsg-corpus).
HOME = Path(os.environ.get("BSGX_HOME", str(Path.home() / "bsg-cross")))
DB_PATH = HOME / "bsgx.db"
CACHE_DIR = HOME / "cache"
SHEETS_DIR = HOME / "sheets"
OUT_DIR = HOME / "out"

# Curated, version-controlled inputs.
REPO_ROOT = Path(__file__).resolve().parents[2]
AREAS_DIR = REPO_ROOT / "areas"
SHEET_SOURCES = REPO_ROOT / "sources" / "sheets.json"

# An honest client name. NGMDB's JSON API and 3DEP both accept it; never send a
# browser User-Agent to get past a bot check (see LESSONS.md).
USER_AGENT = "bsg-cross/0.1 (geologic cross-section research)"

# Seconds between uncached requests to someone else's API.
POLITE_DELAY = 0.5

# Maps coarser than this are regional compilations; their sections are
# schematic and their footprints cover whole states.
MAX_DETAIL_SCALE = 250_000


def ensure_dirs() -> None:
    for d in (HOME, CACHE_DIR, SHEETS_DIR, OUT_DIR):
        d.mkdir(parents=True, exist_ok=True)
