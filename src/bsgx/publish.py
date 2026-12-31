"""Publish: compact, app-facing section products built from the pipeline records.

The pipeline record (out/<id>/<sha>/<label>.json) is for review and
reproduction: page coordinates, map-face fits, diagnostics. A product is what
an app or API serves: the section's line in lon/lat (A→A′), its land surface
and the 3DEP ground in meters along the line, unit polygons, an image of the
section placed in the same coordinates, and source, license and QA.

    publish/
      manifest.json          schema, counts, licenses
      index.geojson          every section line, for location queries
      sections/<id>.json     one product per section
      img/<id>.png           the section as printed, placed by `image.extent`

Building this is local. Anything leaving the machine (R2/D1, the app) must
come from sheets whose license is verified; `source.license_verified` says so.
"""

import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pymupdf
from shapely.geometry import LineString, Polygon

from . import ages, names
from .config import HOME
from .georef import PageToLonLat, to_nad83
from .plate import open_sheet
from .section import axis_from_dict

SCHEMA = "bsgx.section/1"
PUBLISH_DIR = HOME / "publish"
FT = 0.3048
PROFILE_POINTS = 200
SIMPLIFY_M = 5.0
IMAGE_DPI = 150
UNVERIFIED = {"unverified", "", None}


def _page(conn: sqlite3.Connection, rec: dict) -> pymupdf.Page:
    """The plate page the record's coordinates refer to: re-laid if it was
    rescaled, then turned if the section was found on a rotated copy (the same
    steps, in the same order, as check.load_plates and check.rotated_plate)."""
    row = conn.execute("SELECT path FROM sheets WHERE sha256 = ?", (rec["sheet_sha256"],)).fetchone()
    pymupdf.TOOLS.set_icc(rec.get("plate", {}).get("colour_management") != "off")      # sources.colour_managed
    src = open_sheet(row["path"])[rec["page"]]
    page, keep = src, [src]
    k = rec.get("plate", {}).get("page_scale")
    if k:
        doc = pymupdf.open()
        page = doc.new_page(width=src.rect.width / k, height=src.rect.height / k)
        page.show_pdf_page(page.rect, src.parent, src.number)
        keep.append(doc)
    rot = rec.get("plate", {}).get("rotation")
    if rot:
        doc = pymupdf.open()
        turned = doc.new_page(width=page.rect.height, height=page.rect.width)
        turned.show_pdf_page(turned.rect, page.parent, page.number, rotate=rot)
        keep.append(doc)
        page = turned
    page._bsgx_keep = keep  # keep every document alive with the page
    return page


def _line_lonlat(rec: dict) -> list[list[float]]:
    placed = rec["trace"].get("line_lonlat_nad83")
    if placed:   # drawn by a reviewer, from the drawing's left end (review.py)
        return [[round(float(a), 6), round(float(b), 6)] for a, b in placed]
    pts = np.array(rec["trace"]["trace_pt"], dtype=float)
    checked = rec["trace"].get("lonlat_nad83") or []
    if len(pts) == 2 == len(checked):
        # the line the ground was asked along. A ruled folio section's page line is where it is drawn on its own
        # sheet, not its line on the map: Folio 48's eleven were written up to 3.2 km off (found 2026-12-25)
        line = [[round(float(a), 6), round(float(b), 6)] for a, b in checked]
        return line[::-1] if _reversed(rec) else line
    lon, lat = PageToLonLat(rec["map_face"]["corners_pt"], rec["bounds"],
                            rec["map_face"].get("corners_lonlat"))(pts[:, 0], pts[:, 1])
    lon, lat, _ = to_nad83(lon, lat, rec["datum"]["epsg"] or 4267)
    line = [[round(float(a), 6), round(float(b), 6)] for a, b in zip(lon, lat)]
    return line[::-1] if _reversed(rec) else line


def _reversed(rec: dict) -> bool:
    return "reversed_by_dem" in (rec["trace"].get("method") or "")


