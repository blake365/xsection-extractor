"""What people checking sections need beside a release and the release doesn't have: the ground along each section's line, and
each map's whole legend (a record in a release lists only the units its section draws). The API serves both
(`/v1/sections/{id}/ground`, `/v1/maps/{id}/legend`); the pictures with more of the sheet are tools/pictures_around.py's.

    uv run python tools/beside_release.py                    for ~/bsg-cross/release, from the records in out/
    uv run python tools/beside_release.py --records DIR      from those in DIR, for a release older than the ones in out/

Into ~/bsg-cross/beside/<version>/ground/<file id>.json and legend/<map id>.json. The ground is in the section frame
(SPEC.md §7), at the places the land surface of the release is. Along a line that a person moved it is read from the elevation files
anew. Any other section whose record has another line now is left out and named. A unit of the legend has the release's MapUnit where a section of the map draws it, and else one made the same way."""
import argparse
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

LINE_OFF_M = 30.0       # a line may have moved this much since the release (a page laid a little otherwise) and be the same


def metres(a, b) -> float:
    k = math.cos(math.radians(a[1]))
    return math.hypot((a[0] - b[0]) * 111_320 * k, (a[1] - b[1]) * 110_950)


def of_a_person(released: dict) -> bool:
    """Whether a person approved where this section lies: its line is theirs then, and no longer its record's."""
    return any(p["Part"] == "placement" for p in (released.get("Review") or {}).get("Parts") or [])


def along(line: list, length_m: float) -> dict | None:
    """The ground along any line, from the elevation files."""
    import numpy as np

    from bsgx import dem
    from bsgx.http import client
    from bsgx.publish import FT
    from bsgx.release import _along

    d = np.linspace(0, length_m, 400)
    z = dem.sample_ft(client(), *_along(line, d, length_m)) * FT
    pts = [[round(float(a), 1), round(float(b), 1)] for a, b in zip(d, z) if b == b]
    return {"source": "USGS 3DEP", "coordinates": pts} if len(pts) >= 200 else None


def ground(rec: dict, released: dict) -> tuple[dict | None, str | None]:
    """The ground along a section as the release has its line, or why there is none."""
    from bsgx.publish import _line_lonlat, _profiles

    line, now = released["Line"]["coordinates"], _line_lonlat(rec)
    off = max(metres(line[0], now[0]), metres(line[-1], now[-1]))
    if of_a_person(released) and off > 1:
        return (g, None) if (g := along(line, released["LengthMeters"])) else (None, "there is no ground along the line a person gave it")
    if off > LINE_OFF_M:
        return None, f"its line has moved {off:.0f} m since the release"
    _, dem = _profiles(rec)
    if len(dem) < 2:
        return None, "its record has no ground"
    by = released["LengthMeters"] / rec["trace"]["length_m"]
    return {"source": (rec.get("ground") or {}).get("source") or "USGS 3DEP",
            "coordinates": [[round(d * by, 1), z] for d, z in dem]}, None


def legend(recs: list[dict], released: list[dict]) -> list[dict]:
    """The units of a map, in its legend's order: `released` has the rows of those its sections draw."""
    from bsgx.release import _legible, ascii_map_unit, rgb_text

    drawn = {d["Label"]: d for r in released for d in r["DescriptionOfMapUnits"] if d.get("Label")}
    ids, rows, seen = {d["MapUnit"] for r in released for d in r["DescriptionOfMapUnits"]}, [], set()

    def row(symbol, mu, name, age, description, color, is_drawn):
        rgb = [int(v) for v in color.split(",")] if color else None
        return {"id": mu, "symbol": symbol, "name": name, "age": age, "description": description,
                "color": "#%02x%02x%02x" % tuple(rgb) if rgb else None, "drawn": is_drawn}
    for e in (e for rec in recs for e in rec.get("legend") or []):
        sym = e["symbol"]
        if sym in seen:
            continue
        seen.add(sym)
        if d := drawn.get(sym):
            rows.append(row(sym, d["MapUnit"], d["Name"], d["Age"], d["Description"], d["AreaFillRGB"], True))
            continue
        base = mu = ascii_map_unit(sym)
        k = 2
        while mu in ids:
            mu, k = f"{base}_{k}", k + 1
        ids.add(mu)
        fill = e.get("fill")
        rows.append(row(sym, mu, _legible(e.get("name")), _legible(e.get("age")), _legible(e.get("description")),
                        rgb_text(fill) if fill and all(v is not None and v == v for v in fill) else None, False))
    # units drawn that the legend, as read, lacks
    return rows + [row(s, d["MapUnit"], d["Name"], d["Age"], d["Description"], d["AreaFillRGB"], True)
                   for s, d in drawn.items() if s not in seen]


def main() -> None:
    from bsgx import approved, mapunits
    from bsgx.config import HOME

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--release", type=Path, default=HOME / "release")
    ap.add_argument("--records", type=Path, default=HOME / "out")
    a = ap.parse_args()
    version = re.search(r"\d+\.\d+\.\d+", json.loads((a.release / "manifest.json").read_text())["SoftwareVersion"])[0]
    out = HOME / "beside" / version
    for sub in ("ground", "legend"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    maps = defaultdict(list)
    for f in json.loads((a.release / "catalog.geojson").read_text())["features"]:
        if f["properties"]["LicenseVerified"]:
            maps[f["properties"]["Record"].split("/")[0]].append(a.release / f["properties"]["Record"])
    corrected = mapunits.load(approved.APPROVED)        # units that people corrected for whole maps
    lines = units = 0
    for source, paths in maps.items():
        recs, released = [], []
        for path in paths:
            r = json.loads(path.read_text())
            released.append(r)
            p = a.records / source.split("-", 1)[1] / r["Provenance"]["SheetSHA256"][:16] / f"{r['Label'].split('–')[0]}.json"
            if not p.exists():
                print(f"{r['SectionUID']}: no record")
                continue
            recs.append(json.loads(p.read_text()))
            g, why = ground(recs[-1], r)
            if g is None:
                print(f"{r['SectionUID']}: no ground, {why}")
                continue
            (out / "ground" / f"{path.stem}.json").write_text(json.dumps({"uid": r["SectionUID"]} | g) + "\n")
            lines += 1
        for r in recs:
            r["legend"] = mapunits.on_legend(r.get("legend") or [], corrected.get(int(source.split("-", 1)[1]), []))
        rows = legend(recs, released)
        units += len(rows)
        (out / "legend" / f"{source}.json").write_text(json.dumps({"map_id": source, "units": rows}, ensure_ascii=False) + "\n")
    print(f"{version}: the ground along {lines} of {sum(map(len, maps.values()))} sections; legends of {len(maps)} maps, {units / len(maps):.1f} units each")


if __name__ == "__main__":
    main()
