"""Work through a state's maps in the order of its census worklist.

    uv run python tools/state.py area WA           # the state's maps with sections into the pipeline's database
    uv run python tools/state.py next WA           # the next five maps to add, and their files
    uv run python tools/state.py next WA --n 8
    uv run python tools/state.py add WA            # add the next five to sources/sheets.json and fetch them

`area` copies every map with a cross section that the census files under the
state from census.db into bsgx.db and writes `areas/<state>.json`, so `bsgx
status --area washington` and `tools/recheck.py --area washington` work. The
census already has what `bsgx inventory` would ask NGMDB for.

`next` reads `census/<ST>.csv` from the top: USGS maps for which the
Publications Warehouse lists a plate file or an index page with files
(`tools/census.py files`), that are the newest edition of their quadrangle
and are not yet in `sources/sheets.json` or `sources/unavailable.json`.

`add` writes a `sources/sheets.json` entry for each of them with every PDF
the Warehouse lists, fetches the files, and notes each one's page size. A
person still looks at the entry: `bsgx inspect --id` says what the files are.
Then `uv run python tools/recheck.py --ids <ids>` checks them, and
`uv run python tools/census.py report` brings the worklist up to date.
"""

import csv
import datetime
import json
import re
import sqlite3
import sys

import pymupdf

from bsgx import db
from bsgx.config import AREAS_DIR, HOME, REPO_ROOT, SHEET_SOURCES
from bsgx.http import client
from bsgx.ngmdb import edition_key
from bsgx.sources import fetch

sys.path.insert(0, str(REPO_ROOT / "tools"))
from census import STATES, _states, series_kind  # noqa: E402

CENSUS_DB = HOME / "census.db"
SHORT = {"Professional Paper": "PP", "Water-Supply Paper": "WSP", "Geologic Atlas of the United States Folio": "Folio"}


def slug(st: str) -> str:
    return STATES[st].lower().replace(" ", "")


def area(st: str) -> None:
    cen = sqlite3.connect(CENSUS_DB)
    cen.row_factory = sqlite3.Row
    maps = [m for m in cen.execute("SELECT * FROM census WHERE has_xsec = 1 ORDER BY ngmdb_id") if st in _states(m)]
    conn = db.connect()
    for m in maps:
        conn.execute(
            """INSERT INTO maps (ngmdb_id, title, authors, publisher, series, year, scale,
                                 north, south, east, west, has_gis, maptypes, has_xsec, edition_key, updated_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,1,?, datetime('now'))
               ON CONFLICT(ngmdb_id) DO UPDATE SET
                 title=excluded.title, authors=excluded.authors, publisher=excluded.publisher,
                 series=excluded.series, year=excluded.year, scale=excluded.scale,
                 north=excluded.north, south=excluded.south, east=excluded.east, west=excluded.west,
                 has_gis=excluded.has_gis, maptypes=COALESCE(excluded.maptypes, maps.maptypes),
                 has_xsec=1, edition_key=excluded.edition_key, updated_at=datetime('now')""",
            (m["ngmdb_id"], m["title"] or "", m["authors"], m["publisher"], (m["series"] or "").strip() or None,
             m["year"], m["scale"], m["north"], m["south"], m["east"], m["west"], m["has_gis"], m["maptypes"],
             edition_key(m["title"] or "")))
        conn.execute("INSERT OR IGNORE INTO area_maps (area, ngmdb_id) VALUES (?, ?)", (slug(st), m["ngmdb_id"]))
    conn.commit()
    box = [m for m in maps if None not in (m["west"], m["south"], m["east"], m["north"])]
    path = AREAS_DIR / f"{slug(st)}.json"
    path.write_text(json.dumps({
        "slug": slug(st), "name": f"{STATES[st]}, the whole state", "state": st,
        "bbox": [min(m["west"] for m in box), min(m["south"] for m in box),
                 max(m["east"] for m in box), max(m["north"] for m in box)],
        "notes": f"Every map the census files under {STATES[st]} with a cross section ({len(maps)} on "
                 f"{datetime.date.today().isoformat()}), put into the pipeline's database by `tools/state.py area {st}` "
                 f"from census.db. Not a held-out set: maps are added in the order of census/{st}.csv and worked on "
                 "as they come. The box is what those maps cover; `bsgx inventory` on it would bring in the "
                 "neighbouring states' maps too, and is not how this area is filled.",
    }, indent=2) + "\n")
    print(f"{STATES[st]}: {len(maps)} maps with sections in area '{slug(st)}'; wrote {path.relative_to(REPO_ROOT)}")


def _short(series: str) -> str:
    """'Miscellaneous Investigations Series Map I-1311' -> 'I-1311'; 'Professional Paper 444' -> 'PP 444'."""
    s = (series or "").strip()
    code = re.search(r"\b[A-Z]{1,3}-[\dA-Za-z\-]+$", s)
    if code and not s.startswith("Geologic Atlas"):
        return code.group(0)
    kind = series_kind(s)
    return (SHORT.get(kind, kind) + " " + s[len(kind):].strip().removeprefix("GF-")).strip()


