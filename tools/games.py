"""Run rechecks on games-1, the maintainer's other machine, and bring back what
they found. Of no use without that machine: anyone else runs tools/recheck.py.

    uv run python tools/games.py recheck                      # send the code as it is here, start tools/recheck.py there (its arguments)
    uv run python tools/games.py watch                        # a line at each quarter, each failure and the end
    uv run python tools/games.py status                       # how far it is, once
    uv run python tools/games.py changes                      # what the last run changed
    uv run python tools/games.py take                         # keep the last run: its records there and here

The Mac's own checks decide what is merged; games-1 runs every map overnight
and before a release, and no work waits for it (Blake, 2026-12-22). A
recheck there works from a copy of `src`, `tools`, `sources`, `reviews` and
`areas` as they are when it is sent, uncommitted changes too, so they can be
edited here while it runs. It is given this machine's sheets, database rows
and cached readings first; new readings made there come back with `take`, and
before the next `recheck`.

games-1 keeps the records last taken (`~/bsgx-recheck/home`), and a run
checks into a copy of them (`~/bsgx-recheck/runs/<time>`) and compares with
them: records made there with records made there, for the two machines' last
digits differ (LESSONS.md). So a trial that is not taken changes no record on
either machine, and the next run is compared with the records before it.
`take` leaves out a map whose check did not run to its end. It also brings
where the maps' sections were placed (src/bsgx/placed.py), so that
`tools/recheck.py --saved` can start from there here.

Set up once (PLAN.md, 2026-12-21): the checkout with `uv sync`, then
`tools/build_as_mac.sh`, so that it draws as the Mac does. Vision
questions not in the cache are asked there by `claude`, which must be logged
in; `--cached` runs without it, those questions unanswered.
"""

import argparse
import base64
import json
import os
import re
import shlex
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HOST = os.environ.get("BSGX_GAMES_HOST", "blake@games-1")
WSL = "wsl -d Ubuntu-24.04 --"
THERE = "/home/blake/bsgx-recheck"
REPO = Path(__file__).resolve().parents[1]
CODE = ("src", "tools", "sources", "reviews", "areas")
CACHES = ("3dep", "classify", "geolex", "ground", "hough", "macrostrat", "ngmdb", "ocr", "ocr_region", "pubs", "vision")
READINGS = ("3dep", "classify", "ground", "ocr", "ocr_region", "vision")      # what a run there can add to
INPUTS = ("maps", "area_maps", "sheets", "texts")                   # tables a check reads; sections and checks it writes
RUNS_KEPT = 3


# ---------------------------------------------------------------- on games-1

def there(cmd: str, rest: list[str]) -> None:
    """The half that runs on games-1, from the code just sent to it."""
    root = Path(THERE)
    home, runs = root / "home", root / "runs"
    runs.mkdir(exist_ok=True)
    last = max((r for r in runs.iterdir() if (r / "args.json").exists()), default=None)
    if cmd == "running":
        print("yes" if last and _alive(last) else "no")
    elif cmd == "start":
        _merge_inputs(home / "bsgx.db", root / "mac.db", home)
        os.environ["BSGX_HOME"] = str(home)
        sys.path.insert(0, str(REPO / "src"))
        from bsgx import dem
        dem.index_cache()       # the ground the Mac has asked for, found by its points
        run = runs / time.strftime("%Y%m%d-%H%M%S")
        (home / "out").mkdir(exist_ok=True)
        shutil.copytree(home / "out", run / "out")
        for name in ("cache", "sheets"):
            (run / name).symlink_to(home / name)
        shutil.copy(home / "bsgx.db", run / "bsgx.db")
        with sqlite3.connect(run / "bsgx.db") as c:
            c.execute("UPDATE sections SET record_path = replace(record_path, ?, ?)", (f"{home}/out/", f"{run}/out/"))
        cached = "--cached" in rest
        rest = [a for a in rest if a != "--cached"]
        for flag, value in (("--workers", "14"), ("--memory", "9.5")):
            if flag not in rest:
                rest += [flag, value]
        (run / "args.json").write_text(json.dumps(rest))
        shutil.move(root / "code.txt", run / "code.txt")
        (run / "start.sh").write_text(f"""echo $$ > {run}/pid
cd {root}/repo
[ -f ~/.config/bsgx/cloudflare.env ] && set -a && . ~/.config/bsgx/cloudflare.env && set +a
[ -n "$CLOUDFLARE_API_TOKEN" ] || export BSGX_CLASSIFIER=cache
export BSGX_HOME={run} PATH={root}/repo/.venv/bin:$HOME/.local/bin:$PATH RECHECK_MINUTES=120 PYTHONUNBUFFERED=1
{"export BSGX_VISION=cache" if cached else ""}
python tools/recheck.py {shlex.join(rest)} > {run}/output.txt 2>&1
echo $? > {run}/exit
""")
        for old in sorted(r for r in runs.iterdir())[:-RUNS_KEPT]:
            shutil.rmtree(old)
        print(run.name)
    elif last is None:
        raise SystemExit("nothing has been run on games-1")
    elif cmd == "status":
        print(json.dumps(_state(last)))
    elif cmd == "changes":
        if not (last / "exit").exists():
            raise SystemExit(f"{last.name} has not finished: `status`")
        text = (last / "output.txt").read_text()
        print((last / "code.txt").read_text().split("\n")[0])
        print("\n".join(ln for ln in text.splitlines() if not ln.startswith("  ")))
    elif cmd == "take":
        s = _state(last)
        if s["exit"] is None:
            raise SystemExit(f"{last.name} has not finished")
        with sqlite3.connect(last / "bsgx.db") as c:
            began = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(time.mktime(time.strptime(last.name, "%Y%m%d-%H%M%S"))))
            rows = c.execute("SELECT ngmdb_id, finished_at FROM checks WHERE started_at >= ?", (began,)).fetchall()
        done, not_done = sorted(i for i, f in rows if f), sorted(i for i, f in rows if not f)
        copy_records(last / "bsgx.db", last / "out", home / "bsgx.db", home / "out", done)
        (last / "taken.json").write_text(json.dumps(done))
        print(json.dumps({"run": last.name, "taken": done, "not_finished": not_done}))


