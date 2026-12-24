"""The height of the ground along a line, from USGS 3DEP (NAD83 lon/lat in, feet out).

Read from the files USGS publishes of it, a degree square each at 1/3
arc-second, some 10 m (`FILES`): Cloud Optimized GeoTIFFs, of which only the
blocks a line crosses are fetched. Where no file has the ground, or none can
be reached, 3DEP's own service is asked, `getSamples`, which was all that
was asked until 2026-12-23: the same survey at up to 1 m, 18 to 26 s a request on a
bad night. The two differ by 2.5 ft rms along a line (LESSONS.md, "Speed").

A line's heights are kept once read (`cache/ground/`), with the date of each
file they are from, since USGS brings its files up to date as it surveys.
"""

import hashlib
import json
import math
import os
import time
from collections import OrderedDict
from email.utils import parsedate_to_datetime
from pathlib import Path

import httpx
import numpy as np

from .config import CACHE_DIR, USER_AGENT
from .http import form_path, post_form_json

FILES = "https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/13/TIFF/current/{0}/USGS_13_{0}.tif"
FILES_ARE = "USGS 3DEP 1/3 arc-second"
SERVICE_IS = "USGS 3DEP getSamples"
FILE_TRIES = 4          # of a file that can't be reached, over some 15 s, before the service is asked
AWAY_S = 300            # then they are not tried again for so long
BLOCKS_KEPT = 48        # blocks of the files held in memory, 1 MB each
DIGITS = 7              # of a degree: a line's points are taken to the centimeter, so that they find its heights again
URL = "https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/getSamples"
BATCH = 200
FT_PER_M = 3.280839895
M_PER_DEG = 111_320.0   # of latitude
NO_HEIGHT = -32768
KNOWN = [-105.0, 40.0]  # a point on land the service has the height of: asked with points it answers with an error (_from_service)
TRIES = 7      # of a batch the service doesn't answer, over about two minutes


class NoAnswer(RuntimeError):
    """Neither the files nor the service answered. The check stops, as at the
    vision usage limit: a section judged on the ground that did come has a
    verdict that is about the service (PP 152), and one with none of it has
    nothing to be judged by."""


SAME = 1e-8    # degrees, a millimeter: points this near are the same points


def _at(pts: list) -> Path:
    """Where it is written which of the service's cached replies is for these
    points. A line's ends differ in the last digit between two kinds of machine, and so does
    the hash of the request: 96% of what games-1 asked in its first full run
    the Mac had the answers to (LESSONS.md). The points' number and ends,
    rounded, find them again."""
    ends = [len(pts)] + [f"{v:.6f}" for p in (pts[0], pts[-1]) for v in p]
    return CACHE_DIR / "3dep" / "at" / hashlib.sha1(json.dumps(ends).encode()).hexdigest()[:20]


def _known(pts: list) -> dict | None:
    """A cached reply for the same points, each of them compared."""
    at = _at(pts)
    path = CACHE_DIR / "3dep" / at.read_text() if at.exists() else None
    if path is None or not path.is_file():      # not there, or its name being written just now
        return None
    data = json.loads(path.read_text())
    there = _points(data)
    return data if there and len(there) == len(pts) and np.abs(np.array(there) - np.array(pts)).max() <= SAME else None


def _points(data: dict) -> list | None:
    """The points a reply is for, or None where it doesn't give every one."""
    s = sorted(data.get("samples") or [], key=lambda q: q.get("locationId", -1))      # half of them come out of order
    if [q.get("locationId") for q in s] != list(range(len(s))):
        return None
    return [[q["location"]["x"], q["location"]["y"]] for q in s]


def index_cache() -> int:
    """Write for every cached reply that has none which points it is for:
    those from before this was done, and those another machine sent."""
    folder, n = CACHE_DIR / "3dep", 0
    (folder / "at").mkdir(parents=True, exist_ok=True)
    known = {f.read_text() for f in (folder / "at").iterdir()}
    for f in folder.glob("*.json"):
        if f.name not in known and (pts := _points(json.loads(f.read_text()))):
            _at(pts).write_text(f.name)
            n += 1
    return n