def _natural(url: str) -> list:
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", url.rsplit("/", 1)[-1].lower())]


def candidates(st: str) -> list[dict]:
    have = {s["ngmdb_id"] for s in json.loads(SHEET_SOURCES.read_text())}
    have |= {u["ngmdb_id"] for u in json.loads((REPO_ROOT / "sources" / "unavailable.json").read_text())}
    cen = sqlite3.connect(CENSUS_DB)
    cen.row_factory = sqlite3.Row
    out = []
    with open(REPO_ROOT / "census" / f"{st}.csv", newline="") as f:
        for row in csv.DictReader(f):
            i = int(row["ngmdb_id"])
            if row["owner"] != "USGS" or i in have or row["newest_edition"] != "1":
                continue
            p = cen.execute("SELECT * FROM pubs WHERE ngmdb_id = ?", (i,)).fetchone()
            if not p or p["status"] not in ("plate", "index page"):
                continue
            pdfs = sorted({u for u in json.loads(p["files"]) if u.lower().endswith(".pdf")}, key=_natural)
            if pdfs:
                out.append(row | {"pdfs": pdfs, "other": [u for u in json.loads(p["files"]) if u not in pdfs],
                                  "from": p["status"]})
    return out


def show(st: str, n: int) -> list[dict]:
    todo = candidates(st)
    print(f"{STATES[st]}: {len(todo)} USGS maps with a listed plate still to add; the next {min(n, len(todo))}:")
    for r in todo[:n]:
        print(f"  {r['ngmdb_id']:>6}  {_short(r['series']):18} {r['year']}  1:{int(r['scale']):,}  {r['title'][:70]}")
        for u in r["pdfs"]:
            print(f"            {u}")
        if r["other"]:
            print(f"            (not PDFs, left out: {', '.join(u.rsplit('/', 1)[-1] for u in r['other'])})")
    return todo[:n]


def add(st: str, n: int) -> None:
    conn = db.connect()
    today = datetime.date.today().isoformat()
    added = []
    with client(timeout=300) as c:
        for r in show(st, n):
            i = int(r["ngmdb_id"])
            if not conn.execute("SELECT 1 FROM maps WHERE ngmdb_id = ?", (i,)).fetchone():
                raise SystemExit(f"{i} is not in the pipeline's database; run `tools/state.py area {st}` first")
            entry = {"ngmdb_id": i, "label": f"USGS {_short(r['series'])}, {r['title'][:80]} ({r['year']})"}
            entry |= {"url": r["pdfs"][0]} if len(r["pdfs"]) == 1 else {"urls": r["pdfs"]}
            entry |= {"publisher": "U.S. Geological Survey", "licence": "public domain (USGS)"}
            try:
                paths = fetch(conn, c, entry)
            except Exception as e:   # a dead link, or a file that is not a PDF: leave the map out and say so
                print(f"  {i}: not added, {e}")
                conn.execute("DELETE FROM sheets WHERE ngmdb_id = ?", (i,))
                conn.commit()
                continue
            sizes = []
            for url, path in zip(r["pdfs"], paths):
                with pymupdf.open(path) as doc:
                    w, h = doc[0].rect.width / 72, doc[0].rect.height / 72
                    sizes.append(f"{url.rsplit('/', 1)[-1]} {w:.0f} x {h:.0f} in"
                                 + (f", {len(doc)} pages" if len(doc) > 1 else ""))
            what = "plates" if r["from"] == "plate" else "files from the map's index page"
            entry["notes"] = (f"{STATES[st]}, in the order of census/{st}.csv ({today}). Pubs Warehouse {what}, "
                              f"all {len(r['pdfs'])} PDFs as listed ({'; '.join(sizes)}). 1:{int(r['scale']):,}.")
            srcs = json.loads(SHEET_SOURCES.read_text())
            srcs.append(entry)
            SHEET_SOURCES.write_text(json.dumps(srcs, indent=1, ensure_ascii=False) + "\n")
            mb = sum(p.stat().st_size for p in paths) / 1e6
            added.append(i)
            print(f"  {i}: added, {len(paths)} file(s), {mb:.0f} MB: {'; '.join(sizes)}")
    print(f"added {len(added)}: uv run python tools/recheck.py --ids {' '.join(map(str, added))}")


if __name__ == "__main__":
    args = sys.argv[1:]
    n = int(args[args.index("--n") + 1]) if "--n" in args else 5
    if len(args) >= 2 and args[0] in ("area", "next", "add") and args[1].upper() in STATES:
        {"area": lambda: area(args[1].upper()), "next": lambda: show(args[1].upper(), n),
         "add": lambda: add(args[1].upper(), n)}[args[0]]()
    else:
        raise SystemExit(__doc__)
