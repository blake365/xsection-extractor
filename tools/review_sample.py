"""A random sample of the sections that pass and nobody has reviewed, for the review page's list of them (bsg-cross-review, SPEC.md).

What people find wrong in it says how much is wrong in the passes nobody will look at (Blake, 2027-01-02). It is drawn apart for each
kind of drawing, as each is read another way: born-digital plates, colored scans, scans without color, and folio strips. At most one
section a map of a kind, as the faults of one map's sections go together. Every four in a row are one of each kind, so that it is a fair
sample wherever one stops.

    uv run python tools/review_sample.py ../bsg-cross-review/src/sample.json [--each 60] [--seed 20270102]

Draw it once: sections that were looked at can't be drawn again, and a second sample is another one.
"""
import argparse
import json
import random
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

HOME = Path.home() / "bsg-cross"
KINDS = ["born-digital", "colored scan", "uncolored scan", "folio strip"]


def drawings() -> dict[tuple[str, str], set[str]]:
    """What kind of drawing each scanned section is, by map and letter (`section.drawing` in its record)."""
    out = defaultdict(set)
    with sqlite3.connect(f"file:{HOME}/bsgx.db?mode=ro", uri=True) as conn:
        for nid, label, path in conn.execute("SELECT ngmdb_id, label, record_path FROM sections WHERE status IN ('qa_pass', 'qa_review')"):
            kind = (json.loads(Path(path).read_text())["section"].get("drawing") or {}).get("kind")
            if kind:
                out[str(nid), label].add(kind)
    return out


def kind_of(r: dict, drawn: dict) -> str:
    if r["Provenance"]["ExtractionMethod"].startswith("vector"):
        return "born-digital"
    if (r["Provenance"]["GeoreferenceMethod"] or "").startswith("folio strip"):
        return "folio strip"
    _, nid, letter = r["SectionUID"].split(":")
    return "colored scan" if "coloured" in drawn.get((nid, letter.split(".")[0]), {"coloured"}) else "uncolored scan"


def main() -> None:
    args = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    args.add_argument("out", type=Path)
    args.add_argument("--each", type=int, default=60)
    args.add_argument("--seed", type=int, default=20270102)
    a = args.parse_args()
    if a.out.exists():
        raise SystemExit(f"{a.out} is there already: a sample is drawn once")
    drawn, pool = drawings(), defaultdict(list)
    for f in sorted((HOME / "release").glob("ngmdb-*/sections/*.json")):
        r = json.loads(f.read_text())
        if r["QA"]["QAStatus"] == "pass" and not (r.get("Review") or {}).get("Parts"):
            pool[kind_of(r, drawn)].append(r["SectionUID"])
    rng, picked = random.Random(a.seed), {}
    for kind in KINDS:
        rng.shuffle(pool[kind])
        maps, picked[kind] = set(), []
        for uid in pool[kind]:
            if (on := uid.split(":")[1]) not in maps and len(picked[kind]) < a.each:
                maps.add(on)
                picked[kind].append(uid)
    order = []
    for row in zip(*(picked[k] for k in KINDS), strict=True):
        row = list(zip(row, KINDS, strict=True))
        rng.shuffle(row)
        order += row
    release = json.loads((HOME / "release" / "manifest.json").read_text())["SoftwareVersion"].split()[1]
    of = {k: len(pool[k]) for k in KINDS}
    a.out.write_text(json.dumps({"drawn_from": release, "seed": a.seed, "passes_of_each_kind": of, "kinds": KINDS,
                                 "sections": [[uid, KINDS.index(k)] for uid, k in order]}, separators=(",", ":")) + "\n")
    print(len(order), "sections of", sum(of.values()), of, dict(Counter(k for _, k in order)))


if __name__ == "__main__":
    main()
