"""Reading small labels and legends with a vision model, where OCR can't.

Folio strip labels are tiny, rotated with the strip and set in old serif type;
scanned legends mix symbols, names and ages in a layout Tesseract can't follow.
A vision model reads them well. Coordinates it returns are approximate, which
is enough here: a label only has to land in (or just above) the right unit.

Backends (env BSGX_VISION): "claude-cli" (default; `claude -p`, the same route
bsg-corpus uses), "openrouter" (OPENROUTER_API_KEY; any vision model on
OpenRouter), or "off". BSGX_VISION_MODEL picks the model ("sonnet", "haiku",
or an OpenRouter id like "google/gemini-2.5-flash"). Replies are cached by
image hash + prompt + model, so re-runs cost nothing.
"""

import base64
import hashlib
import json
import os
import re
import subprocess

import cv2
import httpx
import numpy as np

from .config import CACHE_DIR

BACKEND = os.environ.get("BSGX_VISION", "claude-cli")
MODEL = os.environ.get("BSGX_VISION_MODEL") or ("sonnet" if BACKEND == "claude-cli" else "google/gemini-2.5-flash")
TIMEOUT_S = 240


def available() -> bool:
    if BACKEND == "off":
        return False
    if BACKEND == "openrouter":
        return bool(os.environ.get("OPENROUTER_API_KEY"))
    return subprocess.run(["which", "claude"], capture_output=True).returncode == 0


def _extract_json(text: str):
    text = text.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if m:
        text = m.group(1)
    start = min([i for i in (text.find("["), text.find("{")) if i >= 0], default=-1)
    if start < 0:
        return None
    try:
        return json.loads(text[start:])
    except json.JSONDecodeError:
        end = max(text.rfind("]"), text.rfind("}"))
        try:
            return json.loads(text[start:end + 1])
        except json.JSONDecodeError:
            return None


def ask_image(png: bytes, prompt: str):
    """Ask the vision model about one image; returns parsed JSON or None."""
    if not available():
        return None
    key = hashlib.sha1(png + prompt.encode() + f"{BACKEND}:{MODEL}".encode()).hexdigest()[:24]
    cache = CACHE_DIR / "vision" / f"{key}.json"
    if cache.exists():
        return json.loads(cache.read_text())["parsed"]
    cache.parent.mkdir(parents=True, exist_ok=True)
    if BACKEND == "openrouter":
        text, cost = _openrouter(png, prompt), None
    else:
        text, cost = _claude_cli(png, prompt, cache.with_suffix(".png"))
    parsed = _extract_json(text or "")
    cache.write_text(json.dumps({"backend": BACKEND, "model": MODEL, "cost_usd": cost, "raw": text,
                                 "parsed": parsed}))
    return parsed


def _claude_cli(png: bytes, prompt: str, path) -> tuple[str | None, float | None]:
    path.write_bytes(png)
    cmd = ["claude", "-p", f"Read the image file {path}. {prompt}", "--allowedTools", "Read",
           "--output-format", "json", "--model", MODEL]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT_S, cwd=str(path.parent))
        reply = json.loads(out.stdout)
        return reply.get("result"), reply.get("total_cost_usd")
    except (subprocess.TimeoutExpired, json.JSONDecodeError):
        return None, None


def _openrouter(png: bytes, prompt: str) -> str | None:
    body = {"model": MODEL, "messages": [{"role": "user", "content": [
        {"type": "text", "text": prompt},
        {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(png).decode()}},
    ]}]}
    try:
        r = httpx.post("https://openrouter.ai/api/v1/chat/completions", json=body, timeout=TIMEOUT_S,
                       headers={"Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}"})
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    except (httpx.HTTPError, KeyError, IndexError):
        return None


STRIP_LABELS = (
    "It is a strip from a geologic cross section, straightened so the section runs left to right with "
    "the land surface near the top. List every map-unit label printed in it: short symbols such as "
    "'Cs', 'Ok', 'ARc', 'Xgn' (keep the exact letters; write the Cambrian glyph as 'Ꞓ' and the Archean ligature as 'AR'). Ignore place "
    "names, words and numbers. Reply with ONLY a JSON array of {\"text\": str, \"x\": int, \"y\": int}, "
    "each label's centre in pixels of that image. If the text is upside down, still give positions in "
    "the image as shown.")

LEGEND = (
    "It is the legend of a geologic map. List every map unit (a coloured or patterned box with a symbol in "
    "it and a name under or beside it): its symbol exactly as printed, its name, the short description in "
    "parentheses if any, and its age as the legend gives it (a bracket or heading such as 'Cambrian'; for "
    "symbols starting with the Archean 'AR' ligature, 'Archean'; null if none). Write the Cambrian glyph as "
    "'Ꞓ' and the Archean ligature as 'AR'. Skip faults, section lines and other non-unit symbols. Reply with "
    "ONLY a JSON array of {\"symbol\": str, \"name\": str, \"description\": str|null, \"age\": str|null}.")