def _alive(run: Path) -> bool:
    if (run / "exit").exists():
        return False
    if not (run / "pid").exists():
        return time.time() - run.stat().st_mtime < 60      # Windows is still starting it
    cmdline = Path(f"/proc/{(run / 'pid').read_text().strip()}/cmdline")     # the number can be another's after a restart
    return cmdline.exists() and str(run) in cmdline.read_text()


def _state(run: Path) -> dict:
    text = (run / "output.txt").read_text() if (run / "output.txt").exists() else ""
    head = text.split(" map(s)", 1)[0]
    lines = [ln for ln in text.splitlines() if ln.startswith("  ") and " GB" in ln]
    code = (run / "exit").read_text().strip() if (run / "exit").exists() else None
    return {"run": run.name, "alive": _alive(run), "exit": code, "maps": int(head) if head.isdigit() else None,
            "done": len(lines), "failed": [ln.split(":")[0].strip() for ln in lines if "FAILED" in ln],
            "end": text.strip().splitlines()[-3:] if code is not None else []}


def _merge_inputs(db: Path, mac: Path, home: Path) -> None:
    """The Mac's rows of what a check reads, with its paths as they are here."""
    with sqlite3.connect(db) as c:
        c.execute("ATTACH ? AS mac", (str(mac),))
        for t in INPUTS:
            cols = ", ".join(r[1] for r in c.execute(f"PRAGMA mac.table_info({t})"))
            c.execute(f"DELETE FROM {t}")
            c.execute(f"INSERT INTO {t} ({cols}) SELECT {cols} FROM mac.{t}")
        for t in ("sheets", "texts"):
            c.execute(f"UPDATE {t} SET path = ? || substr(path, instr(path, '/sheets/'))", (str(home),))


# ---------------------------------------------------------------- on either

def copy_records(from_db: Path, from_out: Path | None, to_db: Path, to_out: Path, ids: list[int]) -> None:
    """These maps' rows (and, given `from_out`, their folders) in place of the
    ones `to_db` has."""
    if from_out:
        for i in ids:
            shutil.rmtree(to_out / str(i), ignore_errors=True)
            if (from_out / str(i)).exists():
                shutil.copytree(from_out / str(i), to_out / str(i))
    with sqlite3.connect(to_db) as c:
        c.execute("ATTACH ? AS src", (str(from_db),))
        for t in ("sections", "checks"):
            cols = [r[1] for r in c.execute(f"PRAGMA table_info({t})")]
            for i in ids:
                c.execute(f"DELETE FROM {t} WHERE ngmdb_id = ?", (i,))
                c.execute(f"INSERT INTO {t} ({', '.join(cols)}) SELECT {', '.join(cols)} FROM src.{t} WHERE ngmdb_id = ?", (i,))
        c.executemany("UPDATE sections SET record_path = ? || substr(record_path, instr(record_path, '/out/') + 4) "
                      "WHERE ngmdb_id = ?", [(str(to_out), i) for i in ids])


