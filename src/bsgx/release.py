"""Release: the open data package described in SPEC.md (§4–§9).

    <release>/
      catalog.geojson                every section line (§9)
      manifest.json
      <source-id>/                   e.g. ngmdb-2349
        <source-id>.gpkg             GeMS-aligned GeoPackage (§5)
        sections/<uid>.json          one JSON record per section (§6)
        images/<uid>.png, .pgw       the printed section and its world file (§7)

Built from the pipeline records (full resolution, not the app products).
Only sections from license-verified sources are released unless asked
otherwise; those builds say so in their manifest and catalog.
"""

import json
import re
import shutil
import unicodedata
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from pyproj import Geod
from shapely import make_valid
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

from .config import CACHE_DIR, HOME
from .gpkg import GeoPackage
from . import ages, approved, db, geology, landgrid, mapunits, names, qgis, review, setaside, topomap, unchanged
from .software import software_version
from .publish import (FT, UNVERIFIED, UnitLinks, _axis_image, _line_lonlat, _page, _profiles, _strip_image, along_drawing, drawing,
                      offset_m)

SPEC_VERSION = "xsection/1.0-draft.2"
RELEASE_DIR = HOME / "release"
DATA_LICENCE = "CC-BY-4.0"
GEOD = Geod(ellps="GRS80")
SRS_BASE = 900000
FAULT_TYPES = {"fault", "thrust fault", "normal fault", "reverse fault", "strike-slip fault", "oblique-slip fault",
               "detachment fault", "right-lateral fault", "left-lateral fault", "shear zone"}

# ---------------------------------------------------------------- vocabularies (SPEC §8, §10)

GLOSSARY = {
    "cross section line": "The line on the map along which a cross section is drawn.",
    "topographic profile": "The land surface as drawn on the cross section.",
    "cross section boundary": "The edge of the drawn cross section: its base, its ends, and the edges of areas the "
                              "source left blank.",
    "contact": "A boundary between two map units, as drawn on the cross section.",
    "fault": "A surface along which rocks have been displaced, as drawn on the cross section.",
    "contact or fault, not distinguished": "A boundary between map units whose kind (contact or fault) was not "
                                           "determined by the extraction.",
    "unspecified": "Confidence not stated by the source, or not determined by the extraction.",
    "questionable": "The source queries the feature (prints a '?' with it).",
    "DMUUnit1": "A map-unit entry in the Description of Map Units.",
}

UNIT_ASSIGNMENT = {"legend_colour": "legend fill color", "near_legend_colour": "nearest legend color",
                   "label+colour": "printed label and legend color", "section_colour": "section fill color",
                   "map_colour": "map fill color", "region_colour": "adjacent color", "unmatched": "none",
                   "printed_name": "name printed in words (vision model)",
                   "traced_label": "printed label (vision model)",
                   "traced_look": "pattern or place in the drawing (vision model)",
                   "reviewer": "named by a reviewer",
                   "reviewer_colour": "color of a polygon named by a reviewer"}
EXTRACTION = {"vector": "vector fills", "folio_strip": "folio strip"}
GEOREF = {"stroke": "vector stroke", "pixels": "dark-pixel line", "line_length": "line of section length",
          "labels": "label positions", "line_first": "line between section letters",
          "line_letters": "line of section length with OCR'd end letters",
          "vision_labels": "line traced between end letters read by a vision model",
          "vision_letters": "straight line between end letters read by a vision model",
          "vision_same_labels": "line traced between end letters read by a vision model, the prime not read",
          "vision_same_letters": "straight line between end letters read by a vision model, the prime not read",
          "vision_close_letter": "line of section length from an end letter read by a vision model, the other end's "
                                 "letter read close up",
          "one_letter": "line of section length from the one end letter a vision model read",
          "clef_line": "line of section length chosen by a decision model",
          "line_window": "line of section length that stops at both ends, an end letter read close up by a vision "
                         "model",
          "folio_strip": "folio strip on map face",
          "folio_ruled": "ruled folio section between margin letters",
          "margin_letters": "line from an end letter to a margin letter",
          "bent_letters": "line bent at the drawing's bend marks between end letters read by a vision model",
          "bent_letter": "line bent at the drawing's bend marks from an end letter read by a vision model",
          "by_eye": "line between ends read by an AI assistant",
          "reviewer": "line drawn by a reviewer"}


def ascii_map_unit(symbol: str) -> str:
    """GeMS MapUnit is ASCII (SPEC §8.1): Ꞓ → C, then Unicode decomposition;
    the words of a unit that has a name and no symbol joined by _."""
    s = re.sub(r"\s+", "_", symbol.strip())
    s = s.replace("?", "").replace("Ꞓ", "C").replace("ᴚ", "R")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9_-]", "", s) or "unit"


def rgb_text(rgb) -> str | None:
    """GeMS AreaFillRGB: 'rrr,ggg,bbb'."""
    if rgb is None or any(c is None or float(c) != float(c) for c in rgb[:3]):   # none, or NaN: no pixels to average
        return None
    return ",".join(f"{int(round(float(c) * 255)):03d}" for c in rgb[:3])


def ground_note(recs: list[dict]) -> str:
    """Which of 3DEP's elevations the sections of a map were checked against
    (`dem.py`). A record that doesn't say is from before 2026-12-23, when all were
    asked of the service."""
    kept = [r["ground_note"] for r in recs if r.get("ground_note")]
    recs = [r for r in recs if not r.get("ground_note")]
    grounds = [r.get("ground") or {} for r in recs]
    files = {n: day for g in grounds for n, day in (g.get("files") or {}).items()}
    by_service = any(not g.get("files") or g.get("points_from_service") for g in grounds)
    said = []
    if files:
        said.append("1/3 arc-second DEM sampled along each section line for QA; files, with the date of each: " +
                    ", ".join(f"USGS_13_{n} ({files[n]})" for n in sorted(files)) + ".")
    if by_service:
        said.append(("Where these have no ground, or could not be reached, the" if files else "The") +
                    " best DEM there is, up to 1 m, by ImageServer getSamples.")
    return " ".join(said + kept)


def georeference_method(method: str) -> str:
    parts = (method or "").split("+")
    if "reviewer" in parts:   # in place of whatever the pipeline found (a folio strip's own line, or none)
        return "line placed by an AI assistant" if "by_ai" in parts else GEOREF["reviewer"]
    out = GEOREF.get(parts[0], parts[0].replace("_", " "))
    if "clipped" in parts:
        out += "+clipped"
    if any(p in ("oriented_by_dem", "reversed_by_dem") for p in parts):
        out += "+oriented by elevation"
    if any(p in ("start_part_by_dem", "middle_part_by_dem", "end_part_by_dem") for p in parts):
        out += "+part of line by elevation"
    if "reread" in parts:
        out += "+letters read again closer"
    if "straight_by_dem" in parts:
        out += "+straight between its ends by elevation"
    if "map_placed" in parts:
        out += "+map placed by a reviewer"
    if "map_placed_by_ai" in parts:
        out += "+map placed by an AI assistant"
    if "map_by_land_grid" in parts:
        out += "+map placed by townships and sections"
    if "map_by_topo" in parts:
        out += "+map placed by a topographic map"
    if "map_by_dem" in parts:
        out += "+map placed by elevation"
    if "map_moved_by_dem" in parts:
        out += "+map moved by elevation"
    if "uncut" in parts:
        out += "+past the map edge as read"
    if "lengthened" in parts:
        out += "+carried on to the drawing's length by elevation"
    if "followed" in parts:
        out += "+printed line followed by a vision model"
    return out


# ---------------------------------------------------------------- unit links (SPEC §5.5 MapUnitLinks)

