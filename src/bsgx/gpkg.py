"""A minimal OGC GeoPackage writer on sqlite3 (no GDAL needed).

Covers what the release needs: feature tables (2-D and 3-D, any SRS,
including per-section engineering CRSs via the CRS WKT extension) and
attribute tables. Geometries are GeoPackage binary: the "GP" header with an
envelope, then ISO WKB, little-endian. Check output with GDAL's
validate_gpkg.py; `ogrinfo` reads it.
"""

import sqlite3
import struct
from pathlib import Path

import shapely

APPLICATION_ID = 0x47504B47      # "GPKG"
USER_VERSION = 10200             # GeoPackage 1.2 (the version the CRS WKT extension was defined in)

_CORE = """
CREATE TABLE gpkg_spatial_ref_sys (
  srs_name TEXT NOT NULL, srs_id INTEGER PRIMARY KEY, organization TEXT NOT NULL,
  organization_coordsys_id INTEGER NOT NULL, definition TEXT NOT NULL, description TEXT,
  definition_12_063 TEXT NOT NULL);
CREATE TABLE gpkg_contents (
  table_name TEXT NOT NULL PRIMARY KEY, data_type TEXT NOT NULL, identifier TEXT UNIQUE,
  description TEXT DEFAULT '', last_change DATETIME NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  min_x DOUBLE, min_y DOUBLE, max_x DOUBLE, max_y DOUBLE, srs_id INTEGER,
  CONSTRAINT fk_gc_r_srs_id FOREIGN KEY (srs_id) REFERENCES gpkg_spatial_ref_sys(srs_id));
CREATE TABLE gpkg_geometry_columns (
  table_name TEXT NOT NULL, column_name TEXT NOT NULL, geometry_type_name TEXT NOT NULL,
  srs_id INTEGER NOT NULL, z TINYINT NOT NULL, m TINYINT NOT NULL,
  CONSTRAINT pk_geom_cols PRIMARY KEY (table_name, column_name),
  CONSTRAINT uk_gc_table_name UNIQUE (table_name),
  CONSTRAINT fk_gc_tn FOREIGN KEY (table_name) REFERENCES gpkg_contents(table_name),
  CONSTRAINT fk_gc_srs FOREIGN KEY (srs_id) REFERENCES gpkg_spatial_ref_sys (srs_id));
CREATE TABLE gpkg_extensions (
  table_name TEXT, column_name TEXT, extension_name TEXT NOT NULL, definition TEXT NOT NULL,
  scope TEXT NOT NULL, CONSTRAINT ge_tce UNIQUE (table_name, column_name, extension_name));
"""

SQL_TYPES = {str: "TEXT", int: "INTEGER", float: "REAL", bool: "BOOLEAN"}


def geometry_blob(geom, srs_id: int) -> bytes:
    """GeoPackage binary geometry: header (magic, version, flags, srs id,
    envelope) and ISO WKB, little-endian."""
    has_z = shapely.has_z(geom)
    minx, miny, maxx, maxy = geom.bounds
    if has_z:
        zs = shapely.get_coordinates(geom, include_z=True)[:, 2]
        envelope, env_code = (minx, maxx, miny, maxy, float(zs.min()), float(zs.max())), 2
    else:
        envelope, env_code = (minx, maxx, miny, maxy), 1
    flags = 0x01 | (env_code << 1)          # little-endian, standard binary, not empty
    header = b"GP" + bytes([0, flags]) + struct.pack("<i", srs_id) + struct.pack(f"<{len(envelope)}d", *envelope)
    wkb = shapely.to_wkb(geom, byte_order=1, output_dimension=3 if has_z else 2, flavor="iso")
    return header + wkb


