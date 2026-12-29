"""Recheck maps in parallel and say what changed.

    uv run python tools/recheck.py --core          # the core set: after a change to the pipeline (minutes)
    uv run python tools/recheck.py --core --ids 20846 4499   # and the maps the change is aimed at
    uv run python tools/recheck.py --touched vtrace._bent_search --random 10   # the maps a changed step runs on, and ten others
    uv run python tools/recheck.py --showing surface_line --most 30            # thirty of those where it did something
    uv run python tools/recheck.py                 # every map with a sheet fetched (hours)
    uv run python tools/recheck.py --all           # and those set aside, which have nothing to find
    uv run python tools/recheck.py --area moab
    uv run python tools/recheck.py --ids 67308 10118 --workers 2
    uv run python tools/recheck.py --core --saved  # after a change to what is read in the sections, not to where they lie
    uv run python tools/recheck.py --pick-core     # choose the core set again from the records as they are

The core set (`sources/recheck_core.json`) is a few dozen maps that between
them go through every way the pipeline has of reading a plate: each kind of
plate, way of finding the surface, the line and the map face, each scale and
age, with a section that passes or is a review on each, so that a change
that breaks one of those ways shows up as a section that moved. Checking
every map after every change stopped being possible at 160 maps and 40
minutes (2026-12-09). `--pick-core` takes, for every such way, the two
quickest maps that have a pass or a review by it, and leaves out maps slower
than CORE_SLOWEST seconds unless a way has no other. It is picked again when
a state has been added, not before every run: a set that changes with the
records can't show what a change did.

Maps with nothing to find (`sources/set_aside.json`: no plate in the file, no
section drawn, none with a line on the ground) are left out of a run of every
map or of an area. `--ids` checks one all the same, and one with a pass or a
review on record is never left out.

Runs `bsgx check --id <id>` for each map in its own process, several at a
time, then compares every section's record with what it was before: QA
status, fit, polygons, share of area with a unit, units, faults, and where
the map says it lies along its line (`map_match`). A change
anywhere in the pipeline is scored on all maps, passing ones included (three
of the regressions caught on 2026-12-07 were on maps that passed). The list
is kept with the run's logs (`cache/recheck/<time>/changes.txt`), with the
records as they were before (`before.json`).

With `--saved` each map starts from where its last full check placed its
sections, if none of the code and nothing else that placed them has changed
since (src/bsgx/placed.py), and is checked in full if any has: a change to
how polygons are drawn, named or graded is then checked without finding and
placing every section again, with the same records at the end. The run says how many
maps started so, and why the others did not. Before a release every map is
checked in full.

Each check uses one core, and from under 1 GB to 4 GB at its peak (half the
core set under 1.9 GB; the largest sheets more: SIM-2860 11 GB). Measured
on 28 maps five at a time: 6.3 min against 33 min one after another, and
the same records to the last field. Memory is what limits how many run at
once, not cores, so checks are started by memory: each map's peak at its
last check is kept (`cache/recheck/usage.json`, with the processor time it
took, which a first run's wait on the vision model is not part of), and a
map is started when nine tenths of its peak fits in what is left of
`--memory` (three fifths of the machine's, unless given), up to `--workers`
at once. A map not checked before counts as a fifth of the memory: five at
a time, as it always was. Maps start in order, slowest first; while one
does not fit yet, those after it start in what is left where that does not
put it off (`next_to_start`). Vision calls are capped across
processes (BSGX_VISION_SLOTS, default 6), so a run on maps the model hasn't
seen is slower, not riskier.

Logs go to ~/bsg-cross/cache/recheck/<time>/<id>.log.
"""

import argparse
import json
import os
import pickle
import random
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from pathlib import Path

from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bsgx import db  # noqa: E402
from bsgx.config import CACHE_DIR  # noqa: E402