def _form(pts: list) -> dict:
    """What `getSamples` is asked for the points."""
    return {
        "geometry": json.dumps({"points": pts, "spatialReference": {"wkid": 4269}}),
        "geometryType": "esriGeometryMultipoint",
        "returnFirstValueOnly": "true",
        "interpolation": "RSP_BilinearInterpolation",
        "f": "json",
    }


def _from_service(c: httpx.Client, lons: np.ndarray, lats: np.ndarray, tries: int) -> np.ndarray:
    """Meters at each point from 3DEP's `getSamples`, NaN where it has none."""
    out = np.full(len(lons), np.nan)
    for start in range(0, len(lons), BATCH):
        sl = slice(start, start + BATCH)
        pts = [[float(x), float(y)] for x, y in zip(lons[sl], lats[sl])]
        form = _form(pts)
        path = form_path(URL, form, "3dep")
        try:
            data = None if path.exists() else _known(pts)
            if data is None:
                for attempt in range(max(1, tries)):
                    data = post_form_json(c, URL, form, namespace="3dep", attempts=tries)
                    if "error" not in data:
                        break
                    # Points of which it covers none, out at sea, it answers
                    # with an error (MF-1923's E, 60 km off Cape Cod: "Failed
                    # cloud operation"), and not where one of them it does
                    # cover: with such a point added, what it says of the
                    # others is that they have no height.
                    more = post_form_json(c, URL, _form(pts + [KNOWN]), namespace="3dep", attempts=tries)
                    if any(q.get("locationId") == len(pts) for q in more.get("samples", [])):
                        data = {"samples": [q for q in more["samples"] if q["locationId"] < len(pts)]}
                        break
                    if attempt < tries - 1:     # its own trouble, then
                        time.sleep(min(2 ** attempt * 2, 30))
                if path.exists() and not (at := _at(pts)).exists():
                    at.parent.mkdir(parents=True, exist_ok=True)
                    at.write_text(path.name)
        except httpx.HTTPStatusError as e:
            raise NoAnswer(f"HTTP {e.response.status_code}") from e
        except httpx.TransportError as e:
            raise NoAnswer(type(e).__name__) from e
        if "error" in data:
            raise NoAnswer(f"getSamples: {data['error']}")
        for s in data.get("samples", []):
            k = s.get("locationId")
            if k is None:  # match by position when the service omits the id
                d = (lons[sl] - s["location"]["x"]) ** 2 + (lats[sl] - s["location"]["y"]) ** 2
                k = int(np.argmin(d))
            try:
                out[start + int(k)] = float(s["value"])
            except (TypeError, ValueError):
                pass  # NoData
    return out


def _square_name(n: int, w: int) -> str:
    """A degree square by its north-west corner, as USGS names its file."""
    return f"{'n' if n >= 0 else 's'}{abs(n):02d}{'w' if w >= 0 else 'e'}{abs(w):03d}"


class _Unreachable(RuntimeError):
    """A file that may be there couldn't be read."""


