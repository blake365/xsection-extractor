"""Which version of this software is running: for records and releases to say."""

import functools
import subprocess
import tomllib
from pathlib import Path


@functools.lru_cache(maxsize=1)
def software_version() -> str:
    """pyproject.toml's version, the one place it is set (v0.2.0's builds wrote
    "0.2" by hand), and the commit."""
    repo = Path(__file__).resolve().parents[2]
    version = tomllib.loads((repo / "pyproject.toml").read_text())["project"]["version"]
    try:
        sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=repo, capture_output=True,
                             text=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--", "src", "pyproject.toml"], cwd=repo, capture_output=True,
                               text=True).stdout.strip()
    except OSError:
        sha, dirty = "unknown", ""
    return f"xsection-extractor {version} ({sha}{'+changes' if dirty else ''})"