FIELDS = ("status", "r", "rmse_ft", "offset_m", "polygons", "unit_area_pct", "units", "faults", "map_offset_m")
CORE = Path(__file__).resolve().parents[1] / "sources" / "recheck_core.json"
SET_ASIDE = CORE.with_name("set_aside.json")      # maps with nothing to find, and why
CORE_EACH = 2          # maps wanted for each way of reading a plate
CORE_SLOWEST = 150     # seconds; a slower map is taken only where a way has no other


def ways(d: dict, series: str) -> set[str]:
    """The ways the pipeline read one section, from its record."""
    plate, sec, trace, face = d.get("plate", {}), d.get("section", {}), d.get("trace") or {}, d.get("map_face") or {}
    scale, year = d.get("map", {}).get("scale") or 0, d.get("map", {}).get("year") or 0
    out = {f"plate: {plate.get('kind')}", f"text: {plate.get('text_layer')}",
           f"surface: {sec.get('surface_method')}", f"letters: {sec.get('label_source')}",
           f"face: {face.get('method')}",
           "scale: " + ("1:24,000 or larger" if scale <= 24_000 else "to 1:62,500" if scale <= 62_500 else
                        "to 1:125,000" if scale <= 125_000 else "smaller"),
           "age: " + ("since 2000" if year >= 2000 else "1980s and 1990s" if year >= 1980 else
                      "1930s to 1970s" if year >= 1930 else "before 1930"),
           "series: " + re.sub(r"\s+(?:[A-Z][A-Za-z]{0,3}[- ]?)?\d.*$", "", series or "")}
    out |= {f"line: {t}" for t in (trace.get("method") or "none").split("+")}
    if plate.get("rotation"):
        out.add("plate: read turned")
    if trace.get("plate") and plate and d.get("sheet_member") and d["sheet_member"] not in trace["plate"]:
        out.add("line: on another plate")
    if face.get("graticule") or face.get("graticule_fit") or face.get("graticule_points"):
        out.add("face: corners from latitude and longitude labels")
    if any(ln.get("Type") == "fault" for ln in d.get("contacts_and_faults", [])):
        out.add("faults read")
    if (d.get("scales") or {}).get("reviewer"):
        out.add("a reviewer's correction")
    return {w for w in out if not w.endswith(": None")}


def pick_core(conn) -> None:
    times = json.loads((CACHE_DIR / "recheck" / "durations.json").read_text())
    by_map: dict[int, dict] = {}
    for row in conn.execute("SELECT s.ngmdb_id, s.record_path, s.status, m.series FROM sections s JOIN maps m USING (ngmdb_id)"):
        path = Path(row["record_path"])
        if not path.exists():
            continue
        m = by_map.setdefault(row["ngmdb_id"], {"series": row["series"], "ways": set(), "status": {},
                                                "seconds": times.get(str(row["ngmdb_id"]), 1e9)})
        m["status"][row["status"]] = m["status"].get(row["status"], 0) + 1
        if row["status"] in ("qa_pass", "qa_review"):      # a way is covered by a section that can be seen to break
            m["ways"] |= ways(json.loads(path.read_text()), row["series"])
    every = set().union(*(m["ways"] for m in by_map.values()))
    need = {w: CORE_EACH for w in every}
    core: dict[int, list[str]] = {}
    # Quick maps first, each taken for the ways it is still wanted for; then the
    # slow ones, for whatever no quick map goes through.
    for slow in (False, True):
        for i, m in sorted(by_map.items(), key=lambda kv: kv[1]["seconds"]):
            if (m["seconds"] > CORE_SLOWEST) != slow or i in core:
                continue
            wanted = sorted(w for w in m["ways"] if need[w] > 0)
            if wanted:
                core[i] = wanted
                for w in m["ways"]:
                    need[w] -= 1
    rows = [{"ngmdb_id": i, "series": by_map[i]["series"], "seconds": round(by_map[i]["seconds"]),
             "sections": dict(sorted(by_map[i]["status"].items())), "taken_for": core[i]} for i in sorted(core)]
    CORE.write_text(json.dumps(rows, indent=1) + "\n")
    secs = sum(r["seconds"] for r in rows)
    passes = sum(r["sections"].get("qa_pass", 0) for r in rows)
    print(f"core set: {len(rows)} of {len(by_map)} maps with a section, {len(every)} ways of reading a plate, "
          f"{passes} passing sections; {secs / 60:.0f} min of work, about {secs / 60 / 5:.0f} min five at a time")
    print(f"wrote {CORE.relative_to(CORE.parents[1])}")


