"""Location queries over published sections: what's near here, and what's beneath it.

This is the logic an API endpoint would run (see PLAN.md, "API"): a bounding-box
prefilter over the index, then exact distances in a local metric projection.
"""

import json
import math
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, Point, Polygon

from .publish import PUBLISH_DIR

M_PER_DEG_LAT = 110_540.0


def _to_local(coords, lon0: float, lat0: float) -> list[tuple[float, float]]:
    k = 111_320.0 * math.cos(math.radians(lat0))
    return [((lon - lon0) * k, (lat - lat0) * M_PER_DEG_LAT) for lon, lat in coords]


def load_products(root: Path = PUBLISH_DIR) -> list[dict]:
    return [json.loads(p.read_text()) for p in sorted((root / "sections").glob("*.json"))]


def column_at(product: dict, d: float) -> list[dict]:
    """Units cut by a vertical line at distance d along the section, top down (meters)."""
    probe = LineString([(d, -20_000.0), (d, 20_000.0)])
    out = []
    for p in product.get("polygons", []):
        hit = Polygon(p["ring"]).intersection(probe)
        for seg in getattr(hit, "geoms", [hit]):
            if seg.is_empty or seg.length <= 0:
                continue
            ys = [c[1] for c in seg.coords]
            out.append({"unit": p["unit"], "top_m": round(max(ys), 1), "bottom_m": round(min(ys), 1)})
    return sorted(out, key=lambda u: -u["top_m"])


def near(lat: float, lon: float, radius_m: float = 2000.0, products: list[dict] | None = None) -> list[dict]:
    """Sections whose line passes within radius_m of a point, nearest first.

    For each: how far the point is from the line, where along the section it
    projects (d, from the A end), the land surface there, and the units beneath
    when the section has polygons.
    """
    products = products if products is not None else load_products()
    dlat = radius_m / M_PER_DEG_LAT
    dlon = radius_m / (111_320.0 * math.cos(math.radians(lat)))
    hits = []
    for prod in products:
        coords = prod["line"]["coordinates"]
        lons, lats = [c[0] for c in coords], [c[1] for c in coords]
        if (min(lons) - dlon > lon or max(lons) + dlon < lon or
                min(lats) - dlat > lat or max(lats) + dlat < lat):
            continue  # bounding-box prefilter (what a SQL index would do)
        line = LineString(_to_local(coords, lon, lat))
        dist = line.distance(Point(0.0, 0.0))
        if dist > radius_m:
            continue
        frac = line.project(Point(0.0, 0.0)) / line.length
        d = frac * prod["length_m"]
        surf = np.array(prod["surface"])
        hits.append({
            "id": prod["id"],
            "title": prod["title"],
            "status": prod["qa"]["status"],
            "distance_m": round(dist, 1),
            "along_m": round(d, 1),
            "length_m": prod["length_m"],
            "surface_m": round(float(np.interp(d, surf[:, 0], surf[:, 1])), 1),
            "column": column_at(prod, d),
            "units": {u["id"]: u for u in prod.get("units", [])},
            "credit": prod["source"]["credit"],
        })
    return sorted(hits, key=lambda h: h["distance_m"])
