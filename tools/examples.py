"""Copy a few released sections into examples/ for the README.

    uv run python tools/examples.py [~/bsg-cross/release]

For each section in EXAMPLES: the printed drawing as released (scaled down to
1,800 px wide), the check plot (`check` draws it: the extracted polygons under
the 3DEP ground profile), and the JSON record of SPEC.md. Only sections from
public-domain sheets belong here.
"""

import glob
import json
import shutil
import sys
from pathlib import Path

from PIL import Image

from bsgx.config import HOME, OUT_DIR, REPO_ROOT

# (NGMDB id, section label, a short name for the files)
EXAMPLES = [
    (113783, "A", "crown-point-A"),
    (10118, "D", "uncompahgre-D"),
    (2349, "S3", "pisgah-S3"),
]
WIDTH = 1800


def main(release: Path) -> None:
    out = REPO_ROOT / "examples"
    out.mkdir(exist_ok=True)
    for ngmdb_id, label, name in EXAMPLES:
        uid = f"ngmdb-{ngmdb_id}-{label}"
        rec_path = release / f"ngmdb-{ngmdb_id}" / "sections" / f"{uid}.json"
        rec = json.loads(rec_path.read_text())
        if not rec.get("LicenceVerified"):
            raise SystemExit(f"{uid}: licence not verified; not an example")
        shutil.copy(rec_path, out / f"{name}.json")

        img = Image.open(release / f"ngmdb-{ngmdb_id}" / "images" / f"{uid}.png").convert("RGB")
        if img.width > WIDTH:
            img = img.resize((WIDTH, round(img.height * WIDTH / img.width)), Image.LANCZOS)
        img.save(out / f"{name}-printed.png", optimize=True)

        plots = sorted(glob.glob(str(OUT_DIR / str(ngmdb_id) / "*" / f"{label}.png")), key=lambda p: Path(p).stat().st_mtime)
        if not plots:
            raise SystemExit(f"{uid}: no check plot under {OUT_DIR / str(ngmdb_id)}")
        Image.open(plots[-1]).convert("RGB").save(out / f"{name}-extracted.png", optimize=True)

        qa = rec["QA"]
        print(f"{name}: {rec['Label']}, {qa.get('QAStatus')}, {len(rec['MapUnitPolys'])} polygons, "
              f"{rec['LengthMeters'] / 1000:.1f} km")


if __name__ == "__main__":
    main(Path(sys.argv[1]).expanduser() if len(sys.argv) > 1 else HOME / "release")