def offset_m(rec: dict) -> float:
    """How far along the drawing its land surface fits the ground best: what is drawn at x matches the ground at
    x - offset. A check measures it along the line, and some drawings run against theirs."""
    off = float(rec["qa"]["best_offset_m"])
    return -off if _reversed(rec) and off else off


def along_drawing(note: str | None, rec: dict) -> str | None:
    """A check's words with the shift they give along the line ("profile fits best +90 m along the line") along the
    drawing, as `offset_m` is."""
    if not note or not _reversed(rec):
        return note
    return re.sub(r"(?<=fits best )[+-](?=\d)", lambda s: "-" if s[0] == "+" else "+", note)


def _profiles(rec: dict) -> tuple[list, list]:
    """Land surface (from the section) and 3DEP ground, [d_m, z_m] from the A end."""
    d = np.array(rec["profile"]["distance_m"], dtype=float)
    sec = np.array(rec["profile"]["section_ft"], dtype=float) * FT
    dem = np.array(rec["profile"]["dem_ft"], dtype=float) * FT
    if _reversed(rec):
        d, sec, dem = d[-1] - d[::-1], sec[::-1], dem[::-1]
    idx = np.unique(np.linspace(0, len(d) - 1, PROFILE_POINTS).round().astype(int))
    surf = [[round(float(d[i]), 1), round(float(sec[i]), 1)] for i in idx if not np.isnan(sec[i])]     # (an end not read)
    ground = [[round(float(d[i]), 1), round(float(dem[i]), 1)] for i in idx if not np.isnan(dem[i])]
    return surf, ground


def _polygons(rec: dict, links) -> tuple[list, list]:
    """Unit polygons in (d_m, z_m), simplified, and the units they belong to.

    Polygons the legend couldn't name keep a placeholder unit per fill color.
    """
    named = rec.get("units") or {}
    means = ages.meanings(rec.get("legend") or [])
    units: dict[str, dict] = {}
    placeholders: dict[tuple, str] = {}
    out = []
    for p in rec.get("polygons", []):
        rgb = tuple(p["fill_rgb"])
        sym = p.get("symbol")
        if sym and sym in named:
            uid = sym
            if uid not in units:
                e = named[sym]
                units[uid] = {"id": uid, "symbol": sym, "fill": _hex(e["fill"] or rgb), "name": e["name"],
                              "age": e["age"], "description": (e["description"] or "")[:600] or None,
                              **links(e["name"], e["age"], ages.by_letters(sym, means),
                                      names.centre(rec.get("bounds") or {}), (rec.get("map") or {}).get("title"))}
        else:
            uid = placeholders.setdefault(rgb, f"u{len(placeholders) + 1}")
            units.setdefault(uid, {"id": uid, "symbol": None, "fill": _hex(rgb), "name": None, "age": None,
                                   "description": None, "age_ma": None, "macrostrat": None, "geolex": None})
        ring = [(x, z * FT) for x, z in p["exterior"]]
        if len(ring) < 3:
            continue
        poly = Polygon(ring).buffer(0).simplify(SIMPLIFY_M, preserve_topology=True)
        for g in getattr(poly, "geoms", [poly]):
            if g.is_empty or g.geom_type != "Polygon" or g.area < 50:
                continue
            out.append({"unit": uid, "ring": [[round(x, 1), round(z, 1)] for x, z in g.exterior.coords]})
    return list(units.values()), out


FAULT_TYPES = {"fault", "thrust fault", "normal fault", "reverse fault", "strike-slip fault", "oblique-slip fault",
               "detachment fault", "right-lateral fault", "left-lateral fault", "shear zone"}


