"""A map's sections as they were placed on the ground, kept, so that they can
be named again without being found and placed again.

A check does two things to a map. It finds the sections on its plates and
places each on the ground (`check._placements`), and it reads what is in them:
polygons, their names, faults, the grade of the geology (`check.check_map`).
The second waits for the first and the first never for the second. Most
changes are to the second, and nearly all of the time goes to the first.

So a full check of a map keeps what the first part gave it
(cache/placed/<ngmdb_id>.pkl), and `bsgx check --saved` starts from that,
where it still holds: where none of the code that placed the map has changed
since, and nothing else it went by has.

**Which code that is, is recorded, not declared.** While a map is placed,
every function of this package that runs is noted (`sys.monitoring`, which
says so once a function and costs nothing after), and what is kept with the
placement is a hash of each, as its syntax tree without docstrings, so that
a comment changes nothing, with what each name in it leads to; and of every
constant and class those functions name, and those that these name. A
change to a function that names rock leaves every placement standing, one to
a way of finding a line ends those of the maps it was tried on, and no one has
to say which a change is. Two kinds of thing a run can't show are counted
in on the safe side: a function called through one that keeps what it read
(a page's drawings), whose reading was done for a name before; it is taken
to have run if a function that did names it. And the values of constants
that settings give (`BSGX_WINDOW_LINES`).

**What else it went by** is compared as it is (`inputs`): the map's row,
its sheets by their hash, a reviewer's lines, heights and placement (names,
drawn contacts, legend and verdicts are read again each time), the settings,
and the version of every package. What the ground service and the models
answered is in the caches, and a placement for which a question went
unanswered is not kept.
"""

import ast
import hashlib
import importlib
import importlib.metadata
import io
import os
import pickle
import re
import sys
import time
from functools import cached_property
from pathlib import Path

from . import caches, lineends, setaside
from .config import CACHE_DIR
from .review import corrections

FOLDER = CACHE_DIR / "placed"
FORM = 1            # of the file; another is not read
SRC = Path(__file__).resolve().parent
PLACING, NAMING = 3, 4          # sys.monitoring's tools: one says what ran while placing, the other what ran else
# Constants whose values are not what a placement goes by: the models'
# accounts, where answers come from (cached or asked, they are the same
# answers), and a list that is filled as a check goes.
NOT_VALUES = {("vision", "CACHE_ONLY"), ("classify", "_TOKEN_ENV"), ("classify", "ACCOUNT"), ("caches", "used")}
SAME_ANSWERS = {("vision", "BACKEND"): {"cache": "claude-cli"}, ("classify", "BACKEND"): {"cache": "clef"}}
# Settings that change no placement: where the data is, how the models are asked, who reviews.
NOT_SETTINGS = {"BSGX_HOME", "BSGX_VISION", "BSGX_VISION_SLOTS", "BSGX_CLASSIFIER", "BSGX_REVIEWER", "BSGX_GAMES_HOST"}
NOT_PLACING = {"names", "shapes"}      # of a reviewer's corrections


# ---------------------------------------------------------------- the code

class _Module:
    """What a module of the package defines at its top, as syntax trees."""

    def __init__(self, stem: str):
        self.stem = stem
        self.functions: dict[str, list] = {}        # "render", "Plate.add_ocr" -> its definitions
        self.classes: dict[str, list] = {}
        self.constants: dict[str, list] = {}        # name -> the statements that set or change it
        self.imports: dict[str, tuple] = {}         # name -> (module, name in it or None, one of ours)
        self.counters: set[str] = set()             # names some function sets: no constants
        self.tree = tree = ast.parse((SRC / f"{stem}.py").read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Global):
                self.counters.update(node.names)
            elif isinstance(node, ast.ImportFrom):
                ours = node.level == 1
                for a in node.names:
                    whole = ours and not node.module        # from . import raster
                    self.imports[a.asname or a.name] = (a.name if whole else node.module, None if whole else a.name, ours)
            elif isinstance(node, ast.Import):
                for a in node.names:
                    self.imports[a.asname or a.name.split(".")[0]] = (a.name, None, False)
        self._top(tree.body)

    def _top(self, body: list) -> None:
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self.functions.setdefault(node.name, []).append(node)
            elif isinstance(node, ast.ClassDef):
                self.classes.setdefault(node.name, []).append(node)
                for sub in node.body:
                    if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        self.functions.setdefault(f"{node.name}.{sub.name}", []).append(sub)
            elif not isinstance(node, (ast.Import, ast.ImportFrom)):
                # `X = ...`, and what changes one after: `X[k] = ...`, `X.update(...)`, a loop that fills it
                sets = node.targets if isinstance(node, ast.Assign) else \
                    [node.target] if isinstance(node, (ast.AnnAssign, ast.AugAssign)) else [node]
                for name in {n.id for s in sets for n in ast.walk(s) if isinstance(n, ast.Name)}:
                    self.constants.setdefault(name, []).append(node)