def snapshot(conn, ids: list[int]) -> dict[str, dict]:
    """What each section's record says now, keyed "<ngmdb_id>:<label>:<sheet>"."""
    out = {}
    marks = ",".join("?" * len(ids))
    for row in conn.execute(f"SELECT ngmdb_id, label, sha256, record_path, m.series FROM sections "
                            f"JOIN maps m USING (ngmdb_id) WHERE ngmdb_id IN ({marks})", ids):
        path = Path(row["record_path"])
        if not path.exists():
            continue
        d = json.loads(path.read_text())
        q = d.get("qa", {})
        total = with_unit = 0.0
        for p in d.get("polygons", []):
            if len(p["exterior"]) < 3:
                continue
            a = Polygon(p["exterior"]).buffer(0).area
            total += a
            with_unit += a if p.get("symbol") else 0.0
        out[f"{row['ngmdb_id']}:{row['label']}:{row['sha256'][:4]}"] = {
            "series": row["series"],
            "status": q.get("status"),
            "r": round(q["corr_at_best_offset"], 3) if "corr_at_best_offset" in q else None,
            "rmse_ft": round(q["rmse_at_best_offset_ft"]) if "rmse_at_best_offset_ft" in q else None,
            "offset_m": q.get("best_offset_m"),
            "polygons": len(d.get("polygons", [])),
            "unit_area_pct": round(100 * with_unit / total) if total else None,
            "units": len(d.get("units", {})),
            "faults": sum(1 for ln in d.get("contacts_and_faults", []) if ln.get("Type") == "fault"),
            "map_offset_m": (d.get("map_match") or {}).get("best_offset_m"),
        }
    return out


MINUTES = float(os.environ.get("RECHECK_MINUTES", "45"))    # for one map's check
MACHINE_GB = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / 2**30
# What a check is counted at, of its peak at its last one. It is at its peak for
# moments and holds some 0.6 of it on average, so the checks that run together
# are hardly at theirs together. At 1.3, as it was, 282 maps ran 2.2 at a time and
# took 188 minutes on 15 cores (2026-12-25); at 0.9 the same maps come to two
# thirds of the time. What keeps that safe is `free_gb`: none is started, whatever
# the sum says, unless its peak is free on the machine now.
MEMORY_SHARE = 0.9
MEMORY_LEFT_GB = 2.0    # and this much besides


MAXRSS_GB = 2**30 if sys.platform == "darwin" else 2**20      # ru_maxrss is bytes on macOS, kilobytes on Linux


def run_one(ngmdb_id: int, log_dir: Path, *flags: str) -> tuple[int, float, int, float, float]:
    """One map's check, stopped after MINUTES: Bulletin 944-C ran 97 minutes
    with nothing in its log and held a state's run until that was stopped
    too. The longest check that did finish took 50 (Bulletin 1055-H, 47
    plates, five fails). Returns the map, the seconds it took, its exit
    code, the processor seconds it and its children used, and its peak
    memory in GB (the process is waited for with `os.wait4`, which says)."""
    start = time.time()
    # This environment's own `bsgx`, not `uv run`: stopping `uv` leaves the check
    # under it running, outside the count of the memory (PP 215 ran on an hour).
    own = Path(sys.executable).with_name("bsgx")
    exe = str(own) if own.exists() else shutil.which("bsgx")
    cmd = ([exe] if exe else ["uv", "run", "bsgx"]) + ["check", "--id", str(ngmdb_id), *flags]
    with open(log_dir / f"{ngmdb_id}.log", "w") as log:
        proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT)
        while True:
            pid, status, used = os.wait4(proc.pid, os.WNOHANG)
            if pid:
                code = os.waitstatus_to_exitcode(status)
                break
            if time.time() - start > MINUTES * 60:
                proc.kill()
                _, _, used = os.wait4(proc.pid, 0)
                log.write(f"\nstopped after {MINUTES:.0f} minutes; nothing is recorded for this map\n")
                code = 124
                break
            time.sleep(0.5)
        proc.returncode = code      # it has been waited for: nothing is left for Popen to collect
    return ngmdb_id, time.time() - start, code, used.ru_utime + used.ru_stime, used.ru_maxrss / MAXRSS_GB


