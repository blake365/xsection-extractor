"""USGS 3DEP elevations along a line (NAD83 lon/lat in, feet out)."""

import json

import httpx
import numpy as np

from .http import post_form_json

URL = "https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/getSamples"
BATCH = 200
FT_PER_M = 3.280839895
TRIES = 7      # of a batch the service doesn't answer, over about two minutes


class NoAnswer(RuntimeError):
    """3DEP didn't answer. The check stops, as at the vision usage limit: a
    section judged on the ground that did come has a verdict that is about
    the service (PP 152), and one with none of it has nothing to be judged by."""


def sample_ft(c: httpx.Client, lons, lats, tries: int = TRIES) -> np.ndarray:
    lons = np.asarray(lons, dtype=float)
    lats = np.asarray(lats, dtype=float)
    out = np.full(len(lons), np.nan)
    for start in range(0, len(lons), BATCH):
        sl = slice(start, start + BATCH)
        pts = [[float(x), float(y)] for x, y in zip(lons[sl], lats[sl])]
        try:
            data = post_form_json(c, URL, {
                "geometry": json.dumps({"points": pts, "spatialReference": {"wkid": 4269}}),
                "geometryType": "esriGeometryMultipoint",
                "returnFirstValueOnly": "true",
                "interpolation": "RSP_BilinearInterpolation",
                "f": "json",
            }, namespace="3dep", attempts=tries)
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
