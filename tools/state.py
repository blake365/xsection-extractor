"""Work through a state's maps, newest first.

    uv run python tools/state.py area WA           # the state's maps with sections into the pipeline's database
    uv run python tools/state.py next WA           # the next five maps to add, and their files
    uv run python tools/state.py next WA --n 8
    uv run python tools/state.py add WA            # add the next five to sources/sheets.json and fetch them
    uv run python tools/state.py run WA --batches 3   # add five, check them, and again: three batches in a row
    uv run python tools/state.py look 20846 23518  # one picture of those maps' check plots and one of their plates

`area` copies every map with a cross section that the census files under the
state from census.db into bsgx.db and writes `areas/<state>.json`, so `bsgx
status --area washington` and `tools/recheck.py --area washington` work. The
census already has what `bsgx inventory` would ask NGMDB for.

`next` reads `census/<ST>.csv`: USGS maps for which the Publications
Warehouse lists a plate file or an index page with files (`tools/census.py
files`), that are the newest edition of their quadrangle and are not yet in
`sources/sheets.json`, `sources/unavailable.json` or
`sources/set_aside.json`. The newest map comes
first (Blake, 2026-12-09); maps of one year come in the worklist's order.

`add` writes a `sources/sheets.json` entry for each of them with every PDF
the Warehouse lists (for a folio, its areal-geology and structure-section
sheets), fetches the files, and notes each one's page size. A
person still looks at the entry: `bsgx inspect --id` says what the files are.
Then `uv run python tools/recheck.py --ids <ids>` checks them, and
`uv run python tools/census.py report` brings the worklist up to date.

`run` does `add` and the check for one batch after another and prints what
each cost: megabytes fetched, minutes, and vision calls (replies added to
the cache). It stops when the vision usage limit is hit. Each batch's line
is also kept in ~/bsg-cross/cache/states/<ST>.jsonl. `--workers` and
`--memory` are given on to tools/recheck.py, for a run beside other work.

`look` writes two pictures to ~/bsg-cross/cache/states/: the check plots of
the maps' sections, and the first page of each of their plates.
"""

import csv
import datetime
import json
import re
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import pymupdf

from bsgx import db
from bsgx.config import AREAS_DIR, CACHE_DIR, HOME, REPO_ROOT, SHEET_SOURCES
from bsgx.http import client
from bsgx.ngmdb import edition_key
from bsgx.plate import open_sheet
from bsgx.sources import fetch, fetch_text

sys.path.insert(0, str(REPO_ROOT / "tools"))
from census import STATES, _states, series_kind  # noqa: E402

CENSUS_DB = HOME / "census.db"
TEXT_MAX_MB = 40      # a map's text bigger than this (a whole Professional Paper) is not fetched for its legend


def _documents(index_id: str | None) -> list[str]:
    """The PDFs the Publications Warehouse lists as a publication's document
    (its pamphlet or report), from the record the census cached."""
    f = CACHE_DIR / "pubs" / f"{index_id}.json"
    if not index_id or not f.exists():
        return []
    return [ln["url"] for ln in json.loads(f.read_text()).get("links") or []
            if (ln.get("type") or {}).get("text") == "Document" and (ln.get("url") or "").lower().endswith(".pdf")]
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
                 "neighboring states' maps too, and is not how this area is filled.",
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
    have |= {u["ngmdb_id"] for u in json.loads((REPO_ROOT / "sources" / "set_aside.json").read_text())}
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
            if row["series"].startswith("Geologic Atlas") and any("area" in u.rsplit("/", 1)[-1] for u in pdfs):
                # a folio: the areal-geology sheet and the structure-section sheet, as for the other folios;
                # its topography and economic-geology sheets carry no section
                pdfs = [u for u in pdfs if "area" in u.rsplit("/", 1)[-1] or "structure" in u.rsplit("/", 1)[-1]]
            if pdfs:
                out.append(row | {"pdfs": pdfs, "other": [u for u in json.loads(p["files"]) if u not in pdfs],
                                  "from": p["status"], "docs": _documents(p["index_id"])})
    return sorted(out, key=lambda r: -int(r["year"] or 0))    # stable: one year's maps stay in worklist order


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


