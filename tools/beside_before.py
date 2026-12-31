"""What was made beside the release before (tools/pictures_around.py, printed_maps.py, plate_pictures.py), taken over for
every section and map that it still holds for, so that those tools make only the rest.

    uv run python tools/beside_before.py --before ~/bsg-cross/release-0.6.0      for ~/bsg-cross/release

A section's wider picture and its printed map hold while its drawing, its line, its surface and its frame are the same, whatever was
read in it. What of a map is on its plates holds while its GeoPackage does (SPEC.md §9.1). The files are clones: they take no
room of their own. Run it first, then the tools (tools/plate_pictures.py with --missing); tools/beside_release.py is quick and makes all of its own."""
import argparse
import json
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HOME = Path.home() / "bsg-cross"
SAME = ("Line", "LengthMeters", "LandSurface", "Image")


def clone(pairs: list[tuple[Path, Path]]) -> None:
    for a, b in pairs:
        subprocess.run(["cp", "-c", str(a), str(b)], check=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--before", type=Path, required=True)
    ap.add_argument("--release", type=Path, default=HOME / "release")
    a = ap.parse_args()
    manifest = json.loads((a.release / "manifest.json").read_text())
    number = lambda m: re.search(r"\d+\.\d+\.\d+", m["SoftwareVersion"])[0]      # noqa: E731
    version, was = number(manifest), number(json.loads((a.before / "manifest.json").read_text()))
    if manifest["Since"]["Release"] != was:
        raise SystemExit(f"{a.release} follows {manifest['Since']['Release']}, not {was}")
    old, new = HOME / "beside" / was, HOME / "beside" / version
    for kind in ("around", "map", "plates"):
        (new / kind).mkdir(parents=True, exist_ok=True)

    def section(p: dict) -> dict[str, int] | None:
        fid, rel = p["SectionUID"].replace(":", "-"), Path(p["Record"])
        if p["LastChanged"] == version:
            if not (a.before / rel).exists():
                return None
            r, q = (json.loads((d / rel).read_text()) for d in (a.release, a.before))
            png = rel.parent.parent / "images" / f"{fid}.png"
            if any(r[k] != q[k] for k in SAME) or (a.release / png).read_bytes() != (a.before / png).read_bytes():
                return None
        out = {}
        for kind in ("around", "map"):
            pairs = [(old / kind / f"{fid}{e}", new / kind / f"{fid}{e}") for e in (".webp", ".json")]
            if all(x.exists() for x, _ in pairs):
                clone([(x, y) for x, y in pairs if not y.exists()])
                out[kind] = 1
        return out

    features = [f["properties"] for f in json.loads((a.release / "catalog.geojson").read_text())["features"]]
    with ThreadPoolExecutor(8) as pool:
        got = list(pool.map(section, features))
    other = [p["SectionUID"] for p, g in zip(features, got) if g is None]
    maps = {p["Record"].split("/")[0] for p in features} - set(manifest["Since"]["ChangedSources"])
    kept = [m for m in sorted(maps) if (old / "plates" / f"{m}.json").exists()]
    clone([(old / "plates" / f"{m}.json", new / "plates" / f"{m}.json") for m in kept if not (new / "plates" / f"{m}.json").exists()])
    print(f"{version}: from {was} the wider pictures of {sum(g.get('around', 0) for g in got if g)} of {len(features)} sections, the printed maps of "
          f"{sum(g.get('map', 0) for g in got if g)}, and what is on the plates of {len(kept)} maps; {len(other)} sections drawn or placed otherwise or new"
          + (f": {', '.join(other[:12])}{' …' if len(other) > 12 else ''}" if other else ""))


if __name__ == "__main__":
    main()
