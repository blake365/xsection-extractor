"""The symbols that a folio's sections use, where they aren't the map's.

A folio's legend is read beside its areal-geology sheet (`check._folio_legend`): a box for each unit, in the map's color, with
the map's symbol. The structure-section sheet prints it again with two boxes for each unit, under SHEET SYMBOL and SECTION
SYMBOL. Most units have one symbol in both. Beds too thin to be drawn apart on a section are drawn as one, which
has a symbol of its own: on the Sundance folio (2328) Kdlk stands beside Klk, the Lakota sandstone, and the Dakota sandstone and the
Fuson formation have a note in place of their second box, "Combined with Lakota formation on sections". So Kdlk is the three
of them. The program left it without a name, and Blake, looking at the one box, called it Lakota on one folio and Dakota on the
next, which prints it beside the Dakota (2027-01-01: "what is the deal with these symbols?").

`table` asks a vision model for the two columns and the notes, `drawn` works out of that what each symbol on the sections is, and `lay` puts it
on a record: a symbol the legend lacks gets its entry, one that stands for more on the sections than on the map
(Cp, the Pahasapa limestone with the Englewood) gets its whole name, and a body given the map's symbol gets the
sections'. An entry says which units it is of (`combines`).

`check` does it at the end of a map, and `tools/section_symbols.py` for records made before."""
import json
import os
import re
from pathlib import Path

from . import ages, legendages
from .units import keyboard

IN = 72.0
LEAST = 3       # units in a legend that is read as one

ASK = (
    "It is the legend printed beside a sheet of geologic cross sections in an old geologic folio. The units are listed one under another: a "
    "box with a letter symbol in it, the unit's name under the box, and a description in small italics. On many of these sheets every unit "
    "has two boxes side by side, in two columns headed 'SHEET SYMBOL' and 'SECTION SYMBOL': the left box, colored, has the symbol the unit "
    "has on the map, and the right box, with a thin band of the bed's pattern in it, has the symbol it has on the cross sections. Often the two "
    "are the same. Sometimes they differ (Klk in the left box, Kdlk in the right one): look at every pair letter by letter. Some units have "
    "no right box but a note in its place, in small italics, such as 'Combined with Dakota sandstone on sections'. List all units from top to "
    "bottom, in the left piece first if the legend is cut into pieces. For each give \"name\": the name as printed, its lines joined into one; "
    "\"sheet\": the symbol in the left box, or null; \"section\": the symbol in the right box, or null where there is no right box; "
    "\"combined_with\": the name that the note gives ('Dakota sandstone'), or null where there is no such note. Write a C with a bar through it "
    "(Cambrian) as Ꞓ and the ligature of T and R (Triassic) as TR. Do not fill in what is not printed. If the legend has only one box for every "
    "unit and no such notes, reply with []. Reply with ONLY a JSON array of "
    "{\"name\": str, \"sheet\": str|null, \"section\": str|null, \"combined_with\": str|null}.")

GROUPED = (
    "It is the legend printed beside a sheet of geologic cross sections in an old geologic folio. Along some groups of units there can be a brace "
    "with words set on their side that say the units are drawn as one on the sections, and under which symbol: 'Grouped on the sections as Clen'. "
    "For each brace with such words give the symbol and the names of all units within the brace, from its one end to the other, top to bottom. "
    "Braces with the name of an age or of a group of formations are none of these. If there is no such brace, reply with []. Reply with ONLY a JSON array of "
    "{\"symbol\": str, \"units\": [str]}.")


# ---------------------------------------------------------------- what the sheet prints

def _by_names(plate, names: list[str]) -> list:
    """Pictures of a legend's columns, found where its units' names are printed."""
    import pymupdf

    from .raster import render

    columns: list[list[float]] = []
    for n, (x0, y0, x1, y1) in legendages.lists(legendages.words_of(plate), names):
        if n < LEAST or x1 - x0 > 3.4 * IN:
            continue
        # two lists one over the other are one column, with units between them whose names weren't read
        c = next((c for c in columns if abs((c[0] + c[2]) / 2 - (x0 + x1) / 2) < IN), None)
        if c:
            c[:] = min(c[0], x0), min(c[1], y0), max(c[2], x1), max(c[3], y1)
        else:
            columns.append([x0, y0, x1, y1])
    out = []
    for x0, y0, x1, y1 in columns:
        mid, half = (x0 + x1) / 2, max((x1 - x0) / 2 + 0.3 * IN, 1.1 * IN)
        out.append(render(plate.page, 200, clip=pymupdf.Rect(mid - half, y0 - 1.5 * IN, mid + half, y1 + 1.5 * IN) & plate.page.rect))
    return out