def add(st: str, n: int) -> list[int]:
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
            sizes, left_out = [], []
            r["other_text"] = []
            for url, path in zip(list(r["pdfs"]), paths):
                name = url.rsplit("/", 1)[-1]
                with open_sheet(path) as doc:
                    w, h = doc[0].rect.width / 72, doc[0].rect.height / 72
                    longest = max(max(pg.rect.width, pg.rect.height) for pg in doc) / 72
                    pages = len(doc)
                # an index page links the pamphlet and the readme beside the sheets: pages of text, no plate
                if r["from"] == "index page" and len(r["pdfs"]) > 1 and longest <= 17 and (pages > 1 or "readme" in name.lower()):
                    left_out.append(f"{name}, {pages} page(s) of {w:.0f} x {h:.0f} in")
                    if "readme" not in name.lower():
                        r["other_text"].append(url)
                    r["pdfs"].remove(url)
                    conn.execute("DELETE FROM sheets WHERE ngmdb_id = ? AND url = ?", (i, url))
                    path.unlink(missing_ok=True)
                    continue
                sizes.append(f"{name} {w:.0f} x {h:.0f} in" + (f", {pages} pages" if pages > 1 else ""))
            conn.commit()
            paths = [Path(row[0]) for row in conn.execute("SELECT path FROM sheets WHERE ngmdb_id = ?", (i,))]
            entry.pop("url", None), entry.pop("urls", None)
            # the map's text (its pamphlet), read for the legend where no plate has one (bsgx.maptext)
            texts = []
            for url in dict.fromkeys(r["docs"] + [u for u in r["other_text"]]):
                try:
                    size = int(c.head(url, follow_redirects=True).headers.get("content-length") or 0)
                    if size <= TEXT_MAX_MB * 1e6:
                        fetch_text(conn, c, i, url)
                        texts.append(url)
                    else:
                        print(f"  {i}: its text {url.rsplit('/', 1)[-1]} is {size / 1e6:.0f} MB, not fetched")
                except Exception as e:   # a dead link: the map goes in without it
                    print(f"  {i}: its text {url} not fetched, {e}")
            entry = {"ngmdb_id": i, "label": entry["label"]} | \
                ({"url": r["pdfs"][0]} if len(r["pdfs"]) == 1 else {"urls": r["pdfs"]}) | \
                ({"text": texts} if texts else {}) | \
                {"publisher": entry["publisher"], "licence": entry["licence"]}
            what = "plates" if r["from"] == "plate" else "files from the map's index page"
            which = f"all {len(r['pdfs'])} PDFs as listed" if not r["series"].startswith("Geologic Atlas") else \
                "the areal-geology and structure-section sheets, as for the other folios"
            if left_out:
                which = f"the {len(r['pdfs'])} with a sheet in them"
            entry["notes"] = (f"{STATES[st]}, newest first ({today}). Pubs Warehouse {what}, "
                              f"{which} ({'; '.join(sizes)})"
                              + (f"; left out as text: {'; '.join(left_out)}" if left_out else "")
                              + f". 1:{int(r['scale']):,}.")
            srcs = json.loads(SHEET_SOURCES.read_text())
            srcs.append(entry)
            SHEET_SOURCES.write_text(json.dumps(srcs, indent=1, ensure_ascii=False) + "\n")
            mb = sum(p.stat().st_size for p in paths) / 1e6
            added.append(i)
            print(f"  {i}: added, {len(paths)} file(s), {mb:.0f} MB: {'; '.join(sizes)}")
    print(f"added {len(added)}: uv run python tools/recheck.py --ids {' '.join(map(str, added))}")
    return added


def run(st: str, n: int, batches: int, limits: list[str]) -> None:
    log = CACHE_DIR / "states" / f"{st}.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    vision = CACHE_DIR / "vision"
    for b in range(batches):
        if not candidates(st):
            print(f"{STATES[st]}: nothing left to add")
            return
        calls = len(list(vision.glob("*.json")))
        start = time.time()
        ids = add(st, n)
        if not ids:
            continue
        conn = db.connect()
        mb = conn.execute(f"SELECT sum(bytes) FROM sheets WHERE ngmdb_id IN ({','.join('?' * len(ids))})", ids).fetchone()[0] / 1e6
        plates = conn.execute(f"SELECT count(*) FROM sheets WHERE ngmdb_id IN ({','.join('?' * len(ids))})", ids).fetchone()[0]
        out = subprocess.run([sys.executable, str(REPO_ROOT / "tools" / "recheck.py"), "--ids", *map(str, ids), *limits],
                             capture_output=True, text=True)
        text = out.stdout + out.stderr
        print(text, flush=True)
        line = {"date": datetime.date.today().isoformat(), "ids": ids, "files": plates, "mb": round(mb),
                "minutes": round((time.time() - start) / 60, 1), "vision_calls": len(list(vision.glob("*.json"))) - calls,
                "summary": (re.findall(r"^\d+ section\(s\) changed.*$", text, re.M) or [""])[-1]}
        with log.open("a") as f:
            f.write(json.dumps(line) + "\n")
        print(f"batch {b + 1} of {batches}: {json.dumps(line)}", flush=True)
        if "vision usage limit hit" in text:
            print("stopped: the vision usage limit was hit; run the limited maps again after the reset")
            return


