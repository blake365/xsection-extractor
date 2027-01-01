"""`LastDrawn` (SPEC.md §9.1) for a release built before its catalog had it: each section compared with the releases before, one by one.
Written to last_drawn.json in the release's folder, beside what was published and no part of it. The API's build and the next
release read it there.

    uv run python tools/last_drawn.py ~/bsg-cross/release-0.6.0 ~/bsg-cross/release-0.6.1 ... ~/bsg-cross/release     oldest first"""
import argparse
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from bsgx import unchanged


def drawn(job: tuple[str, str, list[tuple[str, Path]]]) -> tuple[str, str | None]:
    uid, record, releases = job
    out = None
    for (_, old), (name, new) in zip(releases, releases[1:]):
        if (new / record).exists() and not unchanged.same_drawing(new / record, old / record):
            out = name
    return uid, out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("releases", type=Path, nargs="+")
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    releases = [(unchanged.version_of(json.loads((d / "manifest.json").read_text())["SoftwareVersion"]), d) for d in a.releases]
    last = releases[-1][1]
    rows = {p["SectionUID"]: p for f in json.loads((last / "catalog.geojson").read_text())["features"] for p in [f["properties"]]}
    with ProcessPoolExecutor(a.workers) as pool:
        got = dict(pool.map(drawn, [(u, p["Record"], releases) for u, p in rows.items()], chunksize=40))
    first = releases[0][0]
    out = {u: v or first for u, v in got.items()}
    order = lambda v: [int(n) for n in v.split(".")]      # noqa: E731
    if wrong := [u for u, v in out.items() if order(v) > order(rows[u]["LastChanged"])]:
        raise SystemExit(f"drawn later than changed: {wrong[:5]}")
    (last / "last_drawn.json").write_text(json.dumps(out))
    print(f"{releases[-1][0]}: last drawn in {dict(Counter(out.values()))}; {sum(out[u] != p['LastChanged'] for u, p in rows.items())} of {len(out)} earlier than last changed")


if __name__ == "__main__":
    main()