def _contacts_and_faults(rec: dict) -> list[dict]:
    """The section's GeMS lines in (d_m, z_m), simplified like the polygons."""
    out = []
    for ln in rec.get("contacts_and_faults", []):
        coords = [(d, z * FT) for d, z in ln["coordinates"]]
        if len(coords) < 2:
            continue
        g = LineString(coords).simplify(SIMPLIFY_M / 2)
        out.append({k: v for k, v in ln.items() if k != "coordinates"} |
                   {"fault": ln["Type"] in FAULT_TYPES,
                    "coords": [[round(x, 1), round(z, 1)] for x, z in g.coords]})
    return out


def _hex(rgb) -> str:
    return "#%02x%02x%02x" % tuple(int(round(c * 255)) for c in rgb[:3])


class UnitLinks:
    """Macrostrat age ranges and strat names, and Geolex entries, for a legend unit."""

    def __init__(self):
        from .http import client, get_json
        self._get = get_json
        self._c = client()
        self.macrostrat = names.Macrostrat(lambda url: get_json(self._c, url, "macrostrat")["success"]["data"])
        data = get_json(self._c, "https://macrostrat.org/api/v2/defs/intervals?all", "macrostrat")["success"]["data"]
        self.intervals: dict[str, tuple[float, float]] = {}
        for it in sorted(data, key=lambda x: "international" not in str(x.get("timescales"))):
            self.intervals.setdefault(it["name"], (float(it["t_age"]), float(it["b_age"])))

    def __call__(self, name: str | None, age: str | None, letters: list[tuple[str, str]] = (), where=None,
                 title: str | None = None) -> dict:
        """A unit's age in years by its age as printed, or by its symbol's
        age letters where none is (`ages.by_letters`), and its name's links,
        looked for `where` the map is, of that `title`."""
        said = names.years(age, list(letters), self.intervals)
        out = {"age_ma": {"top": said[0], "base": said[1],
                          "source": "Macrostrat intervals" + ("" if age else ", by the symbol's age letters")} if said else None,
               "macrostrat": None, "geolex": None}
        found = self.formations(name, names.years(age, list(letters), self.intervals), where, title)
        if found["macrostrat"]:
            out["macrostrat"] = {"strat_name_ids": [x["strat_name_id"] for x, _ in found["macrostrat"]],
                                 "strat_name_long": found["macrostrat"][0][0]["strat_name_long"]}
        if found["geolex"]:
            hit = found["geolex"][0]
            out["geolex"] = {"id": hit["id"], "name": hit["unit_name"], "url": hit["url"]}
        return out

    def formations(self, name: str | None, span: tuple[float, float] | None, where, title: str | None) -> dict:
        """The formations a unit's name gives, in Macrostrat's list ("macrostrat":
        [(its entry, how it was chosen)]) and in Geolex ("geolex": [entry]):
        the one at the map, else those of the unit's age (names.py)."""
        out: dict = {"macrostrat": [], "geolex": []}
        for stem, rank in names.stems(name):
            try:
                got, how = self.macrostrat.names(stem, rank, span, where)
                out["macrostrat"] += [(x, how) for x in got]
            except Exception:  # noqa: BLE001 - links are optional
                pass
            try:
                gl = self._get(self._c, f"https://ngmdb.usgs.gov/connect/apiv1/geolex/units/?name={stem.title()}&format=json",
                               "geolex").get("results", [])
                if hit := names.geolex_entry(gl, stem, span, names.states(title), self.intervals):
                    out["geolex"].append(hit)
            except Exception:  # noqa: BLE001
                pass
        return out


