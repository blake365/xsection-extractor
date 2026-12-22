"""Test that a kept placement knows everything it goes by (src/bsgx/placed.py).

    uv run python tools/placed_test.py --ids 905 2435 76688
    uv run python tools/placed_test.py --core

`bsgx check --saved` takes a map's sections as they were placed where no code
that placed them has changed, and which code that is was recorded as it ran.
Were something missing from the record, a change to it would go unseen and
old placements would stand. So: every function of the package that a map's
record does not list is made to fail when called, and every constant it does
not list to fail when used, and the map is placed again. It must come out as
it was kept, to the last byte of every step. One that uses something not
listed stops, and says what.

It writes nothing. Run it after a change to placed.py, and on maps read in
new ways. Each map must have a placement kept by the code as it is
(`bsgx check --id N`).
"""

import argparse
import io
import json
import pkgutil
import subprocess
import sys
import types
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


class NotListed(BaseException):
    """Past any `except Exception` in the pipeline."""


class Barred:
    """In place of a constant: whatever is done with it fails."""

    def __init__(self, name):
        object.__setattr__(self, "_name", name)

    def _fail(self, *a, **k):
        raise NotListed(f"constant {object.__getattribute__(self, '_name')}")

    def __getattribute__(self, k):
        if k in ("_fail", "__class__"):
            return object.__getattribute__(self, k)
        raise NotListed(f"constant {object.__getattribute__(self, '_name')} (.{k})")


for _op in ("bool call contains delitem eq float format ge getitem gt hash index int iter le len lt ne neg next setitem str repr "
            "add radd sub rsub mul rmul truediv rtruediv floordiv rfloordiv mod rmod pow rpow and rand or ror").split():
    setattr(Barred, f"__{_op}__", Barred._fail)


def bar(code: dict, placed) -> int:
    """Make everything that is not in a placement's code fail."""
    now, n = placed.Code(), 0
    modules = {m.name: sys.modules[f"bsgx.{m.name}"] for m in pkgutil.iter_modules([str(placed.SRC)])
               if f"bsgx.{m.name}" in sys.modules and m.name not in ("placed", "caches")}
    originals = {}      # a constant's own module's value, to know it by where it was imported to
    for stem, mod in modules.items():
        m = now.module(stem)
        for name in m.functions:
            if f"f:{stem}:{name}" in code:
                continue
            f = mod
            for part in name.split("."):
                f = vars(f).get(part) if isinstance(f, type) else getattr(f, part, None)
            f = getattr(f, "__wrapped__", f)
            f = f.fget if isinstance(f, property) else getattr(f, "__func__", f)
            if isinstance(f, types.FunctionType) and not f.__code__.co_freevars:
                f.__code__ = _failing(stem, name)
                f.__defaults__ = f.__kwdefaults__ = None
                n += 1
        for name in m.constants:
            if f"k:{stem}:{name}" not in code and name in vars(mod) and not name.startswith("__"):
                originals[stem, name] = getattr(mod, name)
    for stem, mod in modules.items():
        m = now.module(stem)
        for name in list(vars(mod)):
            key = now.where(stem, name)
            if key and key.startswith("k:"):
                _, home, its = key.split(":")
                if (home, its) in originals:
                    setattr(mod, name, Barred(f"{home}.{its}"))
                    n += 1
    return n


def _failing(stem: str, name: str):
    """Code that says which function was called: with no closure, so that it can take another's place."""
    space: dict = {}
    exec(f"def barred(*a, **k):\n    from sys import modules\n"      # noqa: S102 - our own two lines
         f"    raise modules['__main__'].NotListed({f'function {stem}.{name}'!r})", space)
    return space["barred"].__code__


def one(ngmdb_id: int) -> str:
    """Place a map with everything it doesn't list barred; what came of it."""
    from bsgx import check, db, placed, review
    from bsgx.http import client
    from bsgx.sources import colour_managed, sheet_files

    conn = db.connect()
    m = conn.execute("SELECT * FROM maps WHERE ngmdb_id = ?", (ngmdb_id,)).fetchone()
    bounds, snap = check.map_bounds(m, lambda *a: None)
    fixes, placed_map = review.load(), review.map_placement(review.map_entry(review.load_maps(), ngmdb_id))
    files = sheet_files(conn, ngmdb_id)
    kept = placed.Saved(ngmdb_id, placed.inputs(m, files, bounds, snap, 400, colour_managed(ngmdb_id), fixes, placed_map))
    if kept.why_not:
        return f"can't be tested, its placement doesn't hold: {kept.why_not}"
    code, was, plates, i = kept.doc["code"], kept.doc["steps"], [], 0
    with client() as c:
        steps = check._placements(conn, c, ngmdb_id, m, bounds, snap, 400, None, fixes, placed_map, lambda *a: None)
        n = bar(code, placed)
        try:
            for i, (what, p) in enumerate(steps):
                f, found = io.BytesIO(), p["found"] if what == "plates" else found      # noqa: F821 - plates come first
                placed.dump_step(f, plates, check.Plate, what, p, [s for _, s in found])
                if i >= len(was) or f.getvalue() != was[i]:
                    return f"step {i} ({what}) is not as it was kept"
        except NotListed as e:
            return f"goes by something not listed: {e}"
    return "ok" + f" ({len(was)} steps, {len(code)} things listed, {n} barred)" if i + 1 == len(was) else "steps missing"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--ids", type=int, nargs="*", default=[])
    ap.add_argument("--core", action="store_true", help="the core set (sources/recheck_core.json)")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--one", type=int, help=argparse.SUPPRESS)
    args = ap.parse_args()
    if args.one:
        print(one(args.one))
        return
    ids = args.ids + ([r["ngmdb_id"] for r in json.loads((ROOT / "sources" / "recheck_core.json").read_text())] if args.core else [])

    def run(i: int) -> tuple[int, str]:     # in a process of its own: what is barred stays barred
        r = subprocess.run([sys.executable, "-W", "ignore", __file__, "--one", str(i)], capture_output=True, text=True)
        return i, (r.stdout.strip().splitlines() or r.stderr.strip().splitlines() or ["nothing said"])[-1]
    bad = 0
    with ThreadPoolExecutor(args.workers) as pool:
        for i, said in pool.map(run, ids):
            bad += not said.startswith("ok")
            print(f"  {i}: {said}", flush=True)
    print(f"{len(ids) - bad} of {len(ids)} maps placed as kept by what their records list alone")
    raise SystemExit(bool(bad))


if __name__ == "__main__":
    main()