def _bare(node: ast.AST) -> str:
    """A definition as its syntax tree, without docstrings, comments or places."""
    def strip(n):
        if isinstance(n, ast.AST):
            fields = []
            for k, v in ast.iter_fields(n):
                if k == "body" and isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and v and \
                        isinstance(v[0], ast.Expr) and isinstance(v[0].value, ast.Constant) and isinstance(v[0].value.value, str):
                    v = v[1:]
                fields.append(f"{k}={strip(v)}")
            return f"{type(n).__name__}({','.join(fields)})"
        if isinstance(n, list):
            return "[" + ",".join(strip(x) for x in n) + "]"
        return repr(n)
    return strip(node)


def _plain(v) -> bool:
    """Whether a constant's value says by itself what it is."""
    return v is None or isinstance(v, (str, int, float, bool)) or \
        (isinstance(v, (tuple, frozenset, set)) and all(_plain(x) for x in v))


class Code:
    """The package's code as it is now: hashes of its definitions, by name."""

    def __init__(self):
        self._modules: dict[str, _Module | None] = {}
        self._hashes: dict[str, str | None] = {}

    def module(self, stem: str) -> _Module | None:
        if stem not in self._modules:
            self._modules[stem] = _Module(stem) if (SRC / f"{stem}.py").exists() else None
        return self._modules[stem]

    def where(self, stem: str, name: str) -> str | None:
        """What a name in a module is, as a key: `f:`, `c:` or `k:` (function,
        class, constant) with the module that defines it, `x:` where an
        import takes it from outside the package. None for a builtin, a local
        name or a module of ours. (`m:` is a whole module: `behind`.)"""
        m = self.module(stem)
        if m is None:
            return None
        if name in m.functions:
            return f"f:{stem}:{name}"
        if name in m.classes:
            return f"c:{stem}:{name}"
        if name in m.constants:
            return f"k:{stem}:{name}"
        if name in m.imports:
            source, there, ours = m.imports[name]
            if not ours:
                return f"x:{stem}:{name}"
            return self.where(source, there) if there else None
        return None

    def named(self, stem: str, node: ast.AST) -> set[str]:
        """The keys of what a definition names: `render(...)`, `IN`, `raster.IN`."""
        out = set()
        for n in ast.walk(node):
            if isinstance(n, ast.Name):
                out.add(self.where(stem, n.id))
            elif isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name):
                m = self.module(stem)
                source, there, ours = m.imports.get(n.value.id, (None, None, False))
                if ours and there is None:
                    out.add(self.where(source, n.attr))
                elif (hit := self.where(stem, n.value.id)) and hit.startswith("c:"):
                    _, home, cls = hit.split(":")
                    if f"{cls}.{n.attr}" in self.module(home).functions:
                        out.add(f"f:{home}:{cls}.{n.attr}")
        return out - {None}

    def nodes(self, key: str) -> list[ast.AST]:
        kind, stem, name = key.split(":", 2)
        m = self.module(stem)
        if m is None or kind in "xm":
            return []
        found = {"f": m.functions, "c": m.classes, "k": m.constants}[kind].get(name, [])
        if kind != "c":
            return found
        # a class without its methods' insides: those that run are functions of their own
        out = []
        for c in found:
            methods = [n for n in c.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
            out += [n for n in c.body if n not in methods] + c.decorator_list + c.bases
            out.append(ast.Constant(sorted(n.name for n in methods)))
        return out

    def hash(self, key: str) -> str | None:
        """A definition's hash, or None where there is none of that name."""
        if key not in self._hashes:
            kind, stem, name = key.split(":", 2)
            m = self.module(stem)
            if m is None:
                said = None
            elif kind == "m":
                said = _bare(m.tree)
            elif kind == "x":
                said = repr(m.imports.get(name)) if name in m.imports else None
            else:
                nodes = self.nodes(key)
                # with what its names lead to: an import that takes one from elsewhere changes it too
                said = "\n".join([_bare(n) for n in nodes] + sorted({k for n in nodes for k in self.named(stem, n)})) \
                    if nodes else None
                if kind == "k" and said is not None and name not in m.counters and (stem, name) not in NOT_VALUES:
                    value = getattr(importlib.import_module(f".{stem}", __package__), name, None)
                    if _plain(value):
                        value = SAME_ANSWERS.get((stem, name), {}).get(value, value) if isinstance(value, str) else value
                        said += repr(sorted(value, key=repr) if isinstance(value, (set, frozenset)) else value)
            self._hashes[key] = None if said is None else hashlib.sha1(said.encode()).hexdigest()[:16]
        return self._hashes[key]

    def behind(self, ran: set[str], ran_else: set[str]) -> dict[str, str]:
        """The hash of everything the functions that ran go by, themselves
        included: the constants, classes and outside names they name, what
        those name in turn, and the functions they name of those that ran for
        something else (`ran_else`: what one of these had read before)."""
        # one that isn't found by its name (a class inside a function's, say): its whole module
        out, todo = {}, [k if self.hash(k) else f"m:{k.split(':')[1]}:" for k in ran]
        while todo:
            key = todo.pop()
            if key in out or (h := self.hash(key)) is None:
                continue
            out[key] = h
            stem = key.split(":", 2)[1]
            for node in self.nodes(key):
                for k in self.named(stem, node):
                    if not k.startswith("f:") or k in ran_else or key.startswith("k:"):
                        todo.append(k)
        return out


class _Watch:
    """Which of the package's functions run, while placing and while not."""

    def __init__(self):
        self.ran: dict[int, set[str]] = {PLACING: set(), NAMING: set()}
        self.on = None
        mon = sys.monitoring
        for tool in self.ran:
            mon.use_tool_id(tool, f"bsgx.placed.{tool}")
            mon.register_callback(tool, mon.events.PY_START, self._noted(tool))
        mon.restart_events()

    def _noted(self, tool: int):
        root, ran, done = str(SRC) + os.sep, self.ran[tool], sys.monitoring.DISABLE

        def started(code, offset):
            if code.co_filename.startswith(root) and code.co_filename != __file__:      # (this file's: FORM)
                name = code.co_qualname.split(".<locals>")[0]
                if not name.startswith("<"):        # a module's own running, or a lambda in a constant: in its statement
                    ran.add(f"f:{Path(code.co_filename).stem}:{name.removesuffix('.<lambda>')}")
            return done
        return started

    def turn(self, tool: int | None) -> None:
        mon = sys.monitoring
        for t in self.ran:
            mon.set_events(t, mon.events.PY_START if t == tool else 0)

    def end(self) -> None:
        self.turn(None)
        for tool in self.ran:
            sys.monitoring.free_tool_id(tool)


# ---------------------------------------------------------------- what else

def inputs(m, files: list, bounds: dict, snap: float, n_samples: int, managed: bool, decisions: list[dict],
           placed_map: dict | None) -> dict:
    """What a map's placement goes by, besides the code."""
    return {
        "map": {k: m[k] for k in m.keys() if k != "updated_at"},
        "sheets": [(sha, member) for _, sha, member in files],
        "bounds": (bounds, snap), "samples": n_samples, "colour_managed": managed,
        "reviewer": [(e["sheet_sha256"], e["page"], e.get("sheet_member"), e.get("where"), e.get("label"), fix)
                     for e in decisions if e["ngmdb_id"] == m["ngmdb_id"]
                     and (fix := {k: v for k, v in corrections(e).items() if k not in NOT_PLACING})],
        "reviewer_map": placed_map,
        **({"set_aside": aside} if (aside := setaside.of_map(m["ngmdb_id"])) else {}),
        **({"line_ends": ends} if (ends := lineends.of_map(m["ngmdb_id"])) else {}),
        "settings": {k: v for k, v in sorted(os.environ.items()) if k.startswith("BSGX_") and k not in NOT_SETTINGS},
        # (one package's name is written two ways on two machines)
        "packages": sorted({(name, d.version) for d in importlib.metadata.distributions()
                            if (name := re.sub(r"[-_.]+", "-", d.metadata["Name"]).lower()) != "bsgx"}),
    }


def _unanswered() -> int:
    from . import classify, vision
    return vision.failed_calls + vision.not_cached + classify.failed_calls + classify.not_cached


# ---------------------------------------------------------------- the file

class _Pickler(pickle.Pickler):
    """Plates by their place in a list: they hold open pages."""

    def __init__(self, f, plates: list, kind: type):
        super().__init__(f, protocol=pickle.HIGHEST_PROTOCOL)
        self.plates, self.kind = plates, kind

    def persistent_id(self, obj):
        if not isinstance(obj, self.kind):
            return None
        k = next((i for i, p in enumerate(self.plates) if p is obj), None)
        if k is None:
            self.plates.append(obj)
            k = len(self.plates) - 1
        return k


class _Unpickler(pickle.Unpickler):
    def __init__(self, f, plates):
        super().__init__(f)
        self.plates = plates

    def persistent_load(self, k):
        return self.plates[k]


READ_WHILE_NAMING = "label_reader"      # what naming writes on a section that placing has still to do with


def dump_step(f, plates: list, kind: type, what: str, p: dict, found: list) -> None:
    """One step, with which of the sections found it is about."""
    at = next((i for i, s in enumerate(found) if s is p.get("s")), None)
    if "s" in p:
        p = p | {"s": {k: v for k, v in p["s"].items() if k != READ_WHILE_NAMING}}
    _Pickler(f, plates, kind).dump((what, p, at))


def watched(steps, ngmdb_id: int, going_by: dict, kind: type):
    """The steps of `check._placements` as they come, kept when the last has:
    what each says, and what ran to make it."""
    if not hasattr(sys, "monitoring"):      # before Python 3.12
        yield from steps
        return
    watch, plates, parts, found = _Watch(), [], [], []
    seen, missed = {PLACING: set(), NAMING: caches.used}, 0
    try:
        while True:
            watch.turn(PLACING)
            caches.used, before = seen[PLACING], _unanswered()
            step = next(steps, None)
            missed += _unanswered() - before
            caches.used = seen[NAMING]
            watch.turn(NAMING)
            if step is None:
                break
            what, p = step
            if what == "plates":
                found = [s for _, s in p["found"]]
            f = io.BytesIO()
            dump_step(f, plates, kind, what, p, found)
            parts.append(f.getvalue())
            yield what, p
    finally:
        watch.end()
        caches.used = seen[NAMING] | seen[PLACING]
    if missed:
        return
    ran = watch.ran
    code = Code().behind(ran[PLACING], ran[NAMING])
    kept = []
    for pl in plates:       # grows as plates that others were turned from are met
        f = io.BytesIO()
        _Pickler(f, plates, kind).dump(pl.kept())
        kept.append(f.getvalue())
    FOLDER.mkdir(parents=True, exist_ok=True)
    path = FOLDER / f"{ngmdb_id}.pkl"
    part = path.with_suffix(f".{os.getpid()}.part")
    part.write_bytes(pickle.dumps({"form": FORM, "made": time.strftime("%Y-%m-%d %H:%M"), "by": going_by, "code": code,
                                   "readings": sorted(seen[PLACING]), "plates": kept, "steps": parts},
                                  protocol=pickle.HIGHEST_PROTOCOL))
    part.replace(path)


class Saved:
    """A map's placement as kept, with whether it still holds."""

    def __init__(self, ngmdb_id: int, going_by: dict):
        self.going_by = going_by
        try:
            self.doc = pickle.loads((FOLDER / f"{ngmdb_id}.pkl").read_bytes())
        except FileNotFoundError:
            self.doc = None
        except Exception as e:  # noqa: BLE001 - a file cut short, or of a class that is gone: as none
            self.doc = {"form": f"unreadable, {type(e).__name__}"}

    @cached_property
    def why_not(self) -> str | None:
        """Why the map has to be placed again, or None where it need not be."""
        if self.doc is None:
            return "none kept"
        if self.doc["form"] != FORM:
            return f"kept in another form ({self.doc['form']})"
        was = self.doc["by"]
        other = [k for k in self.going_by if was.get(k) != self.going_by[k]]
        if other:
            return f"other {', '.join(other)} than then"
        now = Code()
        changed = sorted({k.split(":", 1)[1].replace(":", ".") for k, h in self.doc["code"].items() if now.hash(k) != h})
        if changed:
            return f"{len(changed)} thing(s) it was placed by changed: {', '.join(changed[:6])}" + \
                (", ..." if len(changed) > 6 else "")
        return None

    def steps(self, files: list, kind: type):
        """The steps as they came when it was placed."""
        plates: list = []
        shells = [kind.__new__(kind) for _ in self.doc["plates"]]
        plates.extend(shells)
        paths = {(sha, member): path for path, sha, member in files}
        for pl, data in zip(shells, self.doc["plates"]):
            pl.__dict__.update(_Unpickler(io.BytesIO(data), plates).load())
        docs: dict = {}
        for pl in shells:
            pl.reopen(paths, docs)
        caches.used.update(self.doc["readings"])
        found = []
        for data in self.doc["steps"]:
            what, p, at = _Unpickler(io.BytesIO(data), plates).load()
            if what == "plates":
                found = [s for _, s in p["found"]]
            elif at is not None and READ_WHILE_NAMING in found[at]:
                p["s"][READ_WHILE_NAMING] = found[at][READ_WHILE_NAMING]
            yield what, p