def look(ids: list[int]) -> None:
    from PIL import Image
    conn = db.connect()
    out = CACHE_DIR / "states"
    out.mkdir(parents=True, exist_ok=True)
    marks = ",".join("?" * len(ids))

    def stack(ims: list, cols: int, path: Path) -> None:
        if not ims:
            return
        w, h = max(i.width for i in ims), max(i.height for i in ims)
        rows = -(-len(ims) // cols)
        sheet = Image.new("RGB", (w * cols, h * rows), "white")
        for k, im in enumerate(ims):
            sheet.paste(im, ((k % cols) * w, (k // cols) * h))
        sheet.save(path)
        print(f"{path}  {sheet.size[0]} x {sheet.size[1]}, {len(ims)} picture(s)")

    plots = []
    for r in conn.execute(f"SELECT s.*, m.series FROM sections s JOIN maps m USING (ngmdb_id) "
                          f"WHERE ngmdb_id IN ({marks}) ORDER BY ngmdb_id, label", ids):
        rec = json.loads(Path(r["record_path"]).read_text()) if Path(r["record_path"]).exists() else {}
        q, t = rec.get("qa", {}), rec.get("trace", {}) or {}
        fit = f"r={q['corr_at_best_offset']:.3f} RMSE {q['rmse_at_best_offset_ft']:.0f} ft @ {q['best_offset_m']:+.0f} m" \
            if q.get("corr_at_best_offset") is not None else ""
        print(f"  {r['ngmdb_id']:>6} {_short(r['series']):16} {r['label']:3} {r['status']:12} {rec.get('plate', {}).get('kind', ''):7}"
              f"{t.get('method') or '-':34} {fit}  polygons {len(rec.get('polygons', []))}")
        png = Path(r["record_path"]).with_suffix(".png")
        if png.exists() and r["status"] != "needs_trace":
            im = Image.open(png).convert("RGB")
            im.thumbnail((900, 420))
            plots.append(im)
    stack(plots, 2, out / f"plots-{ids[0]}.png")
    plates = []
    for r in conn.execute(f"SELECT * FROM sheets WHERE ngmdb_id IN ({marks}) ORDER BY ngmdb_id, member, path", ids):
        with open_sheet(r["path"]) as doc:
            for page in list(doc)[:1]:
                z = 760 / max(page.rect.width, page.rect.height)
                pm = page.get_pixmap(matrix=pymupdf.Matrix(z, z))
                plates.append(Image.frombytes("RGB", (pm.width, pm.height), pm.samples))
                print(f"  plate {len(plates):2}: {r['ngmdb_id']} {r['member'] or Path(r['url']).name}, "
                      f"{page.rect.width / 72:.0f} x {page.rect.height / 72:.0f} in, {len(doc)} page(s)")
    for k in range(0, len(plates), 6):
        stack(plates[k:k + 6], 3, out / f"plates-{ids[0]}-{k // 6 + 1}.png")


if __name__ == "__main__":
    args = sys.argv[1:]
    n = int(args[args.index("--n") + 1]) if "--n" in args else 5
    batches = int(args[args.index("--batches") + 1]) if "--batches" in args else 1
    limits = [a for o in ("--workers", "--memory") if o in args for a in (o, args[args.index(o) + 1])]     # recheck.py's
    if len(args) >= 2 and args[0] == "look":
        look([int(a) for a in args[1:]])
    elif len(args) >= 2 and args[0] in ("area", "next", "add", "run") and args[1].upper() in STATES:
        {"area": lambda: area(args[1].upper()), "next": lambda: show(args[1].upper(), n),
         "add": lambda: add(args[1].upper(), n), "run": lambda: run(args[1].upper(), n, batches, limits)}[args[0]]()
    else:
        raise SystemExit(__doc__)