class Linker:
    """Links for a unit: Macrostrat intervals and strat names, Geolex, and the
    ICS chart (URIs checked once, cached)."""

    def __init__(self):
        from .http import client, get_json
        self.units = UnitLinks()
        data = get_json(client(), "https://macrostrat.org/api/v2/defs/intervals?all", "macrostrat")["success"]["data"]
        self.intervals: dict[str, dict] = {}
        for it in sorted(data, key=lambda x: "international" not in str(x.get("timescales"))):
            self.intervals.setdefault(it["name"], it)
        self._ics_cache = CACHE_DIR / "ics_uris.json"
        self._ics = json.loads(self._ics_cache.read_text()) if self._ics_cache.exists() else {}

    def _ics_uri(self, name: str) -> str | None:
        local = re.sub(r"^Early ", "Lower ", re.sub(r"^Late ", "Upper ", name)).replace(" ", "")
        uri = f"http://resource.geosciml.org/classifier/ics/ischart/{local}"
        if uri not in self._ics:
            import httpx

            from .config import USER_AGENT
            try:
                r = httpx.get(uri, headers={"User-Agent": USER_AGENT, "Accept": "text/html"},
                              follow_redirects=True, timeout=30)
                self._ics[uri] = r.status_code == 200 and "Object Viewer" in r.text
            except httpx.HTTPError:
                return None
            self._ics_cache.write_text(json.dumps(self._ics, indent=1))
        return uri if self._ics[uri] else None

    def _interval_parts(self, age: str):
        """Each age term in the printed age, with the Macrostrat interval it maps to
        and whether the mapping is exact or close (SPEC §8.4)."""
        for printed, name in ages.intervals(age, self.intervals):
            yield f"age text match ('{printed}'", self.intervals[name], "exact" if name.lower() == printed.lower() else "close"

    def __call__(self, name: str | None, age: str | None, letters: list[tuple[str, str]] = (), where=None,
                 title: str | None = None) -> list[dict]:
        """A unit's links, by its name and its age as printed; with no age
        printed, by its symbol's age letters (`ages.by_letters`). `where` the
        map is and its `title` choose between namesakes."""
        links = []
        by_letter = [(f"age letter of the unit's symbol ('{k}'", self.intervals[n], "close") for k, n in letters
                     if not age and n in self.intervals]
        for how, it, rel in by_letter or self._interval_parts(age or ""):
            links.append({"Scheme": "macrostrat:interval", "Identifier": str(it["int_id"]),
                          "URI": f"https://macrostrat.org/api/v2/defs/intervals?int_id={it['int_id']}",
                          "Relation": rel, "Method": f"{how} → {it['name']}, {it['t_age']}–{it['b_age']} Ma)",
                          "_src": "macrostrat"})
            if "international" in str(it.get("timescales")):
                uri = self._ics_uri(it["name"])
                if uri:
                    links.append({"Scheme": "ics", "Identifier": uri.rsplit("/", 1)[1], "URI": uri,
                                  "Relation": rel, "Method": f"{how.split(' (')[0]} via Macrostrat ({it['name']})",
                                  "_src": "ics"})
        span = names.years(age, list(letters), self.units.intervals)
        found = self.units.formations(name, span, where, title)
        for x, how in found["macrostrat"]:
            sid = x["strat_name_id"]
            links.append({"Scheme": "macrostrat:strat_name", "Identifier": str(sid),
                          "URI": f"https://macrostrat.org/api/v2/defs/strat_names?strat_name_id={sid}",
                          "Relation": "close", "Method": how, "_src": "macrostrat"})
        for g in found["geolex"]:
            links.append({"Scheme": "geolex", "Identifier": str(g["id"]), "URI": g["url"], "Relation": "exact",
                          "Method": "exact name match", "_src": "geolex"})
        return links


# ---------------------------------------------------------------- one section

def _along(line: list, d: np.ndarray, length_m: float) -> tuple[np.ndarray, np.ndarray]:
    """Lon/lat of points d meters along a lon/lat polyline, on the geodesic of
    each segment (scaled so the record's length lands on the line's end)."""
    lon = np.array([p[0] for p in line], float)
    lat = np.array([p[1] for p in line], float)
    az, _, seg = GEOD.inv(lon[:-1], lat[:-1], lon[1:], lat[1:])
    seg, az = np.atleast_1d(seg), np.atleast_1d(az)
    cum = np.r_[0.0, np.cumsum(seg)]
    s = np.asarray(d, float) / length_m * cum[-1]
    i = np.clip(np.searchsorted(cum, s, side="right") - 1, 0, len(seg) - 1)
    out_lon, out_lat, _ = GEOD.fwd(lon[i], lat[i], az[i], s - cum[i])
    return np.atleast_1d(out_lon), np.atleast_1d(out_lat)


def _densify(line: list, length_m: float, step_m: float = 250.0) -> list:
    """The section line with a vertex every ~step_m along its geodesics, so GIS
    software drawing straight lon/lat segments follows the same path as the
    3-D layers (a 60 km line otherwise bows ~50 m away)."""
    lon = np.array([p[0] for p in line], float)
    lat = np.array([p[1] for p in line], float)
    _, _, seg = GEOD.inv(lon[:-1], lat[:-1], lon[1:], lat[1:])
    total = float(np.sum(seg))
    n = max(2, int(np.ceil(total / step_m)) + 1)
    d = np.linspace(0.0, length_m, n)
    keep = sorted(set(np.r_[d, np.r_[0.0, np.cumsum(seg)] / total * length_m].round(3)))
    lo, la = _along(line, np.array(keep), length_m)
    return [[round(float(a), 7), round(float(b), 7)] for a, b in zip(lo, la)]


def _readers(rec: dict) -> tuple[str, str]:
    """(how labels were read, how the legend was read) for a record (SPEC §10.2)."""
    if rec["section"].get("surface_method") == "folio_strip":
        r = (rec.get("strip_labels") or {}).get("reader") or "vision model"
        return r, r
    prof = rec.get("plate", {})
    legend = "text layer" if prof.get("kind") == "vector" else \
        "tesseract" if prof.get("text_layer") in ("none", None) else "text layer or tesseract"
    if rec["section"].get("label_reader"):
        # labels read by OCR and by a vision model, not recorded per label
        return rec["section"]["label_reader"], legend
    prof = rec.get("plate", {})
    if prof.get("kind") == "vector":
        return "text layer", "text layer"
    if prof.get("text_layer") in ("none", None):
        return "tesseract", "tesseract"
    return "text layer or tesseract", "text layer or tesseract"


def _clean_polygons(polys: list[tuple[Polygon, dict]]) -> tuple[list[tuple[Polygon, dict]], float, float]:
    """No overlaps (GeMS). Pixel regions are traced by their outer boundary only,
    so a unit that surrounds another covers it; taking polygons smallest first,
    each minus those already placed, cuts the holes back into the surrounding
    unit. Returns the polygons, the overlap area removed and the area of
    interior gaps (areas the source left blank), m²."""
    out, acc, removed = [], None, 0.0
    for g, attrs in sorted(polys, key=lambda pa: pa[0].area):
        if acc is not None and g.intersects(acc):
            before = g.area
            g = g.difference(acc)
            removed += before - g.area
        acc = g if acc is None else unary_union([acc, g])
        for piece in getattr(g, "geoms", [g]):
            if piece.geom_type == "Polygon" and piece.area >= 1.0:
                out.append((piece, attrs))
    gaps = 0.0
    if acc is not None:
        for part in getattr(acc, "geoms", [acc]):
            if part.geom_type == "Polygon":     # two that meet in a line can leave it bare
                gaps += sum(Polygon(r).area for r in part.interiors)
    return out, removed, gaps


def section_model(rec: dict) -> dict:
    """Everything the encodings need from one pipeline record, in the section
    frame (meters along the line from A, meters elevation)."""
    label_reader = _readers(rec)[0]
    q = rec["qa"]
    rmse_m = round(q["rmse_at_best_offset_ft"] * FT, 1)
    polys = []
    for p in rec.get("polygons", []):
        ring = [(x, z * FT) for x, z in p["exterior"]]
        if len(ring) < 3:
            continue
        g = Polygon(ring).buffer(0)
        sym = p.get("symbol")
        how = p.get("symbol_how") or "unmatched"
        if how == "label":
            assignment = {"folio_strip": "printed label (vision model)"}.get(
                rec["section"].get("surface_method"),
                "printed label (OCR)" if label_reader == "tesseract" else "printed label")
            reader = label_reader
        else:
            # a label that chose between units of one color was read the same way
            assignment, reader = UNIT_ASSIGNMENT.get(how, how), (
                label_reader if how == "label+colour" else rec["section"].get("name_reader") if how == "printed_name" else None)
        attrs = {"symbol": sym, "fill": p["fill_rgb"], "UnitAssignment": assignment,
                 "UnitAssignmentReader": reader}
        for piece in getattr(g, "geoms", [g]):
            if piece.geom_type == "Polygon" and not piece.is_empty:
                polys.append((piece, attrs))
    polys, overlap_m2, gaps_m2 = _clean_polygons(polys)
    lines = []
    for ln in rec.get("contacts_and_faults", []):
        coords = [(d, z * FT) for d, z in ln["coordinates"]]
        if len(coords) >= 2:
            lines.append((LineString(coords), {k: v for k, v in ln.items() if k != "coordinates"} |
                          {"ExtractionErrorMeters": rmse_m}))
    surface, _ = _profiles(rec)
    return {"rec": rec, "polys": polys, "lines": lines, "surface": surface, "line_lonlat": _line_lonlat(rec),
            "length_m": float(rec["trace"]["length_m"]), "rmse_m": rmse_m, "overlap_m2": overlap_m2,
            "gaps_m2": gaps_m2, "facts": section_facts(rec, rmse_m)}