# ---------------------------------------------------------------- on the Mac

def ssh(script: str) -> str:
    """What a bash script prints on games-1. It goes in on stdin: quoting does
    not survive cmd and wsl."""
    r = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", HOST, f"{WSL} bash -ls"],
                       input=script.encode(), capture_output=True)
    if r.returncode:
        err = "\n".join(ln for ln in r.stderr.decode(errors="replace").replace("\0", "").splitlines() if not ln.startswith("** "))
        raise RuntimeError(err.strip() or f"no answer from {HOST}")
    return r.stdout.decode().replace("\0", "")


def ask(cmd: str, *rest: str) -> str:
    return ssh(f"cd {THERE}/repo && .venv/bin/python tools/games.py --there {cmd} {shlex.join(rest)}\n").strip()


def launch(script: str) -> None:
    """A bash script started on games-1 by Windows itself, to outlast this
    connection: WSL shuts down some 15 s after the last `wsl` a person or an
    ssh session holds open ends, and whatever was left running with it."""
    ps = ("$r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create "
          f"-Arguments @{{CommandLine='{WSL.replace('wsl', 'wsl.exe', 1)} bash -l {script}'}}; exit $r.ReturnValue")
    code = base64.b64encode(ps.encode("utf-16-le")).decode()       # so that cmd's quoting has no part in it
    r = subprocess.run(["ssh", "-o", "BatchMode=yes", HOST, f"powershell -NoProfile -EncodedCommand {code}"], capture_output=True)
    if r.returncode:
        raise SystemExit(f"games-1 did not start {script}")


def rsync(src: str, dst: str, *flags: str, mode: str = "-a") -> list[str]:
    return ["rsync", mode, *flags, f"--rsync-path={WSL} rsync", src, dst]


def copy(jobs: dict[str, list[str]]) -> None:
    """These rsyncs, five at once: Windows' SSH server drops connections from
    the tenth that is still being opened. A dropped one is tried again."""
    def run(cmd: list[str]) -> str:
        for wait in (5, 15, None):
            r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            if not r.returncode:
                return ""
            if wait:
                time.sleep(wait)
        return r.stderr.decode(errors="replace").strip()[-300:]
    with ThreadPoolExecutor(5) as pool:
        bad = {k: err for k, err in zip(jobs, pool.map(run, jobs.values())) if err}
    if bad:
        raise SystemExit("copying failed: " + "; ".join(f"{k}: {v}" for k, v in bad.items()))


def send(home: Path) -> None:
    git = lambda *a: subprocess.run(["git", *a], cwd=REPO, capture_output=True, text=True, check=True).stdout  # noqa: E731
    with tempfile.TemporaryDirectory() as tmp:
        diff = git("diff", "HEAD", "--", *CODE)
        (Path(tmp) / "code.txt").write_text(f"{git('log', '-1', '--format=%h %s').strip()}"
                                            f"{' + uncommitted changes' if diff else ''}\n\n{diff}")
        with sqlite3.connect(home / "bsgx.db") as a, sqlite3.connect(Path(tmp) / "mac.db") as b:
            a.backup(b)
        jobs = {d: rsync(f"{REPO}/{d}/", f"{HOST}:{THERE}/repo/{d}/", "--delete", "--exclude=__pycache__") for d in CODE}
        for f in (REPO / "pyproject.toml", REPO / "uv.lock"):
            jobs[f.name] = rsync(str(f), f"{HOST}:{THERE}/repo/")
        for f in ("code.txt", "mac.db"):
            jobs[f] = rsync(f"{tmp}/{f}", f"{HOST}:{THERE}/")
        copy(jobs)
    jobs = {d: rsync(f"{home}/cache/{d}/", f"{HOST}:{THERE}/home/cache/{d}/", "-u", "--exclude=*.png")
            for d in CACHES if (home / "cache" / d).exists()}
    jobs["sheets"] = rsync(f"{home}/sheets/", f"{HOST}:{THERE}/home/sheets/")
    copy(jobs)


def bring_readings(home: Path, *more: str) -> None:
    copy({d: rsync(f"{HOST}:{THERE}/home/cache/{d}/", f"{home}/cache/{d}/", "-u", "--exclude=*.png", mode="-rt")
            for d in READINGS + more})