def chosen(conn, functions: list[str], marks: list[str], others: int, most: int | None, ids: set[int]) -> list[int]:
    """The maps that use a changed step, and some others.

    What each map's sections were placed by is kept with them, every function
    of the package that ran (src/bsgx/placed.py), so the maps a change to one
    can move are known (`functions`): 8 of 855 for a scale read from
    coordinates. Many run on nearly every map and mostly find nothing to do;
    what they did where they did is in the records (`marks`: a word in a
    line's method, a key of a section): a line lettered SURFACE was looked for
    on 676 maps and taken on few. `most` takes that many of them at random."""
    from bsgx.placed import FOLDER
    aside = {r["ngmdb_id"] for r in json.loads(SET_ASIDE.read_text())}
    have = {r[0] for r in conn.execute("SELECT DISTINCT ngmdb_id FROM sections")} - aside
    wanted = {f"f:{f.replace('.', ':', 1)}" for f in functions if "." in f}
    names = {f for f in functions if "." not in f}
    hit, seen = {}, set()
    for path in FOLDER.glob("*.pkl") if functions else ():
        ran = pickle.loads(path.read_bytes())["code"]
        for key in ran:
            if key in wanted or (key.startswith("f:") and key.split(":")[2].split(".")[-1] in names):
                hit.setdefault(int(path.stem), set()).add(key)
                seen.add(key)
    missing = [f for f in functions if not any(k == f"f:{f.replace('.', ':', 1)}" or k.split(":")[2].split(".")[-1] == f for k in seen)]
    if missing:
        raise SystemExit(f"no map's placing ran {', '.join(missing)}: a new step? name what calls it, or the maps with --ids")
    for ngmdb_id, path in conn.execute("SELECT ngmdb_id, record_path FROM sections") if marks else ():
        rec = json.loads(Path(path).read_text())
        said = {*re.split(r"[+ ]", (rec.get("trace") or {}).get("method") or ""), *(rec.get("section") or {}), *(rec.get("qa") or {}),
                *(rec.get("trace") or {}), *((rec["qa"].get("allowed") or {}).get("by") or [])}
        if said & set(marks):
            hit.setdefault(ngmdb_id, set()).add("record")
    touched = sorted(set(hit) & have)
    picked = set(touched) if not most or most >= len(touched) else set(random.sample(touched, most))
    rest = sorted(have - picked - ids - set(touched))
    extra = random.sample(rest, min(others, len(rest)))
    if functions or marks:
        print(f"{len(touched)} map(s) by {', '.join([*functions, *marks])}" + (f"; {len(picked)} of them at random" if len(picked) < len(touched) else ""))
    if extra:
        print(f"others at random: {' '.join(map(str, sorted(extra)))}")
    return sorted(picked | ids | set(extra))


def free_gb() -> float | None:
    """The memory the machine could give a new process now, in GB, or None
    where it doesn't say."""
    try:
        if sys.platform == "darwin":
            out = subprocess.run(["vm_stat"], capture_output=True, text=True, timeout=5).stdout
            size = int(re.search(r"page size of (\d+)", out)[1])
            pages = {k: int(v) for k, v in re.findall(r"^Pages ([\w -]+):\s+(\d+)\.", out, re.M)}
            return size * sum(pages.get(k, 0) for k in ("free", "inactive", "speculative", "purgeable")) / 2**30
        return int(re.search(r"^MemAvailable:\s+(\d+) kB", Path("/proc/meminfo").read_text(), re.M)[1]) / 2**20
    except (OSError, TypeError, ValueError, subprocess.SubprocessError):
        return None