def _word(status: str | None) -> str | None:
    return {"qa_pass": "pass", "qa_review": "review", "qa_fail": "fail"}.get(status, status)


def section_facts(rec: dict, rmse_m: float) -> dict:
    """What a section's row says of how it was read, how it was checked and who looked at it (SPEC §5.5, §10)."""
    qa = rec["qa"]
    geo = qa.get("geology") or {}
    rv = rec.get("_review") or {}
    fixed = (rec.get("scales") or {}).get("reviewer") or {}
    return {"PrintedVerticalExaggeration": round(float(rec.get("scales", {}).get("vertical_exaggeration", 1.0)), 2),
            "SheetSHA256": rec["sheet_sha256"], "SheetPage": int(rec["page"]),
            "ExtractionMethod": "traced by a vision model" if (rec["section"].get("bodies") or {}).get("traced")
            else "pattern segmentation" if (rec["section"].get("drawing") or {}).get("patterned")
            else EXTRACTION.get(rec["section"].get("surface_method"), "pixel segmentation"),
            "GeoreferenceMethod": georeference_method(rec["trace"]["method"]),
            "DatumTransformation": rec["datum"].get("transform"), "QAStatus": _word(qa["status"]),
            "QACorrelation": round(qa["corr_at_best_offset"], 3), "QARmseMeters": rmse_m,
            "QABiasMeters": round(qa["bias_ft"] * FT, 1), "QAOffsetMeters": offset_m(rec),
            "QAReliefMeters": round(qa["dem_relief_ft"] * FT, 1),
            # the 3DEP check and the geology's grade, which QAStatus is the two of (SPEC §10.3)
            "QAPlacementStatus": _word(qa.get("placement", qa["status"])),
            "QAPlacementNotes": along_drawing((qa.get("allowed") or {}).get("note") or
            "; ".join(qa.get("placement_reasons", qa.get("reasons")) or []) or None, rec),
            "QAGeologyStatus": geo.get("status"), "QANamedShare": geo.get("named_share"),
            "QAGeologyNotes": "; ".join(geo.get("reasons") or []) or None,
            # what a person decided and changed (SPEC §10.5); null where nobody has looked
            "ReviewStatus": "accepted" if rv.get("verdict") == "accept" else None,
            "ReviewDate": rv.get("date") if rv.get("verdict") else None,
            "ReviewNote": (rv.get("note") or None) if rv.get("verdict") else None,
            "ReviewerHeightShiftMeters": round(fixed["shift_ft"] * FT, 1) if fixed.get("shift_ft") else None,
            "ReviewerVerticalScale": fixed["vertical_scale"] if fixed.get("vertical_scale", 1.0) != 1.0 else None,
            "KeptFromRelease": None,
            # the code that checked this section, which may be older than the release (CLAUDE.md, checks)
            "SoftwareVersion": rec.get("software") or "xsection-extractor (not noted; before 2026-12-25)"}


def reading(conn, rec: dict) -> dict:
    """A record's section as `approved.py` lays approved parts on it."""
    if "model" not in rec:
        s = section_model(rec)
        s["lines"] = [(g, a | {"_no": [str(k)]}) for k, (g, a) in enumerate(s["lines"], start=1)]     # as they are numbered in it
        if "_polygons_read" in rec:     # what an approved part was made on had these too
            s["bodies_read"] = len(section_model(rec | {"polygons": rec["_polygons_read"]})["polys"])
        rec["model"] = s | drawing(_page(conn, rec), rec) | {"uid": _uid(rec), "units": rec.get("units") or {}}
    return rec["model"]


def _picture(conn, s: dict, png: Path) -> dict:
    """Draws a section's picture; its edges in the section frame."""
    rec = s["rec"]
    if s.get("png"):                                # kept from the release before
        shutil.copyfile(s["png"], png)
        return s["extent"]
    page = _page(conn, rec)
    e = (_strip_image(page, rec, png) if "sealevel_pt" in rec["section"] else _axis_image(page, rec, png, s.get("reach")))["extent"]
    ax, bx, az, bz = s.get("to") or approved.IDENTITY       # where an approved placement put it
    return {"xMin": round(e["d0"] * ax + bx, 1), "xMax": round(e["d1"] * ax + bx, 1),
            "yMin": round(e["z_bottom"] * az + bz, 1), "yMax": round(e["z_top"] * az + bz, 1)}


def _json_rings(g: Polygon) -> list:
    """A polygon's rings for the JSON record, rounded to 0.1 m. Rounding can
    make a thin ring cross itself (22 polygons of 1,600); those are written
    to the centimeter, or the millimeter, whichever first leaves them valid,
    and one that is still not (47 in 0.3.0) as its largest valid part to the
    millimeter, which is all of it but slivers, or in full."""
    for nd in (1, 2, 3):
        rings = [[[round(x, nd), round(y, nd)] for x, y in ring.coords] for ring in (g.exterior, *g.interiors)]
        if Polygon(rings[0], rings[1:]).is_valid:
            return rings
    mended = make_valid(Polygon(rings[0], rings[1:]))
    parts = [p for p in getattr(mended, "geoms", [mended]) if p.geom_type == "Polygon"]
    whole = max(parts, key=lambda p: p.area, default=None)
    if whole is None or abs(whole.area - g.area) > 0.001 * g.area:
        whole = g
    return [[[x, y] for x, y in ring.coords] for ring in (whole.exterior, *whole.interiors)]


def _plate_order(plate: str) -> tuple:
    """Plates in their order: p2 before p10."""
    return tuple(int(t) if t.isdigit() else t for t in re.split(r"(\d+)", plate))


