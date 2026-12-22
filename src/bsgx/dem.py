"""USGS 3DEP elevations along a line (NAD83 lon/lat in, feet out)."""

import hashlib
import json
from pathlib import Path

import httpx
import numpy as np

from .config import CACHE_DIR
from .http import form_path, post_form_json

URL = "https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/getSamples"
BATCH = 200
FT_PER_M = 3.280839895
TRIES = 7      # of a batch the service doesn't answer, over about two minutes


class NoAnswer(RuntimeError):
    """3DEP didn't answer. The check stops, as at the vision usage limit: a
    section judged on the ground that did come has a verdict that is about
    the service (PP 152), and one with none of it has nothing to be judged by."""


SAME = 1e-8    # degrees, a millimetre: points this near are the same points


def _at(pts: list) -> Path:
    """Where it is written which cached reply is for these points. A line's
    ends differ in the last digit between two kinds of machine, and so does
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


def sample_ft(c: httpx.Client, lons, lats, tries: int = TRIES) -> np.ndarray:
    lons = np.asarray(lons, dtype=float)
    lats = np.asarray(lats, dtype=float)
    out = np.full(len(lons), np.nan)
    for start in range(0, len(lons), BATCH):
        sl = slice(start, start + BATCH)
        pts = [[float(x), float(y)] for x, y in zip(lons[sl], lats[sl])]
        form = {
            "geometry": json.dumps({"points": pts, "spatialReference": {"wkid": 4269}}),
            "geometryType": "esriGeometryMultipoint",
            "returnFirstValueOnly": "true",
            "interpolation": "RSP_BilinearInterpolation",
            "f": "json",
        }
        path = form_path(URL, form, "3dep")
        try:
            data = None if path.exists() else _known(pts)
            if data is None:
                data = post_form_json(c, URL, form, namespace="3dep", attempts=tries)
                if path.exists() and not (at := _at(pts)).exists():
                    at.parent.mkdir(parents=True, exist_ok=True)
                    at.write_text(path.name)
        except httpx.HTTPStatusError as e:
            raise NoAnswer(f"HTTP {e.response.status_code}") from e
        except httpx.TransportError as e:
            raise NoAnswer(type(e).__name__) from e
        if "error" in data:
            raise RuntimeError(f"3DEP getSamples: {data['error']}")
        for s in data.get("samples", []):
            k = s.get("locationId")
            if k is None:  # match by position when the service omits the id
                d = (lons[sl] - s["location"]["x"]) ** 2 + (lats[sl] - s["location"]["y"]) ** 2
                k = int(np.argmin(d))
            try:
                out[start + int(k)] = float(s["value"]) * FT_PER_M
            except (TypeError, ValueError):
                pass  # NoData
    return out
