"""Fetch sheets from openly downloadable sources listed in sources/sheets.json.

Every entry is verified in code: live fetch, magic bytes, sha256 recorded.
Each sheet lands in its own directory (SHEETS_DIR/<ngmdb_id>/) as untrusted
input; nothing in that directory is ever executed or imported. ZIP members are
read by name and written under content-hash names, never extracted by path.
"""

import hashlib
import json
import sqlite3
import zipfile
from pathlib import Path

import httpx
import pymupdf

from .config import REPO_ROOT, SHEET_SOURCES, SHEETS_DIR

INVENTORY = REPO_ROOT / "sources" / "inventory.json"


def load_sources() -> list[dict]:
    return json.loads(SHEET_SOURCES.read_text())


def source_for(ngmdb_id: int) -> dict | None:
    return next((s for s in load_sources() if s["ngmdb_id"] == ngmdb_id), None)


def colour_managed(ngmdb_id: int) -> bool:
    """Whether a map's sheets are drawn with MuPDF's colour management, and
    the switch set that way for this process: on, unless its entry in
    sources/sheets.json says `"colour_management": "off"`.

    SIM-2832 (Crater Lake) says so. Drawn with it, one page of that map does
    not end: MuPDF sits in lcms2 building tone curves, at 20 MB of memory,
    and the map was stopped at 45 minutes at every check for want of its
    first picture. Without it each of its four sheets draws in seconds. It
    is not off for every map: 12 of the core set's 51 maps then draw in
    other colours (2026-12-16), and colours name units. Called wherever a
    map's sheets are opened (`sheet_files`); records say so on their plate."""
    managed = (source_for(ngmdb_id) or {}).get("colour_management") != "off"
    pymupdf.TOOLS.set_icc(managed)
    return managed


def sync_inventory(conn: sqlite3.Connection, ngmdb_id: int) -> None:
    """A map's NGMDB catalogue row, kept in sources/inventory.json for every
    map with a sheet, so that a clone can check a map without `inventory`:
    the state areas were filled from a census only one machine has
    (tools/state.py). A database without the row takes it from the file; a
    file without it takes it from the database."""
    rows = {r["ngmdb_id"]: r for r in json.loads(INVENTORY.read_text())} if INVENTORY.exists() else {}
    have = conn.execute("SELECT * FROM maps WHERE ngmdb_id = ?", (ngmdb_id,)).fetchone()
    if have is None and ngmdb_id in rows:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(maps)")}
        row = {k: v for k, v in rows[ngmdb_id].items() if k in cols}
        conn.execute(f"INSERT INTO maps ({','.join(row)}) VALUES ({','.join('?' * len(row))})", list(row.values()))
        conn.commit()
    elif have is not None and ngmdb_id not in rows:
        rows[ngmdb_id] = {k: have[k] for k in have.keys() if k != "updated_at"}
        INVENTORY.write_text("[\n" + ",\n".join(json.dumps(rows[i], ensure_ascii=False) for i in sorted(rows))
                             + "\n]\n")


def _record(conn, ngmdb_id, src, sha, path: Path, member: str | None) -> None:
    conn.execute(
        """INSERT OR REPLACE INTO sheets
           (ngmdb_id, url, sha256, path, bytes, publisher, licence, member)
           VALUES (?,?,?,?,?,?,?,?)""",
        (ngmdb_id, src["url"], sha, str(path), path.stat().st_size,
         src.get("publisher"), src.get("licence"), member),
    )


