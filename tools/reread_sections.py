"""Read placed sections again from where they lie: their bodies of rock, names, contacts, faults and grade. For a change to
what is read in a section and not to where it lies, where a check would place every map again too (first used 2026-12-30, for
drawings read only down to the lowest height read on their scale).

    uv run python tools/reread_sections.py ID ID:LETTER ...         these maps' sections, or that one
    uv run python tools/reread_sections.py --below ID ...           only those whose drawing goes on under what was read
    uv run python tools/reread_sections.py --below --workers 6 @F   the ids listed in a file, six maps at once
    uv run python tools/reread_sections.py --fills ID ...           born-digital sections, read from the plate's own fills, in place of the others

`check --saved` starts from a map's kept placement (`cache/placed/`) only while nothing that placed it has changed. This takes
the placement whatever has changed since, and holds it against the record instead: a section is read again only where the line,
its length, the heights along it and the verdict on them are those of its record, and what comes out is kept only where they
still are. Only passes and reviews read from pixels are taken, or with --fills those read from a plate's fills (no folio strips), and only their
records, plots and statuses change. A record says which code read it again (`read_again`); `software` stays what placed it.

The tracing question lists the map's legend, which grows by what the sections before it name. A kept answer is looked for under
the legend at hand, then under that of the section's own record, and only where there is neither is the model asked, with the
record's (with BSGX_VISION=cache it is not asked, and the section is left). Which of the two a section was traced with varies: one
that misses when its whole map is named may have its answer when it is named by its letter, and the other way round.

A section is left as it was where a question went unanswered. Exit 75: the vision model's usage limit; 76: some questions
went unanswered, run it again; 1: something failed. With --below a run taken up again leaves out what this code has read
already."""
import argparse
import contextlib
import json
import os
import resource
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


class _Nowhere:
    """Stands in for the database while a section is read: its row is written once the reading is taken."""

    def execute(self, *a):
        return self

    def commit(self):
        pass


@contextlib.contextmanager
def traced_as_before(legend: list[dict]):
    """A section's tracing is looked for among the kept answers under the legend at hand, then under its record's own.
    Where neither has one, the model is asked with the record's, whose names it had (with BSGX_VISION=cache: not at all)."""
    from bsgx import bodies, vision

    real, only = bodies.trace, vision.CACHE_ONLY

    def trace(img, body, now, *a, **k):
        had = vision.not_cached
        vision.CACHE_ONLY = True
        try:
            for legend_asked in (now, legend) if legend else (now,):
                vision.not_cached = had
                got = real(img, body, legend_asked, *a, **k)
                if got is not None or vision.not_cached == had:
                    return got
        finally:
            vision.CACHE_ONLY = only
        if only:
            return None
        vision.not_cached = had
        return real(img, body, legend or now, *a, **k)

    bodies.trace = trace
    try:
        yield
    finally:
        bodies.trace = real


def plain(v):
    return json.loads(json.dumps(v))


def moved(old: dict, new: dict) -> list[str]:
    """What says that two records of a section don't lie in one place."""
    line = lambda r: [round(float(x), 7) for pt in r["trace"]["lonlat_nad83"] for x in pt] + [round(r["trace"]["length_m"], 2)]
    out = [] if line(old) == line(new) else ["line"]
    out += [k for k in ("distance_m", "section_ft", "dem_ft") if old["profile"][k] != new["profile"][k]]
    return out + (["verdict"] if old["qa"]["placement"] != new["qa"]["placement"] else [])


def fell(old: dict, new: dict) -> bool:
    """Whether the section's grade, or its geology's, is worse than it was."""
    order = ("pass", "review", "fail")
    rank = lambda r: (order.index(r["qa"]["status"][3:]), order.index((r["qa"].get("geology") or {}).get("status") or "fail"))
    return any(n > o for o, n in zip(rank(old), rank(new)))


def told(r: dict) -> str:
    g = r["qa"].get("geology") or {}
    faults = sum(l["Type"] != "contact" and "fault" in l["Type"] for l in r.get("contacts_and_faults") or [])
    return (f"{r['qa']['status'][3:]} (geology {g.get('status')}, named {g.get('named_share') or 0:.2f}, "
            f"{len(r.get('polygons') or [])} polygons, {len(r.get('units') or [])} units, {faults} fault lines)")