def section_letters(sections: list[tuple[str, str, str]]) -> dict[str, str]:
    """GeMS dataset letters (SPEC §5.1) for (SectionUID, label, plate):
    printed letters kept, by the first plate's section where two share one;
    the others, and labels that are no letter (folio strips S1, S2, …), take
    the next free letters in their order."""
    out, rest = {}, []
    for uid, lb, plate in sorted(sections, key=lambda x: (x[1], _plate_order(x[2]))):
        if re.fullmatch(r"[A-Z]", lb) and lb not in out.values():
            out[uid] = lb
        else:
            rest.append((uid, lb, plate))
    free = (c for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" if c not in out.values())
    for uid, lb, plate in sorted(rest, key=lambda x: (len(x[1]), x[1], _plate_order(x[2]))):
        out[uid] = next(free)
    return out


def plate_token(conn, rec: dict) -> str:
    """A section's plate as its source names its file (SPEC §4): `p3` for
    plate-3.pdf or plate-03.pdf, any other name lowercased without its
    extension, and `-<page>` for a page past the file's first."""
    row = conn.execute("SELECT url, member FROM sheets WHERE ngmdb_id = ? AND sha256 = ?",
                       (rec["ngmdb_id"], rec["sheet_sha256"])).fetchone()
    name = (row["member"] or row["url"]) if row else rec["sheet_sha256"][:16]
    stem = re.sub(r"\.[a-z0-9]{2,4}$", "", name.rsplit("/", 1)[-1].lower())
    m = re.fullmatch(r"plate[-_ ]?0*(\d+)(.*)", stem)
    token = f"p{m.group(1)}{m.group(2)}" if m else stem
    token = re.sub(r"[^a-z0-9_-]+", "-", token).strip("-")
    return token + (f"-{rec['page'] + 1}" if rec.get("page") else "")


def _engineering_wkt(uid: str) -> tuple[str, str]:
    wkt2 = (f'ENGCRS["section {uid}",EDATUM["section {uid}"],CS[Cartesian,2],'
            'AXIS["distance along section line (x)",unspecified,ORDER[1],LENGTHUNIT["metre",1]],'
            'AXIS["elevation (h)",up,ORDER[2],LENGTHUNIT["metre",1]]]')
    wkt1 = (f'LOCAL_CS["section {uid}",LOCAL_DATUM["section {uid}",32767],UNIT["metre",1],'
            'AXIS["distance along section line",OTHER],AXIS["elevation",UP]]')
    return wkt1, wkt2


def _world_file(png: Path, extent: dict) -> None:
    from PIL import Image
    w, h = Image.open(png).size
    a = (extent["xMax"] - extent["xMin"]) / w
    e = -(extent["yMax"] - extent["yMin"]) / h
    png.with_suffix(".pgw").write_text("\n".join(f"{v:.6f}" for v in (a, 0.0, 0.0, e, extent["xMin"] + a / 2,
                                                                       extent["yMax"] + e / 2)) + "\n")


def _unit_colors(dmu: list[dict], poly_rows: list[tuple]) -> list[tuple[str, str, str]]:
    """What a section's units are drawn in (SPEC §5.6), in the legend's order:
    (MapUnit, symbol and name, color). A unit whose legend entry has no color
    takes the one most of its area has on the section."""
    own: dict[str, dict[str, float]] = {}
    for _, row, g in poly_rows:
        if row["FillRGB"]:
            area = own.setdefault(row["MapUnit"], {})
            area[row["FillRGB"]] = area.get(row["FillRGB"], 0.0) + g.area
    drawn = {row["MapUnit"] for _, row, _ in poly_rows}
    return [(d["MapUnit"], " – ".join(v for v in (d["Label"], d["Name"]) if v) or d["MapUnit"],
             d["AreaFillRGB"] or max(own.get(d["MapUnit"]) or {"255,255,255": 0.0}, key=lambda c: own.get(d["MapUnit"], {}).get(c, 0.0)))
            for d in dmu if d["MapUnit"] in drawn]


# ---------------------------------------------------------------- one source map

POLY_FIELDS = [("MapUnit", str), ("IdentityConfidence", str), ("Label", str), ("Symbol", str),
               ("DataSourceID", str), ("Notes", str), ("UnitAssignment", str), ("UnitAssignmentReader", str),
               ("FillRGB", str)]
LINE_FIELDS = [("Type", str), ("IsConcealed", str), ("LocationConfidenceMeters", float),
               ("ExistenceConfidence", str), ("IdentityConfidence", str), ("Label", str), ("Symbol", str),
               ("DataSourceID", str), ("Notes", str), ("TypeAssignment", str), ("LineStyle", str),
               ("FaultName", str), ("LegendText", str), ("MotionArrows", int), ("ExtractionErrorMeters", float)]
XS_FIELDS = [("CrossSections_ID", str), ("CrossSection", str), ("SectionUID", str), ("Label", str), ("SrsID", int),
             ("CartographicLinesID", str), ("LengthMeters", float), ("MapScale", int), ("VerticalDatum", str),
             ("PrintedVerticalExaggeration", float), ("SheetSHA256", str), ("SheetPage", int),
             ("ExtractionMethod", str), ("GeoreferenceMethod", str), ("DatumTransformation", str),
             ("QAStatus", str), ("QACorrelation", float), ("QARmseMeters", float), ("QABiasMeters", float),
             ("QAOffsetMeters", float), ("QAReliefMeters", float), ("QAPlacementStatus", str),
             ("QAPlacementNotes", str),
             ("QAGeologyStatus", str), ("QANamedShare", float), ("QAGeologyNotes", str),
             ("ReviewStatus", str), ("ReviewDate", str),
             ("ReviewNote", str), ("ReviewerHeightShiftMeters", float), ("ReviewerVerticalScale", float),
             ("KeptFromRelease", str),
             ("ImageFile", str), ("ImageXMin", float),
             ("ImageXMax", float), ("ImageYMin", float), ("ImageYMax", float), ("License", str),
             ("LicenseVerified", bool), ("Credit", str), ("SoftwareVersion", str), ("SpecVersion", str)]
REVIEW_FIELDS = [("Part", str), ("Label", str), ("Changes", int), ("Note", str), ("ReviewedBy", str), ("ApprovedBy", str),
                 ("ApprovedDate", str), ("ReviewedRelease", str), ("ReviewID", int)]
DMU_FIELDS = [("DescriptionOfMapUnits_ID", str), ("MapUnit", str), ("Name", str), ("FullName", str), ("Age", str),
              ("Description", str), ("HierarchyKey", str), ("ParagraphStyle", str), ("Label", str), ("Symbol", str),
              ("AreaFillRGB", str), ("AreaFillPatternDescription", str), ("DescriptionSourceID", str),
              ("GeoMaterial", str), ("GeoMaterialConfidence", str), ("LegendReader", str)]


def _uid(rec: dict) -> str:
    return f"ngmdb:{rec['ngmdb_id']}:{rec['label']}" + (f".{rec['_plate']}" if rec.get("_plate") else "")


def _in_order(recs: list[dict]) -> tuple[dict[str, str], list[dict]]:
    """A map's section letters, by SectionUID, and its sections in their order."""
    letters = section_letters([(_uid(r), r["label"], r.get("_plate") or "") for r in recs])
    return letters, sorted(recs, key=lambda r: letters[_uid(r)])


CONTROLS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\ufffd]")


def _legible(text: str | None) -> str | None:
    """A legend's text without the characters no text has, and none where it is
    mostly those: some of I-2660's names are in a font whose letters the PDF
    doesn't give."""
    if not text or not CONTROLS.search(text):
        return text
    left = CONTROLS.sub("", text).strip()
    return left if sum(c.isalpha() for c in left) > len(CONTROLS.findall(text)) else None


def _units_of(recs: list[dict]) -> dict[str, dict]:
    """The units of a map's sections (in their order) by symbol, each as a person corrected it for the whole map, or approved it, the
    last to do so, or as the first that has it gives it. Their places in the legend are as it is read now: a release's own count is another."""
    units: dict[str, dict] = {}
    places: dict[str, int | None] = {}
    word = lambda u: (u.get("corrected", False), u.get("approved", ""))        # noqa: E731
    for rec in recs:
        for sym, u in (rec.get("units") or {}).items():
            if "section" in rec:            # read now, and not kept from the release before
                places.setdefault(sym, u.get("legend_index"))
            if sym in units and word(u) <= word(units[sym]):
                continue
            src = u.get("legend_source") or ""
            reader = src if src.startswith("vision:") or src == "reviewer" else u.get("legend_reader") or (_readers(rec)[1] if "section" in rec else None)
            units[sym] = u | {k: _legible(u.get(k)) for k in ("name", "age", "description")} | {"legend_reader": reader}
    return {sym: u | {"legend_index": places.get(sym, u.get("legend_index"))} for sym, u in units.items()}


def unit_links(m, recs: list[dict], linker: Linker) -> dict[str, list[dict]]:
    """The links of a map's units to outside vocabularies, by symbol."""
    recs = _in_order(recs)[1]
    means = ages.meanings(list({e["symbol"]: e for r in recs for e in r.get("legend") or []}.values()))
    return {sym: linker(u.get("name"), u.get("age"), ages.by_letters(sym, means), names.centre(m), m["title"])
            for sym, u in _units_of(recs).items()}


