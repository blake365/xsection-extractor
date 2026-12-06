"""Fetch sheets from openly downloadable sources listed in sources/sheets.json.

Every entry is verified in code: live fetch, %PDF magic, sha256 recorded.
Each sheet lands in its own directory (SHEETS_DIR/<ngmdb_id>/) as untrusted
input; nothing in that directory is ever executed or imported.
"""

import hashlib
import json
import sqlite3
from pathlib import Path

import httpx

from .config import SHEET_SOURCES, SHEETS_DIR


def load_sources() -> list[dict]:
    return json.loads(SHEET_SOURCES.read_text())


def source_for(ngmdb_id: int) -> dict | None:
    return next((s for s in load_sources() if s["ngmdb_id"] == ngmdb_id), None)


def fetch(conn: sqlite3.Connection, c: httpx.Client, src: dict, force: bool = False) -> Path:
    ngmdb_id = src["ngmdb_id"]
    existing = conn.execute(
        "SELECT path FROM sheets WHERE ngmdb_id = ? AND url = ? ORDER BY fetched_at DESC LIMIT 1",
        (ngmdb_id, src["url"]),
    ).fetchone()
    if existing and Path(existing["path"]).exists() and not force:
        return Path(existing["path"])

    dest_dir = SHEETS_DIR / str(ngmdb_id)
    dest_dir.mkdir(parents=True, exist_ok=True)
    tmp = dest_dir / "download.part"
    h = hashlib.sha256()
    with c.stream("GET", src["url"], headers={"Accept": "application/pdf"}) as resp:
        resp.raise_for_status()
        with tmp.open("wb") as f:
            for chunk in resp.iter_bytes(1 << 20):
                h.update(chunk)
                f.write(chunk)
    with tmp.open("rb") as f:
        if f.read(5) != b"%PDF-":
            tmp.unlink()
            raise RuntimeError(f"{src['url']} did not return a PDF")
    sha = h.hexdigest()
    path = dest_dir / f"{sha[:16]}.pdf"
    tmp.replace(path)
    conn.execute(
        """INSERT OR REPLACE INTO sheets (ngmdb_id, url, sha256, path, bytes, publisher, licence)
           VALUES (?,?,?,?,?,?,?)""",
        (ngmdb_id, src["url"], sha, str(path), path.stat().st_size,
         src.get("publisher"), src.get("licence")),
    )
    conn.commit()
    return path


def sheet_path(conn: sqlite3.Connection, ngmdb_id: int) -> tuple[Path, str]:
    row = conn.execute(
        "SELECT path, sha256 FROM sheets WHERE ngmdb_id = ? ORDER BY fetched_at DESC LIMIT 1",
        (ngmdb_id,),
    ).fetchone()
    if row is None:
        raise SystemExit(f"no sheet fetched for NGMDB {ngmdb_id}; run `bsgx fetch --id {ngmdb_id}`")
    return Path(row["path"]), row["sha256"]