def fetch(conn: sqlite3.Connection, c: httpx.Client, src: dict, force: bool = False) -> list[Path]:
    """Download one source; returns the PDF(s) it yields.

    A source with `urls` (several plates published as separate PDFs, like the
    USGS folios' map and structure-section sheets) is fetched file by file.
    Its `text` (the pamphlet published with the plates) is fetched beside
    them and kept apart (`fetch_text`): it is read for the legend only.
    """
    sync_inventory(conn, src["ngmdb_id"])
    for url in src.get("text") or []:
        fetch_text(conn, c, src["ngmdb_id"], url, force)
    src = {k: v for k, v in src.items() if k != "text"}
    if "urls" in src:
        out = []
        for url in src["urls"]:
            part = {k: v for k, v in src.items() if k != "urls"} | {"url": url}
            out += fetch(conn, c, part, force)
        conn.execute("UPDATE sheets SET member = substr(url, length(rtrim(url, replace(url, '/', ''))) + 1) "
                     "WHERE ngmdb_id = ? AND member IS NULL", (src["ngmdb_id"],))
        conn.commit()
        return out
    ngmdb_id = src["ngmdb_id"]
    existing = conn.execute(
        "SELECT path FROM sheets WHERE ngmdb_id = ? AND url = ?", (ngmdb_id, src["url"])
    ).fetchall()
    if existing and all(Path(r["path"]).exists() for r in existing) and not force:
        return [Path(r["path"]) for r in existing]

    dest_dir = SHEETS_DIR / str(ngmdb_id)
    dest_dir.mkdir(parents=True, exist_ok=True)
    tmp = dest_dir / "download.part"
    h = hashlib.sha256()
    with c.stream("GET", src["url"], headers={"Accept": "application/pdf, application/zip"}) as resp:
        resp.raise_for_status()
        with tmp.open("wb") as f:
            for chunk in resp.iter_bytes(1 << 20):
                h.update(chunk)
                f.write(chunk)
    sha = h.hexdigest()
    with tmp.open("rb") as f:
        magic = f.read(5)

    if src.get("format") == "zip":
        if magic[:2] != b"PK":
            tmp.unlink()
            raise RuntimeError(f"{src['url']} did not return a ZIP")
        archive = dest_dir / f"{sha[:16]}.zip"
        tmp.replace(archive)
        pdfs = []
        with zipfile.ZipFile(archive) as z:
            for info in z.infolist():
                if info.is_dir() or not info.filename.lower().endswith(".pdf"):
                    continue
                data = z.read(info)
                if not data.startswith(b"%PDF-"):
                    continue
                msha = hashlib.sha256(data).hexdigest()
                path = dest_dir / f"{msha[:16]}.pdf"
                path.write_bytes(data)
                _record(conn, ngmdb_id, src, msha, path, info.filename)
                pdfs.append(path)
        conn.commit()
        if not pdfs:
            raise RuntimeError(f"{src['url']}: no PDFs inside the ZIP")
        return pdfs

    if magic != b"%PDF-":
        tmp.unlink()
        raise RuntimeError(f"{src['url']} did not return a PDF")
    path = dest_dir / f"{sha[:16]}.pdf"
    tmp.replace(path)
    _record(conn, ngmdb_id, src, sha, path, None)
    conn.commit()
    return [path]


def fetch_text(conn: sqlite3.Connection, c: httpx.Client, ngmdb_id: int, url: str, force: bool = False) -> Path:
    """Download a map's text, a PDF, into SHEETS_DIR/<ngmdb_id>/text/ (not
    among its sheets, which are searched for sections: a report's letter-size
    pages were taken for plates, OF-2001-438)."""
    row = conn.execute("SELECT path FROM texts WHERE ngmdb_id = ? AND url = ?", (ngmdb_id, url)).fetchone()
    if row and Path(row["path"]).exists() and not force:
        return Path(row["path"])
    dest_dir = SHEETS_DIR / str(ngmdb_id) / "text"
    dest_dir.mkdir(parents=True, exist_ok=True)
    tmp = dest_dir / "download.part"
    h = hashlib.sha256()
    with c.stream("GET", url, headers={"Accept": "application/pdf"}) as resp:
        resp.raise_for_status()
        with tmp.open("wb") as f:
            for chunk in resp.iter_bytes(1 << 20):
                h.update(chunk)
                f.write(chunk)
    with tmp.open("rb") as f:
        if f.read(5) != b"%PDF-":
            tmp.unlink()
            raise RuntimeError(f"{url} did not return a PDF")
    sha = h.hexdigest()
    path = dest_dir / f"{sha[:16]}.pdf"
    tmp.replace(path)
    conn.execute("INSERT OR REPLACE INTO texts (ngmdb_id, url, sha256, path, bytes) VALUES (?,?,?,?,?)",
                 (ngmdb_id, url, sha, str(path), path.stat().st_size))
    conn.commit()
    return path


def text_files(conn: sqlite3.Connection, ngmdb_id: int) -> list[tuple[Path, str]]:
    """The map's text, as fetched: (path, sha256)."""
    rows = conn.execute("SELECT path, sha256 FROM texts WHERE ngmdb_id = ? ORDER BY url", (ngmdb_id,)).fetchall()
    return [(Path(r["path"]), r["sha256"]) for r in rows if Path(r["path"]).exists()]


def sheet_files(conn: sqlite3.Connection, ngmdb_id: int) -> list[tuple[Path, str, str | None]]:
    """Every PDF fetched for a map: (path, sha256, ZIP member name or None)."""
    rows = conn.execute(
        "SELECT path, sha256, member FROM sheets WHERE ngmdb_id = ? ORDER BY member, path",
        (ngmdb_id,),
    ).fetchall()
    if not rows:
        raise SystemExit(f"no sheet fetched for NGMDB {ngmdb_id}; run `bsgx fetch --id {ngmdb_id}`")
    colour_managed(ngmdb_id)
    return [(Path(r["path"]), r["sha256"], r["member"]) for r in rows]