def build_map(conn, ngmdb_id: int, recs: list[dict], out: Path, linked: dict[str, list[dict]], version: str, log=print) -> list:
    """One map's directory in the release, and its sections for the catalog. `linked`: its units' links (`unit_links`)."""
    m = conn.execute("SELECT * FROM maps WHERE ngmdb_id = ?", (ngmdb_id,)).fetchone()
    sheet = conn.execute("SELECT url, licence, publisher FROM sheets WHERE sha256 = ?",
                         (recs[0]["sheet_sha256"],)).fetchone()
    source_id = f"ngmdb-{ngmdb_id}"
    root = out / source_id
    (root / "sections").mkdir(parents=True, exist_ok=True)
    (root / "images").mkdir(parents=True, exist_ok=True)
    authors = (m["authors"] or "").strip()
    credit = f"{authors}{', ' if authors else ''}{m['year']}, {m['title']}. {m['publisher'] or sheet['publisher']}"
    if m["series"]:
        credit += f", {m['series']}"
    licence = sheet["licence"]
    verified = licence not in UNVERIFIED

    letters, recs = _in_order(recs)
    models = [(r.get("model") or section_model(r)) | {"rec": r} for r in recs]

    # units across the map: MapUnit identifiers, unidentified units by fill color
    units = _units_of(recs)
    map_unit: dict[str, str] = {}
    used_ids: set[str] = set()
    for sym in units:
        base = ascii_map_unit(sym)
        mu, k = base, 2
        while mu in used_ids:
            mu, k = f"{base}_{k}", k + 1
        used_ids.add(mu)
        map_unit[sym] = mu
    unidentified: dict[str, str] = {}
    for s in models:
        for _, a in s["polys"]:
            if not a["symbol"] or a["symbol"] not in map_unit:
                key = rgb_text(a["fill"])
                unidentified.setdefault(key, f"UNID{len(unidentified) + 1}")

    def mu_of(a):
        if a["symbol"] and a["symbol"] in map_unit:
            return map_unit[a["symbol"]]
        return unidentified[rgb_text(a["fill"])]

    # DMU in legend order (as read), then units the legend lacks, then unidentified
    named = sorted(units.items(), key=lambda kv: (kv[1].get("legend_index") is None,
                                                   kv[1].get("legend_index") or 0, kv[0]))
    dmu, links = [], []
    sources_used = set()
    for i, (sym, u) in enumerate(named, start=1):
        name, age = u.get("name"), u.get("age")
        dmu.append({"MapUnit": map_unit[sym], "Name": name,
                    "FullName": f"{name} ({age})" if name and age else name, "Age": age,
                    "Description": u.get("description"), "HierarchyKey": f"{i:03d}", "ParagraphStyle": "DMUUnit1",
                    "Label": sym, "Symbol": None, "AreaFillRGB": rgb_text(u.get("fill")),
                    "AreaFillPatternDescription": None, "DescriptionSourceID": "DAS2", "GeoMaterial": None,
                    "GeoMaterialConfidence": None,
                    "LegendReader": u["legend_reader"] if u.get("name") or u.get("legend_source") == "reviewer"
                    else None})
        for ln in linked[sym]:
            sources_used.add(ln["_src"])
            links.append({"MapUnit": map_unit[sym]} | {k: v for k, v in ln.items() if k != "_src"})
    for j, (rgb, mu) in enumerate(unidentified.items(), start=len(dmu) + 1):
        dmu.append({"MapUnit": mu, "Name": "Unidentified unit", "FullName": "Unidentified unit", "Age": None,
                    "Description": f"A unit the extraction did not identify; fill color {rgb} on the sheet.",
                    "HierarchyKey": f"{j:03d}", "ParagraphStyle": "DMUUnit1", "Label": None, "Symbol": None,
                    "AreaFillRGB": rgb, "AreaFillPatternDescription": None, "DescriptionSourceID": "DAS1",
                    "GeoMaterial": None, "GeoMaterialConfidence": None, "LegendReader": None})

    # data sources (SPEC §5.5)
    das = [{"DataSources_ID": "DAS1", "Source": "this report",
            "Notes": f"xsection-extractor release, {SPEC_VERSION}, {version}. Cross sections extracted "
                     f"automatically from the source map; see CrossSections for method and QA.", "URL": None},
           {"DataSources_ID": "DAS2", "Source": f"{authors or m['publisher']}, {m['year']}", "Notes": credit,
            "URL": sheet["url"]},
           {"DataSources_ID": "DAS3", "Source": "USGS 3D Elevation Program (3DEP)",
            "Notes": ground_note(recs), "URL": "https://www.usgs.gov/3d-elevation-program"}]
    vocab_sources = {"macrostrat": ("Macrostrat", "Macrostrat API v2 (CC-BY 4.0).", "https://macrostrat.org/api/v2"),
                     "geolex": ("Geolex", "USGS National Geologic Map Database Geolex.",
                                "https://ngmdb.usgs.gov/Geolex/search"),
                     "ics": ("International Chronostratigraphic Chart", "ICS chart concepts (CGI vocabulary).",
                             "http://resource.geosciml.org/classifier/ics/ischart/")}
    src_id = {}
    for key in ("macrostrat", "geolex", "ics"):
        if key in sources_used:
            src_id[key] = f"DAS{len(das) + 1}"
            name, notes, url = vocab_sources[key]
            das.append({"DataSources_ID": src_id[key], "Source": name, "Notes": notes, "URL": url})
    if any((r.get("map_face") or {}).get("land_fit") or
           ((r.get("map_face") or {}).get("placement") or {}).get("points_from") == "blm" for r in recs):
        das.append({"DataSources_ID": f"DAS{len(das) + 1}", "Source": "Bureau of Land Management, National PLSS CadNSDI",
                    "Notes": "Townships and sections of the Public Land Survey System, by which the map was placed (SPEC §10.1.4).",
                    "URL": landgrid.URL})
    topo = {q["id"]: q for r in recs for q in ((r.get("map_face") or {}).get("topo_fit") or {}).get("sheets", [])}
    if topo:
        das.append({"DataSources_ID": f"DAS{len(das) + 1}", "Source": f"U.S. Geological Survey, {topomap.SOURCE[5:]}",
                    "Notes": "Topographic maps by which the map was placed (SPEC §10.1.5): " + "; ".join(
                        f"{q['name']}, {q['year'] or q['imprint']}, 1:{q['scale']:,} (scan {q['id']})" for q in topo.values()) + ".",
                    "URL": "https://www.usgs.gov/programs/national-geospatial-program/historical-topographic-maps-preserving-past"})
    for d in (d for r in recs for d in r.get("sources") or []):       # of sections kept from an earlier release
        if not any(d["Source"] == o["Source"] and d["Notes"] in o["Notes"] for o in das):
            das.append(d | {"DataSources_ID": f"DAS{len(das) + 1}"})
    for ln in links:
        scheme = ln["Scheme"].split(":")[0]
        ln["DataSourceID"] = src_id.get({"macrostrat": "macrostrat", "geolex": "geolex", "ics": "ics"}[scheme])

    # GeoPackage
    gp = GeoPackage(root / f"{source_id}.gpkg")
    gp.add_epsg(4269)
    gp.add_epsg(5498)
    gp.feature_table("CartographicLines", "LINESTRING", 4269,
                     [("CartographicLines_ID", str), ("Type", str), ("Symbol", str), ("Label", str),
                      ("DataSourceID", str), ("Notes", str), ("CrossSection", str)],
                     description="Cross-section lines on the map (GeMS CartographicLines)")
    gp.feature_table("MapUnitPolys3D", "POLYGON", 5498, [("CrossSection", str), ("MapUnitPolys_ID", str)] + POLY_FIELDS,
                     z=True, description="Unit polygons as vertical sheets in space (NAD83 + NAVD88 height)")
    gp.feature_table("ContactsAndFaults3D", "LINESTRING", 5498,
                     [("CrossSection", str), ("ContactsAndFaults_ID", str)] + LINE_FIELDS, z=True,
                     description="Contacts and faults as vertical sheets in space (NAD83 + NAVD88 height)")
    gp.attribute_table("CrossSections", XS_FIELDS, "One row per section: metadata, provenance, QA")
    if any(s.get("parts") for s in models):
        gp.attribute_table("SectionReviews", [("SectionReviews_ID", str), ("CrossSection", str)] + REVIEW_FIELDS,
                           "Parts of the sections that a person looked at and another approved (SPEC 10.5)")
    n_reviews = 0
    corrected = {c["correction"]: mapunits.row_of(c, map_unit) for r in recs for c in r.get("_corrected") or []}
    if corrected:
        gp.attribute_table("UnitReviews", [("UnitReviews_ID", str)] + mapunits.FIELDS, "Units that a person corrected for the whole map and another approved (SPEC 10.5)")
        for i, (_, row) in enumerate(sorted(corrected.items()), start=1):
            gp.insert("UnitReviews", {"UnitReviews_ID": f"UR{i}"} | row)
    gp.attribute_table("DescriptionOfMapUnits", DMU_FIELDS, "Units used in the sections (GeMS DMU)")
    gp.attribute_table("MapUnitLinks", [("MapUnitLinks_ID", str), ("MapUnit", str), ("Scheme", str),
                                        ("Identifier", str), ("URI", str), ("Relation", str), ("Method", str),
                                        ("DataSourceID", str)], "Links from units to outside vocabularies")
    gp.attribute_table("DataSources", [("DataSources_ID", str), ("Source", str), ("Notes", str), ("URL", str)])
    gp.attribute_table("Glossary", [("Glossary_ID", str), ("Term", str), ("Definition", str),
                                    ("DefinitionSourceID", str)])

    terms: dict[str, tuple[str, str]] = {"cross section line": (GLOSSARY["cross section line"], "DAS1"),
                                         "DMUUnit1": (GLOSSARY["DMUUnit1"], "DAS1")}

    def term(value: str, legend_text: str | None = None):
        if value in terms:
            return
        if value in GLOSSARY:
            terms[value] = (GLOSSARY[value], "DAS1")
        elif legend_text:
            terms[value] = (legend_text, "DAS2")
        else:
            terms[value] = (f"{value} (term used by the source map).", "DAS2")

    catalog, records = [], []
    styles = [("CartographicLines", "section lines", "Section lines with their letters", qgis.section_lines())]
    for idx, s in enumerate(models, start=1):
        rec = s["rec"]
        uid = _uid(rec)
        letter = letters[uid]
        fid = uid.replace(":", "-")
        srs = SRS_BASE + idx
        wkt1, wkt2 = _engineering_wkt(uid)
        gp.add_srs(srs, f"section {uid}", "xsection", srs, wkt1,
                   f"Section frame of {uid}: x meters along the section line from its first-named end, "
                   f"y meters elevation; true scale", wkt2)
        L = s["length_m"]
        line = s.get("drawn_line") or _densify(s["line_lonlat"], L)     # (one kept from the release before has it so)
        cal = f"CAL{idx}"
        gp.insert("CartographicLines", {"CartographicLines_ID": cal, "Type": "cross section line", "Symbol": None,
                                        "Label": f"{rec['label']}–{rec['label']}′", "DataSourceID": "DAS2",
                                        "Notes": None, "CrossSection": letter},
                  LineString(line), 4269)

        # image and world file
        png = root / "images" / f"{fid}.png"
        edges = _picture(conn, s, png)
        _world_file(png, edges)

        p_tab, l_tab = f"CS{letter}MapUnitPolys", f"CS{letter}ContactsAndFaults"
        gp.feature_table(p_tab, "POLYGON", srs, [(f"{p_tab}_ID", str)] + POLY_FIELDS,
                         description=f"Unit polygons of section {uid} in its section frame")
        gp.feature_table(l_tab, "LINESTRING", srs, [(f"{l_tab}_ID", str)] + LINE_FIELDS,
                         description=f"Contacts and faults of section {uid} in its section frame")
        poly_rows, line_rows = [], []
        for k, (g, a) in enumerate(s["polys"], start=1):
            sym = a["symbol"]
            row = {"MapUnit": mu_of(a), "IdentityConfidence": "questionable" if sym and "?" in sym else "unspecified",
                   "Label": sym, "Symbol": None, "DataSourceID": "DAS2", "Notes": None,
                   "UnitAssignment": a["UnitAssignment"], "UnitAssignmentReader": a["UnitAssignmentReader"],
                   "FillRGB": rgb_text(a["fill"])}
            term(row["IdentityConfidence"])
            gp.insert(p_tab, {f"{p_tab}_ID": f"CS{letter}MUP{k}"} | row, g, srs)
            poly_rows.append((f"CS{letter}MUP{k}", row, g))
        for k, (g, a) in enumerate(s["lines"], start=1):
            row = {"Type": a["Type"], "IsConcealed": a.get("IsConcealed", "N"),
                   "LocationConfidenceMeters": float(a.get("LocationConfidenceMeters", -9)),
                   "ExistenceConfidence": a.get("ExistenceConfidence", "unspecified"),
                   "IdentityConfidence": a.get("IdentityConfidence", "unspecified"), "Label": None, "Symbol": None,
                   "DataSourceID": "DAS2", "Notes": a.get("Notes"), "TypeAssignment": a.get("TypeAssignment"),
                   "LineStyle": a.get("LineStyle"), "FaultName": a.get("FaultName"),
                   "LegendText": a.get("LegendText"), "MotionArrows": a.get("MotionArrows"),
                   "ExtractionErrorMeters": a["ExtractionErrorMeters"]}
            term(row["Type"], a.get("LegendText"))
            term(row["ExistenceConfidence"])
            term(row["IdentityConfidence"])
            gp.insert(l_tab, {f"{l_tab}_ID": f"CS{letter}CAF{k}"} | row, g, srs)
            line_rows.append((f"CS{letter}CAF{k}", row, g))

        styles.append((p_tab, "map colors", "Units in the colors of the map's legend", qgis.units(_unit_colors(dmu, poly_rows))))
        styles.append((l_tab, "line types", "Faults, contacts and the section's edges",
                       qgis.lines(list({row["Type"] for _, row, _ in line_rows}), FAULT_TYPES)))

        # 3-D: each (x, y) at x meters along the line, elevation y
        def to3d(coords):
            c = np.asarray(coords, float)
            lon, lat = _along(line, c[:, 0], L)
            return list(zip(lon, lat, c[:, 1]))

        for pid, row, g in poly_rows:
            g3 = Polygon(to3d(g.exterior.coords), [to3d(r.coords) for r in g.interiors])
            gp.insert("MapUnitPolys3D", {"CrossSection": letter, "MapUnitPolys_ID": pid} | row, g3, 5498)
        for lid, row, g in line_rows:
            gp.insert("ContactsAndFaults3D", {"CrossSection": letter, "ContactsAndFaults_ID": lid} | row,
                      LineString(to3d(g.coords)), 5498)

        xs = {"CrossSections_ID": f"XS{idx}", "CrossSection": letter, "SectionUID": uid,
              "Label": f"{rec['label']}–{rec['label']}′", "SrsID": srs, "CartographicLinesID": cal,
              "LengthMeters": round(L, 1), "MapScale": int(m["scale"]), "VerticalDatum": "source sea level",
              **s["facts"],
              "ImageFile": f"images/{fid}.png",
              "ImageXMin": edges["xMin"], "ImageXMax": edges["xMax"], "ImageYMin": edges["yMin"], "ImageYMax": edges["yMax"],
              "License": licence, "LicenseVerified": verified, "Credit": credit,
              "SpecVersion": SPEC_VERSION}
        gp.insert("CrossSections", xs)
        for row in s.get("parts") or []:
            n_reviews += 1
            gp.insert("SectionReviews", {"SectionReviews_ID": f"SR{n_reviews}", "CrossSection": letter} | row)

        # JSON record (SPEC §6): the same content for one section
        used_units = {r["MapUnit"] for _, r, _ in poly_rows}
        record = {
            "SpecVersion": SPEC_VERSION, "SectionUID": uid, "CrossSection": letter, "Label": xs["Label"],
            "Line": {"type": "LineString", "coordinates": line}, "LengthMeters": xs["LengthMeters"],
            "MapScale": xs["MapScale"], "VerticalDatum": xs["VerticalDatum"],
            "PrintedVerticalExaggeration": xs["PrintedVerticalExaggeration"],
            "SectionFrame": {"x": "meters along Line from its first vertex", "y": "meters above VerticalDatum"},
            "LandSurface": {"frame": "section", "coordinates": s["surface"]},
            "MapUnitPolys": [{"MapUnitPolys_ID": pid} | r | {"frame": "section", "coordinates": _json_rings(g)}
                             for pid, r, g in poly_rows],
            "ContactsAndFaults": [{"ContactsAndFaults_ID": lid} | r | {
                "frame": "section", "coordinates": [[round(x, 1), round(y, 1)] for x, y in g.coords]}
                for lid, r, g in line_rows],
            "DescriptionOfMapUnits": [d for d in dmu if d["MapUnit"] in used_units],
            "MapUnitLinks": [ln for ln in links if ln["MapUnit"] in used_units],
            "DataSources": das,
            "Image": {"file": f"images/{fid}.png", "worldFile": f"images/{fid}.pgw",
                      "extent": {"xMin": xs["ImageXMin"], "xMax": xs["ImageXMax"], "yMin": xs["ImageYMin"],
                                 "yMax": xs["ImageYMax"]}},
            "Provenance": {k: xs[k] for k in ("SheetSHA256", "SheetPage", "ExtractionMethod", "GeoreferenceMethod",
                                              "DatumTransformation", "SoftwareVersion")},
            "QA": {k: xs[k] for k in ("QAStatus", "QACorrelation", "QARmseMeters", "QABiasMeters", "QAOffsetMeters",
                                      "QAReliefMeters", "QAPlacementStatus", "QAPlacementNotes", "QAGeologyStatus", "QANamedShare",
                                      "QAGeologyNotes")} | {"Reference": "DAS3"},
            "Review": {k: xs[k] for k in ("ReviewStatus", "ReviewDate", "ReviewNote", "ReviewerHeightShiftMeters",
                                          "ReviewerVerticalScale", "KeptFromRelease")} | {"Parts": s.get("parts") or []}
            | ({"Units": [corrected[c["correction"]] for c in rec["_corrected"]]} if rec.get("_corrected") else {}),
            "License": licence, "LicenseVerified": verified, "Credit": credit,
        }
        (root / "sections" / f"{fid}.json").write_text(json.dumps(record, ensure_ascii=False, separators=(",", ":")))
        records.append(record)
        catalog.append({"type": "Feature", "geometry": record["Line"], "properties": {
            "SectionUID": uid, "Label": xs["Label"], "Title": m["title"], "Year": m["year"],
            "MapScale": xs["MapScale"], "LengthMeters": xs["LengthMeters"], "QAStatus": xs["QAStatus"],
            "QAGeologyStatus": xs["QAGeologyStatus"], "License": licence, "LicenseVerified": verified, "Record": f"{source_id}/sections/{fid}.json",
            "GeoPackage": f"{source_id}/{source_id}.gpkg"}})
        log(f"  {uid} → CS{letter}: {len(poly_rows)} polygons, {len(line_rows)} lines; overlaps removed "
            f"{s['overlap_m2']:.0f} m², interior gaps {s['gaps_m2']:.0f} m²")

    for i, d in enumerate(dmu, start=1):
        gp.insert("DescriptionOfMapUnits", {"DescriptionOfMapUnits_ID": f"DMU{i}"} | d)
    for i, ln in enumerate(links, start=1):
        gp.insert("MapUnitLinks", {"MapUnitLinks_ID": f"MUL{i}"} | ln)
    for d in das:
        gp.insert("DataSources", d)
    for i, (t, (definition, src)) in enumerate(sorted(terms.items()), start=1):
        gp.insert("Glossary", {"Glossary_ID": f"GLO{i}", "Term": t, "Definition": definition,
                               "DefinitionSourceID": src})
    gp.styles(styles)
    gp.close()
    return catalog


