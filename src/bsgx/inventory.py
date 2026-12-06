"""Step 1: which published maps cover an area, and which of them carry cross sections."""

import json
import sqlite3

import httpx

from .config import AREAS_DIR, MAX_DETAIL_SCALE
from .ngmdb import edition_key, maps_in_bbox, sheet_maptypes


def load_area(slug: str) -> dict:
    path = AREAS_DIR / f"{slug}.json"
    if not path.exists():
        known = ", ".join(sorted(p.stem for p in AREAS_DIR.glob("*.json")))
        raise SystemExit(f"unknown area {slug!r}; known: {known}")
    return json.loads(path.read_text())


def _int(v) -> int | None:
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _float(v) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def is_detailed(scale: int | None) -> bool:
    return scale is not None and 0 < scale <= MAX_DETAIL_SCALE


def run(conn: sqlite3.Connection, c: httpx.Client, area: dict) -> dict:
    w, s, e, n = area["bbox"]
    stats = {"maps": 0, "detailed": 0, "with_xsec": 0}
    for m in maps_in_bbox(c, w, s, e, n):
        stats["maps"] += 1
        ngmdb_id = int(m["id"])
        scale = _int(m.get("scale"))
        maptypes = None
        has_xsec = None
        if is_detailed(scale):
            stats["detailed"] += 1
            maptypes = "; ".join(t for t in sheet_maptypes(c, ngmdb_id) if t)
            has_xsec = int("cross section" in maptypes)
            stats["with_xsec"] += has_xsec
        conn.execute(
            """INSERT INTO maps (ngmdb_id, title, authors, publisher, series, year, scale,
                                 north, south, east, west, in_mosaic, has_gis, maptypes,
                                 has_xsec, edition_key, updated_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?, datetime('now'))
               ON CONFLICT(ngmdb_id) DO UPDATE SET
                 title=excluded.title, authors=excluded.authors, publisher=excluded.publisher,
                 series=excluded.series, year=excluded.year, scale=excluded.scale,
                 north=excluded.north, south=excluded.south, east=excluded.east, west=excluded.west,
                 in_mosaic=excluded.in_mosaic, has_gis=excluded.has_gis,
                 maptypes=COALESCE(excluded.maptypes, maps.maptypes),
                 has_xsec=COALESCE(excluded.has_xsec, maps.has_xsec),
                 edition_key=excluded.edition_key, updated_at=datetime('now')""",
            (
                ngmdb_id, m.get("title") or "", m.get("authors"), m.get("publisher"),
                (m.get("series") or "").strip() or None, _int(m.get("year")), scale,
                _float(m.get("north")), _float(m.get("south")),
                _float(m.get("east")), _float(m.get("west")),
                _int(m.get("mv")), _int(m.get("gis")), maptypes, has_xsec,
                edition_key(m.get("title") or ""),
            ),
        )
        conn.execute(
            "INSERT OR IGNORE INTO area_maps (area, ngmdb_id) VALUES (?, ?)",
            (area["slug"], ngmdb_id),
        )
    conn.commit()
    return stats


def area_maps(conn: sqlite3.Connection, slug: str, xsec_only: bool = False) -> list[sqlite3.Row]:
    """Detailed maps in an area, newest edition first within each edition group."""
    rows = conn.execute(
        """SELECT m.* FROM maps m JOIN area_maps a ON a.ngmdb_id = m.ngmdb_id
           WHERE a.area = ? AND m.scale > 0 AND m.scale <= ?
           ORDER BY m.scale, m.edition_key, m.year DESC""",
        (slug, MAX_DETAIL_SCALE),
    ).fetchall()
    if xsec_only:
        rows = [r for r in rows if r["has_xsec"]]
    return rows


def newest_editions(rows: list[sqlite3.Row]) -> set[int]:
    newest: dict[str, sqlite3.Row] = {}
    for r in rows:
        k = r["edition_key"]
        if k not in newest or (r["year"] or 0) > (newest[k]["year"] or 0):
            newest[k] = r
    return {r["ngmdb_id"] for r in newest.values()}