def _axis_frame(page: pymupdf.Page, rec: dict, reach: tuple | None = None) -> tuple[pymupdf.Rect, dict]:
    """What of the page a section's picture shows, and its edges in (d, z). `reach` (d0, d1, z_bottom) is how far it is
    to go where that is past the frame: a person set the drawing's ends there."""
    s = rec["section"]
    ax = axis_from_dict(s["axis"])
    sx0, sx1 = s["extent_x_pt"]
    L = rec["trace"]["length_m"]
    frame = pymupdf.Rect(s["frame_pt"])
    if reach:
        x_of = lambda d: sx0 + d / L * (sx1 - sx0)
        z0, z1 = (float(ax.elev_ft(y)) * FT for y in (frame.y0, frame.y1))
        frame |= pymupdf.Rect(x_of(reach[0]), frame.y0, x_of(reach[1]),
                              frame.y0 + (z0 - reach[2]) / (z0 - z1) * frame.height)
    frame &= page.rect      # a frame can go past the page, and its picture can't
    d_of = lambda x: (x - sx0) / (sx1 - sx0) * L
    return frame, {"d0": round(d_of(frame.x0), 1), "d1": round(d_of(frame.x1), 1),
                   "z_top": round(float(ax.elev_ft(frame.y0)) * FT, 1),
                   "z_bottom": round(float(ax.elev_ft(frame.y1)) * FT, 1)}


def _axis_image(page: pymupdf.Page, rec: dict, path: Path, reach: tuple | None = None) -> dict:
    """The printed section, cropped at its frame, placed in (d, z)."""
    from .raster import pixmap

    frame, extent = _axis_frame(page, rec, reach)
    pixmap(page, dpi=IMAGE_DPI, clip=frame).save(path)
    return {"href": f"img/{path.name}", "extent": extent}


def _strip_extent(rec: dict, h: int) -> dict:
    """The edges in (d, z) of a folio strip straightened to h rows."""
    from .folio import _sea_row

    s = rec["section"]
    m_per_px_v = (s.get("height_scale") or rec["map"]["scale"]) * 0.0254 / IMAGE_DPI
    sea = _sea_row(s, h)
    return {"d0": 0.0, "d1": round(rec["trace"]["length_m"], 1), "z_top": round(float(sea * m_per_px_v), 1),
            "z_bottom": round(float((sea - (h - 1)) * m_per_px_v), 1)}


def _strip_image(page: pymupdf.Page, rec: dict, path: Path) -> dict:
    """A folio strip straightened out: columns along the line, rows from the sky
    edge (top) down to the bottom of the drawn section (sea level, or below it)."""
    from PIL import Image

    from .folio import rectify

    img = rectify(page, rec["section"], IMAGE_DPI)
    Image.fromarray(img).save(path)
    return {"href": f"img/{path.name}", "extent": _strip_extent(rec, img.shape[0])}


def drawing(page: pymupdf.Page, rec: dict) -> dict:
    """A section's picture without drawing it: its size in pixels (`picture`, to a pixel or two) and its edges."""
    s, k = rec["section"], IMAGE_DPI / 72
    if "sealevel_pt" in s:
        p0, p1, q0 = (np.array(p, dtype=float) for p in (*s["trace_pt"], (s.get("base_pt") or s["sealevel_pt"])[0]))
        w, h = (max(2, int(round(np.linalg.norm(v) * k))) for v in (p1 - p0, q0 - p0))     # as `folio.rectify` makes it
        e = _strip_extent(rec, h)
    else:
        frame, e = _axis_frame(page, rec)
        w, h = round(frame.width * k), round(frame.height * k)
    return {"picture": [w, h], "extent": {"xMin": e["d0"], "xMax": e["d1"], "yMin": e["z_bottom"], "yMax": e["z_top"]}}


