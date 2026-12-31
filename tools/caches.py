"""Share the readings a check depends on: pack them, or take a pack in.

    uv run python tools/caches.py export [--out FILE.zip]   # the public-domain maps' readings
    uv run python tools/caches.py import FILE.zip           # another machine's, into ~/bsg-cross

What a check finds on a sheet depends on what Tesseract and the vision model
read on it, and what the drawing classifier said of its sections, all cached
under ~/bsg-cross/cache by what was read (`ocr/`, `ocr_region/`, `vision/`,
`classify/`), and for some maps on the survey grid BLM's service gave (`plss/`). Another machine with another Tesseract,
or asking the model again, reads some sheets differently, so a reviewer's
verdicts made there can stop counting here (review.py, `stale`). A whole-map
check lists the readings it used in out/<ngmdb_id>/caches.json
(src/bsgx/caches.py); `export` packs those of every map in
sources/sheets.json whose license is verified, with each map's NGMDB
inventory row so that `check` can run on it without `inventory`. With the
pack taken in, BSGX_VISION=cache and (where the pack has classifier replies)
BSGX_CLASSIFIER=cache, `check` asks no model anything and reads those maps
as the machine that made the pack did (CONTRIBUTING.md).

Nothing from a sheet whose license is unverified goes in: the replies are
readings of the sheet. Import takes only cache files, under the names a
cache gives them, and never replaces a reading already there.
"""

import argparse
import datetime
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bsgx import db  # noqa: E402
from bsgx.config import CACHE_DIR, DB_PATH, HOME, OUT_DIR, REPO_ROOT  # noqa: E402
from bsgx.publish import UNVERIFIED  # noqa: E402
from bsgx.sources import load_sources  # noqa: E402

HOME_FOLDER = re.compile(rb"/(?:Users|home)/[^/\s\"'`\\]+")      # in a few replies, that name the file they were shown: nobody else's business
CACHED = re.compile(r"^cache/((?:vision|ocr|ocr_region|classify|plss)(?:/at)?/[0-9a-f]{16,40}(?:\.json)?)$")
README = """# xsection-extractor: readings of the public-domain maps

What Tesseract and the vision model read on the sheets of the maps listed in
manifest.json, as the machine that made this pack read them, and each map's
NGMDB inventory row. Take it in with

    uv run python tools/caches.py import {name}

then check a map with BSGX_VISION=cache: the model is asked nothing, and the
map is read as it was here. See CONTRIBUTING.md in the repository.

The replies are readings of USGS publications in the public domain; `plss/` is
the federal survey grid about some of the maps, as BLM's service gave it.
"""


def commit() -> str:
    out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO_ROOT, capture_output=True, text=True)
    return out.stdout.strip() or "unknown"


def export(out: Path, only: list[int] | None = None) -> None:
    conn = db.connect()
    public = sorted({s["ngmdb_id"] for s in load_sources() if s.get("licence") not in UNVERIFIED
                     and (not only or s["ngmdb_id"] in only)})
    held = sorted({s["ngmdb_id"] for s in load_sources() if s.get("licence") in UNVERIFIED})
    aside = {m["ngmdb_id"] for m in json.loads((REPO_ROOT / "sources" / "set_aside.json").read_text())}
    # A map with nothing to find on it may never have been checked: there is nothing read of it to share.
    never = {i for i in public if i in aside and not (OUT_DIR / str(i) / "caches.json").exists()}
    public = [i for i in public if i not in never]
    files: set[str] = set()
    unchecked = []
    for ngmdb_id in public:
        listed = OUT_DIR / str(ngmdb_id) / "caches.json"
        if not listed.exists():
            unchecked.append(ngmdb_id)
            continue
        files |= set(json.loads(listed.read_text()))
    if unchecked:
        raise SystemExit(f"{len(unchecked)} public map(s) have no list of the readings they use; check them "
                         f"first (tools/recheck.py --ids {' '.join(map(str, unchecked))})")
    gone = sorted(f for f in files if not (CACHE_DIR / f).exists())
    files -= set(gone)
    maps = [dict(r) for r in conn.execute(
        f"SELECT * FROM maps WHERE ngmdb_id IN ({','.join('?' * len(public))})", public)]
    areas = [dict(r) for r in conn.execute(
        f"SELECT * FROM area_maps WHERE ngmdb_id IN ({','.join('?' * len(public))})", public)]
    manifest = {"made": datetime.date.today().isoformat(), "software": f"xsection-extractor ({commit()})",
                "vision": "claude-cli:sonnet, effort high (bodies traced since 2026-12-25: medium)", "maps": public, "files": len(files),
                "held_out_unverified_license": len(held)}
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr("README.md", README.format(name=out.name))
        z.writestr("manifest.json", json.dumps(manifest, indent=1))
        z.writestr("inventory.json", json.dumps({"maps": maps, "area_maps": areas}))
        for f in sorted(files):
            z.writestr(f"cache/{f}", HOME_FOLDER.sub(b"~", (CACHE_DIR / f).read_bytes()))
    kinds: dict[str, int] = {}
    for f in files:
        kinds[f.split("/")[0]] = kinds.get(f.split("/")[0], 0) + 1
    print(f"{out}: {len(public)} maps, {len(files)} readings ({', '.join(f'{k} {v}' for k, v in sorted(kinds.items()))}), "
          f"{out.stat().st_size / 1e6:.0f} MB; {len(held)} map(s) left out for an unverified license"
          + (f"; {len(never)} set aside with nothing to find and never checked" if never else "")
          + (f"; {len(gone)} listed reading(s) no longer in the cache" if gone else ""))


def take_in(pack: Path) -> None:
    with zipfile.ZipFile(pack) as z:
        names = z.namelist()
        odd = [n for n in names if n not in ("README.md", "manifest.json", "inventory.json") and not CACHED.match(n)]
        if odd:
            raise SystemExit(f"{pack} holds files that are not readings: {odd[:5]}; nothing taken in")
        new = kept = 0
        for n in names:
            m = CACHED.match(n)
            if not m:
                continue
            dest = CACHE_DIR / m.group(1)
            if dest.exists():
                kept += 1
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(z.read(n))
            new += 1
        inv = json.loads(z.read("inventory.json")) if "inventory.json" in names else {"maps": [], "area_maps": []}
    conn = db.connect()
    cols = {r[1] for r in conn.execute("PRAGMA table_info(maps)")}
    added = 0
    for row in inv["maps"]:
        row = {k: v for k, v in row.items() if k in cols}
        if "ngmdb_id" not in row:
            continue
        cur = conn.execute(f"INSERT OR IGNORE INTO maps ({','.join(row)}) VALUES ({','.join('?' * len(row))})",
                           list(row.values()))
        added += cur.rowcount
    for row in inv["area_maps"]:
        conn.execute("INSERT OR IGNORE INTO area_maps (area, ngmdb_id) VALUES (?, ?)", (row["area"], row["ngmdb_id"]))
    conn.commit()
    print(f"{pack.name}: {new} reading(s) taken in, {kept} already here; {added} map(s) added to the inventory "
          f"in {DB_PATH}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    ex = sub.add_parser("export", help="pack the public-domain maps' readings")
    ex.add_argument("--out", type=Path, default=HOME / "dist" / "xsection-extractor-cache.zip")
    ex.add_argument("--ids", type=int, nargs="*", help="only these maps (default: every public one)")
    im = sub.add_parser("import", help="take a pack in")
    im.add_argument("pack", type=Path)
    a = ap.parse_args()
    export(a.out, a.ids) if a.cmd == "export" else take_in(a.pack)


if __name__ == "__main__":
    main()