class GeoPackage:
    def __init__(self, path: Path):
        path = Path(path)
        if path.exists():
            path.unlink()
        self.db = sqlite3.connect(path)
        self.db.execute(f"PRAGMA application_id = {APPLICATION_ID}")
        self.db.execute(f"PRAGMA user_version = {USER_VERSION}")
        self.db.executescript(_CORE)
        self.add_srs(-1, "Undefined Cartesian SRS", "NONE", -1, "undefined", "undefined Cartesian coordinate reference system")
        self.add_srs(0, "Undefined geographic SRS", "NONE", 0, "undefined", "undefined geographic coordinate reference system")
        self.add_epsg(4326)
        self.db.execute("INSERT INTO gpkg_extensions VALUES ('gpkg_spatial_ref_sys', 'definition_12_063', 'gpkg_crs_wkt', "
                        "'http://www.geopackage.org/spec120/#extension_crs_wkt', 'read-write')")
        self._extent: dict[str, list[float]] = {}

    def add_srs(self, srs_id: int, name: str, org: str, org_id: int, wkt1: str, description: str,
                wkt2: str = "undefined") -> None:
        self.db.execute("INSERT OR REPLACE INTO gpkg_spatial_ref_sys VALUES (?,?,?,?,?,?,?)",
                        (name, srs_id, org, org_id, wkt1, description, wkt2))

    def add_epsg(self, code: int) -> None:
        from pyproj import CRS
        from pyproj.enums import WktVersion
        crs = CRS.from_epsg(code)
        self.add_srs(code, crs.name, "EPSG", code, crs.to_wkt(WktVersion.WKT1_GDAL),
                     crs.name, crs.to_wkt(WktVersion.WKT2_2019))

    def _columns(self, fields: list[tuple[str, type]]) -> str:
        return ", ".join(f'"{name}" {SQL_TYPES[t]}' for name, t in fields)

    def feature_table(self, name: str, geometry_type: str, srs_id: int, fields: list[tuple[str, type]],
                      z: bool = False, description: str = "") -> None:
        self.db.execute(f'CREATE TABLE "{name}" (fid INTEGER PRIMARY KEY AUTOINCREMENT, geom {geometry_type}'
                        + (", " + self._columns(fields) if fields else "") + ")")
        self.db.execute("INSERT INTO gpkg_contents (table_name, data_type, identifier, description, srs_id) "
                        "VALUES (?, 'features', ?, ?, ?)", (name, name, description, srs_id))
        self.db.execute("INSERT INTO gpkg_geometry_columns VALUES (?, 'geom', ?, ?, ?, 0)",
                        (name, geometry_type, srs_id, 1 if z else 0))
        self._extent[name] = [float("inf"), float("inf"), float("-inf"), float("-inf")]

    def attribute_table(self, name: str, fields: list[tuple[str, type]], description: str = "") -> None:
        self.db.execute(f'CREATE TABLE "{name}" (fid INTEGER PRIMARY KEY AUTOINCREMENT, {self._columns(fields)})')
        self.db.execute("INSERT INTO gpkg_contents (table_name, data_type, identifier, description) "
                        "VALUES (?, 'attributes', ?, ?)", (name, name, description))

    def styles(self, rows: list[tuple[str, str, str, str]]) -> None:
        """Styles QGIS opens layers with: (table, the style's name, what it is,
        QML), in the table and columns QGIS itself would keep them in."""
        self.db.execute('CREATE TABLE layer_styles (id INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL, f_table_catalog TEXT(256), '
                        'f_table_schema TEXT(256), f_table_name TEXT(256), f_geometry_column TEXT(256), styleName TEXT(30), '
                        'styleQML TEXT, styleSLD TEXT, useAsDefault BOOLEAN, description TEXT, owner TEXT(30), ui TEXT(30), '
                        "update_time DATETIME DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')))")
        self.db.execute("INSERT INTO gpkg_contents (table_name, data_type, identifier, description) "
                        "VALUES ('layer_styles', 'attributes', 'layer_styles', 'Styles the layers open with in QGIS')")
        self.db.executemany("INSERT INTO layer_styles (f_table_catalog, f_table_schema, f_table_name, f_geometry_column, styleName, "
                            "description, styleQML, styleSLD, useAsDefault, owner) VALUES ('', '', ?, 'geom', ?, ?, ?, '', 1, '')", rows)

    def insert(self, table: str, row: dict, geom=None, srs_id: int | None = None) -> None:
        cols, vals = list(row), list(row.values())
        if geom is not None:
            cols.insert(0, "geom")
            vals.insert(0, geometry_blob(geom, srs_id))
            e = self._extent[table]
            minx, miny, maxx, maxy = geom.bounds
            e[:] = [min(e[0], minx), min(e[1], miny), max(e[2], maxx), max(e[3], maxy)]
        self.db.execute(f'INSERT INTO "{table}" ({", ".join(chr(34) + c + chr(34) for c in cols)}) '
                        f'VALUES ({", ".join("?" * len(vals))})', vals)

    def close(self) -> None:
        for table, (x0, y0, x1, y1) in self._extent.items():
            if x0 != float("inf"):
                self.db.execute("UPDATE gpkg_contents SET min_x=?, min_y=?, max_x=?, max_y=? WHERE table_name=?",
                                (x0, y0, x1, y1, table))
        self.db.commit()
        self.db.close()