def main() -> None:
    if sys.argv[1:2] == ["--there"]:
        there(sys.argv[2], sys.argv[3:])
        return
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog="recheck passes its arguments to tools/recheck.py")
    ap.add_argument("command", choices=["recheck", "watch", "status", "changes", "take"])
    args, rest = ap.parse_known_args()
    sys.path.insert(0, str(REPO / "src"))
    from bsgx.config import HOME, OUT_DIR

    if args.command == "recheck":
        if ask("running") == "yes":
            raise SystemExit("games-1 is running a recheck already: `status`")
        version = lambda out: out.split("\n")[0].strip()  # noqa: E731
        here = version(subprocess.run(["tesseract", "--version"], capture_output=True, text=True).stdout)
        its = version(ssh(f"{THERE}/repo/.venv/bin/tesseract --version 2>&1"))
        if here != its:     # another version reads most words otherwise, and its readings come back here
            raise SystemExit(f"Tesseract differs: {here} here, {its} on games-1 (tools/build_as_mac.sh)")
        if "--cached" not in rest:
            # Asked something, for `claude auth status` calls an expired login logged in.
            said = ssh("PATH=$HOME/.local/bin:$PATH; cd /tmp; echo 'Reply with the word ok' | claude -p --model sonnet "
                       "--tools '' --strict-mcp-config --disable-slash-commands --output-format json 2>&1 || true").strip()
            try:
                reply = json.loads(said)
            except ValueError:
                reply = {"is_error": True, "result": said[-300:]}
            if reply.get("is_error"):
                raise SystemExit(f"claude does not answer on games-1, so no vision question could be asked there "
                                 f"(--cached runs without it): {reply.get('result')}")
        t = time.time()
        bring_readings(HOME)
        send(HOME)
        # The packages the code sent wants (rasterio, 2026-12-23). Those built
        # there to draw as the Mac does stay as long as their versions do.
        said = ssh(f"cd {THERE}/repo && PATH=$HOME/.local/bin:$PATH uv sync --frozen 2>&1")
        if stock := [ln.strip() for ln in said.split("\n") if re.match(r"\s*[+~]\s*(pymupdf|opencv)", ln)]:
            raise SystemExit(f"uv put stock libraries in on games-1 ({'; '.join(stock)}): run tools/build_as_mac.sh there, "
                             "then this again")
        run = ask("start", *rest)
        launch(f"{THERE}/runs/{run}/start.sh")
        print(f"sent in {time.time() - t:.0f} s; started {run}")
    elif args.command == "status":
        s = json.loads(ask("status"))
        print(f"{s['run']}: {s['done']} of {s['maps']} maps" + (f", failed: {', '.join(s['failed'])}" if s["failed"] else "") +
              ("; running" if s["alive"] else f"; finished, exit {s['exit']}" if s["exit"] is not None else "; stopped before its end"))
        print("\n".join(s["end"]))
    elif args.command == "watch":
        said, failed, silent = 0, set(), 0
        while True:
            try:
                s, silent = json.loads(ask("status")), 0
            except (RuntimeError, ValueError) as e:
                silent += 1
                if silent == 5:
                    print(f"games-1 has not answered for two minutes: {e}", flush=True)
                time.sleep(30)
                continue
            for i in [i for i in s["failed"] if i not in failed]:
                failed.add(i)
                print(f"check failed: {i}", flush=True)
            quarter = 4 * s["done"] // s["maps"] if s["maps"] else 0
            if said < quarter < 4:
                said = quarter
                print(f"{s['done']} of {s['maps']} maps", flush=True)
            if s["exit"] is not None or not s["alive"]:
                print("\n".join(s["end"]) if s["exit"] is not None else f"{s['run']} stopped before its end", flush=True)
                return
            time.sleep(30)
    elif args.command == "changes":
        print(ask("changes"))
    elif args.command == "take":
        got = json.loads(ask("take"))
        run, ids = got["run"], got["taken"]
        ssh(f"mkdir -p {THERE}/home/cache/placed\n")
        bring_readings(HOME, "placed")
        with tempfile.TemporaryDirectory() as tmp:
            copy({"bsgx.db": rsync(f"{HOST}:{THERE}/runs/{run}/bsgx.db", f"{tmp}/")})
            out = Path(tmp) / "out"
            (Path(tmp) / "ids").write_text("".join(f"{i}\n" for i in ids))
            copy({"out": rsync(f"{HOST}:{THERE}/runs/{run}/out/", f"{out}/", "-r", f"--files-from={tmp}/ids")})
            copy_records(Path(tmp) / "bsgx.db", out, HOME / "bsgx.db", OUT_DIR, ids)
        print(f"{run}: {len(ids)} map(s) taken" + (f"; not finished, left as they were: {got['not_finished']}" if got["not_finished"] else ""))


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as e:       # what games-1 said, without the way it was asked
        raise SystemExit(str(e)) from None
