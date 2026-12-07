import sqlite3

from .config import DB_PATH, ensure_dirs

SCHEMA = """
CREATE TABLE IF NOT EXISTS maps (
    ngmdb_id     INTEGER PRIMARY KEY,
    title        TEXT NOT NULL,
    authors      TEXT,
    publisher    TEXT,
    series       TEXT,
    year         INTEGER,
    scale        INTEGER,
    north        REAL,
    south        REAL,
    east         REAL,
    west         REAL,
    in_mosaic    INTEGER,          -- NGMDB `mv` flag
    has_gis      INTEGER,          -- NGMDB `gis` flag
    maptypes     TEXT,             -- joined per-sheet maptypes, NULL until fetched
    has_xsec     INTEGER,          -- 1 when any sheet lists "cross section"
    edition_key  TEXT,             -- normalized title; editions of one quad share it
    updated_at   TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS area_maps (
    area      TEXT NOT NULL,
    ngmdb_id  INTEGER NOT NULL REFERENCES maps(ngmdb_id),
    PRIMARY KEY (area, ngmdb_id)
);

CREATE TABLE IF NOT EXISTS sheets (
    ngmdb_id    INTEGER NOT NULL,
    url         TEXT NOT NULL,
    sha256      TEXT NOT NULL,
    path        TEXT NOT NULL,
    bytes       INTEGER NOT NULL,
    publisher   TEXT,
    licence     TEXT,
    fetched_at  TEXT DEFAULT (datetime('now')),
    PRIMARY KEY (ngmdb_id, sha256)
);

CREATE TABLE IF NOT EXISTS sections (
    ngmdb_id     INTEGER NOT NULL,
    sha256       TEXT NOT NULL,
    label        TEXT NOT NULL,     -- "A" for A–A′
    page         INTEGER NOT NULL,  -- 0-based page index of the plate
    record_path  TEXT NOT NULL,     -- JSON with frame, trace and QA
    status       TEXT NOT NULL,     -- extracted | qa_pass | qa_review | qa_fail
    rmse_ft      REAL,
    corr         REAL,
    updated_at   TEXT DEFAULT (datetime('now')),
    PRIMARY KEY (ngmdb_id, sha256, label)
);
"""


# Additive column changes for databases created by an earlier SCHEMA. Each runs
# once; "duplicate column" means it already has.
MIGRATIONS = [
    "ALTER TABLE sheets ADD COLUMN member TEXT",   # ZIP member name for multi-plate sheets
]


def connect() -> sqlite3.Connection:
    ensure_dirs()
    conn = sqlite3.connect(DB_PATH, timeout=120)   # several `check` processes write at once (tools/recheck.py)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    for stmt in MIGRATIONS:
        try:
            conn.execute(stmt)
        except sqlite3.OperationalError as e:
            if "duplicate column" not in str(e):
                raise
    conn.commit()
    return conn
