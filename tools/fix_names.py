"""Unit names that were read off a legend in part, or with a heading, a note or a description joined to them, put right in records
made before `check` did it (`legendnames.py`; first used 2027-01-01). Only names change, and what was joined to one goes to its
description; an entry keeps what was read before (`name_read`).

    uv run python tools/fix_names.py --list              the maps with such names, how many, and how long it may take
    uv run python tools/fix_names.py --try 4474 34069    what these maps' names would become; no record changes
    uv run python tools/fix_names.py 4474 34069 @FILE    these maps
    uv run python tools/fix_names.py --all --workers 6   every map with one (some 25 minutes the first time)

A map whose questions have kept answers asks nothing. Exit 75: the vision model's usage limit; run it again after the reset,
what is done stays done. Run `tools/fill_ages.py` on the same maps afterward: a whole name can find an age."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fill_ages import each  # noqa: E402


def records_of(conn, i: int) -> list[Path]:
    return [p for p in (Path(p) for p, in conn.execute("SELECT record_path FROM sections WHERE ngmdb_id = ?", (i,))) if p.exists()]


def one_map(i: int, trying: bool) -> int:
    import pymupdf

    from bsgx import caches, legendnames, vision
    from bsgx.check import OUT_DIR, text_files
    from bsgx.db import connect
    from bsgx.reviewui import plates_of

    pymupdf.TOOLS.mupdf_display_errors(False)
    conn = connect()
    caches.begin()
    paths, said = records_of(conn, i), []
    try:
        if trying:
            records = [json.loads(p.read_text()) for p in paths]
            rule, ask = legendnames.wrong(records)
            got = legendnames.found(records, lambda: plates_of(i), text_files(conn, i), said.append)
            for k in dict.fromkeys([*ask, *rule]):
                g = got.get(k)
                said.append(f"  {k[0]} [{ask[k][1] if k in ask else 'rule'}] {k[1][:70]!r} -> " + (f"{g['name'] or 'NO NAME'!r}" + (f" ({g['age']})" if g["age"] else "") if g else "NOT FOUND"))
            wrong, right, n = len({*rule, *ask}), len(got), 0
        else:
            wrong, right, n = legendnames.fill(paths, lambda: plates_of(i), text_files(conn, i), said.append)
    except vision.UsageLimit as e:
        print(f"{i} vision usage limit: {e}", flush=True)
        return 75
    kept = OUT_DIR / str(i) / "caches.json"
    if kept.exists() and not trying:
        caches.used.update(json.loads(kept.read_text()))
        caches.write(i)
    print(f"{i} {wrong} read wrong, {right} put right" + (f", {n} drawn" if n else "") + (f", {vision.failed_calls} call(s) failed" if vision.failed_calls else ""),
          *(said if trying else ()), sep="\n", flush=True)
    return 76 if vision.failed_calls else 0


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("maps", nargs="*", help="NGMDB ids, or @FILE with one a line")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--try", dest="trying", action="store_true", help="print what would change and write nothing")
    ap.add_argument("--workers", type=int, default=6, help="maps at once")
    ap.add_argument("--here", action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args()
    ids = [int(x) for w in a.maps for x in (Path(w[1:]).read_text().split() if w.startswith("@") else [w])]
    if a.here:
        raise SystemExit(one_map(ids[0], a.trying))
    if a.all or a.list:
        from bsgx import legendnames
        from bsgx.db import connect

        conn, some = connect(), {}
        for i, in conn.execute("SELECT DISTINCT ngmdb_id FROM sections WHERE status IN ('qa_pass', 'qa_review') ORDER BY 1").fetchall():
            rule, ask = legendnames.wrong([json.loads(p.read_text()) for p in records_of(conn, i)])
            if rule or ask:
                some[i] = len({*rule, *ask}), len(ask)
        if a.list:
            print(*(f"{i} {n}, {k} to be asked" for i, (n, k) in some.items()), sep="\n")
            asked = sum(k > 0 for _, k in some.values())
            print(f"{len(some)} maps, {sum(n for n, _ in some.values())} names; {asked} maps ask the model, about {asked * 6.5 / 60:.0f} min with {a.workers} at once")
            return
        ids = list(some)
    raise SystemExit(each(__file__, ids, a.workers, *(["--try"] if a.trying else [])))


if __name__ == "__main__":
    main()