class _Files:
    """USGS's elevation files as one check reads them: their dates, those open, and the blocks last read."""

    def __init__(self):
        self.dates: dict[str, str | None] = {}      # None: USGS has no file of the square
        self.open: dict = {}
        self.blocks: OrderedDict = OrderedDict()
        self.away_until = 0.0       # not asked before then: they couldn't be reached
        self.not_kept: dict[Path, dict] = {}        # lines the service gave because of that

    def date(self, c: httpx.Client, name: str) -> str | None:
        """The day a file was last brought up to date."""
        for attempt in range(FILE_TRIES if name not in self.dates else 0):
            try:
                r = c.head(FILES.format(name))
                why = f"HTTP {r.status_code}"
            except httpx.TransportError as e:
                r, why = None, type(e).__name__
            if r is not None and r.status_code == 200:
                when = r.headers.get("last-modified")
                self.dates[name] = parsedate_to_datetime(when).date().isoformat() if when else "undated"
                break
            if r is not None and r.status_code in (403, 404):       # the store says either of a file it hasn't
                self.dates[name] = None
                break
            if attempt == FILE_TRIES - 1:
                raise _Unreachable(why)
            time.sleep(2 ** attempt * 2)
        return self.dates[name]

    def _tried(self, name: str, what):
        """What `what` makes of a file, opened if it isn't yet; tried again where it can't be read."""
        import rasterio

        for attempt in range(FILE_TRIES):
            try:
                with rasterio.Env(GDAL_HTTP_USERAGENT=USER_AGENT, GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                                  CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_HTTP_TIMEOUT="60", GDAL_CACHEMAX=16):
                    if name not in self.open:
                        self.open[name] = rasterio.open(FILES.format(name))
                    return what(self.open[name])
            except rasterio.errors.RasterioError as e:
                self.open.pop(name, None)
                if attempt == FILE_TRIES - 1:
                    raise _Unreachable(str(e)[:120]) from e
                time.sleep(2 ** attempt * 2)

    def block(self, name: str, row: int, col: int) -> np.ndarray:
        """A block of a file, in meters, NaN where it has nothing."""
        key = (name, row, col)
        if key in self.blocks:
            self.blocks.move_to_end(key)
            return self.blocks[key]

        def read(f):
            h, w = f.block_shapes[0]
            z = f.read(1, window=((row * h, min((row + 1) * h, f.height)), (col * w, min((col + 1) * w, f.width)))).astype(float)
            z[z == f.nodata] = np.nan
            return z
        z = self.blocks[key] = self._tried(name, read)
        if len(self.blocks) > BLOCKS_KEPT:
            self.blocks.popitem(last=False)
        return z

    def heights(self, c: httpx.Client, lons: np.ndarray, lats: np.ndarray) -> tuple[np.ndarray, dict]:
        """Meters at each point, between the four cells round it, NaN where
        the files have none; and the files they are from, with their dates."""
        out, dates = np.full(len(lons), np.nan), {}
        square = [(math.ceil(y), math.ceil(-x)) if np.isfinite(x + y) else None for x, y in zip(lons, lats)]
        for n, w in sorted({q for q in square if q}):
            name = _square_name(n, w)
            when = self.date(c, name)
            if when is None:
                continue
            at = np.array([i for i, q in enumerate(square) if q == (n, w)])
            (h, wide), to = self._tried(name, lambda f: (f.block_shapes[0], f.transform))
            col, row = (lons[at] - to.c) / to.a - 0.5, (lats[at] - to.f) / to.e - 0.5
            c0, r0 = np.floor(col).astype(int), np.floor(row).astype(int)
            fx, fy = col - c0, row - r0
            z = np.zeros(len(at))
            for dr, dc, share in ((0, 0, (1 - fx) * (1 - fy)), (0, 1, fx * (1 - fy)),
                                  (1, 0, (1 - fx) * fy), (1, 1, fx * fy)):
                # (a file runs six cells past its square: the cells round a point in the square are all in it)
                r, k = r0 + dr, c0 + dc
                v = np.empty(len(at))
                for br, bc in sorted(set(zip((r // h).tolist(), (k // wide).tolist()))):
                    here = (r // h == br) & (k // wide == bc)
                    v[here] = self.block(name, br, bc)[r[here] - br * h, k[here] - bc * wide]
                z += np.where(share > 0, v, 0.0) * share
            out[at] = z
            if np.isfinite(z).any():
                dates[name] = when
        return out, dates


_files = _Files()


def _kept(lons: np.ndarray, lats: np.ndarray) -> Path:
    key = hashlib.sha1(json.dumps([FILES_ARE, lons.tolist(), lats.tolist()]).encode()).hexdigest()[:24]
    return CACHE_DIR / "ground" / f"{key}.json"


def _heights(c: httpx.Client, lons, lats, tries: int) -> dict:
    """What is kept of a line: `m`, its points' heights in meters, None where
    nothing has them; `files`, those they are from and their dates;
    `service`, how many of them the service gave."""
    lons, lats = np.round(np.asarray(lons, dtype=float), DIGITS), np.round(np.asarray(lats, dtype=float), DIGITS)
    path = _kept(lons, lats)
    if path.exists():
        return json.loads(path.read_text())
    if path in _files.not_kept:
        return _files.not_kept[path]
    m, files, reached = np.full(len(lons), np.nan), {}, time.monotonic() >= _files.away_until
    if reached:
        try:
            m, files = _files.heights(c, lons, lats)
        except _Unreachable as e:
            print(f"USGS's elevation files could not be reached ({e}); 3DEP's service is asked for the next {AWAY_S // 60} min")
            reached, _files.away_until = False, time.monotonic() + AWAY_S
    gaps = np.isnan(m) & np.isfinite(lons + lats)
    if gaps.any():
        m[gaps] = _from_service(c, lons[gaps], lats[gaps], tries)
    data = {"m": [None if np.isnan(v) else round(float(v), 3) for v in m], "files": files,
            "service": int((gaps & np.isfinite(m)).sum())}
    if not reached:         # the files are to be asked for it again another time
        _files.not_kept[path] = data
        return data
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(f".{os.getpid()}")
    part.write_text(json.dumps(data))
    part.replace(path)      # two checks can ask for one line
    return data


def sample_ft(c: httpx.Client, lons, lats, tries: int = TRIES) -> np.ndarray:
    """The ground's height at each point, in feet; NaN where 3DEP has none.
    `tries` are those of the service, where it is asked."""
    return np.array([np.nan if v is None else v for v in _heights(c, lons, lats, tries)["m"]], dtype=float) * FT_PER_M


def ground_of(c: httpx.Client, lons, lats) -> dict:
    """Where a line's heights are from, for its record: {source, files} and,
    where the service gave some or all of them, how many."""
    h = _heights(c, lons, lats, TRIES)
    return {"source": FILES_ARE if h["files"] else SERVICE_IS, "files": h["files"]} | \
        ({"points_from_service": h["service"]} if h["files"] and h["service"] else {})


GRID_STEP_M = 0.25      # heights of a grid are kept to this


def grid_ft(c: httpx.Client, west: float, south: float, east: float, north: float,
            cell_m: float) -> tuple[np.ndarray, float, float] | None:
    """The ground over a box, in feet, NaN where the files have none: rows from
    the north, columns from the west, and a cell's size in meters, east and
    south. Read from the files' overviews and kept; None where they can't be
    reached."""
    k = math.cos(math.radians((south + north) / 2)) * M_PER_DEG
    cols, rows = max(8, round((east - west) * k / cell_m)), max(8, round((north - south) * M_PER_DEG / cell_m))
    box = [round(v, 5) for v in (west, south, east, north)]
    path = CACHE_DIR / "ground" / "grids" / f"{hashlib.sha1(json.dumps([FILES_ARE, *box, cols, rows]).encode()).hexdigest()[:20]}.npz"
    size = ((east - west) * k / cols, (north - south) * M_PER_DEG / rows)
    if path.exists():
        z = np.load(path)["z"]
        return np.where(z == NO_HEIGHT, np.nan, z * (GRID_STEP_M * FT_PER_M)).astype(np.float32), *size
    out = np.full((rows, cols), np.nan, np.float32)
    try:
        for n in range(math.floor(south) + 1, math.ceil(north) + 1):
            for w in range(math.floor(-east) + 1, math.ceil(-west) + 1):
                name = _square_name(n, w)
                x0, x1, y0, y1 = max(west, -w), min(east, 1 - w), max(south, n - 1), min(north, n)
                a, b = (round((x - west) / (east - west) * cols) for x in (x0, x1))
                t, u = (round((north - y) / (north - south) * rows) for y in (y1, y0))
                if b <= a or u <= t or _files.date(c, name) is None:
                    continue

                def read(f, x0=x0, x1=x1, y0=y0, y1=y1, shape=(u - t, b - a)):
                    to = f.transform
                    z = f.read(1, window=(((y1 - to.f) / to.e, (y0 - to.f) / to.e), ((x0 - to.c) / to.a, (x1 - to.c) / to.a)),
                               out_shape=shape)
                    return np.where(z == f.nodata, np.nan, z)
                out[t:u, a:b] = _files._tried(name, read)
    except _Unreachable:
        return None
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(f"{path.stem}.{os.getpid()}.npz")
    np.savez_compressed(part, z=np.where(np.isnan(out), NO_HEIGHT, np.round(out / GRID_STEP_M)).astype(np.int16))
    part.replace(path)
    z = np.round(out / GRID_STEP_M) * (GRID_STEP_M * FT_PER_M)
    return z.astype(np.float32), *size