def next_to_start(waiting: list[int], running: list[tuple[int, float]], now: float, memory: float,
                  needs, takes) -> int | None:
    """Which of the waiting maps to start now, as its place in the list, or None.

    The first, if its memory fits (`needs`, GB). If not, it will when enough of
    the running ones, (map, when it started), have ended, by the seconds each
    took last time (`takes`); until then the first of the others that fits now
    and will have ended by then, or that fits beside it, goes ahead of it. By
    the times and peaks of 2026-12-22 that takes a sixth off a run of every map
    or of the core set. Starting whatever fits, whether or not it puts the
    first one off, is a little slower, and leaves the largest to the end."""
    if not running:
        return 0
    free = memory - sum(needs(i) for i, _ in running)
    if needs(waiting[0]) <= free + 1e-6:     # (five fifths of the memory are all of it)
        return 0
    room, when = free, now
    for ends, i in sorted((max(now, began + takes(i)), i) for i, began in running):
        room, when = room + needs(i), ends
        if needs(waiting[0]) <= room + 1e-6:
            break
    spare = room - needs(waiting[0])
    return next((k for k, i in enumerate(waiting)
                 if needs(i) <= free and (now + takes(i) <= when or needs(i) <= spare)), None)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--ids", type=int, nargs="*", help="NGMDB ids (default: every map with sections)")
    ap.add_argument("--area", help="only maps of this area")
    ap.add_argument("--workers", type=int, default=max(1, min(8, (os.cpu_count() or 6) - 4)),
                    help="the most checks at once, memory allowing (default: 8, or four fewer than the cores)")
    ap.add_argument("--memory", type=float, default=round(0.6 * MACHINE_GB, 1),
                    help="GB the checks running at once may use between them, by each map's peak at its last "
                         "check (default: three fifths of the machine's)")
    ap.add_argument("--unknown", type=float, metavar="GB",
                    help="GB a map never checked before counts as (default: a fifth of --memory; the 139 of California "
                         "peaked at 2.7 on average, half of them under 2.6)")
    ap.add_argument("--core", action="store_true", help="the core set (sources/recheck_core.json), with --ids added to it")
    ap.add_argument("--saved", action="store_true",
                    help="start each map from its sections as last placed, where nothing that placed them has changed")
    ap.add_argument("--touched", nargs="*", metavar="FUNCTION", default=[],
                    help="the maps whose last placing ran any of these functions of the package (check._bent_search, "
                         "or its name alone); with --random, others too")
    ap.add_argument("--showing", nargs="*", metavar="MARK", default=[],
                    help="the maps with a record that shows a step did something: a word of a line's method (followed, "
                         "bent_letters), a key of the section, its trace or its qa (surface_line, slant_by, held), an allowance (flat)")
    ap.add_argument("--random", type=int, default=0, metavar="N",
                    help="and N other maps with sections, chosen at random: for what nobody expected")
    ap.add_argument("--most", type=int, metavar="N", help="of the maps --touched and --showing find, N at random")
    ap.add_argument("--list", action="store_true", help="say which maps would be checked and how long they took, and stop")
    ap.add_argument("--all", action="store_true", help="also the maps set aside (sources/set_aside.json)")
    ap.add_argument("--pick-core", action="store_true", help="choose the core set again and stop")
    args = ap.parse_args()

    conn = db.connect()
    if args.pick_core:
        pick_core(conn)
        return
    if args.touched or args.showing or args.random:
        if args.area or args.core or args.all:
            raise SystemExit("--touched, --showing and --random go with --ids, not with --core, --area or --all")
        ids = chosen(conn, args.touched, args.showing, args.random, args.most, set(args.ids or []))
    elif args.core:
        ids = sorted({r["ngmdb_id"] for r in json.loads(CORE.read_text())} | set(args.ids or []))
    elif args.ids:
        ids = args.ids
    elif args.area:
        ids = [r[0] for r in conn.execute(
            "SELECT DISTINCT ngmdb_id FROM sections WHERE ngmdb_id IN (SELECT ngmdb_id FROM area_maps WHERE area = ?) "
            "ORDER BY ngmdb_id", (args.area,))]
    else:
        # every map with a sheet fetched, not only those with a section found:
        # a map on which nothing was found is the one a fix is most likely for
        ids = [r[0] for r in conn.execute("SELECT ngmdb_id FROM sheets UNION SELECT ngmdb_id FROM sections ORDER BY 1")]
    if not (args.core or args.ids or args.all or args.touched or args.showing or args.random):
        aside = {r["ngmdb_id"] for r in json.loads(SET_ASIDE.read_text())}
        aside -= {r[0] for r in conn.execute("SELECT ngmdb_id FROM sections WHERE status IN ('qa_pass', 'qa_review')")}
        left_out = [i for i in ids if i in aside]
        ids = [i for i in ids if i not in aside]
        if left_out:
            print(f"{len(left_out)} map(s) with nothing to find left out (sources/set_aside.json; --all checks them too)")
    if not ids:
        raise SystemExit("no maps to check")

    # Slowest first, going by the last run, so the long ones don't end up alone at the end.
    times_path = CACHE_DIR / "recheck" / "durations.json"
    last = json.loads(times_path.read_text()) if times_path.exists() else {}
    # (a map that starts from its sections as placed takes less of both: kept apart, and gone by first)
    short_path = CACHE_DIR / "recheck" / "saved.json"
    short = json.loads(short_path.read_text()) if args.saved and short_path.exists() else {}
    full = dict(last)
    last |= {i: s["s"] for i, s in short.items()}
    ids.sort(key=lambda i: -last.get(str(i), 1e9))
    print(f"{len(ids)} map(s), {sum(last.get(str(i), 0) for i in ids) / 60:.0f} minutes one after another at their last checks"
          + (f" ({sum(str(i) not in last for i in ids)} never checked)" if any(str(i) not in last for i in ids) else ""))
    if args.list:
        print(*ids)
        return

    # What each map's last check used: its peak memory decides how many run at once.
    usage_path = CACHE_DIR / "recheck" / "usage.json"
    usage = json.loads(usage_path.read_text()) if usage_path.exists() else {}

    def needs(i: int) -> float:
        known = (short.get(str(i)) or usage.get(str(i), {})).get("peak_gb")
        return min(args.memory, MEMORY_SHARE * known) if known else args.unknown or args.memory / 5

    before = snapshot(conn, ids)
    log_dir = CACHE_DIR / "recheck" / time.strftime("%Y%m%d-%H%M%S")
    log_dir.mkdir(parents=True, exist_ok=True)
    print(f"{len(ids)} map(s), up to {args.workers} at a time in {args.memory:.0f} GB "
          f"({sum(str(i) in usage for i in ids)} with a peak on record); logs in {log_dir}")
    start = time.time()
    failed, limited, unanswered = [], [], 0
    began_placed, placed_again = 0, {}
    waiting, running, most = list(ids), {}, 0.0
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        while waiting or running:
            while waiting and len(running) < args.workers:
                now = time.time()
                k = next_to_start(waiting, list(running.values()), now, args.memory, needs,
                                  lambda i: last.get(str(i), 1e9))
                if k is None:
                    break
                free = free_gb() if running else None       # (with none running the first starts, whatever it takes)
                if free is not None and free < needs(waiting[k]) / MEMORY_SHARE + MEMORY_LEFT_GB:
                    break
                ngmdb_id = waiting.pop(k)
                running[pool.submit(run_one, ngmdb_id, log_dir, *(["--saved"] if args.saved else []))] = (ngmdb_id, now)
            for done in wait(running, timeout=15 if waiting else None, return_when=FIRST_COMPLETED)[0]:
                del running[done]
                ngmdb_id, secs, code, cpu, peak = done.result()
                text = (log_dir / f"{ngmdb_id}.log").read_text()
                from_placed = re.search(r"^sections as placed ", text, re.M)
                if from_placed:
                    began_placed += 1
                    if code == 0:
                        short[str(ngmdb_id)] = {"s": round(secs, 1), "cpu_s": round(cpu, 1), "peak_gb": round(peak, 2)}
                else:
                    full[str(ngmdb_id)] = round(secs, 1)
                    short.pop(str(ngmdb_id), None)
                    if code == 0:       # a check that was stopped says nothing of what the whole of it takes
                        usage[str(ngmdb_id)] = {"cpu_s": round(cpu, 1), "peak_gb": round(peak, 2)}
                if why := re.search(r"^placed again: (.*)", text, re.M):
                    placed_again.setdefault(why[1], []).append(ngmdb_id)
                most = max(most, peak)
                if code != 0 or "Traceback" in text:
                    failed.append(ngmdb_id)
                if re.search(r"^vision usage limit", text, re.M):   # the message itself, not a traceback quoting it
                    limited.append(ngmdb_id)
                unanswered += sum(int(n) for n in re.findall(r"^(\d+) vision call\(s\) got no reply", text, re.M))
                print(f"  {ngmdb_id}: {secs:.0f} s, {peak:.1f} GB" +
                      ("  FAILED, see its log" if ngmdb_id in failed else ""), flush=True)
    times_path.write_text(json.dumps(full, indent=1))
    if args.saved:
        short_path.write_text(json.dumps(short, indent=1))
    usage_path.write_text(json.dumps(usage, indent=1))
    wall = time.time() - start

    after = snapshot(db.connect(), ids)
    # what moved, printed and kept with the logs (changes.txt), and the records
    # as they were before (before.json), for when the printout is cut short
    (log_dir / "before.json").write_text(json.dumps(before, indent=0, default=str))
    lines = []
    for key in sorted(set(before) | set(after)):
        x, y = before.get(key), after.get(key)
        if x is None or y is None:
            one = x or y
            lines.append(f"{key:16} {one['series'][:26]:26} {'gone' if y is None else 'new'}: {one['status']}")
            continue
        diff = [f"{f} {x[f]} -> {y[f]}" for f in FIELDS if x[f] != y[f]]
        if diff:
            lines.append(f"{key:16} {x['series'][:26]:26} " + "; ".join(diff))
    changed = len(lines)
    for line in lines:
        print(line)
    (log_dir / "changes.txt").write_text("\n".join(lines) + ("\n" if lines else ""))
    counts = {}
    for v in after.values():
        counts[v["status"]] = counts.get(v["status"], 0) + 1
    print(f"\n{changed} section(s) changed of {len(after)}; " +
          ", ".join(f"{k}: {v}" for k, v in sorted(counts.items(), key=lambda kv: str(kv[0]))) +
          f"; {wall / 60:.1f} min, the largest check {most:.1f} GB")
    if args.saved:
        print(f"{began_placed} map(s) started from their sections as placed before")
        for why, which in sorted(placed_again.items(), key=lambda kv: -len(kv[1])):
            print(f"{len(which)} checked in full ({', '.join(map(str, which[:8]))}{', ...' if len(which) > 8 else ''}): {why}")
    if unanswered:
        print(f"{unanswered} vision call(s) got no reply; they are asked again on the next run")
    if limited:
        print(f"vision usage limit hit on {len(limited)} map(s): {', '.join(map(str, limited))}. "
              "Their records are unchanged; run again after the reset.")
    if failed:
        raise SystemExit(f"checks failed for: {', '.join(map(str, failed))}")


if __name__ == "__main__":
    main()