def _asked(img, question: str) -> list[dict]:
    """What a vision model answers about a picture of a legend's column."""
    from . import vision

    h, w = img.shape[:2]
    n = max(1, int(round((h / max(w, 1)) ** 0.5)))
    packed, _, n, before = vision._pack(img, -(-h // n) + 120, overlap=120 if n > 1 else 0, along_x=False)
    cut = (f"The image shows one tall legend cut into {n} pieces, laid left to right in reading order; pieces overlap a little, so list each "
           f"unit once. " if n > 1 else "")
    got = vision._ask_shrunk(packed, cut + question, before)
    return [g for g in got if isinstance(g, dict)] if isinstance(got, list) else []


def _read(img) -> list[dict]:
    """The units in a picture of a legend's column, with what is printed for each."""
    rows = [{k: re.sub(r"\s+", " ", g[k]).strip() or None if isinstance(g.get(k), str) else None for k in ("name", "sheet", "section", "combined_with")}
            for g in _asked(img, ASK)]
    rows = [r for r in rows if r["name"] and (r["sheet"] or r["section"] or r["combined_with"])]
    # a second symbol where the unit is alone under it, and others have neither box nor note: a brace may say that they are in it
    alone = [r for r in rows if r["section"] and r["sheet"] and _key(r["section"]) != _key(r["sheet"])
             and not any(o["combined_with"] and _named(rows, o["combined_with"]) == i for i, x in enumerate(rows) if x is r for o in rows)]
    if alone and any(not r["section"] and not r["combined_with"] for r in rows):
        for g in _asked(img, GROUPED):
            if isinstance(g.get("symbol"), str) and isinstance(g.get("units"), list):
                at = [_named(rows, u) for u in g["units"] if isinstance(u, str)]
                at = [i for i in at if i is not None]
                for i in range(min(at), max(at) + 1) if at else ():
                    if not rows[i]["section"]:
                        rows[i] |= {"section": g["symbol"].strip(), "combined_with": None}
    return rows


def table(plate, corners_pt: dict, names: list[str]) -> list[dict]:
    """The units of the legend beside a sheet of sections, in its order, with the symbol each has on the map and on the sections.
    None of them where it has one column of boxes. It is looked for beside the map, as on a folio's other sheets, and, where the map's box
    goes over the page's edge (that of a folio of two quadrangles is around both, and the sheet has one), where the
    units' `names` are printed, which are those read on the other sheet."""
    from .folio import legend_columns

    def enough(rows: list[dict]) -> bool:
        return sum(bool(r["section"]) for r in rows) >= LEAST

    r, x = plate.page.rect, [corners_pt[k][0] for k in ("tl", "tr", "br", "bl")]
    rows = [e for img in legend_columns(plate.page, corners_pt) for e in _read(img)]
    if not enough(rows) and (min(x) < r.x0 or max(x) > r.x1):
        rows = [e for img in _by_names(plate, names) for e in _read(img)]
    return rows if enough(rows) else []


def _key(symbol: str) -> str:
    """A symbol as two readings of it are compared: the Triassic's letters as one prints them or another (Trs, Ŧs), and a Cambrian Ꞓ
    still other than a C (Ꞓn is the Nolichucky shale and Cn the Newman limestone, on one sheet)."""
    return keyboard(re.sub(r"^(?:Ŧ|TR|Tr(?=[a-z]))", "TR", symbol).replace("Ꞓ", "¢"))


def _words(name: str) -> list[str]:
    return re.findall(r"[a-z]+", name.lower())


def _named(rows: list[dict], name: str) -> int | None:
    """Which row a note means: "Lakota formation" is the Lakota sandstone. None where it could be two."""
    want = _words(name)
    for hit in ([i for i, r in enumerate(rows) if _words(r["name"]) == want],
                [i for i, r in enumerate(rows) if want and _words(r["name"])[:1] == want[:1]]):
        if len(hit) == 1:
            return hit[0]
    return None


def drawn(rows: list[dict]) -> dict[str, list[dict]]:
    """The units that each symbol on the sections is of, as the legend lists them: {symbol: rows}. A unit whose note names none of
    the others, or one without a second box, is left out."""
    at: dict[int, str] = {i: r["section"] for i, r in enumerate(rows) if r["section"]}
    for i, r in enumerate(rows):
        if r["section"] or not r["combined_with"]:
            continue
        j, seen = _named(rows, r["combined_with"]), {i}
        while j is not None and j not in seen and not rows[j]["section"] and rows[j]["combined_with"]:       # with one that is combined itself
            seen.add(j)
            j = _named(rows, rows[j]["combined_with"])
        if j is not None and j not in seen and rows[j]["section"]:
            at[i] = rows[j]["section"]
    out: dict[str, list[dict]] = {}
    spelled: dict[str, str] = {}
    for i in sorted(at):
        for symbol in re.split(r"[\s,;]+", at[i]):         # a box can have two: "Ja Jdp"
            if symbol:
                out.setdefault(spelled.setdefault(_key(symbol), symbol), []).append(rows[i])
    return out


# ---------------------------------------------------------------- on a record

def together(names: list[str]) -> str:
    """Several units' names as one: "Dakota sandstone, Fuson formation and Lakota sandstone"."""
    names = list(dict.fromkeys(names))
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def _whole(parts: list[dict]) -> list[dict]:
    """The units without those that another has in it: "Saltsburg sandstone lentil in the Conemaugh formation" beside the Conemaugh, "Floyd
    shale, upper part" beside the Floyd shale."""
    parts = [p | {"name": re.sub(r"\s+exclusive of .*$", "", p["name"])} for p in parts]
    return [p for p in parts if not any(o is not p and _words(o["name"]) != _words(p["name"]) and (
        p["name"].lower().startswith(o["name"].lower()) or re.search(rf"\b(?:in|of)\s+(?:the\s+)?{re.escape(o['name'].split()[0].lower())}\b", p["name"].lower()))
        for o in parts)]


def _by_itself(e: dict | None, sheet: str | None) -> dict | None:
    """A legend's entry as the map's unit it was before the units drawn with it were put to it, where its symbol is one of theirs
    (`Cp`, the Pahasapa by itself on the map and with the Englewood on the sections): this is done again to a record that has it."""
    part = next((p for p in (e or {}).get("combines") or [] if p["symbol"] and _key(p["symbol"]) == _key(sheet or "")), None)
    return e | {"name": part["name"], "age": e["age"] if e.get("age_read") else part["age"]} if part else e


def aged(said: list[str | None]) -> str | None:
    """The age of several units: each one's, the youngest first as they are listed, without one that only says the period of another.
    None where one of them has none."""
    if not said or not all(said):
        return None
    said = list(dict.fromkeys(said))
    bare = {a for a in said if ages.AGE_WORDS.fullmatch(a.strip())}
    said = [a for a in said if a not in bare or not any(b not in bare and ages.holds(a) <= ages.holds(b) for b in said)]
    low = {a.lower(): a for a in reversed(said)}
    return together([a for a in said if low[a.lower()] == a])


def lay(rec: dict, symbols: dict[str, list[dict]], reader: str) -> dict:
    """Puts what the symbols on its sections are on a record, in place. Says what it did: `named` symbols that had no name, `whole` ones whose
    name was of one unit of several, `moved` bodies from the map's symbol to the sections'."""
    legend = [dict(e) for e in rec.get("legend") or []]
    units, polys = dict(rec.get("units") or {}), rec.get("polygons") or []
    did = {"named": [], "whole": [], "moved": {}}
    have = {_key(e["symbol"]): e for e in legend}
    used = {_key(p["symbol"]): p["symbol"] for p in polys if p.get("symbol")}
    becomes: dict[str, str] = {}
    for symbol, rows in symbols.items():
        k = _key(symbol)
        sheet = [_by_itself(have.get(_key(r["sheet"])), r["sheet"]) if r["sheet"] else None for r in rows]
        # the entries that are these units, where the map's legend and this one agree on which they are
        own = [e if e and e.get("name") and _words(e["name"])[:1] == _words(r["name"])[:1] else None for e, r in zip(sheet, rows)]
        parts = [{"symbol": r["sheet"] or (e or {}).get("symbol"), "name": (e or {}).get("name") or r["name"], "age": (e or {}).get("age")} for e, r in zip(own, rows)]
        parts = _whole(parts)
        if len({p["name"] for p in parts}) == 1 and (k in have or _key(rows[0]["sheet"] or "") == k):
            continue            # one unit under one symbol: as the map's legend has it
        if len(rows) == 1 and k not in used:
            continue            # (a box of two symbols can be a formation and its member: a name for both, where it is drawn without one)
        was = have.get(k)
        if was and was.get("source") == "reviewer":
            continue
        name, age = together([p["name"] for p in parts]), aged([p["age"] for p in parts])
        now = used.get(k) or (was or {}).get("symbol") or symbol
        entry = {"symbol": now, "name": name, "age": age or (was or {}).get("age"),
                 "description": None if len(parts) == 1 else "Drawn as one on the sections: " + "; ".join(f"{p['name']} ({p['symbol']})" if p["symbol"] else p["name"] for p in parts), "fill": (was or {}).get("fill"),
                 "source": f"vision:{reader}, from the sections' legend"} | ({"combines": parts} if len(parts) > 1 else {})
        if was:
            legend[legend.index(was)] = entry
        else:       # beside the first of its units
            first = next((e for e in own if e), None)
            at = next((i for i, e in enumerate(legend) if first and e["symbol"] == first["symbol"]), len(legend))
            legend.insert(at, entry)
        have[k] = entry
        if k in used:
            had = (units.get(now) or {}).get("name")
            did["whole" if had else "named"].append(now)
        for p in parts:
            if p["symbol"] and _key(p["symbol"]) != k and not any(_key(s) == _key(p["symbol"]) for s in symbols):
                becomes[_key(p["symbol"])] = now
    if legend == (rec.get("legend") or []):
        return did
    out = []
    for p in polys:
        s = p.get("symbol")
        to = becomes.get(_key(s)) if s and p.get("symbol_how") != "reviewer" else None
        if to:
            did["moved"][f"{s} {to}"] = did["moved"].get(f"{s} {to}", 0) + 1
            p = p | {"symbol": to}
        if becomes and p.get("other_labels"):
            # a label of a unit drawn with this one is no other's
            others: dict[str, int] = {}
            for o, n in p["other_labels"].items():
                o = becomes.get(_key(o), o)
                others[o] = others.get(o, 0) + n
            mine = others.pop(p.get("symbol"), 0)
            p = p | {"other_labels": others} | ({"own_labels": p.get("own_labels", 0) + mine} if mine else {})
        out.append(p)
    order = {e["symbol"]: i for i, e in enumerate(legend)}
    on = {p["symbol"] for p in out if p.get("symbol")}
    fresh = {e["symbol"]: e for e in legend}
    new = {}
    for s in [*units, *sorted(on - units.keys())]:
        if s not in on and s in units and any(p.get("symbol") == s for p in polys):
            continue            # all of its bodies are another's now
        e, had = fresh.get(s), units.get(s) or {}
        if e and (not had or not had.get("name") or "combines" in e):
            had = {k: e.get(k) for k in ("symbol", "name", "age", "description", "fill")} | {"legend_source": e.get("source")} | \
                ({"combines": e["combines"]} if "combines" in e else {})
        new[s] = had | {"legend_index": order.get(s, had.get("legend_index"))}
    rec["legend"], rec["units"], rec["polygons"] = legend, new, out
    return did


def sheets_of(records: dict[Path, dict]) -> dict[tuple, list[Path]]:
    """The sheets with a folio's strips, by (hash, page), and the records on each."""
    out: dict[tuple, list[Path]] = {}
    for p, r in records.items():
        if (r.get("section") or {}).get("label_source") == "folio_strip" and (r.get("map_face") or {}).get("corners_pt") and r.get("polygons"):
            out.setdefault((r["sheet_sha256"], r["page"]), []).append(p)
    return out


def fill(conn, ngmdb_id: int, plates: list, log=print) -> dict[Path, str]:
    """A folio's records, on disk and in the database, with what the symbols on its sections are. Those it changed, with their
    status."""
    from . import geology, review, vision

    paths = [Path(p) for p, in conn.execute("SELECT record_path FROM sections WHERE ngmdb_id = ?", (ngmdb_id,)).fetchall()]
    records = {p: json.loads(p.read_text()) for p in paths if p.exists()}
    changed: dict[Path, str] = {}
    for (sha, page), on in sheets_of(records).items():
        pl = next((p for p in plates if p.sha == sha and (p.orig_page or p.page).number == page and not p.rotation), None)
        if not pl or not vision.available():
            continue
        names = [e["name"] for e in records[on[0]].get("legend") or [] if e.get("name")]
        symbols = drawn(table(pl, records[on[0]]["map_face"]["corners_pt"], names))
        if not symbols:
            continue
        several = {s: rows for s, rows in symbols.items() if len(rows) > 1}
        log("sections' legend: " + (", ".join(f"{s} is {together([r['name'] for r in rows])}" for s, rows in several.items()) or "no units drawn as one"))
        entries = review.load()
        for p in on:
            r, before = records[p], json.dumps(records[p])
            did = lay(r, symbols, vision.READER)
            if json.dumps(r) == before:
                continue
            status = geology.regrade(r, review.geology_standing(review.find_for(entries, r), r))
            part = p.with_suffix(".part")
            part.write_text(json.dumps(r, indent=1))
            os.replace(part, p)
            conn.execute("UPDATE sections SET status = ? WHERE record_path = ?", (status, str(p)))
            conn.commit()
            changed[p] = status
            log(f"  {r['label']}: " + "; ".join([*([f"named {', '.join(did['named'])}"] if did["named"] else []), *([f"whole names for {', '.join(did['whole'])}"] if did["whole"] else []),
                                                  *(f"{n} of {k.replace(' ', ' now ')}" for k, n in did["moved"].items())] or ["its legend alone"]) + f"; {status}")
    return changed
