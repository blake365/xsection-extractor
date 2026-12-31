"""Units that people corrected for a whole map, laid on all of its sections (SPEC.md §10.5).

On the review page a unit is corrected once for its map: it is given its name, or said to be another unit whose symbol was
misread, or no rock at all. What an approver confirms comes in `approved/<ngmdb_id>.json` under `units`, beside the approved
parts of sections (`approved.py`), and `bsgx release` lays it on every release from then on. A correction goes by the unit's
symbol as the program reads it, so it holds for later readings of the map too.

- `on_record` lays them on a section as it is read, before its geology is graded: a symbol the legend lacks is what holds many a
  section at review.
- `on_model` gives the names alone to a section with approved parts, after those are laid on it: which body is which unit was
  settled there, and stays."""

import json
from pathlib import Path

KINDS = {"name": "named", "same_as": "another unit", "not_rock": "not rock"}
FIELDS = [("Correction", str), ("MapUnit", str), ("SymbolRead", str), ("NameRead", str), ("ReviewedBy", str), ("ApprovedBy", str),
          ("ApprovedDate", str), ("ReviewedRelease", str), ("CorrectionID", int)]


def load(folder: Path) -> dict[int, list[dict]]:
    """The corrections by map: which body is which unit first, and then the names; of each, the oldest first."""
    said = [json.loads(p.read_text()) for p in sorted(folder.glob("*.json"), key=lambda p: int(p.stem))]
    return {m["ngmdb_id"]: sorted(m["units"], key=lambda c: c["says"]["op"] == "name") for m in said if m.get("units")}


def symbol_now(c: dict) -> str | None:
    """What a corrected unit's symbol is from then on. None for one that is none."""
    says = c["says"]
    return None if says["op"] == "not_rock" else says["unit"]["symbol"] if says["op"] == "same_as" else says.get("symbol") or c["symbol"]


def _named(c: dict, had: dict) -> dict:
    return had | {"symbol": symbol_now(c), "name": c["says"]["name"], "age": c["says"].get("age") or had.get("age")}


def on_legend(legend: list[dict], said: list[dict]) -> list[dict]:
    """A map's legend with them."""
    out = list(legend)
    for c in said:
        at = next((i for i, e in enumerate(out) if e["symbol"] == c["symbol"]), None)
        if c["says"]["op"] != "name":
            out = [e for e in out if e["symbol"] != c["symbol"]]
            continue
        e = _named(c, out[at] if at is not None else {"age": None, "description": None, "fill": None}) | {"source": "reviewer"}
        out = [*out, e] if at is None else [*out[:at], e, *out[at + 1:]]
    return out


def _relabeled(p: dict, was: str, now: str | None) -> dict:
    """A polygon with one unit's labels, printed in it, made another's or none's."""
    others = dict(p.get("other_labels") or {})
    n = others.pop(was, 0)
    if not n:
        return p
    if now == p.get("symbol"):
        return p | {"other_labels": others, "own_labels": p.get("own_labels", 0) + n}
    return p | {"other_labels": others | ({now: others.get(now, 0) + n} if now else {})}


def on_record(rec: dict, said: list[dict]) -> None:
    """Lays them on a section's record, in place, and notes in `_corrected` which of them bear on it, and in `_polygons_read` what was
    read where polygons were taken out."""
    legend, rec["_corrected"] = rec.get("legend") or [], []
    rec["legend"] = on_legend(legend, said)
    units, polys = dict(rec.get("units") or {}), rec.get("polygons") or []
    for c in said:
        was, now, op = c["symbol"], symbol_now(c), c["says"]["op"]
        if not any(p.get("symbol") == was for p in polys):
            continue
        rec["_corrected"].append(c)
        had = units.pop(was, {})
        if op == "name":
            units[now] = _named(c, had) | {"legend_source": "reviewer", "corrected": True}
        elif op == "same_as" and now not in units:
            at = next((i for i, e in enumerate(legend) if e["symbol"] == now), None)
            e = legend[at] if at is not None else c["says"]["unit"]
            units[now] = {k: e.get(k) for k in ("symbol", "name", "age", "description", "fill")} | {"legend_index": at, "legend_source": e.get("source")}
        polys = [p if p.get("symbol") != was else p | {"symbol": now} | ({"symbol_how": "reviewer"} if op == "same_as" else {})
                 for p in polys if op != "not_rock" or p.get("symbol") != was]
        polys = [_relabeled(p, was, now) for p in polys]
        if op == "not_rock":
            rec.setdefault("_polygons_read", rec["polygons"])
        if op != "name" and (check := rec.get("name_check")) and check.get("contradicted"):
            # what its color said against its symbol was said against the wrong one
            gone = [f for f in check["contradicted"] if f["symbol"] == was]
            rec["name_check"] = check | {"contradicted": [f for f in check["contradicted"] if f["symbol"] != was],
                                         "contradicted_share": round(max(0.0, (check.get("contradicted_share") or 0.0) - sum(f["area_share"] for f in gone)), 3)}
    rec["units"], rec["polygons"] = units, polys


def on_model(rec: dict, said: list[dict]) -> None:
    """Gives the names to a section that approved parts were laid on, or that was kept from the release before, in place."""
    model = dict(rec["model"])
    kept, settled = "section" not in rec, any(p["Part"] == "geology" for p in model.get("parts") or [])
    units, polys = dict(model["units"]), model["polys"]
    done = [] if kept or settled else [c for c in rec.get("_corrected") or [] if c["says"]["op"] != "name"]
    for c in (c for c in said if c["says"]["op"] == "name"):
        was, now = c["symbol"], symbol_now(c)
        if not any(a["symbol"] in (was, now) for _, a in polys):
            continue
        had = units.pop(was, None) or units.get(now) or {}
        units[now] = _named(c, had) | {"legend_source": "reviewer", "legend_reader": "reviewer", "corrected": True}
        polys = [(g, a | {"symbol": now} if a["symbol"] == was else a) for g, a in polys]
        done.append(c)
    rec["model"], rec["units"], rec["_corrected"] = model | {"units": units, "polys": polys}, units, done


def row_of(c: dict, map_unit: dict[str, str]) -> dict:
    """A correction's row of UnitReviews (SPEC §5.5)."""
    return {"Correction": KINDS[c["says"]["op"]], "MapUnit": map_unit.get(symbol_now(c)), "SymbolRead": c["symbol"], "NameRead": c["was"]["name"],
            "ReviewedBy": c["by"], "ApprovedBy": c["approved_by"], "ApprovedDate": c["at"][:10], "ReviewedRelease": c["release"],
            "CorrectionID": c["correction"]}