def build_product(conn: sqlite3.Connection, rec: dict, out: Path, links: "UnitLinks") -> dict:
    m = conn.execute("SELECT * FROM maps WHERE ngmdb_id = ?", (rec["ngmdb_id"],)).fetchone()
    sheet = conn.execute("SELECT url, licence, publisher FROM sheets WHERE sha256 = ?",
                         (rec["sheet_sha256"],)).fetchone()
    pid = f"ngmdb-{rec['ngmdb_id']}-{rec['label']}"
    surf, ground = _profiles(rec)
    units, polygons = _polygons(rec, links)
    img_path = out / "img" / f"{pid}.png"
    page = _page(conn, rec)
    if "sealevel_pt" in rec["section"]:
        image = _strip_image(page, rec, img_path)
    elif "frame_pt" in rec["section"]:
        image = _axis_image(page, rec, img_path)
    else:
        image = None
    q = rec["qa"]
    authors = (m["authors"] or "").strip()
    credit = f"{authors}{', ' if authors else ''}{m['year']}, {m['title']}. {m['publisher'] or sheet['publisher']}"
    if m["series"]:
        credit += f", {m['series']}"
    return {
        "schema": SCHEMA,
        "id": pid,
        "label": rec["label"],
        "title": f"{m['title']} — section {rec['label']}–{rec['label']}′",
        "line": {"type": "LineString", "coordinates": _line_lonlat(rec)},
        "length_m": round(rec["trace"]["length_m"], 1),
        "vertical": {"units": "m", "datum": "sea level", "exaggeration_printed":
                     round(rec.get("scales", {}).get("vertical_exaggeration", 1.0), 2)},
        "surface": surf,
        "ground": ground,
        "units": units,
        "polygons": polygons,
        "contacts_and_faults": _contacts_and_faults(rec),
        "image": image,
        "source": {
            "ngmdb_id": rec["ngmdb_id"], "title": m["title"], "authors": m["authors"],
            "publisher": m["publisher"] or sheet["publisher"], "series": m["series"],
            "year": m["year"], "scale": m["scale"], "url": sheet["url"],
            "license": sheet["licence"], "license_verified": sheet["licence"] not in UNVERIFIED,
            "credit": credit,
        },
        "qa": {"status": q["status"], "corr": round(q["corr_at_best_offset"], 3),
               "rmse_m": round(q["rmse_at_best_offset_ft"] * FT, 1),
               "offset_m": offset_m(rec), "reasons": [along_drawing(r, rec) for r in ([q["allowed"]["note"]] if q.get("allowed") else []) + q.get("reasons", [])],
               "trace_method": rec["trace"]["method"]},
    }


def publish(conn: sqlite3.Connection, statuses: tuple[str, ...] = ("qa_pass", "qa_review"),
            out: Path = PUBLISH_DIR) -> dict:
    (out / "sections").mkdir(parents=True, exist_ok=True)
    (out / "img").mkdir(parents=True, exist_ok=True)
    for old in list((out / "sections").glob("*.json")) + list((out / "img").glob("*.png")):
        old.unlink()
    rows = conn.execute(
        f"SELECT record_path FROM sections WHERE status IN ({','.join('?' * len(statuses))})", statuses
    ).fetchall()
    products, features = [], []
    links = UnitLinks()
    from . import review
    decisions = review.load()
    for r in rows:
        rec = json.loads(Path(r["record_path"]).read_text())
        if review.standing(decisions, rec)["verdict"] == "reject":
            continue    # rejected by a reviewer (review.py)
        prod = build_product(conn, rec, out, links)
        (out / "sections" / f"{prod['id']}.json").write_text(json.dumps(prod, separators=(",", ":")))
        products.append(prod)
        features.append({
            "type": "Feature", "geometry": prod["line"],
            "properties": {"id": prod["id"], "title": prod["title"], "label": prod["label"],
                           "status": prod["qa"]["status"], "corr": prod["qa"]["corr"],
                           "year": prod["source"]["year"], "scale": prod["source"]["scale"],
                           "length_m": prod["length_m"], "href": f"sections/{prod['id']}.json"},
        })
    (out / "index.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": features}))
    counts = {s: sum(1 for p in products if p["qa"]["status"] == s) for s in statuses}
    manifest = {
        "schema": SCHEMA,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sections": len(products),
        "by_status": counts,
        "licenses": sorted({p["source"]["license"] or "unknown" for p in products}),
        "unverified_license_sections": sum(1 for p in products if not p["source"]["license_verified"]),
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1))
    return manifest | {"products": products}
