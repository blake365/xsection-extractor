"""One polite HTTP client with an on-disk JSON cache for other people's APIs."""

import hashlib
import json
import time
from pathlib import Path

import httpx

from .config import CACHE_DIR, POLITE_DELAY, USER_AGENT

_last_request = 0.0


def client(timeout: float = 60.0) -> httpx.Client:
    return httpx.Client(
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
        timeout=timeout,
        follow_redirects=True,
    )


def _throttle() -> None:
    global _last_request
    wait = POLITE_DELAY - (time.monotonic() - _last_request)
    if wait > 0:
        time.sleep(wait)
    _last_request = time.monotonic()


def get_json(c: httpx.Client, url: str, namespace: str, refresh: bool = False) -> dict:
    """GET a JSON URL, cached under CACHE_DIR/<namespace>/ by URL hash."""
    key = hashlib.sha1(url.encode()).hexdigest()[:20]
    path: Path = CACHE_DIR / namespace / f"{key}.json"
    if path.exists() and not refresh:
        return json.loads(path.read_text())
    _throttle()
    resp = c.get(url)
    resp.raise_for_status()
    data = resp.json()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"_url": url, **data} if isinstance(data, dict) else data))
    return data


def post_form_json(c: httpx.Client, url: str, form: dict, namespace: str,
                   attempts: int = 4) -> dict:
    """POST a form and cache the JSON reply by request hash; retry 5xx with backoff.

    3DEP's getSamples returns the odd 502 under load.
    """
    key = hashlib.sha1((url + json.dumps(form, sort_keys=True)).encode()).hexdigest()[:20]
    path: Path = CACHE_DIR / namespace / f"{key}.json"
    if path.exists():
        return json.loads(path.read_text())
    for attempt in range(attempts):
        _throttle()
        resp = c.post(url, data=form)
        if resp.status_code < 500 or attempt == attempts - 1:
            break
        time.sleep(2 ** attempt * 2)
    resp.raise_for_status()
    data = resp.json()
    if "error" not in data:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data))
    return data