# ---------------------------------------------------------------- packing
# Vision models downscale big images (Claude: long side 1568 px, ~1.15 MP), and a
# 14 in strip is 4,000 px long and 200 px tall. Cut long images into overlapping
# pieces and stack them, so the labels keep their size.

MAX_SIDE = 1560
MAX_PIXELS = 1_150_000
GAP = 24


def _pack(img: np.ndarray, piece: int, overlap: int, along_x: bool):
    """Cut `img` into pieces `piece` px long (with `overlap`) along x (stacked
    vertically) or along y (laid side by side). Returns the packed image and a
    function mapping packed (x, y) back to `img` (x, y)."""
    h, w = img.shape[:2]
    length = w if along_x else h
    step = max(1, piece - overlap)
    starts = list(range(0, max(1, length - overlap), step)) or [0]
    if along_x:
        out = np.full((len(starts) * (h + GAP) - GAP, min(piece, w), 3), 255, np.uint8)
        for i, a in enumerate(starts):
            part = img[:, a:a + piece]
            out[i * (h + GAP):i * (h + GAP) + h, :part.shape[1]] = part
    else:
        out = np.full((min(piece, h), len(starts) * (w + GAP) - GAP, 3), 255, np.uint8)
        for i, a in enumerate(starts):
            part = img[a:a + piece]
            out[:part.shape[0], i * (w + GAP):i * (w + GAP) + w] = part
    oh, ow = out.shape[:2]
    f = min(1.0, MAX_SIDE / max(oh, ow), (MAX_PIXELS / (oh * ow)) ** 0.5)
    if f < 1.0:
        out = cv2.resize(out, (int(ow * f), int(oh * f)), interpolation=cv2.INTER_AREA)

    def back(x: float, y: float) -> tuple[float, float]:
        x, y = x / f, y / f
        if along_x:
            i = min(len(starts) - 1, max(0, int(y // (h + GAP))))
            return starts[i] + x, y - i * (h + GAP)
        i = min(len(starts) - 1, max(0, int(x // (w + GAP))))
        return x - i * (w + GAP), starts[i] + y

    return out, back, len(starts)


def _png(img: np.ndarray) -> bytes:
    ok, buf = cv2.imencode(".png", cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
    return buf.tobytes()


def strip_labels(img: np.ndarray) -> list[dict] | None:
    """Unit labels on a straightened strip, as {"text", "x", "y"} in `img` pixels.
    None when no vision backend is available."""
    if not available():
        return None
    h, w = img.shape[:2]
    piece = min(w, 1400)
    packed, back, n = _pack(img, piece, overlap=min(160, piece // 4), along_x=True)
    ph, pw = packed.shape[:2]
    prompt = (f"The image ({pw}x{ph} px) shows one long strip cut into {n} piece(s), stacked top to bottom "
              f"with white gaps; pieces overlap a little. " + STRIP_LABELS) if n > 1 else \
        f"The image is {pw}x{ph} px. " + STRIP_LABELS
    got = ask_image(_png(packed), prompt)
    if not isinstance(got, list):
        return []
    out = []
    for g in got:
        try:
            x, y = back(float(g["x"]), float(g["y"]))
            text = re.sub(r"\s+", "", str(g["text"]))   # unit symbols have no spaces ("AR c" = ARc)
        except (KeyError, TypeError, ValueError):
            continue
        # pieces overlap: drop a second reading of the same label
        if text and not any(o["text"] == text and abs(o["x"] - x) < 40 and abs(o["y"] - y) < 30 for o in out):
            out.append({"text": text, "x": x, "y": y})
    return out


def legend_entries(img: np.ndarray) -> list[dict] | None:
    """Legend entries read from a (tall) legend column image."""
    if not available():
        return None
    h, w = img.shape[:2]
    # side by side pieces about as tall as the packed image is wide
    n = max(1, int(round((h / max(w, 1)) ** 0.5)))
    piece = int(np.ceil(h / n)) + 120
    packed, _, n = _pack(img, piece, overlap=120 if n > 1 else 0, along_x=False)
    prompt = (f"The image shows one tall legend column cut into {n} piece(s), laid left to right in reading "
              f"order; pieces overlap a little, so list each unit once. " if n > 1 else "") + LEGEND
    got = ask_image(_png(packed), prompt)
    if not isinstance(got, list):
        return []
    seen: dict[str, dict] = {}
    for g in got:
        if isinstance(g, dict) and g.get("symbol"):
            sym = re.sub(r"\s+", "", str(g["symbol"]))
            seen.setdefault(sym, {"symbol": sym, "name": (g.get("name") or None),
                                  "age": (g.get("age") or None), "description": (g.get("description") or None),
                                  "fill": None, "source": "vision"})
    return list(seen.values())