def _built(job: tuple) -> tuple[list, list[str], tuple[set[str], bool, set[str]] | None]:
    """One map of a release, in a process of its own: its sections for the catalog, what it said, and what of it is as the
    release before had it."""
    *own, before = job
    said: list[str] = []
    sections = build_map(db.connect(), *own, log=said.append)
    folder = f"ngmdb-{own[0]}"
    return sections, said, unchanged.keep_same(own[2] / folder, before / folder) if before else None


def _settled(job: tuple) -> dict:
    """What people approved of one map, laid on its sections, in a process of its own."""
    conn = db.connect()
    nid, recs, sections, *rest = job
    return approved.settle(conn, nid, recs, sections, lambda r: reading(conn, r), *rest)


KNOWN_WRONG = Path(__file__).resolve().parents[2] / "sources" / "known_wrong.json"
SAME_LINE_MM = 3.0      # of map: a line whose ends moved further than this since is not the one that was found wrong


def known_wrong(rec: dict, listed: list[dict]) -> dict | None:
    """What is known to be wrong with where a section lies (sources/known_wrong.json),
    while its line is the one that was looked at."""
    for e in listed:
        if (e["ngmdb_id"], e["label"]) == (rec["ngmdb_id"], rec["label"]) and rec["sheet_sha256"].startswith(e["sheet"]):
            line = _line_lonlat(rec)        # (its ends are listed in either order)
            off = min(max(GEOD.inv(*a[:2], *b)[2] for a, b in zip(ends, e["ends_lonlat"])) for ends in ((line[0], line[-1]), (line[-1], line[0])))
            if off <= SAME_LINE_MM * e["map_scale"] / 1000:
                return e
    return None


