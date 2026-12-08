"""NGMDB MapView JSON API: which published maps cover an area, and what each sheet holds.

Undocumented but open: it's what ngmdb.usgs.gov/mapview calls. Coordinates go
lon,lat ([west,south],[east,north]); lat,lon silently returns zero results.
Sheet *downloads* sit behind Cloudflare Turnstile and are out of scope here.
"""

import re
from typing import Iterator

import httpx

from .http import get_json

API = "https://ngmdb.usgs.gov/connect/apiv1/mv/"


PAGE = 50   # the most the list returns at once, whatever page_size asks for


def maps_in_bbox(c: httpx.Client, west: float, south: float, east: float, north: float) -> Iterator[dict]:
    """Every map whose footprint touches the box.

    The list comes sorted by scale, and maps of one scale come in a different
    order on every request, so paging through it repeats some maps and skips
    others. It is read again until as many different maps have turned up as
    NGMDB counts."""
    url = f"{API}?llb=[{west},{south}],[{east},{north}]&format=json&page_size={PAGE}"
    found: dict[int, dict] = {}
    count = 0
    for reading in range(40):
        page = url
        while page:
            data = get_json(c, page, "ngmdb", refresh=reading > 0)
            count = data.get("count") or 0
            found.update({int(m["id"]): m for m in data.get("results", [])})
            page = data.get("next")
        if len(found) >= count:
            break
    else:
        raise RuntimeError(f"NGMDB counts {count} maps in the box; {len(found)} turned up in 40 readings")
    yield from found.values()


def sheet_maptypes(c: httpx.Client, ngmdb_id: int) -> list[str]:
    """Per-sheet content tags, e.g. 'geologic map, cross section, DMU'."""
    data = get_json(c, f"{API}{ngmdb_id}/?format=json", "ngmdb")
    return [img.get("maptypes") or "" for img in data.get("images", [])]


_EDITION_NOISE = re.compile(
    r"\b(preliminary|bedrock|surficial|revised|digital|edition|version|and mineral resources summary of)\b"
)


def edition_key(title: str) -> str:
    """Normalize a title so successive editions of one quadrangle compare equal.

    'Geologic map of the Glenwood Springs quadrangle, Garfield County, Colorado'
    (OF-95-03, MS-31, MS-38) all reduce to the same key.
    """
    t = title.lower()
    t = re.sub(r"\[.*?\]", " ", t)
    t = re.sub(r"^.*?\bmap of (the )?", "", t)
    t = _EDITION_NOISE.sub(" ", t)
    t = re.sub(r"7\.5[- ]minute|7 1/2[- ]minute", " ", t)
    t = re.sub(r"[^a-z0-9]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()