def one_map(ngmdb_id: int, letters: set[str], below: bool, fills: bool = False) -> int:
    from bsgx import caches, check, legendages, legendnames, sectionsymbols, placed, review, vision
    from bsgx.db import connect
    from bsgx.software import software_version

    said = lambda *a: print(f"{ngmdb_id}", *a, flush=True)
    quiet = lambda *a: None
    conn = connect()
    m = conn.execute("SELECT * FROM maps WHERE ngmdb_id = ?", (ngmdb_id,)).fetchone()
    records = {}
    for path, in conn.execute("SELECT record_path FROM sections WHERE ngmdb_id = ?", (ngmdb_id,)).fetchall():
        if Path(path).exists():
            r = json.loads(Path(path).read_text())
            records[r["sheet_sha256"], r["label"]] = Path(path), r
    bounds, snap = check.map_bounds(m, log=quiet)
    fixes = review.load()
    map_fix = review.map_entry(review.load_maps(), ngmdb_id)
    kept = placed.Saved(ngmdb_id, {})
    if kept.doc is None or kept.doc["form"] != placed.FORM:
        said("no placement kept: check it in full")
        return 1
    caches.begin()
    done, short, failed, seen = 0, 0, 0, set()
    with tempfile.TemporaryDirectory(dir=check.OUT_DIR / str(ngmdb_id), prefix=".again-") as apart:
        real, check.OUT_DIR = check.OUT_DIR, Path(apart)
        for what, p in kept.steps(check.sheet_files(conn, ngmdb_id), check.Plate):
            if what == "plates":
                plates, found = p["plates"], p["found"]
                legends = {"legend_fix": review.legend_corrections(map_fix), "texts": check.text_files(conn, ngmdb_id),
                           "log": quiet}
                prior = check._colour_prior(plates, found, legends) if fills else {}
                continue
            if what != "section":
                continue
            pl, s, letter = p["pl"], p["s"], p["letter"]
            path, old = records.get((pl.sha, letter), (None, None))
            if old is None or (letters and letter not in letters) or old["qa"]["status"] not in ("qa_pass", "qa_review") \
                    or bool(s.get("_fills")) != fills or not (fills or str(s.get("surface_method", "")).startswith("pixels")) or not old.get("polygons"):
                continue
            if plain(p["ends_lonlat"]) != old["trace"]["lonlat_nad83"] or p["status"] != old["qa"]["placement"]:
                continue        # another reading of this letter than the one on record
            if below and old.get("read_again") == software_version():
                seen.add((pl.sha, letter))      # by this code already: a run taken up again
                continue
            if below:
                trial = dict(s)
                check._to_its_base(pl, trial, p["ax"], found, letter, quiet)
                if not trial.get("base_below_scale"):
                    seen.add((pl.sha, letter))
                    continue
            if "limits_scale" in old["qa"]:     # which a kept placement from before that field lacks
                p["metrics"].setdefault("limits_scale", old["qa"]["limits_scale"])
            lost, log = placed._unanswered(), []
            try:
                with traced_as_before(old.get("legend") or []):
                    new = check._named_section(_Nowhere(), ngmdb_id, m, plates, found, bounds, snap, p, legends, prior, fixes,
                                               lambda *a: log.append(" ".join(map(str, a))))
            except vision.UsageLimit as e:
                said(f"vision usage limit: {e}")
                return 75
            except Exception as e:  # noqa: BLE001 - this section's record stays as it was
                said(f"{letter}: FAILED, left as it was: {type(e).__name__}: {e}")
                failed += 1
                continue
            seen.add((pl.sha, letter))
            if placed._unanswered() > lost:
                said(f"{letter}: a question went unanswered, left as it was")
                short += 1
                continue
            if off := moved(old, new):
                said(f"{letter}: FAILED, left as it was: not where its record has it ({', '.join(off)})")
                failed += 1
                continue
            made = Path(apart) / str(ngmdb_id) / pl.sha[:16] / path.name
            new["software"], new["read_again"] = old.get("software"), software_version()
            if new["software"] is None:
                del new["software"]
            made.write_text(json.dumps(new, indent=1))
            os.replace(made.with_suffix(".png"), path.with_suffix(".png"))
            os.replace(made, path)
            conn.execute("UPDATE sections SET status = ?, updated_at = datetime('now') WHERE ngmdb_id = ? AND record_path = ?",
                         (new["qa"]["status"], ngmdb_id, str(path)))
            conn.commit()
            done += 1
            deeper = new["section"].get("base_below_scale")
            drop = fell(old, new)
            said(f"{letter}{'  DROPS' if drop else ''}{'  %.2f in deeper by its %s' % (deeper['in'], deeper['by']) if deeper else ''}"
                 f"\n    was {told(old)}\n    now {told(new)}"
                 + (f"\n    {'; '.join(new['qa']['geology']['reasons'])}" if drop else ""))
        check.OUT_DIR = real
    # a section whose kept placement is not its record's is not to go unnoticed
    for (sha, letter), (_, r) in records.items():
        if (sha, letter) not in seen and (not letters or letter in letters) and r["qa"]["status"] in ("qa_pass", "qa_review") \
                and (bool(r["section"].get("n_fills")) if fills else str(r["section"].get("surface_method", "")).startswith("pixels")) and r.get("polygons"):
            said(f"{letter} {sha[:4]}: NOT TRIED: its kept placement is not the one on record")
    if done:
        try:        # whole names and the ages that stand beside the legend's boxes, as a check adds them at its end
            legendnames.fill([p for p, _ in records.values()], plates, legends["texts"], quiet)
            legendages.fill([p for p, _ in records.values()], plates, legends["texts"], quiet)
            sectionsymbols.fill(conn, ngmdb_id, plates, quiet)      # and a folio's symbols for its sections, whose ages are its units'
        except vision.UsageLimit as e:
            said(f"vision usage limit, before the legend's ages: {e}")
            return 75
        path = check.OUT_DIR / str(ngmdb_id) / "caches.json"
        if path.exists():
            caches.used.update(json.loads(path.read_text()))
            caches.write(ngmdb_id)
    said(f"DONE: {done} read again, {short} unanswered, {failed} failed")
    return 1 if failed else 76 if short else 0


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", nargs="+", help="ID, ID:LETTER, or @FILE with one of those a line")
    ap.add_argument("--below", action="store_true", help="only sections whose drawing goes on under the base they were read to")
    ap.add_argument("--fills", action="store_true", help="born-digital sections, in place of those read from pixels")
    ap.add_argument("--workers", type=int, default=1, help="maps at once, each in a process of its own")
    ap.add_argument("--here", action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args()
    asked: dict[int, set[str]] = {}
    for w in (w for x in a.what for w in (Path(x[1:]).read_text().split() if x.startswith("@") else [x])):
        i, _, letter = w.partition(":")
        asked.setdefault(int(i), set()).update({letter} if letter else ())
    if a.here:
        (i, letters), = asked.items()
        code = one_map(i, letters, a.below, a.fills)
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1 << 30 if sys.platform == "darwin" else 1 << 20)
        print(f"{i} peak {peak:.1f} GB", flush=True)
        raise SystemExit(code)
    stop, began, codes, lock = threading.Event(), time.time(), {}, threading.Lock()

    def run(i: int) -> None:
        if stop.is_set():
            return
        t = time.time()
        got = subprocess.run([sys.executable, __file__, "--here", *(["--below"] if a.below else []), *(["--fills"] if a.fills else []),
                              *([f"{i}:{x}" for x in sorted(asked[i])] or [str(i)])], capture_output=True, text=True)
        if got.returncode == 75:
            stop.set()
        with lock:
            codes[i] = got.returncode
            print(got.stdout.rstrip() + ("" if got.returncode in (0, 75, 76) else "\n" + got.stderr[-1500:]).rstrip()
                  + f"\n[{len(codes)}/{len(asked)}, {time.time() - t:.0f} s, {(time.time() - began) / 60:.1f} min in all]", flush=True)

    with ThreadPoolExecutor(a.workers) as pool:
        list(pool.map(run, asked))
    bad = {c: [i for i, k in codes.items() if k == c] for c in sorted(set(codes.values())) if c}
    print("ALL DONE" if not bad and len(codes) == len(asked) else
          "; ".join(f"exit {c}: {' '.join(map(str, v))}" for c, v in bad.items())
          + (f"; {len(asked) - len(codes)} not begun" if len(codes) < len(asked) else ""), flush=True)
    raise SystemExit(75 if 75 in bad else 76 if set(bad) == {76} else 1 if bad else 0)


if __name__ == "__main__":
    main()