def has_units(rec: dict) -> bool:
    """Whether any of a section's polygons was given a map unit. A section with
    none is shapes without geology: every polygon would be an unidentified
    unit of its own color."""
    return any(p.get("symbol") for p in rec.get("polygons", []))


def release(conn, out: Path = RELEASE_DIR, include_unverified: bool = False,
            include_unidentified: bool = False, workers: int = 6, log=print, before: Path | None = None,
            ids: set[int] | None = None, approvals: Path = approved.APPROVED) -> dict:
    """`before` is the folder of the release before: files that say the same as its own are its own (unchanged.py), and a
    section with an approved part is kept from it where it can't be made from what is read now; `ids` builds those maps alone, to try something; `approvals` is what people approved."""
    rows = [r for r in conn.execute("SELECT ngmdb_id, record_path FROM sections WHERE status IN ('qa_pass', 'qa_review')")
            if ids is None or r["ngmdb_id"] in ids]
    people = {nid: s for nid, s in approved.load(approvals).items() if ids is None or nid in ids}
    no_more = {nid: r for nid, r in approved.rejections(approvals).items() if ids is None or nid in ids}     # rejected on the review page
    whole = {nid for nid, said in no_more.items() if any(r["of"] == f"ngmdb:{nid}" for r in said)}
    gone = {r["of"] for said in no_more.values() for r in said}
    people = {nid: left for nid, s in people.items() if nid not in whole and (left := [x for x in s if x["uid"] not in gone])}
    on_map = {nid: [tuple(r) for r in conn.execute("SELECT label, sha256, page FROM sections WHERE ngmdb_id = ?", (nid,))] for nid in no_more}
    good = {(nid, s["uid"].split(":")[2].partition(".")[0], p["part"]) for nid, sections in people.items()
            for s in sections for p in s["parts"] if p["label"] == "good"}
    units_said = {nid: u for nid, u in mapunits.load(approvals).items() if (ids is None or nid in ids) and nid not in whole}
    out_for: dict[tuple, str] = {}      # sections held out whatever is approved on them
    by_map: dict[int, list[dict]] = {}
    skipped = 0
    held: list[str] = []
    decisions = review.load()
    rejected: list[str] = []
    said_no: dict[str, str] = {}        # and those rejected on the review page, each with why
    used: set[str] = set()
    # Maps whose last check was stopped before its end: the sections it had
    # got to are not all the map has, and none of them is released (Blake,
    # 2026-12-10). A map checked before checks were marked has no row and is
    # let through; every map gets one at the recheck before a release.
    unfinished_maps = {r["ngmdb_id"] for r in conn.execute("SELECT ngmdb_id FROM checks WHERE finished_at IS NULL")}
    unfinished: list[str] = []
    listed = json.loads(KNOWN_WRONG.read_text())
    wrong: dict[str, str] = {}
    aside: dict[str, str] = {}
    for r in rows:
        rec = json.loads(Path(r["record_path"]).read_text())
        nid, at = rec["ngmdb_id"], (rec["label"], rec["sheet_sha256"], rec["page"])
        if nid in no_more and (no := approved.rejection_of(no_more[nid], *at, on_map[nid])):
            said_no[f"ngmdb:{nid}:{rec['label']} ({rec['sheet_sha256'][:8]})"] = approved.why_rejected(no)
            out_for[nid, *at] = "rejected on the review page"
            used.add(no["of"])
            continue
        if rec["ngmdb_id"] in unfinished_maps:
            unfinished.append(f"ngmdb:{rec['ngmdb_id']}:{rec['label']}")
            continue
        # A reviewer's verdict, while it still describes the section (review.py).
        rec["_review"] = review.standing(decisions, rec)
        if rec["ngmdb_id"] in units_said:
            mapunits.on_record(rec, units_said[rec["ngmdb_id"]])
        # graded again with the reviewer's word on its geology as it stands now
        # (one given since the check counts); its placement is the check's
        geology.regrade(rec, rec["_review"]["geology"])
        if rec["_review"]["verdict"] == "reject":
            rejected.append(f"ngmdb:{rec['ngmdb_id']}:{rec['label']}")
            out_for[rec["ngmdb_id"], rec["label"], rec["sheet_sha256"], rec["page"]] = "rejected in bsgx review"
            continue
        lic = conn.execute("SELECT licence FROM sheets WHERE sha256 = ?", (rec["sheet_sha256"],)).fetchone()
        if not include_unverified and (lic is None or lic["licence"] in UNVERIFIED):
            skipped += 1
            continue
        if why := setaside.of_map(rec["ngmdb_id"]).get((rec["sheet_sha256"][:16], rec["label"])):
            aside[f"ngmdb:{rec['ngmdb_id']}:{rec['label']} ({rec['sheet_sha256'][:8]})"] = why      # its map wasn't checked since
            out_for[rec["ngmdb_id"], rec["label"], rec["sheet_sha256"], rec["page"]] = "set aside"
            continue
        if (e := known_wrong(rec, listed)) and (rec["ngmdb_id"], rec["label"], "placement") not in good:
            wrong[f"ngmdb:{rec['ngmdb_id']}:{rec['label']} ({e['sheet'][:8]})"] = e["why"]
            out_for[rec["ngmdb_id"], rec["label"], rec["sheet_sha256"], rec["page"]] = "known to be in the wrong place"
            continue
        if not include_unidentified and not has_units(rec) and (rec["ngmdb_id"], rec["label"], "geology") not in good:
            # Placed on the ground and checked, but no unit was read on it
            # (most scanned quads so far): not released until it has geology.
            held.append(f"ngmdb:{rec['ngmdb_id']}:{rec['label']}")
            continue
        by_map.setdefault(rec["ngmdb_id"], []).append(rec)
    # Two sections of one letter on one map (plates each lettered from A:
    # PP 292's two Bs, Bulletin 1153's) are each named with their plate
    # (SPEC §4, Blake 2026-12-13); two that would still share a name, one
    # label on one plate and page, are held out.
    twice: list[str] = []
    # One left of two, the other rejected or set aside since, keeps its plate: a name once given is what reviews and links go by.
    named = [r["of"] for said in no_more.values() for r in said if r["of"].count(":") == 2] + \
        ([f["properties"]["SectionUID"] for f in json.loads((before / "catalog.geojson").read_text())["features"]] if before else [])
    was_two = {(int(n), x) for _, n, letter in (u.split(":", 2) for u in named) for x, _, plate in [letter.partition(".")] if plate}
    for nid, recs in list(by_map.items()):
        letters = [r["label"] for r in recs]
        for x in sorted({x for x in letters if letters.count(x) > 1 or (nid, x) in was_two}):
            group = [r for r in recs if r["label"] == x]
            for r in group:
                r["_plate"] = plate_token(conn, r)
            tokens = [r["_plate"] for r in group]
            if len(set(tokens)) < len(tokens):
                twice.append(f"ngmdb:{nid}:{x}")
                by_map[nid] = [r for r in by_map[nid] if r["label"] != x]
        if not by_map[nid]:
            del by_map[nid]
    if twice:
        log(f"held out, two sections of one letter on their map: {', '.join(sorted(twice))}")
    if said_no:
        log("left out, rejected on the review page: " + "; ".join(f"{k}, {v}" for k, v in sorted(said_no.items())))
    if left := sorted(gone - used):
        log(f"rejected on the review page, and not among what could be released now: {', '.join(left)}")
    if rejected:
        log(f"left out, rejected by a reviewer: {', '.join(sorted(rejected))}")
    if wrong:
        log("held out, known to be in the wrong place: " + "; ".join(f"{k}, {v}" for k, v in sorted(wrong.items())))
    if aside:
        log("left out, set aside: " + "; ".join(f"{k}, {v}" for k, v in sorted(aside.items())))
    if held:
        log(f"held out, no map unit identified on any polygon: {', '.join(sorted(held))}")
    if unfinished:
        log(f"held out, their map's check did not run to its end: {', '.join(sorted(unfinished))}")
    settled = []
    if people:
        for nid in people:
            for r in by_map.get(nid, []):
                r["uid"] = _uid(r)
        with ProcessPoolExecutor(workers) as pool:
            settled = list(pool.map(_settled, [(nid, by_map.get(nid, []), s, before, out_for, include_unverified)
                                               for nid, s in people.items()]))
        for nid, m in zip(people, settled):
            by_map[nid] = m["recs"]
        by_map = {nid: recs for nid, recs in by_map.items() if recs}
    from_people = approved.reported(settled, before, log)
    for nid, said in units_said.items():
        for r in by_map.get(nid, []):
            if "model" in r:
                mapunits.on_model(r, said)
        used = {c["correction"] for r in by_map.get(nid, []) for c in r.get("_corrected") or []}
        if left := [c["symbol"] for c in said if c["correction"] not in used]:
            log(f"ngmdb:{nid}: corrected, and no section draws it now: {', '.join(left)}")
    out.mkdir(parents=True, exist_ok=True)
    version = software_version()
    linker = Linker()       # other people's services, asked one request at a time; what they said before is kept
    maps = {nid: conn.execute("SELECT * FROM maps WHERE ngmdb_id = ?", (nid,)).fetchone() for nid in sorted(by_map)}
    jobs = [(nid, by_map[nid], out, unit_links(m, by_map[nid], linker), version, before) for nid, m in maps.items()]
    log(f"units of {len(jobs)} maps linked")
    catalog = []
    as_before: dict[str, tuple[set[str], bool, set[str]]] = {}
    with ProcessPoolExecutor(workers) as pool:
        for (nid, *_), (sections, said, same) in zip(jobs, pool.map(_built, jobs)):
            if same:
                as_before[f"ngmdb-{nid}"] = same
            log("\n".join([f"ngmdb-{nid}: {len(sections)} section(s)", *said]))
            catalog += sections
    number = unchanged.version_of(version)
    if before:
        since = unchanged.since(catalog, as_before, before, number, {f"ngmdb-{i}" for i in ids} if ids is not None else None)
        log(f"since {since['Release']}: {len(since['ChangedSections'])} sections changed, {len(since['NewSections'])} new, {len(since['GoneSections'])} gone; "
            f"{len(since['ChangedSources'])} of {len(maps)} maps have another GeoPackage")
    else:
        for f in catalog:
            f["properties"]["LastChanged"] = f["properties"]["LastDrawn"] = number
    (out / "catalog.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": catalog},
                                                    ensure_ascii=False))
    props = [f["properties"] for f in catalog]
    manifest = {
        "SpecVersion": SPEC_VERSION, "ReleaseDate": datetime.now(timezone.utc).date().isoformat(),
        "SoftwareVersion": version, "Sources": len(by_map), "Sections": len(catalog),
        "ByQAStatus": {k: sum(1 for p in props if p["QAStatus"] == k) for k in ("pass", "review")},
        "ByQAGeologyStatus": {k: sum(1 for p in props if p.get("QAGeologyStatus") == k)
                              for k in ("pass", "review", "fail")},
        "Licenses": sorted({p["License"] for p in props}),
        "IncludesUnverifiedLicenses": include_unverified,
        "SkippedUnverifiedSections": skipped,
        "IncludesUnidentifiedSections": include_unidentified,
        "SkippedUnidentifiedSections": sorted(held),
        "SkippedUnfinishedSections": sorted(unfinished),
        "SkippedMisplacedSections": dict(sorted(wrong.items())),
        **({"SkippedSetAsideSections": dict(sorted(aside.items()))} if aside else {}),
        **({"RejectedSections": dict(sorted(said_no.items()))} if said_no else {}),
        "SkippedLettersGivenTwice": sorted(twice),
        **from_people,
        **({"CorrectedUnits": {f"ngmdb-{nid}": sorted(c["symbol"] for c in said) for nid, said in units_said.items()}} if units_said else {}),
        **({"Since": since} if before else {}),
        **({"OnlyTheseMaps": sorted(ids)} if ids is not None else {}),
        "DataLicense": f"{DATA_LICENCE}, with each section's Credit"
                       + ("" if not include_unverified else
                          "; NOT FOR DISTRIBUTION: includes sections whose source license is unverified"),
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1))
    return manifest
