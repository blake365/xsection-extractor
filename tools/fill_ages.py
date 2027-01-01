"""Ages for units that have a name and none, and epochs for those with a period only ("Upper Jurassic" for "JURASSIC"), from the map's
printed legend, in records made before `check` did it (`legendages.py`; the first used 2027-01-01, the epochs later that day). Only
those units' ages change, in a record's legend and its units.

    uv run python tools/fill_ages.py --list              the maps that draw such units, how many, and how long it may take
    uv run python tools/fill_ages.py 20506 4458 @FILE    these maps
    uv run python tools/fill_ages.py --all --workers 6   every map with one (an hour or more the first time; not without Blake's yes)
    uv run python tools/fill_ages.py --all --part 1/3    the first third of them

A map whose questions have kept answers asks nothing. Exit 75: the vision model's usage limit; run it again after the reset,
what is done stays done."""
import argparse
import json
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


def lacking(conn) -> dict[int, tuple[int, int]]:
    """The maps that draw a unit with a name and no age, or a period's for one, and how many of each their sections draw."""
    from bsgx import legendages

    out: dict[int, tuple[int, int]] = {}
    for i, path in conn.execute("SELECT ngmdb_id, record_path FROM sections WHERE status IN ('qa_pass', 'qa_review')"):
        if Path(path).exists():
            units = [u for u in (json.loads(Path(path).read_text()).get("units") or {}).values() if u.get("name")]
            none, period = sum(not u.get("age") for u in units), sum(legendages.plain(u) for u in units)
            if none or period:
                had = out.get(i, (0, 0))
                out[i] = had[0] + none, had[1] + period
    return out


def one_map(i: int) -> int:
    import pymupdf

    from bsgx import caches, legendages, vision
    from bsgx.check import OUT_DIR, text_files
    from bsgx.db import connect
    from bsgx.reviewui import plates_of

    pymupdf.TOOLS.mupdf_display_errors(False)
    conn = connect()
    caches.begin()
    paths = [Path(p) for p, in conn.execute("SELECT record_path FROM sections WHERE ngmdb_id = ?", (i,)).fetchall()]
    try:
        lacked, n, period, m = legendages.fill(paths, plates_of(i), text_files(conn, i), lambda *a: None)
    except vision.UsageLimit as e:
        print(f"{i} vision usage limit: {e}", flush=True)
        return 75
    kept = OUT_DIR / str(i) / "caches.json"
    if kept.exists():
        caches.used.update(json.loads(kept.read_text()))
        caches.write(i)
    print(f"{i} {lacked} without an age, {n} found; {period} with a period only, {m} closer" + (f", {vision.failed_calls} call(s) failed" if vision.failed_calls else ""), flush=True)
    return 76 if vision.failed_calls else 0


def each(script: str, ids: list[int], workers: int, *more: str) -> int:
    """Runs a script on each map (`script --here ID`), several at once, and says how it went; the exit code for all of them."""
    stop, began, codes, lock = threading.Event(), time.time(), {}, threading.Lock()

    def run(i: int) -> None:
        if stop.is_set():
            return
        got = subprocess.run([sys.executable, script, "--here", str(i), *more], capture_output=True, text=True)
        if got.returncode == 75:
            stop.set()
        with lock:
            codes[i] = got.returncode
            print((got.stdout.strip() or got.stderr[-800:].strip()) + f"  [{len(codes)}/{len(ids)}, {(time.time() - began) / 60:.1f} min]", flush=True)

    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(run, ids))
    bad = {c: [i for i, k in codes.items() if k == c] for c in sorted(set(codes.values())) if c}
    print("ALL DONE" if not bad and len(codes) == len(ids) else
          "; ".join(f"exit {c}: {' '.join(map(str, v))}" for c, v in bad.items()) + (f"; {len(ids) - len(codes)} not begun" if len(codes) < len(ids) else ""), flush=True)
    return 75 if 75 in bad else 1 if bad else 0


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("maps", nargs="*", help="NGMDB ids, or @FILE with one a line")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--part", help="K/N: of --all, one part of N")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--workers", type=int, default=6, help="maps at once")
    ap.add_argument("--here", action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args()
    ids = [int(x) for w in a.maps for x in (Path(w[1:]).read_text().split() if w.startswith("@") else [w])]
    if a.here:
        raise SystemExit(one_map(ids[0]))
    if a.all or a.list:
        from bsgx.db import connect

        some = lacking(connect())
        ids = sorted(some)
        if a.list:
            print(*(f"{i} {n} without, {k} with a period only" for i, (n, k) in sorted(some.items(), key=lambda x: -sum(x[1]))), sep="\n")
            print(f"{len(some)} maps, {sum(n for n, _ in some.values())} units without an age and {sum(k for _, k in some.values())} with a period only, "
                  f"a unit counted in each section that draws it; about {len(some) * 7 / 60:.0f} min with {a.workers} at once")
            return
        if a.part:
            k, n = map(int, a.part.split("/"))
            ids = ids[k - 1::n]
    raise SystemExit(each(__file__, ids, a.workers))

if __name__ == "__main__":
    main()
